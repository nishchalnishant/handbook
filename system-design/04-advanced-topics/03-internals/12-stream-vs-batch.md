---
module: "System Design / Advanced Topics"
topic: "Stream vs Batch Processing"
subtopic: "Spark batch, Flink streaming, micro-batch, windows, watermarks, Lambda vs Kappa"
prerequisites: ["03-kafka-internals.md", "../01-distributed-architecture/05-stream-processing.md"]
difficulty: "intermediate"
tags: ["stream-processing", "batch-processing", "flink", "spark", "watermarks", "windowing", "kappa"]
status: "unread"
---

# Stream vs Batch Processing

```mermaid
flowchart LR
    E["Events (Kafka)"] --> ST["Stream job (Flink, ms to s)"]
    E --> MB["Micro-batch (Spark SS, s to min)"]
    E --> L["Data lake (S3)"] --> B["Batch job (Spark, min to hours)"]
    ST --> O["Serving / dashboards"]
    MB --> O
    B --> O
```

## 1. The Problem & Intuition

Kafka gave us a durable, replayable log of events; the next question is what computes over it. A nightly job that computes revenue is simple, cheap, and correct, because it sees the whole day. But fraud scoring after the money has moved is useless, and a dashboard that updates tomorrow is not a dashboard. The question is how stale an answer may be, and what you give up to make it fresher.

Batch works on a bounded dataset: read everything, compute, write, exit. Stream works on an unbounded sequence that never finishes, so it must keep state, decide when a time window is "done" while events may still be in flight, and survive crashes without double counting. Fresher results therefore cost more complexity (state, watermarks, late data) and more money (a cluster running 24/7). Micro-batch sits between them: batch efficiency in small slices.

## 2. First-Principles Mechanics

### Three execution models

| Property | Batch (Spark) | Micro-batch (Spark Structured Streaming) | Stream (Flink) |
|---|---|---|---|
| Data | Bounded, complete | Unbounded, sliced by trigger | Unbounded, event at a time |
| Latency | Minutes to hours | Seconds to low minutes (trigger interval) | Milliseconds to seconds |
| Throughput | Very high, petabytes/hour with enough nodes | Very high | High, limited by state overhead |
| Fault tolerance | Rerun failed task/stage, idempotent writes | Checkpoint plus replay | Checkpoint state, replay from broker offset |
| Complexity | Low | Medium (same API as batch) | High (windows, watermarks, state eviction) |
| Cost | Pay for run time | Cluster up continuously | Cluster up 24/7 |

Spark's driver splits the DAG into tasks run on executors; the **shuffle** between stages (`groupBy`, joins) is the usual bottleneck. Flink runs a long-lived job graph, with each operator holding keyed state in a local store (RocksDB) that is checkpointed periodically to durable storage (S3/HDFS). Checkpoints use barriers (the Chandy-Lamport idea): the job manager injects a barrier marker into every source, each operator snapshots its state when barriers from all its inputs arrive and forwards the barrier, and the checkpoint completes once every operator has acknowledged. No pause of the whole job is needed, but slow barriers (backpressure) make checkpoints slow, and unaligned checkpoints trade larger snapshots for faster completion under backpressure. A **savepoint** is a manually triggered, portable checkpoint used for upgrades and rescaling. On failure the job restores the last checkpoint and rewinds source offsets, replaying the gap. Details of state backends are in [stream processing](../01-distributed-architecture/05-stream-processing.md), and the log itself in [Kafka internals](03-kafka-internals.md). Spark Structured Streaming has a practical trigger floor around 100ms (its experimental continuous mode goes lower with fewer features); sub-500ms decisions such as payment fraud favor Flink. The practical choice: if you already run Spark for batch, the same DataFrame code, one team and one cluster tilt toward Spark Structured Streaming for freshness of seconds to minutes. Pick Flink for low latency, large keyed state, complex event processing, or rich timers.

### Exactly-once is a property of the pipeline, not the engine

