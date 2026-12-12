---
module: "13 — ML System Design"
topic: "End-to-End Recommendation System"
subtopic: "Two-Tower Log-Q Correction, IVF-PQ/HNSW, DCN-v2 + BPR, CUPED & Interleaving"
prerequisites: ["../01-ml-system-design-framework.md", "../02-ml-engineering-and-patterns.md"]
difficulty: "intermediate"
tags: ["system-design", "recsys", "two-tower", "dcn-v2", "ann", "cuped", "interleaving"]
status: "unread"
---
# End-to-End Recommendation System Design

```mermaid
flowchart LR
    REQ["User Request<br/>(100M Users, <100 ms P99, 1M QPS)"] --> RET["Stage 1: Two-Tower ANN<br/>(FAISS IVF-PQ / HNSW -> Top 500 in ~2 ms)"]
    FS["Feature Store<br/>(Redis <1 ms + As-Of Parquet)"] --> RANK["Stage 2: DCN-v2 Ranker<br/>(Cross + Deep -> Top 100 in ~30 ms)"]
    RET --> RANK
    RANK --> RERANK["Stage 3: Re-ranking<br/>(MMR Diversity · Freshness · 5% Explore)"]
    RERANK -->|"Logged Propensity + Events"| EXP["Experiment & Monitor Gate<br/>(SRM -> CUPED -> Interleaving)"]
    EXP -->|"Temporal Split + Log-Q"| RET
```

## 1. The Problem & Intuition

At `100M` users, `10M` items, and `1M` peak QPS under a `<100 ms` P99 SLA, you cannot evaluate a deep cross-feature network over every item (`10M` forward passes per request). Yet two-tower retrieval alone cannot model explicit `(user_category, item_brand)` feature interactions because user and item vectors only meet via a single dot product at the end.

Production recommendation systems resolve this tension with a **three-stage funnel** (`Two-Tower ANN Retrieval -> DCN-v2 Cross Ranking -> Listwise MMR Re-ranking`), backed by **point-in-time feature joins**, **popularity-corrected in-batch softmax**, and **high-sensitivity online experimentation** (`SRM checks`, `CUPED`, and `Team-Draft Interleaving`).

---

## 2. First-Principles Mechanics

### Stage 1: Two-Tower Retrieval & Popularity Bias Correction

Two-tower retrieval encodes normalized user vectors $\mathbf{u}$ and item vectors $\mathbf{v}$ independently so item embeddings can be pre-indexed in `FAISS` / `ScaNN`:

| Index Type | Memory (`10M x 256 x 4B`) | QPS | Recall@100 | When to Use |
|---|---|---|---|---|
| **Flat (Exact)** | `10 GB` | `~5K` | `100%` | Offline ground-truth benchmarking |
| **IVF-PQ** (`4096` cells, `M=64`) | `~500 MB` | `~50K` | `~95%` | Memory-constrained billion-scale clusters |
| **HNSW** | `~2 GB` | `~200K` | `~98%` | Ultra-low-latency high-recall serving |

When training with in-batch softmax ($\tau \in [0.05, 0.1]$), popular items appear disproportionately often as random in-batch negatives—penalizing genuinely popular items unless you apply the **log-Q sampling bias correction**:

$$\tilde{s}(u, i) = \frac{\langle \mathbf{u}, \mathbf{v}_i \rangle}{\tau} - \log p(i)$$

where $p(i)$ is item sampling probability in the stream.

### Stage 2 & 3: `DCN-v2` Ranking, `BPR`, and `MMR` Re-ranking

On the `~500` retrieved candidates, **Deep & Cross Network v2 (`DCN-v2`)** explicitly models bounded-degree polynomial feature interactions alongside a deep MLP:

$$\mathbf{x}_{l+1} = \mathbf{x}_0 \odot (W_l \mathbf{x}_l + \mathbf{b}_l) + \mathbf{x}_l$$

Train with **BCE** when calibrated probabilities are needed (`eCPM`, downstream conversion math) or **Bayesian Personalized Ranking (BPR)** ($\mathcal{L}_{\text{BPR}} = -\sum \ln\sigma(\hat{x}_{ui} - \hat{x}_{uj})$) when only implicit relative clicks vs. non-clicks exist. Stage 3 then applies **MMR** ($\lambda \cdot \text{score}(i) - (1-\lambda)\max_{j \in S}\text{sim}(i,j)$), freshness boosts (`<24h`), safety exclusions, and a `~5%` exploration slot.

### Experimentation Rigor (`MDE`, `CUPED`, `SRM`, `Interleaving`)

- **Check Sample Ratio Mismatch (SRM) first:** Run a $\chi^2$ test on arm counts (`p < 0.01` invalidates the experiment immediately due to broken assignment/logging).
- **CUPED Variance Reduction:** Subtract predictable pre-experiment variance using covariate $X$ (e.g., prior-week CTR):
  $$Y_{\text{cuped}} = Y - \theta (X - \bar{X}), \qquad \theta = \frac{\text{Cov}(Y, X)}{\text{Var}(X)}$$
  Typically cuts required sample size by `20%–40%`.
