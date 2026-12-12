---
module: "System Design / Low-Level Design"
topic: "Thread-Safe Singleton Pattern"
subtopic: "Lazy race, synchronized bottleneck, volatile Double-Checked Locking, Bill Pugh holder, Enum singleton, Python module/Lock DCL, DI warning"
prerequisites: ["README.md", "concurrency-patterns.md"]
difficulty: "intermediate"
tags: ["lld", "concurrency", "singleton", "volatile", "double-checked-locking", "di"]
status: "unread"
---

# Thread-Safe Singleton Pattern

```mermaid
flowchart TD
    A["Call getInstance()"] --> B{"instance == null? (fast path, no lock)"}
    B -->|"No (99.99% of calls)"| R["Return volatile instance"]
    B -->|"Yes"| L["Acquire class lock"]
    L --> C{"instance == null? (second check)"}
    C -->|"No (another thread initialized)"| U["Release lock"] --> R
    C -->|"Yes"| N["Construct + volatile write (happens-before)"] --> U
```

This lesson covers how concurrent initialization breaks naive singletons, why Double-Checked Locking (DCL) fails without `volatile`, why Bill Pugh's holder idiom and `enum` are cleaner in Java, how Python handles singletons, and why Dependency Injection beats static Singletons in real architectures.

## 1. The Problem & Intuition

[Concurrency Patterns](concurrency-patterns.md) introduced happens-before and the `volatile` rule; this lesson applies them to the one place where a missing edge bites hardest, lazy initialization. Suppose a lazy `DatabasePool.getInstance()` checks `if (instance == null) instance = new DatabasePool();`. Two threads calling it at startup both read `null` and each allocates a full connection pool—wasting sockets and splitting shared state. Putting `synchronized` on `getInstance()` fixes the race, yet forces every single future call in the application to acquire and release a mutex forever.

Worse still is a silent bug in naive Double-Checked Locking without `volatile`: Thread A allocates memory and publishes the reference to `instance` **before** the constructor finishes initializing fields, so Thread B takes the fast path and crashes with a `NullPointerException` on a half-constructed object.

## 2. First-Principles Mechanics

### Java singleton mechanisms compared

1. **Eager static initialization:** `private static final Singleton INSTANCE = new Singleton();`. Thread-safe via JVM class loading, zero runtime locking, but cannot defer creation or handle checked constructor exceptions cleanly.
2. **Synchronized method:** `public static synchronized Singleton getInstance()`. Thread-safe, but serializes every read after initialization.
3. **Double-Checked Locking (DCL) with `volatile`:** Checks `instance == null` outside the lock (fast path), acquires `synchronized`, re-checks `instance == null`, then constructs. `volatile` is **mandatory** in Java 5+ (JSR-133): it forbids reordering constructor stores after publishing the `instance` reference and creates a **happens-before** edge between Thread A's write and Thread B's unsynchronized outer read.
4. **Bill Pugh Initialization-on-Demand Holder:** A private `static class Holder { static final Singleton INSTANCE = new Singleton(); }`. The JVM does not load/initialize `Holder` until `getInstance()` accesses `Holder.INSTANCE`, and the JVM guarantees class initialization (JLS §12.4) is mutually exclusive and safely published—giving lazy initialization with **zero explicit locks or `volatile`**.
5. **Joshua Bloch's Enum Singleton:** `public enum Singleton { INSTANCE; }`. Guarantees thread-safe single creation, resists `Constructor.setAccessible(true)` reflection attacks, and preserves identity across Java serialization automatically.

| Idiom | Lazy? | Lock-Free Fast Path? | Reflection / Serialization Safe? | Best Use Case |
|---|---|---|---|---|
| Eager `static final` | No | Yes | Needs `readResolve` / guard | Lightweight, always-used config |
| `synchronized` method | Yes | No (lock on every call) | Needs `readResolve` / guard | Never (superseded by Holder/DCL) |
| `volatile` DCL | Yes | Yes | Needs `readResolve` / guard | Lazy init requiring runtime args |
| Bill Pugh Holder | Yes | Yes | Needs `readResolve` / guard | Best lazy Java class singleton |
| `enum` Singleton | No (on enum load) | Yes | **Yes (both)** | Best default in Java |

