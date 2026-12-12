---
module: "12 — Inference Serving & AI Infra"
topic: "Serving Economics & Capacity Planning"
subtopic: "Break-Even Analysis, Cost per Quality Unit & 70B Fleet Sizing"
prerequisites: ["Inference Physics (Prefill, Decode & Roofline)", "GPU Hardware, Interconnects & Parallelism", "Distributed Serving, Prefix Routing & Multi-Tenancy"]
difficulty: "advanced"
tags: ["capacity-planning", "economics", "break-even", "tco", "littles-law", "fleet-sizing", "ha", "cost-per-quality"]
status: "unread"
---
# Serving Economics & Capacity Planning

```mermaid
flowchart TD
    IN["Workload Profile: Peak QPS, L_in, L_out, Diurnal Ratio & TTFT/TPOT SLA"] --> MEM["Step 1: Size Weights + TP Degree + KV Pool"]
    MEM --> BENCH["Step 2: Measure Prefill & Decode Capacity at SLA (Not Peak)"]
    BENCH --> LIT["Step 3: Check Little's Law Concurrency vs KV Capacity"]
    LIT --> HA["Step 4: Add Queuing Buffer + Multi-AZ N+1 Node HA"]
    HA --> TCO["Step 5: Compute Full TCO (GPUs + Ops + Idle Troughs)"]
    TCO --> DEC{"Beats Hosted API + Meets Residency/Control?"}
    DEC -->|"Yes (Steady High Volume)"| SELF["Self-Host Baseline + Burst to API"]
    DEC -->|"No (Low / Spiky Volume)"| API["Use Hosted API / Prompt Caching / Cascades"]
```

## 1. The Problem & Intuition

The most common financial and architectural blunder in AI engineering is deciding to self-host based on headline API prices versus raw reserved GPU-hour quotes—or sizing a GPU fleet by dividing peak QPS by a vendor's peak `tokens/sec` benchmark.

Two economic truths govern inference:
1. **Hosted APIs scale strictly linearly with tokens; self-hosting scales with 24/7 GPU-hours plus operational overhead.** When traffic is low or spiky (e.g., $3\text{–}4\times$ daytime peak-to-trough ratios), self-hosted GPUs sit idle overnight yet still charge full rent—plus engineering headcount, on-call rotations, multi-AZ HA failover capacity, and 2–5 minute autoscaling buffers.
2. **Raw cost per million tokens is a vanity metric if quality drops.** What the business buys is **Cost per Quality Unit (CPQU)**—dollars spent per verified resolved support ticket, passing SQL query, or accurate extraction. A 10× cheaper 8B model that fails 35% of cases often costs *more* after retries and human escalation than a frontier API or a smart model cascade.

---

## 2. First-Principles Mechanics & Math

### Self-Hosted vs. Hosted API Total Cost of Ownership (TCO)

Let $N_{\text{in}}, N_{\text{out}}$ be monthly input and output tokens, and $p_{\text{in}}, p_{\text{out}}$ be API prices (incorporating prompt-caching and batch discounts):

$$\text{Cost}_{\text{API}} = N_{\text{in}} \cdot p_{\text{in}} + N_{\text{out}} \cdot p_{\text{out}}$$

For self-hosting $G_{\text{active}}$ GPUs at hourly cost $c_{\text{gpu/hr}}$ ($730\text{ hrs/month} = 24 \times 365 / 12$) with high-availability headroom factor $f_{\text{HA}}$, amortized platform/on-call engineering $C_{\text{ops}}$, and storage/egress/gateway overhead $C_{\text{infra}}$:

$$\text{Cost}_{\text{self}} = G_{\text{active}} \cdot (1 + f_{\text{HA}}) \cdot c_{\text{gpu/hr}} \cdot 730 + C_{\text{ops}} + C_{\text{infra}}$$

**Diurnal Utilization Drag:** If traffic exhibits peak-to-average ratio $R_{\text{peak/avg}}$ (commonly $2.5\text{–}4.0\times$) and cold-start limits force sizing for peak (or slow-scaling reserved capacity), average cluster utilization caps at $\bar{u} \le \frac{u_{\text{peak}}}{R_{\text{peak/avg}}}$. **Hybrid Burst-to-API** solves this by sizing reserved GPUs for steady baseline load (e.g., P50) and overflowing spikes to hosted APIs.

