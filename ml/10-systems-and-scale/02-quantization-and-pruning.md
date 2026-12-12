---
module: "10 — Systems and Scale"
topic: "Quantization and Pruning"
subtopic: "Affine vs. Symmetric INT8, PTQ vs. QAT (STE), 2:4 Structured Sparsity, and Operator Fusion"
prerequisites: ["01-model-compression-and-distillation.md"]
difficulty: "intermediate"
tags: ["quantization", "int8", "ptq", "qat", "ste", "pruning", "2-4-sparsity", "tensorrt", "onnx"]
status: "unread"
---
# Quantization and Pruning

```mermaid
flowchart TD
    START["Trained FP32 or BF16 Model"] --> CHECK{"Target Hardware & Latency Bottleneck?"}
    CHECK -->|"GPU / Edge Bandwidth or Compute Bound"| Q["Quantization (FP16 / INT8 / INT4)"]
    CHECK -->|"Redundant Parameters or Heads"| P["Pruning (Unstructured / 2:4 / Structured)"]
    CHECK -->|"Kernel Launch & HBM Round-Trips"| F["ONNX / TensorRT Operator Fusion"]
    Q --> PTQ["PTQ Calibration (Min-Max / MSE / Percentile)"]
    Q --> QAT["QAT with Straight-Through Estimator (STE)"]
    P --> SP["Ampere/Hopper 2:4 Sparsity (2x Tensor Core)"]
    P --> ST["Structured Head/Channel Pruning (Hardware-Agnostic)"]
```

## 1. The Problem & Intuition

Training needs FP32 master weights and BF16 activations so tiny gradient steps ($10^{-5}$) accumulate without rounding to zero over millions of iterations. Inference is a single forward pass—small rounding errors do not compound across optimizer updates—yet serving still pays the full memory-capacity and HBM bandwidth tax of 16- or 32-bit weights. A 7B model in FP32 occupies 28 GB; in INT8 it occupies 7 GB, cutting HBM traffic by $4\times$ and unlocking hardware INT8 Tensor Cores with $2\times$–$4\times$ higher TOPS than FP16.

**Two traps trip up naive compression:**
1. **Outliers blow up uniform scales:** A single extreme activation or weight forces a per-tensor quantizer to widen its step size $s$, crushing 99% of normal values into a handful of integer bins unless you clip outliers or quantize per-channel/per-group.
2. **Zeros do not automatically speed up GPUs:** Zeroing 80% of individual weights (unstructured pruning) looks impressive in a parameter count table, yet dense Tensor Cores still fetch and multiply tiles filled with zeros—yielding zero wall-clock speedup unless you constrain sparsity to hardware-supported patterns like **NVIDIA 2:4 structured sparsity** or prune entire heads/channels.

---

## 2. First-Principles Mechanics

### Uniform Affine vs. Symmetric Quantization

Uniform quantization maps a real tensor $X \in \mathbb{R}$ to a $b$-bit integer $q \in [q_{\min}, q_{\max}]$ via a floating-point **scale** $s > 0$ and an integer **zero-point** $z$:

$$q = \text{clip}\!\left(\text{round}\!\left(\frac{X}{s}\right) + z,\; q_{\min},\; q_{\max}\right), \qquad \hat{X} = s \cdot (q - z)$$

- **Symmetric Quantization ($z = 0$, signed grid $q \in [-(2^{b-1}-1),\; 2^{b-1}-1]$, e.g., $[-127, 127]$ for INT8):**
  $$s = \frac{\max(|X|)}{2^{b-1} - 1}$$
  Because $z = 0$, matrix multiplication simplifies to $\hat{X}\hat{W} = s_x s_w (q_x q_w)$ with zero cross-terms, making symmetric quantization standard for zero-centered **weights**.
- **Affine (Asymmetric) Quantization (unsigned grid $q \in [0,\; 2^b - 1]$, e.g., $[0, 255]$ for UINT8, or $[-128, 127]$ signed with non-zero $z$):**
  $$s = \frac{x_{\max} - x_{\min}}{q_{\max} - q_{\min}}, \qquad z = \text{clip}\!\left(\text{round}\!\left(q_{\min} - \frac{x_{\min}}{s}\right),\; q_{\min},\; q_{\max}\right)$$
  Always clamp $[x_{\min}, x_{\max}]$ to include $0.0$ ($x_{\min} \le 0 \le x_{\max}$) so zero padding and ReLU zeros are represented *exactly* with zero error. Affine quantization utilizes all 256 levels for skewed post-ReLU activations, at the kernel cost of subtracting $z$ during accumulation: $\sum (q_x - z_x) q_w = \sum q_x q_w - z_x \sum q_w$.

