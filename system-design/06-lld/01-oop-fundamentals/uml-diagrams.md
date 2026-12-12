---
module: "System Design / Low-Level Design"
topic: "UML Diagrams for LLD Interviews"
subtopic: "Class, Sequence, State, and Activity diagrams with Mermaid syntax and interview usage rules"
prerequisites: ["UML-terms.md", "four-pillars.md"]
difficulty: "beginner"
tags: ["lld", "uml", "class-diagram", "sequence-diagram", "state-diagram", "activity-diagram"]
status: "unread"
---

# UML Diagrams for LLD Interviews

```mermaid
flowchart LR
    Q["Design Question"] --> S["Static Structure?"]
    Q --> D["Dynamic Behavior?"]
    S -->|"Entities, fields, contracts"| C["Class Diagram (Always in LLD)"]
    D -->|"Message order & concurrency"| SEQ["Sequence Diagram (Core API flows)"]
    D -->|"Lifecycle transitions"| ST["State Diagram (Vending / Order / Lock)"]
    D -->|"Branching workflow & parallel steps"| ACT["Activity Diagram (Complex pipelines)"]
```

This lesson shows which UML diagrams actually matter in a 45-minute LLD interview, how to read and write all four in Mermaid, and when each diagram prevents bugs before you code.

## 1. The Problem & Intuition

In an LLD round, jumping straight into code without drawing leaves the interviewer guessing how classes connect, and often forces an expensive rewrite halfway through when you discover a missing join entity or race condition. On the flip side, spending 15 minutes drawing Use Case, Component, or Deployment diagrams wastes time on artifacts that never translate into classes or methods.

Mental model: UML divides cleanly into **what the system IS** (static **Structural** view: Class Diagram) and **what the system DOES** (dynamic **Behavioral** view: Sequence, State, and Activity diagrams). In interviews, follow the **1+1(+1) rule**: always draw a **Class Diagram** first, add a **Sequence Diagram** for the critical call flow or concurrency hot path, and add a **State Diagram** (or Activity Diagram) only when an entity has non-trivial lifecycle states or branching workflows.

## 2. First-Principles Mechanics

### Class Diagram (Static Structure)

A Class Diagram shows classes/interfaces, their members, visibility, and [relationships](UML-terms.md). Each class box has three compartments: **Name** (with `<<interface>>` or `<<abstract>>` stereotypes), **Attributes**, and **Methods**.

Visibility prefixes:

| Symbol | Modifier | Meaning |
|---|---|---|
| `+` | `public` | Part of the caller-facing contract |
| `-` | `private` | Encapsulated internal state/helpers |
| `#` | `protected` | Accessible to subclasses |
| `~` | package / default | Accessible within same package/module |

### Sequence Diagram (Object Interactions Over Time)

A Sequence Diagram traces **who calls whom, in what order, and with what return value**. Key elements:
- **Lifeline**: vertical dashed line for each participating object/service.
- **Synchronous call (`->>`)**: caller blocks until the callee finishes and returns (`-->>`).
- **Asynchronous message (`-)`)**: fire-and-forget event or queue publish.
- **Control frames (`alt` / `opt` / `loop`)**: conditional branches (e.g., seat available vs already locked) and retries.

### State Diagram (Entity Lifecycle)

A State Machine Diagram models a single entity whose behavior depends on its current state (`VendingMachine`, `Order`, `Ticket`, `Elevator`):
- **States** (`IDLE`, `LOCKED`, `PAID`, `EXPIRED`) and **Initial/Final** pseudo-states (`[*]`).
- **Transitions**: `Event [Guard Condition] / Action`, for example `confirmPayment [withinTTL] / markBooked()`.
- Directly maps to the [State design pattern](../03-design-patterns/03-behavioral/state-pattern.md) when `if/else` state checks start multiplying.

### Activity Diagram (Workflow & Parallelism)

An Activity Diagram is a structured flowchart showing **control flow across steps**, including branching decisions (`if/else`) and parallel fork/join execution (e.g., charge card and reserve inventory concurrently before confirming an order).

### Interview usage matrix

| Diagram | View | Answers What Question? | Time Budget (45 min) | Best LLD Triggers |
|---|---|---|---|---|
| **Class** | Structural | What classes, contracts, and ownership exist? | 5–8 min (always) | Every LLD problem |
| **Sequence** | Behavioral | In what order do objects collaborate or lock? | 3–5 min (core path) | BookMyShow, ATM, Rate Limiter, Pub-Sub |
| **State** | Behavioral | Which transitions are legal from state $S$? | 2–3 min (if stateful) | Vending Machine, Order, Locker, Elevator |
| **Activity** | Behavioral | How does a multi-step branching workflow run? | 2–3 min (rare) | Checkout orchestration, Approval pipeline |

## 3. Worked Numerical / Trace Example

