---
module: "System Design / Building Blocks"
topic: "Message Brokers"
subtopic: "Async decoupling, delivery guarantees, idempotent consumers, ordering, backpressure, DLQ, Kafka vs RabbitMQ vs SQS"
prerequisites: ["../03-data-partitioning/01-sharding.md", "../../09-patterns/01-data-consistency/01-outbox-pattern.md"]
difficulty: "intermediate"
tags: ["message-broker", "kafka", "delivery-guarantees", "idempotency", "backpressure"]
status: "unread"
---

# Message Brokers

```mermaid
flowchart LR
    P["Producer (Order Service)"] -->|"publish key=order_id"| T["Topic (6 partitions)"]
    T -->|"partition 0..5"| CG1["Consumer Group A (Email)"]
    T -->|"own offsets"| CG2["Consumer Group B (Analytics)"]
    CG1 -->|"fails after N retries"| DLQ["Dead Letter Queue"]
    DLQ -->|"alert + replay"| ENG["On-call Engineer"]
```

## 1. The Problem & Intuition

When Service A calls Service B synchronously, A's latency includes B's latency. If B is slow, A is slow. If B crashes, A fails. If traffic spikes, both must scale in lockstep. A checkout that waits on the email service, the analytics service and the loyalty service inherits the worst availability of all four.

A message broker breaks that coupling. A writes to the broker and returns immediately; B reads at its own pace. They scale, deploy and fail independently, and the broker absorbs bursts that would otherwise overload B.

| Use a direct call | Use a broker |
|---|---|
| Response needed before returning to the user | Response not needed immediately |
| Sub-10 ms latency required | Seconds of delay are tolerable |
| Single downstream consumer | Multiple consumers or fan-out |
| Simple request/reply | A durable event record is needed |

The price of decoupling is a new set of questions that every broker-based design must answer: what delivery guarantee do you need, how do you survive duplicates, how is order preserved, and what happens when consumers fall behind. Those four questions are the senior-signal follow-ups.

## 2. First-Principles Mechanics

### Two messaging patterns

**Point-to-point (task queue):** one message is consumed by exactly one consumer and deleted after ack. Competing consumers share the work. Use it for payment processing, email sending, PDF generation. Tools: RabbitMQ, AWS SQS, ActiveMQ.

**Publish/subscribe (event stream):** one message fans out to every subscriber group independently. Each consumer group tracks its own position, so adding a new group (say, a fraud detector) does not disturb existing ones, and the broker retains messages for the retention window so new groups can replay history. Use it for event-driven architecture, audit logs, change data capture and real-time analytics. Tools: Apache Kafka, AWS SNS+SQS fan-out, Google Pub/Sub, and Redis Streams when you want a lightweight, low-latency log.

A third shape layers on the first: **request/reply**. The client publishes to a request queue with a reply-to address, the server answers on a reply queue, and a correlation ID matches the two. It gives RPC-like semantics over async infrastructure, at the cost of the latency and failure handling you were trying to avoid, so reserve it for cases where the work genuinely needs a queue in the middle.

Queues themselves are either durable (persisted to disk, survive a broker restart) or transient (memory only). A message carries a body plus metadata such as headers, TTL, priority and routing key; a message with an expired TTL is dropped or dead-lettered rather than delivered late. Keep bodies small: for large payloads use the claim-check pattern, storing the blob in object storage and sending only its URL or key in the message.

### Delivery guarantees

Every broker trades performance against safety, and the guarantee is decided by *when the consumer acks relative to processing* and *whether the producer retries*.

| Guarantee | How | Data loss | Duplicates | Complexity | Use for |
|---|---|---|---|---|---|
| At-most-once | Producer fire-and-forget; consumer acks before processing | Yes | No | Low | Metrics, telemetry, logs |
| At-least-once | Producer retries until broker acks; consumer acks after processing | No | Yes | Medium | Safe default; pair with idempotent consumers |
| Exactly-once | Idempotent producer plus transactional output-and-offset commit | No | No | High | Payments, inventory |

Exactly-once needs coordination at both ends. On the producer side, Kafka's `enable.idempotence=true` deduplicates retries using `(producer_id, sequence_number)`. On the consumer side, the processed output and the consumer offset must commit atomically in one transaction. The cost is added latency and coordination overhead. Be precise in an interview: exactly-once is *effectively-once processing*, achieved by at-least-once delivery plus deduplication.

### Idempotent consumers

An idempotent consumer produces the same result whether it sees a message once or ten times. Three patterns:

1. **Natural idempotency:** a unique constraint on the event or idempotency key with `INSERT ... ON CONFLICT DO NOTHING`.
2. **Dedup table:** keep `processed_events(event_id, processed_at)`; check before processing and insert in the same transaction as the business write.
3. **Outbox:** solves the dual-write problem on the producer side. Write the business row and an `outbox` row in one DB transaction; a relay process publishes pending rows to the broker and marks them sent. The event is published if and only if the DB write committed. See [outbox pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md) and [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md) for log-based relays; retry semantics live in [retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).

### Ordering

- **Kafka:** ordered within a partition. Messages with the same key go to the same partition via `hash(key) % num_partitions`, so per-entity order holds; cross-partition order does not.
- **RabbitMQ:** FIFO within a single queue; with competing consumers, order holds per consumer, not globally.
- **SQS Standard:** best-effort, no ordering. **SQS FIFO** gives strict order, limited to 3,000 msg/s per queue with batching.

The interview answer to "how do you guarantee order" is: route by the entity key (user_id, order_id) so all events for that entity land on one partition or queue and are processed sequentially by one consumer at a time.

### Backpressure and consumer lag

Consumer lag is the number of messages in the broker not yet consumed. Rising lag means consumers cannot keep up. Responses, in order: scale consumers (up to the partition count in Kafka), make consumer logic cheaper (batch DB writes, pool connections), apply backpressure upstream (slow or reject producers, circuit-break), and alert on lag expressed in minutes of production rate. The key metric is `consumer_group_lag`, exposed through Kafka JMX and tools such as Burrow or Confluent Control Center.

### Dead Letter Queue

If a consumer fails a message after N retries (typically 3 to 5), the broker moves it to a DLQ rather than blocking the queue. This prevents a poison pill (malformed payload, reference to deleted data, a bug trigger) from halting all processing. DLQ depth should page on-call, and messages must be inspectable and replayable once the root cause is fixed.

### RabbitMQ routing: exchanges, bindings and vhosts

RabbitMQ is a smart broker with dumb consumers: producers never write to a queue directly but to an **exchange**, and **bindings** (rules joining an exchange to a queue) decide where each message lands. A *direct* exchange matches the routing key exactly, a *fanout* exchange broadcasts to every bound queue, a *topic* exchange matches wildcard patterns on the key (`orders.*.eu`), and a *headers* exchange routes on message header attributes. **Virtual hosts** partition exchanges, queues and permissions for multi-tenancy. The broker also supplies per-message TTL, priority queues and dead-letter exchanges natively, and speaks AMQP, MQTT and STOMP. Kafka inverts the model: a custom binary protocol, no broker-side routing, and consumers that pull and own their offset, which is exactly why it is faster and why it cannot do priorities or content-based routing. Kafka's partitions are replicated across brokers, with cluster metadata held by ZooKeeper in older deployments and by KRaft in current ones.

### Kafka vs RabbitMQ vs SQS

| | Kafka | RabbitMQ | SQS |
|---|---|---|---|
| Model | Log-based; consumers read at own pace | Push-based to consumers | Pull-based managed queue |
| Retention | Days to weeks, configurable | Until acked and deleted | 4 days default, 14 max |
| Throughput | Millions/s | Tens of thousands/s | ~3,000/s per FIFO queue; Standard scales higher |
| Ordering | Per partition | Per queue | None (FIFO queue: yes) |
| Replay | Yes (seek to offset) | No | No |
| Exactly-once | Transactional API | Plugin-based | No (at-least-once) |
| Best for | Event streaming, audit, CDC, pipelines | Task queues, routing, priority | Serverless, simple async on AWS |

SQS has semantics worth stating precisely. A consumer that receives a message does not delete it; the message becomes invisible for the **visibility timeout** (30 s by default), and if the consumer has not deleted it by then it reappears, which is where SQS duplicates come from. Set the timeout above your worst-case processing time. A redrive policy moves a message to a DLQ after `maxReceiveCount` receives. SQS FIFO orders by **message group ID** (the analog of a Kafka key: strict order within a group, parallelism across groups) and deduplicates by deduplication ID within a 5-minute window. SNS in front of several SQS queues gives pub/sub fan-out on AWS.

Kafka has its own versions of these controls: a consumer group assigns each partition to at most one member, offsets are committed per group, and a failed record has no built-in DLQ, so the application publishes it to a retry or dead-letter topic itself (the usual shape is `orders`, `orders.retry.5m`, `orders.dlq`).

