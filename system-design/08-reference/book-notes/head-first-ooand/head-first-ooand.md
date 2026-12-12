---
module: "System Design / Reference"
topic: "Head First OOA&D"
subtopic: "One-page overview"
difficulty: "beginner"
tags: ["08-reference", "system-design", "book-notes", "ooad"]
status: "unread"
---

# Head First OOA&D: One-Page Overview

**The point.** The book teaches a repeatable loop for turning a vague customer wish into a design that survives change: capture what the user wants, derive objects from that text, find what varies, build the risky core first, and test against the original use cases. It uses Java and UML-lite diagrams and one long running story, but the sequence transfers to any language. For interviews it covers the analysis stage of LLD: everything before you start typing classes.

## The arc

- **[Ch 0 Introduction](chapter-00-introduction.md)**: design is learned by changing a system; read the book as a workout, not a reference.
- **[Ch 1 Well-designed apps rock](chapter-01-well-designed-apps-rock.md)**: working software is step one; step two is encapsulating what varies and delegating, so the next change is local.
- **[Ch 2 Gathering requirements](chapter-02-gathering-requirements.md)**: a feature list plus use cases with main and alternate flows; verify them with the customer.
- **[Ch 3 Requirements change](chapter-03-requirements-change.md)**: update the use case first, and let the diff tell you which classes to edit.
- **[Ch 4 Analysis](chapter-04-analysis.md)**: textual analysis. Nouns suggest classes, verbs suggest methods, then prune.
- **[Ch 5 Good design = flexible software](chapter-05-good-design-flexible-software.md)**: commonality and variability analysis. Shared parts go up, varying parts become swappable objects; composition beats subclass explosion.
- **[Ch 6 Solving really big problems](chapter-06-solving-really-big-problems.md)**: features, use case diagram, then split the system into modules you can analyze independently.
- **[Ch 7 Architecture](chapter-07-architecture.md)**: build the central, unclear, hard-to-change parts first, and burn down scope, technology and integration risk early.
- **[Ch 8 Design principles](chapter-08-design-principles.md)**: OCP, DRY, SRP, LSP, delegation as review questions on your own design.
- **[Ch 9 Iterating and testing](chapter-09-iterating-and-testing.md)**: choose feature-driven or use-case-driven iteration and derive tests from the use cases.
- **[Ch 10 The OOA&D lifecycle](chapter-10-the-ooad-lifecycle.md)**: the whole loop end to end; it is repeated, not one-shot.

## The loop as an interview script

1. Ask clarifying questions and list features (Ch 2).
2. Write two or three use cases with alternates (Ch 2, 3).
3. Extract nouns and verbs, prune, assign behaviour to data owners (Ch 4).
4. Name what varies and give it an interface (Ch 5).
5. Say what you would build first and why (Ch 7).
6. Review against SOLID (Ch 8).
7. Describe tests for the alternate paths (Ch 9).

## Where it is weak

- No concurrency, persistence, or scale. For a parking lot with many gates, add locking and storage from the handbook.
- Heavy on class diagrams; modern interviews want code or interface sketches.
- Assumes a reachable customer.

## Where this shows up in the handbook

- Step-by-step methodology: [01 decomposition](../../../06-lld/00-methodology/01-problem-decomposition.md), [02 nouns to classes](../../../06-lld/00-methodology/02-nouns-to-classes.md), [03 relationships and UML](../../../06-lld/00-methodology/03-relationships-and-uml.md), [04 verbs to methods](../../../06-lld/00-methodology/04-verbs-to-methods-and-interfaces.md), [05 spotting the pattern](../../../06-lld/00-methodology/05-spotting-the-pattern.md), [06 worked example](../../../06-lld/00-methodology/06-worked-example-end-to-end.md), [07 interview playbook](../../../06-lld/00-methodology/07-interview-playbook.md)
- Principles: [SOLID](../../../06-lld/02-solid-principles/README.md), [OOP principles](../../../06-lld/01-oop-fundamentals/principles.md)
- Practice: [parking lot](../../../06-lld/06-problems/01-core-problems/01-design-parking-lot.md)
- Chapter index: [README](README.md)
