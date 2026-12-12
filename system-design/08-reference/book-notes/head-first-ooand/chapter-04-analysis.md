---
module: "System Design / Reference"
topic: "Head First OOA&D"
subtopic: "Ch 4: textual analysis, nouns to classes, verbs to methods"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "ooad"]
status: "unread"
---

# Chapter 4: Analysis

**The point.** Once you have use cases, you need classes. The book's technique is deliberately mechanical: read the use case text, underline nouns as class candidates, and look at verbs as the operations those classes must perform. It is a starting heuristic, not a full method, but it stops you inventing objects from thin air.

## Textual analysis, step by step

1. Write the use case in plain sentences.
2. Mark nouns. Each is a candidate class or an attribute.
3. Mark verbs. Each belongs to an object that has the data to do it, or is a message between two objects.
4. Prune: drop synonyms, things outside the system, and nouns that are only attributes.
5. Check that every use-case step has a home.

Take: "A driver takes a ticket at the entry gate; the system assigns the nearest free compact spot." Nouns: driver, ticket, gate, spot. Verbs: take, assign. `Driver` is an actor, probably not a class. `Spot` holds size and state; `Ticket` holds entry time. Who does "assign nearest"? Not `Spot`, because it does not know about other spots. A `ParkingLot` (or an allocation strategy) does.

## Pitfalls

- Nouns can be attributes (`plate_number` is a string, not a class) until behaviour appears.
- Verbs belong where the data lives, not where the verb sounds natural.
- A class that is only a bag of getters is a smell: the behaviour is somewhere else.

## Domain model

The output is a small class diagram with relationships (has-a, is-a, uses), not a final design. Keep it on a page. Class diagrams are communication, not a deliverable.

## Where this shows up in the handbook

- The full technique: [nouns to classes](../../../06-lld/00-methodology/02-nouns-to-classes.md), [verbs to methods and interfaces](../../../06-lld/00-methodology/04-verbs-to-methods-and-interfaces.md)
- Drawing the result: [relationships and UML](../../../06-lld/00-methodology/03-relationships-and-uml.md), [UML diagrams](../../../06-lld/01-oop-fundamentals/uml-diagrams.md)
- Applied: [design a parking lot](../../../06-lld/06-problems/01-core-problems/01-design-parking-lot.md)
- Previous: [Chapter 3](chapter-03-requirements-change.md); next: [Chapter 5](chapter-05-good-design-flexible-software.md)
