---
module: "System Design / Advanced Topics"
topic: "Event-Driven Architecture"
subtopic: "Commands vs events, choreography vs orchestration, dual-write and outbox, delivery guarantees, partition ordering, event sourcing costs"
prerequisites: ["03-microservices.md", "02-distributed-concepts.md"]
difficulty: "advanced"
tags: ["event-driven", "kafka", "outbox", "saga", "idempotency", "event-sourcing"]
status: "unread"
---

# Event-Driven Architecture

```mermaid
flowchart LR
    O["Order Service"] -->|"1. one DB txn: order + outbox row"| DB["orders DB"]
    DB -->|"2. relay or CDC"| K["Kafka topic orders (keyed by order_id)"]
    K --> I["Inventory consumer (idempotent)"]
    K --> E["Email consumer (idempotent)"]
    K --> A["Analytics consumer"]
    I -.->|"poison message"| D["Dead-letter queue"]
```

## 1. The Problem & Intuition

In a plain microservice call chain, `Order Service` calls `Email Service` and waits. If Email is down, the order call fails, even though sending a receipt is not essential to placing an order. The services are still temporally coupled: both must be up at the same moment, and Order must know every consumer of its news. Adding Analytics means editing Order.

Event-driven architecture inverts this. Order publishes the fact "order #123 was created" to a broker such as Kafka and moves on. Email, Inventory, and Analytics each consume at their own pace; a consumer that is down simply reads the fact when it returns. You gain decoupling, fan-out, and burst absorption. You lose the synchronous answer, simple tracing, and the comfort of a single transaction, and three classic problems appear: how to publish reliably, how to survive duplicates, and how to keep order. This lesson takes them in that order.

## 2. First-Principles Mechanics

### Commands vs events

A **command** is imperative: "set the user's email to john@gmail.com." It targets one handler, expects success or failure, and a broken receiver surfaces as an error. An **event** is a fact in the past: "the user's email was changed." The producer states it and walks away; any number of consumers may react, and a broken consumer can catch up later. Name events in the past tense and keep them immutable.

### Choreography vs orchestration

A purchase touches Payment, Inventory, Shipping, Email, and Analytics. Either services react to each other's events (choreography) or one coordinator tells each what to do (orchestration).

| | Choreography | Orchestration |
|---|---|---|
| Control | None; services react to events | Central coordinator or state machine (Temporal, Step Functions) |
| Strength | Decoupled, no single point of failure | Whole workflow visible in one place; easy to add steps |
| Weakness | Flow is implicit; debugging means hunting logs across services | Coordinator can bottleneck or become a SPOF |
| Fits | Simple 2-3 step flows | Complex, auditable processes |

When a multi-step flow needs rollback, use a saga (local transactions plus compensations): [Saga Pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md). Sagas give eventual consistency and atomicity-via-compensation, never isolation, so intermediate states such as "pending" are visible. With choreography, add a timeout-based watchdog (or an explicit `SagaTimedOut` event) because no component owns the question "is this order stuck?"; with orchestration the state machine owns it, and engines such as Temporal persist each step so a crashed worker resumes mid-workflow.

### The dual-write problem

"Order Service saves to Postgres and publishes to Kafka" hides the most common EDA bug: those are two systems with no shared transaction. If the commit succeeds and the publish fails, a downstream service never hears of the order; if the publish succeeds and the commit rolls back, a phantom event escapes. The fix is the **transactional outbox**: write the event to an `outbox` table in the *same* database transaction as the state change, and let a separate relay (a poller, or log-based CDC) publish it. The event is durable if and only if the state change committed. See [Outbox Pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md) and [Change Data Capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md).

### Delivery guarantees and idempotency

Brokers deliver at-least-once (exactly-once delivery is impossible, per the Two Generals result in [Why Distribution Is Hard](01-distributed-systems.md)), so consumers will see duplicates from retries, rebalances, and redelivery after a crash before an offset commit. Therefore every consumer must be idempotent: dedupe on an event or idempotency key, or make the effect naturally idempotent (upsert, conditional write). See [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).

### What Kafka's exactly-once actually covers

