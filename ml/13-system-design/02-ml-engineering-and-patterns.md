---
module: "13 — ML System Design"
topic: "ML Engineering & Design Patterns"
subtopic: "Feature Representation, Supervision, Two-Stage Funnels, Cascades & Production Safeguards"
prerequisites: ["01-ml-system-design-framework.md"]
difficulty: "intermediate"
tags: ["design-patterns", "feature-engineering", "two-stage-retrieval", "cascade", "feature-store", "production-ml"]
status: "unread"
---
# ML Engineering & Production Design Patterns

```mermaid
flowchart LR
    Q["Incoming Request<br/>(10,000 QPS)"] --> FS["Feature Store<br/>(Online Redis + Transform)"]
    FS --> C1{"Stage 1: Fast Rules<br/>(0.2 ms)"}
    C1 -->|"80% Clear Pass/Block"| OUT["Deterministic / Logged Output"]
    C1 -->|"20% Ambiguous"| R1["Two-Tower ANN Retrieval<br/>(100M -> 500 in 8 ms)"]
    R1 --> C2{"Stage 2: GBT Ranker<br/>(2.5 ms)"}
    C2 -->|"15% High Confidence"| OUT
    C2 -->|"5% Borderline / Abstain"| C3["Stage 3: Deep Cross-Encoder<br/>(40 ms)"]
    C3 -->|"Confidence < Tau"| FB["Neutral / Human Queue<br/>or Heuristic Fallback"]
    C3 -->|"Confidence >= Tau"| OUT
```

## 1. The Problem & Intuition

In Kaggle competitions, a single monolithic model trains on a static CSV and wins by squeezing 0.002 AUC. In production ML, that same monolithic mindset breaks immediately. High-cardinality IDs (`user_id`, `merchant_id`, `url`) explode one-hot tables into gigabytes of brittle memory; an expensive deep encoder that takes 45 ms per call blows a 15 ms P99 budget if run on every request; and preprocessing code rewritten in a Java/Go inference microservice silently drifts from the Python notebook that trained the weights.

Production ML design patterns exist to resolve these recurring engineering bottlenecks **without reinventing ad-hoc glue for every product**. Instead of treating data representation, problem framing, multi-stage latency budgeting, and serving parity as isolated tricks, production systems compose a small set of proven patterns across three planes:

1. **Representation & Preprocessing Patterns** (`Feature Hashing`, `Embeddings`, `Feature Crosses`, `Transform`) keep vocabulary size bounded and guarantee offline/online parity.
2. **Supervision & Calibration Patterns** (`Reframing`, `Multi-Label`, `Rebalancing`, `Neutral Class`) align training losses with asymmetric business costs and noisy labels.
3. **Architecture & Reliability Patterns** (`Two-Stage Funnel`, `Cascade`, `Feature Store`, `Checkpoints`, `Continual Eval`, `Fallback`) hit strict latency/cost SLAs and survive partial infrastructure outages.

---

## 2. First-Principles Mechanics

### Representation & Feature Parity Patterns

| Pattern | Bottleneck Solved | Core Mechanism | Primary Tradeoff |
|---|---|---|---|
| **Feature Hashing** | Unbounded or shifting categorical vocabularies (e.g., 50M URLs) | Map string key `k` via deterministic hash $h(k) \bmod B$ into $B$ fixed buckets | Collisions merge unrelated keys; impossible to invert bucket IDs back to exact names |
| **Dense Embeddings** | Sparse 1-hot vectors cannot share statistical strength across similar IDs | Project high-cardinality IDs into $\mathbb{R}^d$ ($d \in [16, 256]$) learned jointly or via co-occurrence | Cold-start IDs map to random/zero rows unless backed by content side-features |
| **Feature Crosses** | Linear/shallow models miss non-additive interactions (`country x device`) | Materialize synthetic joint keys `(A, B)` fed into wide/hashed linear weights | Combinatorial explosion ($|A| \times |B|$); pair with hashing or Deep & Cross (DCN) |
| **Transform (Embedded Preprocessing)** | Training-serving skew between Pandas fit and online microservice | Bundle scalers, vocabularies, and imputers inside the serialized model graph/pipeline | Slightly tighter coupling between feature schema changes and model deployment |

