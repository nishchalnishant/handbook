---
module: "12 — Inference Serving & AI Infra"
topic: "Distributed Serving & Multi-Tenancy"
subtopic: "Control/Data Planes, Prefix Routing, Autoscaling & Isolation"
prerequisites: ["Serving Engines, PagedAttention & Batching", "GPU Hardware, Interconnects & Parallelism"]
difficulty: "advanced"
tags: ["llm-d", "ray-serve", "nvidia-dynamo", "prefix-routing", "admission-control", "autoscaling", "multi-tenancy", "mig", "noisy-neighbor"]
status: "unread"
---
# Distributed Serving, Prefix Routing & Multi-Tenancy

```mermaid
flowchart LR
    subgraph DATA["Data Plane (Request Path - Must Survive Control-Plane Failure)"]
        CLI["Client Request"] --> GW["API Gateway - Auth & Local Quota Cache"]
        GW -->|"Within TPM & In-Flight KV Cap"| RTR["LLM-Aware Router - Prefix Index + Load"]
        GW -->|"Overload / Quota Exceeded"| REJ["Fast Reject 429 + Retry-After"]
        RTR -->|"Score = w1*PrefixMatch - w2*Load"| R1["Replica 1 (Warm Prefix A)"]
        RTR --> R2["Replica 2 (Warm Prefix B)"]
        RTR --> R3["MIG / Small Model Pool"]
    end
    subgraph CTRL["Control Plane (Async Reconciliation Loop)"]
        MET["Leading Metrics - Queue Depth & KV Pct"] --> AS["Autoscaler & Placement"]
        AS -->|"Push Routing Table, Quotas & Adapter Map"| GW
        AS -->|"Push Topology & Health"| RTR
        AS -->|"Scale Replicas / Warm Weights"| R2
    end
```

## 1. The Problem & Intuition

An inference engine (vLLM, SGLang, TensorRT-LLM) manages one replica's GPUs. Turning dozens of replicas into a multi-tenant production platform exposes four fatal gaps in standard web microservices infrastructure:

1. **Generic L7 Load Balancing Destroys Cache Locality:** Round-robin and least-connections assume stateless, interchangeable pods and uniform requests. LLM replicas are **stateful** (each holds distinct warm KV prefix caches and active LoRA adapters), and requests vary by $1,000\times$ in compute/memory cost with unknown output lengths.
2. **Control-Plane Coupling Causes Total Outages:** Putting a synchronous fleet controller or metadata DB call inside the request path turns every control-plane blip into a 100% data-plane blackout.
3. **GPU-Utilization Autoscaling Scales Too Late (or Never):** `GPU_util` (`DCGM_FI_DEV_GPU_UTIL`) is a lagging, misleading proxy—a bandwidth-bound server can saturate HBM or fill 98% of KV cache with huge queues while reporting moderate Tensor Core utilization, and cold-starting a 70B replica takes 2–5 minutes.
4. **Unisolated Multi-Tenancy Breeds Noisy Neighbors & Timing Leaks:** One tenant's 64K-context storm exhausts everyone's KV cache, evicts neighbors' prefix caches, or probes cross-tenant cached prompts via TTFT timing side channels.

---

## 2. First-Principles Mechanics & Math

### Control Plane vs. Data Plane Separation

- **Data Plane (scales with QPS, sub-10ms overhead):** Ingress $\to$ local auth/quota check $\to$ LLM-aware router $\to$ engine replica $\to$ token stream.
- **Control Plane (scales with fleet size & config churn, async convergence):** Reconciliation loop owning placement, replica scaling, rolling upgrades, adapter distribution, and GPU health/Xid quarantine.
- **The Non-Negotiable Invariant:** The data plane **must survive control-plane failure**. Policy tables, quota buckets, and replica membership are *pushed* asynchronously to local gateway/router caches; if the controller crashes, routers continue serving live traffic on last-known state while scaling/deployments pause.

