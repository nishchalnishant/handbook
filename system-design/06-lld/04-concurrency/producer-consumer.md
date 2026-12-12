---
module: "System Design / Low-Level Design"
topic: "Producer-Consumer Pattern"
subtopic: "Bounded queue, while vs if around Condition.wait() (Mesa semantics), poison-pill shutdown, backpressure"
prerequisites: ["README.md", "concurrency-patterns.md"]
difficulty: "intermediate"
tags: ["lld", "concurrency", "producer-consumer", "blocking-queue", "backpressure", "java", "python"]
status: "unread"
---

# Producer-Consumer Pattern

```mermaid
flowchart LR
    P1["Producer 1"] -->|"put() blocks if full (backpressure)"| Q["Bounded Queue (Capacity = N)"]
    P2["Producer 2"] -->|"enqueue N poison pills on stop"| Q
    Q -->|"take() blocks if empty"| C1["Consumer 1 (exits on pill)"]
    Q -->|"take() blocks if empty"| C2["Consumer 2 (exits on pill)"]
```

[Concurrency Patterns](concurrency-patterns.md) showed that locks and `volatile` give atomicity and visibility but say nothing about waiting. This lesson explains how bounded queues decouple producer and consumer rates, why Mesa condition semantics require a `while` loop around `wait()`, and how poison pills shut down multi-consumer pipelines cleanly.

## 1. The Problem & Intuition

Suppose a producer thread appends tasks into an unsynchronized `ArrayList` while a consumer thread checks `if (!list.isEmpty()) list.remove(0)`. Four failures hit under concurrency:

1. **Corrupted structure (`ConcurrentModificationException` / race):** Resizing the array while another thread reads index `0` corrupts state or crashes.
2. **Check-then-act lost task:** Consumer A sees `isEmpty() == false`, gets preempted, Consumer B removes the last element, and Consumer A crashes on `remove(0)`.
3. **Unbounded memory exhaustion (`OutOfMemoryError`):** If producers generate 200 items/s and consumers drain 120 items/s, an unbounded buffer grows forever until the process OOMs.
4. **Busy-wait spin:** Polling `while (list.isEmpty()) {}` burns 100% of a CPU core checking an empty buffer.

Mental model: a **fixed-capacity conveyor belt** between a baker and a packager. When the belt is full, the baker pauses automatically (**backpressure**); when it is empty, the packager sleeps until a bell rings.

## 2. First-Principles Mechanics

Every correct producer-consumer channel enforces three invariants: **mutual exclusion** around buffer reads/writes, **blocking on empty** (no busy-wait), and **blocking on full** (bounded capacity).

### Mesa semantics: why `while` is mandatory around `wait()`

Both Java (`Object.wait()`, `Condition.await()`) and Python (`threading.Condition.wait()`) implement **Mesa monitor semantics**, not Hoare semantics. When a thread calls `notify()`/`notifyAll()`, the waiting thread does **not** run immediately with the lock handed over; it moves to the lock-entry queue and competes with other threads to re-acquire the mutex. Between wakeup and re-acquiring the lock:
1. **Stolen condition:** Another producer or consumer may grab the lock first and re-fill or re-empty the queue.
2. **Spurious wakeups:** OS kernels (POSIX `pthread_cond_wait`) are permitted to wake a thread without a signal.

Therefore, you must **always** guard `wait()` with `while (condition_is_false)`, never `if (condition_is_false)`, so the thread re-verifies the invariant after re-acquiring the lock.

### Single condition (`notifyAll`) vs dual conditions (`notFull` / `notEmpty`)

| Primitive | Wakeup Behavior | Risk / Tradeoff |
|---|---|---|
| Single lock + `notify()` | Wakes 1 arbitrary waiter | **Deadlock risk:** Producer may wake another sleeping Producer when queue is full |
| Single lock + `notifyAll()` | Wakes all waiters (`while` re-checks) | Safe, but extra context switches ("thundering herd") |
| Dual `Condition` (`notFull`, `notEmpty`) | Producers signal `notEmpty`; Consumers signal `notFull` | Targeted wakeups, zero wrong-type wakeups (what `ArrayBlockingQueue` does internally) |

### BlockingQueue operations

`java.util.concurrent.BlockingQueue` offers four ways to fail on a full or empty queue, and choosing among them is choosing the overload policy.

| Operation | Full queue (insert) | Empty queue (remove) |
|---|---|---|
| Throws | `add(e)` throws `IllegalStateException` | `remove()` throws `NoSuchElementException` |
| Special value | `offer(e)` returns `false` | `poll()` returns `null` |
| Blocks | `put(e)` waits for space | `take()` waits for an element |
| Times out | `offer(e, t, unit)` returns `false` after `t` | `poll(t, unit)` returns `null` after `t` |