### Cost per Quality Unit (CPQU)

$$\text{CPQU} = \frac{\text{All-In Cost per Request}}{P(\text{Task Success} \mid \text{Model, Quantization, Routing})}$$

When pairing a cheap self-hosted small model (success rate $q_s$, cost $c_s$) with a verifier/confidence router escalating the $1 - f_s$ uncertain fraction to a frontier API (cost $c_L$, conditional success $q_L$):

$$\text{Cost}_{\text{cascade}} = c_s + (1 - f_s) \cdot c_L, \qquad \text{CPQU}_{\text{cascade}} = \frac{c_s + (1 - f_s) \cdot c_L}{q_{\text{cascade}}}$$

### Five-Step Fleet Sizing Equations

Given peak arrival rate $\lambda_{\text{peak}}$ (QPS), average $L_{\text{in}}, L_{\text{out}}$, and strict SLAs ($\text{TTFT}_{\text{SLA}}, \text{TPOT}_{\text{SLA}}$):

1. **Choose Precision & Minimal TP Degree $T$:**
   Ensure weights fit comfortably alongside KV cache and runtime workspace ($u_{\text{vllm}} \approx 0.90$):
   $$M_{\text{KV\_avail}}(T) = T \cdot M_{\text{HBM}} \cdot u_{\text{vllm}} - M_{\text{weights}} - T \cdot M_{\text{overhead}}$$
   Keep $T \le$ GPUs per NVLink domain and $T \le H_{kv}$ whenever possible; prefer minimal $T$ that avoids KV starvation.

2. **KV Concurrency Ceiling per Replica ($B_{\max\_\text{KV}}$):**
   $$\text{KV\_per\_tok} = 2 \cdot L \cdot H_{kv} \cdot d_k \cdot b_{kv}, \qquad B_{\max\_\text{KV}} = \left\lfloor \frac{M_{\text{KV\_avail}}}{\text{KV\_per\_tok} \cdot (L_{\text{in}} + L_{\text{out}})} \right\rfloor$$
   (Use $L_{\text{in}} + L_{\text{out}}$ for worst-case peak allocation headroom, and $L_{\text{in}} + L_{\text{out}}/2$ when estimating active HBM bandwidth reads.)

3. **SLA-Constrained Throughput Demand (Compute vs. Bandwidth Time-Sharing):**
   Co-located replicas share time between prefill and decode:
   - Required prefill token rate: $\Phi_{\text{in}} = \lambda_{\text{peak}} \cdot L_{\text{in}}$
   - Required decode token rate: $\Phi_{\text{out}} = \lambda_{\text{peak}} \cdot L_{\text{out}}$
   - Minimum active replicas (including scheduling slack factor $\sigma_{\text{sched}} \approx 1.1\text{–}1.2$ so queues stay $< 85\%$ saturated to protect P99 TTFT):
     $$R_{\text{active}} = \left\lceil \sigma_{\text{sched}} \cdot \left( \frac{\Phi_{\text{in}}}{\text{Prefill\_TPS}_{\text{replica}}} + \frac{\Phi_{\text{out}}}{\text{Decode\_TPS}_{\text{replica}}(@\text{TPOT}_{\text{SLA}})} \right) \right\rceil$$

4. **Verify Little's Law Concurrency:**
   $$\bar{C}_{\text{replica}} = \frac{\lambda_{\text{peak}}}{R_{\text{active}}} \cdot \left(\text{TTFT}_{\text{avg}} + L_{\text{out}} \cdot \text{TPOT}_{\text{avg}}\right) \le B_{\max\_\text{KV}}$$
   If $\bar{C}_{\text{replica}} > 0.80 \, B_{\max\_\text{KV}}$, the fleet is **KV-capacity-bound** rather than throughput-bound—raise $R_{\text{active}}$ or raise $T$ / quantize KV.

5. **Node Packing & Multi-AZ High Availability ($N+1$):**
   Round replicas into physical 8-GPU nodes and add at least one full failover node (or cross-AZ capacity) so losing any single host/AZ still serves $\ge R_{\text{active}}$.

---

## 3. Worked Numerical Example

