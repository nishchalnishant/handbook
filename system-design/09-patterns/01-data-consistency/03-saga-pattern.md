---
module: "System Design / Patterns"
topic: "Saga Pattern"
subtopic: "Local transactions with compensations, choreography vs orchestration, idempotent steps, failed compensations and DLQ"
prerequisites: ["02-two-phase-commit.md", "01-outbox-pattern.md"]
difficulty: "intermediate"
tags: ["saga", "distributed-transactions", "compensation", "orchestration", "choreography", "eventual-consistency"]
status: "unread"
---

# Saga Pattern

```mermaid
flowchart LR
    O["Order Service (create PENDING)"] -->|"OrderCreated"| I["Inventory Service (reserve stock)"]
    I -->|"StockReserved"| P["Payment Service (charge card)"]
    P -->|"PaymentCompleted"| C["Order Service (CONFIRMED)"]
    P -.->|"PaymentFailed"| R["Inventory Service (release stock)"]
    R -.->|"StockReleased"| F["Order Service (FAILED)"]
```

## 1. The Problem & Intuition

An order touches three services, each with its own database. Order saves the order as `PENDING`, Inventory reserves the item, and Payment tries to charge the card, which is declined. Inventory is now holding stock that will never be sold, and there is no global `ROLLBACK` because the three databases do not share a transaction. Using [two-phase commit](02-two-phase-commit.md) would let you roll back atomically, but it holds locks in every service while all of them wait on the slowest one, and one slow participant stalls the platform.

A **saga** takes the opposite stance. Let each service commit its own local transaction immediately and release its locks. If a later step fails, run new forward-moving **compensating transactions** that semantically undo the earlier steps. The vacation analogy fits: you book a flight, then a hotel, then a car. When no cars are left you cannot "rollback" the real world; you cancel the hotel (maybe with a fee) and then the flight. Cancellation is a new action, not an erasure.

The price is that sagas give up isolation. Between steps, other readers can see the intermediate state (stock reserved, order still pending). Sagas embrace eventual consistency, and designing around those visible intermediate states is the real work.

## 2. First-Principles Mechanics

### 2.1 Local transactions and compensations

A saga is a sequence of local transactions T1..Tn, each paired with a compensation C1..Cn-1 that semantically undoes it. If Tk fails, the saga executes Ck-1, ..., C1 in reverse order. Three properties are required:

- **Compensations cannot fail permanently**, so they must be retryable and idempotent. A refund is retried until it succeeds or a human intervenes.
- **Every step must be idempotent**, since orchestrators and message brokers deliver at-least-once. `reserve(order_id)` must be a no-op the second time (see [retry and idempotency](../02-architecture-and-scaling/03-retry-and-idempotency.md)).
- **Step ordering matters.** Put the step most likely to fail, or hardest to compensate, first or last as appropriate. A "pivot" transaction is the point of no return (card charged); steps before it need compensations, steps after it must be retried until they succeed.

Steps that cannot be compensated (sending an email, shipping a parcel) go last, after the pivot.

### 2.2 Choreography

There is no central controller. Each service listens for events and reacts, publishing its own. Order publishes `OrderCreated`; Inventory reserves stock and publishes `StockReserved`; Payment charges and publishes `PaymentCompleted`; Order marks `CONFIRMED`. On `PaymentFailed`, Inventory listens and publishes `StockReleased`, and Order marks the order `FAILED`.

Pros: no single point of failure, loose coupling, no central infrastructure. Cons: the flow is scattered across services and is hard to visualize; debugging means correlating logs across five services; cyclic event dependencies creep in as the flow grows. Best for linear flows of roughly 2 to 4 steps.

### 2.3 Orchestration

A central **orchestrator** owns the saga's state machine. It issues commands (`reserve_inventory`, `charge_payment`, `confirm_order`, `send_notification`), persists which step it is on, and on failure at step N runs the compensations for steps N-1 down to 1. The conductor analogy applies: one place shows the whole business process.

Pros: explicit flow, easy debugging, easy to add parallel branches and timeouts. Cons: extra component that must itself be durable and highly available (persist state; run multiple instances with leader or row-level claim), and tighter coupling since the orchestrator knows every participant. Best for 5+ steps, branches, or complex rollback.

| Aspect | Choreography | Orchestration |
|---|---|---|
| Control flow | Distributed in event handlers | One state machine |
| Coupling | Loose, by event contracts | Orchestrator knows all participants |
| Observability | Hard; needs tracing | Easy; state table is the truth |
| SPOF | None | Orchestrator (mitigated by persistence plus HA) |
| Use when | 2 to 4 linear steps | 5+ steps, parallelism, complex compensation |

```mermaid
sequenceDiagram
    participant O as "Orchestrator"
    participant I as "Inventory"
    participant P as "Payment"
    O->>I: "reserve(O-1001)"
    I-->>O: "reserved"
    O->>P: "charge(O-1001)"
    P-->>O: "DECLINED"
    O->>I: "release(O-1001) (compensation)"
    I-->>O: "released"
    O->>O: "mark order FAILED"
```

