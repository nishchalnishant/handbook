---
module: "System Design / Low-Level Design"
topic: "Spotting the Pattern"
subtopic: "Signal table from requirement phrasing to GoF pattern, and the justification check"
prerequisites: ["04-verbs-to-methods-and-interfaces.md"]
difficulty: "intermediate"
tags: ["06-lld", "methodology", "design-patterns", "strategy", "state"]
status: "unread"
---

# Step 5: Spotting the Pattern

```mermaid
flowchart LR
    S["Flagged seam or requirement phrase"] --> T["Signal table lookup"]
    T --> J{"Requirement line justifies it?"}
    J -->|"yes"| K["Add pattern, state one-line reason"]
    J -->|"no"| X["Plain class or if-else"]
```

## 1. The Problem & Intuition

You now have classes, relationships, and methods, some flagged as needing interfaces ([Step 4](04-verbs-to-methods-and-interfaces.md)). Two failures follow: not recognizing a seam that a known pattern solves, and force-fitting patterns where none is needed. Each pattern costs an extra interface, a layer of indirection, and more files, so it is worth paying only when a real requirement demands the flexibility. Step 5 is a lookup keyed on symptoms, plus a discipline check.

## 2. First-Principles Mechanics

### The signal table

| Requirement phrasing / structural symptom | Pattern | Reference |
|---|---|---|
| Pluggable algorithm; types behave differently but are interchangeable | Strategy | [strategy](../03-design-patterns/03-behavioral/strategy-pattern.md) |
| Behavior depends on current status, with transitions | State | [state](../03-design-patterns/03-behavioral/state-pattern.md) |
| Create sub-types from input; callers must not know concrete classes | Factory / Abstract Factory (families) | [factory](../03-design-patterns/01-creational/factory-pattern.md), [abstract factory](../03-design-patterns/01-creational/abstract-factory-pattern.md) |
| Exactly one instance, shared global resource | Singleton | [singleton](../03-design-patterns/01-creational/singleton.md), with [thread-safe singleton](../04-concurrency/thread-safe-singleton.md) if concurrent |
| Many optional fields, stepwise construction | Builder | [builder](../03-design-patterns/01-creational/builder-pattern.md) |
| Many parts notified when X changes; pub/sub | Observer | [observer](../03-design-patterns/03-behavioral/observer-pattern.md) |
| Add behavior dynamically, stack optional features | Decorator | [decorator](../03-design-patterns/02-structural/decorator-pattern.md) |
| Tree, nested containment (folders, comments, menus) | Composite | [composite](../03-design-patterns/02-structural/composite-pattern.md) |
| Incompatible interfaces, wrapping legacy or external API | Adapter | [adapter](../03-design-patterns/02-structural/adapter-pattern.md) |
| Simplify a subsystem behind one entry point | Facade | [facade](../03-design-patterns/02-structural/facade-pattern.md) |
| Control access (lazy load, permission, remote) | Proxy | [proxy](../03-design-patterns/02-structural/proxy-pattern.md) |
| Undo/redo, queue or log operations | Command | [command](../03-design-patterns/03-behavioral/command-pattern.md) |
| Request passes through handlers that process or forward | Chain of Responsibility | [chain](../03-design-patterns/03-behavioral/chain-of-responsibility.md) |
| Tangled many-to-many object coordination | Mediator | [mediator](../03-design-patterns/03-behavioral/mediator-pattern.md) |
| Save/restore previous state, snapshots | Memento | [memento](../03-design-patterns/03-behavioral/memento-pattern.md) |
| Same algorithm skeleton, a few steps vary by subtype | Template Method | [template method](../03-design-patterns/03-behavioral/template-method-pattern.md) |
| Traverse without exposing structure | Iterator | [iterator](../03-design-patterns/03-behavioral/iterator-pattern.md) |
| Many near-identical objects, memory pressure | Flyweight | [flyweight](../03-design-patterns/02-structural/flyweight-pattern.md) |
| Operation varies by type without polluting those classes | Visitor | [visitor](../03-design-patterns/03-behavioral/visitor-pattern.md) |
| Abstraction and implementation vary independently | Bridge | [bridge](../03-design-patterns/02-structural/bridge-pattern.md) |
| Clone an expensive configured instance | Prototype | [prototype](../03-design-patterns/01-creational/prototype-pattern.md) |
| Evaluate a mini grammar (rare) | Interpreter | [interpreter](../03-design-patterns/03-behavioral/interpreter-pattern.md) |

