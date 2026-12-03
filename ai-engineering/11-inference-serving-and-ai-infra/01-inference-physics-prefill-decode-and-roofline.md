---
module: "Inference Optimization, Serving & AI Infrastructure"
topic: "Inference Physics"
subtopic: "Prefill, Decode & Roofline"
prerequisites: ["Self-Attention & Multi-Head Attention", "Memory-Efficient Attention & KV Cache"]
difficulty: "intermediate"
tags: ["inference-physics", "prefill", "decode", "roofline", "kv-cache", "ttft", "tpot"]
status: "unread"
---
# Inference Physics: Prefill, Decode & Roofline

```mermaid
flowchart LR
    REQ["Incoming Request (S prompt tokens)"] --> Q["Scheduler Queue (t_queue)"]
    Q --> PRE["Prefill Phase - Parallel S tokens (Compute-Bound)"]
    PRE --> KV["Write KV Cache to HBM"]
    PRE --> T1["Emit First Token (TTFT)"]
    T1 --> DEC["Decode Step - 1 Token/Seq (Bandwidth-Bound)"]
    KV --> DEC
    W["Load All Model Weights from HBM"] --> DEC
    DEC -->|"Append K_t, V_t & loop until EOS"| KV
    DEC -->|"L_out - 1 steps (TPOT each)"| OUT["Streamed Response (E2E Latency)"]
```

## 1. The Problem & Intuition

Training an LLM is a one-time capital cost where large global batches of full sequences run in parallel, keeping GPU Tensor Cores near 50–60% utilization. Serving that same model in production flips the physics completely. Every user prompt passes through **two asymmetric execution phases** that stress opposite hardware bottlenecks:

1. **Prefill (Prompt Processing):** All $S$ prompt tokens are processed simultaneously in a single forward pass. Because matrix multiplications reuse each weight across all $S$ tokens, prefill has high arithmetic intensity and is **compute-bound** — determining **Time to First Token (TTFT)**.
2. **Decode (Autoregressive Generation):** Output tokens are generated one at a time because token $t+1$ depends causally on token $t$. Each step executes a full forward pass across all layers for just **1 new token per sequence**. At small batch sizes, Tensor Cores finish the math almost instantaneously and sit idle waiting for gigabytes of weights and KV cache tensors to stream from High-Bandwidth Memory (HBM). Decode is **memory-bandwidth-bound** — determining **Time Per Output Token (TPOT)**.

Modern GPUs exhibit a widening **"Memory Wall"**: FLOP throughput scales far faster across generations than HBM bandwidth. On an NVIDIA H100 SXM (989 TFLOPS dense BF16 vs. 3.35 TB/s HBM3), the GPU executes nearly 300 floating-point operations in the time it takes to fetch a single byte from HBM. Before optimizing any serving stack, you must isolate which phase—and which resource ceiling (compute FLOPs, HBM bandwidth, or HBM capacity)—is binding.

---

## 2. First-Principles Mechanics & Math

### Latency & Throughput Metrics

- **Time to First Token (TTFT):** Delay from request arrival until the first generated token is emitted:
  $$\text{TTFT} = t_{\text{queue}} + t_{\text{prefill}}$$
- **Time Per Output Token (TPOT / Inter-Token Latency):** Average interval between consecutive generated tokens after the first:
  $$\text{TPOT} = t_{\text{queue\_decode}} + t_{\text{decode\_per\_token}}$$
- **End-to-End (E2E) Latency:** Total wall-clock time to generate $L_{\text{output}}$ tokens:
  $$\text{E2E Latency} = \text{TTFT} + (L_{\text{output}} - 1) \times \text{TPOT}$$
- **Throughput:** Aggregate output (or total) tokens produced per second per GPU, $\text{tok/s/GPU}$, or cost-normalized $\text{tok/s/\$}$.

### Tensor Shapes & Why the KV Cache Exists

Consider a decoder-only transformer with $L$ layers, $H_q$ query heads, $H_{kv}$ key/value heads (with $H_{kv} \le H_q$ under Grouped-Query Attention), head dimension $d_k$, and hidden dimension $d_{\text{model}} = H_q d_k$.

