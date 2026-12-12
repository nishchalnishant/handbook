---
module: "System Design / Advanced Topics"
topic: "MySQL Internals (InnoDB)"
subtopic: "Clustered index, secondary indexes, buffer pool, redo/undo logs, MVCC, gap locks, binlog replication"
prerequisites: ["01-index-structures.md", "06-postgresql-internals.md"]
difficulty: "advanced"
tags: ["mysql", "innodb", "b-tree", "mvcc", "redo-log", "binlog", "internals"]
status: "unread"
---

# MySQL Internals (InnoDB)

```mermaid
flowchart LR
    C["Client UPDATE"] --> BP["Buffer Pool (dirty page)"]
    BP --> RL["Redo Log (fsync on commit)"]
    BP --> UL["Undo Log (old version)"]
    RL --> BL["Binlog (2PC with redo)"]
    BP -.->|"checkpoint, lazy"| TS["Tablespace (B+Tree pages)"]
    BL --> R["Replica"]
```

## 1. The Problem & Intuition

A database must answer two conflicting demands. Reads by key must touch very few disk pages, and a commit must survive power loss without waiting for random page writes to a sorted structure. Writing every update straight into its final B+Tree position costs a random seek per commit. Keeping updates only in RAM loses them on a crash.

PostgreSQL answers with a heap: rows sit in insertion order, and every index (including the primary key) points at a physical tuple location. InnoDB, MySQL's default engine, makes a different bet. The table itself *is* the primary-key B+Tree, so `WHERE id = 500` walks the tree and lands on the row. The price is that every other index cannot point at a physical location (rows move when pages split), so it points at the primary key instead, and a lookup through it takes two tree traversals. Durability comes from a sequential redo log, and the data pages are written lazily.

Most InnoDB interview questions reduce to this design: what the clustered index costs you, how commit avoids writing data pages, and how undo plus read views let readers skip locks.

## 2. First-Principles Mechanics

### Clustered index and secondary indexes

Leaf nodes of the primary-key B+Tree hold full rows, stored in 16KB pages by default. A table has exactly one clustered index. If you declare no primary key, InnoDB uses the first unique non-null index, or fabricates a hidden 6-byte row id. A **secondary index** stores `(indexed columns, primary key)` in its leaves. A lookup by secondary key finds the PK, then performs a second traversal of the clustered tree, called a bookmark lookup. A **covering index**, one that contains every column the query needs, skips the second hop.

Because the PK is copied into every secondary index entry, a fat PK (a 100-character string, a random UUID) multiplies index size, and random UUIDs also cause page splits as inserts land mid-tree. An auto-increment integer appends at the right edge of the tree and keeps pages dense.

### The write path: buffer pool, redo, checkpoint

1. **Buffer pool.** The page is modified in RAM and becomes dirty. This is the most important memory structure; size it to roughly 70 to 80 percent of RAM on a dedicated host.
2. **Redo log.** A physical description of the change is appended to the redo log and fsynced at commit. `innodb_flush_log_at_trx_commit=1` fsyncs on every commit (full durability); `2` writes to the OS cache each commit and fsyncs about once a second; `0` flushes about once a second from InnoDB itself.
3. **Change buffer.** Secondary-index changes for pages not in the buffer pool are queued and merged later, avoiding a random read per insert.
4. **Checkpoint.** Background threads flush dirty pages. The redo log is circular; if it fills before the checkpoint advances, commits stall. `innodb_redo_log_capacity` is a primary write-throughput lever.

Commit durability comes from the redo fsync, not from writing the data page. After a crash, InnoDB replays the redo log from the last checkpoint. Because a 16 KB page is written as four 4 KB OS blocks, a power loss can leave a torn page that redo cannot repair (redo records are deltas against an intact page), so InnoDB first writes dirty pages to the **doublewrite buffer** and then to their home location; this is the InnoDB counterpart to PostgreSQL's full-page writes. The buffer pool itself is an LRU split into young and old sublists (the old sublist gets about 37%), so a single large table scan cannot flush the hot working set.

### Undo log, MVCC, and locking

