---
module: "System Design / Patterns"
topic: "The Transactional Outbox Pattern"
subtopic: "Dual-write problem, outbox table, polling relay vs log-tailing relay, idempotent consumers, cleanup and ordering"
prerequisites: ["../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md"]
difficulty: "intermediate"
tags: ["outbox", "dual-write", "cdc", "kafka", "idempotency", "at-least-once", "microservices"]
status: "unread"
---

# The Transactional Outbox Pattern

```mermaid
flowchart LR
    subgraph TX["Single DB transaction"]
        O["orders row"]
        E["outbox row"]
    end
    Svc["Order Service"] --> TX
    TX --> R["Relay (poller or Debezium)"]
    R -->|"publish (at-least-once)"| K["Kafka Topic"]
    K --> C["Idempotent Consumer"]
```

## 1. The Problem & Intuition

[Change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md) showed how to turn a database log into a stream of events; the outbox is the pattern that decides which rows deserve to be in that stream, and why. It starts from a failure every service with a database and a broker eventually hits.

A user clicks Pay. The service saves `PaymentCompleted` in PostgreSQL, then publishes `payment_success` to Kafka so the Order Service ships the item. If Kafka is unreachable for five seconds, the card is charged, no message goes out, and the order is stuck in `PENDING` forever. Flip the order and it is worse: the event fires, the item ships, then the database write fails and you shipped a laptop with no payment record.

This is the **dual-write problem**. Writing a database and a broker is two operations on two systems with no shared transaction, so every ordering has a failure window:

1. DB commit succeeds, publish fails: downstream never learns.
2. DB commit succeeds, publish succeeds, process crashes before it records that: on restart the event may be published twice.
3. Publish happens first, DB write fails: an event describes state that does not exist.

Retries do not close the window. A crash between the two calls leaves no process to retry, and a retry after a timeout may duplicate a publish that actually succeeded. XA/2PC across a database and Kafka would close it in theory, but it is slow, blocks on coordinator failure ([two-phase commit](02-two-phase-commit.md)), and Kafka clients do not support it for external databases.

The insight is to turn two writes into one. Write the event as a **row in the same database, in the same transaction** as the business change. Atomicity now comes from the local ACID transaction: either both rows commit or neither does. Publishing becomes an independent, retryable step performed by a **relay** that reads committed outbox rows and ships them to the broker. Think of filing a contract in your cabinet and dropping its copy in the "outbox" folder inside the same locked drawer; a mailroom worker later mails it, and if the post office is closed, tries again tomorrow.

## 2. First-Principles Mechanics

### The protocol

```mermaid
sequenceDiagram
    participant S as "Order Service"
    participant DB as "PostgreSQL"
    participant R as "Relay (poller or Debezium)"
    participant K as "Kafka"
    participant C as "Consumer"
    S->>DB: "BEGIN; INSERT orders; INSERT outbox_events; COMMIT"
    DB-->>S: "committed (broker never touched)"
    R->>DB: "claim PENDING rows (FOR UPDATE SKIP LOCKED)"
    R->>K: "publish, key = aggregate_id"
    K-->>R: "ack"
    R->>DB: "mark PUBLISHED"
    K->>C: "deliver (possibly twice)"
    C->>C: "insert event_id into processed_events + side effect, one transaction"
```

The invariant: an outbox row exists if and only if the business change committed. Everything after the commit is retryable and may repeat, which is why the guarantee is at-least-once.

### Components

- **Outbox table** in the same database as the business data, holding the pending event (id, type, aggregate id, payload).
- **Local ACID transaction** writing the business row and outbox row together. The service never calls the broker inside it.
- **Relay** that moves committed rows to the broker. Two designs:
  - **Polling relay**: a scheduled job runs `SELECT ... WHERE status='PENDING'`, publishes, marks rows published. Simple, any database; costs polling load and adds roughly 100 ms to 1 s of latency.
  - **Log-tailing relay (CDC)**: Debezium reads the WAL/binlog and publishes each outbox insert, using the `EventRouter` transform to route by `aggregate_id`/type. No polling load, sub-second latency, and the `published` flag disappears. See [change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md) for slots, snapshots and operational hazards rather than re-deriving them here.
- **Idempotent consumer** that tolerates duplicates.

### Delivery guarantee: at-least-once

If the relay publishes and then crashes before marking the row (or before Debezium commits its offset), the event is published again on restart. Outbox gives **at-least-once**, never exactly-once. Effectively-once end to end is achieved by consumers deduplicating on the event's UUID, typically inserting `event_id` into a `processed_events` table in the same transaction as the side effect (see [retry and idempotency](../02-architecture-and-scaling/03-retry-and-idempotency.md)).

