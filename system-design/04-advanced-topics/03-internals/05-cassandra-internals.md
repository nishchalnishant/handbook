---
module: "System Design / Advanced Topics"
topic: "Apache Cassandra Internals"
subtopic: "Token ring, gossip, LSM write path, compaction, tunable consistency, repair, LWT"
prerequisites: ["01-index-structures.md", "../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md"]
difficulty: "advanced"
tags: ["cassandra", "nosql", "lsm-tree", "quorum", "gossip", "internals"]
status: "unread"
---

# Apache Cassandra Internals

```mermaid
flowchart LR
    C["Client"] --> CO["Coordinator (any node)"]
    CO -->|"token owner"| R1["Replica 1"]
    CO --> R2["Replica 2"]
    CO --> R3["Replica 3"]
    R1 --> CL["Commit log (sequential)"]
    CL --> MT["Memtable (sorted, in RAM)"]
    MT -->|"flush"| SS["SSTable (immutable)"]
    SS -->|"compaction"| SS2["Merged SSTable"]
```

## 1. The Problem & Intuition

[Consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md) shows how to place keys on a ring without a coordinator; Cassandra is the system that built its whole architecture on that idea.

A leader-based database funnels every write through one primary. When it dies, writes stall during election, and its single disk and CPU cap write throughput. For workloads like IoT telemetry, messaging history or activity logs that need 100% write availability and near-linear scale, that single point is unacceptable. Cassandra removes it: every node is a peer, any node can coordinate any request, data is spread by consistent hashing, and the client chooses per query how many replicas must agree. Writes are made cheap by an LSM-tree storage engine that never seeks on write.

The trade is that without a leader, replicas can diverge, so Cassandra needs explicit machinery for deciding how many replicas to consult (tunable consistency) and for healing stale ones (read repair, hinted handoff, anti-entropy repair). It also punishes data models that fight the storage engine.

## 2. First-Principles Mechanics

### Token ring, partitioner, vnodes

The **partitioner** (Murmur3 by default) hashes the partition key into a 64-bit **token**. The ring is divided into token ranges owned by nodes; the owner of a token stores the first replica and the next nodes clockwise (rack-aware under `NetworkTopologyStrategy`) store the rest. **The partition key alone decides placement**, so data modelling is placement. **Virtual nodes** give each physical node many small ranges: data spreads evenly, and when a node dies its ranges are rebuilt from many peers in parallel instead of overloading two ring neighbours. `NetworkTopologyStrategy` spreads replicas across racks and datacentres so one failure domain cannot take out a quorum; `LOCAL_QUORUM` keeps coordination inside one datacentre ([Global distribution](../../03-scaling/04-global-distribution.md)).

### Gossip

There is no central membership service. Every second each node exchanges state (heartbeat versions, load, schema, up/down) with 1 to 3 random peers; information spreads exponentially, reaching a cluster of hundreds of nodes in seconds. Failure detection is probabilistic (phi-accrual): a suspicion level rises as heartbeats go missing rather than a fixed timeout.

### LSM write path and read path

A write appends to the **commit log** (sequential), updates the in-memory **memtable**, and is acknowledged. No disk seek and no read-before-write. The commit log syncs in `periodic` mode by default (`commitlog_sync_period` 10 s), so a single node crash can lose up to that window and durability really comes from replication; `batch` mode syncs before acknowledging at a latency cost. When the memtable fills it is flushed to an immutable **SSTable**. A read merges the memtable and candidate SSTables, reconciling by timestamp (last write wins); **Bloom filters** per SSTable, a partition index/summary, and the key and row caches avoid touching irrelevant files. This is the LSM trade from [Index structures](01-index-structures.md): fast sequential writes, read amplification paid back by compaction.

### Compaction strategies

Compaction merges SSTables, drops overwritten data and expired tombstones, and bounds read cost.

| Strategy | Best for | Trade-off |
|---|---|---|
| STCS (size-tiered) | Write-heavy | Low write amplification; a key can span many SSTables, space spikes |
| LCS (leveled) | Read-heavy | About one SSTable per level per key; high write amplification |
| TWCS (time-window) | Time series with TTL | Whole expired windows dropped cheaply; poor for out-of-order updates |

STCS on a read-heavy table gives poor read latency because a hot key can sit in many SSTables; LCS on a write-heavy table lets SSTables pile up in L0 because compaction cannot keep up. Cassandra 5.0 adds the Unified Compaction Strategy (UCS), which tunes between these behaviours per table, and storage-attached indexes (SAI) as a better secondary index, though partition-key design still comes first.

### Tunable consistency and quorum math