Before changing a row, InnoDB writes its old version to the **undo log**. That serves `ROLLBACK` and also MVCC: each transaction receives a **read view**, a snapshot of which transaction ids are visible, and reconstructs older row versions by walking the undo chain. Readers take no row locks and writers do not block them. `REPEATABLE READ` (the default) takes the read view at the first read and reuses it; `READ COMMITTED` takes a fresh one per statement. An old open read view stops purge, so the undo history list grows. This differs from PostgreSQL, which keeps old versions in the heap and needs VACUUM.

Under `REPEATABLE READ`, locking reads and writes use **next-key locks** (a record lock plus a gap lock on the interval before it) to prevent phantoms. A `WHERE` on an unindexed column locks every row it scans. Two transactions that each take a gap lock and then insert into it deadlock; InnoDB detects the cycle, rolls one back with `ER_LOCK_DEADLOCK`, and the application must retry.

### Redo log versus binlog

| Log | Layer | Purpose | Shape |
|---|---|---|---|
| Redo log | InnoDB engine | Crash recovery | Physical page changes, circular |
| Undo log | InnoDB engine | Rollback and MVCC | Old row versions, purged when unneeded |
| Binlog | MySQL server | Replication, point-in-time recovery | Logical events, append-only, retained |

Replicas apply the binlog in one of three formats. `STATEMENT` replays SQL and diverges on `NOW()`, `UUID()`, or `RAND()`. `ROW` ships row images, is deterministic, and is the default. `MIXED` uses statements when safe. Redo and binlog are kept consistent by an internal two-phase commit (prepare redo, write binlog, commit redo). Without it, a crash between the two writes would leave the primary and its replicas disagreeing. With **GTIDs** each transaction carries a global id, which makes promoting a replica and re-pointing others routine, and `rpl_semi_sync` or Group Replication can require at least one replica to acknowledge before commit returns, closing most of the lost-write window of default asynchronous replication. Replicas apply events with parallel workers, but replica lag still appears when one big transaction or a single hot table serialises the apply thread. For the general replication tradeoffs see [replication](../../02-building-blocks/03-data-partitioning/02-replication.md).

## 3. Worked Numerical / Trace Example

### Tree height and secondary-index size

An internal entry holds an 8-byte bigint key plus a 6-byte child pointer, 14 bytes. A 16KB page (16,384 bytes) holds about 16,384 / 14 = 1,170 entries. With 200-byte rows a leaf holds about 16,384 / 200 = 81, call it 80 rows.

```text
height 1 (root is leaf):        80 rows
height 2:            1,170 * 80 =            93,600 rows
height 3:        1,170^2 * 80 = 1,368,900 * 80 = 109,512,000 rows
```

About 110 million rows fit in a height-3 tree, so a PK point read is at most 3 page reads, and the root and level 2 are almost always in the buffer pool. A secondary lookup is two such traversals, around 6 page touches with the upper levels cached.

Now a secondary index on a 30-byte email for 100 million rows (raw bytes, ignoring page overhead):

```text
PK = bigint (8B):     (30 + 8)   * 100M =  3.8 GB
PK = 100-char string: (30 + 100) * 100M = 13.0 GB
```

Each additional secondary index multiplies that gap, and everything must also fit in the buffer pool to stay fast.

### Trace: `UPDATE accounts SET bal = 50 WHERE id = 500` (was 100)

```text
1. Locate page for id=500 via clustered index; load into buffer pool if absent.
2. Take row X-lock. Write undo record: (id=500, bal=100).
3. Modify bal to 50 in the buffer pool page; page is now dirty.
4. Append redo record for the page change; mark redo PREPARED.
5. COMMIT: write binlog event (ROW image 100 -> 50), then fsync redo COMMIT.
6. Return OK. The data page is still dirty in RAM.
7. Later: checkpoint flushes the page. A concurrent reader with an older
   read view follows the undo pointer and still sees bal = 100.
8. Crash after step 5, before step 7: restart replays redo and the row is 50.
```

## 4. Minimal Code / Config / Execution Pattern

```sql
CREATE TABLE accounts (
  id         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,  -- short, monotonic PK
  email      VARCHAR(100)    NOT NULL,
  bal        DECIMAL(12,2)   NOT NULL,
  created_at DATETIME        NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uk_email (email),
  KEY idx_created_bal (created_at, bal)   -- covering for the report below
) ENGINE=InnoDB;

-- Covered: reads only the secondary index, no bookmark lookup
EXPLAIN SELECT created_at, bal FROM accounts WHERE created_at >= '2026-01-01';
-- Extra: Using index

-- Inspect locks and undo pressure
SHOW ENGINE INNODB STATUS\G
SELECT trx_id, trx_started FROM information_schema.innodb_trx ORDER BY trx_started;
```

