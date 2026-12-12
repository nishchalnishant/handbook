---
module: "System Design / Low-Level Design"
topic: "Singleton Pattern"
subtopic: "Double-checked locking, volatile, static holder, enum singleton, and DI alternatives"
prerequisites: ["../../02-solid-principles/01-single-responsibility.md", "../../02-solid-principles/05-dependency-inversion.md"]
difficulty: "intermediate"
tags: ["06-lld", "design-patterns", "creational", "singleton", "concurrency"]
status: "unread"
---

# Singleton Pattern

```mermaid
flowchart TD
    Caller["Caller requests ConnectionPool.getInstance()"] --> FastCheck{"instance == null ? (No Lock)"}
    FastCheck -->|"No (99.99% fast path)"| ReturnInst["Return volatile instance"]
    FastCheck -->|"Yes"| AcquireLock["Enter synchronized(ConnectionPool.class)"]
    AcquireLock --> SecondCheck{"instance == null ? (Under Lock)"}
    SecondCheck -->|"No (lost race)"| ReturnInst
    SecondCheck -->|"Yes (winner)"| CreateInst["Allocate, Construct, Assign volatile instance"]
    CreateInst --> ReturnInst
```

## 1. The Problem & Intuition

Suppose you are building a database `ConnectionPool` capped at 10 connections, and every service calls `new ConnectionPool()`:

```java
// ServiceA opens 10 connections
ConnectionPool poolA = new ConnectionPool();
// ServiceB opens another 10 connections
ConnectionPool poolB = new ConnectionPool();
```

Three things break immediately:

1. **Resource exhaustion.** Two services silently open 20 connections instead of 10; ten services open 100 and exhaust the database's `max_connections` limit.
2. **Split state.** When `ServiceA` calls `poolA.release(conn)`, `ServiceB` never sees that freed connection because it holds an isolated list inside `poolB`.
3. **No global coordination.** Tracking active connections, rotating shared configuration, or writing sequentially to a single log sink fails if every caller creates its own copy.

The constraint is **exactly-one-instance semantics**: block external `new` calls with a `private` constructor, store the single instance inside the class, and expose one global access point (`getInstance()`). The mental model is the president of a country or a single central air-traffic control tower—everyone asking for "the tower" must reach the exact same coordinator, regardless of who asks or when.

## 2. First-Principles Mechanics

Creating one instance in single-threaded code is trivial (`if (instance == null) instance = new ConnectionPool();`). Under concurrency, however, initialization must satisfy **atomicity** (two threads cannot both construct an instance) and **publication safety** (no thread can observe a half-constructed object).

### Five Implementation Forms (Java)

| Form | Lazy? | Thread-safe? | Fast-path cost | Reflection / Serialization safe? | Verdict |
|---|---|---|---|---|---|
| Naive lazy (`if (instance == null)`) | Yes | **No (race)** | None | No | Broken under concurrency |
| `synchronized getInstance()` | Yes | Yes | Acquires lock on **every call** | No | Simple, hurts high-QPS throughput |
| **Double-Checked Locking (DCL + `volatile`)** | Yes | Yes | Single `volatile` read (no lock) | Vulnerable without guards | Standard Java interview implementation |
| **Bill Pugh Static Holder** | Yes | Yes | Plain field read (no lock) | Vulnerable without guards | Cleanest lazy class-based singleton |
| **Enum Singleton (`enum { INSTANCE; }`)** | Eager at enum load | **Yes (JVM guarantee)** | Plain enum ref | **Yes (immune by spec)** | Joshua Bloch's *Effective Java* best practice |

### Why `volatile` Is Mandatory in Double-Checked Locking

Executing `instance = new ConnectionPool();` is not one atomic CPU operation; the JVM breaks it into three steps:
1. Allocate memory for the `ConnectionPool` object.
2. Initialize fields and run the `ConnectionPool()` constructor.
3. Assign the memory reference to `instance`.

Without `volatile`, the compiler and CPU are permitted to **reorder steps 2 and 3** (since within a single thread the result looks identical). If Thread A writes the reference to `instance` before the constructor finishes, Thread B executing the outer `if (instance == null)` check sees `instance != null`, skips the lock, and uses a **partially constructed object** whose `availableConnections` list may still be `null` or empty. Declaring `private static volatile ConnectionPool instance;` inserts a memory barrier forbidding that reordering and guarantees happens-before visibility across cores.