Without caching, generating token $t$ forces recomputing $K, V \in \mathbb{R}^{B \times H_{kv} \times t \times d_k}$ for all prior positions, costing $O(t^2)$ attention work across a generation. Because causal masks prevent future tokens from altering past keys and values, caching past $K, V$ per layer means step $t$ only computes:
- Query $Q_t \in \mathbb{R}^{B \times H_q \times 1 \times d_k}$
- New keys/values $K_t, V_t \in \mathbb{R}^{B \times H_{kv} \times 1 \times d_k}$, concatenated onto cached $K_{1:t-1}, V_{1:t-1}$
- Attention $\text{softmax}\left(\frac{Q_t K_{1:t}^T}{\sqrt{d_k}}\right) V_{1:t} \in \mathbb{R}^{B \times H_q \times 1 \times d_k}$

During prefill, kernels such as **FlashAttention** tile $Q, K, V \in \mathbb{R}^{B \times H \times S \times d_k}$ into on-chip SRAM (~192–256 KB per SM) with online softmax so the $O(S^2)$ attention score matrix is never written to HBM, dropping HBM attention traffic from $O(S^2)$ to $O(S)$ while keeping exact arithmetic.

### Roofline Model & Arithmetic Intensity ($\text{AI}$)

The **Roofline Model** classifies any kernel by comparing its **Arithmetic Intensity** ($\text{AI}$) against the hardware's **Ridge Point**:

$$\text{AI} = \frac{\text{Total FLOPs}}{\text{Total Bytes Transferred from HBM}}, \qquad \text{AI}_{\text{ridge}} = \frac{\text{Peak Compute (FLOP/s)}}{\text{Peak HBM Bandwidth (Bytes/s)}}$$

- If $\text{AI} < \text{AI}_{\text{ridge}}$, the kernel is **memory-bandwidth-bound** (attainable performance $= \text{AI} \times \text{BW}_{\text{HBM}}$).
- If $\text{AI} \ge \text{AI}_{\text{ridge}}$, the kernel is **compute-bound** (attainable performance $= \text{Peak FLOP/s}$).

For a linear projection $Y = XW$ ($X \in \mathbb{R}^{M \times K}$, $W \in \mathbb{R}^{K \times N}$), matrix multiplication requires $2MKN$ FLOPs and loads $K N \cdot b_w$ weight bytes (where $b_w$ is bytes per weight parameter, e.g., $2$ for BF16, $1$ for FP8). Summing across a dense transformer with $P$ non-embedding parameters:

1. **Prefill ($M = S$ prompt tokens, batch $= 1$):**
   $$\text{FLOPs}_{\text{prefill}} \approx 2 P S + 4 L S^2 d_{\text{model}}, \qquad \text{Bytes}_{\text{prefill}} \approx P \cdot b_w + O(S d_{\text{model}})$$
   Ignoring small activation transfers and the quadratic attention term at moderate $S$:
   $$\text{AI}_{\text{prefill}} \approx \frac{2 P S}{P \cdot b_w} = \frac{2 S}{b_w} \text{ ops/byte}$$
   - In **1-byte weights (FP8/INT8, $b_w = 1$)**: $\text{AI}_{\text{prefill}} \approx \mathbf{2S}\text{ ops/byte}$.
   - In **2-byte weights (BF16/FP16, $b_w = 2$)**: $\text{AI}_{\text{prefill}} \approx \mathbf{S}\text{ ops/byte}$.
   Once $S$ exceeds a few hundred tokens, $\text{AI}_{\text{prefill}} > \text{AI}_{\text{ridge}}$, placing prefill firmly in the compute-bound regime. (At extreme contexts $S > 32\text{K}$, the $4 L S^2 d_{\text{model}}$ attention FLOPs overtake linear projections.)

