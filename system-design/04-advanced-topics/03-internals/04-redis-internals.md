---
module: "System Design / Advanced Topics"
topic: "Redis Internals"
subtopic: "Single-threaded event loop, data structures, RDB/AOF persistence, eviction, replication, Cluster slots"
prerequisites: ["../../02-building-blocks/02-performance/01-caching-layer.md", "01-index-structures.md"]
difficulty: "intermediate"
tags: ["redis", "caching", "persistence", "cluster", "eviction", "internals"]
status: "unread"
---

# Redis Internals

```mermaid
flowchart LR
    C["Clients (many sockets)"] --> EL["Event loop (epoll)"]
    EL --> CMD["Command execution (single thread)"]
    CMD --> MEM["In-memory dict + data structures"]
    CMD --> AOF["AOF buffer (fsync policy)"]
    MEM -->|"fork() + copy-on-write"| RDB["RDB snapshot"]
    CMD --> REP["Replication stream to replicas"]
```

## 1. The Problem & Intuition

The [caching layer](../../02-building-blocks/02-performance/01-caching-layer.md) lesson says to put hot data in RAM in front of the database; Redis is the most common place that RAM lives, and this lesson explains why it is fast and where it bites.

Reading a profile from a disk-backed database costs milliseconds because of disk seeks, buffer-pool management and lock coordination. If hot data fits in RAM, the work shrinks to a hash lookup measured in microseconds. Redis takes that to its logical end: all data lives in memory, in purpose-built data structures, and commands execute on a **single thread**. That sounds like a waste of a 64-core machine, but locks and context switches are what cost multi-threaded in-memory stores their throughput; with one executor, every command is atomic for free and a single core can serve on the order of 100,000 operations per second.

The price is that RAM is finite and volatile. Everything interesting about Redis internals follows from three questions: what happens when memory fills (eviction), what happens when the power fails (RDB and AOF), and what happens when one core or one node is not enough (replication and Cluster).

## 2. First-Principles Mechanics

### Event loop and threading

Redis multiplexes thousands of client sockets with `epoll`/`kqueue`: the OS reports which sockets are readable, the loop reads a command, executes it to completion, and writes the reply. Because data is in RAM, a typical command takes microseconds, so the single thread keeps up. Modern Redis (6+) can use extra I/O threads (`io-threads`, off by default) for socket reads and writes, which helps when network parsing rather than command execution is the bottleneck, and background threads for lazy freeing and fsync, but **command execution remains single-threaded**. Consequence: one slow command blocks every client.

### Data structures

The keyspace is a hash table (`dict`) with incremental rehashing: when it grows, buckets migrate gradually so no single operation stalls. Values are typed objects with compact encodings: strings (SDS; short ones embedded), lists (listpack/quicklist), hashes and sets (listpack when small, hash table when large), sorted sets (skiplist plus hash table, giving O(log N) rank and range operations, ideal for leaderboards), plus streams, bitmaps and HyperLogLog. Small collections use packed encodings to save memory, then convert when they pass size thresholds: hashes, lists and sorted sets stay in a listpack up to 128 entries or 64 bytes per value (`hash-max-listpack-entries`, `hash-max-listpack-value` and siblings), sets of integers use a compact sorted `intset` up to 512 entries, and past those limits the encoding converts to a hash table or skiplist, which can multiply memory per element several times. Storing a million small objects as one hash per object (under the listpack limits) is therefore often far cheaper than a million top-level keys.

### Persistence: RDB and AOF

| | RDB snapshot | AOF (append-only file) |
|---|---|---|
| Mechanism | `fork()` child writes a point-in-time dump using copy-on-write | Every write command appended to a log, replayed on restart |
| Data at risk | Everything since the last snapshot (minutes) | `always`: none; `everysec` (default): about 1 s; `no`: OS decides |
| Restart speed | Fast (load binary dump) | Slower (replay), mitigated by AOF rewrite |
| Cost | `fork()` stall and copy-on-write memory growth | fsync latency, log growth until rewrite |

Production setups often enable both: AOF for durability, RDB for fast backups. AOF rewrite compacts the log by writing the current state instead of the full command history.

### Eviction (`maxmemory`)

| Policy | Behaviour | Use for |
|---|---|---|
| `noeviction` | Reject writes when full | Redis as a database |
| `allkeys-lru` / `allkeys-lfu` | Evict least recently or frequently used keys | Pure cache |
| `volatile-lru` / `volatile-ttl` | Evict only keys that have a TTL | Mixed cache and persistent keys |