### Ordering

Events for the same aggregate must be applied in order. Concurrent relay threads can publish them out of order, so key every Kafka message by `aggregate_id` (all events for one aggregate go to one partition and stay ordered), and with a polling relay either run a single relay per partition range or claim rows with `FOR UPDATE SKIP LOCKED` in `id` order per aggregate.

### Cleanup

An outbox that is never pruned grows forever. Delete published rows after a retention window (7 days for debugging is common), or partition by day and drop old partitions, which avoids vacuum pressure from mass deletes. With CDC the row only needs to exist long enough to be written to the WAL, so many teams delete it immediately after insert.

### Choosing the relay and comparing alternatives

| Approach | Atomicity | Latency | Cost / drawback |
|---|---|---|---|
| Dual write (no outbox) | None | Sub-ms | Lost or phantom events |
| Outbox + polling relay | Yes | 100 ms - 1 s | Polling load; relay process to run |
| Outbox + CDC (Debezium) | Yes | Sub-second | Kafka Connect + Debezium to operate; slot monitoring |
| 2PC / XA | Yes | Slow, blocking | Coordinator failure blocks; unsupported by Kafka |
| Raw CDC on business tables | N/A | Sub-second | Consumers coupled to table schema, no explicit event contract |

Use polling for small teams, moderate volume (roughly under 10K events/s) and no desire to run Kafka Connect. Use outbox + CDC for high volume, tight latency, or when Kafka Connect already exists. Do not use outbox if at-most-once is acceptable (fire-and-forget notifications) or the store lacks transactions.

## 3. Worked Numerical / Trace Example

### Trace: payment with a relay crash

