---
module: "System Design / Building Blocks"
topic: "Caching Layer"
subtopic: "Cache-aside, write-through, write-behind, eviction, stampede, penetration, avalanche, hot keys"
prerequisites: ["../../01-foundations/03-database-foundations/01-databases.md", "../../08-reference/numbers-to-know.md"]
difficulty: "intermediate"
tags: ["caching", "redis", "memcached", "eviction", "cache-stampede", "performance"]
status: "unread"
---

# Caching Layer

```mermaid
flowchart LR
    C["Client"] --> A["App Server"]
    A -->|"1. GET key"| R["Redis (RAM, ~0.5 ms)"]
    R -->|"2a. hit"| A
    R -.->|"2b. miss"| A
    A -->|"3. SELECT on miss"| D["Database (disk, ~10 ms)"]
    D --> A
    A -->|"4. SET key + TTL"| R
```

## 1. The Problem & Intuition

[Databases](../../01-foundations/03-database-foundations/01-databases.md) answer from disk-backed pages and, as the latency numbers showed, memory is two to four orders of magnitude faster. A relational database answers from disk-backed pages, and a single node tops out at a few thousand to tens of thousands of queries per second. Real traffic is wildly skewed: a small set of profiles, product pages and feeds absorbs most reads. Without a cache, every one of those repeat reads pays the full database cost, and a traffic spike turns directly into database CPU saturation, queue growth, timeouts and an outage.

The mental model is a front-desk sticky note. The database is the basement archive: complete but slow. The cache is the note on the desk: tiny, but answered from RAM in well under a millisecond. The whole discipline of caching is deciding what goes on the note, when the note is allowed to lie (staleness), and what happens when the note runs out of room or is thrown away all at once.

Caches are layered, and each layer is a different trade of size, speed and shared visibility:

1. Browser/client cache.
2. CDN edge cache (see [CDN](../01-networking/05-cdn.md)).
3. Gateway or reverse-proxy cache.
4. In-process application cache (fastest, but per-instance and invisible to other instances).
5. Distributed cache (Redis/Memcached), the layer this lesson centers on.
6. Database buffer/query cache.
7. CPU caches (L1/L2/L3).

Pick the layer by its invalidation story, not its latency, because the layers you cannot invalidate are the ones that constrain the design:

| Layer | Latency | Invalidation | Use for |
|---|---|---|---|
| Browser | 0 ms | Impossible, TTL only | Static assets with hashed filenames |
| CDN | 10-50 ms | Purge API, minutes to propagate | Images, video, public pages |
| API gateway | ~1 ms | Direct | Full responses to identical requests |
| App-local (L1) | ~0.1 ms | Per server, no coordination | Hot keys, config |
| Distributed (Redis) | ~1 ms | Direct, immediate | Sessions, objects, query results |
| DB buffer pool | ~0.1 ms | Automatic | Free, already happening |

Since a browser entry cannot be purged, static assets get content-hashed filenames (`app.a1b2c3.js`): the name changes on every deploy and the stale entry is simply never requested again. Do not cache at every layer by reflex, because each layer adds a staleness window and an invalidation path to get wrong. Declining to cache, with a reason, is also a good answer: write-heavy and rarely read data (every write invalidates entries nobody reads), strict-consistency data such as balances and inventory, uniform random access (no working set, so hit rate stays near zero), and already-cheap queries (a 1 ms indexed lookup does not need a 1 ms cache).

## 2. First-Principles Mechanics

### Read strategies

| Strategy | Flow | Best for |
|---|---|---|
| **Cache-aside (lazy)** | App checks cache; on miss reads DB and populates cache | General purpose, most common |
| **Read-through** | Cache itself loads from DB on miss | Simpler app code, cache library owns loading |
| **Refresh-ahead** | Cache proactively refreshes entries before expiry | Hot data with predictable access |

Cache-aside only stores what is actually requested, which keeps RAM spent on useful data. Its cost is that the first requester of any key pays the miss, and that the app, not the cache, must handle invalidation.

### Write strategies

| Strategy | Flow | Gains | Costs |
|---|---|---|---|
| **Write-through** | Write cache and DB synchronously | Cache never stale | Write latency is the sum of two systems |
| **Write-behind (write-back)** | Write cache, flush to DB asynchronously | Very fast writes, batching (logs, counters, view counts) | Data lost if cache dies before flush |
| **Write-around** | Write DB only; cache fills on read | Avoids polluting cache with write-once data | First read after write always misses |