#### Distributed Serving Frameworks Compared
| Framework | Design Center | Engine Coupling | Disaggregated P/D | Multi-Model Pipelines | Best Fit |
|---|---|---|---|---|---|
| **llm-d** | Kubernetes Gateway API Inference Extension (LLM-aware routing in K8s) | vLLM-focused | First-class support | Not primary focus | Kubernetes-committed orgs wanting native Gateway routing |
| **NVIDIA Dynamo** | Multi-node datacenter inference + **NIXL** RDMA KV transfer | Engine-agnostic (vLLM, SGLang, TRT-LLM) | Central architectural commitment | Limited (LLM pools) | Large homogeneous NVIDIA fleets running P/D disaggregation |
| **Ray Serve** | General distributed Python actor DAGs (`ray.serve.llm`) | Engine-agnostic | Basic / composable | **Core strength** (guardrail $\to$ RAG $\to$ LLM $\to$ reranker) | Heterogeneous multi-stage pipelines & shared Ray infra |

*Build-vs-Buy Reality:* Most hyperscalers adopt open engines (vLLM/SGLang) and RDMA transfer primitives, then build custom control planes because tenant billing, quota rules, and capacity arbitrage are proprietary business logic.

### Prefix-Affinity Routing & Saturation Balance

To exploit engine prefix caches across replicas, the router hashes incoming prompt chunks into fixed block keys (e.g., 16- or 64-token blocks) and queries a lightweight router-side prefix index (or receives periodic Bloom/cache updates from replicas).

Pure affinity melts one hot replica when thousands of users share a system prompt; pure least-load wastes prefill FLOPs. Production routers score each candidate replica $r$ with a saturation-guarded blend:

$$\text{score}(r) = w_1 \cdot \text{matched\_prefix\_tokens}(r) - w_2 \cdot \text{load}(r) - \mathbb{I}\!\left[\text{KV\_util}(r) > \theta_{\text{sat}} \;\lor\; \text{waiting}(r) > Q_{\max}\right] \cdot \infty$$

where $\text{load}(r)$ blends normalized `waiting_prompt_tokens` and `kv_cache_usage_perc`, and past threshold $\theta_{\text{sat}}$ (e.g., `0.85`), load overrides affinity completely. For multi-turn chat, **session affinity** (consistent hashing on `conversation_id` when load allows) captures ~80% of prefix hits without tracking every block hash.

### Admission Control, Queueing & Load Shedding

Accepting unbounded requests under saturation converts partial success into **100% SLO failure** (every request misses its deadline while client timeout retries compound incoming load).
- **Admission Control:** Reject early at the gateway/router with HTTP `429 Too Many Requests` + `Retry-After` once fleet KV/queue projections breach SLO bounds.
- **Shedding Order (cheapest-to-lose first):** Best-effort/batch jobs $\to$ retry attempts $\to$ free/low-tier tenants $\to$ **never kill requests already mid-generation** (wastes paid prefill/decode compute and releases KV too late).
- **Queue Discipline:** FIFO suffers head-of-line blocking (fix inside engines with chunked prefill); weighted priority tiers require **aging** so low-priority requests don't starve indefinitely.

### Autoscaling: Leading Metrics vs. Lagging GPU Utilization

Why **`DCGM_FI_DEV_GPU_UTIL` fails**: it measures whether *any* CUDA kernel is active over a sampling window—not whether Tensor Cores are busy or requests are queuing for KV blocks. A bandwidth-bound engine with 100 queued requests waiting for 1 KV block can read 95% active or 40% SM occupancy while TTFT explodes!

Autoscale on **leading engine metrics**:
- `num_requests_waiting` and total queued prefill tokens
- `kv_cache_usage_perc` (e.g., trigger scale-out at `> 0.70–0.75` to absorb 2–5 min cold start!)
- Real-time rolling P95 queue wait ($t_{\text{queue}}$)

Cold-start mitigation requires pre-warmed local NVMe weight caches, streaming tensor loaders, maintaining `min_replicas` buffer for burst absorption, and gateway **overflow to hosted APIs** during scale-out ramps.

### Multi-Tenancy, Noisy Neighbors, Quotas & Hardware Isolation

