---
module: "System Design / Reference"
topic: "Head First OOA&D"
subtopic: "Ch 6: big problems, feature lists, domain decomposition"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "ooad"]
status: "unread"
---

# Chapter 6: Solving Really Big Problems

**The point.** A problem too big for one use case needs to be cut into pieces you can reason about. The chapter's recipe: list features, group them, find the use cases, then break the system into modules whose internals you can work out separately. In an interview this is how you survive prompts like "design an airline booking system" in 45 minutes.

## The decomposition chain

1. **Feature list.** What does the system have to do? Aim for verbs.
2. **Use case diagram.** Actors outside, use cases inside the boundary, to see who touches what.
3. **Break into modules.** Two common cuts: by functionality (booking, payments, notifications) and by domain objects (flights, seats, passengers). The book prefers cutting along the problem's own structure.
4. **Domain analysis.** For each module, check that its use cases and objects make sense together. Draw the domain objects and their relations.
5. **Commonality and variability** per module, as in Chapter 5.

## Worked cut

Prompt: a library network with branches. Features: search catalog, reserve across branches, lend, return, fines, transfer between branches. Modules: Catalog, Lending, Reservations, Transfers, Billing. The graph of "who calls whom" shows Lending and Reservations share `Item` availability, so availability becomes an explicit owned concept in Catalog rather than a boolean copied around.

## Pitfalls

- Decomposing by technical layer too early (all the controllers, all the DAOs) hides the domain.
- Over-decomposing into ten modules for a whiteboard problem. Three to five is usually enough.
- Skipping the use case diagram and discovering a missing actor late.

## Where this shows up in the handbook

- Same chain, interview-sized: [problem decomposition](../../../06-lld/00-methodology/01-problem-decomposition.md)
- Fully worked: [worked example end to end](../../../06-lld/00-methodology/06-worked-example-end-to-end.md)
- Scaling the same idea up: [clean architecture](../../../06-lld/05-architecture-and-data/01-clean-architecture.md)
- Previous: [Chapter 5](chapter-05-good-design-flexible-software.md); next: [Chapter 7](chapter-07-architecture.md)