### Example A: API vs. Self-Hosted Break-Even & Cost per Quality Unit
Assume a workload with a $4:1$ input-to-output token ratio ($80\%$ input, $20\%$ output) priced on a hosted mid-tier API at **$\$0.60/\text{M}$ input** and **$\$2.40/\text{M}$ output**:
$$\bar{p}_{\text{blended}} = 0.80(\$0.60) + 0.20(\$2.40) = \mathbf{\$0.96/\text{M tokens}}$$

Compare against self-hosting an **8B model** on **L40S 48GB** GPUs (`$1.50/GPU-hr` = `$1,095/mo`), minimum 2 GPUs across 2 AZs for HA (`$2,190/mo`), plus fractional infra/on-call engineering (`$3,000/mo` baseline ops):

- **Scenario 1 — Low Steady Volume ($2\text{B tokens/month}$):**
  - Hosted API: $2,000 \times \$0.96 = \mathbf{\$1,920/\text{mo}}$.
  - Self-Hosted (2 GPUs HA + baseline ops): $\$2,190 + \$3,000 = \mathbf{\$5,190/\text{mo}}$.
  - **Verdict:** **API wins by $2.7\times$** (plus zero on-call risk).

- **Scenario 2 — High Volume ($30\text{B tokens/month}$, $2.5\times$ diurnal peak/avg):**
  - Hosted API: $30,000 \times \$0.96 = \mathbf{\$28,800/\text{mo}}$.
  - Average rate $= 11,574\text{ tok/s}$ ($2,315\text{ decode tok/s}$); peak $= 5,788\text{ decode tok/s}$ (+ $23,150$ prefill tok/s). At ~2,000 SLA-compliant decode tok/s per L40S, size $4$ active GPUs $+ 1$ HA $= 5$ GPUs (`$5,475/mo` + `$4,000/mo` ops $= \mathbf{\$9,475/\text{mo}}$).
  - **Verdict:** **Self-hosting saves $\$19,325/\text{mo}$ ($3.0\times$ cheaper)**!

- **Scenario 3 — Cost per Quality Unit (10M queries/month):**
  Suppose self-hosted quantized 8B (`$0.0006/req`) solves **$70\%$** cleanly, while a frontier API (`$0.0040/req`) solves **$92\%$**:
  - $\text{CPQU}_{\text{8B}} = \frac{\$0.0006}{0.70} = \$0.00086$ (but leaves **30% broken UX**!).
  - $\text{CPQU}_{\text{frontier}} = \frac{\$0.0040}{0.92} = \mathbf{\$0.00435/\text{solved query}}$.
  - **Hybrid Cascade** (run 8B first; cheap verifier escalates the 30% low-confidence cases to frontier, reaching **91%** net accuracy):
    $$\text{Cost}_{\text{cascade}} = \$0.0006 + 0.30(\$0.0040) = \$0.0018/\text{req}, \qquad \text{CPQU}_{\text{cascade}} = \frac{\$0.0018}{0.91} = \mathbf{\$0.00198/\text{solved query}}$$
    Achieving frontier reliability at **$2.2\times$ lower cost per quality unit** than pure frontier APIs!

---

### Example B: Complete 70B Serving Fleet Sizing (Weights + KV + TP + Replicas + HA)
**Requirements:** Serve **Llama-3 70B (FP8 weights & FP8 KV)** at **40 QPS peak**, avg $L_{\text{in}} = 1,500$, $L_{\text{out}} = 500$, SLAs **TTFT $\le 500\text{ ms}$**, **TPOT $\le 35\text{ ms}$**, multi-AZ $N+1$ node HA on **8× H100 80GB SXM nodes** (`$3.00/GPU-hr` reserved, $3.35\text{ TB/s}$ HBM3, $1,979\text{ TFLOPS}$ FP8).

1. **Weights & TP Selection:**
   - 70B FP8 weights $= \mathbf{70\text{ GB}}$.
   - **TP=1** (80 GB): leaves $<10\text{ GB}$ before overhead $\implies$ unusable.
   - **TP=2** (160 GB, `u=0.90` $\implies 144\text{ GB}$ usable): $35\text{ GB/GPU}$ weights, minus $10\text{ GB}$ total ($5\text{ GB/GPU}$) workspace/CUDA graphs $= \mathbf{64\text{ GB}}$ free for KV cache. Packs cleanly as **4 independent replicas per 8-GPU node**.

