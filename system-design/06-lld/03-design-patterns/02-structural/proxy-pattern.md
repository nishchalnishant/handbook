---
module: "System Design / Low-Level Design"
topic: "Proxy Pattern"
subtopic: "Interposing a same-interface surrogate for lazy loading, access control, caching, and remote/AOP stubs"
prerequisites: ["../../02-solid-principles/02-open-closed.md", "../../02-solid-principles/01-single-responsibility.md"]
difficulty: "intermediate"
tags: ["lld", "design-patterns", "structural", "proxy", "lazy-loading", "aop", "caching"]
status: "unread"
---

# Proxy Pattern

```mermaid
classDiagram
    class Image {
        <<interface>>
        +display()
    }
    class RealImage {
        -String filename
        +RealImage(String filename)
        +display()
        -loadFromDisk()
    }
    class ProxyImage {
        -String filename
        -RealImage realImage
        +ProxyImage(String filename)
        +display()
    }
    class Client {
        +render(Image img)
    }
    Image <|.. RealImage
    Image <|.. ProxyImage
    ProxyImage o-- RealImage : "controls access / lazy-inits"
    Client ..> Image : "uses"
```

## 1. The Problem & Intuition

You have a `HeavyReportGenerator` (or `RealImage`) that allocates 500 MB and takes 3 seconds to load on construction. Most users open the dashboard without running a report, and non-admins must be blocked from running or deleting sensitive documents at all. Wiring both directly into `ReportService` fails fast:

```java
class ReportService {
    private final HeavyReportGenerator generator = new HeavyReportGenerator(); // 3s + 500MB on boot

    void generateReport(User user) {
        if (!user.hasRole("ADMIN")) throw new SecurityException("Denied"); // mixed concerns
        generator.generate();
    }
}
```

Three things break immediately. Every user pays the 3-second, 500 MB initialization penalty even when the feature goes unused. `ReportService` violates Single Responsibility by mixing report execution with RBAC authorization, caching, and audit logging. And you cannot modify third-party or generated classes directly without breaking callers.

The **Proxy pattern** places a surrogate (`ProxyImage`, `SecureDocumentProxy`, `CachingWeatherProxy`) implementing the exact same interface (`Subject`) between the caller and the real object—like a celebrity's manager who screens calls, handles press requests from a prepared FAQ cache, and only wakes the celebrity when a vetted call actually gets through.

## 2. First-Principles Mechanics

Three participants carry the pattern:

- **Subject (`Image`, `DocumentService`, `WeatherService`)**: common interface so callers cannot tell proxy from real subject.
- **RealSubject (`RealImage`, `RealDocumentService`)**: the heavy, remote, or sensitive object performing real work.
- **Proxy (`ProxyImage`, `SecureDocumentProxy`, `CachingWeatherProxy`)**: implements `Subject`, controls lifecycle/access, and forwards permitted calls to `RealSubject`.

### Proxy variants

| Variant | What It Controls | Typical Production Example |
|---|---|---|
| **Virtual Proxy** | *When* a heavy object initializes (lazy load) | Thumbnail placeholder before 4K image loads; Hibernate `@OneToMany` lazy proxy |
| **Protection Proxy** | *Who* may call specific methods (RBAC/auth) | `SecureDocumentProxy` blocking non-admins; `Collections.unmodifiableList()` |
| **Caching Proxy** | *Whether* the real call executes or returns cached result | `CachingWeatherProxy`; Spring `@Cacheable` |
| **Remote Proxy** | *Where* the target lives across process/network boundaries | gRPC / RMI client stubs serializing RPCs |
| **Logging / AOP Proxy** | Cross-cutting audit, metrics, or transaction boundaries | Java `Proxy.newProxyInstance` / CGLIB powering Spring `@Transactional` |

### Proxy vs Decorator vs Adapter

| Pattern | Interface Changed? | Target Ownership | Core Intent |
|---|---|---|---|
| **Proxy** | No | Often creates/manages `RealSubject` internally | **Control access** (may block, cache, or defer creation) |
| [Decorator](decorator-pattern.md) | No | Receives wrapped `Component` from caller | **Add behavior** (always delegates through stack) |
| [Adapter](adapter-pattern.md) | **Yes** | Wraps `Adaptee` | **Translate** incompatible signatures |

## 3. Worked Numerical / Trace Example

Trace `ProxyImage("photo_4k.jpg")` when a page renders 20 image placeholders but the user only scrolls to 2 of them (`loadFromDisk()` costs `1,000 ms` + `50 MB`):