2. **Decode ($M = B$ active sequences, 1 token each, context length $S_{\text{ctx}}$):**
   All $B$ requests share the same weight matrices read once from HBM, plus each request reads its own KV cache:
   $$\text{FLOPs}_{\text{decode}} \approx 2 P B, \qquad \text{Bytes}_{\text{decode}} = P \cdot b_w + B \cdot S_{\text{ctx}} \cdot \text{KV\_bytes\_per\_token}$$
   When weights dominate byte traffic ($P \cdot b_w \gg M_{\text{KV}}$):
   $$\text{AI}_{\text{decode}} \approx \frac{2 P B}{P \cdot b_w} = \frac{2 B}{b_w} \text{ ops/byte}$$
   - In **BF16 ($b_w = 2$)**: $\text{AI}_{\text{decode}} \approx \mathbf{B}\text{ ops/byte}$ (at $B=1$, just $1\text{ op/byte}$!).
   - In **FP8 ($b_w = 1$)**: $\text{AI}_{\text{decode}} \approx \mathbf{2B}\text{ ops/byte}$.

   Decode only approaches $\text{AI}_{\text{ridge}}$ around $B \approx 150\text{–}300+$ (BF16) or $B \approx 300\text{–}600$ (FP8). Before batch sizes ever reach that point, HBM **memory capacity** runs out due to the KV cache! Moreover, as $B \cdot S_{\text{ctx}}$ grows large, KV reads inflate $\text{Bytes}_{\text{decode}}$, pulling $\text{AI}_{\text{decode}}$ back down and capping the speedup of weight-only quantization.

### KV Cache Memory Formula & Max-Batch Capacity

Each token stores a Key and Value vector (factor of $2$) across $L$ layers and $H_{kv}$ KV heads of dimension $d_k$:

$$\text{KV bytes per token} = 2 \times L \times H_{kv} \times d_k \times b_{kv}$$

$$\text{Total KV bytes} = B \times S_{\text{ctx}} \times \left(2 \times L \times H_{kv} \times d_k \times b_{kv}\right)$$

Given GPU HBM capacity $M_{\text{HBM}}$, utilization cap $u$ (e.g., `0.90`), model weight footprint $M_{\text{weights}} = P \cdot b_w$, and runtime workspace/CUDA-graph overhead $M_{\text{overhead}}$:

$$B_{\max} = \left\lfloor \frac{u \cdot M_{\text{HBM}} - M_{\text{weights}} - M_{\text{overhead}}}{\text{KV\_bytes\_per\_token} \times S_{\text{ctx}}} \right\rfloor$$

And the physical lower bound on decode step latency (assuming HBM bandwidth efficiency $\eta_{\text{bw}} \approx 0.75\text{–}0.85$) is:

$$\text{TPOT}_{\min} \ge \frac{M_{\text{weights}} + B \cdot S_{\text{ctx}} \cdot \text{KV\_bytes\_per\_token}}{\eta_{\text{bw}} \cdot \text{BW}_{\text{HBM}}}$$

---

## 3. Worked Numerical Example

### Hardware Baselines
- **A100 80GB SXM:** 312 TFLOPS BF16, 2.04 TB/s HBM2e $\implies \text{AI}_{\text{ridge, BF16}} = \frac{312}{2.04} \approx 153\text{ ops/byte}$ (effective ridge $\approx 250\text{–}400$ accounting for ~60–75% MFU vs ~80% BW efficiency).
- **H100 80GB SXM:** 989 TFLOPS BF16 (1,979 TFLOPS FP8), 3.35 TB/s HBM3 $\implies \text{AI}_{\text{ridge, BF16}} = \frac{989}{3.35} \approx 295\text{ ops/byte}$ (FP8 ridge $\approx 591\text{ ops/byte}$).

### Part A: KV Cache & Max-Batch Capacity (Llama-3 8B & 70B in BF16)

