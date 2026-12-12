---
module: "System Design / Advanced Topics"
topic: "PostgreSQL Internals"
subtopic: "Heap pages, MVCC tuple versions, VACUUM, XID wraparound, WAL, replication, isolation levels"
prerequisites: ["01-index-structures.md", "../../01-foundations/03-database-foundations/01-databases.md"]
difficulty: "advanced"
tags: ["postgresql", "mvcc", "vacuum", "wal", "replication", "internals"]
status: "unread"
---

# PostgreSQL Internals

```mermaid
flowchart LR
    TX["Transaction"] --> WB["WAL buffer"]
    WB -->|"fsync at commit"| WAL["WAL segments (sequential)"]
    TX --> SB["Shared buffers (heap pages)"]
    SB -->|"checkpoint / bgwriter"| HEAP["Heap files (8 KB pages)"]
    WAL --> REP["Streaming replicas / logical decoding"]
    VAC["VACUUM"] -->|"reclaims dead tuples"| HEAP
```

## 1. The Problem & Intuition

The [index structures](01-index-structures.md) lesson showed that a B-tree page is rewritten in place; PostgreSQL makes the opposite choice for rows, never overwriting them, and the rest of this lesson follows from that.

Imagine a ticket counter row reading `1`. Alice is changing it to `0` while Bob reads it. With naive locking Bob waits until Alice finishes, and with thousands of users the queue becomes the bottleneck. Without any protection Bob could see a half-written value. PostgreSQL's rule is that **readers never block writers and writers never block readers**, achieved by **MVCC**: an `UPDATE` does not overwrite the row, it writes a new version beside the old one, and each transaction sees the versions that were valid for its snapshot.

That solves contention but creates two new problems. Old versions accumulate and must be reclaimed (VACUUM), and a crash in the middle of changing a page must not lose committed work or corrupt data, which is the job of the **write-ahead log (WAL)**: record the change sequentially and durably first, apply it to the data files later.

## 2. First-Principles Mechanics

### Heap pages and tuples

Tables are stored as an unordered **heap** of 8 KB pages. A page has a 24-byte header, an array of 4-byte **line pointers**, and tuples packed from the end. Every tuple has a 23-byte header (padded to 24) holding `xmin` (the creating transaction ID), `xmax` (the deleting/updating transaction ID, 0 if none), `ctid` (physical location of this or the newer version) and infomask bits. A tuple identifier is `(page, offset)`. **All indexes, including the primary key, are secondary** and point at these physical locations; there is no clustered-index locality (unlike InnoDB, [MySQL internals](07-mysql-internals.md)); `CLUSTER` reorders once and does not maintain order.

### MVCC visibility

A snapshot records which transaction IDs were committed when it was taken. A tuple is visible if `xmin` is committed and visible to the snapshot, and `xmax` is either unset, aborted, or not visible to the snapshot. `UPDATE` therefore means: set `xmax` on the old tuple, insert a new tuple with `xmin` = current transaction, and chain via `ctid`. `DELETE` just sets `xmax`.

### Write amplification and HOT updates

Because the new tuple has a new physical location, every index would need a new entry even when no indexed column changed. A **HOT (heap-only tuple) update** avoids that: if no indexed column changed and the new version fits on the same page, the index entries are left alone and the old line pointer redirects to the new version. Hot tables should set `fillfactor` below 100 (for example 80 to 90) to leave room for HOT updates.

### VACUUM, bloat and wraparound

VACUUM removes dead tuples that no snapshot can see, updates the free-space and visibility maps (enabling index-only scans), and **freezes** old tuples. Autovacuum runs it in the background; if it falls behind, tables **bloat**: a row updated 500 times keeps 500 physical versions until reclaimed. Two global hazards:

- **Long transactions pin the horizon.** VACUUM can only remove tuples older than the oldest active snapshot, so a single idle-in-transaction session makes bloat accumulate across all tables.
- **XID wraparound.** Transaction IDs are 32-bit and compared circularly, so only about 2^31 (2.1 billion) are in the past. If old tuples are not frozen in time, PostgreSQL stops accepting writes to protect data. Monitor `age(datfrozenxid)`.

### WAL, checkpoints, replication

Commit appends WAL records and `fsync`s them; data pages stay dirty in **shared buffers** and are flushed later by the background writer and **checkpoints**. After a crash, recovery replays WAL from the last checkpoint. The same log powers everything downstream:

- **Streaming (physical) replication:** replicas replay WAL byte for byte. `synchronous_commit` ranges from `off` (small loss window) to `on` (local flush), `remote_write`, and `remote_apply` (replica has applied it, so no stale reads there).
- **Logical decoding:** WAL becomes row-level change events, the basis of CDC tools such as Debezium ([Change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md)).
- **Replication slots** make the primary retain WAL until a consumer confirms; a dead or slow consumer lets WAL fill the disk.
- **PITR:** base backup plus archived WAL restores to any moment.

