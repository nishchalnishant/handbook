---
module: "17 — MLOps"
topic: "Data and Feature Management"
subtopic: "DVC/Iceberg data versioning, offline vs online feature stores, training-serving skew, point-in-time joins, label leakage"
prerequisites: ["02_ml-lifecycle-and-artifacts.md"]
difficulty: "intermediate"
tags: ["mlops", "dvc", "feature-store", "feast", "training-serving-skew", "label-leakage"]
status: "unread"
---

# 03 — Data and Feature Management

Nearly every mysterious production ML failure — models that hit `99%` AUC in validation and collapse to random guessing in production — traces back to one layer: how datasets are versioned and how features are computed between training and serving.

```mermaid
flowchart LR
    RAW["Raw Event Stream / Warehouse"] --> PREP["Single Feature Definition (Feast / Spark / SQL)"]
    PREP -->|"batch backfill"| OFF["Offline Store (S3 Parquet / BigQuery)"]
    PREP -->|"streaming / scheduled sync"| ON["Online Store (Redis / DynamoDB, <10 ms)"]
    OFF -->|"point-in-time join"| TRAIN["Training Job"]
    ON -->|"low-latency entity lookup"| SERVE["Online Inference API"]
```

## 1. The Problem & Intuition

Two real production catastrophes explain why specialized data and feature infrastructure exists:

1. **You cannot put a 400 GB Parquet dataset in Git**, yet without immutable data pointers you cannot know what trained yesterday's model.
2. **Duplicate feature code drifts silently:** A data scientist computes `avg_order_30d` in pandas (`inclusive` window, UTC midnight truncation, NaNs filled with median) while a backend Java service reimplements it in SQL/Java (`sliding 720h`, local timezone, NaNs dropped). Neither service throws an error, yet the model receives systematically skewed numbers in production.

## 2. First-Principles Mechanics

### Data Versioning: DVC vs. Lakehouse Table Snapshots

- **DVC (Data Version Control):** Stores lightweight `.dvc` hash pointers inside Git while pushing multi-GB blobs to S3/GCS/Azure Blob. `git checkout <sha> && dvc pull` reconstructs the exact workspace dataset. Ideal for file/image datasets and mid-sized tabular files.
- **Delta Lake / Apache Iceberg:** Cloud-native transaction logs directly on object storage supporting ACID commits and **time-travel queries** (`VERSION AS OF 42`), eliminating pointer files when data already lives in analytical warehouses/lakehouses.

### Feature Store Dual-Storage Architecture

A feature store (e.g., **Feast**, **Tecton**) separates **definition** (written once) from **storage engines** optimized for radically different I/O patterns:

| Store Tier | Storage Engine Examples | Access Pattern | Latency Target | Primary Consumer |
|---|---|---|---|---|
| **Offline Store** | S3 Parquet, BigQuery, Snowflake | Full column scans over millions of historical rows | Minutes | Model training & batch scoring |
| **Online Store** | Redis, DynamoDB, Cloud Bigtable | Single-entity key lookup (`customer_id=8412`) | `<10 ms` p99 | Real-time inference microservices |

### Training-Serving Skew, Point-in-Time Joins, and Label Leakage

- **Training-Serving Skew:** Any divergence between feature distributions/transformations seen at training time versus live inference. Causes include reimplementing feature math in two languages, stale online-store materialization jobs, or timezone/null-handling mismatches.
- **Label Leakage:** When a training feature carries future knowledge unavailable when the real prediction occurs (e.g., training loan approval with `loan_disbursement_date`, which is `NULL` on every unapproved live application).
- **Point-in-Time Join (Time-Travel Correctness):** When assembling training rows for an event at timestamp $t_i$, the join must strictly look up feature values as of $t \le t_i$ — never today's cumulative aggregates. Feast executes point-in-time joins natively to block future leakage.

## 3. Worked Numerical / Trace Example

Trace a subtle **point-in-time leakage bug** for customer `C-902`:
- `2026-01-10`: Customer places transaction `T1` (`amount = $120`). Prior chargeback count as of `2026-01-10` = **`0`**. Label later recorded on `2026-01-25`: `fraud = 1`.
- `2026-03-01`: Offline pipeline builds a training table via naive `SELECT t.*, c.total_chargebacks FROM transactions t JOIN customers c ON t.cust_id = c.cust_id`. Because `customers.total_chargebacks` is now **`1`** (from `T1` itself!), the training row for `T1` carries `total_chargebacks = 1`.
- **Result:** The model learns `"total_chargebacks >= 1 => fraud"`, scoring `0.99` offline validation accuracy. When a new fraudster submits `T_new` live on `2026-03-02`, their `total_chargebacks` in Redis is **`0`** — so the model passes the fraudster with probability `0.02`. Replacing that naive join with `ASOF / point-in-time join (c.updated_at <= t.created_at)` immediately exposes the mistake before training even finishes.

