---
module: "12 — Inference Serving & AI Infra"
topic: "Model Compression"
subtopic: "Quantization & Pruning"
prerequisites: ["Inference Physics (Prefill, Decode & Roofline)"]
difficulty: "intermediate"
tags: ["quantization", "gptq", "awq", "smoothquant", "fp8", "gguf", "qat", "ste", "pruning"]
status: "unread"
---
# Quantization & Model Compression

```mermaid
flowchart TD
    START["Target Model & Serving Profile"] --> HW{"GPU Type & Batch Regime?"}
    HW -->|"H100 / H200 / B200 (High Batch or Quality-Strict)"| FP8["FP8 E4M3 Weights + KV Cache (Native Tensor Cores)"]
    HW -->|"A100 / L40S (Compute-Bound High Batch)"| W8A8["SmoothQuant W8A8 (INT8 Tensor Cores)"]
    HW -->|"Low-Batch Bandwidth-Bound or VRAM-Capped"| W4{"Calibration Data Representative?"}
    W4 -->|"Yes (In-Domain)"| AWQ["W4A16 Per-Group g=128 (AWQ or GPTQ)"]
    W4 -->|"No / Severe Accuracy Drop"| QAT["QAT with Straight-Through Estimator (STE)"]
    HW -->|"CPU / Apple Silicon / Edge"| GGUF["GGUF k-quants (e.g. Q4_K_M)"]
    START -->|"Need Smaller Dense Architecture"| STRUCT["Structured Pruning + Knowledge Distillation"]
```

## 1. The Problem & Intuition

Training requires high precision (FP32 master weights, BF16 forward/backward) so millions of tiny gradient updates accumulate cleanly without rounding to zero. Inference is a single forward pass: small numerical rounding errors do not accumulate across gradient steps. Meanwhile, decode is **memory-bandwidth-bound**: a 70B BF16 model consumes **140 GB** of weights and must be read entirely from HBM for every decode iteration.

Compressing weights (and KV caches) from 16 bits down to 8 or 4 bits shrinks memory capacity by $2\text{–}4\times$ (fitting 70B onto fewer GPUs) and halves or quarters weight HBM traffic. However, **two hardware and numerical realities** govern whether compression actually speeds up serving:

1. **CUDA Cores vs. Tensor Cores:** A GPU has two kinds of math engines. **CUDA Cores** are general-purpose scalar/vector ALUs that execute 1 operation per thread per clock (bit-unpacking, scaling, softmax, RMSNorm). **Tensor Cores** are specialized **systolic matrix-multiply engines** executing dense `16×16` tiles in one cycle—delivering **$10\text{–}15\times$ higher FLOP/s** than CUDA Cores, *only* when both inputs match native hardware types (`BF16/FP16`, `INT8` on Ampere/Ada, `FP8` on Hopper/Blackwell, `FP4` on Blackwell). Consequently, `W4A16` cannot run directly on H100 Tensor Cores: CUDA Cores must first unpack 4-bit weights into FP16 registers before executing FP16 Tensor Core matmuls—helping low-batch decode (bandwidth-bound) while adding ALU overhead at high batch (compute-bound).
2. **Activation Outlier Channels:** LLMs defeat naive uniform quantization because systematically large **activation outlier channels** ($10\text{–}100\times$ larger than typical channels) blow up quantization scales, crushing tiny critical weights to zero unless outliers are isolated, smoothed, or protected by per-group scaling.

---

## 2. First-Principles Mechanics & Math

### Uniform Affine Quantization

Mapping a floating-point tensor $X \in \mathbb{R}$ onto $b$-bit integers $q \in [q_{\min}, q_{\max}]$ uses a **scale** $s \in \mathbb{R}^+$ and integer **zero-point** $z$:

$$q = \text{clip}\left(\text{round}\left(\frac{X}{s}\right) + z,\; q_{\min},\; q_{\max}\right), \qquad \hat{X} = s \cdot (q - z)$$

- **Symmetric Quantization** ($z = 0$, signed grid $q \in [-(2^{b-1}-1),\; 2^{b-1}-1]$):
  $$s = \frac{\max(|X|)}{2^{b-1} - 1}$$
  Simpler kernels (no zero-point cross-term in matrix multiply: $\hat{X}\hat{W} = s_x s_w (q_x q_w)$); ideal when weights are centered around $0$.
