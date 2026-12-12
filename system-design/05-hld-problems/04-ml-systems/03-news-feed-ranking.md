---
module: "System Design / HLD Problems / ML Systems"
topic: "News Feed Ranking"
subtopic: "Multi-objective ranking, engagement prediction, freshness decay, integrity filters"
prerequisites: ["01-ml-system-design-framework.md", "02-recommendation-system.md", "../02-medium/twitter-news-feed.md"]
difficulty: "advanced"
tags: ["hld", "ml-systems", "news-feed", "ranking", "multi-task", "integrity", "freshness"]
status: "unread"
---

# News Feed Ranking

```mermaid
flowchart LR
    REQ["Feed request"] --> INV["Inventory (fan-out timeline + recs)"]
    INV --> INT["Integrity filter (hard blocks)"]
    INT --> L1["Pass 1: light ranker (2000 to 500)"]
    L1 --> L2["Pass 2: multi-task NN (500 to 100)"]
    L2 --> VAL["Value model (weighted objectives)"]
    VAL --> RULES["Rules: diversity, ads load, freshness"]
    RULES --> OUT["Ranked feed"]
    OUT --> LOG["Impression + action log"]
    LOG --> TRN["Daily / hourly training"]
    TRN --> L2
```

## 1. The Problem & Intuition

[The Twitter design](../02-medium/twitter-news-feed.md) answers how posts reach a timeline: fan-out on write, fan-out on read, and a hybrid. This lesson takes the inventory as given and answers the other half: in what order should a user see 300 eligible posts? Reverse-chronological is simple and fair but buries a close friend's post under 40 brand updates. Pure engagement ranking has the opposite failure: it surfaces outrage, clickbait and repetitive content, which raises sessions this week and loses users next quarter.

**Scope.** 1B DAU, each opening the feed 8 times a day; inventory of about 1500 candidate posts per user per request drawn from friends, followed pages and groups, and recommendations. Latency target 300 ms p99 for ranking. Metric: meaningful interactions and long-term retention, with guardrails on integrity violation prevalence and creator diversity.

The difficulty is that the objective is multi-dimensional, the signals conflict (a post can be highly clickable and harmful), and stale content destroys the sense that the feed is alive.

## 2. First-Principles Mechanics

### Predicting engagement

A multi-task network takes user, post, author, and user-author-affinity features and predicts probabilities for several actions: `p(click)`, `p(like)`, `p(comment)`, `p(share)`, `p(hide)`, `p(report)`, and expected dwell time. Sharing the bottom layers is statistically efficient because rare actions (share, report) borrow signal from frequent ones. Each head is trained with log-loss; calibration (see [ad click prediction](04-ad-click-prediction.md)) matters because the heads are combined arithmetically.

### The value model

A scalar score combines the heads: `V = w_like * p(like) + w_comment * p(comment) + w_share * p(share) + w_dwell * E[dwell] - w_hide * p(hide) - w_report * p(report)`. Weights express product values (a comment is worth several likes; a report is a large negative). They are tuned through online experiments and a long-term holdout, not by fitting the offline model, because a weight is a policy choice. Keeping the weights outside the model also lets product teams adjust them without retraining.

### Freshness and diversity

Freshness is handled by a multiplicative decay, `V' = V * exp(-age / tau)`, with `tau` around 6 hours for news and several days for friends' life events; or as a feature (post age) letting the model learn it, plus a floor quota of recent content. Diversity rules cap consecutive posts from the same author or format and space ads.

### Integrity

Integrity runs in two places. Before ranking, hard filters drop content flagged by classifiers or policy (spam, violating content, blocked authors). Within ranking, borderline content (near policy lines) receives a demotion: `V' = V * (1 - p(borderline))`. Classifier scores arrive asynchronously, so a post may be ranked before classification is complete; handle by holding new posts from non-trusted authors for a few seconds, or by serving then retroactively removing via a kill list checked at render time.

### Feature freshness

User-level features like `likes_by_user_on_author_last_7d` are computed in a stream and read from the online store; post-level counters (likes in last 10 minutes) are updated by Flink with a few seconds lag. These velocity counters are strong signals and a common source of training-serving skew; see [lesson 08](08-feature-store-and-training-pipeline.md).

## 3. Worked Numerical / Trace Example

**Capacity.** 1B DAU x 8 loads = 8B requests/day, 92k QPS average, 280k peak. Each request ranks 1500 candidates.

- Pass 1 (light GBDT, 5 microseconds per post): `1500 * 5 us = 7.5 ms` per request, 280k QPS means 2100 cores busy, about 4200 cores at 50% utilization.
- Pass 2 (deep net on top 500, batched): 500 posts x 0.05 ms GPU = 25 ms; across 280k QPS that is 140M post-scores per second, so GPU capacity must be large; this is why pass 2 runs on only 500 and why multi-feed caching matters.
- Cache: precompute pass-1 shortlist for users who refresh within 60 seconds. Hit rate of 30% cuts pass 1 and 2 load by about 30%.