### Problem Framing & Supervision Patterns

- **Reframing (Probability over Hard Threshold):** Instead of training a hard binary classifier tied to today's business cutoff, output a calibrated probability $p(y=1 \mid x)$ via log-loss (cross-entropy) and apply cost thresholds downstream. When fraud costs double during holiday sales, operations updates one threshold config without retraining the model.
- **Multi-Label Classification:** When tags are non-mutually exclusive (a support ticket can be both `billing` and `urgent`), never use `Softmax` + categorical cross-entropy (which forces probabilities to sum to 1). Use $K$ independent `Sigmoid` heads with binary cross-entropy summed across labels, evaluated by macro-F1 or Hamming loss.
- **Rebalancing & Negative Downsampling:** At 0.1% positive rate, training on every negative wastes 99% of compute. Downsample negatives by factor $w \in (0, 1]$ (keep fraction $w$ of negatives) or apply class weights, then **correct the predicted log-odds** at inference time so probabilities remain calibrated:
  $$\text{logit}(p_{\text{true}}) = \text{logit}(p_{\text{sampled}}) + \ln(w)$$
  For example, keeping 10% of negatives ($w = 0.1$) shifts log-odds by $\ln(0.1) \approx -2.3026$. Without this offset, every predicted probability is artificially inflated.
- **Neutral / Abstain Class:** When inter-annotator disagreement is high or model entropy exceeds a safety margin, forcing a binary positive/negative prediction causes silent policy errors. Add an explicit `abstain` band ($p \in [\tau_{\text{low}}, \tau_{\text{high}}]$) or third class that routes borderline cases to human review or a deterministic guardrail.

### Architecture, Serving & Continual Reliability Patterns

- **Two-Stage Funnel (Retrieval -> Ranking -> Re-ranking):** Scoring 100M catalog items with a cross-network is infeasible within 50 ms. Stage 1 (**Retrieval**) uses fast dual-encoder ANN (FAISS/HNSW) or inverted indexes to pull `~500–1,000` candidates in `<10 ms`; Stage 2 (**Ranking**) runs a rich GBT/deep cross-feature ranker over those candidates; Stage 3 (**Re-ranking**) applies listwise business rules, diversity (MMR), and policy filters.
- **Model Cascade (Early-Exit Tiering):** Run cheap filters first and escalate only uncertain inputs to expensive models. Unlike ensembles (which pay the sum of all models on every query), cascades cut average cost and latency by `5x–20x` while preserving tail accuracy.
- **Feature Store & Point-in-Time Joins:** Separate offline historical storage (Parquet/BigQuery/Snowflake) from online low-latency key-value serving (Redis/DynamoDB) behind one unified feature definition. Training datasets MUST join features using `as-of` timestamps (`event_ts <= prediction_ts`) to prevent future data leakage.
- **Checkpoints, Continual Eval & Deterministic Fallback:** Save incremental training checkpoints (for warm-starting high-velocity ads/fraud models every 15–60 min) alongside versioned `model + transform` artifacts; run continual evaluation on delayed labels and shadow canaries; and maintain a circuit-breaker fallback (cached popularity list or deterministic rule engine) whenever feature-store latency exceeds the SLA timeout.

---

## 3. Worked Numerical / Trace Example

### Part A: Cascade Latency & Compute Savings

Suppose a content-safety endpoint handles `10,000 QPS` with a 3-stage cascade:
- **Stage 1 (Regex + Blocklist Hash):** `0.2 ms` per request; resolves **80%** of traffic decisively.
- **Stage 2 (TF-IDF + Logistic/GBT Classifier):** `2.5 ms` per request; runs on the remaining **20%** (`2,000 QPS`), resolving **75%** of those (`15%` of total traffic).
- **Stage 3 (Transformer Cross-Encoder on GPU):** `40.0 ms` per request; runs only on the remaining **5%** (`500 QPS`).