1. `BEGIN`; `INSERT INTO payments ...`; `INSERT INTO outbox_events (PaymentProcessed, aggregate_id=pay-9)`; `COMMIT`. The API returns 200. Kafka is not involved.
2. Relay polls at t=100 ms, reads the PENDING row, publishes to partition `hash(pay-9)`.
3. Relay crashes before `UPDATE ... status='PUBLISHED'`.
4. On restart the row is still PENDING; the relay publishes it again (duplicate #2).
5. The Order Service consumer sees event_id `e-77` twice. First time it reserves inventory and inserts `e-77` in `processed_events`; second time the primary-key check rejects it and it skips. Net effect: one shipment.

### Capacity: can one polling relay keep up?

Peak 1,200 orders/s, one outbox event each. A relay with `fixedDelay=100ms` and batch size 100 publishes at most 100 / 0.1 s = 1,000 events/s, so the backlog grows by 200/s at peak: after a 10-minute peak the lag is 200 x 600 = 120,000 events (about 2 minutes behind at 1,000/s drain). Fixes: raise batch size to 500 (cap 5,000/s), or run several relays with `SKIP LOCKED` while keying by aggregate to preserve order, or move to CDC.

### Storage of an unpruned outbox

Average 300 events/s x 86,400 s = 25.9M events/day; 7 days = 181M rows. At ~1 KB per row (payload + indexes) that is about 181 GB of dead weight in your primary OLTP database. Hence daily partitions with `DROP PARTITION`, or immediate delete under CDC.

## 4. Minimal Code / Config / Execution Pattern

Schema (PostgreSQL):

```sql
CREATE TABLE orders (
    order_id    UUID PRIMARY KEY,
    user_id     BIGINT NOT NULL,
    status      VARCHAR(20) NOT NULL,
    total       NUMERIC(10,2) NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE outbox_events (
    event_id      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_type    VARCHAR(100) NOT NULL,       -- 'OrderCreated', 'PaymentProcessed'
    aggregate_id  VARCHAR(64)  NOT NULL,       -- partition key for ordering
    payload       JSONB        NOT NULL,
    status        VARCHAR(20)  NOT NULL DEFAULT 'PENDING',  -- PENDING | PUBLISHED
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
    published_at  TIMESTAMPTZ
);
CREATE INDEX idx_outbox_pending ON outbox_events (created_at) WHERE status = 'PENDING';

CREATE TABLE processed_events (
    event_id     UUID PRIMARY KEY,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Cleanup (daily, or partition by day and drop old partitions)
DELETE FROM outbox_events
WHERE status = 'PUBLISHED' AND published_at < now() - INTERVAL '7 days';
```

Atomic business write plus outbox row (never call Kafka here):

```java
@Service
public class OrderService {
    @Transactional
    public Order createOrder(CreateOrderRequest request) {
        Order order = new Order(request);
        orderRepository.save(order);

        OutboxEvent event = OutboxEvent.builder()
            .eventType("OrderCreated")
            .aggregateId(order.getOrderId().toString())
            .payload(objectMapper.writeValueAsString(new OrderCreatedEvent(order)))
            .build();
        outboxRepository.save(event);   // same transaction: both commit or neither
        return order;
    }
}
```

Polling relay (claims rows without blocking other relays; failures stay PENDING and retry on the next poll):

```java
@Scheduled(fixedDelay = 100)
@Transactional
public void publishPendingEvents() {
    // SELECT ... WHERE status='PENDING' ORDER BY created_at LIMIT 100 FOR UPDATE SKIP LOCKED
    List<OutboxEvent> pending = outboxRepository.claimPending(100);
    for (OutboxEvent event : pending) {
        try {
            kafkaTemplate.send(topicFor(event.getEventType()),
                               event.getAggregateId(),      // partition key
                               event.getPayload()).get();   // wait for broker ack
            outboxRepository.markPublished(event.getEventId());
        } catch (Exception e) {
            log.error("Publish failed, will retry: {}", event.getEventId(), e);
            break;   // preserve order: stop at first failure
        }
    }
}
```

Debezium log-tailing relay using the outbox event router:

```json
{
  "name": "outbox-connector",
  "config": {
    "connector.class": "io.debezium.connector.postgresql.PostgresConnector",
    "database.hostname": "postgres-primary",
    "database.dbname": "production",
    "table.include.list": "public.outbox_events",
    "transforms": "outbox",
    "transforms.outbox.type": "io.debezium.transforms.outbox.EventRouter",
    "transforms.outbox.table.field.event.id": "event_id",
    "transforms.outbox.table.field.event.key": "aggregate_id",
    "transforms.outbox.table.field.event.type": "event_type",
    "transforms.outbox.table.field.event.payload": "payload"
  }
}
```

Polling relay in Python (psycopg 3 style). `FOR UPDATE SKIP LOCKED` lets several relays share the table without blocking each other, but it does not preserve per-aggregate order on its own. Each worker therefore owns a hash shard of `aggregate_id`, so one aggregate is always handled by one worker:

```python
import json


CLAIM_SQL = """
    SELECT event_id, aggregate_id, event_type, payload
    FROM outbox_events
    WHERE status = 'PENDING'
      AND mod(abs(hashtext(aggregate_id)), %(shards)s) = %(shard)s
    ORDER BY created_at
    LIMIT %(batch)s
    FOR UPDATE SKIP LOCKED
"""


def relay_once(conn, producer, shard, shards, batch=100):
    """Publish one batch. Returns the number of events published.

    Rows stay locked until commit, so a crash anywhere rolls the batch back
    and the same rows are re-published (at-least-once).
    """
    published = 0
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(CLAIM_SQL, {"shards": shards, "shard": shard, "batch": batch})
            for event_id, aggregate_id, event_type, payload in cur.fetchall():
                future = producer.send(
                    topic=event_type,
                    key=aggregate_id.encode(),
                    value=json.dumps(payload).encode(),
                )
                future.get(timeout=5)  # raises on failure: whole batch retries, order kept
                cur.execute(
                    "UPDATE outbox_events SET status='PUBLISHED', published_at=now() "
                    "WHERE event_id = %s",
                    (event_id,),
                )
                published += 1
    return published
```

Idempotent consumer (dedup row and side effect in one transaction):

```java
@KafkaListener(topics = "order-created")
@Transactional
public void handleOrderCreated(OrderCreatedEvent event) {
    if (processedEventRepository.existsById(event.getEventId())) {
        return;                                   // duplicate: safe to skip
    }
    inventoryService.reserve(event.getOrderId(), event.getItems());
    processedEventRepository.save(new ProcessedEvent(event.getEventId()));
}
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Duplicate events | Double shipment or double charge | Relay crash between publish and mark; at-least-once delivery | Idempotent consumers keyed by `event_id` with dedup row in same transaction |
| Out-of-order events | `OrderShipped` applied before `OrderCreated` | Concurrent relay threads, no partition key | Key by `aggregate_id`; ordered claiming or one relay per key range; stop on first failure |
| Relay lag | Downstream seconds or minutes behind | Batch/poll interval caps throughput below write rate | Bigger batches, `SKIP LOCKED` workers, or move to CDC |
| Outbox bloat | Table and indexes huge, vacuum slow | No pruning | Retention delete or daily partitions with `DROP`; immediate delete under CDC |
| Poison event | Relay stuck repeating same row | Un-serializable payload or permanent broker rejection | Cap retries, move row to dead-letter status, alert |
| Slot bloat (CDC relay) | Primary disk fills | Debezium down while slot pins WAL | Monitor lag, `max_slot_wal_keep_size` (see CDC lesson) |
| Publish inside the transaction | Phantom events on rollback, or DB locks held on broker latency | Developer calls Kafka in the service method | Only write the outbox row; publish from the relay |
| Consumer assumes exactly-once | Side effects repeat | Misreading "exactly-once" claims | Treat delivery as at-least-once; dedup everywhere |

**What breaks first in practice** is operations around the relay, not the atomicity trick: a stalled relay or Debezium connector silently accumulates events, and users see delayed emails, shipments or search updates while the API still returns 200. Track relay lag (oldest pending `created_at`) as an SLO. The second failure is on the consumer side, where missing dedup turns an at-least-once guarantee into customer-visible duplicates.

## 6. Interview Angles

**[Easy] Your service must write to PostgreSQL and publish to Kafka. How do you make it reliable?**
Use the transactional outbox: in one DB transaction write the business row and an outbox event row. A separate relay (a poller or Debezium on the WAL) publishes committed outbox rows to Kafka. Atomicity comes from the local transaction; the broker is updated asynchronously and retried until it succeeds.

**Cross-questions to expect:** Why not publish inside the transaction? (Broker and DB cannot commit atomically; a rollback would leave a phantom event, or broker latency would hold DB locks.) What delivery guarantee results? (At-least-once.)

**Trap:** Saying the outbox gives exactly-once. It gives atomic recording plus at-least-once delivery.

**[Medium] Polling relay vs Debezium for the relay: how do you choose?**
Polling is simple, works on any database, but costs query load, adds 100 ms to 1 s latency, and needs care with multiple instances (`SKIP LOCKED`) to avoid duplicate work and misordering. Debezium reads the WAL, so it adds no query load and is sub-second, and with the outbox event router it routes by aggregate; but it needs Kafka Connect and replication-slot monitoring. I start with polling under about 10K events/s or when the team has no Kafka Connect; I choose CDC for volume, latency, or when Connect already exists.

**Cross-questions to expect:** How do you keep per-aggregate ordering with multiple relays? How do you delete rows safely under CDC? (They only need to reach the WAL.)

**Trap:** Forgetting that a polling relay that marks rows `FAILED` and never revisits them loses events; failures must remain retryable.

**[Hard] The relay publishes an event, then dies before marking it. Walk through the consequences and how the system stays correct.**
On restart the row is still pending, so the event is published twice. Kafka consumers may process both. Correctness depends on idempotent consumers: each event carries a UUID from the outbox; the consumer inserts it into a `processed_events` table in the same transaction as its side effect, so the duplicate fails the primary key and is skipped. Ordering is protected by keying by `aggregate_id`. Producer idempotence (`enable.idempotence`) removes duplicates caused by producer retries to Kafka but cannot cover this crash window, so consumer dedup is still required.

**Cross-questions to expect:** What if the consumer's side effect is external (an email)? (Use the provider's idempotency key.) Why not Kafka transactions? (They cannot atomically include your database.) How does this relate to a saga? (Outbox is how saga steps reliably emit their events; see [saga pattern](03-saga-pattern.md).)

**Trap:** Claiming Debezium offsets make delivery exactly-once. A crash between publish and offset commit still yields duplicates.

## 7. Takeaways & Connections

- Dual writes cannot be atomic; write the event into your own database in the same transaction and publish later.
- Relay by polling (simple, loads the DB) or by log tailing (low latency, needs Debezium and slot monitoring); same atomic core.
- Delivery is at-least-once; consumers dedup by event id in the same transaction as their effect.
- Key by aggregate id for per-entity ordering; prune or partition the outbox.
- Use outbox for domain events between services and raw CDC for replicating rows to caches and search.

Related lessons: [Change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md), [Two-phase commit](02-two-phase-commit.md), [Saga pattern](03-saga-pattern.md), [Retry and idempotency](../02-architecture-and-scaling/03-retry-and-idempotency.md), [CQRS and event sourcing](../02-architecture-and-scaling/01-cqrs-event-sourcing.md), [Message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [E-commerce platform](../../05-hld-problems/02-medium/e-commerce-platform.md), [Notification service](../../05-hld-problems/02-medium/notification-service.md), [Payment system](../../05-hld-problems/03-hard/payment-system.md).
