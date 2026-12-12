---
module: "System Design / Reference"
topic: "Head First Java: Using the Java Library"
subtopic: "ArrayList, packages, imports, sorting"
difficulty: "beginner"
tags: ["08-reference", "system-design", "book-notes", "java"]
status: "unread"
---

# Chapter 06: Using the Java Library

The point: you rarely build collections or utilities yourself. Know where the standard library lives, how packages and imports work, and how to sort objects with `Comparable` and `Comparator`.

## ArrayList over arrays

An array has a fixed size. `ArrayList<E>` is a resizable array behind the `List` interface: `add`, `get`, `remove`, `contains`, `size`, `indexOf`. Appends are amortized O(1), `get(i)` is O(1), and removing from the middle is O(n). `contains` and `remove(Object)` use `equals`, so your element class's `equals` matters. Beware `list.remove(int)` vs `list.remove(Object)` on `List<Integer>`.

Declare against the interface: `List<String> names = new ArrayList<>();`. The diamond `<>` infers the type argument.

## Packages and imports

- A package is a namespace and a directory path (`com.shop.cart` maps to `com/shop/cart`). Fully qualified names avoid clashes, such as `java.util.Date` vs `java.sql.Date`.
- `import` is only a shortcut for the compiler; it does not load anything. `java.lang` is imported automatically.
- Avoid wildcard imports in shared code so readers can see where a class comes from.

## Sorting

```java
record Song(String title, String artist) {}

List<Song> songs = new ArrayList<>(List.of(
    new Song("B", "Zed"), new Song("A", "Amy")));

songs.sort(Comparator.comparing(Song::artist).thenComparing(Song::title));
```

- `Comparable<T>` defines one natural order inside the class (`compareTo`). `Comparator<T>` defines an external order, so you can have many.
- A comparator must be consistent: if `compare(a,b) < 0` then `compare(b,a) > 0`. Subtracting ints to compare can overflow; use `Integer.compare`.
- `TreeSet` and `TreeMap` use the ordering to decide equality, not `equals`.

## Modern Java

- `List.of(...)`, `Set.of(...)`, `Map.of(...)` create immutable collections that reject `null` and throw on modification.
- Lambdas and `Comparator.comparing` replace the anonymous-class comparators the book shows.
- Streams: `songs.stream().map(Song::title).toList()`.
- Read the Javadoc for a type before guessing; it states complexity and null rules.

## Where this shows up in the handbook

- [Java OOP](../../../06-lld/01-oop-fundamentals/java-oops.md), [strategy pattern](../../../06-lld/03-design-patterns/03-behavioral/strategy-pattern.md) (a `Comparator` is one)
- Previous: [Chapter 05](./chapter-05-extra-strength-methods.md). Next: [Chapter 07](./chapter-07-inheritance-and-polymorphism.md)
