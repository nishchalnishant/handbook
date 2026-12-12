---
module: "System Design / Low-Level Design"
topic: "Problem Decomposition"
subtopic: "Five clarifying-question categories and the numbered requirements list"
prerequisites: ["README.md"]
difficulty: "beginner"
tags: ["06-lld", "methodology", "requirements", "clarifying-questions"]
status: "unread"
---

# Step 1: Problem Decomposition

```mermaid
flowchart LR
    P["One-line prompt"] --> Q["Five question categories"]
    Q --> A["Answers and stated assumptions"]
    A --> R["Numbered requirements list"]
    R --> N["Step 2: nouns to classes"]
```

## 1. The Problem & Intuition

Every LLD prompt ("design a parking lot", "design Splitwise") is deliberately underspecified. A candidate who starts drawing classes from the raw prompt commits to a model built on guesses, and at minute 25 a constraint surfaces ("a driver can reject a match") that invalidates the diagram from minute 10. Redesigning mid-interview is the single most common way a round collapses, and it is entirely avoidable by spending three to five minutes of a 45-minute round scoping the problem first.

The mental model: the requirements list is a contract. Every class, arrow, and pattern you add later must trace back to one numbered line. A class that maps to no line is either a missing requirement you should state out loud, or over-engineering. This lesson produces that contract; [Step 2](02-nouns-to-classes.md) mines it for classes.

## 2. First-Principles Mechanics

### The five fixed categories

Ask from all five categories every time. The specific questions change per domain; the categories do not.

| Category | Questions it forces | Typical parking-lot / ride-share example |
|---|---|---|
| Scope | Single instance or many? What is explicitly out of scope? Library, service, or full app? | One lot, no payments, no admin panel |
| Actors | Who or what interacts? Do actors have different permissions? | Rider and Driver only; external payment gateway out of scope |
| Core flow | What is the happy-path sequence and what triggers each step (user, timer, external event)? | request, match, accept/reject, start, end, fare |
| Constraints and edge cases | What happens when a resource is exhausted? Which business rules vary and which are fixed versus pluggable? | No driver available: time out after N seconds, notify rider |
| Non-functional | Concurrency on shared state? Rough scale (affects data structure choice)? What does "if we add X later" hint at? | Matching must not serialize on one global lock; surge pricing later |

The non-functional category is the one candidates skip most and interviewers care about most. It is where Strategy, Observer, and thread-safety requirements originate. "Pluggable pricing" is a request for the Strategy pattern, stated as a requirement instead of a pattern name. If the interviewer stays silent on a question, that means "use reasonable judgment": state your assumption out loud and move on.

A parking lot shows the same pattern at small scale. "Does a motorcycle take a car-sized spot?" and "Is pricing per hour or per day-slab?" look like trivia, but the first decides whether `Spot` needs a size and the second decides whether pricing is a Strategy. Every answer should either add a requirement line or remove a class from consideration.

### From answers to a requirements list

The deliverable of Step 1 is a flat, numbered list of roughly 8 to 12 concrete lines. If you cannot write that list, you are not ready to draw classes; go back and ask more. Each line should be testable: a reader should be able to say whether a design satisfies it.

## 3. Worked Numerical / Trace Example

Running example for Steps 1 to 5: "Design a ride-sharing service."

| Category | Question | Answer |
|---|---|---|
| Scope | Single city or multi-region? | Single city, no geo-sharding |
| Scope | Rider and driver apps, or just the backend? | Matching and trip lifecycle only |
| Actors | Dispatcher or admin role? | Rider and Driver only |
| Core flow | Walk me through one trip. | Rider requests, nearest available driver matched, driver accepts/rejects, trip starts, trip ends, fare calculated |
| Constraints | No driver available? | Request times out after N seconds, rider notified |
| Constraints | Fare fixed or extensible? | Will need surge pricing, make it swappable |
| Constraints | Can a driver reject? | Yes, retry with next-nearest driver |
| Non-functional | Concurrent requests? | No literal scale target, but matching must not block on one global lock |

The resulting requirements list:

