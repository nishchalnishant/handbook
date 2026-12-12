---
module: "System Design / HLD Problems"
topic: "Ad Click Aggregator"
subtopic: "Lambda architecture, layered dedup, event-time windows, fraud filtering, HyperLogLog and Count-Min sketches"
prerequisites: ["../../04-advanced-topics/01-distributed-architecture/05-stream-processing.md", "../../02-building-blocks/02-performance/04-bloom-filter.md"]
difficulty: "advanced"
tags: ["hld", "ads", "click-aggregation", "streaming", "flink", "lambda-architecture", "hyperloglog"]
status: "unread"
---

# Design an Ad Click Aggregator

```mermaid
flowchart LR
    SDK["Browser pixel / mobile SDK"] --> API["Ingestion API (stateless)"]
    API --> K["Kafka: raw-clicks (key: ad_id)"]
    K --> F["Flink (event-time windows)"]
    K --> S3["S3 Parquet archive"]
    F --> R["Redis (live counts)"]
    F --> CH["ClickHouse (minute aggregates)"]
    S3 --> SP["Spark batch (hourly)"]
    SP -->|"overwrite with exact totals"| CH
    Q["Query service"] --> R
    Q --> CH
```

## 1. The Problem & Intuition

Stream processing gives you continuous aggregates, but this problem adds a constraint most streaming tutorials skip: the output is money. Advertisers pay per click, so this system is a billing pipeline wearing a dashboard costume. It must ingest at least 10,000 clicks per second (spikes to 100,000), show live counts within 10 seconds, and produce historical hour/day reports that are exactly right. Each click carries `ad_id`, `user_id`, `ip`, `user_agent`, `country`, and a client `timestamp`. Duplicate clicks within 60 seconds from the same user on the same ad must count once, and bot clicks must be excluded.

The naive design is "API writes `UPDATE counts SET n = n+1` to a SQL row per ad". It breaks three ways. A hot ad turns one row into a lock hotspot. A 10x spike saturates DB connections and drops clicks, which is lost revenue. And retries (network, consumer replays) double-count, which is a billing dispute.

The mental model that resolves this is that the requirements are contradictory if served by one path: dashboards want latency and tolerate approximation; billing wants exactness and tolerates latency. So we run two paths over the same durable log (a Lambda architecture): a streaming path that is fast and approximate, and a batch path that is slow and exact and is the source of truth for money. Kafka sits in the middle as the elastic buffer that decouples ingest rate from processing rate.

## 2. First-Principles Mechanics

### Entities and API

| Entity | Key fields |
|---|---|
| `ClickEvent` | click_id (client UUID), ad_id, campaign_id, user_id, ip, user_agent, country, event_ts |
| `AggregatedCount` | ad_id, window_start, granularity, click_count |
| `Ad` | ad_id, campaign_id, advertiser_id, target_url |

`POST /api/v1/clicks` returns `202` with a `click_id` (accepted, not yet counted). `GET /api/v1/clicks/aggregate?ad_id&from&to&granularity` reads pre-aggregates. `GET /api/v1/campaigns/{id}/report?date=` returns `total_clicks`, `unique_users`, `by_country`.

### Layered deduplication

Exactly-once is not achievable end to end, so dedup is defense in depth, each layer cheap-but-fuzzy until the last, which is exact-but-slow:

1. **click_id (retries):** the SDK reuses the same UUID on retry. The ingestion API does `SETNX click:{click_id} 1 EX 3600`; if the key exists, return 200 without producing to Kafka. Order matters: set the key only after Kafka acknowledges the write (or accept the small window). If you SETNX first and the produce then fails, the client's retry sees the key, gets a 200, and the click is silently lost.
2. **User x ad window (double clicks):** `SETNX dedup:{user_id}:{ad_id} 1 EX 60` in the stream path.
3. **Bloom pre-filter:** a per-minute Bloom filter of seen click_ids. A "no" is definitive (new click, skip the Redis lookup); a "maybe" falls through to Redis. False positives cost extra work, never a wrong answer.
4. **Batch ground truth:** Spark re-reads raw clicks from S3 and does an exact `GROUP BY (user_id, ad_id, floor(ts/60000))`; ClickHouse history is overwritten with this result. You never bill from a probabilistic dedup.

### Event time, watermarks, and the Lambda seam