**Total Quantization Error = Rounding Error + Clipping Error:**
Inside $[x_{\min}, x_{\max}]$, rounding error is bounded by $|\epsilon_{\text{round}}| \le \frac{s}{2}$ (expected variance $s^2 / 12$ under a uniform assumption). If you tighten the range $[-\alpha, \alpha]$ below $\max(|X|)$, rounding error drops ($\propto \alpha^2$) while **clipping error** grows on values $|x| > \alpha$. Optimal PTQ calibration minimizes total MSE $\mathbb{E}[(X - \hat{X})^2]$ across both terms.

### PTQ Calibration vs. QAT Straight-Through Estimator (STE)

| Dimension | Post-Training Quantization (PTQ) | Quantization-Aware Training (QAT) |
|---|---|---|
| **Training Required** | No (calibration forward passes only, 128–1024 samples) | Yes (fine-tuning with fake-quantize nodes in graph) |
| **Calibration Method** | Min-Max, Percentile ($99.9\%$), Entropy (KL), or MSE grid search | Scale/weights co-adapt under task loss $\mathcal{L}$ |
| **Backward Pass** | N/A | **Straight-Through Estimator (STE):** $\frac{\partial \hat{x}}{\partial x} = \mathbf{1}_{x \in [x_{\min}, x_{\max}]}$ |
| **INT8 Accuracy** | $< 0.2\%$–$0.5\%$ drop on most CNN/Transformer models | Matches FP32/BF16 baseline |
| **INT4 Accuracy** | $1\%$–$3\%$ drop (needs per-group $g=128$, GPTQ/AWQ) | $< 0.5\%$ drop |

Because $\text{round}(\cdot)$ has zero derivative almost everywhere, QAT inserts fake-quantize round-trips in the forward pass ($\hat{w} = s(\text{clip}(\text{round}(w/s)+z) - z)$) and applies the **STE** in the backward pass: pass $\frac{\partial \mathcal{L}}{\partial \hat{w}}$ straight through to $w$ inside the unclipped range, and zero gradients on clipped weights so outliers do not keep drifting outward.

### Pruning: Unstructured vs. 2:4 N:M Sparsity vs. Structured

| Pruning Type | Constraint | Memory Savings | GPU Tensor Core Speedup | Recovery Method |
|---|---|---|---|---|
| **Unstructured Magnitude / Movement** | Individual weights $\|w_{ij}\| < \tau$ or $w_{ij}\nabla_{w_{ij}}\mathcal{L}$ | Compressed CSR/COO only | **0x** on standard dense Tensor Cores | Iterative Magnitude Pruning (IMP) + fine-tune |
| **2:4 N:M Structured Sparsity** | Exactly 2 zeros in every contiguous block of 4 weights | $50\%$ weights + 2-bit metadata per element | **Up to $2\times$** native hardware speedup (NVIDIA Ampere/Hopper) | Prune to 2:4 mask + short QAT/distillation fine-tune |
| **Structured Pruning** | Remove entire attention heads, FFN channels, conv filters, or layers | Directly shrinks dense weight matrices | **Immediate $1.3\times$–$3\times$** across CPU and GPU | Structured sensitivity ranking + distillation |

### ONNX & TensorRT Operator Fusion

Even with INT8 weights, eager frameworks launch separate GPU kernels for `MatMul`, `BiasAdd`, and `ReLU`/`GELU`—forcing intermediate activations out to HBM and back between kernels. Exporting to **ONNX** and compiling with **TensorRT** (or `torch.compile` / Inductor) performs **operator fusion**: fusing `Conv/MatMul + Bias + Activation (+ Quantize/Dequantize)` into a single GPU kernel that keeps intermediate values in on-chip SRAM/registers. In inference-bound serving, fusion + INT8 calibration routinely delivers greater latency gains than pruning alone.

---

## 3. Worked Numerical / Trace Example

Let us trace **symmetric vs. affine INT8 quantization** on a 4-element post-ReLU skewed activation vector $X = [0.00,\; 0.42,\; 1.15,\; 6.00]$, then show how **clipping** an outlier changes MSE.

