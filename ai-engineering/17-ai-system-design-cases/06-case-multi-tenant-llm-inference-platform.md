---
module: "17 — AI System Design Cases"
topic: "AI System Design Cases"
subtopic: "Multi-Tenant LLM Inference Platform"
prerequisites: ["12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline", "12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving", "12-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy"]
difficulty: advanced
tags: ["system-design", "inference-platform", "vllm", "sglang", "disaggregated-serving", "multi-lora", "prefix-routing", "multi-tenancy", "case-study"]
status: unread
---
# Case: Multi-Tenant LLM Inference Platform

**Interview Prompt:** *Design a self-hosted multi-tenant GPU inference platform serving a 70B base model plus 500 tenant-specific LoRA adapters for 10,000 enterprise tenants. It serves two distinct workloads: (1) interactive streaming chat (p95 TTFT < 1.0s, p95 TPOT < 40ms) and (2) offline batch document summarization (long prompts, 4-hour SLA).*

```mermaid
flowchart TD
    subgraph Control["Control Plane (Out of Request Path)"]
        CFG["Tenant Quota & Tier Policy"] -->|"Async Push"| GW
        LORA_REG[("LoRA Registry (S3)<br/>500 Adapters")] -->|"Pre-stage to Host DRAM"| DEC_POOL
        AUTO["Goodput Autoscaler<br/>(KV Occupancy + Queue Depth)"] --> PRE_POOL
        AUTO --> DEC_POOL
        AUTO --> BAT_POOL
    end

    REQ["10,000 Tenants<br/>(Interactive + Batch)"] --> GW["AI Gateway<br/>(Auth · Token-Bucket Admission · Per-Tenant KV Cap)"]
    GW -->|"Priority Shedding"| RTR["Prefix-Affinity & Load-Aware Router<br/>(Tenant-Keyed Radix Hash + KV Pressure Score)"]

    RTR -->|"Interactive Chat"| PRE_POOL["Prefill Pool (Compute-Bound)<br/>(FP8 · TP=4 · Chunked Prefill · Radix KV Cache)"]
    PRE_POOL ==>|"KV Cache Transfer<br/>(NVLink / InfiniBand RDMA)"| DEC_POOL["Decode Pool (Bandwidth-Bound)<br/>(Continuous Batching · Multi-LoRA SGMV · 3-Tier Cache)"]
    DEC_POOL -->|"SSE Stream"| REQ

    RTR -->|"Batch Summarization"| BAT_POOL["Isolated Batch Pool<br/>(Spot/Preemptible GPUs · High Throughput · Shed First)"]
    BAT_POOL -->|"Async Webhook / S3"| REQ
```

## 1. The Problem & Intuition

In platform infrastructure interviews, the model is fixed — your job is **fleet behavior under bursty skew, multi-tenant interference, and hard hardware physics**. Serving interactive chat alongside 32k-token batch summarization across 10,000 tenants on naive round-robin vLLM replicas fails catastrophically for four structural reasons:

1. **Prefill-into-Decode Head-of-Line Blocking:** A single 32k-token summarization prefill monopolizes GPU compute for hundreds of milliseconds, causing every co-located chat user's TPOT to freeze past 40ms.
2. **Round-Robin Prefix Cache Destruction:** Spreading a tenant's multi-turn requests uniformly across $N$ replicas lowers KV prefix cache hit rates to $1/N$, wasting prefill FLOPs and blowing TTFT.
3. **Cross-Tenant Timing Side Channels:** Sharing prefix cache blocks globally across tenants lets Tenant B probe whether Tenant A recently queried a secret prefix (`200ms TTFT` vs `850ms TTFT`).
4. **Adapter & KV Noisy Neighbors:** Loading 500 LoRAs ($>100\text{ GB}$) overflows GPU HBM, while one tenant flooding 64k contexts starves KV blocks and forces fleet-wide preemptions.

### Clarifying Questions & Target Requirements