Flink keys by `ad_id` and uses a 60 s tumbling window on **event time**, not arrival time. A mobile client that buffers offline and uploads an hour later would otherwise land clicks in the wrong minute and corrupt per-minute spend. A watermark of 10 s is the explicit completeness-vs-latency knob: events later than that go to a side output and are reconciled by the hourly batch. Both paths must use identical bucketing semantics or they cannot be reconciled. Flink state lives in RocksDB; checkpoints every 30 s bound replay on failure to 30 s. Flink's exactly-once covers its own state: after a restart it rewinds Kafka offsets to the last checkpoint and replays, so any sink that is not transactional or idempotent sees the same window result twice. That is why the ClickHouse sink below is keyed by `(ad_id, window_start)` and every write for a window is a full overwrite of that window's value, never an increment. See [Stream Processing](../../04-advanced-topics/01-distributed-architecture/05-stream-processing.md) and [Stream vs Batch](../../04-advanced-topics/03-internals/12-stream-vs-batch.md).

The Redis live store is a sorted set per ad: `ZADD clicks:{ad_id} {window_start} {count}` and `ZRANGEBYSCORE` for a time range, with a 7-day TTL (older data comes from ClickHouse).

### Fraud: two tiers with opposite goals

| Tier | Runs | Signals | Optimizes |
|---|---|---|---|
| Real-time | hot path / Flink CEP | >100 clicks/min per IP (block 1 h), >10 clicks/min per user, headless/bot UA strings | Low latency, simple thresholds |
| Retrospective | hourly batch ML | click rate, conversion rate (0 downstream page loads), IP reputation, impossible-travel geo velocity | Accuracy |

Fraud is a retrospective clawback, not a synchronous gate: you count the click now and flag it `is_fraud=true` in ClickHouse later, so detection never taxes click latency and real users are not blocked on a fast guess. Advertiser reports exclude flagged clicks and can be appealed.

### Approximate counting

Exact unique users per ad needs a set of every user_id, which is unbounded. **HyperLogLog** gives fixed 12 KB per counter with about 0.81% standard error, and `PFMERGE` unions are lossless, so a monthly reach is composed from 31 daily counters without rescanning IDs. **Count-Min Sketch** (d hash rows by w counters) tracks heavy-hitter IPs in bounded memory; the estimate is the minimum across rows and it never undercounts, so suspects can only be over-flagged and then rechecked exactly in Redis.

| Need | Structure | Cost | Error direction |
|---|---|---|---|
| Was click_id seen? | Bloom filter | ~4 MB per 5-min window | No false negatives |
| Unique users | HyperLogLog | 12 KB/counter | about 0.81%, two-sided |
| Hottest IPs | Count-Min Sketch | 40 KB total (w=2000, d=5, 4 B) | Never undercounts |
| Billable clicks | ClickHouse + Spark | TBs | Exact |

Bloom filter and Count-Min internals are in [Bloom Filter](../../02-building-blocks/02-performance/04-bloom-filter.md) and the runnable [probabilistic structures lab](../../labs/05_probabilistic_structures.py).

## 3. Worked Numerical / Trace Example

The source spec mixes "10K/s sustained" with "10B/day"; these differ by 10x (10,000 x 86,400 = 864M/day, whereas 10B/day is about 116K/s average). We size for the stated 10K/s sustained and 100K/s spike, and note the 10B/day variant.

**Ingest.** Event is about 300 B. Sustained: 10,000 x 300 B = 3 MB/s. Spike: 100,000 x 300 B = 30 MB/s. A single Kafka partition comfortably sustains tens of MB/s, so a topic with 12 partitions (headroom for consumer parallelism and hot-key skew) absorbs the spike.

**Raw storage.** 864M clicks/day x 300 B = 259 GB/day; x 365 = 94.6 TB/yr. Parquet with Snappy at about 5x gives about 19 TB/yr physical. (If it really were 10B/day: 3 TB/day, about 1.1 PB/yr raw.)

**Aggregates.** 1M active ads x 24 hours = 24M rows/day x 100 B = 2.4 GB/day, roughly 100x smaller than raw here; dashboards query this, never raw.

**Live store.** `agg:{ad_id}:{hour}` at 60 B x 1M ads = 60 MB in Redis.

**Dedup memory.**
- Bloom per 5-minute window: 10,000 x 300 s = 3M items. At 1% FPR you need about 9.6 bits/item = 28.8M bits = 3.6 MB; 12 windows (1-hour lookback) = about 43 MB.
- Exact Redis dedup for 24 h: 10,000 x 86,400 x 40 B = 34.6 GB, on a dedicated instance.