The table is organized by symptom, not alphabetically: read down the left column for phrasing that matches your Step 1 list or a Step 4 seam.

### The discipline half

Before adding pattern P: (1) can you point to the specific requirement line needing P's flexibility? No means do not add it. (2) If only one implementation exists and "might add more later" is the sole reason, that is still a valid requirement; add the interface but keep it to one method. (3) Would removing P make the design simpler with no loss against stated requirements? Then remove it. A design with zero patterns is a correct outcome for a simple prompt such as Tic-Tac-Toe.

State versus Strategy both use an interface plus interchangeable implementations. Ask who picks: if the object transitions between implementations based on its own history, it is State; if the caller chooses, it is Strategy.

## 3. Worked Numerical / Trace Example

Ride-sharing, carrying Steps 1 to 4:

| Candidate | Verdict | Reason |
|---|---|---|
| Strategy on `FareCalculator` | Confirmed | Requirement 4, "pluggable" |
| Singleton for `RideMatcher` | Conditional | Only if the interviewer confirms one global coordinator; do not add reflexively |
| Observer for live driver location | Deferred | No requirement yet; note "would add if requirements expand" |
| Factory for Driver/Rider | Rejected | No varying subtype; plain constructor |
| State for Trip lifecycle | Not yet | Enum plus guards until per-state side effects grow |

Result: 1 confirmed, 1 conditional, 1 deferred. That is a realistic, defensible output.

## 4. Minimal Code / Config / Execution Pattern

The confirmed pattern in code, with the caller choosing the algorithm (Strategy):

```java
interface FareCalculator { Money calculate(Trip trip); }

class FlatFareCalculator implements FareCalculator {
    public Money calculate(Trip t) { return new Money(500, "USD"); }
}
class SurgeFareCalculator implements FareCalculator {
    private final double multiplier;
    SurgeFareCalculator(double m) { this.multiplier = m; }
    public Money calculate(Trip t) { return new Money((long) (500 * multiplier), "USD"); }
}
```

Swapping `new FlatFareCalculator()` for `new SurgeFareCalculator(1.8)` requires no edit to `Trip`.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Force-fit pattern | Factory with one product | Pattern name matched, not need | Run the justification check |
| Singleton on every manager | Hidden global state, hard tests | Reflex | Add only when single instance is required |
| State confused with Strategy | Caller picks a "state" | Same shape | Ask who chooses the implementation |
| Speculative generalization | Multi-method interface for imagined variants | Over-engineering | One seam, one method |
| Pattern announced, not justified | "I'll use Strategy" with no reason | Memorized names | Cite the requirement line |

What breaks first in practice is credibility: naming patterns without tying them to a requirement reads as memorization. Saying "plain conditional is clearer here" signals judgment.

## 6. Interview Angles

**[Easy] Which pattern for "fare calculation must be pluggable"?**
Strategy: one interface, interchangeable implementations.
**Cross-questions to expect:** Strategy versus if/else?
**Trap:** Answering with the name and no justification.

**[Medium] State versus Strategy?**
Both swap implementations behind an interface. In State the object transitions itself based on history; in Strategy the caller selects. Trip status progression is State; the chosen fare type is Strategy.
**Cross-questions to expect:** When is an enum enough?
**Trap:** Treating them as synonyms.

**[Hard] The interviewer says "we might add notifications later". Add Observer now?**
Extensibility is a real requirement, so keep a single narrow seam, but do not build speculative infrastructure; defer until more than one listener exists.
**Cross-questions to expect:** How does this change at multiple listeners?
**Trap:** Building a full event bus preemptively.

## 7. Takeaways & Connections

- Lookup by symptom, then justify by requirement line; zero patterns can be correct.
- Previous: [Step 4](04-verbs-to-methods-and-interfaces.md). Next: [Step 6, Worked Example](06-worked-example-end-to-end.md).
- Pattern catalogue: [design patterns](../03-design-patterns/README.md). Framework: [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md). Solved combinations: [06-problems](../06-problems/README.md).
