---
module: "System Design / Low-Level Design"
topic: "Futures & Async Patterns"
subtopic: "Future vs CompletableFuture, thenApply/thenCompose chaining, allOf/anyOf fan-out, orTimeout fallbacks, promise bridging"
prerequisites: ["README.md", "concurrency-patterns.md"]
difficulty: "intermediate"
tags: ["lld", "concurrency", "completablefuture", "async", "fan-out", "timeouts", "java"]
status: "unread"
---

# Futures & Async Patterns

```mermaid
flowchart LR
    R["Request"] --> F{"Calls independent?"}
    F -->|"Yes"| A["allOf (fan-out)"]
    F -->|"No, dependent"| C["thenCompose (chain)"]
    A --> T["orTimeout (deadline)"]
    C --> T
    T --> E["exceptionally (fallback)"]
    E --> J["join() at the sync boundary only"]
```

## 1. The Problem & Intuition

A product page needs the user profile, their orders, and their balance. Each lives behind a different service that takes about 200ms. The naive code calls them one after another and blocks on each: `getProfile()`, then `getOrders()`, then `getBalance()`. The page takes 600ms, and the request thread sits idle for all 600ms of it.

At low traffic that is only slow. Under load it is an outage. A server with a 500-thread pool, holding each thread for 600ms, can serve at most about 833 requests per second (500 / 0.6s). Request 501 queues until thread 1 is free. Now let one dependency degrade to 30 seconds. Every thread parks on that call, the pool drains, and the service stops answering even the endpoints that never touch the slow dependency. This is the classic cascade.

Two ideas fix it, and every pattern in this lesson combines them:

1. **Don't block between steps.** Describe the pipeline as callbacks ("when A finishes, run B"), so no thread is pinned while I/O is in flight.
2. **Don't sequence independent work.** Start all independent calls at once, so latency becomes the *max* of the calls, not their *sum*.

A third idea keeps the first two safe: **every remote call gets a deadline and a fallback.**

## 2. First-Principles Mechanics

`java.util.concurrent.Future` is a handle to a result that will exist later. Its only retrieval methods are `get()` and `get(timeout)`, and both block. It cannot say "when done, do X", so any multi-step workflow ends up blocking between steps.

`CompletableFuture<T>` adds *completion stages*. Each `thenX` call registers a continuation that runs on completion: on the completing thread, or on a supplied executor for the `...Async` variants. The pipeline is a small dependency graph, and threads are needed only while a stage actually computes.

| Operation | Shape | Purpose |
|---|---|---|
| `supplyAsync(fn, executor)` | `() -> T` | Start async work on a chosen pool |
| `thenApply(fn)` | `T -> R` | Synchronous transform (like `map`) |
| `thenCompose(fn)` | `T -> CF<R>` | Dependent async call (like `flatMap`); avoids `CF<CF<R>>` |
| `thenCombine(other, fn)` | `(T, U) -> R` | Merge two independent futures |
| `allOf(fs...)` | `CF<Void>` | Wait for all; fails fast on the first exception |
| `anyOf(fs...)` | `CF<Object>` | First to complete wins (hedged reads) |
| `orTimeout(t, unit)` | `CF<T>` | Complete exceptionally with `TimeoutException` |
| `completeOnTimeout(v, t, unit)` | `CF<T>` | Complete with a default on timeout |
| `exceptionally(fn)` | `Throwable -> T` | Recover on failure only |
| `handle((r, ex) -> ...)` | `(T, Throwable) -> R` | Runs on success *and* failure |
| `whenComplete((r, ex) -> ...)` | side effect | Log or record metrics; result unchanged |
| `new CompletableFuture<>()` | promise | Bridge a callback API with `complete` / `completeExceptionally` |

**Retrieval semantics.**
- `get()` throws checked `ExecutionException`.
- `join()` throws unchecked `CompletionException`.
- `getNow(default)` never blocks.
- `isDone()` polls without blocking.

