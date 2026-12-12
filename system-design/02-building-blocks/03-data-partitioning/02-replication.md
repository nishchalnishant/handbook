---
module: "System Design / Building Blocks"
topic: "Replication"
subtopic: "Leader-follower, multi-leader, leaderless quorums, sync vs async, lag, failover, read consistency"
prerequisites: ["01-sharding.md", "../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md"]
difficulty: "intermediate"
tags: ["replication", "replication-lag", "quorum", "failover", "split-brain", "read-your-writes"]
status: "unread"
---

# Replication

```mermaid
flowchart LR
    W["Writes"] --> P["Primary"]
    P -->|"WAL / binlog stream"| R1["Replica 1"]
    P -->|"WAL / binlog stream"| R2["Replica 2"]
    R1 --> RD["Reads"]
    R2 --> RD
```

## 1. The Problem & Intuition

A database on one server is a single point of failure: a dead disk, a power cut or a cut cable loses data or availability. It is also a read bottleneck: 10,000 readers all hit the same machine. Replication keeps copies of the data on several servers so that if one dies another has an exact copy (durability and availability), and reads can be spread across copies (read scaling).

Copies must be kept in sync, and that is where it gets hard. If the leader tells the user "saved" before copies are updated, a crash can lose the write and a reader can see an old value. If it waits for every copy, one slow or dead replica freezes all writes. Every replication design is a position on the trade between latency, durability, availability and consistency.

## 2. First-Principles Mechanics

### Topologies

- **Primary-replica (leader-follower):** All writes go to the primary; reads may go to any replica. The default in PostgreSQL and MySQL. Its catch is replication lag: a replica may not yet have what the primary just wrote.
- **Multi-primary (multi-leader):** Several nodes accept writes and sync with each other, which helps geo-distributed writes and write availability. The problem is conflicts: the NY primary sets the cookie recipe to chocolate chips while Tokyo sets raisins at the same moment. You need conflict resolution (last-write-wins, CRDTs, application merge); see [consistency and conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md).
- **Leaderless (Dynamo-style):** Any node accepts reads and writes; clients write to W replicas and read from R replicas, with read repair and hinted handoff fixing stragglers. Placement typically uses [consistent hashing](03-consistent-hashing.md).

In a leaderless system a write is sent to all N replicas but needs only W acks, so if some of the N home nodes are unreachable a **sloppy quorum** lets the coordinator park the write on another node, with a hint to hand it back later (hinted handoff). That keeps writes available during a partition, but the guarantee `W + R > N` no longer holds, because the W acks may not be on the nodes a reader will ask. Concurrent writes are reconciled by last-write-wins timestamps (simple, silently drops one write, and depends on synchronized clocks) or by version vectors that keep both siblings for the application to merge; the mechanics are in [Lab 08: CRDTs and Vector Clocks](../../labs/08_crdt_and_vector_clocks.py). Consensus-based replicated logs (Raft, Paxos; see [consensus](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md)) are a fourth style: one leader at a time, commit when a majority has the entry, and automatic leader election, which is what etcd, Spanner and CockroachDB use per shard.

### Synchronous versus asynchronous

| Mode | Behavior | Gain | Cost |
|---|---|---|---|
| Synchronous | Primary waits for replica ack before confirming | No acknowledged write is lost | High latency; one dead replica stalls writes |
| Asynchronous | Primary confirms immediately, ships in background | Fast, available | Crash can lose acknowledged writes; lag |
| Semi-synchronous | Wait for one replica to ack receipt (relay log), not apply | Near-zero data loss without sync-to-all stall | Slight latency; still one replica ahead of others |

### Quorums

With N replicas, writing to W and reading from R guarantees the read set overlaps the write set when `W + R > N`, so a read sees at least one up-to-date copy and picks the highest version. `N=3, W=2, R=2` tolerates one node down on either path. Lowering W or R improves latency and availability but allows stale reads (`W=1, R=1` gives `1+1=2 <= 3`).

### Read consistency under async replication

