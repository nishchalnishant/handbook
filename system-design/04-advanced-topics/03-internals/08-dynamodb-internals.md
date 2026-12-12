---
module: "System Design / Advanced Topics"
topic: "DynamoDB Internals"
subtopic: "Partitioning, RCU/WCU capacity math, hot partitions, GSI vs LSI, consistency, transactions, single-table design"
prerequisites: ["../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md", "../../02-building-blocks/03-data-partitioning/02-replication.md"]
difficulty: "advanced"
tags: ["dynamodb", "nosql", "partitioning", "capacity", "gsi", "single-table-design", "aws"]
status: "unread"
---

# DynamoDB Internals

```mermaid
flowchart LR
    C["Client (PK + SK)"] --> R["Request Router"]
    R -->|"hash(PK)"| P1["Partition A (3 AZ replicas)"]
    R -->|"hash(PK)"| P2["Partition B (3 AZ replicas)"]
    P1 -->|"async"| G["GSI (own partitions, own capacity)"]
    P1 -->|"change log"| S["DynamoDB Streams"]
```

## 1. The Problem & Intuition

Building on [consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md) and [replication](../../02-building-blocks/03-data-partitioning/02-replication.md), DynamoDB is the managed system that hides the ring entirely and sells you capacity units instead.

A relational database slows as data grows: bigger indexes, join planning, lock contention, and a vertical-scaling ceiling. Amazon wanted latency that stays in single-digit milliseconds whether the table holds a gigabyte or a petabyte. The trade is flexibility. DynamoDB gives no joins, no ad-hoc filters, and no full-table queries as a normal access path. Every request must name the partition key, so the router can go to one partition in O(1).

That bargain moves work to design time. You must know your access patterns before you create the table, because changing the key means rebuilding the table. It also moves the failure mode: tables rarely fail from total load, they fail because one partition gets too much traffic while the rest sit idle.

## 2. First-Principles Mechanics

### Keys and partitions

A table has a **partition key** (PK), optionally with a **sort key** (SK). DynamoDB hashes the PK to place the item on a partition, a group of three replicas across availability zones. This is the consistent-hashing, replicated lineage of the Dynamo paper (see [consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md) and [replication](../../02-building-blocks/03-data-partitioning/02-replication.md)), tuned toward availability. Within one PK, items are stored sorted by SK, so a query like `PK = "User#123" AND SK BETWEEN "2024-01-01" AND "2024-02-01"` is a contiguous range read. Without the PK there is no query, only a scan.

### Capacity units

Throughput is rented in units, not servers.

| Unit | Meaning |
|---|---|
| 1 RCU | One strongly consistent read per second of up to 4KB (two eventually consistent reads, or half a transactional read) |
| 1 WCU | One write per second of up to 1KB (transactional writes cost 2x) |

Item sizes round up to the next 4KB (reads) or 1KB (writes). A strongly consistent read costs 2x an eventually consistent one.

Capacity modes: **provisioned** (cheaper for steady load, throttles on spikes unless autoscaled) and **on-demand** (pay per request, absorbs spikes, several times the per-request price of well-utilised provisioned capacity; a new on-demand table can serve up to 4,000 writes/s and 12,000 reads/s immediately and scales to double its previous peak). Items are capped at 400 KB, a `Query` page at 1 MB, and a `Scan` reads (and bills for) every item it touches, filters included.

### The throttle is per partition

Each partition tops out around 3,000 RCU and 1,000 WCU, and splits at about 10GB. A partition's throughput is a slice of the table's, so a single hot PK can throttle while the table total is far below its limit. Early DynamoDB divided provisioned capacity evenly across partitions, which made skew brutal; today **adaptive capacity** shifts unused capacity to hot partitions and can isolate a hot item onto its own partition within minutes, and **burst capacity** banks up to 300 seconds of unused throughput. Both soften moderate skew, but neither lifts the hard ceiling: one partition key cannot sustain more than about 1,000 writes/s or 3,000 reads/s, because all of its items live on one replica group with one leader that serialises writes.

Writes go to the partition's leader, are replicated to a second replica's log, and are acknowledged once two of the three replicas have them, which is why an eventually consistent read (served by any replica) can be briefly stale while a strongly consistent read goes to the leader.

### Consistency, transactions, conditions

Reads are eventually consistent unless `ConsistentRead=true`. GSI reads are always eventually consistent. `TransactWriteItems` gives ACID over up to 100 items via two-phase commit at 2x WCU and fails the whole batch on conflict. `ConditionExpression` is the cheap optimistic-concurrency primitive: `attribute_not_exists(PK)` is an atomic compare-and-set and the basis of idempotent writes (see the [idempotency pattern](../../09-patterns/README.md)).

### GSI vs LSI

| | GSI | LSI |
|---|---|---|
| Partition key | Different PK | Same PK, different SK |
| Consistency | Eventual only | Strong reads allowed |
| Capacity | Own RCU/WCU | Shares base table |
| Created | Anytime | Only at table creation |
| Size limit | None | 10GB per item collection |

A GSI is effectively a second, asynchronously maintained table: you pay double storage and double write cost for what you project into it.

### Single-table design, Streams, TTL

With no joins, related entities share one table with overloaded keys (`USER#123` / `PROFILE`, `USER#123` / `ORDER#456`), so one query returns a user and their orders. **DynamoDB Streams** emit an ordered per-item change log for CDC to search or analytics (see [outbox and CDC](../../09-patterns/01-data-consistency/01-outbox-pattern.md)); Streams keep records for 24 hours, so a consumer that is down longer loses events. **TTL** expires items without consuming write capacity, typically within a couple of days of the timestamp rather than instantly, so filter expired items in reads that must not see them.