**Invariant:** block only at the sync boundary, such as `main` or a servlet-style handler. Never block inside a stage that another stage's progress depends on.

**Executor choice matters.** Without an executor argument, async stages run on `ForkJoinPool.commonPool()`. That pool is sized to the CPU count and shared JVM-wide, so blocking I/O on it starves unrelated work. For I/O-bound calls, pass a dedicated, bounded executor.

## 3. Worked Numerical / Trace Example

Use the three-service dashboard above: profile 200ms, orders 200ms, balance 200ms. Add a dependent chain on the side: fetch the user ID (100ms), then fetch the profile by that ID (150ms), then format the result (10ms).

| Scenario | Wall-clock latency | Thread time held |
|---|---|---|
| Sequential blocking, 3 independent calls | 200 + 200 + 200 = **600ms** | 600ms |
| `allOf` fan-out, 3 independent calls | max(200, 200, 200) = **200ms** | ≈0 while I/O is in flight (non-blocking client) |
| Dependent chain with `.get()` between steps | 100 + 150 + 10 = **260ms** | 260ms |
| Dependent chain with `thenCompose` | still **260ms** (true dependencies) | only the 10ms format step |

Chaining does not make dependent work faster. It frees the thread. Fan-out is what cuts latency.

**Capacity impact.** With a 500-thread pool, the blocking version caps throughput at 500 / 0.6 ≈ 833 req/s. The fan-out version with a non-blocking HTTP client holds a thread only for the CPU work, say 5ms. That lifts the cap to about 100,000 req/s by the thread count alone, at which point CPU or downstream capacity becomes the real limit.

**Timeout trace.** The SLA is 500ms, and the orders service occasionally stalls for 30s.

| Time | Event |
|---|---|
| t=0ms | All three calls start; orders has `orTimeout(500ms)` |
| t=200ms | Profile and balance complete |
| t=500ms | Orders completes exceptionally with `TimeoutException`; `exceptionally` substitutes the cached orders |
| t=501ms | `allOf` completes; the page renders with stale orders and the response goes out |

Without the timeout, each such request holds its resources for 30s. At 833 req/s, the pool is gone in under a second.

## 4. Minimal Code / Config / Execution Pattern

```java
import java.util.List;
import java.util.concurrent.*;

public class Dashboard {
    // Dedicated bounded pool for I/O; never block the common pool.
    private final ExecutorService io = new ThreadPoolExecutor(
            32, 32, 0L, TimeUnit.MILLISECONDS,
            new ArrayBlockingQueue<>(1000),
            new ThreadPoolExecutor.CallerRunsPolicy());   // backpressure, not unbounded queueing

    record Profile(String name) {}
    record Orders(List<String> ids) {}
    record Balance(long cents) {}
    record Page(Profile p, Orders o, Balance b) {}

    CompletableFuture<Profile> fetchProfile(String id) {
        return CompletableFuture.supplyAsync(() -> new Profile("nis"), io);
    }
    CompletableFuture<Orders> fetchOrders(String id) {
        return CompletableFuture.supplyAsync(() -> new Orders(List.of("o1")), io);
    }
    CompletableFuture<Balance> fetchBalance(String id) {
        return CompletableFuture.supplyAsync(() -> new Balance(4200), io);
    }

    // Fan-out with a per-call deadline and fallback.
    CompletableFuture<Page> page(String userId) {
        CompletableFuture<Profile> p = fetchProfile(userId)
                .orTimeout(500, TimeUnit.MILLISECONDS);
        CompletableFuture<Orders> o = fetchOrders(userId)
                .completeOnTimeout(new Orders(List.of()), 500, TimeUnit.MILLISECONDS);
        CompletableFuture<Balance> b = fetchBalance(userId)
                .orTimeout(500, TimeUnit.MILLISECONDS)
                .exceptionally(ex -> new Balance(-1));    // degrade, don't fail the page

        return CompletableFuture.allOf(p, o, b)
                .thenApply(v -> new Page(p.join(), o.join(), b.join()));  // join is safe: all done
    }

    // Dependent chain: each step needs the previous result.
    CompletableFuture<String> profileView(String session) {
        return CompletableFuture.supplyAsync(() -> "user-" + session, io)
                .thenCompose(this::fetchProfile)           // async dependency (flatMap)
                .thenApply(Profile::name)                  // sync transform (map)
                .handle((name, ex) -> ex == null ? name : "guest");
    }

    // Hedged read: first replica wins; cancel the rest.
    Object hedgedRead(List<CompletableFuture<Object>> replicas) {
        Object first = CompletableFuture.anyOf(replicas.toArray(new CompletableFuture[0])).join();
        replicas.forEach(f -> f.cancel(false));
        return first;
    }

    // Promise bridge: adapt a callback API.
    interface Callback<T> { void ok(T v); void fail(Throwable t); }
    interface Client { void get(String url, Callback<String> cb); }

    CompletableFuture<String> fetchAsync(Client client, String url) {
        CompletableFuture<String> f = new CompletableFuture<>();
        client.get(url, new Callback<>() {
            public void ok(String v) { f.complete(v); }
            public void fail(Throwable t) { f.completeExceptionally(t); }
        });
        return f;
    }

    public static void main(String[] args) {
        Dashboard d = new Dashboard();
        System.out.println(d.page("u1").join());   // block only here, at the sync boundary
        d.io.shutdown();
    }
}
```

