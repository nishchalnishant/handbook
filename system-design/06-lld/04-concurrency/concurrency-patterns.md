---
module: "System Design / Low-Level Design"
topic: "Concurrency Patterns"
subtopic: "Happens-before, locks, semaphores, latches, atomics/CAS, thread pools, concurrent collections"
prerequisites: ["README.md"]
difficulty: "intermediate"
tags: ["06-lld", "system-design", "concurrency", "java", "cas", "thread-pool"]
status: "unread"
---

# Concurrency Patterns

```mermaid
flowchart LR
    A["Shared mutable state"] --> B["Race / lost update"]
    A --> C["Stale visibility"]
    A --> D["Unbounded concurrency"]
    B --> E["Lock or CAS (atomicity)"]
    C --> F["volatile / happens-before (visibility)"]
    D --> G["Semaphore / bounded pool (backpressure)"]
```

## 1. The Problem & Intuition

The [concurrency overview](README.md) frames threads as a throughput tool; this lesson covers the primitives that keep shared state correct once more than one thread touches it. Concurrency bugs are invisible at low load and catastrophic at high load. Four concrete pains motivate every primitive in this lesson:

1. **Lost updates.** Two threads run `count++`. Each reads 5, each writes 6. One increment vanishes. The cause is that `count++` is three steps (read, add, write), not one.
2. **Stale visibility.** Thread A sets `running = false`; Thread B loops on `while (running)` forever. The JIT hoisted the read out of the loop, or B's core keeps a cached copy. Without a synchronization edge, nothing obliges B to ever see A's write.
3. **Coarse locking.** A cache is read 10,000 times/s and written once every 5 minutes. Putting `synchronized` on every read serializes thousands of harmless readers behind one another. The invariant is only "writers need exclusivity", so locking readers wastes the entire read path.
4. **Unbounded concurrency.** A service can handle 10 DB connections; thread 11 opens an 11th. Under load it becomes 100 connections and the database falls over. Likewise, a thread per request exhausts memory (about 1 MB stack each).

Each primitive below removes exactly one of these pains: locks and atomics for atomicity, `volatile` and happens-before for visibility, read-write locks for read-heavy state, semaphores and bounded pools for resource limits, and latches/barriers for "wait until N things have happened".

## 2. First-Principles Mechanics

### Atomicity vs visibility vs ordering

The CPU reorders instructions, the compiler caches values in registers, and each core has private L1/L2 caches. The Java Memory Model (JSR-133, Java 5+) defines a **happens-before** relation: if A happens-before B, A's effects are visible to B. Without such an edge, Thread B may see `flag == true` yet a stale `data`.

| Happens-before rule | Meaning |
|---|---|
| Program order | Each action in a thread happens-before every later action in that thread |
| Monitor lock | `unlock()` happens-before every later `lock()` on the same monitor |
| Volatile write | A write to a `volatile` field happens-before every later read of it |
| Thread start | `thread.start()` happens-before any action in the started thread |
| Thread join | All actions in a thread happen-before `join()` returns |
| Transitivity | A hb B and B hb C implies A hb C |

`volatile` guarantees visibility and no reordering around the access, but not atomicity: `count++` on a volatile is still a race. A `ReentrantReadWriteLock` read lock cannot be upgraded to a write lock: a thread holding the read lock that requests the write lock deadlocks itself, so release the read lock first and re-check after acquiring the write lock.

### CAS and ABA

Compare-And-Swap (x86 `CMPXCHG`) atomically reads, compares to an expected value, and writes only on match. All lock-free algorithms (`AtomicInteger.incrementAndGet`, Treiber stacks) retry a CAS in a loop. Java has no GIL, so unlike CPython these atomics deliver real parallelism.

**ABA problem:** Thread 1 reads head = NodeA. Thread 2 pops A, pushes B, pushes A back. Thread 1's `CAS(A, new)` succeeds although the list changed underneath, and B is lost. Fix: `AtomicStampedReference`, which pairs the reference with a version stamp.

### Thread pool admission order

`ThreadPoolExecutor` behaves in this order: (1) threads < core: start a new thread; (2) else if the queue is not full: enqueue; (3) else if threads < max: start a thread; (4) else apply the rejection policy. A common surprise follows: with an unbounded queue, step 3 never runs, so `maximumPoolSize` is dead configuration.

Sizing: CPU-bound pool = number of cores. I/O-bound pool = cores x (1 + wait/compute).

