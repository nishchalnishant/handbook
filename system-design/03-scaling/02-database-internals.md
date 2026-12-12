---
module: "System Design / Scaling"
topic: "Database Storage Internals"
subtopic: "B-tree vs LSM-tree, write/read/space amplification, compaction, tombstones, WAL, MVCC"
prerequisites: ["01-scaling-fundamentals.md", "../01-foundations/03-database-foundations/01-databases.md"]
difficulty: "intermediate"
tags: ["b-tree", "lsm-tree", "wal", "mvcc", "compaction", "storage-engine"]
status: "unread"
---

# Database Storage Internals

```mermaid
flowchart LR
    W["Write"] --> WAL["WAL / Commit Log (sequential, fsync)"]
    WAL --> MEM["Memtable (sorted, in RAM)"]
    MEM -->|"flush when full"| L0["SSTable L0 (immutable)"]
    L0 -->|"compaction"| L1["SSTable L1..Ln (merged)"]
    R["Read"] --> MEM
    R -->|"Bloom filter check"| L0
    R --> L1
```

## 1. The Problem & Intuition

Disks are slow at random access and fast at sequential access, so every storage engine is a bet on how to arrange bytes. Picture a doctor's filing cabinet. Option one: on every check-in, find the exact alphabetical folder, slot the record in, and shift the rest. Finding "John Smith" later takes seconds, but check-in is slow. Option two: toss each record into a box. Check-in is instant, but finding a file means digging through the box.