LRU and LFU are **approximate**: Redis samples a few keys (default 5) and evicts the best candidate, keeping it O(1). Mixing cache and source-of-truth data in one instance is a trap: the eviction policy that protects the cache can delete persistent keys, and `noeviction` can reject cache writes. Use separate instances.

### Replication, Sentinel, Cluster

Replication is asynchronous by default: a new replica receives a full RDB transfer, then the primary streams its command log to it, and a briefly disconnected replica does a **partial resync** from the in-memory replication backlog (`repl-backlog-size`, 1 MB by default, usually worth raising) using the replication ID and offset. Because it is asynchronous, so a failover can lose the last few acknowledged writes, and replica reads are eventually consistent. **Sentinel** monitors a primary and promotes a replica (HA, not sharding). **Redis Cluster** shards the keyspace into **16,384 hash slots** (`CRC16(key) mod 16384`); each primary owns a range of slots. Nodes talk over a gossip **cluster bus** (client port + 10000), detect failure by majority vote of primaries, and promote a replica of the failed primary; if a slot range has no reachable owner the cluster stops accepting writes for it (`cluster-require-full-coverage`). Resharding moves slots online: during migration a client may get `ASK` redirects for keys already moved, which unlike `MOVED` is a one-off redirect and does not update the slot map. Multi-key commands, transactions and Lua scripts only work when all keys are in one slot, which you force with **hash tags** (`{user123}:profile`, `{user123}:cart`).

### Atomicity

Each command is atomic. Lua scripts and `MULTI`/`EXEC` run without interleaving, which is how rate limiters and token buckets perform check-and-set safely ([Rate limiting](../../02-building-blocks/02-performance/02-rate-limiting.md)). `MULTI`/`EXEC` is isolation without rollback: a command that fails at runtime does not undo the others.

## 3. Worked Numerical / Trace Example

### Memory per key (10 million small string keys)

Key `user:000001234` style, 20 bytes; value 100 bytes. Approximate costs on a 64-bit build with jemalloc size classes (verify with `MEMORY USAGE key`; encodings vary by version):

```text
Key string (SDS): 3-byte header + 20 + 1 NUL = 24 B  -> jemalloc class 32 B
redisObject      : 16 B
Value (raw SDS)  : 3 + 100 + 1 = 104 B                -> jemalloc class 112 B
dictEntry        : 24 B (key ptr, value ptr, next)    -> class 32 B
Per key subtotal : 32 + 16 + 112 + 32                 = 192 B
Hash table slots : 10M keys -> 2^24 = 16,777,216 buckets x 8 B = 134 MB total

Total: 10,000,000 x 192 B = 1.92 GB, plus 0.134 GB buckets = ~2.05 GB
Raw payload (120 B x 10M) = 1.2 GB, so overhead is roughly 70%
```

During an incremental rehash both old and new tables exist briefly, and an RDB `fork()` under heavy writes can inflate memory toward 2x through copy-on-write. Plan for about 2.1 GB of live data, but provision 4 GB or more of RAM and set `maxmemory` below physical memory. Values of 44 bytes or less use an embedded string and save a separate allocation.

### Cluster slot routing trace

```text
Key "{user123}:cart" -> hash tag "user123" -> CRC16 mod 16384 = slot 5649 (illustrative)
Slot 5649 owned by Primary B (range 5461-10922).
Client sends GET to Primary A -> A replies "MOVED 5649 B:6379"
Client updates its slot map, retries on B. Later requests go straight to B.
```

## 4. Minimal Code / Config / Execution Pattern

```text
# redis.conf essentials
maxmemory 4gb
maxmemory-policy allkeys-lfu
appendonly yes
appendfsync everysec
save 900 1
save 300 10
```

Atomic fixed-window limiter in Lua (runs without interleaving):

```lua
-- KEYS[1] = counter key, ARGV[1] = limit, ARGV[2] = window seconds
local current = redis.call('INCR', KEYS[1])
if current == 1 then
  redis.call('EXPIRE', KEYS[1], tonumber(ARGV[2]))
end
if current > tonumber(ARGV[1]) then
  return 0
end
return 1
```

