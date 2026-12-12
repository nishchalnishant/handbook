---
module: "System Design / Reference"
topic: "Dive Into Design Patterns: What to Study Next"
subtopic: "Study path after the catalog: refactoring to patterns, practice problems"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "book-notes"]
status: "unread"
---

# What to Study Next

**The point.** The book ends by pointing past itself: the catalog is a starting set, and the skill that matters is spotting when a pattern fits. Reading all 22 chapters is the easy half. The other half is practice, so this note lists a study order using material already in this handbook.

## Suggested order

1. **Re-implement five patterns from memory** in your interview language: Strategy, Factory Method, Observer, Decorator, Builder. Compare against the [06-lld pattern lessons](../../../06-lld/03-design-patterns/README.md) and note what you forgot.
2. **Read the patterns you have not met.** The book covers 22 of the 23 GoF patterns; Interpreter is missing, and the handbook has it: [Interpreter](../../../06-lld/03-design-patterns/03-behavioral/interpreter-pattern.md).
3. **Solve LLD problems** and name the patterns you used: [LLD problems](../../../06-lld/06-problems/README.md). Start with the core set, then the frequent set.
4. **Practice spotting patterns from vague requirements** with [Spotting the pattern](../../../06-lld/00-methodology/05-spotting-the-pattern.md) and the [Practice drills](../../../06-lld/00-methodology/08-practice-drills.md).
5. **Learn the refactoring direction.** Patterns are often reached by refactoring working code rather than designed up front. Joshua Kerievsky's *Refactoring to Patterns* is the standard text. Start from a smell (long conditional, duplicated subclass logic) and refactor toward Strategy, State or Template Method. Handbook lessons mention these moves in [SRP](../../../06-lld/02-solid-principles/01-single-responsibility.md) and [OCP](../../../06-lld/02-solid-principles/02-open-closed.md).
6. **Revise with the cheat tools** in this book: [Mnemonics](08-mnemonics-cheatsheet.md) and [Interview relevance](09-sde3-interview-relevance.md).

## Where this shows up in the handbook

- [LLD overview](../../../06-lld/README.md), [LLD problems](../../../06-lld/06-problems/README.md)
- Previous: [Behavioral overview](06-behavioral/00-behavioral-overview.md). Next: [Mnemonics](08-mnemonics-cheatsheet.md). Index: [book README](README.md)