### Why Enum and Static Holder Need No Locks

- **Static Holder (`private static class Holder`)**: the JVM guarantees that a class is initialized lazily when first referenced and that class initialization is strictly synchronized by the classloader—zero explicit `synchronized` keywords needed.
- **Enum (`public enum Singleton { INSTANCE; }`)**: adds two superpowers beyond thread-safe class loading: Java forbids calling an enum constructor via `Reflection.newInstance()`, and Java's serialization mechanism guarantees deserializing an enum constant returns the exact same `INSTANCE` without needing a `readResolve()` method.

### Why Singleton Is Often an Anti-Pattern (and Dependency Injection)

Even a bug-free Singleton couples callers to a concrete global object (`DatabasePool.getInstance()`), creating **hidden dependencies**, violating the Single Responsibility Principle (the class manages both its own lifecycle and connection pooling) and Dependency Inversion, and making unit testing painful because you cannot swap in a mock or `InMemoryConnectionPool` per test. In modern backends (Spring, Guice, FastAPI `Depends`), **let the DI container manage a single shared instance (singleton scope) and inject it via the constructor**.

## 3. Worked Numerical / Trace Example

### Race trace: Naive lazy `getInstance()`

| Step | Thread A | Thread B | `instance` value |
|---|---|---|---|
| 1 | Calls `getInstance()`, reads `instance == null` (`true`), pauses before `new` | — | `null` |
| 2 | — | Calls `getInstance()`, reads `instance == null` (`true`), runs `new ConnectionPool()` | `Pool#B` |
| 3 | Resumes, runs `new ConnectionPool()`, overwrites `instance` | Uses `Pool#B` (now orphaned!) | `Pool#A` |

Result: **2 pools created** (`20` DB connections instead of `10`), and Thread B's state in `Pool#B` is detached from the global `instance`.

### Reordering trace without `volatile` (DCL bug)

| Step | Thread A (under lock) | Thread B (outer fast check, no lock) | State of object at `0x500` |
|---|---|---|---|
| 1 | Allocates `0x500`, writes `instance = 0x500` (**reordered before constructor!**) | — | Uninitialized (`MAX_POOL_SIZE` list empty) |
| 2 | — | Reads `instance == null` $\rightarrow$ `false`, returns `0x500` | **Thread B calls `getConnection()` on uninitialized pool!** |
| 3 | Runs constructor body on `0x500` | Crashes or reads stale defaults | Too late |

### Lock-acquisition math (10,000 calls across threads)

- **`synchronized getInstance()`**: **10,000 lock acquisitions** (every single caller blocks on the monitor, even after initialization).
- **DCL with `volatile`**: **1 lock acquisition** (or at most $T$ for the $T$ threads racing at cold start); the remaining **9,999 calls** hit the lock-free `volatile` fast path.

## 4. Minimal Code / Config / Execution Pattern

### Java: Double-Checked Locking, Enum, Static Holder, and DI Alternative

```java
import java.util.ArrayList;
import java.util.List;

// 1. Thread-Safe Double-Checked Locking Singleton
class ConnectionPool {
    private static volatile ConnectionPool instance; // volatile is mandatory!
    private static final int MAX_POOL_SIZE = 10;

    private final Object poolLock = new Object();
    private final List<String> availableConnections = new ArrayList<>();
    private final List<String> usedConnections = new ArrayList<>();

    private ConnectionPool() {
        for (int i = 0; i < MAX_POOL_SIZE; i++) {
            availableConnections.add("conn-" + i);
        }
    }

    public static ConnectionPool getInstance() {
        ConnectionPool result = instance; // Local ref avoids extra volatile read on fast path
        if (result == null) {
            synchronized (ConnectionPool.class) {
                result = instance;
                if (result == null) {
                    result = new ConnectionPool();
                    instance = result;
                }
            }
        }
        return result;
    }

    // Singleton guarantees 1 instance; poolLock guarantees thread-safe internal state!
    public String acquire() {
        synchronized (poolLock) {
            if (availableConnections.isEmpty()) {
                throw new IllegalStateException("No available connections");
            }
            String conn = availableConnections.remove(availableConnections.size() - 1);
            usedConnections.add(conn);
            return conn;
        }
    }

    public void release(String conn) {
        synchronized (poolLock) {
            if (usedConnections.remove(conn)) {
                availableConnections.add(conn);
            }
        }
    }
}

// 2. Enum Singleton (Effective Java — reflection & serialization safe)
enum ConfigRegistry {
    INSTANCE;

    public String getRegion() {
        return "ap-south-1";
    }
}

// 3. Bill Pugh Static Holder Idiom (lazy + lock-free)
class MetricsLogger {
    private MetricsLogger() {}

    private static class Holder {
        private static final MetricsLogger INSTANCE = new MetricsLogger();
    }

    public static MetricsLogger getInstance() {
        return Holder.INSTANCE;
    }
}

// 4. Preferred Production Alternative: Dependency Injection (testable!)
class UserService {
    private final ConnectionPool pool;

    public UserService(ConnectionPool pool) {
        this.pool = pool;
    }

    public void createUser() {
        String conn = pool.acquire();
        try {
            // Execute query with conn
        } finally {
            pool.release(conn);
        }
    }
}
```

