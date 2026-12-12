---
module: "02 — Data"
topic: "Data Engineering for ML"
subtopic: "Point-in-Time As-Of Joins, Train-Serve Parity, Idempotent Backfills, Watermarks & Late Data, and Feature Store Tradeoffs"
prerequisites:
  - "01-python-data-tooling.md"
  - "03-feature-engineering-and-leakage.md"
difficulty: "intermediate"
tags:
  - "data-engineering"
  - "point-in-time-join"
  - "train-serve-skew"
  - "feature-store"
  - "idempotence"
status: "unread"
---
# Data Engineering for ML

```mermaid
flowchart LR
    RAW["Raw Event Log (event_ts)"] -->|"As-Of Join (event_ts <= label_ts)"| TRAIN["Offline Training Table (Parquet)"]
    RAW -->|"Same Feature Spec"| SERVE["Online Feature Store / Scorer (At Request ts)"]
    TRAIN --> CHECK{"Parity & Point-in-Time Match?"}
    SERVE --> CHECK
    CHECK -->|"No"| SKEW["Offline Win, Production Collapse"]
    CHECK -->|"Yes"| OK["Single Feature Contract"]
```

## 1. The Problem & Intuition

A model that shines on an offline notebook extract and collapses on day one of deployment rarely suffered from a bad optimizer. Far more often, **the training row and the serving row were two different objects**. Training joined a daily warehouse snapshot updated at `18:00` onto a `12:00` prediction event (leaking 6 hours of future behavior), or offline SQL computed an exact 30-day rolling sum while the live microservice approximated it from a stale 6-hour Redis cache.

Data engineering for ML is the contract ensuring that **what the model trains on is bit-for-bit representable at serving time**. Production pipelines, orchestration, storage formats, and feature-store architectures at scale are covered in [Production ML](../11-production-ml/README.md); this lesson locks down the three data-layer invariants that prevent silent offline-to-online failure.

## 2. First-Principles Mechanics

### Three Non-Negotiable Data Contracts

| Invariant | What It Requires | What Violates It |
|---|---|---|
| **Point-in-Time Correctness** | Every feature value on a training row reflects *only* events observable at or before `label_ts` | Joining end-of-day (`18:00`) or overwritten mutable profile tables onto `12:00` labels |
| **Train-Serve Parity** | Offline training and online inference execute the same feature logic, missingness rules, and staleness SLA | Spark/SQL in the warehouse vs. a reimplemented Python/Java helper in the live API |
| **Idempotence** | Re-running a backfill job for partition `ds` produces the exact same rows without duplication | Jobs that `INSERT/APPEND` without deleting or overwriting partition `ds` first |

### Event Time vs. Processing Time & Watermarks

In streaming and incremental batch pipelines, events arrive out of order (mobile offline retries, network delays):
- **Event time** is when the user actually clicked or purchased.
- **Processing time** is when the Kafka consumer or batch ETL ingested the record.
- **Watermarks & bounded lateness:** Always window aggregations by **event time**, never processing time. Define an explicit lateness tolerance (e.g., `watermark = 15 min` for streaming, `T+1` reconciliation partition for late mobile events) so backfills stay deterministic and training data aligns with what online serving actually knew at decision time.

### Batch vs. Streaming & When to Adopt a Feature Store

Batch vs. streaming is strictly a **freshness latency choice**, not a fix for leakage—a streaming Kafka pipeline still leaks if its join window crosses `label_ts`.
- **When you do NOT need a dedicated feature store (Feast / Tecton):** One batch model, one team, features served from a single shared warehouse table or embedded inside a `scikit-learn` `Pipeline` artifact.
- **When a feature store pays for itself:** Multiple models share the same entity aggregations (`user_7d_spend`, `merchant_chargeback_rate`) and require both historical point-in-time training backfills (`ASOF JOIN`) and sub-`10ms` online key-value lookups under a shared feature registry.

## 3. Worked Numerical / Trace Example

Suppose we predict 7-day churn triggered at checkout (`label_ts = 12:00` on `2025-03-10`). The model uses one feature: `orders_last_24h` (strictly prior orders in `(label_ts - 24h, label_ts]`). User `u_42` generates this event log:

