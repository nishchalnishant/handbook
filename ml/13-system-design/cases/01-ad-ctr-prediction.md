---
module: "13 — ML System Design"
topic: "Ad CTR Prediction"
subtopic: "Two-Tower Retrieval, DLRM/DCNv2 Ranking, Calibration & GSP Auction Math"
prerequisites: ["../01-ml-system-design-framework.md", "../02-ml-engineering-and-patterns.md"]
difficulty: "hard"
tags: ["system-design", "ad-ctr", "calibration", "dlrm", "auction", "distributed-training"]
status: "unread"
---
# Ad Click-Through Rate (CTR) Prediction System Design

```mermaid
flowchart LR
    REQ["Ad Request<br/>(10M+ QPS)"] --> RET["Two-Tower Retrieval<br/>(ANN FAISS / ScaNN)<br/>1B -> 1,000 Ads (<5 ms)"]
    FS["Feature Store<br/>(Redis User + Ad Cache)"] --> RANK["DLRM / DCNv2 Scorer<br/>Batch 1,000 Ads (<8 ms)"]
    RET --> RANK
    RANK -->|"Calibrated pCTR"| AUC["GSP Auction Engine<br/>eCPM = 1000 * pCTR * CPC * Q"]
    AUC --> LOG["Impression & Click Log<br/>(Kafka -> Flink As-Of Join)"]
    LOG --> TRAIN["Continuous Training<br/>(15-60 min Checkpoints)<br/>DDP Dense + Sharded Embeddings"]
    TRAIN -->|"Calibrator + Weights"| RANK
```

## 1. The Problem & Intuition

An ad CTR system predicts the probability $p(\text{click} \mid \text{user}, \text{ad}, \text{context})$ at `10M+` impressions per second under a `<10 ms` scoring budget. Unlike organic feed ranking—where only the **relative order** of items matters—the ad auction feeds $\hat{p}_{\text{CTR}}$ directly into dollar pricing:

$$\text{eCPM} = 1000 \times \text{CPC}_{\text{bid}} \times \hat{p}_{\text{CTR}} \times \text{quality\_score}$$

That single equation changes the entire engineering priority. A ranking model that improves AUC by `+0.005` while systematically overpredicting `pCTR` by `2x` forces advertisers to overpay, drains campaign budgets prematurely, and collapses marketplace efficiency. In ads, **calibration (`ECE < 0.002`) and normalized log loss are co-equal with AUC**, and scoring `1B` ads requires splitting the pipeline into a sub-5 ms **Two-Tower retrieval tier** and a sub-8 ms **joint cross-feature ranker**.

### Clarifying Scope & Metric Alignment

| Layer | Metric | Formula / Target | Owner |
|---|---|---|---|
| **Business** | Revenue per mille (RPM) | `Total Revenue / (Impressions / 1000)` | Ads Org / Finance |
| **Auction** | Effective CPM (`eCPM`) | `1000 * CPC_bid * pCTR * quality` | Auction Team |
| **ML Loss** | Binary Cross-Entropy (Log Loss) | $-\frac{1}{N}\sum [y\log\hat{p} + (1-y)\log(1-\hat{p})]$ (`0.001` gain is ship-worthy) | Modeling |
| **ML Ranking** | AUC-ROC / Normalized Entropy | Pairwise separation normalized by background CTR entropy | Modeling |
| **ML Calibration** | Expected Calibration Error (ECE) | Weighted $|\mathbb{E}[\hat{p}] - \mathbb{E}[y]|$ (`< 0.002` target) | Auction + Modeling |

---

## 2. First-Principles Mechanics

### Scale Constraints & Sharded Embedding Tables

