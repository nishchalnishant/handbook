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

A nightly job that computes revenue is simple, cheap, and correct, because it sees the whole day. But fraud scoring after the money has moved is useless, and a dashboard that updates tomorrow is not a dashboard. The question is how stale an answer may be, and what you give up to make it fresher.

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

Spark's driver splits the DAG into tasks run on executors; the **shuffle** between stages (`groupBy`, joins) is the usual bottleneck. Flink runs a long-lived job graph, with each operator holding keyed state in a local store (RocksDB) that is checkpointed periodically to durable storage (S3/HDFS). On failure it restores the last checkpoint and rewinds source offsets, replaying the gap. With transactional or idempotent sinks this yields exactly-once results; otherwise it is at-least-once. Details of state backends are in [stream processing](../01-distributed-architecture/05-stream-processing.md), and the log itself in [Kafka internals](03-kafka-internals.md). Spark Structured Streaming has a practical trigger floor around 100ms; sub-500ms decisions such as payment fraud favor Flink.

### Windows

- **Tumbling**: fixed, non-overlapping; each event is in exactly one window (`[12:00, 12:05)`, `[12:05, 12:10)`).
- **Sliding**: fixed size, overlapping; a 5-minute window sliding every 1 minute puts each event in 5 windows (smoother, 5x the work).
- **Session**: opens on the first event and closes after an inactivity gap (for example 30 minutes); suited to user-activity analysis.

### Event time, watermarks, late data

Mobile clients buffer events and networks reorder them, so processing time is the wrong clock. Windows use **event time**. A **watermark** `W` asserts "no more events with timestamp at or below `W` are expected", so windows ending at or before `W` can emit. It is typically `max_event_time - allowed_out_of_orderness`. Events arriving behind the watermark are late: dropped, sent to a side output, or applied by re-emitting the window if `allowedLateness` is set (correct but downstream must accept updates).

### Lambda and Kappa

Lambda ran a batch layer and a speed layer side by side, with two codebases that drift and results merged at query time. Kappa keeps only the stream layer and backfills by replaying the log (Kafka with long retention) from offset 0 through the same code.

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

### Sizing a windowed job

```text
50,000 events/s * 200B       = 10MB/s ingest = 864GB/day on the log
1M keys * 5 sliding windows * 64B state = 320MB state (RocksDB, fits one node)
checkpoint every 60s -> at-most 60s of replay = 3M events to catch up after crash
```

The 5 windows come from a 5-minute window sliding every 1 minute.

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

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Dropped late events | Counts lower than truth | Watermark too tight | Larger out-of-orderness, allowed lateness, side output |
| Double counting after restart | Inflated totals | At-least-once replay without idempotent sink | Exactly-once checkpoints, transactional or idempotent sinks |
| Unbounded state | OOM or huge checkpoints | No state TTL, high-cardinality keys, long sessions | State TTL, bound keys, RocksDB |
| Stalled windows | No output for a partition | Idle partition holds watermark back | Idle-source timeout |
| Lambda drift | Batch and speed results differ | Two codebases | Kappa, or shared logic |
| Shuffle skew | One batch task runs for hours | Hot key in `groupBy` | Salt keys, repartition |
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
**Cross-questions to expect:** Idle partitions? Why Kappa over Lambda? How do you backfill?
**Trap:** Using processing time for windows when events arrive out of order.

## 7. Takeaways & Connections

- Latency requirement drives the choice: under 1s stream, 1s to minutes micro-batch, over an hour batch; completeness-critical work stays batch.
- Streaming adds three problems: windows, watermarks and late data, and checkpointed state.
- Kappa replaces Lambda: one codebase, backfill by replaying the log.
- Reference points: Uber surge (Flink, 1-minute windows), Netflix warehouse ETL (Spark batch), Stripe fraud (Flink, under 500ms), Twitter trends (micro-batch, 5-minute windows).
- Related: [stream processing](../01-distributed-architecture/05-stream-processing.md), [Kafka internals](03-kafka-internals.md), [ad click aggregator](../../05-hld-problems/03-hard/ad-click-aggregator.md), [metrics monitoring system](../../05-hld-problems/03-hard/metrics-monitoring-system.md), [event-driven architecture](../01-distributed-architecture/04-event-driven-architecture.md).
