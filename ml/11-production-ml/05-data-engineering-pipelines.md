---
module: "11 — Production ML"
topic: "Data Engineering Pipelines for ML"
subtopic: "Point-in-Time Joins, SCD Type 2, Idempotent Backfills, Schema Contracts, and Parquet/Iceberg Partitioning"
prerequisites: ["01-mlops-lifecycle-and-monitoring.md", "../02-data/07-data-engineering.md"]
difficulty: "intermediate"
tags: ["data-engineering", "point-in-time", "scd-type-2", "idempotency", "backfill", "iceberg", "delta-lake", "parquet", "data-contracts"]
status: "unread"
---
# Data Engineering Pipelines for ML

```mermaid
flowchart LR
    RAW["Immutable Bronze Logs (Avro / Raw Parquet)"] --> CONTRACT["Schema & Data Contract Gate (Great Expectations / Deequ)"]
    CONTRACT -->|"Pass"| SILVER["Silver Layer (SCD Type 2 + Iceberg / Delta ACID)"]
    CONTRACT -->|"Fail"| HALT["Block Pipeline & Page Producer"]
    SILVER --> GOLD["Gold Feature Tables (Date-Partitioned + Zstd)"]
    GOLD --> PIT["Point-in-Time AS OF Join (feature_ts <= label_ts)"]
    PIT --> TRAIN["Reproducible Training Snapshot"]
```

## 1. The Problem & Intuition

Most production ML disasters are data engineering failures disguised as modeling bugs. Three silent defects recur across teams:
1. **Mutable dimension tables (SCD Type 1):** A user upgrades from `free` to `enterprise` in March. An `UPDATE` in Postgres overwrites their January row, so when you build a training set in April, January churn labels magically see `enterprise`—leaking future information and corrupting historical reproducibility.
2. **Non-idempotent retries & leaky backfills:** An Airflow backfill task fails halfway through writing `2026-01-15` and retries with `APPEND`, duplicating half a day's rows; or a 2-year feature backfill filters `txn_date <= target_date` against *today's* mutable snapshot rather than the bitemporal state that existed on `target_date`.
3. **Unpartitioned scans & silent schema drift:** Scanning 3 years of unpartitioned CSV/JSON costs $100\times$ more than reading one Zstd-compressed Parquet/Iceberg partition, while an upstream rename (`amount_cents` $\to$ `amount_usd`) passes silently as nulls until model precision collapses.

**The core insight:** reliable ML data pipelines enforce **immutability and time-travel** (Medallion Bronze $\to$ Silver $\to$ Gold + SCD Type 2 + Iceberg/Delta Lake), **partition-scoped idempotency** (delete-then-insert / atomic `MERGE`), **sorted point-in-time joins**, and **producer-enforced data contracts**.

---

## 2. First-Principles Mechanics

### SCD Type 1 vs. SCD Type 2 & Point-in-Time Joins

- **SCD Type 1 (Overwrite):** Mutates dimension attributes in place (`tier = 'enterprise'`). Fast for operational OLTP, **fatal for ML training** because historical entity states are erased.
- **SCD Type 2 (Valid-Time Versioning):** Every attribute change closes the previous record (`valid_to = change_ts`, `is_current = false`) and appends a new row (`valid_from = change_ts`, `valid_to = '9999-12-31'`). Point-in-time training joins look up the row where `valid_from <= label_ts < valid_to`, guaranteeing zero future leakage.
- **Point-in-Time (`AS OF`) Join Complexity:** Naive nested filtering over $N$ labels and $M$ feature snapshots runs in $O(N \cdot M)$. Sorting both tables by `(entity_id, timestamp)` reduces the join to a single **$O(N + M)$ merge scan** (after $O(N \log N + M \log M)$ sort, or $O(N \log M)$ via partition-pruned binary search / DuckDB `ASOF JOIN` / Spark sorted merge).

### Idempotent Backfills & Bitemporal Leakage

Every batch ETL task must be **idempotent**: running it 1 time or 5 times yields the exact same output table with zero duplicates.
- **Never blind `APPEND`:** Use **partition-scoped overwrite** (`replaceWhere` / `INSERT OVERWRITE PARTITION` / atomic `MERGE`) inside ACID lakehouse tables (Delta Lake / Iceberg) so a mid-run retry atomically replaces partial writes without exposing half-written partitions to readers.
- **Lambda vs. Kappa Replay:** *Lambda* maintains separate Spark batch and Flink streaming codebases (historically prone to subtle window/null skew); *Kappa* replays Kafka logs through one Flink codebase. Even Kappa teams run batch Iceberg/Spark backfills when Kafka retention expires or late financial amendments arrive beyond watermarks.
- **Bitemporal Caution:** Tracking only `event_time` still leaks if upstream systems *revise* past rows later (`updated_at` / `system_time`). High-rigor financial/credit backfills filter on both `event_time <= T` and `system_time <= T` (Iceberg snapshots / bitemporal logs).