Rule of thumb: replay, long retention or high throughput means Kafka; flexible routing or priority queues means RabbitMQ; already on AWS and wanting managed simplicity means SQS. Kafka pays for its throughput with operational weight and somewhat higher per-message latency, so it is overkill for a simple background-job queue; conversely it can replace RabbitMQ in many designs, and mixed systems are legitimate (Kafka as the event backbone, RabbitMQ for task distribution). Kafka's partitions, ISR and log segments are covered in [Kafka internals](../../04-advanced-topics/03-internals/03-kafka-internals.md).

## 3. Worked Numerical / Trace Example

**Sizing a topic.** 10 M events/day, 1 KB each.

```text
avg rate      = 10,000,000 / 86,400            ~ 116 msg/s
peak (5x)     = 116 x 5                        ~ 579 msg/s
daily volume  = 10M x 1 KB                     = 10 GB/day
7-day retain  = 10 GB x 7                      = 70 GB
replication 3 = 70 GB x 3                      = 210 GB on disk
consumer cost = 5 ms/msg => 200 msg/s/consumer
consumers needed at peak = 579 / 200           = 2.9 -> 3
partitions    = 6 (headroom: 2x the consumers, and partitions cap parallelism)
```

**Lag trace.** Producers push 600 msg/s at peak; the consumer group drains 400 msg/s (two consumers).

```text
lag growth = 600 - 400 = 200 msg/s = 12,000 msg/min
after a 30-minute burst: 360,000 messages queued
adding a third consumer (+200 msg/s): drain rate 600, growth 0
to burn down 360,000 with 4 consumers (800/s): 360,000 / (800-600) = 1,800 s = 30 min
```

**Redelivery trace.** Consumer reads `payment-7`, writes to DB, crashes before ack. Broker redelivers `payment-7` after the visibility timeout or rebalance. With `UNIQUE(idempotency_key)` the second insert hits `ON CONFLICT DO NOTHING` and is a no-op; without it the customer is charged twice.

## 4. Minimal Code / Config / Execution Pattern

```sql
-- payments: natural idempotency via unique key
CREATE TABLE payments (
  id              BIGSERIAL PRIMARY KEY,
  amount_cents    BIGINT NOT NULL,
  idempotency_key TEXT   NOT NULL UNIQUE
);

INSERT INTO payments (amount_cents, idempotency_key)
VALUES ($1, $2)
ON CONFLICT (idempotency_key) DO NOTHING;

-- outbox: written in the same transaction as the business row
CREATE TABLE outbox (
  id         BIGSERIAL PRIMARY KEY,
  aggregate  TEXT        NOT NULL,
  payload    JSONB       NOT NULL,
  status     TEXT        NOT NULL DEFAULT 'pending',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_outbox_pending ON outbox (id) WHERE status = 'pending';
```

```python
def process(event, db, broker_ack):
    """At-least-once consumer made idempotent with a dedup table."""
    with db.transaction():
        seen = db.exists("SELECT 1 FROM processed_events WHERE event_id = %s", event.id)
        if seen:
            broker_ack(event)      # duplicate: ack and skip
            return
        apply_business_logic(event)
        db.execute("INSERT INTO processed_events (event_id, processed_at) VALUES (%s, NOW())", event.id)
    broker_ack(event)              # ack only after the commit
```

```text
# Kafka exactly-once producer/consumer essentials
enable.idempotence=true
acks=all
transactional.id=order-service-1
isolation.level=read_committed      # consumer side
enable.auto.commit=false            # commit offsets inside the transaction
```