```python
import redis

r = redis.Redis(host="localhost", port=6379)
LIMITER = open("limiter.lua").read()
allow = r.register_script(LIMITER)

def is_allowed(user_id: str, limit: int = 100, window: int = 60) -> bool:
    return allow(keys=[f"rl:{user_id}"], args=[limit, window]) == 1

# Never KEYS * in production; iterate with a cursor
for key in r.scan_iter(match="rl:*", count=1000):
    pass
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Latency spikes every few minutes | p99 jumps during snapshots | `fork()` plus copy-on-write for RDB/AOF rewrite on a large dataset | Memory headroom, snapshot on a replica, tune save points |
| Whole server stalls | All clients slow at once | O(N) command (`KEYS *`, big `SORT`, huge `LRANGE`) on the single thread | Use `SCAN`, cap collection sizes, review slowlog |
| Data silently disappears | "Persistent" keys missing | Eviction policy dropped them under memory pressure | Separate cache and data instances, `noeviction` for data |
| Lost writes on failover | Recent writes absent after promotion | Asynchronous replication | `WAIT`, accept the window, or use a CP store |
| Throughput dips with `fsync always` | Write latency rises | Per-command disk sync | `everysec` unless zero loss is required |
| Hot key | One shard saturated, others idle | A key lives on one slot on one core | Client-side cache, key splitting, replicas for reads |
| Unsafe distributed lock | Two holders after GC pause or clock skew | Redlock lacks fencing guarantees | Fencing tokens, or a CP coordinator ([Distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md)) |

What breaks first in practice is memory, not CPU: unbounded keys without TTLs, large values, and fork-time copy-on-write push the box into eviction or the OOM killer long before one core saturates. Redis locks are fine for efficiency (avoid duplicate work) but not for correctness (prevent double-spend).

## 6. Interview Angles

**[Easy] Redis is single-threaded. How does it serve 100,000 connections?**
An event loop with I/O multiplexing (`epoll`): the OS signals ready sockets, and the thread executes each microsecond-scale command to completion with no locks or context switches.
**Cross-questions to expect:** Why doesn't it use more cores? What do I/O threads do in Redis 6+?
**Trap:** Saying the whole process is single-threaded; persistence and lazy-free use background threads.

**[Medium] What happens to data if the server loses power, and how do you choose between RDB and AOF?**
Anything not on disk is lost. RDB gives compact periodic snapshots (may lose minutes); AOF logs every write (`everysec` loses about 1 s, `always` almost nothing but is slower). Many deployments use both. Both rely on `fork()` at times, causing copy-on-write memory growth.
**Cross-questions to expect:** What is AOF rewrite? Why does a snapshot cause latency spikes?
**Trap:** Treating RDB as free; the `fork()` on a large dataset can stall the server.

**[Hard] How would you scale Redis beyond one node, and what constraints appear?**
Replicas scale reads (eventually consistent, asynchronous). Sentinel automates failover for one primary. Redis Cluster shards 16,384 slots across primaries to scale writes and memory; multi-key operations require keys in the same slot via hash tags, and cross-slot transactions or Lua are rejected. Hot keys cannot be sharded, so they need client caching or splitting.
**Cross-questions to expect:** What does a client do on `MOVED` versus `ASK`? How is resharding done online? How do you avoid lost writes on failover?
**Trap:** Forgetting that replication is asynchronous and failover can lose acknowledged writes.

**[Medium] Can you use Redis for a distributed lock guarding money?**
Only for efficiency. Redlock is not safe under GC pauses or clock skew; correctness needs fencing tokens or a CP system (etcd, ZooKeeper).
**Cross-questions to expect:** What is a fencing token? How does a lock lease expire safely?
**Trap:** Citing Redlock as a correctness guarantee.

## 7. Takeaways & Connections

- Speed comes from RAM plus a single execution thread (no locks, atomic commands); the cost is that one slow command stalls everyone.
- Memory per key is far above payload size; estimate about 190 bytes of overhead-plus-data for a 20-byte key and 100-byte value, and leave fork headroom.
- Choose eviction deliberately; never mix cache and primary data on one instance.
- RDB is snapshots, AOF is a log; both depend on `fork()` and fsync policy.
- Cluster scales by 16,384 slots; hash tags enable multi-key operations.

Related: [Caching layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Rate limiting](../../02-building-blocks/02-performance/02-rate-limiting.md), [Distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), [Consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md), [Index structures](01-index-structures.md).

Applied in: [Leaderboard](../../05-hld-problems/01-easy/leaderboard.md), [Rate limiter](../../05-hld-problems/01-easy/rate-limiter.md), [Twitter news feed](../../05-hld-problems/02-medium/twitter-news-feed.md), [Distributed cache](../../05-hld-problems/03-hard/distributed-cache.md), [Real-time gaming leaderboard](../../05-hld-problems/03-hard/realtime-gaming-leaderboard.md).
