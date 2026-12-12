---
module: "System Design / Scaling"
topic: "Database Scaling"
subtopic: "Indexing, caching, read replicas, replication lag, sharding strategies, shard keys, hot partitions, resharding"
prerequisites: ["02-database-internals.md", "../02-building-blocks/03-data-partitioning/01-sharding.md"]
difficulty: "advanced"
tags: ["database-scaling", "sharding", "replication-lag", "read-after-write", "hot-partition", "resharding"]
status: "unread"
---

# Database Scaling

```mermaid
flowchart TD
    S1["Step 1: Indexing (slow queries)"] --> S2["Step 2: Caching (repeated reads)"]
    S2 --> S3["Step 3: Read Replicas (read:write above 10:1)"]
    S3 --> S4["Step 4: Sharding (writes or storage exceed one primary)"]
    S4 --> G["Global: regional shards"]
```

## 1. The Problem & Intuition

A single PostgreSQL box works until it does not: a query starts scanning 100 M rows, reads saturate CPU, or writes exceed what one primary can fsync. The tempting reflex, "shard it", is the most expensive answer available, so scale as a staircase and climb only when the step below is genuinely insufficient. An interviewer who hears "I'll shard" as the first answer concludes you cannot solve problems incrementally.

The staircase: **index, cache, read replicas, shard**. Each step trades capacity for operational complexity, and each introduces a consistency problem you must be able to explain: replicas lag, caches go stale, and shards break joins. The one irreversible decision is the shard key.

## 2. First-Principles Mechanics

### Step 1: Indexing

A missing index forces a full table scan, O(N) instead of O(log N); on 100 M rows that is roughly 1 ms versus 30 seconds. Index columns used in `WHERE`, `JOIN ON`, `ORDER BY`, and look for `Seq Scan` in `EXPLAIN ANALYZE`. Every index slows writes (the B-tree must be updated) and uses disk, so do not index unqueried columns. Composite order matters: `(user_id, created_at)` serves `WHERE user_id = X ORDER BY created_at` but not `WHERE created_at > Y` alone; put the equality filter first.

### Step 2: Caching

Put Redis or Memcached in front for read-heavy workloads; strategies (cache-aside, write-through, stampede prevention) are in [caching layer](../02-building-blocks/02-performance/01-caching-layer.md).

### Step 3: Read replicas and replication lag

A primary ships its WAL to N replicas; writes go to the primary, reads are load-balanced over replicas. Add replicas when read:write exceeds about 10:1; each replica roughly adds one replica's worth of read capacity. See [replication](../02-building-blocks/03-data-partitioning/02-replication.md).

Replication is asynchronous by default, so replicas lag, typically under a second, but seconds to minutes under load or network trouble. A user saves a profile picture, refreshes, reads from a lagging replica and sees the old one. Detect lag with `now() - pg_last_xact_replay_timestamp()` (PostgreSQL) or `Seconds_Behind_Source` from `SHOW REPLICA STATUS` (MySQL; older `SHOW SLAVE STATUS`). **Semi-synchronous replication** makes the primary wait for at least one replica to acknowledge receipt of the WAL; the replica has the log though not yet applied it, shrinking the loss window to near zero.

**Read-after-write consistency** fixes:

1. **Read from primary after writes:** set a `last_write_at` session flag and route that user's reads to the primary for a short window.
2. **Sticky reads:** pin a user to one replica (consistent hash on `user_id`). It may lag, but it is monotonic: the user never sees data go backward.
3. **LSN token:** the primary returns a log sequence number on write; the app passes it on later reads and the replica serves only if its applied LSN is at least the token, otherwise it waits or redirects to the primary.

### Connection pooling

