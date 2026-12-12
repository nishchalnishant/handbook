---
module: "13 — ML System Design"
topic: "ML System Design Framework"
subtopic: "45-Min Playbook, Problem Framing, Serving Math & KV Cache Sizing"
prerequisites: ["../10-systems-and-scale/README.md", "../11-production-ml/README.md"]
difficulty: "intermediate"
tags: ["system-design", "interview-framework", "capacity-planning", "kv-cache", "monitoring", "serving"]
status: "unread"
---
# ML System Design Framework & Capacity Math

```mermaid
flowchart LR
    S1["1. Clarify Scope<br/>(0-5 min)<br/>Product · Latency · Stakes"] --> S2["2. Metrics & Framing<br/>(5-10 min)<br/>Objective · Offline vs Online"]
    S2 --> S3["3. Data & Leakage<br/>(10-16 min)<br/>Labels · Point-in-Time · Bias"]
    S3 --> S4["4. Baseline & Features<br/>(16-22 min)<br/>Simple Heuristic · Feature Store"]
    S4 --> S5["5. Architecture<br/>(22-32 min)<br/>Retrieval -> Ranking -> Re-rank"]
    S5 --> S6["6. Serving & Capacity Math<br/>(32-40 min)<br/>QPS · VRAM · KV Cache · Cost"]
    S6 --> S7["7. Monitoring & Rollback<br/>(40-45 min)<br/>PSI · Calibration · Canary"]
    S6 -. "Latency / Cost Violated" .-> S5
    S7 -. "Drift / Skew Detected" .-> S3
```

## 1. The Problem & Intuition

Most ML system design interviews fail in the first five minutes, not the last ten. A candidate hears *"Design a recommendations feed"* or *"Design a fraud detector"* and immediately draws a two-tower neural network or an XGBoost ensemble without asking whether the system runs in batch overnight or at 20 ms P99, how labels arrive, or what a false positive costs in dollars.

In production, the model is rarely more than 10% of the system. What breaks at scale is the surrounding contract: mismatched training and serving features, proxy metrics (like offline AUC) that improve while business revenue drops, uncalibrated probabilities feeding an expected-value decision, or memory exhaustion from underestimating inference state. An ML system design interview tests whether you can **drive every architectural box from a concrete constraint**—latency budget, label delay, error cost, or memory bandwidth—rather than reciting buzzwords.

Notice the ordering principle: **intuition and business framing precede model selection**. You cannot choose a loss function until you know whether the downstream consumer needs rank order (NDCG), calibrated expected value (log loss + isotonic calibration), or minimum expected financial cost.

---

## 2. First-Principles Mechanics

### The 7-Step 45-Minute Whiteboard Playbook

| Step | Time | Core Question | Concrete Whiteboard Output |
|---|---|---|---|
| **1. Clarify Scope** | 0–5 min | What is the user action, latency SLA, scale, and cost of errors? | 4–5 fixed assumptions (`QPS`, `P99`, `read/write`, `label delay`) |
| **2. Frame & Metrics** | 5–10 min | Regression, classification, ranking, or bandit? Which offline metric tracks business KPI? | Loss function + 1 offline proxy + 1 online A/B metric + guardrail |
| **3. Data & Leakage** | 10–16 min | Where do labels come from? What is delayed, censored, or biased? | Event log schema + point-in-time join + bias mitigation (IPS/exploration) |
| **4. Baseline & Features** | 16–22 min | What is the dumbest heuristic baseline? Which batch vs real-time features matter? | Rule/logistic baseline + offline vs online feature store split |
| **5. Model Architecture** | 22–32 min | Single-stage GBT vs two-stage Retrieval + Ranking + Re-ranking? | End-to-end pipeline diagram with candidate funnel counts |
| **6. Serving & Math** | 32–40 min | Batch, streaming, or real-time RPC? How many CPUs/GPUs or cache nodes? | BotE math: `QPS_peak`, concurrency $L$, VRAM / KV cache, cost/day |
| **7. Monitoring & Rollback** | 40–45 min | How do we detect silent degradation before revenue drops? | 3-layer alerts (SRE, PSI/calibration, KPI) + shadow -> canary -> rollback |

### Clarifying Questions That Actually Change the Diagram

Ask only questions whose answers alter the architecture:

