---
module: "10 — Systems and Scale"
topic: "Cost Optimization and ML FinOps"
subtopic: "Unit Economics, Spot Checkpoint Recovery, Dynamic Batching, Cascade Serving, and Storage Tiering"
prerequisites: ["01-model-compression-and-distillation.md", "02-quantization-and-pruning.md"]
difficulty: "intermediate"
tags: ["finops", "cost-optimization", "spot-instances", "cascade-serving", "dynamic-batching", "unit-economics"]
status: "unread"
---
# Cost Optimization and ML FinOps

```mermaid
flowchart TD
    AUDIT["ML Cost Audit (Training + Serving + Storage)"] --> SPLIT{"Where Does Spend Concentrate?"}
    SPLIT -->|"Training Compute"| TR["Spot / Preemptible + Optimal Checkpointing + BF16"]
    SPLIT -->|"Online Inference Fleet"| INF["Dynamic Batching + Cascade Routing + Caching"]
    SPLIT -->|"Data Lake & Feature Store"| ST["Parquet + Zstd + Partition Pruning + Hot/Warm/Cold Tiering"]
    TR --> METRIC["Track Unit Economics: Cost per Run & Cost per Quality Point"]
    INF --> METRIC2["Track Cost per 1M Predictions at Target p99 SLO"]
    ST --> METRIC3["Track Bytes Scanned per Query & GB-Month per Tier"]
```

## 1. The Problem & Intuition

An ML team ships a fraud or ranking model that meets offline AUC targets, only to discover three months later that inference costs USD 45,000/month for a product generating USD 30,000 in incremental margin—or that a single unpartitioned Spark feature backfill scanned 10 TB per run across 365 days. Unoptimized ML infrastructure routinely wastes 40–70% of its cloud budget because GPUs sit at 15% utilization serving batch-1 requests, training runs pay 100% on-demand prices without preemption checkpointing, and expensive models score trivial requests that a 1 ms heuristic or small classifier handles identically.

**The core insight:** cost optimization is **unit-economics engineering**, not blind cost-cutting. Cutting GPU spend by 50% while dropping recall enough to leak USD 2M in fraud is negative ROI. Senior ML engineers optimize **cost per 1M predictions** and **cost per quality point** (AUC, NDCG, or business margin) subject to explicit latency and reliability SLOs.

---

## 2. First-Principles Mechanics

### Unit Economics of Training and Inference

Every ML workload reduces to two unit-economic equations:

$$\text{Training Cost per Run} = \frac{N_{\text{GPU}} \cdot T_{\text{hours}} \cdot P_{\text{hourly}} \cdot (1 - d_{\text{spot}})}{\eta_{\text{goodput}}}, \qquad \text{Cost per 1M Predictions} = \frac{10^6}{3600 \cdot \text{QPS}_{\text{replica}}} \cdot P_{\text{replica/hr}}$$

Here $d_{\text{spot}} \in (0, 1)$ is the spot discount rate, and **goodput** $\eta_{\text{goodput}} \in (0, 1]$ is the fraction of paid compute hours that actually advance training rather than getting lost to preemption rollbacks, checkpoint I/O, or idle stalls. On inference, **replica QPS** scales nearly linearly with batch size up to the GPU's compute-bound knee: moving a GPU from batch $1$ (20 QPS) to dynamic batch $16$ (220 QPS) cuts cost per 1M predictions by **$11\times$** with zero accuracy change.

### Spot Instances & Optimal Checkpoint Interval (Young-Daly Math)

Spot/preemptible instances discount GPU prices by **60–85%** ($d_{\text{spot}} \approx 0.60\text{–}0.85$), at the cost of periodic preemption. If you checkpoint too rarely, every preemption erases hours of gradient steps; if you checkpoint too often, synchronous S3 writes stall training.

Minimizing total wasted time (checkpoint overhead + expected rework lost on failure) yields the classic **Young-Daly optimal checkpoint interval**:

$$\tau^* \approx \sqrt{2 \cdot C_{\text{ckpt}} \cdot \text{MTBF}}$$