Before adding any replica, check the connection count. A PostgreSQL backend is a whole OS process using roughly 5 to 10 MB, and throughput usually peaks with active connections near 2 to 4 times the core count; beyond that, context switching and lock contention make the database slower. A fleet of 200 app instances each holding a 20-connection pool opens 4,000 connections against a primary that wants a few hundred. The fix is a pooler between the two (PgBouncer, ProxySQL, RDS Proxy) running in transaction mode, which lends a server connection to a client only for the duration of a transaction, so thousands of clients share tens of connections. The costs: session state (`SET`, advisory locks, session-level prepared statements) does not survive across transactions in that mode. Size the app-side pool from Little's Law (`rps x query latency`) and keep the sum across instances below the pooler's server-side limit. When latency rises, concurrency rises with it, which is how a slow query turns into "too many connections" with no traffic change; see [Queueing and Tail Latency](05-queueing-and-tail-latency.md).

### CQRS as the read-scaling escape hatch

When replicas and caches still cannot serve a read pattern (a dashboard joining five tables, full-text search over orders), stop forcing one schema to serve both jobs. CQRS (command query responsibility segregation) keeps a normalized write model on the primary and builds one or more read models, such as a denormalized table, an Elasticsearch index or a Redis projection, fed by [CDC](../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md) or an event stream. Reads become single-key lookups at the price of eventual consistency and a projection pipeline to operate. Reach for it per query pattern, not per system; the full treatment is in [CQRS and event sourcing](../09-patterns/02-architecture-and-scaling/01-cqrs-event-sourcing.md).

### Step 4: Sharding

Sharding partitions data across independent nodes, each owning a subset and having no cross-shard joins. Shard when write throughput exceeds a single primary (typically on the order of 50 to 100 K writes/s), the dataset exceeds one machine, or replication lag is too high even with semi-sync.

| Strategy | Mechanism | Pros | Cons |
|---|---|---|---|
| Range | Contiguous key ranges per shard | Efficient range scans | Hot partitions on sequential keys |
| Hash | `hash(key) % N` | Uniform distribution | Range queries scatter-gather; changing N remaps almost everything |
| Consistent hashing | Keys and shards on a ring; clockwise to nearest | Adding a shard moves about 1/N of data | More machinery; used by DynamoDB, Cassandra, Riak |
| Directory | Lookup service maps key to shard | Maximum flexibility, easy moves | Directory is a SPOF and extra hop; cache it |

See [consistent hashing](../02-building-blocks/03-data-partitioning/03-consistent-hashing.md).

### Shard-key selection

The shard key is the most consequential and least reversible decision. Good keys have high cardinality, uniform distribution, alignment with access patterns (queries touch one shard) and stability (never changes after creation).

| Anti-pattern | Problem |
|---|---|
| Timestamp | All writes land on the "current" shard |
| Low-cardinality status | 3 statuses cap you at 3 shards |
| Geographic region | Uneven (US far exceeds others) |
| Raw auto-increment ID | Sequential IDs cluster on the last shard |

Good choices: `hash(user_id)` for user-centric systems, `hash(tenant_id)` for multi-tenant SaaS, `hash(order_id)` for orders, `(region, hash(user_id))` for geo-partitioned systems.

### Hot partitions

One shard receives disproportionate traffic (celebrity, trending item). Detect by per-shard throughput; a shard at 10x average is hot. Fixes: add a random suffix (`post_id:0..3`) to spread writes and merge on read; sub-shard the hot shard; cache the hottest keys in Redis.

### Resharding

Use a double-write and backfill migration: write to both old and new layouts, backfill existing data, verify, cut reads over, stop writing to the old layout, clean up. Vitess (MySQL) and Citus (PostgreSQL) automate shard maps and online moves.

### Cross-shard queries

Options: scatter-gather (parallel query to all shards, merge in the app; fine for aggregations, costly at large N); denormalization to keep related data in one shard; global secondary indexes mapping non-shard-key fields to shard locations (DynamoDB GSIs). Cross-shard transactions need [saga](../09-patterns/01-data-consistency/03-saga-pattern.md) or [2PC](../09-patterns/01-data-consistency/02-two-phase-commit.md).

### Replication vs sharding

| | Replication | Sharding |
|---|---|---|
| Solves | Read throughput, HA | Write throughput and storage |
| Data per node | Full copy | Subset |
| Cross-node queries | Easy | Scatter-gather or denormalize |
| Failure isolation | Replicas redundant | Each shard a SPOF, needs its own replicas |
| Complexity | Low to medium | High |