#### Five Named Noisy-Neighbor Mechanisms
1. **KV Cache Exhaustion:** Tenant A floods long-context sessions, starving Tenant B at admission or triggering preemptions. *Fix:* Per-tenant KV block budgets enforced at admission.
2. **Batch-Slot Monopolization:** High concurrency from one tenant hogs continuous-batching slots. *Fix:* Token-weighted fair-share slot scheduling.
3. **Prefill Interference:** Tenant A's 100K prompts stall Tenant B's decode TPOT. *Fix:* Chunked prefill + per-tenant prompt-length caps (or P/D disaggregation).
4. **Prefix-Cache Eviction (Silent Victim Degradation):** Tenant A's high-churn cache traffic evicts Tenant B's warm prefixes, blowing up Tenant B's TTFT even though Tenant B's queue depth looks normal. *Fix:* Per-tenant cache reservations / partitioned prefix budgets.
5. **Multi-LoRA Adapter Thrash:** Tenants collectively activate more LoRA weights than fit in HBM GPU cache, forcing constant PCIe/S3 reloads. *Fix:* Adapter-affinity routing + pinning for high-tier tenants + node capacity caps.

#### Two-Dimensional Fairness Quotas (Unknown Output Length)
Because output length is unknown at admission, platforms enforce **two orthogonal limits** per tenant:
1. **Token-Bucket TPM (Tokens Per Minute):** Bounds **compute/throughput** by charging weighted prompt tokens upfront ($c_{\text{in}} S_{\text{in}}$) and debiting output tokens incrementally as they stream (paired with tier `max_tokens` caps).
2. **In-Flight Concurrency / Active KV Token Cap:** Bounds **HBM memory residency**. Without this, a tenant within TPM can still exhaust an entire node's KV cache!

#### Timing Side Channels & Hardware Isolation (MIG)
- **Prefix Cache Security Leak:** Sharing KV prefix caches across tenants enables a timing side channel—an attacker sends guessed confidential text and measures TTFT to detect whether another tenant prefilled it! **Default to keying prefix caches by `(tenant_id, block_hash)`**, sharing globally *only* for platform-supplied public system prompts.
- **Isolation Spectrum:**
  - *Time-slicing / MPS:* Weak/no memory-bandwidth or fault isolation (dev/trusted internal jobs only).
  - **MIG (Multi-Instance GPU):** Hardware-partitions an A100/H100 into isolated SMs, L2 slices, and memory controllers (e.g., up to seven `1g.10gb` slices). Eliminates noisy neighbors completely for **small models** (embeddings, rerankers, classifiers, small 1B–3B drafts), **but cannot run TP across MIG slices** because MIG disables NVLink peer-to-peer across instances! Large 70B+ models require whole GPUs with logical quota + per-tenant isolation.

---

## 3. Worked Numerical Example

### Example 1: Prefix-Aware Routing Compute Savings vs. Hot-Spot Overload
Consider **10 replicas** serving an agentic workload with a **4,000-token scaffold** (different per agent workflow) + **500-token user turn** ($4,500$ total tokens), receiving 50 req/s:
- **Generic Round-Robin:** Each workflow scatters across all 10 replicas; assume 90% cold misses on the 4,000-token scaffold $\implies$ avg tokens prefilled per request $= 0.1(500) + 0.9(4,500) = \mathbf{4,100\text{ tokens/req}}$ ($205,000$ prefill tok/s fleet-wide).
- **Prefix-Aware Router (`w1, w2` tuned):** Achieves 90% scaffold hit rate $\implies$ avg prefill $= 0.9(500) + 0.1(4,500) = \mathbf{900\text{ tokens/req}}$ ($45,000$ prefill tok/s fleet-wide — **$4.56\times$ reduction in prefill compute**!).
- **Unbounded Affinity Failure (`w2 = 0`):** If 60% of traffic (30 req/s) hits one popular agent workflow, `w2 = 0` pins all 30 req/s onto Replica 0 (5 req/s capacity) $\implies$ Replica 0 saturates at 100% KV and crashes SLOs while Replicas 1–9 sit at 22% load! Adding the $\theta_{\text{sat}} = 0.85$ overflow spillover routes excess onto Replica 1, warming a second copy cleanly.