With replication factor `N`, a write succeeds after `W` replicas acknowledge and a read consults `R` replicas. If `R + W > N`, every read quorum overlaps every write quorum in at least one replica, so a read sees the latest acknowledged write (resolved by timestamp). `QUORUM = floor(N/2) + 1`. `ONE` is fast but may return stale data; `ALL` is accurate but fails if any replica is down.

### Healing stale replicas

| Mechanism | Trigger | Fixes | Misses |
|---|---|---|---|
| Read repair | A read finds digest mismatch | Data being read | Cold data never read |
| Hinted handoff | Replica down at write time; coordinator stores a hint, replays on return | Short outages | Outages longer than `max_hint_window` (3 h default) |
| Anti-entropy repair (`nodetool repair`) | Scheduled or manual; compares Merkle trees of token ranges | Everything, streaming only differing ranges | Nothing, but expensive |

### Lightweight transactions and data-model pitfalls

Tunable consistency gives no isolation, so check-then-set is racy. **LWT** (`IF NOT EXISTS`) runs a Paxos round for linearizable compare-and-set at roughly four round trips, an order of magnitude slower than a normal write; the consensus background is in [Consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md). Modelling pitfalls that take clusters down:

- **Hot partitions:** a low-cardinality partition key (`country`, `status`) funnels traffic to a few nodes.
- **Wide partitions:** unbounded growth under one key (all events for `user_id`) creates multi-GB partitions that hurt heap and compaction; bucket the key (`user_id + month`).
- **Tombstones:** deletes and TTLs write tombstones that persist for `gc_grace_seconds` (10 days default) so a down replica cannot resurrect data; delete-heavy, queue-like access makes reads scan thousands of dead cells. Cassandra is a poor queue.

## 3. Worked Numerical / Trace Example

### Quorum arithmetic

| N | QUORUM | Tolerates failures at QUORUM | Strong consistency options (R+W>N) |
|---|---|---|---|
| 3 | 2 | 1 | W=2,R=2 (4>3); W=3,R=1 (4>3); W=1,R=3 |
| 5 | 3 | 2 | W=3,R=3 (6>5) |
| 3, W=1, R=1 | n/a | 2 | 2 is not greater than 3: stale reads possible |

### Write and read trace, N=3, W=QUORUM, R=QUORUM

Simplified ring with token space 0-100 and nodes A=25, B=50, C=75, D=100. Key hashes to token 60, so the first node clockwise at or after 60 is C (75), then D (100), then A (25): replicas {C, D, A}.

```text
t=100  Write v1 (ts=100) acked by C, D, A.
t=200  Write v2 (ts=200). A is down. Coordinator sends to C and D, both ack -> W=2 satisfied.
       Coordinator stores a hint for A. Client sees success.
t=210  Read at QUORUM (R=2): A is still down, so the coordinator asks C and D.
       Both return v2 -> overlap guaranteed since 2+2 > 3. Returns v2.
t=300  A returns. Hint replayed, A now has v2.
       If A had returned and a client read at ONE hit A BEFORE the hint replay, it would see v1: stale.
```

If the outage had exceeded the 3 h hint window, A would stay at v1 until read repair touched the key or a scheduled `nodetool repair` ran.

### Write-path capacity

A node ingesting 50,000 writes/s of 500 B each is 25 MB/s sequential to the commit log. With a 256 MB memtable flush threshold it flushes about every 10 s (256 / 25), producing one SSTable per flush; STCS merges roughly four similar-sized SSTables per tier, so the node sustains the rate as long as compaction bandwidth exceeds about 25 MB/s times the write amplification (often 4 to 10x for STCS/LCS), roughly 100 to 250 MB/s of disk throughput budget.

## 4. Minimal Code / Config / Execution Pattern

```sql
-- Replication per datacentre; replicas spread across racks
CREATE KEYSPACE metrics WITH replication = {
  'class': 'NetworkTopologyStrategy', 'dc1': 3, 'dc2': 3
};

-- Bucketed partition key avoids wide partitions; TWCS suits TTL'd time series
CREATE TABLE metrics.readings (
  sensor_id  text,
  day        date,
  ts         timestamp,
  value      double,
  PRIMARY KEY ((sensor_id, day), ts)
) WITH CLUSTERING ORDER BY (ts DESC)
  AND compaction = {'class': 'TimeWindowCompactionStrategy',
                    'compaction_window_unit': 'DAYS', 'compaction_window_size': 1}
  AND default_time_to_live = 2592000
  AND gc_grace_seconds = 864000;

-- Per-query consistency (cqlsh)
CONSISTENCY LOCAL_QUORUM;
INSERT INTO metrics.readings (sensor_id, day, ts, value)
VALUES ('s1', '2026-11-29', toTimestamp(now()), 21.5);

-- Linearizable CAS via Paxos (use sparingly)
INSERT INTO users (username, email) VALUES ('alice', 'a@x.com') IF NOT EXISTS;
```

