---
module: "02 — Data Structures"
topic: "Design a Data Structure (Composition & Lazy Deletion)"
subtopic: "Ops Budget Method, HashMap+DLL (LRU/LFU+TTL), Swap-With-Last, Lazy-Deletion Heaps, Prefix+Bisect, Ring Buffers & Sharded Locks"
prerequisites: ["02-hashing.md", "06-queue.md", "07-linked-list.md", "10-heap.md"]
difficulty: "advanced"
tags: ["design-ds", "l4-signature", "lru", "lfu", "lazy-deletion", "swap-with-last", "concurrency"]
status: "unread"
---
# Design a Data Structure (Composition & Lazy Deletion)

```mermaid
flowchart TB
    START["Design DS Prompt (Ops X, Y, Z in O(1)/O(log N))"] --> OPS["Step 1: Write Ops vs Target Complexity Table"]
    OPS --> GAP["Step 2: Spot Which Single DS Fails Each Op"]
    GAP --> COMP{"Step 3: Pick Composition Pattern"}

    COMP -->|"Lookup + Recency"| LRU["HashMap + Sentinel DLL (LRU / All O(1))"]
    COMP -->|"Lookup + Frequency + Tie-Break"| LFU["HashMap + Freq-Bucket DLL + min_freq (LFU + TTL)"]
    COMP -->|"Insert/Delete + Uniform Random"| RAND["Dynamic Array + Index Map (Swap-with-Last)"]
    COMP -->|"Stream Extremes + Value Corrections"| LAZY["Source-of-Truth Map + Heaps (Lazy Deletion)"]
    COMP -->|"Weighted Sample / Point-in-Time History"| BISECT["Prefix Sums / Version Lists + bisect_left"]
    COMP -->|"Sliding Window Counts at Scale"| RING["Deque -> Fixed Circular Ring Buffer"]

    LRU --> SYNC["Step 4: State Sync Invariant & Thread-Safety / Sharding Plan"]
    LFU --> SYNC
    RAND --> SYNC
    LAZY --> SYNC
    BISECT --> SYNC
    RING --> SYNC
```

## 1. The Problem & Intuition

At L3, most coding interviews hand you a single textbook algorithm on a fixed input. At **L4 / Amazon SDE-2**, the #1 signature gap shifts to **Design-a-Data-Structure** problems: *"Implement a class supporting operations X, Y, and Z, each in $O(1)$ or $O(\log N)$."*

These questions feel intimidating only if you try to memorize solutions problem by problem. In reality, they follow one universal law: **no single standard data structure satisfies conflicting operational guarantees simultaneously.**
- A **HashMap** gives $O(1)$ lookup by key, yet holds zero ordering (`LRU` eviction, `maximum()`) and cannot sample a uniformly random live element in $O(1)$.
- A **Dynamic Array** gives $O(1)$ uniform random access (`arr[rand_idx]`), yet pays $O(N)$ shifting to delete an arbitrary element from the middle.
- A **Binary Heap** maintains the extreme in $O(\log N)$, yet cannot locate or update an arbitrary past record (`timestamp`, `food` rating) in-place without scanning $O(N)$.

The universal solution is **Data Structure Composition**: pair **two (or three) structures where each covers the other's slow operation**, and enforce a strict **sync invariant** so every mutation leaves all structures consistent. Interviewers grade that spoken invariant and your mutation ordering—because these problems are miniature distributed-systems exercises testing state consistency, memory bounds, and concurrency bottlenecks.

---

## 2. First-Principles Mechanics & Composition Playbook

### The 4-Step Design Method (Run Before Coding)
1. **Draw the Ops & Complexity Budget Table:** List every public method and its exact latency/space bound (`O(1)` vs `O(log N)` vs amortized).
2. **Diagnose Single-DS Failures:** Show why a solo `dict`, `list`, or `heapq` violates at least one row.
3. **Compose to Cover Gaps:** Pair a **locator** (`dict`) with an **order/random/extreme structure** (`DLL`, `list`, `heapq`, `bisect`).
4. **State the Sync Invariant Out Loud:** One sentence explaining how every write updates all structures atomically (e.g., *"Every key exists in `kv` if and only if it sits in `buckets[freq]`"*).

