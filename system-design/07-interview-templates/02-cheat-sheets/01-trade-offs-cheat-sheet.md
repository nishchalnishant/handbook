---
module: "System Design / Interview Templates"
topic: "System Design Trade-offs Cheat Sheet"
subtopic: "CAP, latency vs throughput, SQL vs NoSQL, sync vs async, push vs pull, scaling, monolith vs microservices, stateless, normalization, caching strategies"
prerequisites: ["../../01-foundations/01-system-design-basics/01-fundamentals.md"]
difficulty: "intermediate"
tags: ["system-design", "trade-offs", "cap-theorem", "caching", "interview-templates", "cheat-sheet"]
status: "unread"
---

# System Design Trade-offs Cheat Sheet

```mermaid
flowchart LR
    R["Requirement (what the user must never see)"] --> Q{"Which axis is forced?"}
    Q -->|"Never wrong"| C["Consistency (CP, SQL, sync)"]
    Q -->|"Never down"| A["Availability (AP, NoSQL, async)"]
    Q -->|"Never slow"| L["Latency (cache, push, denormalize)"]
    C --> J["Justify and name the cost"]
    A --> J
    L --> J
```

## 1. The Problem & Intuition

Candidates lose interviews by declaring a technology "better": "Cassandra is faster", "microservices scale". Every one of those claims is true for one workload and false for another, and the interviewer's real question is whether you know which. Each decision in a design buys one property by paying for another, so the skill being tested is naming both sides: what the requirement forces, what you give up, and why that loss is tolerable here.

The pairs below recur in nearly every prompt. Learn each as a fork with a deciding question, not as a verdict. For a bank, "a stale balance" is a bug; for a feed, "a like that shows up two seconds late" is invisible. The same architecture cannot serve both, which is exactly why the trade-off exists.

## 2. First-Principles Mechanics

### 2.1 The forks and their deciding questions

| Fork | Option A buys | Option B buys | Deciding question |
|---|---|---|---|
| Consistency vs availability (CAP) | CP: no stale or conflicting reads, refuses service during a partition | AP: always answers, may diverge and reconcile later | What is the cost of a wrong answer versus no answer? |
| Latency vs throughput | Fast single response (small work units, hot paths in RAM) | High aggregate work per hour (batching, big buffers) | Is a human waiting? |
| SQL vs NoSQL | ACID, joins, ad-hoc queries | Horizontal write scale, flexible shape, key-based access | Are there multi-row invariants and relational queries? |
| Sync vs async | Caller gets the result now | Caller is released early; work survives slow dependencies | Must the user know the outcome in this request? |
| Push vs pull | Sub-second freshness | Simple, cacheable, stateless | Is minutes-old data acceptable? |
| Vertical vs horizontal scaling | One big box, trivial operations | Fault tolerance and no ceiling, needs a load balancer and partitioning | Does one machine still fit the load, and can you tolerate it dying? |
| Monolith vs microservices | One deploy, easy tests, no network between modules | Independent deploy and failure isolation, at the cost of distributed-systems problems | Is the team too large to share a codebase? |
| Stateful vs stateless | Local state is fast (games, sessions in memory) | Any server can take any request; scale by adding boxes | Can state live in a shared store or a signed token instead? |
| Normalized vs denormalized | One write location, no anomalies | Reads without joins | Is the workload write-correctness or read-latency bound? |
| Fan-out on write vs on read | Cheap reads: the timeline is precomputed (Twitter-style home feed) | Cheap writes: no per-follower copies, merge at read time | Is the follower count bounded? Celebrities force a hybrid |
| Batch vs stream | Simple, cheap, replayable (nightly jobs, Spark) | Seconds of freshness, harder state and ordering (Kafka plus Flink) | How old may the answer be? |

### 2.2 CAP in one scenario

A network partition separates two bank branches sharing one logical ledger. A CP system halts withdrawals on the side that cannot reach the quorum, so nobody can overdraw, but customers see errors. An AP system keeps both branches open; a customer withdraws \$100 at each and the merged ledger ends up at -\$100 until reconciliation. Pick CP for payments, inventory, seat booking; pick AP for feeds, likes, presence. Note that CAP only bites during a partition; the everyday trade-off is latency versus consistency (PACELC), covered in [consistency and conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md).

### 2.3 Sync, async, push, pull