**HLL cost.** 1M ads x 12 KB x 30 days = 360 GB, versus tens of TB for exact sets.

**Late-click trace.** Click at event time 12:00:05 arrives 12:00:40. Watermark is 10 s behind the max event time seen, so the 12:00 window fired at about 12:01:10 and still included it: on time. A click stamped 12:00:05 arriving at 12:02:00 is past the watermark, goes to the side output, and the 13:00 Spark run folds it into the 12:00 bucket.

## 4. Minimal Code / Config / Execution Pattern

```sql
-- ClickHouse: minute aggregates; batch overwrites by re-inserting into a ReplacingMergeTree
CREATE TABLE click_agg_minute (
  ad_id        String,
  window_start DateTime,
  clicks       UInt64,
  version      UInt32          -- 0 = stream, 1 = batch (wins on merge)
) ENGINE = ReplacingMergeTree(version)
PARTITION BY toYYYYMM(window_start)
ORDER BY (ad_id, window_start);
```

```python
import hashlib


def dedup_keys(click_id: str, user_id: str, ad_id: str):
    # Layer 1 (retry) and layer 2 (double click) Redis keys with TTLs in seconds.
    return [(f"click:{click_id}", 3600), (f"dedup:{user_id}:{ad_id}", 60)]


def is_new(redis, click_id, user_id, ad_id) -> bool:
    for key, ttl in dedup_keys(click_id, user_id, ad_id):
        if not redis.set(key, 1, nx=True, ex=ttl):
            return False
    return True


class CountMinSketch:
    def __init__(self, w=2000, d=5):
        self.w, self.d = w, d
        self.rows = [[0] * w for _ in range(d)]

    def _h(self, i, key):
        return int(hashlib.md5(f"{i}:{key}".encode()).hexdigest(), 16) % self.w

    def add(self, key):
        for i in range(self.d):
            self.rows[i][self._h(i, key)] += 1

    def estimate(self, key):
        return min(self.rows[i][self._h(i, key)] for i in range(self.d))


def window_start(event_ts_ms: int, size_ms: int = 60_000) -> int:
    return event_ts_ms - (event_ts_ms % size_ms)


def salted_key(ad_id: str, click_id: str, salts: int = 8) -> str:
    # Stage 1 of two-stage aggregation for a viral ad: spread one hot ad_id over
    # `salts` subtasks, then stage 2 sums the partials per (ad_id, window).
    return f"{ad_id}#{int(hashlib.md5(click_id.encode()).hexdigest(), 16) % salts}"
```

Idempotent sink: write the window total, not a delta. Re-running a window after a checkpoint rollback inserts the same `(ad_id, window_start, clicks)` row again, and `ReplacingMergeTree` collapses it. For inserts that may be retried as whole blocks, ClickHouse also deduplicates identical blocks on replicated tables, and you can pass an explicit `insert_deduplication_token` to make a retry recognisable.

Redis reach commands: `PFADD reach:{ad}:{date} {user}`, `PFCOUNT reach:a123:2026-07-22`, `PFMERGE reach:a123:july <daily keys...>`.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Double counting | Advertiser sees more clicks than their logs | Retries/replays with no dedup | Client click_id SETNX, then batch exact GROUP BY |
| Misattributed minutes | Spend per minute wrong for mobile traffic | Aggregating on processing time | Event-time windows plus watermark and side output |
| Hot ad skew | One Flink subtask lags | `keyBy(ad_id)` on a viral ad | Salt key into sub-keys, then merge (two-stage aggregation) |
| Stream vs batch mismatch | Dashboard differs from invoice | Different dedup/bucketing semantics | Share one bucketing function; batch wins; reconcile via version column |
| Redis dedup outage | Ingestion stalls or duplicates pass | Dedup store is in the hot path | Fail open to Kafka, rely on batch dedup |
| Click fraud | Budget drained, no conversions | Bot farms with valid tokens | Real-time rate limits plus offline ML clawback |
| Estimate used for money | Billing off by 1% | HLL/CMS in the billing path | Sketches only for reach and heavy hitters; bill from batch |

**What breaks first in practice:** the Redis dedup store and hot-key skew. At 100K clicks/s the dedup keyspace and a single viral ad both concentrate load before Kafka or ClickHouse feel anything. Scale Redis by sharding on `user_id` and salt hot ad keys in Flink.

## 6. Interview Angles