| Step | Call | `realImage` State | Cost | Output |
|---|---|---|---|---|
| 1 | `new ProxyImage("photo_4k.jpg")` (x20) | `null` | `0 ms`, `~0 B` | Placeholder created instantly |
| 2 | `img1.display()` (1st access) | `null -> new RealImage(...)` | `1,000 ms`, `50 MB` | Loads from disk & displays |
| 3 | `img1.display()` (2nd access) | Cached non-null | `< 1 ms`, `0 B` | Reuses loaded image |
| 4 | Unviewed 18 images | Remain `null` | `0 ms`, `0 B` | Saved `18 s` & `900 MB` |

Notice how **Protection + Virtual** composition avoids initializing a 500 MB report engine for unauthorized callers: `SecureProxy` checks `ADMIN` role *first* and throws `SecurityException` before `LazyProxy` ever touches disk.

## 4. Minimal Code / Config / Execution Pattern

```java
import java.util.HashMap;
import java.util.Map;

// 1. Virtual Proxy (Lazy Loading)
interface Image {
    void display();
}

class RealImage implements Image {
    private final String filename;

    RealImage(String filename) {
        this.filename = filename;
        System.out.println("Loading " + filename + " from disk (Heavy I/O)");
    }

    @Override
    public void display() {
        System.out.println("Displaying " + filename);
    }
}

class ProxyImage implements Image {
    private final String filename;
    private RealImage realImage;

    ProxyImage(String filename) {
        this.filename = filename;
    }

    @Override
    public void display() {
        if (realImage == null) {
            realImage = new RealImage(filename);
        }
        realImage.display();
    }
}

// 2. Protection Proxy (Access Control)
interface DocumentService {
    void readDocument(String docId);
    void deleteDocument(String docId);
}

class RealDocumentService implements DocumentService {
    public void readDocument(String docId)   { System.out.println("Reading " + docId); }
    public void deleteDocument(String docId) { System.out.println("Deleting " + docId); }
}

class SecureDocumentProxy implements DocumentService {
    private final DocumentService realService;
    private final String userRole;

    SecureDocumentProxy(DocumentService realService, String userRole) {
        this.realService = realService;
        this.userRole = userRole;
    }

    @Override
    public void readDocument(String docId) {
        System.out.println("[AUDIT] " + userRole + " read " + docId);
        realService.readDocument(docId);
    }

    @Override
    public void deleteDocument(String docId) {
        if (!"ADMIN".equals(userRole)) {
            throw new SecurityException("Only ADMIN can delete documents");
        }
        System.out.println("[AUDIT] ADMIN deleted " + docId);
        realService.deleteDocument(docId);
    }
}

// 3. Caching Proxy
interface WeatherService {
    String getWeather(String city);
}

class CachingWeatherProxy implements WeatherService {
    private final WeatherService realService;
    private final Map<String, String> cache = new HashMap<>();

    CachingWeatherProxy(WeatherService realService) {
        this.realService = realService;
    }

    @Override
    public String getWeather(String city) {
        return cache.computeIfAbsent(city, realService::getWeather);
    }
}
```

Python equivalent showing Virtual + Protection + Caching proxies sharing the same `Protocol` (and thread-safe lazy init with `threading.Lock`):