At Meta/Google scale (`~3B` user IDs, `~500M` active ads, `100B+` daily events), sparse ID vocabularies exceed single-GPU HBM:
- A table of `3B` users $\times$ `16` dims $\times$ `4 B` (FP32) consumes `192 GB`. Across `26` DLRM sparse fields (`10M` avg IDs $\times$ `64` dims $\times$ `4 B`), embedding tables require `66 GB+` before optimizer states.
- **Hybrid Parallelism (DLRM):** Shard sparse embedding tables across hosts/GPUs (**model parallelism** with `all-to-all` lookup exchange and `sparse=True` gradient updates), while replicating dense MLPs via **data parallelism** (`PyTorch DDP` ring `all-reduce`).
- **Cross-Feature Hashing:** Trillions of `(user_id, ad_id)` or `(user_category, ad_category)` interactions cannot live in a vocabulary map; project pairs with deterministic hashing (`MurmurHash3` / `blake2b` mod $2^{26}$, giving `~0.015%` collision rate at `10M` pairs).

### Model Evolution: From FTRL to DLRM & DCN v2

| Era / Model | Interaction Mechanism | Strengths | Limitation |
|---|---|---|---|
| **FTRL-Proximal Logistic Regression** | Manual crosses + L1/L2 online updates | `100K` ex/s per worker; true L1 sparsity | No automatic higher-order interactions |
| **GBDT + LR (Facebook 2014)** | Trees partition dense features; leaf indices feed LR | Automatic non-linear splits | Cannot ingest `10^9` sparse IDs directly |
| **Wide & Deep / DeepFM** | Linear/FM pairwise dot products + MLP | Jointly memorizes frequent pairs & generalizes | FM is capped at 2nd-order interactions |
| **DCN v2 (Google 2021)** | Explicit polynomial cross layers $x_{l+1} = x_0 \odot (W_l x_l + b_l) + x_l$ | Bounded-degree explicit crosses + deep MLP | Higher per-candidate FLOPs than two-tower |
| **DLRM (Meta 2019)** | Bottom MLP for dense + all-pairwise dot products across sparse embeddings | Separates sparse lookups from dense compute cleanly | Requires all-to-all collective during distributed training |

### Negative Sampling & Calibration Layers

Raw ad impressions are `~98%–99%` non-clicks. Training on every negative wastes `99%` of GPU hours, so pipelines keep all positives and sample negatives at rate $w \in (0, 1]$ (e.g., `w = 0.01` for `1%`). That shifts the learned posterior $\hat{p}_{\text{sampled}}$ upward; inference **must** invert the prior shift via log-odds correction:

$$\hat{p}_{\text{true}} = \frac{\hat{p}_{\text{sampled}}}{\hat{p}_{\text{sampled}} + \frac{1 - \hat{p}_{\text{sampled}}}{w}} \iff \text{logit}(\hat{p}_{\text{true}}) = \text{logit}(\hat{p}_{\text{sampled}}) + \ln(w)$$

Even with proper log loss, early stopping, regularization, and continuous fine-tuning cause residual drift. Production stacks apply post-hoc **Platt scaling**, **Temperature scaling** ($\sigma(\text{logit}(p)/T)$), or **Isotonic regression** (when `>100K` holdout calibration examples exist) per vertical/placement slice.

### GSP Auction, Position Bias & Counterfactual Evaluation

In a **Generalized Second-Price (GSP)** CPC auction, candidates are ranked by `eCPM`, and the winner pays the minimum CPC required to beat the runner-up's `eCPM`:

$$\text{CPC}_{\text{paid}} = \frac{\text{eCPM}_{\text{second}}}{1000 \times \hat{p}_{\text{CTR, winner}} \times \text{quality}_{\text{winner}}} + 0.01\text{ USD}$$

Notice the `/ 1000` divisor: `eCPM` is revenue per **1,000** impressions, whereas `CPC` is price per **1** click.

Because users examine position 1 far more often than position 5 (`P(click) = P(examine k) * P(click | examined)`), training on raw clicks creates a self-reinforcing **Matthew effect**. Mitigate with:
1. **Position-as-feature** during training (with dropout/monotonic constraints), clamped to `position=1` at inference.
2. **Inverse Propensity Scoring (IPS):** Reweight training examples by $1 / P(\text{examine } k)$ estimated via small randomized swap experiments, and evaluate candidate policies offline via IPS or Doubly Robust estimators.

---

## 3. Worked Numerical / Trace Example

### Part A: GSP Auction Unit Conversion (`eCPM` <-> `CPC`)

