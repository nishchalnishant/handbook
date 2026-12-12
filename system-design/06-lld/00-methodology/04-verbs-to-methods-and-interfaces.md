---
module: "System Design / Low-Level Design"
topic: "Verbs to Methods and Interfaces"
subtopic: "Method ownership, anemic models, interface seams"
prerequisites: ["03-relationships-and-uml.md"]
difficulty: "intermediate"
tags: ["06-lld", "methodology", "methods", "interfaces", "tell-dont-ask"]
status: "unread"
---

# Step 4: Verbs to Methods and Interfaces

```mermaid
flowchart TD
    V["Underlined verb"] --> O{"Whose fields does it read or mutate?"}
    O -->|"one class"| M["Method on that class"]
    O -->|"two unrelated classes"| S["Coordinator or service"]
    O -->|"sub-object only"| D["Thin delegating method"]
    M --> I{"Does the verb vary?"}
    S --> I
    I -->|"yes"| IF["Extract interface"]
    I -->|"no"| C["Concrete method"]
```

## 1. The Problem & Intuition

[Step 2](02-nouns-to-classes.md) gave boxes and [Step 3](03-relationships-and-uml.md) gave arrows, but boxes with only fields are a data schema, not an object model. The naive result is an anemic domain model: every class has getters and setters, and one giant `*Service` pokes at everyone's internals. Each class looks small, yet SRP fails at system level because one class does everything.

The fix is to push behavior to the entity that owns the relevant state, and to notice, per verb, where the requirements say behavior varies.

## 2. First-Principles Mechanics

Procedure: return to the requirements, underline every verb ("assign a spot", "calculate fee", "reject a request"), apply the ownership test, and write the signature on the owner, for example `assignSpot(Vehicle v): ParkingSpot`.

| Situation | Placement | Example |
|---|---|---|
| Verb mostly reads or mutates one class's fields | Method on that class (high cohesion) | `Ticket.calculateFee(...)` |
| Verb needs roughly equal data from two unrelated classes | Coordinator (`*Service`, `*Manager`, or a Mediator) | `RideMatcher.match(Rider, List<Driver>)` |
| Verb just delegates one level down | Thin forwarding method | `ParkingLot.parkVehicle()` finds a floor, calls `floor.assignSpot()` |

This is [Single Responsibility](../02-solid-principles/01-single-responsibility.md) at method granularity and "Tell, Don't Ask": `trip.complete()` beats external `if (trip.getStatus()==IN_PROGRESS) trip.setStatus(COMPLETED)`.

Anemic example: `ParkingLotService.calculateFee(ticket)` reaching into `ticket.getEntryTime()` and `ticket.getSpot().getType()` is worse than `ticket.calculateFee(pricingStrategy)`, where the ticket owns the data and an injected strategy supplies the rate. Genuine cross-entity coordination (matching, booking) still belongs in a service; the failure is using one by default.

A verb wants an interface when requirements say "different types behave differently", "pluggable/swappable/configurable", or "we may add more later" ([Open/Closed](../02-solid-principles/02-open-closed.md)). Do not write an `if/else` on type; extract a one-method interface. Step 4 only notices the seam; [Step 5](05-spotting-the-pattern.md) names the pattern. The consumer takes the interface, which is [Dependency Inversion](../02-solid-principles/05-dependency-inversion.md).

## 3. Worked Numerical / Trace Example

Ride-sharing verbs to methods:

| Verb (from requirements) | Owner | Method | Interface? |
|---|---|---|---|
| matches rider to nearest driver | Neither alone; needs both | `RideMatcher.match(Rider, List<Driver>): Driver` | No; algorithm fixed per Step 1 |
| driver accepts or rejects | Driver (mutates own availability) | `Driver.accept(Trip)`, `Driver.reject(Trip)` | No |
| retries with next-nearest driver | RideMatcher (coordinates) | `RideMatcher.retry(Trip)` | No |
| fare calculation pluggable | Trip delegates, calculator computes | `Trip.completeAndCalculateFare(FareCalculator)` | Yes; Strategy (R4) |
| trip has a lifecycle | Trip (owns status) | `Trip.transitionTo(TripStatus)` | Not yet; enum plus guards unless per-state side effects grow |

Six verbs yield one interface; the other five stay concrete.

## 4. Minimal Code / Config / Execution Pattern

```java
import java.util.List;

interface FareCalculator {
    Money calculate(Trip trip);
}
class FlatFareCalculator implements FareCalculator {
    public Money calculate(Trip trip) { return new Money(500, "USD"); }
}

class Trip {
    private TripStatus status = TripStatus.IN_PROGRESS;
    private Money fare;

    // Tell, don't ask: the trip guards its own transition.
    Money completeAndCalculateFare(FareCalculator calculator) {
        if (status != TripStatus.IN_PROGRESS)
            throw new IllegalStateException("cannot complete from " + status);
        this.fare = calculator.calculate(this);
        this.status = TripStatus.COMPLETED;
        return fare;
    }
}

class RideMatcher {   // coordinator: needs both Rider and Driver data
    Driver match(Rider rider, List<Driver> drivers) {
        return drivers.stream()
                .filter(Driver::isAvailable)
                .min((a, b) -> Double.compare(
                        a.location().distanceTo(rider.location()),
                        b.location().distanceTo(rider.location())))
                .orElseThrow(() -> new IllegalStateException("no driver"));
    }
}
```

`Trip.completeAndCalculateFare(FareCalculator calculator)` takes the interface, never a concrete class, so `Trip` depends on the abstraction. The status guard lives inside the method, which is the whole point of moving the verb onto the owner: no caller can skip it. The matcher stays a service because it needs data from two unrelated classes. Step 5 now asks which of these seams deserves a named pattern.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| God-object service | `RideSharingService` with 20 methods | Default delegation to a manager | Move behavior to the owning entity |
| Interface per verb | Strategy with a single implementation forever | Over-abstraction (YAGNI) | Extract only for verbs requirements flagged as varying |
| Getters/setters only | Logic outside entities | Ownership test skipped | Re-run the ownership test |
| Hypothetical seams | Extra abstractions nobody asked for | Preemptive extensibility | Tie each interface to a requirement line |

What breaks first in practice is the service class growing silently; each method added there should be justified by the cross-entity branch of the test.

## 6. Interview Angles

**[Easy] What is Tell, Don't Ask?**
Tell an object to act on its own state rather than reading its state and deciding externally.
**Cross-questions to expect:** Example? (`trip.complete()`.)
**Trap:** Setter-driven designs.

**[Medium] Why is `calculateFee` on Ticket and not a service?**
Ticket owns entry time and spot; the rate lookup is delegated to an injected strategy.
**Cross-questions to expect:** Where does pricing config live?
**Trap:** Anemic model with logic in a manager.

**[Hard] Interface or if/else?**
Point to the requirement saying "pluggable" or "may add more later". Without such a line, a conditional is correct.
**Cross-questions to expect:** What if only one implementation exists today?
**Trap:** Extracting interfaces for variation nobody mentioned.

Narrate ownership: "fee calculation reads entry time and spot type, so it lives on Ticket."

## 7. Takeaways & Connections

- Ownership test per verb: one class, coordinator, or delegate.
- Avoid anemic models; reserve services for genuine cross-entity coordination.
- Interfaces only where requirements flag variation.
- Previous: [Step 3](03-relationships-and-uml.md). Next: [Step 5, Spotting the Pattern](05-spotting-the-pattern.md). See [Mediator](../03-design-patterns/03-behavioral/mediator-pattern.md), [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md).