### Example 2: Why Two Rate Limits (TPM + In-Flight KV Cap) Are Mandatory
Suppose a tenant has a generous **100,000 TPM** limit on a **Llama-3 8B (BF16)** replica pool ($128\text{ KiB/tok}$ KV cache). An abusive or buggy client sends **50 concurrent 32,768-token prompts** requesting `max_tokens=1` (or holding open slow streams):
- Output token burn: just **$50$ output tokens** (and even if prompt tokens count at $1:10$ or cached rate, well under daily burst budgets if TPM only throttles output, or spread over minutes).
- Concurrent KV cache consumed:
  $$50 \times 32,768 \times 131,072\text{ B} = \mathbf{214.7\text{ GB of KV HBM}}$$
  This single tenant's 50 open requests wipe out the entire KV memory of **four A100 80GB GPUs**! Enforcing an independent **per-tenant in-flight KV token cap** (e.g., max 200K active KV tokens per standard tier) stops the attack at request #7 before touching other tenants.

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations

from dataclasses import dataclass
import hashlib


@dataclass
class ReplicaHealth:
    replica_id: str
    kv_util: float          # 0.0 .. 1.0
    waiting_tokens: int
    cached_prefixes: set[str]


class LLMGatewayControlPlaneCache:
    """Data-plane local router & dual-quota enforcer (zero synchronous control-plane calls)."""

    def __init__(self, kv_sat_threshold: float = 0.85, w_prefix: float = 1.0, w_load: float = 0.05):
        self.kv_sat = kv_sat_threshold
        self.w_prefix = w_prefix
        self.w_load = w_load
        self.replicas: list[ReplicaHealth] = []
        # Per-tenant local quota snapshots pushed asynchronously by control plane
        self.tenant_inflight_kv: dict[str, int] = {}
        self.tenant_kv_limit: dict[str, int] = {}

    def _prefix_hash(self, tenant_id: str, prefix_tokens: tuple[int, ...], is_public_sys: bool) -> str:
        # Isolate prefix caches by tenant_id unless prefix is platform-owned public text
        scope = "PUBLIC" if is_public_sys else tenant_id
        payload = f"{scope}:{prefix_tokens}".encode()
        return hashlib.blake2b(payload, digest_size=16).hexdigest()

    def admit_and_route(
        self, tenant_id: str, prefix_blocks: list[tuple[int, ...]], prompt_len: int, is_public_sys: bool = False
    ) -> tuple[int, str]:
        """Returns (HTTP status, replica_id or reason)."""
        cur_kv = self.tenant_inflight_kv.get(tenant_id, 0)
        kv_cap = self.tenant_kv_limit.get(tenant_id, 131_072)
        if cur_kv + prompt_len > kv_cap:
            return 429, "tenant_kv_concurrency_limit_exceeded"

        candidates = [r for r in self.replicas if r.kv_util < 0.95]
        if not candidates:
            return 429, "cluster_saturated_retry_after"

        block_hashes = [self._prefix_hash(tenant_id, blk, is_public_sys) for blk in prefix_blocks]

        def score(r: ReplicaHealth) -> float:
            if r.kv_util >= self.kv_sat:
                # Hard saturation override: shed away from hot replicas regardless of cache hits
                return -1e9 - r.kv_util * 1000 - r.waiting_tokens
            matched_blocks = 0
            for bh in block_hashes:
                if bh in r.cached_prefixes:
                    matched_blocks += 1
                else:
                    break  # contiguous prefix match stops at first miss
            load_penalty = r.kv_util * 100.0 + (r.waiting_tokens / 100.0)
            return self.w_prefix * matched_blocks - self.w_load * load_penalty

        chosen = max(candidates, key=score)
        self.tenant_inflight_kv[tenant_id] = cur_kv + prompt_len
        return 200, chosen.replica_id
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Trigger / Root Cause | Diagnostic Signature | Fix |
|---|---|---|---|
| **Control-Plane Outage Cascade** | Router calls central DB/controller synchronously per request | All inference stops during DB/controller deploy or network partition | Cache quotas, routes & adapter maps locally in data plane via async push |
| **Affinitized Replica Meltdown** | Prefix routing ignores load ($w_2 = 0$) on viral system prompt | 1 replica at 100% KV/queue & dropping requests; peers idle | Add load penalty + hard $\theta_{\text{sat}}$ saturation cutoff spilling onto warm peers |
| **Lagging Autoscale Storm** | HPA scales on `DCGM_GPU_UTIL > 80%` with 3-min model pull | Queue & TTFT explode before scale-up fires; new pods arrive after traffic crash | Scale on `waiting_requests` + `kv_cache_usage_perc > 0.70`; pre-warm NVMe weights |
| **Silent Prefix Eviction Victim** | Noisy neighbor churns shared radix cache | Victim's TTFT P95 jumps despite zero change in victim traffic or queue depth | Partition prefix cache capacity per tenant + tenant-keyed block hashes |
| **MIG + Large-Model Mismatch** | Provisioning MIG slices expecting to TP across slices | Fails to init NCCL TP or forces single-slice OOM on 70B models | Use MIG strictly for **small models** (embeddings, rerankers, 1–3B); whole GPUs for 70B+ |