| Guarantee | Meaning | How |
|---|---|---|
| Read-your-writes | You see your own writes | Read from primary for a window after writing, or require a replica caught up past the write's LSN |
| Monotonic reads | Time never goes backwards | Pin a user to one replica |
| Consistent prefix | Effects never appear before causes | Order-preserving replication |

A fourth anomaly is lag on the *write path* of a failover: promoting a stale follower makes writes that clients saw acknowledged vanish, and if auto-increment IDs on the new primary lag the old one, IDs can be reused. The classic read bug: a user posts a comment, the page reloads from a lagging replica, and the comment is missing.

### Failover and split-brain

Promoting a replica after a primary failure silently drops writes not yet shipped (bounded by lag, so monitor lag as a durability metric). Worse is split-brain: a partition leaves two nodes each believing they are primary and accepting divergent writes. Prevent with fencing (STONITH), a quorum or consensus decision to promote ([consensus](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md)), or an external arbiter. Never auto-promote on a bare timeout.

### How bytes are shipped

- **Statement-based:** replay SQL; compact but diverges on `NOW()`, `RAND()` and auto-increment races. Largely abandoned.
- **WAL / physical:** ship the write-ahead log byte for byte (Postgres streaming); exact but tied to storage format and version.
- **Logical / row-based:** ship row changes (MySQL binlog ROW, Postgres logical); version-independent, supports selective tables, and feeds [change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md).

## 3. Worked Numerical / Trace Example

### Replication lag accumulating

Primary receives 2,000 writes per second at about 1 KB each, producing 2 MB/s of log. A replica applies single-threaded at 1.5 MB/s, so backlog grows at `2 - 1.5 = 0.5 MB/s`. After 10 minutes (600 s): backlog `= 300 MB`, and lag `= 300 MB / 1.5 MB/s = 200 s`. A user who reads from this replica sees data over three minutes old. Fixes: parallel apply, faster replica hardware, or shed read traffic from it.

### Read scaling

30,000 read QPS with each replica serving 8,000: `30,000 / 8,000 = 3.75`, so 4 replicas. The primary keeps its capacity for writes.

### Quorum trace (N=3, W=2, R=2)

1. Write `x = v2` (previous `v1` everywhere). The coordinator sends to A, B, C; A and B ack, C is slow. Write succeeds with 2 acks. State: A=v2, B=v2, C=v1.
2. Read with R=2 hits B and C: returns v2 and v1. The newest version wins (v2), and read repair updates C.
3. Because `W + R = 4 > 3`, any 2 nodes read must include at least one of the 2 that acked. Contrast `W=1, R=1`: a write ack from A alone and a read from C returns v1.

### Async failover loss

Primary acknowledged writes up to LSN 1,000 but had shipped only up to 950 when it died. Promoting the replica loses 50 acknowledged writes. Semi-sync would have ensured at least one replica held up to 1,000.

## 4. Minimal Code / Config / Execution Pattern

PostgreSQL primary: quorum synchronous commit with any one of two standbys.

```text
# postgresql.conf (primary)
wal_level = replica
max_wal_senders = 10
synchronous_standby_names = 'ANY 1 (replica1, replica2)'
synchronous_commit = on        # use 'remote_write' or 'local' to relax per transaction
```

Monitor lag in bytes (on the primary):

```sql
SELECT client_addr,
       pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS lag_bytes
FROM pg_stat_replication;
```

Read-your-writes routing (sketch): remember the commit position of a user's last write and only read from a replica that has replayed past it.