### Python 3.9 equivalent (thread-safe DCL `__new__` + module-level idiom)

```python
import threading
from typing import List, Optional


class ConnectionPool:
    _instance: Optional["ConnectionPool"] = None
    _init_lock = threading.Lock()

    def __new__(cls) -> "ConnectionPool":
        if cls._instance is None:
            with cls._init_lock:
                if cls._instance is None:
                    inst = super().__new__(cls)
                    inst._pool_lock = threading.Lock()
                    inst._available = [f"conn-{i}" for i in range(10)]
                    inst._used = []
                    cls._instance = inst
        return cls._instance

    def acquire(self) -> str:
        with self._pool_lock:
            if not self._available:
                raise RuntimeError("No available connections")
            conn = self._available.pop()
            self._used.append(conn)
            return conn

    def release(self, conn: str) -> None:
        with self._pool_lock:
            if conn in self._used:
                self._used.remove(conn)
                self._available.append(conn)


p1 = ConnectionPool()
p2 = ConnectionPool()
assert p1 is p2
```

*(Note: In idiomatic Python, a module is imported once and cached in `sys.modules`, so exposing a single module-level object `pool = ConnectionPool()` is usually preferred over `__new__` overrides.)*

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Missing `volatile` in DCL | Random `NullPointerException` or uninitialized fields at startup | CPU/JIT reorders reference assignment ahead of constructor | Declare `private static volatile` and use a local variable in `getInstance()` |
| Instance is safe, methods are not | `IndexOutOfBoundsException` or lost connections under load | Assuming singleton initialization makes `acquire()`/`release()` thread-safe | Synchronize mutable internal state (`poolLock`, concurrent collections, or atomics) |
| Reflection attack | Test or library calls `Constructor.setAccessible(true)` and creates a 2nd instance | Private constructor only enforced at compile time | Guard inside constructor (`if (instance != null) throw ...`) or use `enum` singleton |
| Serialization creates duplicate | Deserializing a singleton yields a different object (`a != b`) | `ObjectInputStream` constructs a new instance bypassing `getInstance()` | Implement `protected Object readResolve() { return getInstance(); }` or use `enum` |
| Multiple ClassLoaders | Two "singletons" exist inside the same JVM (e.g., plugin/servlet containers) | `static` fields are per-`ClassLoader`, not strictly per-JVM | Be aware of classloader boundaries; externalize shared state (Redis/DB) across JVMs |
| Hidden global coupling in tests | Test A mutates Singleton config, causing Test B to fail flakily | Global mutable state shared across test suite | Prefer constructor Dependency Injection; inject a fresh or mocked collaborator per test |

**What breaks first in practice:** Testability and hidden state leaks, closely followed by unsynchronized internal methods. Teams make `getInstance()` thread-safe, forget to synchronize the collections inside the singleton, and hit race conditions the moment two request threads mutate `availableConnections` concurrently. Even when thread-safe, hardcoded `.getInstance()` calls across 40 services make parallel unit testing impossible without reflection hacks—which is why DI containers manage singletons by scope rather than baking static globals into domain classes.

### Versus the nearest alternatives, and when not to use it