In production you use both: each shard has a primary and replicas.

## 3. Worked Numerical / Trace Example

**Stage 1: 10 M DAU, 50 reads and 2 writes per user per day.**

```text
reads/day  = 10M x 50 = 500M   -> avg 5,787 QPS, peak (3x) ~ 17,361 QPS
writes/day = 10M x 2  = 20M    -> avg 231 QPS,   peak (3x) ~ 694 QPS
90% cache hit: DB reads = 17,361 x 0.10 ~ 1,736 QPS
```

One primary easily handles 694 writes/s and about 1.7 K cache-miss reads/s, so 2 to 3 replicas suffice. No sharding needed.

**Stage 2: 1 B users, peak 100,000 writes/s, 2 KB per user.**

```text
write capacity per primary ~ 10,000 writes/s
shards = 100,000 / 10,000 = 10 ; with 2x headroom -> 20 shards
storage = 1B x 2 KB = 2 TB ; at ~1 TB per shard cap, 2 TB fits in 2, so writes (20) decide
```

**Connection math.** 200 instances x 20 pooled connections = 4,000 client connections. A 16-core primary performs best near 32 to 64 active connections, so a transaction-mode pooler with 64 server connections serves all 4,000 clients; at 5 ms per transaction those 64 connections sustain about `64 / 0.005 = 12,800` transactions/s.

**Resharding cost.** Modulo hashing 4 to 8 shards: a key stays only if `h % 8 == h % 4`, which is half the keys, so 50% of data moves. Consistent hashing from 4 to 5 shards moves about `1/5 = 20%`.

**Replication-lag trace.** Write at t=0 hits primary; replica applies at t=200 ms. A read at t=50 ms from the replica returns stale data. With a 2 s "recent write" flag the read goes to the primary and is correct; after t=2 s, replica reads resume.

## 4. Minimal Code / Config / Execution Pattern

```sql
-- PostgreSQL: replication lag and LSN-based read-your-writes
SELECT now() - pg_last_xact_replay_timestamp() AS replication_lag;   -- on replica
SELECT pg_current_wal_lsn();                                         -- on primary after write
SELECT pg_wal_lsn_diff(pg_last_wal_replay_lsn(), '0/3000060') >= 0 AS caught_up;  -- on replica
-- MySQL
SHOW REPLICA STATUS\G   -- Seconds_Behind_Source
```

```python
import hashlib, time

class Router:
    """Hash shard router plus read-your-writes window."""
    def __init__(self, shards, replicas, window_s=2.0):
        self.shards, self.replicas, self.window = shards, replicas, window_s
        self.last_write = {}

    def shard_for(self, user_id):
        h = int(hashlib.md5(str(user_id).encode()).hexdigest(), 16)
        return h % len(self.shards)

    def write(self, user_id, sql, args):
        self.last_write[user_id] = time.monotonic()
        return self.shards[self.shard_for(user_id)].execute(sql, args)

    def read(self, user_id, sql, args):
        i = self.shard_for(user_id)
        recent = time.monotonic() - self.last_write.get(user_id, -1e9) < self.window
        node = self.shards[i] if recent else self.replicas[i]
        return node.query(sql, args)

def salted_key(post_id, n=4):
    """Spread a hot key over n sub-keys; readers merge all n."""
    return f"{post_id}:{hash(time.monotonic()) % n}"
```