### Storage Formats, Partitioning & Lakehouse Engines

| Layer / Choice | Mechanism & Numbers | When to Prefer |
|---|---|---|
| **Parquet + Zstd vs. CSV** | Columnar layout + dictionary/RLE + Zstd compresses 48 GB CSV $\to$ ~5 GB (~$10\times$ smaller) | Default for all analytical feature tables & training lakes; use **Avro** for Kafka wire schemas and **Arrow** for zero-copy Spark $\leftrightarrow$ Python IPC |
| **Partition Pruning vs. Predicate Pushdown** | Partitioning (`event_date=YYYY-MM-DD/`) skips whole directories; Parquet row-group min/max stats skip blocks inside files | Always filter on raw partition columns—never wrap them in `YEAR(ts)` UDFs that silently disable pruning |
| **Apache Iceberg vs. Delta Lake** | Both add ACID snapshots + time travel over Parquet; Iceberg adds **hidden partitioning** (evolve partition granularity without full table rewrite) + multi-engine parity (Trino, Spark, Flink, Snowflake) | **Iceberg** for multi-engine lakes & evolving schemas; **Delta Lake** for Databricks-centric stacks needing Z-ordering |

### Schema Validation & Data Contracts

Schema validation (Great Expectations / Spark-native Deequ) checks null rates, types, value ranges, and row-count z-scores ($\pm 3\sigma$) *before* Silver/Gold promotion. **Data contracts** (versioned YAML in Git) bind producer teams to explicit SLAs (`freshness < 60 min`, `null_rate < 5%`, `unique(user_id)`), breaking CI/CD on breaking renames rather than letting silent nulls hit training.

---

## 3. Worked Numerical / Trace Example

Suppose we construct a training row for user `u_42` whose loan outcome label occurred at **`label_ts = 2026-03-10 12:00`**. The SCD Type 2 `user_plan_history` table holds three historical states for `u_42`:

| `user_id` | `plan_tier` | `monthly_limit` | `valid_from` | `valid_to` |
|---|---|---|---|---|
| `u_42` | `basic` | 1,000 | `2026-01-01 00:00` | `2026-03-01 09:00` |
| `u_42` | `pro` | 5,000 | `2026-03-01 09:00` | `2026-03-20 14:30` |
| `u_42` | `enterprise` | 25,000 | `2026-03-20 14:30` | `9999-12-31 23:59` |

- **SCD Type 1 Bug (or naive `JOIN ON user_id WHERE is_current = true`):** Returns `enterprise` (`25,000`), even though on March 10 the user was on `pro` (`5,000`). If enterprise upgrades correlate with non-default survival, offline AUC inflates artificially and collapses in live scoring where new applicants do not yet have future upgrades.
- **SCD Type 2 Point-in-Time Join (`valid_from <= label_ts < valid_to`):** Only row 2 (`2026-03-01 09:00 <= 2026-03-10 12:00 < 2026-03-20 14:30`) matches, returning `pro` (`5,000`)—bit-exact with what online serving would have seen at decision time!

**Partition Pruning Scan Cost Check:**
Scanning 3 years ($1{,}095$ daily partitions $\times 10\text{ GB/day} = 10.95\text{ TB}$) at USD 5/TB scanned costs **USD 54.75** per query. Adding a single partition-pruned filter (`WHERE event_date BETWEEN '2026-03-01' AND '2026-03-10'`) reads $100\text{ GB}$ (**USD 0.50**)—a **$109.5\times$ cost and I/O reduction**.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class SCD2Record:
    entity_id: str
    valid_from: int   # epoch seconds
    valid_to: int     # epoch seconds (exclusive; far future for active row)
    value: str


def point_in_time_scd2_lookup(
    history: List[SCD2Record],
    queries: List[Tuple[str, int]],
) -> List[Optional[str]]:
    """O((H + Q) log H) point-in-time AS-OF join over SCD Type 2 history."""
    by_entity: Dict[str, List[SCD2Record]] = {}
    for rec in history:
        by_entity.setdefault(rec.entity_id, []).append(rec)

    index_starts: Dict[str, List[int]] = {}
    for eid, recs in by_entity.items():
        recs.sort(key=lambda r: r.valid_from)
        index_starts[eid] = [r.valid_from for r in recs]

    results: List[Optional[str]] = []
    for eid, label_ts in queries:
        recs = by_entity.get(eid)
        if not recs:
            results.append(None)
            continue
        pos = bisect_right(index_starts[eid], label_ts) - 1
        if pos >= 0 and recs[pos].valid_from <= label_ts < recs[pos].valid_to:
            results.append(recs[pos].value)
        else:
            results.append(None)
    return results


