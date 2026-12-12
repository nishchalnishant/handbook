---
module: "17 — AI System Design Cases"
topic: "AI System Design Cases"
subtopic: "AI System Design Framework & Math"
prerequisites: ["00-overview/02-the-ai-landscape-and-model-selection", "12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline", "13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway"]
difficulty: intermediate
tags: ["system-design", "interview-framework", "back-of-the-envelope", "capacity-planning", "kv-cache", "llmops"]
status: unread
---
# AI System Design Framework & Back-of-the-Envelope Math

```mermaid
flowchart LR
    S1["1. Clarify Scope<br/>(0-5 min)<br/>Stakes · Actions · Freshness"] --> S2["2. SLOs & BotE Math<br/>(5-10 min)<br/>QPS · Tokens · Cost · VRAM"]
    S2 --> S3["3. Simplest Baseline<br/>(10-13 min)<br/>Prompt + Model & Why It Breaks"]
    S3 --> S4["4. Core Architecture<br/>(13-28 min)<br/>Gateway · RAG · Tools · Rails"]
    S4 --> S5["5. Bottlenecks & Eval<br/>(28-38 min)<br/>Deep Dives · Golden Set · Online"]
    S5 --> S6["6. Serving & Economics<br/>(38-42 min)<br/>Caching · Routing · GPU Fleet"]
    S6 --> S7["7. Risks & Curveballs<br/>(42-45 min)<br/>Injection · Drift · Degrade Modes"]
    S5 -. "Latency / Cost Violated" .-> S4
    S7 -. "Security / Policy Gap" .-> S4
```

## 1. The Problem & Intuition

Classic distributed system design interviews optimize deterministic data pipelines (availability, partition tolerance, read/write QPS, storage sharding). AI system design interviews keep all of those constraints and inject four fundamentally different engineering problems:

1. **Probabilistic Execution:** The core compute unit can hallucinate, ignore formatting rules, or fall into infinite tool loops — so correctness, abstention, and evaluation pipelines become first-class architectural components, not QA afterthoughts.
2. **Asymmetric Token Economics & Physics:** Input tokens and output tokens differ by $3\times$–$10\times$ in API price and have opposite hardware bottlenecks (compute-bound prefill vs. memory-bandwidth-bound decode).
3. **Unbounded State per Request:** KV cache grows linearly with sequence length and batch size, making tail latency ($p_{99}$ TTFT) hypersensitive to prompt-length distributions and multi-tenant interference.
4. **Untrusted Data in the Control Plane:** Because retrieved documents, emails, and code issues live in the same token stream as system instructions, prompt injection turns ordinary read paths into security boundaries.

Senior and staff candidates differentiate themselves in the first 10 minutes by **scoping before drawing** and **doing concrete arithmetic out loud** so every architectural box exists to satisfy a mathematical constraint rather than buzzword checklist compliance.

### The 7-Step 45-Minute Whiteboard Pacing Plan

| Step | Time Window | Primary Goal | Concrete Artifact on Whiteboard | Interviewer Buy-In Signal |
|---|---|---|---|---|
| **1. Clarify** | 0–5 min | Bound risk, interactivity, data mutability, and security | 5–6 explicit assumptions written in a corner box | "Let's fix these assumptions before sizing — sound good?" |
| **2. SLOs & BotE Math** | 5–10 min | Quantify QPS, concurrency, token spend, and storage/GPU scale | Latency targets (TTFT, TPOT), daily cost, peak concurrency | "At $50k/day naive API spend, caching and routing aren't optional." |
| **3. Simplest Baseline** | 10–13 min | Anchor why raw frontier API + prompt fails | 1-box baseline + 3 specific failure modes | "A single prompt breaks on freshness, ACLs, and $15k/day cost — so here is what we add." |
| **4. Core Architecture** | 13–28 min | End-to-end data plane + ingestion/control plane | Modular block diagram with clear request & async paths | "Are you happy with this high-level flow before I dive into the bottlenecks?" |
| **5. Deep Dives & Eval** | 28–38 min | Solve the 2 hardest domain bottlenecks + eval loop | Exact mechanisms (e.g., ACL filter, idempotent HITL) + eval table | "Which of these two bottlenecks would you like me to go deeper on first?" |
| **6. Serving & Cost Levers** | 38–42 min | Hit latency & budget envelopes at production scale | Prefix cache, router cascade, GPU/index sizing | "Here is how we cut cost 70% while keeping p95 TTFT under 1s." |
| **7. Risks & Curveballs** | 42–45 min | Address failure modes, security, and graceful degradation | Failure -> Detection -> Mitigation table + rollout stages | "If retrieval goes down, we degrade to X rather than failing closed/silently." |

