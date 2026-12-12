---
module: "System Design / Reference"
topic: "Dive Into Design Patterns: What Is a Design Pattern"
subtopic: "Pattern vs algorithm, anatomy, classification, GoF history"
difficulty: "beginner"
tags: ["system-design", "08-reference", "design-patterns", "book-notes"]
status: "unread"
---

# What Is a Design Pattern

**The point.** A pattern is a named, reusable shape of solution to a recurring design problem, not code you import. You read the description, then write an implementation that fits your own program. That is also why two correct implementations of the same pattern can look quite different.

## Pattern vs algorithm

An algorithm is a precise list of steps (sorting, Dijkstra) that produces the same code every time. A pattern describes the structure and the intent; the order in which you build it is your call. Recipe versus floor plan.

## Anatomy of a pattern description

Catalogs usually give: intent (problem and solution in a line), motivation, structure (participants and how they relate), and a code sample. Better catalogs add applicability, implementation steps, and relations to other patterns. The last is the part worth studying most, because exam-style questions ask "why Strategy and not State?".

## Classification

By scale:

| Level | Example | Scope |
|---|---|---|
| Idiom | RAII, try-with-resources | one language |
| Design pattern | Observer, Adapter | a few classes |
| Architectural pattern | layered, event-driven, CQRS | a whole application |

By intent, the three GoF families:

- **Creational:** how objects get made, without hard-coding concrete classes.
- **Structural:** how objects and classes assemble into larger structures.
- **Behavioral:** how objects divide responsibility and communicate.

## Where patterns came from

Christopher Alexander described patterns for buildings and towns. In 1994 Gamma, Helm, Johnson and Vlissides (the "Gang of Four") applied the idea to object-oriented software and catalogued 23 patterns. Nobody invents a pattern; someone notices a solution keeps recurring and gives it a name.

## Where this shows up in the handbook

- [Design patterns overview](../../../../06-lld/03-design-patterns/README.md), [Spotting the pattern](../../../../06-lld/00-methodology/05-spotting-the-pattern.md)
- Previous: [Relations between objects](../01-oop/03-relations-between-objects.md). Next: [Why learn patterns](02-why-should-i-learn-patterns.md)