where $C_{\text{ckpt}}$ is the time to write and flush one checkpoint and $\text{MTBF}$ is the mean time between cluster preemptions. When $C_{\text{ckpt}} = 2\text{ min}$ and $\text{MTBF} = 8\text{ hours} = 480\text{ min}$, $\tau^* = \sqrt{2 \cdot 2 \cdot 480} \approx \mathbf{44\text{ min}}$. Asynchronous background checkpointing cuts $C_{\text{ckpt}}$ on the critical path to seconds, slashing $\tau^*$ and pushing goodput $\eta_{\text{goodput}}$ above $97\%$.

### Inference Serving Tiers, Dynamic Batching, Cascade & Caching

| Lever | Mechanism | Accuracy Impact | Typical Cost Cut | Safe When / Avoid When |
|---|---|---|---|---|
| **Batch vs. Real-Time Tiering** | Score offline nightly/hourly into Redis/DynamoDB instead of live GPU serving | Zero (unless intra-session context matters) | **5–20x** | Safe for daily recommendations/churn; avoid for fraud/bidding |
| **Dynamic Batching** | Buffer requests up to `max_wait_ms` (e.g., 5–10 ms) to fill GPU Tensor Cores | **Zero** (identical weights/math) | **3–8x** | Safe whenever `max_wait_ms` fits p99 SLO; avoid at ultra-low QPS if timeout dominates |
| **Cascade Routing** | Fast stage (rules / small quantized model) handles confident majority; escalate uncertain tail | Minimal if confidence is calibrated | **3–6x** | Safe when 70%+ of traffic is "easy"; avoid if cheap stage is overconfident |
| **Result Caching** | Hash canonical feature payload; serve cached score within TTL | Bounded by staleness window | **2–4x** (40–70% hit rate) | Safe for search/feeds; **never** cache real-time fraud/risk decisions |

### Storage Tiering & Columnar Scan Economics

Storage bills rarely rival GPU bills on disk volume—they explode via **read amplification** and **hot-cache misallocation**. Storing 100M training rows in uncompressed CSV takes ~48 GB, whereas **Parquet + Zstd** takes ~5 GB ($9.6\times$ smaller) and skips unneeded columns and date partitions via predicate pushdown and partition pruning. Meanwhile, keeping cold 90+ day snapshots in Redis (USD 0.16/GB-month) instead of S3 Standard (USD 0.023/GB-month) or Glacier (USD 0.004/GB-month) wastes $7\times$–$40\times$ per GB.

---

## 3. Worked Numerical / Trace Example

Suppose an e-commerce fraud/risk scoring service handles **10,000 QPS** at peak (864M requests/day) using a single heavy Transformer-tabular ensemble running on T4/A10G GPUs at **USD 1.00/GPU-hour**.

**Baseline (Single heavy model, unbatched):**
- Heavy model latency at batch $1$: $20\text{ ms} \implies 50\text{ QPS/GPU}$ (at $100\%$ theoretical saturation; practically ~35 QPS/GPU at $70\%$ target utilization).
- GPUs required: $\lceil 10{,}000 / 35 \rceil = \mathbf{286\text{ GPUs}} \implies \mathbf{\text{USD } 286/\text{hr}} = \mathbf{\text{USD } 205{,}920/\text{month}}$.
- Cost per 1M predictions: $\frac{286 \times 1.00}{10{,}000 \times 3600 / 10^6} = \frac{286}{36{,}000} \times 10^3 = \mathbf{\text{USD } 7.94 / 1\text{M predictions}}$.

**Step 1 — Add Dynamic Batching (`max_wait_ms = 5 ms`, batch 16):**
- Batch-16 inference takes $35\text{ ms} \implies \frac{16}{0.035} = 457\text{ QPS/GPU}$ (say **320 QPS/GPU** at $70\%$ utilization).
- GPUs required: $\lceil 10{,}000 / 320 \rceil = \mathbf{32\text{ GPUs}} \implies \mathbf{\text{USD } 32/\text{hr}}$ (**USD 0.89 / 1M predictions**, an $8.9\times$ savings with zero accuracy change!).