### Composition Reference Table

| Pattern / Problem | Composed Structures | Key Trick / Sync Invariant | Complexity |
|---|---|---|---|
| **LRU Cache** | `HashMap` + Sentinel `DLL` | Map locates node in $O(1)$; DLL unlinks & inserts at MRU head in $O(1)$ | $O(1)$ get/put |
| **LFU Cache (+ TTL)** | `HashMap` + `freq -> DLL` buckets + `min_freq` (+ `min-heap` for TTL) | Touch moves node `f -> f+1`; if `buckets[min_freq]` empties, `min_freq += 1` | $O(1)$ get/put |
| **Insert / Delete / GetRandom** | `Dynamic Array` + `val -> idx` Map | Delete **swaps victim with `arr[-1]`**, updates `idx[last] = i`, then pops | $O(1)$ avg all ops |
| **Stock Price / Food Rating** | `Source-of-Truth Map` + `Min/Max Heaps` | **Lazy deletion**: push new versions; discard stale heap tops against map on read | $O(\log N)$ amortized |
| **Weighted Random / Snapshots** | `Prefix Sum` or `[(snap_id, val)]` + `bisect` | Partition $[1, \text{total}]$ by weights; store deltas per key instead of array clones | $O(\log N)$ query |
| **Hit Counter / Rate Limiter** | `Deque` $\to$ Fixed `Circular Buffer` | Under 10M RPS, ring buffer `(ts, count)` at `ts % W` caps RAM at $O(W)$ | $O(1)$ hit/query |

### Deep Dive on the Six Core Compositions

#### 1. HashMap + Doubly Linked List (`LRU Cache` & `All O(1)`)
In [Linked Lists](07-linked-list.md), we saw why a singly linked list fails LRU: finding a node via `HashMap` takes $O(1)$, but unlinking it requires its `prev` pointer. Adding `prev` and `next` plus sentinel `head`/`tail` makes unlink + promote unconditional $O(1)$. Extending this to **All O(1) (`inc`/`dec`/`getMaxKey`/`getMinKey`)** simply stores **count buckets** (`_Bucket(cnt, keys_set)`) in a sorted DLL—since counts change by $\pm 1$, a key always moves to an *adjacent* bucket node (`cur.next` or `cur.prev`), keeping `head.next` = min and `tail.prev` = max in $O(1)$.

#### 2. HashMap + Frequency-Bucket DLL (`LFU Cache` + TTL Extension)
LFU evicts the **least frequently used** key, breaking ties by **least recently used**. Replacing a single DLL with one DLL per frequency (`buckets[f]`) plus a `min_freq` integer keeps every operation $O(1)$—**without scanning** for the next minimum frequency! Why?
- On `get(k)` or existing `put(k, v)`, `k`'s frequency goes from `f` to **`f + 1`**. If `buckets[f]` becomes empty *and* `f == min_freq`, the new minimum frequency can only be **`f + 1`**!
- On inserting a brand-new key (after evicting the LRU tail of `buckets[min_freq]` if full), its initial frequency is `1`, so **`min_freq` resets unconditionally to `1`**.

**Senior LFU + TTL Extension:** Adding per-key expiration (`TTL`) stacks a third requirement: expired keys must vanish even if high-frequency. Pair LFU with an **expiry min-heap `(expire_ts, key)`** (or a single FIFO queue if all entries share a constant TTL). On `get`/`put`, lazily purge expired keys at the heap top first (or verify `now < entry.expire_ts` on direct read) and explain the tradeoff vs a background sweeper thread (lazy avoids background lock contention but holds dead bytes until touched; active sweeping caps memory via periodic sampled eviction like Redis).

