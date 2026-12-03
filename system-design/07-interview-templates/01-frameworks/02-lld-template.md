---
module: "System Design / Interview Templates"
topic: "LLD Interview Framework (45-60 min)"
subtopic: "Scope, entities, public API, class model, patterns, core code, concurrency, edge cases"
prerequisites: ["01-hld-template.md"]
difficulty: "intermediate"
tags: ["system-design", "interview-templates", "lld", "object-oriented-design", "java", "design-patterns"]
status: "unread"
---

# LLD Interview Framework (45-60 min)

```mermaid
flowchart LR
    A["Scope (0-6)"] --> B["Entities (6-12)"]
    B --> C["Public API (12-18)"]
    C --> D["Class model + patterns (18-24)"]
    D --> E["Code the core flow (24-44)"]
    E --> F["Concurrency + extension (44-50)"]
    F --> G["Edge cases + tests (50-55)"]
```

## 1. The Problem & Intuition

High-level design asks how to build a city: databases, load balancers, servers. Low-level design asks how to build the plumbing inside one house: classes, methods, fields. The prompt is just as short ("Design a Parking Lot"), but the failure modes are different. Candidates either start typing `class ParkingLot { ... }` immediately and discover at minute 30 that pricing rules were never agreed, or they draw boxes for 40 minutes and never produce a line of compiling code. The first reads as junior; the second reads as a fail.

The interviewer is grading four things: can you turn a real-world object into clean code; do you know patterns well enough to replace a sprawling `if/else` with something that survives a new requirement tomorrow; is the code readable; and what happens when two threads try to take the same spot in the same millisecond. A strong answer agrees on the blueprint in the first quarter of the session, then spends the largest block writing real, compilable Java for the one core flow, narrating as it goes.

**Hard rule:** be typing real code by about minute 25. Design-only for 40 minutes reads as a fail. Equally, never type silently; narration is how the interviewer sees your reasoning.

## 2. First-Principles Mechanics

### The timeline

| Time | Phase | What you produce | Say out loud |
|---|---|---|---|
| 0-6 | Scope and clarify | 4-6 numbered requirements | "Let me lock scope before I design." |
| 6-12 | Entities and actors; use cases | Noun list, candidate classes, happy and sad paths | "Here are the core objects and who acts on them." |
| 12-18 | Public API | Method signatures on the main service | "This is the contract clients code against." |
| 18-24 | Class model and patterns | Classes, fields, relationships, enums, at most two patterns | "Composition here, not inheritance, because ..." |
| 24-44 | Code it | Working Java for the core flow | Narrate while typing |
| 44-50 | Concurrency and extension | Locking strategy plus one extension demo | "If we add X tomorrow, only this class changes." |
| 50-55 | Edge cases and tests | 4-5 named cases, one written as a test | "Here is what breaks and how I would test it." |
| 55-60 | Q&A | Trade-offs you would revisit | - |

The 45-minute version compresses the same shape: requirements 0-5, use cases 5-10, classes 10-15, patterns 15-25, core code 25-45.

### Stage 1: scope

Ask exactly these, then stop.

1. Who are the actors? (customer, attendant, admin, system or cron)
2. What is in or out? Payments, auth, persistence, distribution, UI: explicitly kill at least three.
3. What scale? Single-process in-memory, or multi-threaded? This decides your whole concurrency answer.
4. Which one flow do you most want to see? This makes the interviewer hand you the rubric.

Also ask about extension: "Do we need electric-vehicle charging spots later?" Write the requirements as numbered lines in the editor; they become your checklist at minute 50.

### Stage 2: use cases and entities

Write a short story of the happy path and the sad path. Example for parking: the customer arrives, the system checks capacity, finds a spot, prints a ticket; sad path: the lot is full and the system throws `LotFullException`. Then underline nouns (they become classes) and verbs (they become methods): `Customer`, `Spot`, `Ticket`, `ParkingLot`; `arrive()`, `findSpot()`, `issueTicket()`.

Classify each noun as an entity (has an ID and lifecycle), a value object (immutable, no ID), or a service (stateless behavior). Sketch relationships in comments: `Order --* OrderItem`, `Vehicle <|-- Car`.

The four relationships to state precisely:

| Relationship | Meaning | Example |
|---|---|---|
| IS-A (inheritance) | Subtype | A `Car` is a `Vehicle` |
| Composition | Owns, and lifetime is tied to the owner | A `ParkingLot` has `ParkingSpot`s; destroy the lot and the spots cease to exist |
| Aggregation | Holds a reference, independent lifetime | A lot has `Car`s; destroy the lot and the car simply drives away |
| Dependency (USES) | Calls for a service | A lot uses a `PricingStrategy` to compute the fee |

Prefer composition over inheritance and say so.

### Stage 3: public API