### ForkJoinPool

Designed for recursive divide-and-conquer. Each worker owns a deque; the owner pops from one end, idle workers steal from the other end, which reduces idle time. Use it for fine-grained recursive CPU work; use `ThreadPoolExecutor` for independent or I/O-bound tasks and explicit queue control.

### Decision matrix

| Need | Use | Why |
|---|---|---|
| Many readers, rare writer | `ReentrantReadWriteLock` | Concurrent reads, exclusive writes |
| Limit concurrent access to K resources | `Semaphore(K)` | Counting gate; binary semaphore has no ownership |
| Wait for N tasks once | `CountDownLatch` | One-shot, cannot reset |
| N threads meet at a checkpoint repeatedly | `CyclicBarrier` | Resets after each trip |
| Bound threads, apply backpressure | `ThreadPoolExecutor` + bounded queue | Explicit rejection policy |
| Single-field counter/flag | `AtomicInteger` / `AtomicBoolean` | CAS, no lock |
| Multi-field invariant | `ReentrantLock` / `synchronized` | CAS cannot cover two fields |
| Thread-safe map | `ConcurrentHashMap` | CAS to insert into an empty bin, `synchronized` on the bin's head node otherwise (Java 8+) |
| Simple stop flag | `volatile` | Visibility only |
| Decoupled producer-consumer | `LinkedBlockingQueue` | Blocking put/take; see [producer-consumer](producer-consumer.md) |

Concurrent collections worth knowing: `CopyOnWriteArrayList` (read-heavy, each write copies the array), `LinkedBlockingQueue` (separate head and tail locks), `PriorityBlockingQueue` (unbounded, blocks on take), `ConcurrentLinkedQueue` (CAS, never blocks; `offer` never fails).

## 3. Worked Numerical / Trace Example

### Lost update, two threads, `count = 5`

| Step | Thread 1 | Thread 2 | `count` in memory |
|---|---|---|---|
| 1 | read count -> 5 | | 5 |
| 2 | | read count -> 5 | 5 |
| 3 | compute 6 | compute 6 | 5 |
| 4 | write 6 | | 6 |
| 5 | | write 6 | 6 (expected 7) |

With `AtomicInteger.incrementAndGet()`: T1 does CAS(5,6) and succeeds. T2's CAS(5,6) fails because the value is now 6, so T2 re-reads 6 and does CAS(6,7). Final value 7.

### Read-write lock payoff

Assume a read takes 50 microseconds under the lock. With `synchronized`, reads serialize: maximum throughput is 1 / 50 us = 20,000 reads/s on a single lock regardless of cores, and the 10,000 reads/s workload already uses 50% of that lock, so queueing delay grows sharply. With a read lock and 8 cores, 8 reads proceed in parallel, giving about 160,000 reads/s of capacity, and the one write per 5 minutes briefly blocks everyone for roughly 50 us.

### Pool sizing

8 cores, each task computes 10 ms and waits 90 ms on I/O: threads = 8 x (1 + 90/10) = 80. A CPU-bound pool of 80 on 8 cores would only add context switches.

### Deadlock from inconsistent lock order

| Step | Thread 1 (transfer A to B) | Thread 2 (transfer B to A) |
|---|---|---|
| 1 | locks account A | |
| 2 | | locks account B |
| 3 | requests B, blocks (T2 holds it) | |
| 4 | | requests A, blocks (T1 holds it) |

Both threads hold one lock and wait for the other, so neither can ever proceed. Ordering the locks by a global key (for example, account id) makes step 2 impossible, because T2 would also lock A first.

### Double-checked locking without `volatile`

`instance = new Singleton()` is allocate, construct, assign. A permitted reordering is allocate, assign, construct.

| Step | Thread A | Thread B |
|---|---|---|
| 1 | enters lock, allocates memory | |
| 2 | assigns `instance` (constructor not yet run) | |
| 3 | | first check: `instance != null`, skips lock |
| 4 | | calls a method on a partially built object |
| 5 | runs constructor | |

Marking the field `volatile` forbids that reordering and makes B's read happen-after A's write. See [thread-safe-singleton](thread-safe-singleton.md).

## 4. Minimal Code / Config / Execution Pattern

### Java

Read-write lock cache. Writer starvation is possible; the `fair` flag mitigates it at some throughput cost.