Kafka offers three layers. The **idempotent producer** (`enable.idempotence=true`, default since Kafka 3.0) attaches a producer ID and per-partition sequence number so broker-side retries do not write duplicates. **Transactions** (`transactional.id`) let a consumer-process-produce loop write output records and commit its input offsets atomically, and downstream consumers using `isolation.level=read_committed` see only committed output. Together this gives exactly-once for read-process-write *inside Kafka*. The moment the handler calls an email API or writes to a non-Kafka database, you are back to at-least-once plus an idempotent effect, which is why the dedupe table below is still needed.

### Ordering

Kafka orders events within a partition, not across partitions. To keep one entity's events in order, key each event by the entity ID so they hash to the same partition; global ordering is unavailable at scale. Internals: [Kafka Internals](../03-internals/03-kafka-internals.md); broker comparison: [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md).

### Poison messages

One event that always throws will block its partition forever if the consumer retries in place. Use bounded retries with backoff, then route to a **dead-letter queue** for inspection and replay.

### Event sourcing and CQRS

Event sourcing stores state-changing events in an append-only log instead of the current row. A balance is derived by replay: +100, -20, +50 gives 130. The audit trail is perfect and you can correct history by replaying from a fixed point. CQRS pairs with it: the write side appends events, and read models (projections) are built by consuming the stream into query-optimized stores. Full treatment: [CQRS and Event Sourcing](../../09-patterns/02-architecture-and-scaling/01-cqrs-event-sourcing.md). The operational bill is real:

- **Schema evolution:** old events are immutable and kept forever, so versioned events and upcasters are required.
- **Replay speed:** replaying millions of events is slow; take periodic snapshots and replay only the tail.
- **Read-model lag:** projections are eventually consistent with writes; show the user their own action optimistically.
- **GDPR deletion vs immutability:** use crypto-shredding or tombstones.

## 3. Worked Numerical / Trace Example

### Partition count from throughput

Order events peak at 20,000/s. One consumer instance processes 2,000 events/s per partition.

```text
partitions >= 20,000 / 2,000 = 10
add 20% headroom: 10 * 1.2 = 12 partitions
parallelism cap: at most 12 consumers in the group are useful
```

Keying by `order_id` keeps each order on one partition; skew only appears if a few keys dominate.

### Trace: crash between publish and offset commit

```text
t0  Consumer reads offset 41: OrderCreated(id=o-7)
t1  Inventory decrements stock for o-7, commits to its DB
t2  Consumer crashes BEFORE committing offset 41
t3  Restarts, re-reads offset 41: OrderCreated(id=o-7)  (duplicate)
t4  Handler: INSERT INTO processed_events(event_id) -> conflict -> skip
    Result: stock decremented once. Without the dedupe row: decremented twice.
```

### Trace: outbox atomicity

```text
BEGIN
  INSERT orders(id=o-7, ...)
  INSERT outbox(event_id=e-91, topic=orders, key=o-7, payload=...)
COMMIT                       -- both or neither
Relay: SELECT unsent FROM outbox ORDER BY id -> publish to Kafka -> mark sent
Crash after publish, before mark: event republished (duplicate) -> consumers dedupe on event_id.
```

## 4. Minimal Code / Config / Execution Pattern

```sql
CREATE TABLE outbox (
    id          BIGSERIAL PRIMARY KEY,
    event_id    UUID NOT NULL UNIQUE,
    topic       TEXT NOT NULL,
    event_key   TEXT NOT NULL,
    payload     JSONB NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    sent_at     TIMESTAMPTZ
);
CREATE INDEX outbox_unsent ON outbox (id) WHERE sent_at IS NULL;

CREATE TABLE processed_events (
    event_id UUID PRIMARY KEY,
    consumed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

Polling relay and idempotent consumer sketch:

```python
def relay_once(db, producer, batch=100):
    rows = db.fetch_all(
        "SELECT id, event_id, topic, event_key, payload FROM outbox "
        "WHERE sent_at IS NULL ORDER BY id LIMIT %s", (batch,))
    for r in rows:
        producer.send(r["topic"], key=r["event_key"], value=r["payload"])
    producer.flush()                       # publish first, mark second: at-least-once
    if rows:
        db.execute("UPDATE outbox SET sent_at = now() WHERE id = ANY(%s)",
                   ([r["id"] for r in rows],))