Write the facade first: the 5 to 8 methods that answer the requirements. Return result objects, not primitives, and throw domain exceptions, not `null`.

### Stage 4: class model and design principles

Name the principle as you place each class: SRP (one reason to change per class), Open/Closed (a new type is a new class, not a new `if`), DIP (depend on the interface, inject the implementation). Any `switch` on a type enum is a smell; name the pattern that removes it.

### Pattern trigger map

Use at most two patterns, and say why, never just the name.

| Signal in the prompt | Pattern | Problem it solves |
|---|---|---|
| "Different rules for pricing / matching / routing" | Strategy | $5/hour on weekdays, $10 on weekends, $2 for motorcycles: one `PricingStrategy` interface with one implementation per rule instead of a giant `if/else` |
| "Support multiple types of X" | Factory / Abstract Factory | Creating `Car`, `Truck`, `Motorcycle` with non-trivial setup behind one `VehicleFactory` |
| "Notify when something changes" | Observer | Decouple publishers from subscribers |
| "One shared instance" | Singleton | Prevent two `ParkingLot` objects double-booking spots; say "enum or DI-managed" |
| "Many optional fields" | Builder | Readable construction of complex objects |
| "Add behavior at runtime" | Decorator | Wrap rather than subclass |
| "State transitions / lifecycle" | State | Replace status-flag conditionals |
| "Undo, replay, queue of requests" | Command | Reify operations |

Pattern deep dives: [Strategy](../../06-lld/03-design-patterns/03-behavioral/strategy-pattern.md), [Factory](../../06-lld/03-design-patterns/01-creational/factory-pattern.md), [Singleton](../../06-lld/03-design-patterns/01-creational/singleton.md), [Observer](../../06-lld/03-design-patterns/03-behavioral/observer-pattern.md), [Builder](../../06-lld/03-design-patterns/01-creational/builder-pattern.md), [Decorator](../../06-lld/03-design-patterns/02-structural/decorator-pattern.md), [State](../../06-lld/03-design-patterns/03-behavioral/state-pattern.md), [Command](../../06-lld/03-design-patterns/03-behavioral/command-pattern.md).

### Stage 5: coding order and discipline

Order: enums, value objects, entities, interfaces, service, main flow. Constructor-inject every dependency (`private final X x;`). Write real bodies for the core path and `// TODO` bodies for peripheral code. Skip getters and setters ("assuming standard accessors"). Compile it in your head every five minutes.

### Stage 6: concurrency

Pick one mechanism and defend it, and name the race you are preventing ("two threads seeing the same free spot").

- `ConcurrentHashMap` plus `computeIfAbsent` for the registry.
- `synchronized` on the smallest critical section (allocation, not the whole method).
- `ReentrantLock` per resource when you need granularity or `tryLock`.
- `AtomicInteger` for counters.

See [concurrency patterns](../../06-lld/04-concurrency/concurrency-patterns.md) and [thread-safe singleton](../../06-lld/04-concurrency/thread-safe-singleton.md).

### Stage 7: edge cases

Duplicate request, empty or full capacity, concurrent access to the same resource, invalid state transition, null or expired ID, clock skew. Write one JUnit test for the nastiest.

## 3. Worked Numerical / Trace Example

Trace a parking lot with 3 spots (1 compact, 2 regular) through the happy path, the sad path, and the race.

| Step | Event | State after | Notes |
|---|---|---|---|
| 1 | `park(carA)` at 09:00 | spot R1 taken; ticket T1 (carA, R1, 09:00) | `findAvailableSpot(CAR)` scans spots matching type |
| 2 | `park(carB)` at 09:05 | R2 taken; T2 | |
| 3 | `park(carC)` | `NoSpotAvailableException` | Only the compact spot is left and it does not fit a car; sad path |
| 4 | `unpark(T1)` at 11:30 | R1 free; fee = 2.5 h billed as 3 h x \$5 = \$15 (weekday strategy) | Billing rule lives in `PricingStrategy`, not in the lot |
| 5 | Two threads call `park(carD)` and `park(carE)` with R1 as the only free regular spot | Without synchronization both can read R1 as free and both get T3 | Race: check-then-act on the same spot |
| 6 | Same race, with the allocation block locked | First thread takes R1; second sees none free and throws | Exactly one ticket per spot |

Extension check at minute 44-50: "Add holiday pricing." Add `HolidayPricing implements PricingStrategy` and pick it in configuration; `ParkingLot`, `Spot`, and `Ticket` do not change. That sentence is the proof that Open/Closed was applied.

Edge cases to name for this trace: duplicate `unpark` of the same ticket, expired or unknown ticket ID, lot full, concurrent same-spot allocation, invalid transition (unpark a free spot), clock skew between entry and exit timestamps.

## 4. Minimal Code / Config / Execution Pattern

Public API (stage 3):

