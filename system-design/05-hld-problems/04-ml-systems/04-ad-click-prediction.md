---
module: "System Design / HLD Problems / ML Systems"
topic: "Ad Click Prediction"
subtopic: "CTR models, calibration, auction and eCPM, real-time features, 100 ms latency budget"
prerequisites: ["01-ml-system-design-framework.md", "../03-hard/ad-click-aggregator.md"]
difficulty: "advanced"
tags: ["hld", "ml-systems", "ads", "ctr", "calibration", "auction", "ecpm", "real-time-features"]
status: "unread"
---

# Ad Click Prediction

```mermaid
flowchart LR
    PUB["Ad request (user, page, device)"] --> TGT["Targeting + eligibility (budget, geo, policy)"]
    TGT --> FE["Feature fetch (user, ad, context)"]
    FE --> CTR["CTR / CVR model"]
    CTR --> CAL["Calibration layer"]
    CAL --> AUC["Auction (eCPM ranking, pricing)"]
    AUC --> RESP["Winning ad(s)"]
    RESP --> LOGS["Impression + click log"]
    LOGS --> JOIN["Stream join (impression x click)"]
    JOIN --> TRN["Online / hourly training"]
    TRN --> CTR
    LOGS --> PACE["Budget pacing + billing"]
```

## 1. The Problem & Intuition

The earlier [ad click aggregator](../03-hard/ad-click-aggregator.md) counts clicks reliably for billing. This lesson predicts them before they happen. When a page loads, an ad exchange has maybe 100 ms to pick an ad from 100k eligible candidates. Advertisers pay per click (CPC) or per conversion, but the platform must choose now, so it multiplies the bid by the predicted probability of the event to compute expected revenue per thousand impressions, eCPM. The ranking is therefore only as good as the probability estimate, and not only its ordering but its magnitude.

That last point is the distinctive twist. In a feed, a model with perfect ranking and bad scale is fine. In ads, probabilities are multiplied by bids and used for pricing, pacing and reporting. A model that over-predicts CTR by 30% makes the platform overcharge and oversell, advertisers see poor ROI and leave. Calibration is a business requirement.

**Scope.** 10B ad requests/day (115k QPS average, 350k peak), 100k candidate ads post-targeting, 50 to 100 ms end-to-end, CTR around 1%, a conversion rate of 2% of clicks, so extreme class imbalance and sparse labels.

## 2. First-Principles Mechanics

### Model

