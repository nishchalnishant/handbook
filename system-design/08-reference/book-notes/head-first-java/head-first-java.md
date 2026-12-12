---
module: "System Design / Reference"
topic: "Book Summaries"
subtopic: "Head First Java: one-page overview"
difficulty: "beginner"
tags: ["08-reference", "system-design", "book-notes", "java"]
status: "unread"
---

# Head First Java: One-Page Overview

The point: Head First Java teaches the language through objects first and syntax second. It starts with how a class and a reference work, moves through inheritance and interfaces, then spends its second half on the library: exceptions, collections, I/O, threads, and networking. For an LLD or backend interview, the first nine chapters are the OOP core and Chapters 10, 11, 14, 15, 16 are the library topics most often asked about. Each bullet below links to a full note.

## The arc

- **[Ch 0, how to use this book](chapter-00-how-to-use-this-book.md):** the learning approach and how to read the rest. Skim it once.
- **[Ch 1, breaking the surface](chapter-01-breaking-the-surface.md):** source to bytecode to JVM, `main`, loops and conditionals. Why "write once, run anywhere" works.
- **[Ch 2, classes and objects](chapter-02-classes-and-objects.md):** a class is a blueprint, an object has state (fields) and behavior (methods). Instantiation and the `.` operator.
- **[Ch 3, primitives and references](chapter-03-primitives-and-references.md):** the eight primitives versus object references, the heap, arrays, and what `null` means. The foundation for pass-by-value questions.
- **[Ch 4, how objects behave](chapter-04-how-objects-behave.md):** methods use instance state, parameters are copies, getters and setters, and why encapsulation protects invariants.
- **[Ch 5, extra-strength methods](chapter-05-extra-strength-methods.md):** building a larger program by planning with pseudocode and tests first, plus `ArrayList` basics and random numbers.
- **[Ch 6, using the Java library](chapter-06-using-the-java-library.md):** `ArrayList`, packages and imports, reading the API docs, and why you look before you write.
- **[Ch 7, inheritance and polymorphism](chapter-07-inheritance-and-polymorphism.md):** `extends`, overriding versus overloading, "is-a" tests, and polymorphic references. Prefer composition when "is-a" is shaky.
- **[Ch 8, interfaces and abstract classes](chapter-08-interfaces-and-abstract-classes.md):** contracts versus partial implementations, multiple interface implementation, and the deadly diamond. Direct feed into design patterns.
- **[Ch 9, life and death of an object](chapter-09-life-and-death-of-an-object.md):** stack versus heap, constructors and chaining, scope, and garbage collection eligibility.
- **[Ch 10, numbers matter](chapter-10-numbers-matter.md):** `static` members, `Math`, wrappers and autoboxing, number formatting. Watch the `Integer` cache and money as `double`.
- **[Ch 11, risky behavior](chapter-11-risky-behavior.md):** checked versus unchecked exceptions, catch ordering, `finally`, and try-with-resources, which replaces most of it.
- **[Ch 12, a very graphic story](chapter-12-a-very-graphic-story.md):** Swing basics. Legacy, but listeners are Observer and the UI thread is single-threaded.
- **[Ch 13, work on your swing](chapter-13-work-on-your-swing.md):** layout managers as strategy objects and a small sequencer project. Skim.
- **[Ch 14, saving objects](chapter-14-saving-objects.md):** Java serialization (avoid: security hazard), text I/O, and the JSON/Protobuf alternatives.
- **[Ch 15, make a connection](chapter-15-make-a-connection.md):** sockets, threads, `synchronized`, race conditions, and where virtual threads change the story.
- **[Ch 16, data structures](chapter-16-data-structures.md):** generics, collection types, `equals`/`hashCode`, `Comparable` versus `Comparator`, and streams.
- **[Ch 17, release your code](chapter-17-release-your-code.md):** packages, JARs, manifests. Web Start is dead; Maven/Gradle and containers took over.
- **[Ch 18, distributed computing](chapter-18-distributed-computing.md):** RMI, servlets, and the proxy idea behind every RPC stack. Map it to REST and gRPC.
- **[Appendix A, additional topics](appendix-a-additional-topics.md):** leftovers such as bit manipulation, assertions, and other topics that did not fit a chapter.

## What changed since the book

The book targets Java 5/6 era. Where its advice has moved on:

- `var`, records, and sealed types cut boilerplate in data classes; records give correct `equals` and `hashCode`.
- Lambdas and streams replace most anonymous inner classes and many collection loops.
- try-with-resources replaces `finally` for closing.
- `java.time` replaces `Date` and `Calendar`.
- Virtual threads (Java 21) revive simple thread-per-request code.
- Swing, Web Start, RMI, and Java serialization are legacy or hazardous.

## Suggested reading order for interviews

1. Ch 3, 4, 7, 8, 9 for OOP fundamentals and reference semantics.
2. Ch 16 and 11 for the questions that come up most.
3. Ch 15 for concurrency, then the LLD concurrency lessons.
4. Ch 18 only for the RPC idea.

## Where this shows up in the handbook

- OOP and Java refresher: [java-oops](../../../06-lld/01-oop-fundamentals/java-oops.md), [four pillars](../../../06-lld/01-oop-fundamentals/four-pillars.md)
- Concurrency: [concurrency README](../../../06-lld/04-concurrency/README.md)
- Patterns that grow from the interface chapters: [behavioral patterns](../../../06-lld/03-design-patterns/03-behavioral/README.md)
- Book index: [README](README.md)