**[Easy] Why put Kafka between the API and the aggregator?**
It absorbs spikes elastically (the API acks at Kafka speed, consumers catch up later), gives durable replay for reprocessing, and decouples producers from consumers. Partition by `ad_id` so a window's events for one ad are ordered on one partition.
**Cross-questions to expect:** Why `ad_id` and not `user_id`? How many partitions? What retention?
**Trap:** Writing straight to the DB "because it is simpler"; a 10x spike drops clicks.

**[Medium] Explain event time versus processing time and what a watermark does here.**
Event time is when the click happened; processing time is when Flink saw it. Using processing time puts offline-buffered clicks in wrong buckets. The watermark (10 s) declares how long to wait for stragglers: longer is more complete but delays dashboards. Later events go to a side output that the hourly batch folds back in.
**Cross-questions to expect:** How do you pick the watermark? What if clock skew exists on clients? How are late events reconciled?
**Trap:** Claiming the watermark guarantees no loss; it only bounds the wait.

**[Hard] An advertiser says their count is wrong. How do you audit and reconcile stream vs batch, and can you provide exactly-once?**
Exactly-once end to end is not achievable; we get effectively-once by stacking idempotent layers. For the audit, compare the stream aggregate with the batch aggregate for the same bucket, using the shared bucketing function. Differences decompose into late events (side output), dedup differences (Bloom/Redis TTL vs exact GROUP BY), and fraud clawbacks. Raw S3 events are immutable, so you can recompute any bucket. The batch result overwrites via the version column, and it is the billing source of truth.
**Cross-questions to expect:** How do you make the ClickHouse insert idempotent? How do you handle a Flink checkpoint rollback producing duplicate sink writes? What if the 60 s dedup TTL is shorter than the retry window?
**Trap:** Saying "Flink exactly-once" solves it; that covers Flink state, not the Redis or sink side effects.

**[Hard] Where exactly can a click be lost or counted twice, end to end?**
Walk the path. SDK to API: a lost ack makes the client retry, which is a duplicate unless `click_id` dedup catches it. API to Kafka: with `acks=all` and an idempotent producer a produce retry cannot duplicate within a partition session, but a SETNX before a failed produce loses the click. Kafka to Flink: a restart replays from the last checkpoint, so results are recomputed (duplicate at the sink unless it overwrites). Flink to Redis/ClickHouse: overwrite by `(ad_id, window)` makes this idempotent. The 60 s user-by-ad dedup uses a TTL, so a retry arriving after 60 s counts twice in the stream path; the batch `GROUP BY` fixes it for billing.
**Cross-questions to expect:** Would you use Flink's two-phase-commit Kafka sink? Why is the dedup window 60 s and not 24 h? How do you prove to an advertiser the count is final?
**Trap:** Treating the Redis dedup as the source of truth; it is a cost-saving filter with a TTL and an outage mode (fail open).

**[Hard] 10x spike to 100K clicks/s: where does it break first and how do you scale?**
Kafka absorbs it (30 MB/s). The first bottlenecks are the dedup Redis (shard by user_id, rely on the Bloom pre-filter to shed lookups) and hot-ad keys in Flink (two-stage salted aggregation). ClickHouse takes batched inserts every 30 s rather than per event.
**Cross-questions to expect:** What do you drop under overload? How do you add partitions without breaking ordering?
**Trap:** Scaling the stateless API and forgetting the stateful dedup and window operators.

## 7. Takeaways & Connections

- Two paths over one log: Flink for fast approximate, Spark for exact billing; batch always wins.
- Dedup is layered defense: client id, Redis window, Bloom, batch GROUP BY.
- Event time plus watermarks, with a side output, is the correctness knob, not a detail.
- Fraud is a retrospective clawback; sketches (HLL, CMS) serve reach and heavy hitters, never billing.

Related: [Overload Control](../../03-scaling/06-overload-control-and-timeouts.md) · [Stream Processing](../../04-advanced-topics/01-distributed-architecture/05-stream-processing.md) · [Stream vs Batch](../../04-advanced-topics/03-internals/12-stream-vs-batch.md) · [Kafka Internals](../../04-advanced-topics/03-internals/03-kafka-internals.md) · [Bloom Filter](../../02-building-blocks/02-performance/04-bloom-filter.md) · [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md) · [Metrics Monitoring System](metrics-monitoring-system.md) · [YouTube](../02-medium/youtube.md) · [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md) · [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md)
