---
module: "System Design / Interview Templates"
topic: "Database Selection Decision Tree"
subtopic: "Choosing relational, document, wide-column, key-value, search and graph stores from access patterns"
prerequisites: ["../../01-foundations/03-database-foundations/01-databases.md"]
difficulty: "intermediate"
tags: ["system-design", "databases", "sql", "nosql", "cassandra", "dynamodb", "elasticsearch", "interview-templates"]
status: "unread"
---

# Database Selection Decision Tree

```mermaid
flowchart TD
    S["Start: what is the dominant access pattern?"] --> M{"Money or multi-row invariants?"}
    M -->|"Yes"| SQL["Relational (PostgreSQL / MySQL)"]
    M -->|"No"| H{"Heavy relationship traversal?"}
    H -->|"Yes"| G["Graph (Neo4j)"]
    H -->|"No"| T{"Text search with fuzzy match?"}
    T -->|"Yes"| ES["Search (Elasticsearch) beside a primary DB"]
    T -->|"No"| W{"Huge append-heavy writes, known query keys?"}
    W -->|"Yes"| C["Wide-column (Cassandra)"]
    W -->|"No"| K{"Only lookup by exact key?"}
    K -->|"Yes"| KV["Key-value (DynamoDB / Redis)"]
    K -->|"No"| D["Document (MongoDB) for variable shape"]
```

## 1. The Problem & Intuition

The most common database mistake in interviews is choosing by familiarity or reputation ("MongoDB is fast") instead of by what the application does with its data. A database is a bundle of choices about layout on disk, index structure, consistency and what queries are cheap. If the bundle matches your reads and writes, everything is easy; if it does not, you rebuild the missing features in application code, badly.

So the method is to start from the access pattern: what are the three or four queries the product runs most, how large is the write stream, and which invariants span multiple rows? The tree above encodes those questions in priority order. The first question is about correctness because a wrong store for money cannot be fixed with tuning; the later questions are about shape and scale. This sheet owns the store choice; scale-driven steps (replicas, sharding) live in [architecture by scale](04-architecture-by-scale.md). Most real systems end up polyglot: one system of record plus derived stores (cache, search index, analytics) fed from it.

## 2. First-Principles Mechanics

### 2.1 The store families

| Family | Example | Storage model | Cheap | Expensive or impossible | Typical use |
|---|---|---|---|---|---|
| Relational | PostgreSQL, MySQL | B-tree on normalized tables, ACID transactions | Joins, ad-hoc queries, multi-row transactions | Horizontal write scaling across nodes | Payments, orders, balances |
| Document | MongoDB | JSON-like documents, flexible schema, secondary indexes | Reading one aggregate (an order with items) | Cross-document joins and transactions at scale | Profiles, product catalogs with varying attributes |
| Wide-column | Cassandra | LSM tree, partition key + clustering columns | Sustained high write rates, range reads within a partition | Queries not planned in the table's key, ad-hoc filters | Time series, chat history, GPS pings |
| Key-value | DynamoDB, Redis | Hash by key | Single-key get/put at sub-millisecond to low-ms | Anything except exact-key (and limited range) lookup | Carts, sessions, counters, caches |
| Search | Elasticsearch | Inverted index over analyzed text | Full-text, fuzzy, faceted filter | Being the sole source of truth; frequent in-place updates | Product and site search |
| Graph | Neo4j | Nodes and edges with adjacency pointers | Multi-hop traversal ("friends of friends") | Bulk scans and aggregates | Recommendations, fraud rings |
| NewSQL | Spanner, CockroachDB | Range-partitioned, consensus-replicated SQL | ACID transactions that span nodes and regions | Low write latency (each commit pays a consensus round trip) | Global ledgers and inventory that outgrew one primary |
| Time series / OLAP | TimescaleDB, ClickHouse | Time-chunked or columnar storage | Rollups, scans over a few columns | Row-level updates, point lookups by id | Metrics, click analytics, reporting |

