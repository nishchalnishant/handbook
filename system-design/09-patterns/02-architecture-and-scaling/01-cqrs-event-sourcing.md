---
module: "System Design / Patterns"
topic: "CQRS + Event Sourcing"
subtopic: "Command/query split, append-only event store, snapshots, projections and lag"
prerequisites: ["../01-data-consistency/01-outbox-pattern.md"]
difficulty: "advanced"
tags: ["cqrs", "event-sourcing", "projections", "snapshots", "eventual-consistency"]
status: "unread"
---

# CQRS + Event Sourcing

```mermaid
flowchart LR
    U["Client"] -->|"Command (PlaceOrder)"| CH["Command Handler"]
    CH -->|"append events"| ES["Event Store (PostgreSQL)"]
    ES -->|"publish (outbox / CDC)"| PJ["Projector"]
    PJ -->|"update"| RM["Read Model (Elasticsearch / Redis)"]
    U -->|"Query (GetOrderHistory)"| QH["Query Handler"]
    QH --> RM
```

## 1. The Problem & Intuition

The [outbox pattern](../01-data-consistency/01-outbox-pattern.md) gives you a reliable stream of committed changes; CQRS and event sourcing are what you build on the receiving end of that stream, and what you pay for it in consistency.

Consider a Twitter-like system. Writes are about 5,000 per second and need strict validation (spam, length limits, invariants). Reads are about 500,000 per second and need to be blindingly fast, usually served from pre-joined, denormalized shapes. One normalized database tuned for transactional integrity makes reads slow and expensive; one tuned for reads makes validation awkward. A single model trying to be perfect for both is perfect for neither.

**CQRS** (Command Query Responsibility Segregation) splits the model. The command side validates and records changes in a strict store; the query side serves denormalized views built from those changes. A government office is the analogy: registering a car goes through a slow, rule-heavy counter; asking about parking rules goes to a kiosk with pre-printed brochures. When the counter changes a file it sends a memo (an event) so the kiosk can reprint.

**Event Sourcing** attacks a different problem. A fraud investigator sees balance 0 but cannot tell how it got there, because a normal table keeps only current state and each update destroys the previous value. Event sourcing stores the facts instead: `AccountCreated`, `Deposited(100)`, `BoughtTV(100)`. Current state is a fold over the log, like replaying chess moves to reconstruct the board at move 20. If a bug mispriced TVs at USD 50, fix the code and replay history to obtain the correct state.

They are independent patterns but combine well: the append-only log is the natural source of the events that feed query-side projections.

## 2. First-Principles Mechanics

### 2.1 CQRS

- **Command side:** validates a command against the aggregate's invariants and persists the result. Strong consistency within one aggregate.
- **Query side:** one or more **read models** (projections) shaped per query: Elasticsearch for search, Redis for hot lookups, a wide denormalized SQL table for dashboards.
- **Synchronization:** the command side emits events that projectors consume. Reliable emission uses the [outbox pattern](../01-data-consistency/01-outbox-pattern.md) or [change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md). The read side is therefore **eventually consistent**.

CQRS does not require event sourcing: the command side can be an ordinary relational database.

### 2.2 Event sourcing

- **Aggregate:** a consistency boundary (an Order). Commands produce events; `apply(event)` mutates in-memory state.
- **Event store:** append-only, keyed by `(aggregate_id, sequence_num)`. The primary key doubles as **optimistic concurrency control**: two writers appending sequence 8 to the same aggregate collide and one retries.
- **Rehydration:** load events, fold with `apply`.
- **Snapshots:** persisting state every N events bounds replay cost. Load the latest snapshot plus the tail.
- **Schema evolution:** events are immutable and live forever, so use versioned event types and upcasters that translate old shapes on read.
- **Privacy:** immutability conflicts with deletion rights; encrypt personal data per subject and delete the key ("crypto-shredding").

### 2.3 Trade-offs

| Feature | CRUD database | CQRS + Event Sourcing |
|---|---|---|
| Current data | Read the row | Query a read model, or replay events |
| Audit trail | Built manually | Inherent: every change recorded |
| Time travel | Impossible without extra tables | Replay up to any timestamp |
| Storage | Small | Large; nothing is deleted |
| New read views | Migration of existing data | Replay history into a new projection |
| Complexity | Low | High: projections, lag, upcasting, replays |
| Read-after-write | Immediate | Needs explicit handling |

## 3. Worked Numerical / Trace Example