- **Team-Draft Interleaving:** Merge Ranker A and Ranker B alternating top picks into one list for the *same* user—eliminating between-user variance for `~10x` faster sensitivity during ranking iteration.

---

## 3. Worked Numerical / Trace Example

### Part A: Experiment Sample Size (`MDE`) + `CUPED` Reduction

Suppose baseline `CTR = 2.0%` ($p = 0.02$, variance $\sigma^2 \approx p(1-p) = 0.0196$), and we want `80%` power ($z_\beta = 0.84$) at $\alpha = 0.05$ ($z_{\alpha/2} = 1.96$) to detect a `+0.10 pp` lift ($\delta = 0.001$):
1. **Standard A/B Sample Size per Arm:**
   $$n = \frac{(1.96 + 0.84)^2 \cdot 2 \cdot 0.0196}{(0.001)^2} = \frac{7.84 \times 0.0392}{10^{-6}} = \mathbf{307{,}328\text{ users per arm}}$$
2. **With `CUPED` (`30%` variance reduction, $\rho^2 \approx 0.30$):**
   $$n_{\text{cuped}} = n \cdot (1 - 0.30) = 307{,}328 \times 0.70 \approx \mathbf{215{,}130\text{ users per arm}}$$
   Saving `~184K` total users per test!

### Part B: Two-Tower In-Batch `log p(i)` Correction

Suppose item $i_{\text{head}}$ appears in `1%` of batches ($p = 0.01 \implies \log p = -4.605$) while rare item $i_{\text{tail}}$ appears in `0.01%` ($p = 0.0001 \implies \log p = -9.210$). If raw scaled cosine score is `8.0` for both, corrected training logits become:
- $\tilde{s}_{\text{head}} = 8.0 - (-4.605) = 12.605$
- $\tilde{s}_{\text{tail}} = 8.0 - (-9.210) = 17.210$
Subtracting $\log p(i)$ shifts the training logit upward more for rarely sampled items, neutralizing the `100x` extra gradient penalties that head items receive as accidental in-batch negatives.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math


def two_tower_logit_with_logq(cosine_sim: float, item_sample_prob: float, tau: float = 0.07) -> float:
    """In-batch softmax logit corrected for item sampling frequency p(i)."""
    if tau <= 0 or not (0.0 < item_sample_prob <= 1.0):
        raise ValueError("tau must be > 0 and item_sample_prob in (0, 1].")
    return (cosine_sim / tau) - math.log(item_sample_prob)


def ab_sample_size_per_arm(p: float, mde: float, z_alpha: float = 1.96, z_beta: float = 0.84) -> int:
    """Two-proportion sample size per arm for absolute MDE."""
    var = p * (1.0 - p)
    return math.ceil(((z_alpha + z_beta) ** 2 * 2.0 * var) / (mde ** 2))


def cuped_adjusted(y: list[float], x_pre: list[float]) -> list[float]:
    """Apply CUPED variance reduction using pre-experiment covariate X."""
    n = len(y)
    if n < 2 or n != len(x_pre):
        raise ValueError("y and x_pre must share equal length >= 2.")
    mean_y = sum(y) / n
    mean_x = sum(x_pre) / n
    cov = sum((yi - mean_y) * (xi - mean_x) for yi, xi in zip(y, x_pre))
    var_x = sum((xi - mean_x) ** 2 for xi in x_pre)
    theta = cov / var_x if var_x > 0 else 0.0
    return [yi - theta * (xi - mean_x) for yi, xi in zip(y, x_pre)]


def srm_chi2_stat(observed_a: int, observed_b: int, expected_ratio_a: float = 0.5) -> float:
    """1-df Pearson chi-square statistic for Sample Ratio Mismatch (>6.63 => p < 0.01)."""
    total = observed_a + observed_b
    exp_a = total * expected_ratio_a
    exp_b = total * (1.0 - expected_ratio_a)
    return ((observed_a - exp_a) ** 2) / exp_a + ((observed_b - exp_b) ** 2) / exp_b