### 2.4 Reliable messaging and isolation anomalies

Each step must update its database and emit its event atomically, otherwise a crash between the two strands the saga. That is exactly what the [outbox pattern](01-outbox-pattern.md) provides, optionally relayed by [change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md).

Because there is no isolation, sagas suffer lost updates, dirty reads, and non-repeatable reads on intermediate state. Standard countermeasures: a **semantic lock** (an `order.status = PENDING` flag that other transactions respect), **commutative updates** (increment/decrement instead of overwrite), **pessimistic ordering** (do the risky step early), and **reread value** (verify the data is unchanged before overwriting).

## 3. Worked Numerical / Trace Example

### 3.1 Order saga with a declined card (orchestrated)

Order O-1001: 2 units of SKU-7, total USD 80. Initial state: Inventory `available = 10, reserved = 0`.

| Step | Action | Result | Order status | Inventory (avail / reserved) |
|---|---|---|---|---|
| T1 | Order: insert order | commit | PENDING | 10 / 0 |
| T2 | Inventory: reserve 2 (key `O-1001`) | commit | PENDING | 8 / 2 |
| T3 | Payment: charge USD 80 (key `O-1001`) | **DECLINED** (insufficient funds) | PENDING | 8 / 2 |
| C2 | Inventory: release reservation `O-1001` | commit | PENDING | 10 / 0 |
| C1 | Order: mark FAILED, reason `PAYMENT_DECLINED` | commit | FAILED | 10 / 0 |

Between T2 and C2, a concurrent shopper sees only 8 units available. That is the visible intermediate state, bounded by a few hundred milliseconds. If the orchestrator crashes after T2, it restarts from its persisted `step = RESERVED` row and re-issues T3; the idempotency key `O-1001` makes a duplicate reserve or charge a no-op.

### 3.2 Compensation retry schedule

A refund API is down. Retry with backoff: attempt 1 immediate, attempt 2 after 30 s, attempt 3 after 2 min, growing to attempt 7 after 24 h. If the compensation is still failing after 48 h, move it to a **dead letter queue (DLQ)** and page a human, who may refund through the bank portal manually. Compensations must never be silently dropped.

### 3.3 Why availability behaves differently from 2PC

Four services at 99.9% are all reachable at one instant with probability 0.999^4 = 0.996. 2PC needs exactly that instant, with locks held while it waits. A saga needs each service only for its own short local transaction, and a step that finds its service down is simply retried later, so the cost of an outage is delay on that saga rather than locks frozen across all four databases.

## 4. Minimal Code / Config / Execution Pattern

Saga state table (orchestrator persistence):

```sql
CREATE TABLE saga_instance (
    saga_id      UUID PRIMARY KEY,
    saga_type    VARCHAR(50)  NOT NULL,           -- 'ORDER'
    current_step VARCHAR(50)  NOT NULL,           -- 'RESERVED', 'CHARGED', ...
    status       VARCHAR(20)  NOT NULL,           -- RUNNING | COMPENSATING | DONE | FAILED
    payload      JSONB        NOT NULL,
    updated_at   TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_saga_running ON saga_instance (status, updated_at)
    WHERE status IN ('RUNNING', 'COMPENSATING');   -- recovery scan
```

Orchestrator state machine (Python). Each transition is persisted before the next call, so a restarted orchestrator resumes from `state`; steps and compensations are idempotent on `saga_id`:

```python
class BusinessRejection(Exception):
    pass


STEPS = [
    ("reserve_inventory", "release_inventory"),
    ("charge_payment",    "refund_payment"),
    ("confirm_order",     None),
]


def run_saga(saga, call, save, max_comp_attempts=7):
    """saga: dict with saga_id, next_step (index), state; save() persists it.

    state moves RUNNING -> DONE, or RUNNING -> COMPENSATING -> FAILED.
    """
    while saga["state"] == "RUNNING" and saga["next_step"] < len(STEPS):
        action, _ = STEPS[saga["next_step"]]
        try:
            call(action, saga["saga_id"])          # idempotent on saga_id
        except BusinessRejection:
            saga["state"] = "COMPENSATING"
            save(saga)
            break
        saga["next_step"] += 1
        save(saga)                                 # persisted before the next call
    if saga["state"] == "RUNNING":
        saga["state"] = "DONE"
        save(saga)
        return saga["state"]

    # compensate completed steps in reverse order; never give up silently
    for idx in range(saga["next_step"] - 1, -1, -1):
        comp = STEPS[idx][1]
        if comp is None:
            continue
        for attempt in range(max_comp_attempts):
            try:
                call(comp, saga["saga_id"])
                break
            except ConnectionError:
                continue                           # real code: backoff, then DLQ + page
        else:
            raise RuntimeError(f"compensation {comp} exhausted retries: DLQ and page a human")
    saga["state"] = "FAILED"
    save(saga)
    return saga["state"]


# decline at step 2: expect release_inventory, no refund (nothing was charged)
log = []
def fake_call(action, saga_id):
    log.append(action)
    if action == "charge_payment":
        raise BusinessRejection()

result = run_saga({"saga_id": "O-1001", "next_step": 0, "state": "RUNNING"},
                  fake_call, lambda s: None)
assert result == "FAILED"
assert log == ["reserve_inventory", "charge_payment", "release_inventory"]
```

