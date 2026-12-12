---
module: "System Design / Low-Level Design"
topic: "Design an LRU Cache"
subtopic: "O(1) HashMap + Doubly Linked List with sentinel nodes, TTL expiry, and concurrency stress test"
prerequisites: ["../../04-concurrency/concurrency-patterns.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md"]
difficulty: "medium"
tags: ["06-lld", "lld", "lru-cache", "doubly-linked-list", "hashmap", "concurrency"]
status: "unread"
---

# Design an LRU Cache

```mermaid
flowchart LR
    Map["HashMap: key -> Node (O(1) lookup)"] -->|"points to"| N1
    subgraph DLL["Doubly Linked List (O(1) unlink and insert)"]
        Head["head (MRU Sentinel)"] <--> N1["Node(k1, v1)"]
        N1 <--> N2["Node(k2, v2)"]
        N2 <--> Tail["tail (LRU Sentinel)"]
    end
```

## 1. The Problem & Intuition

LLD caches rest on the same idea as the [caching layer lesson](../../../02-building-blocks/02-performance/01-caching-layer.md): keep the hot subset in fast memory and decide cheaply what to throw out. This lesson is the data-structure core of that decision, an eviction policy that costs O(1) per operation. ([Concurrency patterns](../../04-concurrency/concurrency-patterns.md) cover the locking half.)

**Prompt:** Design an in-memory Least Recently Used (LRU) cache supporting $O(1)$ `get(key)` and `put(key, value)` operations with a fixed capacity. Both `get` on an existing key and `put` refresh that key as most recently used (MRU); inserting a new key when full evicts the least recently used (LRU) entry first.

### Clarifying Questions & Scope

- **Missing key behavior:** *"What should `get` return on a miss?"* Return `-1` (or `None`); misses do not alter recency order.
- **Update semantics:** *"If `put` updates an existing key, does it refresh recency?"* Yes—update the value and move the entry to the MRU front without increasing size.
- **Concurrency:** *"Single-threaded or thread-safe?"* Start single-threaded for $O(1)$ pointer mechanics, then add thread-safety (locking / sharding).
- **Capacity & types:** Fixed positive capacity at construction; `int` keys and values (generics/TTL in deep dive).

**In scope:** $O(1)$ `get` and `put`, fixed capacity enforcement, MRU/LRU ordering, thread-safe wrapper, TTL extension. **Out of scope:** Disk persistence, distributed consensus across nodes.

### The Core Naive Bug

Using only a `dict`/`HashMap` gives $O(1)$ lookup but $O(n)$ scan to find the oldest entry on eviction. Using only a singly linked list gives $O(1)$ head insert, but $O(n)$ lookup *and* $O(n)$ deletion (you cannot unlink an interior node without finding its `prev` pointer). Even with a doubly linked list + `HashMap`, forgetting to store `key` inside each `Node` breaks $O(1)$ eviction because when you pop `tail.prev`, you wouldn't know which key to delete from the `HashMap`.

## 2. First-Principles Mechanics

### Core Entities & Ownership

| Entity | Responsibility | Key Fields / Invariants |
|---|---|---|
| `Node` | Doubly linked list element | `key`, `value`, `prev`, `next` (stores `key` specifically for $O(1)$ map removal on eviction) |
| `DoublyLinkedList` | Maintains MRU (`head.next`) to LRU (`tail.prev`) order | Dummy sentinel `head` and `tail` eliminate all `None`/boundary branches during `add_to_front` and `remove` |
| `LRUCache` | Coordinates lookup + ordering in $O(1)$ | Owns `capacity: int`, `cache: Dict[int, Node]`, `list: DoublyLinkedList` |
| `ThreadSafeLRUCache` / `ShardedLRUCache` | Adds mutual exclusion around structural mutations | Owns `threading.Lock` (or $S$ independent shards keyed by `hash(key) % S`) |

### Patterns Justified vs. Rejected

- **Composite Data Structure (`HashMap` + `DoublyLinkedList`):** The core mechanism—`HashMap` locates any `Node` in $O(1)$, and the DLL unlinks/re-inserts that `Node` in $O(1)$ via `prev`/`next`.
- **Decorator / Wrapper (`ThreadSafeLRUCache`, `TTLLRUCache`):** Justified for layering thread-safety or expiry onto the core cache cleanly.
- **Strategy (Optional):** Justified *only* if runtime eviction policy must swap dynamically between LRU, LFU, and FIFO.
- **Factory / Observer (Rejected):** Only one node shape exists and no external subscribers react to evictions in the base prompt.

