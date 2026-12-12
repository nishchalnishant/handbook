---
module: "13 — ML System Design"
topic: "News Feed Ranking"
subtopic: "Social+ANN Retrieval, Multi-Task Heavy Ranker, Constrained Wellbeing & Ego-Cluster A/B"
prerequisites: ["../01-ml-system-design-framework.md", "../02-ml-engineering-and-patterns.md"]
difficulty: "hard"
tags: ["system-design", "news-feed", "multi-task", "multi-objective", "mmr", "feedback-loops"]
status: "unread"
---
# News Feed Ranking System Design

```mermaid
flowchart LR
    OPEN["App Open<br/>(10M Peak QPS, <200 ms SLA)"] --> RET["Parallel Retrieval<br/>(TAO Social Graph + ANN + Ads)<br/>500M -> 5,000 Posts (<10 ms)"]
    RET --> L1["Stage 2: Lightweight Ranker<br/>(Sparse LR: 5,000 -> 500 in <5 ms)"]
    L1 --> L2["Stage 3: Multi-Task Heavy Ranker<br/>(Shared Bottom + Action Heads <50 ms)"]
    L2 --> POL["Stage 4: Policy & Diversity<br/>(Wellbeing Floor + MMR + Creator Caps)"]
    POL --> FEED["Feed Assembly<br/>(Friends + Creators + Ads -> Top 50)"]
    FEED -->|"Impressions & Regret Signals"| FB["Kafka -> IPS Debiased Log<br/>& 1% Long-Horizon Holdout"]
    FB --> L2
```

## 1. The Problem & Intuition

A social news feed ranks `500M+` daily posts across `2B+` DAU at `10M` peak QPS inside a **`<200 ms` end-to-end SLA**. Pull-based feeds build rankings fresh on app open (push fan-out chokes on `50M`-follower celebrities), funneling `~5,000` retrieved posts down to `50` displayed items.

The central challenge is **not** maximizing clicks or likes. Every single-metric objective is trivially gamed: optimizing likes rewards low-effort memes; optimizing time-spent rewards passive scroll-traps; optimizing comments rewards outrage and polarization. Meta's 2018 Meaningful Social Interactions (MSI) pivot showed that pure engagement optimization hurts self-reported user wellbeing—forcing feeds to solve **constrained multi-objective ranking** across positive interactions, negative regret signals (`hide`, `unfollow`, `report`), creator ecosystem fairness, and long-horizon retention.

---

## 2. First-Principles Mechanics

### Four-Stage Feed Funnel (`<200 ms` Budget)

| Stage | Volume | Latency | Architecture & Purpose |
|---|---|---|---|
| **1. Parallel Retrieval** | `500M -> 5,000` | `<10 ms` | Cached social graph (`TAO`/Redis active friends) + Two-Tower `HNSW` ANN (suggested posts) + inline ad candidates; `>=95%` oracle recall |
| **2. Lightweight Ranker** | `5,000 -> 500` | `<5 ms` | Sparse Logistic Regression / shallow MLP on `~15` fast features (`log1p(age_hours)`, creator affinity, media type) |
| **3. Heavy Multi-Task Ranker** | `500 -> 150` | `<50 ms` | Batched GPU shared-bottom MLP + attention over user history predicting `P(like)`, `P(comment)`, `P(share)`, `E[dwell]`, `P(hide)`, `P(unfollow)` |
| **4. Policy, Wellbeing & Diversity** | `150 -> 50` | `<10 ms` | **Constrained wellbeing floor**, **Greedy MMR** diversity, creator repetition caps, `10%–15%` exploration slots, friends-vs-creator track blend |

### Multi-Task Sharing & Constrained Score Fusion

Rare actions (`shares` are `~10x` sparser than `likes`; `reports` `~100x` sparser) overfit if trained as isolated models. A **shared-bottom multi-task network** learns transferable user-post representations across dense and sparse heads, then combines calibrated action predictions with heavy penalties on regret signals:

$$S(u, p) = w_c \hat{p}_{\text{comment}} + w_s \hat{p}_{\text{share}} + w_l \hat{p}_{\text{like}} + w_d \hat{q}_{\text{dwell}} - w_h \hat{p}_{\text{hide}} - w_u \hat{p}_{\text{unfollow}} - w_r \hat{p}_{\text{report}}$$

Crucially, treat **user wellbeing as a hard floor constraint** rather than a soft additive term: maximize engagement subject to $\text{Wellbeing}(\text{feed}) \ge \theta$, swapping outrage posts out via post-ranking re-ordering whenever the floor is breached.

### Popularity Bias, Network Interference & Long-Horizon Holdouts

- **IPS & Exploration:** High-ranked posts collect more impressions and reinforce themselves; weight training examples by $1 / P(\text{shown})$ and reserve `10%–15%` exploration slots for small/unseen creators (`<10K` followers) bootstrapped via `CLIP`/`BERT` content embeddings.
- **SUTVA Network Interference:** Randomizing individual users leaks treatment effects across friend graphs (User B's shares alter User A's feed). Use **ego-cluster randomization** (or creator-level splits for supply changes) and maintain a permanent **`1%` 3–6 month holdout** to measure slow creator supply and wellbeing effects invisible in 14-day tests.

---

## 3. Worked Numerical / Trace Example

Suppose the heavy ranker evaluates two candidate posts for a user (`w_comment = 3.0`, `w_share = 2.0`, `w_like = 1.0`, `w_dwell = 0.5`, `w_hide = -2.0`, `w_unfollow = -3.0`, `w_report = -5.0`), followed by Greedy MMR (`lambda = 0.7`, already-selected top slot is a political rage post with embedding cosine `0.90` to Post A and `0.15` to Post B):

| Signal | Post A (Outrage Bait) | Post B (Friend Photo) |
|---|---|---|
| `p_like` (`+1.0`) | `0.12` -> `+0.120` | `0.18` -> `+0.180` |
| `p_comment` (`+3.0`) | `0.08` -> `+0.240` | `0.04` -> `+0.120` |
| `p_share` (`+2.0`) | `0.05` -> `+0.100` | `0.01` -> `+0.020` |
| `dwell_pct` (`+0.5`) | `0.70` -> `+0.350` | `0.40` -> `+0.200` |
| `p_hide` (`-2.0`) | `0.06` -> `-0.120` | `0.005` -> `-0.010` |
| `p_unfollow` (`-3.0`) | `0.02` -> `-0.060` | `0.001` -> `-0.003` |
| `p_report` (`-5.0`) | `0.01` -> `-0.050` | `0.000` -> `0.000` |
| **Raw Fused Score** | **`+0.580`** | **`+0.507`** |

1. **Before Stage 4:** Outrage Bait (`0.580`) beats Friend Photo (`0.507`) on raw multi-task fusion!
2. **After Stage 4 Greedy MMR (`0.7 * score - 0.3 * max_sim`):**
   - Post A: $0.7(0.580) - 0.3(0.90) = 0.406 - 0.270 = \mathbf{0.136}$
   - Post B: $0.7(0.507) - 0.3(0.15) = 0.355 - 0.045 = \mathbf{0.310}$
   Because Post A overlaps heavily with an already-selected political post (`0.90` cosine) and carries non-trivial regret penalties, Post B cleanly takes slot 2—without losing positive interaction quality.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class FeedCandidate:
    post_id: str
    creator_id: str
    p_like: float
    p_comment: float
    p_share: float
    dwell_pct: float
    p_hide: float
    p_unfollow: float
    p_report: float
    wellbeing_score: float
    embedding: tuple[float, ...]


def fuse_multitask_score(c: FeedCandidate) -> float:
    """Combine positive engagement and high-penalty regret probabilities."""
    return (
        3.0 * c.p_comment
        + 2.0 * c.p_share
        + 1.0 * c.p_like
        + 0.5 * c.dwell_pct
        - 2.0 * c.p_hide
        - 3.0 * c.p_unfollow
        - 5.0 * c.p_report
    )