def handle(db, event, apply_effect, max_attempts=3, dlq=None):
    with db.transaction():
        inserted = db.execute(
            "INSERT INTO processed_events(event_id) VALUES (%s) "
            "ON CONFLICT DO NOTHING", (event["event_id"],))
        if inserted == 0:
            return "duplicate"             # already applied
        for attempt in range(max_attempts):
            try:
                apply_effect(event)        # effect in same txn as the dedupe row
                return "ok"
            except ValueError:
                continue
        if dlq is not None:
            dlq.send(event)
        return "dead-lettered"
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Lost or phantom event | State and downstream views disagree | Dual write: DB and broker not atomic | Transactional outbox plus relay or CDC |
| Double effect | Stock decremented twice, two emails | At-least-once delivery, non-idempotent consumer | Event-ID dedupe, upserts, conditional writes |
| Out-of-order processing | Cancel processed before create | Events for one entity on different partitions | Key by entity ID |
| Blocked partition | Consumer lag grows on one partition | Poison message retried forever | Bounded retries then DLQ |
| Hot partition | One consumer saturated, rest idle | Skewed keys (a viral item) | Salted keys or sub-partitioning, only if ordering allows |
| Unobservable flow | "Where did order 7 stop?" | Async hops without correlation IDs | Distributed tracing, event IDs and causation IDs |
| Unreadable old events | Replay crashes on v1 payloads | No schema versioning in an immutable log | Schema registry, upcasters |

**What breaks first in practice:** duplicates and the dual write. Teams adopt a broker, publish after the commit, and ship; the first crash at the wrong instant creates a silently missing event that surfaces weeks later as a reconciliation bug. The second failure is the consumer with a non-idempotent side effect (email, payment) that is redelivered after a rebalance.

## 6. Interview Angles

**[Easy] Orchestration vs choreography?**
Orchestration uses a central controller that explicitly commands services and holds workflow state (Step Functions, Temporal). Choreography has services react to events with no controller. Orchestration is observable but centralized; choreography is decoupled but its flow is implicit.

**Cross-questions to expect:** Which for a 10-step refund workflow? (Orchestration.) How do you debug choreography? (Correlation IDs and tracing.)

**Trap:** Saying choreography is always more scalable; it moves complexity into debugging.

**[Medium] Order Service saves to Postgres then publishes to Kafka. What breaks?**
Those two operations are not atomic; a crash between them loses the event, or a rollback after publishing emits a phantom. Fix with the transactional outbox: write the event and the state change in one DB transaction and let a relay or CDC publish it, accepting duplicates and deduping at consumers.

**Cross-questions to expect:** Polling relay vs CDC trade-offs? (Polling is simple but adds latency and DB load; CDC reads the log with low latency but adds infrastructure.) Why not publish first, then commit? (Phantom events.)

**Trap:** Proposing a distributed transaction between DB and Kafka.

**[Hard] The consumer processed the same event twice. How do you prevent double effects, and how do you keep one order's events ordered?**
Assume at-least-once delivery and make the consumer idempotent: record the event ID in the same transaction as the effect (unique constraint), or use naturally idempotent operations. For ordering, key events by order ID so they share a partition; Kafka guarantees order only within a partition, so you do not get cheap global ordering. Add bounded retries and a DLQ so one poison event does not block the partition.

**Cross-questions to expect:** What if the effect is an external API call? (Pass an idempotency key to it.) What does Kafka's exactly-once cover? (Read-process-write within Kafka, not external side effects.)

**Trap:** Claiming "exactly-once delivery" removes the need for consumer idempotency.

## 7. Takeaways & Connections

- Events decouple in time and in knowledge of consumers; commands target a handler and expect an answer.
- Never dual-write: outbox plus relay or CDC makes publish atomic with state change.
- Assume duplicates; idempotent consumers are the price of async.
- Ordering is per partition; choose the key deliberately.
- Event sourcing buys auditability and replay at the cost of schema evolution, snapshots, and deletion strategies.
- Related: [Why Distribution Is Hard](01-distributed-systems.md), [CQRS and Event Sourcing](../../09-patterns/02-architecture-and-scaling/01-cqrs-event-sourcing.md), [Microservices](03-microservices.md), [Stream Processing](05-stream-processing.md), [Distributed Toolkit](02-distributed-concepts.md), [Saga Pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md), [Outbox Pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md), [Change Data Capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md), [Design a Notification Service](../../05-hld-problems/02-medium/notification-service.md).