```text
# Double-write resharding runbook
1. deploy dual-write (old 4-shard + new 8-shard layout)
2. backfill existing rows, track progress
3. verify counts/checksums, lag = 0
4. flip reads to new layout behind a feature flag
5. soak 24h, then stop old writes and clean up
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Stale read after write | User sees old data | Replica lag | Primary-after-write window, LSN token, sticky reads |
| Hot shard | One shard at 10x average | Skewed key, celebrity, sequential keys | Hash keys, salting, sub-shard, cache |
| Resharding downtime | Outage or data loss at split | Modulo remap, no migration plan | Consistent hashing, double-write and backfill |
| Cross-shard query slow | Latency scales with N | Scatter-gather on non-shard-key | Denormalize, global secondary index |
| Directory outage | All routing fails | Shard map SPOF | Replicate and cache the map |
| Too many connections | `FATAL: sorry, too many clients`, throughput drops as clients grow | Per-instance pools multiplied by fleet size; latency spike raised concurrency | Transaction-mode pooler, cap pool from Little's Law |
| Over-indexing | Slow inserts, disk growth | Index on every column | Index by query plan only |
| Failover data loss | Last writes missing | Async replication | Semi-sync, accept RPO knowingly |

**What breaks first in practice:** replication lag (read-your-writes bugs) appears at the replica step, long before sharding is needed; after sharding, the wrong shard key and hot partitions are the dominant, nearly irreversible failures.

## 6. Interview Angles

**[Easy] Why is a timestamp a bad shard key?**
All inserts go to the shard owning the latest range, which absorbs 100% of writes while older shards idle. Hash the key or choose a different one.
**Cross-questions to expect:** What about a compound key? Time-series databases? How do you spread across shards yet query by time?
**Trap:** Proposing timestamp-range sharding for logs without addressing the hot "now" shard.

**[Medium] A user updates their profile picture, refreshes, and sees the old one. Fix?**
Replication lag. Route the user's reads to the primary for 1 to 2 seconds after a write (session flag), or use an LSN token the replica must reach before serving.
**Cross-questions to expect:** What about multiple devices? What happens under heavy primary load? Why sticky reads?
**Trap:** Making all reads go to the primary, which defeats the replicas.

**[Hard] Walk me through scaling a database from 0 to 1 B users.**
Single Postgres with proper indexes; add Redis for hot reads; add 2 to 3 read replicas; shard by `hash(user_id)` with consistent hashing once writes exceed one primary, each shard with its own primary and replicas; at global scale, shard by region first then user, with global secondary indexes for cross-region lookups.
**Cross-questions to expect:** When exactly do you shard? How do you size shard count? What breaks about joins and transactions?
**Trap:** Jumping straight to sharding.

**[Hard] Double the shard count from 4 to 8 without downtime.**
Dual-write to both layouts, backfill existing data, verify and reach zero lag, flip reads behind a flag, soak, then stop old writes. Vitess or Citus automate this.
**Cross-questions to expect:** How do you verify consistency? What about writes during the backfill? Rollback plan?
**Trap:** Doing modulo remapping in place, which moves 50% of keys under live traffic.

**[Hard] A celebrity with 100 M followers creates a hot partition.**
Default to cache-first: serve the celebrity's content from Redis or CDN so reads never hit the shard. For write hotspots, use key salting across several sub-keys and merge on read.
**Cross-questions to expect:** How many salts? How do you read consistently? Fan-out on write vs read for feeds?
**Trap:** Salting reads that were never the problem.

## 7. Takeaways & Connections

- Climb the staircase: index, cache, replicas, shard; each step adds a consistency problem.
- Replication lag demands a read-your-writes strategy; semi-sync narrows the loss window.
- Pool connections before adding hardware; use CQRS read models when one schema cannot serve both reads and writes.
- Shard key: high cardinality, uniform, access-aligned, stable; it is nearly permanent.
- Consistent hashing and double-write backfill make growth survivable.
- Related: [sharding](../02-building-blocks/03-data-partitioning/01-sharding.md), [replication](../02-building-blocks/03-data-partitioning/02-replication.md), [consistent hashing](../02-building-blocks/03-data-partitioning/03-consistent-hashing.md), [CDC](../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md), [saga](../09-patterns/01-data-consistency/03-saga-pattern.md).
- Also: [CQRS and event sourcing](../09-patterns/02-architecture-and-scaling/01-cqrs-event-sourcing.md), [caching layer](../02-building-blocks/02-performance/01-caching-layer.md); lab: [capacity estimator](../labs/07_capacity_estimator.py).
- Previous: [database internals](02-database-internals.md); next: [global distribution](04-global-distribution.md); capacity method: [capacity estimation](../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md).