- **Asymmetric Quantization** (unsigned grid $q \in [0,\; 2^b - 1]$):
  $$s = \frac{\max(X) - \min(X)}{2^b - 1}, \qquad z = \text{round}\left(-\frac{\min(X)}{s}\right)$$
  Fully utilizes all $2^b$ levels for skewed distributions (e.g., post-ReLU/GELU activations or skewed weight groups), at a slight kernel cost for subtracting $z$.
- **Rounding Error Bound:** Assuming no clipping, $|\epsilon| = |X - \hat{X}| \le \frac{s}{2}$.

#### Granularity & Metadata Overhead
| Granularity | Shared Scale Scope | Accuracy at 4-bit | Storage Overhead ($b=4, g=128$) |
|---|---|---|---|
| **Per-tensor** | Entire matrix $W$ | Poor (single outlier wrecks matrix) | $\sim 0\%$ |
| **Per-channel (row)** | Each output neuron row | Moderate | $<0.1\%$ |
| **Per-group ($g = 128$)** | Every 128 contiguous weights along `in_features` | **Sweet spot** (2–5× lower error) | $16\text{b scale} + 4\text{b zero}$ per $128 \implies \frac{20}{128} = 0.156\text{ bpw}$ (~3.9%) |

### PTQ vs. QAT (Straight-Through Estimator)
- **Post-Training Quantization (PTQ):** Quantizes a frozen checkpoint using a small calibration set (128–512 representative sequences) in minutes to an hour.
- **Quantization-Aware Training (QAT):** Inserts fake-quantize round-trips ($\hat{W} = \text{dequant}(\text{quant}(W))$) during fine-tuning so weights adapt to quantization noise. Because $\frac{\partial \text{round}(u)}{\partial u} = 0$ almost everywhere, QAT uses the **Straight-Through Estimator (STE)** in the backward pass:
  $$\frac{\partial \mathcal{L}}{\partial W} \approx \frac{\partial \mathcal{L}}{\partial \hat{W}} \cdot \mathbf{1}_{\,q_{\min} \le \frac{W}{s}+z \le q_{\max}}$$
  Use PTQ by default (especially at 8-bit or 4-bit AWQ/GPTQ); reach for QAT only when 4-bit or sub-4-bit PTQ fails strict task evals and training budget exists.

### LLM PTQ Methods Compared

1. **RTN (Round-to-Nearest):** Data-free naive rounding per group. Instant, zero calibration dependence, but degrades noticeably at 4-bit and below.
2. **GPTQ (Frantar et al., 2022):** Solves layer-wise output reconstruction using a second-order Hessian approximation $H = 2 X X^T + \lambda I$ on calibration activations $X$:
   $$\min_{W_q} \|W X - W_q X\|_F^2$$
   Quantizes columns sequentially; after quantizing column $j$ with error $e_j = w_j - q(w_j)$, updates unquantized remaining columns to compensate:
   $$W_{:, j+1:} \leftarrow W_{:, j+1:} - \frac{e_j}{[H^{-1}]_{jj}} H^{-1}_{j, j+1:}$$
3. **AWQ (Activation-Aware Weight Quantization, Lin et al., 2023):** Observes that protecting the tiny fraction (~0.1–1%) of weights paired with **large-magnitude activations** preserves model output far better than treating all weights equally. Scales salient weight channels up by $s_j > 1$ before quantizing and scales activations down identically:
   $$Y = \left(X \cdot \text{diag}(\mathbf{s})^{-1}\right) \left(W \cdot \text{diag}(\mathbf{s})\right)$$
   Optimal per-channel scale vector $\mathbf{s}^*$ minimizes $\|Q(W \cdot \text{diag}(\mathbf{s})) (X \cdot \text{diag}(\mathbf{s})^{-1}) - WX\|_F^2$ via fast grid search. Avoids Hessian inversion, runs ~3× faster than GPTQ, and generalizes better across domains.
4. **SmoothQuant (W8A8, Xiao et al., 2023):** Enables **INT8 compute speedup** (quantizing *both* weights and activations) by migrating extreme activation outliers into smoother weight matrices via migration strength $\alpha \in [0, 1]$ (typically $\alpha = 0.5$):
   $$s_j = \frac{\max(|X_j|)^\alpha}{\max(|W_j|)^{1-\alpha}}, \qquad \hat{X} = X \cdot \text{diag}(\mathbf{s})^{-1}, \quad \hat{W} = \text{diag}(\mathbf{s}) \cdot W$$