- **Serving mode (Batch vs Streaming vs Real-Time):** Nightly CRM scoring runs as a Spark batch job with zero latency budget; ad CTR or fraud scoring requires `<50 ms` synchronous RPC backed by an in-memory online feature store (Redis/DynamoDB) plus streaming Flink aggregations for 5-minute velocity features.
- **Scale & Funnel Size:** Scoring 100M items in 50 ms is impossible with a cross-network. Whenever the candidate corpus $N > 10^4$, you must insert a **two-stage funnel**: fast retrieval (ANN / inverted index / business filters reducing $10^8 \to 10^3$ in `<15 ms`) followed by a heavy ranker ($10^3 \to 10^2$ in `<25 ms`) and a listwise re-ranker ($10^2 \to 10$ for diversity/policy).
- **Cost Asymmetry & Calibration:** For search/feeds, relative order suffices (pairwise/listwise ranking). For ads auctions (`eCPM = 1000 * pCTR * CPC`), fraud blocking, or credit underwriting, downstream arithmetic consumes the raw probability—so **calibration** is mandatory, not optional.
- **Label Delay & Survivorship Bias:** In fraud or LTV, true labels take days or months to mature, and blocked transactions never reveal whether they were actually fraudulent. You need delayed-feedback attribution windows and a small, risk-bounded exploration slice (`1%–2%` randomized approval or IPS reweighting) to avoid feedback collapse.

### Serving & Capacity Math (Classic ML vs LLM Inference)

Every serving sizing check starts with throughput and concurrency via **Little's Law**:

$$\text{QPS}_{\text{avg}} = \frac{\text{DAU} \times R_{\text{user}}}{86{,}400}, \qquad \text{QPS}_{\text{peak}} = \text{QPS}_{\text{avg}} \times M_{\text{peak}}, \qquad L_{\text{concurrent}} = \text{QPS}_{\text{peak}} \times W_{p95}$$

where $R_{\text{user}}$ is requests per user per day, $M_{\text{peak}} \in [3, 10]$ is the diurnal peak multiplier, and $W_{p95}$ is P95 request residence time in seconds.

For **LLM-backed features** (summarizers, copilots, semantic re-rankers), decoding is autoregressive: every generated token attends to all prior Keys and Values. Recomputing prefix $K/V$ projections at every step scales as $O(T^2)$, so serving engines cache them. The exact **KV cache memory** for a sequence of $T$ tokens across $L$ transformer layers with $n_{\text{kv}}$ key-value heads, head dimension $d_{\text{head}}$, and precision $b_{\text{kv}}$ bytes per scalar (`2 B` for BF16/FP16, `1 B` for FP8/INT8) is:

$$M_{\text{KV}} = 2 \times L \times n_{\text{kv}} \times d_{\text{head}} \times b_{\text{kv}} \times T$$

The leading factor of $2$ accounts for storing both **Key** and **Value** tensors per layer. Notice how **Grouped-Query Attention (GQA)** shrinks $n_{\text{kv}}$ relative to full Multi-Head Attention (MHA, where $n_{\text{kv}} = n_{\text{q}}$), proportionally cutting KV cache memory and HBM bandwidth pressure during decode.

> **Modern LLM / Agent / RAG Deep-Dives:** For full token-economics routing, prefill vs. decode roofline physics, PagedAttention, ACL-aware RAG, and agent system design cases, see [AI System Design Framework & Math](../../ai-engineering/17-ai-system-design-cases/01-ai-system-design-framework-and-math.md).

### Cost-Optimal Thresholding & 3-Layer Monitoring

When a classifier gates an action with asymmetric costs—blocking a legitimate user costs $C_{\text{FP}}$ while missing fraud costs $C_{\text{FN}}$—expected cost at threshold $\tau$ is minimized when predicted fraud probability satisfies:

$$p(y=1 \mid x) \cdot C_{\text{FN}} > (1 - p(y=1 \mid x)) \cdot C_{\text{FP}} \implies \tau^* = \frac{C_{\text{FP}}}{C_{\text{FP}} + C_{\text{FN}}}$$

Once deployed, monitor three independent layers:
1. **Infrastructure (SRE):** P99 latency, 5xx error rate, feature-store timeout fallback rate.
2. **Model Health:** Input feature drift via **Population Stability Index (PSI)**, score distribution shift, and slice-level calibration error:
   $$\text{PSI} = \sum_{i=1}^{B} (A_i - E_i) \ln\left(\frac{A_i}{E_i}\right)$$
   where $E_i$ is baseline bin share and $A_i$ is current bin share (`PSI < 0.1` stable, `0.1–0.25` moderate shift, `> 0.25` investigate/retrain).