A class of only `static` methods looks similar but cannot implement an interface, cannot be swapped for a test double, and has no lifecycle. A DI-scoped singleton gives the same one-instance behaviour while keeping the class ignorant of its own cardinality, which is why it is the default in Spring, Guice and FastAPI `Depends`. Do not use a hand-written Singleton for mutable shared state that tests must reset, for anything that must be unique across processes (that needs a database row, a lock service or leader election, not a static field), or when you merely want to avoid passing an argument.

## 6. Interview Angles

**[Easy] Why is Singleton often called an anti-pattern, and when is it actually justified?**
It acts as disguised global state: callers hide their dependencies inside `Foo.getInstance()`, violating Dependency Inversion and making unit testing with mocks hard. It is justified only when **exactly one instance** is a strict domain or resource invariant (e.g., a hardware driver handle, logger registry, or connection pool), and even then a DI container managing a single shared bean via constructor injection is usually cleaner.

**Cross-questions:** How does a Singleton differ from a utility class with only `static` methods? Can a Singleton implement an interface?
**Trap:** Saying "use Singleton whenever you want to save memory" for stateless services—just pass one DI-managed instance instead of baking a global static accessor into the class.

**[Medium] Walk through Double-Checked Locking and explain why `volatile` is non-negotiable.**
The outer `if (instance == null)` avoids acquiring a lock on 99.99% of calls after initialization. The inner `synchronized` + second `if (instance == null)` ensures only the first thread constructs the instance. Without `volatile`, instruction reordering allows the JVM to assign the memory reference to `instance` before running the constructor, causing another thread on the outer check to read a non-null, half-constructed object. (For a deep dive on concurrency mechanics, see [Thread-Safe Singleton](../../04-concurrency/thread-safe-singleton.md).)

**Cross-questions:** What is the Bill Pugh Static Holder pattern, and how does it compare to DCL? Why assign `instance` to a local variable `result` inside `getInstance()`?
**Trap:** Saying `volatile` is only to prevent caching `null`—its critical role in DCL is preventing **partial-object publication** via memory-barrier ordering.

**[Hard] How can a Java Singleton be broken at runtime, and how do you make it unbreakable?**
Three mechanisms can break a classic class-based Singleton: (1) **Reflection** calling `ctor.setAccessible(true)`—defend by throwing an `IllegalStateException` in the private constructor if `instance != null`; (2) **Serialization** (`ObjectInputStream` creates a new instance)—defend by adding `readResolve()` returning `getInstance()`; (3) **`clone()`** if a superclass implements `Cloneable`—defend by overriding `clone()` to throw `CloneNotSupportedException`. Using `public enum Singleton { INSTANCE; }` blocks reflection and serialization attacks automatically at the JVM level.

**Cross-questions:** What happens if the application runs across two JVMs or two ClassLoaders? If a Singleton holds a `ConnectionPool`, how do you prevent it from becoming a lock bottleneck?
**Trap:** Claiming `enum` singleton works when you need lazy initialization with runtime parameters passed to `getInstance(Config cfg)`—enums cannot accept dynamic constructor args at first call.

## 7. Takeaways & Connections

- Singleton enforces **one shared instance** (`private` constructor + `static` holder + `getInstance()`), essential for coordinating scarce global resources like connection pools or log sinks.
- In concurrent Java, use **Double-Checked Locking with `volatile`**, the **Bill Pugh Static Holder** idiom, or **Joshua Bloch's `enum` Singleton** (immune to reflection and serialization).
- Thread-safe `getInstance()` does **not** make the singleton's internal methods thread-safe—protect mutable fields explicitly.
- In production architectures, prefer **Dependency Injection** (one shared instance injected via constructor) over hardcoded static `.getInstance()` calls.
- Concurrency deep-dive: [Thread-Safe Singleton](../../04-concurrency/thread-safe-singleton.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md).
- Sibling creational patterns: [Factory Pattern](factory-pattern.md), [Abstract Factory](abstract-factory-pattern.md), [Builder Pattern](builder-pattern.md), [Prototype Pattern](prototype-pattern.md).
- Principle backing & applied problems: [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md), [Design a Parking Lot](../../06-problems/01-core-problems/01-design-parking-lot.md), [Design a Logger Library](../../06-problems/03-domain-specific/19-design-logger-library.md), [Mediator Pattern](../03-behavioral/mediator-pattern.md).
- Condensed book notes: [Singleton (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/04-creational/05-singleton.md).