### Clarifying Questions Matrix

Ask only questions whose answers **forcibly alter the diagram**:

| Clarifying Question | Option A -> Design Consequence | Option B -> Design Consequence |
|---|---|---|
| **What is the cost of a wrong answer?** | *Low (internal draft)* -> Single pass, soft disclaimer | *High (medical, refunds, legal)* -> Deterministic rule checks, NLI verification, abstention, HITL approval |
| **Read-only or state-mutating actions?** | *Read-only* -> Pure RAG + output rails | *Write actions* -> Session-derived server authz, idempotency keys, step budgets, HITL gates |
| **How fast does knowledge change?** | *Monthly/static* -> Batch index rebuilds | *Minutes (tickets, docs, ACLs)* -> CDC/webhooks, tombstone deletes, decoupled ACL store |
| **Who can see which documents?** | *Public/shared KB* -> Global semantic cache | *Per-user/tenant ACLs* -> Early/hybrid ACL filter inside retrieval + ACL-keyed caching |
| **UX Latency Mode?** | *Voice / Autocomplete* -> <200–800ms E2E, streaming/edge small models | *Chat* -> <1s TTFT streaming; *Batch/Extraction* -> Async queues + 50% Batch APIs |
| **Data residency / privacy constraints?** | *SaaS API OK (ZDR)* -> Managed frontier APIs | *Air-gapped / HIPAA / strict IP* -> Self-hosted weights in VPC, local PII redaction |
| **Traffic shape & burstiness?** | *Steady enterprise* -> Self-hosted reserved GPUs | *10x sale/month-end spikes* -> Self-hosted base + managed API burst failover or async queue |

---

## 2. First-Principles Mechanics & Math

### A. Throughput & Concurrency (Little's Law)

Every capacity calculation begins with average QPS, peak QPS, and active in-flight concurrency:

$$\text{QPS}_{\text{avg}} = \frac{\text{DAU} \times R_{\text{user}}}{86{,}400}, \qquad \text{QPS}_{\text{peak}} = \text{QPS}_{\text{avg}} \times M_{\text{peak}}$$

where $R_{\text{user}}$ is requests per user per day and $M_{\text{peak}}$ is the diurnal/event peak multiplier (typically $3\times$–$5\times$ for B2B SaaS, $8\times$–$12\times$ for consumer or e-commerce bursts).

For streaming inference, GPU KV slots, and stateful voice/WebSocket pods, **QPS alone underestimates capacity** because requests occupy memory for their entire generation window $W$ (seconds). By **Little's Law**:

$$L_{\text{concurrent}} = \text{QPS}_{\text{peak}} \times W_{\text{p95}}$$

where $W_{\text{p95}} = \text{TTFT} + N_{\text{out}} \times \text{TPOT}$.

### B. Token Economics & Cost Reduction Levers

Naive daily inference cost separates input and output pricing ($c_{\text{in}}$ vs. $c_{\text{out}}$, typically $1:4$ to $1:5$ ratio):

$$C_{\text{naive}} = N_{\text{req}} \cdot \left( T_{\text{in}} \cdot c_{\text{in}} + T_{\text{out}} \cdot c_{\text{out}} \right)$$

With **semantic caching** (hit rate $h_s$), **prompt/KV prefix caching** (fraction $f_p$ of input tokens in shared prefix, hit rate $h_p$, cache discount $\delta_p \approx 0.90$), and **model routing** (fraction $p_s$ routed to small tier at cost ratio $r_s \ll 1$, rest $1 - p_s$ to frontier tier):

$$C_{\text{opt}} = N_{\text{req}} \cdot (1 - h_s) \cdot \left( p_s C_{\text{small}} + (1 - p_s) C_{\text{frontier}} \right)$$

where per-tier input cost with prefix caching is:

$$C_{\text{in,effective}} = c_{\text{in}} \cdot \left[ T_{\text{dyn}} + T_{\text{prefix}} \cdot \left( (1 - h_p) + h_p (1 - \delta_p) \right) \right]$$

**Rule of thumb:** Combining a $20\%$ semantic cache hit rate, $80\%$ prefix cache hit rate on system/tool schemas, and $70\%$ routing to a $10\times$ cheaper small model regularly cuts inference bills by **$75\%$–$85\%$**.

### C. GPU Memory, GQA KV Cache, & Fleet Sizing

To size self-hosted GPU clusters on the whiteboard, evaluate **three independent bounds** and take the maximum:

