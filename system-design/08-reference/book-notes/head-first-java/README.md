---
module: "System Design / Reference"
topic: "Head First Java: Chapter Notes"
subtopic: "Index of chapter notes"
difficulty: "beginner"
tags: ["08-reference", "system-design", "book-notes", "java"]
status: "unread"
---

# Head First Java: Chapter Notes

Study notes on *Head First Java* (2nd ed.), rewritten for an engineer preparing LLD and machine-coding rounds in Java. Chapters 1-9 get the most attention, since that is where the semantics interviewers probe live: pass-by-value, `==` vs `equals`, constructor chaining, overriding rules, abstract class vs interface, and garbage collection. Later chapters (Swing, serialization, RMI) are kept short and flagged where the platform has moved on.

For a one-page tour of the whole book, start with [head-first-java.md](./head-first-java.md).

## Chapters

| Note | What it covers |
|---|---|
| [Chapter 00: How to Use This Book](./chapter-00-how-to-use-this-book.md) | Short note on the book's study method |
| [Chapter 01: Breaking the Surface](./chapter-01-breaking-the-surface.md) | Compile/run workflow, JVM, `main`, basic syntax and loops |
| [Chapter 02: Classes and Objects](./chapter-02-classes-and-objects.md) | Class vs object, state and behavior, `new`, objects collaborating |
| [Chapter 03: Primitives and References](./chapter-03-primitives-and-references.md) | Primitive types, reference variables, arrays, stack vs heap |
| [Chapter 04: How Objects Behave](./chapter-04-how-objects-behave.md) | Parameters, pass-by-value, encapsulation, `==` vs `equals` |
| [Chapter 05: Extra-Strength Methods](./chapter-05-extra-strength-methods.md) | `for` loops, casting, operators, designing a program from a prep list |
| [Chapter 06: Using the Java Library](./chapter-06-using-the-java-library.md) | `ArrayList`, packages and imports, `Collections.sort` |
| [Chapter 07: Inheritance and Polymorphism](./chapter-07-inheritance-and-polymorphism.md) | IS-A vs HAS-A, overriding vs overloading, polymorphic references |
| [Chapter 08: Interfaces and Abstract Classes](./chapter-08-interfaces-and-abstract-classes.md) | `abstract`, `Object`, casting, interfaces, default methods |
| [Chapter 09: Life and Death of an Object](./chapter-09-life-and-death-of-an-object.md) | Constructors and chaining, initialization, GC reachability |
| [Chapter 10: Numbers Matter](./chapter-10-numbers-matter.md) | `static`, `final`, wrappers, `Math`, formatting |
| [Chapter 11: Risky Behavior](./chapter-11-risky-behavior.md) | Exceptions, checked vs unchecked, `try`/`finally` |
| [Chapter 12: A Very Graphic Story](./chapter-12-a-very-graphic-story.md) | Swing basics, event listeners, inner classes |
| [Chapter 13: Work on Your Swing](./chapter-13-work-on-your-swing.md) | Layout managers, more Swing |
| [Chapter 14: Saving Objects](./chapter-14-saving-objects.md) | Serialization and file I/O |
| [Chapter 15: Make a Connection](./chapter-15-make-a-connection.md) | Sockets, threads, synchronization |
| [Chapter 16: Data Structures](./chapter-16-data-structures.md) | Collections, generics, `equals`/`hashCode` in hashed sets |
| [Chapter 17: Release Your Code](./chapter-17-release-your-code.md) | Packaging, JARs, deployment |
| [Chapter 18: Distributed Computing](./chapter-18-distributed-computing.md) | RMI and remote objects |
| [Appendix A: Additional Topics](./appendix-a-additional-topics.md) | Bit ops, `String` immutability, access modifiers, assertions |

## Suggested paths

- **LLD interview in a week:** chapters 3, 4, 7, 8, 9, then 16 (collections) and 15 (threads).
- **Rusty on the language:** 1-6 quickly, then the same list.

## Where this shows up in the handbook

- [OOP in Java](../../../06-lld/01-oop-fundamentals/java-oops.md), [four pillars](../../../06-lld/01-oop-fundamentals/four-pillars.md), [principles](../../../06-lld/01-oop-fundamentals/principles.md)
- [LLD methodology](../../../06-lld/00-methodology/README.md)