1. System matches one rider to one nearest available driver per request.
2. Driver can accept or reject; on reject, retry with next-nearest driver.
3. Request times out after N seconds with no match; rider is notified.
4. Fare calculation is pluggable (flat rate now, surge later).
5. Trip lifecycle: requested, matched, in-progress, completed or cancelled.
6. Matching must not serialize on a single lock across all requests.
7. Out of scope: payments, multi-city, driver onboarding.

Two answers already point forward. "Make it swappable" is a direct Strategy signal on fare calculation (see [Step 5](05-spotting-the-pattern.md)). The reject-and-retry rule means `Driver` needs an availability status, which becomes a State candidate only if transitions carry side effects; otherwise a plain enum suffices (see [Step 2](02-nouns-to-classes.md)).

## 4. Minimal Code / Config / Execution Pattern

There is no code in Step 1, but the requirements list is best captured as a structured checklist you can literally type into the shared doc at the top of the round. Keeping it in code-comment form makes it survive into the final solution.

```java
/*
 * REQUIREMENTS (ride-sharing)
 * R1 match one rider to nearest available driver
 * R2 driver accept/reject, retry on reject
 * R3 timeout after N seconds, notify rider
 * R4 fare pluggable (flat now, surge later)  -> Strategy
 * R5 trip lifecycle REQUESTED..COMPLETED/CANCELLED
 * R6 no single global matching lock
 * OUT: payments, multi-city, onboarding
 */
```

The list also gives you an exit check at minute 40: read it top to bottom and confirm each line is satisfied by a named class or method. Later, annotate each class with the requirement ids it serves (`// serves R4`). That is how you prove traceability at the end.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Designing from the raw prompt | Diagram rewritten at minute 25 | Constraints discovered late | Spend 3-5 minutes on the five categories first |
| Over-generalizing past a firm answer | `List<ParkingLot>` when told "just one" | Not listening; reads as poor judgment | Honor stated constraints; note extensions verbally |
| Silent assumptions | Interviewer disagrees at the end | Ambiguity resolved privately | Say "I'll assume one active trip per rider, tell me if wrong" |
| Skipping non-functional | No place for Strategy, Observer, locks | Category felt like HLD territory | Always ask concurrency and extensibility |
| Endless questioning | No time left for code | No time box | Cap at 5 minutes; write the list, then move |

What breaks first in practice is time, not knowledge: candidates either skip Step 1 entirely or let it run to ten minutes. The five categories exist so you finish in a predictable few minutes and can show the list on the board as evidence.

## 6. Interview Angles

**[Easy] What do you do first when given "Design a parking lot"?**
Ask clarifying questions across scope, actors, core flow, constraints, and non-functional concerns, then write a numbered requirements list. Only then identify classes.
**Cross-questions to expect:** How long do you spend on this? What if the interviewer won't answer?
**Trap:** Jumping straight to "I'll have a ParkingLot, a Floor, and a Spot class."

**[Medium] The interviewer says "use your judgment" on a question. What now?**
State the assumption explicitly ("one active trip per rider") and record it in the requirements list so it can be revisited cheaply.
**Cross-questions to expect:** What if the assumption turns out wrong at minute 30? (Change the model visibly; see [Step 7](07-interview-playbook.md).)
**Trap:** Guessing silently, which turns a cheap clarification into a late redesign.

**[Hard] How do you decide which requirements imply a design pattern?**
Look for phrases describing variation: "pluggable", "swappable", "we may add more later" signal an interface seam (Strategy, Factory); "notify multiple parts" signals Observer; "behaves differently by status with transitions" signals State. The non-functional category is where most of these surface.
**Cross-questions to expect:** What if the requirement is hypothetical? What if there is only one implementation today?
**Trap:** Adding a pattern because the problem is "usually solved with" it, with no requirement line to justify it.

## 7. Takeaways & Connections

- The requirements list (8-12 numbered, testable lines) is the Step 1 deliverable; every later class traces to a line.
- Five categories, every problem: scope, actors, core flow, constraints, non-functional.
- Silence means state your assumption aloud; firm constraints must not be over-generalized.
- Next: [Step 2, Nouns to Classes](02-nouns-to-classes.md). Canonical framework: [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md). Related: [YAGNI and principles](../01-oop-fundamentals/principles.md), [Strategy](../03-design-patterns/03-behavioral/strategy-pattern.md).