#### 3. Dynamic Array + Index Map (`Swap-with-Last` Trick)
`HashSet` gives $O(1)$ insert/delete but lacks uniform $O(1)$ `getRandom()`. `list` gives $O(1)$ `random.choice` (`arr[randint(0, len-1)]`) but $O(N)$ mid-deletion. Since set order does not matter, deleting `val` at index `i` simply overwrites `arr[i]` with `last = arr[-1]`, sets **`idx[last] = i` BEFORE `del idx[val]`**, and pops `arr.pop()`. *(For duplicate-allowing LC 381, change `idx` to `dict[val, set[int]]` and pick `next(iter(idx[val]))`.)*

#### 4. Source-of-Truth Map + Heaps with Lazy Deletion (`Stock Price` / `Food Ratings`)
When timestamps arrive out of order or past prices/ratings get corrected (*Stock Price Fluctuation*, *Food Rating System*), Python's `heapq` cannot update historical entries inside the heap array in $O(\log N)$. Keep `truth[key] = current_val` as the single source of truth, push `(new_val, key)` onto the heap on every update, and on `maximum()` / `minimum()`, pop stale tops while `heap[0]` disagrees with `truth[key]`. Each stale tuple is popped at most once, giving $O(\log N)$ amortized cost—and periodic compaction (`rebuild heap if len(heap) > 2 * len(truth)`) prevents unbounded memory bloat on heavy overwrites.

#### 5. Prefix Sums / Versioned History + `bisect_left`
- **Random Pick with Weight:** Convert weights `[w_0, w_1, ...]` into cumulative sums `prefix`, draw uniform `target = randint(1, prefix[-1])`, and return `bisect_left(prefix, target)`. Each index `i` owns an integer interval of exact length $w_i$! *(If weights mutate dynamically, upgrade `prefix` to a Fenwick / Binary Indexed Tree in $O(\log N)$ per update/query.)*
- **Snapshot Array:** Never copy the whole array on `snap()` ($O(N \cdot S)$ memory explosion!). Give each index its own sparse write log `[(snap_id, val)]` appended only on writes, and answer `get(index, snap_id)` via `bisect_right` in $O(\log(\text{writes to index}))$.

#### 6. Deque vs Circular Buffer (`Hit Counter` & `Rate Limiter`)
A timestamp `deque` popping `q[0] <= t - 300` works in $O(1)$ amortized time—until traffic jumps to $10^6$ hits per second, causing the deque to explode to $3 \times 10^8$ entries in RAM! The signature L4 follow-up collapses space to **$O(W) = O(300)$** with a **fixed circular buffer** of `[timestamp, count]` buckets indexed by `t % 300`: if `times[idx] != t`, reset `times[idx] = t, hits[idx] = 0`; `getHits(t)` sums all 300 slots whose `t - times[idx] < 300`. At distributed scale across hosts, upgrade from an exact sliding-window log to an approximate **Sliding Window Counter** (`prev_bucket * overlap_pct + curr_bucket`) or atomic Redis Lua scripts.

### Senior Concurrency, Sharding & Scale (`Mutex` vs `Sharded Locks`)
On any stateful DS question (`LRU`, `LFU`, `HitCounter`, `UndergroundSystem`), senior interviews probe concurrency (verbal discussion—not full lock-free C++ implementation):
- **Why a single global mutex breaks LRU:** Even though `get(key)` looks read-only logically, in an LRU/LFU cache **every `get` mutates the DLL pointers!** A coarse `threading.Lock()` (or even a `RWLock`, since `get` still needs a write lock!) serializes 100% of traffic onto one CPU core.
- **Lock Striping (Sharded Locks):** Partition keys via `shard_id = hash(key) % K` across $K$ independent sub-caches (each owning its own `Lock`, `HashMap`, `DLL`, and `capacity // K` quota). Contention drops $K\times$, every operation acquires **exactly one lock** (making deadlocks impossible!), and capacity eviction stays local per shard (trading strict global LRU accuracy for $K\times$ throughput).
- **Derived State vs Source of Truth:** In production systems, heaps, caches, and `[sum, count]` aggregates are **derived state** that can be rebuilt from a durable append-only event log or snapshot.

---

## 3. Worked Step-by-Step Trace