Trace a **BookMyShow seat-booking flow** where 2 users (`U1`, `U2`) race for seat `S12` with a `300 s` temporary hold:

1. **Class check:** `BookingService` depends on `SeatLockManager` (`..>`) and `PaymentGateway` (`..>`, with a concrete gateway such as `StripeGateway ..|> PaymentGateway` realizing the interface); `Show "1" *-- "1..*" ShowSeat`.
2. **Sequence trace (6 hops for `U1`, 2 hops for `U2`):**
   - `t = 0.00 s`: `U1` calls `bookSeat(S12)` $\rightarrow$ `BookingService` asks `SeatLockManager.tryLock(S12, U1, 300s)` $\rightarrow$ `Seat` transitions `AVAILABLE -> LOCKED` (TTL = `300 s`), returns `true`.
   - `t = 0.05 s`: `U2` calls `bookSeat(S12)` $\rightarrow$ `SeatLockManager.tryLock(S12, U2, 300s)` sees `LOCKED` and `now < expiry`, immediately returns `false` (`409 Conflict`).
   - `t = 12.00 s`: `U1` invokes `PaymentGateway.charge(...)` $\rightarrow$ returns `SUCCESS` $\rightarrow$ `ShowSeat` transitions `LOCKED -> BOOKED` and lock is converted to permanent booking.
3. **What the diagrams caught before coding:** Without drawing the Sequence + State diagrams, candidates often put `PaymentGateway.charge()` *before* `SeatLockManager.tryLock()`, which charges both `U1` and `U2` for the same seat `S12` before checking availability!

## 4. Minimal Code / Config / Execution Pattern

### Mermaid Templates for All 4 Diagrams

**1. Class Diagram:**

```mermaid
classDiagram
    class BookingService {
        -lockManager SeatLockManager
        -gateway PaymentGateway
        +bookSeat(userId, seatId) Booking
    }
    class ShowSeat {
        -seatId String
        -status SeatStatus
        +lock() bool
        +confirm() void
    }
    class PaymentGateway {
        <<interface>>
        +charge(userId, amount) bool
    }
    class SeatLockManager {
        +tryLock(seatId, userId, ttlSeconds) bool
    }
    BookingService --> ShowSeat : "updates"
    BookingService ..> PaymentGateway : "uses"
    BookingService ..> SeatLockManager : "uses"
```

**2. Sequence Diagram (with `alt` branch for lock contention):**

```mermaid
sequenceDiagram
    participant U1 as "User 1"
    participant BS as "BookingService"
    participant LM as "SeatLockManager"
    participant PG as "PaymentGateway"

    U1->>BS: "bookSeat(S12)"
    BS->>LM: "tryLock(S12, U1, 300s)"
    alt "Lock acquired"
        LM-->>BS: "true"
        BS->>PG: "charge(U1, amount)"
        PG-->>BS: "SUCCESS"
        BS-->>U1: "Booking Confirmed"
    else "Already locked"
        LM-->>BS: "false"
        BS-->>U1: "409 Seat Unavailable"
    end
```

**3. State Diagram (`stateDiagram-v2`):**

```mermaid
stateDiagram-v2
    [*] --> AVAILABLE
    AVAILABLE --> LOCKED : "selectSeat / start 300s TTL"
    LOCKED --> BOOKED : "paymentSuccess"
    LOCKED --> AVAILABLE : "timeout [ttlExpired] or cancel"
    BOOKED --> [*]
```

**4. Activity Diagram (`flowchart TD`):**

```mermaid
flowchart TD
    A["Start Checkout"] --> B{"Seat Lock Valid?"}
    B -->|"No (Expired)"| C["Release & Return Error"]
    B -->|"Yes"| D["Charge Payment Gateway"]
    D -->|"Success"| E["Mark Seat BOOKED"]
    D -->|"Failure"| F["Release Lock & Notify User"]
```

### Mapping the State Diagram to Python Code

