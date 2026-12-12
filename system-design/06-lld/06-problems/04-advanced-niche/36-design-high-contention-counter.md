---
module: "System Design / Low-Level Design"
topic: "Design High-Contention Counter"
subtopic: "AtomicLong CAS contention & false sharing vs StripedCounter and Java LongAdder (base + Cell striping)"
prerequisites: ["../../04-concurrency/concurrency-patterns.md", "34-design-lock-free-queue.md"]
difficulty: "hard"
tags: ["06-lld", "lld", "high-contention-counter", "striped-counter", "longadder", "eventual-consistency", "java"]
status: "unread"
---

# Design High-Contention Counter

```mermaid
flowchart LR
    T["Writer Thread Calls increment(delta)"] --> B["Fast Path: CAS on base (AtomicLong)"]
    B -->|"CAS Succeeds (low contention)"| D["Done (1 atomic op)"]
    B -->|"CAS Fails (contention detected)"| H["Hash threadId -> padded Cell[i]"]
    H --> C["AtomicLongArray / Striped Cell Add"]
    R["Reader Calls get()"] --> S["Sum: base + sum(cells[0..N-1]) (approximate)"]
```

## 1. The Problem & Intuition

A lock-free queue (see [Design a Lock-Free Queue](34-design-lock-free-queue.md)) removes blocking from a data structure, but a counter exposes the opposite problem: even without locks, every writer still targets the same memory word. In Java, **there is no GIL**: threads run genuinely in parallel across CPU cores, so a bare `counter += delta` on a shared `long` (or even `volatile long`) is an unguarded read-modify-write data race that silently drops updates. Fixing correctness with a `synchronized` lock serializes every core behind one monitor. Switching to lock-free `AtomicLong` removes blocking locks, yet under 100+ concurrent writers it still hits a hardware wall: 99 threads fail their CAS on the same `64-byte` CPU cache line, triggering MESI cache-coherence invalidation ping-pong and spinning CPU cycles.

The insight behind Java's `java.util.concurrent.atomic.LongAdder` is **write-read asymmetry**: metrics counters write millions of times per second and read infrequently. Instead of forcing every writer through one variable, try a fast-path CAS on a shared `base`; as soon as contention causes a CAS failure, shard increments across an array of per-thread **striped cells**, and sum `base + sum(cells)` only when `get()` is called.

### Clarifying Scope

- **API:** `increment(delta)`, `decrement(delta)`, `get()` (eventual/approximate consistency acceptable), `reset()`.
- **Scale:** Hundreds of concurrent threads in a single JVM process; writes dominate reads.
- **Primitives:** Use real `AtomicLong` / `AtomicLongArray` CAS primitives and explain how they mirror `java.util.concurrent.atomic.LongAdder`.
- **Out of scope:** Cross-machine persistence (distributed CRDT / Redis / Kafka counters covered as extensions).

## 2. First-Principles Mechanics

Four progressive designs trace the exact contention bottleneck and its fix:

| Design | Concurrency Mechanism | Hot-path Write Cost | Read (`get()`) Cost | Contention Scaling |
|---|---|---|---|---|
| `NaiveCounter` | Single `synchronized` monitor | Serializes all threads | Exact, serialized | $O(1)$ core max (degrades under contention) |
| `CASCounter` (`AtomicLong`) | Single-word hardware CAS loop | Fails & spins under high contention | $O(1)$ exact | Degrades above ~8-16 writer cores |
| `StripedCounter` | $N$ cells + $N$ `ReentrantLock`s | Parallel across $N$ stripes | $O(N)$ approx (`getExact` locks all $N$) | Scales with $N$ stripes |
| `LongAdderCounter` | Fast-path CAS `base` + lazy padded `Cell[]` | Low-contention $O(1)$ fast path; zero locks | $O(N)$ approx (`base + sum(cells)`) | **Near-linear with CPU cores** |

### Class Design