```text
# Outbox relay loop
SELECT * FROM outbox WHERE status = 'pending' ORDER BY id LIMIT 100 FOR UPDATE SKIP LOCKED;
publish each to broker; UPDATE outbox SET status = 'sent' WHERE id = ANY(:ids);
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Duplicate side effects | Double charge, double email | At-least-once redelivery with a non-idempotent consumer | Unique key, dedup table, or transactional offset commit |
| Lost messages | Missing events after a crash | Auto-ack before processing, or fire-and-forget producer | Manual ack after processing; `acks=all` and retries |
| Poison pill | One partition stuck, lag grows on one instance | Malformed or unprocessable message retried forever | Bounded retries then DLQ; alert on DLQ depth |
| Growing lag | `consumer_group_lag` climbs on all partitions | Consumers slower than producers | Scale consumers to partition count, batch writes, backpressure, add partitions |
| Broken ordering | Events for one entity processed out of order | Random keys, or retries reordering in-flight batches | Key by entity; limit `max.in.flight` with idempotence on |
| Dual-write inconsistency | DB updated but event never published (or reverse) | No atomicity across DB and broker | Outbox or CDC |
| Rebalance storms | Throughput dips, duplicate processing | Slow consumers exceed poll timeout | Tune `max.poll.interval.ms`, smaller batches, cooperative rebalancing |

**What breaks first in practice:** consumer lag from one slow downstream dependency or one poison message on a single partition, followed by duplicates from rebalances. Exactly-once is rarely the bottleneck; missing idempotency and missing DLQ alerting are what cause the P0 incidents. Adding partitions later also changes `hash(key) % N`, which breaks per-key ordering for in-flight data, so size partitions with headroom up front.

## 6. Interview Angles

**[Easy] You need to process payments. Which delivery guarantee do you choose?**
Exactly-once in effect: at-least-once delivery with an idempotent consumer. Kafka's transactional API gives the cleanest version but adds latency; a unique constraint on `payment_id` is simpler and equally safe. Charging twice is a P0.
**Cross-questions to expect:** Where does the idempotency key come from? How long do you keep dedup records? What if the key store is a different DB from the payment store?
**Trap:** Claiming "exactly-once delivery" exists at the network level. It is at-least-once plus deduplication.

**[Medium] A consumer writes to the DB and crashes before acking. What happens?**
The broker redelivers (at-least-once). If the consumer is idempotent, the redelivery is a no-op; if not, you get a duplicate side effect. This is why idempotency is mandatory with at-least-once.
**Cross-questions to expect:** Where do you put the ack relative to the commit? What if the DB commit succeeds but the ack fails? How does a Kafka offset commit change this?
**Trap:** Acking before the DB write, which silently converts the design to at-most-once.

**[Medium] How do you guarantee ordered processing for a specific user?**
Use `user_id` as the Kafka key. Same key, same partition, one consumer per partition, so processing is sequential per user across the topic.
**Cross-questions to expect:** What happens when you add partitions? What if one user is a hot key? How do retries affect order?
**Trap:** Promising global ordering; Kafka only orders within a partition.

**[Hard] Consumer lag keeps growing. What do you do?**
Instrument first: if lag grows on one partition, suspect a stuck consumer or poison pill (check the DLQ); if on all partitions, scale consumers up to the partition count, batch DB writes and cut round trips, then increase partitions with a planned rebalance. Apply upstream backpressure if the burst is sustained. Where loss is acceptable (metrics), dropping messages is a legitimate fourth lever.
**Cross-questions to expect:** Why can't you scale beyond the partition count? How do you burn down a backlog without starving live traffic? When do you drop messages?
**Trap:** Adding consumers beyond the partition count; the extras sit idle.

**[Hard] What is the outbox pattern and when do you need it?**
It solves the dual-write problem: a DB write and a broker publish cannot be atomic. Write the event to an `outbox` table in the same transaction as the state change, then have a relay (or CDC) publish and mark it sent. No event is lost even if the broker is down; consumers must tolerate duplicates from relay retries.
**Cross-questions to expect:** Polling relay vs log-tailing CDC? How do you keep outbox order? How do you clean it up?
**Trap:** Publishing inside the DB transaction and calling it atomic.

## 7. Takeaways & Connections

- Brokers trade synchronous coupling for four questions: guarantee, duplicates, ordering, lag.
- Default to at-least-once plus idempotent consumers; reserve transactional exactly-once for money and inventory.
- Order comes from keying by entity, not from the broker.
- Bound retries and always have a DLQ with an alert.
- Per-key ordering and consumer scaling both rest on the same partition mapping as [consistent hashing](../03-data-partitioning/03-consistent-hashing.md); Kafka's leader-follower log replication is described in [replication](../03-data-partitioning/02-replication.md).
- Link-outs: [outbox](../../09-patterns/01-data-consistency/01-outbox-pattern.md), [saga](../../09-patterns/01-data-consistency/03-saga-pattern.md), [retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md), [Kafka internals](../../04-advanced-topics/03-internals/03-kafka-internals.md), [sharding](../03-data-partitioning/01-sharding.md), [distributed locks](02-distributed-locks.md).
- Used in HLD problems such as [Notification Service](../../05-hld-problems/02-medium/notification-service.md), [WhatsApp](../../05-hld-problems/02-medium/whatsapp.md), [Chat System](../../05-hld-problems/03-hard/chat-system.md), and [Distributed Job Scheduler](../../05-hld-problems/03-hard/distributed-job-scheduler.md).