2. **KV Capacity Check (TP=2):**
   - Llama-3 70B ($L=80, H_{kv}=8, d_k=128$) with **FP8 KV ($b_{kv}=1$)**:
     $$\text{KV\_per\_tok} = 2 \times 80 \times 8 \times 128 \times 1 = 163,840\text{ B} = 160\text{ KiB/tok}$$
   - Worst-case 2,000-token reservation: $2,000 \times 163,840\text{ B} = \mathbf{327.7\text{ MB/req}}$.
   - Max concurrency per TP=2 replica:
     $$B_{\max\_\text{KV}} = \left\lfloor \frac{64\text{ GB}}{327.7\text{ MB}} \right\rfloor = \mathbf{195\text{ concurrent requests}}$$

3. **Compute & Bandwidth Throughput Sizing:**
   - Fleet demand: $\Phi_{\text{in}} = 40 \times 1,500 = \mathbf{60,000\text{ prefill tok/s}}$, $\Phi_{\text{out}} = 40 \times 500 = \mathbf{20,000\text{ decode tok/s}}$.
   - Per TP=2 replica ($3,958\text{ TFLOPS}$ FP8 @ $50\%$ MFU $= 1,979\text{ TFLOPS}$; $6.7\text{ TB/s}$ HBM @ $80\%$ BW $= 5.36\text{ TB/s}$):
     - Dedicated prefill rate: $\frac{1,979 \times 10^{12}}{2 \times 70 \times 10^9} \approx \mathbf{14,135\text{ prefill tok/s}} \implies \frac{60,000}{14,135} = \mathbf{4.24\text{ replica-equivalents}}$.
     - Decode step at $B = 80$ (midpoint KV $1,750\text{ tok} \implies 22.9\text{ GB KV} + 70\text{ GB weights} = 92.9\text{ GB}$):
       $\frac{92.9\text{ GB}}{5.36\text{ TB/s}} + 1.5\text{ ms NVLink} + 3\text{ ms kernel slack} \approx 22\text{ ms}$ dedicated decode (rising to **$\sim 28\text{ ms}$** when interleaved with chunked prefill, comfortably inside **$35\text{ ms}$ TPOT SLA**!).
       Dedicated decode rate at $B=80$: $\frac{80}{0.022\text{ s}} \approx \mathbf{3,636\text{ decode tok/s}} \implies \frac{20,000}{3,636} = \mathbf{5.50\text{ replica-equivalents}}$.
     - Co-located replicas with $\sigma_{\text{sched}} = 1.12$ queue headroom (keep utilization $\le 89\%$):
       $$R_{\text{active}} = \lceil 1.12 \times (4.24 + 5.50) \rceil = \lceil 10.91 \rceil = \mathbf{11\text{ active TP=2 replicas}}$$

4. **Little's Law Concurrency Verification:**
   - Per-replica arrival rate $\lambda_{\text{rep}} = \frac{40}{11} = 3.64\text{ req/s}$.
   - Avg request duration $\bar{T} \approx 0.25\text{s TTFT} + (500 \times 0.028\text{s}) = 14.25\text{s}$.
   - Avg concurrent requests per replica: $\bar{C}_{\text{rep}} = 3.64 \times 14.25 = \mathbf{51.8\text{ sequences}}$ ($\ll 195$ KV cap — safe against 3× context-length spikes!).

5. **Node Packing, HA & Monthly TCO:**
   - $11$ TP=2 replicas $= 22$ H100s (3 nodes $= 12$ replicas, zero node-loss margin!).
   - Adding **1 full node for multi-AZ $N+1$ HA** $\implies \mathbf{4\text{ nodes} = 32\text{ H100s} = 16\text{ TP=2 replicas}}$ (survives losing an entire 8-GPU node with 12 replicas $\ge 11$ active!).
   - Monthly reserved GPU spend: $32 \times \$3.00 \times 730 = \mathbf{\$70,080/\text{mo}}$ (+ ops/networking). At a $40\%$ average-to-peak diurnal factor ($16\text{ QPS avg} \approx 82.9\text{B tok/mo}$), raw GPU cost is **$\$0.85/\text{M}$ blended tokens**.

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class FleetRequirement:
    peak_qps: float
    avg_in_tokens: int
    avg_out_tokens: int
    ttft_sla_s: float
    tpot_sla_s: float
    gpus_per_node: int = 8
    gpu_hourly_usd: float = 3.00


