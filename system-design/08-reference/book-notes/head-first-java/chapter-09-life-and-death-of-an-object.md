---
module: "System Design / Reference"
topic: "Head First Java: Life and Death of an Object"
subtopic: "Constructors, chaining, initialization, garbage collection"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "java"]
status: "unread"
---

# Chapter 09: Life and Death of an Object

The point: an object is created by a constructor chain that runs from `Object` down to your class, lives while something reachable references it, and is reclaimed by the garbage collector afterwards. Both ends of that life are common interview material.

## Constructors

- Same name as the class, no return type. A method with a return type and the class name is just a method.
- If you write no constructor, the compiler adds a no-arg one. The moment you write any constructor, that default disappears.
- Overload constructors, and chain with `this(...)` to avoid duplication. `this(...)` or `super(...)` must be the first statement.
- Every constructor calls a superclass constructor. If you do not write `super(...)`, the compiler inserts `super()`. If the parent has no no-arg constructor, that is a compile error, so subclasses must call an existing one explicitly.

```java
class Vehicle {
    protected final int wheels;
    Vehicle(int wheels) { this.wheels = wheels; }
}
class Car extends Vehicle {
    private final String plate;
    Car(String plate) { super(4); this.plate = plate; }
    Car() { this("UNKNOWN"); }          // chain within the class
}
```

Initialization order: static initializers (once, at class load), then for each `new`: parent constructor chain, instance field initializers and initializer blocks, then the constructor body. Never call an overridable method from a constructor; the subclass override can run before the subclass's fields are set. `final` fields must be assigned exactly once by the end of each constructor, which is how you build immutable objects. A private constructor blocks instantiation (singletons, utility classes).

## Stack, heap and reachability

- Frames and locals on the stack disappear when the method returns. Objects stay on the heap.
- An object is eligible for collection when no live reference path from a GC root (thread stacks, static fields, JNI) reaches it. Cycles do not keep each other alive; reference counting is not how Java works.
- You free an object by dropping references: let scope end, assign `null`, remove it from collections. The classic leak is a long-lived `static` map or listener list that still holds the object.
- `System.gc()` is only a hint.

## `finalize` is dead

The book mentions `finalize()`. It was deprecated for removal (Java 18): unpredictable timing, slows GC, and can resurrect objects. For cleanup use `try-with-resources` with `AutoCloseable`, or `java.lang.ref.Cleaner` as a backstop.

```java
try (var in = Files.newBufferedReader(path)) {
    return in.readLine();
}   // close() called even on exception
```

## Modern Java

- Records have a compact canonical constructor for validation: `record Range(int lo, int hi) { Range { if (lo > hi) throw new IllegalArgumentException(); } }`.
- Modern collectors (G1 default, ZGC, Shenandoah) are generational or concurrent with low pause times, so tune only after measuring.
- Weak and soft references (`WeakHashMap`) allow caches that the GC may reclaim.

## Where this shows up in the handbook

- [Java OOP](../../../06-lld/01-oop-fundamentals/java-oops.md), [thread-safe singleton](../../../06-lld/04-concurrency/thread-safe-singleton.md) (private constructors), [singleton pattern](../../../06-lld/03-design-patterns/01-creational/singleton.md)
- Previous: [Chapter 08](./chapter-08-interfaces-and-abstract-classes.md). Next: [Chapter 10](./chapter-10-numbers-matter.md)
