---
module: "System Design / Interview Templates"
topic: "SDE-3 Rapid-Recall Question Bank"
subtopic: "Twenty-three quantified staff-level questions across storage, caching, messaging, consistency, scale math, reliability, and design defence"
prerequisites: ["02-interview-question-bank.md", "06-45-minute-walkthrough.md"]
difficulty: "advanced"
tags: ["interview", "sde-3", "rapid-recall", "tail-latency", "littles-law", "fencing-token"]
status: "unread"
---

# SDE-3 Rapid-Recall Bank

```mermaid
flowchart LR
    Q["Question"] --> A["Answer in 60 s"]
    A --> N["Name the number"]
    N --> T["Name the trade-off"]
    T --> B["Name where the default breaks"]
```

## 1. The Problem & Intuition

Once the [45-minute walkthrough](./06-45-minute-walkthrough.md) has you through the boxes, a senior interviewer fires questions to test whether you understand the machinery. "Use a cache" is a mid-level answer. "Cache-aside with a 30 s TTL plus jitter, single-flight on miss, accepting a stampede window of at most one DB call per key per TTL" is a staff-level answer. The difference is a number, a trade-off, and the condition where the default breaks. This deck has exactly 23 questions (5 storage, 3 caching, 3 messaging, 3 consistency, 3 scale math, 3 reliability, 3 design defence). It builds on the beginner [question bank](./02-interview-question-bank.md); the questions that are pure arithmetic are worked in section 3 instead of repeated in section 6.

## 2. First-Principles Mechanics

How to use it: cover the answer, say yours aloud in 60 seconds or less, then compare. The bar is not "correct"; it is correct, quantified, and names the failure mode. Drill the whole deck daily for the five days before an on-site. Each answer below ends with a "staff signal", the specific idea whose absence marks the answer as mid-level.

| Dimension | Mid-level answer | Staff answer |
|---|---|---|
| Decision | Preference ("NoSQL scales") | Threshold that triggers the switch |
| Mechanism | Component name | The interleaving, protocol, or constraint |
| Quantity | None | Computed (QPS, 0.99^100, 200/0.05) |
| Weakness | Hidden | Volunteered before being pushed |

## 3. Worked Numerical / Trace Example

The three scale-math questions, worked.

### Estimate QPS and storage for a 100M-DAU photo app

- Writes: 100M DAU x 0.2 photos/day = 20M/day / 86,400 s = **231 writes/s** average; 5x peak = **1,157/s**.
- Reads at 50:1: 231 x 50 = **11.6k/s** average, about **58k/s** at peak.
- Storage: 20M x 1.5 MB = **30 TB/day** raw; thumbnails plus 3x replication is about 100 TB/day; 100 TB x 365 = **36.5 PB/year**, so tier cold photos to object storage and keep only hot ones on SSD.
- Staff signal: you carried the peak multiplier, replication factor, and a tiering conclusion.

### A request fans out to 100 services, each with p99 = 10 ms. Overall p99?

- P(a given call is under its p99) = 0.99, so P(all 100 are) = 0.99^100 = 0.366, about **37%**. About **63%** of requests hit at least one slow tail call.
- This is tail-latency amplification. Fixes: hedged requests (send a duplicate after the p95 latency), reduce fan-out, tighten the tail rather than the median.
- Staff signal: computing 0.99^100 and naming hedged requests.

### How many requests per second can one server handle?

- Little's Law: concurrency = throughput x latency. 200 threads, each holding 50 ms: throughput = 200 / 0.05 = **4,000 req/s**, if CPU and I/O are not the limit first.
- The real cap is usually downstream (DB connections) or CPU, so load-test to find the utilization knee (about 70-80%) rather than trust the arithmetic alone.
- Staff signal: Little's Law and the utilization knee.

## 4. Minimal Code / Config / Execution Pattern

Reusable answer shape and a fencing-token check (the safety fix for distributed locks):

```text
Decision:  "Default to X until [threshold] breaks."
Mechanism: "Specifically: [protocol/interleaving]."
Number:    "[computed value], therefore [consequence]."
Weakness:  "It fails when [condition]; then I switch to Y."
```

