---
module: "System Design / Foundations"
topic: "Databases for System Design"
subtopic: "SQL vs NoSQL, ACID/BASE, isolation levels, B+Tree vs LSM indexes, WAL, replication vs sharding, query-first NoSQL modeling"
prerequisites: ["../01-system-design-basics/01-fundamentals.md", "../02-hardware-and-networking/01-storage-fundamentals.md"]
difficulty: "beginner"
tags: ["system-design", "databases", "sql", "nosql", "acid", "isolation-levels", "indexes", "lsm-tree", "replication", "sharding"]
status: "unread"
---

# Databases for System Design

```mermaid
flowchart LR
    App["App Server"] -->|"writes"| P["Primary"]
    App -->|"reads"| R1["Replica 1"]
    App -->|"reads"| R2["Replica 2"]
    P -->|"WAL shipping"| R1
    P -->|"WAL shipping"| R2
    P --> W["WAL (sequential)"]
    P --> I["Index (B+Tree)"]
    I --> T["Table pages"]
```

## 1. The Problem & Intuition

User A has \$100 and tries to buy two \$100 TVs in the same millisecond. A naive store checks the balance for purchase 1 (it is \$100), checks it for purchase 2 (still \$100), approves both, and the balance goes to -\$100. Databases exist because "save text to a file" fails the moment two writers overlap, a machine loses power mid-write, or a billion rows must be searched in milliseconds. A database is software that prevents corruption under concurrency, survives crashes, and finds data without reading everything.

Pick the wrong one and the app is either painfully slow or silently loses data, which makes the choice among the costliest early decisions. The choice follows what the app does most: read fast, write fast, or never lose money. The rest of this lesson builds the toolkit in the order a request meets it: the data model (SQL vs NoSQL), the guarantees (ACID vs BASE and isolation), the lookup structure (indexes), and the ways to scale (replication and sharding).

## 2. First-Principles Mechanics

### SQL vs NoSQL

**SQL (relational)** databases (PostgreSQL, MySQL, Oracle) require a schema up front: typed columns, foreign keys, constraints. A user id in `orders` must exist in `users`. You normalize (store each fact once) and `JOIN` at read time. This buys integrity and flexible ad hoc queries; the cost is that joins and cross-row transactions are hard to spread across many machines, so SQL traditionally scales up first and out later.

**NoSQL** databases drop some of that structure to scale out and to model for specific access patterns:

| Family | Model | Examples | Best for |
|---|---|---|---|
| Document | JSON-like documents | MongoDB, Couchbase | User profiles, catalogs |
| Key-value | Key to opaque value | Redis, Memcached, DynamoDB | Cache, sessions, carts |
| Wide-column | Rows with sparse, partitioned column families | Cassandra, HBase | Time series, IoT, logs, heavy writes |
| Graph | Nodes and edges | Neo4j | Social graphs, recommendations, fraud |