Suppose three advertisers bid on a single impression (`quality_score = 1.0` for all three):
- **Advertiser A:** `CPC_bid = USD 5.00`, `pCTR = 0.02` -> `eCPM = 1000 * 0.02 * 5.00 = USD 100.00`
- **Advertiser B:** `CPC_bid = USD 8.00`, `pCTR = 0.01` -> `eCPM = 1000 * 0.01 * 8.00 = USD 80.00`
- **Advertiser C:** `CPC_bid = USD 3.00`, `pCTR = 0.04` -> `eCPM = 1000 * 0.04 * 3.00 = USD 120.00` (**WINS**)

What does Advertiser C pay if their ad is clicked?
$$\text{CPC}_{\text{paid}} = \frac{\text{eCPM}_{\text{second}}}{1000 \times \text{pCTR}_C} = \frac{100.00}{1000 \times 0.04} = \frac{100.00}{40.0} = \text{USD } 2.50\text{ per click}$$
(Plus the `USD 0.01` minimum increment = `USD 2.51`, strictly below C's `USD 3.00` bid.)

Now observe what happens if a calibration bug overpredicts Advertiser A's `pCTR` at `0.024` instead of `0.020` (`CPC_bid = USD 5.00`):
- Inflated `eCPM_A = 1000 * 0.024 * 5.00 = USD 120.00` -> ties/beats C unfairly and charges A `USD 3.00+` per click even though A's true expected click value only justified `USD 100.00` eCPM.
- Note on **CPM bids:** If an advertiser bids `USD 10.00 CPM` (already per 1,000 impressions), `eCPM = 10.00 * quality_score`—you do **not** multiply a CPM bid by `pCTR` (multiplying `10 * 0.02` yields `USD 0.20`, a `50x` unit bug!).

### Part B: Negative Sampling Offset at `1%` Keep Rate

True CTR is `p_true = 0.01` (`1` click per `99` non-clicks). With negative sampling $w = 0.01$ (`1%` kept), the training set has `1` click per `0.99` non-clicks:
- Model predicts $\hat{p}_{\text{sampled}} = \frac{1}{1 + 0.99} \approx 0.5025$.
- Applying calibration correction:
  $$\hat{p}_{\text{true}} = \frac{0.5025}{0.5025 + (1 - 0.5025) / 0.01} = \frac{0.5025}{0.5025 + 49.75} = \frac{0.5025}{50.2525} \approx 0.0100$$

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
from dataclasses import dataclass


def correct_downsampled_pctr(p_sampled: float, neg_sampling_rate: float) -> float:
    """Invert negative-downsampling prior shift to recover calibrated pCTR."""
    if not (0.0 < neg_sampling_rate <= 1.0):
        raise ValueError("neg_sampling_rate must be in (0, 1].")
    p = min(max(p_sampled, 1e-9), 1.0 - 1e-9)
    return p / (p + (1.0 - p) / neg_sampling_rate)


def compute_ecpm(cpc_bid_usd: float, pctr: float, quality_score: float = 1.0) -> float:
    """Convert CPC bid and calibrated pCTR into eCPM (USD per 1,000 impressions)."""
    return 1000.0 * cpc_bid_usd * pctr * quality_score


@dataclass(frozen=True)
class AdBid:
    advertiser: str
    cpc_bid_usd: float
    pctr: float
    quality_score: float = 1.0

    @property
    def ecpm(self) -> float:
        return compute_ecpm(self.cpc_bid_usd, self.pctr, self.quality_score)


def run_gsp_auction(candidates: list[AdBid], min_increment_usd: float = 0.01) -> tuple[AdBid, float]:
    """Rank candidates by eCPM and price winner via generalized second-price rule."""
    if len(candidates) < 2:
        raise ValueError("Need at least 2 candidates for a second-price auction.")
    ranked = sorted(candidates, key=lambda b: b.ecpm, reverse=True)
    winner, runner_up = ranked[0], ranked[1]
    clearing_cpc = runner_up.ecpm / (1000.0 * winner.pctr * winner.quality_score)
    paid_cpc = min(winner.cpc_bid_usd, clearing_cpc + min_increment_usd)
    return winner, paid_cpc


def expected_calibration_error(y_true: list[int], y_prob: list[float], n_bins: int = 10) -> float:
    """Compute weighted Expected Calibration Error (ECE) across probability bins."""
    n = len(y_true)
    if n == 0 or n != len(y_prob):
        raise ValueError("y_true and y_prob must be non-empty and equal length.")
    ece = 0.0
    for b in range(n_bins):
        lo, hi = b / n_bins, (b + 1) / n_bins
        idx = [i for i, p in enumerate(y_prob) if (lo <= p < hi) or (b == n_bins - 1 and p == 1.0)]
        if not idx:
            continue
        emp_ctr = sum(y_true[i] for i in idx) / len(idx)
        pred_ctr = sum(y_prob[i] for i in idx) / len(idx)
        ece += (len(idx) / n) * abs(emp_ctr - pred_ctr)
    return ece


if __name__ == "__main__":
    p_cal = correct_downsampled_pctr(0.5025, neg_sampling_rate=0.01)
    assert abs(p_cal - 0.01) < 1e-4, p_cal

    bids = [
        AdBid("A", cpc_bid_usd=5.0, pctr=0.02),
        AdBid("B", cpc_bid_usd=8.0, pctr=0.01),
        AdBid("C", cpc_bid_usd=3.0, pctr=0.04),
    ]
    winner, paid = run_gsp_auction(bids, min_increment_usd=0.0)
    assert winner.advertiser == "C" and abs(paid - 2.50) < 1e-6, (winner, paid)
    ece = expected_calibration_error([0, 1, 0, 0], [0.02, 0.90, 0.05, 0.03], n_bins=5)
    print(f"Calibrated pCTR: {p_cal:.4f} | Winner: {winner.advertiser} pays USD {paid:.2f}/click | ECE: {ece:.4f}")
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Missing Downsampling Calibration** | Advertisers overcharged; budgets burn in minutes | Trained at `1%` negative sampling without applying $\ln(w)$ offset | Embed exact log-odds shift in serving wrapper + gate on `ECE < 0.002` |
| **Delayed Conversion Bias (CVR)** | New campaigns look dead for first 3–7 days | Recent clicks lack matured conversions and get labeled as negatives | Chapelle delayed-feedback weighting or short-window proxy + matured calibrator |
| **A/B Test Budget Interference (SUTVA)** | Treatment CTR `+0.5%`, control `-0.3%`, net lift overestimated | Shared advertiser budgets: treatment steals auctions from control | Run geo-split, advertiser-split, or budget-isolated shadow experiments |
| **Matthew Effect / Cold Start Starvation** | Legacy ads lock top slots; new creatives get 0 impressions | Greedy exploitation on point-estimate `pCTR` with zero exploration | Allocate `1%–2%` exploration budget via Thompson sampling / UCB + content priors |
| **Holiday / Event Shift & Click Fraud** | Black Friday CTR jumps `3x–5x`; invalid bot clicks spike | Stale 30-day window underpredicts; bot farms poison click labels | Shorten/reweight recent window (7d), monitor PSI, filter invalid clicks pre-label |

**What breaks first in practice:** Not neural architecture—it is **stale continuous checkpoints or broken feature stores** during high-volume traffic events. If Flink feature joins lag by 30 minutes or a new ad ID hits a default zero embedding without a category prior, `eCPM` drops abruptly and advertisers stop winning auctions immediately.

---

## 6. Interview Angles

### [Easy] Why is log loss a better primary training objective than AUC for ad CTR models?
AUC measures pairwise rank order and is invariant to any monotonic transformation of the scores, whereas the GSP auction consumes the **calibrated probability** directly (`eCPM = 1000 * CPC * pCTR`). Binary cross-entropy (log loss) is a strictly proper scoring rule minimized uniquely by the true conditional probability $P(y=1 \mid x)$, optimizing discrimination and calibration simultaneously.

**Cross-questions to expect:**
- *If log loss is strictly proper, why still add Platt scaling or isotonic regression?* -> Properness holds at the unconstrained optimum; finite capacity, regularization, early stopping, and continuous streaming drift create residual bias that a lightweight post-hoc calibrator repairs on fresh holdout data.

**Trap:** Claiming "AUC isn't differentiable" as the whole reason. Differentiable pairwise surrogates exist; the decisive issue is that a rank cannot price an auction.

### [Medium] How do you design embedding tables when user IDs don't fit on a single GPU?
Follow Meta's **DLRM hybrid parallelism**: shard huge sparse embedding tables across hosts/GPUs (**model parallelism**) and fetch lookups via `all-to-all` collectives with `sparse=True` gradient updates, while replicating dense MLPs via standard **PyTorch DDP** (`all-reduce`). Shrink table footprints by capping tail dimensions (`8–32`), dropping rare IDs below a frequency floor, and hashing long-tail cross features (`2^26` buckets).

**Cross-questions to expect:**
- *Why do asynchronous parameter servers still work for sparse embeddings when DDP dominates dense models?* -> Each mini-batch touches a tiny fraction of embedding rows, so `all-reduce` over billions of zero gradients wastes bandwidth; sparse staleness on rare IDs is benign.

**Trap:** Answering "just use standard DDP or tensor parallelism." Splitting sparse (model-parallel) vs. dense (data-parallel) is the architectural core.

### [Medium] How do you correct for position bias and evaluate a new policy offline?
Users click position 1 far more often than position 5 regardless of ad quality (`P(click) = P(examine k) * P(click | examined)`). Correct during training via **Inverse Propensity Scoring (IPS)** weighted by $1 / P(\text{examine } k)$ (measured from small randomized swap slices) or position-as-feature clamped to `position=1` at inference. Evaluate offline on logged policy propensities using clipped IPS or Doubly Robust estimators, always on a **strict temporal split** (never random split).

**Cross-questions to expect:**
- *Why does IPS alone struggle offline?* -> Rare actions yield huge propensity ratios and high variance; clipping weights or adding a direct-method baseline (Doubly Robust) stabilizes the estimate.

**Trap:** Claiming a temporal split removes all bias. It removes *future leakage*, not *logged-policy selection bias*.

### [Hard] You ship a new CTR model with +0.002 offline AUC, yet live RPM drops 3%. How do you diagnose it in under an hour?
First verify whether advertiser-side changes (budget exhaustion, bid reductions) coincided with the deploy. If the drop isolates to the treatment arm, check two hypotheses via live **reliability diagrams** on both arms: (1) **calibration regression** (e.g., stale negative-sampling offset or un-retrained calibrator pulled `pCTR` down uniformly, slashing auction clearing prices); or (2) **auction allocation shift** (better ranking shifted impressions to high-pCTR, low-CPC ads whose product `pCTR * CPC` yields lower total `eCPM`).

**Cross-questions to expect:**
- *How do you handle `100B` daily training examples without blowing up cluster cost?* -> Don't train on all `100B`: sample negatives at `1%–10%`, run single-pass continuous streaming checkpoints every `15–60` minutes rather than multi-epoch full batch retraining, and recalibrate outputs.

**Trap:** Rolling back without adding `ECE < 0.002` and auction-revenue replay as blocking pre-launch gates.

---

## 7. Takeaways & Connections

- Ad CTR systems optimize **calibrated probability**, not just rank order, because `eCPM = 1000 * CPC * pCTR * quality` turns probabilities directly into dollars.
- Always pair negative downsampling (`w`) with exact log-odds recalibration ($\ln w$), strict temporal splits, and position-bias IPS weighting.
- **Next case study:** [Customer LTV Prediction](02-customer-ltv-prediction.md) (value-based bidding and right-censoring).
- **Adjacent cases & foundations:** [Real-Time Bidding](04-real-time-bidding.md), [ML System Design Framework](../01-ml-system-design-framework.md), [Calibration & Uncertainty](../../04-evaluation/04-calibration-and-uncertainty.md), and [Distributed Training & Reliability](../../10-systems-and-scale/04-distributed-training-and-reliability.md).