## 3. Worked Numerical / Trace Example

### Capacity units

Reads: 6KB items, 500 reads/s.

```text
Strongly consistent: ceil(6/4) = 2 RCU per read  -> 500 * 2 = 1,000 RCU
Eventually consistent: half that                 ->           500 RCU
```

Writes: 3.5KB items, 200 writes/s.

```text
ceil(3.5/1) = 4 WCU per write -> 200 * 4 = 800 WCU
Add a GSI projecting all attributes: 4 WCU more per write -> +800 = 1,600 WCU total
Transactional writes would double the base to 1,600 on the table alone
```

### Hot key against the table total

Table provisioned at 12,000 RCU and 4,000 WCU. A celebrity key takes 1,500 writes of 1KB per second, which is 1,500 WCU, only 37.5 percent of the table's 4,000.

```text
Table-level check : 1,500 WCU < 4,000 WCU  -> looks fine
Partition ceiling : ~1,000 WCU per partition -> 500 writes/s rejected
Adaptive capacity moves spare table capacity to this partition, but cannot exceed the ceiling
```

Throttling here is a property of the key, not of the table, which is why raising provisioned capacity does nothing. Storage drives partition count too: 200GB of data implies at least 20 partitions at the 10GB split size, so throughput per partition averages 600 RCU and 200 WCU at this provisioning; adaptive capacity is what keeps a skewed key from being stuck at that average.

### Write sharding the hot key

Append a random suffix `0..3` to the PK: `celeb#42#0` ... `celeb#42#3`. Writes spread across four logical keys, so the 1,500 writes/s above become about 375 WCU per key, comfortably under the per-partition ceiling. Reads become a scatter-gather of 4 queries merged by the client. This costs 4x the read requests, so shard only keys that need it.

## 4. Minimal Code / Config / Execution Pattern

```python
import random
import boto3
from boto3.dynamodb.conditions import Key

table = boto3.resource("dynamodb").Table("app")
SHARDS = 4

def put_event(user_id: str, ts: str, payload: dict) -> None:
    shard = random.randrange(SHARDS)
    table.put_item(
        Item={"PK": f"USER#{user_id}#{shard}", "SK": f"EVENT#{ts}", **payload},
        ConditionExpression="attribute_not_exists(PK) AND attribute_not_exists(SK)",
    )

def read_events(user_id: str, since: str) -> list:
    items = []
    for shard in range(SHARDS):
        resp = table.query(
            KeyConditionExpression=Key("PK").eq(f"USER#{user_id}#{shard}")
            & Key("SK").gte(f"EVENT#{since}"),
            ConsistentRead=True,
        )
        items.extend(resp["Items"])
    return sorted(items, key=lambda i: i["SK"])
```

```bash
aws dynamodb update-table --table-name app --billing-mode PAY_PER_REQUEST
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Hot partition | `ProvisionedThroughputExceeded` with spare table capacity | Low-cardinality or celebrity PK | Write sharding, higher-cardinality keys |
| Stale read | Read misses a just-written item | Default eventual consistency; GSI always eventual | `ConsistentRead=true` on base table |
| GSI back-pressure | Base-table writes throttled | Under-provisioned GSI write capacity | Provision GSI separately, project fewer attributes |
| Wrong key design | New query needs a scan | Access patterns unknown at design time | Add GSI or migrate via Streams |
| Cost blow-up | Bill jumps | On-demand on steady load, big GSIs, 2x transactions | Provisioned plus autoscaling, trim projections |
| Transaction failure | Whole batch rejected | Conflict on any of up to 100 items | Retry with backoff, use sparingly |

What breaks first in practice is a skewed key, usually a status or date used as the PK, not total throughput. Next is surprise cost from GSIs and on-demand pricing.

## 6. Interview Angles

**[Easy]** Partition key vs sort key?
The partition key is hashed to pick the partition and must be matched exactly in queries. The sort key orders items within a partition and supports range operators and `begins_with`.
**Cross-questions to expect:** Can you query by SK alone? What is a Scan?
**Trap:** Believing a Query can filter across partitions without the PK.

**[Medium]** Plenty of provisioned capacity but requests throttle. Why?
Per-partition limits (about 1,000 WCU and 3,000 RCU) bind before table limits when traffic concentrates on one key, and adaptive capacity cannot raise that ceiling. Shard the key with a suffix and scatter-read, or pick a higher-cardinality PK.
**Cross-questions to expect:** What does adaptive capacity do? Cost of scatter-read? On-demand vs provisioned?
**Trap:** Raising table capacity, which does not lift the per-key ceiling.

**[Hard]** Model users and orders without joins, and keep a search index in sync.
Single-table design: `PK=USER#id`, SK prefixes `PROFILE` and `ORDER#...`, one query returns the item collection. Add a GSI for the secondary access pattern. Stream item changes via DynamoDB Streams to Lambda and index into a search store with idempotent, at-least-once consumers.
**Cross-questions to expect:** When pick LSI? How do you handle schema evolution? Transactions vs conditional writes?
**Trap:** Treating the GSI as strongly consistent or forgetting its separate write cost.

## 7. Takeaways & Connections

- Everything is keyed access; design for queries first.
- Cost and throttling are per partition: compute RCU/WCU with size rounding, then divide by partitions.
- GSIs are async copies with their own capacity and eventual consistency.
- Streams provide CDC; conditional writes give idempotency and optimistic locking.
- Related: [distributed key-value store](../../05-hld-problems/01-easy/key-value-store.md), [URL shortener](../../05-hld-problems/01-easy/url-shortener.md), [database scaling](../../03-scaling/03-database-scaling.md), [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md), [consistency](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md).