---

## 6. Interview Angles

### Q1 (Easy): Why do generic round-robin load balancers and `GPU_util` HPA autoscalers perform poorly for LLM serving fleets?
**Answer:**
Round-robin assumes stateless replicas and uniform requests. In LLM serving, replicas hold stateful **warm prefix KV caches** and **active LoRA adapters**, and requests differ by orders of magnitude in token count—so round-robin repeatedly sends requests to cold replicas (recomputing prefills unnecessarily) or nearly OOM replicas.
Similarly, `GPU_util` only reports whether kernels are scheduled on SMs, failing to reflect **HBM KV memory exhaustion** or **waiting request queue depth**. Because loading 70B weights takes 1–5 minutes, waiting for `GPU_util` to spike guarantees SLO breaches; clusters must autoscale on leading engine signals (`num_requests_waiting`, `kv_cache_usage_perc`, queue wait latency).

**Cross-questions to expect:**
- *Why isn't standard HTTP "least-connections" enough either?* -> Ten open connections generating short outputs at 500 tokens context consume negligible KV compared to two open connections holding 100K-token RAG prompts. Load must be measured in **active KV occupancy and waiting tokens**, not raw TCP connections.
- *How do you absorb a sudden 5× traffic spike while waiting 3 minutes for new GPU pods to pull weights?* -> Pre-warm local NVMe model caches (cutting load to tens of seconds), hold headroom `min_replicas`, and fail-over excess traffic at the gateway to a hosted API.

**Trap:** Relying solely on Kubernetes default CPU/memory/GPU-util HPA. Without scraping engine-level KV and queue metrics (`vllm:num_requests_waiting`, `vllm:kv_cache_usage_perc`), autoscalers react too late and scale on the wrong bottleneck.

---

### Q2 (Medium): Is sharing a prefix KV cache across tenants safe? And how do you enforce fair rate limiting when output length is unknown upfront?
**Answer:**
**Cross-tenant prefix sharing is unsafe by default.** Because KV blocks encode prompt tokens, sharing caches globally introduces a **timing side channel**: a malicious tenant can probe candidate proprietary prompts or PII and detect cache hits via sub-50ms vs. 500ms TTFT differences. Always key prefix caches by `(tenant_id, prefix_hash)`—sharing globally *only* for platform-owned system prompts containing no tenant secrets.
For **rate limiting with unknown output length**, combine two independent controls:
1. **Weighted TPM Token Bucket:** Charge known prompt tokens immediately at admission, then debit output tokens incrementally as they stream (capped by tier `max_tokens`).
2. **In-Flight Concurrency / KV Token Cap:** Independently cap concurrent active KV tokens per tenant, preventing a low-TPM user from exhausting shared GPU HBM via dozens of idle/long-context sessions.

**Cross-questions to expect:**
- *If Tenant A hits its TPM limit mid-stream after generating 200 tokens, should you kill the connection immediately?* -> Either allow finishing up to `max_tokens` (and let the bucket go briefly negative, delaying their *next* request) or gracefully stop with a quota reason—avoid abrupt drops without metering, and never kill mid-stream arbitrarily during fleet shedding unless the tenant explicitly exceeded hard abuse bounds.
- *Where does MIG hardware isolation fit into this multi-tenant fleet?* -> MIG provides strict SM and HBM isolation for high-density small models (classifiers, embeddings, rerankers), avoiding noisy neighbors completely, whereas large TP models must run on whole GPUs using logical admission/KV quotas.