**Pattern decision matrix**

| Need | Use |
|---|---|
| One async task, block for the result | `executor.submit()` + `future.get(timeout)` |
| Transform a result without blocking | `thenApply` |
| Next async call depends on the previous result | `thenCompose` |
| Merge two independent results | `thenCombine` |
| Fan out N calls and aggregate | `allOf` + `join` each (safe after `allOf`) |
| First of N wins | `anyOf` + cancel the losers |
| Enforce a deadline | `orTimeout` or `completeOnTimeout` |
| Recover from failure | `exceptionally` / `handle` |
| Wrap a callback API | `new CompletableFuture<>()` + `complete` |

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Thread-pool exhaustion | Latency spikes everywhere; healthy endpoints time out | Blocking `get()` on I/O inside pooled threads | Chain with `thenCompose`; block only at the boundary |
| Common-pool starvation | Parallel streams and unrelated async work stall | `supplyAsync` without an executor doing blocking I/O | Pass a dedicated, bounded I/O executor |
| Missing deadline | One slow dependency takes the whole service down | No `orTimeout` on remote calls | A timeout on every remote stage, plus a fallback |
| Swallowed exception | Future never observed; silent data loss | Nobody calls `join` or attaches `exceptionally` | Always terminate chains with `handle`/`whenComplete` plus logging |
| Nested future | Type `CF<CF<T>>`; code blocks to unwrap | Used `thenApply` for an async call | Use `thenCompose` |
| `allOf` hides partial results | One failure fails the whole page | `allOf` fails fast | Give each branch its own `exceptionally` before `allOf` |
| Cancel doesn't stop work | Losing hedged requests keep consuming capacity | `cancel` doesn't interrupt `CompletableFuture` tasks | Make downstream calls cancellable themselves (client-side abort) |
| Unbounded queue | Memory grows; latency drifts to seconds | `Executors.newFixedThreadPool` uses an unbounded queue | Bounded queue plus a rejection policy (`CallerRunsPolicy`) |
| Lost context | Missing trace IDs or MDC in logs | Thread hops between stages | Propagate context explicitly or with a context-aware executor |

**What breaks first in practice:** a missing timeout on one dependency, combined with blocking calls on a shared pool. Fan-out makes this *worse* if it is unguarded, because one request now holds N in-flight calls. Deadlines and bounded pools come before cleverness.

Async pipelines also cost debuggability. Stack traces span threads, so the frame that "caused" the failure is often absent. Budget for structured logging per stage.

## 6. Interview Angles

