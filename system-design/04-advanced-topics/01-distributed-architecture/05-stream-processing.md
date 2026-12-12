---
module: "System Design / Advanced Topics"
topic: "Stream Processing"
subtopic: "Batch vs stream, windows, event time and watermarks, checkpointed exactly-once, keyed state, Lambda vs Kappa"
prerequisites: ["04-event-driven-architecture.md", "../03-internals/12-stream-vs-batch.md"]
difficulty: "advanced"
tags: ["stream-processing", "flink", "kafka", "windowing", "watermarks", "exactly-once"]
status: "unread"
---

# Stream Processing

```mermaid
flowchart LR
    S["Sources: clicks, GPS, card swipes"] --> K["Kafka (durable, replayable log)"]
    K --> F["Stream processor (Flink / Kafka Streams)"]
    F -->|"keyed state + checkpoints"| ST["State backend: RocksDB, snapshots in S3"]
    F --> SK["Sink: DB / topic / dashboard"]
    F -.->|"late events"| L["Side output"]
```

## 1. The Problem & Intuition

A nightly batch job over a day of card swipes finds the fraud at midnight, after the thief has spent for 18 hours. A sewing-machine quality check done at the end of the day ruins 10,000 shirts; a check at the end of the conveyor belt ruins one. Batch is cheap and high-throughput over **bounded** data at rest; stream processing handles **unbounded** data in motion, with results in milliseconds to seconds. Fraud blocking, ride ETAs, trending hashtags, and live metrics need the second model. Choosing between them in depth is in [Stream vs Batch](../03-internals/12-stream-vs-batch.md).

Streaming introduces three problems that batch never had. An infinite stream has no "end", so what does "count per hashtag" mean? Events arrive late and out of order, so which clock defines "when"? And aggregates need memory across events, so what happens to that state when a machine dies? Windows, watermarks, and checkpoints are the answers, in that order.

## 2. First-Principles Mechanics

### The two-piece architecture

Kafka is the conveyor belt: it absorbs on the order of millions of events per second, retains them durably, and lets consumers replay ([Kafka Internals](../03-internals/03-kafka-internals.md)). The processor (Flink, Kafka Streams, Spark Structured Streaming) reads, computes, and writes results. Example: a rider's phone sends GPS every second to Kafka; the processor joins it with driver locations and updates "ETA: 4 min" in about 50 ms.

### Windows

You cannot aggregate an infinite stream, so chop it into finite windows:

- **Tumbling:** fixed, non-overlapping (every 5 minutes). Each event belongs to exactly one window.
- **Sliding:** fixed length, advancing by a smaller step (last 60 s, updated every 1 s). Each event belongs to `length / step` windows, so memory and compute grow accordingly.
- **Session:** closes after a gap of inactivity per key; length varies per user.

### Event time vs processing time

**Event time** is when the event happened on the device; **processing time** is when the server saw it. Phones lose signal, so the two diverge and events arrive out of order. Windowing by processing time gives wrong, non-reproducible answers; windowing by event time gives correct ones, at the cost of deciding when a window is complete.

### Watermarks and late data

A **watermark** is the processor's assertion "I believe I have seen all events with timestamp <= T." When the watermark passes a window's end, the window fires. Events arriving with timestamp below the current watermark are **late**; options are drop, route to a side output for reconciliation, or keep the window open for an **allowed lateness** period and emit corrected results. A watermark trades latency for completeness: aggressive ones fire fast and risk missing stragglers; conservative ones are accurate but delayed.

With several input partitions, each operator's watermark is the **minimum** across its inputs, because any one partition might still deliver an old event. That is why a single idle partition stalls every downstream window, and why Flink offers idle-source detection (`withIdleness`) to exclude silent partitions from the minimum. Flink's built-in `forBoundedOutOfOrderness(Duration)` strategy is exactly the "max seen minus bound" rule traced below. Allowed lateness keeps window state around after firing, so a late event triggers an updated (retraction or upsert) result; this costs state memory until the lateness horizon passes.

### Exactly-once means exactly-once processing