```text
# my.cnf essentials
innodb_buffer_pool_size = 48G          # ~75% of a 64G host
innodb_redo_log_capacity = 8G
innodb_flush_log_at_trx_commit = 1     # durable
sync_binlog = 1
binlog_format = ROW
transaction_isolation = REPEATABLE-READ   # READ-COMMITTED removes most gap locks
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Redo stall | Write throughput plateaus, commits wait | Circular redo log full, checkpoint behind | Raise `innodb_redo_log_capacity` and buffer pool, check disk IOPS |
| Undo bloat | History list length grows, disk grows | Long or idle-in-transaction read view blocks purge | Kill idle sessions, keep transactions short |
| Gap-lock deadlock | `ER_LOCK_DEADLOCK` on inserts with no row overlap | Next-key locks under REPEATABLE READ | Retry, use READ COMMITTED, index the predicate |
| Table-wide lock | Update blocks everything | `WHERE` on unindexed column locks all scanned rows | Add the index |
| Bloated secondary indexes | Memory and disk much larger than expected | Wide or random PK copied into every index | Short monotonic PK |
| Replica drift | Replica rows differ from primary | STATEMENT binlog with non-deterministic functions | Use ROW format |
| Lost commit after crash | Acknowledged write missing | `flush_log_at_trx_commit` not 1 or `sync_binlog` not 1 | Set both to 1 where durability matters |

What breaks first in practice is rarely the B+Tree. It is a long-running transaction that pins undo and holds locks, or a redo log sized for a smaller workload that makes commit latency spike under write bursts.

## 6. Interview Angles

**[Easy]** What is the difference between a clustered and a secondary index in InnoDB?
The clustered index is the table: the PK B+Tree whose leaves hold full rows, one per table. A secondary index is a separate tree whose leaves hold the indexed columns plus the PK, so using it needs a second lookup into the clustered tree unless the index covers the query.
**Cross-questions to expect:** What if there is no PK? Why prefer integer PKs? What is a covering index?
**Trap:** Saying the secondary index stores a physical row address. It stores the PK, because rows move on page splits.

**[Medium]** Does COMMIT write my row to disk?
No. It fsyncs the redo log record (and the binlog under 2PC). The dirty page stays in the buffer pool and is flushed at checkpoint. Crash recovery replays redo. A too-small redo log throttles writes because checkpointing cannot keep up.
**Cross-questions to expect:** What does `innodb_flush_log_at_trx_commit=2` risk? What is the change buffer? How do redo and binlog stay consistent?
**Trap:** Confusing redo (engine, physical, circular) with binlog (server, logical, replication).

**[Hard]** Two transactions insert different rows yet deadlock. How?
Under REPEATABLE READ both took next-key/gap locks on the same index interval via a range `SELECT ... FOR UPDATE` or `UPDATE`. Gap locks do not conflict with each other, but each insert needs an insert-intention lock that conflicts with the other's gap lock, forming a cycle. InnoDB aborts one. Fix by retrying, narrowing the predicate with an index, or using READ COMMITTED, which drops most gap locking.
**Cross-questions to expect:** Why do gap locks exist? Cost of READ COMMITTED for statement-based replication? How does a long transaction affect purge?
**Trap:** Assuming deadlocks require overlapping rows.

## 7. Takeaways & Connections

- The table is the PK B+Tree: PK reads are one traversal, secondary reads are two unless covered. Keep PKs short and monotonic.
- Durability is the redo fsync; data pages flush lazily. Undo plus read views give non-blocking reads, and a stale read view is the classic outage.
- Next-key locks prevent phantoms and cause surprising deadlocks; indexes decide how much you lock.
- Binlog drives replication, redo drives recovery, and 2PC keeps them aligned.
- Related: [index structures](01-index-structures.md), [PostgreSQL internals](06-postgresql-internals.md), [database internals](../../03-scaling/02-database-internals.md), [database scaling](../../03-scaling/03-database-scaling.md), [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md).