### Part A: LFU Cache (`capacity = 2`) Mutation Trace
Track `kv` (`key -> [val, freq]`), `buckets` (`freq -> ordered keys [LRU ... MRU]`), and `min_freq`:

| Op | Action & Invariant Check | `kv` State | `buckets` State | `min_freq` | Return |
|---|---|---|---|---|---|
| `put(1, 10)` | New key; insert at freq `1`, reset `min_freq = 1` | `{1: [10, 1]}` | `{1: [1]}` | `1` | `—` |
| `put(2, 20)` | New key; append to `buckets[1]` (MRU side) | `{1: [10, 1], 2: [20, 1]}` | `{1: [1, 2]}` | `1` | `—` |
| `get(1)` | Move `1` from `buckets[1]` to `buckets[2]`; `buckets[1]` still non-empty (`[2]`) | `{1: [10, 2], 2: [20, 1]}` | `{1: [2], 2: [1]}` | `1` | `10` |
| `put(3, 30)` | Full! Evict LRU of `buckets[min_freq=1]` (`2`); insert `3` at `1`; `min_freq=1` | `{1: [10, 2], 3: [30, 1]}` | `{1: [3], 2: [1]}` | `1` | `—` |
| `get(3)` | Move `3` from `1 -> 2`; `buckets[1]` is now **empty** and `min_freq==1` $\implies$ `min_freq += 1` | `{1: [10, 2], 3: [30, 2]}` | `{2: [1, 3]}` | **`2`** | `30` |
| `put(4, 40)` | Full! Evict LRU of `buckets[min_freq=2]` (`1`, touched before `3`); insert `4` at `1` | `{3: [30, 2], 4: [40, 1]}` | `{1: [4], 2: [3]}` | **`1`** | `—` |

Notice how `min_freq` never scans: it only advances `+1` when the current `min_freq` bucket empties (Step 5), and resets to `1` on new insertions (Step 6).

### Part B: `RandomizedSet` Swap-with-Last Edge Trace (`arr = [10, 20]`, `idx = {10: 0, 20: 1}`)
Suppose we call `remove(20)` (removing the **last** element itself):
1. Look up `i = idx[20] = 1`, `last = arr[-1] = 20`.
2. Write `arr[1] = 20` (no-op).
3. Update `idx[20] = 1` **BEFORE** deleting `idx[20]`!
4. `arr.pop()` $\to$ `[10]`, `del idx[20]` $\to$ `idx = {10: 0}`.
*(If step 3 ran after step 4—deleting `idx[val]` first and then setting `idx[last] = i`—you would resurrect `20` as a ghost entry inside `idx`!)*

---

## 4. Minimal Code Pattern

