---
module: "System Design / Low-Level Design"
topic: "Design Lock-Free Queue"
subtopic: "Michael-Scott MPMC lock-free FIFO queue, hardware CAS, lagging tail helping, and ABA prevention with AtomicStampedReference"
prerequisites: ["../../04-concurrency/concurrency-patterns.md", "../../04-concurrency/producer-consumer.md"]
difficulty: "hard"
tags: ["06-lld", "lld", "lock-free-queue", "cas", "aba-problem", "michael-scott-queue", "java"]
status: "unread"
---

# Design Lock-Free Queue

```mermaid
flowchart LR
    H["head (AtomicStampedReference)"] --> S["Sentinel Node (dummy head)"]
    S -->|"next CAS Step 1"| N1["Node (10)"]
    N1 -->|"next CAS Step 2"| N2["Node (20)"]
    T["tail (AtomicStampedReference)"] -->|"lags by 1 until helped"| N1
    N2 -->|"next"| NULL["null"]
```

## 1. The Problem & Intuition

A coarse mutex queue (`synchronized` or single `ReentrantLock`) allows only one producer or consumer inside the critical section at a time. Worse, if the thread holding the lock is preempted by the OS scheduler, suffers a page fault, or hits a stop-the-world pause, every other producer and consumer stalls behind it.

A **lock-free queue** eliminates mutual-exclusion locks entirely by building operations out of hardware **Compare-And-Swap (CAS)** instructions (`LOCK CMPXCHG` on x86, `LDXR`/`STXR` on ARM)—atomically updating a pointer if and only if it still holds the expected address (and version stamp). In the classic **Michael-Scott MPMC queue**, any thread stalled mid-operation never blocks other threads from making forward progress, because every thread detects and **helps complete** an unfinished `tail` advance before proceeding.

### Clarifying Scope

- **Concurrency model:** Multiple Producers, Multiple Consumers (MPMC)—the hardest general case.
- **Primitives:** Use Java's real hardware-backed CAS (`AtomicStampedReference<Node<T>>`), not a lock-based simulation.
- **Non-blocking semantics:** `dequeue()` returns `null` immediately when empty (no blocking `wait()`/`Condition`); discuss bounded capacity as an extension.
- **Core topics:** Michael-Scott algorithm, sentinel node, lagging `tail` helping, ABA problem, and memory reclamation (Hazard Pointers / EBR vs JVM GC).

## 2. First-Principles Mechanics

Three components carry the Michael-Scott queue:

| Component | Role |
|---|---|
| `Node<T>` | Holds immutable `value` and `AtomicStampedReference<Node<T>> next` |
| `Sentinel Node` | Dummy head node (`value == null`) so `head` and `tail` are never `null`, eliminating empty-queue edge cases |
| `head` & `tail` | `AtomicStampedReference<Node<T>>` pairs tracking `(reference, int stamp)` for atomic pointer + version updates |

### Why Enqueue Needs Two Steps (and Cooperative Helping)

Adding a node requires two distinct CAS operations, because single-word CAS cannot update `tailNode.next` and `tail` atomically at once:

1. **Link:** `tailNode.next.compareAndSet(null, newNode, tailNextVer, tailNextVer + 1)`.
2. **Swing tail:** `tail.compareAndSet(tailNode, newNode, tailVer, tailVer + 1)`.

Between Step 1 and Step 2, the queue is in a valid intermediate state where `tail` **lags behind** the true last node by one link. If Thread A pauses right after Step 1, Thread B calling `enqueue()` sees `tailNext != null` and **helps advance `tail`** (`tail.compareAndSet(tailNode, tailNext, ...)`) before retrying its own append. Likewise, `dequeue()` checks if `head == tail && headNext != null` and advances the lagging `tail` before concluding whether the queue is truly empty.

### The ABA Problem & Memory Reclamation

Suppose Thread T1 reads `head = (NodeA, stamp=5)`. Before T1 executes CAS, Thread T2 pops `NodeA`, reuses `NodeA`'s exact memory address for a newly pushed node, and pops another element so `head` once again points to `NodeA` (`stamp=6`). Without a stamp, T1's `compareAndSet(NodeA, ...)` succeeds even though the list structure changed underneath it! Wrapping pointers in `AtomicStampedReference` ensures CAS checks **both pointer and integer stamp**—T1 expects `(NodeA, 5)`, sees `(NodeA, 6)`, and retries safely. (In Java, GC actually prevents address reuse while T1 holds a live reference to `NodeA`, which is why `java.util.concurrent.ConcurrentLinkedQueue` uses `VarHandle` without stamp wrappers; `AtomicStampedReference` demonstrates explicit ABA defense required in C++/Rust tagged pointers.)