**Step 2 — Add 3-Stage Cascade + Calibration:**
- Stage 1 (deterministic allow/deny rules, $0.2\text{ ms}$ CPU): resolves **50%** of traffic cleanly.
- Stage 2 (INT8 distilled LightGBM/MLP on CPU/cheap GPU, $2\text{ ms}$, USD 0.10/hr equivalent per 1,000 QPS): resolves **35%** of total traffic with calibrated confidence $\ge 0.92$ or $\le 0.08$.
- Stage 3 (heavy batched GPU model at 320 QPS/GPU): receives only the remaining **15%** ($1{,}500\text{ QPS}$).
- Stage 3 GPUs needed: $\lceil 1{,}500 / 320 \rceil = \mathbf{5\text{ GPUs}}$ (USD 5.00/hr) + Stage 2 CPU/lightweight fleet (~USD 0.50/hr) = **USD 5.50/hr** (**USD 3,960/month**).
- Expected latency: $0.50(0.2) + 0.35(2.0) + 0.15(35.0) = \mathbf{6.05\text{ ms}}$ average, and cost drops from **USD 7.94** to **USD 0.15 per 1M predictions** ($52\times$ total reduction).

**Spot Training Check:**
- Training a 100-GPU-hour job on `p4d.24xlarge` (USD 32.77/hr on-demand for 8 GPUs = USD 4.10/GPU-hr) with $d_{\text{spot}} = 0.65$ and $\eta_{\text{goodput}} = 0.94$:
  $$\text{Cost} = \frac{100 \times 4.10 \times (1 - 0.65)}{0.94} = \frac{143.50}{0.94} = \mathbf{\text{USD } 152.66}\text{ (vs. USD 410.00 on-demand)}$$

---

## 4. Minimal Production / Reference Pattern

Notice how `compute_training_cost` fixes two classic bugs: validating `spot_discount_rate` strictly inside $(0, 1)$ (never defaulting to `1.0`, which silently returns zero cost!) and explicitly importing `datetime` and `timezone` from `datetime` for timezone-safe object age checks.

