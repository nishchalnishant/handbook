---
module: "System Design / Low-Level Design"
topic: "Relationships and UML"
subtopic: "Inheritance, composition, aggregation, association, cardinality"
prerequisites: ["02-nouns-to-classes.md"]
difficulty: "intermediate"
tags: ["06-lld", "methodology", "uml", "relationships", "class-diagram"]
status: "unread"
---

# Step 3: Relationships and UML

```mermaid
classDiagram
    Rider "1" --> "0..*" Trip
    Trip "0..*" --> "0..1" Driver
    Trip *-- Fare
    Driver --> Location
    Trip ..> FareCalculator : uses
    FareCalculator <|.. FlatFareCalculator
    FareCalculator <|.. SurgeFareCalculator
```

## 1. The Problem & Intuition

[Step 2](02-nouns-to-classes.md) left you with disconnected boxes. Knowing what a diamond looks like (covered in [uml-diagrams.md](../01-oop-fundamentals/uml-diagrams.md)) is declarative knowledge; the interview skill is knowing which arrow a specific pair needs. That matters because the relationship dictates real code: does the constructor receive the object or create it? Does deleting the parent cascade to the child?

Both composition and aggregation look identical in code (`private List<B> bs`). The difference is lifecycle and shareability, so a wrong guess leads to wrong deletion semantics.

## 2. First-Principles Mechanics

Ask four questions in order for each plausible pair (A, B) and stop at the first yes.

| Question | Yes means | Notation | Example |
|---|---|---|---|
| Q1: Is B a specialized A for the life of the system, usable anywhere A is expected (Liskov)? | Inheritance or interface implementation | `A <\|-- B` | Car IS-A Vehicle; CreditCardPayment IS-A PaymentMethod |
| Q2: Does A own B, which has no meaning once A is gone? | Composition | `A *-- B` | ParkingFloor *-- ParkingSpot; Order *-- OrderLineItem |
| Q3: Does A hold B, but B can be shared or outlive A? | Aggregation | `A o-- B` | Driver o-- Vehicle; Department o-- Employee |
| Q4: Does A merely use B (parameter, return type) without owning it? | Association / dependency | line or dashed arrow | TripMatcher uses Location; PaymentService depends on PaymentGateway |
| none | No direct relationship; do not draw one | | |

The lifecycle test: "if I delete the parent right now, should the child be deleted too?" Yes means composition, no means aggregation. Delete a floor and its spots are meaningless; a vehicle exists before and after any one driver.

Prefer composition over inheritance. Inheritance couples subclass to superclass internals and is hard to change ([principles.md](../01-oop-fundamentals/principles.md), [Liskov](../02-solid-principles/03-liskov-substitution.md)). A smell: `class ElectricCar extends Car` only to turn `refuel()` into `recharge()`; use an `EnergySource` interface instead ([Strategy](../03-design-patterns/03-behavioral/strategy-pattern.md)).

Cardinality: state both sides (`1`, `0..1`, `1..*`, `0..*`). `ParkingFloor "1" *-- "0..*" ParkingSpot`; `Rider "1" -- "0..*" Trip`; `Driver "1" -- "0..1" Trip` for the active trip, a business rule worth saying aloud. Cardinality often reveals a missing class: a many-to-many with its own attributes (a `Booking` with `bookedAt`) needs an explicit join entity, exactly like a DB join table.

## 3. Worked Numerical / Trace Example

Applying the questions to the ride-sharing entities:

| Pair | Question that fired | Relationship |
|---|---|---|
| Trip - Rider (1) | Q4 | Association; riders exist independently of a trip |
| Trip - Driver (0..1) | Q4 | Association; trip does not own driver lifecycle |
| Trip - Fare | Q2 | Composition; fare is meaningless detached from its trip |
| Trip - TripStatus | none | Typed field, no arrow worth drawing |
| Driver - Location | Q4 | Association; location is a value replaced over time |
| FareCalculator - Flat/Surge | Q1 | Interface implementation; names Strategy in Step 5 |

Six pairs examined, five drawn, and Trip-TripStatus deliberately left off because a typed field needs no arrow. The diagram at the top is this result. Step 4 now asks what each box can *do*, since arrows alone still leave every class passive.

## 4. Minimal Code / Config / Execution Pattern

How each relationship shows up in Java:

```java
class ParkingFloor {                          // composition: floor creates its spots
    private final List<ParkingSpot> spots = new ArrayList<>();
    ParkingFloor(int n) { for (int i = 0; i < n; i++) spots.add(new ParkingSpot(i)); }
}
class Driver {                                // aggregation: vehicle passed in, outlives driver
    private Vehicle vehicle;
    void assign(Vehicle v) { this.vehicle = v; }
}
class TripMatcher {                           // association: uses Location, owns nothing
    double distance(Location a, Location b) { /* ... */ return 0; }
}
```

The constructor creating parts (composition) versus receiving them (aggregation) is the practical difference.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Inheritance for a role | `Driver extends Rider` | A User can hold two roles; not IS-A | Model roles by composition from `User` |
| Missing join entity | `List<>` on both sides of many-to-many | Relationship has its own data | Create the join class (`Booking`) |
| Composition mis-picked | Deleting a Trip would delete the Driver | Owner assumed wrongly | Apply the delete test; use association/aggregation |
| Cardinality ambiguity | "Can a driver have two active trips?" at the end | Not decided in Step 1 | Resolve in clarifying questions |
| Arrow for everything | Spaghetti diagram | Drawing non-relationships | Drop pairs where Q4 is no |

What breaks first in practice is the composition-versus-aggregation call under questioning; answer with the lifecycle test rather than UML trivia.

## 6. Interview Angles

**[Easy] Composition versus aggregation?**
Composition: part cannot exist without the whole and is not shared. Aggregation: part has independent lifecycle and can be shared.
**Cross-questions to expect:** Code difference? (Who constructs the part.)
**Trap:** Saying they differ in field types.

**[Medium] Why not `Driver extends Rider`?**
Being both is two roles, not IS-A, and substitutability fails. Model roles by association from a `User`.
**Cross-questions to expect:** What if drivers and riders share fields? (Shared `User` or an embedded profile.)
**Trap:** Using inheritance for code reuse.

**[Hard] When does a many-to-many need its own class?**
When the link carries attributes or behavior (status, timestamp, amount); otherwise a collection suffices. A `Booking` between Member and GymClass is the canonical case.
**Cross-questions to expect:** Who owns the join entity? Cascade on delete?
**Trap:** Putting the timestamp on one side.

Draw incrementally while reasoning aloud; the reasoning is the signal.

## 7. Takeaways & Connections

- Four questions in order: IS-A, owned, shared, merely uses.
- Default to composition and association; inheritance only when Liskov holds.
- Always state cardinality; use it to find missing join entities.
- Previous: [Step 2](02-nouns-to-classes.md). Next: [Step 4, Verbs to Methods](04-verbs-to-methods-and-interfaces.md). See [UML reference](../01-oop-fundamentals/uml-diagrams.md), [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md).
