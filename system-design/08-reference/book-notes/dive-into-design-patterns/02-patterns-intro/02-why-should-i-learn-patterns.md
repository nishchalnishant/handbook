---
module: "System Design / Reference"
topic: "Dive Into Design Patterns: Why Learn Patterns"
subtopic: "Patterns as a toolkit and a shared vocabulary"
difficulty: "beginner"
tags: ["system-design", "08-reference", "design-patterns", "book-notes"]
status: "unread"
---

# Why Learn Patterns

**The point.** You can ship code for years without knowing a single pattern name, and you will probably reinvent a few anyway. The case for learning them is practical: they are tested answers to recurring problems, and they give a team a one-word way to describe a design.

## Two reasons

1. **Toolkit.** Even if a given problem never reaches you, working through patterns trains you to separate what varies from what stays, to depend on interfaces, and to prefer composition. Those habits transfer.
2. **Shared vocabulary.** "Wrap the payment SDK in an Adapter and put a Decorator on it for retries" conveys a structure in one sentence, in code review and in an interview alike.

A caveat the book underplays: a pattern applied without a real variation point only adds classes. Reach for one when a requirement actually changes along that axis.

## Where this shows up in the handbook

- [Design patterns overview](../../../../06-lld/03-design-patterns/README.md), [Interview playbook](../../../../06-lld/00-methodology/07-interview-playbook.md)
- Previous: [What is a design pattern](01-what-is-a-design-pattern.md). Next: [Features of good design](../03-principles/01-features-of-good-design.md)