```python
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Dict

ON_DEMAND_HOURLY_USD: Dict[str, float] = {
    "g5.48xlarge": 16.29,   # 8x A10G GPUs
    "p3.16xlarge": 24.48,   # 8x V100 GPUs
    "p4d.24xlarge": 32.77,  # 8x A100 GPUs
}


def compute_training_cost(
    instance_hours: float,
    instance_type: str,
    spot_discount_rate: float = 0.65,
    goodput: float = 0.95,
) -> float:
    """Compute effective spot training spend in USD with validated discount rate."""
    if instance_type not in ON_DEMAND_HOURLY_USD:
        raise ValueError(f"Unknown instance_type: {instance_type}")
    if not 0.0 <= spot_discount_rate < 1.0:
        raise ValueError("spot_discount_rate must be in [0.0, 1.0); 1.0 would imply free compute")
    if not 0.0 < goodput <= 1.0:
        raise ValueError("goodput must be in (0.0, 1.0]")

    effective_hourly = ON_DEMAND_HOURLY_USD[instance_type] * (1.0 - spot_discount_rate)
    return (instance_hours * effective_hourly) / goodput


def optimal_checkpoint_interval_minutes(ckpt_write_min: float, mtbf_hours: float) -> float:
    """Young-Daly approximation for optimal checkpoint frequency under preemptions."""
    if ckpt_write_min <= 0.0 or mtbf_hours <= 0.0:
        raise ValueError("ckpt_write_min and mtbf_hours must be positive")
    mtbf_min = mtbf_hours * 60.0
    return math.sqrt(2.0 * ckpt_write_min * mtbf_min)


def cost_per_million_predictions(
    qps_per_replica: float,
    replica_hourly_usd: float,
    target_utilization: float = 0.70,
) -> float:
    """Unit serving cost per 1M predictions accounting for headroom utilization."""
    effective_qps = qps_per_replica * target_utilization
    if effective_qps <= 0.0:
        raise ValueError("effective_qps must be positive")
    preds_per_hour = effective_qps * 3600.0
    return (1_000_000.0 / preds_per_hour) * replica_hourly_usd


def should_archive_object(last_modified_utc: datetime, cutoff_days: int = 90) -> bool:
    """Check whether an object is eligible for cold-tier archival using UTC timestamps."""
    if last_modified_utc.tzinfo is None:
        last_modified_utc = last_modified_utc.replace(tzinfo=timezone.utc)
    age_days = (datetime.now(timezone.utc) - last_modified_utc).days
    return age_days > cutoff_days


if __name__ == "__main__":
    train_usd = compute_training_cost(48.5, "p4d.24xlarge", spot_discount_rate=0.68, goodput=0.94)
    ckpt_min = optimal_checkpoint_interval_minutes(ckpt_write_min=2.5, mtbf_hours=8.0)
    unit_cost = cost_per_million_predictions(qps_per_replica=320.0, replica_hourly_usd=1.00)
    old_ts = datetime(2025, 1, 1, tzinfo=timezone.utc)
    print(f"Spot train cost: USD {train_usd:.2f} | Opt ckpt: {ckpt_min:.1f}m | Unit cost: USD {unit_cost:.3f}/1M")
    print("Eligible for Glacier archive:", should_archive_object(old_ts))
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Inverted discount bug** | FinOps tracker logs USD 0.00 for every training run | Default `spot_discount=1.0` subtracted from `1.0` (`1 - 1.0 = 0`) | Name parameter `spot_discount_rate` explicitly and assert `0 <= rate < 1` |
| **Uncalibrated cascade router** | Serving bill drops 70%, but business error rate spikes silently | Fast stage is overconfident on out-of-distribution inputs and rarely escalates | Calibrate Stage 2 probabilities (Platt/Isotonic) and alert if escalation rate deviates from baseline |
| **Preemption thrash** | Spot training job runs 12 hours and advances only 2 epochs | Checkpoint interval exceeds MTBF or spot pool lacks capacity without fallback | Use Young-Daly interval $\tau^*$, async checkpointing, and on-demand fallback after $N$ preemptions |
| **Stale prediction cache** | Fraud/pricing decisions act on 5-minute-old state | Aggressive result caching applied to state-sensitive real-time scoring | Restrict TTL prediction caching to static/slow-moving features (search, feed) |
| **Unpartitioned lake scans** | Monthly BigQuery/Spark bill dwarfs GPU training cost | Queries filter on derived expressions (`DATE(ts)`) instead of raw partition columns | Partition by ingestion/event date, store as Parquet + Zstd, enforce partition filters |

**What breaks first in practice:** **sizing GPU fleets for average QPS and optimizing cost without quality guardrails.** If you autoscale strictly on average GPU utilization, burst traffic violates p99 latency SLOs during scale-up cold starts (30–90 s to load weights); conversely, aggressively quantizing or cascading without tracking **cost per AUC/business-metric unit** trades visible cloud savings for invisible revenue loss.

---

## 6. Interview Angles

### [Easy] Why are spot instances great for training and batch inference, yet dangerous for synchronous online serving?
Training and batch jobs write periodic checkpoints to durable object storage; losing a node via 2-minute preemption notice merely pauses progress and resumes from the last checkpoint with a small goodput tax, unlocking 60–85% compute discounts. Synchronous online serving holds live user connections and strict p99 availability SLOs; simultaneous cloud spot reclamation across an availability zone drops fleet capacity faster than new GPU replicas can cold-start (30–60 s weight load), causing 503 storms unless backed by warm on-demand baseline capacity.

**Cross-questions to expect:**
- *Can you ever use spot GPUs for online inference?* — Yes, for overflow burst replicas behind an on-demand baseline floor, or for async/queue-backed workers where minute-scale retries are acceptable.
- *What happens if checkpoint frequency is way higher or way lower than the Young-Daly optimum?* — Too frequent wastes steady-state compute on I/O serialization; too sparse loses excessive rework per preemption.

**Trap:** Claiming spot instances "just work" for any workload without checkpointing and multi-instance-family fallback.

### [Medium] Dynamic batching cuts serving cost dramatically with zero accuracy loss, whereas cascade serving and quantization carry risk. Explain why and how you guard both.
Dynamic batching changes *scheduling*, not *math*: requests waiting 2–5 ms are stacked into the exact same FP16/BF16 matrix multiply, keeping predictions bit-equivalent while raising GPU arithmetic intensity. **Quantization** alters numerical precision and **cascade serving** routes subsets of requests to weaker models. Guard them by: (1) calibrating cascade escalation thresholds on held-out stratified data, (2) monitoring **escalation rate** and **disagreement rate** in shadow mode before live rollout, and (3) comparing candidate variants on **cost per quality unit** rather than raw cost per request.

**Cross-questions to expect:**
- *When does dynamic batching actually hurt p99 latency?* — During low-traffic lulls if `max_wait_ms` is set too high (every lone request waits the full timeout) or under burst saturation when queue depth exceeds batch throughput.
- *Should you ever cache fraud-scoring predictions?* — No, unless strictly keyed on immutable request state; user velocity changes millisecond by millisecond, so cached scores let attacks slip through.

**Trap:** Evaluating cost levers solely on mean latency and average cost instead of p99 latency and segment-level accuracy.

### [Hard] Your ML platform spends USD 120k/month across training, online inference, and feature pipelines, with zero attribution. Design a FinOps audit and cut spend 50% in 60 days without hurting SLOs.
First, instrument **cost attribution** per model, pipeline, and team: tag training runs in MLflow/K8s with GPU-hours $\times$ effective hourly rate, log per-endpoint QPS and replica utilization, and track warehouse bytes scanned per DAG. Second, attack the largest lever based on measured utilization:
1. **Inference (typically 60–80% of mature spend):** If GPU utilization $< 25\%$, enable dynamic/continuous batching and rightsize instance types (A10G/L4 instead of A100 for small encoders); apply INT8/FP8 quantization on memory-bound models; introduce a 2-stage cascade if $>50\%$ of inputs are trivial.
2. **Training:** Enforce spot/preemptible pools with async Young-Daly checkpointing, BF16 mixed precision, and auto-termination on zombie dev notebooks/idle clusters.
3. **Data/Storage:** Convert CSV/unpartitioned Parquet to Zstd-compressed date-partitioned Iceberg/Parquet, enforce partition pruning in SQL/Spark, and lifecycle old artifacts to cold storage after 90 days.
Verify every change against automated canary quality gates and cost-per-1M-prediction dashboards.

**Cross-questions to expect:**
- *Which of those changes gives the fastest win with zero model risk?* — Killing idle dev GPUs, switching batch/training to spot + BF16, enabling partition pruning, and tuning dynamic batching—none alter model weights or prediction distributions.
- *How do you compute cost-efficiency for an LLM endpoint vs. a tabular classifier?* — Tabular classifiers are measured in **USD per 1M predictions**; autoregressive LLMs depend heavily on prompt/output token counts, KV-cache memory, and goodput at TTFT/TPOT SLOs.

**Trap:** Proposing model distillation or retraining first; infrastructure waste (idle GPUs, unbatched inference, unpartitioned scans) almost always yields faster, risk-free 30–50% savings before touching model architectures.

---

## 7. Takeaways & Connections

- **Measure unit economics, not raw cloud bills:** Track cost per training run (with goodput), cost per 1M predictions at p99 SLO, and cost per quality point.
- **Zero-accuracy-loss levers come first:** Dynamic batching, BF16 mixed precision, spot training with Young-Daly checkpointing, and Parquet+Zstd partition pruning deliver huge savings without altering predictions.
- **Guard accuracy-trading levers:** Calibrate cascade confidence thresholds and validate quantization on production-matched traffic slices.
- **LLM serving economics & capacity planning:** For KV-cache sizing, token-level cost per million tokens, and GPU fleet sizing for LLMs, see [`../../ai-engineering/12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md`](../../ai-engineering/12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md).
- **Previous / Next:** [02 — Quantization & Pruning](02-quantization-and-pruning.md) · [04 — Distributed Training & Reliability](04-distributed-training-and-reliability.md).
