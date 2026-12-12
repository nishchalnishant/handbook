---
module: "System Design / HLD Problems"
topic: "Design Top-K / Heavy Hitters (Trending)"
subtopic: "Count-min sketch, stream windows, exact vs approximate counting, Lambda-style merge"
prerequisites: ["../../02-building-blocks/02-performance/04-bloom-filter.md", "../../02-building-blocks/04-coordination/01-message-brokers.md"]
difficulty: "intermediate"
tags: ["hld", "top-k", "heavy-hitters", "trending", "count-min-sketch", "stream-processing", "lambda"]
status: "unread"
---

# Design Top-K / Heavy Hitters (Trending)

```mermaid
flowchart LR
    EV["Events (views, searches, hashtags)"] --> K["Kafka (partition by key hash)"]
    K --> W["Stream workers (local counts / sketches)"]
    W --> AGG["Merge tier (sum partial counts, take top K)"]
    AGG --> RS["Redis (top-K per window)"]
    K --> LAKE["Data lake (raw events)"]
    LAKE --> BATCH["Batch job (exact counts, hourly)"]
    BATCH --> RS
    RS --> API["Trending API"]
    API --> CL["Clients"]
```

## 1. The Problem & Intuition

The [leaderboard design](../01-easy/leaderboard.md) ranks a bounded set of users that each have a score you can store. Trending is different: the key space is unbounded (every hashtag, query or URL), counts arrive as a stream of 500k events per second, and you only want the top 100 for the last hour. Keeping a `Map<String, Long>` of everything costs memory proportional to distinct keys (billions, many seen once) and a single hot machine for updates. The question is how to find the heaviest few keys without storing all of them.

**Requirements.** Return top K (K = 100) items for windows of 1 minute, 1 hour and 24 hours, updated within about 10 seconds; 500k events/s peak; 1B distinct keys per day. Approximate counts are acceptable for ranking, but the top items should be right, and billing-grade accuracy is not required (if it is, use the exact path).

## 2. First-Principles Mechanics

### Exact approach and why it fails

Shard by key hash across N workers, each holding a hash map and a min-heap of size K. Because a key lives on exactly one shard, the global top K is the merge of per-shard top Ks. This is exact and scales if distinct keys fit in memory: 1B keys x 50 bytes = 50 GB per day per window, so across 20 shards 2.5 GB each, workable. Problems: hot keys (one viral hashtag at 50k/s saturates its shard), memory churn as windows slide, and no way to expire old counts except storing per-bucket maps.

### Approximate counting with Count-Min Sketch

A [Count-Min Sketch](../../02-building-blocks/02-performance/05-probabilistic-data-structures.md) is a `d x w` array of counters with `d` independent hash functions. Increment: for each row `i`, `table[i][h_i(x)] += 1`. Estimate: `min over i of table[i][h_i(x)]`. It never undercounts; collisions can only inflate. With width `w = ceil(e / eps)` and depth `d = ceil(ln(1 / delta))`, the estimate exceeds the true count by at most `eps * N` (N total events) with probability at least `1 - delta`. Memory is fixed regardless of the number of distinct keys. A sketch cannot list its heavy keys, so pair it with a small heap of candidates: on each event, update the sketch, read the estimate, and if it exceeds the heap minimum, insert or update the candidate. The heap holds K or a few multiples of K entries.

**Space-Saving / Misra-Gries** keeps exactly `m` counters and, when a new key arrives and the table is full, replaces the lowest-count entry, inheriting its count plus one. It guarantees that any key with frequency over `N / m` is in the table, and gives an error bound per entry. It is simple, deterministic, and mergeable; many engineers prefer it to CMS+heap for top-K because it directly tracks the keys.

### Windows

- **Tumbling** windows (minute buckets) are cheap: one sketch per minute.
- **Sliding** windows approximate by combining buckets: the 1-hour view is the sum of the last 60 per-minute sketches (sketches are linear, so cell-wise addition merges them). Expire by dropping the oldest bucket.
- **Exponential decay** counts: `score = score * exp(-lambda * dt) + 1` per event, giving a single running number with half-life (e.g. 30 minutes), no window bookkeeping, and natural "recent matters more" trending semantic.