**1. Symmetric INT8 ($b = 8$, $q \in [-127, 127]$, $z = 0$):**
- $\max(|X|) = 6.00 \implies s = \frac{6.00}{127} = \mathbf{0.047244}$.
- Notice that $q \in [-127, -1]$ (half the 8-bit integer space!) is completely wasted because all values are $\ge 0$.
- Quantize $x_1 = 0.42$: $q_1 = \text{round}(0.42 / 0.047244) = \text{round}(8.890) = \mathbf{9} \implies \hat{x}_1 = 9 \times 0.047244 = \mathbf{0.4252}$ (error $+0.0052$).
- Quantize $x_2 = 1.15$: $q_2 = \text{round}(1.15 / 0.047244) = \text{round}(24.342) = \mathbf{24} \implies \hat{x}_2 = 24 \times 0.047244 = \mathbf{1.1339}$ (error $-0.0161$).
- Total squared error: $0^2 + 0.0052^2 + (-0.0161)^2 + 0^2 = 0.000286 \implies \text{MSE} = \mathbf{7.16 \times 10^{-5}}$.

**2. Affine UINT8 ($b = 8$, $q \in [0, 255]$):**
- $x_{\min} = 0.00$, $x_{\max} = 6.00 \implies s = \frac{6.00 - 0.00}{255} = \mathbf{0.023529}$, $z = \text{round}(-0.0 / s) = \mathbf{0}$.
- All 256 integer levels now span $[0, 6.00]$—cutting the step size $s$ in half!
- Quantize $x_1 = 0.42$: $q_1 = \text{round}(0.42 / 0.023529) = \text{round}(17.85) = \mathbf{18} \implies \hat{x}_1 = 18 \times 0.023529 = \mathbf{0.4235}$ (error $+0.0035$).
- Quantize $x_2 = 1.15$: $q_2 = \text{round}(1.15 / 0.023529) = \text{round}(48.875) = \mathbf{49} \implies \hat{x}_2 = 49 \times 0.023529 = \mathbf{1.1529}$ (error $+0.0029$).
- Total squared error: $0^2 + 0.0035^2 + 0.0029^2 + 0^2 = 2.07 \times 10^{-5} \implies \text{MSE} = \mathbf{5.17 \times 10^{-6}}$ (**$13.8\times$ lower MSE** than symmetric on the exact same 8-bit budget).

**3. Why naive clipping hurts if over-applied:**
Suppose we instead clip affine UINT8 at $\alpha = 5.0$ ($s = 5.0/255 = 0.019608$): rounding errors on $0.42$ and $1.15$ shrink slightly, but $x_3 = 6.00$ clips to $5.00$, adding $(6.00 - 5.00)^2 = 1.00$ squared error ($\text{MSE} \approx 0.25$—$48{,}000\times$ worse!). Clipping only reduces total MSE when the tensor has a dense cluster plus a rare isolated spike where rounding savings across thousands of normal values outweigh the clipped tail.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np


def quantize_affine_uint8(x: np.ndarray, clip_max: float | None = None) -> tuple[np.ndarray, float, int]:
    """Uniform affine uint8 quantization ensuring 0.0 is exactly representable."""
    arr = x.astype(np.float32)
    x_min = float(min(0.0, float(arr.min())))
    raw_max = float(arr.max())
    x_max = float(max(0.0, clip_max if clip_max is not None else raw_max))
    scale = max(x_max - x_min, 1e-8) / 255.0
    zero_point = int(np.clip(round(-x_min / scale), 0, 255))
    q = np.clip(np.round(arr / scale) + zero_point, 0, 255).astype(np.uint8)
    return q, scale, zero_point


def dequantize_affine_uint8(q: np.ndarray, scale: float, zero_point: int) -> np.ndarray:
    return (q.astype(np.float32) - float(zero_point)) * scale


def quantize_symmetric_int8(x: np.ndarray) -> tuple[np.ndarray, float]:
    """Symmetric signed int8 quantization on [-127, 127] with zero_point = 0."""
    arr = x.astype(np.float32)
    max_abs = max(float(np.abs(arr).max()), 1e-8)
    scale = max_abs / 127.0
    q = np.clip(np.round(arr / scale), -127, 127).astype(np.int8)
    return q, scale


def apply_2_4_sparsity_mask(weights: np.ndarray) -> np.ndarray:
    """Enforce NVIDIA 2:4 structured sparsity (2 zeros per contiguous group of 4)."""
    if weights.shape[-1] % 4 != 0:
        raise ValueError("Last dimension must be divisible by 4 for 2:4 sparsity")
    orig_shape = weights.shape
    blocks = weights.reshape(-1, 4)
    # Keep top-2 magnitudes in each 4-element block
    top2_idx = np.argsort(np.abs(blocks), axis=1)[:, -2:]
    mask = np.zeros_like(blocks, dtype=np.float32)
    row_idx = np.arange(blocks.shape[0])[:, None]
    mask[row_idx, top2_idx] = 1.0
    return (blocks * mask).reshape(orig_shape)


