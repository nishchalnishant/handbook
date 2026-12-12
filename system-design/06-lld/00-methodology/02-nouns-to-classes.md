---
module: "System Design / Low-Level Design"
topic: "Nouns to Classes"
subtopic: "Entity, value object, enum, attribute classification"
prerequisites: ["01-problem-decomposition.md"]
difficulty: "beginner"
tags: ["06-lld", "methodology", "class-design", "entity", "value-object"]
status: "unread"
---

# Step 2: Nouns to Classes

```mermaid
flowchart TD
    N["Underlined noun"] --> I{"Needs identity across state changes?"}
    I -->|"yes"| E["Entity"]
    I -->|"no"| V{"Immutable and defined by values?"}
    V -->|"yes"| VO["Value Object"]
    V -->|"no"| S{"Small closed set of options?"}
    S -->|"yes"| EN["Enum"]
    S -->|"no"| A["Attribute, or revisit in Step 3"]
```

## 1. The Problem & Intuition

You have a requirements list from [Step 1](01-problem-decomposition.md), and a blank whiteboard. The naive move is to "imagine" classes, which feels like guessing and produces either a missing class discovered at minute 30 or a bloated diagram with a box for every word. The fix is mechanical: you are not inventing entities, you are filtering a list you already produced.

Every noun is a suspect, not a verdict. Under-modeling is caught cheaply in [Step 3](03-relationships-and-uml.md) when a relationship does not make sense. Over-modeling, a class for everything, is the more common failure and buries the interview in ceremony: a clean 6 to 8 class model beats a 20-class one.

## 2. First-Principles Mechanics

The pass: take the requirements list, underline every noun and noun phrase, merge synonyms ("spot" and "space"), then classify each survivor.

| Class | Test | Code consequence | Examples |
|---|---|---|---|
| Entity | Two instances with identical fields are still different things | Has an `id`; identity-based `equals()`; has a lifecycle | Vehicle, Ticket, Booking, Driver, Trip |
| Value Object | Fully defined by values, immutable, interchangeable | No id; `equals()` by value; immutable | Money, Address, TimeRange, Location |
| Enum | Small, closed, fixed set of named options | `enum` field, often with a lookup map | VehicleType, TripStatus |
| Attribute | Appears only inside one other class, no own behavior or lifecycle | Plain field | license plate (String), spot number (int) |

The identity test decides most cases: two `Ticket`s with the same entry time and spot are still two tickets (different cars used them), so Entity; two `Money` objects of \$50 are fully interchangeable, so Value Object. Interviewers notice a `Money` with a database id, or a `Booking` without one.

Enum versus subclass hierarchy: turning `VehicleType` into `Car`, `Truck`, `Bike` subclasses is over-engineering when an `enum VehicleType` field suffices. Subclass (or Strategy, see [Step 5](05-spotting-the-pattern.md)) only when the types have different behavior, not just a different label. If the only difference is which rate-table row gets looked up, an enum plus a map is the correct answer, not a shortcut. A `LicensePlate` class is justified only if it carries its own validation or is compared independently.

## 3. Worked Numerical / Trace Example

Nouns underlined in the ride-sharing requirements: rider, driver, request, trip, fare, location, status.

| Candidate | Classification | Why |
|---|---|---|
| Rider | Entity | Identity across many trips |
| Driver | Entity | Identity and lifecycle (available/busy) |
| Trip | Entity | Two trips with identical rider/driver/fare are still distinct |
| Fare | Value Object | Amount plus currency, no identity |
| Location | Value Object | (lat, lng); equal coordinates are interchangeable |
| TripStatus | Enum | REQUESTED, MATCHED, IN_PROGRESS, COMPLETED, CANCELLED |
| "request" | Not a class | It is `Trip` in the REQUESTED state; add `RideRequest` only if requests outlive or differ from trips |

Result: 3 entities, 2 value objects, 1 enum from 7 nouns, and one noun absorbed into an existing state. Surfacing a noun that turns out to be a state is an expected outcome of the filter, not a mistake.

## 4. Minimal Code / Config / Execution Pattern

```java
enum TripStatus { REQUESTED, MATCHED, IN_PROGRESS, COMPLETED, CANCELLED }

record Location(double lat, double lng) {}          // value object: equals by value
record Money(long amountMinor, String currency) {}   // value object, immutable

class Trip {                                          // entity: identity by id
    private final String id;
    private TripStatus status = TripStatus.REQUESTED;
    Trip(String id) { this.id = id; }
    @Override public boolean equals(Object o) {
        return o instanceof Trip t && id.equals(t.id);
    }
    @Override public int hashCode() { return id.hashCode(); }
}
```

Java records generate value-based `equals`/`hashCode` and are immutable, which is exactly the value-object contract. Never use a record for an entity whose fields change, because two trips with equal fields at one instant would compare equal. Trip's mutable `status` is also why `equals` must use only `id`: if `status` took part, a trip stored in a `HashSet` would become unfindable after `complete()` changed its hash.

The classes Step 3 will connect are now fixed: Rider, Driver, Trip (entities), Location, Money (values), TripStatus (enum).

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Class per noun | 15+ boxes for a 6-class problem | No filtering | Apply the classification tree |
| Skipping value objects | Raw `double` money, `(double,double)` coordinates | Seen as ceremony | Small value objects give type safety and a home for `add()`, `distanceTo()` |
| Attribute as class "to be safe" | `LicensePlate` with no logic | Fear of under-modeling | Make it a `String` field and say so |
| Enum as hierarchy | `Car`/`Truck` subclasses differing only by label | Reflexive OOP | Enum plus rate map unless behavior differs |
| Entity without id / VO with id | Wrong `equals()`, subtle bugs | Identity test skipped | Run the identity test per noun |

What breaks first in practice is the count: by Step 3 more than about 10 classes signals you should fold some into value objects or attributes.

## 6. Interview Angles

**[Easy] Entity versus value object?**
Entity has identity that persists through state change and is compared by id; a value object is immutable and compared by its values.
**Cross-questions to expect:** Is `Address` an entity? (Usually a value object unless shared and independently updated.)
**Trap:** Giving a value object an id.

**[Medium] Why is `VehicleType` an enum and not subclasses?**
There is no behavior that differs per type, just a label feeding a rate lookup. Subclass only when behavior differs.
**Cross-questions to expect:** When would you subclass? (Different fee logic per type, then prefer Strategy.)
**Trap:** Reflexive inheritance hierarchies.

**[Hard] The prompt says "request" and "trip". Do you create both classes?**
Not by default; check whether a request has a different lifecycle or data than a trip. If it is just the REQUESTED state, model it as status on `Trip`.
**Cross-questions to expect:** What changes if requests must be queued independently?
**Trap:** Duplicating an entity to mirror each noun.

Say the classification aloud: "Trip needs identity, so entity; Fare is amount and currency, so value object." Narrated judgment is what is graded.

## 7. Takeaways & Connections

- Underline, deduplicate, classify: Entity, Value Object, Enum, Attribute.
- Aim for 5-8 core classes on a medium problem.
- Previous: [Step 1](01-problem-decomposition.md). Next: [Step 3, Relationships and UML](03-relationships-and-uml.md).
- See [SRP](../02-solid-principles/01-single-responsibility.md), [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md), [Strategy](../03-design-patterns/03-behavioral/strategy-pattern.md).