```python
import threading
from typing import Callable, Dict, Optional, Protocol


class ReportGenerator(Protocol):
    def generate(self, user_role: str) -> str: ...


class HeavyReportGenerator:
    def __init__(self) -> None:
        self.loaded = True  # simulates 500MB + 3s load

    def generate(self, user_role: str) -> str:
        return f"report_data_for_{user_role}"


class SecureLazyReportProxy:
    def __init__(self, factory: Callable[[], ReportGenerator]) -> None:
        self._factory = factory
        self._real: Optional[ReportGenerator] = None
        self._lock = threading.Lock()
        self._cache: Dict[str, str] = {}

    def generate(self, user_role: str) -> str:
        if user_role != "ADMIN":
            raise PermissionError("ADMIN role required")
        if user_role in self._cache:
            return self._cache[user_role]
        with self._lock:
            if self._real is None:
                self._real = self._factory()
        result = self._real.generate(user_role)
        self._cache[user_role] = result
        return result
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Unsynchronized lazy-init race | Two threads both construct 500 MB `RealImage` | Non-atomic `if (real == null) real = new ...` | Use double-checked locking (`volatile`), `synchronized`, or holder idiom |
| Self-invocation bypass (Spring AOP) | `@Transactional` / `@Cacheable` silently ignored inside same bean | `this.helperMethod()` calls target directly, skipping proxy | Extract into separate bean or invoke via injected self-proxy |
| Hibernate `LazyInitializationException` | `getOrders()` crashes after DB session closes | Virtual proxy accessed outside active transaction scope | Eager fetch (`JOIN FETCH`) or map DTO inside transaction boundary |
| Unbounded caching proxy leak | JVM/process heap grows until OOM | `HashMap` cache in `CachingProxy` has no TTL or max size | Use bounded LRU/TTL cache (`Caffeine` / `functools.lru_cache`) |
| Concrete class coupling | Caller injects `RealDocumentService` directly | Programming to concrete class instead of `Subject` interface | Program strictly to interface so proxy swaps transparently |

### When not to use it

Do not add a proxy when the target is cheap, local and unrestricted: the indirection costs a call, hides stack frames and can surprise callers (Spring self-invocation is the standard example). If the only goal is to add behavior around every call, say so and use [Decorator](decorator-pattern.md); if the interface must change, you want [Adapter](adapter-pattern.md). A proxy that quietly changes semantics (swallowing exceptions, retrying non-idempotent calls) violates substitutability and makes bugs hard to find.

### Where it shows up in real systems

At infrastructure scale a sidecar such as Envoy is a remote and protection proxy: it terminates mTLS, enforces authorization, retries and rate limits on behalf of a service that believes it is calling its peer directly. gRPC stubs are remote proxies, ORM lazy collections are virtual proxies, and `@Transactional` and `@Cacheable` work through generated proxies. The distinguishing question for Proxy versus Decorator is who controls the target's lifecycle and access, not whether the code looks similar.

**What breaks first in practice:** **Spring AOP self-invocation bypass** and **Hibernate `LazyInitializationException`**—not proxy method overhead. Because Java/Spring proxies sit *outside* the target object, an internal `this.method()` call bypasses the proxy completely; and a virtual lazy-loading proxy fails loudly if accessed after its backing DB connection closes.

## 6. Interview Angles

**[Easy] What is the Proxy pattern, and name three common types.**
Proxy provides a surrogate implementing the same interface as a real object to control access to it. Three core types: **Virtual Proxy** (defers expensive creation until first use, like Hibernate lazy loading), **Protection Proxy** (enforces RBAC permissions before forwarding), and **Caching Proxy** (serves repeated calls from a cache without hitting the real service).
**Cross-questions to expect:** Why must Proxy and RealSubject share an interface? Give a real-world analogy (celebrity manager, API gateway).
**Trap:** Letting the client depend on `RealImage` directly so a `ProxyImage` cannot be swapped in.

**[Medium] Proxy vs Decorator vs Adapter?**
All wrap another object: **Adapter** *changes* the interface to fix incompatibility. **Decorator** keeps the *same* interface to *add* stackable behaviors from outside and always forwards down the chain. **Proxy** keeps the *same* interface to *control access* (it may instantiate `RealSubject` lazily, return a cached response, or throw `SecurityException` without ever calling `RealSubject`).
**Cross-questions to expect:** How do dynamic proxies (`InvocationHandler` / CGLIB) power Spring AOP? What happens on `this.foo()` self-invocation?
**Trap:** Explaining Proxy as "just another name for Decorator"—miss the *access control / lifecycle ownership* distinction and interviewers flag it immediately.

**[Hard] Design a thread-safe Virtual + Caching + Remote Proxy for an external pricing API with latency spikes and stampeding misses.**
Wrap the remote client (`RemoteProxy` stub) inside a `CachingProxy` implementing the domain `PricingService` interface. Guard cold cache misses with singleflight/per-key coalescing (so 500 concurrent requests for `"SKU-42"` trigger **1** upstream RPC instead of 500), bound the cache with LRU + TTL + jittered expiration, and add circuit-breaking / stale-while-revalidate fallback inside the proxy so upstream timeouts fail gracefully without modifying caller code.
**Cross-questions to expect:** How does Java `Proxy.newProxyInstance` differ from CGLIB subclass proxies when a target has no interface or `final` methods?
**Trap:** Using plain `HashMap` + `if (real == null)` in a multi-threaded proxy, causing race-condition double initialization and `ConcurrentModificationException`.

## 7. Takeaways & Connections

- Proxy keeps the **same interface** as `RealSubject` to **control access**: when to create (Virtual), who can call (Protection), whether to call (Caching), or where it lives (Remote).
- Always synchronize lazy initialization (`volatile` + lock) and bound caching proxies with TTL/LRU eviction.
- Watch out for AOP self-invocation bypasses (`this.method()`) and closed-session lazy proxy traps.
- Siblings: [Decorator](decorator-pattern.md) (adds stackable behavior), [Adapter](adapter-pattern.md) (translates incompatible interface), [Facade](facade-pattern.md) (simplifies multi-class subsystem).
- Principles & method: [Open/Closed](../../02-solid-principles/02-open-closed.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Spotting the pattern](../../00-methodology/05-spotting-the-pattern.md), [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Design HTTP Tunneling Service](../../06-problems/04-advanced-niche/30-design-tunneling-service.md).
- Condensed book notes: [Proxy (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/05-structural/07-proxy.md); overview of the family in [structural overview](../../../08-reference/book-notes/dive-into-design-patterns/05-structural/00-structural-overview.md).