### Python mechanics (modules + `threading.Lock` DCL)

- **Module-level singleton (most Pythonic):** Python caches imported modules in `sys.modules` under an internal import lock. Defining `client = DatabaseClient()` in `db.py` guarantees one instance per process without boilerplate.
- **Class-based lazy singleton (`threading.Lock` DCL):** When you need lazy initialization on first call, use a class-level `threading.Lock()` with double-checked `if cls._instance is None`. **Do not rely on the GIL**—an `if cls._instance is None` check plus `__init__` spans multiple bytecodes (and Python 3.13+ free-threaded builds remove the GIL entirely).

### Architectural warning: prefer Dependency Injection (DI)

GoF Singleton (`Config.getInstance()`) is widely considered an anti-pattern in testable systems because it embeds **hidden global state**. Callers become untestable in isolation, parallel unit tests pollute shared singleton state, and swapping implementations violates [Dependency Inversion](../02-solid-principles/05-dependency-inversion.md). In production, let a **DI container** (or your Composition Root) manage *one shared instance* ("singleton scope") and inject it via constructors.

## 3. Worked Numerical / Trace Example

### Trace 1: Naive lazy race (2 threads, 2 instances)

| Step | Thread A | Thread B | `instance` |
|---|---|---|---|
| 1 | Reads `instance == null` (`true`) | | `null` |
| 2 | | Reads `instance == null` (`true`) | `null` |
| 3 | | Runs `new Pool()` $\rightarrow$ `Pool#1` | `Pool#1` |
| 4 | Runs `new Pool()` $\rightarrow$ `Pool#2` | | `Pool#2` (`Pool#1` leaked!) |

### Trace 2: DCL reordering bug without `volatile`

`instance = new Pool()` compiles to three micro-steps: (1) allocate memory at `0x400`, (2) initialize fields (`pool = new Queue(10)`), (3) assign `instance = 0x400`. Without `volatile`, CPU/JIT may execute **(1) $\rightarrow$ (3) $\rightarrow$ (2)**:

| Step | Thread A (inside `synchronized`) | Thread B (outside lock) |
|---|---|---|
| 1 | Allocates `0x400`, assigns `instance = 0x400` (`pool` still `null`) | |
| 2 | | Outer check `instance == null` is `false`! Skips lock |
| 3 | | Calls `instance.borrow()` $\rightarrow$ **`NullPointerException`** (`pool` is `null`) |
| 4 | Finishes constructor (`pool = Queue`) | Already crashed |

The JIT compiler can produce this order on any CPU, and weakly ordered hardware such as ARM can also reorder the stores on its own, so the bug may never show on an x86 development laptop and then appear on an ARM production fleet. `volatile` inserts the barriers that forbid it. A class whose fields are all `final` is protected by the JMM's final-field guarantee even without `volatile`, but relying on that is fragile.

### Trace 3: Lock contention at 1,000,000 calls/s (8 cores)

With a `synchronized` `getInstance()` taking even $50\text{ ns}$ uncontended—and far more under 8-core monitor ping-ponging—all $1{,}000{,}000\text{ calls/s}$ serialize on one lock. With Bill Pugh Holder or `volatile` DCL (using a local cache variable `Singleton res = instance;`), the fast path runs lock-free in CPU L1 cache across all 8 cores simultaneously.

## 4. Minimal Code / Config / Execution Pattern

### Java (`volatile` DCL, Bill Pugh Holder, Enum, and `CountDownLatch` Test)