| Event ID | `event_ts` | `ingested_ts` (Processing Time) | Amount | Should Count for `12:00` Label? |
|---|---|---|---|---|
| `e1` | `2025-03-09 10:00` | `2025-03-09 10:01` | `\$40` | No (`< 12:00 - 24h`, outside window) |
| `e2` | `2025-03-09 15:00` | `2025-03-09 15:01` | `\$25` | **Yes** (`15:00 <= 12:00` next day) |
| `e3` | `2025-03-10 11:30` | `2025-03-10 11:31` | `\$60` | **Yes** (`11:30 <= 12:00`) |
| `e4` | `2025-03-10 14:00` | `2025-03-10 14:01` | `\$90` | **No** (`14:00 > 12:00`, future relative to label!) |

Compare three pipelines computing `orders_last_24h` for the `12:00` training row:
1. **True Point-in-Time (`ASOF`) Join:** Counts `{e2, e3}` $\implies$ **`2` orders** (`\$85`).
2. **Broken End-of-Day Batch Snapshot (run at `18:00` for `2025-03-10`):** Joins the daily summary `{e2, e3, e4}` onto the `12:00` label $\implies$ **`3` orders** (`\$175`). The training row saw `e4` two hours in the future!
3. **Train-Serve Skew (Online Redis synced every 2 hours at `10:00, 12:00, ...` with 45-min ETL lag):** At `12:00` live inference, `e3` (`11:30`) has not landed in Redis yet, so serving sees `{e2}` $\implies$ **`1` order**. Training saw `3`, ground truth at `12:00` was `2`, and live serving saw `1`—no hyperparameter change can fix a `3x` feature discrepancy.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    user_id: str
    event_ts: int     # Unix seconds when action occurred
    ingested_ts: int  # Unix seconds when pipeline received event


def as_of_event_count(
    events: list[Event],
    user_id: str,
    label_ts: int,
    window_sec: int,
    serving_lag_sec: int = 0,
) -> int:
    """
    Point-in-time feature count over (label_ts - window_sec, label_ts - serving_lag_sec].
    Set serving_lag_sec > 0 if offline training must mirror a known online pipeline delay.
    """
    cutoff = label_ts - serving_lag_sec
    start = label_ts - window_sec
    return sum(
        1
        for ev in events
        if ev.user_id == user_id
        and start < ev.event_ts <= cutoff
        and ev.ingested_ts <= cutoff
    )


if __name__ == "__main__":
    log = [
        Event("u_42", event_ts=100, ingested_ts=101),  # outside 250s window if label=400
        Event("u_42", event_ts=200, ingested_ts=205),  # valid
        Event("u_42", event_ts=380, ingested_ts=385),  # valid if lag=0, missed if lag=30s
        Event("u_42", event_ts=500, ingested_ts=501),  # future relative to label_ts=400
    ]
    print("Exact as-of count:", as_of_event_count(log, "u_42", label_ts=400, window_sec=250))
    print(
        "Parity-aligned (30s lag):",
        as_of_event_count(log, "u_42", label_ts=400, window_sec=250, serving_lag_sec=30),
    )
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **End-of-day snapshot join** | Offline AUC jumps `0.05`–`0.15`, online lift is zero | Daily aggregate computed at `18:00` joined onto `12:00` labels | Enforce `ASOF` join on `event_ts <= label_ts` |
| **Mutable dimension table overwrite** | Historical backfills change past training labels/features | Joining current `users.credit_tier` (SCD Type 1) onto last year's events | Version dimension tables (SCD Type 2 `valid_from` / `valid_to`) |
| **Batch-vs-stream skew** | Same `user_id` gets different feature values offline vs online | Two separate codebases (warehouse SQL vs serving microservice) | Single shared feature definition or log-and-wait feature capture |
| **Non-idempotent backfill** | Retrying a failed Airflow task doubles feature counts | Job runs `INSERT INTO` / `APPEND` instead of partition overwrite | Write with `INSERT OVERWRITE` / atomic partition replacement keyed by `ds` |
| **Processing-time windowing** | Replay backfills emit wildly different features than live traffic | Window grouped by `ingested_ts` instead of `event_ts` | Always group by `event_ts` with explicit bounded lateness |

**What breaks first in practice:** **Mutable dimension tables (SCD Type 1)** and **non-idempotent retries**. Everything works on day 1 when the warehouse has one month of data; three months later, a user upgrades their plan or a backfill reruns, silently rewriting historical training features and breaking reproducibility. Check [Production ML](../11-production-ml/README.md) for feature-store architectures, orchestration DAGs, and automated drift/parity checks.

## 6. Interview Angles

