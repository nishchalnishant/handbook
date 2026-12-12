---
module: "System Design / HLD Problems"
topic: "Distributed Key-Value Store"
subtopic: "Consistent hashing with vnodes, quorum replication, LSM storage engine, conflict resolution and repair"
prerequisites: ["../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md", "../../02-building-blocks/03-data-partitioning/02-replication.md"]
difficulty: "intermediate"
tags: ["hld", "key-value-store", "consistent-hashing", "replication", "quorum", "lsm-tree", "cap"]
status: "unread"
---

# Design a Distributed Key-Value Store

```mermaid
flowchart LR
    C["Client SDK (hash ring lookup)"] --> A["Node A (coordinator)"]
    A -->|"replicate W=2"| B["Node B"]
    A -->|"replicate W=2"| D["Node C"]
    subgraph Node["Inside one node"]
        W["Commit Log (sequential append)"] --> M["MemTable (memory)"]
        M -->|"flush"| S["SSTables (immutable, sorted)"]
        BF["Bloom Filter"] -.-> S
    end
    G["Gossip (every 1s to 3 peers)"] -.- A
```

## 1. The Problem & Intuition

This lesson assembles the building blocks from [consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md) and [replication](../../02-building-blocks/03-data-partitioning/02-replication.md) into one system. Asked at Amazon (DynamoDB), Google (Bigtable) and Meta. The task is `get`, `put`, `delete` on a dataset that no single machine can hold, with replicas for durability and availability.

**Functional requirements:** `put(key, value)` overwrites; `get(key)` returns the value or null; `delete(key)`; optional per-key TTL; per-request consistency level (strong or eventual).

**Non-functional requirements**

- Scale: 10 TB of data.
- Throughput: 100K reads/s and 10K writes/s (10:1).
- Latency: P99 get under 5 ms, put under 10 ms.
- Availability: 99.99%, surviving single and multi-node failures, and continuing through network partitions (favor availability per CAP).
- Replication: 3 copies.

**Why the naive design breaks.** Sharding with `hash(key) % N` works until you add a node: N becomes N+1 and about N/(N+1) of all keys remap, so nearly every key moves at the moment you are already short on capacity. A single leader per shard fixes consistency but makes that leader a write bottleneck and a failover pause. A B-tree on disk makes every write a random I/O. The design below answers each: consistent hashing for movement, leaderless quorum replication for availability, and an LSM tree for write throughput.

## 2. First-Principles Mechanics

### Partitioning: consistent hashing with virtual nodes

Hash keys onto a ring `[0, 2^128)`; a key belongs to the first node clockwise from its position. Adding a node only remaps the range between it and its predecessor, about 1/N of keys, instead of nearly all. Each physical node takes about 150 vnode positions, which gives even load, proportional assignment (a node with 2x the RAM takes 2x the vnodes), and smooth rebalancing because a departing node's ranges are spread across many neighbors, not dumped on one. Joining nodes stream their claimed ranges in the background, not via a blocking migration. See [consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md) for the full derivation.

### Replication and quorums

A write is replicated to the next N-1 distinct physical nodes clockwise (N=3). With write quorum W and read quorum R:

| Setting | Behavior |
|---|---|
| W=1, R=1 | Fastest, weak consistency |
| W=2, R=2 (N=3) | Quorum, `R+W>N` so read and write sets overlap; tolerates 1 node down |
| W=3, R=3 | Strongest, highest latency, no failure tolerance on writes |

Overlap guarantees a read sees at least one replica with the latest acknowledged write, but with sloppy quorums (writes accepted by stand-in nodes outside the preference list during failures) and clock issues it is not full linearizability. For the consistency models behind this, see [lab 08](../../labs/08_crdt_and_vector_clocks.py) for vector clocks and CRDTs.

### Storage engine: LSM tree

Write path: append to the commit log (durability, sequential I/O), insert into the in-memory memtable, flush to immutable sorted SSTables, compact in the background. Read path: memtable, then SSTables newest to oldest, with a [Bloom filter](../../02-building-blocks/02-performance/04-bloom-filter.md) per SSTable to skip files that cannot contain the key. Deletes write a tombstone marker; TTL is enforced by a background sweeper and compaction. All disk writes are sequential, which is why LSM beats B-trees on write-heavy loads. The price is write amplification: with leveled compaction a byte is rewritten roughly 10x per level it descends, while size-tiered compaction writes less but leaves more overlapping SSTables, so reads touch more files and space amplification can reach 2x during a compaction. Cassandra defaults to size-tiered; RocksDB defaults to leveled.