1. **Llama-3 8B (BF16)** — $L = 32$, $H_{kv} = 8$ (GQA), $d_k = 128$, $b_w = b_{kv} = 2$:
   - Model weights: $8 \times 10^9 \times 2 = \mathbf{16.0\text{ GB}}$.
   - KV per token: $2 \times 32 \times 8 \times 128 \times 2 = \mathbf{131,072\text{ bytes/tok}} = 128\text{ KiB/tok}$ ($0.131\text{ MB}$).
   - At $S_{\text{ctx}} = 8,192$: $131,072 \times 8,192 = \mathbf{1.074\text{ GB}}$ ($1.0\text{ GiB}$) per request.
   - On 1× A100 80GB ($u = 0.90 \implies 72\text{ GB}$ usable, minus $16\text{ GB}$ weights, minus $4\text{ GB}$ activations/CUDA graphs $= \mathbf{52\text{ GB}}$ KV pool):
     $$B_{\max} = \left\lfloor \frac{52\text{ GB}}{1.074\text{ GB}} \right\rfloor = \mathbf{48\text{ concurrent requests}}$$

2. **Llama-3 70B (BF16)** — $L = 80$, $H_{kv} = 8$ (GQA), $d_k = 128$, $b_w = b_{kv} = 2$:
   - Model weights: $70 \times 10^9 \times 2 = \mathbf{140.0\text{ GB}}$.
   - KV per token: $2 \times 80 \times 8 \times 128 \times 2 = \mathbf{327,680\text{ bytes/tok}} = 320\text{ KiB/tok}$ ($0.328\text{ MB}$). (By contrast, standard MHA with $H_{kv} = 64$ would require $2.5\text{ MiB/tok}$ — $8\times$ larger!)
   - On **TP=2 H100 80GB** ($144\text{ GB}$ usable at $u=0.90$): $144 - 140 = 4\text{ GB}$ left for KV+activations — barely fits $B \le 5$ at $S=2048$!
   - On **TP=4 H100 80GB** ($320 \times 0.90 = 288\text{ GB}$ usable, minus $140\text{ GB}$ weights, minus $8\text{ GB}$ workspace $= \mathbf{140\text{ GB}}$ KV pool):
     - At $S_{\text{ctx}} = 4,096$ ($1.342\text{ GB/seq}$): $B_{\max} = \lfloor 140 / 1.342 \rfloor = \mathbf{104\text{ concurrent requests}}$.

### Part B: Roofline, Prefill, Decode & E2E Latency (70B BF16 on TP=4 H100 SXM)

Aggregate hardware on TP=4 H100 SXM: $3,956\text{ TFLOPS}$ BF16, $13.4\text{ TB/s}$ HBM3 (assume $65\%$ MFU $= 2,571\text{ TFLOPS}$, $80\%$ BW efficiency $= 10.72\text{ TB/s}$, plus $\sim 1.5\text{ ms}$ NVLink collective latency per forward pass across 160 collectives).

- **Prefill ($S = 2,048$, $B = 1$, $t_{\text{queue}} = 25\text{ ms}$):**
  - Linear FLOPs $= 2 \times 70 \times 10^9 \times 2,048 = 286.72\text{ TFLOPs}$. Attention FLOPs $= 4 \times 80 \times 2,048^2 \times 8,192 \approx 11.00\text{ TFLOPs}$. Total $= \mathbf{297.7\text{ TFLOPs}}$.
  - $\text{AI}_{\text{prefill}} \approx 2,048\text{ ops/byte} \gg 295 \implies$ **compute-bound**.
  - $t_{\text{prefill}} \approx \frac{297.7\text{ TFLOPs}}{2,571\text{ TFLOPS}} + 1.5\text{ ms} \approx 115.8 + 1.5 = \mathbf{117.3\text{ ms}}$.
  - $\text{TTFT} = 25 + 117.3 = \mathbf{142.3\text{ ms}}$.