| Dimension | Agreed Scope & Target | Design Consequence |
|---|---|---|
| **Model & Adapters** | 70B FP8 base + 500 LoRAs ($r=32$); 50 active hot, 450 long-tail | TP=4 inside NVLink node; 3-tier LoRA cache (HBM -> DRAM -> S3) + SGMV |
| **Interactive SLO** | $p_{95}$ **TTFT $< 1.0\text{ s}$** (bucketed by prompt length), $p_{95}$ **TPOT $< 40\text{ ms}$** | Disaggregated P/D (or isolated pool + chunked prefill) + prefix-affinity router |
| **Batch SLA** | Long prompts (16k–32k tok), 4-hour completion SLA | Dedicated batch pool on preemptible/spot nodes; shed/pause first on spike |
| **Multi-Tenancy** | 10,000 tenants (power-law skew); strict KV & timing isolation | Token-bucket admission (tokens, not RPM!), per-tenant KV caps, `(tenant_id, hash)` prefix keys |
| **Scale Target** | Peak ~150 interactive QPS (2k in / 300 out) + ~30k batch tok/s | Size independently for prefill FLOPs, decode HBM bandwidth, and KV HBM pool |

---

## 2. First-Principles Mechanics & Math

### Bottleneck 1: Inference Physics — Why Disaggregate Prefill & Decode?

On an NVIDIA H100 SXM GPU ($1{,}979\text{ TFLOPS FP8}$, $3.35\text{ TB/s HBM3}$), the hardware arithmetic intensity knee is:

$$I_{\text{ridge, FP8}} = \frac{1{,}979 \times 10^{12}\text{ FLOP/s}}{3.35 \times 10^{12}\text{ B/s}} \approx \mathbf{591\text{ FLOPs/byte}}$$

- **Prefill ($B \times S_{\text{in}}$ tokens simultaneously):** Reads weights once ($P$ bytes FP8) and performs $2 P \cdot (B S_{\text{in}})$ FLOPs $\implies$ arithmetic intensity $\approx 2 B S_{\text{in}} \gg 591$ (**severely compute-bound**).
- **Decode ($1$ token per $B$ active sequences):** Must stream all $P$ weight bytes plus KV cache bytes from HBM on every token step $\implies$ arithmetic intensity $\approx 2B \ll 591$ (**severely HBM-bandwidth-bound** up to batch $B \approx 295$!).

**Disaggregation vs. Chunked Prefill Decision Criterion:**
- **Single-node / moderate load:** Use **Chunked Prefill** (Sarathi-Serve / vLLM v1 / SGLang) slicing long prefills into $512$-token chunks piggybacked onto decode steps — eliminates 90% of stall with zero extra infra complexity.
- **Multi-node heterogeneous workload (here):** Co-locating 32k summarization prefills with low-TPOT chat decode either drops decode batch utilization or explodes tail latency. **Prefill/Decode (P/D) Disaggregation** places prefill on high-FLOP compute nodes (small batch, TP=4) and streams KV blocks over **InfiniBand / RoCE RDMA ($400\text{ Gbps} = 50\text{ GB/s}$)** to decode nodes (large batch, continuous batching).
  - **Mathematical condition:** Disaggregation pays off strictly when KV transfer time is smaller than prefill interference / recompute time:
    $$T_{\text{xfer}} = \frac{S_{\text{in}} \cdot M_{\text{KV/tok}}}{\text{BW}_{\text{RDMA}}} \ll T_{\text{prefill\_stall}}$$

### Bottleneck 2: Tenant-Isolated Prefix-Affinity Routing & Bounded Load

At serving runtime (SGLang RadixAttention / vLLM Automatic Prefix Caching), prefix blocks are stored in a radix tree. To eliminate **cross-tenant timing side channels**, every radix node and router hash key **must include `tenant_id`**:

$$K_{\text{prefix}} = \text{SHA256}\left(\text{tenant\_id} \,\|\, \text{adapter\_id} \,\|\, \text{token\_prefix}[0:k]\right)$$

If all requests for a massive tenant with a shared 8k prefix hashed strictly to one replica, that replica would melt down. Solve with **Prefix-Affinity + Bounded-Load Scoring** in the data-plane router (updated via lightweight 50ms heartbeats from workers):

$$\text{Score}(r) = w_1 \cdot \text{EstCacheHitRatio}(r, K_{\text{prefix}}) - w_2 \cdot \text{KVUtil}(r) - w_3 \cdot \text{QueueTokens}(r)$$

