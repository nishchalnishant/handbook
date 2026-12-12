---
module: "System Design / Reference"
topic: "Book Summaries"
subtopic: "Head First Java: Ch 16, Data Structures"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "java", "collections", "generics", "streams"]
status: "unread"
---

# Ch 16: Data Structures

The point: sorting a list is easy until the list holds your own objects, and then you must say what "smaller" and "equal" mean. This chapter is the most interview-dense in the book: generics, the collection types, `Comparable` vs `Comparator`, and the `equals`/`hashCode` contract.

## Generics

`List<String>` moves type errors from runtime casts to compile time. Under the hood, generics are erased: the JVM sees raw `List`, so you cannot do `new T()` or `instanceof List<String>`. Two rules to remember:

- `List<Dog>` is not a `List<Animal>`, even though `Dog` is an `Animal`. Otherwise you could add a `Cat` through the supertype view.
- Wildcards express the escape: `List<? extends Animal>` for reading, `List<? super Dog>` for writing (producer extends, consumer super).

Generic methods declare their own parameter: `static <T extends Comparable<T>> T max(List<T> xs)`.

## Picking a collection

| Type | Good at | Cost |
|---|---|---|
| `ArrayList` | Index access, append | O(1) get, O(n) middle insert |
| `LinkedList` / `ArrayDeque` | Queue/stack ends; prefer `ArrayDeque` | LinkedList is rarely the right answer |
| `HashSet`, `HashMap` | Membership and lookup | O(1) average, no order |
| `LinkedHashMap` | Insertion order; basis of an LRU cache | O(1) |
| `TreeSet`, `TreeMap` | Sorted order, range queries | O(log n) |
| `PriorityQueue` | Smallest-first retrieval | O(log n) offer/poll |

Since Java 9 you have `List.of`, `Set.of`, `Map.of` for immutable literals. Use `var` when the right-hand side makes the type obvious.

## equals and hashCode

A `HashSet` first calls `hashCode` to find a bucket, then `equals` to compare within it. The contract: equal objects must have equal hash codes; unequal objects may collide but should not often. Override one, override both, and base both on the same fields. If you override only `equals`, two "equal" objects land in different buckets and the set holds duplicates. Never use mutable fields in a key you have already inserted. Records generate both correctly.

```java
record Sku(String code, int size) {}            // equals/hashCode for free
Set<Sku> seen = new HashSet<>();
seen.add(new Sku("A1", 3));
seen.contains(new Sku("A1", 3));                // true
```

## Comparable vs Comparator

`Comparable<T>` is the natural order, built into the class: one `compareTo` method, one ordering. `Comparator<T>` is an external ordering you pass in, so you can have many.

```java
people.sort(Comparator.comparing(Person::lastName)
                      .thenComparing(Person::age, Comparator.reverseOrder()));
```

Keep `compareTo` consistent with `equals`, or `TreeSet` and `HashSet` will disagree about duplicates. Never write `a - b` as a comparator body; it overflows. Use `Integer.compare`.

## Streams

The book predates streams. For transforming collections, `stream().filter().map().collect()` is now idiomatic, and `Collectors.groupingBy` replaces many hand-written map-of-lists loops. Streams are lazy, single-use, and not always faster than a loop; avoid side effects inside them.

## Concurrency note

None of these classes are thread-safe except the `java.util.concurrent` ones. Use `ConcurrentHashMap` instead of wrapping `HashMap` in your own locks.

## Where this shows up in the handbook

- Collections used in design problems (LRU cache, rate limiter): [LLD concurrency lessons](../../../06-lld/04-concurrency/README.md)
- Strategy as an interchangeable `Comparator`: [strategy-pattern](../../../06-lld/03-design-patterns/03-behavioral/strategy-pattern.md); [iterator-pattern](../../../06-lld/03-design-patterns/03-behavioral/iterator-pattern.md)
- Previous: [Ch 15](chapter-15-make-a-connection.md). Next: [Ch 17](chapter-17-release-your-code.md)
