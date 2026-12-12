---
module: "System Design / Building Blocks"
topic: "Sharding"
subtopic: "Shard keys, range/hash/directory partitioning, hotspots, rebalancing, cross-shard costs"
prerequisites: ["../../01-foundations/03-database-foundations/01-databases.md", "02-replication.md"]
difficulty: "intermediate"
tags: ["sharding", "partitioning", "shard-key", "hotspot", "rebalancing", "scatter-gather"]
status: "unread"
---

# Sharding

```mermaid
flowchart LR
    A["App / Router"] -->|"hash(user_id) -> logical partition"| M["Partition Map"]
    M --> S1["Shard 1"]
    M --> S2["Shard 2"]
    M --> S3["Shard N"]
```

## 1. The Problem & Intuition

A single database node has hard ceilings: disk (a 10 TB dataset will not fit on an 8 TB drive), write throughput (one primary's CPU and WAL), and memory for the working set. Replicas ([replication](02-replication.md)) multiply read capacity but every replica holds the full dataset and only the primary accepts writes, so they cannot help when data or writes outgrow one machine. Vertical scaling (a bigger server) works until the biggest box is not big enough or its price curve turns vertical.

Sharding is horizontal partitioning: split the data into pieces (shards), each on its own node, so storage and write load divide across machines. It is the library that builds a second building: books A-M in one, N-Z in the other. The price is steep. Anything that spans shards (joins, transactions, global secondary indexes, re-sharding) becomes distributed-systems work, so shard only when you must: after caching, read replicas, indexing and vertical scaling are exhausted.

## 2. First-Principles Mechanics

### Choosing a shard key

The shard key decides everything and is the hardest decision to undo. Judge it on three axes:

| Property | Want | If wrong |
|---|---|---|
| High cardinality | Many distinct values | Low cardinality (such as `country`) caps the shard count |
| Even distribution | Uniform storage and request spread | Skew produces hotspots |
| Query alignment | Common queries touch one shard | Misaligned key forces scatter-gather across all shards |
| Stability | Value rarely changes | A mutable key forces a row to move shards on update |

These conflict: a key that distributes perfectly (hash of `user_id`) scatters related queries, and a key that co-locates data (`tenant_id`) skews. Name the tension and optimize for the dominant access pattern. Composite keys, such as `tenant_id` plus `hash(user_id)`, co-locate a tenant while spreading users within it.

Concrete defaults: users by `user_id`; messages by `conversation_id` so a conversation stays on one shard; posts by `author_id`; orders by `user_id` or `order_id` depending on whether "my orders" or "order lookup" dominates. Bad keys fail predictably: a timestamp sends every new write to one shard, `country` is badly skewed and capped in cardinality, and a boolean has two values and cannot spread across more than two shards.

### Partitioning strategies

| Strategy | Rebalancing | Range scans | Hotspot risk |
|---|---|---|---|
| Range (IDs 1-500, 501-1000 ...) | Split/merge ranges, easy | Efficient | High: monotonic keys (timestamps, auto-increment IDs) send all writes to the newest shard |
| Hash (`hash(key) % N`) | Naive modulo moves about N/(N+1) of keys on resize | Scatter-gather | Low unless one key is hot |
| Consistent hashing | Moves about 1/(N+1) | Scatter-gather | Low; see [consistent hashing](03-consistent-hashing.md) |
| Directory / lookup table | Move any entry individually | Flexible | Low; the lookup table becomes a bottleneck and SPOF to protect, and adds a hop per query |
| Geographic (US / EU / AP shards) | Move users between regions | Efficient within a region | Uneven region sizes; gives data locality and residency compliance (GDPR), but cross-region queries are slow |

Range partitioning does not have to be static. HBase, Bigtable, Spanner and CockroachDB split a range automatically when it grows past a size or load threshold (CockroachDB's default range target is 512 MiB) and merge cold neighbors, so a hot range subdivides itself. This is why they accept range keys that would be fatal in a statically ranged MySQL setup, though a purely monotonic key still funnels inserts into the last range until it splits. Directory-based schemes are what MongoDB's config servers and Vitess's topology keyspace provide: the router asks the map, and moving a chunk is a metadata change plus a copy.

### Hotspots

Even a perfectly even hash does not protect against one celebrity key. If an account with 100 million followers lives on shard 3, every request for it hits shard 3 while others idle. Sharding cannot fix this; caching, replicating the hot key, or splitting it (salting the key with a small random suffix so one hot key spreads across several shards, sub-sharding a fat tenant, or giving a whale its own dedicated shard) does. Salting costs reads: a key spread over 8 salts must be read with 8 queries and merged, so apply it only to the few keys known to be hot (detected by monitoring, or by a heavy-hitter sketch from [probabilistic data structures](../02-performance/05-probabilistic-data-structures.md)). Rate limiting the hot key is the last resort. See [caching](../02-performance/01-caching-layer.md).

### Rebalancing without downtime

- **Fixed partition count:** create many more logical partitions than nodes up front (for example 256 or 1,024). Adding a node reassigns whole partitions, with no rehashing of keys.
- **Consistent hashing with vnodes:** a new node takes small slices from every existing node.
- **Live migration:** dual-write to old and new shard, backfill history, verify, flip reads, stop old writes. At scale this takes days, runs behind a feature flag, and keeps a rollback path.

### What sharding costs

- **Cross-shard joins and aggregates** become application-side scatter-gather and merge; denormalize instead.
- **Referential integrity:** foreign keys cannot be enforced across shards, so the application must maintain consistency, typically with eventual-consistency patterns.
- **Cross-shard transactions** lose single-node ACID. Use [two-phase commit](../../09-patterns/01-data-consistency/02-two-phase-commit.md) (slow, blocking) or a [saga](../../09-patterns/01-data-consistency/03-saga-pattern.md) (eventual, compensating actions), and design so a transaction stays in one shard.
- **Secondary indexes:** a local index is per-shard (queries scatter-gather); a global index is a separate distributed system with added write latency.
- **Re-sharding** is the hardest operation; pick the key so you never need it.

Sharding versus replication: replication copies identical data for read scale and availability; sharding splits different data for write and storage scale. Production systems combine both: each shard is itself a replicated group.

## 3. Worked Numerical / Trace Example

### How many shards?

Assumptions: 12 TB of data after the planning horizon, 30,000 peak writes per second, one node comfortably handles 3,000 writes per second (leaving headroom) and about 2 TB of data.

- By storage: `12 TB / 2 TB = 6 shards`.
- By write throughput: `30,000 / 3,000 = 10 shards`.
- Take the larger: 10 shards. If traffic is expected to double, plan 20, or choose 1,024 logical partitions (about 102 per shard across 10 shards) so growth only moves partitions.

### Monotonic-key trap

Range-sharding by auto-increment ID: all 30,000 writes per second hit the newest shard, 10x its 3,000 capacity, while nine shards sit idle. Hashing the key restores about 3,000 per shard.

### Modulo resize

Going from 4 to 5 shards with `hash % N` keeps a key only when `h % 4 == h % 5`: 4 of every 20 hash values, so 80% of rows must move. With consistent hashing or a fixed partition table, about `1/5 = 20%` moves.

### Scatter-gather

Sharded by `user_id` across 10 shards, "all orders in region X" must query all 10 shards and merge: latency becomes the slowest of 10, and the query's cost multiplies 10x. A region-keyed secondary index or read-model fixes it at the price of write fan-out.

## 4. Minimal Code / Config / Execution Pattern

Directory table mapping logical partitions to physical shards (the unit that moves during rebalancing):

```sql
CREATE TABLE shard_map (
    logical_partition INT PRIMARY KEY,           -- 0..1023
    shard_id          INT NOT NULL,
    status            TEXT NOT NULL DEFAULT 'active'  -- 'active' | 'migrating'
);
CREATE INDEX idx_shard_map_shard ON shard_map (shard_id);

-- Rebalance one partition: mark, copy, then flip
UPDATE shard_map SET status = 'migrating' WHERE logical_partition = 17;
-- ... backfill + dual-write + verify ...
UPDATE shard_map SET shard_id = 4, status = 'active' WHERE logical_partition = 17;
```

Router:

```python
import hashlib

NUM_PARTITIONS = 1024


def partition_for(key: str) -> int:
    digest = hashlib.md5(key.encode()).digest()
    return int.from_bytes(digest[:8], "big") % NUM_PARTITIONS


def shard_for(key: str, shard_map: dict) -> int:
    """shard_map: logical partition -> shard id (loaded and cached from shard_map table)."""
    return shard_map[partition_for(key)]


def composite_key(tenant_id: str, user_id: str, spread: int = 8) -> str:
    """Co-locate a tenant in a small group of partitions while spreading its users."""
    bucket = int(hashlib.md5(user_id.encode()).hexdigest(), 16) % spread
    return f"{tenant_id}:{bucket}"
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Hot shard | One shard at 100% CPU, others idle | Monotonic key or celebrity key | Hash the key; cache or replicate hot key; dedicated whale shard |
| Scatter-gather | High tail latency, query cost scales with shard count | Shard key misaligned with query | Secondary index/read model keyed for the query; re-key |
| Cross-shard transaction | Partial writes, blocked commits | No single-node ACID | Keep a transaction within one shard; saga or 2PC |
| Rebalancing storm | Latency spike, mass data movement on resize | `hash % N` | Fixed partitions or consistent hashing |
| Low-cardinality key | Cannot add shards past N distinct values | Key like `country` | Higher-cardinality or composite key |
| Directory outage | All routing fails | Lookup table as SPOF | Cache the map in clients; replicate the directory |
| Premature sharding | Operational complexity with no need | Sharded before exhausting simpler options | Cache, replicas, indexes, vertical scale first |

What breaks first in practice: skew, not capacity. Hash sharding looks balanced on average, then one tenant, one viral item or one timestamp-prefixed key melts a single shard. Plan for a per-shard hot-spot detector and a path to split or isolate a shard without downtime.

## 6. Interview Angles

**[Easy] What is the difference between replication and sharding?**
Replication copies the same data to multiple nodes for read scale and availability; sharding splits different data across nodes for write throughput and storage. Real systems use both.

**Cross-questions to expect:** Which one helps with write scaling? Can a system have one without the other?

**Trap:** Saying replicas increase write capacity.

**[Medium] How do you choose a shard key?**
Pick high cardinality, even distribution, and alignment with the dominant query so most requests hit one shard. Avoid monotonic keys with range partitioning. When goals conflict, a composite key co-locates related data while spreading load.

**Cross-questions to expect:** `user_id` is the key but the hottest query is by region, what now? How would you shard a multi-tenant SaaS where one tenant is 10x larger?

**Trap:** Choosing the key by what is convenient to write rather than by access pattern.

**[Hard] Add a fourth shard to a three-shard hash setup without downtime.**
Do not use `hash % N`. Use consistent hashing or a fixed partition table so only about a quarter of the data moves. Migrate partition by partition: dual-write, backfill, verify, flip reads, then stop old writes, behind a flag with rollback.

**Cross-questions to expect:** How do you verify consistency during backfill? What happens to in-flight writes at the flip? How do you throttle migration?

**Trap:** Describing a one-shot copy that ignores writes arriving during the copy.

**[Medium] How do you handle a cross-shard transaction?**
Prefer designing it away by co-locating related data. Otherwise use a saga with compensating actions, or 2PC if strong atomicity is required and the blocking cost is acceptable.

**Cross-questions to expect:** Why is 2PC problematic? How do you make saga steps idempotent?

**Trap:** Assuming distributed ACID comes for free.

## 7. Takeaways & Connections

- Shard only after caching, replicas, indexing and vertical scaling stop being enough.
- The shard key is the decision: cardinality, distribution, query alignment; avoid monotonic keys with range partitioning.
- Use fixed logical partitions or consistent hashing so resizes move about `1/N`, not `N/(N+1)`.
- Expect scatter-gather, cross-shard transaction and hotspot costs, and plan mitigations early.

Related lessons: [Replication](02-replication.md), [Database Scaling](../../03-scaling/03-database-scaling.md), [Rate Limiting](../02-performance/02-rate-limiting.md), [Consistent Hashing](03-consistent-hashing.md), [Caching Layer](../02-performance/01-caching-layer.md), [Saga Pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md), [Two-Phase Commit](../../09-patterns/01-data-consistency/02-two-phase-commit.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md). Applied in: [Leaderboard](../../05-hld-problems/01-easy/leaderboard.md), [Pastebin](../../05-hld-problems/01-easy/pastebin.md), [URL Shortener](../../05-hld-problems/01-easy/url-shortener.md), [Instagram](../../05-hld-problems/02-medium/instagram.md), [Twitter / News Feed](../../05-hld-problems/02-medium/twitter-news-feed.md), [WhatsApp](../../05-hld-problems/02-medium/whatsapp.md), [YouTube](../../05-hld-problems/02-medium/youtube.md).
