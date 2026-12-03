---
module: "System Design / HLD Problems"
topic: "Distributed Cache"
subtopic: "Consistent hashing with vnodes, async vs quorum replication, sampled LRU and TTL expiry, hot keys, cache warming"
prerequisites: ["../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md", "../../02-building-blocks/02-performance/01-caching-layer.md"]
difficulty: "advanced"
tags: ["hld", "distributed-cache", "consistent-hashing", "eviction", "redis", "memcached", "hot-key"]
status: "unread"
---

# Design a Distributed Cache

```mermaid
flowchart LR
    A["App + client library (ring)"] -->|"hash(key) to owner"| P["Primary node"]
    P -->|"async replicate"| R1["Replica 1"]
    P -->|"async replicate"| R2["Replica 2"]
    A -.->|"miss: cache-aside"| DB["Database (source of truth)"]
    N["Gossip (1 s)"] --- P
    N --- R1
```

## 1. The Problem & Intuition

One Redis box holds maybe 100-250 GB and tops out near 100K ops/s on its single event-loop thread. The goal is a cache fleet that holds terabytes, serves a million-plus ops/s at sub-millisecond P99 (GET under 1 ms, SET under 2 ms), survives node loss, and grows without a miss storm. Functional needs: GET/SET/DELETE with TTL, LRU-style eviction when memory is full, partitioned data, replication, and atomic ops (INCR, SETNX).

The naive scheme `node = hash(key) % N` fails exactly when you need it most. Going from 3 to 4 nodes remaps about 75% of keys (and 80 to 81 remaps about 99%), so the whole cache goes cold at once and every request stampedes the database. The design is therefore about minimizing churn: consistent hashing for placement, replication for failure, sampled approximations for eviction and expiry so the hot path stays lock-light, and explicit handling for hot keys, because uniform key hashing does not mean uniform load.

For the single-node internals (data structures, persistence, cluster slots) see [Redis Internals](../../04-advanced-topics/03-internals/04-redis-internals.md); this lesson is the cluster design around them.

## 2. First-Principles Mechanics

### Placement: consistent hashing with vnodes

Hash nodes onto a 0 to 2^32 ring at many positions each (`hash(node_id:i)` for i in 1..150); a key belongs to the first position clockwise from `hash(key)`. Adding a node steals only the arcs it lands on (about 1/N of keys); removing one hands its keys to successors. Without vnodes, an unlucky placement gives one node a huge arc and a failed node dumps everything on exactly one successor; with about 150 vnodes both distribution and failure redistribution are smooth, and the re-warm load is spread across many neighbors in parallel. Redis Cluster uses a fixed 16,384 hash-slot variant of the same idea: slots, not ring positions, are assigned to nodes and migrated. Details in [Consistent Hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md).

### Replication and consistency as a dial

| Mode | Write path | Durability | Latency |
|---|---|---|---|
| Async (W=1) | Primary acks immediately, replicates in background | RPO > 0: crash inside replication window loses acked writes | Lowest |
| Quorum (W=2, R=2, N=3) | Primary waits for 1 replica ACK; read from primary + 1 replica, take highest version | W+R>N reads see latest write | Higher |

For a cache the database is the source of truth, so a lost write just means a re-fetch: async is usually correct. Reserve quorum for keys where staleness is expensive (rate-limit counters, session tokens) and state the RPO out loud. Read repair fixes a stale replica asynchronously on quorum reads. Failure detection is gossip-based (about 1-2 s); the replica with the highest replication offset is promoted and clients refresh routing. See [Replication](../../02-building-blocks/03-data-partitioning/02-replication.md).

### Eviction and expiry are sampled approximations

Exact LRU needs a list update on every GET (write on read, under a lock), which becomes the bottleneck at 1M ops/s. Redis stores a small per-key access clock, samples about 10 keys on eviction, and evicts the oldest: near-LRU for a few bytes per key, and a slightly wrong victim only costs one extra miss. Policies: `allkeys-lru` for a pure cache, `allkeys-lfu` for skewed popularity, `volatile-lru` to evict only keys with a TTL, `allkeys-random` for no bookkeeping. TTL uses the same trick: lazy expiry on access plus a background sweep that samples random keys every 100 ms and repeats while over 25% are expired, bounding wasted memory without a full scan.

### Hot keys

Hashing balances keys, not traffic. One celebrity key can saturate one node's thread. Mitigations: an in-process micro-cache with a 1-5 s TTL in each app server (absorbs most reads before the network), and key splitting (`hot:{key}:{0..k-1}`, write all copies, read a random one) which spreads load over k nodes at the cost of k-fold write and memory. Detect them with sampled per-key counters or server-side hot-key stats. Reads on replicas are another lever when staleness is tolerable.