def calibrate_best_clip_mse(x: np.ndarray, percentiles: tuple[float, ...] = (100.0, 99.9, 99.5, 99.0)) -> float:
    """Select the clipping upper bound minimizing reconstruction MSE on calibration data."""
    best_p, best_mse = 100.0, float("inf")
    for p in percentiles:
        cmax = float(np.percentile(x, p))
        q, scale, zp = quantize_affine_uint8(x, clip_max=cmax)
        recon = dequantize_affine_uint8(q, scale, zp)
        mse = float(np.mean((x - recon) ** 2))
        if mse < best_mse:
            best_p, best_mse = p, mse
    return best_p


if __name__ == "__main__":
    sample = np.array([0.0, 0.42, 1.15, 6.0], dtype=np.float32)
    q_sym, s_sym = quantize_symmetric_int8(sample)
    mse_sym = float(np.mean((sample - q_sym.astype(np.float32) * s_sym) ** 2))
    q_aff, s_aff, zp_aff = quantize_affine_uint8(sample)
    mse_aff = float(np.mean((sample - dequantize_affine_uint8(q_aff, s_aff, zp_aff)) ** 2))
    print(f"Sym INT8 MSE={mse_sym:.2e} | Affine UINT8 MSE={mse_aff:.2e}")

    w = np.array([[0.9, -0.1, 0.2, -0.8], [0.05, 0.7, -0.6, 0.02]], dtype=np.float32)
    print("2:4 pruned weights:\n", apply_2_4_sparsity_mask(w))
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Calibration data mismatch** | INT8/INT4 model passes offline English benchmarks, fails on live code/JSON traffic | Activation scales/outliers calibrated on non-representative data | Calibrate on a stratified traffic sample matching live domains and sequence lengths |
| **Symmetric quantization on ReLU activations** | Half the integer bins go unused; accuracy drops even at 8-bit | Signed $[-127, 127]$ wastes negative bins on non-negative tensors | Use **affine (asymmetric)** quantization for activations and symmetric per-channel for weights |
| **Unstructured pruning illusion** | 80% fewer nonzero parameters, identical serving latency | Standard GPU Tensor Cores execute dense tile GEMMs regardless of scattered zeros | Switch to **2:4 structured sparsity** (Ampere+) or **structured pruning** (heads/channels) |
| **Zero-point overflow in `int8`** | Negative or wrapped zero-point breaks dequantization | Storing unsigned range zero-point $[0, 255]$ inside signed `np.int8` (`[-128, 127]`) | Store unsigned zero-points in `uint8` or `int32` and use `uint8` quantized tensors |
| **Missing operator fusion** | INT8 model is slower than FP16 at small batch sizes | Separate dequantize/quantize kernels saturate CUDA cores and HBM bandwidth | Export to **ONNX + TensorRT** (or `torch.compile`) to fuse Q/DQ with MatMul + activation |

**What breaks first in practice:** **ignoring activation outliers and per-channel scale granularity.** Per-tensor quantization collapses on models with even 1% outlier channels (common in Transformers and Depthwise Separable Convs). Moving weights to **per-channel** (or per-group $g=128$) and calibrating activation clipping with percentile/MSE search before jumping to QAT solves most INT8 regressions in minutes.

---

## 6. Interview Angles

### [Easy] Why does unstructured pruning rarely speed up GPU inference, and how do 2:4 sparsity and structured pruning solve this?
GPU Tensor Cores execute dense $16 \times 16$ matrix tiles in hardware; skipping arbitrary zero entries requires irregular index decoding and causes warp divergence, so 70% unstructured sparsity often runs at the same wall-clock speed as a dense model (or slower). **2:4 structured sparsity** restricts every 4 contiguous weights to contain at most 2 non-zeros, allowing Ampere/Hopper Sparse Tensor Cores to pack weights 2:1 with a tiny 2-bit index mask and run at up to **$2\times$ math throughput**. **Structured pruning** removes whole channels, attention heads, or layers, shrinking the dense matrix dimensions directly for hardware-agnostic speedups.

**Cross-questions to expect:**
- *When can unstructured pruning actually help latency?* — On CPUs or custom sparse accelerators (e.g., Neural Magic / DeepSparse) where cache residency and SIMD skipping of sparse blocks translate into speedup.
- *What happens if you apply 2:4 pruning post-training without fine-tuning?* — Dropping 50% of every 4-element group sharply hurts accuracy; a brief recovery fine-tune (often with distillation) restores near-baseline quality.

