---
module: "12 — Inference Serving & AI Infra"
topic: "Advanced Serving Patterns"
subtopic: "Speculative Decoding, Disaggregated P/D & Multi-LoRA"
prerequisites: ["Inference Physics (Prefill, Decode & Roofline)", "Serving Engines, PagedAttention & Batching"]
difficulty: "advanced"
tags: ["speculative-decoding", "medusa", "eagle", "mtp", "disaggregated-serving", "distserve", "mooncake", "nvidia-dynamo", "multi-lora"]
status: "unread"
---
# Speculative Decoding, Disaggregated P/D & Multi-LoRA

```mermaid
flowchart LR
    subgraph SD["Speculative Decoding (Single-Stream Latency)"]
        D["Draft Model / EAGLE / MTP - K Tokens"] --> V["Target Model - 1 Parallel Verify Pass"]
        V --> RS["Rejection Sampling: min(1, q/p) or max(0, q-p)"]
        RS --> ACC["Emit E(tokens) per Weight Read"]
    end
    subgraph PD["Disaggregated P/D (Cluster Scale)"]
        IN["Prompt"] --> PP["Prefill Pool (Compute-Optimized)"]
        PP -->|"NIXL / GPUDirect RDMA KV Transfer"| DP["Decode Pool (Bandwidth-Optimized)"]
        DP --> STREAM["Smooth TPOT Token Stream"]
    end
    subgraph ML["Multi-LoRA Serving (Tenant Density)"]
        BASE["Shared Frozen Base Weights W_0"] --> SGMV["Batched SGMV Kernel + LRU Adapter Cache"]
        LORA["Tenant Adapters A_i, B_i"] --> SGMV
    end
```

## 1. The Problem & Intuition

Once PagedAttention and continuous batching are enabled, three stubborn infrastructure walls remain:

1. **The Single-Stream Decode Ceiling:** For latency-critical interactive coding or voice apps ($B = 1\text{–}4$), loading 140 GB of 70B weights per token caps speed at HBM bandwidth regardless of how many TFLOPs sit idle. Speculative decoding converts idle FLOPs into extra tokens per weight read—**without altering the output probability distribution**.
2. **Co-Located Prefill/Decode Interference:** Even with chunked prefill, running compute-bound prefills and bandwidth-bound decodes on the same GPUs forces one hardware configuration, one parallelism layout, and mutual tail-latency interference. **Prefill/Decode (P/D) disaggregation** splits them into independent GPU pools connected by fast RDMA/NVLink KV transfer.
3. **Fine-Tuned Variant Proliferation:** Deploying 500 customer-specific LoRA fine-tunes as 500 separate model replicas requires tens of terabytes of HBM. **Multi-LoRA hot-swap serving** stores the base model once and multiplexes adapter deltas inside the same continuous batch.

---

## 2. First-Principles Mechanics & Math

### Speculative Decoding & Lossless Rejection Sampling

**Core insight:** Generating $K$ tokens sequentially takes $K$ memory-bound forward passes on the target model $M_t$, whereas *verifying* $K$ proposed tokens in parallel takes **one** forward pass of nearly identical wall-clock latency at low batch (since reading weights from HBM dominates).

1. **Draft:** A cheap drafter $M_d$ proposes $K$ candidate tokens $\tilde{x}_1, \dots, \tilde{x}_K$ with draft probabilities $p_1, \dots, p_K$.
2. **Verify:** $M_t$ evaluates $[x_{\le t}, \tilde{x}_1, \dots, \tilde{x}_K]$ in one parallel pass, yielding target distributions $q_1, \dots, q_{K+1}$.
3. **Rejection Sampling (left to right for $i = 1 \dots K$):**
   - Draw $u \sim \text{Uniform}(0, 1)$.
   - **Accept** $\tilde{x}_i$ if $u \le \min\left(1, \frac{q_i(\tilde{x}_i)}{p_i(\tilde{x}_i)}\right)$ and advance to $i+1$.
   - **Reject** on first failure at position $i$: discard $\tilde{x}_{i+1 \dots K}$, sample one replacement token from the adjusted residual distribution, and stop:
     $$q'_i(x) = \frac{\max\left(0,\; q_i(x) - p_i(x)\right)}{\sum_{x'} \max\left(0,\; q_i(x') - p_i(x')\right)}$$
   - **Bonus Token:** If all $K$ proposals are accepted, sample token $K+1$ directly from $q_{K+1}$.