Option one is the **B-tree** (PostgreSQL, MySQL/InnoDB, Oracle): fast reads, expensive in-place writes. Option two, made disciplined, is the **LSM-tree** (Cassandra, RocksDB, DynamoDB's storage layer, HBase): fast sequential writes, with the sorting and cleanup deferred to background compaction. You cannot minimize read cost, write cost and space at once; choosing an engine is choosing which to pay. This lesson stays at the conceptual level; engine detail is in [PostgreSQL internals](../04-advanced-topics/03-internals/06-postgresql-internals.md), [MySQL internals](../04-advanced-topics/03-internals/07-mysql-internals.md), [Cassandra internals](../04-advanced-topics/03-internals/05-cassandra-internals.md) and [index structures](../04-advanced-topics/03-internals/01-index-structures.md).

## 2. First-Principles Mechanics

### B-tree

Data lives in fixed-size pages (commonly 8 to 16 KB) arranged in a balanced tree. Interior pages hold keys and child pointers; leaves hold rows or row pointers. With hundreds of keys per page the fanout is large, so even a billion rows need only about 4 levels, and a lookup touches about 4 pages (the root and upper levels are usually cached). An insert must locate the right leaf and modify it in place; when the page is full it **splits**, possibly cascading up. Random in-place writes are why writes are slower, and split pages leave leaves roughly two-thirds full, which is the space cost. Fit: read-heavy workloads such as e-commerce, feeds, forums.

### LSM-tree

A write is appended to a **write-ahead log** (commit log) for durability and inserted into an in-memory sorted **memtable**. When the memtable fills, it is flushed as an immutable, sorted **SSTable**. Reads check the memtable and then SSTables, newest first. A background **compaction** merges SSTables, discarding overwritten and deleted data. Fit: firehose workloads such as IoT, GPS, logs, tickers.

An LSM read is short-circuited rather than a blind search:

- **Per-SSTable Bloom filter** ([Bloom filter](../02-building-blocks/02-performance/04-bloom-filter.md)) skips files that definitely lack the key; a 1% false-positive rate means 1% wasted seeks.
- **Fence pointers / sparse index** hold the first key of each block in memory, so you binary-search to one block instead of scanning.
- **Block cache** keeps recently read blocks in RAM.

### The three amplifications

| Amplification | Meaning | B-tree | LSM-tree |
|---|---|---|---|
| Write | bytes written per logical byte | Page rewrite plus WAL, in place and bounded | Higher over time: each byte rewritten at every compaction level |
| Read | disk reads per lookup | About 1 (tree walk to one page) | Memtable plus N SSTables, mitigated by Bloom filters |
| Space | disk per logical byte | About 1 plus fragmentation | Extra copies until compaction; tombstones linger |

You pick two and pay the third (the RUM conjecture: Read, Update, Memory).

### Compaction strategy is the tuning knob

| Strategy | Write amp | Read/Space amp | Use when |
|---|---|---|---|
| STCS (size-tiered) | Low | High; space spikes during merge | Write-heavy, append-mostly |
| LCS (leveled) | High | Low; one file per level per key | Read-heavy, update-heavy |
| TWCS (time-windowed) | Low | Low for time series | TTL'd time series; drop whole expired SSTables |

STCS can transiently double disk usage during a major compaction, so keep headroom.

### Tombstones

SSTables are immutable, so a delete writes a **tombstone** marker that hides older values. Tombstones are reclaimed only after compaction merges past all older copies and a grace period (`gc_grace_seconds` in Cassandra) that must exceed the repair interval; otherwise a deleted value can resurrect from a replica that missed the delete. Range scans across many tombstones are slow, which is why a delete-heavy work queue in Cassandra is an anti-pattern.

### Durability: WAL and fsync

Both engines write the WAL before acking, so a crash after ack is recoverable by replay. The tradeoff is fsync policy: fsync per commit is durable but slow; group commit or periodic fsync is fast but may lose the last few milliseconds of acknowledged writes. In Postgres this is `synchronous_commit` (and `fsync`).

### MVCC

B-tree relational engines usually pair the tree with **multi-version concurrency control**: each row keeps versions tagged by transaction IDs, readers see a consistent snapshot without blocking writers, and old versions are garbage-collected later (VACUUM in Postgres, undo-log purge in InnoDB). Readers never wait on writers; the cost is version bloat and cleanup work. Version handling differs by engine; see the Postgres and MySQL internals pages.

## 3. Worked Numerical / Trace Example

**IoT ingest: 100,000 writes/s of 100 bytes.**

```text
logical rate     = 100,000 x 100 B = 10 MB/s  = 864 GB/day
LSM foreground   : sequential WAL + memtable  ~ 10 MB/s of sequential disk writes
memtable 64 MB   : flush every 64 / 10 = 6.4 s
B-tree worst case: each insert dirties a random 8 KB page
                   100,000 x 8 KB = 800 MB/s of random page writes (80x the logical rate)
```

Real B-trees batch via the buffer pool and WAL, so the true cost is lower, but random page writes remain the pressure point, and the LSM gap is why Cassandra fits this workload.

**LSM read with Bloom filters.** 5 SSTables, 10 bits/key (about 1% false positives).

```text
without filters: up to 5 SSTable probes per read
with filters   : expected extra probes = 5 x 0.01 = 0.05, plus 1 real probe ~ 1.05
```

**B-tree depth.** 8 KB page, ~16 bytes per key+pointer gives fanout about 500. `500^3 = 1.25 x 10^8`, `500^4 = 6.25 x 10^10`, so 1 billion rows fit in 4 levels.

**MVCC snapshot trace.** Row `balance = 100` was written by txn 10. Txn 20 starts a read (snapshot sees txns up to 20). Txn 25 then updates the row to 70 and commits.

```text
versions on disk: (balance=100, xmin=10, xmax=25)  (balance=70, xmin=25)
txn 20 reads  -> 100   (25 is after its snapshot, so the new version is invisible; no lock taken)
txn 30 reads  -> 70
vacuum may remove the old version only after every snapshot older than 25 has finished
```

A single forgotten long transaction therefore pins the old version, which is the mechanism behind table bloat in the failure table below.

## 4. Minimal Code / Config / Execution Pattern

```sql
-- PostgreSQL: B-tree index and plan check
CREATE INDEX idx_orders_user_created ON orders (user_id, created_at);
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM orders WHERE user_id = 42 ORDER BY created_at DESC LIMIT 20;

-- Durability vs latency knob
SET synchronous_commit = off;   -- may lose last few ms on crash, much faster commits
```

```sql
-- Cassandra (CQL): time-series table with time-window compaction and TTL
CREATE TABLE sensor_readings (
  device_id  text,
  bucket     date,
  ts         timestamp,
  temp_c     double,
  PRIMARY KEY ((device_id, bucket), ts)
) WITH compaction = {'class': 'TimeWindowCompactionStrategy',
                     'compaction_window_unit': 'DAYS',
                     'compaction_window_size': 1}
  AND default_time_to_live = 2592000;
```

```python
import bisect

class TinyLSM:
    """Conceptual LSM: memtable flushes to immutable sorted runs; reads go newest first."""
    TOMBSTONE = object()

    def __init__(self, limit=4):
        self.mem, self.runs, self.limit = {}, [], limit

    def put(self, k, v):
        self.mem[k] = v
        if len(self.mem) >= self.limit:
            self.runs.insert(0, sorted(self.mem.items()))
            self.mem = {}

    def delete(self, k):
        self.put(k, self.TOMBSTONE)

    def get(self, k):
        if k in self.mem:
            v = self.mem[k]
            return None if v is self.TOMBSTONE else v
        for run in self.runs:
            keys = [x[0] for x in run]
            i = bisect.bisect_left(keys, k)
            if i < len(run) and run[i][0] == k:
                v = run[i][1]
                return None if v is self.TOMBSTONE else v
        return None
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| LSM read latency climbs | p99 reads degrade over time | Compaction behind; too many SSTables to probe | Tune or switch to LCS; add compaction throughput |
| Disk doubles then drops | Spike at off-hours | STCS merge needs transient space | Keep about 50% headroom, or use LCS/TWCS |
| Deleted data returns | Value resurrects after repair | `gc_grace_seconds` elapsed before repair | Repair within gc_grace |
| Slow range scans | Timeouts on queue-like tables | Millions of tombstones | Avoid delete-heavy modeling; TTL/TWCS |
| B-tree write stalls | Latency spikes under heavy insert | Page splits, random IO, checkpoints | Sequential keys, fill factor, batch writes |
| Lost acked writes | Missing last ms of data after crash | fsync relaxed (`synchronous_commit=off`) | Use fsync per commit for critical data |
| Table bloat | Disk grows, queries slow | MVCC dead versions not vacuumed | Tune autovacuum; avoid long transactions |

**What breaks first in practice:** for LSM stores, compaction falling behind (read amplification and disk headroom); for B-tree stores, long-running transactions that block vacuum and bloat tables, and index write overhead on hot tables.

## 6. Interview Angles

**[Easy] B-tree vs LSM-tree?**
B-trees keep sorted pages in a balanced tree: fast reads, slower in-place writes with page splits. LSM-trees append to a log and memtable, flush sorted immutable files, and merge in the background: fast writes, slower reads.
**Cross-questions to expect:** Which databases use which? What is the read cost of an LSM? Why is a B-tree depth only about 4?
**Trap:** Saying LSM "doesn't sort"; it sorts in memory before flushing.

**[Medium] 100,000 sensor readings per second: which engine?**
LSM-based store such as Cassandra: sequential appends absorb the rate, and TWCS plus TTL drops expired data cheaply. A B-tree would thrash on random page writes.
**Cross-questions to expect:** How would you query recent readings? What partition key avoids hot partitions? What if you also need ad hoc analytics?
**Trap:** Ignoring partition design; one device per partition forever grows unbounded (bucket by time).

**[Hard] If LSM rewrites data in compaction, why is it better for writes?**
The foreground write is a cheap sequential append. The rewrite cost is deferred and amortized in the background, whereas a B-tree pays random-write page splits synchronously. Total bytes written may be higher; latency of the write path is lower.
**Cross-questions to expect:** Define write amplification. When does leveled compaction hurt? What do you monitor?
**Trap:** Claiming LSM writes fewer bytes overall.

**[Hard] You deleted rows, disk didn't shrink, and a value came back. Why?**
Tombstones persist until compaction and gc_grace; if a replica missed the delete and gc_grace passed before repair, the old value resurrects. Run repair within gc_grace.
**Cross-questions to expect:** What is a zombie? How does TTL relate? Why not set gc_grace to 0?
**Trap:** Assuming deletes free space immediately.

## 7. Takeaways & Connections

- B-tree: balanced pages, in-place updates, MVCC; best for read-heavy relational work.
- LSM: WAL, memtable, SSTables, compaction; best for write-heavy ingest; mitigate reads with Bloom filters and sparse indexes.
- Amplification triad and compaction strategy are the real tuning language; WAL fsync is the durability knob.
- Engine detail: [PostgreSQL](../04-advanced-topics/03-internals/06-postgresql-internals.md), [MySQL](../04-advanced-topics/03-internals/07-mysql-internals.md), [Cassandra](../04-advanced-topics/03-internals/05-cassandra-internals.md), [DynamoDB](../04-advanced-topics/03-internals/08-dynamodb-internals.md), [index structures](../04-advanced-topics/03-internals/01-index-structures.md).
- Next: [database scaling](03-database-scaling.md); background: [databases](../01-foundations/03-database-foundations/01-databases.md), [storage fundamentals](../01-foundations/02-hardware-and-networking/01-storage-fundamentals.md).
