---
module: "System Design / Reference"
topic: "Dive Into Design Patterns: Relations Between Objects"
subtopic: "Dependency, association, aggregation, composition, UML arrows"
difficulty: "beginner"
tags: ["system-design", "08-reference", "oop", "uml", "book-notes"]
status: "unread"
---

# Relations Between Objects

**The point.** Class diagrams in LLD interviews are mostly arrows, and each arrow claims a specific degree of coupling. The book orders the relations from weakest to strongest. If you can state what changes when A depends on B, you can read any diagram and pick the loosest relation that still works.

## From weakest to strongest

| Relation | Plain meaning | UML | Fails when |
|---|---|---|---|
| Dependency | A uses B's name somewhere (parameter, local, `new`) | dashed arrow | B's signature changes |
| Association | A holds a lasting link to B (usually a field) | solid arrow | B changes, and A always has it at hand |
| Aggregation | A is a container of Bs; Bs outlive A and can be shared | empty diamond at A | rarely; parts are independent |
| Composition | A owns Bs; Bs die with A | filled diamond at A | A is destroyed, so are Bs |
| Implementation | A fulfils interface B | dashed, hollow triangle | B's contract changes |
| Inheritance | A extends B, interface and code | solid, hollow triangle | any change in B's internals |

Inheritance is the strongest dependency there is, which is why "prefer composition" exists.

## Telling them apart with code

```python
class Course:
    def knowledge(self) -> str: ...

class Student:
    def remember(self, k: str) -> None: ...

class Professor:
    def __init__(self, student: Student):
        self.student = student          # association: permanent link

    def teach(self, c: Course) -> None:  # dependency on Course: only in this call
        self.student.remember(c.knowledge())
```

`Course` is a dependency only. `Student` is both a dependency (calls `remember`) and an association (kept in a field). Weaken a dependency by naming an interface instead of a concrete class.

## Aggregation vs composition

One test: if the container is deleted, do the parts still make sense? A `Department` holding `Professor`s is aggregation (professors move to another department). A `University` and its `Department`s is composition. Many engineers say "composition" for both, including in "composition over inheritance"; interviewers care about the lifecycle distinction only when you draw the diamond.

UML shows relations between classes, not objects, and you should omit dependencies that add noise. Draw the ones the reader needs.

## Where this shows up in the handbook

- [Relationships and UML](../../../../06-lld/00-methodology/03-relationships-and-uml.md), [UML diagrams](../../../../06-lld/01-oop-fundamentals/uml-diagrams.md), [UML terms](../../../../06-lld/01-oop-fundamentals/UML-terms.md)
- Previous: [Pillars of OOP](02-pillars-of-oop.md). Next: [What is a design pattern](../02-patterns-intro/01-what-is-a-design-pattern.md)