Why write-heavy stores differ: an LSM tree (Cassandra) appends to a log and merges later, so writes are sequential and fast, but a read may touch several files. A B-tree (relational) updates pages in place, which makes point reads and range scans predictable but random writes costlier. This single difference explains why "millions of writes per second" points at LSM stores and "complex queries over consistent data" points at relational ones.

### 2.2 Wide-column query-first modelling

In Cassandra you design the table from the query. A table keyed by `user_id` answers "recent messages for this user" in one partition read; it cannot answer "all messages on this date" without scanning the cluster. If you need both queries you write the data twice, once per query shape. That is the cost of its write speed.

### 2.3 Search is a derived index

Elasticsearch buffers documents and refreshes segments periodically, and replicas can lose acknowledged writes in some failure modes, so it is a secondary store. (Document stores are not weak on correctness either: MongoDB has had multi-document transactions since 4.0 and Postgres has `JSONB`, so "relational versus document" is mostly about how often you join, not whether transactions exist.) The primary database holds the truth; a pipeline (dual write with outbox, or [change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md)) keeps the index current, and you must be able to rebuild it.

## 3. Worked Numerical / Trace Example

**Chat history at 1M writes per second.** Messages are about 200 bytes, partitioned by `conversation_id`, clustered by `sent_at`. Peak 1,000,000 writes/s. If one Cassandra node sustains about 20,000 writes/s (an order-of-magnitude figure, hardware dependent), you need 1,000,000 ÷ 20,000 = 50 nodes of write capacity; replication factor 3 triples the write work to 3,000,000 replica writes/s, so about 150 nodes of write capacity in total. Storage: 1M x 200 B = 200 MB/s = 17.3 TB/day raw, 51.8 TB/day with replication. A single Postgres primary at roughly 10,000 writes/s would need 100x sharding to match, and then you are operating a hand-built distributed database.

**Product catalog with search.** 20M products, 2 KB each: 40 GB, which fits on one Postgres primary. Reads: 5,000 QPS of search at peak. Choose Postgres as truth for products and prices (ACID for price changes), Elasticsearch for the search bar fed through CDC, and Redis for product-page cache at 10 KB per hot page: 100,000 hot pages = 1 GB.

**Choosing in 30 seconds.** "Payments ledger" hits question 1: relational. "Shopping cart by user id" has no multi-row invariant, no traversal, no text search and no write firehose, so it falls through to key-value. "Typing 'red shoes' with typos" hits search. "Who among my friends' friends works at X" hits graph.

## 4. Minimal Code / Config / Execution Pattern

Relational (system of record for payments), with the constraints that make it safe:

```sql
CREATE TABLE accounts (
    id        BIGINT PRIMARY KEY,
    balance   NUMERIC(18,2) NOT NULL CHECK (balance >= 0)
);

CREATE TABLE transfers (
    id              BIGSERIAL PRIMARY KEY,
    idempotency_key TEXT NOT NULL UNIQUE,
    from_acct       BIGINT NOT NULL REFERENCES accounts(id),
    to_acct         BIGINT NOT NULL REFERENCES accounts(id),
    amount          NUMERIC(18,2) NOT NULL CHECK (amount > 0),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- one atomic unit: both updates succeed or neither does
BEGIN;
UPDATE accounts SET balance = balance - 25.00 WHERE id = 1;
UPDATE accounts SET balance = balance + 25.00 WHERE id = 2;
INSERT INTO transfers (idempotency_key, from_acct, to_acct, amount)
VALUES ('req-123', 1, 2, 25.00);
COMMIT;
```

Wide-column (CQL), table designed for "latest messages in a conversation":

```sql
CREATE TABLE messages_by_conversation (
    conversation_id uuid,
    sent_at         timeuuid,
    sender_id       uuid,
    body            text,
    PRIMARY KEY ((conversation_id), sent_at)
) WITH CLUSTERING ORDER BY (sent_at DESC);

SELECT * FROM messages_by_conversation WHERE conversation_id = ? LIMIT 50;
```

