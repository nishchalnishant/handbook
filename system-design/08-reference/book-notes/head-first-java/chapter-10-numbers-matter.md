---
module: "System Design / Reference"
topic: "Book Summaries"
subtopic: "Head First Java: Ch 10, Numbers Matter"
difficulty: "beginner"
tags: ["08-reference", "system-design", "book-notes", "java", "static", "autoboxing"]
status: "unread"
---

# Ch 10: Numbers Matter

The point: `static` means "belongs to the class, not to an instance", and most of the chapter is the consequences of that. The rest covers wrapper types, autoboxing, and formatting numbers. In interviews this chapter turns into questions about static state, `Integer` caching, and why money should never be a `double`.

## static methods and variables

A static method runs without an object, so it has no `this` and cannot touch instance fields. `Math.max(a, b)` is the model case: pure input to output, no state. If a method needs instance data, it cannot be static. If you find yourself making everything static to avoid `new`, you are writing procedural code in a class costume, and testing it will hurt because static calls cannot be swapped for fakes.

A static variable is one slot shared by every instance. Typical uses are counters and constants.

```java
class Ticket {
    private static int issued = 0;      // one copy for the whole class
    private final int id;
    Ticket() { id = ++issued; }         // not thread-safe, see the concurrency notes
}
```

Constants are `static final`, named in `UPPER_SNAKE_CASE`, and must be assigned once, either inline or in a `static { }` initializer block that runs when the class loads. Classes with only static members (`Math`) get a private constructor so nobody instantiates them.

Mutable static state is global state. It shows up later as flaky tests and race conditions, which is why the LLD notes on [thread-safe singleton](../../../06-lld/04-concurrency/thread-safe-singleton.md) spend so long on it.

## Wrapper classes and autoboxing

Primitives are not objects, so they cannot go in collections or be `null`. Each has a wrapper: `Integer`, `Double`, `Boolean`, `Character` and so on. Since Java 5 the compiler converts automatically (autoboxing and unboxing), so `list.add(5)` and `int x = list.get(0)` just work.

Three traps survive in modern Java:

- Unboxing a `null` throws `NullPointerException`. A `Map<String, Integer>` lookup that misses, assigned to an `int`, is the classic case.
- `==` on wrappers compares references. `Integer` caches -128 to 127, so `==` works for small values and silently fails for larger ones. Use `equals`.
- Boxing in a hot loop allocates. Prefer primitive streams (`IntStream`) or primitive arrays when it matters.

Handy statics: `Integer.parseInt("42")`, `Integer.toString(42)`, `Double.parseDouble`, `Integer.MAX_VALUE`. `parseInt` throws `NumberFormatException` on bad input, which is an unchecked exception (see [Ch 11](chapter-11-risky-behavior.md)).

## Math

All static: `Math.abs`, `round`, `ceil`, `floor`, `min`, `max`, `sqrt`, `pow`, `random`. `Math.round` returns a `long` for a `double` argument, which surprises people assigning to `int`. Modern code prefers `ThreadLocalRandom` or `java.util.Random` over `Math.random()` for anything beyond a toy. `Math.addExact` and friends throw on overflow instead of wrapping, useful when silent overflow would corrupt a count.

## Formatting numbers

`String.format` (and `printf`) take a format string with specifiers: `%d` integer, `%f` float, `%s` string, `%x` hex, `%,d` with thousands separators, `%.2f` two decimals, `%08.3f` zero-padded width 8. Specifiers can be reordered with `%2$s`. Dates now go through `java.time` (`LocalDate`, `Instant`, `DateTimeFormatter`), which replaced the mutable, thread-unsafe `Calendar` and `SimpleDateFormat` the book uses.

For currency, floating point is the wrong tool: `0.1 + 0.2 != 0.3`. Use `BigDecimal` or integer minor units (paise, cents). This comes up in payment-system designs.

## Where this shows up in the handbook

- Static state and singletons: [thread-safe singleton](../../../06-lld/04-concurrency/thread-safe-singleton.md)
- Java OOP refresher: [java-oops](../../../06-lld/01-oop-fundamentals/java-oops.md)
- Previous: [Ch 9](chapter-09-life-and-death-of-an-object.md). Next: [Ch 11](chapter-11-risky-behavior.md)