```java
import java.util.Collections;
import java.util.Set;
import java.util.concurrent.*;

// 1. Double-Checked Locking with mandatory volatile
public final class DclSingleton {
    private static volatile DclSingleton instance; // volatile prevents partial-init visibility

    private DclSingleton() {}

    public static DclSingleton getInstance() {
        DclSingleton local = instance; // single volatile read on fast path
        if (local == null) {
            synchronized (DclSingleton.class) {
                local = instance;
                if (local == null) {
                    local = new DclSingleton();
                    instance = local;
                }
            }
        }
        return local;
    }
}

// 2. Bill Pugh Initialization-on-Demand Holder (lazy, zero explicit locking)
final class HolderSingleton {
    private HolderSingleton() {}

    private static final class Holder {
        private static final HolderSingleton INSTANCE = new HolderSingleton();
    }

    public static HolderSingleton getInstance() {
        return Holder.INSTANCE;
    }
}

// 3. Joshua Bloch's Enum Singleton (reflection + serialization safe)
enum EnumSingleton {
    INSTANCE;

    public void doWork() {
        System.out.println("Singleton active");
    }
}

// 4. Multi-threaded verification harness
class SingletonStressTest {
    public static void main(String[] args) throws InterruptedException {
        int threads = 64;
        Set<Integer> ids = Collections.newSetFromMap(new ConcurrentHashMap<>());
        CountDownLatch ready = new CountDownLatch(1);
        CountDownLatch done = new CountDownLatch(threads);
        ExecutorService pool = Executors.newFixedThreadPool(threads);

        for (int i = 0; i < threads; i++) {
            pool.submit(() -> {
                try {
                    ready.await();
                    ids.add(System.identityHashCode(HolderSingleton.getInstance()));
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                } finally {
                    done.countDown();
                }
            });
        }
        ready.countDown();
        done.await();
        pool.shutdown();
        if (ids.size() != 1) throw new AssertionError("Expected 1 instance, got " + ids.size());
    }
}
```

### Python (Thread-Safe DCL with `threading.Lock` + Concurrent Verification)