Checkpoints give exactly-once *state*: after a crash each event affects operator state once. Side effects outside the engine can still repeat, because events between the last checkpoint and the crash get replayed and may already have been written. The sink decides what happens:

- **Idempotent sink**: writes are keyed upserts (`INSERT ... ON CONFLICT DO UPDATE`, Cassandra, Elasticsearch with a deterministic `_id`, a Parquet partition overwrite). Replays overwrite with identical data. Simplest and most portable.
- **Transactional sink with two-phase commit**: Flink's `TwoPhaseCommitSinkFunction` (Kafka sink with transactions, file sinks) pre-commits data on checkpoint barrier and commits only when the checkpoint is globally complete. Output is invisible to `read_committed` consumers until then, so end-to-end latency is bounded below by the checkpoint interval.
- **Batch-id dedup**: Spark's `foreachBatch` hands you a `batchId` that is stable across retries; record it with the write (in the same transaction) and skip batches you have already applied.
- **Kafka producer idempotence and transactions**: de-duplicate retries per producer session and atomically commit output records plus consumed offsets, which is the read-process-write loop of [Kafka internals](03-kafka-internals.md).

### Reprocessing and backfill

Code bugs and new metrics both force you to recompute history. Lambda keeps a batch layer for this: rerun the batch job over the lake and swap the serving view, but the logic exists twice and the two outputs drift (different rounding, different late-data rules). Kappa uses the log as the system of record: start a second copy of the new job version from the earliest offset (or a lake snapshot, since Kafka retention is rarely infinite), let it catch up writing to a new table or topic, compare it against the live output, then cut consumers over and drop the old one. Backfill cost is real: replaying 30 days at 864GB/day is 26TB, and reading it at the live job's parallelism can take longer than the real time elapsed, so backfills run with higher parallelism and throttle so they do not starve the live job. Modern engines blur the line: Flink and Beam run the same program in bounded (batch) mode over files, and Spark runs the same DataFrame over a batch or a stream, which is how to keep one codebase without literally replaying Kafka. Table formats like Iceberg and Delta (see lakehouse below) add incremental reads and `MERGE`, making them a practical backfill and CDC landing zone.

### Where the engines sit in a pipeline

A data pipeline moves and transforms data from sources (APIs, databases, files) through ingestion (Kafka, Kinesis, Pub/Sub), processing (Spark, Flink, Beam), storage (S3, GCS, HDFS, a warehouse) to consumers (BI tools, ML models). Orchestration (Airflow, Dagster, Prefect) schedules and retries steps, and quality checks (Great Expectations, dbt tests) guard each hop. The latency tiers in the table map onto it: batch for scheduled ETL and daily reports, micro-batch for near-real-time, stream for real-time analytics. In **ETL** you transform before loading, bounded by the transform server; in **ELT** you load raw data first and transform inside a warehouse that scales its own compute, which is why modern cloud stacks default to ELT.

Storage architecture evolved in three steps. A **warehouse** (Snowflake, BigQuery, Redshift) holds structured data with schema-on-write, strong SQL and BI, at high cost for large volumes. A **data lake** (S3 plus Athena, HDFS) holds any data type cheaply with schema-on-read, but without governance degrades into a data swamp and lacks ACID. A **lakehouse** puts open file formats (Parquet, ORC) on cheap object storage and adds a table layer providing ACID transactions, schema enforcement and time travel: Delta Lake (Databricks), Apache Iceberg (Netflix) and Apache Hudi (Uber). The result keeps lake cost and ML support while restoring warehouse-grade SQL.

| | Warehouse | Lake | Lakehouse |
|---|---|---|---|
| Data types | Structured | All | All |
| Schema | On write | On read | Both |
| ACID | Yes | No | Yes |
| Cost | High | Low | Low |
| SQL / ML | SQL strong, ML limited | SQL limited, ML yes | Both |

