---
module: "System Design / Low-Level Design"
topic: "Interview Playbook"
subtopic: "45-minute time boxes, narration, follow-ups, recovery"
prerequisites: ["06-worked-example-end-to-end.md"]
difficulty: "intermediate"
tags: ["06-lld", "methodology", "interview-strategy", "time-management"]
status: "unread"
---

# Step 7: Interview Playbook

```mermaid
gantt
    title 45-minute LLD round
    dateFormat mm
    axisFormat %M
    section Phases
    Decomposition       :a, 00, 5m
    Classes and relations :b, after a, 12m
    Methods and patterns  :c, after b, 8m
    Code core flow        :d, after c, 15m
    Extend and follow-ups :e, after d, 5m
```

## 1. The Problem & Intuition

[Step 6](06-worked-example-end-to-end.md) ran the process untimed. In a live round the process fails in two ways: indecision burns the clock, and silent correct reasoning earns no credit. This lesson is about running the five steps under a 45-minute clock while narrating them.

## 2. First-Principles Mechanics

### Time boxes

| Window | Phase | What to produce |
|---|---|---|
| 0:00-0:05 | Step 1 | Clarifying questions in all five categories; requirements list written visibly |
| 0:05-0:17 | Steps 2-3 | Nouns underlined and classified live; boxes and arrows drawn as you go |
| 0:17-0:25 | Steps 4-5 | Verbs assigned; each pattern named with a one-sentence justification |
| 0:25-0:40 | Code | Heart of the problem (`assignSpot()`, `calculateFee()`, `match()`) coded fully; rest as signatures |
| 0:40-0:45 | Extend | "How would this change if X?" answered by re-running Step 5's check |

If you are behind at minute 20, cut diagram scope (fewer classes, simpler relationships) rather than jump to code with an unclear model. An incomplete but consistent diagram recovers better than code on a model you must redesign mid-typing.

### What to narrate

Say the step you are on, not just the conclusion.

- Step 1: "First, scope: is this a single location or multiple?"
- Step 2: "Booking needs its own identity because it carries status and a timestamp, so it is an entity, not just a link."
- Step 3: "GymClass owns TimeSlot; deleted class, no meaning for the slot, so composition."
- Step 4: "Booking mutates its own status, so `cancel()` lives on Booking, not an external service."
- Step 5: "Fee logic must be swappable, so a `CancellationFeePolicy` interface: Strategy, justified by that requirement."

## 3. Worked Numerical / Trace Example

Budget trace for the gym example in a 45-minute round:

| Minute | Output |
|---|---|
| 0-5 | 9-line requirements list |
| 5-17 | 6 classes classified, 5 relationships, diagram on board |
| 17-25 | 6 verbs placed, 1 interface, 1 pattern justified, 2 rejected aloud |
| 25-40 | `GymClass.book()` and `cancel()` fully coded with sync; others stubbed |
| 40-45 | Follow-up: "add tier privileges" re-run through the signal table |

### Common follow-ups

| Follow-up | How to answer |
|---|---|
| Composition or aggregation here? | Lifecycle test from [Step 3](03-relationships-and-uml.md): does the child make sense once the parent is deleted? |
| Why a pattern, not an if-else? | Cite the requirement line demanding runtime or extensible variation; run the check from [Step 5](05-spotting-the-pattern.md) |
| Scale to 10x traffic? | Usually a segue into HLD; answer briefly (in-memory counter to atomic DB decrement or distributed lock) and offer to go deeper |
| Two tiers with different privileges? | Does behavior differ per tier or just a label? If behavior, Strategy or State is now live; extend the diagram instead of restarting |
| Race on the last spot? | Name the mechanism: synchronized block, atomic counter, DB optimistic lock or unique constraint; see [concurrency patterns](../04-concurrency/concurrency-patterns.md) |
| Code method X? | Pick the method at the tricky heart of the problem, not getters |

## 4. Minimal Code / Config / Execution Pattern

A reusable skeleton for coding the core flow once the diagram is settled: interfaces first, one fully coded method, stubs elsewhere. It is shown on a parking lot so you see the shape on a third domain; the gym's `GymClass.book()` in Step 6 follows the same recipe.

```java
interface PricingStrategy { Money price(Ticket t); }

class ParkingLot {
    private final List<ParkingFloor> floors;
    private final PricingStrategy pricing;
    ParkingLot(List<ParkingFloor> floors, PricingStrategy pricing) {
        this.floors = floors; this.pricing = pricing;
    }
    Ticket park(Vehicle v) {                      // coded fully: the heart
        for (ParkingFloor f : floors) {
            Optional<ParkingSpot> s = f.assignSpot(v);
            if (s.isPresent()) return new Ticket(v, s.get());
        }
        throw new IllegalStateException("lot full");
    }
    Money exit(Ticket t) { /* stub */ return pricing.price(t); }
}
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Silent thinking | Interviewer cannot credit reasoning | Process not narrated | Say the step and the reason |
| Coding on a shaky model | Redesign while typing | Skipped Steps 1-3 | Cut diagram scope, not the model |
| Silent patching of a wrong turn | Inconsistent diagram | Embarrassment | Fix it visibly: "change composition to aggregation" |
| Long Step 1 | No time to code | No time box | Cap at five minutes |
| Boilerplate coded | Time on getters | Missed the tricky method | Code the heart, stub the rest |

What breaks first in practice is the clock at the 20-minute mark; the process degrades under pressure if you have only practiced untimed. If a late answer invalidates an earlier decision, say so and update the diagram; visible correction reads as strength.

## 6. Interview Angles

**[Easy] How do you split 45 minutes?**
5 clarify, 12 classes and relationships, 8 methods and patterns, 15 code, 5 extend.
**Cross-questions to expect:** What do you cut if behind?
**Trap:** Cutting the model and keeping the code.

**[Medium] An answer at minute 30 invalidates your design. What do you do?**
State the change, update the diagram, and continue.
**Cross-questions to expect:** How do you limit rework?
**Trap:** Silent patching.

**[Hard] "How does this scale 10x?"**
Give a short LLD-level answer (atomic DB decrement, distributed lock, partitioned state) and offer to go deeper without abandoning the diagram.
**Cross-questions to expect:** Where does consistency break?
**Trap:** Abandoning the LLD for a full HLD tangent.

## 7. Takeaways & Connections

- Bring your own structure; announce the process before being asked.
- Protect the diagram over the code; code only the heart.
- Previous: [Step 6](06-worked-example-end-to-end.md). Next: [Step 8, Practice Drills](08-practice-drills.md). See [methodology overview](README.md), [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md).