Synchronous work holds a connection and a thread until the result exists, so latency adds up across hops and a slow dependency stalls the caller. Asynchronous work places a message on a queue, acknowledges, and lets workers drain at their own pace; it absorbs spikes and isolates failures but forces you to handle at-least-once delivery, ordering and status polling. Push (WebSocket, SSE) keeps a connection per client, giving instant delivery at the price of stateful gateways and reconnect storms; pull (polling) is stateless and cacheable but wastes requests and adds up to one polling interval of staleness. See [WebSockets and SSE](../../02-building-blocks/01-networking/06-websockets-sse.md) and [message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md).

### 2.4 Caching strategy trade-offs

| Strategy | Write path | Read path | Strength | Weakness |
|---|---|---|---|---|
| Cache-aside | App writes DB, invalidates key | App checks cache, on miss reads DB and fills | Default; cache failure degrades, never corrupts | Stale window; stampede on a hot miss |
| Write-through | App writes cache and DB together | Always hits cache | Cache never stale | Slower writes; caches data nobody reads |
| Write-behind | App writes cache, DB updated later | Hits cache | Fastest writes, batching | Data loss if the cache node dies before flush |

Cache-aside is the right default in most designs; reach for the others only with a stated reason. Details in the [caching layer](../../02-building-blocks/02-performance/01-caching-layer.md).

## 3. Worked Numerical / Trace Example

**Cache-aside average latency.** Cache lookup 0.5 ms, database read 10 ms, hit rate 90%. A hit costs 0.5 ms. A miss pays the failed lookup plus the database: 0.5 + 10 = 10.5 ms. Average = 0.9 × 0.5 + 0.1 × 10.5 = 0.45 + 1.05 = **1.5 ms**, versus 10 ms uncached, a 6.7x improvement. Raising the hit rate to 99% gives 0.99 × 0.5 + 0.01 × 10.5 = 0.60 ms. The database also sees 10% of the reads (or 1%), which is usually the real win.

**Sync versus async checkout.** Three downstream steps (payment 200 ms, inventory 150 ms, email 400 ms) run serially: the user waits 200 + 150 + 400 = 750 ms. Keep payment and inventory synchronous because the user must know the outcome (350 ms), and push email onto a queue: the user waits **350 ms** and an email provider outage no longer fails checkouts.

**Horizontal sizing.** 100M DAU x 5 requests/day = 500M/day ÷ 86,400 = about 5,787 average QPS; peak at 3x is about 17,400 QPS. At 5,000 QPS per stateless server that is 4 servers (17,400 ÷ 5,000 = 3.5, rounded up), plus 1 for N+1 redundancy = 5. With vertical scaling you would need one machine sustaining the whole 17,400 QPS and an outage would take everything down. Full method in [capacity estimation](02-capacity-estimation.md).

**Sharding to fit write throughput.** A single primary sustains roughly 10,000 writes/s; the product peaks at 40,000. Splitting 4 ways gives 10,000 per shard, no headroom, so use 8 shards (5,000 each, 50% headroom). Cost: cross-shard joins and transactions become application problems.

## 4. Minimal Code / Config / Execution Pattern

Cache-aside versus write-through, with dictionaries standing in for Redis and the database:

```python
import time

cache: dict = {}
db: dict = {"user:1": {"name": "Ada"}}
TTL_SECONDS = 300


def read_cache_aside(key):
    entry = cache.get(key)
    if entry and entry["expires"] > time.time():
        return entry["value"]                      # hit
    value = db.get(key)                            # miss: go to source of truth
    if value is not None:
        cache[key] = {"value": value, "expires": time.time() + TTL_SECONDS}
    return value


def write_cache_aside(key, value):
    db[key] = value                                # DB first: it is the truth
    cache.pop(key, None)                           # invalidate, do not update


def write_through(key, value):
    db[key] = value
    cache[key] = {"value": value, "expires": time.time() + TTL_SECONDS}
```