## 3. Worked Numerical / Trace Example

Trace `LRUCache(capacity=2)` across 5 operations:

| Step | Operation | Cache Dict Keys | DLL Order (`head <-> ... <-> tail`) | Return / Eviction |
|---|---|---|---|---|
| 0 | `LRUCache(2)` | `{}` | `head <-> tail` | — |
| 1 | `put(1, 1)` | `{1: N1}` | `head <-> N1(1,1) <-> tail` | Inserted at MRU |
| 2 | `put(2, 2)` | `{1: N1, 2: N2}` | `head <-> N2(2,2) <-> N1(1,1) <-> tail` | `N2` is MRU, `N1` is LRU |
| 3 | `get(1)` | `{1: N1, 2: N2}` | `head <-> N1(1,1) <-> N2(2,2) <-> tail` | Returns `1`; `N1` promoted to MRU |
| 4 | `put(3, 3)` | `{1: N1, 3: N3}` | `head <-> N3(3,3) <-> N1(1,1) <-> tail` | Size hit 3 > 2 $\rightarrow$ evicted `N2(2,2)` (LRU) |
| 5 | `get(2)` | `{1: N1, 3: N3}` | `head <-> N3(3,3) <-> N1(1,1) <-> tail` | Returns `-1` (miss) |

**Memory footprint note:** Each node holds `key`, `value`, `prev`, `next` plus object header (~56 bytes in CPython) plus a `dict` entry pointer (~200–300 bytes total per entry in CPython; ~64–96 bytes in JVM), which is why production caches cap byte size alongside item count.

## 4. Minimal Code / Config / Execution Pattern

