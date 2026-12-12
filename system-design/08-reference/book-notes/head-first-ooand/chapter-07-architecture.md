---
module: "System Design / Reference"
topic: "Head First OOA&D"
subtopic: "Ch 7: risk-driven, architecture-first design"
difficulty: "advanced"
tags: ["08-reference", "system-design", "book-notes", "ooad"]
status: "unread"
---

# Chapter 7: Architecture

**The point.** With a large system, you cannot design everything, so decide what to design first. The chapter's answer is to build the architecturally significant parts first: the ones that shape most of the rest, are hard to change later, or carry the most risk. Architecture is the set of decisions that are expensive to reverse.

## Choosing what is significant

Rank features by three questions:

1. Is it central to what the system is? (Without it, the product is not the product.)
2. Is it a new or unclear problem for the team?
3. Is it hard to change later because other parts depend on it?

Anything answering yes to these is architectural. A feature that is trivial and isolated can wait.

## Reducing risk early

Risk is more than technical. Each feature has three kinds:

- **Scope**: you do not fully understand the requirement. Fix with more use cases.
- **Technology**: you do not know whether the approach works. Fix with a prototype.
- **Domain/integration**: it depends on someone else's system or rule. Fix by faking or contracting the boundary.

Tackle the scariest risk first so surprises come early, while there is time to react.

## Example

For a parking lot product with remote reservations, the significant bits are spot allocation (central, domain-heavy) and the reservation-versus-walk-in conflict (unclear, shapes the data model). The receipt printer and admin report can follow.

## What the book underplays

It treats architecture as modules and risk. Interviews also ask about data ownership, failure behaviour, and concurrency; allocate time for those after the structure is drawn.

## Where this shows up in the handbook

- Structuring a solution: [clean architecture](../../../06-lld/05-architecture-and-data/01-clean-architecture.md), [API design for LLD](../../../06-lld/05-architecture-and-data/02-api-design-for-lld.md)
- Contention on shared state: [concurrency in LLD](../../../06-lld/04-concurrency/README.md)
- High-level counterpart: [scaling](../../../03-scaling/README.md)
- Previous: [Chapter 6](chapter-06-solving-really-big-problems.md); next: [Chapter 8](chapter-08-design-principles.md)