Idempotent step example (Java):

```java
public void reserve(String orderId) {
    if (alreadyReserved(orderId)) return; // safe on redelivery
    doReserve(orderId);
}
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Duplicate step execution | Double charge or double reservation | At-least-once delivery, non-idempotent step | Idempotency key per saga step; dedupe table |
| Compensation fails | Stock stuck reserved, refund never issued | Downstream down; bug in compensation | Retry with backoff, DLQ after 48 h, alert and manual runbook |
| Lost event | Saga hangs mid-flow | Crash between DB commit and publish | Outbox plus relay or CDC |
| Dirty reads | Customer sees "reserved" stock or a PENDING order that later fails | No isolation | Semantic locks, status flags, UI that shows "processing" |
| Orchestrator crash | Sagas stuck RUNNING | State only in memory | Persist state; recovery job scans RUNNING rows |
| Cyclic choreography | Event ping-pong, impossible to reason about | Too many services reacting to each other | Switch to orchestration |
| Uncompensatable step done early | Email/shipment sent, then saga aborted | Poor step ordering | Put irreversible steps after the pivot |

**What breaks first in practice:** compensations, not forward steps. Teams test the happy path and discover that "release inventory" is not idempotent, or that a refund must be reversed with a different API when the charge has already settled. Design and test compensations as first-class features, with fault injection on every step.

## 6. Interview Angles

**[Easy] Why use a saga instead of two-phase commit?**
2PC freezes every participant's locks until all are ready, so one slow service stalls the system and the coordinator is a blocking dependency. A saga commits local transactions quickly and undoes earlier work with compensating transactions if a later step fails. It trades immediate consistency for availability and throughput.

**Cross-questions to expect:** What isolation do you lose? What if the compensation is impossible? How is a saga different from a long-running transaction?
**Trap:** Describing compensation as a database rollback. It is a new forward transaction (a refund, not an erased charge).

**[Medium] What if a compensating transaction fails?**
Compensations must be idempotent and retryable. Retry with exponential backoff and jitter; log every attempt; after a bounded window (say 48 h) route to a DLQ and page a human. Never drop it, never assume it succeeded. Design so compensations are always possible, for example refunds rather than "un-sends".

**Cross-questions to expect:** How do you keep a customer from re-buying the reserved item meanwhile? What is a pivot transaction? How do you test this?
**Trap:** Saying "the saga fails, so we stop". A half-compensated saga leaves money or inventory in limbo.

**[Hard] Choreography or orchestration for a 6-step checkout with a parallel fraud check and shipping quote?**
Orchestration. The flow has branching, timeouts and a non-trivial compensation order, which in choreography would be implicit in several services' event handlers and nearly impossible to reason about or monitor. The orchestrator persists the state machine, supplies a single place to see stuck sagas, and runs compensations deterministically. Mitigate its SPOF by persisting state and running multiple stateless workers claiming rows with `SELECT ... FOR UPDATE SKIP LOCKED`. Use choreography only for short linear flows.

**Cross-questions to expect:** How do you version a running saga when the definition changes? How do you atomically emit commands? How do you handle timeouts as a step?
**Trap:** Treating the orchestrator as a distributed lock holder. It must not hold locks across steps, or you rebuilt 2PC.

## 7. Takeaways & Connections

- A saga is a chain of local transactions plus compensations; it trades isolation for availability.
- Every step and every compensation must be idempotent and retryable; irreversible steps go after the pivot.
- Choreography suits short linear flows; orchestration suits anything with branching or complex rollback.
- Use the [outbox](01-outbox-pattern.md) (and [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md)) so each step's state change and event are atomic.
- Compare with [two-phase commit](02-two-phase-commit.md); pair with [retry and idempotency](../02-architecture-and-scaling/03-retry-and-idempotency.md) and [bulkheads](../02-architecture-and-scaling/02-bulkhead-pattern.md).
- Related: [CQRS and event sourcing](../02-architecture-and-scaling/01-cqrs-event-sourcing.md) for event-driven read models over saga events.
- Applied in: [Booking System](../../05-hld-problems/01-easy/booking-system.md), [E-Commerce Platform](../../05-hld-problems/02-medium/e-commerce-platform.md), [Hotel Booking](../../05-hld-problems/03-hard/hotel-booking.md), [Payment System](../../05-hld-problems/03-hard/payment-system.md), [Ticketmaster seat booking](../../05-hld-problems/03-hard/ticketmaster-seat-booking.md).