### Cache patterns and failure posture

Cache-aside (app checks cache, on miss loads from DB and populates) is the default because the cache never holds data the DB lacks. Write-through keeps cache and DB aligned at the cost of write latency; write-behind is fast but risks data loss. Wrap the cache in a circuit breaker ([Circuit Breaker](../../02-building-blocks/02-performance/03-circuit-breaker.md)) so cache unavailability falls through to the DB, with the DB protected by limits on fall-through rate.

## 3. Worked Numerical / Trace Example

Inputs: 10 TB cached data, 1M reads/s, 100K writes/s, 1 KB average entry.

**Capacity.** 10 TB / 1 KB = 10B entries. With 128 GB nodes: 10 TB / 128 GB = 78, round to 80 primaries (usable memory is lower after allocator overhead and `maxmemory` headroom, so plan about 25% more in practice, roughly 100 nodes). With one replica each, double it: 160 nodes at the simple count.

**Per-node load.** Reads 1M / 80 = 12,500/s; writes 100K / 80 = 1,250/s. A GET costs about 5 microseconds CPU plus about 100 microseconds network, so one thread can do about 100K ops/s: each node runs at about 14% of one thread. Network: 12,500 x 1 KB = 12.5 MB/s per node, 1 GB/s across 80 nodes (a 10 GbE NIC handles 1.25 GB/s); at a 5x surge, 62.5 MB/s per node, 5 GB/s aggregate, still fine per node.

**Ring.** 80 nodes x 150 vnodes = 12,000 ring positions. Adding node 81 moves 1/81 = about 1.2% of keys, about 123M entries, versus about 98.8% (about 9.9B) under modulo.

**Why many small nodes.** A single node failure loses 1/80 = 1.25% of capacity (and the replica covers it) versus 12.5% with 8 large hosts; Redis is single-threaded per shard and degrades with NUMA effects on very large machines.

**Latency budget.** In-DC RTT is 0.1-0.3 ms plus about 0.05 ms processing, so P50 is about 0.3-0.5 ms; cross-DC adds 5-50 ms, so the cache must be co-located with the app tier.

