---
module: "System Design / Low-Level Design"
topic: "Design a Pub-Sub Messaging System"
subtopic: "Append-only Topic log, independent ConsumerGroup offsets, in-flight ack/nack expiry redelivery, Dead Letter Queue, and concurrency tests"
prerequisites: ["../../03-design-patterns/03-behavioral/observer-pattern.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../04-concurrency/producer-consumer.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "hard"
tags: ["06-lld", "lld", "pub-sub", "messaging", "observer", "strategy", "concurrency", "dlq"]
status: "unread"
---

# Design a Pub-Sub Messaging System

```mermaid
classDiagram
    class PubSubSystem {
        -topics: dict~str, Topic~
        +create_topic(name) Topic
        +publish(topic, payload) Message
        +subscribe(topic, group_id, subscriber_id) None
        +consume(topic, group_id, subscriber_id) Message
        +ack(topic, group_id, msg_id) None
        +nack(topic, group_id, msg_id) None
    }
    class Topic {
        +name: str
        -messages: list~Message~
        -groups: dict~str, ConsumerGroup~
        +dlq: DeadLetterQueue
        +publish(payload) Message
        +consume(group_id, subscriber_id) Message
    }
    class ConsumerGroup {
        +group_id: str
        -offset: int
        -members: list~str~
        -in_flight: dict~str, InFlightMessage~
        +fetch(messages, subscriber_id, dlq) Message
        +ack(msg_id) None
        +nack(msg_id) None
    }
    class Message {
        +message_id: str
        +payload: Any
        +published_at: float
    }
    class InFlightMessage {
        +message: Message
        +deadline: float
        +retries: int
    }
    class DeadLetterQueue {
        +entries: list~tuple~
        +add(message, reason) None
    }
    PubSubSystem "1" *-- "0..*" Topic
    Topic "1" *-- "0..*" Message
    Topic "1" *-- "0..*" ConsumerGroup
    Topic "1" *-- "1" DeadLetterQueue
    ConsumerGroup "1" *-- "0..*" InFlightMessage
```

## 1. The Problem & Intuition

This lesson builds on the [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), which pub-sub generalizes with durability and consumer groups, and on [Producer-Consumer](../../04-concurrency/producer-consumer.md). Asked at Amazon, Google, and Meta. Design an in-memory publish-subscribe messaging system supporting named topics, ordered message logs, consumer groups (every group gets every message; members inside a group load-balance work), at-least-once delivery with ack/nack and timeout redelivery, and a Dead Letter Queue (DLQ) for poison messages.

**Clarifying Q&A and scope:**

- *Delivery model?* Pull-based consumption (`consume`) by default so consumers control their own pace (natural backpressure); push callbacks are a natural extension.
- *Consumer group semantics?* Broadcast across groups (independent offsets per `ConsumerGroup`), load-balanced within a group (round-robin or competing pull so no two members in one group receive the same delivery).
- *Delivery guarantee?* At-least-once via `ack()` / `nack()` and ack-timeout redelivery; move to `DeadLetterQueue` once `retries >= max_retries`.
- *Ordering?* Strictly preserved per topic via append-only log + monotonically advancing group offset.
- *Out of scope:* On-disk WAL persistence, multi-broker Raft replication, and multi-partition rebalancing.

**Why naive designs break.** Deleting a message when the first subscriber reads it breaks broadcast to other consumer groups. Letting multiple consumer threads read `messages[offset]` and increment `offset += 1` without a lock delivers the same message twice inside one group. Dropping unacknowledged messages loses data, while infinitely retrying poison messages stalls the entire group forever without a DLQ.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Classification | Responsibility & Ownership |
|---|---|---|
| `PubSubSystem` | Facade | Thread-safe registry of `Topic`s; routes `publish`, `subscribe`, `consume`, `ack`, `nack` |
| `Topic` | Entity | Owns append-only `messages` log, `groups` map, and per-topic `DeadLetterQueue` |
| `Message` | Value Object | Immutable payload with `message_id`, `topic_name`, `payload`, `published_at` |
| `ConsumerGroup` | Entity | Owns independent `offset`, `members`, `in_flight` map, and a `threading.Lock` |
| `InFlightMessage` | Entity | Tracks delivered `Message`, `subscriber_id`, `deadline`, and `retries` |
| `DeadLetterQueue` | Entity | Quarantines `(Message, reason)` pairs exceeding `max_retries` |

### Concurrency & GoF patterns applied and rejected

- **Observer / Pub-Sub (Log + Pull):** Decouples publishers from subscribers completely; adding a new `audit` consumer group starts a new independent cursor over the same `Topic` without touching publishers.
- **Strategy (Delivery policy / Push vs Pull):** Configurable `ack_timeout` and `max_retries` per group; pull consumers control pace, while optional push subscriptions dispatch via bounded worker pools.
- **Concurrency model:** `Topic` protects `messages.append()` with a topic lock (`_pub_lock`); each `ConsumerGroup` holds its own `_lock` guarding `offset` advancement, `in_flight` inspection, and expired-message redelivery so Group A never contends with Group B.
- **Rejected (`Global Lock`, `Singleton`):** A single broker-wide lock serializes unrelated topics; construct `PubSubSystem` instances explicitly so concurrent tests never collide.

## 3. Worked Numerical / Trace Example

Topic `"orders"` has two groups: `"billing"` (`B1`, `B2`, `max_retries=2`, `ack_timeout=5s`) and `"audit"` (`A1`). Publisher emits `m1, m2, m3`:

| Step | Time | Actor | Operation | Offset (`billing` / `audit`) | `in_flight` / `DLQ` State |
|---|---|---|---|---|---|
| 1 | `0.0s` | Publisher | `publish("orders", "m1".."m3")` | `0` / `0` | Log `[m1, m2, m3]` |
| 2 | `0.1s` | `B1` (`billing`) | `consume("orders", "billing", "B1")` | `1` / `0` | Gets `m1`; `in_flight[m1] = (retries=0, exp=5.1s)` |
| 3 | `0.2s` | `B2` (`billing`) | `consume("orders", "billing", "B2")` | `2` / `0` | Gets `m2`; `in_flight[m2] = (retries=0, exp=5.2s)` |
| 4 | `0.3s` | `B1` (`billing`) | `ack(m1)` then `consume(...)` | `3` / `0` | `m1` removed from `in_flight`; `B1` gets `m3` |
| 5 | `0.4s` | `A1` (`audit`) | `consume(...)` x 3 | `3` / `3` | `"audit"` independently receives all `[m1, m2, m3]` |
| 6 | `5.3s` | `B2` crashes on `m2` | `consume` -> `fetch` reclaims expired in-flight entries first (`now > 5.2s`) | `3` / `3` | `retries: 0 -> 1`, `m2` redelivered; after 2 more failures (`retries == 2`), `m2` moves to **DLQ** |

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

from dataclasses import dataclass, field
import threading
import time
from typing import Any
import uuid


@dataclass(frozen=True)
class Message:
    message_id: str
    topic_name: str
    payload: Any
    published_at: float = field(default_factory=time.monotonic)


@dataclass
class InFlightMessage:
    message: Message
    subscriber_id: str
    deadline: float
    retries: int = 0


class DeadLetterQueue:
    def __init__(self) -> None:
        self._entries: list[tuple[Message, str]] = []
        self._lock = threading.Lock()

    def add(self, message: Message, reason: str) -> None:
        with self._lock:
            self._entries.append((message, reason))

    def snapshot(self) -> list[tuple[Message, str]]:
        with self._lock:
            return list(self._entries)

    def size(self) -> int:
        with self._lock:
            return len(self._entries)


class ConsumerGroup:
    def __init__(self, group_id: str, ack_timeout_sec: float = 5.0, max_retries: int = 2) -> None:
        self.group_id = group_id
        self.ack_timeout_sec = ack_timeout_sec
        self.max_retries = max_retries
        self._offset = 0
        self._members: list[str] = []
        self._in_flight: dict[str, InFlightMessage] = {}
        self._lock = threading.Lock()

    def add_member(self, subscriber_id: str) -> None:
        with self._lock:
            if subscriber_id not in self._members:
                self._members.append(subscriber_id)

    def fetch(self, messages: list[Message], subscriber_id: str, dlq: DeadLetterQueue) -> Message | None:
        with self._lock:
            if subscriber_id not in self._members:
                raise ValueError(f"Subscriber {subscriber_id} not in group {self.group_id}")
            now = time.monotonic()

            # 1. Reclaim expired in-flight messages: DLQ if exhausted, else redeliver
            expired_ids = [mid for mid, inf in self._in_flight.items() if now > inf.deadline]
            for mid in expired_ids:
                inf = self._in_flight[mid]
                if inf.retries >= self.max_retries:
                    del self._in_flight[mid]
                    dlq.add(inf.message, f"exceeded {self.max_retries} retries in {self.group_id}")
                else:
                    inf.retries += 1
                    inf.subscriber_id = subscriber_id
                    inf.deadline = now + self.ack_timeout_sec
                    return inf.message

            # 2. Deliver next sequential offset atomically
            if self._offset < len(messages):
                msg = messages[self._offset]
                self._offset += 1
                self._in_flight[msg.message_id] = InFlightMessage(
                    message=msg,
                    subscriber_id=subscriber_id,
                    deadline=now + self.ack_timeout_sec,
                )
                return msg
            return None

    def ack(self, message_id: str) -> None:
        with self._lock:
            self._in_flight.pop(message_id, None)

    def nack(self, message_id: str) -> None:
        with self._lock:
            inf = self._in_flight.get(message_id)
            if inf is not None:
                inf.deadline = 0.0  # trigger immediate redelivery on next fetch


class Topic:
    def __init__(self, name: str) -> None:
        self.name = name
        self._messages: list[Message] = []
        self._groups: dict[str, ConsumerGroup] = {}
        self.dlq = DeadLetterQueue()
        self._pub_lock = threading.Lock()
        self._group_lock = threading.Lock()

    def publish(self, payload: Any) -> Message:
        msg = Message(str(uuid.uuid4()), self.name, payload)
        with self._pub_lock:
            self._messages.append(msg)
        return msg

    def subscribe(
        self, group_id: str, subscriber_id: str, ack_timeout_sec: float = 5.0, max_retries: int = 2
    ) -> ConsumerGroup:
        with self._group_lock:
            group = self._groups.get(group_id)
            if group is None:
                group = ConsumerGroup(group_id, ack_timeout_sec, max_retries)
                self._groups[group_id] = group
        group.add_member(subscriber_id)
        return group

    def consume(self, group_id: str, subscriber_id: str) -> Message | None:
        group = self._groups.get(group_id)
        if group is None:
            raise KeyError(f"Unknown group {group_id}")
        with self._pub_lock:
            snapshot = self._messages  # append-only: indices below len() never change, so no O(n) copy
        return group.fetch(snapshot, subscriber_id, self.dlq)

    def ack(self, group_id: str, message_id: str) -> None:
        self._groups[group_id].ack(message_id)

    def nack(self, group_id: str, message_id: str) -> None:
        self._groups[group_id].nack(message_id)


class PubSubSystem:
    def __init__(self) -> None:
        self._topics: dict[str, Topic] = {}
        self._lock = threading.Lock()

    def create_topic(self, name: str) -> Topic:
        with self._lock:
            return self._topics.setdefault(name, Topic(name))

    def publish(self, topic_name: str, payload: Any) -> Message:
        return self._topics[topic_name].publish(payload)

    def subscribe(
        self, topic_name: str, group_id: str, subscriber_id: str,
        ack_timeout_sec: float = 5.0, max_retries: int = 2,
    ) -> None:
        self._topics[topic_name].subscribe(group_id, subscriber_id, ack_timeout_sec, max_retries)

    def consume(self, topic_name: str, group_id: str, subscriber_id: str) -> Message | None:
        return self._topics[topic_name].consume(group_id, subscriber_id)

    def ack(self, topic_name: str, group_id: str, message_id: str) -> None:
        self._topics[topic_name].ack(group_id, message_id)

    def nack(self, topic_name: str, group_id: str, message_id: str) -> None:
        self._topics[topic_name].nack(group_id, message_id)


if __name__ == "__main__":
    bus = PubSubSystem()
    orders = bus.create_topic("orders")

    # 1. Concurrent publishers + 5 competing consumers in one group -> zero duplicates, zero loss
    for idx in range(5):
        bus.subscribe("orders", "billing", f"B{idx}")
    bus.subscribe("orders", "audit", "A1")

    pub_ids: list[str] = []
    pub_lock = threading.Lock()

    def pub_worker(tid: int) -> None:
        for i in range(40):
            m = bus.publish("orders", f"ord-{tid}-{i}")
            with pub_lock:
                pub_ids.append(m.message_id)

    pubs = [threading.Thread(target=pub_worker, args=(t,)) for t in range(5)]
    for t in pubs:
        t.start()
    for t in pubs:
        t.join()
    assert len(pub_ids) == 200

    consumed_billing: list[str] = []
    con_lock = threading.Lock()

    def con_worker(sid: str) -> None:
        while True:
            msg = bus.consume("orders", "billing", sid)
            if msg is None:
                return
            with con_lock:
                consumed_billing.append(msg.message_id)
            bus.ack("orders", "billing", msg.message_id)

    cons = [threading.Thread(target=con_worker, args=(f"B{i}",)) for i in range(5)]
    for t in cons:
        t.start()
    for t in cons:
        t.join()
    assert len(consumed_billing) == 200 and set(consumed_billing) == set(pub_ids)

    # 2. Independent audit group receives all 200 messages too
    audit_seen = 0
    while (m := bus.consume("orders", "audit", "A1")) is not None:
        audit_seen += 1
        bus.ack("orders", "audit", m.message_id)
    assert audit_seen == 200

    # 3. Nack / timeout retries move poison message to DLQ
    dlq_topic = bus.create_topic("payments")
    bus.subscribe("payments", "pay-grp", "P1", ack_timeout_sec=0.05, max_retries=2)
    poison = bus.publish("payments", "bad-payload")
    for _ in range(3):  # initial delivery + 2 retries
        got = bus.consume("payments", "pay-grp", "P1")
        assert got is not None and got.message_id == poison.message_id
        bus.nack("payments", "pay-grp", got.message_id)
    assert bus.consume("payments", "pay-grp", "P1") is None
    assert dlq_topic.dlq.size() == 1
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Duplicate delivery inside group | Two workers charge the same order simultaneously | Unsynchronized read-then-increment on `ConsumerGroup._offset` | Guard offset read/increment + `in_flight` insertion inside `ConsumerGroup._lock` |
| Infinite poison-message loop | Same failing message blocks consumer pool forever | Unbounded redelivery without retry cap | Increment `retries` per delivery; quarantine in `DeadLetterQueue` at `max_retries` |
| Slow consumer stalls broker memory | Unbounded topic log fills RAM/disk | Slow group's lagging offset retains entire history indefinitely | Enforce retention TTL / max bytes + monitor `lag = len(messages) - group.offset` |
| Push-mode consumer overload | Downstream callback thread pool saturates on traffic burst | Broker pushes faster than consumer processes | Prefer pull (`consume`) for backpressure, or dispatch push via bounded per-group queues |
| Stale ack after redelivery | Original slow consumer acks `m2` after `B1` received the redelivery; `B1`'s processing is untracked | `ack` keys only on `message_id`, not on the delivery owner | Ack with `(message_id, delivery_attempt)` or `subscriber_id` and ignore mismatches |
| Out-of-order redelivery | Redelivered `m2` processed after `m3` | Concurrent group members continue advancing offset while `m2` is in-flight | Partition by entity key (`order_id % P`) with single active reader per partition |

What breaks first in practice: **slow-consumer retention pressure and poison-pill retries**. One stalled consumer team lagging by millions of messages retains old log segments on the broker until disk fills, so production brokers enforce strict retention limits (`7d` or max GB per partition) and isolate slow push callbacks into bounded per-subscription worker pools.

## 6. Interview Angles

**[Easy] Explain the difference between a Topic, a Consumer Group, and a Subscriber.**
A **Topic** is an append-only message stream; a **Consumer Group** is a logical application subscribing to that stream with its own independent `offset`; and **Subscribers** are individual worker instances inside a group sharing the group's workload. Every consumer group sees all messages published to the topic, while each message is delivered to only one active subscriber within each group.
**Cross-questions to expect:** How do you guarantee strict FIFO ordering across all messages of one customer? (Partition the topic and route by `hash(customer_id) % num_partitions` so one consumer reads each partition sequentially.)
**Trap:** Maintaining one shared offset on `Topic` instead of one offset per `ConsumerGroup`.

**[Medium] Compare At-Most-Once, At-Least-Once, and Exactly-Once delivery semantics.**
**At-most-once** advances the offset before processing without redelivery (fast, can lose messages on crash—fine for metrics). **At-least-once** redelivers unacknowledged/timed-out messages (zero loss, requires consumers to be idempotent via `processed_message_ids` deduplication). **Exactly-once** combines idempotent producers (sequence/dedup IDs) with atomic transactional offset commits + state writes (Kafka transactions or DB outbox + processed-ID table in one transaction).
**Cross-questions to expect:** Why can network failures always force duplicate deliveries under at-least-once? (An `ack` packet can be lost after the consumer already finished processing.)
**Trap:** Claiming "we'll just use exactly-once in the broker" without explaining why consumer side effects (DB writes/HTTP calls) must still be idempotent.

**[Hard] 40 teams subscribe at wildly different speeds, and you must evolve message schemas without breaking consumers.**
First, **isolate slow consumers**: move away from holding the whole topic in memory to segmented disk logs with hard time/size retention policies (e.g., 7 days / 100 GB), track per-group `lag` alerts, and give slow push consumers isolated bounded queues so one team's outage never backpressures fast consumers. Second, enforce **schema evolution** via a Schema Registry with **BACKWARD** (or **FULL**) compatibility: producers may only add optional fields with defaults and never delete/rename/retype required fields; breaking changes publish to a new versioned topic (`orders.v2`) with dual-write migration until all 40 consumer groups cut over.
**Cross-questions to expect:** Pull vs Push—why did Kafka choose pull while RabbitMQ pushes? (Pull gives consumers natural backpressure and batching; push gives lower idle latency.)
**Trap:** Blocking the publisher when one of 40 consumer groups falls behind.

## 7. Takeaways & Connections

- Separate **append-only `Topic` storage** from **per-`ConsumerGroup` offsets** so multiple groups read independently without duplicating data.
- Guard `offset` advancement and `in_flight` tracking inside `ConsumerGroup._lock` for duplicate-free at-least-once delivery.
- Pair ack-timeout redelivery with a capped `max_retries` threshold into a **`DeadLetterQueue`** so poison pills never stall consumers.
- Patterns & SOLID: [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Command Pattern](../../03-design-patterns/03-behavioral/command-pattern.md), [Interface Segregation](../../02-solid-principles/04-interface-segregation.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md).
- HLD counterpart: [HLD Distributed Message Queue](../../../05-hld-problems/03-hard/distributed-message-queue.md), which adds partitions, replication, and durable offsets.
- Concurrency & practice: [Producer-Consumer](../../04-concurrency/producer-consumer.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Design Notification System](../02-frequent-problems/16-design-notification-system.md), [Design Comment System](../02-frequent-problems/10-design-comment-system.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