Search is the other common pipeline sink. An **inverted index** maps each term to the documents containing it (`brown` -> [Doc1, Doc2]), so retrieval intersects posting lists instead of scanning documents. The query path is: parse intent, retrieve candidates from the index, rank, return. Ranking uses TF-IDF (term frequency times inverse document frequency), BM25 (the improved default in Elasticsearch), link authority such as PageRank, and increasingly embedding-based semantic similarity (see [embeddings and vector search](../../../ai-engineering/04-embeddings-and-vector-search/README.md)). Engines include Elasticsearch and Solr (both Lucene-based), plus lighter Typesense, Meilisearch and SaaS Algolia. Indexing is usually fed by a stream or CDC pipeline, which is why search belongs next to Kafka in this lesson.

### Windows

- **Tumbling**: fixed, non-overlapping; each event is in exactly one window (`[12:00, 12:05)`, `[12:05, 12:10)`).
- **Sliding**: fixed size, overlapping; a 5-minute window sliding every 1 minute puts each event in 5 windows (smoother, 5x the work).
- **Session**: opens on the first event and closes after an inactivity gap (for example 30 minutes); suited to user-activity analysis.

### Event time, watermarks, late data

Mobile clients buffer events and networks reorder them, so processing time is the wrong clock. Windows use **event time**. A **watermark** `W` asserts "no more events with timestamp at or below `W` are expected", so windows ending at or before `W` can emit. It is typically `max_event_time - allowed_out_of_orderness`. Events arriving behind the watermark are late: dropped, sent to a side output, or applied by re-emitting the window if `allowedLateness` is set (correct but downstream must accept updates).

### Lambda and Kappa

Lambda ran a batch layer and a speed layer side by side: the speed layer gave approximate results quickly, the batch layer later overwrote them with correct ones, and a serving layer merged both at query time. The cost was two codebases that drift. Kappa keeps only the stream layer and backfills by replaying the log (Kafka with long retention, or tiered storage) from offset 0 through the same code. Kappa requires that the stream engine can be as correct as batch (event time, exactly-once), and that reprocessing history fits your budget; when it does not, teams keep a lake-based batch path but share the logic.

## 3. Worked Numerical / Trace Example

### Watermark trace

Tumbling 5-second windows, out-of-orderness 2s, so `W = max_event_time - 2`. Events arrive in this order (timestamps in seconds): 5, 3, 8, 6, 12, 9.

```text
arrive  max   W=max-2   action
t=5     5     3         window [5,10) gets 5
t=3     5     3         window [0,5) gets 3 (3 > W, not late)
t=8     8     6         [0,5) end=5 <= 6 -> EMIT {3}: count 1. [5,10) gets 8
t=6     8     6         [5,10) gets 6 (6 >= W, accepted)
t=12    12    10        [5,10) end=10 <= 10 -> EMIT {5,8,6}: count 3. [10,15) gets 12
t=9     12    10        9 < W and its window already emitted -> LATE
```

Late event 9 is dropped, or with `allowedLateness` re-emits `[5,10)` as count 4, an update downstream must handle. A larger out-of-orderness (say 4s) would have kept `[5,10)` open until an event at 14 and included 9, at the price of 2 extra seconds of latency.

### Shuffle skew trace

A batch `groupBy(user_id)` over 1B events where one bot has 100M events (10 percent). With 200 partitions, 199 tasks process about 4.5M events each and finish in minutes, while the hot key's partition holds 100M plus its share and runs about 20x longer, so the stage takes as long as that single task. Salting (`key + random 0..19`, aggregate partially, then aggregate again) spreads the hot key over 20 tasks of 5M each and the stage time drops to roughly the typical task time. Spark 3's adaptive query execution can split skewed join partitions automatically.

### Sizing a windowed job

```text
50,000 events/s * 200B       = 10MB/s ingest = 864GB/day on the log
1M keys * 5 sliding windows * 64B state = 320MB state (RocksDB, fits one node)
checkpoint every 60s -> at-most 60s of replay = 3M events to catch up after crash
```