5. **FP8 (`E4M3` / `E5M2`) & NVFP4:** Hopper/Blackwell native Tensor Core formats. `E4M3` (1 sign, 4 exponent, 3 mantissa bits) captures wide dynamic ranges naturally without group zero-points, delivering near-BF16 accuracy, $2\times$ memory reduction, and **$2\times$ native FLOPs** on H100/H200/B200. (Blackwell `FP4` adds native 4-bit block-scaled Tensor Cores.)
6. **GGUF k-quants (`llama.cpp`):** Packs weights into 256-element super-blocks of eight 32-element sub-blocks whose scales themselves are 6-bit quantized. Mixed-precision variants like **`Q4_K_M`** assign 6-bit precision to sensitive layers (`attn_v`, `ffn_down` / `output`) and 4-bit elsewhere ($\sim 4.85$ bits/param average), optimized for CPU/Apple Silicon SIMD.

### Calibration Drift
Any data-dependent quantizer (GPTQ, AWQ, SmoothQuant) tunes parameters to calibration activations $X_{\text{cal}}$. If you calibrate on English web prose and serve Python code, multilingual text, or tool-calling JSON, the Hessian compensation or channel scales can fit the wrong activation outliers—sometimes degrading accuracy **below data-free RTN**. Always calibrate on a stratified mix matching production traffic.

### Pruning: Unstructured vs. Structured
- **Unstructured Pruning:** Zeroes individual weights ($|w_{ij}| < \tau$, iterative magnitude pruning, or movement pruning $w_{ij} \cdot \nabla_{w_{ij}}\mathcal{L}$). Produces irregular sparse matrices that achieve **zero wall-clock speedup on standard GPU Tensor Cores** (which operate on dense tiles)—only **2:4 structured sparsity** (exactly 2 zeros per 4 elements) unlocks $2\times$ Ampere/Hopper sparse Tensor Core speedups.
- **Structured Pruning:** Removes entire attention heads, FFN channels, or transformer blocks—physically shrinking dense weight matrices for immediate hardware-agnostic speedups, typically paired with short knowledge distillation recovery.

---

## 3. Worked Numerical Example

### Example 1: Why Outliers Break Per-Tensor Quantization & How SmoothQuant Fixes W8A8
Consider channel $j = 3$ with activation outlier $x_3 = 18.0$ and tiny weight $w_3 = 0.10$, alongside normal channels $x_{0..2} \approx 0.20, w_{0..2} \approx 0.40$.

1. **Before Smoothing (4-bit symmetric illustration, $q \in [-7, 7]$):**
   - Activation scale $s_x = 18.0 / 7 = 2.571 \implies$ normal activations $0.20$ round to $\text{round}(0.20 / 2.571) = \mathbf{0}$ (completely erased!).
2. **SmoothQuant ($\alpha = 0.5$):**
   $$s_3 = \frac{\max(|X_3|)^{0.5}}{\max(|W_3|)^{0.5}} = \frac{\sqrt{18.0}}{\sqrt{0.10}} = \sqrt{180} \approx \mathbf{13.42}$$
   - Transformed activation: $x_3' = 18.0 / 13.42 = \mathbf{1.34}$ (outlier shrunk $13.4\times$!).
   - Transformed weight: $w_3' = 0.10 \times 13.42 = \mathbf{1.34}$ (product $x_3' w_3' = 1.80$ unchanged!).
   - Both tensors now share balanced dynamic ranges ($\sim 0.2\text{–}1.34$), preserving normal channels cleanly at INT8.

### Example 2: 70B Precision, Memory & W4A16 vs. W8A8 Crossover
| Format (Llama-3 70B) | Effective Bits/Param | Weight Footprint | Single-GPU A100 80GB? | Batch = 1 Decode Speedup vs BF16 | Batch = 128 Compute Ceiling (A100) |
|---|---|---|---|---|---|
| **BF16** | 16.0 bpw | 140.0 GB | No (TP $\ge 2$) | 1.0× | 312 TFLOPS |
| **FP8 (`E4M3`)** | 8.0 bpw | 70.0 GB | Tight (0 KV room; H100 native) | ~1.9× (H100) | **1,979 TFLOPS (H100)** |
| **W8A8 (SmoothQuant)** | 8.0 bpw | 70.0 GB | Tight | ~1.8× | **624 TOPS (INT8 Tensor Core)** |
| **W4A16 AWQ ($g=128$)** | ~4.16 bpw | **36.4 GB** | **Yes (~35 GB KV free)** | **~2.5–3.2×** | **312 TFLOPS + dequant ALU overhead!** |
| **GGUF `Q4_K_M`** | ~4.85 bpw | 42.4 GB | CPU / Mac / local GPU | CPU-bound | N/A |