```java
public interface ParkingLot {
    Ticket park(Vehicle v) throws NoSpotAvailableException;
    Receipt unpark(String ticketId);
    Availability availability(VehicleType t);
}
```

Strategy for pricing (replaces the `if/else` ladder):

```java
public interface PricingStrategy {
    Money price(Duration parked, VehicleType type);
}

public final class WeekdayPricing implements PricingStrategy {
    @Override
    public Money price(Duration parked, VehicleType type) {
        long hours = Math.max(1, (parked.toMinutes() + 59) / 60);
        return Money.of(5L * hours);
    }
}

public final class WeekendPricing implements PricingStrategy {
    @Override
    public Money price(Duration parked, VehicleType type) {
        long hours = Math.max(1, (parked.toMinutes() + 59) / 60);
        return Money.of(10L * hours);
    }
}
```

Factory for vehicles:

```java
public final class VehicleFactory {
    private VehicleFactory() {}

    public static Vehicle create(VehicleType type, String plate) {
        return switch (type) {
            case CAR -> new Car(plate);
            case TRUCK -> new Truck(plate);
            case MOTORCYCLE -> new Motorcycle(plate);
        };
    }
}
```

Singleton (enum form, serialization- and thread-safe), when the prompt really requires one instance:

```java
public enum ParkingLotRegistry {
    INSTANCE;
    private final ConcurrentHashMap<String, ParkingLot> lots = new ConcurrentHashMap<>();

    public ParkingLot lot(String id, Supplier<ParkingLot> factory) {
        return lots.computeIfAbsent(id, k -> factory.get());
    }
}
```

Core flow (stage 5), with the concurrency answer attached. Skip getters and setters; write only the hardest part:

```java
public final class ParkingLotService implements ParkingLot {
    private final List<ParkingSpot> spots;
    private final PricingStrategy pricing;
    private final Map<String, Ticket> active = new ConcurrentHashMap<>();
    private final Clock clock;

    public ParkingLotService(List<ParkingSpot> spots, PricingStrategy pricing, Clock clock) {
        this.spots = spots;
        this.pricing = pricing;
        this.clock = clock;
    }

    @Override
    public Ticket park(Vehicle vehicle) throws NoSpotAvailableException {
        if (vehicle == null) {
            throw new IllegalArgumentException("vehicle required");
        }
        ParkingSpot spot;
        synchronized (this) {                       // smallest critical section: allocation only
            spot = findAvailableSpot(vehicle.type());
            if (spot == null) {
                throw new NoSpotAvailableException(vehicle.type());
            }
            spot.assign(vehicle);                    // check-then-act is now atomic
        }
        Ticket ticket = new Ticket(UUID.randomUUID().toString(), vehicle, spot, clock.instant());
        active.put(ticket.id(), ticket);
        return ticket;
    }

    @Override
    public Receipt unpark(String ticketId) {
        Ticket t = active.remove(ticketId);          // atomic: a duplicate unpark returns null
        if (t == null) {
            throw new IllegalStateException("unknown or already-used ticket " + ticketId);
        }
        Duration parked = Duration.between(t.entryTime(), clock.instant());
        synchronized (this) {
            t.spot().release();
        }
        return new Receipt(t, pricing.price(parked, t.vehicle().type()));
    }

    private ParkingSpot findAvailableSpot(VehicleType type) {
        for (ParkingSpot s : spots) {
            if (s.isFree() && s.fits(type)) {
                return s;
            }
        }
        return null;
    }
}
```

Without `synchronized`, two cars arriving in the same millisecond with one spot left can both be assigned that spot. Mentioning the race, and where the lock boundary is and why, is what impresses. Constructor injection of `PricingStrategy` and `Clock` makes the service testable (inject a fixed `Clock`).

Related code assets: [LLD methodology playbook](../../06-lld/00-methodology/07-interview-playbook.md) and the worked [parking lot](../../06-lld/06-problems/01-core-problems/01-design-parking-lot.md) solution.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Coded before clarifying | Rework at minute 35 when a rule contradicts the code | Skipped scope | Four questions, numbered requirements, then design |
| Boxes only, no code | Interviewer asks to see the method and there is none | Over-designed for 40 minutes | Be typing real code by minute 25 |
| `if/else` on type enum | Every new vehicle or pricing rule edits the same method | Open/Closed violated | Strategy or Factory; say the principle |
| `new` scattered everywhere | Cannot test or swap behavior | No dependency injection | Interfaces plus constructor injection |
| "It is single-threaded" | Duplicate allocation under concurrent calls | Never asked the scale/threading question | Ask in stage 1; name the race; smallest critical section |
| Pattern name-dropping | Three patterns, no rationale | Pattern recall over need | At most two, each with the problem it removes |
| Locking the whole method | Throughput collapses under load | Overly broad `synchronized` | Lock only allocation; use per-resource `ReentrantLock` if needed |
| Silent typing | Interviewer cannot follow reasoning | Fear of mistakes | Narrate every decision |
| Wrong turn mid-code | Two classes coupled | Skipped class-model stage | "That couples these two; let me pull it behind an interface" |