Delivery cannot be exactly-once ([Why Distribution Is Hard](01-distributed-systems.md)). Flink gets exactly-once **state** by periodic distributed snapshots (Chandy-Lamport barriers flow through the dataflow) that capture operator state and source offsets together. A checkpoint proceeds as follows: the coordinator injects a numbered barrier at every source; each operator, on receiving the barrier on all its inputs (alignment), snapshots its state and forwards the barrier; once every operator acks, the checkpoint is complete. Under backpressure alignment can take long, so Flink offers **unaligned checkpoints** (barriers overtake in-flight buffers, which are then persisted) and **incremental checkpoints** with RocksDB (upload only changed SST files). A **savepoint** is a user-triggered, portable checkpoint used for upgrades and rescaling. On failure the job rewinds both state and offsets to the last checkpoint and replays, so effects land once. End-to-end exactly-once additionally needs a transactional or idempotent **sink** (two-phase commit to Kafka or a DB); otherwise state is exactly-once but output is at-least-once.

### State is the hard part

Aggregations, joins, and windows are stateful. State lives in an embedded store (Flink's RocksDB backend), partitioned by key so it scales out and is checkpointed to durable storage (S3/HDFS). A stream-stream join must be bounded by a time window or its state grows forever. Flink splits keyed state into **key groups** (`maxParallelism`, derived from parallelism with a floor of 128 unless set), the unit that is reassigned when parallelism changes, so choose `maxParallelism` generously up front because it cannot be raised without losing state compatibility. Kafka Streams keeps the same idea in local RocksDB state stores backed by compacted changelog topics, so a replacement instance rebuilds state by replaying the changelog (standby replicas shorten that). Rescaling a stateful job means redistributing keyed state across the new parallelism, which is why stateful streaming is operationally heavier than stateless.

### Architecture debates

| Choice | Description | When |
|---|---|---|
| Lambda | Batch layer (accurate, slow) plus speed layer (fast, approximate), merged | Entrenched batch tooling; but two codebases to keep equal |
| Kappa | One replayable stream pipeline; reprocess history from Kafka | Engine can reprocess; one code path |
| Flink | True event-at-a-time, lowest latency, richest windowing and state | Complex stateful low-latency jobs |
| Kafka Streams | Library, no cluster, tied to Kafka | Simpler per-record apps inside a service |
| Spark Structured Streaming | Micro-batch, unifies with batch and ML | Higher latency acceptable, shared batch code |

Streams are typically fed by [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md) or the [Outbox Pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md).

## 3. Worked Numerical / Trace Example

### Sizing

An ad platform ingests 1,000,000 events/s at 200 bytes each:

```text
ingest = 1,000,000 * 200 B = 200 MB/s = 1.6 Gbps (before Kafka replication)
replication factor 3: 600 MB/s written across brokers
per day: 200 MB/s * 86,400 s = 17.28 TB/day raw
if one task handles 50,000 events/s: parallelism >= 1,000,000 / 50,000 = 20 tasks
```

Sliding window state: a 60 s window with 1 s step puts each event in 60 windows, so naive per-event window updates cost 60x a tumbling window; engines mitigate with pane-based aggregation.

### Watermark trace (tumbling 5-minute window, 10 s out-of-orderness bound)

Watermark = max event time seen minus 10 s. Window W = [12:00, 12:05).

```text
arrival  event_time  max_seen   watermark   action
 1       12:01:00    12:01:00   12:00:50    in W
 2       12:04:58    12:04:58   12:04:48    in W
 3       12:05:03    12:05:03   12:04:53    in next window; W still open (wm < 12:05:00)
 4       12:04:55    12:05:03   12:04:53    late-but-within-bound: added to W (wm < 12:05:00)
 5       12:05:20    12:05:20   12:05:10    wm passes 12:05:00 -> W FIRES with events 1,2,4
 6       12:04:59    12:05:20   12:05:10    LATE (4:59 < watermark): drop, side output, or allowed lateness
```

Event 4 arrives out of order yet is counted; event 6 arrives after the window fired. A processing-time window would have mis-assigned both.

## 4. Minimal Code / Config / Execution Pattern

A pure-Python sketch of event-time tumbling windows with watermark and side output:

```python
from collections import defaultdict

WINDOW = 300          # seconds (5 min)
LATENESS = 10         # watermark lag bound, seconds


class TumblingCounter:
    def __init__(self):
        self.counts = defaultdict(lambda: defaultdict(int))  # window_start -> key -> n
        self.max_seen = 0
        self.fired = set()
        self.late = []

    def watermark(self):
        return self.max_seen - LATENESS

    def on_event(self, ts, key):
        self.max_seen = max(self.max_seen, ts)
        start = ts - ts % WINDOW
        if start in self.fired:
            self.late.append((ts, key))        # side output
        else:
            self.counts[start][key] += 1
        return self._fire_ready()

    def _fire_ready(self):
        out = []
        for start in sorted(self.counts):
            if start not in self.fired and start + WINDOW <= self.watermark():
                self.fired.add(start)
                out.append((start, dict(self.counts[start])))
        return out
```

Flink-style SQL for the same intent (tumbling window with a watermark):

```sql
CREATE TABLE clicks (
  user_id STRING,
  url STRING,
  ts TIMESTAMP(3),
  WATERMARK FOR ts AS ts - INTERVAL '10' SECOND
) WITH ('connector' = 'kafka', 'topic' = 'clicks',
        'properties.bootstrap.servers' = 'kafka:9092', 'format' = 'json');

SELECT window_start, url, COUNT(*) AS clicks
FROM TABLE(TUMBLE(TABLE clicks, DESCRIPTOR(ts), INTERVAL '5' MINUTES))
GROUP BY window_start, window_end, url;
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Wrong aggregates | Counts differ between runs | Windowing by processing time | Use event time with watermarks |
| Dropped late events | Undercounts for mobile traffic | Watermark too aggressive | Larger out-of-orderness bound, allowed lateness, side output reconciliation |
| Stalled windows | Results never emit | One idle partition holds the watermark back | Idle-source timeouts, per-partition watermark handling |
| Duplicate output | Double-counted rows downstream | Non-transactional sink with at-least-once replay | Transactional or idempotent sink |
| Unbounded state | Checkpoints grow, OOM or slow recovery | Stream-stream join or key space without TTL | Window joins, state TTL, bounded key sets |
| Slow recovery | Long outage after crash | Huge checkpoint, replay from far back | Incremental checkpoints, shorter intervals, enough parallelism |
| Skewed key | One task at 100% CPU | Hot key (for example a celebrity) | Pre-aggregation, key salting |

**What breaks first in practice:** state and watermarks. Prototype jobs run fine on small keyspaces, then production cardinality balloons state until checkpoints take minutes; and a single quiet Kafka partition freezes the watermark so no window ever fires, which looks like "the job is up but outputs nothing."

## 6. Interview Angles

**[Easy] Batch vs stream, and why windows?**
Batch processes bounded data at rest on a schedule for throughput; stream processes unbounded data as it arrives for low latency. Aggregates need finite input, so windows (tumbling, sliding, session) chop the stream into finite groups.

**Cross-questions to expect:** When is batch still right? (Cheap, latency-tolerant reports.) Tumbling vs sliding memory cost?

**Trap:** Calling micro-batch "not streaming" without noting it is a latency trade, not a correctness difference.

**[Medium] Event time vs processing time, and how does a window know it is complete?**
Event time is when it happened; processing time is when it was seen. Windows by event time are correct under delay, but completeness is unknowable, so a watermark asserts progress and fires windows when passed. Late events are dropped, side-output, or merged through allowed lateness.

**Cross-questions to expect:** What sets the watermark delay? (Observed out-of-orderness: latency vs completeness.) What if a partition is idle?

**Trap:** Believing the watermark guarantees no late data.

**[Hard] Flink claims exactly-once. How, and what does the sink need?**
It checkpoints operator state and source offsets atomically using barrier snapshots; on failure it restores both and replays, so state updates apply once. External effects need a transactional (two-phase commit) or idempotent sink, otherwise output is at-least-once.

**Cross-questions to expect:** Where does state live and scale? (Keyed RocksDB, checkpointed to S3.) Lambda vs Kappa? (Kappa when the stream engine can reprocess history; Lambda costs two code paths.) Why can't you naively join two streams? (Unbounded state.)

**Trap:** Saying exactly-once delivery exists.

## 7. Takeaways & Connections

- Streaming trades batch's simplicity for latency; windows, event time, and watermarks make unbounded data computable.
- Watermarks are a latency vs completeness dial; late data needs an explicit policy.
- Exactly-once is checkpointed state plus a transactional or idempotent sink.
- State size, key skew, and idle partitions are the real operational risks.
- Delivery theory behind checkpointing: [Why Distribution Is Hard](01-distributed-systems.md) and [Distributed Toolkit](02-distributed-concepts.md).
- Related: [Stream vs Batch](../03-internals/12-stream-vs-batch.md), [Kafka Internals](../03-internals/03-kafka-internals.md), [Event-Driven Architecture](04-event-driven-architecture.md), [Change Data Capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md), [Design YouTube](../../05-hld-problems/02-medium/youtube.md), [Ad Click Aggregator](../../05-hld-problems/03-hard/ad-click-aggregator.md), [Metrics Monitoring System](../../05-hld-problems/03-hard/metrics-monitoring-system.md).
