---
module: "System Design / Foundations"
topic: "Change Data Capture (CDC)"
subtopic: "WAL/binlog tailing, Debezium, snapshots, ordering, delivery semantics, replication-slot operations"
prerequisites: ["02-consensus-algorithms.md"]
difficulty: "advanced"
tags: ["cdc", "debezium", "wal", "binlog", "kafka-connect", "replication-slot", "dual-write"]
status: "unread"
---

# Change Data Capture (CDC)

```mermaid
flowchart LR
    App["App Server"] -->|"single write"| PG["PostgreSQL (source of truth)"]
    PG -->|"WAL (logical decoding)"| Slot["Replication Slot"]
    Slot --> Dbz["Debezium (Kafka Connect)"]
    Dbz -->|"key = primary key"| K["Kafka Topic"]
    K --> Cache["Redis Cache"]
    K --> ES["Elasticsearch"]
    K --> DW["Analytics / Warehouse"]
```

## 1. The Problem & Intuition

A seller changes a TV's price from \$500 to \$400. The code must update PostgreSQL (source of truth) and Elasticsearch (so "TVs under \$450" finds it). The app updates Postgres, succeeds, then calls Elasticsearch and the network drops. Now the database says \$400 and search says \$500, permanently. Reverse the order and a failed database commit leaves search showing a price that never existed. This is the **dual-write problem**: two independent systems cannot be updated atomically from application code without a distributed transaction, and 2PC across a database and a search index or broker is slow and usually unsupported. Retrying does not help: if the process crashes between the two writes there is nobody left to retry, and if the first call actually succeeded behind a timeout, the retry duplicates it.

The way out is to let **only one system accept writes** and make every other system a follower of that system's own change history. Every serious database already keeps such a history for crash recovery and replication: the **write-ahead log** (PostgreSQL WAL, MySQL binlog, Oracle redo log). Before a change touches data pages, the database appends "row X changed from A to B" to this log. **Change Data Capture** reads that log and republishes each committed change as an event, so downstream stores can never permanently diverge: if Elasticsearch is down for three days, it resumes from its saved position and replays everything it missed.

## 2. First-Principles Mechanics

### Three ways to capture changes

| Approach | How | Downsides |
|---|---|---|
| **Log-based** (Debezium) | Tail WAL / binlog / redo log through logical decoding | Needs replication privileges and a slot; an unconsumed slot pins WAL and can fill the disk |
| **Query-based (polling)** | `SELECT ... WHERE updated_at > :last_seen` on a timer | Misses deletes and intermediate states (row changed twice between polls); adds query load; `updated_at` and clock skew drop rows |
| **Trigger-based** | Triggers write to an audit table | Captures everything but runs inside the write transaction, adding latency and contention |

Log-based is the senior default: low overhead (it reads a file the database already writes), captures every change including deletes and non-application writes (a DBA running `UPDATE orders SET status='fraud'`), and preserves commit order.

### How log tailing works (PostgreSQL)

Set `wal_level = logical`. A **publication** names the tables to stream, and a **replication slot** is a server-side bookmark: the database refuses to recycle WAL segments past the slot's `restart_lsn`. The `pgoutput` plugin decodes WAL into row-level changes. MySQL equivalent: `binlog_format=ROW` with `binlog_row_image=FULL`, and Debezium acts as a replica reading the binlog by file and position (or GTID). Debezium runs inside **Kafka Connect**, converts each change to an envelope, stores its **LSN** offset in Kafka, and publishes to a topic per table (`<prefix>.<schema>.<table>`).

```text
{ "op": "c|u|d|r",            // create, update, delete, read(snapshot)
  "before": {...} | null,     // row image before (needs REPLICA IDENTITY FULL for updates/deletes on non-PK columns)
  "after":  {...} | null,
  "source": { "lsn": ..., "ts_ms": ..., "db": "shop", "table": "orders" } }
```

Two source-specific details bite in production. On MySQL, prefer **GTID** positions over file and offset so a connector can resume after a replica or primary failover; a file and position pair is meaningless on a different server. On PostgreSQL, a replication slot lives only on the primary (before version 17 it is not carried to a promoted standby), so after failover the slot is gone and the connector must re-snapshot or you must use a failover-aware slot setup. Also expect large transactions: logical decoding emits a transaction only when it commits, so a bulk update of ten million rows arrives as one huge burst, and `max.batch.size` plus consumer headroom must absorb it.

### Snapshot, then stream

A new connector must produce the table's current state before it can stream deltas. It takes an initial **snapshot** (ops `r`), records the log position at the start, then switches to tailing from that position. The handoff must neither lose rows written during the snapshot nor duplicate them; Debezium handles this by anchoring the snapshot to a consistent log position, and for large tables offers **incremental snapshots** using watermark markers written into the log so chunks of rows can be read interleaved with live streaming, without locking the table or pausing the stream.