When `KVUtil(r) > 0.85` (overload threshold), the router gracefully spills to the next best replica in a consistent-hash ring (`Power-of-Two-Choices`), maintaining high cache hits without hot-spotting!

### Bottleneck 3: Multi-LoRA Serving (SGMV), 3-Tier Adapter Caching & Noisy-Neighbor Isolation

**LoRA Memory Footprint:**
For rank $r = 32$, adapted projections across $L=80$ layers of a 70B model (QKV+O + Gate/Up/Down MLPs, effective $d_{\text{sum}} \approx 45{,}000$ per layer across $7$ matrices):

$$M_{\text{LoRA}} \approx 2 \cdot L \cdot r \cdot d_{\text{sum}} \cdot b_{\text{FP16}} \approx 2 \times 80 \times 32 \times 45{,}000 \times 2\text{ B} \approx \mathbf{460\text{ MB}} \quad (\text{or } \sim 160\text{ MB at } r=16\text{ / attention-only})$$

500 LoRAs $\times 250\text{ MB avg} \approx \mathbf{125\text{ GB}}$ — they cannot all reside in GPU HBM simultaneously alongside KV cache!
- **3-Tier LoRA Hierarchy:** Pin top-32 hot adapters ($8\text{ GB}$) in GPU HBM LRU slots; cache all 500 adapters ($125\text{ GB}$) in **pinned CPU host DRAM** (transferring $250\text{ MB}$ over PCIe Gen5 at $64\text{ GB/s}$ takes only **$\sim 4\text{ ms}$**!); cold-fetch rare updates from S3/NVMe asynchronously.
- **Segmented Gather Matrix Multiplication (SGMV / Punica):** Compute $Y = X W_{\text{base}} + \text{SGMV}(X, \{A_i, B_i\})$ in a single fused kernel so one continuous batch of 64 sequences using 15 *different* tenant LoRAs executes in parallel without splitting batches!
- **Why NOT NVIDIA MIG for 70B?** MIG partitions a single 80 GB GPU into isolated $10\text{ GB}/20\text{ GB}/40\text{ GB}$ slices that **cannot span NVLink for Tensor Parallelism** and limit HBM below 70B weights! MIG is great for packing 1B–8B models per slice; for 70B multi-tenancy, isolate via **application-layer token-bucket quotas + per-tenant max active KV block ceilings** at admission control + separate interactive vs. batch node pools.

---

## 3. Worked Numerical Example

**1. 70B FP8 Replica Sizing (on 8$\times$H100 80 GB Nodes, TP=4 within NVLink):**
- Model weights (70B FP8): $70\text{ GB}$ ($17.5\text{ GB/GPU}$).
- Static overhead per TP=4 replica (CUDA graphs + activations + 32-slot hot LoRA HBM pool $8\text{ GB}$): $\sim 32\text{ GB}$ ($8\text{ GB/GPU}$).
- Total HBM across TP=4 $= 320\text{ GB} \implies$ **Available KV Pool $= 320 - 70 - 32 = \mathbf{218\text{ GB}}$**.
- **KV per Token (Llama-3-70B GQA: $L=80, n_{\text{kv}}=8, d_h=128$, FP8 KV $b_{\text{kv}}=1\text{ B}$):**
  $$M_{\text{KV/tok}} = 2 \times 80 \times 8 \times 128 \times 1 = 163{,}840\text{ B} = \mathbf{160\text{ KiB/tok}}$$
  At average interactive sequence length $S = 2{,}300\text{ tok}$ ($2\text{k in} + 300\text{ out}$):
  $$M_{\text{seq}} = 2{,}300 \times 160\text{ KiB} \approx \mathbf{359\text{ MiB/seq}}$$
  Max KV concurrency per TP=4 replica $= 218\text{ GiB} / 0.351\text{ GiB} \approx 621\text{ seqs}$ (capped at $B=160$ to guard TPOT and 32k context spikes).

**2. Disaggregated RDMA KV Transfer Speed Check:**
- A 2,000-token interactive prompt's KV cache $= 2{,}000 \times 160\text{ KiB} = \mathbf{312.5\text{ MB}}$.
- Over $400\text{ Gbps}$ InfiniBand RDMA ($50\text{ GB/s}$):
  $$T_{\text{xfer}} = \frac{0.3125\text{ GB}}{50\text{ GB/s}} \approx \mathbf{6.25\text{ ms}} \quad (\text{negligible vs } 1{,}000\text{ ms TTFT SLO!})$$