A common pairing is cache-aside for reads plus "update DB, then delete the cache key" for writes. Deleting beats updating because two concurrent writers can otherwise leave an older value in the cache.

Even delete-on-write leaves one race. A reader that missed holds the old value `v1` across the whole write:

```text
Reader A                  Writer B
GET cache -> miss
SELECT db -> v1
                          UPDATE db -> v2
                          DELETE cache
SET cache = v1            <- stale value lands AFTER the delete
```

The cache now holds `v1` while the DB holds `v2`, no TTL has fired and nothing self-corrects. A TTL only bounds how long you stay wrong; it does not prevent the stale write.

| Fix | Closes the window? | Cost |
|---|---|---|
| TTL | No, bounds staleness only | Simplest; wrong if correctness matters |
| Delete, do not update | No, shrinks it | Nearly free; still racy |
| Delayed double delete (delete, write DB, sleep ~50 ms, delete again) | Mostly | Hacky; a sleep in the write path |
| Versioned keys (`user:123:v7`, bump on write) | Yes, the old key is never read again | Key churn, memory until eviction |
| CDC invalidation (Debezium tailing the binlog) | Yes | Real infrastructure cost |

CDC is the strongest answer because invalidation becomes a consequence of the commit rather than something the writer must remember, and a failed invalidation is retried from the log. Never dual-write (`UPDATE db; SET cache`): if the second write fails the cache is wrong indefinitely, and concurrent writers have no ordering guarantee between their two writes. See [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md) and the [outbox pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md).

### Eviction

RAM is far smaller than the dataset (10 TB of data against a 10 GB cache is normal), so something must be discarded when memory is full.

| Policy | Evicts | Note |
|---|---|---|
| **LRU** | Least recently used | Industry default; Redis approximates it by sampling (`maxmemory-samples`), not exact ordering |
| **LFU** | Least frequently used | Better when popularity is stable; survives one-off scans |
| **FIFO** | Oldest inserted | Rarely right |
| **TTL** | Expired entries | Bounds staleness regardless of memory |
| **Random** | Random entry | Cheap baseline |

