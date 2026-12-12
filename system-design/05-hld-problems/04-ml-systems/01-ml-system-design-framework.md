---
module: "System Design / HLD Problems / ML Systems"
topic: "ML System Design Framework"
subtopic: "Interview script and reference architecture: data, labels, feature store, training, registry, serving, A/B tests, monitoring"
prerequisites: ["../00-methodology/07-interview-playbook.md", "../../02-building-blocks/04-coordination/01-message-brokers.md"]
difficulty: "advanced"
tags: ["hld", "ml-systems", "framework", "feature-store", "mlops", "ab-testing", "drift"]
status: "unread"
---

# ML System Design Framework

```mermaid
flowchart LR
    SRC["Event logs / DB CDC"] --> ING["Ingestion (Kafka)"]
    ING --> LAKE["Data lake (Parquet)"]
    ING --> STR["Stream processor (Flink)"]
    LAKE --> LBL["Label + feature backfill jobs"]
    LBL --> OFF["Offline feature store"]
    STR --> ON["Online feature store (Redis / DynamoDB)"]
    OFF --> TRN["Training pipeline"]
    TRN --> REG["Model registry"]
    REG --> SRV["Inference service"]
    ON --> SRV
    SRV --> LOG["Prediction + feature log"]
    LOG --> ING
    SRV --> MON["Monitoring (drift, latency, business metric)"]
```

## 1. The Problem & Intuition

The generic HLD playbook in [the interview playbook](../00-methodology/07-interview-playbook.md) assumes the hard part is moving data and keeping it consistent. In ML systems the hard part is that the same logic must exist in two places: once in a training job that sees history, once in a serving path that sees one request in 50 ms. Most production ML incidents are not bad models. They are a feature computed one way offline and another way online, a label that arrives three weeks late, or a feedback loop in which the model only ever sees the outcomes of what it chose to show.

A candidate who jumps straight to "use a transformer" fails the round. The interviewer wants to see that you can turn a vague product ask ("recommend videos") into a prediction target, a data contract and a launch criterion before any architecture exists. The framework below is the order that makes this repeatable.

### The eight-step script

1. **Clarify and frame.** State the business goal, the user action being predicted, the decision the prediction drives (rank, filter, price, block) and the cost of each error type. For fraud, a false negative costs the chargeback amount plus fees; a false positive costs a lost sale and a frustrated customer. Say these numbers out loud.
2. **Pick metrics.** Offline: a metric that correlates with the online goal and runs on a frozen dataset (PR-AUC for imbalanced classification, NDCG@10 for ranking, recall@K for retrieval). Online: the launch metric, measured by A/B test. Guardrails: p99 latency, cost per 1k predictions, fairness slices, user-complaint rate.
3. **Data and labels.** What events exist, at what volume, and how does a label form? Click labels arrive in seconds; conversion labels in days; fraud labels (chargebacks) in 30 to 90 days. Name the sampling and selection bias: you only observe feedback on items you showed.
4. **Features.** Group them by freshness: static (account age), slow batch (30-day purchase count, refreshed daily), near-real-time (clicks in the last 10 minutes, from a stream), and request-time (device, time of day, query text).
5. **Model and training.** Start with the simplest model that could work (logistic regression or GBDT), then justify upgrades. Cover loss, negative sampling, retraining cadence and the evaluation gate.
6. **Serving.** Staged funnel (retrieval, ranking, re-ranking), latency budget per stage, batch precompute versus online inference, fallback when the model or feature store is down.
7. **Experimentation.** Shadow, then canary, then A/B with a pre-registered metric and sample-size calculation.
8. **Monitoring and iteration.** Input drift, prediction drift, delayed-label performance, data-quality alerts, retraining triggers, exploration to break feedback loops.

## 2. First-Principles Mechanics

### Reference architecture

Every case in this folder is a specialization of the diagram above. Four components deserve first-principles treatment.

**Data and label pipeline.** Events land in Kafka and are written to an immutable lake (Parquet on S3) partitioned by event date. Labels are produced by a join job: impressions on the left, clicks or conversions on the right within an attribution window. Because late events exist, the label table is rebuilt or amended for a trailing window (7 days for clicks, 90 for chargebacks) and training excludes examples whose label window has not closed. Training on a window that is still open teaches the model that recent items never convert.

