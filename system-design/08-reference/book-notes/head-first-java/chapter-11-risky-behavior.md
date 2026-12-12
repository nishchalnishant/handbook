---
module: "System Design / Reference"
topic: "Book Summaries"
subtopic: "Head First Java: Ch 11, Risky Behavior"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "java", "exceptions"]
status: "unread"
---

# Ch 11: Risky Behavior

The point: some operations fail for reasons outside your control (files, networks), and Java makes you acknowledge that in the type system. Exceptions let the failure travel up the stack to code that knows what to do about it. The chapter is about writing that handling correctly, and the modern version of the advice differs in a few places.

## Mechanics

A risky method declares what it can throw; a caller either catches it or passes the buck by declaring it too ("ducking"). If nobody handles it, the thread dies with a stack trace.

```java
try {
    String text = Files.readString(Path.of("config.json"));
    parse(text);
} catch (NoSuchFileException e) {
    useDefaults();                       // specific first
} catch (IOException e) {
    throw new IllegalStateException("cannot load config", e);   // keep the cause
} finally {
    metrics.increment("config.load");    // runs on success, catch, or uncaught throw
}
```

Rules worth remembering:

- Catch blocks are tried top to bottom, so subclasses must come before superclasses. The compiler rejects the reverse.
- A multi-catch `catch (IOException | SQLException e)` handles unrelated types the same way.
- `finally` runs even after a `return` in the try block. A `return` inside `finally` swallows exceptions, so never do that.
- You can throw an exception you built yourself with `throw new ...`, and a method that does so must declare it if it is checked.
- Overriding methods cannot declare broader checked exceptions than the method they override.

## Checked vs unchecked

`Throwable` splits into `Error` (JVM trouble such as `OutOfMemoryError`; do not catch) and `Exception`. Under `Exception`, anything that is not a `RuntimeException` is checked: the compiler forces handle-or-declare. `RuntimeException` and its children (`NullPointerException`, `IllegalArgumentException`, `IndexOutOfBoundsException`) are unchecked.

The working rule: checked for conditions a caller can reasonably recover from (file missing, try another host), unchecked for programmer errors (bad argument, broken invariant). In practice the industry drifted away from checked exceptions. They compose badly with lambdas (a `Function` cannot throw `IOException`) and they leak implementation details through layers. Spring, for example, wraps checked errors in unchecked ones. Know both sides for interviews, and lean unchecked for your own domain exceptions unless the caller truly must decide.

Custom exceptions extend `Exception` or `RuntimeException`, carry a message, and should accept a `cause` so the original stack is not lost.

## try-with-resources replaces most finally blocks

The book closes files in `finally`, which is verbose and gets the exception-masking case wrong. Anything implementing `AutoCloseable` can be declared in the try header and is closed automatically, in reverse order, even on failure. If both the body and `close()` throw, the body's exception wins and the other is attached as suppressed.

```java
try (var in = new BufferedReader(new FileReader("data.txt"));
     var out = new PrintWriter("copy.txt")) {
    in.lines().forEach(out::println);
} catch (IOException e) {
    log.error("copy failed", e);
}
```

Use `finally` now only for non-resource cleanup.

## Failure habits to avoid

An empty `catch` hides bugs; at minimum log it. Catching `Exception` or `Throwable` broadly swallows things you did not plan for. Using exceptions for normal control flow is slow and unclear. In services, translate low-level exceptions at layer boundaries and map them to a response code in one place.

## Where this shows up in the handbook

- Retries, timeouts, and failure handling at the system level: [overload control and timeouts](../../../03-scaling/06-overload-control-and-timeouts.md)
- Java OOP refresher: [java-oops](../../../06-lld/01-oop-fundamentals/java-oops.md)
- Previous: [Ch 10](chapter-10-numbers-matter.md). Next: [Ch 12](chapter-12-a-very-graphic-story.md)
