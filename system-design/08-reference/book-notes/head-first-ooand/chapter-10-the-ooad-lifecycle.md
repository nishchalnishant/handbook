---
module: "System Design / Reference"
topic: "Head First OOA&D"
subtopic: "Ch 10: the full OOA&D lifecycle"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "ooad"]
status: "unread"
---

# Chapter 10: The OOA&D Lifecycle

**The point.** The last chapter runs a complete project through every earlier technique on a transit-style problem and shows the order they are used in. The takeaway is that the techniques form a loop you can repeat, not a waterfall, and each step feeds the next.

## The loop, one line each

1. **Features**: list what the system must do.
2. **Use cases**: for each goal, a main path and alternates.
3. **Break the problem**: modules from the domain's own structure.
4. **Commonality and variability**: find the shared core and the plug-in points.
5. **Architecture**: build the risky, central parts first.
6. **Class design and principles**: apply OCP, SRP, DRY, LSP and check against use cases.
7. **Iterate and test**: pick feature- or use-case-driven, repeat.

## Applying it to a library system

Features: search, lend, return, reserve, fine. Use case "return an overdue item" has an alternate "item damaged". Modules: Catalog, Lending, Billing. Variability: fine rules by member type, item type. Architecture risk: the reserve-while-lent race. Design: `FinePolicy` strategy, `Item` states. Tests: from use-case steps. That is the entire interview answer in compressed form.

## Where the book stops

It is silent on persistence, concurrency, and deployment, and its UML-heavy style is lighter in modern practice. It also assumes you have a customer to ask. In an interview the interviewer is that customer; ask early.

## Reading tip

Do one pass of the whole loop on a small problem (vending machine, parking lot) in 45 minutes rather than re-reading chapters.

## Where this shows up in the handbook

- The loop in interview form: [worked example end to end](../../../06-lld/00-methodology/06-worked-example-end-to-end.md), [interview playbook](../../../06-lld/00-methodology/07-interview-playbook.md)
- Problems to run it on: [LLD problems](../../../06-lld/06-problems/README.md), [vending machine](../../../06-lld/06-problems/01-core-problems/04-design-vending-machine.md)
- Previous: [Chapter 9](chapter-09-iterating-and-testing.md); index: [README](README.md); overview: [one-page summary](head-first-ooand.md)
