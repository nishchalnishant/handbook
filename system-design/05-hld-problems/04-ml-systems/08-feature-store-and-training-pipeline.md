---
module: "System Design / HLD Problems / ML Systems"
topic: "Feature Store and Training Pipeline"
subtopic: "Training-serving skew, point-in-time joins, backfills, Airflow orchestration, data validation"
prerequisites: ["01-ml-system-design-framework.md"]
difficulty: "advanced"
tags: ["hld", "ml-systems", "feature-store", "point-in-time", "backfill", "airflow", "data-validation", "skew"]
status: "unread"
---

# Feature Store and Training Pipeline

```mermaid
flowchart LR
    SRC["Sources (events, DB CDC, batch tables)"] --> BAT["Batch transforms (Spark)"]
    SRC --> STR["Stream transforms (Flink)"]
    BAT --> OFF["Offline store (Iceberg / BigQuery)"]
    STR --> OFF
    STR --> ON["Online store (Redis / DynamoDB)"]
    OFF -->|"materialize latest"| ON
    OFF --> PIT["Point-in-time join"]
    LBL["Label table"] --> PIT
    PIT --> VAL["Data validation"]
    VAL --> TRN["Training job"]
    TRN --> EV["Evaluation gate"]
    EV --> REG["Model registry"]
    ON --> SERVE["Inference service"]
    SERVE --> FLOG["Served-feature log"]
    FLOG --> OFF
```

## 1. The Problem & Intuition

The framework in [lesson 01](01-ml-system-design-framework.md) named the invariant: a training example's features must equal what the serving path would have seen at that moment. Without a shared system, data scientists compute features in a notebook with SQL over the warehouse, and engineers reimplement them in Java for serving. Within a quarter the two disagree: one treats missing as 0, the other as null; one uses UTC days, the other local time; one includes today's partial data. The model is trained on the notebook's reality and serves in the engineer's. Offline metrics look fine and online performance quietly falls, which is **training-serving skew**.

A feature store is the contract that closes the gap: features are defined once, computed by shared pipelines, stored in an offline store (full history, for training) and an online store (latest values, for serving), and joined to training labels with time travel.

**Scope.** 2,000 features across 50 entity types, 300 models, training data of 1B rows, online serving at 100k QPS with a 10 ms p99 for feature retrieval, features refreshed from every 5 seconds (stream) to daily (batch).

## 2. First-Principles Mechanics

### Dual store model

| | Offline store | Online store |
|---|---|---|
| Content | Every value with `entity_id, feature_ts, value` | Latest value per entity |
| Medium | Iceberg/Delta on S3, BigQuery, Hive | Redis, DynamoDB, Cassandra, Bigtable |
| Access | Scan and join, minutes | Key lookup, 1 to 5 ms |
| Size | Petabytes | Hundreds of GB |
| Use | Training, backfill, analysis | Serving |

Materialization copies the latest offline values to the online store on a schedule (batch features) while streaming features write to both from the same job. Every online value carries a TTL so a dead pipeline degrades to "missing" rather than "silently stale".

### Point-in-time correctness

For a label at `(entity, t)`, the join picks the feature row with the greatest `feature_ts <= t`. In SQL this is an as-of join. Two subtleties. First, `feature_ts` must be the time the value became *available*, not the time the event it summarizes occurred: a daily aggregate for Monday is computed Tuesday 02:00 and is only available then; labeling it Monday leaks about 26 hours of future. Second, add a TTL on features in the join: a value older than the feature's expected refresh interval is treated as null, matching what serving would do if the pipeline were late.

### Backfills

New features need history. A backfill replays raw events through the same transformation code in event-time order, writing rows with historical `feature_ts`. Rules: use the identical code path (a Spark job parameterized by date range, streaming logic expressed as windowed batch), make it idempotent (overwrite partitions by date, never append blindly), and throttle so it doesn't starve production jobs. Version the feature definition: when logic changes, create `feature_v2` and migrate models explicitly, because silently rewriting history changes every model that trained on it.

