---
module: "System Design / Reference"
topic: "Head First Java: Extra-Strength Methods"
subtopic: "for loops, casting, operators, design from pseudocode"
difficulty: "beginner"
tags: ["08-reference", "system-design", "book-notes", "java"]
status: "unread"
---

# Chapter 05: Extra-Strength Methods

The point: this chapter builds a small guessing game to show a workflow worth copying in machine-coding rounds: write a prep list (pseudocode and test ideas) first, then code each method, and test it in isolation. The language material is loops, casting and operators.

## Design workflow

1. List the instance variables and methods the class needs.
2. Write pseudocode for each method, and test cases before the code.
3. Implement, run the test, repeat. A thin test class that calls your method with known input is enough.

The same habit scales up: clarify requirements, list entities, sketch the interface, then fill in bodies.

## Loops and operators

- `for (init; condition; update)`. Enhanced `for` iterates arrays and any `Iterable`: `for (String s : names)`.
- `x++` returns the old value, `++x` the new one. Rarely matters outside terse code, and it is a classic trick question.
- Integer division truncates: `7 / 2 == 3`, and `7 % 2 == 1`. Overflow wraps silently; use `Math.addExact` when it matters.
- Casting: `(int) 3.9` is `3`, truncating. Casting an object reference is checked at runtime and throws `ClassCastException` on failure.
- `&&`/`||` short-circuit; `&`/`|` on booleans do not.
- Compare strings with `equals`, never `==`.

```java
int total = 0;
for (int score : scores) {
    if (score < 0 || score > 100) continue;
    total += score;
}
double avg = (double) total / scores.length;   // cast before dividing
```

## Modern Java

Streams cover many loops: `Arrays.stream(scores).filter(s -> s >= 0 && s <= 100).average()`. Use loops when you need early exit with state or when readability suffers. `switch` expressions (14+) return a value and have no fall-through: `String g = switch (n) { case 1 -> "one"; default -> "many"; };`.

## Where this shows up in the handbook

- [LLD interview playbook](../../../06-lld/00-methodology/07-interview-playbook.md), [problem decomposition](../../../06-lld/00-methodology/01-problem-decomposition.md)
- Previous: [Chapter 04](./chapter-04-how-objects-behave.md). Next: [Chapter 06](./chapter-06-using-the-java-library.md)