def size_serving_fleet(
    req: FleetRequirement,
    weights_gb: float,
    kv_bytes_per_tok: int,
    tp_size: int,
    gpu_hbm_gb: float,
    prefill_tps_per_replica: float,
    decode_tps_per_replica: float,
    sched_headroom: float = 1.15,
    gpu_mem_util: float = 0.90,
    overhead_gb_per_gpu: float = 5.0,
) -> dict:
    # 1. KV cache memory & concurrency capacity per replica
    usable_hbm_gb = tp_size * gpu_hbm_gb * gpu_mem_util
    avail_kv_gb = usable_hbm_gb - weights_gb - (tp_size * overhead_gb_per_gpu)
    if avail_kv_gb <= 0:
        raise ValueError(f"TP={tp_size} insufficient HBM for weights + overhead")

    peak_kv_per_req_gb = (kv_bytes_per_tok * (req.avg_in_tokens + req.avg_out_tokens)) / 1e9
    max_kv_concurrency = math.floor(avail_kv_gb / peak_kv_per_req_gb)

    # 2. Compute + bandwidth time-sharing replicas
    prefill_demand = req.peak_qps * req.avg_in_tokens
    decode_demand = req.peak_qps * req.avg_out_tokens
    raw_replicas = (prefill_demand / prefill_tps_per_replica) + (decode_demand / decode_tps_per_replica)
    active_replicas_tput = math.ceil(raw_replicas * sched_headroom)

    # 3. Little's Law KV-capacity replica floor
    avg_req_duration_s = (req.ttft_sla_s * 0.5) + req.avg_out_tokens * (req.tpot_sla_s * 0.8)
    total_concurrent = req.peak_qps * avg_req_duration_s
    active_replicas_kv = math.ceil(total_concurrent / (0.80 * max_kv_concurrency))
    active_replicas = max(active_replicas_tput, active_replicas_kv)

    # 4. Node packing + N+1 node HA
    replicas_per_node = req.gpus_per_node // tp_size
    active_nodes = math.ceil(active_replicas / replicas_per_node)
    total_nodes = active_nodes + 1  # survive full node outage
    total_gpus = total_nodes * req.gpus_per_node
    monthly_gpu_usd = total_gpus * req.gpu_hourly_usd * 730

    return {
        "tp_size": tp_size,
        "avail_kv_gb_per_replica": round(avail_kv_gb, 1),
        "max_kv_concurrency": max_kv_concurrency,
        "active_replicas": active_replicas,
        "binding_constraint": "kv_capacity" if active_replicas_kv > active_replicas_tput else "throughput_at_sla",
        "total_nodes_with_ha": total_nodes,
        "total_gpus": total_gpus,
        "monthly_gpu_usd": round(monthly_gpu_usd, 2),
    }


if __name__ == "__main__":
    plan = size_serving_fleet(
        FleetRequirement(peak_qps=40.0, avg_in_tokens=1500, avg_out_tokens=500, ttft_sla_s=0.5, tpot_sla_s=0.035),
        weights_gb=70.0, kv_bytes_per_tok=163_840, tp_size=2, gpu_hbm_gb=80.0,
        prefill_tps_per_replica=14_135, decode_tps_per_replica=3_636, sched_headroom=1.12,
    )
    print(plan)
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Hidden TCO / Sizing Blindspot | Naive Assumption | Production Reality |
|---|---|---|
| **Peak Benchmark Illusion** | Dividing QPS by single-batch or unconstrained `10,000 tok/s` benchmark | Throughput at $35\text{ ms}$ TPOT SLA with real length variance is often $30\text{–}50\%$ lower than peak throughput |
| **Diurnal Trough Idle Tax** | Comparing API bills directly against 100% utilized 24/7 GPU-hours | Typical enterprise diurnal traffic drops $3\text{–}5\times$ overnight; unscalable reserved fleets run at $25\text{–}40\%$ avg util |
| **Unbudgeted Ops & Engineering** | Counting only cloud GPU-hours | Dedicated GPU infra, driver/CUDA matrix maintenance, on-call, model artifact storage & cross-AZ egress add \$5K–\$30K+/mo |
| **Missing HA & Rollout Headroom** | Provisioning exact $R_{\text{active}}$ GPUs | Zero margin for node Xid failures, AZ outages, or canary model rollouts without doubling latency |
| **Wrong Metric (\$/1M tok vs CPQU)** | Picking cheapest 8B model by \$/token | Failed extractions/tool calls trigger retries or churn; always benchmark **Cost per Quality Unit** |

