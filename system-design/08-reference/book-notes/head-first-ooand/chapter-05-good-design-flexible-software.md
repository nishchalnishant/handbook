---
module: "System Design / Reference"
topic: "Head First OOA&D"
subtopic: "Ch 5: commonality, variability, composition"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "ooad"]
status: "unread"
---

# Chapter 5: Good Design = Flexible Software

**The point.** After the first classes exist, the question is where they will break. The chapter introduces commonality and variability analysis: list what all the variants share and what differs, then give the shared part to a base abstraction and the differing part to something swappable. This is the move that turns a class diagram into a flexible design.

## Commonality and variability

- Commonality: behaviour or data every variant has. It goes in a base class or interface.
- Variability: what changes between variants. Pull it out so adding a variant never edits existing code.
- Rule of thumb: if you find yourself subclassing to get a different value of a property, make the property an object or a field instead.

## Class explosion and the fix

Library items: book, DVD, magazine, each with standard and premium member rules. Subclassing by every combination gives `PremiumBook`, `StandardDVD`... and the count multiplies. Separate the axes: `Item` has a `media_type`, `Member` has a `LendingPolicy`. Composition grows additively where inheritance grows multiplicatively.

```python
class LendingPolicy:
    def loan_days(self, item) -> int: raise NotImplementedError
class StandardPolicy(LendingPolicy):
    def loan_days(self, item): return 7 if item.kind == "dvd" else 14
class Member:
    def __init__(self, policy: LendingPolicy): self.policy = policy
```

## Related ideas the chapter leans on

- Delegate instead of inherit when behaviour is selected at runtime.
- Prefer interfaces to concrete types in signatures.
- Only abstract after you have seen two or more concrete cases; one case is a guess.

## When not to

If a property will never vary (a coin always has two faces), keep it a plain field. Extra indirection hurts reading.

## Where this shows up in the handbook

- Recognizing the recurring shapes: [spotting the pattern](../../../06-lld/00-methodology/05-spotting-the-pattern.md), [strategy pattern](../../../06-lld/03-design-patterns/03-behavioral/strategy-pattern.md), [bridge pattern](../../../06-lld/03-design-patterns/02-structural/bridge-pattern.md)
- Composition vs inheritance: [OOP principles](../../../06-lld/01-oop-fundamentals/principles.md)
- Interfaces from verbs: [verbs to methods and interfaces](../../../06-lld/00-methodology/04-verbs-to-methods-and-interfaces.md)
- Previous: [Chapter 4](chapter-04-analysis.md); next: [Chapter 6](chapter-06-solving-really-big-problems.md)