class IdempotentPartitionSink:
    """Simulates atomic partition-scoped overwrite (delete-then-insert) for safe retries."""

    def __init__(self) -> None:
        self.partitions: Dict[str, List[dict]] = {}

    def write_partition(self, partition_date: str, rows: List[dict]) -> None:
        # Stage rows first; atomic swap prevents partial read or duplicate append on retry
        staged = [dict(r, partition_date=partition_date) for r in rows]
        self.partitions[partition_date] = staged


def validate_contract(rows: List[dict], required_cols: tuple[str, ...], max_null_rate: float = 0.05) -> None:
    """Enforce basic producer data contract before Silver/Gold materialization."""
    if not rows:
        raise ValueError("Contract violation: empty partition")
    n = float(len(rows))
    for col in required_cols:
        if any(col not in r for r in rows):
            raise ValueError(f"Contract violation: missing required column '{col}'")
        nulls = sum(1 for r in rows if r[col] is None)
        if (nulls / n) > max_null_rate:
            raise ValueError(f"Contract violation: null_rate={nulls / n:.2%} > {max_null_rate:.2%} on '{col}'")


if __name__ == "__main__":
    scd2 = [
        SCD2Record("u_42", 100, 200, "basic"),
        SCD2Record("u_42", 200, 300, "pro"),
        SCD2Record("u_42", 300, 10**12, "enterprise"),
    ]
    print("AS-OF lookup @ 250:", point_in_time_scd2_lookup(scd2, [("u_42", 250), ("u_42", 50)]))

    sink = IdempotentPartitionSink()
    batch = [{"user_id": "u_42", "spend": 42.0}]
    validate_contract(batch, ("user_id", "spend"))
    sink.write_partition("2026-03-10", batch)
    sink.write_partition("2026-03-10", batch)  # Retry produces identical state, zero duplicates
    print("Partition rows after retry:", len(sink.partitions["2026-03-10"]))
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **SCD Type 1 overwrite leakage** | Historical retrain achieves higher AUC than original run, fails live | Mutable dimension tables (`UPDATE`) overwrote past user attributes | Store dimensions as **SCD Type 2** (`valid_from`, `valid_to`) and join `AS OF label_ts` |
| **Non-idempotent Airflow retry** | Daily feature row count doubles after transient task retry | Pipeline used `mode("append")` instead of partition-scoped overwrite | Write to staging path and atomically overwrite target partition (`replaceWhere` / `MERGE`) |
| **Disabled partition pruning** | Query scans 10 TB even with a date filter in `WHERE` | Filter wraps partition column in UDF (`DATE(event_ts) = ...`) | Filter directly on raw partition column (`event_date = '2026-03-10'`) |
| **Bitemporal amendment leak** | Backfill passes `txn_date <= target_date`, still leaks future info | Source records were amended days/months after `txn_date` in today's snapshot | Query Iceberg/Delta time-travel snapshots or bitemporal `system_time <= target_date` |
| **Spark executor straggler skew** | 199 Spark tasks finish in 20 s; 1 task runs 4 hours and OOMs | One hot `user_id` or `null` key concentrates millions of rows on one partition | Filter/salt skewed keys (`key + "_" + rand % k`) or enable Spark AQE skew-join |

**What breaks first in practice:** **backfill-to-serving divergence and unvalidated upstream schema changes.** Even when a 2-year batch backfill uses strict point-in-time joins, subtle differences in null handling, timezone boundaries (UTC vs. local), or window boundaries compared to the live Flink streaming job create systematic train-serve skew across every backfilled feature unless verified by parity tests.

---

## 6. Interview Angles

### [Easy] Compare partition pruning vs. Parquet predicate pushdown, and explain why a `WHERE YEAR(event_date) = 2026` query scans 100x too much data.
**Partition pruning** operates at the directory/metadata level (Iceberg manifests or Hive-style `event_date=2026-03-10/` paths), skipping entire file listings without opening any Parquet files. **Predicate pushdown** operates inside a file using Parquet footer min/max statistics per row-group to skip irrelevant blocks. Wrapping a partition column in a non-sargable function (`YEAR(event_date) = 2026`) prevents the query planner from mapping the expression to partition keys, forcing a full table scan. Always filter on raw partition columns (`event_date >= '2026-01-01'`).