### Process model, TOAST and WAL tuning

Each connection is a separate OS process (a forked backend), costing several MB of memory plus catalog caches, so a few hundred direct connections is a practical ceiling and a pooler such as PgBouncer in transaction mode sits in front of anything with thousands of clients. Values over about 2 KB are compressed and moved out of line into a **TOAST** table, so a wide `jsonb` column does not bloat the heap page, but updating it rewrites the whole value. `shared_buffers` is usually set to about 25% of RAM because Postgres also depends on the OS page cache. Checkpoints fire every `checkpoint_timeout` (5 min default) or when WAL reaches `max_wal_size` (1 GB default, often raised to tens of GB on busy systems); after a checkpoint the first touch of each page writes a full 8 KB image into WAL (`full_page_writes`) to survive torn pages, which is why WAL volume spikes right after a checkpoint.

Row-level locks are stored in the tuple (`xmax` plus lock bits), not in a lock table, so `SELECT ... FOR UPDATE` writes to the heap. `FOR UPDATE SKIP LOCKED` lets workers pull jobs from a table without blocking each other, which is the basis of Postgres-as-a-queue.

### Isolation levels

| Level | Snapshot | Notes |
|---|---|---|
| Read Committed (default) | New snapshot per statement | Non-repeatable reads and lost updates across statements possible |
| Repeatable Read | One snapshot per transaction | Also prevents phantoms; write conflicts raise serialization failure to retry |
| Serializable (SSI) | One snapshot plus dependency tracking | True serializability; aborts dangerous cycles (SQLSTATE `40001`), so retry |

## 3. Worked Numerical / Trace Example

### MVCC tuple trace (the ticket counter)

```text
Page 0 initially empty. Row: tickets = 1.

T100: INSERT tickets=1, commit.
  tuple (0,1): xmin=100, xmax=0, ctid=(0,1), data tickets=1

Reader R (snapshot taken after T100, before T105 commits) begins.

T105: UPDATE tickets=0, commit.
  tuple (0,1): xmin=100, xmax=105, ctid=(0,2)    <- old version, marked superseded
  tuple (0,2): xmin=105, xmax=0,   ctid=(0,2)    <- new version

R reads: (0,1) xmin=100 visible, xmax=105 not visible to R's snapshot -> sees tickets=1
New transaction T110 reads: (0,1) xmax=105 committed and visible -> skip; (0,2) visible -> tickets=0

VACUUM (once no snapshot is older than 105): (0,1) is dead -> line pointer freed.
```

No locks were taken by the reader, and the writer did not wait for it.

### Page capacity and bloat

Row payload 100 B; tuple = 24 B header + 100 B = 124 B, aligned to 128 B; plus 4 B line pointer = 132 B per tuple.

```text
Usable page space : 8192 - 24 = 8168 B
Tuples per page   : floor(8168 / 132) = 61
1,000,000 rows    : ceil(1,000,000 / 61) = 16,394 pages x 8 KB = ~131 MB
Update every row once (no HOT, no vacuum): 2,000,000 tuples = 32,788 pages = ~262 MB
Update every row 500 times with no vacuum : ~500x -> ~65 GB for 131 MB of live data
```

Each non-HOT update also writes a new entry into every index on the table.

### XID wraparound clock

```text
Usable XIDs before danger : 2^31 = 2,147,483,648
At 5,000 write transactions/s : 2,147,483,648 / 5,000 = 429,497 s = 4.97 days
Default autovacuum_freeze_max_age = 200,000,000 -> forced anti-wraparound vacuum after
  200,000,000 / 5,000 = 40,000 s = 11.1 hours
```

So a freeze vacuum blocked for a few days on a busy cluster can halt writes.

## 4. Minimal Code / Config / Execution Pattern

```sql
-- Watch MVCC internals directly
CREATE EXTENSION IF NOT EXISTS pageinspect;
CREATE TABLE tickets (id int PRIMARY KEY, remaining int) WITH (fillfactor = 80);
INSERT INTO tickets VALUES (1, 1);
UPDATE tickets SET remaining = 0 WHERE id = 1;

SELECT lp, t_xmin, t_xmax, t_ctid FROM heap_page_items(get_raw_page('tickets', 0));

-- Bloat and vacuum health
SELECT relname, n_live_tup, n_dead_tup, last_autovacuum
FROM pg_stat_user_tables ORDER BY n_dead_tup DESC LIMIT 10;

-- Wraparound risk
SELECT datname, age(datfrozenxid) FROM pg_database ORDER BY 2 DESC;

-- Idle-in-transaction sessions pinning the horizon
SELECT pid, state, xact_start FROM pg_stat_activity
WHERE state = 'idle in transaction' ORDER BY xact_start;

-- Inactive replication slots retaining WAL
SELECT slot_name, active, pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained
FROM pg_replication_slots;
```

