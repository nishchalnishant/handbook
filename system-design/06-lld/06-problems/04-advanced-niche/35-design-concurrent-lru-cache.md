---
module: "System Design / Low-Level Design"
topic: "Design Concurrent LRU Cache"
subtopic: "HashMap + Doubly Linked List with Striped Locking, get-as-write contention, TTL, and W-TinyLFU"
prerequisites: ["../02-frequent-problems/13-design-lru-cache.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "hard"
tags: ["06-lld", "lld", "concurrent-lru-cache", "striped-locking", "doubly-linked-list", "thread-safety", "java"]
status: "unread"
---

# Design Concurrent LRU Cache

```mermaid
classDiagram
    class StripedLRUCache {
        -List~LRUCache~ segments
        -int numSegments
        +get(K key) V
        +put(K key, V value)
        -segment(K key) LRUCache
    }
    class LRUCache {
        -int capacity
        -Map~K, DLinkedNode~ cache
        -DLinkedNode head
        -DLinkedNode tail
        -ReentrantLock lock
        +get(K key) V
        +put(K key, V value)
    }
    class DLinkedNode {
        +K key
        +V value
        +Instant expiresAt
        +DLinkedNode prev
        +DLinkedNode next
    }
    StripedLRUCache "1" *-- "N" LRUCache : "partitions keys by hash"
    LRUCache "1" *-- "0..*" DLinkedNode : "HashMap + sentinel DLL"
```

## 1. The Problem & Intuition

A standard LRU cache combines a `HashMap<K, DLinkedNode<K, V>>` (for $O(1)$ lookup) with a Doubly Linked List (for $O(1)$ promotion to MRU head and eviction from LRU tail). Wrapping that whole cache in a single `synchronized` block or `ReentrantLock` makes it thread-safe, **but serializes every `get()` and `put()` to 1 core at a time**—even on a 64-core server! Worse, you cannot drop in a `ConcurrentHashMap` alone because map lookup and doubly-linked-list pointer rewiring (`prev`/`next` + eviction) must execute **atomically together**.

The classic concurrency upgrade is **Lock Striping** (the pre-Java 8 `ConcurrentHashMap` design): partition the key space across $N$ independent LRU segments (`idx = Math.floorMod(key.hashCode(), numSegments)`), each owning its own `HashMap`, sentinel DLL, and `ReentrantLock`. Threads hitting different segments run in full parallel, scaling throughput up to $N\times$ at the cost of trading strict global LRU order for per-segment LRU order.

### Clarifying Scope

- **API:** `get(key)` -> `value` or `null` (moves key to MRU); `put(key, value)` -> insert/update, evict LRU if at capacity; generic `K, V`.
- **Complexity:** $O(1)$ `get` and `put` under thread safety without a single global bottleneck.
- **Workload:** Read-heavy—explicitly address why `get()` still mutates LRU ordering and how production caches resolve that bottleneck.
- **Out of scope:** Distributed caching (TTL expiry and LFU/W-TinyLFU comparison covered as extensions).

## 2. First-Principles Mechanics

Four core building blocks drive the concurrent cache:

| Component | Role |
|---|---|
| `DLinkedNode<K, V>` | Holds `key`, `value`, `prev`, `next`, and optional `expiresAt` |
| `LRUCache<K, V>` | Single-shard `HashMap` + dummy `head`/`tail` sentinel DLL guarded by one `ReentrantLock` |
| `StripedLRUCache<K, V>` | Shards capacity across `numSegments` independent `LRUCache` instances via key hash |
| `ReadWriteLocked` / Async Buffer | Contrast showing why naive `ReadWriteLock` fails on strict LRU `get()` |

### Why `get()` Cannot Simply Take a Read Lock

In strict LRU, `get(key)` is a **structural write**: on a cache hit, it unlinks the node from the middle of the DLL and splices it right after `head` (modifying four `prev`/`next` pointers!). Running `get()` concurrently under a shared `ReentrantReadWriteLock.readLock()` would corrupt the doubly linked list via data races. To achieve true concurrent reads, you have two options:

1. **Striped Locking (`StripedLRUCache`):** Each segment keeps its own `ReentrantLock`, cutting contention by $1/N$ while keeping strict per-segment LRU.
2. **Approximate / Buffered LRU (Caffeine style):** Readers read from a `ConcurrentHashMap` without locks and record hits into a per-thread/striped **lock-free ring buffer**; a background or try-lock drain thread replays recency updates onto the eviction queue asynchronously!

### Striping Trade-offs

| Approach | Contention | Eviction Accuracy | Skew Sensitivity | Best when |
|---|---|---|---|---|
| **Single Lock `LRUCache`** | High (1 thread at a time) | Exact global LRU | Immune | Low QPS or strict global eviction required |
| **Striped Locking (`N` shards)** | $N\times$ lower | Per-segment LRU only | Skewed hashes overload one shard | High write+read concurrency with uniform keys |
| **ConcurrentHashMap + Ring Buffer (Caffeine)** | Near zero on reads | Approximate / W-TinyLFU | Handles Zipfian hot keys gracefully | Production JVM caching |

## 3. Worked Numerical / Trace Example

Trace on one segment `LRUCache(capacity = 3)` starting with sentinel `head <-> tail`:

| Step | Call | DLL state (`head <-> ... <-> tail`) | `cache` keys | Action / Eviction |
|---|---|---|---|---|
| 1 | `put(1, "A")` | `head <-> N1(1,A) <-> tail` | `{1}` | Insert at head |
| 2 | `put(2, "B")` | `head <-> N2(2,B) <-> N1(1,A) <-> tail` | `{1, 2}` | Insert at head |
| 3 | `put(3, "C")` | `head <-> N3(3,C) <-> N2(2,B) <-> N1(1,A) <-> tail` | `{1, 2, 3}` | Full (`size == 3`) |
| 4 | `get(1)` | `head <-> N1(1,A) <-> N3(3,C) <-> N2(2,B) <-> tail` | `{1, 2, 3}` | Hit -> `moveToHead(N1)` (mutates 4 pointers!) |
| 5 | `put(4, "D")` | `head <-> N4(4,D) <-> N1(1,A) <-> N3(3,C) <-> tail` | `{1, 3, 4}` | Size 4 > 3 -> evict `tail.prev` (`N2`, key `2`) |
| 6 | `get(2)` | unchanged | `{1, 3, 4}` | Returns `null` |

**Striped sizing & Zipfian skew math:** Suppose `totalCapacity = 16,000` across `numSegments = 16` (`1,000` entries per segment). With uniform keys, 16 threads run in parallel with ~16x less lock waiting. Under a **Zipfian distribution** (where top 1% of keys take 50% of traffic, or bad `hashCode()` clusters keys), one hot segment can hit `1,000` entries and start evicting warm items while another cold segment sits at `300/1,000` utilization—wasting `700` slots and lowering overall hit rate unless segments borrow capacity or use a shared global eviction policy.

## 4. Minimal Code / Schema / Execution Pattern

Compilable Java implementation of `LRUCache<K, V>` (with sentinel DLL, `ReentrantLock`, and optional TTL expiry), `StripedLRUCache<K, V>`, and a runnable concurrent `Main` harness:

```java
import java.time.Instant;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.ReentrantLock;

class LRUCache<K, V> {

    private static final class DLinkedNode<K, V> {
        final K key;
        V value;
        Instant expiresAt;
        DLinkedNode<K, V> prev;
        DLinkedNode<K, V> next;

        DLinkedNode(K key, V value, Instant expiresAt) {
            this.key = key;
            this.value = value;
            this.expiresAt = expiresAt;
        }
    }

    private final int capacity;
    private final Map<K, DLinkedNode<K, V>> cache = new HashMap<>();
    private final ReentrantLock lock = new ReentrantLock();
    private final DLinkedNode<K, V> head = new DLinkedNode<>(null, null, null);
    private final DLinkedNode<K, V> tail = new DLinkedNode<>(null, null, null);

    public LRUCache(int capacity) {
        if (capacity <= 0) throw new IllegalArgumentException("capacity must be > 0");
        this.capacity = capacity;
        head.next = tail;
        tail.prev = head;
    }

    public V get(K key) {
        lock.lock();
        try {
            DLinkedNode<K, V> node = cache.get(key);
            if (node == null) {
                return null;
            }
            if (node.expiresAt != null && Instant.now().isAfter(node.expiresAt)) {
                removeNode(node);
                cache.remove(key);
                return null;
            }
            moveToHead(node);
            return node.value;
        } finally {
            lock.unlock();
        }
    }

    public void put(K key, V value) {
        put(key, value, null);
    }

    public void put(K key, V value, Instant expiresAt) {
        lock.lock();
        try {
            DLinkedNode<K, V> existing = cache.get(key);
            if (existing != null) {
                existing.value = value;
                existing.expiresAt = expiresAt;
                moveToHead(existing);
                return;
            }
            DLinkedNode<K, V> fresh = new DLinkedNode<>(key, value, expiresAt);
            cache.put(key, fresh);
            addToHead(fresh);
            if (cache.size() > capacity) {
                DLinkedNode<K, V> evicted = popTail();
                cache.remove(evicted.key);
            }
        } finally {
            lock.unlock();
        }
    }

    public int purgeExpired(int maxScan) {
        lock.lock();
        try {
            int purged = 0;
            Instant now = Instant.now();
            DLinkedNode<K, V> cur = tail.prev;
            while (cur != head && maxScan-- > 0) {
                DLinkedNode<K, V> prev = cur.prev;
                if (cur.expiresAt != null && now.isAfter(cur.expiresAt)) {
                    removeNode(cur);
                    cache.remove(cur.key);
                    purged++;
                }
                cur = prev;
            }
            return purged;
        } finally {
            lock.unlock();
        }
    }

    private void addToHead(DLinkedNode<K, V> node) {
        node.prev = head;
        node.next = head.next;
        head.next.prev = node;
        head.next = node;
    }

    private void removeNode(DLinkedNode<K, V> node) {
        node.prev.next = node.next;
        node.next.prev = node.prev;
    }

    private void moveToHead(DLinkedNode<K, V> node) {
        removeNode(node);
        addToHead(node);
    }

    private DLinkedNode<K, V> popTail() {
        DLinkedNode<K, V> lru = tail.prev;
        removeNode(lru);
        return lru;
    }
}

public class StripedLRUCache<K, V> {
    private final List<LRUCache<K, V>> segments;
    private final int numSegments;

    public StripedLRUCache(int totalCapacity, int numSegments) {
        if (numSegments <= 0) throw new IllegalArgumentException("numSegments must be > 0");
        this.numSegments = numSegments;
        int perSegment = Math.max(1, (totalCapacity + numSegments - 1) / numSegments);
        this.segments = new ArrayList<>(numSegments);
        for (int i = 0; i < numSegments; i++) {
            segments.add(new LRUCache<>(perSegment));
        }
    }

    private LRUCache<K, V> segment(K key) {
        // Spread high bits like HashMap & handle Integer.MIN_VALUE safely with floorMod
        int h = key.hashCode();
        h ^= (h >>> 16);
        int idx = Math.floorMod(h, numSegments);
        return segments.get(idx);
    }

    public V get(K key) {
        Objects.requireNonNull(key, "key must not be null");
        return segment(key).get(key);
    }

    public void put(K key, V value) {
        Objects.requireNonNull(key, "key must not be null");
        segment(key).put(key, value);
    }

    public void put(K key, V value, long ttlMillis) {
        Objects.requireNonNull(key, "key must not be null");
        segment(key).put(key, value, Instant.now().plusMillis(ttlMillis));
    }

    public static void main(String[] args) throws Exception {
        StripedLRUCache<Integer, String> cache = new StripedLRUCache<>(64, 8);
        ExecutorService pool = Executors.newFixedThreadPool(8);
        List<Future<?>> jobs = new ArrayList<>();
        for (int t = 0; t < 8; t++) {
            int base = t * 100;
            jobs.add(pool.submit(() -> {
                for (int i = 0; i < 50; i++) {
                    cache.put(base + i, "v" + (base + i));
                    cache.get(base + i);
                }
            }));
        }
        for (Future<?> f : jobs) f.get();
        pool.shutdown();
        System.out.println("Sample hit: " + cache.get(105));
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Corrupted DLL on `get()`** | Infinite loop or `NullPointerException` in `removeNode` | Used `ReentrantReadWriteLock.readLock()` for `get()` while mutating DLL | Hold exclusive segment `ReentrantLock` on `get()`, or use async read ring buffers |
| **Modulo sign bug (`Integer.MIN_VALUE`)** | `ArrayIndexOutOfBoundsException` in `segment(key)` | `Math.abs(Integer.MIN_VALUE)` stays negative | Use `Math.floorMod(h, numSegments)` or bitmask `(n - 1)` when power-of-2 |
| **Hot-stripe thrashing** | Cache hit rate drops sharply on skewed keys | Poor `hashCode()` or Zipfian hot keys collide on 1 of $N$ stripes | Mix hash bits (`h ^ (h >>> 16)`) or avoid hard capacity slicing via global eviction |
| **Dead expired-key memory bloat** | Unread expired keys still consume capacity slots | Lazy expiry in `get()` never runs on cold keys | Add background janitor calling `purgeExpired()` periodically from the LRU tail |
| **Non-atomic `ConcurrentHashMap` + DLL** | Evicted key remains in map or orphaned node stays in DLL | Map and DLL updated under separate locks | Guard both map and DLL under the same segment lock |
| **Lock-order deadlock** | Threads hang on cross-stripe operations such as `size()` or `clear()` | Two threads acquire stripe locks in different orders | Always acquire stripes in ascending index order, or avoid multi-stripe operations on the hot path |
| **Zero-capacity NPE** | `popTail()` tries to remove `head` sentinel | `capacity == 0` allowed by constructor | Validate `capacity > 0` in `LRUCache` constructor |

**What breaks first in practice:** assuming `get()` is read-only and guarding it with a shared read lock (instantly corrupting the DLL under concurrent reads), and under-sizing capacity per stripe when keys are Zipfian-skewed.

## 6. Interview Angles

**[Easy] Why does an LRU cache combine a `HashMap` and a Doubly Linked List with sentinel nodes?**
`HashMap` locates any key's node in $O(1)$, and a Doubly Linked List removes and re-inserts a node at the MRU head in $O(1)$ without searching for its predecessor (which a singly linked list cannot do in $O(1)$). Dummy `head` and `tail` sentinels eliminate null checks for empty and single-element boundary cases.
**Cross-questions to expect:** Why can't `ConcurrentHashMap` alone replace the lock? Why does Java's `LinkedHashMap(cap, 0.75f, true)` still need external synchronization?
**Trap:** Claiming `LinkedHashMap` in access-order mode is thread-safe if wrapped in `ConcurrentHashMap`—they are separate structures.

**[Medium] How does striped locking boost throughput, and why can't `get()` use a `ReadWriteLock` read lock?**
Splitting into $N$ independent segments (`HashMap` + DLL + `ReentrantLock`) lets threads targeting different segments proceed in parallel, reducing lock contention roughly $N\times$. A plain `ReadWriteLock.readLock()` breaks `get()` because `get()` calls `moveToHead()`, mutating shared DLL pointers—making `get()` a write operation. To parallelize reads safely, separate lookup (`ConcurrentHashMap`) from asynchronous recency updates via a striped ring buffer.
**Cross-questions to expect:** How do you add TTL expiry without scanning the entire cache on every `get()`? How does LRU differ from LFU?
**Trap:** Saying "use `ReentrantReadWriteLock` for `get()`" without realizing LRU `get()` mutates the linked list!

**[Hard] Quantify the hit-rate cost of striped LRU on a Zipfian workload, and explain when to adopt Caffeine (W-TinyLFU) instead of hand-rolling.**
Striping fragments total capacity $C$ into $N$ rigid $C/N$ buckets. On a skewed Zipfian workload (where 1% of hot keys draw 50%+ of traffic, or a burst scan floods one stripe), a stripe with unlucky hash collisions evicts warm items early while cold stripes hold stale items—often costing **3–10% hit rate** compared to a unified policy at tight cache budgets, and pure LRU also suffers **scan pollution** (one sequential scan of $C$ cold keys flushes every hot item!). Adopt **Caffeine** in production JVM services: it pairs lock-free `ConcurrentHashMap` reads with **striped ring buffers** (batching read recency updates asynchronously under `tryLock`, eliminating read contention *and* preserving global eviction), and uses **W-TinyLFU** (a tiny LRU admission window + 4-bit Count-Min Sketch frequency filter + Segmented LRU main space), resisting scan pollution and delivering both higher hit ratios and orders-of-magnitude higher multi-core throughput than striped `ReentrantLock` LRU.
**Cross-questions to expect:** How does a 4-bit Count-Min Sketch avoid stale historical frequencies (reset/halving)? When would you still build a custom cache?
**Trap:** Treating striped `LRUCache` as production-ready for high-throughput JVM services instead of citing Caffeine's W-TinyLFU + async ring-buffer architecture.

## 7. Takeaways & Connections

- Strict concurrent LRU requires locking **both** `HashMap` and Doubly Linked List together; because `get()` calls `moveToHead()`, it is a write lock.
- **Striped Locking** partitions keys across $N$ independent segment locks to cut contention $N\times$, trading global LRU accuracy and balanced capacity.
- For production JVM workloads, adopt **Caffeine (W-TinyLFU + striped read ring buffers)** over hand-rolled locks.
- Patterns & SOLID: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Interface Segregation](../../02-solid-principles/04-interface-segregation.md).
- Concurrency & Practice: [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Thread-Safe Singleton](../../04-concurrency/thread-safe-singleton.md), [Design an LRU Cache](../02-frequent-problems/13-design-lru-cache.md), [Design a Lock-Free Queue](34-design-lock-free-queue.md).
- Caffeine avoids taking the lock on reads: `get()` appends to a lossy per-thread ring buffer and a maintenance task replays those hits against the policy, so recency is approximate but reads scale.
- HLD counterpart: [Design a Distributed Cache](../../../05-hld-problems/03-hard/distributed-cache.md).
- Frameworks: [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md), [UML Diagrams](../../01-oop-fundamentals/uml-diagrams.md), [OOP Four Pillars](../../01-oop-fundamentals/four-pillars.md).