Notice the **crossover trap**: at $B=1$, W4A16 beats W8A8 because weight reads drop from 70 GB to 36.4 GB; at $B=128$ (compute-bound), W4A16 must unpack 4-bit to FP16 on CUDA cores and hits the **312 TFLOPS FP16 ceiling**, making W8A8 (624 TOPS) or Hopper FP8 **faster** in high-throughput production!

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


def quantize_per_group(w: torch.Tensor, bits: int = 4, group_size: int = 128, symmetric: bool = True):
    """Uniform affine per-group quantization (bits in 2..8) for [out_features, in_features] weights."""
    assert 2 <= bits <= 8, "Supported bit widths for int8/uint8 packing are 2..8"
    out_f, in_f = w.shape
    assert in_f % group_size == 0
    w_g = w.view(out_f, in_f // group_size, group_size).float()

    if symmetric:
        qmax = (1 << (bits - 1)) - 1  # 127 for int8, 7 for int4 (symmetric [-qmax, qmax])
        scale = w_g.abs().amax(dim=-1, keepdim=True).clamp(min=1e-8) / qmax
        q = torch.round(w_g / scale).clamp(-qmax, qmax).to(torch.int8)
        zp = torch.zeros_like(scale, dtype=torch.uint8)
    else:
        qmax = (1 << bits) - 1  # 255 for uint8, 15 for uint4
        # Include 0 in [w_min, w_max] so 0 is exactly representable and zp in [0, qmax]
        w_min = w_g.amin(dim=-1, keepdim=True).clamp(max=0.0)
        w_max = w_g.amax(dim=-1, keepdim=True).clamp(min=0.0)
        scale = (w_max - w_min).clamp(min=1e-8) / qmax
        zp_f = torch.round(-w_min / scale).clamp(0, qmax)
        q = torch.round(w_g / scale + zp_f).clamp(0, qmax).to(torch.uint8)
        zp = zp_f.to(torch.uint8)  # uint8 prevents int8 wraparound when bits=8 and zp > 127

    return q.view(out_f, in_f), scale.squeeze(-1), zp.squeeze(-1)


def dequantize_per_group(q: torch.Tensor, scale: torch.Tensor, zp: torch.Tensor, group_size: int = 128):
    out_f, in_f = q.shape
    q_g = q.view(out_f, in_f // group_size, group_size).float()
    return ((q_g - zp.unsqueeze(-1).float()) * scale.unsqueeze(-1)).view(out_f, in_f)


class STEQuantize(torch.autograd.Function):
    """Straight-Through Estimator for Quantization-Aware Training (QAT)."""
    @staticmethod
    def forward(ctx, x: torch.Tensor, scale: torch.Tensor, qmax: int):
        ctx.save_for_backward(x, scale)
        ctx.qmax = qmax
        q = torch.round(x / scale).clamp(-qmax, qmax)
        return q * scale

    @staticmethod
    def backward(ctx, grad_output: torch.Tensor):
        x, scale = ctx.saved_tensors
        mask = (x.abs() <= ctx.qmax * scale).to(grad_output.dtype)
        return grad_output * mask, None, None  # STE zeroes out clipped gradients


class QATLinear(nn.Module):
    def __init__(self, in_f: int, out_f: int, bits: int = 4):
        super().__init__()
        self.weight = nn.Parameter(torch.randn(out_f, in_f) * 0.02)
        self.qmax = (1 << (bits - 1)) - 1

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        scale = self.weight.detach().abs().max() / self.qmax
        w_q = STEQuantize.apply(self.weight, scale.clamp(min=1e-8), self.qmax)
        return F.linear(x, w_q)
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Mechanism | Silent Production Impact | Fix |
|---|---|---|---|
| **Calibration Drift** | GPTQ Hessian / AWQ scales overfit to narrow calibration data (e.g. English web text) | Out-of-domain code, SQL, or multilingual prompts suffer worse accuracy than data-free RTN | Calibrate on a representative multi-domain sample of actual production prompts |
| **Hidden Reasoning / Needle Collapse** | Benchmark averages (MMLU $-0.5\%$) hide severe error compounding on sensitive tasks | Multi-step CoT math, JSON tool calling, and long-context needle retrieval fail disproportionately | Eval quantized checkpoints on **your production agent/tool/CoT tasks**, never MMLU alone |
| **W4A16 Slowdown at High Batch** | High concurrency hits compute ceiling; INT4->FP16 unpack overhead lowers throughput | Worse P99 TPOT / tok/s than FP8 or W8A8 above $B \approx 32\text{–}64$ | Use **FP8** on H100/B200 or **SmoothQuant W8A8** on A100 for high-batch clusters |
| **KV Cache Quantization Tail Loss** | Quantizing KV cache adds noise to *every* attended past token | Near-lossless at 2K tokens, noticeable retrieval drop at 32K–128K contexts | Prefer FP8 KV over INT4 KV; validate on long-context needle-in-a-haystack evals |
| **Unstructured Pruning No-Op** | Arbitrary 50% zero masks still execute dense GEMMs on GPU | Memory and latency remain 1.0× despite "50% fewer params" | Use **structured pruning** (+ distillation) or **2:4 sparse Tensor Core** kernels |

---

## 6. Interview Angles

### Q1 (Easy): Why is per-group quantization ($g=128$) preferred over per-tensor for 4-bit LLM weights, and why doesn't unstructured pruning speed up GPU inference?
**Answer:**
Per-tensor quantization assigns one global scale $s = \max(|W|)/(2^{b-1}-1)$ to an entire matrix; a handful of large-magnitude weights forces $s$ up, crushing smaller weights into zero or a few discrete bins. **Per-group ($g=128$)** computes an independent scale per 128 contiguous weights, reducing rounding error by $2\text{–}5\times$ while adding only $\sim 0.15\text{ bpw}$ ($\sim 4\%$) scale overhead.
**Unstructured pruning** zeroes scattered individual weights, leaving dense row/column dimensions intact. Standard GPU Tensor Cores execute dense warp matrix tiles (`16×16`), so irregular zeros still require fetching and multiplying zeros unless constrained to hardware **2:4 structured sparsity** or replaced with **structured pruning** (dropping entire heads/channels/layers).

**Cross-questions to expect:**
- *Why not go all the way to $g=8$ for even higher accuracy?* -> Scale metadata explodes: storing 16-bit scale + 4-bit zero per 8 weights adds $2.5$ bits per weight ($6.5$ bpw total), erasing 4-bit memory savings and slowing dequantization.
- *If you prune 30% of attention heads via structured pruning and accuracy drops, what's the cheapest recovery step?* -> Run short **knowledge distillation** using the unpruned dense model as teacher rather than standard cross-entropy alone.

**Trap:** Reporting parameter count reduction from unstructured magnitude pruning as a serving speedup—on standard dense GEMMs, irregular sparsity saves **zero** latency and **zero** HBM without specialized sparse storage and kernels.

---

### Q2 (Medium): Compare W4A16 (AWQ/GPTQ), W8A8 (SmoothQuant), and FP8 for serving a 70B model on A100 vs. H100 GPUs. When is INT4 actually *slower* than FP8 or W8A8?
**Answer:**
- **W4A16 (~36.4 GB):** Compresses weights to 4 bits and unpacks to FP16 right before matrix multiply. Ideal for fitting 70B onto **1× A100 80GB** or accelerating **low-batch ($B=1\text{–}16$), memory-bandwidth-bound** decode.
- **W8A8 SmoothQuant (~70 GB):** Migrates activation outliers into weights so both run on **INT8 Tensor Cores** (624 TOPS on A100—$2\times$ FP16 FLOPs). Ideal for high-batch compute-bound serving on A100/L40S where HBM capacity permits 70 GB weights (or TP=2).
- **FP8 (`E4M3`, ~70 GB):** Hardware-native on **H100/H200/B200** ($2\times$ FLOPs + $2\times$ memory savings over BF16) with near-zero quality loss and zero activation-smoothing fragility.

**When INT4 is slower:** At **large batch sizes** ($B \ge 32\text{–}64$) or during **long prefills**, the workload shifts from bandwidth-bound to **compute-bound**. W4A16 gains zero Tensor Core FLOP speedup (still executes FP16 matmuls) while paying extra CUDA ALU instructions to dequantize 4-bit weights into FP16 registers every step—so W8A8 or Hopper FP8 outpaces W4A16 in aggregate tokens/sec.

**Cross-questions to expect:**
- *How do AWQ/GPTQ handle the fact that KV cache stays in FP16 while weights are INT4?* -> At long contexts and high batch, unquantized KV HBM reads exceed the 36 GB weight reads, capping W4A16 decode speedup unless paired with FP8/INT8 KV quantization.
- *Why does SmoothQuant struggle more at 4-bit (W4A4) than at 8-bit (W8A8)?* -> Migrating activation outliers into weights makes weights *harder* to quantize; at 8 bits weights absorb the extra range easily, whereas at 4 bits both weights and activations clip/distort severely (requiring rotation-based methods like QuaRot/SpinQuant).

**Trap:** Choosing quantization solely by weight GB footprint ("36 GB fits on one GPU so it's fastest"). Capacity drives **minimum GPU count**, while batch regime and Tensor Core precision determine **tokens/sec/dollar**.

---

### Q3 (Hard): Contrast GPTQ and AWQ mathematically, explain how calibration drift happens, and discuss what aggregate benchmark metrics hide about quantized models.
**Answer:**
- **GPTQ** solves column-by-column squared output reconstruction $\min_{W_q} \|WX - W_q X\|_F^2$, inverting the calibration Hessian $H = 2 X X^T + \lambda I$ and updating later columns to compensate for quantization error in earlier columns.
- **AWQ** leaves weights unadjusted across columns and instead searches for per-channel scales $\mathbf{s}$ that amplify the ~0.1–1% **salient weight channels** (identified by large activation norms $X$), shrinking their relative rounding error before quantizing while dividing $X$ by $\mathbf{s}$ identically. AWQ runs much faster (no Hessian inversions) and avoids sequential error buildup in trailing columns.
- **Calibration Drift:** GPTQ's Hessian compensation mathematically optimizes reconstruction specifically for calibration matrix $X_{\text{cal}}$. Serving a shifted domain (e.g., calibrated on English prose, serving code/Japanese/JSON) means $H^{-1}$ compensates along the wrong covariance directions—often performing worse than data-free RTN.
- **Hidden Quality Loss:** A $-0.5\%$ aggregate MMLU score conceals asymmetric tail damage on **multi-step reasoning (CoT), strict structured JSON/tool-calling syntax, low-resource languages, and long-context needle retrieval**, where small logit perturbations compound over long trajectories.

**Cross-questions to expect:**
- *If AWQ scales weights UP on salient channels, why doesn't that enlarge the group scale $s_{\text{group}}$ and hurt the remaining 127 weights in the same $g=128$ group?* -> It *does* slightly raise the group scale if unmitigated, which is precisely why AWQ's optimization balances protecting the salient channel against raising group error on non-salient weights via $\mathbf{s}^* = \arg\min_{\mathbf{s}} \|Q(W \text{diag}(\mathbf{s}))(\text{diag}(\mathbf{s})^{-1} X) - WX\|$ rather than blindly choosing huge $\mathbf{s}$.
- *When would you invest in QAT instead of AWQ/GPTQ?* -> When shipping a sub-4-bit (2–3 bit) edge model or a 4-bit agent model whose tool-use/reasoning evals drop unacceptably under PTQ and fine-tuning compute is available.

**Trap:** Claiming GPTQ or AWQ is strictly "lossless" because perplexity rises by only 0.1. Perplexity averages over easy filler tokens and misses brittle single-token errors in JSON schemas, function arguments, and math proofs.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Uniform affine quantization trades dynamic range against step size $\le s/2$; **per-group ($g=128$)** limits outlier blast radius for ~4% overhead.
  - **FP8** on Hopper/Blackwell and **SmoothQuant W8A8** on Ampere unlock real Tensor Core compute speedups; **W4A16 (AWQ/GPTQ)** targets VRAM capacity and low-batch bandwidth limits.
  - Calibration drift and silent reasoning/long-context collapse require **task-specific evals** rather than perplexity or MMLU averages.
- **Connections:**
  - Roofline physics showing why W4A16 saturates at high batch -> [Inference Physics (Prefill, Decode & Roofline)](./01-inference-physics-prefill-decode-and-roofline.md)
  - Combining 4-bit NF4 base quantization with adapters -> [LoRA, QLoRA & PEFT Mechanics](../11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)
  - Recovery after structured pruning -> [Knowledge Distillation & Model Merging](../11-fine-tuning-and-adaptation/05-knowledge-distillation-and-model-merging.md)
  - Evaluating quantized models before rollout -> [Eval-Driven Development](../14-evaluation-and-error-analysis/01-eval-driven-development.md)