Trending (as opposed to merely popular) needs a baseline: compare the current window with a historical average (a ratio or z-score) so "the" or a perennially popular term does not stay on top.

### Distributed merge

Partition events by a hash of the key in Kafka so each key's updates land on one worker (exact path), or process arbitrary partitions and merge sketches (approximate path; add cell-wise). Hot keys: pre-aggregate locally for 1 second (the worker holds `Map<key,count>` for the last second and flushes deltas), cutting messages for a viral key from 50k/s to one per second per worker. The merge tier sums partial counts, takes top K, and writes the result to Redis; the API reads Redis, so reads are O(1) and cached.

### Lambda-style accuracy

The speed layer (stream, sketches, 10-second freshness) gives fast approximate results. The batch layer recomputes exact counts from the raw log on an hourly job (Spark over the data lake) and overwrites the speed layer's results for completed windows. Queries blend: finished windows come from batch, the current window from the stream. A Kappa variant uses only the stream with replay. The Lambda design is worth it only when exactness matters (reporting, billing) and costs you two code paths to keep consistent; see the [ad click aggregator](../03-hard/ad-click-aggregator.md) for that tradeoff in detail.

## 3. Worked Numerical / Trace Example

**Sketch sizing.** Target error `eps = 0.001` (0.1% of N) with confidence 99% (`delta = 0.01`). `w = ceil(2.718 / 0.001) = 2,719`, `d = ceil(ln 100) = 5`. Memory: `2,719 x 5 x 4 bytes = 54 KB` per sketch. With 1-minute buckets, 60 sketches for an hour is 3.3 MB, 1,440 for a day is 78 MB. Compare with exact: 1B keys at 50 B = 50 GB.

**Error meaning.** Per minute, N = 500k x 60 = 30M events. Error bound `0.001 x 30M = 30,000`. A key counted 25,000 times may appear as up to 55,000; so a minute sketch can't distinguish keys below about 30k. For an hour N = 1.8B, error bound 1.8M. That is large compared to the 50k counts of mid-ranked keys but small versus the top keys of a skewed (Zipf) distribution, which might have 50M. The sketch is good at what trending needs: separating huge from small. If you need tighter bounds on the top 100, use `eps = 0.0001` (27k width, 540 KB per sketch, still small).

**Trace.** Events: tweet with `#worldcup` x 3, `#cats` x 1. Worker pre-aggregates 1 s: {worldcup: 3, cats: 1}. Flushes to the merge tier, which adds into the current minute sketch and heap. The heap holds 300 candidates (3K) so a transient miss doesn't drop a rising key. Every 10 s the merge tier reads the heap, sums the last 60 minute sketches for each candidate (60 lookups x 300 candidates = 18k reads, microseconds), sorts, and writes the top 100 to Redis `ZADD trending:1h`.

**Throughput.** 500k events/s over 20 workers is 25k/s each, trivial. Kafka at 500k msgs x 100 B = 50 MB/s, well within a few partitions.

## 4. Minimal Code / Config / Execution Pattern

```python
import hashlib
import heapq
import math

class CountMinSketch:
    def __init__(self, eps=0.001, delta=0.01):
        self.w = math.ceil(math.e / eps)
        self.d = math.ceil(math.log(1 / delta))
        self.table = [[0] * self.w for _ in range(self.d)]

    def _idx(self, key, i):
        h = hashlib.blake2b(f"{i}:{key}".encode(), digest_size=8).digest()
        return int.from_bytes(h, "big") % self.w

    def add(self, key, n=1):
        for i in range(self.d):
            self.table[i][self._idx(key, i)] += n

    def estimate(self, key):
        return min(self.table[i][self._idx(key, i)] for i in range(self.d))

    def merge(self, other):
        for i in range(self.d):
            row, orow = self.table[i], other.table[i]
            for j in range(self.w):
                row[j] += orow[j]

class TopK:
    def __init__(self, k, sketch):
        self.k, self.sketch, self.cand = k, sketch, {}

    def add(self, key):
        self.sketch.add(key)
        self.cand[key] = self.sketch.estimate(key)
        if len(self.cand) > 3 * self.k:
            drop = heapq.nsmallest(len(self.cand) - 3 * self.k, self.cand, key=self.cand.get)
            for d in drop:
                del self.cand[d]

    def top(self):
        return heapq.nlargest(self.k, self.cand.items(), key=lambda kv: kv[1])

t = TopK(2, CountMinSketch(0.01, 0.01))
for tag in ["a"] * 50 + ["b"] * 30 + ["c"] * 5:
    t.add(tag)
print(t.top())
```