In Redis these map to `maxmemory-policy` values: `noeviction` (writes fail with an error, correct for a datastore and an outage for a cache), `allkeys-lru` (the default choice for a cache), `allkeys-lfu` (stable hot set; a one-off bulk scan would flush LRU's recency signal, but LFU notices those keys were read once), `volatile-lru` (LRU among keys that carry a TTL, for mixed cache and persistent data in one instance) and `volatile-ttl` (nearest expiry first, rarely right). Approximate LRU samples candidates because exact LRU would cost a linked-list update on every read.

Expiry and eviction are different mechanisms: TTL is a correctness bound you choose, eviction is a memory-pressure response the cache imposes. Redis expires lazily plus by sampling. A `GET` of an expired key deletes it and returns a miss (lazy), and an active cycle running `server.hz` (default 10) times per second samples 20 TTL-bearing keys per database and repeats immediately if more than 10% were expired (the 25% figure belongs to the CPU-time budget of a slow cycle, not the repeat trigger). Consequently an expired key nobody reads stays resident, so memory does not drop the moment TTLs fire and sizing that assumes prompt reclamation undersizes Redis. The same lazy-plus-sampling design is why you never schedule one timer per entry, since a million entries would mean a million timers. Choose the TTL from the staleness budget: what breaks if the value is N seconds old, how often does the source actually change, and is TTL the only correctness mechanism (as with an L1 cache, in which case keep it short). Always jitter it.

### Failure patterns that cache design must handle

- **Stampede (thundering herd):** one hot key expires and thousands of concurrent requests miss together and hit the DB. The DB slows, the refill responses time out, and the cache never repopulates, so the load persists.
- **Avalanche:** many keys expire at the same instant (for example a batch warmed together with the same TTL), producing a stampede across the whole keyspace.
- **Penetration:** requests for keys that do not exist always miss and always reach the DB. Attackers exploit this with random IDs. Cache-aside stores what the DB returns, and when the DB returns nothing there is nothing to store, so the cache is structurally unable to absorb reads for data that is not there. Cache a tombstone (`SET user:999 "__NULL__" EX 120`) with a deliberately short TTL, because a row created later would otherwise read as absent until expiry, and have the create path delete the tombstone (missing that is the same bug class as the race above). A tombstone fails against an attacker who never repeats a key, which is what a [Bloom filter](04-bloom-filter.md) of existing IDs is for: a negative answer is definitive, and a false positive merely triggers the normal lookup. Bloom filters cannot delete, so deletions need a periodic rebuild or a counting variant; that cost is why tombstones win unless the key space is huge and sparse.
- **Inconsistency:** cache and DB diverge. Mitigate with shorter TTLs, event-driven invalidation (often fed by [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md)), or write-through.
- **Hot key:** one key gets disproportionate traffic and saturates the single cache node that owns it. Consistent hashing sends one key to one node by construction, so adding nodes re-slices the ring but leaves that key hot, and the cluster's spare capacity is unreachable for it. Measure first (`redis-cli --hotkeys` or per-key metrics), then escalate: key splitting (store `celebrity:123:0` to `celebrity:123:9` and read a random suffix, costing 10x memory and 10 invalidations per write), an L1 in-process cache with a 1-5 s TTL that keeps the traffic off Redis entirely (staleness is bounded only by that TTL), and request coalescing.

### Stampede fixes compared

| Approach | Complexity | Stale reads during refresh? | Best for |
|---|---|---|---|
| Mutex / request coalescing | Medium | No (others wait) or brief stale | Critical data (prices, inventory) |
| Probabilistic early expiry (XFetch) | Low | No (refresh happens before expiry) | Read-heavy, high-traffic keys |
| TTL jitter | Very low | Brief | Large batch cache warming, avalanches |
| Stale-while-revalidate | Medium | Yes, bounded | Feeds, dashboards that tolerate staleness |

Probabilistic early expiry (the XFetch algorithm) recomputes early when `delta * beta * -ln(rand()) >= time_left`, where `delta` is how long a recompute takes. Expensive values start refreshing earlier, and with many concurrent readers one of them very likely volunteers before the entry actually expires.

The runnable comparison of LRU, LFU and FIFO hit ratios, plus a stampede with and without coalescing, is in [the cache policies and stampede lab](../../labs/03_cache_policies_and_stampede.py).

Request coalescing (single-flight) lets exactly one caller load a key while concurrent callers wait on its result. Locally, Caffeine's `cache.get(key, k -> db.load(k))` guarantees one loader per key, but with 50 servers that reduces 10,000 loads to 50, not to 1, so a fleet-wide guarantee needs the distributed mutex (`SET NX EX`), whose TTL must exceed a slow load or a second loader starts while the first is still running. Blocking waiters turns a database problem into a latency problem, which is why stale-while-revalidate keeps p99 flat. Jitter alone only fixes synchronized expiry; a genuinely hot single key still stampedes at its own expiry.

### Cache API design

Keep the cache contract to `get`, `put` and `invalidate`, with `Optional<V> get` because a miss is an expected outcome, not an error. Eviction order and access counts must not appear on the interface, or the policy is frozen into the published contract; inject it as a strategy (`new CacheImpl<>(capacity, policy)` with `Objects.requireNonNull(policy)`), so LRU to LFU is a constructor argument, and let the cache notify the policy (`recordAccess` on a hit, `evictCandidate` at capacity). Thread safety is the exception: callers' correctness depends on it, so document it on the interface. A `LoadingCache.get(key, loader)` that runs load-then-populate with single-flight makes stampede prevention a property of the type rather than something each caller remembers. Namespace keys (`user:12345:profile`, `v2:user:12345:profile` when the schema changes) and pre-warm predictable hot data on deploy to soften the cold start.

### What consistency can you promise?

Pick the guarantee from the data, not from the tooling. With cache-aside plus TTL you get eventual consistency bounded by the TTL plus the race above. With delete-on-write plus CDC you get "stale for roughly the replication lag" (tens to hundreds of ms). With write-through to a single primary you can reach read-your-writes for the writer, but readers on a lagging replica behind the cache can still repopulate it with old data, so reads that fill the cache should come from the primary, or carry a version check. For data where stale means wrong (balances, inventory decrements, permissions revocation), read the source of truth and use the cache only for display. A common compromise is read-your-writes by session: after a write, route that user's reads to the primary or bypass the cache for a few seconds.

### Redis versus Memcached

| Feature | Redis | Memcached |
|---|---|---|
| Data structures | Lists, sets, sorted sets, hashes, streams | Key-value only |
| Persistence | RDB + AOF | None |
| Replication / clustering | Built-in / Redis Cluster | External / client-side sharding |
| Pub/Sub, Lua scripting | Yes | No |
| Memory efficiency | Good | Slightly better for plain k/v |

Redis is fast for five reasons: data lives in memory, command execution is single-threaded (no lock contention or context switches), it multiplexes thousands of connections with epoll/kqueue, its data structures are tuned C, and the RESP wire protocol is trivial. Typical uses are caching, sessions, rate limiting, leaderboards (sorted sets) and pub/sub. Because one thread executes commands, a single slow command (`KEYS *`, a huge `SMEMBERS`) stalls every client.

## 3. Worked Numerical / Trace Example

Setup: peak 50,000 read QPS; 100 million cacheable objects at 1 KB each; cache read 0.5 ms, DB read 10 ms.

**Hit ratio against DB load.** The DB sees only misses:

| Hit ratio | DB QPS (`50,000 x (1 - h)`) | Mean latency (`h x 0.5 + (1 - h) x 10.5` ms) |
|---|---|---|
| 0% | 50,000 | 10.5 ms |
| 90% | 5,000 | 1.5 ms |
| 95% | 2,500 | 1.0 ms |
| 99% | 500 | 0.6 ms |

Moving from 90% to 99% hit ratio cuts DB load tenfold (5,000 to 500 QPS), which is why a few points of hit ratio matter more than they look. The miss path costs cache lookup plus DB (10.5 ms), which is why mean latency is computed with 10.5.

**RAM sizing.** Raw dataset: `100,000,000 x 1 KB = 100 GB`. Access skew (roughly 80% of traffic to 20% of keys) means caching the hot 20% can reach a high hit ratio: `20,000,000 x 1 KB = 20 GB`. Redis per-key metadata and allocator fragmentation add overhead, so budget about 1.5x: `20 GB x 1.5 = 30 GB`. Rather than one huge instance, shard across three 16 GB primaries (about 10 GB of data each, leaving headroom for fragmentation and growth) with a replica each; this also spreads the 50,000 QPS to roughly 17,000 per primary.

**Stampede trace.** Key `trending_feed` receives 10,000 req/s and its TTL expires at T=0. All 10,000 requests in that second see a miss, all query the DB (about 20x its comfortable load at 500 QPS), responses time out, nothing writes the key back, and misses continue. With a mutex, one request refills (say 80 ms) while the other 9,999 wait briefly or serve a stale copy: DB load stays at 1 query. With jitter of plus or minus 10% on a 300 s TTL, a batch of 100,000 keys expires over a 60 s span (about 1,667 expiries per second) instead of at one instant.

**Sizing from the working set.** Access is Zipfian, so size on the head of the distribution, not on stored data:

```text
1B tweets stored, avg 1 KB           -> 1 TB total
Daily active set ~5% of tweets       -> 50 GB
Top 20% of that serves ~80% of reads -> 10 GB working set
```

One 16 GB Redis node holds that, not 1 TB. Treat the 20/80 split as an assumption to validate, not a law. Hit rate is non-linear in value: 80% leaves 20% of DB load (5x reduction), 95% leaves 5% (20x), 99% leaves 1% (100x), so going from 95% to 99% removes another 5x of DB load for marginal memory, usually cheaper than a read replica.

**The tail caveat.** With a 1 ms hit and a 30 ms miss at 95% hit rate, the mean is `0.95 x 1 + 0.05 x 30 = 2.45 ms`, but p99 is the miss path at about 30 ms because the cache did nothing for it. A cache improves the average far more than the tail; if the question is p99, the answer is hedged requests, not a cache.

## 4. Minimal Code / Config / Execution Pattern

```python
import math
import random
import time

import redis


def get_with_lock(r: redis.Redis, key: str, fetch_fn, ttl: int = 300):
    """Mutex-based request coalescing: one caller refills, others wait briefly."""
    value = r.get(key)
    if value is not None:
        return value
    lock_key = f"lock:{key}"
    if r.set(lock_key, "1", nx=True, ex=5):  # atomic SET NX EX
        try:
            value = fetch_fn()
            r.setex(key, ttl, value)
            return value
        finally:
            r.delete(lock_key)
    for _ in range(10):  # lost the race: poll for the winner's result
        time.sleep(0.05)
        value = r.get(key)
        if value is not None:
            return value
    return fetch_fn()  # winner too slow: fall back to the source


def get_with_xfetch(r: redis.Redis, key: str, fetch_fn, ttl: int = 300, beta: float = 1.0):
    """Probabilistic early expiration: recompute before the TTL actually hits."""
    value = r.get(key)
    remaining = r.ttl(key)
    if value is not None and remaining > 0:
        delta = 0.1  # seconds a recompute typically takes; measure and store this in production
        if delta * beta * -math.log(random.random()) < remaining:
            return value
    value = fetch_fn()
    r.setex(key, jittered_ttl(ttl), value)
    return value


def jittered_ttl(base_ttl: int, spread: float = 0.1) -> int:
    """Spread expirations so entries written together do not expire together."""
    return int(base_ttl * (1 + random.uniform(-spread, spread)))
```

Redis memory policy for a pure cache:

```text
maxmemory 24gb
maxmemory-policy allkeys-lru     # use allkeys-lfu when popularity is stable
maxmemory-samples 5              # sample size for approximated LRU
```

Hot-key detection and key splitting:

```bash
redis-cli --hotkeys   # requires an LFU maxmemory-policy
```

```python
import random


def split_key_get(r, base_key: str, n: int = 10):
    """Read one of n replicas of a hot key so load spreads across cache nodes."""
    return r.get(f"{base_key}:{random.randrange(n)}")


def split_key_set(r, base_key: str, value, n: int = 10, ttl: int = 300):
    """Write all n replicas (n invalidations on update, n times the memory)."""
    for i in range(n):
        r.setex(f"{base_key}:{i}", ttl, value)
```

Single-flight loading cache (the LLD form of stampede prevention):

```java
private final ConcurrentHashMap<K, CompletableFuture<V>> inFlight = new ConcurrentHashMap<>();

public V get(K key, Function<K, V> loader) {
    V cached = store.get(key);
    if (cached != null) return cached;
    CompletableFuture<V> future = inFlight.computeIfAbsent(key, k ->
        CompletableFuture.supplyAsync(() -> {
            V value = loader.apply(k);
            store.put(k, value);
            return value;
        }));
    try {
        return future.join();
    } finally {
        inFlight.remove(key);
    }
}
```

`computeIfAbsent` is atomic, so exactly one thread creates the future and the rest join it.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Stampede | DB QPS spikes right when a popular key expires; timeouts | Many concurrent misses on one key | Mutex, XFetch, stale-while-revalidate |
| Avalanche | Periodic DB load cliffs at fixed intervals | Bulk-loaded keys share identical TTL | TTL jitter, staggered warming |
| Penetration | DB load high despite good hit ratio; many misses for absent IDs | Nonexistent keys are never cached | Cache nulls with short TTL, Bloom filter |
| Stale data | Users see old values after update | Missed or reordered invalidation | Delete-on-write, shorter TTL, CDC-driven invalidation |
| Hot key | One cache node at 100% CPU while others idle | Skewed key popularity | Replicate hot key, local in-process cache |
| Write-behind loss | Writes vanish after a cache crash | Dirty data not yet flushed | Use only for loss-tolerant data, or persist a write log |
| Cold start | DB overload after cache restart or failover | Empty cache, 0% hit ratio | Pre-warm, gradual traffic shift, replicas |
| Read/write race | Cache holds old value after an update, no TTL fired | Reader that missed writes its stale value after the writer's delete | Versioned keys or CDC invalidation; never dual-write |
| Tombstone outlived the row | Created record reads as absent | Null cached with long TTL or not cleared on create | Short tombstone TTL; delete it on the create path |
| Local single-flight only | N servers still send N loads | Coalescing is per process | Distributed mutex with lock TTL above load time |
| Lazy-expiry memory bloat | Memory stays high after TTLs fire | Expired keys are reclaimed only on access or sampling | Size for it; tune `server.hz`/eviction |
| Leaked policy in the API | Cannot swap LRU for LFU | Eviction order exposed on the interface | Inject policy as a strategy |
| Cache as source of truth | Data loss on eviction | App assumes entries persist | Treat cache as disposable; DB owns truth |

What breaks first in practice: not eviction or memory, but the cold cache. A restart, failover, or key-prefix change drops the hit ratio to zero and sends the entire read load at a database sized only for the miss traffic. Always ask what the database does at 0% hit ratio, and protect it with request coalescing, load shedding and [rate limiting](02-rate-limiting.md) on the miss path.

## 6. Interview Angles

**[Easy] What is the difference between cache-aside and write-through?**
In cache-aside the app loads data into the cache lazily after a miss, so only requested data is cached. In write-through the cache is updated synchronously with every database write, so reads are fresh but writes are slower.

**Cross-questions to expect:** When do you invalidate instead of update? What if the DB write succeeds and the cache delete fails?

**Trap:** Claiming write-through guarantees consistency; a crash between the two writes, or concurrent writers, can still diverge them unless done transactionally.

**[Medium] How do you size a cache and what hit ratio do you need?**
Estimate the hot working set (for example 20% of objects), multiply by object size and about 1.5x overhead, and size for the DB load you can tolerate: DB QPS equals total QPS times `(1 - hit ratio)`. At 50,000 QPS and a DB comfortable at 500 QPS, you need a 99% hit ratio.

**Cross-questions to expect:** What if the access pattern is uniform rather than skewed? How do you measure hit ratio per key class?

**Trap:** Sizing for the whole dataset instead of the working set, or ignoring per-key overhead.

**[Hard] A hot key expires and the database falls over. Design the fix end to end.**
Coalesce requests with a mutex (`SET NX EX`) so one caller refills while others wait or serve stale data, add XFetch so the refresh happens before expiry, and add TTL jitter so related keys do not expire together. Protect the DB with a concurrency limit on misses and a [circuit breaker](03-circuit-breaker.md). For extreme keys, replicate across nodes with a local cache.

**Cross-questions to expect:** What if the lock holder crashes? What lock TTL do you choose? How does this differ from avalanche and penetration?

**Trap:** Only adding a longer TTL, which delays rather than prevents the stampede and increases staleness.

**[Medium] Why is single-threaded Redis fast, and what is its main hazard?**
It avoids lock contention and context switches, keeps data in RAM, and multiplexes I/O with epoll. The hazard is that any O(N) command blocks every client.

**Cross-questions to expect:** How does Redis scale beyond one core? What is Redis Cluster's slot model?

**Trap:** Saying Redis is single-threaded so it cannot scale; it scales by sharding across processes.

**[Hard] Cache-aside under concurrency: how can the cache end up permanently wrong, and how do you close it?**
A reader that missed holds `v1` while a writer updates the DB to `v2` and deletes the key, then the reader sets `v1` after the delete. TTL only bounds the damage. Close it with versioned keys, or CDC so invalidation follows the commit and is retried from the log.

**Cross-questions to expect:** Why delete rather than update? What if the delete fails? Why is delayed double delete a hack?

**Trap:** Saying TTL fixes it, or dual-writing DB and cache.

**[Medium] Why not just add cache nodes to fix a hot key, and what do you do instead?**
Consistent hashing maps one key to one node, so extra nodes stay idle for it. Detect it with `redis-cli --hotkeys`, then split the key into N suffixed copies read at random (N times the memory, N invalidations) or add an L1 cache with a 1-5 s TTL.

**Cross-questions to expect:** What does splitting cost on writes? Why is the L1 TTL so short?

**Trap:** Naming a fix without measuring first.

**[Medium] Will a cache fix our p99?**
No. It improves the mean (2.45 ms at 95% hits in the example); p99 remains the miss path of about 30 ms.

**Cross-questions to expect:** How would you reduce tail latency instead?

**Trap:** Quoting the average as the SLO.

## 7. Takeaways & Connections

- Cache hit ratio directly sets database load; at scale, 90% to 99% is a tenfold reduction.
- Default to cache-aside with delete-on-write, LRU or LFU eviction, and jittered TTLs; add coalescing or XFetch for hot keys.
- Treat the cache as disposable and plan for the cold start, the failure that actually takes systems down.
- Size from the working set (a 1 TB store can need only about 10 GB of cache), and remember a cache lifts the mean, not p99.
- Pick cache layers by invalidation story; browsers cannot be purged, so rename (content hashes) instead.
- Penetration is a Bloom filter problem; hot keys are a replication problem; stale data is an invalidation problem.

Related lessons: [Cache policies and stampede lab](../../labs/03_cache_policies_and_stampede.py), [Queueing and Tail Latency](../../03-scaling/05-queueing-and-tail-latency.md), [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [Reverse Proxy](../01-networking/02-reverse-proxy.md), [Bloom Filter](04-bloom-filter.md), [Rate Limiting](02-rate-limiting.md), [Circuit Breaker](03-circuit-breaker.md), [Consistent Hashing](../03-data-partitioning/03-consistent-hashing.md) for sharding cache nodes, [CDN](../01-networking/05-cdn.md), [Numbers to Know](../../08-reference/numbers-to-know.md). Applied in: [Distributed Cache](../../05-hld-problems/03-hard/distributed-cache.md), [URL Shortener](../../05-hld-problems/01-easy/url-shortener.md), [Twitter / News Feed](../../05-hld-problems/02-medium/twitter-news-feed.md), [Typeahead Search](../../05-hld-problems/02-medium/typeahead-search.md).