```java
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.locks.ReadWriteLock;
import java.util.concurrent.locks.ReentrantReadWriteLock;

public class Cache<K, V> {
    private final Map<K, V> map = new HashMap<>();
    private final ReadWriteLock lock = new ReentrantReadWriteLock(/* fair = */ true);

    public V get(K key) {
        lock.readLock().lock();
        try {
            return map.get(key);
        } finally {
            lock.readLock().unlock();
        }
    }

    public void put(K key, V value) {
        lock.writeLock().lock();
        try {
            map.put(key, value);
        } finally {
            lock.writeLock().unlock();
        }
    }
}
```

Semaphore-guarded connection pool. A binary semaphore (permits=1) is like a mutex without ownership: one thread may acquire, another release.

```java
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.Semaphore;

public class ConnectionPool {
    private final Semaphore semaphore;
    private final ConcurrentLinkedQueue<Object> connections = new ConcurrentLinkedQueue<>();

    public ConnectionPool(int size) {
        this.semaphore = new Semaphore(size);
        for (Object conn : createConnections(size)) {
            connections.offer(conn);
        }
    }

    private Object[] createConnections(int size) {
        Object[] conns = new Object[size];
        for (int i = 0; i < size; i++) {
            conns[i] = new Object();   // placeholder connections
        }
        return conns;
    }

    public Object acquire() throws InterruptedException {
        semaphore.acquire();          // blocks if pool is exhausted
        return connections.poll();
    }

    public void release(Object conn) {
        connections.offer(conn);
        semaphore.release();
    }
}
```

CountDownLatch fan-out/join (one-shot; use `CyclicBarrier` for reuse):

```java
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

CountDownLatch latch = new CountDownLatch(3);   // 3 workers

Runnable worker = () -> {
    doWork();
    latch.countDown();   // signal completion
};

ExecutorService executor = Executors.newFixedThreadPool(3);
for (int i = 0; i < 3; i++) {
    executor.submit(worker);
}

latch.await();                 // main thread blocks until count reaches 0
System.out.println("All workers done");
executor.shutdown();
```

CyclicBarrier (resets automatically after each trip):

```java
import java.util.concurrent.CyclicBarrier;

CyclicBarrier barrier = new CyclicBarrier(3,
        () -> System.out.println("All threads reached barrier — proceeding"));

Runnable task = () -> {
    doPartialWork();
    try {
        barrier.await();     // waits for the other 2; resets automatically after
    } catch (Exception e) {
        Thread.currentThread().interrupt();
    }
    doNextPhase();
};
```

Thread pools. Rejection policies: `AbortPolicy` (default, throws `RejectedExecutionException`), `CallerRunsPolicy` (caller runs the task, natural backpressure), `DiscardPolicy` (silent drop), `DiscardOldestPolicy` (drop queue head, enqueue new).

```java
import java.util.concurrent.*;

// Fixed pool — predictable resource use
ExecutorService pool = Executors.newFixedThreadPool(10);

// Scheduled / periodic task
ScheduledExecutorService scheduler = Executors.newScheduledThreadPool(1);
scheduler.scheduleAtFixedRate(this::task, 0, intervalSeconds, TimeUnit.SECONDS);

// Custom pool with bounded queue and rejection policy (CallerRunsPolicy = backpressure)
ThreadPoolExecutor custom = new ThreadPoolExecutor(
        8,                                     // corePoolSize
        16,                                    // maximumPoolSize (extra threads start only when the queue is full)
        60L, TimeUnit.SECONDS,                 // idle thread keep-alive
        new ArrayBlockingQueue<>(1000),        // bounded work queue
        new ThreadPoolExecutor.CallerRunsPolicy()  // backpressure: caller runs task if queue is full
);
```

Atomics and lock-free push (CAS retry loop):

```java
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;

AtomicInteger counter = new AtomicInteger(0);
counter.incrementAndGet();              // atomic read-modify-write (CAS loop under the hood)
counter.compareAndSet(5, 10);           // CAS: set to 10 only if current value is 5

// AtomicReference — CAS on object references
AtomicReference<Node> head = new AtomicReference<>(null);

void push(int value) {
    Node newNode = new Node(value);
    Node currentHead;
    do {
        currentHead = head.get();
        newNode.next = currentHead;
    } while (!head.compareAndSet(currentHead, newNode));  // retry until CAS succeeds
}
```

ABA protection with a stamp:

```java
import java.util.concurrent.atomic.AtomicStampedReference;

// Pairs a reference with a monotonically increasing stamp to prevent ABA
AtomicStampedReference<Node> head = new AtomicStampedReference<>(sentinel, 0);

int[] stampHolder = new int[1];
Node current = head.get(stampHolder);
int stamp = stampHolder[0];

// Only succeeds if both reference AND stamp match — ABA impossible
head.compareAndSet(current, newNode, stamp, stamp + 1);
```

`volatile` stop flag (visibility only):

```java
public class Worker extends Thread {
    private volatile boolean stopped = false;   // visible to worker thread immediately

    public void stopWorker() {
        stopped = true;
    }

    @Override
    public void run() {
        while (!stopped) {
            doWork();
        }
    }
}
```

Double-checked locking, broken version (no lock on the first check, no `volatile`), then the fix:

```java
// BROKEN — no memory barrier; JIT/CPU may reorder writes
public class Singleton {
    private static Singleton instance = null;

    public static Singleton getInstance() {
        if (instance == null) {
            instance = new Singleton();   // not atomic: alloc, init, assign
        }
        return instance;
    }
}

// CORRECT: double-checked locking with volatile
public class Singleton {
    private static volatile Singleton instance = null;

    public static Singleton getInstance() {
        if (instance == null) {                       // first check (no lock) — fast path
            synchronized (Singleton.class) {           // lock only during initialization
                if (instance == null) {                // second check (with lock)
                    instance = new Singleton();        // volatile write creates happens-before edge
                }
            }
        }
        return instance;
    }
}
```

ForkJoin recursive sum:

```java
import java.util.concurrent.RecursiveTask;
import java.util.concurrent.ForkJoinPool;

public class SumTask extends RecursiveTask<Long> {
    private final int[] arr;
    private final int lo, hi;

    public SumTask(int[] arr, int lo, int hi) {
        this.arr = arr; this.lo = lo; this.hi = hi;
    }

    @Override
    protected Long compute() {
        if (hi - lo <= 1000) {
            long sum = 0;
            for (int i = lo; i < hi; i++) sum += arr[i];
            return sum;
        }
        int mid = (lo + hi) / 2;
        SumTask leftTask = new SumTask(arr, lo, mid);
        leftTask.fork();                                         // runs on another worker
        long rightResult = new SumTask(arr, mid, hi).compute();  // compute right in this thread
        long leftResult = leftTask.join();
        return leftResult + rightResult;
    }
}

// Usage
ForkJoinPool pool = new ForkJoinPool(8);
long total = pool.invoke(new SumTask(arr, 0, arr.length));
```

### Python

The same ideas with `threading`: a lock fixes the lost update, a `Semaphore` bounds concurrency, and a `Barrier`/`Event` coordinates phases.

```python
import threading

class Counter:
    def __init__(self):
        self._n = 0
        self._lock = threading.Lock()

    def incr(self):
        with self._lock:          # read-modify-write is now atomic
            self._n += 1

    @property
    def value(self):
        with self._lock:
            return self._n

db_slots = threading.Semaphore(10)   # at most 10 concurrent DB users

def query():
    with db_slots:
        pass  # use connection

stop = threading.Event()             # visibility-safe stop flag

def worker():
    while not stop.is_set():
        pass  # do work

barrier = threading.Barrier(3)       # reusable, like CyclicBarrier (call barrier.wait() in each worker)
c = Counter()
threads = [threading.Thread(target=lambda: [c.incr() for _ in range(1000)]) for _ in range(4)]
for t in threads: t.start()
for t in threads: t.join()
assert c.value == 4000
```