**When Self-Hosting Wins Even Before Token Break-Even:** Hard regulatory requirements (HIPAA/GDPR data residency, air-gapped VPCs), proprietary fine-tuned weights unavailable on hosted APIs, or deterministic ultra-low latency without multi-tenant provider queueing.

---

## 6. Interview Angles

### Q1 (Easy): When does a hosted LLM API beat self-hosting financially, and what middle-ground options exist?
**Answer:**
Hosted APIs win whenever volume is **low, highly bursty, or rapidly shifting across model families**, because API billing is purely variable per token (\$0 idle cost, zero GPU on-call ops, instant global availability), whereas self-hosting incurs fixed 24/7 GPU rent (multiplied by HA redundancy) plus dedicated platform engineering. Self-hosting only breaks even once **sustained utilization** keeps average tokens/GPU-hour high enough to absorb GPU rent + HA + ops—typically at billions to tens of billions of monthly tokens on steady workloads.
Between pure APIs and raw self-hosted Kubernetes sit **Provisioned Throughput** (Bedrock/Vertex/Azure dedicated capacity inside cloud VPCs) and **Serverless Open-Weight Hosts** (Fireworks, Together, Baseten, Modal), which avoid cluster ops while providing custom checkpoints or predictable SLAs.

**Cross-questions to expect:**
- *What single architectural pattern captures 70–80% of self-hosting cost savings without buying a 3× peak GPU fleet?* -> **Baseline + Burst-to-API**: reserve self-hosted GPUs sized for P50 steady traffic (~80% average utilization) and overflow daytime spikes through the gateway to a hosted API.
- *Why do prompt-caching API discounts (50–90% off cached input tokens) push the self-hosting break-even higher?* -> Because heavy system-prompt workloads get much cheaper on hosted APIs automatically, raising the sustained monthly volume required for self-hosted GPUs to beat API bills.

**Trap:** Computing break-even assuming 100% GPU utilization 24 hours a day. Real diurnal curves plus $N+1$ HA headroom reduce effective utilization to $25\text{–}45\%$, roughly doubling or tripling the real break-even token threshold.

---

### Q2 (Medium): Explain "Cost per Quality Unit" and why naive cost-optimization by switching from a 70B/frontier model to a small 8B model frequently increases total system cost.
**Answer:**
**Cost per Quality Unit (CPQU)** divides total request cost by the probability of task success ($\frac{\text{Cost}}{\text{Pass Rate}}$). Switching blindly from a frontier model (`$4/1K reqs`, 92% success $\implies$ `$4.35/1K solved`) to a quantized 8B model (`$0.60/1K reqs`, 60% success) appears $6.7\times$ cheaper per token, **but** the 40% failure rate triggers multi-turn retries, broken tool loops, or expensive human support escalations—raising true business cost above the frontier model!
The disciplined engineering move is a **validated cascade or task-scoped fine-tune**: distill/fine-tune the 8B on narrow high-volume steps until your eval suite confirms parity, or pair 8B with a calibrated verifier escalating only uncertain queries to the frontier tier.

**Cross-questions to expect:**
- *What happens to P99 end-to-end latency in a model cascade?* -> Queries escalated from the small model to the large model pay *both* models' latencies sequentially, so **mean latency drops while P99 latency rises**.
- *When does self-hosting a narrow model immediately pay off first in an enterprise AI stack?* -> **Embeddings, rerankers, and guardrail classifiers**—small models fit cheaply on single GPUs or MIG slices, run constantly on every RAG call, and tolerate simple ops.

**Trap:** Evaluating model downgrades or quantization solely on cost/token without measuring downstream retry multipliers and CPQU on an end-to-end eval harness.

---