```python
import bisect
import heapq
import random
from collections import OrderedDict, defaultdict
from itertools import accumulate


class RandomizedSet:
    def __init__(self):
        self.arr: list[int] = []
        self.idx: dict[int, int] = {}

    def insert(self, val: int) -> bool:
        if val in self.idx:
            return False
        self.idx[val] = len(self.arr)
        self.arr.append(val)
        return True

    def remove(self, val: int) -> bool:
        if val not in self.idx:
            return False
        i, last = self.idx[val], self.arr[-1]
        self.arr[i] = last
        self.idx[last] = i   # Must run BEFORE del self.idx[val]
        self.arr.pop()
        del self.idx[val]
        return True

    def get_random(self) -> int:
        return random.choice(self.arr)


class LFUCache:
    def __init__(self, capacity: int):
        self.cap = capacity
        self.kv: dict[int, tuple[int, int]] = {}  # key -> (val, freq)
        self.buckets: dict[int, OrderedDict[int, None]] = defaultdict(OrderedDict)
        self.min_freq = 0

    def _touch(self, key: int) -> None:
        val, freq = self.kv[key]
        del self.buckets[freq][key]
        if not self.buckets[freq]:
            del self.buckets[freq]
            if self.min_freq == freq:
                self.min_freq = freq + 1
        self.kv[key] = (val, freq + 1)
        self.buckets[freq + 1][key] = None

    def get(self, key: int) -> int:
        if key not in self.kv:
            return -1
        self._touch(key)
        return self.kv[key][0]

    def put(self, key: int, value: int) -> None:
        if self.cap <= 0:
            return
        if key in self.kv:
            self._touch(key)
            self.kv[key] = (value, self.kv[key][1])
            return
        if len(self.kv) == self.cap:
            evict_key, _ = self.buckets[self.min_freq].popitem(last=False)
            if not self.buckets[self.min_freq]:
                del self.buckets[self.min_freq]
            del self.kv[evict_key]
        self.kv[key] = (value, 1)
        self.buckets[1][key] = None
        self.min_freq = 1


class StockPrice:
    def __init__(self):
        self.prices: dict[int, int] = {}
        self.latest_ts = 0
        self.max_h: list[tuple[int, int]] = []
        self.min_h: list[tuple[int, int]] = []

    def update(self, timestamp: int, price: int) -> None:
        self.prices[timestamp] = price
        if timestamp > self.latest_ts:
            self.latest_ts = timestamp
        heapq.heappush(self.max_h, (-price, timestamp))
        heapq.heappush(self.min_h, (price, timestamp))

    def current(self) -> int:
        return self.prices[self.latest_ts]

    def maximum(self) -> int:
        while -self.max_h[0][0] != self.prices[self.max_h[0][1]]:
            heapq.heappop(self.max_h)
        return -self.max_h[0][0]

    def minimum(self) -> int:
        while self.min_h[0][0] != self.prices[self.min_h[0][1]]:
            heapq.heappop(self.min_h)
        return self.min_h[0][0]


class WeightedPicker:
    def __init__(self, weights: list[int]):
        self.prefix = list(accumulate(weights))
        self.total = self.prefix[-1]

    def pick_index(self) -> int:
        target = random.randint(1, self.total)
        return bisect.bisect_left(self.prefix, target)


class HitCounterRingBuffer:
    def __init__(self, window_sec: int = 300):
        self.w = window_sec
        self.times = [0] * window_sec
        self.counts = [0] * window_sec

    def hit(self, timestamp: int) -> None:
        idx = timestamp % self.w
        if self.times[idx] != timestamp:
            self.times[idx] = timestamp
            self.counts[idx] = 1
        else:
            self.counts[idx] += 1

    def get_hits(self, timestamp: int) -> int:
        return sum(
            self.counts[i]
            for i in range(self.w)
            if 0 <= timestamp - self.times[i] < self.w
        )
```