```bash
# Redis: publish the result atomically, serve from the sorted set
redis-cli ZADD trending:1h:next 52000 "#worldcup" 31000 "#cats"
redis-cli RENAME trending:1h:next trending:1h
redis-cli ZREVRANGE trending:1h 0 99 WITHSCORES
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Hot key saturates a shard | Lag on one partition | Skewed key distribution | Local pre-aggregation, key splitting `key#shard` merged later |
| Sketch overcounts | Mid-tier keys ranked wrongly | Width too small for N | Size to the window's N, conservative update, or exact recount of top candidates |
| Candidate heap misses a rising key | Late detection of trends | Heap threshold too tight | Keep 3x K candidates, periodically re-check from the sketch |
| Window skew from late events | Count wrong at boundaries | Processing time vs event time | Event-time windows with allowed lateness |
| Stale trending | List does not change | Window too long or no decay | Exponential decay, baseline-relative score |
| Spam gaming trends | Bots push a hashtag | Count raw events | Count distinct users per key (HyperLogLog), rate-limit per user |
| Lambda divergence | Batch and stream disagree | Two code paths | Shared library, reconciliation job, or Kappa with replay |

What breaks first is adversarial or bursty traffic: a coordinated campaign makes naive counts meaningless, so count unique users rather than raw events.

## 6. Interview Angles

**[Easy] How would you get the top 10 searches from the last hour?**
Stream events to Kafka partitioned by query; each worker keeps counts per minute bucket and a min-heap; merge workers' local top 10s per window; since each key lives on one worker, the merge is exact. Cross-questions to expect: memory, hot queries, window expiration. Trap: a single global map and sorting at read time.

**[Medium] How does a Count-Min Sketch work and what are its error guarantees?**
`d` rows of `w` counters, one hash per row; add increments one cell per row, estimate takes the min. Overestimates only. With `w = e/eps` and `d = ln(1/delta)` the error is at most `eps*N` with probability `1-delta`. Pair with a heap to list the heavy keys; merge across machines by adding tables. Cross-questions to expect: why min, why not delete, conservative update. Trap: saying it can tell you which keys are frequent by itself.

**[Hard] Design trending hashtags that resist spam and show what is rising, not merely popular.**
Score by growth: current-window distinct-user count (HLL per key) divided by a baseline from the same hour over previous weeks, with smoothing. Spam resistance: unique users, account-age and trust weighting, per-user rate caps, and a delay for human review on sensitive topics. Architecture: stream workers produce per-minute sketches and HLLs, a merge tier computes z-scores for candidates, Redis serves the list; hourly batch recalibrates baselines. Cross-questions to expect: cold keys with no baseline, per-region trends. Trap: ranking by raw count.

## 7. Takeaways & Connections

- Fixed-memory sketches or Space-Saving counters replace per-key maps when the key space is unbounded.
- A sketch estimates counts; a heap or table of candidates identifies the heavy keys.
- Window with per-minute buckets and linear merge, or exponential decay.
- Lambda gives exactness at the cost of two pipelines; use it only if needed.

Related: [probabilistic data structures](../../02-building-blocks/02-performance/05-probabilistic-data-structures.md), [leaderboard](../01-easy/leaderboard.md), [ad click aggregator](../03-hard/ad-click-aggregator.md), [message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [Twitter / news feed](twitter-news-feed.md), [probabilistic structures lab](../../labs/05_probabilistic_structures.py).