### Conflicts

| Strategy | How | Tradeoff |
|---|---|---|
| Last-write-wins | Higher timestamp wins | Simple, but clock skew means "last" is a lie and a concurrent write is silently lost |
| Vector clocks | Value carries `{nodeA: v1, nodeB: v2}`; VC1 <= VC2 on all counters means VC2 is newer; otherwise concurrent | Surfaces conflicts to the client for merge; more complex |
| Read repair | Coordinator pushes the winning version to stale replicas seen during a quorum read | Cheap convergence for hot keys |

Use LWW where loss is tolerable (a `last_updated` field); use vector clocks when a lost write is a correctness bug and the client can merge.

### Failure detection and recovery

- **Gossip:** every second each node shares cluster state with 3 random peers; failures propagate in O(log N) rounds with no central coordinator.
- **Phi accrual detector:** computes a suspicion level from heartbeat inter-arrival times; `phi > 8` declares failure, adapting to network jitter.
- **Hinted handoff:** while node N is down, another node stores the write with a hint and forwards it on recovery, so writes stay available.
- **Merkle-tree anti-entropy:** after recovery, replicas compare tree hashes of key ranges and sync only the divergent leaves, so repair cost scales with drift, not data size.

Hinted handoff keeps writes available during the failure; Merkle trees reconcile cheaply after it. They solve different phases.

## 3. Worked Numerical / Trace Example

```text
Data:            10 TB logical * RF 3           = 30 TB on disk
Node sizing:     4 TB disk, keep <= 50% full    = 2 TB usable
Nodes:           30 TB / 2 TB                   = 15 nodes (round to 18 for N+3 headroom)
Throughput:      reads 100K/s, writes 10K/s
  replica writes: 10K * 3                       = 30K/s cluster-wide
  quorum reads:   100K * R(2) (or 1 + digests)  = up to 200K replica reads/s
  per node:       (30K + 200K) / 15             = ~15K ops/s (peak 2x = 30K) -- fine for NVMe SSD + LSM
Vnodes:          15 nodes * 150                 = 2,250 ring positions
Join node 16:    moves ~1/16                    = ~6% of data = ~1.9 TB streamed from many donors
Naive % N:       16 nodes: 15/16                = ~94% of keys would move
Value budget:    avg 10 KB * 1B keys            = 10 TB (consistent with the 10 TB target)
```

Write trace for `put(k, v)` with W=2: client hashes k, contacts coordinator A; A writes to its commit log and memtable and sends to B and C in parallel; after B's ack (2 of 3) A returns success; C's ack arrives later, or if C is down A stores a hint on D. Read repair or a Merkle sync fixes C afterwards.

## 4. Minimal Code / Config / Execution Pattern

```text
get(key: string)  -> (value: bytes, version: VectorClock)
put(key: string, value: bytes, ttl: int?, consistency: "one" | "quorum" | "all") -> VectorClock
delete(key: string) -> void

# internal node-to-node (gRPC)
Replicate(key, value, version, coordinator_id) -> ack
AntiEntropy(range) -> list[{key, version}]
Heartbeat(node_id, timestamp) -> status
```

KV stores use a binary protocol (Redis RESP, DynamoDB over HTTPS) for throughput, not a human-readable REST API.