**[Easy] What's the difference between `Future` and `CompletableFuture`?**
`Future` is a read-only handle with blocking `get()`: no callbacks, no composition, and no way to complete it manually. `CompletableFuture` implements `CompletionStage`, so you can chain (`thenApply`, `thenCompose`), combine (`allOf`, `thenCombine`), recover (`exceptionally`, `handle`), add deadlines (`orTimeout`), and complete it yourself (`complete`), which makes it a promise.
**Cross-questions to expect:** What do `get()` and `join()` throw? (`ExecutionException`, checked; `CompletionException`, unchecked.)
**Trap:** Saying `CompletableFuture` makes code "faster". Chaining frees threads; only parallelizing independent calls reduces latency.

**[Medium] You need data from 3 services, each with 200ms p50. Design the call and its failure behaviour.**
Start all three concurrently with `supplyAsync` on a dedicated I/O executor. Wrap each in `orTimeout(500ms)` with its own `exceptionally` fallback (a cached value or a degraded section), then `allOf(...).thenApply(...)` to assemble. Latency is about 200ms (the max), and a single slow dependency degrades one section instead of failing the page.
**Cross-questions to expect:** Why per-branch fallbacks rather than one at the end? (`allOf` fails fast and you lose the successful results.) What does p99 look like? (The slowest of three tails, so fan-out amplifies tail latency; consider hedging.)
**Trap:** Calling `.join()` on each future in sequence *before* starting the others, which silently makes it sequential again.

**[Hard] Implement a hedged read across 3 replicas. What can go wrong?**
Issue the read to the primary; if it hasn't answered by roughly the p95 latency, issue to a second replica (or issue to all three at once), then `anyOf` and cancel the losers. Risks:
- Load amplification: up to 3x the reads, so hedge only after a delay and cap the hedge rate at about 5%.
- `cancel(false)` does not interrupt a `CompletableFuture`'s underlying work, so the losers keep consuming replica capacity unless the client supports aborts.
- `anyOf` completes with the first *exceptional* result too, so filter failures (complete a manual promise only on success, and fail it only when all have failed).

**Cross-questions to expect:** How does this interact with retries? (Hedges and retries multiply; use a shared retry budget.) Are reads idempotent? (They must be. Never hedge non-idempotent writes.)
**Trap:** Using `anyOf` naively and returning the fastest *error*.

## 7. Takeaways & Connections

- Blocking between I/O steps wastes threads; under load, wasted threads become an outage.
- `thenCompose` handles dependent steps, `allOf` handles independent ones, and latency becomes max instead of sum.
- Every remote stage gets `orTimeout`/`completeOnTimeout` plus a per-branch fallback.
- Use a dedicated bounded executor for I/O; never block `ForkJoinPool.commonPool()`.
- Block (`join`) only at the sync boundary.

**Related:**
- [Concurrency Patterns](./concurrency-patterns.md)
- [Producer-Consumer](./producer-consumer.md)
- [Thread-Safe Singleton](./thread-safe-singleton.md)
- [Overload Control & Timeouts](../../03-scaling/06-overload-control-and-timeouts.md)
- [Queueing & Tail Latency](../../03-scaling/05-queueing-and-tail-latency.md)

**Applied in:**
- [Notification System](../06-problems/02-frequent-problems/16-design-notification-system.md)
- [Ride Sharing](../06-problems/03-domain-specific/22-design-ride-sharing.md)
- [Pub-Sub](../06-problems/03-domain-specific/23-design-pub-sub.md)
- [S3 Object Storage](../06-problems/04-advanced-niche/26-design-s3-object-storage.md)
- [Tunneling Service](../06-problems/04-advanced-niche/30-design-tunneling-service.md)
- [Download Manager](../06-problems/04-advanced-niche/32-design-download-manager.md)
- [Lock-Free Queue](../06-problems/04-advanced-niche/34-design-lock-free-queue.md)
- [High-Contention Counter](../06-problems/04-advanced-niche/36-design-high-contention-counter.md)