1. **Model Weights + Overhead VRAM ($M_{\text{static}}$):**
   For $P$ parameters stored at $b_w$ bytes/param ($2\text{ B}$ for FP16/BF16, $1\text{ B}$ for FP8/INT8, $0.5\text{ B}$ for INT4):
   $$M_{\text{weights}} = P \cdot b_w$$
   Add $\sim 10\%$–$15\%$ for activations, CUDA graphs, and PagedAttention block metadata. If $M_{\text{weights}}$ approaches or exceeds one GPU's HBM (e.g., $80\text{ GB}$ H100), shard across $N_{\text{TP}}$ GPUs inside a single NVLink node ($N_{\text{TP}} \in \{2, 4, 8\}$; never cross nodes with TP because of 2 all-reduces per layer!).

2. **KV Cache Memory per Token & Concurrency Bound:**
   With Grouped-Query Attention (GQA) having $L$ layers, $n_{\text{kv}}$ key-value heads, head dimension $d_h$, and KV precision $b_{\text{kv}}$ bytes:
   $$M_{\text{KV/tok}} = 2 \cdot L \cdot n_{\text{kv}} \cdot d_h \cdot b_{\text{kv}}$$
   Notice the factor of $2$ (Key + Value). For a sequence of total length $S = T_{\text{in}} + T_{\text{out}}$, memory per active sequence is $M_{\text{seq}} = S \cdot M_{\text{KV/tok}}$. Thus, max concurrent sequences on a replica with free KV memory $M_{\text{KV\_pool}}$ is:
   $$B_{\text{max}} = \left\lfloor \frac{M_{\text{KV\_pool}}}{S_{\text{avg}} \cdot M_{\text{KV/tok}}} \right\rfloor$$

3. **Compute (Prefill) vs. HBM Bandwidth (Decode) Bound:**
   - **Prefill** is compute-bound (FLOPs $\approx 2 \cdot P \cdot T_{\text{in}}$):
     $$\text{TTFT}_{\text{compute}} \approx \frac{2 \cdot P \cdot T_{\text{in}}}{\text{TFLOPS}_{\text{effective}} \cdot \eta_{\text{MFU}} \cdot N_{\text{TP}}}$$
   - **Decode** reads all weights + batch KV cache per generated token (HBM-bandwidth-bound):
     $$\text{TPOT} \approx \frac{P \cdot b_w + B \cdot S_{\text{avg}} \cdot M_{\text{KV/tok}}}{\text{BW}_{\text{HBM}} \cdot \eta_{\text{BW}} \cdot N_{\text{TP}}}$$
   Total GPUs required (with $30\%$ headroom for traffic variance and rolling deploys):
   $$N_{\text{GPU}} = 1.3 \times \max\left( N_{\text{concurrency}}, \; N_{\text{prefill\_FLOPs}}, \; N_{\text{decode\_BW}} \right) \times N_{\text{TP}}$$

### D. Vector & Hybrid Search Storage Math

For $N_c$ chunks of embedding dimension $d$ at $b_e$ bytes per dimension:

$$M_{\text{raw}} = N_c \cdot d \cdot b_e$$

With an HNSW graph of degree $M_{\text{hnsw}}$ (typically $16$ or $32$, storing up to $2 M_{\text{hnsw}}$ bidirectional 4-byte IDs at layer 0 plus upper layers) and metadata/BM25 inverted index:

$$M_{\text{HNSW}} \approx N_c \cdot \left( d \cdot b_e + 8 \cdot M_{\text{hnsw}} + M_{\text{meta}} \right) \times F_{\text{rep}}$$

Scalar quantization (`int8`, $b_e = 1$) shrinks vector RAM $4\times$, and binary quantization ($b_e = 1/8$) shrinks it $32\times$ (rescoring top-$4k$ from NVMe).

---

## 3. Worked Numerical Example

**Scenario:** Internal & product AI assistant with **500,000 DAU**, **6 requests/user/day**, **$5\times$ peak burst factor**, avg **$2{,}500$ input tokens** ($2{,}000$ shared system/tool prefix + $500$ dynamic query/RAG), avg **$300$ output tokens**, $p_{95}$ generation duration **$W = 3.5\text{ s}$**.