### 3.1 Projection lag trace

User places order O-9 at t = 0 on the command side.

| Time | Event |
|---|---|
| t = 0 ms | Command validated, `OrderPlaced` appended at seq 1; transaction commits (event and outbox row) |
| t = 20 ms | Relay/CDC publishes the event to the broker |
| t = 60 ms | Projector consumes it and upserts the order summary into Elasticsearch |
| t = 60 ms to 1,060 ms | Document is not searchable until the next index refresh (default refresh interval 1 s) |
| t <= 1,060 ms | Query side reflects the order |

A query at t = 500 ms returns no order: **read-your-writes violation**. Mitigations: return the new aggregate version in the command response and have the query side wait or fall back to the write side until its projection reaches that version; or read the user's own recent writes from the command store.

### 3.1b Concurrent writers: optimistic concurrency with a conflict injected

Order O-9 is at sequence 3 (`Placed`, `Paid`, `ItemAdded`). Two commands load it at the same time.

| Step | Writer A (`ShipOrder`) | Writer B (`CancelOrder`) |
|---|---|---|
| 1 | Loads events 1..3, expected next seq = 4 | Loads events 1..3, expected next seq = 4 |
| 2 | Validates (paid, not shipped), raises `OrderShipped` | Validates (paid, not shipped), raises `OrderCancelled` |
| 3 | `INSERT (O-9, 4, OrderShipped)` succeeds | `INSERT (O-9, 4, OrderCancelled)` fails: primary key violation |
| 4 | Returns | Reloads events 1..4, re-validates: order already shipped, rejects the cancel |

No lock was held between load and append. The primary key made the loser retry against fresh state, and the second validation produced the correct business outcome (reject the cancel, offer a return instead).

### 3.2 Lag under sustained overload

Events arrive at 5,000/s, the projector handles 4,000/s. The backlog grows 1,000 events/s, so after 60 s it is 60,000 events. The time to clear it at the projector's rate is 60,000 / 4,000 = 15 s of read-model staleness, and it keeps growing until capacity is added (more partitions or faster upserts). Alert on **lag in seconds** (event timestamp versus projected timestamp), not just queue depth.

### 3.3 Storage and snapshots

At 5,000 events/s and about 300 B per event: 1.5 MB/s x 86,400 s = about 129.6 GB/day, or about 47.3 TB/year (129.6 GB x 365). Plan partitioning and archival of cold aggregates.

Replay cost: if applying an event takes 20 microseconds, rehydrating an order with 10,000 events costs 200 ms. With a snapshot every 50 events, at most 49 events are replayed, about 1 ms.

## 4. Minimal Code / Config / Execution Pattern

Event store with optimistic concurrency:

```sql
CREATE TABLE event_store (
    aggregate_id  VARCHAR(64)  NOT NULL,       -- the Order ID
    sequence_num  BIGINT       NOT NULL,       -- 1, 2, 3 ...
    event_type    VARCHAR(100) NOT NULL,       -- 'OrderPlaced', 'ItemShipped'
    event_data    JSONB        NOT NULL,
    occurred_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    PRIMARY KEY (aggregate_id, sequence_num)   -- duplicate seq = concurrent writer, retry
);

CREATE TABLE snapshot (
    aggregate_id  VARCHAR(64) PRIMARY KEY,
    sequence_num  BIGINT      NOT NULL,
    state         JSONB       NOT NULL
);
```

Aggregate (Java):

```java
public class Order {
    private String status;
    private List<DomainEvent> pendingEvents = new ArrayList<>();

    // COMMAND: validate, then raise an event (no direct state write)
    public void placeOrder(String userId) {
        if (this.status != null) throw new IllegalStateException("Order already exists");
        raiseEvent(new OrderPlacedEvent(userId));
    }

    private void raiseEvent(DomainEvent event) {
        apply(event);                 // 1. update in-memory state
        pendingEvents.add(event);     // 2. queue for append to the Event Store
    }

    // APPLY: state transition from event (must be pure, no validation)
    private void apply(DomainEvent event) {
        if (event instanceof OrderPlacedEvent) {
            this.status = "PENDING";
        }
    }
}
```

Rehydration with snapshot and an idempotent projector (Python):