```python
import bisect
import hashlib


class Ring:
    def __init__(self, nodes, vnodes=150):
        self.ring = []  # sorted list of (hash, node)
        for n in nodes:
            for i in range(vnodes):
                self.ring.append((self._h(f"{n}#{i}"), n))
        self.ring.sort()
        self.keys = [h for h, _ in self.ring]

    @staticmethod
    def _h(s):
        return int(hashlib.md5(s.encode()).hexdigest(), 16)

    def preference_list(self, key, n=3):
        """First n distinct physical nodes clockwise from the key."""
        i = bisect.bisect(self.keys, self._h(key)) % len(self.ring)
        out = []
        while len(out) < n:
            node = self.ring[i % len(self.ring)][1]
            if node not in out:
                out.append(node)
            i += 1
        return out


def dominates(vc1, vc2):
    """True if vc1 >= vc2 on every counter (vc1 is same or newer)."""
    return all(vc1.get(k, 0) >= v for k, v in vc2.items())


def compare(vc1, vc2):
    if dominates(vc1, vc2) and dominates(vc2, vc1):
        return "equal"
    if dominates(vc1, vc2):
        return "vc1_newer"
    if dominates(vc2, vc1):
        return "vc2_newer"
    return "concurrent"  # surface both versions to the client
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Mass rebalance on resize | Disk and network saturated | `hash % N` partitioning | Consistent hashing with vnodes |
| Hot partition | One node at 100% CPU | Skewed key popularity | Key salting, more vnodes, replicate hot keys, cache |
| Silent lost update | Concurrent writes, one vanishes | LWW with clock skew | Vector clocks or CRDT merge |
| Stale read | Old value after a write | W=1/R=1 or sloppy quorum | R+W>N, read repair |
| Hint overflow | Node returns, never catches up | Long outage, hints dropped | Bounded hint window then Merkle repair |
| Tombstone bloat | Read latency creeps up | Deleted data not compacted | gc_grace tuning, regular compaction |
| Read amplification | Slow reads on cold keys | Many SSTables, Bloom filter misses | Leveled compaction, bigger Bloom filters |
| Split brain write | Divergent replicas after partition | AP choice | Anti-entropy and client merge |

**What breaks first in practice:** compaction and hot keys. LSM compaction competes with foreground I/O and produces latency spikes, and a few viral keys overload one replica set long before total capacity is touched.

## 6. Interview Angles

**[Easy] Why use consistent hashing instead of `hash(key) % N`?**
Modulo remaps about N/(N+1) of keys when N changes; consistent hashing remaps about 1/N, only the new node's range. Vnodes spread load and let bigger machines own more of the ring.
**Cross-questions to expect:** What do vnodes add? How do you place replicas?
**Trap:** Saying consistent hashing balances load by itself; without vnodes it is uneven.

**[Medium] Explain quorum reads and writes, and how an LSM tree differs from a B-tree.**
With N=3, W=2 and R=2 give `R+W>N`, so any read overlaps the latest acknowledged write; W=1 trades consistency for latency. LSM turns writes into sequential appends (commit log plus memtable plus flushed SSTables), reads use Bloom filters to skip files, and compaction cleans up; B-trees do random in-place updates.
**Cross-questions to expect:** What is a tombstone? Why does a Bloom filter help? What is write amplification?
**Trap:** Claiming `R+W>N` gives linearizability under sloppy quorums.

**[Hard] A node fails and recovers. Walk through the data flow, and how do you handle conflicting writes and range queries?**
Gossip and phi accrual mark the node down; the coordinator stores hinted handoffs on another node; on recovery hints are replayed, then Merkle-tree comparison repairs anything missed. Conflicts: vector clocks detect concurrency and return siblings to the client, or CRDT/LWW if loss is acceptable. Range queries do not work with hash partitioning; use range sharding (Bigtable style) or a secondary ordered index, accepting hot-spot risk.
**Cross-questions to expect:** How do you choose the hint retention window? Compare DynamoDB, Cassandra and Redis.
**Trap:** Using LWW and not mentioning silent data loss.

## 7. Takeaways & Connections

- Consistent hashing minimizes movement (about 1/N of keys); vnodes decouple load from node count.
- Leaderless quorum replication with tunable W/R is the AP backbone; `R+W>N` gives overlap, not magic.
- LSM trees (commit log, memtable, SSTable, Bloom filter) fit write-heavy workloads; compaction is the hidden cost.
- Hinted handoff keeps writes up during failure; Merkle anti-entropy converges afterwards.

Related: [Consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md) ([lab 01](../../labs/01_consistent_hashing.py)), [Replication](../../02-building-blocks/03-data-partitioning/02-replication.md), [Consistency and conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md), [DynamoDB internals](../../04-advanced-topics/03-internals/08-dynamodb-internals.md), [Cassandra internals](../../04-advanced-topics/03-internals/05-cassandra-internals.md), [Distributed cache (hard)](../03-hard/distributed-cache.md), [URL shortener](url-shortener.md). Frameworks: [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs cheat sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