### Step 1: Throughput & Concurrency
- **Daily requests:** $N_{\text{req}} = 500{,}000 \times 6 = 3{,}000{,}000\text{ req/day}$
- **Average QPS:** $3{,}000{,}000 / 86{,}400 \approx \mathbf{34.7\text{ QPS}}$
- **Peak QPS ($5\times$):** $34.7 \times 5 \approx \mathbf{174\text{ QPS}}$
- **Peak Active Concurrency (Little's Law):**
  $$L_{\text{concurrent}} = 174\text{ QPS} \times 3.5\text{ s} \approx \mathbf{609\text{ concurrent requests}}$$

### Step 2: Token Spend — Baseline vs. Optimized
Assume Frontier model prices at $\$3.00 / 1\text{M}$ input, $\$15.00 / 1\text{M}$ output; Small model at $\$0.25 / 1\text{M}$ input, $\$1.00 / 1\text{M}$ output.

1. **Naive Frontier Baseline:**
   $$C_{\text{req}} = 2{,}500 \times \$3 \times 10^{-6} + 300 \times \$15 \times 10^{-6} = \$0.0075 + \$0.0045 = \$0.0120$$
   $$\text{Daily Cost} = 3\text{M} \times \$0.0120 = \mathbf{\$36{,}000/\text{day}} \; (\$1.08\text{M/month})$$

2. **Optimized Pipeline** ($h_s = 0.20$ semantic cache hit, $h_p = 0.85$ prefix cache hit with $\delta_p = 0.90$ discount on the $2{,}000$-token prefix, $p_s = 0.70$ routed to small model):
   - Effective input tokens billed at full rate per uncached request:
     $$T_{\text{in,eff}} = 500 + 2{,}000 \times (0.15 + 0.85 \times 0.10) = 500 + 470 = 970\text{ eq. tokens}$$
   - Frontier cost/req: $970 \times 3\times 10^{-6} + 300 \times 15\times 10^{-6} = \$0.00291 + \$0.00450 = \$0.00741$
   - Small cost/req: $970 \times 0.25\times 10^{-6} + 300 \times 1\times 10^{-6} = \$0.00024 + \$0.00030 = \$0.00054$
   - Blended uncached cost: $0.70(\$0.00054) + 0.30(\$0.00741) = \$0.00260/\text{req}$
   - After $20\%$ semantic cache ($1 - h_s = 0.80$):
     $$\text{Daily Cost} = 3\text{M} \times 0.80 \times \$0.00260 = \mathbf{\$6{,}240/\text{day}} \; (\mathbf{82.7\%\text{ savings}})$$

### Step 3: Self-Hosted GPU Fleet Sizing (70B FP8 Model on H100 80 GB)
Suppose we self-host the 70B frontier tier (handling the $30\%$ hard traffic = $174 \times 0.80 \times 0.30 \approx 42\text{ peak QPS}$, concurrency $L \approx 42 \times 3.5 \approx 147$).
- **Model specs (Llama-3-70B class):** $L=80, n_{\text{kv}}=8$ (GQA), $d_h=128$, FP8 weights ($b_w = 1\text{ B}$), FP8 KV ($b_{\text{kv}} = 1\text{ B}$).
- **TP=4 Replica (half an 8$\times$H100 node):**
  - Total HBM = $4 \times 80 = 320\text{ GB}$.
  - Weights + overhead: $70\text{ GB} + 24\text{ GB (activations/CUDA graphs)} = 94\text{ GB}$.
  - Available KV pool: $M_{\text{KV\_pool}} = 320 - 94 = \mathbf{226\text{ GB}}$.
- **KV per sequence** (at $S = 2{,}800$ tokens):
  $$M_{\text{KV/tok}} = 2 \times 80 \times 8 \times 128 \times 1 = 163{,}840\text{ B} = 160\text{ KiB/tok}$$
  $$M_{\text{seq}} = 2{,}800 \times 160\text{ KiB} = 448{,}000\text{ KiB} = \mathbf{437.5\text{ MiB/seq}} \; (\mathbf{0.427\text{ GiB/seq}})$$
- **Max sequences per TP=4 replica (VRAM bound):** $226\text{ GiB} / 0.4272\text{ GiB} \approx \mathbf{529\text{ seqs}}$ (cap at $B=128$–$192$ to protect TPOT).
- **TPOT check at $B=128$:** H100 SXM BW $= 3.35\text{ TB/s}$, TP=4 effective BW at $\eta_{\text{BW}} = 0.70$: $4 \times 3.35 \times 0.70 = 9.38\text{ TB/s}$.
  Bytes read per step = $70\text{ GB} + 128 \times 0.459\text{ GB} \approx 128.7\text{ GB}$ (using exact decimal $458.8\text{ MB/seq}$).
  $$\text{TPOT} \approx \frac{128.7\text{ GB}}{9{,}380\text{ GB/s}} \approx \mathbf{13.7\text{ ms/token}} \quad (\approx 73\text{ tok/s/user})$$
- **Prefill throughput check:** Total uncached tokens per request $\approx 800\text{ tok}$ (with $85\%$ prefix cache hit). Total peak prefill demand $= 42\text{ QPS} \times 800 = 33{,}600\text{ tok/s}$. One TP=4 H100 FP8 replica ($\approx 4\text{ GPUs} \times 1{,}979\text{ TFLOPS} \times 0.40\text{ MFU} \approx 3{,}166\text{ TFLOPS}$) processes $3{,}166\times 10^{12} / (2 \times 70\times 10^9) \approx 22{,}600\text{ prefill tok/s}$. So 2 replicas (one 8$\times$H100 node) handle prefill, and with $N+1$ HA we deploy **2 nodes (16 H100s = 4 TP=4 replicas)** — comfortable headroom for spikes and rolling deploys.

### Step 4: Vector Index Sizing (50M Chunks, 1024-d)
- Raw float32: $50\times 10^6 \times 1024 \times 4\text{ B} = 204.8\text{ GB}$.
- With `int8` quantization ($1\text{ B/dim}$) + HNSW ($M=16 \implies 128\text{ B/vec}$) + $200\text{ B}$ metadata:
  $$50\times 10^6 \times (1024 + 128 + 200)\text{ B} \approx 67.6\text{ GB/replica}$$
- With $2\times$ replication + $1.3\times$ OS/segment headroom $\implies \mathbf{\sim 176\text{ GB RAM}}$ (easily fits on 3 $\times$ 64 GB memory nodes).

---

## 4. Minimal Code Pattern

A clean Python back-of-the-envelope sanity checker to verify whiteboard estimates during system design reviews or capacity planning:

```python
from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class TrafficProfile:
    dau: int
    reqs_per_user: float
    peak_multiplier: float
    avg_prefix_tokens: int
    avg_dynamic_tokens: int
    avg_output_tokens: int
    p95_duration_s: float


@dataclass(frozen=True)
class ModelHardwareSpec:
    params_b: float
    bytes_per_weight: float
    layers: int
    kv_heads: int
    head_dim: int
    bytes_per_kv: float
    gpu_hbm_gb: float
    gpu_bw_tb_s: float
    gpu_tflops: float
    tp_size: int


def run_bote_sizing(traffic: TrafficProfile, hw: ModelHardwareSpec) -> dict[str, float]:
    daily_reqs = traffic.dau * traffic.reqs_per_user
    avg_qps = daily_reqs / 86_400
    peak_qps = avg_qps * traffic.peak_multiplier
    concurrency = peak_qps * traffic.p95_duration_s

    # Static VRAM + KV pool on one TP replica
    total_hbm_gb = hw.tp_size * hw.gpu_hbm_gb
    weights_gb = hw.params_b * hw.bytes_per_weight
    overhead_gb = weights_gb * 0.20 + 8.0 * hw.tp_size  # activations, CUDA graphs
    kv_pool_gb = max(0.0, total_hbm_gb - weights_gb - overhead_gb)

    kv_bytes_per_tok = 2 * hw.layers * hw.kv_heads * hw.head_dim * hw.bytes_per_kv
    seq_len = traffic.avg_prefix_tokens + traffic.avg_dynamic_tokens + traffic.avg_output_tokens
    kv_gb_per_seq = (seq_len * kv_bytes_per_tok) / (1024 ** 3)
    max_seqs_vram = math.floor(kv_pool_gb / kv_gb_per_seq) if kv_gb_per_seq > 0 else 0

    # Bandwidth-bound decode check at target batch=64
    batch = min(64, max(1, max_seqs_vram))
    bytes_per_step_gb = weights_gb + batch * kv_gb_per_seq
    eff_bw_gb_s = hw.tp_size * hw.gpu_bw_tb_s * 1000 * 0.70  # 70% BW efficiency
    tpot_ms = (bytes_per_step_gb / eff_bw_gb_s) * 1000

    # Prefill compute check (assuming 80% prefix cache hit)
    uncached_in = traffic.avg_dynamic_tokens + 0.20 * traffic.avg_prefix_tokens
    eff_flops = hw.tp_size * hw.gpu_tflops * 1e12 * 0.40  # 40% MFU
    prefill_tok_per_s = eff_flops / (2 * hw.params_b * 1e9)

    decode_tok_s_per_replica = (batch / (tpot_ms / 1000))
    replicas_for_decode = math.ceil((peak_qps * traffic.avg_output_tokens) / decode_tok_s_per_replica)
    replicas_for_prefill = math.ceil((peak_qps * uncached_in) / prefill_tok_per_s)
    replicas_for_kv = math.ceil(concurrency / max(1, max_seqs_vram))

    needed_replicas = math.ceil(1.3 * max(replicas_for_decode, replicas_for_prefill, replicas_for_kv))
    return {
        "avg_qps": round(avg_qps, 1),
        "peak_qps": round(peak_qps, 1),
        "peak_concurrency": round(concurrency, 1),
        "kv_pool_gb": round(kv_pool_gb, 1),
        "kv_mb_per_seq": round(kv_gb_per_seq * 1024, 1),
        "max_seqs_per_replica": max_seqs_vram,
        "tpot_ms_at_b64": round(tpot_ms, 2),
        "prefill_tok_s_replica": round(prefill_tok_per_s, 0),
        "total_gpus_with_ha": needed_replicas * hw.tp_size,
    }


if __name__ == "__main__":
    t = TrafficProfile(500_000, 6, 5.0, 2000, 500, 300, 3.5)
    h100_fp8_tp4 = ModelHardwareSpec(
        params_b=70.0, bytes_per_weight=1.0, layers=80, kv_heads=8, head_dim=128,
        bytes_per_kv=1.0, gpu_hbm_gb=80.0, gpu_bw_tb_s=3.35, gpu_tflops=1979.0, tp_size=4
    )
    print(run_bote_sizing(t, h100_fp8_tp4))
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

### Key Architectural Decision Matrix

| Decision Axis | Default Production Choice | When to Deviate |
|---|---|---|
| **Knowledge Injection** | **RAG** (hybrid BM25 + dense + rerank) | **Fine-tuning/LoRA** only for behavior, tone, schema adherence, or ultra-stable domain jargon — never for mutable facts |
| **Control Flow** | **Deterministic Workflow** (router -> fixed DAG) | **Open-ended Agent Loop** only when step count/tools cannot be known upfront (coding, deep research) — always cap steps |
| **Model Hosting** | **Hybrid** (self-hosted small/mid + managed frontier burst) | **Pure Managed API** below ~2–5M tokens/day or uncertain PMF; **Pure Self-Hosted** under air-gapped/HIPAA/IP mandates |
| **Evaluation Strategy** | **Offline Golden Set + Component Gates + Online Canary** | Never rely on LLM-as-a-judge alone without calibrating against 100–200 human-annotated examples |

### Common Interview Curveballs & Recovery Playbook

| Curveball Thrown at Minute 30 | What Breaks First | Recovery Move to Articulate |
|---|---|---|
| **"Traffic just jumped 10x."** | Provider RPM/TPM limits (429 retry storms), KV cache saturation, DB connection pools | Add client-side token-bucket + jittered failover across providers, semantic caching on hot intents, shed batch/low-priority lanes |
| **"Cut inference budget by 50% tomorrow."** | Output tokens & frontier model spend | Measure utilization first -> enforce strict `max_tokens` + prompt cache -> 70/30 small/frontier router -> FP8/INT4 quantization -> distill frequent tasks |
| **"TTFT p99 spiked 8x, p50 is unchanged."** | Queueing / head-of-line blocking, cache eviction, single throttled GPU | Do NOT blindly add GPUs: decompose `queue_ms` vs `prefill_ms`, isolate long prompts via chunked prefill or separate pool, check prefix cache hit rate |
| **"Zero external API calls allowed (strict data residency)."** | Model quality & GPU ops complexity | Deploy quantized open-weights (70B/32B FP8 + 8B router) inside private VPC, self-host embedding + cross-encoder + PII scrubber, size TP replicas |
| **"Users can now mutate production records."** | Prompt injection, IDOR, duplicate writes | Move identity & policy logic out of prompt into server code, derive auth from session token, add idempotency keys + deterministic HITL thresholds |

### Evaluation Blueprint (Every System Needs All 4 Layers)

1. **Component Evals (Unit Tests):** Retrieval Recall@50, Cross-Encoder nDCG@8, Router Intent F1, Tool-Schema Validity, Zero-IDOR / Zero-ACL-Leak CI assertions.
2. **End-to-End Offline Eval:** 200–500 stratified queries (head, tail, adversarial, unanswerable) measuring Faithfulness, Answer Correctness, and Abstention Accuracy via calibrated LLM-as-a-judge + programmatic checks.
3. **Shadow & Canary Rollout:** Replay production traffic silently on new model/prompt versions to detect style/latency shifts before exposing 1%–5% live users.
4. **Online Business & Implicit Failure Signals:** Track **edit-and-resend rate**, **7-day reopen rate**, **mid-turn hang-ups**, **citation click-through**, and **unit cost per resolved task** — never rely on thumbs-up/down alone ($\sim 1\%$–$3\%$ response bias).

---

## 6. Interview Angles

### Q1: Why use Little's Law ($L = \lambda W$) instead of just QPS when sizing an LLM serving tier? [Easy]

**A:** Traditional stateless web APIs serve requests in 10–50ms, so memory per in-flight request is negligible. In streaming LLM inference, a request stays resident in GPU HBM for the entire $2$–$10\text{ s}$ decode window, holding hundreds of megabytes of KV cache blocks until the final EOS token. Peak QPS $\times$ $p_{95}$ completion duration determines active KV occupancy and WebSocket/worker connection counts — if you size only for average token throughput without Little's Law concurrency, KV cache fills up during bursts and triggers costly recompute preemptions.

**Cross-questions to expect:**
- *What happens in vLLM/SGLang when active concurrency exceeds the KV block pool?* -> The scheduler preempts lower-priority/newer sequences by either swapping KV blocks to CPU DRAM (adding PCIe stall latency) or recomputing their prefill later, creating sharp $p_{99}$ TTFT spikes and wasted FLOPs.
- *How do you bound $W$ so one user cannot pin KV slots indefinitely?* -> Enforce per-route `max_tokens` caps, idle streaming timeouts, and per-tenant active KV block quotas at the admission gateway.

**Trap:** Computing GPU count from `daily_tokens / 86400` without applying peak multipliers or checking the HBM KV concurrency bound during long-context spikes.

---

### Q2: When asked to cut serving cost by 40% without hurting quality, in what order do you apply optimizations? [Medium]

**A:** Order interventions by **savings per unit of risk and engineering complexity**:
1. **Fix utilization & waste first (zero quality risk):** Rightsize over-provisioned peak fleets with autoscaling, enable continuous batching, cap verbose output tokens, and fix retry storms.
2. **Prefix/KV caching + semantic caching (low risk):** Cache shared system prompts/tool schemas (often $60\%$–$90\%$ cheaper input tokens) and exact/semantic hits for repetitive FAQs with version-linked invalidation.
3. **Quantization (FP8 / INT8 / AWQ INT4) (low-medium risk):** Halving weight precision doubles effective HBM bandwidth for decode and frees massive KV space for larger batch sizes; validate on task-level evals, not perplexity alone.
4. **Model-tier routing / cascades (medium risk):** Route $60\%$–$80\%$ of easy queries to a $10\times$ smaller model; carefully monitor false-negative misroutes and escalation latency.
5. **Distillation & Spot Batch Tiers (higher effort):** Distill high-volume repetitive workflows once human/teacher traces accumulate; shift non-urgent jobs to Batch APIs or preemptible GPUs.

**Cross-questions to expect:**
- *Why do you say "validate quantization on task-level evals, not perplexity"?* -> Perplexity can move by $<0.1$ while structured JSON compliance, multi-hop reasoning, or rare tool-calling edge cases degrade sharply under aggressive INT4 quantization.
- *Where does speculative decoding fit in a cost-reduction plan?* -> Speculative decoding primarily reduces **latency (TPOT)** at low batch sizes by using spare compute cycles, and can actually *reduce* throughput / raise cost per token at high batch sizes where the GPU is already compute-saturated.

**Trap:** Jumping straight to "fine-tune a 7B model" or "add speculative decoding" before checking whether the fleet is simply sitting at 20% KV utilization or paying full price on uncached 4,000-token system prompts.

---

### Q3: An interviewer throws a mid-interview curveball: "Forget external APIs — our compliance team just banned data leaving our VPC. Keep the same latency and cost." How do you adapt? [Hard]

**A:** First, acknowledge what breaks immediately: you lose managed frontier reasoning quality and elastic burst absorption, and you inherit GPU capacity planning and ops burden. Adapt the architecture cleanly across three layers:
1. **Model Stack:** Replace the frontier API with an open-weights FP8/BF16 model (e.g., 70B-class or strong MoE like DeepSeek/Qwen-32B/72B) inside the VPC on TP=4/8 nodes for hard queries, paired with a self-hosted 7B–8B model on single GPUs for routing, classification, and simple RAG.
2. **Latency & Burst Protection:** Because spinning up new GPU nodes takes minutes (not milliseconds), size self-hosted pools for steady-state peak with warm standby replicas, enforce strict prefix caching (RadixAttention/APC) + chunked prefill, and add priority admission queues that shed async/batch jobs before interactive chat.
3. **Safety & Ops Parity:** Run local PII redaction (Presidio/regex + NER) and a local lightweight guardrail classifier (e.g., Llama-Guard/DeBERTa) in-VPC, and verify the open-weights model against the exact same offline golden eval set — adjusting prompts or adding a light LoRA adapter if format/tool adherence drops.

**Cross-questions to expect:**
- *At what daily volume does self-hosting actually beat managed API pricing?* -> Roughly **2M–5M+ tokens/day** of steady, predictable traffic (when utilization stays $>40\%$–$50\%$); below that, idle GPU hours make self-hosting *more* expensive than pay-per-token APIs.
- *What single hardware constraint limits self-hosting a 70B model in-VPC?* -> Total HBM capacity ($70\text{ B} \times 2\text{ B} = 140\text{ GB}$ in FP16) forces multi-GPU tensor parallelism within an NVLink node (2–4 GPUs in FP8, 4–8 in FP16) plus tight KV cache budgeting.

**Trap:** Claiming "we'll just swap the API URL to an open-source model on Kubernetes and it's cheaper" without addressing GPU autoscaling cold-start lag, TP node boundaries, or prompt/eval re-validation.

---

### Q4: How do you prove a newly proposed architectural component (e.g., cross-encoder reranker or query rewriter) actually belongs in the design? [Medium]

**A:** Frame every component as a **budget trade**: state the exact **latency cost**, **compute/dollar cost**, **failure surface added**, and the **specific metric** it moves on the offline eval set. For example: "Adding a cross-encoder reranker over top-50 candidates costs $\sim 80\text{ ms}$ on a T4/L4 GPU and ~$\$0.0001/\text{query}$, but raises Recall@8 by $+8$–$12$ points, allowing us to shrink passed context from 15 chunks to 6 chunks — which actually recovers $200\text{ ms}$ of LLM prefill and cuts token cost." Any component that cannot name its observable metric and ablation test should be cut from the baseline.

**Cross-questions to expect:**
- *What if an ablation shows Recall@8 increases $+6\%$, but E2E answer correctness stays flat?* -> Either the LLM already fails at a later bottleneck (e.g., bad prompt instructions or lost-in-the-middle), or the golden dataset's queries are too easy to test precision gains — inspect failure traces before paying the reranker latency tax in production.
- *How do you keep a query rewriter from introducing worse latency or drift?* -> Run it only on multi-turn follow-ups (skip on standalone single-turn queries), cap output at 40 tokens on a 3B–8B model, and track rewrite fidelity on coreference/ellipsis eval slices.

**Trap:** Designing by accumulation ("and we add query expansion, HyDE, GraphRAG, reranking, and NLI verification") until E2E latency hits 12 seconds and no one knows which stage helps or hurts.

---

## 7. Takeaways & Connections

- **Scope drives topology:** Risk tier, write capability, ACL boundaries, and freshness SLAs dictate architecture far more than model choice.
- **Do the arithmetic out loud:** QPS, Little's Law concurrency, cached vs. uncached tokens, GQA KV memory, and vector RAM immediately expose what will saturate first.
- **Optimize the big levers first:** Utilization, prompt caching, semantic caching, and model routing deliver $75\%$–$85\%$ cost reductions before complex training.
- **Design for partial failure & evals:** Every route needs an abstention/degrade contract, component-level metrics, and online outcome tracking.

### Case Study Index & Connected Modules
- **Case Studies:** [Enterprise ACL RAG](02-case-enterprise-acl-rag-assistant.md) · [Customer Support & Action Agent](03-case-customer-support-and-action-agent.md) · [AI Coding Assistant & Agent](04-case-ai-coding-assistant-and-agent.md) · [Real-Time Voice Agent](05-case-real-time-voice-agent.md) · [Multi-Tenant Inference Platform](06-case-multi-tenant-llm-inference-platform.md) · [Document Extraction Pipeline](07-case-document-extraction-and-multimodal-pipeline.md)
- **Foundations & Architecture:** [AI Application Architecture & Gateway](../13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md) · [Cost Modeling & Routing](../13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md) · [Serving Economics & Capacity Planning](../12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md)
- **Quick References:** [Cheatsheet — Numbers & Defaults](../CHEATSHEET.md) · [Flowcharts](../FLOWCHARTS.md) · [Tradeoffs Matrix](../18-interview-prep/02-tradeoffs-and-comparisons-matrix.md)
