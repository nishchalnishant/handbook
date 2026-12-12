---
module: "System Design / Low-Level Design"
topic: "Practice Drills"
subtopic: "Tiered timed prompts with self-check problems"
prerequisites: ["07-interview-playbook.md"]
difficulty: "intermediate"
tags: ["06-lld", "methodology", "practice", "drills"]
status: "unread"
---

# Step 8: Practice Drills

```mermaid
flowchart LR
    T1["Tier 1: 20 min"] --> T2["Tier 2: 30 min"] --> T3["Tier 3: 40 min"] --> T4["Tier 4: no answer key"]
```

## 1. The Problem & Intuition

A playbook you have only read decays within a week, because the failure under interview pressure is sequencing, not knowledge. [Step 7](07-interview-playbook.md) described the clock; the skill only forms by running the process under it without a worked example in front of you. These drills are prompts only. Do not open a self-check problem until you have produced your own full output, otherwise you are reading, not practicing.

## 2. First-Principles Mechanics

### How to run a drill

1. Set a timer for the tier.
2. Write the requirements list (Step 1) from the prompt alone; invent clarifying answers solo, or have a friend play interviewer.
3. Produce the class table (Step 2), diagram with cardinality (Step 3), method table with interfaces flagged (Step 4), and pattern list with one-sentence justifications (Step 5).
4. Stop the timer.
5. Open the self-check and compare structure: similar entity set? Every pattern justified? Did the solved version reveal something you missed?

### Tier 1: 20 minutes (speed on Steps 1-3)

1. Tic-Tac-Toe on an NxN board for two players. Self-check: [Tic-Tac-Toe](../06-problems/01-core-problems/03-design-tic-tac-toe.md)
2. Vending Machine with states idle, selecting, dispensing, out-of-stock. Self-check: [Vending Machine](../06-problems/01-core-problems/04-design-vending-machine.md)
3. ATM with PIN validation, balance, denomination withdrawal, insufficient funds or cash. Self-check: [ATM](../06-problems/02-frequent-problems/12-design-atm.md)

### Tier 2: 30 minutes (one clear pattern)

4. Rate Limiter library with fixed window, sliding window, token bucket. Self-check: [Rate Limiter](../06-problems/01-core-problems/02-design-rate-limiter.md)
5. Elevator System, multiple elevators and floors. Self-check: [Elevator](../06-problems/02-frequent-problems/09-design-elevator-system.md)
6. Notification System over email, SMS, push, channel selectable and extensible. Self-check: [Notification](../06-problems/02-frequent-problems/16-design-notification-system.md)
7. Logger Library with a configurable handler chain (level filter, formatter, sink). Self-check: [Logger](../06-problems/03-domain-specific/19-design-logger-library.md)

### Tier 3: 40 minutes (ambiguous, multi-pattern, concurrency)

8. Splitwise with equal, exact, percentage splits and minimal-transaction settlement. Self-check: [Splitwise](../06-problems/01-core-problems/05-design-splitwise.md)
9. Coupon/Discount System with stacking, mutual exclusion, per-type eligibility. Self-check: [Coupon](../06-problems/02-frequent-problems/17-design-coupon-system.md)
10. Ride-Sharing with matching, trip lifecycle, swappable fares, concurrent requests. Self-check: [Ride Sharing](../06-problems/03-domain-specific/22-design-ride-sharing.md)
11. Concurrent LRU Cache, thread-safe, O(1) get/put. Self-check: [Concurrent LRU](../06-problems/04-advanced-niche/35-design-concurrent-lru-cache.md)

### Tier 4: no answer key

12. Food-ordering kitchen display: orders from dine-in and delivery apps routed to kitchen stations, staff mark items ready, new channels addable without touching routing.
13. Document version-control mini-system: revisions, diff between any two, rollback.
14. Multi-sport scoreboard: basketball, soccer, tennis with different scoring and game-over rules, one common display.