```bash
nodetool repair -pr metrics     # primary-range anti-entropy repair, run per node on a schedule
nodetool tablestats metrics.readings   # SSTable count, tombstones per read, partition size
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Hot nodes | A few nodes at high CPU, others idle | Low-cardinality partition key | Remodel key, add bucketing |
| Oversized partitions | GC pauses, compaction stalls | Unbounded growth under one key | Composite key (key + time bucket) |
| Slow reads over time | Latency climbs, many SSTables per read | STCS on read-heavy table, tombstones | Switch to LCS, fix delete pattern, run compaction |
| Tombstone timeouts | `TombstoneOverwhelmingException` | Delete-heavy / queue workload | Redesign, TWCS with TTL, avoid queues |
| Stale reads | Old value returned | `ONE` reads, or `R+W <= N` | Use QUORUM reads and writes |
| Zombie data | Deleted rows reappear | Repair not run within `gc_grace_seconds` | Schedule repair more often than gc_grace |
| Slow unique-check writes | LWT latency 10x | Paxos round trips under contention | Confine LWT, or remodel |

What breaks first in practice is data modelling rather than hardware: hot or wide partitions and tombstones. Skipped repairs come next, since without them hinted handoff and read repair leave cold data diverged and `gc_grace` expiry can resurrect deletes.

## 6. Interview Angles

**[Easy] What is the main architectural difference between Cassandra and MongoDB/PostgreSQL?**
Cassandra is masterless: any node coordinates any request, data is placed by a consistent-hashing ring, and there is no leader election or single write point. Leader-based systems send writes through a primary and stall during failover.
**Cross-questions to expect:** How does a coordinator find replicas? How does the cluster detect dead nodes (gossip)?
**Trap:** Claiming "100% availability" regardless of consistency level; ALL fails when one replica is down.

**[Medium] Explain tunable consistency and what makes QUORUM reads and writes strongly consistent.**
Per query you choose how many replicas must respond. With `R + W > N` read and write sets overlap, so a read sees the newest write by timestamp. For N=3, QUORUM is 2 and tolerates one failure. The follow-up is what repairs the replica that missed the write: hinted handoff for short outages, read repair for data being read, and anti-entropy repair for the rest.
**Cross-questions to expect:** What if clocks skew (last-write-wins)? How does `LOCAL_QUORUM` differ from `QUORUM` across datacentres?
**Trap:** Stating the formula without the repair mechanisms; read repair alone leaves cold data stale.

**[Hard] Why are Cassandra writes fast and reads comparatively expensive, and how do you tune for a read-heavy table?**
Writes are commit-log append plus memtable update with no seek or read-before-write. Reads merge the memtable and several immutable SSTables, helped by Bloom filters and caches. For read-heavy tables, check compaction strategy (STCS scatters a key across SSTables; LCS bounds it), tombstones, and partition size.
**Cross-questions to expect:** What is write amplification under LCS? Why can't you delete cheaply? How do vnodes speed node rebuilds?
**Trap:** Recommending an index or secondary index first, rather than fixing the partition key and compaction.

**[Medium] How do you enforce a unique username on a masterless store?**
Lightweight transaction (`IF NOT EXISTS`), which runs Paxos for linearizable CAS at about four round trips; restrict it to that operation.
**Cross-questions to expect:** What happens under contention on the same key? Alternatives?
**Trap:** Using plain QUORUM writes, which do not prevent concurrent duplicates.

## 7. Takeaways & Connections

- Placement is the partition key; model queries first to spread load and bound partition size.
- The write path is sequential (commit log + memtable); the read path pays with SSTable merges, offset by Bloom filters and compaction.
- `R + W > N` gives overlap; QUORUM of 3 is 2. Repair mechanisms keep replicas converging; schedule repairs inside `gc_grace_seconds`.
- Use LWT sparingly; do not use Cassandra as a queue.

Related: [Index structures](01-index-structures.md), [Consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md), [Replication](../../02-building-blocks/03-data-partitioning/02-replication.md), [Consistency and conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md), [Consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [DynamoDB internals](08-dynamodb-internals.md).

Applied in: [Key-value store](../../05-hld-problems/01-easy/key-value-store.md), [Ad click aggregator](../../05-hld-problems/03-hard/ad-click-aggregator.md), [Metrics monitoring system](../../05-hld-problems/03-hard/metrics-monitoring-system.md).