### Q3 (Hard): Walk through sizing a production serving cluster from scratch for Llama-3 70B serving 40 QPS (1.5K in / 500 out, TTFT < 500ms, TPOT < 35ms, multi-AZ HA). How does your answer change if prompt length grows 6× to 9K tokens?
**Answer:**
Walk sequentially through the five sizing steps (as worked in §3B):
1. **Weights & TP:** FP8 weights ($70\text{ GB}$) + FP8 KV ($160\text{ KiB/tok}$). TP=1 OOMs; **TP=2** on H100 80GB leaves $64\text{ GB}$ KV headroom (4 replicas/node) while minimizing NVLink collective cost.
2. **KV Ceiling & Throughput:** Worst-case 2K sequence uses $328\text{ MB} \implies B_{\max\_\text{KV}} = 195$. Compute demand ($60\text{K}$ prefill tok/s $\approx 4.24$ replicas) + decode demand ($20\text{K}$ tok/s $\approx 5.50$ replicas) with 12% scheduling slack requires **11 active TP=2 replicas** (Little's Law concurrency $= 52 \ll 195$).
3. **Node Packing & HA:** 11 replicas $= 22$ GPUs (3 nodes $= 12$ replicas has no node-failure buffer) $\implies$ **4 nodes = 32 H100s** ($N+1$ multi-AZ HA, `$70K/mo` reserved GPU).

**What breaks if prompts grow 6× to $L_{\text{in}} = 9,000$ tokens?**
- Prefill compute surges $6\times$ to **$360,000\text{ prefill tok/s}$** ($\sim 25.5$ replica-equivalents alone!), blowing past decode as the dominant cost and doubling KV footprint per request ($1.5\text{ GB/req}$ in FP8 $\implies B_{\max\_\text{KV}}$ drops to $42$ on TP=2!).
- **Architectural pivot:** (a) Enable **prefix caching + prefix-aware routing** if the 9K prompt shares RAG/system context; (b) Upgrade to **TP=4** (more HBM KV headroom per replica + faster prefill TTFT); and (c) Consider **Prefill/Decode Disaggregation** so the huge prefill surge scales compute independently without breaking TPOT SLAs on the decode pool.

**Cross-questions to expect:**
- *Why did you use `avg_in + avg_out` for KV capacity checks instead of just `avg_out`?* -> Because KV cache stores **both** prompt tokens (generated during prefill) and output tokens until the request finishes; ignoring $L_{\text{in}}$ severely underestimates active KV pressure on RAG workloads!
- *If traffic is half that (20 QPS) at night, should you use autoscaling down to 2 nodes?* -> Yes, *if* your cloud provides reliable spot/on-demand H100 capacity and your 3-minute scale-up cold start won't miss morning ramp SLAs; otherwise reserved baseline + API overflow is safer.

**Trap:** Sizing solely on decode tokens/s (`40 QPS × 500 out = 20K tok/s`) and forgetting that prefill consumes GPU time too—at $L_{\text{in}} = 9\text{K}$, prefill consumes $5\times$ more cluster capacity than decode!

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Compare **all-in TCO** (GPUs $\times$ HA $\times$ diurnal utilization + ops engineering) against API bills (with caching/batch discounts), and optimize **Cost per Quality Unit (CPQU)** rather than raw \$/token.
  - Size clusters systematically: **Precision & TP** $\to$ **KV concurrency check** $\to$ **Prefill + Decode time-share at SLA** $\to$ **Little's Law verification** $\to$ **Node packing + $N+1$ HA**.
  - **Hybrid architectures** (self-host narrow high-volume steps + baseline capacity; burst & escalate complex queries to hosted APIs) beat dogmatic "all-API" or "all-self-hosted" choices.
- **Connections:**
  - Roofline & KV formulas underlying fleet sizing -> [Inference Physics (Prefill, Decode & Roofline)](./01-inference-physics-prefill-decode-and-roofline.md)
  - Parallelism topology & NVLink packing -> [GPU Hardware, Interconnects & Parallelism](./05-gpu-hardware-interconnects-and-parallelism.md)
  - Autoscaling, routing & multi-tenancy -> [Distributed Serving, Prefix Routing & Multi-Tenancy](./06-distributed-serving-routing-and-multi-tenancy.md)
  - Application-layer cost modeling & model cascades -> [Cost Modeling, Model Routing & Cascades](../13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md)
  - System design interview math & frameworks -> [AI System Design Framework & Math](../17-ai-system-design-cases/01-ai-system-design-framework-and-math.md) and [Tradeoffs & Comparisons Matrix](../18-interview-prep/02-tradeoffs-and-comparisons-matrix.md)