if __name__ == "__main__":
    n_req = ab_sample_size_per_arm(p=0.02, mde=0.001)
    assert 300_000 <= n_req <= 315_000, n_req

    chi2 = srm_chi2_stat(48_000, 52_000)
    assert chi2 > 6.63, chi2  # confirms severe SRM (p < 0.01)

    y_adj = cuped_adjusted([1.0, 2.0, 3.0, 4.0], [1.1, 1.9, 3.1, 3.9])
    assert abs(sum(y_adj) / len(y_adj) - 2.5) < 1e-9  # CUPED preserves exact mean
    print(f"MDE n/arm: {n_req:,} | SRM chi2: {chi2:.1f} | Log-Q head: {two_tower_logit_with_logq(0.56, 0.01):.2f}")
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Stale Precomputed Item Embeddings** | Flash-sale / out-of-stock items still retrieved in top 500 | Fast-moving price/inventory features baked into offline item tower | Keep volatile features out of item tower; evaluate them at Stage 2 (`DCN-v2`) |
| **Over-Aggressive `log p(i)` Debiasing** | Mediocre tail spam outranks genuinely great popular items | Uncapped frequency correction penalizes true quality correlation | Tune $\alpha \in [0.5, 1.0]$ exponent on $\log p(i)$ + Stage 2 quality gate |
| **Point-in-Time Feature Leakage** | Offline Recall@100 `92%`, online engagement flat/negative | Spark training joined current `user_30d_clicks` instead of `feature_ts <= event_ts` | Strict `ASOF` temporal joins or replay logged serving feature vectors |
| **Broken Assignment / SRM** | `+4%` CTR lift vanishes after bugfix | Unchecked `48/52` traffic split from bot filter or caching bias | Gate every dashboard on `SRM chi2 < 6.63` (`p > 0.01`) first |
| **Empty Cold-Start Tail** | `90%` of `10M` items have `<10` interactions and never surface | Pure collaborative embeddings without content initialization | Content-based item tower + quality-gated `5%` explore slot |

**What breaks first in practice:** **ANN index rebuild failures and evaluation denominator shifts**, not `DCN-v2` hyperparameters. When overnight recall drops from `82%` to `74%`, verify index freshness, pipeline `PSI`, and whether the offline evaluation candidate pool changed before touching model weights.

---

## 6. Interview Angles

### [Easy] Why use a Two-Tower architecture for retrieval and a single joint model (`DCN-v2`) for ranking?
Two-tower decouples user and item computation so item embeddings are pre-indexed in `FAISS`/`HNSW` for $O(1)$ ANN lookup across `10M` items in `~2 ms`. The price of decoupling is zero explicit cross-features (`user_category x item_brand`) inside the towers—so `DCN-v2` runs over the `~500` retrieved candidates where full joint feature crossing is affordable within `~30 ms`.

**Cross-questions to expect:**
- *Should retrieval and ranking share the same embedding table?* -> Usually no: retrieval optimizes **recall** over `10M` candidates (`in-batch softmax`), while ranking optimizes **calibrated precision** over top `500` (`BCE` / `BPR`).

**Trap:** Describing the two towers as independent—they are tightly coupled through shared temperature and negative sampling inside the same vector space.

### [Medium] Retrieval recall@100 dropped from 82% to 74% overnight. How do you debug it?
Check operations before weights: (1) **ANN index freshness** (did nightly `IVF-PQ`/`HNSW` rebuild or shadow swap fail?); (2) **Feature store drift (`PSI`)** on user-tower inputs; (3) **Evaluation ground-truth pipeline** (did a labeling filter or candidate-pool denominator change?); and (4) **Online vs. offline divergence**—if online engagement is flat while offline recall dropped, the "missed" items were likely redundant duplicates. See [Production Diagnosis Playbook](../../11-production-ml/09-production-diagnosis-playbook.md).

**Cross-questions to expect:**
- *Why use Team-Draft Interleaving alongside A/B tests?* -> Interleaving shows both rankers' picks to the same user, cancelling between-user variance for `~10x` faster sensitivity on small ranking deltas.

**Trap:** Jumping straight to retraining when no model deploy happened overnight.

### [Hard] 90% of your 10M items have fewer than 10 interactions. How do you serve the long tail without degrading user trust?
Use a four-part stack: (1) **content-driven item tower** (`title`, `image`, `category` embeddings) so zero-interaction items map cleanly into vector space immediately; (2) **moderated `log p(i)` frequency correction** in-batch so head items don't crush tail gradients; (3) a **quality-gated `5%` exploration slot** (filtering out low-quality/spam items before granting impressions); and (4) **Stage 2 ranker refinement** once `>=20` behavioral signals accumulate.

**Cross-questions to expect:**
- *What goes wrong with a blind exposure floor for tail items?* -> An un-gated floor cannot distinguish `"unseen gem"` from `"seen and rightly ignored"`, wasting user attention on poor items.

**Trap:** Claiming content embeddings alone solve tail ranking—content captures what an item *is*, not whether users *enjoy* it.

---

## 7. Takeaways & Connections

- Scale recommendations across millions of items via **Two-Tower (`log p(i)` + `HNSW`/`IVF-PQ`) -> `DCN-v2` -> `MMR`**, anchored by strict `feature_ts <= event_ts` point-in-time joins.
- Never read an online experiment before clearing **SRM (`p > 0.01`)**, accelerating iteration via **CUPED** and **Team-Draft Interleaving**.
- **Previous case:** [Personalization System](10-personalization.md) | **Next case:** [Video Recommendation](12-video-recommendation.md).
- **Related foundations:** [Production Diagnosis Playbook](../../11-production-ml/09-production-diagnosis-playbook.md), [A/B Testing & Experimentation](../../04-evaluation/06-ab-testing-experimentation.md), and [Interview Prep](../../15-interview-prep/README.md).