**What breaks first in practice:** the clock. Candidates over-invest in class diagrams and run out of time before the concurrency discussion. The second break is the unnamed race: "it is single-threaded, so ..." when the prompt implied multiple concurrent users. If you are stuck, say "Let me code the happy path first and revisit this." If out of time, say "The core flow is complete; the remaining pieces are A (a new Strategy implementation) and B (the repository layer)."

Scoring signals:

| Green | Red |
|---|---|
| Clarified before coding | Coded before clarifying |
| Compiling, runnable code | Pseudocode or boxes-only |
| Interfaces plus injection | `new` scattered everywhere |
| Named a race condition | "It is single-threaded, so ..." when it is not |
| "Trade-off is X versus Y" | Pattern name-dropping with no rationale |
| Drove the clock yourself | Waited to be prompted |

## 6. Interview Angles

**[Easy] "Design a Parking Lot." What do you do before writing any class?**
Ask who the actors are, what is in and out of scope, whether this is single-threaded or concurrent, and which flow matters most. Write 4-6 numbered requirements, then use-case the happy and sad paths and extract nouns as classes and verbs as methods.
**Cross-questions to expect:** "What if we add EV charging spots later?" "Which of these would you not model?"
**Trap:** Starting with `class ParkingLot` and inheritance trees before agreeing on requirements.

**[Medium] Pricing differs by day and vehicle type. How do you model it, and why?**
A `PricingStrategy` interface with `WeekdayPricing`, `WeekendPricing`, and so on, injected into the service. The service asks for a price and does not know the math. Adding holiday pricing is one new class with no edits to existing ones, which is Open/Closed. A giant `if/else` forces every change to modify and retest shared code.
**Cross-questions to expect:** "How do you pick the strategy at runtime?" "Strategy versus State?" "Where does configuration live?"
**Trap:** Naming the pattern without stating the problem it removes.

**[Hard] Two cars arrive simultaneously and one spot is free. Show how you prevent a double assignment and justify the lock scope.**
The race is check-then-act on the spot: both threads see it free before either marks it taken. Make allocation (find plus assign) one critical section with `synchronized` on the smallest region, and keep ticket creation outside it. If contention matters, use a `ReentrantLock` per spot with `tryLock`, or per-type free lists, or an atomic compare-and-set on the spot state. `ConcurrentHashMap.remove` on the active-ticket map makes a duplicate `unpark` fail atomically.
**Cross-questions to expect:** "Why not synchronize the whole method?" "What about deadlock with multiple locks?" "How would you test this?" (many threads, latch, assert unique spots)
**Trap:** Saying "make it thread-safe" without naming the race and the lock boundary, or locking the entire service.

**[Medium] What edge cases do you test, and how?**
Duplicate unpark, unknown or expired ticket, lot full, same-spot concurrency, invalid state transition, clock skew. Inject a `Clock` so tests control time, and write one JUnit test for the nastiest case.
**Cross-questions to expect:** "How do you test the race deterministically?" "What does unpark return after a failure?"
**Trap:** Listing cases without writing any test.

## 7. Takeaways & Connections

- Agree on the blueprint first; type compiling Java by minute 25; narrate throughout.
- Nouns become classes, verbs become methods; state IS-A, composition, aggregation, and dependency precisely.
- Use at most two patterns and state the problem each removes; any type-enum `switch` is a smell.
- Always answer the concurrency question: name the race, pick the smallest lock, defend it.
- Close with the Single Responsibility argument: the next requirement should add one class, not edit five.
- Companion frameworks: [HLD framework](01-hld-template.md), [API design template](03-api-design-template.md), [staff signal convention](05-staff-signal-convention.md).
- Methodology and drills: [LLD interview playbook](../../06-lld/00-methodology/07-interview-playbook.md), [nouns to classes](../../06-lld/00-methodology/02-nouns-to-classes.md), [spotting the pattern](../../06-lld/00-methodology/05-spotting-the-pattern.md), [practice drills](../../06-lld/00-methodology/08-practice-drills.md).
- Practice problems: [Parking Lot](../../06-lld/06-problems/01-core-problems/01-design-parking-lot.md), [Rate Limiter](../../06-lld/06-problems/01-core-problems/02-design-rate-limiter.md), [Tic-Tac-Toe](../../06-lld/06-problems/01-core-problems/03-design-tic-tac-toe.md), [Vending Machine](../../06-lld/06-problems/01-core-problems/04-design-vending-machine.md), [Splitwise](../../06-lld/06-problems/01-core-problems/05-design-splitwise.md).
