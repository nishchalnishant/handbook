---
module: "System Design / Reference"
topic: "Head First Java: Appendix A"
subtopic: "Bit ops, String immutability, access modifiers, assertions"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "java"]
status: "unread"
---

# Appendix A: Additional Topics

The point: a grab bag of things the main chapters skip. Access modifiers and `String` immutability are the two that come up in interviews.

## Access modifiers

| Modifier | Same class | Same package | Subclass elsewhere | Anywhere |
|---|---|---|---|---|
| `private` | yes | no | no | no |
| (default, package-private) | yes | yes | no | no |
| `protected` | yes | yes | yes (via inheritance) | no |
| `public` | yes | yes | yes | yes |

Default to `private`, widen only with a reason. Package-private is underused and is a good way to keep helpers visible to tests without exporting them. A `protected` member is part of your API for every subclass author, so treat it as public to that audience. With Java modules (9+), `public` also depends on whether the package is `exports`ed.

## String immutability

`String` cannot change after creation. That makes it safe to share across threads, safe as a `HashMap` key (its hash can be cached), and allows the string pool to reuse literals. The cost shows up in loops:

```java
String s = "0";
for (int i = 1; i < 10; i++) {
    s = s + i;          // allocates a new String each pass
}

StringBuilder sb = new StringBuilder("0");
for (int i = 1; i < 10; i++) {
    sb.append(i);       // mutates one buffer
}
```

`StringBuilder` is unsynchronized; `StringBuffer` is the synchronized older sibling and rarely needed. Remember `new String("a") == "a"` is false while `"a" == "a"` is usually true because of the pool; always compare with `equals`.

## Bit operations

`&`, `|`, `^`, `~` work on bits; `<<` shifts left, `>>` shifts right keeping the sign, `>>>` shifts right filling zeros. Common uses are flags in an `int`, power-of-two checks (`(n & (n - 1)) == 0`), and hash mixing.

## Assertions

`assert cond : "message";` is checked only when the JVM runs with `-ea`. Use it for internal invariants, never for validating user input or anything with side effects.

## Modern Java

Text blocks (`"""`) replace string concatenation for multi-line text, and `String.repeat`, `isBlank`, `strip` cover many old utility-class uses. The compiler now handles `+` concatenation with `invokedynamic`, so the loop above is less costly than it used to be, but `StringBuilder` is still right inside hot loops.

## Where this shows up in the handbook

- [Java OOP and encapsulation](../../../06-lld/01-oop-fundamentals/java-oops.md)
- [Four pillars](../../../06-lld/01-oop-fundamentals/four-pillars.md)
- Previous in book: [Chapter 18](./chapter-18-distributed-computing.md)