The 5 windows come from a 5-minute window sliding every 1 minute. For backfill, 30 days of this log is 864GB * 30 = 25.9TB; at an aggregate replay speed of 500MB/s (a 50-way parallel job) that takes 25,900GB / 0.5GB/s = 51,800s, about 14.4 hours, so reprocessing is a planned operation, not a retry.

## 4. Minimal Code / Config / Execution Pattern

```python
# Spark batch: daily revenue by category
from pyspark.sql import SparkSession
from pyspark.sql.functions import sum as sum_, col

spark = SparkSession.builder.appName("daily-revenue").getOrCreate()
orders = spark.read.parquet("s3://data-lake/orders/date=2026-06-30/")
products = spark.read.parquet("s3://data-lake/products/")
result = (
    orders.join(products, "product_id")
    .groupBy("category")
    .agg(sum_("total_price").alias("revenue"))
    .orderBy(col("revenue").desc())
)
result.write.mode("overwrite").parquet("s3://data-lake/reports/revenue/date=2026-06-30/")
spark.stop()
```

```python
# Spark Structured Streaming: event-time window with watermark, 1-minute trigger
from pyspark.sql import SparkSession
from pyspark.sql.functions import window, sum as sum_, col, from_json
from pyspark.sql.types import StructType, StringType, DoubleType, TimestampType

schema = (StructType()
          .add("order_id", StringType()).add("category", StringType())
          .add("total_price", DoubleType()).add("event_time", TimestampType()))

spark = SparkSession.builder.appName("streaming-revenue").getOrCreate()
orders = (
    spark.readStream.format("kafka")
    .option("kafka.bootstrap.servers", "kafka:9092")
    .option("subscribe", "orders").load()
    .select(from_json(col("value").cast("string"), schema).alias("o"))
    .select("o.*")
)
result = (
    orders.withWatermark("event_time", "5 seconds")
    .groupBy(window(col("event_time"), "5 minutes"), col("category"))
    .agg(sum_("total_price").alias("revenue"))
)
(result.writeStream.outputMode("update").format("console")
    .trigger(processingTime="1 minute").start().awaitTermination())
```

```sql
-- Flink SQL: tumbling 5-minute revenue per category with 5s out-of-orderness
CREATE TABLE orders (
  order_id STRING, category STRING, total_price DOUBLE,
  event_time TIMESTAMP(3),
  WATERMARK FOR event_time AS event_time - INTERVAL '5' SECOND
) WITH ('connector' = 'kafka', 'topic' = 'orders',
        'properties.bootstrap.servers' = 'kafka:9092', 'format' = 'json');

INSERT INTO revenue_sink
SELECT TUMBLE_START(event_time, INTERVAL '5' MINUTE),
       TUMBLE_END(event_time, INTERVAL '5' MINUTE),
       category, SUM(total_price)
FROM orders
GROUP BY TUMBLE(event_time, INTERVAL '5' MINUTE), category;
```

A toy inverted index and AND-query, the data structure behind the search sink:

```python
from collections import defaultdict


def build_index(docs: dict) -> dict:
    index = defaultdict(set)
    for doc_id, text in docs.items():
        for term in text.lower().split():
            index[term].add(doc_id)
    return index


def search(index: dict, query: str) -> set:
    postings = [index.get(t, set()) for t in query.lower().split()]
    return set.intersection(*postings) if postings else set()


idx = build_index({1: "The quick brown fox", 2: "The brown dog"})
assert search(idx, "brown the") == {1, 2}
assert search(idx, "quick brown") == {1}
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Dropped late events | Counts lower than truth | Watermark too tight | Larger out-of-orderness, allowed lateness, side output |
| Double counting after restart | Inflated totals | At-least-once replay without idempotent sink | Exactly-once checkpoints, transactional or idempotent sinks |
| Unbounded state | OOM or huge checkpoints | No state TTL, high-cardinality keys, long sessions | State TTL, bound keys, RocksDB |
| Stalled windows | No output for a partition | Idle partition holds watermark back | Idle-source timeout |
| Lambda drift | Batch and speed results differ | Two codebases | Kappa, or shared logic |
| Shuffle skew | One batch task runs for hours | Hot key in `groupBy` | Salt keys, repartition |
| Duplicate output after failover | Same row written twice downstream | Replay from last checkpoint into a non-idempotent sink | Upserts keyed by event id, two-phase commit, `batchId` dedup |
| Backfill starves live job | Live latency spikes during reprocessing | Shared cluster, same Kafka consumer quota | Separate cluster/consumer group, throttle, run off the lake |
| Checkpoint timeouts | Job restarts repeatedly | Backpressure delays barriers, state too large | Unaligned checkpoints, incremental RocksDB checkpoints, scale out |
| Cost surprise | Streaming bill dominates | Cluster 24/7 for a loose SLA | Micro-batch or batch for relaxed latency |

What breaks first in practice is the watermark and state, not throughput: late data silently corrupts aggregates, and state grows until checkpoints take longer than the interval.

## 6. Interview Angles

**[Easy]** When choose stream over batch?
Choose stream when answers are needed within seconds and continuously updated: fraud, alerting, live dashboards. Use batch for bounded data where hours of delay are fine or completeness matters: ML training, billing, compliance. Many systems use both.
**Cross-questions to expect:** What is micro-batch? Cost differences?
**Trap:** Assuming stream is always better; it is costlier and harder.

**[Medium]** A Flink payments job crashes. What happens?
It restores operator state from the last checkpoint on durable storage and rewinds Kafka offsets to that point; events after the checkpoint are replayed. With transactional or idempotent sinks, results are exactly-once; otherwise duplicates are possible.
**Cross-questions to expect:** Checkpoint interval tradeoff? What is a savepoint? How are two-phase commit sinks used?
**Trap:** Claiming exactly-once without mentioning the sink.

**[Hard]** Explain watermarks and handle late events, and your nightly Spark job now needs 5-minute freshness.
A watermark is `max_event_time - allowed_lag` and closes windows ending before it; later events are dropped, side-output, or update the window via allowed lateness. For the migration, move to Spark Structured Streaming with a 5-minute trigger, reusing code and skills; adopt Flink only if sub-second latency or richer state is needed.
**Cross-questions to expect:** Idle partitions? Why Kappa over Lambda? How do you backfill without disturbing the live job? How do you verify the new version matches the old one?
**Trap:** Using processing time for windows when events arrive out of order.

**[Medium]** Warehouse, lake or lakehouse for analytics plus ML on clickstream?
Lakehouse: Parquet on object storage keeps cost low and gives ML direct file access, while Delta/Iceberg/Hudi add ACID writes, schema enforcement and time travel so BI queries are trustworthy. A pure lake becomes a swamp; a pure warehouse is costly at this volume.
**Cross-questions to expect:** How do table formats achieve ACID on S3? ETL vs ELT here? How do you backfill?
**Trap:** Treating a lake as governed just because it is cheap.

## 7. Takeaways & Connections

- Latency requirement drives the choice: under 1s stream, 1s to minutes micro-batch, over an hour batch; completeness-critical work stays batch.
- Streaming adds three problems: windows, watermarks and late data, and checkpointed state.
- Exactly-once needs checkpoints plus an idempotent or transactional sink; state alone is not enough.
- Backfill is a first-class design requirement: plan retention, a second consumer group, and a cutover.
- Kappa replaces Lambda: one codebase, backfill by replaying the log.
- Reference points: Uber surge (Flink, 1-minute windows), Netflix warehouse ETL (Spark batch), Stripe fraud (Flink, under 500ms), Twitter trends (micro-batch, 5-minute windows).
- Related: [stream processing](../01-distributed-architecture/05-stream-processing.md), [Kafka internals](03-kafka-internals.md), [ad click aggregator](../../05-hld-problems/03-hard/ad-click-aggregator.md), [metrics monitoring system](../../05-hld-problems/03-hard/metrics-monitoring-system.md), [event-driven architecture](../01-distributed-architecture/04-event-driven-architecture.md).