```python
from __future__ import annotations

import threading
from typing import Optional


class ThreadSafeSingleton:
    """Lazy thread-safe singleton using Lock + Double-Checked Locking.

    Note: For standard application wiring, prefer module-level singletons
    or Dependency Injection over global singleton classes.
    """

    _instance: Optional[ThreadSafeSingleton] = None
    _lock: threading.Lock = threading.Lock()

    def __init__(self) -> None:
        self.created_by = threading.current_thread().name

    @classmethod
    def get_instance(cls) -> ThreadSafeSingleton:
        if cls._instance is None:  # fast path; a plain attribute read is safe, but the lock is still needed to avoid double construction
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance


if __name__ == "__main__":
    n_threads = 32
    barrier = threading.Barrier(n_threads)
    seen_ids: set[int] = set()
    ids_lock = threading.Lock()

    def worker() -> None:
        barrier.wait()  # Maximize simultaneous contention
        inst = ThreadSafeSingleton.get_instance()
        with ids_lock:
            seen_ids.add(id(inst))

    threads = [threading.Thread(target=worker) for _ in range(n_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(seen_ids) == 1, f"Expected 1 instance, got {len(seen_ids)}"
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| DCL without `volatile` | Rare NPE or zeroed fields on startup | CPU/JIT reorders reference write before constructor | Mark field `volatile` or use Bill Pugh Holder |
| `synchronized` method | Latency/contention on hot read path | Lock acquired on every `getInstance()` call | Use Bill Pugh Holder, `enum`, or `volatile` DCL |
| Reflection bypass | Private constructor invoked twice via `setAccessible(true)` | No guard in constructor | Use `enum` singleton or throw in constructor if `instance != null` |
| Serialization duplicate | Deserializing creates a second instance | `ObjectInputStream` bypasses constructor | Use `enum` or implement `readResolve()` |
| Multi-process / multi-classloader | 2+ "singletons" live in same service | One per Gunicorn worker / OSGi classloader | Singletons are per-JVM/per-process; coordinate externally (Redis/DB) |
| Untestable global state | Flaky parallel unit tests | Static `getInstance()` baked into callers | Inject single-scope instance via Dependency Injection |

What breaks first in practice: **testability and multi-process surprises**. First, baking `Database.getInstance()` into domain classes makes parallel tests interfere with each other because tests cannot swap in isolated fakes. Second, engineers assume a Python or Java singleton is cluster-wide when it is only per-process (a 4-worker Gunicorn app creates 4 separate singletons!). Use DI for testability and an external coordinator when uniqueness must span processes.

## 6. Interview Angles

**[Easy] Why is Double-Checked Locking preferred over `synchronized getInstance()`, and why must the field be `volatile`?**
Synchronizing the whole method forces every caller to acquire a mutex even after initialization completes. DCL skips the lock once `instance != null` and locks only during the one-time creation. `volatile` is required so the JVM cannot reorder assigning `instance` before the constructor finishes writing fields, guaranteeing every thread sees a fully constructed object.
**Cross-questions:** Why assign `DclSingleton local = instance;` inside `getInstance()`? (Avoids reading the `volatile` field twice on the fast path, improving performance.)
**Trap:** Saying `volatile` is needed only "to flush CPU caches for `instance == null`"; the deeper reason is preventing half-constructed object publication.

**[Medium] Compare Bill Pugh's static holder idiom and Joshua Bloch's `enum` singleton against DCL.**
Bill Pugh's holder achieves lazy initialization with zero `volatile` or `synchronized` code by relying on the JVM's class-initialization lock when the inner `Holder` class is first referenced. An `enum` singleton is even stronger in Java because the JVM prevents reflection instantiation and guarantees serialization preserves the single `INSTANCE`. Fall back to DCL only when lazy initialization requires runtime arguments that a static holder or enum cannot accept.
**Cross-questions:** Does `enum` singleton support lazy loading? (Yes—enum constants initialize only when the enum class is first accessed, unless referenced earlier.)
**Trap:** Claiming DCL is "the best singleton in Java" when `enum` and Bill Pugh Holder are simpler and less error-prone.

**[Hard] Why is Singleton often considered an anti-pattern in production LLD, and how do you handle it in Python vs Java?**
Static `getInstance()` creates hidden global dependencies, violates [Dependency Inversion](../02-solid-principles/05-dependency-inversion.md), and makes unit tests share mutable state across runs. In production, configure the object as a singleton-scoped dependency inside a DI container (Spring `@Service`, FastAPI `Depends` / `lru_cache`) and pass it into constructors—giving one shared instance in production while letting tests inject fresh fakes. In Python specifically, prefer a module-level instance or a `functools.lru_cache` factory over custom `__new__` or metaclass tricks, and remember singletons are per-process, not cluster-wide. One caveat: `lru_cache` protects its own cache, but two threads that miss at the same moment can both run the function, so a factory with side effects still needs a lock.
**Cross-questions:** Does Python's GIL make lazy `if cls._instance is None` thread-safe without a lock? (No—checking, instantiating, and assigning span multiple bytecodes and release the GIL, plus free-threaded Python removes the GIL.)
**Trap:** Confusing a "single instance in memory" (DI singleton scope) with the GoF global static `getInstance()` accessor.

## 7. Takeaways & Connections

- Naive lazy `if (instance == null)` races under concurrency; `synchronized getInstance()` pays a lock on every read.
- In Java, prefer **Enum Singleton** (simplest, reflection/serialization safe) or **Bill Pugh Holder** (lazy, lock-free); if using DCL, **`volatile` is mandatory** to prevent publishing a partially constructed object.
- In Python, prefer module-level singletons or `threading.Lock` DCL (never rely on the GIL for check-then-act safety).
- In real architectures, prefer **Dependency Injection** (single shared instance passed via constructors) over static `getInstance()` globals.
- Related: [Concurrency Patterns](concurrency-patterns.md), [Concurrency README](README.md), [Creational Singleton Pattern](../03-design-patterns/01-creational/singleton.md), [Dependency Inversion](../02-solid-principles/05-dependency-inversion.md).
- Applied in: [Logger Library](../06-problems/03-domain-specific/19-design-logger-library.md), [Concurrent LRU Cache](../06-problems/04-advanced-niche/35-design-concurrent-lru-cache.md).