**Why It Is Mathematically Lossless:** For any token $x$ at position $i$, the total probability of emitting $x$ equals the probability it was proposed and accepted plus the probability of rejection followed by residual resampling:
$$\mathbb{P}(x_i = x) = p_i(x) \min\left(1, \frac{q_i(x)}{p_i(x)}\right) + \left(1 - \sum_{x'} \min(p_i(x'), q_i(x'))\right) \frac{\max(0, q_i(x) - p_i(x))}{\sum_{x'} \max(0, q_i(x') - p_i(x'))}$$
Since $1 - \sum_{x'} \min(p, q) = \sum_{x'} (q - \min(p, q)) = \sum_{x'} \max(0, q - p)$, the denominators cancel identically:
$$\mathbb{P}(x_i = x) = \min(p_i(x), q_i(x)) + \max(0, q_i(x) - p_i(x)) = q_i(x)$$
Thus the output sequence distribution is **exact**, identical to sampling directly from $M_t$.

#### Acceptance Math & Break-Even Condition
Assuming i.i.d. per-token acceptance probability $\alpha \in [0, 1)$, the number of accepted draft tokens is truncated geometric, and adding the guaranteed final bonus/corrected token yields expected tokens per target verification step:

$$\mathbb{E}[\text{tokens per step}] = \sum_{k=0}^{K} \alpha^k = \frac{1 - \alpha^{K+1}}{1 - \alpha}$$

Let $\beta = \frac{T_{\text{target\_verify}}}{T_{\text{draft\_1\_tok}}}$ be the speed ratio of one draft token step relative to one target verification pass (neglecting slight target verification inflation with $K$ when memory-bound). Each cycle takes $T_{\text{target\_verify}} (1 + K/\beta)$, so net speedup is:

$$\text{Speedup} \approx \frac{\mathbb{E}[\text{tokens}]}{1 + K / \beta} = \frac{1 - \alpha^{K+1}}{(1 - \alpha)(1 + K / \beta)}$$

**Break-Even Condition:** $\text{Speedup} \ge 1 \iff \frac{1 - \alpha^{K+1}}{1 - \alpha} \ge 1 + \frac{K}{\beta}$ (and when verifying $K$ tokens inflates target latency by $\gamma(K, B)$, the denominator becomes $\gamma(K, B) + K/\beta$—which is why **large batch sizes $B$ push $\gamma > 1$ and kill speculative decoding**!).

### Drafter Evolution: Draft Models, Medusa, EAGLE & MTP
- **Standalone Draft Model** (e.g., Llama-3.2 1B drafting for 70B): Requires shared vocabulary and maintaining a second KV cache, but works off-the-shelf with zero target retraining ($\alpha \approx 0.75\text{–}0.88$).
- **Medusa:** Attaches $K$ lightweight MLP heads directly onto the target model's final hidden state $h_t$, predicting $t+1 \dots t+K+1$ in parallel and verifying a candidate **token tree** via a custom causal tree attention mask. Eliminates a separate model, but heads lack autoregressive token context ($\alpha \approx 0.65\text{–}0.75$).
- **EAGLE / EAGLE-2 / EAGLE-3:** Trains a compact 1-layer autoregressive transformer taking **both** `[next token embedding, target hidden state h_t]` and reusing the frozen target LM head. Conditioning on internal features lifts acceptance substantially; **EAGLE-2** dynamically prunes low-confidence tree branches, commonly reaching **$3\text{–}4\times$ speedup**.
- **Multi-Token Prediction (MTP, e.g., DeepSeek-V3):** Trains auxiliary sequential prediction heads *during pretraining*. Zero extra deployment complexity and virtually free drafting at inference, though it cannot be bolted onto existing dense checkpoints post-hoc without retraining.
- **Self-Speculative / Prompt-Lookup (N-gram):** Exits early at layer $L/2$ or copies matching N-grams directly from the input prompt/code context—zero extra parameters, high payoff on summarization, RAG, and code editing.

### Prefill/Decode (P/D) Disaggregation
Systems like **DistServe**, **Mooncake**, and **NVIDIA Dynamo** decouple the inference lifecycle into two specialized pools:
- **Prefill Pool:** Compute-dense nodes (optimized TP/PP for TTFT SLOs, minimal KV reservation needed beyond active prefill).
- **Decode Pool:** Memory-bandwidth & HBM-capacity-optimized nodes running huge continuous batches at strict TPOT SLOs.

After prefill computes the initial KV tensors for $S$ tokens, it streams them asynchronously (often layer-by-layer overlapped with compute) via **GPUDirect RDMA / NVLink** (e.g., **NIXL** in Dynamo, Mooncake Transfer Engine) to an assigned decode worker.

**Viability Condition:** Disaggregation pays off only when KV transfer latency is smaller than co-located prefill-stall/recompute cost:
$$T_{\text{transfer}} = \frac{2 L H_{kv} d_k S b_{kv}}{\text{BW}_{\text{RDMA/NVLink}}} \ll T_{\text{prefill}}$$
**Mooncake** extends this into a **KVCache-centric** architecture pooling idle host DRAM and NVMe SSD across nodes as a distributed prefix cache, rejecting requests early if projected decode/KV headroom violates SLOs.

### Multi-LoRA Hot-Swap Serving (S-LoRA / Punica / vLLM)
For $W = W_0 + \Delta W = W_0 + \frac{\alpha}{r} B A$ where $B \in \mathbb{R}^{d \times r}$, $A \in \mathbb{R}^{r \times d}$ ($r \ll d$):
- Base weights $W_0$ stay pinned once in HBM.
- Heterogeneous batches mix requests targeting different adapters $i \in \{1 \dots M\}$:
  $$Y = X W_0 + \text{SGMV}\left(X, \{A_i, B_i\}\right)$$
  where **Segmented Gather Matrix-Vector Multiplication (SGMV / Punica)** executes batched adapter projections per active LoRA slice inside fused CUDA kernels alongside the shared base GEMM.
- Active adapters live in a **GPU-resident LRU cache** backed by pinned CPU DRAM and object storage; router affinity avoids **adapter thrash**.

---

## 3. Worked Numerical Example

### Part A: Speculative Decoding Speedup & Break-Even
Suppose **Llama-3 70B** ($T_{\text{target}} = 30\text{ ms/step}$ at $B=1$) is paired with a **1B draft model** ($\beta = 15 \implies T_{\text{draft}} = 2\text{ ms/tok}$) using $K = 5$:
- **Workload 1 — Code completion ($\alpha = 0.85$):**
  $$\mathbb{E}[\text{tokens}] = \frac{1 - 0.85^{6}}{1 - 0.85} = \frac{1 - 0.3771}{0.15} = \mathbf{4.15\text{ tokens/step}}$$
  $$\text{Cycle Time} = 30 + 5 \times 2 = 40\text{ ms}, \quad \text{Effective TPOT} = \frac{40}{4.15} = \mathbf{9.64\text{ ms/tok}} \quad (\mathbf{3.11\times\text{ speedup}})$$
- **Workload 2 — High-entropy creative writing ($\alpha = 0.40$ with slower $\beta = 5$ drafter, $6\text{ ms/tok}$):**
  $$\mathbb{E}[\text{tokens}] = \frac{1 - 0.40^{6}}{1 - 0.40} = 1.66\text{ tokens/step}, \quad \text{Cycle Time} = 30 + 30 = 60\text{ ms}$$
  $$\text{Effective TPOT} = \frac{60}{1.66} = \mathbf{36.1\text{ ms/tok}} \quad (\mathbf{0.83\times\text{ — 20\% SLOWER than baseline!}})$$
- **Exact Break-Even Check ($K=4, \beta=10$):**
  Need $\frac{1 - \alpha^5}{1 - \alpha} \ge 1 + \frac{4}{10} = 1.40$. Evaluating at $\alpha = 0.29$: $\frac{1 - 0.29^5}{0.71} = \frac{0.99795}{0.71} = 1.406 \ge 1.40$ (exact threshold $\alpha_{\min} \approx \mathbf{0.287}$; note the rough linearized heuristic $1/K + 1/\beta = 0.35$ is slightly conservative).

### Part B: Disaggregated P/D Network Transfer Budget
Transferring **Llama-3 70B** KV cache in **FP8 ($b_{kv} = 1 \implies 160\text{ KiB/tok}$)** for an $S = 8,192$-token prompt:
$$\text{KV Payload} = 8,192 \times 163,840\text{ B} = \mathbf{1.34\text{ GB}}$$
- Over **400 Gbps InfiniBand / RoCE RDMA** ($\sim 45\text{ GB/s}$ usable GPUDirect RDMA):
  $$T_{\text{transfer}} = \frac{1.34\text{ GB}}{45\text{ GB/s}} \approx \mathbf{29.8\text{ ms}}$$
  (Compare vs. $\sim 200\text{ ms}$ TP=4 FP8 prefill, and layer-wise pipelining hides almost all 30 ms!).
- Over **10 Gbps commodity Ethernet** ($\sim 1.1\text{ GB/s}$ TCP):
  $$T_{\text{transfer}} = \frac{1.34}{1.1} = \mathbf{1,218\text{ ms}}$$
  ($6\times$ slower than just recomputing the prefill locally—disaggregation fails completely without RDMA/NVLink!).

### Part C: Multi-LoRA HBM Footprint
70B FP8 base across TP=2 H100s ($35\text{ GB/GPU}$ weights $+ 5\text{ GB}$ workspace $+ 30\text{ GB}$ KV $= 70\text{ GB}$, leaving **$10\text{ GB}$** across 2 GPUs for LoRA adapters). For Llama-3 70B ($L=80$, $d_{\text{model}}=8{,}192$, $d_{kv}=1{,}024$, $d_{\text{ff}}=28{,}672$), a rank $r=16$ LoRA targeting **all 7 linear projections** (`Q, K, V, O, Gate, Up, Down`) has:
$$80 \times 16 \times \big[2(8192+8192) + 2(8192+1024) + 3(8192+28672)\big] = \mathbf{207.1\text{M params}} \implies \mathbf{414.2\text{ MB}}$$
in BF16 (whereas an attention-only `q_proj + v_proj` adapter has just $32.8\text{M}$ params $\approx 65.5\text{ MB}$). **$10\text{ GB}$ holds 24 active all-linear adapters simultaneously** in HBM (replacing $24 \times 70\text{ GB} = 1.68\text{ TB}$ of replicated FP8 checkpoints—and on a 25 GB LoRA cache pool, 60 adapters occupy $<25\text{ GB}$ instead of $4.2\text{ TB}$!).

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import torch
import torch.nn.functional as F


@torch.no_grad()
def speculative_verify_step(
    target_probs: torch.Tensor,  # [K + 1, V] target distributions q_1 .. q_{K+1}
    draft_probs: torch.Tensor,   # [K, V]     draft distributions p_1 .. p_K
    draft_tokens: torch.Tensor,  # [K]        proposed token IDs x_1 .. x_K
) -> list[int]:
    """
    Exact lossless rejection sampling for one speculative verification cycle.
    Preserves the exact marginal probability distribution of target_probs.
    """
    K = draft_tokens.shape[0]
    accepted: list[int] = []

    for i in range(K):
        tok = int(draft_tokens[i].item())
        q_i = target_probs[i]
        p_i = draft_probs[i]
        ratio = torch.clamp(q_i[tok] / torch.clamp(p_i[tok], min=1e-12), max=1.0)

        if torch.rand((), device=q_i.device) <= ratio:
            accepted.append(tok)
        else:
            # Sample corrected token from normalized max(0, q_i - p_i)
            residual = torch.clamp(q_i - p_i, min=0.0)
            residual_sum = residual.sum()
            if residual_sum > 0:
                corrected = int(torch.multinomial(residual / residual_sum, num_samples=1).item())
            else:
                corrected = int(torch.multinomial(q_i, num_samples=1).item())
            accepted.append(corrected)
            return accepted  # discard all subsequent draft tokens i+1 .. K-1

    # All K accepted -> sample bonus token from q_{K+1}
    bonus = int(torch.multinomial(target_probs[K], num_samples=1).item())
    accepted.append(bonus)
    return accepted


# Production vLLM usage snippets (speculative decoding + multi-LoRA):
# 1) EAGLE / draft speculative decoding:
# llm = LLM(
#     model="meta-llama/Llama-3.1-70B-Instruct",
#     speculative_config={"model": "yuhuili/EAGLE-LLaMA3.1-Instruct-70B", "num_speculative_tokens": 5},
#     tensor_parallel_size=4,
# )
# 2) Multi-LoRA hot-swap serving:
# llm = LLM(model="meta-llama/Llama-3.1-8B-Instruct", enable_lora=True, max_loras=16, max_lora_rank=32)
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Pattern | Optimization Lever | What Breaks First in Production | When NOT to Use |
|---|---|---|---|
| **Speculative Decoding** | Cuts single-stream TPOT ($1.5\text{–}4\times$) by converting idle FLOPs into parallel verification | **High batch sizes ($B \ge 16\text{–}32$):** verification becomes compute-bound, eliminating speedup; **$\alpha$ drift** on creative/high-temp traffic | High-utilization batch servers where aggregate throughput (tok/s/\$) matters more than $B=1$ latency |
| **Medusa / EAGLE / MTP** | Avoids separate draft model memory & vocab mismatches | **Model coupling:** must retrain/match heads to exact checkpoint; tree attention masks add KV complexity | Rapidly swapping arbitrary off-the-shelf open models without drafter training |
| **Disaggregated P/D** | Eliminates TTFT/TPOT interference; lets prefill & decode scale and shard independently | **KV Transfer Saturation & Operational Complexity:** two fleets to size/drain; explodes over slow Ethernet | Single-node deployments, low QPS, or clusters lacking InfiniBand / RoCE RDMA / NVLink |
| **Multi-LoRA Serving** | $10\text{–}100\times$ HBM savings across many fine-tunes sharing one base | **Adapter Thrash:** active working set exceeds `max_loras` GPU slots without affinity routing $\implies$ constant PCIe/S3 stalls | Small number of heavy tenants each saturating dedicated GPUs, or full-weight fine-tunes |

---

## 6. Interview Angles

### Q1 (Easy): How does speculative decoding speed up inference without degrading output quality?
**Answer:**
Autoregressive decode at low batch is **memory-bandwidth-bound**—reading gigabytes of model weights just to produce 1 token. Speculative decoding runs a tiny fast drafter to propose $K$ tokens sequentially, then passes all $K$ tokens through the large target model in **one parallel verification forward pass** (which reads the weights only once). Left-to-right **rejection sampling** accepts token $i$ with probability $\min(1, q_i / p_i)$ and, on the first mismatch, samples from $\text{norm}(\max(0, q_i - p_i))$. Algebraically, $\min(p, q) + \max(0, q - p) = q$ exactly, guaranteeing mathematically identical output distributions to running the target model alone—making it strictly **lossless**.

**Cross-questions to expect:**
- *Why does code completion get 3× speedup while creative writing often drops below 1.5×?* -> Code has low entropy and rigid boilerplate/variable repetition ($\alpha \approx 0.85\text{–}0.92$, yielding $>4$ tokens per pass), whereas high-entropy creative text has many plausible branches ($\alpha \approx 0.5\text{–}0.7$).
- *What happens if the draft model uses a slightly different tokenizer?* -> Rejection sampling requires matching distributions over the exact same vocabulary index space; mismatched tokenizers invalidate token-level $q_i / p_i$ comparison.

**Trap:** Calling speculative decoding an approximation technique like quantization. It changes **latency, never the distribution** (modulo floating-point nondeterminism at temperature 0).

---

### Q2 (Medium): Your team enabled speculative decoding ($K=5$) across a production fleet. Single-user testing showed a 2.8× speedup, but under peak load aggregate throughput dropped 25%. Why?
**Answer:**
Speculative decoding trades **extra compute FLOPs** (running the drafter $K$ times plus computing $K$-wide target verification logits and attention) to skip **sequential HBM weight reads**. At $B=1$ (test bench), Tensor Cores are $<5\%$ utilized, so extra verification compute is nearly free. Under **peak load** ($B = 32\text{–}64+$), continuous batching already pushed the GPU toward the compute-bound regime. Now the drafter and $K+1$-token parallel verification compete with active batch tokens for saturated Tensor Cores—every rejected draft token wastes real FLOPs and extra KV reads, dropping aggregate tok/s/GPU below non-speculative continuous batching.

**Cross-questions to expect:**
- *How can a production engine get the best of both worlds dynamically?* -> **Batch-adaptive speculation**: enable $K=4\text{–}5$ when running batch $B \le 8$, dynamically shrink $K \to 1\text{–}2$ at moderate load, and disable speculation completely when $B$ enters the compute-bound saturation regime.
- *Compare EAGLE-2 vs. a standalone 1B draft model for this fleet.* -> EAGLE-2 reuses the target's hidden states and LM head with one tiny transformer layer, lowering drafter HBM footprint and boosting $\alpha$ via feature conditioning, though it still incurs verification compute overhead at high batch.

**Trap:** Provisioning fleet capacity using a single measured speedup number (e.g., assuming "2.8× faster" cuts GPU count $2.8\times$). At target utilization, speculative decoding often offers **zero** throughput savings—its job is **low-load latency SLA compliance**, not peak cost reduction.

---

### Q3 (Hard): When should a cluster move from co-located chunked prefill to disaggregated Prefill/Decode (DistServe / Mooncake / Dynamo), and how do you handle Multi-LoRA in that topology?
**Answer:**
Co-located **chunked prefill** works well on single nodes or moderate QPS, but hits three structural walls at high scale: (1) prefill prefers higher TP (cut TTFT) while decode prefers larger batches / lower TP or higher KV capacity (maximize tok/s/\$); (2) chunked prefill re-reads cached KV across chunks and adds residual TPOT jitter during long-prompt bursts; (3) independent traffic surges (e.g., batch document ingestion spiking prefill vs. long reasoning chains spiking decode) cannot be autoscaled separately.
**Disaggregation** wins when prompt-to-generation ratios swing widely, strict simultaneous TTFT + TPOT SLAs conflict, and the cluster has **NVLink or GPUDirect RDMA** (NIXL / InfiniBand / RoCE) so KV transfer takes $<20\text{–}30\%$ of prefill time. If you layer **Multi-LoRA** on top, both pools need adapter awareness: prefill workers apply the tenant's LoRA to produce tenant-specific KV blocks (since adapter weights $A_i, B_i$ alter $K, V$ projections!) and must route by **adapter + prefix affinity**, while decode workers maintain an LRU LoRA residency cache paired with affinity routing to prevent PCIe adapter thrash.

**Cross-questions to expect:**
- *Wait—can a prefill pool share KV blocks across two tenants using different LoRA adapters on the same system prompt?* -> **No!** Because LoRA adapters commonly attach to `q_proj, k_proj, v_proj`, different adapters produce *different* $K$ and $V$ tensors even for identical text. Prefix caching in multi-LoRA must be keyed by `(adapter_id, token_prefix)`.
- *What happens if the RDMA fabric between prefill and decode nodes drops packets (misconfigured PFC on RoCE)?* -> KV handoff tails spike past recompute time, causing prefill slots to back up waiting on transfer completion while decode workers sit starved—reversing disaggregation's entire win.

**Trap:** Treating P/D disaggregation as universally superior to chunked prefill. Below cluster scale or without fast RDMA, the operational complexity of two fleets plus KV serialization latency makes co-located chunked prefill faster and cheaper.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Speculative decoding uses rejection sampling ($\mathbb{E}[\text{tok}] = \frac{1-\alpha^{K+1}}{1-\alpha}$) to break the $B=1$ bandwidth wall losslessly, but turns net-negative once high batch concurrency saturates Tensor Cores.
  - EAGLE-2 and MTP outperform naive Medusa/external drafters by sharing internal target representations and training multi-token objectives natively.
  - Disaggregated P/D (DistServe, Mooncake, Dynamo) separates bursty compute-bound prefill from steady bandwidth-bound decode—viable only when RDMA/NVLink bandwidth beats recomputation.
  - Multi-LoRA hot-swap serving amortizes one base checkpoint across dozens to hundreds of adapters via SGMV kernels and adapter-affinity routing.
- **Connections:**
  - Roofline physics behind why $B=1$ needs speculation -> [Inference Physics (Prefill, Decode & Roofline)](./01-inference-physics-prefill-decode-and-roofline.md)
  - Chunked prefill baseline before disaggregating -> [Serving Engines, PagedAttention & Batching](./02-serving-engines-paged-attention-and-batching.md)
  - LoRA adapter rank & QLoRA mechanics -> [LoRA, QLoRA & PEFT Mechanics](../11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)
  - RDMA interconnects & NIXL transport -> [GPU Hardware, Interconnects & Parallelism](./05-gpu-hardware-interconnects-and-parallelism.md)
  - Cluster-level prefix & adapter-affinity routing -> [Distributed Serving, Prefix Routing & Multi-Tenancy](./06-distributed-serving-routing-and-multi-tenancy.md)