**Trap:** Equating FLOP/parameter reduction on paper with wall-clock latency reduction on a GPU.

### [Medium] Compare PTQ and QAT, and explain how the Straight-Through Estimator (STE) enables gradient flow through rounding.
**PTQ** quantizes frozen weights using a small calibration set (minutes, no backprop), working cleanly at FP8/INT8 and with Hessian/activation-aware compensation (GPTQ/AWQ) at INT4. **QAT** inserts fake-quantize operations into the training graph so weights adapt to rounding noise during fine-tuning, recovering accuracy when 4-bit or sub-4-bit PTQ fails. Because $\text{round}(u)$ has zero gradient almost everywhere, backprop dies at the quantizer. **STE** replaces $\frac{\partial \text{round}(u)}{\partial u}$ with $1$ inside the clipping interval $[q_{\min}, q_{\max}]$ and $0$ outside it, letting gradients update the underlying FP32 master weights while ignoring clipped outliers.

**Cross-questions to expect:**
- *Why keep FP32 master weights during QAT instead of updating INT8 weights directly?* — Gradient updates ($10^{-4}$) are smaller than the INT8 step size $s$, so updates to integer weights would round back to zero and stall learning.
- *If STE passes gradients straight through, why zero gradients outside the clip bounds?* — Clipped values do not change the forward output when nudged slightly inside the saturated region; zeroing their gradient prevents unbounded weight growth.

**Trap:** Thinking STE is an exact derivative—it is a biased gradient surrogate that works because small weight updates shift the expectation of quantized transitions smoothly.

### [Hard] Your team quantized a 7B model to INT8/INT4 and exported to ONNX, but p99 latency on GPU actually *increased* at batch size 64. Diagnose why.
Three interacting hardware bottlenecks cause this: (1) **Bandwidth vs. Compute crossover:** At batch $= 1$, decode is memory-bandwidth-bound so smaller weights win; at batch $= 64$, GEMMs turn compute-bound, and if the runtime uses **weight-only quantization** (W4A16/W8A16) without native INT4/INT8 Tensor Core support, CUDA cores must execute slow bit-unpacking and dequantization into FP16 before FP16 Tensor Cores run—adding ALU overhead on top of the FP16 compute ceiling. (2) **Unfused Quantize/Dequantize (Q/DQ) nodes:** Naive ONNX export leaves standalone Q/DQ kernels between layers, doubling HBM memory traffic. (3) **Hardware mismatch:** Using symmetric/asymmetric schemes unsupported by the target GPU's TensorRT INT8/FP8 kernels forces fallback to slow generic CUDA kernels. Fix: profile with Nsight Systems, switch to native TensorRT **W8A8 / FP8** fused engines for high-batch compute regimes, and match quantization scheme to hardware Tensor Core support.

**Cross-questions to expect:**
- *How would you verify whether dequantization ALU overhead or kernel launch overhead is the culprit?* — Inspect Nsight Systems / PyTorch Profiler traces: high CUDA core occupancy on `dequantize` kernels points to weight-only unpacking overhead; tiny gaps across many micro-kernels point to unfused Q/DQ launch overhead.
- *Where do SmoothQuant and AWQ fit in?* — SmoothQuant migrates activation outliers into weights so *both* weights and activations fit INT8 (`W8A8` Tensor Core compute); AWQ protects salient weight channels for low-batch bandwidth-bound `W4A16`.

**Trap:** Assuming "fewer bits = always faster" regardless of batch size and Tensor Core vs. CUDA Core execution paths.

---

## 7. Takeaways & Connections

- **Match quantization to tensor skewness and hardware:** Symmetric per-channel INT8 for weights, affine UINT8 (or SmoothQuant/FP8) for skewed activations, and native Tensor Core types for compute-bound high-batch serving.
- **Minimize rounding + clipping MSE** on representative production calibration data; never calibrate on synthetic noise or single-domain text when traffic is multi-domain.
- **Sparsity needs hardware alignment:** Only 2:4 N:M sparsity or structured head/channel pruning yields reliable GPU speedups; pair with ONNX/TensorRT operator fusion.
- **LLM quantization deep-dive (GPTQ, AWQ, SmoothQuant, FP8, GGUF):** See [`../../ai-engineering/12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md`](../../ai-engineering/12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md).
- **Previous / Next:** [01 — Model Compression & Distillation](01-model-compression-and-distillation.md) · [03 — Cost Optimization & FinOps](03-cost-optimization-and-finops.md).