- **Decode ($B = 1$ vs. $B = 32$ at $S_{\text{ctx}} = 2,048$, generating $L_{\text{output}} = 500$ tokens):**
  - At $B = 1$: Bytes read $= 140\text{ GB weights} + 0.671\text{ GB KV} = 140.67\text{ GB}$. $\text{AI} \approx 1\text{ op/byte} \ll 295$.
    $$\text{TPOT}_{B=1} \approx \frac{140.67\text{ GB}}{10.72\text{ TB/s}} + 1.5\text{ ms} = 13.12 + 1.5 = \mathbf{14.6\text{ ms/tok}} \quad (\approx 68\text{ tok/s single stream})$$
  - At $B = 32$: Bytes read $= 140\text{ GB weights} + (32 \times 0.671\text{ GB}) = 161.47\text{ GB}$. $\text{AI} \approx 28\text{ ops/byte}$ (still bandwidth-bound!).
    $$\text{TPOT}_{B=32} \approx \frac{161.47\text{ GB}}{10.72\text{ TB/s}} + 1.5\text{ ms} = 15.06 + 1.5 = \mathbf{16.6\text{ ms/tok}} \quad (\approx 60\text{ tok/s/user}, \; \mathbf{1,928\text{ tok/s aggregate}})$$
  - Increasing batch $32\times$ raised per-token latency by only $13.7\%$ while increasing system throughput **$28.3\times$**.
  - **E2E Latency at $B=32$:**
    $$\text{E2E} = 142.3\text{ ms} + (500 - 1) \times 16.6\text{ ms} = 142.3 + 8,283.4 = \mathbf{8,425.7\text{ ms}} \approx \mathbf{8.43\text{ s}}$$

---

## 4. Minimal Code Pattern