Inputs are mostly high-cardinality categorical features (user id, ad id, advertiser, publisher, site, device, hour) plus numeric counters. Industry standard progressions: logistic regression with hashed feature crosses (fast, very interpretable), gradient-boosted trees feeding LR (Facebook's classic), then factorization machines and deep models (Wide and Deep, DeepFM, DCN) that learn feature interactions through embeddings. Embedding tables dominate model size: 1B ids x 16 dims x 4 B = 64 GB, which is why serving shards embeddings or uses hashing and feature pruning.

Loss is log-loss on click labels. The training distribution is down-sampled for negatives (keep 10% of non-clicks to cut data 9x), and that biases predictions upward. Correct with the standard formula: if negatives are kept with rate `w`, then `p_true = p / (p + (1 - p) / w)`. Predicting `p = 0.09` on 10% negative sampling: `0.09 / (0.09 + 0.91 / 0.1) = 0.09 / 9.19 = 0.0098`, back to about 1%.

### Calibration

After training, measure reliability: bucket predictions, compare mean predicted to observed CTR. Fix residual error with a post-hoc map fitted on recent data: Platt scaling (a 2-parameter sigmoid) or isotonic regression. Calibrate per major slice (placement, device) because miscalibration is rarely uniform. Track Expected Calibration Error and the ratio `sum(pred) / sum(clicks)` per hour as an online monitor; it should stay within 1 +- 0.03. See [calibration](../../../ml/04-evaluation/04-calibration-and-uncertainty.md).

### Auction and eCPM

For CPC bids: `eCPM = 1000 * pCTR * bid`. For CPM bids it is just the bid. For conversion-optimized campaigns: `1000 * pCTR * pCVR * target_CPA`. Ads are ranked by eCPM (plus quality terms). In a second-price-style auction the winner pays the minimum bid that would still win: `price = eCPM_runner_up / (1000 * pCTR_winner)` per click. This is why calibration matters directly: pCTR appears in the price.

### Real-time features

Strong signals are recency effects: user's clicks on this advertiser in the last 30 minutes, ad's CTR over the last hour (fast adaptation for new ads), and the page's current context. They come from a stream job (Flink) writing counters to Redis keyed by user and ad, with TTLs. Counters over multiple windows (1 minute, 1 hour, 1 day) cost memory but let the model adapt to bursts.

### Delayed feedback and training

A click label is available within a minute; a conversion can arrive days later. Streams must join impressions with clicks inside an attribution window; unmatched impressions after a short wait are emitted as negatives. For conversions, a late positive needs correction: emit a provisional negative, and when the conversion arrives, emit a corrected positive (the "delayed feedback" setup) or model the delay explicitly. Ads models are retrained hourly or learn online (FTRL) so new campaigns converge within minutes.

### Budget pacing and exploration

A campaign with \$1000/day must not spend it in the first hour. A pacing controller throttles participation probability by comparing spend to the target curve. New ads have no history, so a small exploration traffic share and uncertainty-aware scoring (UCB-style inflation of pCTR) lets them accrue data.

## 3. Worked Numerical / Trace Example

**Latency budget (100 ms):** network and ad-request parse 10 ms, targeting and eligibility (inverted index over campaigns) 15 ms, feature fetch 10 ms (a pipelined multi-get against Redis, 3 round trips in parallel), model inference 20 ms, auction and pacing 5 ms, response 10 ms; 30 ms slack. The inference stage cannot run 100k candidates, so a cheap pre-filter (bid times historical CTR from a per-ad table) keeps the top 500 for the real model.

**Inference load:** 350k QPS x 500 candidates = 175M scores/s. A DeepFM-size model at 5 microseconds per candidate (CPU, batched) is 875 core-seconds/s, so about 1750 cores at 50% utilization. Alternatively GPUs at 1M scores/s each: roughly 175 GPUs. Most ad stacks use CPU with careful vectorization, or cache per-(user, ad) results.

**eCPM and pricing.** Ad A bids \$1.00 per click, pCTR 0.8%: eCPM = 1000 * 0.008 * 1 = \$8. Ad B bids \$0.60, pCTR 1.5%: \$9. B wins despite the lower bid. B pays per click `8 / (1000 * 0.015) = \$0.533`, which is below its bid of \$0.60, as intended. If the model over-predicts pCTR for B by 30% (true 1.15%), B's real eCPM is \$6.9, A would have won the correct auction, and the platform loses \$1.1 per thousand impressions plus advertiser trust.

**Storage:** 10B impressions/day x 300 bytes = 3 TB/day logged; keep 100% of clicks and 10% of impressions for training.

## 4. Minimal Code / Config / Execution Pattern

```python
import math

def undo_negative_sampling(p, keep_rate):
    """Map a prediction from a model trained with sampled negatives back to true probability."""
    return p / (p + (1.0 - p) / keep_rate)

def platt(p, a, b):
    """Platt scaling applied on logit(p)."""
    logit = math.log(p / (1.0 - p))
    return 1.0 / (1.0 + math.exp(-(a * logit + b)))

def ecpm(bid_cpc, pctr):
    return 1000.0 * pctr * bid_cpc

def second_price_cpc(ranked):
    """ranked: list of (ad_id, bid, pctr) sorted by eCPM desc. Returns winner, price per click."""
    (ad, bid, pctr), runner = ranked[0], ranked[1]
    runner_ecpm = ecpm(runner[1], runner[2])
    return ad, min(bid, runner_ecpm / (1000.0 * pctr))

cands = sorted([("A", 1.0, 0.008), ("B", 0.6, 0.015)], key=lambda x: -ecpm(x[1], x[2]))
print(second_price_cpc(cands))
print(round(undo_negative_sampling(0.09, 0.1), 4))
```

```sql
-- hourly calibration monitor
SELECT date_trunc('hour', ts) AS h,
       placement,
       SUM(pctr) / NULLIF(SUM(clicked), 0) AS pred_over_actual
FROM ad_impressions_joined
GROUP BY 1, 2
HAVING ABS(SUM(pctr) / NULLIF(SUM(clicked), 0) - 1) > 0.05;
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Miscalibration after sampling | Overpricing, advertisers complain | Negative down-sampling not corrected | Correction formula plus post-hoc calibration |
| Feature outage | CTR drops, scores collapse to prior | Redis shard down, defaults used | Default values chosen deliberately, circuit breaker, per-feature health metric |
| Delayed conversions | Model underestimates new campaigns | Positives arrive after negatives emitted | Delayed-feedback correction, longer windows for CVR |
| Selection bias | Model never learns about ads it doesn't show | Training on served impressions only | Epsilon exploration, propensity logging |
| Latency blowout | Timeouts at the exchange, no-bid | Model too big or candidate count too high | Cascade (pre-filter), cache, deadline-aware fallback to cheaper model |
| Click fraud | Inflated CTR on certain ads | Bots | Filter invalid traffic before training; see ad click aggregator |

What breaks first is almost always feature freshness or a silent calibration drift after a deploy, because both look like a small revenue dip instead of an outage.

## 6. Interview Angles

**[Easy] What is eCPM and why rank by it?**
eCPM is expected revenue per 1000 impressions: `1000 * pCTR * bid` for CPC ads. It puts bids of different pricing models on one scale so a low bid with a high click rate can beat a high bid nobody clicks. Cross-questions to expect: how to extend to CPA ads, how to add a quality score. Trap: ranking by bid alone.

**[Medium] Why does calibration matter more in ads than in recommendations?**
Because the probability is used as a number: in pricing, budget pacing, bid shading and reports. A recommender needs only the order. Fix with sampling-correction, Platt or isotonic fitted on fresh data, per-slice calibration, and a live monitor of predicted over actual clicks. Cross-questions to expect: AUC versus log-loss versus ECE, why isotonic can overfit. Trap: choosing the model by AUC alone.

**[Hard] Design the data pipeline so new ads get accurate predictions within minutes while conversions arrive days later.**
Split the models. CTR uses a streaming impression-click join with a 15 to 30 minute window, emitting negatives after the window closes, feeding an online learner (FTRL) or hourly retraining. Ad-level fast counters (last-hour CTR with Bayesian smoothing toward the advertiser prior) give immediate adaptation. CVR uses a delayed-feedback design: provisional negatives corrected by later positives, or a survival model of conversion delay; re-train daily on matured cohorts. Exploration traffic provides unbiased data. Cross-questions to expect: how to avoid double counting, how to evaluate offline. Trap: treating unconverted impressions as true negatives at training time.

## 7. Takeaways & Connections

- Ads is a calibration problem as much as a ranking problem; pCTR becomes money.
- Correct for negative sampling, then calibrate per slice and monitor predicted/actual.
- The 100 ms budget forces a cascade: cheap pre-filter, then the real model.
- Feedback delay and selection bias shape the training pipeline.

Related: [ad click aggregator](../03-hard/ad-click-aggregator.md), [framework](01-ml-system-design-framework.md), [news feed ranking](03-news-feed-ranking.md), [queueing and tail latency](../../03-scaling/05-queueing-and-tail-latency.md), [overload control](../../03-scaling/06-overload-control-and-timeouts.md), [ml ad CTR case](../../../ml/13-system-design/cases/01-ad-ctr-prediction.md), [ml real-time bidding case](../../../ml/13-system-design/cases/04-real-time-bidding.md).