```python
from __future__ import annotations

from enum import Enum, auto


class SeatState(Enum):
    AVAILABLE = auto()
    LOCKED = auto()
    BOOKED = auto()


class ShowSeat:
    def __init__(self, seat_id: str) -> None:
        self.seat_id = seat_id
        self.state = SeatState.AVAILABLE
        self.locked_by: str | None = None

    def lock(self, user_id: str) -> bool:
        if self.state != SeatState.AVAILABLE:
            return False
        self.state = SeatState.LOCKED
        self.locked_by = user_id
        return True

    def confirm(self, user_id: str) -> None:
        if self.state != SeatState.LOCKED or self.locked_by != user_id:
            raise IllegalStateError("Seat not locked by user")
        self.state = SeatState.BOOKED

    def release(self) -> None:
        if self.state == SeatState.LOCKED:
            self.state = SeatState.AVAILABLE
            self.locked_by = None


class IllegalStateError(RuntimeError):
    pass


if __name__ == "__main__":
    seat = ShowSeat("S12")
    assert seat.lock("U1") is True
    assert seat.lock("U2") is False
    seat.confirm("U1")
    assert seat.state == SeatState.BOOKED
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Diagramming before clarifying | Boxes miss key constraints (concurrency, TTL, pricing rules) | Skipped requirements gathering | Spend 5 min clarifying scope before drawing |
| Getter/setter noise | Class boxes overflow with 20 trivial methods | Treating UML as literal source code | Show only domain behavior and key state fields |
| Missing `alt` / failure path | Sequence diagram only shows happy path | Ignored lock failures, timeouts, or retries | Always include failure/timeout branches on critical flows |
| Wrong diagram for the job | Using Activity Diagram to model class ownership | Confused static structure with dynamic flow | Class = structure; Sequence = interactions; State = lifecycle |
| Payment lands after lock expiry | Customer charged, seat already sold to someone else | Lock TTL (300 s) shorter than a slow gateway call | Re-check lock ownership in `confirm()`; refund on `IllegalStateError` |
| Stale documentation | Production code diverges from Wiki UML in weeks | Manual diagram images never updated in PRs | Store Mermaid diagrams in markdown alongside code in Git |

What breaks first in practice: **ignoring the failure and concurrency paths in dynamic diagrams**. Happy-path class boxes look clean on a whiteboard, yet double-booking, zombie locks, and out-of-order callbacks happen between steps 2 and 3 of a Sequence Diagram, so drawing the `alt` block early catches them immediately.

## 6. Interview Angles

**[Easy] Which UML diagrams do you actually draw in a 45-minute LLD interview, and in what order?**
Start with a **Class Diagram** (5–8 minutes) after clarifying requirements to align on core entities, interfaces, and ownership (`*--`, `o--`, `..|>`; see [UML-terms.md](UML-terms.md)). Follow with a **Sequence Diagram** (3–5 minutes) for the trickiest interaction, especially if concurrency or external gateways are involved. Add a **State Diagram** only when an entity has rich lifecycle transitions (e.g., Vending Machine, Order, Elevator).
**Cross-questions:** Why skip Use Case and Deployment diagrams in LLD? (Use Case adds little over bullet requirements; Deployment belongs in HLD.)
**Trap:** Writing code immediately after listing nouns without validating relationships and call ordering visually.

**[Medium] When is a State Diagram more useful than a Sequence Diagram?**
Use a **State Diagram** when correctness depends on *which transitions are legal given an entity's current state* (e.g., an `Order` cannot go from `CANCELLED` to `SHIPPED`, or a `VendingMachine` behaves differently in `NO_COIN` vs `HAS_COIN`). Use a **Sequence Diagram** when correctness depends on *call ordering and synchronization across multiple objects* (e.g., locking a seat before charging a card).
**Cross-questions:** Which GoF pattern implements a State Diagram cleanly? How do guard conditions appear in code?
**Trap:** Cramming 10 state transitions into `if/elif` chains inside a single service method instead of keeping transition rules cohesive.

**[Hard] How do you use a Sequence Diagram to expose a race condition in a seat-booking or inventory LLD?**
Draw two concurrent actors (`User 1` and `User 2`) hitting `BookingService` with interleaved lifelines. If the diagram shows `checkAvailability()` returning `true` to both callers before `reserve()` runs (check-then-act), the diagram visually exposes the TOCTOU (time-of-check to time-of-use) race. Fix it in the diagram by merging check-and-lock into one atomic `tryLock(seatId, userId, ttl)` step with an `alt` failure return.
**Cross-questions:** What happens if the payment succeeds 1 second *after* the 300 s lock expires? How does your State Diagram handle `LOCKED -> AVAILABLE` vs `BOOKED`?
**Trap:** Assuming a `synchronized` read method followed by a separate `synchronized` write method is atomic.

## 7. Takeaways & Connections

- Always pair **static structure** (Class Diagram) with **dynamic proof** (Sequence Diagram for critical flows, State Diagram for stateful entities).
- Keep Class Diagrams clean: show domain methods, key fields, stereotypes (`<<interface>>`), and multiplicities; omit getters/setters.
- Draw `alt` branches and failure transitions; happy-path-only diagrams hide concurrency and timeout bugs.
- Foundations: [UML-terms.md](UML-terms.md), [four-pillars.md](four-pillars.md). Methodology: [Relationships and UML](../00-methodology/03-relationships-and-uml.md), [Interview Playbook](../00-methodology/07-interview-playbook.md).
- Applied in: [State Pattern](../03-design-patterns/03-behavioral/state-pattern.md), [Vending Machine](../06-problems/01-core-problems/04-design-vending-machine.md), [BookMyShow](../06-problems/02-frequent-problems/06-design-bookmyshow.md).