3. **Business KPI:** Conversion, revenue per mille (RPM), chargeback rate, or user retention against a persistent holdout or canary.

---

## 3. Worked Numerical / Trace Example

### Part A: Exact KV Cache Sizing (Llama-3-8B GQA vs MHA)

Suppose you self-host **Llama-3-8B** in BF16 ($b_{\text{kv}} = 2\text{ bytes}$) with $L = 32$ layers, $n_{\text{q}} = 32$ query heads, and $d_{\text{head}} = 128$:

1. **With Grouped-Query Attention ($n_{\text{kv}} = 8$) for $T = 1{,}000$ tokens:**
   $$M_{\text{KV, GQA}} = 2 \times 32 \times 8 \times 128 \times 2 \times 1{,}000 = 131{,}072{,}000\text{ bytes}$$
   Converting units precisely:
   - Decimal megabytes ($10^6\text{ B}$): $131{,}072{,}000 / 10^6 = 131.07\text{ MB}$ (`~131 MB` per 1K tokens).
   - Binary mebibytes ($2^{20}\text{ B} = 1{,}048{,}576\text{ B}$): $131{,}072{,}000 / 1{,}048{,}576 = 125.00\text{ MiB}$ per 1K tokens.
2. **With standard Multi-Head Attention ($n_{\text{kv}} = 32$, $4\times$ larger) for $T = 1{,}000$ tokens:**
   $$M_{\text{KV, MHA}} = 2 \times 32 \times 32 \times 128 \times 2 \times 1{,}000 = 524{,}288{,}000\text{ bytes} = 524.29\text{ MB} \; (500.00\text{ MiB})$$
3. **Concurrency Check on an 80 GB H100 (`80,000 MB`):**
   - Model weights in BF16: $8 \times 10^9 \times 2\text{ B} = 16\text{ GB}$.
   - Reserve `~10 GB` for activations, CUDA graphs, and runtime overhead, leaving `~54 GB` (`54,000 MB`) for the KV cache pool.
   - At average context $S = 4{,}000$ tokens (`4 * 131.07 MB = 524.29 MB` per sequence under GQA), a single GPU supports:
     $$B_{\max} = \left\lfloor \frac{54{,}000}{524.29} \right\rfloor = 102\text{ concurrent sequences}$$
   - Under MHA (`4 * 524.29 MB = 2,097.15 MB` per sequence), capacity collapses to $\lfloor 54{,}000 / 2{,}097.15 \rfloor = 25$ concurrent sequences—a $4\times$ GPU bill increase for the exact same traffic!

### Part B: Fraud Threshold Cost Sizing

Suppose a payment classifier evaluates transactions where blocking a legitimate payment costs `USD 20` ($C_{\text{FP}} = 20$) in lost margin and support churn, while approving a fraudulent payment costs `USD 180` ($C_{\text{FN}} = 180$) in chargeback and network penalties:

$$\tau^* = \frac{20}{20 + 180} = \frac{20}{200} = 0.10$$

Any transaction with calibrated $p(\text{fraud} \mid x) > 0.10$ should be blocked or routed to step-up authentication—not the default `0.50` threshold. At `0.50`, a transaction with `p = 0.30` has expected fraud loss $0.30 \times 180 = \text{USD } 54$ vs expected block cost $0.70 \times 20 = \text{USD } 14$, losing `USD 40` in expectation per decision.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class TransformerKVSpec:
    name: str
    layers: int
    n_kv_heads: int
    head_dim: int
    kv_bytes: int = 2  # 2 = BF16/FP16, 1 = FP8/INT8

    def bytes_per_token(self) -> int:
        return 2 * self.layers * self.n_kv_heads * self.head_dim * self.kv_bytes

    def mb_for_tokens(self, tokens: int) -> float:
        return (self.bytes_per_token() * tokens) / 1_000_000.0

    def mib_for_tokens(self, tokens: int) -> float:
        return (self.bytes_per_token() * tokens) / (1024.0 * 1024.0)


