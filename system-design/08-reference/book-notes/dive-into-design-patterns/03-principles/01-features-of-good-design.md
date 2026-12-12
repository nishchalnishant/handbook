---
module: "System Design / Reference"
topic: "Dive Into Design Patterns: Features of Good Design"
subtopic: "Code reuse levels, extensibility, why requirements change"
difficulty: "beginner"
tags: ["system-design", "08-reference", "design-principles", "book-notes"]
status: "unread"
---

# Features of Good Design

**The point.** The book names two measures of a good design: how reusable the parts are, and how cheaply it absorbs change. Everything in the next two chapters (principles, SOLID) is a tactic for improving one of these.

## Reuse

Reuse cuts cost and time to market, but moving code into a new context fails for predictable reasons: tight coupling, dependence on concrete classes, hard-coded operations. Gamma's three levels of reuse are a handy frame:

| Level | Unit | Risk |
|---|---|---|
| Classes | libraries, containers | low |
| Patterns | how a few classes cooperate | low; you reuse the idea, not the code |
| Frameworks | whole set of abstractions, with inversion of control ("don't call us, we'll call you") | high; large investment and lock-in |

Patterns sit in the middle, which is their appeal: more reach than a single class, much less commitment than a framework. The tradeoff is added indirection; flexible parts are more complicated parts.

## Extensibility

Change is the default. Three recurring causes:

1. You understand the problem better after building the first version.
2. Something external moves: a platform dies, an API is deprecated, a regulation lands.
3. Stakeholders see the working product and ask for more.

The consequence for design is to leave seams where change is likely, not everywhere. Guessing every seam produces the over-engineering the book itself warns about in the SOLID chapter.

## Where this shows up in the handbook

- [Principles](../../../../06-lld/01-oop-fundamentals/principles.md), [Clean architecture](../../../../06-lld/05-architecture-and-data/01-clean-architecture.md)
- Previous: [Why learn patterns](../02-patterns-intro/02-why-should-i-learn-patterns.md). Next: [Design principles](02-design-principles.md)