### Orchestration with Airflow

A DAG per pipeline: `ingest -> validate_raw -> compute_features -> validate_features -> materialize_online -> build_training_set -> train -> evaluate -> register`. Design for re-run: tasks are idempotent and parameterized by the logical date (`{{ ds }}`), outputs written to a partition keyed by that date. Use sensors or dataset-triggered scheduling so training starts when upstream partitions land, not at a fixed clock time. Set SLAs and retries with backoff; fail loudly instead of training on half a day of data.

### Data validation

Validate at three points: raw inputs (schema, freshness, row-count within +-20% of the trailing 7-day mean), computed features (null rate, range, distinct count, PSI versus a reference window), and the training set (label rate, time coverage, no duplicate keys). Tools: Great Expectations, TFDV, Deequ. A failing check blocks the pipeline and pages the owner; a warning is logged.

### Detecting skew

Log the exact feature vector served for each prediction (sample 1 to 10%). A daily job compares, per feature, the distribution of served values to the offline recomputation for the same `(entity, ts)`, reporting mismatch rate and distribution distance. Training on logged serving features ("log and wait") is skew-free by construction at the cost of waiting for data and being limited to features that existed when logged.

## 3. Worked Numerical / Trace Example

**Point-in-time join by hand.** Label events for user u: (t=10:00, label 1), (t=12:00, label 0). Feature `orders_7d` rows: (09:00, 2), (11:00, 3), (13:00, 5). Join at 10:00 takes the 09:00 row, value 2. Join at 12:00 takes the 11:00 row, value 3. A naive "latest value" join would use 5 for both, leaking future orders.

**Online store sizing.** 200M users x 100 features x 8 bytes = 160 GB; Redis hash overhead roughly 2x gives 320 GB; add one replica: 640 GB across 20 nodes of 32 GB each. Lookups: 100k QPS x 1 pipelined multi-get = 100k ops/s, trivial for Redis; the cost is memory.

**Offline store.** 2,000 features, hourly updates for 10% of entities: 200M x 0.1 x 24 = 480M rows/day per feature group; at 50 bytes, 24 GB/day compressed to 6 GB, 2 TB/year per group. Partition by date and entity hash bucket so as-of joins prune.

**Training set build.** 1B labels joined against 2,000 features as-of is expensive. Cost control: only join the features the model uses (say 150), bucket and sort both tables by entity then timestamp so Spark does a sort-merge as-of join; expect about 30 minutes on a 100-core cluster. Cache the joined set by `(label_snapshot, feature_spec_hash)`.

**Backfill cost.** Backfilling 90 days of one streaming feature: 90 daily partitions of 500 GB raw events at about 40 GB/min on a 200-core job is 12 minutes per day, 18 hours sequential; run 6 partitions in parallel for 3 hours.

## 4. Minimal Code / Config / Execution Pattern

```python
from datetime import datetime, timedelta

def as_of_join(labels, features, ttl=timedelta(days=1)):
    """labels: [(entity, ts, y)], features: [(entity, ts, value)] sorted by ts. Returns joined rows."""
    out = []
    by_entity = {}
    for e, ts, v in features:
        by_entity.setdefault(e, []).append((ts, v))
    for e, ts, y in labels:
        best = None
        for fts, v in by_entity.get(e, []):
            if fts <= ts:
                best = (fts, v)
            else:
                break
        if best and ts - best[0] <= ttl:
            out.append((e, ts, best[1], y))
        else:
            out.append((e, ts, None, y))
    return out

t = lambda h: datetime(2026, 1, 1, h)
rows = as_of_join([("u", t(10), 1), ("u", t(12), 0)], [("u", t(9), 2), ("u", t(11), 3), ("u", t(13), 5)])
print([r[2] for r in rows])  # [2, 3]
```