def cosine_sim(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na > 0 and nb > 0 else 0.0


def rerank_mmr_with_wellbeing_floor(
    candidates: list[FeedCandidate],
    k: int = 5,
    mmr_lambda: float = 0.7,
    wellbeing_floor: float = 0.45,
    max_per_creator: int = 2,
) -> list[FeedCandidate]:
    """Greedy MMR enforcing creator caps and minimum per-post wellbeing floor."""
    eligible = [c for c in candidates if c.wellbeing_score >= wellbeing_floor]
    scored = [(c, fuse_multitask_score(c)) for c in eligible]
    if not scored:
        return []

    selected: list[FeedCandidate] = []
    creator_counts: dict[str, int] = {}
    remaining = list(scored)

    while len(selected) < k and remaining:
        best_idx = -1
        best_val = -float("inf")
        for idx, (cand, rel) in enumerate(remaining):
            if creator_counts.get(cand.creator_id, 0) >= max_per_creator:
                continue
            max_sim = max((cosine_sim(cand.embedding, s.embedding) for s in selected), default=0.0)
            mmr = mmr_lambda * rel - (1.0 - mmr_lambda) * max_sim
            if mmr > best_val:
                best_val = mmr
                best_idx = idx
        if best_idx < 0:
            break
        chosen, _ = remaining.pop(best_idx)
        selected.append(chosen)
        creator_counts[chosen.creator_id] = creator_counts.get(chosen.creator_id, 0) + 1
    return selected


if __name__ == "__main__":
    anchor = FeedCandidate("p0", "c0", 0.2, 0.05, 0.02, 0.6, 0.01, 0.0, 0.0, 0.6, (1.0, 0.0))
    outrage = FeedCandidate("pA", "c1", 0.12, 0.08, 0.05, 0.7, 0.06, 0.02, 0.01, 0.50, (0.90, 0.4359))
    friend = FeedCandidate("pB", "c2", 0.18, 0.04, 0.01, 0.4, 0.005, 0.001, 0.0, 0.85, (0.15, 0.9887))

    assert abs(fuse_multitask_score(outrage) - 0.580) < 1e-6
    assert abs(fuse_multitask_score(friend) - 0.507) < 1e-6
    # Anchor picks first via score; between pA and pB, MMR picks friend pB second
    ranked = rerank_mmr_with_wellbeing_floor([anchor, outrage, friend], k=3, mmr_lambda=0.7)
    assert [p.post_id for p in ranked] == ["p0", "pB", "pA"], [p.post_id for p in ranked]
    print("Reranked order:", [p.post_id for p in ranked])
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Outrage / Comment Bait Dominance** | High comments alongside falling satisfaction surveys | Comments weighted equally regardless of anger/conflict | Weight anger-classified comments down; enforce hard **wellbeing floor** |
| **Friends Content Starvation** | High-polish creator videos crowd out personal friend updates | Friends' posts have lower raw viral CTR/engagement rates | Separate retrieval/ranking tracks blended by explicit composition policy |
| **Rich-Get-Richer Creator Collapse** | Top `0.1%` creators absorb `50%+` impressions; small creators churn | Historical affinity feedback loop without exposure debiasing | IPS loss weighting ($1 / P(\text{shown})$), `10%–15%` exploration slots, per-creator caps |
| **Organic-Ads Cannibalization** | Organic ranking lift unexpectedly lowers ad RPM | Better organic posts raise the unified auction opportunity cost | Track ad revenue/DAU as organic experiment guardrails; isolate disjoint arms |
| **Short-Test Novelty Illusion** | `+3%` engagement gain vanishes in week 4 | 7–14 day tests miss novelty decay & slow creator supply shifts | Maintain permanent `1%` **3–6 month holdout** alongside ego-cluster tests |

**What breaks first in practice:** **Slow feedback-loop drift** between engagement metrics (measured in seconds) and wellbeing/ecosystem health (measured over weeks). When teams optimize what is fast to measure without a permanent holdout and fast negative proxies (`hide`, `unfollow`, `"not worth my time"`), feed quality decays silently for months.

---

## 6. Interview Angles

### [Easy] Why use a 4-stage funnel (Retrieval -> Lightweight -> Heavy -> Policy) instead of scoring every post with the Heavy Ranker?
Scoring `5,000`–`50,000` eligible posts per app open with a deep attention network blows a `<200 ms` budget and melts GPU fleets at `10M QPS`. Splitting lets fast inverted/graph/ANN indexes narrow `500M -> 5,000` (`<10 ms`), a sparse linear/shallow ranker narrow `5,000 -> 500` (`<5 ms` CPU), the deep multi-task GPU ranker focus on top `500` (`<50 ms`), and listwise MMR/policy assemble the final `50`.

**Cross-questions to expect:**
- *How do you retrieve for a user with 5,000 friends and 2,000 pages in `<10 ms`?* -> Run social-graph (`TAO`/Redis active connections in last 7d) and `ANN` interest towers in parallel, pre-warm active user caches off-peak, and fall back gracefully on cold-start cache misses.

**Trap:** Trying to enforce listwise diversity inside Stage 1 retrieval; diversity is a property of the assembled *list*, not individual candidates.

### [Medium] A competitor launches and daily engagement drops 15%. How do you separate a model regression from a product/competitive shift?
Segment before guessing: compare **session engagement rate** (model relevance) vs. **session frequency** (external habit shift), slice negative signals (`hide/unfollow`) by cohort tenure (competitors peel off power users first, distorting aggregates!), and run **historical model replay** to test whether input feature distributions drifted (`PSI`) vs. identical inputs simply receiving lower user attention.

**Cross-questions to expect:**
- *Why can aggregate negative-feedback rates stay flat while feed quality actually dropped?* -> If power users churned to the competitor, the remaining low-intensity cohort has different baseline negative rates—always slice by user tenure/activity tier.

**Trap:** Stopping after replay proves inputs didn't drift; replay cannot see demand-side attention shifts off-platform.

### [Hard] Engagement optimization conflicts with user wellbeing, and wellbeing surveys lag by weeks. How do you prevent the ranker from gaming the gap?
Frame wellbeing as a **hard floor constraint** (`maximize engagement s.t. wellbeing >= theta`) rather than a linear weighted sum (where large click gains can buy out severe wellbeing drops). Because survey ground truth lags by weeks, pair a permanent **`1%` long-horizon holdout** (measured quarterly) with **real-time leading regret proxies** (`hide`, `unfollow`, `anger-comment classifier`, passive-scroll ratio) that tighten the floor immediately before damaged cohorts churn.

**Cross-questions to expect:**
- *How do you design fair ranking for small creators without tanking user metrics?* -> Allocate a bounded `10%–15%` exploration budget + IPS training weights + content-embedding cold-start matching, explicitly pricing the short-term engagement tax against long-term creator retention.

**Trap:** Pretending creator exploration or wellbeing constraints are free; always state the measurable short-term engagement trade-off explicitly.

---

## 7. Takeaways & Connections

- News feeds balance competing objectives via **multi-task shared-bottom prediction**, **wellbeing floor constraints**, **Greedy MMR diversity**, and **IPS + exploration debiasing**.
- Protect A/B validity against social-graph interference with **ego-cluster randomization** and **3–6 month permanent holdouts**.
- **Previous case:** [Content Moderation](07-content-moderation.md) | **Next case:** [Search Ranking](09-search-ranking.md).
- **Related foundations:** [Recommendation System](11-recommendation-system.md), [Video Recommendation](12-video-recommendation.md), and [A/B Testing & Experimentation](../../04-evaluation/06-ab-testing-experimentation.md).