**3. Peak Interactive Fleet Sizing (150 QPS, 2,000 in [60% prefix cached], 300 out):**
- **Prefill Pool Demand:** Effective uncached tokens $= 150\text{ QPS} \times (2{,}000 \times 0.40) = \mathbf{120{,}000\text{ prefill tok/s}}$.
  One TP=4 H100 replica ($4 \times 1{,}979\text{ TFLOPS} \times 0.40\text{ MFU} = 3{,}166\text{ TFLOPS}$) processes $\frac{3{,}166 \times 10^{12}}{2 \times 70 \times 10^9} \approx \mathbf{22{,}600\text{ tok/s}}$.
  $\implies$ Prefill replicas needed $= \lceil 120{,}000 / 22{,}600 \rceil = 6$ replicas; with $1.3\times$ HA headroom $\implies$ **8 TP=4 prefill replicas (4 $\times$ 8-GPU nodes = 32 H100s)**.
- **Decode Pool Demand:** Output throughput $= 150\text{ QPS} \times 300 = \mathbf{45{,}000\text{ decode tok/s}}$; Little's Law concurrency (at $25\text{ ms}$ TPOT $\implies 7.5\text{ s}$ decode + TTFT $\approx 8\text{ s}$) $= 150 \times 8 = 1{,}200$ active sequences.
  At batch $B = 150$ per TP=4 decode replica: reads $70\text{ GB} + 150 \times 0.36\text{ GB} = 124\text{ GB}$ over $4 \times 3.35\text{ TB/s} \times 0.70 = 9.38\text{ TB/s} \implies \text{TPOT} \approx \mathbf{13.2\text{ ms/tok}}$ ($< 40\text{ ms}$ SLO!), yielding $150 / 0.0132 = \mathbf{11{,}360\text{ tok/s/replica}}$.
  Replicas needed $= \max(\lceil 45{,}000 / 11{,}360 \rceil, \lceil 1{,}200 / 150 \rceil) = 8$ replicas; with HA $\implies$ **10 TP=4 decode replicas (5 nodes = 40 H100s)**.
- **Batch Pool (30k tok/s on 4h SLA):** Runs on **2 $\times$ 8-GPU Spot/Preemptible nodes (16 H100s)** at high batch utilization, automatically preemptible when interactive pools scale under emergency spikes.

---

## 4. Minimal Code Pattern

Data-plane **Prefix-Affinity Router + Per-Tenant Token-Bucket & KV Block Quota Controller** (decoupled from the slow control plane so routers keep serving on last-known state if the control plane blips):