**GIL caveats.** In CPython, the Global Interpreter Lock lets only one thread execute bytecode at a time, so threads give no speedup on CPU-bound work (use `multiprocessing` or `concurrent.futures.ProcessPoolExecutor`) but do overlap I/O waits. The GIL does not make `self._n += 1` safe: it compiles to separate load, add and store bytecodes, and the interpreter may switch threads between them. Single bytecode operations such as `list.append` are atomic in practice, but compound check-then-act code still needs a lock. Python 3.13 ships an optional free-threaded build without the GIL, which makes explicit locking mandatory for any shared mutable state.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Lost update | Counter lower than expected | Non-atomic read-modify-write | `AtomicInteger` or lock |
| Stale flag | Loop never exits | No happens-before edge; JIT hoists read | `volatile` / `Event` |
| Partially constructed singleton | NPE or garbage field in rare cases | DCL without `volatile` | `volatile` field or holder idiom |
| Deadlock | Threads frozen, CPU idle | Circular wait with inconsistent lock order | Global lock ordering, `tryLock` with timeout |
| Writer starvation | Writes never complete | Readers continuously hold read lock | Fair `ReentrantReadWriteLock` |
| ABA corruption | Lost nodes in lock-free stack | CAS compares value, not history | `AtomicStampedReference` |
| Unbounded queue OOM | Heap grows, latency explodes, max threads never used | `newFixedThreadPool` uses unbounded `LinkedBlockingQueue` | Bounded `ArrayBlockingQueue` + rejection policy |
| Latch reuse | Second round returns immediately | `CountDownLatch` is one-shot | `CyclicBarrier` or new latch |
| Pool starvation | Tasks wait on tasks in same pool | Nested blocking submit | Separate pools, avoid blocking on futures in-pool |

Deadlock needs all four Coffman conditions: mutual exclusion, hold-and-wait, no preemption, circular wait. Break any one (usually circular wait via lock ordering) to eliminate it.

**What breaks first in practice:** unbounded queues and thread counts. A correct-looking executor with an unbounded queue turns an overload into minutes of queued latency and then an OOM, and `volatile` misused for compound operations produces rare, irreproducible counts. Bound everything and prefer higher-level constructs (`ConcurrentHashMap`, blocking queues) over hand-built lock protocols.

## 6. Interview Angles

**[Easy] Why is `volatile int count; count++` not thread-safe?**
`volatile` gives visibility and ordering but `++` is read, add, write. Two threads can both read the same value. Use `AtomicInteger` or a lock.

**Cross-questions to expect:** What does `incrementAndGet` do internally? (CAS retry loop.) When is `volatile` enough? (Single writer publishing a flag or immutable reference.)

**Trap:** Saying `volatile` makes the variable "thread-safe" in general.

**[Medium] Design a thread pool for 8 cores serving I/O-bound tasks that wait 90 ms and compute 10 ms.**
Threads = cores x (1 + wait/compute) = 80, with a bounded queue (for example 1000) and `CallerRunsPolicy` so overload slows producers instead of exhausting memory. Add metrics on queue depth and rejections.

**Cross-questions to expect:** Why does `maximumPoolSize` not grow with an unbounded queue? What changes for CPU-bound work? (Pool = cores.)

**Trap:** Using `Executors.newFixedThreadPool` and assuming it has backpressure.

**[Hard] Explain why double-checked locking needs `volatile`, and how CAS can still fail (ABA).**
Construction can be reordered after publication, so another thread sees a non-null but unconstructed object; the volatile write establishes happens-before with later reads. For CAS, a value can return to A after A to B to A, so the compare passes while the structure changed; stamp the reference with a version.

**Cross-questions to expect:** Initialization-on-demand holder alternative? Why does a Treiber stack suffer ABA only with node reuse? How does `ConcurrentHashMap` avoid a global lock?

**Trap:** Claiming `synchronized` on the whole method is "too slow" without measuring; for a singleton, the holder idiom or an enum is simpler.

## 7. Takeaways & Connections

- Name the pain first: lost update (atomicity), stale read (visibility), reader starvation of throughput, or unbounded resource use. Then pick the primitive.
- Happens-before is the only visibility guarantee: locks, volatile, `start`, `join`.
- CAS is for single-field updates; multi-field invariants need a lock.
- Always bound pools, queues, and connection counts, and choose a deliberate rejection policy.

Related: [Queueing & Tail Latency](../../03-scaling/05-queueing-and-tail-latency.md), [Overload Control & Timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [thread-safe singleton](thread-safe-singleton.md), [producer-consumer](producer-consumer.md), [futures and async](futures-async-patterns.md), [concurrent LRU cache problem](../06-problems/04-advanced-niche/35-design-concurrent-lru-cache.md), [lock-free queue problem](../06-problems/04-advanced-niche/34-design-lock-free-queue.md), [high-contention counter problem](../06-problems/04-advanced-niche/36-design-high-contention-counter.md), [rate limiter problem](../06-problems/01-core-problems/02-design-rate-limiter.md), [LRU cache problem](../06-problems/02-frequent-problems/13-design-lru-cache.md), [parking lot problem](../06-problems/01-core-problems/01-design-parking-lot.md).