```python
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class ModelSpec:
    name: str
    params_b: float
    num_layers: int
    num_kv_heads: int
    head_dim: int
    weight_bytes: int = 2
    kv_bytes: int = 2

    @property
    def weights_gb(self) -> float:
        return self.params_b * self.weight_bytes  # decimal GB (1e9 bytes)

    @property
    def kv_bytes_per_token(self) -> int:
        return 2 * self.num_layers * self.num_kv_heads * self.head_dim * self.kv_bytes


@dataclass(frozen=True)
class GPUSpec:
    name: str
    hbm_gb: float
    hbm_bw_tb_s: float
    dense_tflops: float  # at matching compute dtype (e.g., BF16)

    @property
    def ridge_ops_per_byte(self) -> float:
        return self.dense_tflops / self.hbm_bw_tb_s


def analyze_serving_physics(
    model: ModelSpec,
    gpu: GPUSpec,
    tp_size: int,
    prompt_len: int,
    output_len: int,
    batch_size: int,
    gpu_mem_util: float = 0.90,
    overhead_gb_per_gpu: float = 2.0,
    bw_eff: float = 0.80,
    mfu: float = 0.65,
) -> dict:
    total_hbm_gb = tp_size * gpu.hbm_gb * gpu_mem_util
    avail_kv_gb = total_hbm_gb - model.weights_gb - (tp_size * overhead_gb_per_gpu)
    ctx_len = prompt_len + output_len
    kv_per_seq_gb = (model.kv_bytes_per_token * ctx_len) / 1e9
    max_batch = max(0, math.floor(avail_kv_gb / kv_per_seq_gb))

    # Prefill (parallel over prompt_len for 1 incoming request)
    prefill_flops_tflop = (2 * model.params_b * 1e9 * prompt_len) / 1e12
    prefill_ai = (2 * prompt_len) / model.weight_bytes
    eff_tflops = tp_size * gpu.dense_tflops * mfu
    eff_bw_tb_s = tp_size * gpu.hbm_bw_tb_s * bw_eff
    t_prefill_ms = max(
        (prefill_flops_tflop / eff_tflops) * 1e3,
        (model.weights_gb / eff_bw_tb_s),
    )

    # Decode step at midpoint context (prompt_len + output_len // 2)
    mid_ctx = prompt_len + output_len / 2
    kv_read_gb = (batch_size * mid_ctx * model.kv_bytes_per_token) / 1e9
    decode_bytes_gb = model.weights_gb + kv_read_gb
    decode_flops_tflop = (2 * model.params_b * 1e9 * batch_size) / 1e12
    decode_ai = (decode_flops_tflop * 1e12) / (decode_bytes_gb * 1e9)
    tpot_ms = max(
        decode_bytes_gb / eff_bw_tb_s,           # bandwidth floor (GB / TB/s = ms)
        (decode_flops_tflop / eff_tflops) * 1e3, # compute floor
    )

    e2e_s = (t_prefill_ms + max(0, output_len - 1) * tpot_ms) / 1e3
    return {
        "ridge_ops_per_byte": round(gpu.ridge_ops_per_byte, 1),
        "prefill_ai": round(prefill_ai, 1),
        "decode_ai": round(decode_ai, 1),
        "decode_regime": "compute-bound" if decode_ai >= gpu.ridge_ops_per_byte else "bandwidth-bound",
        "max_batch_capacity": max_batch,
        "ttft_no_queue_ms": round(t_prefill_ms, 2),
        "tpot_ms": round(tpot_ms, 2),
        "agg_decode_tok_s": round(batch_size / (tpot_ms / 1e3), 1),
        "e2e_seconds": round(e2e_s, 2),
    }


if __name__ == "__main__":
    llama70b = ModelSpec("Llama-3-70B-BF16", params_b=70, num_layers=80, num_kv_heads=8, head_dim=128)
    h100 = GPUSpec("H100-SXM-80GB", hbm_gb=80, hbm_bw_tb_s=3.35, dense_tflops=989)
    print(analyze_serving_physics(llama70b, h100, tp_size=4, prompt_len=2048, output_len=500, batch_size=32))
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode / Constraint | Root Cause | Production Symptom | Mitigation |
|---|---|---|---|
| **KV Capacity Wall Before Compute Ridge** | $M_{\text{KV}}$ grows as $B \times S_{\text{ctx}}$; exhausts HBM before $B$ reaches $\text{AI}_{\text{ridge}}$ | OOM / preemption thrashing well below peak FLOPs; GPU SM compute underutilized | GQA/MLA architectures, FP8/INT8 KV cache quantization, PagedAttention, higher TP degree |
| **Weight Quantization Diminishing Returns** | At high $B \cdot S_{\text{ctx}}$, unquantized KV reads dominate $\text{Bytes}_{\text{decode}}$ over weights | INT4/FP8 weights yield $<1.3\times$ speedup on long contexts instead of $2\text{–}4\times$ | Quantize the **KV cache** (FP8/INT8) alongside weights; prefix caching |
| **CUDA Graph & Workspace Surprise** | `M_overhead` (CUDA graphs, activation buffers, PyTorch allocator) consumes 4–12 GB | OOM on startup despite $M_{\text{weights}} + M_{\text{KV}} < M_{\text{HBM}}$ | Tune `--gpu-memory-utilization` (0.85–0.92), limit `--max-num-seqs` / captured graph sizes |
| **Extreme-Context Attention Explosion** | $4 L S^2 d_{\text{model}}$ attention FLOPs overtake linear layers at $S > 32\text{K}$ | Prefill TTFT scales super-linearly; FlashAttention SRAM tiling limits achieved MFU | Context parallelism (Ring Attention), prefix caching, chunked prefill |
| **Prefill-Decode Co-location Stall** | Long prefill saturates compute while active decode steps queue behind it | TPOT spikes (jagged streaming) whenever new long prompts arrive | Chunked prefill or disaggregated prefill/decode pools |

**What breaks first in production:** Teams almost always hit the **KV cache memory capacity wall** (driving preemption and queue growth) long before they saturate Tensor Core FLOPs during decode—while **long prefills** blow up TTFT and stall co-located decodes.

---

## 6. Interview Angles

### Q1 (Easy): Explain TTFT vs. TPOT and why prefill is compute-bound while decode is memory-bandwidth-bound.
**Answer:**
- **TTFT** ($\text{TTFT} = t_{\text{queue}} + t_{\text{prefill}}$) measures prompt processing latency until token 1 arrives. Prefill evaluates all $S$ prompt tokens in one parallel forward pass, reusing each weight matrix read across $S$ vectors. Its arithmetic intensity scales with sequence length ($\approx S$ ops/byte in BF16, $2S$ in FP8), exceeding the GPU's ridge point once $S$ is a few hundred tokens—making prefill **compute-bound**.
- **TPOT** ($\text{TPOT} = t_{\text{queue\_decode}} + t_{\text{decode}}$) measures inter-token latency for each subsequent token. Autoregressive causal dependency restricts each step to 1 new token per active sequence. At batch $B$, reading all $P$ weights (plus the KV cache) yields $\approx B$ ops/byte in BF16—just $1\text{ op/byte}$ at $B=1$ vs. H100's $\sim 295\text{ ops/byte}$ ridge—leaving Tensor Cores idle waiting for HBM transfers (**memory-bandwidth-bound**).

**Cross-questions to expect:**
- *Given $\text{TTFT}=300\text{ ms}$ and $\text{TPOT}=40\text{ ms}$, which metric matters more for a 50-token autocomplete vs. a 1,000-token coding response?* -> For 50 tokens, E2E $= 300 + 49 \times 40 = 2.26\text{ s}$ (TTFT is 13% and feels immediate or sluggish depending on cursor responsiveness); for 1,000 tokens, E2E $= 300 + 999 \times 40 = 40.26\text{ s}$, where TPOT dominates 99% of user wait time.
- *Why doesn't FlashAttention dramatically speed up short-context decode?* -> FlashAttention eliminates $O(S^2)$ HBM score-matrix writes during prefill/training; in short-context decode ($Q$ has length 1), the score vector is tiny ($1 \times S_{\text{ctx}}$) and traffic is dominated by reading model weights and cached $K, V$ tensors from HBM.

**Trap:** Conflating "low GPU utilization" in `nvidia-smi` with "the server is idle." A bandwidth-bound decode server running at $B=4$ may report low Tensor Core FLOP utilization while its HBM memory bus is 90% saturated—adding more compute without more bandwidth or batching won't speed up single-stream TPOT.

---

### Q2 (Medium): If decode becomes compute-bound around $B \approx 300\text{–}500$, why don't production servers simply batch 500 requests together to maximize utilization?
**Answer:**
Because **HBM memory capacity** caps $B$ long before arithmetic intensity reaches the roofline ridge, and latency SLAs restrict concurrency before capacity even runs out:
1. **KV Cache Capacity Wall:** Total KV memory scales as $B \times S_{\text{ctx}} \times 2 L H_{kv} d_k b_{kv}$. For Llama-3 70B (BF16) across TP=4 H100s ($140\text{ GB}$ free for KV) at $S_{\text{ctx}} = 4,096$, $B_{\max} = 104$—already well below the $\sim 295\text{–}590$ batch needed to saturate compute! At $S_{\text{ctx}} = 16\text{K}$, $B_{\max}$ drops to $26$.
2. **KV Bandwidth Drag:** Even if HBM capacity holds $B=300$, reading $300$ sequences' KV caches at every decode step shifts bytes read from $M_{\text{weights}}$ toward $M_{\text{KV}}$, pulling arithmetic intensity down and pushing TPOT higher.
3. **TPOT & Queueing SLA:** Higher $B$ increases per-step decode bytes and batch interference, pushing TPOT above interactive budgets (30–50 ms/tok).

**Cross-questions to expect:**
- *Which architectural innovations directly attack this capacity bottleneck?* -> **GQA/MQA** (fewer $H_{kv}$ heads), **Multi-Head Latent Attention (MLA)** (DeepSeek-style compressed latent KV vector), **KV cache quantization** (FP8/INT8 KV), and **PagedAttention** (eliminating 40–80% contiguous reservation fragmentation).
- *Does MQA/GQA change the arithmetic intensity of linear FFN layers?* -> No, it shrinks the KV cache footprint and attention memory traffic so larger batches fit in HBM, allowing decode to move *further* up the roofline ramp.

**Trap:** Treating arithmetic intensity $\text{AI}_{\text{decode}} \approx B$ as constant across sequence lengths. That approximation ignores $B \cdot S_{\text{ctx}} \cdot \text{KV\_per\_token}$ bytes; at long contexts, KV cache reads become the majority of HBM traffic, flattening throughput scaling with $B$.

---

### Q3 (Hard): A team quantizes a 70B model from BF16 to W4A16 (4-bit weights, FP16 activations/KV) expecting a 4× decode speedup across their serving fleet, but only sees 1.4× in production. Diagnose why.
**Answer:**
Four compounding physics constraints cap W4A16 speedup well below $4\times$:
1. **Unquantized KV Cache Reads:** At moderate batch sizes and long contexts ($B=32, S_{\text{ctx}}=8192$), Llama-3 70B BF16 KV reads total $32 \times 2.68\text{ GB} = 85.9\text{ GB}$ per step—more than twice the $35\text{ GB}$ quantized weights! Shrinking weights $4\times$ ($140 \to 35\text{ GB}$) only reduces total HBM reads from $226\text{ GB}$ to $121\text{ GB}$ ($1.87\times$ ceiling).
2. **Dequantization & Compute Bound Shift:** Lowering weight bytes $4\times$ multiplies arithmetic intensity $4\times$ ($\text{AI} = \frac{2B}{0.5} = 4B$ ops/byte). A batch of $B=64$ already sits near $\text{AI} \approx 256\text{ ops/byte}$—entering the **compute-bound** regime where W4A16 must unpack 4-bit integers into FP16 registers before executing FP16 Tensor Core matmuls, adding dequant ALU overhead with *zero* Tensor Core FLOP speedup over BF16.
3. **Prefill Fraction Unchanged (or Worse):** Prefill is compute-bound; W4A16 does the exact same FP16 Tensor Core FLOPs plus extra dequantization instructions, offering no TTFT win.
4. **TP Collectives & Kernel Overhead:** If running TP=4, the 160 `all-reduce` latency floor per forward pass ($\sim 1.5\text{ ms}$) does not shrink with weight precision.

**Cross-questions to expect:**
- *How do you fix the KV read ceiling and the compute-bound ceiling separately?* -> Quantize the **KV cache to FP8/INT8** to shrink KV HBM reads by $2\times$, and switch from W4A16 to **FP8 (W8A8)** on Hopper/Blackwell so Tensor Cores natively double FLOP throughput without FP16 dequant overhead at high batch.
- *When DOES W4A16 come closest to a 3–3.5× speedup?* -> Small batch ($B=1\text{–}4$), short context ($S < 1\text{K}$), single-GPU (TP=1 without collectives), where $M_{\text{weights}} \gg M_{\text{KV}}$ and the GPU is purely weight-bandwidth-bound.

**Trap:** Assuming "4-bit weights = 4× faster serving." Memory footprint reduction ($4\times$) is a static property of weight storage; wall-clock speedup is a dynamic workload property governed by batch size, context length, KV precision, and Tensor Core compute precision.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Isolate **Prefill** (parallel, compute-bound, sets TTFT) from **Decode** (sequential, bandwidth-bound, sets TPOT) before tuning anything.
  - Arithmetic intensity scales with prompt length $S$ in prefill ($\frac{2S}{b_w}$) and with batch size $B$ in decode ($\frac{2B}{b_w}$)—until HBM KV capacity or KV HBM reads cap the curve.
  - Every token's KV footprint ($2 L H_{kv} d_k b_{kv}$) multiplies by $B \times S_{\text{ctx}}$; HBM capacity, not Tensor Core FLOPs, is the primary ceiling on serving concurrency.
- **Connections:**
  - Eliminate KV fragmentation and maximize batch $B$ -> [Serving Engines, PagedAttention & Batching](./02-serving-engines-paged-attention-and-batching.md)
  - Break the $B=1$ decode bandwidth floor or separate prefill/decode pools -> [Speculative Decoding, Disaggregated P/D & Multi-LoRA](./03-speculative-decoding-and-advanced-serving.md)
  - Shrink weight bytes ($b_w$) and KV bytes ($b_{kv}$) -> [Quantization & Model Compression](./04-quantization-and-model-compression.md)
  - Scale beyond single-GPU HBM and bandwidth -> [GPU Hardware, Interconnects & Parallelism](./05-gpu-hardware-interconnects-and-parallelism.md)
  - Translate physics into fleet sizing and dollars -> [Serving Economics & Capacity Planning](./07-serving-economics-and-capacity-planning.md)
  - Attention & GQA/MLA architectural foundations -> [Memory-Efficient Attention & KV Cache](../03-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md) and [Latency Engineering & AI UX](../12-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md)