```python
class Router:
    def __init__(self, primary, replicas):
        self.primary = primary
        self.replicas = replicas
        self.last_write_lsn = {}  # user_id -> LSN (as int) of their latest write

    def write(self, user_id, sql, params):
        lsn = self.primary.execute_and_get_lsn(sql, params)
        self.last_write_lsn[user_id] = lsn

    def read(self, user_id, sql, params):
        needed = self.last_write_lsn.get(user_id, 0)
        for replica in self.replicas:
            if replica.replayed_lsn() >= needed:
                return replica.execute(sql, params)
        return self.primary.execute(sql, params)  # nobody caught up: fall back to primary
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Stale read after write | User's update missing on reload | Read hit a lagging replica | Read-your-writes routing via LSN or primary window |
| Lost writes on failover | Acknowledged data disappears | Async replication, unshipped log | Semi-sync / quorum commit; monitor lag |
| Split-brain | Two primaries, divergent data | Partition plus naive auto-promotion | Fencing, quorum-based promotion |
| Sync stall | All writes slow or blocked | One replica slow or down under sync-to-all | Semi-sync or `ANY k` quorum |
| Growing lag | Replica minutes behind | Single-threaded apply, slow disk, big transactions | Parallel apply, bigger replica, smaller transactions |
| Write conflicts | Divergent values after sync | Multi-leader concurrent updates | Conflict resolution policy, CRDTs, avoid multi-leader |
| Non-deterministic statements | Replica data differs | Statement-based replication | Row-based/logical replication |

What breaks first in practice: lag. It is invisible until a user complains, then it is a correctness bug (missing comment, stale balance) rather than a performance one. Treat lag as a first-class metric with alerts, and design read paths to tolerate or avoid it for data that must be fresh.

## 6. Interview Angles

**[Easy] Replication versus sharding?**
Replication duplicates the same data for read scaling, redundancy and failover. Sharding splits different data across nodes for write and storage scaling.

**Cross-questions to expect:** Which scales writes? How do the two combine?

**Trap:** Claiming replicas scale writes.

**[Medium] A user updates their avatar and the old one still shows after refresh. Why, and how do you fix it?**
The read went to an async replica that had not yet applied the write, a read-your-writes violation. Route that user's reads to the primary for a short window, or only to replicas whose applied LSN is at or beyond the write's LSN.

**Cross-questions to expect:** What about monotonic reads across sessions? Cost of sending reads to the primary?

**Trap:** Proposing "just make replication synchronous" without cost analysis.

**[Hard] The primary dies. Can you promote a replica automatically?**
Only with a quorum or consensus check that prevents split-brain, fencing of the old primary before promotion, and acceptance that unshipped async writes are lost. Semi-sync reduces loss to near zero.

**Cross-questions to expect:** How do you pick which replica to promote? What happens when the old primary returns? How would Raft change this?

**Trap:** Promoting on a simple timeout.

**[Medium] How do you get strong consistency without a single leader?**
Use quorums with `W + R > N` so read and write sets overlap, plus read repair and hinted handoff. Version vectors or timestamps choose the newest value.

**Cross-questions to expect:** What does `W=N, R=1` buy? Why are quorums not fully linearizable?

**Trap:** Believing any W and R combination is consistent.

**[Medium] Why not synchronous replication to all replicas?**
One slow or dead replica stalls every write, hurting availability and tail latency; semi-sync (ack from one) is the pragmatic middle.

**Cross-questions to expect:** How does `ANY 1` differ from `FIRST 1`?

**Trap:** Equating synchronous with unavailable; it is the all-replica variant that stalls.

## 7. Takeaways & Connections

- Replication buys durability, availability and read scale, never write scale.
- Async is fast but loses acknowledged writes on failover and shows stale reads; semi-sync and quorums trade a little latency for safety.
- `W + R > N` guarantees overlap; name read-your-writes, monotonic reads and consistent prefix and know how to deliver each.
- Prevent split-brain with fencing and quorum promotion; monitor lag as a durability metric.

Related lessons: [Message Brokers](../04-coordination/01-message-brokers.md) (Kafka's ISR is leader-follower replication), [Database Scaling](../../03-scaling/03-database-scaling.md), [Sharding](01-sharding.md), [Consistent Hashing](03-consistent-hashing.md), [Consistency and Conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md), [Consensus Algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [Change Data Capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md). Applied in: [Distributed Key-Value Store](../../05-hld-problems/01-easy/key-value-store.md), [Distributed Cache](../../05-hld-problems/03-hard/distributed-cache.md), [Distributed Message Queue](../../05-hld-problems/03-hard/distributed-message-queue.md).