**Value model example.** Post A: p(like)=0.10, p(comment)=0.02, p(share)=0.01, p(hide)=0.005, dwell 8 s. Weights: like 1, comment 5, share 8, hide -20, dwell 0.02 per second. `V_A = 0.10 + 0.10 + 0.08 - 0.10 + 0.16 = 0.34`. Post B (clickbait): p(like)=0.25, p(comment)=0.01, p(share)=0.005, p(hide)=0.04, dwell 3 s: `V_B = 0.25 + 0.05 + 0.04 - 0.80 + 0.06 = -0.40`. The hide penalty flips the ranking against B even though raw like probability is higher. With age 12 h and tau 6 h, A's score becomes `0.34 * e^{-2} = 0.046`, so the decay constant must be tuned against the weights or everything older than a day vanishes.

## 4. Minimal Code / Config / Execution Pattern

```python
import math
from dataclasses import dataclass

@dataclass
class Post:
    post_id: str
    author: str
    age_hours: float
    preds: dict          # head name -> probability or expected seconds
    borderline: float = 0.0

WEIGHTS = {"like": 1.0, "comment": 5.0, "share": 8.0, "dwell": 0.02, "hide": -20.0, "report": -50.0}

def value(post, tau_hours=6.0):
    v = sum(WEIGHTS[k] * post.preds.get(k, 0.0) for k in WEIGHTS)
    v *= (1.0 - post.borderline)
    # decay only positive value so negative posts stay negative
    return v * math.exp(-post.age_hours / tau_hours) if v > 0 else v

def rank(posts, max_per_author=2, k=20):
    ordered = sorted(posts, key=value, reverse=True)
    out, seen = [], {}
    for p in ordered:
        if seen.get(p.author, 0) >= max_per_author:
            continue
        seen[p.author] = seen.get(p.author, 0) + 1
        out.append(p)
        if len(out) == k:
            break
    return out

a = Post("a", "x", 2.0, {"like": .1, "comment": .02, "share": .01, "dwell": 8, "hide": .005})
print(value(a))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Engagement bait dominates | Sessions up, retention and survey satisfaction down | Optimizing click and like only | Add hide/report negatives, survey-based "time well spent" head, long-term holdouts |
| Stale feed | Users see yesterday's posts first | Heavy cache or weak freshness term | Decay, freshness quota, shorter cache TTL for feed shortlist |
| Counter lag skew | Trending posts under-ranked | Online velocity counters trail offline | Same stream job for training logs and serving, backfill with the same logic |
| Classifier latency | Harmful post visible briefly | Async integrity scoring | Hold new content from low-trust authors, kill list at render |
| Weight drift | A weight tuned last year distorts today's mix | Weights treated as constants | Re-tune quarterly with ablation experiments |
| Creator starvation | New authors never reach audiences | Affinity features favor established ties | Exploration for new authors, exposure floors |

What breaks first in practice is the mismatch between short-term engagement metrics and long-term outcomes, because the former are what A/B tests detect in a week.

## 6. Interview Angles

**[Easy] Why not rank the feed by recency?**
Chronological is stable and explainable but ignores relevance: a high-volume poster crowds out close friends, and users miss important posts they were offline for. Ranking by predicted value surfaces what the user cares about; recency remains a feature and a quota. Cross-questions to expect: how to offer a chronological option and what that does to metrics. Trap: arguing engagement ranking is strictly better without mentioning the downsides.

**[Medium] How do you combine several predicted actions into one ranking score?**
A value model: a weighted sum of calibrated probabilities with negative weights for hide and report, kept outside the model so product can tune it. Calibrate each head first (isotonic or Platt), since weights multiply probabilities. Choose weights via online experiments and a long-term holdout. Cross-questions to expect: why not learn weights end to end, how to detect miscalibration. Trap: summing uncalibrated logits.

**[Hard] Design integrity into ranking when classifiers are slow and imperfect.**
Layer it: cheap synchronous checks (author blocks, known-hash matches) in the filter before ranking; asynchronous heavy classifiers produce scores that feed a demotion term and a retroactive kill list consulted at render time. New posts from low-trust accounts are held a few seconds. Measure prevalence (violating views per 10k views) using sampled human review, not model scores, since the classifier is the thing being evaluated. Cross-questions to expect: precision-recall tradeoff for demotion, adversarial adaptation. Trap: using the classifier's own flags to measure its recall.

## 7. Takeaways & Connections

- Rank by an explicit, tunable value model over calibrated multi-task predictions.
- Negative signals (hide, report) and integrity demotion are first-class terms.
- Freshness is a decay plus a quota; counters need a shared stream pipeline.
- Optimize long-term retention with holdouts, not only the weekly click metric.

Related: [Twitter / news feed](../02-medium/twitter-news-feed.md), [recommendation system](02-recommendation-system.md), [ad click prediction](04-ad-click-prediction.md), [caching layer](../../02-building-blocks/02-performance/01-caching-layer.md), [ml news feed ranking case](../../../ml/13-system-design/cases/08-news-feed-ranking.md), [ml calibration](../../../ml/04-evaluation/04-calibration-and-uncertainty.md).