`ArrayBlockingQueue` uses one lock and two conditions over a fixed array. `LinkedBlockingQueue` uses separate put and take locks, so producers and consumers contend less, but its default capacity is `Integer.MAX_VALUE`. `SynchronousQueue` has zero capacity: each `put` waits for a matching `take`, which is what `Executors.newCachedThreadPool` uses. `PriorityBlockingQueue` is unbounded, so it offers no backpressure.

### Bounded queues, backpressure, and poison-pill shutdown

- **Backpressure:** A bounded queue (`ArrayBlockingQueue(cap)` in Java, `queue.Queue(maxsize=cap)` in Python) blocks `put()` when full, or lets producers fail fast / shed load via timed `offer(item, timeout)` / `put(item, timeout=...)`.
- **Poison pill:** A dedicated sentinel object placed onto the queue to trigger graceful shutdown after all prior items drain. **Critical rules:** (1) With $K$ consumer threads, enqueue **$K$ poison pills** (one per consumer, or have a consumer re-enqueue the pill before exiting); (2) In Java, `ArrayBlockingQueue` **throws `NullPointerException` on `null`**, so never use `null` as a poison pill—use a dedicated sentinel instance (e.g., `POISON_PILL = new Task(-1)`).

## 3. Worked Numerical / Trace Example

### Trace 1: Why `if` fails on a capacity-1 queue with 2 consumers (`C1`, `C2`)

| Step | Thread | Queue Size | What Happens (`if` vs `while`) |
|---|---|---|---|
| 1 | `C1` | `0` | Calls `wait()`, releases lock, sleeps |
| 2 | `P1` | `0 -> 1` | Inserts item `X`, calls `notifyAll()`, releases lock |
| 3 | `C2` | `1 -> 0` | Enters *before* `C1` reacquires lock, consumes `X`, exits |
| 4 | `C1` | `0` | Reacquires lock and resumes after `wait()` |
| 5 (`if`) | `C1` | `0` | Skips re-check, calls `removeFirst()` $\rightarrow$ **CRASH (`NoSuchElementException`)** |
| 5 (`while`) | `C1` | `0` | Re-evaluates `while (queue.isEmpty())`, calls `wait()` safely |

### Trace 1b: Why `notify()` deadlocks on a single condition

Capacity 1, one lock and one wait set shared by producers and consumers, and `notify()` wakes an arbitrary waiter.

| Step | Event | Buffer | Wait set |
|---|---|---|---|
| 1 | Buffer is full; `P1` and `P2` call `wait()` | full | `P1`, `P2` |
| 2 | `C1` takes the item and calls `notify()`, which happens to wake `P1` | empty | `P2` |
| 3 | `C1` loops and calls `take()` before `P1` re-acquires the lock; empty, so `C1` waits | empty | `P2`, `C1` |
| 4 | `P1` runs, inserts, calls `notify()`, which wakes `P2` | full | `C1` |
| 5 | `P2` re-checks, sees full, and waits again | full | `C1`, `P2` |

The buffer is full, a consumer is waiting, and nobody will signal it: deadlock. `notifyAll()` avoids it because `C1` would also wake at step 4. Separate `notFull` and `notEmpty` conditions avoid it by construction, because a producer can only signal `notEmpty`.

### Trace 2: Backpressure math under overload

Suppose producers emit $\lambda = 200\text{ items/s}$ and 2 consumers process $\mu = 60\text{ items/s}$ each ($120\text{ items/s}$ combined). Net overflow rate is $200 - 120 = +80\text{ items/s}$.

- **Unbounded queue:** After $60\text{ s}$, queue depth reaches $80 \times 60 = 4{,}800$ queued items (average queuing wait $= 4{,}800 / 120 = 40\text{ s}$!) and keeps climbing toward OOM.
- **Bounded queue (capacity $C = 100$):** Queue fills in $100 / 80 = 1.25\text{ s}$. Every subsequent `put()` blocks until a consumer finishes, throttling effective producer throughput to $120\text{ items/s}$ and capping worst-case queue wait at $100 / 120 = 0.83\text{ s}$.

## 4. Minimal Code / Config / Execution Pattern

### Java (`ArrayBlockingQueue` + Non-Null Poison Pill + `ReentrantLock` Dual Conditions)