### [Easy] Why can a model with clean CV scores and zero label-column bugs still fail immediately upon deployment?
- **Answer:** Offline training and online serving may compute different feature vectors for the exact same entity at the exact same timestamp (**train-serve skew**), or training may have pulled features via a non-causal join (**future/point-in-time leakage**). Verifying `event_ts <= label_ts` and logging live inference feature vectors to compare against offline feature tables for identical `(entity_id, ts)` keys is the first diagnostic step.
- **Cross-questions to expect:**
  - *What is the simplest way to guarantee zero train-serve skew for row-level transforms?* → Bundle all stateless and fitted transforms inside a serialized `Pipeline` (`ColumnTransformer`), and for stateful aggregations, log live serving features directly at request time to build future training sets (*log-and-wait*).
  - *How do you catch skew within hours of deploy?* → Run shadow mode and compute per-feature PSI/KS and exact-row diff between live logged features and offline warehouse recomputation.
- **Trap:** Blaming covariate shift or model architecture before proving that the training vector could actually have been constructed at inference time.

### [Medium] Explain the difference between event time and processing time, and walk through how a daily batch snapshot leaks into an intraday prediction.
- **Answer:** **Event time** is when an action occurred (`order_created_at`); **processing time** is when the ETL job or stream ingested it. If a prediction triggers at `12:00` and a batch feature job runs once per day at `18:00` summarizing `date = today`, joining that daily table onto `12:00` labels injects events from `12:00–18:00` into the training features—leakage that never exists at live `12:00` inference. Fix it with a point-in-time `ASOF` join (`event_ts <= label_ts`, and `ingested_ts <= label_ts` if online serving only sees ingested records).
- **Cross-questions to expect:**
  - *What if a mobile app queues offline events and uploads them 3 hours late?* → Online serving cannot see events before `ingested_ts`, so offline training must filter on `ingested_ts <= label_ts` (or use log-and-wait snapshots) rather than pretending late events were visible at `12:00`.
  - *Why does SCD Type 2 matter for user profile tables?* → If `user_country` or `subscription_tier` overwrites in place, joining historical transactions onto the current table leaks future user upgrades backward in time.
- **Trap:** Assuming `WHERE event_date < label_date` solves all leakage—strictly yesterday (`<`) drops legitimate same-day morning events (`08:00` before `12:00`), creating train-serve skew in the opposite direction if online serving includes today's streaming counts!

### [Hard] When is a dedicated online+offline feature store (like Feast or Tecton) over-engineering, and when does it become mandatory?
- **Answer:** A feature store adds operational cost (dual storage sync, Redis/DynamoDB infrastructure, ingestion pipelines, schema governance). It is **over-engineering** for a single team running one batch scoring job or a single model whose features are already row-local or queried from one warehouse table. It becomes **high-leverage / mandatory** when (1) multiple models across teams share entity aggregations (`user_30d_gmv`, `driver_accept_rate`), (2) real-time inference requires `<10`–`20ms` point lookups of sliding streaming windows that cannot run SQL joins on the fly, and (3) you need guaranteed point-in-time `ASOF` historical retrieval matching those exact online definitions.
- **Cross-questions to expect:**
  - *If you skip a feature store, how do you still avoid train-serve skew on streaming features?* → Use **log-and-wait**: when the live scorer queries Redis/streams at inference time, emit the exact feature snapshot `(request_id, ts, feature_vector)` to Kafka/S3, and join delayed ground-truth labels onto those logged snapshots for retraining.
  - *How do you keep a feature backfill idempotent when re-running a failed day?* → Key every write by `(entity_id, feature_ts)` or partition `ds` and overwrite partitions atomically (`INSERT OVERWRITE` / staging swap) rather than appending.
- **Trap:** Treating a feature store as an automated ML silver bullet—a poorly defined feature without `event_ts` discipline will still leak inside a feature store.

## 7. Takeaways & Connections

- **Point-in-time correctness comes first:** Every training join must satisfy `event_ts <= label_ts` (and preserve historical dimension snapshots via SCD Type 2).
- **One contract, two paths:** Align offline batch/backfill definitions (including known serving lag) with online inference—or capture serving snapshots directly via log-and-wait.
- **Idempotence protects reproducibility:** Partition overwrites ensure retries and late-data backfills never double-count aggregates.
- **Next:** Move into [Classical Machine Learning](../03-classical-ml/README.md) to model the clean feature matrices built in this module.
- **Related:** [Production ML](../11-production-ml/README.md) covers orchestration, streaming ML, drift monitoring, and feature-store infrastructure at scale; [Feature Engineering & Leakage](03-feature-engineering-and-leakage.md) covers causal lag and OOF encoding mechanics.