```sql
-- as-of join in Spark SQL / Trino style
SELECT l.entity_id, l.event_ts, l.label, f.orders_7d
FROM labels l
LEFT JOIN LATERAL (
  SELECT orders_7d FROM features_orders f
  WHERE f.entity_id = l.entity_id
    AND f.feature_ts <= l.event_ts
    AND f.feature_ts >  l.event_ts - INTERVAL '1' DAY
  ORDER BY f.feature_ts DESC LIMIT 1
) f ON TRUE;
```

```python
# Airflow DAG skeleton
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime

def build_features(ds, **_): ...
def validate_features(ds, **_): ...
def train(ds, **_): ...

with DAG("ranker_training", start_date=datetime(2026, 1, 1), schedule="@daily",
         catchup=False, default_args={"retries": 2}) as dag:
    a = PythonOperator(task_id="build_features", python_callable=build_features)
    b = PythonOperator(task_id="validate_features", python_callable=validate_features)
    c = PythonOperator(task_id="train", python_callable=train)
    a >> b >> c
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Future leakage | Offline metric too good | `feature_ts` is event time not availability time, or naive latest join | As-of join on availability timestamp |
| Stale online features | Predictions degrade quietly | Materialization job failed | TTLs, freshness metrics per feature group, alerts |
| Backfill divergence | Backfilled values differ from live | Different code or late events | Same code path, event-time replay, compare samples |
| Redefinition drift | Old models break after feature change | In-place edit of a definition | Immutable, versioned features |
| Online store hot key | One entity (a celebrity, a merchant) saturates a shard | Skewed access | Local caching, key splitting, replicas |
| Partial data training | Model trained on half a day | Upstream late, DAG ran anyway | Validation gates, dataset-triggered scheduling |
| Cost explosion | Feature compute bills grow | Unused features computed daily | Feature usage tracking, retire unused |

What breaks first is organizational: no owner for a shared feature, so when its logic changes nobody tells the 12 downstream models.

## 6. Interview Angles

**[Easy] What problem does a feature store solve?**
It removes duplicated feature logic between training and serving, giving one definition computed by shared pipelines, with an offline store for point-in-time training data and an online store for low-latency lookups. Cross-questions to expect: when you do not need one (few models, simple features). Trap: describing it only as a key-value cache.

**[Medium] Explain a point-in-time join and what goes wrong without it.**
For each label at time t, pick the feature value with the latest availability timestamp at or before t. Without it, you join the current value, which includes information from after t: a 30-day purchase count includes purchases following the label event. Offline metrics inflate and the model fails online. Walk the example: labels at 10:00 and 12:00, feature rows at 09:00, 11:00, 13:00 give 2 and 3, not 5. Cross-questions to expect: availability time versus event time, TTL on features. Trap: using the event timestamp of the aggregate window.

**[Hard] Design a backfill for a new streaming feature with 90 days of history without affecting production.**
Express the streaming logic as a windowed batch job over the raw log so the same transformation produces both. Replay in event-time order per day partition, writing idempotent overwrites to the offline store with historical timestamps; throttle with a separate cluster or queue priority; validate by sampling entities and comparing the backfilled value at times when live values exist. Version the feature so models can opt in. Deal with late events using the same watermark as live. Cross-questions to expect: exactly-once, state initialization at window starts, cost. Trap: a one-off script whose logic differs subtly from the stream.

## 7. Takeaways & Connections

- One definition, two stores, as-of joins on availability time.
- Version features; backfills are idempotent and use the production code path.
- Validate raw data, features and training sets; fail loudly.
- Log served features to measure skew directly.

Related: [framework](01-ml-system-design-framework.md), [fraud detection](05-fraud-detection.md), [model serving platform](07-model-serving-platform.md), [message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [caching layer](../../02-building-blocks/02-performance/01-caching-layer.md), [ml feature store architecture](../../../ml/11-production-ml/06-feature-store-architecture.md), [ml data engineering for ML](../../../ml/11-production-ml/05-data-engineering-pipelines.md).