```python
class Resource:
    """Rejects writes carrying a stale fencing token."""
    def __init__(self):
        self.highest_token = 0

    def write(self, token, value):
        if token < self.highest_token:
            raise PermissionError("stale fencing token")
        self.highest_token = token
        return value
```

Retry with jitter and a budget:

```python
import random, time

def backoff(attempt, base=0.1, cap=10.0):
    return random.uniform(0, min(cap, base * (2 ** attempt)))

def call_with_retry(fn, retries=3, budget=None):
    for attempt in range(retries + 1):
        try:
            return fn()
        except Exception:
            if attempt == retries or (budget is not None and not budget.try_acquire()):
                raise
            time.sleep(backoff(attempt))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Cache stampede | DB spike on expiry | Synchronized TTL, no single-flight | Mutex, jitter, serve stale |
| Stale cache forever | Cache disagrees with DB | Slow reader writes old value after invalidation | Versioned writes, delete-on-write plus TTL backstop, CDC invalidation |
| Retry storm | Downstream stays down | Lockstep retries | Backoff with jitter, retry budget, breaker |
| Lock held past expiry | Two clients act at once | GC pause or clock skew | Fencing token checked by the resource |
| Consumer lag growing | Backlog climbs | Throughput limit, hot partition, or poison pill | Scale to partition count, fix key, DLQ |
| Tail latency | p99 far above component p99 | Fan-out amplification | Hedging, less fan-out |
| Queue-to-death | Latency unbounded under overload | Unbounded queues | Bounded queues, priority shedding |

What breaks first in practice: timeouts. A missing timeout lets one slow dependency silently consume the whole thread pool, the most common cascade, and every retry policy built on top of it then amplifies the load.

## 6. Interview Angles

### Databases and storage

**[Medium] SQL vs NoSQL: a decision rule, not a preference.**
"Start relational. Move a table off SQL only when one of three things breaks: (1) write throughput exceeds what a single primary plus vertical scaling absorbs (about tens of thousands of writes/s), (2) the access pattern is a pure key lookup with no cross-entity joins, or (3) the data is schemaless and append-heavy (events, logs). Otherwise Postgres with read replicas and partitioning goes surprisingly far."
Staff signal: a threshold, not "NoSQL scales better."

**[Medium] Replication lag of 2 s: give a user read-your-own-writes.**
"Three options, cheapest first: (1) route that user's reads to the primary for a short window after they write, (2) read from a replica but track a per-user write timestamp or LSN and serve only replicas caught up past it, (3) read from a cache updated on write. Pick (1) for simplicity, (2) when primary read load is the bottleneck."
Staff signal: the LSN or version-token approach.

**[Medium] Pick a shard key for a messaging app.**
"`conversation_id`, not `user_id`. It co-locates a thread's messages on one shard (single-shard reads on the hot path), spreads load evenly because conversations are numerous, and is immutable. `user_id` would scatter group chats across shards and hot-spot on power users."
Staff signal: cardinality, immutability, query locality, and the named anti-pattern.

**[Hard] Reshard a live database with zero downtime.**
"Double-write plus backfill. Stand up the new shard map, write to both topologies, backfill history, verify parity with a checksum job, flip reads to the new map, then stop old writes. Consistent hashing minimizes keys that move."
Staff signal: the migration mechanism, not "add shards."

**[Hard] LSM-tree vs B-tree.**
"LSM (Cassandra, RocksDB): write-heavy, sequential writes, no read-before-write, but reads pay bloom-filter, multi-SSTable, and compaction cost. B-tree (Postgres, MySQL): read-heavy, in-place updates, predictable read latency, but random writes hurt. Choose LSM when writes far exceed reads and you tolerate read amplification."
Staff signal: write amplification versus read amplification as the axis.

**Cross-questions to expect:** What is your write throughput limit per primary? How do you verify shard parity? What compaction strategy?
**Trap:** Answering with a product preference instead of a trigger condition.

### Caching

**[Medium] The full cache read path for a hot key, with every failure mode.**
"Cache-aside: check Redis, on miss read the DB and write back with TTL. Stampede on expiry: single-flight or mutex so one request refills. Stale reads: short TTL or write-through invalidation. Synchronized expiry: TTL jitter. A hot key overwhelming one Redis node: client-side local cache or key replication across nodes."
Staff signal: stampede, jitter, and hot node enumerated.

**[Medium] Write-through vs write-back vs write-around for a like counter.**
"Write-back: write to cache, flush to the DB asynchronously. A like counter is high-write, loss-tolerant for a few seconds, and read-hot. Write-through doubles each write's latency; write-around tanks the hit rate right after a write. Batch flushes to collapse many increments into one DB write."
Staff signal: policy tied to write/read ratio and loss tolerance.

**[Hard] Cache and DB disagree. How, and how do you prevent it?**
"A race: a reader misses and the DB returns v1; meanwhile a writer sets v2 and invalidates the (empty) cache; then the slow reader writes v1 back, so the cache holds stale v1 until it expires. Fixes: versioned writes with write-through, delete-on-write with a short TTL backstop, or CDC-driven invalidation." See [change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md).
Staff signal: the specific interleaving.

**Cross-questions to expect:** What TTL and jitter range? How do you detect a hot key? What does write-back lose on a crash?
**Trap:** "Cache invalidation is hard" with no scenario.

### Messaging and async

**[Medium] Does exactly-once delivery exist?**
"Not end-to-end in general; the network can always redeliver. You get effectively-once by combining at-least-once delivery with idempotent consumers. Three patterns: natural idempotency (SET, not INCR), a dedup table keyed on message ID, and a transactional outbox so producing the event and committing state are atomic." See [outbox](../../09-patterns/01-data-consistency/01-outbox-pattern.md).
Staff signal: at-least-once plus idempotent equals effectively-once, and the outbox.

**[Medium] Consumer lag is growing. Diagnose.**
"Throughput problem or poison pill? Consumer CPU or I/O saturated: scale consumers up to the partition count (cannot exceed it; repartition if needed). One partition lagging: hot key, fix the partition key. All partitions lag after a deploy: processing regression. One message retrying forever: DLQ after N attempts."
Staff signal: scale-out bounded by partitions separated from poison pill.

**[Easy] Why can't you just add consumers to make Kafka faster?**
"Parallelism is capped at the partition count; a partition is consumed by at most one consumer in a group, so extras sit idle. To go faster, repartition (which reshuffles keys and breaks in-flight ordering) or make each consumer faster."
Staff signal: partition is the unit of parallelism.

**Cross-questions to expect:** How do you preserve ordering after repartitioning? What is your DLQ replay procedure?
**Trap:** Claiming exactly-once with no mention of the consumer side effect.

### Consistency and coordination

**[Medium] PACELC for a real system.**
"On Partition choose A or C; Else (normal operation) choose Latency or Consistency. DynamoDB default is PA/EL: available, low latency, eventually consistent. A bank ledger is PC/EC. The Else clause is the one people forget: most of the time there is no partition and you are still trading latency for consistency on every quorum read."
Staff signal: using the EL/EC clause.

**[Hard] What is wrong with `SETNX` as a distributed lock?**
"A single node is not fault-tolerant, and even Redlock has a correctness gap: a GC pause or clock skew lets a client hold a lock it believes valid past expiry, so two clients act at once. The fix is a fencing token, a monotonic number issued with the lock that the protected resource checks and rejects if stale (code in section 4). The lock alone is never sufficient." See [consensus](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md).
Staff signal: fencing tokens as the real safety mechanism.

**[Medium] Why avoid two-phase commit, and what instead?**
"2PC blocks: if the coordinator crashes after prepare, participants hold locks indefinitely, a synchronous availability killer across services. Use Saga: local transactions with compensating actions, coordinated by choreography (events) or orchestration (a central saga). You trade atomicity for availability and get eventual consistency." See [2PC](../../09-patterns/01-data-consistency/02-two-phase-commit.md) and [Saga](../../09-patterns/01-data-consistency/03-saga-pattern.md).
Staff signal: coordinator-crash blocking and compensation.

**Cross-questions to expect:** How does the resource issue and check tokens? How do you design a compensation that itself fails?
**Trap:** Presenting Redlock as safe without fencing.

### Scale and performance math

**[Medium] 100M-DAU photo app QPS and storage.** Worked in section 3: 231 writes/s average, 1,157/s peak, 36.5 PB/year.

**[Hard] Fan-out to 100 services, each p99 = 10 ms.** Worked in section 3: 0.99^100 is about 37%, so about 63% of requests see a tail call; hedge and reduce fan-out.

**[Medium] Requests per second for one server.** Worked in section 3: 200 threads / 0.05 s = 4,000 req/s, bounded by the utilization knee and downstream limits.

**Cross-questions to expect:** What peak multiplier and why? How do you hedge without doubling load? What is your connection pool limit?
**Trap:** Giving an average-only number and omitting peak and replication.

### Reliability

**[Hard] Retry policy for a flaky downstream.**
"Naive fixed retries cause retry storms: the downstream hiccups, everyone retries in lockstep, and the synchronized load keeps it down. Use exponential backoff with jitter, a retry budget (cap retries at about 10% of request volume, so retries add at most 10% load instead of multiplying it), and a circuit breaker that fails fast when the downstream is clearly down. Retry only idempotent operations." See [retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).
Staff signal: jitter, budget, breaker, idempotency gating.

**[Hard] Load-shedding strategy.**
"Shed before you fall over, by priority. Reject non-critical or batch traffic first, then degrade features (serve stale cache, drop personalization), then throttle by tier, and only then reject at the edge with 429 plus Retry-After. Use bounded queues so a full queue sheds immediately rather than queuing to death."
Staff signal: a priority ladder and bounded queues.

**[Medium] Preventing cascading failure.**
"Bulkheads, circuit breakers, and timeouts. Isolate resource pools per dependency so a slow service cannot exhaust all threads, trip a breaker on a failing dependency, and set aggressive timeouts so a hung call does not pin a thread. Without timeouts one slow dependency silently consumes your thread pool, the most common cascade." See [bulkhead](../../09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md).
Staff signal: the thread-pool-exhaustion cascade and bulkheads.

**Cross-questions to expect:** How do you size the retry budget? Which traffic is non-critical? How do you pick timeouts from latency percentiles?
**Trap:** Returning 503 as the entire shedding strategy.

### The "why" behind your own design

These interrupts catch people who memorized a diagram. Staff signal across all three: you volunteer the weakness and its cost before being pushed.

**[Medium] You put a queue there. What does it buy and cost?**
"Buys decoupling (the producer does not wait), buffering (absorbs spikes), and retry and durability. Costs eventual consistency (work is not done when the API returns), ordering complexity, and a DLQ and lag monitoring to own. If the operation must be synchronous for the user, a queue is the wrong tool."

**[Medium] You said "add a cache". What is your invalidation strategy, specifically?**
"TTL as a backstop plus event-driven invalidation on write. Pure TTL means staleness up to the TTL; pure event-driven means a missed event is permanent staleness. Combining them bounds worst-case staleness to the TTL even if an invalidation event is lost."

**[Hard] Where is the single point of failure in what you just drew?**
"[Name it before they do.] The [coordinator, primary, or gateway]. I would make it HA with a standby and automated failover, health-checked, and confirm failover is tested; an untested failover is a SPOF you have not discovered yet."

**Cross-questions to expect:** What is the cost of your queue in operational terms? What is the maximum staleness you accept?
**Trap:** Defending the design instead of naming its weakest point.

## 7. Takeaways & Connections

- 23 questions, every answer should carry a number, a trade-off, and the condition where the default breaks.
- Recurring staff signals: thresholds, interleavings, fencing tokens, jitter plus budget, partition-bounded parallelism, volunteering the SPOF.
- Drill against real problems: [HLD problems](../../05-hld-problems/README.md), timed with [Mock Interview Problems](./03-mock-interview-problems.md) and the [45-Minute Walkthrough](./06-45-minute-walkthrough.md).
- Foundation layer: [The "Gotcha" Question Bank](./02-interview-question-bank.md); numbers reference: [numbers to know](../../08-reference/numbers-to-know.md).