Compare average latency and GPU QPS against running Stage 3 on all traffic:
- **Naive single-stage latency:** $40.0\text{ ms}$ average at `10,000 QPS` on GPU.
- **Cascade average latency:**
  $$L_{\text{avg}} = 0.2 + (0.20 \times 2.5) + (0.05 \times 40.0) = 0.2 + 0.5 + 2.0 = 2.7\text{ ms}$$
- **Speedup & GPU reduction:** Average latency drops from `40.0 ms` to `2.7 ms` (**14.8x faster**), and expensive GPU inference load drops from `10,000 QPS` to `500 QPS` (**20x GPU cost reduction**).

### Part B: Negative Downsampling Calibration Correction

Suppose true click-through rate is $p_{\text{true}} = 0.02$ (`1` click per `49` non-clicks). To speed up training, you keep all positives and **10% of negatives** ($w = 0.10$):
- In the downsampled dataset, expected clicks per `4.9` non-clicks is `1`:
  $$p_{\text{sampled}} = \frac{1}{1 + 4.9} = \frac{1}{5.9} \approx 0.1695$$
- Sampled log-odds:
  $$\text{logit}(0.1695) = \ln\left(\frac{0.1695}{1 - 0.1695}\right) = \ln\left(\frac{1}{4.9}\right) \approx -1.5892$$
- Apply the calibration offset $\ln(w) = \ln(0.10) \approx -2.3026$:
  $$\text{logit}(p_{\text{true}}) = -1.5892 + (-2.3026) = -3.8918 \implies \sigma(-3.8918) = \frac{1}{1 + e^{3.8918}} \approx 0.0200$$

Skipping that single `ln(w)` addition would overestimate click probability by **$8.5\times$** (`0.1695` vs `0.0200`) and blow up downstream ad-auction bids!

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from typing import Callable


def stable_feature_hash(feature_name: str, value: str, num_buckets: int) -> int:
    """Deterministic feature hashing safe across Python processes and restarts."""
    if num_buckets <= 0:
        raise ValueError("num_buckets must be positive.")
    raw = f"{feature_name}={value}".encode("utf-8")
    digest = hashlib.blake2b(raw, digest_size=8).digest()
    return int.from_bytes(digest, "little") % num_buckets


def feature_cross_bucket(name_a: str, val_a: str, name_b: str, val_b: str, num_buckets: int) -> int:
    """Hash a pairwise feature cross without storing an O(|A|*|B|) vocabulary."""
    return stable_feature_hash(f"{name_a}__x__{name_b}", f"{val_a}__x__{val_b}", num_buckets)


def recalibrate_downsampled_prob(p_sampled: float, neg_keep_rate: float) -> float:
    """Recover true calibrated probability after negative class downsampling."""
    eps = 1e-8
    p_clamped = min(max(p_sampled, eps), 1.0 - eps)
    logit_sampled = math.log(p_clamped / (1.0 - p_clamped))
    logit_true = logit_sampled + math.log(neg_keep_rate)
    return 1.0 / (1.0 + math.exp(-logit_true))


@dataclass
class CascadeDecision:
    decision: str  # "allow", "block", or "abstain_review"
    stage: str
    score: float


