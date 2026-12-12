---
module: "System Design / Reference"
topic: "Head First Java: Primitives and References"
subtopic: "Primitive types, references, arrays, stack vs heap"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "java"]
status: "unread"
---

# Chapter 03: Primitives and References

The point: a variable holds either a primitive value or a reference to an object. Misreading that difference is behind most "why did my copy change too" bugs, and it underlies pass-by-value (chapter 4) and garbage collection (chapter 9).

## Primitives

| Type | Size | Notes |
|---|---|---|
| `byte` / `short` / `int` / `long` | 8 / 16 / 32 / 64 bits | signed; `long` literals need `L` |
| `float` / `double` | 32 / 64 bits | binary floating point, so `0.1 + 0.2 != 0.3`; use `BigDecimal` or integer cents for money |
| `char` | 16 bits | a UTF-16 code unit, not always a full character |
| `boolean` | JVM-defined | `true` or `false` only, never an int |

Assigning a larger type to a smaller one needs an explicit cast and can lose data: `int i = (int) 3_000_000_000L;` wraps around silently.

## References

A reference variable stores a way to reach an object on the heap, not the object. Copying a reference gives two variables pointing to the same object.

```java
int[] a = {1, 2, 3};
int[] b = a;       // same array
b[0] = 99;         // a[0] is now 99 too
Dog d = null;      // points to nothing
d.bark();          // NullPointerException
```

- Arrays are objects: `new int[5]` gives five zeros, `new String[5]` gives five `null`s, and `length` is a field, not a method.
- An array of objects is an array of references; each element still needs its own `new`.
- `null` is legal for any reference, illegal for primitives.

## Stack vs heap

- Local variables and call frames live on the stack. A frame is pushed on method entry and popped on exit.
- All objects live on the heap, even when created inside a method. Only the reference is on the stack.
- An object becomes collectable when no live reference can reach it (chapter 9).
- Instance variables sit inside the object on the heap; static fields live with the class.

```mermaid
flowchart LR
    S["Stack: ref d"] --> H["Heap: Dog object"]
    S2["Stack: int n = 5"]
```

## Modern Java

- `var` still infers the declared type: `var list = new ArrayList<String>()` is an `ArrayList<String>`, not a supertype.
- `Optional<T>` is the idiom for "might be absent" return values, instead of returning `null`. Do not use it for fields or parameters.
- `Objects.requireNonNull(x, "msg")` fails fast at the boundary.

## Where this shows up in the handbook

- [Java OOP: references and object model](../../../06-lld/01-oop-fundamentals/java-oops.md)
- Previous: [Chapter 02](./chapter-02-classes-and-objects.md). Next: [Chapter 04](./chapter-04-how-objects-behave.md)