For 18+ additional design problems (`Snapshot Array`, `Underground System`, `All O(1)`, `Food Ratings`, `Nested Iterator`, `Tic-Tac-Toe`, `Skiplist`) and runnable drills, see [Design Practice](../04-practice/data-structures/12-design.md), [Lab 02: Stacks, Deques, Linked Lists & LRU](../labs/02_stack_deque_linkedlist_lru.py), and [Concurrent LRU Cache LLD](../java/lld/problems/p35_concurrent_lru_cache/README.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Ghost key on swap-with-last** | `getRandom` crashes or returns already-deleted value | Executed `del idx[val]` *before* `idx[last] = i` when `val == last` | Always write `idx[last] = i` before `del idx[val]` |
| **LFU `capacity == 0` crash** | `KeyError: 0` on `popitem` during first `put` | Forgot `if self.cap <= 0: return` before eviction check | Guard `self.cap <= 0` at top of `put` |
| **LFU forgetting `min_freq = 1`** | Evicts wrong bucket on future `put` | Forgot every newly inserted key resets `min_freq = 1` | Always set `self.min_freq = 1` after fresh insertion |
| **Stale heap memory explosion** | RAM grows to $O(U)$ over $U$ overwrites of 1 key | Lazy deletion never compacts buried stale entries | Rebuild heap from `truth.items()` whenever `len(heap) > 2 * len(truth)` |
| **Weighted pick off-by-one** | Index `0` sampled slightly too often (or crashes on `0`) | Drew `randint(0, total)` instead of `randint(1, total)` with `bisect_left` | Use `randint(1, total)` with `bisect_left` (or `randint(0, total - 1)` with `bisect_right`) |
| **Unbounded HitCounter deque** | OOM when traffic hits $10^6$ req/sec | Kept every single `(ts,)` entry inside `deque` | Upgrade to fixed $W$-slot circular ring buffer `ts % W` |
| **Global lock on Concurrent LRU** | Throughput flatlines across 16 CPU cores | `get()` mutates DLL under one shared mutex | Shard keyspace across $K$ independent lock-striped segments |

**What breaks first in interviews:** Jumping straight into code before writing the **Ops Budget Table**, and failing to explain **why** a single structure fails—for instance, in `Stock Price Fluctuation`, failing to narrate why `SortedList` gives worst-case $O(\log N)$ true removal whereas lazy-deletion heaps are portable across Python's standard library at the cost of stale heap memory until popped.

---

## 6. Interview Angles

### Q1 (Easy): How does `RandomizedSet` achieve $O(1)$ average time for `insert`, `remove`, and `getRandom`, and how do you extend it if duplicates are allowed?
**Answer:** A hash map alone supports $O(1)$ `insert` and `remove` but cannot generate a uniform random element in $O(1)$, while a dynamic array supports $O(1)$ `random.choice` via direct indexing (`arr[rand(0, n-1)]`) but pays $O(N)$ to shift elements on mid-array deletion. Pairing `arr: list` with `idx: dict[val, int]` bridges both: on `remove(val)`, copy the tail element `last = arr[-1]` into `arr[i]`, update `idx[last] = i` **before** deleting `idx[val]`, and pop `arr.pop()` in $O(1)$. To support duplicates (`RandomizedCollection`), map `val -> set[int]` of all indices where `val` resides, pop any index from `idx[val]`, swap with `arr[-1]`, and update `last`'s index set accordingly.

**Cross-questions to expect:**
- *What happens if you delete the last element in the array (`i == len(arr) - 1`)?* -> `val == last`; updating `idx[last] = i` before `del idx[val]` cleanly deletes the key with zero ghost state.
- *Why does `getRandom` stay strictly uniform?* -> Every live element occupies exactly one dense index in `[0, len(arr) - 1]` with zero gaps or tombstones.

**Trap:** Swapping blindly and forgetting to remove the old `len(arr) - 1` index from `idx[last]`'s set in the duplicate-allowing variant when `last` already occupies `arr[-1]`.

### Q2 (Medium): Explain Lazy Deletion in `Stock Price Fluctuation` and `Design a Food Rating System`. What breaks under millions of price updates, and how do you scale `Hit Counter` for 10M RPS?
**Answer:** Because `heapq` cannot delete arbitrary interior elements in $O(\log N)$, we keep a source-of-truth map (`prices[ts] = p`) and push `(p, ts)` onto min/max heaps on every update. On `maximum()` or `minimum()`, we pop and discard any heap top whose price disagrees with `prices[ts]`; each stale record pops at most once, yielding amortized $O(\log N)$ per operation. Under millions of overwrites on the same timestamps, stale tuples bloat memory—fixed by rebuilding the heaps from `prices.items()` in $O(N)$ whenever `len(heap) > 2 * len(prices)`. Similarly, for `Hit Counter`, a raw timestamp deque crashes under 10M RPS (`3e9` items in 300s); replacing it with a **300-slot circular ring buffer** (`times[t % 300]`, `counts[t % 300]`) caps memory at $O(300)$ regardless of QPS!

**Cross-questions to expect:**
- *In `Stock Price`, what if a timestamp gets corrected from `100` to `120` and later back to `100`?* -> An older `(100, ts)` tuple still sitting in the heap temporarily looks "valid" again against `prices[ts] == 100`—which is harmless because it represents the exact live value!
- *What if `Hit Counter` timestamps arrive slightly out of order or across multiple app servers?* -> The ring buffer still works per `(ts % 300)` as long as skew $< 300\text{s}$ and concurrent updates use atomic increments; across hosts, aggregate via Redis or approximate Count-Min Sketch.

**Trap:** Calling `max_h[0]` directly inside `StockPrice.maximum()` without checking `while -max_h[0][0] != prices[max_h[0][1]]` returns a stale historical peak!

### Q3 (Hard): Walk through all $O(1)$ invariants of an LFU Cache, extend it to support per-key TTL expiration, and explain how to make LRU/LFU thread-safe under high read concurrency.
**Answer:** LFU tracks `kv[key] = (val, freq)`, `buckets[freq]` (an `OrderedDict` or sentinel DLL keeping keys at frequency `freq` in LRU order), and `min_freq`. Every access increments `freq` by `+1`; if `buckets[freq]` becomes empty *and* `freq == min_freq`, `min_freq` increments strictly to `freq + 1` (never scanning!), while any fresh insertion resets `min_freq = 1` after evicting the LRU entry of `buckets[min_freq]`. To add **TTL expiration**, attach `expire_at = now + ttl` to each node and pair a min-heap `(expire_at, key)` (or a FIFO queue if TTL is fixed): lazily evict expired heap tops on `get`/`put` (bounded overhead per call) vs a background sweeper (better memory reclamation at the cost of lock contention). For **thread safety**, avoid a single global lock because *every* `get()` mutates DLL links and serializes threads; instead **shard the keyspace across $K$ stripes (`hash(key) % K`)**, giving each shard its own `Lock` and `cap // K` budget for lock-free inter-shard scaling and zero deadlocks.

**Cross-questions to expect:**
- *Could you implement `LFUCache` without `OrderedDict` in C++/Java?* -> Yes: build a custom `DLL` class (`head`/`tail` sentinels + `size` counter) for each frequency bucket in `dict[int, DLL]`, keeping `get`/`put` strictly $O(1)$ without language-specific ordered maps.
- *Why does sharded capacity slightly diverge from strict global LRU/LFU?* -> Hot keys skewed into one shard evict earlier inside that shard while another shard stays under-utilized; mitigate with uniform hashing and enough shards ($K = 16\text{–}64$).

**Trap:** Using a Read-Write Lock (`RWLock`) on an LRU/LFU cache thinking `get()` only needs a shared read lock—`get()` modifies DLL recency pointers, so taking a read lock creates a **data race** that corrupts `prev`/`next` links!

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Always start a Design-DS round with the **Ops vs Target Complexity table**, pick two structures covering each other's bottleneck, and state the **sync invariant** out loud.
  - Internalize the 5 core tricks: **DLL+Map** (LRU / All O(1)), **Freq-Bucket DLL + `min_freq`** (LFU), **Swap-with-Last** (`RandomizedSet`), **Lazy-Deletion Heap + Compaction** (`Stock Price` / `Food Ratings`), and **Ring Buffer / `bisect`** (`Hit Counter` / `Weighted Pick`).
  - At L4/Senior, always close with **memory bounds** (compaction, ring buffers), **derived vs durable state**, and **sharded locks** over coarse mutexes.
- **Next & Related Topics:**
  - Underlying DLL & HashMap pointers: [Linked Lists & Pointer Manipulation](07-linked-list.md) · [Hashing & Canonical Keys](02-hashing.md)
  - Lazy-deletion heap internals: [Heaps & Priority Queues](10-heap.md)
  - 18+ worked Design-DS problems & Senior Follow-Up Chain: [Design Practice](../04-practice/data-structures/12-design.md) · [Ladder 12](../05-review/02-ladders.md#ladder-12--design-a-data-structure-l4-signature) · [Concurrency Discussion](../05-review/03-interview-judgment.md#5-concurrency-discussion-talk-only--never-implement) · [L4 / SDE-2 Delta](../00-start-here/03-l4-sde2-delta.md)
  - Code labs & Java Concurrent LRU LLD: [Lab 02: Stacks, Deques, Linked Lists & LRU](../labs/02_stack_deque_linkedlist_lru.py) · [Concurrent LRU Cache LLD](../java/lld/problems/p35_concurrent_lru_cache/README.md)