def run_cascade(
    text: str,
    fast_rule: Callable[[str], str | None],
    light_model: Callable[[str], float],
    heavy_model: Callable[[str], float],
    low_tau: float = 0.20,
    high_tau: float = 0.85,
) -> CascadeDecision:
    """Three-stage cascade with neutral abstention band and deterministic fallback."""
    rule_hit = fast_rule(text)
    if rule_hit is not None:
        return CascadeDecision(decision=rule_hit, stage="stage1_rule", score=1.0 if rule_hit == "block" else 0.0)

    p_light = light_model(text)
    if p_light <= low_tau:
        return CascadeDecision(decision="allow", stage="stage2_light", score=p_light)
    if p_light >= high_tau:
        return CascadeDecision(decision="block", stage="stage2_light", score=p_light)

    try:
        p_heavy = heavy_model(text)
    except TimeoutError:
        # Safe circuit-breaker fallback: route uncertain timed-out items to human review
        return CascadeDecision(decision="abstain_review", stage="fallback_timeout", score=p_light)

    if p_heavy >= 0.70:
        return CascadeDecision(decision="block", stage="stage3_heavy", score=p_heavy)
    if p_heavy <= 0.30:
        return CascadeDecision(decision="allow", stage="stage3_heavy", score=p_heavy)
    return CascadeDecision(decision="abstain_review", stage="stage3_neutral", score=p_heavy)


if __name__ == "__main__":
    p_true = recalibrate_downsampled_prob(p_sampled=1.0 / 5.9, neg_keep_rate=0.10)
    assert abs(p_true - 0.02) < 1e-4, p_true

    b1 = feature_cross_bucket("city", "BLR", "device", "android", 10_000)
    b2 = feature_cross_bucket("city", "BLR", "device", "android", 10_000)
    assert b1 == b2 and 0 <= b1 < 10_000

    res = run_cascade(
        "borderline promo link",
        fast_rule=lambda s: None,
        light_model=lambda s: 0.55,
        heavy_model=lambda s: 0.52,
    )
    assert res.decision == "abstain_review" and res.stage == "stage3_neutral"
    print(f"Recalibrated prob: {p_true:.4f} | Cross bucket: {b1} | Cascade: {res}")
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Python `hash()` Nondeterminism** | Online embeddings return garbage after pod restart | Built-in `hash()` is randomized per process via `PYTHONHASHSEED` | Always use deterministic hashes (`blake2b`, `xxhash`, `FarmHash`) |
| **Missing Downsampling Offset** | Predicted CTR/CVR is 5x–50x too high in production | Negatives were downsampled during training without adding $\ln(w)$ offset | Bake `log(w)` directly into final bias layer or calibration transform |
| **Cascade Error Compounding** | Stage 3 never catches false negatives dropped by Stage 1/2 | Early stage had overly aggressive exit threshold (`low_tau` too high) | Tune early-exit thresholds for **high recall** ($\ge 99\%$), never precision |
| **Feature-Store Latency Timeout** | P99 spikes or blank recommendations under Redis load | Synchronous feature fetch blocks indefinitely without circuit breaker | Enforce strict `<10 ms` client timeout -> serve default priors / popularity fallback |
| **Point-in-Time Leakage** | 0.98 offline AUC collapses to 0.62 in live shadow traffic | Offline training joined latest user aggregate instead of `as-of` timestamp | Compute training rows via temporal `ASOF JOIN` or replay online feature logs |

**What breaks first in practice:** People copy `hash(val) % B` from a Jupyter notebook into production—where every Kubernetes worker has a different `PYTHONHASHSEED`—or ship a two-stage cascade whose Stage 1 rule filter silently drops 15% of true positives before Stage 2 ever sees them. Always test **end-to-end deterministic hashing** and measure **cumulative funnel recall** across all stages, not each stage in isolation.

---

## 6. Interview Angles

### [Easy] Why use Feature Hashing instead of a fixed Vocabulary Dictionary for user/URL IDs?
A vocabulary dictionary grows linearly with unseen IDs, requires an explicit `<UNK>` bucket for every new entity arriving after training, and forces a synchronized vocabulary lookup table between offline Spark jobs and online microservices. Feature hashing maps arbitrary strings directly to `[0, B)` in $O(1)$ stateless memory with zero vocabulary state, automatically absorbing new entities while bounding memory to exactly $B$ rows.