```java
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.locks.Condition;
import java.util.concurrent.locks.ReentrantLock;

public class ProducerConsumerExample {
    static final class Task {
        final int id;
        Task(int id) { this.id = id; }
    }

    // Never use null in ArrayBlockingQueue (throws NullPointerException)
    private static final Task POISON_PILL = new Task(-1);

    public static void runWithBlockingQueue(int numConsumers) throws InterruptedException {
        BlockingQueue<Task> queue = new ArrayBlockingQueue<>(10);

        Thread producer = new Thread(() -> {
            try {
                for (int i = 1; i <= 20; i++) {
                    queue.put(new Task(i)); // blocks when capacity == 10
                }
                for (int c = 0; c < numConsumers; c++) {
                    queue.put(POISON_PILL); // one sentinel per consumer
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        });

        Runnable consumerTask = () -> {
            try {
                while (true) {
                    Task t = queue.take(); // blocks when empty
                    if (t == POISON_PILL) break;
                    // process t
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        };

        Thread[] consumers = new Thread[numConsumers];
        producer.start();
        for (int i = 0; i < numConsumers; i++) {
            consumers[i] = new Thread(consumerTask);
            consumers[i].start();
        }
        producer.join();
        for (Thread c : consumers) c.join();
    }
}

// Under the hood: ReentrantLock with two targeted Condition queues
class BoundedBuffer<T> {
    private final Deque<T> buffer = new ArrayDeque<>();
    private final int capacity;
    private final ReentrantLock lock = new ReentrantLock();
    private final Condition notFull = lock.newCondition();
    private final Condition notEmpty = lock.newCondition();

    BoundedBuffer(int capacity) { this.capacity = capacity; }

    public void put(T item) throws InterruptedException {
        lock.lock();
        try {
            while (buffer.size() == capacity) { // MUST be while (Mesa semantics)
                notFull.await();
            }
            buffer.addLast(item);
            notEmpty.signal(); // wakes a consumer specifically
        } finally {
            lock.unlock();
        }
    }

    public T take() throws InterruptedException {
        lock.lock();
        try {
            while (buffer.isEmpty()) { // MUST be while
                notEmpty.await();
            }
            T item = buffer.removeFirst();
            notFull.signal(); // wakes a producer specifically
            return item;
        } finally {
            lock.unlock();
        }
    }
}
```

### Python (`queue.Queue` + `threading.Condition` Bounded Buffer)

`queue.Queue` is already thread-safe and blocks on `put`/`get`. The GIL protects the interpreter's own data structures but not your compound logic, and it means CPU-bound consumers gain nothing from threads, so use `multiprocessing.Queue` or a process pool for those. `q.join()` plus `task_done()` waits until every item has been processed, not merely dequeued.