Key-value (cart in Redis):

```text
HSET cart:user:42 sku:991 2
HINCRBY cart:user:42 sku:991 1
EXPIRE cart:user:42 604800
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Document store used relationally | App code joins collections; N+1 queries | Data is highly relational | Relational DB, or embed what is read together |
| Wide-column hot partition | One node saturated; p99 spikes | Low-cardinality or time-only partition key | Composite or bucketed partition key (`conversation_id, day`) |
| Query not in the key | Full-cluster scans or `ALLOW FILTERING` | Model not designed from queries | Denormalized table per query |
| Search as sole store | Missing documents after a failure | Treated as a database | Primary DB as truth; rebuild index from CDC |
| Single primary saturated | Write latency climbs, replication lag grows | Write volume exceeds one node | Partition/shard, or move high-volume data to LSM store |
| Eventual consistency surprise | Read after write returns old value | Replica or AP store | Read-your-writes routing, quorum reads, or stronger store |
| Polyglot sprawl | Divergent copies, ops burden | Too many stores without a source of truth | One system of record; derived stores rebuildable |

**What breaks first in practice:** the secondary access pattern nobody listed. The product launches with lookup by id, then asks for "orders by date" or "search by name" and the chosen store has no cheap answer. Ask about the second and third query in the first five minutes.

## 6. Interview Angles

**[Easy] Why use PostgreSQL for payments but not for chat history at massive scale?**
Payments need ACID and multi-row invariants, which a relational store gives directly. Chat history is append-heavy with one dominant query (latest messages per conversation) and no cross-row invariants, so an LSM wide-column store gives far higher write throughput and easy horizontal scaling.
**Cross-questions to expect:** "Can't you shard Postgres?" (yes, at the cost of cross-shard joins and operational effort); "What consistency does chat need?" (per-conversation ordering).
**Trap:** claiming one database fits both because "it can do everything".

**[Medium] When is Elasticsearch the wrong choice?**
As a primary store, for transactional data or when frequent updates dominate. It is an excellent derived index for text relevance, fuzzy matching and facets, kept in sync via CDC and rebuildable from the source of truth.
**Cross-questions to expect:** "How do you keep it in sync?" (outbox or CDC, idempotent upserts); "How do you handle the lag?" (accept seconds; show primary data on the detail page).
**Trap:** dual-writing from the app without a repair path.

**[Hard] Design the storage for an e-commerce platform and defend each choice.**
Orders, payments, inventory in relational with transactions (see [saga](../../09-patterns/01-data-consistency/03-saga-pattern.md) for cross-service flows); catalog in a document or relational store with varying attributes; search in Elasticsearch fed by CDC; carts and sessions in Redis or DynamoDB; events and analytics in a log plus warehouse. One system of record per entity, everything else derived.
**Cross-questions to expect:** "What if inventory and orders are different services?" (saga/outbox, reservations with TTL); "How do you migrate stores?" (dual write, backfill, compare, cut over).
**Trap:** giving every entity its own database technology with no source-of-truth story.

## 7. Takeaways & Connections

- Choose from access patterns and invariants, not reputation.
- Relational for money and relationships; key-value for exact lookups; wide-column for huge append writes with known queries; document for variable aggregates; search and graph as specialized derived or specialist stores.
- Model wide-column tables from the query; keep search rebuildable.
- Quote real numbers: node throughput, replica multiplier, partition key cardinality.

Related: [databases foundations](../../01-foundations/03-database-foundations/01-databases.md), [sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [replication](../../02-building-blocks/03-data-partitioning/02-replication.md), [trade-offs cheat sheet](01-trade-offs-cheat-sheet.md), [capacity estimation](02-capacity-estimation.md), [outbox pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md). Practice: [URL shortener](../../05-hld-problems/01-easy/url-shortener.md), [key-value store](../../05-hld-problems/01-easy/key-value-store.md), [search system](../../05-hld-problems/03-hard/search-system.md).