**Failover trace.** Primary P7 dies. Gossip marks it failed in about 1-2 s. Replica R7 (highest offset) is promoted; clients get the new route. Writes acked by P7 but not yet replicated (typically milliseconds' worth) are lost; those keys miss and reload from the DB. The ring segment for P7 is only 1.25% of keys, so DB load rises about 1.25% x miss cost, not a storm.

## 4. Minimal Code / Config / Execution Pattern

```python
import bisect
import hashlib


def _h(s: str) -> int:
    # Stable across processes (Python's built-in hash() is randomized per process).
    return int(hashlib.md5(s.encode()).hexdigest(), 16) % (2 ** 32)


class ConsistentHashRing:
    def __init__(self, vnodes: int = 150):
        self.vnodes = vnodes
        self.ring = {}            # position -> node_id
        self.sorted_keys = []

    def add_node(self, node_id: str) -> None:
        for i in range(self.vnodes):
            self.ring[_h(f"{node_id}:{i}")] = node_id
        self.sorted_keys = sorted(self.ring)

    def remove_node(self, node_id: str) -> None:
        self.ring = {p: n for p, n in self.ring.items() if n != node_id}
        self.sorted_keys = sorted(self.ring)

    def get_node(self, cache_key: str) -> str:
        idx = bisect.bisect_right(self.sorted_keys, _h(cache_key)) % len(self.sorted_keys)
        return self.ring[self.sorted_keys[idx]]

    def replicas(self, cache_key: str, n: int = 3):
        """First n distinct physical nodes clockwise: primary then replicas."""
        start = bisect.bisect_right(self.sorted_keys, _h(cache_key))
        seen = []
        for i in range(len(self.sorted_keys)):
            node = self.ring[self.sorted_keys[(start + i) % len(self.sorted_keys)]]
            if node not in seen:
                seen.append(node)
            if len(seen) == n:
                break
        return seen


def get_with_cache_aside(cache, db, key, ttl=3600):
    value = cache.get(key)
    if value is None:
        value = db.load(key)
        if value is not None:
            cache.set(key, value, ex=ttl)
    return value
```

```text
# redis.conf essentials for a pure cache
maxmemory 100gb
maxmemory-policy allkeys-lru
maxmemory-samples 10
replica-read-only yes
```

Wire protocol (RESP): `SET user:123 <v>` is `*3\r\n$3\r\nSET\r\n$8\r\nuser:123\r\n$45\r\n<value>\r\n` answered by `+OK\r\n`; a missing GET returns `$-1\r\n`.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Miss storm on resize | DB CPU spikes after adding nodes | Modulo hashing remaps most keys | Consistent hashing / slots, gradual slot migration |
| Hot key | One node at 100% CPU, others idle | Skewed access, not skewed hashing | Local micro-cache, key splitting, replica reads |
| Cache stampede | DB overload when a popular key expires | Many concurrent misses | Request coalescing / single-flight, jittered TTLs, stale-while-revalidate |
| Lost writes on failover | Stale or missing recent keys | Async replication, RPO > 0 | Accept for cache; quorum only for critical keys |
| Split brain | Two primaries accept writes | Partition plus eager promotion | Majority-based failover (cluster quorum), fencing |
| Eviction thrash | Hit rate collapses | Working set exceeds memory | Resize, TTL tuning, LFU for skew, shrink values |
| Big key | Latency spikes on one node | Single huge value blocks the thread | Cap value size, split, async delete (`UNLINK`) |
| Cold restart | DB overwhelmed | Empty cache | Warm from replica/snapshot, ramp traffic, rate-limit fall-through |

**What breaks first in practice:** hot keys and stampedes, not capacity. Averages across 80 nodes look idle while one node melts; and the expiry of one popular key sends thousands of identical queries to the database.

## 6. Interview Angles

**[Easy] Why is `hash(key) % N` bad for a cache and what does consistent hashing fix?**
Changing N remaps nearly all keys, cold-starting the whole cache. Consistent hashing remaps only about 1/N of keys, because only the arc owned by the new or removed node changes hands.
**Cross-questions to expect:** What are vnodes for? How do replicas get chosen? What does Redis Cluster do instead?
**Trap:** Citing "even distribution" as the reason; the point is bounded churn.

**[Medium] Compare LRU and LFU, and explain how Redis implements LRU at 1M ops/s.**
LRU suits temporal locality; LFU suits a stable popular set and resists scan pollution. Exact LRU needs a list update on every read; Redis stores a per-key clock, samples about 10 keys, evicts the oldest. TTLs use lazy expiry plus a sampled sweep (repeat while over 25% expired).
**Cross-questions to expect:** Why not a perfect list? How does `maxmemory-samples` trade accuracy for CPU? What does `volatile-*` do?
**Trap:** Describing the textbook doubly-linked-list LRU as what production systems do.

**[Hard] Choose a replication strategy for N=3. What are the failure semantics?**
Default to async (W=1): lowest latency, RPO > 0, fine because the DB can recompute. For keys where stale reads are costly, W=2/R=2 so W+R>N, at the price of a replica round trip per write and unavailability if two nodes are down. Failover: gossip detection in 1-2 s, promote the highest-offset replica, clients re-route; acked-but-unreplicated writes are lost. Use majority-based election and fencing to avoid split brain.
**Cross-questions to expect:** What if the old primary returns? How do you detect a stale replica? Would you use consensus (Raft) for a cache? (Rarely: cost not worth it, see [Consensus Algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md).)
**Trap:** Promising "zero data loss" with async replication.

**[Hard] A single key gets 500K reads/s and a node falls over. What do you do?**
Add a per-app-server micro-cache with a 1-5 s TTL (absorbs most reads); split the key into k copies and read a random copy; route reads to replicas if staleness is tolerable; detect hot keys by sampling. Beware cost: splitting multiplies write and memory by k and complicates invalidation (delete all k).
**Cross-questions to expect:** How do you detect hot keys automatically? How do you invalidate k copies atomically? What about hot writes?
**Trap:** "Add more nodes": it does not help, since the key still hashes to one.

## 7. Takeaways & Connections

- Consistent hashing minimizes churn to protect the database; vnodes make both balance and failover smooth.
- Replication is a dial: async for recomputable data, quorum only where staleness hurts; always state RPO.
- Eviction and expiry are sampled approximations chosen to keep the read path cheap.
- Capacity is rarely the issue; hot keys, stampedes, and cold restarts are.

Related: [Consistent Hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md) · [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md) · [Replication](../../02-building-blocks/03-data-partitioning/02-replication.md) · [Redis Internals](../../04-advanced-topics/03-internals/04-redis-internals.md) · [Consistency & Conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md) · [Key-Value Store](../01-easy/key-value-store.md) · [CDN Design](cdn-design.md) · [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md) · [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md)