### Delivery and ordering guarantees

- **At-least-once.** After a connector crash it resumes from the last committed offset and may re-emit events. Consumers must be idempotent: upsert by primary key, or skip events whose LSN/version is not newer than what was applied.
- **Ordering is per key.** Debezium keys messages by the row's primary key, so all changes to one row land on one Kafka partition in commit order. Order across rows or tables is not guaranteed unless everything is funneled through one partition, which kills parallelism.
- **Idle tables hold back the slot.** If the captured tables are quiet while other tables in the database write heavily, the connector's confirmed LSN does not advance and WAL piles up. Enable Debezium **heartbeat events** (`heartbeat.interval.ms`, with a heartbeat action query) so the offset moves forward.
- **Deletes** produce a delete event followed by a `null`-value **tombstone** so Kafka log compaction can drop the key. Consumers must handle `null` payloads.
- **Schema evolution.** Events carry the table's schema. Renaming a column breaks consumers that parse by name; enforce BACKWARD or FULL compatibility in a Schema Registry.

### Raw CDC vs transactional outbox

Raw CDC streams **row changes**, so consumers are coupled to your table layout; that is exactly right for replicating into a cache or search index. For publishing **domain events** between services, write a purpose-built `OrderPlaced` row into an outbox table in the same transaction and let CDC ship that row; consumers then see a stable event contract. That full pattern, with DDL, polling relay and idempotent consumers, lives in [the outbox pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md); the two are usually combined (outbox table plus Debezium). For brokers and partitions see [message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md).

## 3. Worked Numerical / Trace Example

### Trace: one price update through the pipeline

1. `UPDATE products SET price=400 WHERE id=42` commits in Postgres at LSN `0/3A1F0C8`.
2. Logical decoding emits `{op:"u", before:{id:42, price:500}, after:{id:42, price:400}}` to the slot.
3. Debezium publishes to topic `shop.public.products`, key `42`, partition `hash(42) mod 12`, then commits its offset (LSN) to Kafka.
4. Elasticsearch consumer upserts document `42` with price 400; Redis consumer deletes key `product:42`.
5. Crash case: Debezium dies after step 3 but before the offset commit. On restart it re-reads from the last committed LSN and republishes the same event. Both consumers see it twice; an upsert of price=400 twice is harmless, which is why idempotency is mandatory.

### Sizing the WAL retained by a slot

Write load: 2,000 row changes/s at ~500 bytes of WAL each = 1 MB/s = 86.4 GB/day. If the Debezium consumer is down for 6 hours, the slot pins about 1 MB/s x 21,600 s = 21.6 GB of WAL. With a 200 GB disk and 40 GB already used, you have 160 GB of headroom, about 44 hours at this rate, but a bulk migration at 10x the rate cuts that to under 5 hours. Hence the operational thresholds: alert at 10 GB of slot lag, page at 50 GB, and set `max_slot_wal_keep_size` so Postgres invalidates a stuck slot (forcing a re-snapshot) before the disk fills and the primary goes down.

### Throughput of the pipeline

12 partitions, each consumer instance handling ~2,000 events/s = 24,000 events/s peak consumption, 12x headroom over the 2,000/s write rate; if one partition holds a hot row, its ordering requirement caps that row's updates at one consumer's rate.

## 4. Minimal Code / Config / Execution Pattern

PostgreSQL setup (requires `wal_level = logical` in `postgresql.conf`):

```sql
CREATE PUBLICATION debezium_pub FOR TABLE products, orders;
ALTER TABLE products REPLICA IDENTITY FULL;   -- emit full "before" image on update/delete

-- Monitor slot lag in bytes
SELECT slot_name,
       pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn) AS lag_bytes,
       active
FROM pg_replication_slots;
```

Debezium connector registered with Kafka Connect:

```json
{
  "name": "shop-connector",
  "config": {
    "connector.class": "io.debezium.connector.postgresql.PostgresConnector",
    "database.hostname": "postgres",
    "database.port": "5432",
    "database.user": "debezium",
    "database.password": "${file:/secrets/dbz.properties:password}",
    "database.dbname": "shop",
    "plugin.name": "pgoutput",
    "slot.name": "debezium_shop",
    "publication.name": "debezium_pub",
    "table.include.list": "public.products,public.orders",
    "topic.prefix": "shop",
    "snapshot.mode": "initial",
    "transforms": "unwrap",
    "transforms.unwrap.type": "io.debezium.transforms.ExtractNewRecordState",
    "transforms.unwrap.drop.tombstones": "false"
  }
}
```

An idempotent consumer that tolerates duplicates, reordering inside a key, and tombstones:

```python
applied_lsn: dict[str, int] = {}   # in production: a column or version table, not memory

def handle(key: str, event: dict | None, lsn: int, index) -> None:
    if event is None:                      # tombstone after delete
        return
    if applied_lsn.get(key, -1) >= lsn:    # duplicate or older replay
        return
    if event["op"] == "d":
        index.delete(key)
    else:
        index.upsert(key, event["after"])
    applied_lsn[key] = lsn
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Replication slot bloat | Primary disk fills, DB outage | Connector or consumer down while slot pins WAL | Alert on slot lag; set `max_slot_wal_keep_size`; drop slot and re-snapshot if far behind |
| Duplicate events | Counters double, rows rewritten | At-least-once replay after connector restart | Idempotent consumers: upsert by PK, compare LSN/version |
| Out-of-order across entities | Child row seen before parent | Ordering only per partition key | Key by aggregate id; make consumers tolerate missing parents or buffer |
| Missed deletes / intermediate states | Search shows deleted rows | Query-based polling instead of log-based | Switch to log-based CDC; use soft deletes only as a stopgap |
| Schema break | Consumers crash after DDL | Column rename/type change in source table | Schema Registry compatibility (BACKWARD/FULL); expand-then-contract migrations |
| Snapshot gap or duplicate | Missing or doubled rows after bootstrap | Handoff from snapshot to streaming mishandled | Use Debezium's snapshot modes and incremental snapshot; verify with row counts and checksums |
| Missing "before" image | Cannot see old values on update/delete | `REPLICA IDENTITY DEFAULT` only records PK | `REPLICA IDENTITY FULL` on tables that need it (extra WAL volume) |
| Tombstone crash | Consumer NPE on null value | Delete emits a null-value record for compaction | Handle null payloads explicitly |

**What breaks first in practice** is the replication slot: a quiet consumer outage becomes a primary-database outage hours later because WAL accumulates silently, so slot lag is the single most important CDC metric. Second is the unspoken assumption of ordering and exactly-once; real pipelines are at-least-once and ordered only per key, so consumer idempotency is not optional.

## 6. Interview Angles

**[Easy] What is the dual-write problem, and how does CDC fix it?**
Application code writes two systems (database and cache or search) that cannot share a transaction, so a crash or timeout between them leaves them permanently inconsistent, and retries cannot tell whether the first write landed. CDC makes the database the only write target and streams its transaction log to the other systems, which converge by replaying the same ordered history.

**Cross-questions to expect:** Why not wrap both in 2PC? (Latency, coordinator failure, unsupported by Kafka and search stores.) Does it slow the database? (Log tailing reads the existing WAL; overhead is small.)

**Trap:** Describing CDC as polling tables. The point is reading the transaction log.

**[Medium] A downstream consumer has been down for a day. Is the source database safe?**
With log-based CDC the replication slot holds WAL until the connector catches up, so disk usage grows (about 86 GB/day at 1 MB/s of WAL). Without `max_slot_wal_keep_size` and slot-lag alerts, the primary can run out of disk. Mitigate with alerts, a cap that invalidates the slot, and a re-snapshot runbook. The Kafka topic itself decouples slow consumers from the connector, so the usual culprit is the connector, not the consumer; but a stopped connector causes the same effect.

**Cross-questions to expect:** How do you resume after dropping the slot? (New snapshot, then stream.) How do you size the cap?

**Trap:** Saying CDC is "free" with no operational risk.

**[Hard] Does CDC give you exactly-once and global ordering? Outbox or raw CDC for service events?**
Neither guarantee holds. Delivery is at-least-once because offsets are committed after publish; ordering is per partition key (the primary key), not across rows. You get effectively-once by making consumers idempotent. For inter-service domain events I use the outbox pattern, writing an event row in the same transaction and having Debezium ship it, so consumers depend on a stable event contract rather than table layout; I use raw CDC where consumers genuinely want row changes, such as cache invalidation and search indexing.

**Cross-questions to expect:** How do you get cross-entity ordering? (Key by aggregate id or use a single partition at the cost of parallelism.) What happens during the snapshot-to-stream handoff?

**Trap:** Claiming Debezium provides exactly-once because it tracks LSNs. It tracks position, but a crash between publish and offset commit still yields duplicates.

## 7. Takeaways & Connections

- Dual writes cannot be made atomic; make one store authoritative and derive the rest from its log.
- Prefer log-based CDC (WAL/binlog + Debezium); polling misses deletes and intermediate states, triggers slow writes.
- CDC is at-least-once and ordered per key only: design idempotent, version-aware consumers and handle tombstones.
- The replication slot is the operational hazard: monitor lag, cap retained WAL, plan re-snapshots.
- Use outbox + CDC for domain events, raw CDC for data replication.

Related lessons: [Outbox pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md), [Consensus algorithms](02-consensus-algorithms.md), [Consistency models and conflicts](01-consistency-and-conflicts.md), [Message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [Design a payment system](../../05-hld-problems/03-hard/payment-system.md).