**Trap:** Implementing rate limits solely in requests-per-minute (RPM) or TPM alone. RPM is gamed by 100K-token prompts; TPM alone is gamed by high-concurrency long-context connections holding KV memory hostage.

---

### Q3 (Hard): Your serving fleet's P50 TTFT is 120 ms, but P99 TTFT spiked to 2,800 ms over the last hour—while P50 TPOT is normal. Diagnose systematically and explain how your control/data plane prevents recurrence.
**Answer:**
A $23\times$ P99/P50 TTFT gap points to **queueing, cache-hit bimodality, or interference**, not raw GPU compute speed:
1. **Prefix-Cache Hit vs. Miss Bimodality / Silent Eviction:** Check whether P50 requests hit a warm prefix while P99 requests suffer cold prefills—or whether a noisy neighbor evicted another tenant's warm prefix cache (confirm via per-tenant prefix hit-rate telemetry).
2. **Head-of-Line Blocking from Cold Long Prompts:** Correlate P99 TTFT timestamps with concurrent incoming prompt lengths; if chunked prefill is disabled or `max_num_batched_tokens` is oversized, one 64K prompt stalls queuing prefills behind it.
3. **Replica Imbalance / Affinity Hot-Spotting:** Check per-replica `kv_cache_usage_perc` and queue depth; if P99 clusters on 1–2 replicas while peers sit idle, prefix affinity lacks a saturation spillover term ($\theta_{\text{sat}}$).
4. **KV Preemption Loops or Unready Cold Replicas:** Check engine preemption counters and verify readiness probes don't route traffic until weight loading **and CUDA graph warmup** finish.

**Preventive Architecture:** Separate data plane from control plane (async local cache pushes); enforce per-tenant KV admission caps + tenant-partitioned prefix cache budgets; tune saturation-guarded prefix routing + chunked prefill; and implement `429` admission control before queue latency crosses SLA.

**Cross-questions to expect:**
- *How do you distinguish silent prefix-cache eviction by a noisy neighbor from replica hot-spotting using dashboards?* -> Hot-spotting clusters high `waiting_tokens` and high TTFT on *specific replica IDs* across all tenants on those pods; prefix-cache eviction leaves replica queue depths normal while **one victim tenant's prefix hit rate drops sharply** and their TTFT rises across replicas.
- *Suppose the control plane managing quotas and replica maps crashes during this incident. What happens?* -> Data-plane gateways and routers keep operating from locally pushed cached tables—no live traffic drops, though autoscaling and config updates pause until the controller restarts.

**Trap:** Jumping straight to "add more GPUs" or blaming model speed. Adding GPUs doesn't cure hot-spotting (`w2 = 0`), missing readiness warmup, or un-chunked 100K prefills—diagnose whether the spike is fleet-wide (queueing/chunking), replica-local (imbalance/cold pod), or tenant-scoped (cache eviction).

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Keep the **data plane strictly decoupled** from control-plane availability via local cached state and async reconciliation pushes.
  - Route on **prefix affinity + KV occupancy + queue depth** (with hard saturation spillover $\theta_{\text{sat}}$), autoscale on **leading KV/queue metrics**, and shed excess load early with `429 + Retry-After`.
  - Defend multi-tenant fleets with **two-dimensional quotas** (TPM + KV concurrency), **tenant-keyed prefix caches**, **chunked prefill**, and **MIG** for small-model density.
- **Connections:**
  - Engine-level PagedAttention, RadixAttention & chunked prefill -> [Serving Engines, PagedAttention & Batching](./02-serving-engines-paged-attention-and-batching.md)
  - Disaggregated P/D routing & multi-LoRA adapter affinity -> [Speculative Decoding, Disaggregated P/D & Multi-LoRA](./03-speculative-decoding-and-advanced-serving.md)
  - Full multi-tenant system design walkthrough -> [Case: Multi-Tenant LLM Inference Platform](../17-ai-system-design-cases/06-case-multi-tenant-llm-inference-platform.md)
  - Gateway pattern & observability -> [AI Application Architecture & Gateway](../13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md) and [Observability, Tracing & Incident Response](../13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md)