**Cross-questions to expect:**
- *Why use Zstd compression over Snappy for ML feature lakes?* — Snappy optimizes ultra-fast CPU decompression, whereas Zstd achieves ~30–50% smaller files at comparable read speed—cutting S3/GCS scan I/O and storage spend significantly.
- *When do you choose Apache Iceberg over Delta Lake?* — Choose Iceberg for multi-engine environments (Trino + Spark + Flink) or tables whose partitioning scheme evolves over time (hidden partitioning avoids costly table rewrites).

**Trap:** Assuming Parquet automatically skips data regardless of how the SQL `WHERE` predicate is written.

### [Medium] Your Airflow daily feature pipeline failed halfway through writing `2026-03-10` and automatically retried, leaving duplicate rows. How do you make ML ETL pipelines strictly idempotent?
Replace blind `APPEND` writes with **atomic partition-scoped overwrite**: write task output to an isolated staging prefix (or use Iceberg/Delta Lake ACID transactions via `replaceWhere="event_date = '2026-03-10'"` or `MERGE`), so a retry cleanly replaces the exact partition rather than stacking duplicates. Using Iceberg/Delta commits also guarantees **reader isolation**: downstream training jobs never read a half-written partition mid-job.

**Cross-questions to expect:**
- *What if a feature is a 30-day rolling aggregate—can you overwrite only today's partition cleanly?* — Yes, partition the *output* feature table by `feature_date = '2026-03-10'` while reading `[feature_date - 29d, feature_date]` from immutable Bronze/Silver inputs; each daily run atomically overwrites only its own `feature_date` partition.
- *How do you validate that a backfill didn't introduce off-by-one window leakage?* — Sample edge cases deliberately (user's very first day, DST transition days, zero-event days, boundary timestamps at `23:59:59`) and reconcile against raw events—uniform random sampling misses boundary bugs.

**Trap:** Relying on Airflow retry limits or `DELETE` followed by non-transactional `INSERT` (which leaves a race window where readers see empty partitions).

### [Hard] You need to backfill 2 years of a new user-risk feature for model retraining, but the source table has late-arriving corrections and mutable user tiers. Walk through every leakage and parity risk.
Three distinct leakage/skew traps arise:
1. **Mutable dimension leakage (SCD Type 1):** Joining today's `users` table leaks future tier/KYC upgrades back into 2024 labels. Fix: join against **SCD Type 2** history (`valid_from <= label_ts < valid_to`).
2. **Bitemporal amendment leakage:** Even filtering `txn_date <= target_date` on today's transaction table leaks post-hoc chargeback/refund edits made months later. Fix: query **Iceberg/Delta time-travel snapshots** (or bitemporal `system_time <= target_date`) representing what was actually known on `target_date`.
3. **Batch-backfill vs. streaming-serving skew:** If live production computes this feature in Flink while Spark SQL backfills the 2 years, align window inclusiveness (`[t - 30d, t)` vs. `<=`), timezone (strict UTC), null defaults, and run KS/mean parity checks on recent overlapping days before training.

**Cross-questions to expect:**
- *Why not just wait 6 months and train purely on logged online serving snapshots?* — Collecting 6–24 months of logs delays product launch unacceptably; disciplined point-in-time backfills unlock historical training today, after which live feature logging takes over.
- *How do you make a 2-year daily backfill fast and cheap?* — Compute daily intermediate aggregates once (Silver layer) instead of rescanning 30 days of raw logs per target day, and run on spot Spark executors with partition-level checkpointing.

**Trap:** Thinking `WHERE transaction_date <= label_date` makes a backfill leak-free when dimension tables and amended records are mutable.

---

## 7. Takeaways & Connections

- **Preserve history structurally:** Use Medallion immutability (Bronze/Silver/Gold) and **SCD Type 2** (`valid_from`, `valid_to`) for every ML-consumed dimension table.
- **Make retries boring:** Enforce atomic partition-scoped overwrites (`replaceWhere` / `MERGE`) inside Iceberg or Delta Lake so retries never duplicate data.
- **Enforce data contracts upstream:** Validate schema, null rates, and freshness before Silver/Gold writes rather than debugging silent model decay weeks later.
- **Next lesson:** [06 — Feature Store Architecture](06-feature-store-architecture.md) shows how feature registries, online/offline stores, and streaming materialization turn these data primitives into shared sub-10 ms ML infrastructure.