## 4. Minimal Code / Config Pattern

Defining a reproducible FeatureView in Feast so one SQL/Parquet source feeds both offline training retrieval and low-latency online inference (`ast.parse`-clean conceptually; check Feast config structure):

```python
from datetime import timedelta
from feast import Entity, FeatureView, Field, FileSource
from feast.types import Float32, Int64

customer = Entity(name="customer", join_keys=["customer_id"])

# Historical batch source; shared schema materialized into online Redis
tx_stats_source = FileSource(
    name="customer_tx_stats",
    path="s3://ml-features/customer_tx_stats.parquet",
    timestamp_field="event_timestamp",
)

customer_stats_fv = FeatureView(
    name="customer_30d_stats",
    entities=[customer],
    ttl=timedelta(days=30),
    schema=[
        Field(name="tickets_30d", dtype=Int64),
        Field(name="avg_spend_30d", dtype=Float32),
    ],
    online=True,
    source=tx_stats_source,
)
```

DVC workflow CLI:

```bash
dvc add data/training_set.parquet
git add data/training_set.parquet.dvc .gitignore
git commit -m "Pin immutable snapshot of Q1 training dataset"
dvc push
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Materialization lag** | Model reacts hours late to fresh user activity | Scheduled batch sync into Redis lags behind live events | Move hot features to streaming ingestion or alert on materialization freshness SLO |
| **NaN vs zero coercion skew** | Systematic bias toward one prediction class in prod | Pandas `fillna(-1)` during training vs protobuf `0` default at serving | Enforce shared transformer / Feast spec + schema contract tests |
| **Broken `.dvc` remote sync** | CI fails with `missing cache files` on checkout | Engineer committed `.dvc` pointer without running `dvc push` | Gate PR merge in CI on `dvc status -r origin` verification |
| **Lookahead aggregate join** | Suspiciously high offline AUC (`>0.98`) followed by prod flop | Non-temporal SQL join pulls future entity state | Mandatory `event_timestamp` column + point-in-time `get_historical_features()` |

*What breaks first in practice:* Freshness lag between the offline feature backfill and online store materialization — an online pipeline stops syncing silently over a weekend, feeding 72-hour-old counters to fraud or recommendation endpoints.

## 6. Interview Angles

- **[Easy]** Why do teams use DVC instead of Git LFS or committing datasets straight into Git?
  - *Answer:* Git hashes full blobs into `.git/objects/`, bloating clones forever even after deletion. DVC decouples lightweight content-addressed `.dvc` pointers in Git from bulk storage in existing cloud buckets (S3/GCS/Azure) and integrates cleanly with pipeline DAG caching.
- **[Medium]** Why does a Feature Store maintain both an offline store and an online store instead of one database?
  - *Answer:* Training reads billions of historical rows sequentially across entities (columnar Parquet/BigQuery throughput), whereas real-time serving looks up one entity's latest feature vector in `<10 ms` (key-value Redis/DynamoDB). Trying to do analytical backfills on Redis or 5 ms point queries on BigQuery breaks cost or latency budgets.
- **[Hard]** A churn model's validation ROC-AUC jumped from `0.81` to `0.97` after adding one new column `account_status_updated_at`. Walk through what happened and how to prevent it platform-wide.
  - *Answer:* Classic **label leakage**: `account_status_updated_at` only updates when an account closes/churns, leaking future target information into historical training rows. Fix by inspecting permutation importance + temporal correlations, enforcing point-in-time joins (`feature_ts < prediction_ts`), and blocking PRs that join un-timestamped mutable dimension tables.
- **Cross-questions to expect:** How do you detect online feature freshness SLO violations? How would you handle a feature (`rolling 5-minute click count`) that must update faster than hourly Spark batches?
- **Trap:** Assuming a Feature Store automatically eliminates training-serving skew when raw events are still transformed differently in a serving microservice before calling `get_online_features()`.

## 7. Takeaways & Connections

- Pin data like code: use DVC pointers or Iceberg/Delta snapshots so any model build can be replayed identically.
- Share one canonical feature computation path across **Offline Store** (batch training) and **Online Store** (sub-10 ms inference).
- **Next:** Move to [04 — Experiment Tracking & Model Registry](04_experiment-tracking-and-registry.md) to track runs and promote artifacts safely.