```mermaid
classDiagram
    class Counter {
        <<interface>>
        +increment(long delta)
        +decrement(long delta)
        +get() long
    }
    Counter <|.. NaiveCounter
    Counter <|.. CASCounter
    Counter <|.. StripedCounter
    Counter <|.. LongAdderCounter
    StripedCounter o-- "N" ReentrantLock
    LongAdderCounter *-- AtomicLong : base
    LongAdderCounter *-- AtomicLongArray : padded cells
    RateLimiter --> StripedCounter : uses
```

There is no real pattern zoo here. The design choice is Strategy-like (one counter contract, four interchangeable concurrency strategies), plus lazy initialization of the cell array, which is why the interface stays tiny: the interesting part is the memory layout, not the object graph. The snippets below do not declare a shared `Counter` interface to stay short, but all four expose the same `increment`/`get` shape.

### Cache-Line Contention & False Sharing

Modern CPUs transfer memory between L1/L2 caches in **64-byte cache lines**. Even when Thread 0 writes `cells[0]` and Thread 1 writes `cells[1]`, an unpadded `long[8]` array packs all eight `8-byte` `long`s into a **single 64-byte cache line**. Every write by Core 0 invalidates Core 1's cached copy of `cells[1]` (**false sharing**), destroying striped speedup. Production `java.util.concurrent.atomic.LongAdder` (via `Striped64`) annotates each `Cell` object with `@jdk.internal.vm.annotation.Contended` (padding ~128 bytes around the `value` field) so independent stripes sit on disjoint cache lines. In an `AtomicLongArray`, spacing active indices by a stride of `8` (`idx * 8`) achieves the same cache-line separation cleanly in user code.

### Why `LongAdder` Wins for Writes (and When `AtomicLong` Wins)

- **Use `AtomicLong`** when you need atomic `incrementAndGet()` return values (sequence IDs, exact remaining stock) or low thread contention (no cell array overhead).
- **Use `LongAdder`** for high-contention metrics, QPS counters, and byte counters where `add()` returns `void` and `sum()` tolerates in-flight updates.

## 3. Worked Numerical / Trace Example

Trace of `StripedCounter` (`4` stripes) vs `NaiveCounter` with `8` concurrent writer threads (`T1..T8`), each calling `increment(1)` once:

| Thread | `threadId % 4` | Target Stripe | Contending Partner |
|---|---|---|---|
| `T1`, `T5` | `0` | `cells[0]` / `locks[0]` | `T1` vs `T5` (2 threads) |
| `T2`, `T6` | `1` | `cells[1]` / `locks[1]` | `T2` vs `T6` (2 threads) |
| `T3`, `T7` | `2` | `cells[2]` / `locks[2]` | `T3` vs `T7` (2 threads) |
| `T4`, `T8` | `3` | `cells[3]` / `locks[3]` | `T4` vs `T8` (2 threads) |

- **`NaiveCounter`:** All 8 threads queue behind 1 lock -> completes in **`8 * lock_time`**.
- **`StripedCounter` (4 stripes):** 4 independent lock pairs run simultaneously -> completes in **`~2 * lock_time`** (**4x speedup**).
- **`get()`:** Reads `cells = [2, 2, 2, 2]` -> sums to `8` in $O(\text{stripes})$ without acquiring locks (bounded staleness: at most one in-flight `delta` per stripe if a write overlaps the scan).

## 4. Minimal Code / Schema / Execution Pattern

Compilable Java suite implementing `NaiveCounter`, `CASCounter`, `StripedCounter` (with deadlock-free ordered `getExact()`), `LongAdderCounter` (with cache-line stride padding to prevent false sharing), a `RateLimiter` consumer, and a multi-threaded `Main` verification check:

```java
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.atomic.AtomicLongArray;
import java.util.concurrent.locks.ReentrantLock;

class NaiveCounter {
    private long value = 0;
    private final Object lock = new Object();

    public void increment(long delta) { synchronized (lock) { value += delta; } }
    public void decrement(long delta) { synchronized (lock) { value -= delta; } }
    public long get()                 { synchronized (lock) { return value; } }
}

class CASCounter {
    private final AtomicLong value = new AtomicLong(0);

    public void increment(long delta) {
        while (true) {
            long current = value.get();
            if (value.compareAndSet(current, current + delta)) {
                return;
            }
        }
    }

    public long get() { return value.get(); }
}

class StripedCounter {
    private final int numStripes;
    private final long[] cells;
    private final ReentrantLock[] locks;

    public StripedCounter(int numStripes) {
        int cpus = Runtime.getRuntime().availableProcessors();
        this.numStripes = numStripes > 0 ? numStripes : Math.max(4, cpus * 4);
        this.cells = new long[this.numStripes];
        this.locks = new ReentrantLock[this.numStripes];
        for (int i = 0; i < this.numStripes; i++) {
            locks[i] = new ReentrantLock();
        }
    }

    private int stripeIndex() {
        return Math.floorMod(Long.hashCode(Thread.currentThread().threadId()), numStripes);
    }

    public void increment(long delta) {
        int idx = stripeIndex();
        locks[idx].lock();
        try {
            cells[idx] += delta;
        } finally {
            locks[idx].unlock();
        }
    }

    public void decrement(long delta) { increment(-delta); }

    public long get() {
        long total = 0;
        for (long cell : cells) total += cell;
        return total;
    }

    public long getExact() {
        // Acquire locks in ascending index order to prevent deadlock
        for (ReentrantLock lock : locks) lock.lock();
        try {
            long total = 0;
            for (long cell : cells) total += cell;
            return total;
        } finally {
            for (int i = locks.length - 1; i >= 0; i--) locks[i].unlock();
        }
    }

    public void reset() {
        for (int i = 0; i < numStripes; i++) {
            locks[i].lock();
            try { cells[i] = 0; } finally { locks[i].unlock(); }
        }
    }
}

class LongAdderCounter {
    private static final int PAD_STRIDE = 8; // 8 * 8 bytes = 64B cache-line spacing
    private final AtomicLong base = new AtomicLong(0);
    private volatile AtomicLongArray cells;
    private final AtomicBoolean initializing = new AtomicBoolean(false);
    private final int numCells;

    public LongAdderCounter() {
        int cpus = Runtime.getRuntime().availableProcessors();
        this.numCells = Integer.highestOneBit(Math.max(2, cpus * 2) - 1) << 1; // power of 2
    }

    public void increment(long delta) {
        long b = base.get();
        if (cells == null && base.compareAndSet(b, b + delta)) {
            return; // uncontended fast path
        }
        ensureCells();
        int idx = Math.floorMod(Long.hashCode(Thread.currentThread().threadId()), numCells);
        cells.getAndAdd(idx * PAD_STRIDE, delta);
    }

    public void decrement(long delta) { increment(-delta); }

    private void ensureCells() {
        if (cells == null && initializing.compareAndSet(false, true)) {
            cells = new AtomicLongArray(numCells * PAD_STRIDE);
        }
        while (cells == null) {
            Thread.onSpinWait();
        }
    }

    public long get() {
        long total = base.get();
        AtomicLongArray snap = cells;
        if (snap != null) {
            for (int i = 0; i < numCells; i++) {
                total += snap.get(i * PAD_STRIDE);
            }
        }
        return total;
    }

    public void reset() {
        base.set(0);
        AtomicLongArray snap = cells;
        if (snap != null) {
            for (int i = 0; i < numCells; i++) {
                snap.set(i * PAD_STRIDE, 0);
            }
        }
    }
}

class RateLimiter {
    private final StripedCounter counter = new StripedCounter(0);
    private final long maxPerSecond;
    private final ScheduledExecutorService scheduler;

    public RateLimiter(long maxPerSecond) {
        this.maxPerSecond = maxPerSecond;
        this.scheduler = Executors.newSingleThreadScheduledExecutor(r -> {
            Thread t = new Thread(r, "rate-limiter-reset");
            t.setDaemon(true);
            return t;
        });
        scheduler.scheduleAtFixedRate(counter::reset, 1, 1, TimeUnit.SECONDS);
    }

    public boolean allow() {
        if (counter.get() >= maxPerSecond) return false;
        counter.increment(1);
        return true;
    }

    public void shutdown() { scheduler.shutdown(); }
}

public class Main {
    public static void main(String[] args) throws Exception {
        LongAdderCounter counter = new LongAdderCounter();
        int threads = 8, perThread = 50_000;
        ExecutorService pool = Executors.newFixedThreadPool(threads);
        List<Future<?>> futures = new ArrayList<>();
        for (int t = 0; t < threads; t++) {
            futures.add(pool.submit(() -> {
                for (int i = 0; i < perThread; i++) counter.increment(1);
            }));
        }
        for (Future<?> f : futures) f.get();
        pool.shutdown();
        System.out.println("Expected=" + (threads * perThread) + " Actual=" + counter.get());
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Bare `long` / `volatile long` data race** | Lost updates (`actual < expected`) | Java has no GIL; `+=` is non-atomic read-modify-write | Always use `AtomicLong`, locks, or `LongAdder` |
| **False sharing across stripes** | Striped counter barely faster than single `AtomicLong` | Adjacent `long` cells share one `64-byte` CPU cache line | Pad cells (`@Contended` or stride by `8` `long`s = 64 bytes) |
| **`AtomicLong` CAS spin collapse** | CPU 100%, latency climbs steeply past 16 writers | All cores hammer one variable, failing CAS repeatedly | Use `LongAdder` (cell striping on CAS failure) |
| **Non-atomic `get() + reset()` window** | Metrics miss increments between read and reset | Two separate calls (`get()` then `reset()`) drop concurrent updates | Use `LongAdder.sumThenReset()` (atomically resets each cell as it sums) |
| **Hot stripe from sequential `threadId`** | Several worker threads hash into same cell | Poor thread-ID modulo collision (e.g. pool IDs spaced by stripe count) | Mix bits (`Long.hashCode` / Marsaglia xorshift) or rehash on CAS contention |
| **Check-then-act in `RateLimiter.allow()`** | Limit exceeded by up to (threads - 1) per window | `get() >= max` then `increment(1)` are two steps, so N threads can all pass the check | Accept the small overshoot for throttling, or use `AtomicLong.incrementAndGet()` when the limit must be exact (see [rate limiter](../01-core-problems/02-design-rate-limiter.md)) |
| **Unsynchronized `StripedCounter.get()`** | Reader sees stale cell values | `cells` is a plain `long[]` read without a lock, so the JMM gives no visibility guarantee | Use `getExact()`, or hold cells in `AtomicLongArray` / `volatile` reads as `LongAdder` does |
| **Approximate `getExact()` deadlock** | Threads hang on snapshot | Two callers lock stripes in opposite orders | Always acquire locks in strict ascending index order |

**What breaks first in practice:** **false sharing** in hand-rolled `long[]` / `AtomicLongArray` counters (making a "striped" counter run at single-core speed due to L1 cache-line ping-pong) and **non-atomic read-and-reset** losing metrics spikes during 1-minute flush intervals.

## 6. Interview Angles

**[Easy] Why does a bare `long` (or `volatile long`) lose updates in Java, and why is a single `synchronized` lock slow?**
Java runs threads simultaneously across CPU cores with no GIL; `counter += delta` compiles to separate load, add, and store instructions that interleave and overwrite each other. A `synchronized` lock fixes correctness but forces every thread into sequential execution—throughput stays capped at `1 / lock_time` regardless of core count.
**Cross-questions to expect:** Why doesn't `volatile` make `counter++` atomic? What happens to `AtomicLong` under 100 concurrent writers?
**Trap:** Claiming `volatile` guarantees thread-safe increments (`volatile` only guarantees visibility and ordering, not read-modify-write atomicity).

**[Medium] Explain `LongAdder` vs `AtomicLong`, and why `LongAdder.sum()` is approximate.**
`AtomicLong` executes CAS on one memory address—great under low contention or when callers need the exact post-increment value (`incrementAndGet()`). `LongAdder` tries CAS on a shared `base` first; on contention, it redirects threads to cache-line-padded `Cell`s indexed by a thread probe hash. `sum()` scans `base + sum(cells)` without locking every cell simultaneously, so concurrent writes mid-scan can make the snapshot slightly stale—ideal for telemetry, unacceptable if an exact atomic sequence number is required.
**Cross-questions to expect:** What is false sharing and how does `@Contended` prevent it? How does `sumThenReset()` avoid losing metrics on flush?
**Trap:** Using `LongAdder` for an ID generator or remaining-inventory guard where you need the exact atomic result of each increment.

**[Hard] Product needs "approximately correct, very cheap" counts at 10M increments/sec across 200 hosts. Compare `LongAdder` + periodic flush vs probabilistic sketches vs per-host CRDTs, state error bounds, and evaluate billing use.**
10M increments/sec across 200 hosts averages `50,000` increments/sec per host—trivial for per-host **`LongAdder`** (which handles tens of millions of ops/sec per host in nanoseconds per write with `O(cores)` bytes of memory). Flushing each host's `sumThenReset()` every `1s`–`5s` to a time-series DB or Kafka gives **exact local counts** with only **time-staleness lag** ($\le 1\text{ flush window}$, plus potential loss of up to $\text{flush\_interval} \times 50\text{k}$ events on abrupt host crash). By contrast, a **Count-Min Sketch** (sub-linear memory for *millions of distinct keys* with bounded over-estimation error $\epsilon N$ with probability $1 - \delta$, e.g., $w = \lceil e/\epsilon \rceil$, $d = \lceil \ln(1/\delta) \rceil$) or **HyperLogLog** (cardinality within ~0.8–2% standard error in 1.5 KB) shines when tracking **high-cardinality per-key/unique counts**, not a single scalar counter. For **billing**, never build invoices directly on lossy in-memory `LongAdder` flushes or probabilistic sketches: a single host OOM/kill before flush silently under-bills (or a sketch over-estimates, causing customer disputes/regulatory risk). Keep `LongAdder` for real-time dashboards/throttling, and route billable events through a durable append-only log (Kafka / idempotent ledger DB) with exact deduplication keys.
**Cross-questions to expect:** How do PN-Counter CRDTs merge multi-region counts without double counting? How do you size a Count-Min Sketch for 0.1% error?
**Trap:** Recommending HyperLogLog or Count-Min Sketch for a single global counter (wasteful approximation when a single scalar per key per host fits in 8 bytes), or letting product ship billing off volatile in-memory counters.

## 7. Takeaways & Connections

- Java threads have no GIL: plain `long` and `volatile long` drop increments under concurrent writers.
- `AtomicLong` spins on one cache line under high contention; **`LongAdder`** (`base` CAS + padded `Cell` striping) scales linearly with cores while trading instant read exactness for lock-free write throughput.
- Always pad striped cells to separate **64-byte cache lines** (avoiding false sharing) and use `sumThenReset()` when flushing metrics.
- SOLID & Concurrency: [Interface Segregation](../../02-solid-principles/04-interface-segregation.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Futures & Async Patterns](../../04-concurrency/futures-async-patterns.md).
- HLD counterparts: the same trade-off at fleet scale appears in [Rate Limiter](../../../05-hld-problems/01-easy/rate-limiter.md) and [Leaderboard](../../../05-hld-problems/01-easy/leaderboard.md). Count-Min Sketch and HyperLogLog are covered in [the probabilistic structures lab](../../../labs/05_probabilistic_structures.py).
- Practice next: [Design a Lock-Free Queue](34-design-lock-free-queue.md), [Design Rate Limiter](../01-core-problems/02-design-rate-limiter.md).
- Frameworks: [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md), [UML Diagrams](../../01-oop-fundamentals/uml-diagrams.md), [OOP Four Pillars](../../01-oop-fundamentals/four-pillars.md).