**Feature store, offline and online.** The offline store holds the full history of feature values with timestamps (Hive/Iceberg, BigQuery). The online store holds only the latest value per entity key (Redis, DynamoDB, Cassandra) for single-digit-millisecond lookup. The invariant is that a training row for event time `t` must use feature values as they were known at `t`, not as they are today. This is point-in-time correctness: each training example is joined to the latest feature value with `feature_ts <= event_ts`. Skipping it leaks the future: a user's "purchases in last 30 days" computed at training time includes purchases that happen after the label event, and offline AUC looks great while online performance collapses. Lesson [08](08-feature-store-and-training-pipeline.md) goes deep.

**Training, registry and promotion.** A scheduled job (Airflow, Kubeflow) reads a pinned snapshot, trains, evaluates on a time-split holdout (never random split for temporal data), and writes the artifact with its data snapshot ID, code hash and metrics to a registry (MLflow or similar). Promotion is gated: the candidate must beat the champion on the offline metric and on slice metrics, and it must pass a latency benchmark.

**Inference modes.**

| Mode | When | Latency | Cost shape | Example |
|---|---|---|---|---|
| Batch precompute | Small key space, tolerant of staleness | Hours (offline), 1 ms lookup | Cheap, bursty | Daily "top picks" per user |
| Online | Request-specific context or huge key space | 10 to 100 ms | Provisioned for peak QPS | Ad ranking, fraud |
| Streaming | Event-triggered | Seconds | Continuous | Re-score account after a login |
| Hybrid | Candidates precomputed, ranking online | 20 to 80 ms | Balanced | Most recommenders |

### Experimentation and monitoring

An A/B test randomizes by user (not by request, or the same user sees both arms and effects leak). Pick the metric, minimum detectable effect and power before launching. For a baseline CTR of 5% and a target relative lift of 2% (absolute 0.1 points), the per-arm sample size at 80% power and alpha 0.05 is about `16 * p(1-p) / delta^2 = 16 * 0.0475 / 0.001^2 = 760,000` users. That is 1.5M users across both arms, a few days of traffic for a product with 10M daily actives but months for one with 200k, which is why small lifts need big platforms. For the statistics see [ml A/B testing](../../../ml/04-evaluation/06-ab-testing-experimentation.md).

Monitoring has three layers. Infrastructure (latency, errors, QPS) is standard. Data (feature null rate, distribution shift measured by PSI or KS) catches broken pipelines within minutes. Model (calibration, score distribution, and the true metric once labels arrive) catches slow decay. Alert on the first two because they are fast; use the third for retraining triggers.

## 3. Worked Numerical / Trace Example

Frame: "predict whether a user will click a recommended item", 100M DAU, 20 feed requests per user per day, 50 candidates scored per request.

- Requests: `100M * 20 = 2B/day`, average `2e9 / 86,400 ≈ 23k QPS`, peak at 3x is about 70k QPS.
- Scoring load: `70k * 50 = 3.5M` item scores per second. A GBDT scoring 50 items takes about 2 ms on one core, so one core handles 500 requests/s; 70k QPS needs 140 cores before headroom, say 250 with 50% target utilization.
- Logging: each impression logs about 1 KB (ids, feature snapshot, score). `2B * 50 * 1 KB = 100 TB/day` is too much; log features only for a 10% sample plus all clicks, giving roughly 10 TB/day, 300 TB per month, about 70 TB compressed in Parquet.
- Online feature store: 100M users at 2 KB each is 200 GB; 10M active items at 1 KB is 10 GB. Fits comfortably in a 6-shard Redis cluster with replicas.
- Label join: clicks arrive within 30 minutes for 99% of cases, so close the attribution window at 24 hours and train on data older than that.

Trace of one request: client calls `/feed`; the service fetches user features (1 key, 2 ms), asks retrieval for 500 candidates (15 ms), fetches 500 item feature rows with a pipelined multi-get (5 ms), scores 500 with a light model, keeps 50, scores those with a heavy model (20 ms), applies diversity rules (2 ms), logs the impression asynchronously, returns at about 55 ms total.

## 4. Minimal Code / Config / Execution Pattern

A point-in-time join, the single most common thing to be asked to write:

```python
import bisect
from collections import defaultdict

def point_in_time_join(events, feature_log):
    """events: list of (entity, event_ts, label)
    feature_log: list of (entity, feature_ts, value), any order.
    Returns rows (entity, event_ts, value_at_event_time, label)."""
    by_entity = defaultdict(list)
    for entity, ts, value in sorted(feature_log, key=lambda r: r[1]):
        by_entity[entity].append((ts, value))
    out = []
    for entity, event_ts, label in events:
        history = by_entity.get(entity, [])
        stamps = [t for t, _ in history]
        i = bisect.bisect_right(stamps, event_ts) - 1  # last ts <= event_ts
        value = history[i][1] if i >= 0 else None
        out.append((entity, event_ts, value, label))
    return out

events = [("u1", 100, 1), ("u1", 200, 0)]
features = [("u1", 90, 3), ("u1", 150, 7), ("u1", 250, 9)]
print(point_in_time_join(events, features))  # value 3 at t=100, 7 at t=200
```

A model-registry promotion gate as config:

```yaml
promotion_gate:
  champion: ranker_v41
  candidate: ranker_v42
  offline:
    metric: ndcg_at_10
    min_delta: 0.002
    slices: [new_users, mobile, region_in]
    max_slice_regression: 0.005
  latency_p99_ms: 25
  stages: [shadow_24h, canary_1pct_48h, ab_50pct_7d]
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Training-serving skew | Offline AUC 0.85, online far lower | Feature computed by different code paths | One feature definition, log serving features and train on them |
| Label leakage | Unrealistically high offline metric | Future data in a feature, random split on temporal data | Point-in-time joins, time-based split |
| Feedback loop | Catalog narrows, popular items dominate | Model trained only on what it showed | Exploration traffic (1 to 5%), inverse propensity weighting |
| Silent pipeline break | Feature null rate jumps, score distribution shifts | Upstream schema change | Data validation gates, null-rate and PSI alerts |
| Cold dependency outage | Latency spike, timeouts | Feature store or model server down | Default feature values, last-good cache, rules-based fallback |
| Delayed-label blindness | Model decays for weeks before anyone notices | Labels arrive late | Monitor score and input drift as proxies, evaluate on matured cohorts |

What breaks first in practice is rarely the model. It is the data: a schema change, a late partition or a backfill that silently changes a feature's definition. Budget more engineering for validation and observability than for modeling.

## 6. Interview Angles

**[Easy] Why use a time-based split instead of a random split?**
Production predicts the future from the past. A random split lets the model see events from after the test events, so seasonality and user behavior leak across the boundary and offline metrics are inflated. Train on days 1 to N, validate on N+1 to N+7. Cross-questions to expect: how to handle seasonality (include same-period-last-year in training), how large a validation window. Trap: proposing k-fold cross-validation on clickstream data.

**[Medium] Explain training-serving skew and how you prevent it.**
It is any difference between the feature values or transforms the model saw in training and what it sees at inference. Causes are separate codebases, different data freshness, and different null handling. Prevention: define features once in a feature store and reuse the transform, log the exact feature vector served and generate training data from those logs when possible, and run a continuous skew monitor comparing logged-serving versus offline distributions per feature. Cross-questions to expect: log-and-train versus recompute; cost of logging. Trap: saying "use the same model file" as if that fixes feature computation.

**[Hard] Your offline NDCG improved 3% but the A/B test is flat. Walk through your diagnosis.**
First check the experiment: sample ratio mismatch, novelty effects, randomization unit. Then check offline-online gap: the offline set was logged under the old policy, so items the new model prefers have few labels and are scored as negative (selection bias); use counterfactual estimators or an interleaving test. Check for skew by comparing served features against offline features. Check whether the metric measures what the product cares about: NDCG on clicks may reward clickbait while watch time is flat. Finally look at slices; a gain on heavy users may be offset by a loss on new users. Cross-questions to expect: how to run interleaving, what is inverse propensity scoring. Trap: concluding "the A/B test is underpowered" without computing power.

## 7. Takeaways & Connections

- Frame the target, error costs and metrics before architecture.
- Point-in-time correctness and skew prevention matter more than model choice.
- Labels are delayed, biased and logged under the previous policy; design for that.
- Serve with a staged funnel and a fallback for every dependency.

Related: [capacity estimation](../00-methodology/02-capacity-estimation.md), [message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [queueing and tail latency](../../03-scaling/05-queueing-and-tail-latency.md), [recommendation system](02-recommendation-system.md), [feature store and training pipeline](08-feature-store-and-training-pipeline.md), [ml MLOps](../../../ml/11-production-ml/01-mlops-lifecycle-and-monitoring.md), [ml feature store architecture](../../../ml/11-production-ml/06-feature-store-architecture.md).