def optimal_decision_threshold(cost_fp: float, cost_fn: float) -> float:
    """Bayes-optimal probability cutoff minimizing expected financial loss."""
    if cost_fp < 0 or cost_fn <= 0:
        raise ValueError("Costs must be non-negative with cost_fn > 0.")
    return cost_fp / (cost_fp + cost_fn)


def compute_psi(expected: list[float], actual: list[float], eps: float = 1e-6) -> float:
    """Population Stability Index between baseline and current bin distributions."""
    if len(expected) != len(actual) or not expected:
        raise ValueError("Bin lists must be non-empty and equal length.")
    psi = 0.0
    for e_raw, a_raw in zip(expected, actual):
        e = max(e_raw, eps)
        a = max(a_raw, eps)
        psi += (a - e) * math.log(a / e)
    return psi


if __name__ == "__main__":
    llama3_8b_gqa = TransformerKVSpec("Llama-3-8B-GQA", layers=32, n_kv_heads=8, head_dim=128)
    llama3_8b_mha = TransformerKVSpec("Llama-3-8B-MHA", layers=32, n_kv_heads=32, head_dim=128)

    gqa_mb = llama3_8b_gqa.mb_for_tokens(1000)
    gqa_mib = llama3_8b_gqa.mib_for_tokens(1000)
    mha_mb = llama3_8b_mha.mb_for_tokens(1000)

    assert abs(gqa_mb - 131.072) < 1e-3, gqa_mb
    assert abs(gqa_mib - 125.0) < 1e-6, gqa_mib
    assert abs(mha_mb - 524.288) < 1e-3, mha_mb
    assert abs(optimal_decision_threshold(20.0, 180.0) - 0.10) < 1e-9

    psi_val = compute_psi([0.25, 0.25, 0.25, 0.25], [0.40, 0.25, 0.20, 0.15])
    print(f"GQA 1K KV: {gqa_mb:.2f} MB ({gqa_mib:.1f} MiB) | MHA 1K KV: {mha_mb:.2f} MB")
    print(f"Bayes threshold: {optimal_decision_threshold(20.0, 180.0):.2f} | PSI: {psi_val:.4f}")
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Training-Serving Skew** | High offline AUC, poor live KPI | Offline Spark feature logic diverges from online Flink/API code or uses future rows | Log serving feature vectors at inference time; enforce point-in-time feature store joins |
| **Proxy-KPI Divergence** | Offline AUC/RMSE improves, business revenue drops | Ranking improves while probability calibration degrades (or clicks != satisfaction) | Evaluate ECE/calibration per slice; pair offline metrics with guardrail A/B tests |
| **Label Censorship / Feedback Loop** | Fraud catch rate slowly decays despite retraining | Model trains only on previously approved traffic; blocked items have no counterfactual label | Reserve 1%–2% randomized exploration/audit budget; apply IPS weights during retraining |
| **KV Cache OOM / Tail Spike** | P99 TTFT explodes under burst traffic | Sizing for average prompt length ignores long-tail contexts and decode residence time | Size concurrency using $W_{p95}$ via Little's Law; enable PagedAttention + prefix caching |
| **Big-Bang Launch Failure** | Outage or silent metric drop on day 1 | Skipping shadow/canary gating and rolling out directly to 100% traffic | Ship heuristic baseline first -> shadow mode -> 1%->10%->50%->100% canary with auto-rollback |

**What breaks first in practice:** Teams optimize model architecture weeks before validating feature parity and calibration. When a new model launches and fails an A/B test, 80% of the time the culprit is a missing online feature fallback (`NaN` -> `0` mismatch), uncalibrated scores after negative downsampling, or stale user state—not insufficient neural network depth.

---

## 6. Interview Angles

### [Easy] Why should you always build a non-ML heuristic baseline before training a deep model?
A simple rule or logistic baseline exercises the entire data, feature-logging, serving, and A/B evaluation pipeline end-to-end in days instead of months. It exposes schema mismatches, label leakage, and latency bottlenecks early while establishing an honest floor—if a 200M-parameter model only beats a 3-feature logistic regression by 0.2% offline, you immediately know the bottleneck is missing signal in the data, not model capacity.

**Cross-questions to expect:**
- *What should the baseline interface look like?* -> Keep the exact `predict(request) -> calibrated_score` contract so swapping the rule engine for GBT or a neural ranker requires zero upstream product changes.
- *When do you skip straight to a pretrained model?* -> Unstructured perception tasks (OCR, speech, open-domain text) where hand-crafted rules have near-zero recall; even then, deploy the simplest pretrained zero-shot baseline first.