The real reason to reach for NoSQL is rarely "flexibility"; it is **query-first modeling for horizontal scale**. In SQL you model entities and join at read time, and a cross-partition join is a scatter-gather. In NoSQL you denormalize and duplicate so each query touches one partition, designing the table around the query (DynamoDB single-table design, Cassandra's table-per-query). The partition key decides everything: it must spread load evenly and colocate data read together. A key like `country` for a US-heavy app creates a hot partition no hardware fixes. For selection guidance see [Database selection tree](../../07-interview-templates/02-cheat-sheets/03-database-selection-tree.md).

### Modeling workflow: entities, relationships, access patterns

Pick the schema in four moves. List the entities (Twitter: users, tweets, follows, likes). Mark relationships as one-to-one (user to profile), one-to-many (user to tweets) or many-to-many (follows, which becomes a join table with a composite primary key). Write down the access patterns and read/write ratios, since these decide everything after. Only then choose storage and shape the schema around your top three queries. Typical relational shapes: e-commerce `users`, `products`, `orders`, `order_items(order_id, product_id, quantity, price)`; chat `users`, `conversations(type 1:1 or group)`, `participants`, `messages(conversation_id, sender_id, ts)`.

**Normalize** (each fact once, foreign keys, joins at read time) when writes dominate, integrity matters and data changes often. **Denormalize** (duplicate or embed) when reads vastly outnumber writes, latency is tight, data rarely changes and brief staleness is acceptable. In a document store that becomes three patterns: *embed* data read together with a small bounded fan-out (a user with a few addresses), *reference* when the child grows unbounded, changes independently or is many-to-many, and *hybrid*, embedding a small summary such as the author's name on each post while keeping `user_id` as a reference to the full profile. Time-series data is append-heavy and queried by time range, so prefer a wide-column or time-series store, partition by day or week, and use TTLs to expire old rows.

Beyond the four NoSQL families, specialized engines fit specific needs: Elasticsearch for full-text search and log analytics, InfluxDB or TimescaleDB for metrics, DynamoDB for serverless key-value at predictable scale, and CockroachDB or Spanner for globally distributed ACID SQL. Redis doubles as cache, session store and sub-millisecond real-time store.

### CAP, ACID and BASE side by side

CAP says that when a network partition happens, a distributed system must choose between consistency (every read sees the latest write) and availability (every request gets an answer, possibly stale). Partitions are unavoidable, so the real choice is CP or AP, made per operation rather than per product: ZooKeeper and HBase lean CP (error or wait during a partition), Cassandra, DynamoDB and CouchDB lean AP (answer with possibly stale data), and a single-node PostgreSQL is "CA" only because it has no partition to tolerate. ACID databases are pessimistic (lock first, strong consistency, harder to scale); BASE systems are optimistic (resolve conflicts later, simple and highly scalable).

### ACID and how it is enforced

- **Atomicity**: all or nothing, like a vending machine that returns your coins if power dies mid-vend.
- **Consistency**: declared invariants (foreign keys, unique, check constraints) hold after each transaction. This is not the CAP "C" (linearizability across nodes); conflating them is a red flag.
- **Isolation**: concurrent transactions do not see each other's partial work, to a degree set by the isolation level.
- **Durability**: committed data survives crashes.

Atomicity and durability come from the **write-ahead log**: the change is appended to a sequential log and `fsync`'d before data pages are modified. On crash the database replays the log, redoing committed work and undoing incomplete work. Physical replication is just shipping that log (Postgres streaming replication). Durability costs an `fsync` (1-10 ms on spinning disks), so databases **group-commit**: batch many transactions' log flushes into one `fsync`. Some systems offer relaxed durability (flush every N ms) as a knob.

**BASE** (Basically Available, Soft state, Eventually consistent) is the opposite trade: accept temporary divergence for availability and speed. A check deposited at an ATM shows "deposited" instantly but the balance updates by morning. Fine for feeds and view counts, wrong for ledgers. See [Consistency and conflicts](../05-advanced-distributed-theory/01-consistency-and-conflicts.md).

### Isolation levels and anomalies

| Isolation level | Dirty read | Non-repeatable read | Phantom read | Cost |
|---|---|---|---|---|
| Read Uncommitted | possible | possible | possible | Cheapest |
| Read Committed (Postgres default) | prevented | possible | possible | Low |
| Repeatable Read (MySQL default) | prevented | prevented | possible (standard); prevented in InnoDB via next-key locks | Medium |
| Serializable | prevented | prevented | prevented | Highest |

- **Dirty read**: seeing another transaction's uncommitted write, which may roll back.
- **Non-repeatable read**: the same row read twice yields different values.
- **Phantom**: the same `WHERE` query returns a different set of rows.
- **Lost update**: two read-modify-write cycles overwrite each other (the double-spend above at Read Committed).
- **Write skew**: two transactions read overlapping data and write disjoint rows that jointly break an invariant (two doctors both go off-call, each having seen the other on call). Only Serializable (or explicit locks/constraints) prevents it.

**Snapshot isolation is not Serializable.** Postgres Repeatable Read is really snapshot isolation: every statement in the transaction reads one consistent snapshot, so phantoms and non-repeatable reads cannot occur, yet write skew still can. MySQL InnoDB Repeatable Read reads from a snapshot but takes next-key locks on locking reads and writes, which is why it blocks phantoms differently and deadlocks more readily. Postgres Serializable uses SSI (serializable snapshot isolation): it runs on snapshots, tracks read-write dependencies, and aborts one transaction when it detects a dangerous cycle, so callers must retry on serialization failures (SQLSTATE `40001`). The same retry rule applies to deadlock victims at any level.

Implementations: **2PL (pessimistic locking)** holds locks to commit and can deadlock; **MVCC** gives each transaction a snapshot by keeping row versions, so readers do not block writers. MVCC (Postgres, Oracle, InnoDB) pays in version bloat, cleaned by VACUUM or the undo log.

### Indexes: B+Tree vs LSM-Tree

Without an index, finding one username among 1 billion rows is a full table scan. An index is a sorted side structure (the textbook index), trading extra space and slower writes (every insert updates the table and every index) for fast reads. Index the columns you filter, join, and sort on; never every column.

| | B+Tree (Postgres, InnoDB) | LSM-Tree (Cassandra, RocksDB) |
|---|---|---|
| Structure | Balanced tree updated in place | Memtable flushed to immutable sorted SSTables, merged by compaction |
| Reads | Fast, predictable O(log n) | May check memtable plus several SSTables (Bloom filters help) |
| Writes | Random in-place page updates | Sequential appends; very fast |
| Write amplification | Lower | Higher (compaction rewrites), but sequential I/O |
| Best for | Read-heavy OLTP, range scans | Write-heavy ingest: logs, time series, events |

LSM converts random writes into sequential ones, which is why write-heavy stores use it; the price is read amplification and compaction I/O that can spike latency. B+Tree pays on every write to keep reads cheap. Choose by read:write ratio. Internals continue in [Database internals](../../03-scaling/02-database-internals.md); probabilistic filters in [Bloom filter](../../02-building-blocks/02-performance/04-bloom-filter.md).

### Query optimization: execution order and scaling levers

Write order is not execution order. The engine runs `FROM`/`JOIN`, then `WHERE`, `GROUP BY`, `HAVING`, `SELECT`, `DISTINCT`, `ORDER BY`, and finally `LIMIT`. Consequences: `WHERE` cannot reference a `SELECT` alias; `WHERE` filters rows before grouping while `HAVING` filters groups after; and `ORDER BY` runs near last, so sorting a huge unfiltered result is expensive. Practical rules: read `EXPLAIN ANALYZE`, select only the columns you need, never wrap an indexed column in a function in the `WHERE` clause, kill N+1 query loops with joins or batch loading, paginate, use covering indexes (the index holds every needed column), and respect the leftmost-prefix rule for composite indexes, where `(user_id, ts)` is not `(ts, user_id)`. Do not index low-cardinality columns such as booleans or few-valued statuses.

When one query is no longer the problem, scale in this order: indexing (B-Tree for ranges and ordering, hash for exact match), caching hot results (cache-aside with Redis or Memcached), connection pooling (PgBouncer, HikariCP) because connection setup and exhaustion hit before CPU does, materialized views for expensive aggregations (refreshed periodically or on change), vertical partitioning (hot columns together, BLOBs in object storage), read replicas, and finally sharding. Time-based table partitioning keeps time-series tables manageable.

### Scaling: replication vs sharding

**Replication** copies the primary to replicas. Replicas serve reads (scaling read throughput) and one can be promoted if the primary dies (availability). Writes still go to one primary, and asynchronous replicas lag. Three topologies exist: single-leader (above), multi-leader (a primary per datacenter, needing conflict resolution such as last-write-wins or merge), and leaderless (Cassandra, DynamoDB, Riak: write to N nodes and read from several, consistent when `R + W > N`). Reading from replicas raises three guarantees to design for: read-after-write (a user sees their own write), monotonic reads (never see older data after newer), and bounded staleness; the usual fixes are sticky sessions and routing recent writers to the primary. **Sharding** splits data across machines when it no longer fits or the write rate exceeds one node. It buys capacity but costs cross-shard queries, transactions, and rebalancing, so exhaust indexing, caching, and replicas first. Details: [Replication](../../02-building-blocks/03-data-partitioning/02-replication.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md), [Database scaling](../../03-scaling/03-database-scaling.md).

## 3. Worked Numerical / Trace Example

### A. B+Tree depth and lookup cost

Assume 8 KB pages, 8-byte keys, 8-byte child pointers: about 16 bytes per entry, so fan-out is roughly `8,192 / 16 = 512`, call it 500.

```text
depth 1 : 500 keys
depth 2 : 500^2 = 250,000
depth 3 : 500^3 = 125,000,000
depth 4 : 500^4 = 62,500,000,000   >= 1,000,000,000 rows
```

A billion-row index is 4 levels deep. The root and second level (about 501 pages, 4 MB) always sit in RAM, and level 3 (250,000 pages, 2 GB) often does too, so a lookup is about 1 disk read:

```text
HDD, nothing cached : 4 x 10 ms  = 40 ms
HDD, top 3 cached   : 1 x 10 ms  = 10 ms
NVMe, top 3 cached  : 1 x 100 us = 0.1 ms
```

Index size: `1e9 entries x ~20 B = 20 GB`, which can be cached.

### B. Full scan vs index

Rows of 100 bytes: `1e9 x 100 B = 100 GB`.

```text
Full scan on NVMe at 1 GB/s : 100 s
Full scan on HDD at 150 MB/s: ~11 min
Indexed lookup              : 0.1 - 10 ms
```

That is a factor of 10^4 to 10^6, which is why "slow query, add an index" is usually the first fix. (A scan of every row can only be hidden by caching a result, not made fast.)

### C. Group commit

Unbatched, each commit pays one `fsync` at 5 ms: `1 / 0.005 = 200 commits/s`. Batching 50 concurrent transactions per flush gives `50 / 0.005 = 10,000 commits/s` with the same disk, at the cost of a few ms of added commit latency.

### D. Quorum arithmetic

N = 3 replicas, W = 2, R = 2: `R + W = 4 > 3`, so every read quorum overlaps every write quorum in at least one replica, giving read-your-writes. With W = 1, R = 1 (`2 < 3`) reads can miss the latest write.

### E. Double-spend trace at Read Committed

```text
T1: SELECT balance -> 100          T2: SELECT balance -> 100
T1: UPDATE balance = 100 - 100     T2: UPDATE balance = 100 - 100   (overwrites with 0, one purchase lost)
```

With `SELECT ... FOR UPDATE`, T2 blocks until T1 commits, then reads 0 and fails the check.

## 4. Minimal Code / Config / Execution Pattern

Schema, index, and an indexed query:

```sql
CREATE TABLE users (
    id        BIGSERIAL PRIMARY KEY,
    username  TEXT NOT NULL,
    balance   BIGINT NOT NULL CHECK (balance >= 0),
    created   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX idx_users_username ON users (username);

EXPLAIN ANALYZE SELECT * FROM users WHERE username = 'JohnDoe';
-- expect "Index Scan using idx_users_username", not "Seq Scan"
```

Preventing the double spend, two ways:

```sql
-- Pessimistic: lock the row for the duration of the transaction
BEGIN;
SELECT balance FROM users WHERE id = 42 FOR UPDATE;
UPDATE users SET balance = balance - 100 WHERE id = 42;
COMMIT;

-- Optimistic / conditional: one atomic statement, check rows affected
UPDATE users SET balance = balance - 100
WHERE id = 42 AND balance >= 100;
```

Cassandra tunable consistency (read-your-writes with N = 3):

```sql
CONSISTENCY QUORUM;
INSERT INTO events (user_id, ts, payload) VALUES (42, toTimestamp(now()), 'x');
SELECT * FROM events WHERE user_id = 42 LIMIT 10;
```

Query-first modeling: one table per query pattern, partition key `user_id`, clustering by `ts`:

```sql
CREATE TABLE events_by_user (
    user_id bigint,
    ts      timestamp,
    payload text,
    PRIMARY KEY ((user_id), ts)
) WITH CLUSTERING ORDER BY (ts DESC);
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Missing index | Query takes seconds to minutes, disk-read heavy | Full table scan | Index filter/join columns; check `EXPLAIN` |
| Over-indexing | Slow inserts/updates, large disk use | Every write updates every index | Drop unused indexes; index only hot predicates |
| Lost update / write skew | Negative balance, violated invariant | Read-modify-write at Read Committed or Repeatable Read | `FOR UPDATE`, conditional update, Serializable, constraints |
| Replica lag | User does not see own write | Async replication | Read-your-writes from primary, sticky reads, `R + W > N` |
| Hot partition | One shard saturated while others idle | Skewed partition key | Better key, salting, composite keys |
| Compaction/VACUUM stalls | Periodic latency spikes | Background I/O competes with queries | Throttle, schedule, size I/O headroom |
| Premature sharding | Cross-shard joins and operational pain | Sharded before exhausting indexes, cache, replicas | Scale vertically, cache, replicas first |

**What breaks first in practice:** a missing or unusable index (a function on the column, or a type mismatch defeats it), then connection exhaustion and lock contention on a hot row, long before sharding is justified. Most "database is slow" incidents are one bad query.

## 6. Interview Angles

**[Easy] Why not index every column?**
Each index consumes space and must be updated on every insert, update and delete, slowing writes. Index the columns you filter, join and sort by; verify with `EXPLAIN`.
**Cross-questions to expect:** What is a composite index and column order? What is a covering index?
**Trap:** Forgetting that indexes help only if the planner can use them (leading column, no function wrapping).

**[Medium] Two transactions both read a balance and subtract \$100. How do you prevent the double spend?**
Lock the row with `SELECT ... FOR UPDATE`, or use a single conditional update (`WHERE balance >= 100`) and check affected rows, or an optimistic version column. At Read Committed a plain read-modify-write is a lost-update bug.
**Cross-questions to expect:** What if the two rows live on different shards? (saga or 2PC; see [Saga pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md) and [Two-phase commit](../../09-patterns/01-data-consistency/02-two-phase-commit.md).) Idempotency of retries?
**Trap:** Believing Repeatable Read always fixes it; write skew still passes.

**[Medium] B+Tree or LSM for a write-heavy event ingest?**
LSM: sequential appends to a memtable and flushed SSTables avoid random I/O. Accept read amplification (mitigated by Bloom filters) and compaction spikes. B+Tree is better for read-heavy OLTP and range scans.
**Cross-questions to expect:** What is write amplification? How do you tune compaction?
**Trap:** Saying LSM is simply "faster"; it moves cost to reads and background work.

**[Hard] How do you get read-your-writes in Cassandra, and what is the C in ACID vs CAP?**
Choose `R + W > N`, e.g. N = 3, W = R = QUORUM, so any read overlaps any write on one replica. ACID-C is preserving declared invariants inside a transaction; CAP-C is linearizability across replicas. They are unrelated.
**Cross-questions to expect:** What happens to QUORUM during a partition? What does hinted handoff do?
**Trap:** Calling a database "CP" or "AP" without saying per-operation tuning.

**[Hard] When does Repeatable Read still bite you?**
Write skew: two transactions read overlapping rows and write different rows that together violate an invariant. Needs Serializable (SSI in Postgres), explicit locks on the read set, or a constraint capturing the invariant.
**Cross-questions to expect:** How does Postgres SSI detect it? Cost of Serializable under contention (aborts and retries)?
**Trap:** Believing MVCC snapshots equal serializability.

**[Medium] CP or AP: which is your database?**
Neither as a product label. During a partition each operation chooses: a quorum read in Cassandra leans CP, a `ONE` read leans AP; ZooKeeper refuses stale reads, DynamoDB's default eventually consistent read serves them. Partitions are not optional, so the question is what the operation does when one occurs.
**Cross-questions to expect:** Why is a single-node RDBMS not a counterexample? How does CAP-C differ from ACID-C? What does PACELC add when there is no partition?
**Trap:** Picking "CA" for a distributed system.

## 7. Takeaways & Connections

- Choose the data model by access pattern: SQL for integrity and ad hoc queries, NoSQL for query-first horizontal scale.
- ACID is enforced by the WAL plus isolation (locks or MVCC); isolation is a menu of anomalies, not a switch.
- A billion-row B+Tree is four levels deep, so an index turns minutes into milliseconds; LSM trades read cost for sequential writes.
- Scale in order: index, cache, replicas, then shard.
- Data structures recur everywhere: hash map plus doubly linked list for an LRU cache, B+Tree or hash index for databases, queue or ring buffer for brokers, sliding-window queue and map for rate limiters, trie for autocomplete, adjacency-list graph for social graphs, consistent hash ring for load balancing, Bloom filter or hash set for duplicate detection, heap for top-K and scheduling.
- Next: [Security](../04-security/01-security.md), [Consensus algorithms](../05-advanced-distributed-theory/02-consensus-algorithms.md), [Change data capture](../05-advanced-distributed-theory/03-change-data-capture.md), [Database internals](../../03-scaling/02-database-internals.md), [Database scaling](../../03-scaling/03-database-scaling.md), [Caching layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Capacity estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md).