```python
from __future__ import annotations

from collections import deque
import queue
import threading
from typing import Generic, TypeVar

T = TypeVar("T")
_POISON_PILL = object()


class BoundedBuffer(Generic[T]):
    """Low-level bounded queue showing Mesa-style while-loops around Condition.wait()."""

    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._buf: deque[T] = deque()
        self._capacity = capacity
        self._lock = threading.Lock()
        self._not_full = threading.Condition(self._lock)
        self._not_empty = threading.Condition(self._lock)

    def put(self, item: T) -> None:
        with self._not_full:
            while len(self._buf) == self._capacity:
                self._not_full.wait()
            self._buf.append(item)
            self._not_empty.notify()

    def take(self) -> T:
        with self._not_empty:
            while not self._buf:
                self._not_empty.wait()
            item = self._buf.popleft()
            self._not_full.notify()
            return item


def run_stdlib_pipeline(num_items: int = 20, num_consumers: int = 2) -> list[int]:
    q: queue.Queue[object] = queue.Queue(maxsize=4)
    results: list[int] = []
    results_lock = threading.Lock()

    def producer() -> None:
        for i in range(num_items):
            q.put(i)
        for _ in range(num_consumers):
            q.put(_POISON_PILL)

    def consumer() -> None:
        while True:
            item = q.get()
            try:
                if item is _POISON_PILL:
                    return
                assert isinstance(item, int)
                with results_lock:
                    results.append(item)
            finally:
                q.task_done()

    p = threading.Thread(target=producer)
    cs = [threading.Thread(target=consumer) for _ in range(num_consumers)]
    p.start()
    for c in cs:
        c.start()
    p.join()
    for c in cs:
        c.join()
    return sorted(results)


if __name__ == "__main__":
    assert run_stdlib_pipeline() == list(range(20))
    buf: BoundedBuffer[int] = BoundedBuffer(capacity=2)
    buf.put(10)
    buf.put(20)
    assert buf.take() == 10 and buf.take() == 20
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| `if` instead of `while` around `wait()` | Empty-queue crash or buffer overflow | Stolen condition / spurious wakeup (Mesa semantics) | Always wrap `wait()` / `await()` in `while (!cond)` |
| `notify()` on single shared lock | Pipeline deadlocks with waiting threads | Producer wakes another Producer instead of Consumer | Use `notifyAll()` or separate `notFull`/`notEmpty` `Condition`s |
| `null` poison pill in Java `BlockingQueue` | `NullPointerException` on `put(null)` | `ArrayBlockingQueue`/`LinkedBlockingQueue` reject `null` | Use a dedicated non-null `POISON_PILL` sentinel object |
| 1 pill for $K$ consumers | $K - 1$ consumer threads hang forever | First consumer takes the only pill and exits | Enqueue $K$ pills, or have consumer re-put pill on exit |
| Unbounded queue | Memory spike, multi-second tail latency, OOM | Producers outpace consumers with no cap | Bound queue (`maxsize`/`capacity`) + apply backpressure or drop policy |
| Swallowed `InterruptedException` | Thread hangs during shutdown | `catch (InterruptedException)` without restoring flag | Call `Thread.currentThread().interrupt()` and exit cleanly |

What breaks first in practice: **unbounded queues and missing backpressure**. A pipeline that works in staging quietly accumulates tens of thousands of queued jobs when a downstream dependency slows down, exploding latency and triggering OOM crashes. Bound the buffer and decide explicitly what overload does: block (`put`), fail fast (`offer` with timeout / HTTP `429`), or shed oldest items.

## 6. Interview Angles

**[Easy] Why should you use `ArrayBlockingQueue` instead of implementing `wait()`/`notifyAll()` by hand?**
`BlockingQueue` encapsulates the lock, separate `notFull`/`notEmpty` condition queues, bounded capacity, and interruption handling in battle-tested library code. Hand-rolled `wait()`/`notify()` is prone to `if`-vs-`while` bugs, wrong-waiter wakeups with `notify()`, and forgotten `finally { unlock(); }` blocks.
**Cross-questions:** When would you choose `LinkedBlockingQueue` vs `ArrayBlockingQueue`? (Contiguous array vs two-lock head/tail node allocation; always pass a capacity to `LinkedBlockingQueue` because its default is `Integer.MAX_VALUE`.)
**Trap:** Using `Executors.newFixedThreadPool` or `new LinkedBlockingQueue<>()` without an explicit bound and assuming you have backpressure.

**[Medium] Why is a `while` loop mandatory around `wait()`, and why does `notify()` fail with a single condition?**
Under Mesa semantics, `notifyAll()` does not guarantee the woken thread still sees the condition true when it finally reacquires the lock—another thread can intervene and steal the item or slot, and OSes permit spurious wakeups—so `while` forces a re-check. With a single shared wait set and `notify()`, the signal can reach the wrong kind of thread: a producer that just filled the last slot wakes another producer, which sees full and sleeps again, while the consumer that needed the signal sleeps on (Trace 1b). Every thread is then waiting and the pipeline is deadlocked.
**Cross-questions:** How does `ReentrantLock` with two `Condition` instances eliminate wrong-type wakeups?
**Trap:** Explaining `while` solely as "because of spurious wakeups" without explaining the stolen-condition race between `notifyAll()` and lock re-acquisition.

**[Hard] How do you shut down a multi-producer, multi-consumer bounded pipeline gracefully without losing in-flight tasks or hanging on a full queue?**
Shut down producers first and wait for them to finish (`join()`), or reject new work at the ingestion boundary. Once all producers have stopped adding real tasks, enqueue $K$ poison pills (one per consumer) so every consumer drains all preceding work and terminates cleanly. If producers might be blocked on a full queue during an emergency abort, interrupt them or switch to `offer(pill, timeout)` while tracking an `AtomicBoolean shuttingDown` flag.
**Cross-questions:** Why is putting a poison pill unsafe if producers are still active? (Producers could enqueue real work *after* the poison pill, leaving orphaned tasks.)
**Trap:** Enqueuing 1 poison pill for 4 consumers—3 consumers never wake up—or passing `null` into Java's `ArrayBlockingQueue`.

## 7. Takeaways & Connections

- Always bound your queue (`ArrayBlockingQueue(cap)` / `queue.Queue(maxsize=cap)`) so slow consumers propagate **backpressure** upstream instead of causing OOM.
- Wrap every `wait()` / `await()` in a **`while` loop** (Mesa semantics) and prefer separate `notFull`/`notEmpty` `Condition`s or standard `BlockingQueue` / `queue.Queue`.
- Shut down multi-consumer pipelines cleanly with one non-null **poison pill** per consumer after producers stop.
- Queue depth and wait time under load follow the arithmetic in [Queueing & Tail Latency](../../03-scaling/05-queueing-and-tail-latency.md); overload policy is covered in [Overload Control & Timeouts](../../03-scaling/06-overload-control-and-timeouts.md); a runnable simulation is in [the queueing lab](../../labs/04_queueing_tail_latency.py).
- Related concurrency lessons: [Concurrency Patterns](concurrency-patterns.md), [Futures & Async Patterns](futures-async-patterns.md), [Concurrency README](README.md).
- Applied in: [Pub-Sub Messaging System](../06-problems/03-domain-specific/23-design-pub-sub.md), [Download Manager](../06-problems/04-advanced-niche/32-design-download-manager.md), [Lock-Free Queue](../06-problems/04-advanced-niche/34-design-lock-free-queue.md).
