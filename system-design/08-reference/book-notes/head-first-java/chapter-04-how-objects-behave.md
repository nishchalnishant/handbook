---
module: "System Design / Reference"
topic: "Head First Java: How Objects Behave"
subtopic: "Parameters, pass-by-value, encapsulation, == vs equals"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "java"]
status: "unread"
---

# Chapter 04: How Objects Behave

The point: Java is always pass-by-value. For objects, the value passed is a copy of the reference. This is the most commonly mis-answered Java interview question, so get the mechanics exact.

## Pass-by-value, concretely

```java
static void rename(Person p) {
    p.name = "Ada";         // follows the reference: caller sees this
    p = new Person("Zed");  // rebinds the local copy only
}

static void bump(int n) { n++; }   // caller's int unchanged
```

- Primitives: the method gets a copy of the value.
- Objects: the method gets a copy of the reference. It can mutate the shared object, but reassigning the parameter never changes the caller's variable.
- So the classic "swap two objects" helper cannot work. The way to return a new object is to return it.
- Arguments must be compatible with parameter types; widening (`int` to `long`) is implicit, narrowing is not.

## Encapsulation

Make fields `private`, expose behavior through methods. The reason is not ceremony: it lets you enforce invariants (no negative balance), change representation later, and keep callers from depending on internals. Do not generate a getter and setter for every field. A setter that bypasses validation is a public field with extra steps. Prefer methods named for intent (`withdraw`) over `setBalance`.

## Instance vs local variables

Instance variables belong to the object and get defaults. Locals and parameters live on the stack, have no default, and must be assigned before use. A local can shadow a field; use `this.x = x` in constructors to be explicit.

## `==` vs `equals`

- On primitives, `==` compares values.
- On references, `==` compares identity (same object). `equals` compares logical equality, but only if the class overrides it. The default `Object.equals` is identity.
- Contract: `equals` must be reflexive, symmetric, transitive, consistent, and false for `null`. If you override `equals`, override `hashCode` so equal objects have equal hashes; otherwise `HashMap` and `HashSet` lookups fail.
- `Integer` caches -128 to 127, so `Integer a = 127, b = 127; a == b` is true but with 1000 it is false. Always use `equals` on boxed types and strings.

```java
@Override public boolean equals(Object o) {
    if (this == o) return true;
    if (!(o instanceof Point p)) return false;   // pattern matching
    return x == p.x && y == p.y;
}
@Override public int hashCode() { return Objects.hash(x, y); }
```

## Modern Java

- Records generate correct `equals`/`hashCode`/`toString` from components, and avoid most hand-written versions.
- Pattern matching for `instanceof` (16+) removes the cast, as above.
- `final` parameters and locals document intent; immutability removes a whole class of aliasing bugs.

## Where this shows up in the handbook

- [Encapsulation in the four pillars](../../../06-lld/01-oop-fundamentals/four-pillars.md), [Java OOP](../../../06-lld/01-oop-fundamentals/java-oops.md), [principles](../../../06-lld/01-oop-fundamentals/principles.md)
- Previous: [Chapter 03](./chapter-03-primitives-and-references.md). Next: [Chapter 05](./chapter-05-extra-strength-methods.md)