**Cross-questions to expect:**
- *When do hash collisions hurt accuracy?* -> When a rare tail ID collides with a mega-popular head ID (`google.com`), the head gradient dominates the shared weight. Mitigate via **salted/double hashing** or assigning exact IDs to top-K head entities and hashing only the long tail.
- *Can you interpret feature importance on hashed buckets?* -> Only if you maintain a reverse-mapping sample from recent inference logs; hashing itself is one-way.

**Trap:** Using Python's built-in `hash()`, which changes its random seed every time a process restarts, silently scrambling embedding lookups between training and serving.

### [Medium] How does a Model Cascade differ from an Ensemble, and when do you pick each?
An **ensemble** (bagging, boosting, stacking) evaluates *all* constituent models on *every* input and combines their outputs to reduce variance or bias—maximizing accuracy at the cost of higher latency and compute. A **cascade** runs cheap models first and **exits early** on confident inputs, routing only ambiguous edge cases to heavy models—cutting average latency and GPU cost by `5x–20x` while maintaining near-heavy-model accuracy.

**Cross-questions to expect:**
- *What invariant must Stage 1 satisfy in a fraud or moderation cascade?* -> Near-zero false-negative rate on the "auto-allow" exit; an item exited early as safe is never inspected by Stage 2 or Stage 3.
- *Why can Stage 2's training distribution drift from Stage 1's?* -> Stage 2 only sees items that failed Stage 1's confidence gate. Train Stage 2 on **Stage-1-filtered traffic** (with periodic random pass-throughs) rather than raw uniform traffic.

**Trap:** Putting an uncalibrated heuristic at Stage 1 and assuming its threshold transfers cleanly when Stage 1 rules change.

### [Hard] You retrain a multi-stage ranking pipeline by embedding preprocessing inside a `Transform` artifact, yet online metrics still regress vs. shadow mode. Why?
Even when the model + transform artifact is identical, **data freshness and missingness semantics** differ between offline training tables and online serving. Offline Parquet joins may backfill late-arriving clicks (`t + 2 hours`) or treat missing Redis keys as `NULL` (dropped by Spark), whereas online serving sees stale Redis reads (`15 min` lag) or coerces timeouts to `0.0` (indistinguishable from a true zero count).

**Cross-questions to expect:**
- *How do you eliminate this residual skew?* -> Log the exact feature vector seen at serving time (feature logging) and train on logged serving features instead of recomputing them offline from raw event tables.
- *What is the downside of training solely on logged serving features?* -> Adding a *brand-new* feature requires waiting until enough production traffic logs accumulate (or carefully backfilling it with verified point-in-time parity).

**Trap:** Assuming `sklearn.Pipeline` / `Transform` alone prevents training-serving skew. Baking scalers into the artifact fixes *transformation* skew, not *feature-computation* or *point-in-time* skew.

---

## 7. Takeaways & Connections

- Prefer **stateless, bounded representations** (`blake2b` feature hashing, `Transform` pipelines, feature crosses) over brittle dictionaries and duplicated preprocessing code.
- Never alter class priors via negative downsampling without adding the exact **$\ln(w)$ log-odds offset** before downstream cost thresholding.
- Scale under strict SLAs by combining a **Two-Stage Funnel** (reduce $N$ items) with a **Model Cascade** (reduce compute per item), backed by a Feature Store and deterministic timeout fallback.
- **Previous in this module:** [ML System Design Framework & Capacity Math](01-ml-system-design-framework.md).
- **Production infrastructure deep-dives:** [Feature Store Architecture](../11-production-ml/06-feature-store-architecture.md), [Deployment Patterns](../11-production-ml/02-deployment-patterns.md), and [Model Compression & Distillation](../10-systems-and-scale/01-model-compression-and-distillation.md).
- **LLM & Agent patterns:** [RAG Architecture](../../ai-engineering/05-rag-systems/01-rag-architecture-and-when-to-use-it.md) and [Workflows vs. Agents](../../ai-engineering/07-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md).