```python
def load(aggregate_id, store):
    snap = store.latest_snapshot(aggregate_id)          # (seq, state) or None
    state, seq = (snap.state, snap.seq) if snap else ({}, 0)
    for ev in store.events_after(aggregate_id, seq):
        state = apply(state, ev)
        seq = ev.seq
    return state, seq

def apply(state, ev):
    if ev.type == "OrderPlaced":
        return {**state, "status": "PENDING"}
    if ev.type == "OrderShipped":
        return {**state, "status": "SHIPPED"}
    return state

def project(ev, read_model):
    # idempotent: skip events at or below the stored version
    if read_model.version(ev.aggregate_id) >= ev.seq:
        return
    read_model.upsert(ev.aggregate_id, apply(read_model.get(ev.aggregate_id) or {}, ev), ev.seq)
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Stale reads | User does not see their own write | Projection lag | Version token, read-your-writes routing, UI optimism |
| Projector backlog | Lag grows without bound | Consumer slower than producer | Scale partitions, batch upserts, alert on lag seconds |
| Duplicate event delivery | Counts double in read model | At-least-once delivery | Idempotent projector with per-aggregate version |
| Slow rehydration | Command latency grows with aggregate age | Long event streams | Snapshots every N events; shorter aggregates |
| Breaking event schema | Replay fails on old events | Mutable event definitions | Versioned events and upcasters |
| Poison event | Projector stuck | Bad payload or bug | Dead letter queue, skip-and-alert, fix-and-replay |
| Replay storms | Rebuilding a projection starves production | Unthrottled full replay | Rate-limit replay, build side-by-side then cut over |
| Overuse | Simple CRUD service takes months to build | Pattern adopted without need | Apply per bounded context only where audit or scale demand it |

**What breaks first in practice:** the read side's staleness and the operational cost of replays and schema evolution, not the write path. Teams underestimate how many UX flows assume read-after-write, and how painful it is to upcast three years of events.

## 6. Interview Angles

**[Easy] Explain CQRS and when you would use it.**
CQRS separates the write model from the read model. Use it when read and write needs diverge sharply, for example reads 100x writes, or reads need denormalized or search-friendly shapes while writes need strict invariants. The write database stays normalized (PostgreSQL) and read models (Elasticsearch, Redis) are fed by events. The cost is eventual consistency between them.

**Cross-questions to expect:** Do you need event sourcing for CQRS? How do you keep read models in sync reliably? How do you handle read-your-writes?
**Trap:** Applying CQRS to a simple CRUD service. It adds moving parts without a payoff.

**[Medium] What does event sourcing give you over storing current state?**
A complete audit trail, time travel (state as of any moment), and the ability to build new read models by replaying history. The costs are larger storage, harder queries on current state (hence projections), event schema evolution, and a steep learning curve.

**Cross-questions to expect:** How do you bound replay time? How do you handle GDPR deletion? How do you correct a wrong past event?
**Trap:** Editing or deleting past events. They are facts; issue a compensating event instead.

**[Hard] Your projection is 15 seconds behind during peak and users complain. Diagnose and fix.**
Measure arrival rate versus projector throughput (here 5,000/s vs 4,000/s means the backlog grows 1,000/s). Fix throughput: increase partitions and consumers keyed by aggregate id to preserve order, batch upserts, tune index refresh intervals. For UX, return the aggregate version from commands and have reads wait briefly or read from the command side for the user's own data. Add alerts on lag in seconds. Finally, check idempotency so retries and replays do not corrupt the model.

**Cross-questions to expect:** How do you preserve ordering across partitions? How do you rebuild the projection with zero downtime? What if the event store itself is the bottleneck?
**Trap:** Scaling consumers beyond the partition count, or partitioning by a key that breaks per-aggregate ordering.

## 7. Takeaways & Connections

- CQRS splits write and read models; event sourcing stores facts instead of current state. They are separate but complementary.
- The read side is eventually consistent; measure projection lag in seconds and design read-your-writes explicitly.
- Snapshots bound replay cost; versioned events and upcasters keep history readable.
- Feed projections reliably with the [outbox](../01-data-consistency/01-outbox-pattern.md) or [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md); make projectors idempotent ([retry and idempotency](03-retry-and-idempotency.md)).
- Event-sourced aggregates are the natural place to emit saga events; message-broker mechanics are in [message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), and partitioning for per-aggregate order is in [sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md).
- Related: [Saga](../01-data-consistency/03-saga-pattern.md), [Two-phase commit](../01-data-consistency/02-two-phase-commit.md).
- Applied in: [E-Commerce Platform](../../05-hld-problems/02-medium/e-commerce-platform.md).
