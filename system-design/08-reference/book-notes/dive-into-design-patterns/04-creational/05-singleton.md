---
module: "System Design / Reference"
topic: "Singleton"
subtopic: "Single instance, global access, thread safety, criticisms"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "creational", "singleton"]
status: "unread"
---

# Singleton

**The point.** Singleton makes a class hand out exactly one instance and gives everyone a well-known way to reach it. It solves two problems at once (limiting instances, global access), which is why it is both handy and the most criticized pattern in the set.

## Problem it solves

Some resources must not be duplicated: a connection pool, a configuration holder, a process-wide metrics registry. Two pools would double the connections and break limits. A plain global variable gives access but nothing stops someone creating a second one or overwriting it.

## Structure

- A **private constructor**, so no `new` from outside.
- A **private static field** holding the one instance.
- A **public static accessor** that creates the instance on first call and returns it afterward.

```java
class Config {
    private static volatile Config instance;
    private Config() { /* load settings */ }

    static Config get() {
        if (instance == null) {                  // fast path, no lock
            synchronized (Config.class) {
                if (instance == null) instance = new Config();
            }
        }
        return instance;
    }
}
```

This is double-checked locking; `volatile` is required or another thread may see a half-constructed object. Simpler alternatives are an eager `static final` field, the holder idiom (a nested class loaded lazily by the JVM), or a single-element `enum`, which also survives serialization and reflection.

## Tradeoffs and criticisms

- Hidden dependencies: a class that calls `Config.get()` internally lies about what it needs.
- Hard to test: global state leaks between tests and cannot be replaced by a mock easily.
- Violates Single Responsibility (lifecycle control plus real work).
- Multithreading needs care, as above.

**When not to use it:** most of the time. Create one instance at startup and pass it in (dependency injection); you get the single instance without the global. Use a real singleton only when a second instance is genuinely wrong.

**Versus a static utility class:** a singleton can implement interfaces, hold state and be swapped; static methods cannot.

## Where this shows up in the handbook
- [Singleton lesson](../../../../06-lld/03-design-patterns/01-creational/singleton.md)
- [Thread-safe singleton](../../../../06-lld/04-concurrency/thread-safe-singleton.md)
- [Single responsibility](../../../../06-lld/02-solid-principles/01-single-responsibility.md)
- Previous: [Prototype](04-prototype.md). Next chapter: [Structural overview](../05-structural/00-structural-overview.md)