```text
# postgresql.conf (relevant knobs)
synchronous_commit = remote_apply
autovacuum_vacuum_scale_factor = 0.05
idle_in_transaction_session_timeout = '60s'
max_slot_wal_keep_size = '50GB'
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Table bloat | Table far larger than live data, slow scans | Autovacuum behind or pinned horizon | Tune autovacuum, kill idle transactions, `pg_repack` |
| XID wraparound halt | Database refuses writes | Freezing not keeping up | Monitor `age(datfrozenxid)`, vacuum freeze, fix long transactions |
| Write amplification | Single-column UPDATE is slow, indexes bloat | New tuple plus entry in every index | HOT updates: lower fillfactor, avoid indexing hot-updated columns |
| Disk fills on primary | WAL directory grows | Inactive logical replication slot | Monitor slot lag, drop dead slots, `max_slot_wal_keep_size` |
| Stale replica reads | Read-your-writes violated | Asynchronous streaming replication | `remote_apply` or route critical reads to primary |
| Serialization failures | `40001` errors under load | Repeatable Read/Serializable conflicts | Application retry loop |
| Index-only scan not used | Heap fetches despite covering index | Visibility map not set (vacuum behind) | Vacuum more frequently |

What breaks first in practice is vacuum, not CPU: a long-running or idle-in-transaction session quietly pins the snapshot horizon, bloat grows across tables, queries slow and disks fill; the extreme end is wraparound. WAL growth from a forgotten replication slot is the second classic outage.

## 6. Interview Angles

**[Easy] What is MVCC and why does PostgreSQL use it?**
Updates create a new row version instead of overwriting, and each transaction reads the versions visible to its snapshot, so readers and writers do not block each other.
**Cross-questions to expect:** What do `xmin` and `xmax` mean? How does a delete work?
**Trap:** Saying MVCC removes all locking; writers to the same row still conflict.

**[Medium] Why does PostgreSQL need VACUUM, and what happens if it falls behind?**
Every UPDATE/DELETE leaves a dead tuple. VACUUM reclaims space no snapshot can see, maintains the visibility map and freezes old XIDs. If it lags, tables bloat, scans and index scans slow, disks fill; long-running transactions prevent reclamation globally; in the extreme XID wraparound stops writes.
**Cross-questions to expect:** What is a HOT update? Why does fillfactor matter? How would you detect bloat?
**Trap:** Thinking `VACUUM` returns disk space to the OS (only `VACUUM FULL` or repack rewrites the file).

**[Hard] How does the WAL provide durability and enable replication, and what are the operational risks?**
Commit flushes sequential WAL records before data pages are written; recovery replays from the last checkpoint. Replicas replay the same stream (physical), and logical decoding turns it into change events for CDC. Risks: replication slots retain WAL if a consumer dies and fill the disk; asynchronous replicas lag; `synchronous_commit` trades latency for loss window.
**Cross-questions to expect:** What does a checkpoint do? `remote_write` versus `remote_apply`? How does PITR work?
**Trap:** Claiming WAL means data files are always current; pages are flushed lazily.

**[Medium] Which isolation levels does PostgreSQL implement and what must the application do?**
Read Committed (default, per-statement snapshot), Repeatable Read (transaction snapshot, also blocks phantoms, may abort on write conflict) and Serializable via SSI. At the stronger levels the application must retry on `40001`.
**Cross-questions to expect:** How does SSI differ from locking? When do lost updates occur?
**Trap:** Assuming Repeatable Read behaves like MySQL's, which differs in gap locking and snapshot rules.

## 7. Takeaways & Connections

- MVCC writes new tuple versions: reads are lock-free, but every update costs space, index work and later vacuum.
- Visibility is `xmin`/`xmax` against a snapshot; a 100-byte row costs 132 bytes of page space, 61 per 8 KB page.
- Vacuum health (long transactions, autovacuum tuning, freeze age) is the main operational concern; wraparound arrives in days at 5,000 transactions per second.
- WAL is both the durability mechanism and the backbone of replication, CDC and PITR; slots need monitoring.

Related: [Index structures](01-index-structures.md), [MySQL internals](07-mysql-internals.md), [Database internals](../../03-scaling/02-database-internals.md), [Database scaling](../../03-scaling/03-database-scaling.md), [Change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md), [Consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md).

Applied in: [Booking system](../../05-hld-problems/01-easy/booking-system.md), [Hotel booking](../../05-hld-problems/03-hard/hotel-booking.md), [Ticketmaster seat booking](../../05-hld-problems/03-hard/ticketmaster-seat-booking.md).