With no key, self-check against the [Pattern Justification Check](05-spotting-the-pattern.md#the-discipline-half) and the [Method Ownership Test](04-verbs-to-methods-and-interfaces.md#2-first-principles-mechanics): does every class, relationship, and pattern trace to a requirement line?

## 3. Worked Numerical / Trace Example

Scoring a Tier 2 drill (Notification System, 30 minutes) against the checklist:

| Check | Expected from solved version | Your result |
|---|---|---|
| Requirements captured | channel selectable, new channels addable | list has both lines |
| Entities | Notification, Channel (interface), Recipient | count yours |
| Pattern | Strategy on channel, justified by "addable later" | one-sentence reason stated |
| Rejected | Singleton/Factory unless required | rejections named aloud |
| Time | under 30 minutes | record actual |

A 30-minute budget that works for most Tier 2 prompts:

| Step | Output | Minutes | Running total |
|---|---|---|---|
| 1. Requirements | R1..Rn list, clarifying answers | 5 | 5 |
| 2. Nouns to classes | Class table with entity/VO/enum tags | 5 | 10 |
| 3. Relationships | Diagram with cardinality | 5 | 15 |
| 4. Verbs to methods | Method table, interfaces flagged | 7 | 22 |
| 5. Patterns | Pattern list with reasons, rejections | 5 | 27 |
| Buffer | One extension test (add a channel) | 3 | 30 |

Track minutes per step across drills; the goal is Step 1 under 5 minutes by Tier 2. If Step 4 regularly overruns, your Step 2 class table is probably too large, so cut classes that own no method before moving on.

## 4. Minimal Code / Config / Execution Pattern

A drill output template to fill in each time:

```text
REQUIREMENTS: R1..Rn (each testable)
CLASSES:      name | entity/VO/enum/attr | why
RELATIONS:    A -> B | type | cardinality | which question fired
METHODS:      verb | owner | signature | interface?
PATTERNS:     pattern | requirement line | one-sentence reason
REJECTED:     pattern | why not
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Skipped Step 1 | Naming classes immediately | Time pressure | Write the list first; it saves time later |
| Pattern without reason | Cannot state justification later | Memorized names | Write the one-liner at the moment you add it |
| Over-engineering | Extra class the solved version lacks | Speculation | Decide: wrong, or valid reading of ambiguity |
| Missed pattern | Solved version uses one you did not | Under-weighted trigger phrase | Re-read the signal table row |
| Peeking early | Drill feels easy | Opened self-check first | Produce full output first |

What breaks first in practice is Step 1 under time pressure; it costs more time later than it saves.

## 6. Interview Angles

**[Easy] How do you practice LLD effectively?**
Time-box, work from the prompt alone, produce all five step outputs, then compare with a solved version.
**Cross-questions to expect:** How often? Solo or paired?
**Trap:** Reading solutions without attempting.

**[Medium] Your design differs from the reference. Wrong?**
Not necessarily; check whether every class and pattern traces to a requirement, and whether the difference is over-engineering or a valid reading of ambiguity.
**Cross-questions to expect:** How do you tell?
**Trap:** Matching class names rather than reasoning.

**[Hard] No answer key exists. How do you validate?**
Trace each element to a requirement line, re-run the justification check and ownership test, and test extension: add a new requirement and see whether the model absorbs it without restarting.
**Cross-questions to expect:** What extension would you test?
**Trap:** Declaring done without an extension test.

## 7. Takeaways & Connections

- Drills are only valuable timed and unscripted; compare structure, not names.
- Drills pair with the [OOP fundamentals](../01-oop-fundamentals/README.md) and [SOLID](../02-solid-principles/README.md) lessons: when a self-check differs from your design, the cause is usually a principle from those lessons.
- Previous: [Step 7](07-interview-playbook.md). This ends the methodology sequence; return to the [methodology overview](README.md), the [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md), and the [solved problems](../06-problems/README.md).