**Trap:** Treating the baseline as throwaway code rather than production scaffolding. Your baseline's telemetry and fallback path stay in production permanently as the circuit-breaker when the ML tier times out.

### [Medium] How do you decide between batch precomputation, streaming, and real-time online serving?
Compare **catalog cardinality** against **feature freshness requirements**. If you can precompute scores for all `(user, item)` pairs within the staleness SLA (e.g., nightly churn scoring for 10M users), batch scoring gives deterministic `<5 ms` key-value lookups with zero GPU/compute pressure at request time. When context depends on the current query or last 60 seconds of clicks (search, ads, fraud), you need real-time RPC backed by a low-latency feature store (`<10 ms` Redis read) and streaming Flink aggregations.

**Cross-questions to expect:**
- *How do you combine batch and real-time when both matter?* -> Precompute slow-changing user/item embeddings offline every few hours, then score lightweight cross-features (current cart, 5-minute velocity, device) in real time.
- *What happens if the streaming pipeline lags by 30 minutes during a traffic spike?* -> Features fall back to cached batch priors or default sentinel values, and alerts fire on Flink watermark lag before stale velocity features silently under-score fraud.

**Trap:** Choosing real-time serving for a problem with static daily features, wasting 10x compute and adding tail-latency risk for zero freshness gain.

### [Hard] Your new ad-CTR model improved offline AUC by +0.015, yet live revenue per mille (RPM) dropped 4% in the A/B test. Diagnose why.
Two distinct mechanisms cause higher AUC with lower RPM:
1. **Calibration regression:** Auction ranking computes `eCPM = 1000 * pCTR * CPC`. If the new model ranks pairs slightly better (higher AUC) while systematically under-predicting probabilities (e.g., negative downsampling offset not corrected, or post-hoc isotonic calibrator stale), eCPM drops uniformly and the platform under-charges on second-price clicks.
2. **Allocation / objective mismatch:** Even with perfect calibration, better CTR prediction can shift impressions toward high-CTR, low-bid clickbait ads whose `pCTR * CPC` yields lower total marketplace revenue or triggers user fatigue.

**Cross-questions to expect:**
- *How do you separate miscalibration from allocation shift within an hour?* -> Plot a reliability diagram (predicted vs empirical CTR deciles) on the live A/B slices. Off-diagonal bias proves miscalibration; a clean diagonal points to bid/impression allocation shift.
- *How do you prevent this before launching an A/B test?* -> Gate offline promotion on both ranking (AUC / Normalized Entropy) AND Expected Calibration Error (ECE) across major traffic slices, plus simulate auction revenue on logged bids.

**Trap:** Blaming "A/B test variance" or retraining longer without checking calibration. Rank-preserving monotonic distortions leave AUC unchanged while destroying expected-value arithmetic.

---

## 7. Takeaways & Connections

- Drive every architectural choice from constraints (`latency`, `scale`, `error cost`, `label delay`), not from model complexity.
- Always pair **Little's Law** (`L = QPS_peak * W_p95`) with exact memory accounting (`2 * L * n_kv * d_head * b_kv * T` for LLM KV cache) before picking instance counts.
- Gate every production launch behind three monitoring layers (SRE, PSI/calibration, KPI) and a tested deterministic fallback.
- **Next in this module:** [ML Engineering & Production Patterns](02-ml-engineering-and-patterns.md) covers the concrete code patterns (`Feature Hashing`, `Feature Crosses`, `Two-Stage Funnel`, `Cascade`, `Rebalancing`, and `Feature Store`).
- **Case studies:** Apply this framework in [Ad CTR Prediction](cases/01-ad-ctr-prediction.md), [Fraud Detection](cases/05-fraud-detection.md), and [Search Ranking](cases/09-search-ranking.md).
- **Related foundations:** [Cost Optimization & FinOps](../10-systems-and-scale/03-cost-optimization-and-finops.md), [Calibration & Uncertainty](../04-evaluation/04-calibration-and-uncertainty.md), [A/B Testing & Experimentation](../04-evaluation/06-ab-testing-experimentation.md), [Production ML](../11-production-ml/README.md), and [AI System Design Framework & Math](../../ai-engineering/17-ai-system-design-cases/01-ai-system-design-framework-and-math.md).