Invalidate rather than update in cache-aside: two racing writers can leave a stale value if both update the cache, but a delete is idempotent.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Picking AP for money | Double spend or negative balance after a partition | Eventual consistency applied to an invariant | CP store or single-writer ledger; see [saga](../../09-patterns/01-data-consistency/03-saga-pattern.md) |
| Cache stampede | DB spikes when a hot key expires | Many readers miss simultaneously | Request coalescing, jittered TTL, early refresh |
| Stale cache after write | Users see old data past the TTL | Update-in-cache race, or missed invalidation | Invalidate on write; short TTL as backstop |
| Write-behind data loss | Acknowledged writes vanish after a cache crash | Dirty entries only in RAM | Replicated cache with a durable log, or avoid for critical data |
| Premature microservices | Slow delivery, cascading timeouts, no one owns the whole flow | Network boundaries introduced before team or scale needed them | Modular monolith first; split at real team seams |
| Sticky sessions | One server overloaded; deploys log users out | State held in process memory | Externalize to Redis or a signed token (JWT) |
| Polling storm | Backend QPS dominated by "anything new?" calls | Short poll intervals at large client counts | Long polling, SSE or WebSockets; or lengthen the interval and cache |

**What breaks first in practice:** consistency assumptions after you scale out. A design that was correct on one primary silently becomes wrong with read replicas (read-your-writes violations) or a cache (stale reads). Name the staleness window and the user-visible effect for every replica or cache you add.

## 6. Interview Angles

**[Easy] How do you choose between SQL and NoSQL?**
Start from the access pattern and the invariants. If you need multi-row transactions, joins and ad-hoc queries (payments, orders), use a relational database. If you need to absorb very high write volume, key-based lookups or a flexible shape (feeds, logs, sensor data) and can accept eventual consistency, a NoSQL store fits. State the cost: you lose joins and ACID across partitions, so queries must be designed up front.
**Cross-questions to expect:** "Can Postgres scale writes?" (read replicas, then sharding or partitioning); "Can NoSQL do transactions?" (limited, per partition; DynamoDB has transactions with caveats).
**Trap:** saying "NoSQL because it scales". Relational systems scale a long way, and the honest reason must be an access pattern.

**[Medium] When would you choose availability over consistency, and what do you do about the conflicts?**
When a wrong answer costs less than no answer: social feeds, like counters, presence, shopping carts. Accept divergence during partitions and reconcile with last-write-wins, version vectors or CRDTs, and make operations idempotent so retries are safe.
**Cross-questions to expect:** "What is read-your-writes and how do you give it?" (route a user's reads to their writer or use a session token); "How does a Dynamo-style quorum work?" (R + W > N).
**Trap:** treating CAP as a permanent label. A system can be strongly consistent for the checkout path and eventually consistent for recommendations.

**[Hard] The interviewer says "make it faster" on a design with a cache, a database and a queue. How do you reason about the trade-off space?**
Measure where time goes first (p99, not average). If reads dominate, raise hit rate or add a CDN or denormalize; if writes dominate, batch, shard or move to async with write-behind semantics; if tail latency dominates, look at fan-out and timeouts and hedge requests. Each lever has a price: more cache means staleness, more async means eventual status, denormalization means fan-out writes. Choose the lever whose price the requirements already allow.
**Cross-questions to expect:** "What if staleness is not allowed?" (write-through or invalidate with versioning); "Latency or throughput?" (batching raises throughput and latency together).
**Trap:** optimizing average latency while the SLO is on p99.

**[Medium] Monolith or microservices for a new product?**
Monolith first: one deploy, local calls, simple transactions. Split when team size makes shared ownership slow, or when one component needs independent scaling or isolation. Splitting adds network failure modes, distributed transactions and operational overhead.
**Cross-questions to expect:** "How do you split safely?" (strangler fig, see [strangler fig](../../09-patterns/03-migration-and-pitfalls/01-strangler-fig.md)).
**Trap:** drawing 12 services for a 10,000-user product.

## 7. Takeaways & Connections

- Every claim of the form "X is better" is incomplete; say "X because the requirement is Y, at the cost of Z".
- CP for money and inventory, AP for feeds and counters; the daily trade-off is latency versus consistency.
- Cache-aside by default; invalidate on write; quote the stale window.
- Async only where the user need not know the outcome now; keep payment-like steps synchronous.
- Stateless services, horizontal scale, monolith first.

Related: [capacity estimation](02-capacity-estimation.md), [database selection](03-database-selection-tree.md), [architecture by scale](04-architecture-by-scale.md), [concept to problem map](05-concept-to-problem-map.md), [sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [replication](../../02-building-blocks/03-data-partitioning/02-replication.md). Practice on [URL shortener](../../05-hld-problems/01-easy/url-shortener.md), [rate limiter](../../05-hld-problems/01-easy/rate-limiter.md) and [payment system](../../05-hld-problems/03-hard/payment-system.md).