```python
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import time


@dataclass
class ReplicaState:
    replica_id: str
    kv_utilization: float        # 0.0..1.0
    queue_tokens: int
    hot_adapters: set[str]
    prefix_buckets: set[int]     # Bloom/set of recent tenant-keyed prefix hashes


@dataclass
class TenantQuota:
    tokens_per_sec: float
    burst_tokens: float
    max_active_kv_blocks: int
    tokens_avail: float = 0.0
    active_kv_blocks: int = 0
    last_refill: float = field(default_factory=time.monotonic)


class MultiTenantRouter:
    def __init__(self):
        self.quotas: dict[str, TenantQuota] = {}
        self.replicas: list[ReplicaState] = []

    def admit_request(self, tenant_id: str, est_total_tokens: int, tier: str) -> tuple[bool, str]:
        """Enforce fair-share on TOKENS and KV BLOCKS (never naive HTTP request count)."""
        q = self.quotas[tenant_id]
        now = time.monotonic()
        elapsed = now - q.last_refill
        q.tokens_avail = min(q.burst_tokens, q.tokens_avail + elapsed * q.tokens_per_sec)
        q.last_refill = now

        est_kv_blocks = (est_total_tokens + 15) // 16  # 16-tok PagedAttention blocks
        if q.active_kv_blocks + est_kv_blocks > q.max_active_kv_blocks:
            return False, "429: tenant active KV block ceiling exceeded"
        if q.tokens_avail < est_total_tokens:
            if tier == "batch":
                return False, "429: batch tier shed under token quota"
            return False, "429: tenant token rate limit exceeded"

        q.tokens_avail -= est_total_tokens
        q.active_kv_blocks += est_kv_blocks
        return True, "ok"

    def route_prefix_aware(self, tenant_id: str, adapter_id: str, prefix_tokens: list[int]) -> str:
        """
        Tenant-keyed prefix hash prevents cross-tenant TTFT timing side channels.
        Bounded-load penalty prevents hot-spotting when one tenant floods traffic.
        """
        key_bytes = f"{tenant_id}:{adapter_id}:{prefix_tokens[:256]}".encode()
        prefix_sig = int(hashlib.blake2b(key_bytes, digest_size=8).hexdigest(), 16)

        best_id, best_score = "", float("-inf")
        for r in self.replicas:
            if r.kv_utilization > 0.92:  # Overload guard: spill to healthy replicas
                continue
            cache_bonus = 1.0 if prefix_sig in r.prefix_buckets else 0.0
            lora_bonus = 0.35 if adapter_id in r.hot_adapters else 0.0
            load_penalty = 1.8 * r.kv_utilization + (r.queue_tokens / 100_000.0)
            score = cache_bonus + lora_bonus - load_penalty
            if score > best_score:
                best_score, best_id = score, r.replica_id

        if not best_id:
            raise RuntimeError("503: all replicas above KV saturation watermark")
        return best_id
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

### SLOs & Observability (Goodput Over GPU Utilization)

Never trigger alerts on `nvidia-smi` GPU utilization (`95%` looks busy even during severe memory-bandwidth stalling or KV thrashing). Measure:
- **Goodput:** Tokens/sec delivered strictly by requests meeting **both** bucketed TTFT SLO and TPOT SLO.
- **Bucketed TTFT:** Track $p_{50}/p_{95}/p_{99}$ separately for `<1k`, `1k–8k`, and `8k–32k` prompts so long-prompt mixes don't silently mask short-prompt regressions.
- **KV Preemption Rate & Prefix Hit Rate:** Spikes in KV swap/recompute preemptions predict tail-latency cliffs minutes before HTTP 504s appear.

### Tradeoffs & Failure Modes

| Failure Mode | What Breaks First | Diagnostic Signal | Mitigation |
|---|---|---|---|
| **p50 Flat, p99 8x Worse (No Deploys)** | Queueing, long-prompt spike, cache eviction, or throttled/ECC-degraded GPU | Decompose `queue_ms` vs `prefill_ms`; isolate by replica ID & prompt length | Evict bad/ECC GPU from pool; isolate long contexts; stop cache thrashing |
| **LoRA Adapter Thrash** | 200 different tenants hit one replica simultaneously -> PCIe copy stalls | `lora_miss_rate` + PCIe H2D stall metric | Route by `adapter_id` affinity; expand pinned CPU DRAM tier; SGMV batching |
| **Batch Job Starves Chat** | Shared GPU pool runs 32k summarization prefills -> chat TPOT freezes | `batch_prefill_ms` correlates with `chat_tpot_p99` | Physically separate Interactive vs. Batch pools (or strict priority + chunked prefill) |
| **Cross-Tenant Timing Leak** | Global prefix cache lets attacker infer whether victim queried secret phrase | TTFT variance probes across tenants | **Key every radix node by `tenant_id`** |
| **TP Crosses Node Boundary** | K8s topology spread places TP=4 across 2 PCIe/Ethernet nodes -> 10x slower | All-reduce collective latency spikes $>10\times$ | Enforce `nvidia.com/nvlink` node affinity + topology-aware K8s scheduler |
| **Wedged GPU Passes `/health`** | HTTP server alive while CUDA kernel deadlocked on NCCL barrier | Zero progress on active request counters while HTTP 200 | Health probe runs synthetic 1-token heartbeat inference or token-progress watchdog |

---

## 6. Interview Angles

### Q1: "TTFT p50 is unchanged since last week, but p99 is 8x worse with no deploys. Walk me through debugging this." [Hard]

**A:** A flat $p_{50}$ with an $8\times$ $p_{99}$ regression rules out uniform model slowdowns and points directly to **queueing, tenant/traffic skew, cache eviction, or a subset of unhealthy GPUs**. I diagnose in cheapest-to-verify order:
1. **Decompose `queue_ms` vs. `prefill_ms`:** Tells immediately whether requests are stuck waiting (saturation/HoL blocking) or running slower on GPU.
2. **Group $p_{99}$ by `replica_id` and node:** If localized to 1–2 replicas -> thermal throttling, ECC memory errors, or a straggler card inside a TP=4 group.
3. **Correlate against `prompt_length` and `tenant_id`:** A single tenant onboarding 32k-token prompts shifts tail queueing without touching median chat traffic.
4. **Check Prefix-Cache Hit Rate & KV Preemption Rate:** If TTFT turned bimodal, a high-volume tenant (or batch job) is evicting everyone else's warm prefix blocks and triggering KV recompute preemptions.
5. **Only after diagnosing** do you add capacity or tune admission quotas — blindly adding replicas won't fix a wedged GPU or a cache-eviction thrash.

**Cross-questions to expect:**
- *You discover a single tenant started sending 32k prompts on the interactive tier. How do you stop them without breaking their valid contract?* -> Enforce per-tenant token-bucket + max active KV block ceilings at admission, dynamically route $>8\text{k}$ interactive prompts to dedicated long-context prefill replicas, or apply prompt-length-tiered SLOs.
- *Why can a single bad GPU pass Kubernetes readiness checks yet ruin p99?* -> Standard `/health` endpoints only check the FastAPI/Rust event loop, not whether CUDA worker threads or NCCL collectives are deadlocked — replace `/health` with a lightweight watchdog tracking time-since-last-decoded-token.

**Trap:** Responding "scale up replicas" as Step 1 without decomposing queue vs. prefill vs. per-replica telemetry.

---

### Q2: Should we disaggregate Prefill and Decode into separate GPU pools, or just use Chunked Prefill? [Hard]

**A:** Never give an unconditional "always disaggregate." Analyze the **physics vs. operational complexity** trade-off:
- **In favor of Disaggregation:** Prefill is compute-bound and bursty, while decode is bandwidth-bound and long-lived. Disaggregating removes prefill-into-decode stall interference completely and lets you pick asymmetric hardware/TP configurations (e.g., high-FLOP prefill nodes vs. high-HBM-BW decode nodes) and autoscale each independently.
- **Against Disaggregation:** You must transmit the entire prompt KV cache from prefill to decode nodes (`~312 MB` for 2k tokens on 70B FP8) — this **only pays off over NVLink or 400G InfiniBand/RoCE RDMA**, and adds dual-pool scheduling and KV-transfer failure modes.
- **Verdict:** For single-node / moderate traffic, **chunked prefill** solves $90\%$ of interference inside a single engine at a fraction of the complexity. Disaggregate at **multi-node scale with fast RDMA** when prompt lengths and output lengths vary wildly across workloads (e.g., long RAG/summarization mixed with interactive chat).

**Cross-questions to expect:**
- *What single measurement proves whether disaggregation pays off on your cluster?* -> Compare $T_{\text{KV\_transfer}}$ over your actual RDMA fabric against the prefill-induced TPOT stall / recompute overhead under peak mixed traffic.
- *Where does prefix caching live in a disaggregated P/D cluster?* -> Primarily on the **Prefill pool** (via RadixAttention + prefix-affinity routing), since the whole point of prefix caching is skipping redundant prefill compute before transferring the resulting KV blocks to Decode!

**Trap:** Recommending P/D disaggregation on standard 10 Gbps Ethernet VPC instances, where KV network transfer latency exceeds the prefill compute time it tried to save!

---

### Q3: Why is `tenant_id` mandatory inside the prefix cache key, and how do you avoid hot-spotting when one tenant accounts for 40% of QPS? [Medium]

**A:** Cross-tenant KV prefix sharing is a classic **timing side channel**: if Tenant A sends `"Confidential Project Apollo merger terms..."`, Tenant B can probe candidate phrases and detect an instant TTFT drop (`200ms` vs `800ms`) whenever their guess matches Tenant A's cached prefix in GPU HBM. Keying every radix tree node and router hash by `(tenant_id, adapter_id, token_prefix)` eliminates cross-tenant leakage completely. To prevent Tenant A (at 40% QPS) from overloading a single replica, use **bounded-load consistent hashing** (or our `EstCacheHitRatio - KVUtil` score): assign Tenant A a *virtual subset* of $k$ replicas (say 3–4 replicas out of 10), and automatically spill overflow requests when `KVUtil > 0.85`.

**Cross-questions to expect:**
- *Wait — what about an open, completely identical public system prompt used by all 10,000 tenants?* -> Only *explicitly flagged global platform prefixes* (controlled by the platform operator, zero user/tenant input) can optionally share a single read-only base root block if desired, while all user/tenant-supplied prefixes remain strictly `tenant_id`-isolated.
- *What happens to prefix cache efficiency when we load 500 LoRA adapters?* -> Notice base-model KV tensors depend *only* on base + LoRA weights up to each layer! Actually, **because LoRA modifies the K and V projections in every layer**, two different LoRA adapters produce **different** KV tensors for the exact same input text — which is another technical reason the prefix key *must* include `adapter_id`!

**Trap:** Caching KV blocks across different LoRA adapters just because the text string matched — producing silently corrupted attention states!

---

### Q4: Serving costs are $2M/year. Cut 40% ($800k/yr) without breaking interactive TTFT/TPOT SLOs. [Medium]

**A:** Sequence optimizations strictly by **ROI per unit of risk**, starting with measurement:
1. **Audit Goodput & Utilization First:** Most fleets run at $<35\%$ useful goodput due to over-provisioned peak sizing; rightsize with KV-occupancy autoscaling and pack off-peak/batch workloads onto **Spot/Preemptible GPUs** (zero quality risk, ~20–30% savings immediately).
2. **FP8 Weights + FP8 KV Cache:** Halving weight and KV precision from BF16 to FP8 doubles effective decode memory bandwidth and doubles KV concurrency per GPU — compounding throughput on the exact same H100 count (~30–40% GPU savings; gate on task evals, not perplexity alone).
3. **Tenant-Isolated Prefix Caching + Prompt Compression:** Eliminate redundant prefill compute on multi-turn chat and system prompts.
4. **Distillation / Model-Tier Cascading:** Route simple classification/FAQ tenant traffic to an 8B/32B model (can co-locate on MIG slices or cheaper L40S nodes), reserving 70B strictly for hard reasoning.

**Cross-questions to expect:**
- *Why not apply Speculative Decoding first to save 40% cost?* -> Speculative decoding lowers latency at low batch sizes by burning spare FLOPs, **not** peak serving cost at high batch sizes (at $B=128$, extra draft verification compute often *lowers* total throughput).
- *How do you verify FP8 KV quantization didn't break long-context retrieval?* -> Run needle-in-a-haystack and structured JSON/tool-calling benchmarks across 16k–32k contexts before cutting over.

**Trap:** Proposing speculative decoding or INT4 quantization as silver bullets before fixing idle capacity, uncached prefills, and spot-tier batch offloading.

---

## 7. Takeaways & Connections

- **Physics dictates topology:** Prefill is compute-bound and decode is HBM-bandwidth-bound — isolate interactive chat from 32k batch jobs via chunked prefill (single-node) or RDMA P/D disaggregation (multi-node).
- **Route with tenant isolation + bounded load:** Key radix caches by `(tenant_id, adapter_id, prefix)` to block timing side channels and LoRA KV corruption, spilling replicas above 85% KV occupancy.
- **Measure Goodput, not raw `nvidia-smi`:** Enforce admission quotas on tokens and active KV blocks, cache LoRAs across HBM -> Host DRAM -> S3 with SGMV batching, and keep the control plane strictly off the critical request path.

### Connected Modules
- **Inference Physics & Engines:** [Inference Physics (Prefill, Decode & Roofline)](../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md) · [Serving Engines & PagedAttention](../12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md) · [Speculative Decoding & Disaggregated P/D](../12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)
- **Hardware, Quantization & Routing:** [Quantization & Compression](../12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md) · [GPU Hardware & Parallelism](../12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md) · [Distributed Serving, Prefix Routing & Multi-Tenancy](../12-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md)
- **LoRA & Observability:** [LoRA, QLoRA & PEFT Mechanics](../11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md) · [Observability, Tracing & Incident Response](../13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md)