```python
from __future__ import annotations

import random
import threading
import time
from typing import Dict, List, Optional, Set


class Node:
    __slots__ = ("key", "value", "prev", "next", "expires_at")

    def __init__(
        self,
        key: int = 0,
        value: int = 0,
        expires_at: Optional[float] = None,
    ) -> None:
        self.key = key
        self.value = value
        self.prev: Optional[Node] = None
        self.next: Optional[Node] = None
        self.expires_at = expires_at


class DoublyLinkedList:
    def __init__(self) -> None:
        # Dummy sentinels eliminate empty-list and single-node edge cases
        self.head = Node()
        self.tail = Node()
        self.head.next = self.tail
        self.tail.prev = self.head

    def add_to_front(self, node: Node) -> None:
        first = self.head.next
        assert first is not None
        node.prev = self.head
        node.next = first
        first.prev = node
        self.head.next = node

    def remove(self, node: Node) -> None:
        prev_node = node.prev
        next_node = node.next
        assert prev_node is not None and next_node is not None
        prev_node.next = next_node
        next_node.prev = prev_node
        node.prev = None
        node.next = None

    def remove_last(self) -> Node:
        lru = self.tail.prev
        if lru is None or lru is self.head:
            raise RuntimeError("Cannot evict from empty list")
        self.remove(lru)
        return lru


class LRUCache:
    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("Capacity must be positive")
        self.capacity = capacity
        self.cache: Dict[int, Node] = {}
        self.dll = DoublyLinkedList()

    def _move_to_front(self, node: Node) -> None:
        self.dll.remove(node)
        self.dll.add_to_front(node)

    def get(self, key: int) -> int:
        node = self.cache.get(key)
        if node is None:
            return -1
        if node.expires_at is not None and time.monotonic() > node.expires_at:
            self.dll.remove(node)
            del self.cache[key]
            return -1
        self._move_to_front(node)
        return node.value

    def put(self, key: int, value: int, ttl_seconds: Optional[float] = None) -> None:
        expires_at = (time.monotonic() + ttl_seconds) if ttl_seconds is not None else None
        node = self.cache.get(key)
        if node is not None:
            node.value = value
            node.expires_at = expires_at
            self._move_to_front(node)
            return
        if len(self.cache) >= self.capacity:
            evicted = self.dll.remove_last()
            del self.cache[evicted.key]
        fresh = Node(key, value, expires_at=expires_at)
        self.cache[key] = fresh
        self.dll.add_to_front(fresh)


class ThreadSafeLRUCache:
    def __init__(self, capacity: int) -> None:
        self._inner = LRUCache(capacity)
        self.lock = threading.Lock()

    def get(self, key: int) -> int:
        with self.lock:
            return self._inner.get(key)

    def put(self, key: int, value: int, ttl_seconds: Optional[float] = None) -> None:
        with self.lock:
            self._inner.put(key, value, ttl_seconds=ttl_seconds)

    def size(self) -> int:
        with self.lock:
            return len(self._inner.cache)


class ShardedLRUCache:
    """Reduces lock contention by factor of `shards` across independent LRU partitions."""

    def __init__(self, total_capacity: int, shards: int = 16) -> None:
        if shards <= 0 or total_capacity < shards:
            raise ValueError("Invalid shard configuration")
        per_shard = total_capacity // shards
        self._shards = [ThreadSafeLRUCache(per_shard) for _ in range(shards)]

    def _shard(self, key: int) -> ThreadSafeLRUCache:
        return self._shards[hash(key) % len(self._shards)]

    def get(self, key: int) -> int:
        return self._shard(key).get(key)

    def put(self, key: int, value: int) -> None:
        self._shard(key).put(key, value)


# --- Concurrency & Correctness Stress Test ---
def verify_lru() -> None:
    # 1. Sequential worked trace
    c = LRUCache(2)
    c.put(1, 1)
    c.put(2, 2)
    assert c.get(1) == 1
    c.put(3, 3)
    assert c.get(2) == -1
    assert c.get(3) == 3

    # 2. Concurrent capacity invariant (200 threads -> capacity 50)
    ts_cap = ThreadSafeLRUCache(50)
    errors: List[str] = []

    def writer(k: int) -> None:
        ts_cap.put(k, k * 10)
        if ts_cap.size() > 50:
            errors.append(f"Capacity exceeded: {ts_cap.size()}")

    threads = [threading.Thread(target=writer, args=(i,)) for i in range(200)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors and ts_cap.size() <= 50

    # 3. Structural integrity (no cycles, dict length == DLL length) under mixed load
    ts_mix = ThreadSafeLRUCache(20)

    def worker(seed: int) -> None:
        rng = random.Random(seed)
        for _ in range(200):
            k = rng.randint(0, 29)
            if rng.random() < 0.5:
                ts_mix.put(k, k)
            else:
                ts_mix.get(k)

    mix_threads = [threading.Thread(target=worker, args=(i,)) for i in range(16)]
    for t in mix_threads:
        t.start()
    for t in mix_threads:
        t.join()

    with ts_mix.lock:
        visited: Set[int] = set()
        curr = ts_mix._inner.dll.head.next
        count = 0
        while curr is not None and curr is not ts_mix._inner.dll.tail:
            assert curr.key not in visited, "Cycle detected in DLL"
            visited.add(curr.key)
            assert curr.key in ts_mix._inner.cache
            curr = curr.next
            count += 1
        assert count == len(ts_mix._inner.cache)

    print("LRU smoke & concurrency tests passed.")


if __name__ == "__main__":
    verify_lru()
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Missing `key` on `Node` | Cannot delete evicted tail from `HashMap` in $O(1)$ | Node only stored `value` | Store both `key` and `value` inside `Node` |
| `ReadWriteLock` used on `get()` | Torn DLL pointers and cycles under concurrent `get()` | `get()` mutates DLL links (`_move_to_front`), so it is **not** a pure read | Use an exclusive mutex, shard the cache (`ShardedLRUCache`), or batch recency promotions via a ring buffer (Caffeine style) |
| Updating existing key overflows capacity | Cache silently drops an item or exceeds capacity | Checking `len == capacity` *before* checking `key in cache` | Always handle the `key in cache` update path first, then evict only on net-new insertions |
| Sequential scan pollution | One analytics scan evicts the entire hot working set | Pure LRU promotes every one-hit key to MRU | Use **W-TinyLFU** / segmented LRU (probation + protected segments) or LFU where frequency matters |
| Lazy TTL leaks memory | Expired items sit in the middle/tail until accessed | Only checking `expires_at` inside `get()` | Pair lazy expiry with a periodic background sweeper scanning from `tail.prev` (or a timing wheel) |

**What breaks first in practice:** Lock contention on `get()` and cache stampedes on cold start. Because every cache *hit* mutates the doubly linked list, a single `ReentrantLock`/`threading.Lock` serializes 100% of reads across CPU cores; sharding into 16–64 partitions (or using probabilistic/batched promotion like Caffeine) eliminates the bottleneck. In distributed deployments, letting a full cluster flush hit the origin DB causes cascading failure—defend with single-flight request coalescing and a stale-while-revalidate fallback window.

## 6. Interview Angles

**[Easy] Why combine a HashMap with a Doubly Linked List instead of a Singly Linked List or `OrderedDict` alone?**
`HashMap` gives $O(1)$ key $\rightarrow$ `Node` lookup, while a doubly linked list gives $O(1)$ removal and front-insertion given a node reference because `node.prev` is directly reachable (a singly linked list needs $O(n)$ traversal to find `prev`). Sentinel `head`/`tail` nodes remove boundary `None` checks. (Python's `collections.OrderedDict` and Java's `LinkedHashMap(cap, 0.75f, true)` implement this exact HashMap + DLL internally, though interviews expect you to wire the pointers yourself.)
**Cross-questions to expect:** Why must `Node` store `key`? What happens when `capacity == 1`? How would you change it to LFU while keeping O(1)? (Map of frequency to doubly linked list, plus a `min_freq` pointer.)
**Trap:** Checking `len(cache) == capacity` and evicting *before* checking if `key` is already in `cache` during `put(key, new_val)`.

**[Medium] How do you make an LRU cache thread-safe without killing read throughput?**
A naive `ReadWriteLock` fails if `get()` acquires a shared read lock because `_move_to_front()` mutates `prev`/`next` pointers. Instead: (1) use a single mutex for low QPS; (2) **shard** the cache into $N$ independent `(Lock, LRUCache)` partitions by `hash(key) % N`; or (3) use a `ConcurrentHashMap` + concurrent ring buffer where reads append access events lock-free and a background/try-lock thread drains promotions (how Java's Caffeine achieves near-lock-free reads).
**Cross-questions to expect:** Compare LRU vs. LFU (when does each win, and how does LFU stay $O(1)$)? How do you add TTL?
**Trap:** Saying "`get()` only reads the value, so a read lock is safe."

**[Hard] Scale this to a distributed cache handling 1M ops/sec across 10 nodes, and survive a cold-start cluster restart without melting the database.**
Partition keys across the 10 nodes using consistent hashing so each node runs an independent local LRU—avoid a central coordinator for global LRU order (single point of failure). Within each node, Redis avoids global DLL pointer locks on large keyspaces via **approximate LRU** (sampling $K$ random keys and evicting the oldest access timestamp in $O(K)$). To survive a cold-start flush, pre-warm hot keys from a replica/snapshot before shifting traffic, enforce per-key **single-flight request coalescing** (1000 concurrent misses for `user:42` trigger 1 DB query, not 1000), and serve stale entries briefly under a stale-while-revalidate policy if the DB error rate spikes.
**Cross-questions to expect:** How does consistent hashing handle node loss? How do you size cache memory vs DB connection pool capacity during warm-up?
**Trap:** Trying to maintain a strict globally-ordered LRU linked list across 10 networked machines on every `get()`.

## 7. Takeaways & Connections

- **$O(1)$ invariant:** `HashMap<Key, Node>` + `DoublyLinkedList` with dummy `head`/`tail` sentinels; `Node` stores both `key` and `value`.
- **Concurrency truth:** `get()` mutates DLL links—never put it under a shared read lock; use sharding or batched promotion buffers for high QPS.
- **Production extensions:** Use monotonic clocks for TTL (`time.monotonic()`), pair lazy expiry with tail sweeping, and use consistent hashing + single-flight coalescing in distributed caches.
- Patterns & concurrency: [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md).
- Cache theory at system scale (write-through vs write-back, stampede, invalidation): see [Caching Layer](../../../02-building-blocks/02-performance/01-caching-layer.md), the HLD counterpart [Distributed Cache](../../../05-hld-problems/03-hard/distributed-cache.md), and the runnable [cache policies and stampede lab](../../../labs/03_cache_policies_and_stampede.py).
- Next & related problems: [Design a Concurrent LRU Cache](../04-advanced-niche/35-design-concurrent-lru-cache.md), [Design S3 Object Storage](../04-advanced-niche/26-design-s3-object-storage.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