In unmanaged languages (C++), freeing a dequeued node creates a second hazard: **use-after-free** while another thread holds a local pointer read before CAS. Production C++ queues solve this with **Hazard Pointers** (each thread publishes the pointer it is reading so reclaimers defer `delete`) or **Epoch-Based Reclamation (EBR)** (defer freeing until all threads advance past epoch $E$).

### Progress Guarantees & Queue Trade-offs

| Queue Type | Progress Guarantee | Mechanism | Best when |
|---|---|---|---|
| **Michael-Scott (`ConcurrentLinkedQueue`)** | **Lock-free** (system-wide progress; single thread can starve on CAS retries) | CAS + cooperative helping | Non-blocking MPMC unbounded queues; zero thread stalls |
| **Wait-free Queue** | **Wait-free** (every thread finishes in bounded steps) | Helping queues + sequence numbers | Hard real-time latency SLAs (complex implementation) |
| **`ArrayBlockingQueue`** | Lock-based (single `ReentrantLock`) | Contiguous ring buffer (`Object[]`) | Bounded capacity, cache locality, blocking backpressure |
| **`LinkedBlockingQueue`** | Lock-based (split `putLock` + `takeLock`) | Two locks (head & tail decoupled) | Producers and consumers run concurrently without busy-spinning |

## 3. Worked Numerical / Trace Example

Trace starting from empty queue (`head = tail = S0` sentinel, `S0.next = null`):

| Step | Thread & Call | Observed state | CAS executed | Queue state after (`[H]`=head, `[T]`=tail) |
|---|---|---|---|---|
| 1 | `T1: enqueue(10)` | `tail=S0`, `tailNext=null` | CAS `S0.next: null -> N1(10)` (ok); CAS `tail: S0 -> N1` (ok) | `S0[H] -> N1(10)[T] -> null` |
| 2 | `T2: enqueue(20)` | `tail=N1`, `tailNext=null` | CAS `N1.next: null -> N2(20)` (ok); *T2 pauses before advancing `tail`!* | `S0[H] -> N1[T] -> N2(20) -> null` (`tail` lags!) |
| 3 | `T3: enqueue(30)` | `tail=N1`, `tailNext=N2` (!= null) | **Helps:** CAS `tail: N1 -> N2` (ok); loops, appends `N3(30)` | `S0[H] -> N1 -> N2 -> N3(30)[T] -> null` |
| 4 | `T4: dequeue()` | `head=S0`, `headNext=N1`, `value=10` | Read `value=10` *before* CAS; CAS `head: S0 -> N1` (ok) | `N1(new sentinel)[H] -> N2 -> N3[T]` (returns `10`) |
| 5 | `T4: dequeue()` (x2) | Pops `20`, then `30` | `head == tail == N3`, `N3.next == null` | `N3[H,T] -> null`; next `dequeue()` returns `null` |

Notice Step 4: `T4` MUST read `headNext.value` **before** swinging `head` via CAS! Once `head` swings to `N1`, `N1` becomes the new dummy sentinel—another consumer could dequeue `N2` and (in C++ or if `headNext.item` is nulled out to help GC) mutate or reclaim `N1` immediately after CAS succeeds.

## 4. Minimal Code / Schema / Execution Pattern

Compilable Java implementation of the Michael-Scott MPMC lock-free queue using `AtomicStampedReference`, plus a concurrent producer-consumer verification harness in `Main`:

```java
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicStampedReference;

public class LockFreeQueue<T> {

    private static final class Node<T> {
        final T value;
        final AtomicStampedReference<Node<T>> next;

        Node(T value) {
            this.value = value;
            this.next = new AtomicStampedReference<>(null, 0);
        }
    }

    private final AtomicStampedReference<Node<T>> head;
    private final AtomicStampedReference<Node<T>> tail;

    public LockFreeQueue() {
        Node<T> sentinel = new Node<>(null);
        this.head = new AtomicStampedReference<>(sentinel, 0);
        this.tail = new AtomicStampedReference<>(sentinel, 0);
    }

    public void enqueue(T value) {
        if (value == null) {
            throw new NullPointerException("Queue does not permit null elements");
        }
        Node<T> newNode = new Node<>(value);
        int[] tailStamp = new int[1];
        int[] nextStamp = new int[1];
        int[] recheckStamp = new int[1];

        while (true) {
            Node<T> tailNode = tail.get(tailStamp);
            int tailVer = tailStamp[0];
            Node<T> tailNext = tailNode.next.get(nextStamp);
            int nextVer = nextStamp[0];

            // Re-verify tail consistency before acting
            if (tailNode != tail.get(recheckStamp) || tailVer != recheckStamp[0]) {
                continue;
            }

            if (tailNext == null) {
                // Step 1: Link newNode at tailNode.next
                if (tailNode.next.compareAndSet(null, newNode, nextVer, nextVer + 1)) {
                    // Step 2: Best-effort tail swing (another thread helps if this fails)
                    tail.compareAndSet(tailNode, newNode, tailVer, tailVer + 1);
                    return;
                }
            } else {
                // Tail is lagging — help advance it before retrying
                tail.compareAndSet(tailNode, tailNext, tailVer, tailVer + 1);
            }
        }
    }

    public T dequeue() {
        int[] headStamp = new int[1];
        int[] tailStamp = new int[1];
        int[] nextStamp = new int[1];
        int[] recheckStamp = new int[1];

        while (true) {
            Node<T> headNode = head.get(headStamp);
            int headVer = headStamp[0];
            Node<T> tailNode = tail.get(tailStamp);
            int tailVer = tailStamp[0];
            Node<T> headNext = headNode.next.get(nextStamp);

            if (headNode != head.get(recheckStamp) || headVer != recheckStamp[0]) {
                continue;
            }

            if (headNode == tailNode) {
                if (headNext == null) {
                    return null; // queue is empty
                }
                // Tail is lagging behind — help advance it
                tail.compareAndSet(tailNode, headNext, tailVer, tailVer + 1);
            } else {
                // Read value BEFORE CAS because headNext becomes the new sentinel
                T value = headNext.value;
                if (head.compareAndSet(headNode, headNext, headVer, headVer + 1)) {
                    return value;
                }
            }
        }
    }

    public boolean isEmpty() {
        Node<T> headNode = head.getReference();
        return headNode.next.getReference() == null;
    }

    public static void main(String[] args) throws Exception {
        LockFreeQueue<Integer> q = new LockFreeQueue<>();
        int producers = 4, itemsPerProducer = 5_000;
        ExecutorService pool = Executors.newFixedThreadPool(8);
        AtomicInteger producedSum = new AtomicInteger();
        AtomicInteger consumedSum = new AtomicInteger();
        AtomicInteger remaining = new AtomicInteger(producers * itemsPerProducer);

        List<Future<?>> tasks = new ArrayList<>();
        for (int p = 0; p < producers; p++) {
            int offset = p * itemsPerProducer;
            tasks.add(pool.submit(() -> {
                for (int i = 1; i <= itemsPerProducer; i++) {
                    int val = offset + i;
                    q.enqueue(val);
                    producedSum.addAndGet(val);
                }
            }));
        }
        for (int c = 0; c < 4; c++) {
            tasks.add(pool.submit(() -> {
                while (remaining.get() > 0) {
                    Integer v = q.dequeue();
                    if (v != null) {
                        consumedSum.addAndGet(v);
                        remaining.decrementAndGet();
                    }
                }
            }));
        }
        for (Future<?> f : tasks) f.get();
        pool.shutdown();
        System.out.println("Match: " + (producedSum.get() == consumedSum.get()) + " sum=" + consumedSum.get());
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **ABA corruption (unmanaged / pooled nodes)** | Queue drops elements or creates cycle | Pointer reused at same address without version check | Attach monotonic stamp (`AtomicStampedReference`) or tagged pointer |
| **Reading `value` after `head` CAS** | Null or wrong element returned | Another consumer advanced `head` past `headNext` and cleared/freed it | Always read `T value = headNext.value` **before** `head.compareAndSet` |
| **Missing lagging-tail help** | Dequeue falsely returns `null` or enqueue spins forever | Thread stalled between Step 1 and Step 2 of `enqueue()` | Both `enqueue()` and `dequeue()` must help advance `tail` when `next != null` |
| **CAS retry storm / livelock** | CPU pins at 100% under 64 contending writers | Tight spin loop with zero backoff | Add randomized exponential backoff (`LockSupport.parkNanos`) or batching |
| **Stamp allocation GC overhead** | High young-gen allocation rate in Java | `AtomicStampedReference` allocates an internal `Pair` object on every `compareAndSet`! | In production Java, use `ConcurrentLinkedQueue` (`VarHandle` + GC prevents ABA without `Pair` boxing) |
| **Missing memory ordering (C++/Rust)** | Consumer sees a node but a stale `value` | Relaxed atomics let the `next` publish reorder before the value write | Publish with release CAS and read with acquire loads; Java `AtomicReference` already gives volatile semantics |
| **Use-after-free (C++/Rust)** | Segfault on `headNode.next` read | Thread B frees `headNode` while Thread A still inspects it | Use Hazard Pointers or Epoch-Based Reclamation |

**What breaks first in practice:** `AtomicStampedReference` **allocation churn** under high throughput in Java (every `compareAndSet` allocates a new immutable `Pair(ref, stamp)` object on the heap!) and **CAS contention on `head`/`tail` cache lines** when dozens of threads hammer both ends simultaneously.

## 6. Interview Angles

**[Easy] What is Compare-And-Swap (CAS) and why does Michael-Scott use a sentinel node?**
CAS is a single uninterruptible hardware instruction (`compareAndSet(expected, next)`) that updates memory only if the current value matches `expected`, returning false so callers can retry without locking. The sentinel (dummy head) guarantees `head` and `tail` are never `null`, unifying empty (`head == tail && head.next == null`) and non-empty transitions cleanly.
**Cross-questions to expect:** Why does `dequeue()` return `null` instead of blocking? Why can't `enqueue()` store `null` values in `ConcurrentLinkedQueue`?
**Trap:** Confusing "lock-free" (system-wide progress) with "wait-free" (per-thread bounded step guarantee).

**[Medium] Explain why `tail` can lag in Michael-Scott, and explain the ABA problem with `AtomicStampedReference`.**
Enqueue takes two separate CAS steps (`tail.next` link, then `tail` advance); if a producer stalls between them, `tail` lags by one node, so every subsequent enqueue/dequeue checks `tailNext != null` and helps swing `tail` forward. ABA happens when `head` moves `A -> B -> A` via address reuse so a delayed thread's CAS still sees `A` and succeeds erroneously. `AtomicStampedReference` stores `(reference, stamp)` so `stamp` increments on every update and rejects stale CAS attempts.
**Cross-questions to expect:** Why must `T value = headNext.value` execute *before* swinging `head`? How does C++ solve reclamation without GC (Hazard Pointers / EBR)?
**Trap:** Thinking `AtomicStampedReference` is zero-allocation in Java—it boxes `(ref, stamp)` into a `Pair` on every CAS, whereas `ConcurrentLinkedQueue` relies on GC + `VarHandle` directly.

**[Hard] Benchmark Michael-Scott vs `ArrayBlockingQueue` and `LinkedBlockingQueue`: when does each win, and how do you test and maintain lock-free code?**
`ArrayBlockingQueue` wins for **bounded producer-consumer pools** under moderate contention: its pre-allocated ring array gives zero per-item node allocation, superior L1 cache locality, and built-in blocking backpressure (`notFull`/`notEmpty` conditions) so producers do not OOM or spin-burn CPU. `LinkedBlockingQueue` excels when producers and consumers work at matched rates because separate `putLock` and `takeLock` decouple head and tail. A Michael-Scott lock-free queue (`ConcurrentLinkedQueue`) wins when **threads must never block** (event loops, actor mailboxes, mixed priority threads avoiding priority inversion) or when latency spikes from lock preemption hurt more than node allocation. Because lock-free bugs only manifest under rare instruction interleavings, defend maintainability by isolating CAS invariants behind narrow package-private helpers, documenting linearization points (`tailNode.next` CAS for enqueue, `head` CAS for dequeue), and verifying linearizability using **`jcstress`** (Java Concurrency Stress tests) rather than plain JUnit tests.
**Cross-questions to expect:** How would you build a bounded lock-free queue without `AtomicInteger` size races? (Bounded ring buffer like LMAX Disruptor / Vyukov MPMC queue with per-slot sequence numbers!)
**Trap:** Claiming lock-free queues are always faster than lock-based queues—under heavy write contention, repeated CAS cache-line ping-pong can make a lock-free queue *slower* than a well-padded ring buffer or split-lock queue.

## 7. Takeaways & Connections

- Michael-Scott achieves MPMC lock-freedom via a **sentinel node**, **two-step CAS enqueue**, and **cooperative lagging-tail helping**.
- Always read `headNext.value` **before** the `head` CAS, and defend against ABA (stamps in unmanaged/pooled code; GC + `VarHandle` in JVM).
- In production Java, prefer `ConcurrentLinkedQueue` (unbounded non-blocking) or `ArrayBlockingQueue`/Disruptor (bounded cache-friendly ring buffer) and verify custom lock-free code with `jcstress`.
- SOLID & Concurrency: [Interface Segregation](../../02-solid-principles/04-interface-segregation.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Producer-Consumer](../../04-concurrency/producer-consumer.md), [Futures & Async Patterns](../../04-concurrency/futures-async-patterns.md).
- Lock-free guarantees system-wide progress, not per-thread progress: one thread can starve in the CAS loop while others succeed; wait-free queues bound every thread's steps but cost far more complexity.
- Practice next: [Design a Concurrent LRU Cache](35-design-concurrent-lru-cache.md), [Design a High-Contention Counter](36-design-high-contention-counter.md).
- Frameworks: [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md), [UML Diagrams](../../01-oop-fundamentals/uml-diagrams.md), [OOP Four Pillars](../../01-oop-fundamentals/four-pillars.md).
