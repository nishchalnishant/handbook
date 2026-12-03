---
module: "02 — Data Structures"
topic: "Queues, Deques & Monotonic Queue"
subtopic: "FIFO Invariant, collections.deque vs list.pop(0), Circular Ring Buffers, Two-Stack Queue, BFS / Multi-Source BFS, and Monotonic Deque"
prerequisites: ["01-array.md", "05-stack.md"]
difficulty: "intermediate"
tags: ["queue", "deque", "fifo", "monotonic-deque", "circular-buffer", "bfs", "multi-source-bfs", "sliding-window-maximum"]
status: "unread"
---
# Queues, Deques & Monotonic Queue

```mermaid
flowchart TD
    IN["Queue / Ordering Problem"] --> Q1{"What Access Pattern Is Needed?"}
    Q1 -->|"Unweighted Shortest Path / Level Order"| BFS["Plain FIFO Queue: collections.deque"]
    Q1 -->|"Simultaneous Spread / Nearest Source"| MBFS["Multi-Source BFS (Seed All Sources at t=0)"]
    Q1 -->|"Sliding Window Max / Min in O(N)"| MDQ["Monotonic Deque (Store Indices, Pop Both Ends)"]
    Q1 -->|"Fixed-Capacity Streaming Buffer"| RING["Circular Ring Buffer (front, size, cap)"]
    Q1 -->|"Implement Queue Using Stacks"| TWO["Two-Stack Queue (Lazy Transfer, Amortized O(1))"]
    Q1 -->|"Priority Order Instead of Arrival Time"| HEAP["Heap / Priority Queue (10-heap.md)"]
```

## 1. The Problem & Intuition

Whenever items must be processed in strict arrival order—handling network packets fairly, tracking a moving time window, or exploring an unweighted graph by breadth-first distance—you need **FIFO** (*First In, First Out*): oldest item out first at the front, newest item added at the rear.

In Python, using a plain `list` with `q.pop(0)` to simulate a queue is a silent performance trap: because a `list` is contiguous in memory, popping index `0` shifts all $N - 1$ remaining elements one slot left ($O(N)$ per dequeue, turning an $O(N)$ BFS into $O(N^2)$ TLE!). **`collections.deque` eliminates that shift** by chaining fixed-size 64-element memory blocks in a doubly linked list, giving true $O(1)$ `append`, `appendleft`, `pop`, and `popleft`—with one tradeoff: middle random indexing `dq[k]` drops to $O(N)$ block traversal, and `queue.Queue` adds mutex lock overhead meant for multi-threaded producers/consumers rather than single-threaded algorithms.

---

## 2. First-Principles Mechanics & Invariants

### Choosing the Right Queue Representation

| Representation | Enqueue / Dequeue | Random Index | Memory / Best Fit |
| :--- | :--- | :--- | :--- |
| **`collections.deque`** | $O(1)$ / $O(1)$ (both ends) | $O(N)$ | Dynamic BFS, level order, monotonic deque |
| **Circular Ring Buffer** | $O(1)$ / $O(1)$ (zero allocs) | $O(1)$ | Fixed capacity `cap`, bounded streaming, OS `kfifo` |
| **Two-Stack Queue** | $O(1)$ push / Amortized $O(1)$ pop | None | Classic design interview ("queue using stacks") |
| **`heapq` (Priority Queue)** | $O(\log N)$ / $O(\log N)$ | $O(1)$ peek min | Priority scheduling, Dijkstra weighted shortest path |
| **`list.pop(0)` (Anti-pattern)** | $O(1)$ / **$O(N)$** | $O(1)$ | Never use as a queue |

For a **Circular Queue (Ring Buffer)** over a fixed array of capacity `cap`, prefer tracking `(front, size, cap)` and computing `rear = (front + size) % cap` over the classic "wasted slot" trick (`(rear + 1) % cap == front`), which wastes an element and breeds off-by-one confusion between full and empty states. In high-performance systems (like Linux kernel `kfifo`), choosing a power-of-two capacity replaces slow `%` division with bitwise masking: `(front + size) & (cap - 1)`.

For a **Two-Stack Queue**, route all pushes to `_push` and pop/peek from `_pop`, pouring `_push` into `_pop` lazily **only when `_pop` is completely empty**. Because each element moves from `_push` to `_pop` at most once (max 2 pushes + 2 pops), every sequence of $N$ operations takes $O(N)$ total—$O(1)$ amortized per operation. (Contrast **Stack using Queues**, where rotating all $N - 1$ items behind the newly enqueued item makes `push` $O(N)$ and `pop`/`top` $O(1)$.)

### BFS, Multi-Source BFS & State Expansion

BFS guarantees unweighted shortest paths because FIFO ensures every distance-$d$ node dequeues before any distance-$(d + 1)$ node touches the front. Three invariants keep BFS bug-free:
1. **Mark visited before enqueue, never after dequeue** (preventing duplicate frontier pushes).
2. **Snapshot `level_size = len(queue)`** at the top of each `while` iteration for clean level-order outputs or minute/step counting without pushing `None` sentinels.
3. **Multi-Source BFS:** enqueue **all** sources at distance `0` upfront so every cell discovers its nearest source in a single $O(V + E)$ traversal rather than $O(S \cdot (V + E))$ per-source runs (`Rotting Oranges`, `01 Matrix`, `Walls and Gates`). For dense bidirectional searches (`Word Ladder`, `Open the Lock`), expanding alternately from the smaller frontier halves search depth exponentially. For bounded-stop or resource-constrained searches (`Cheapest Flights Within K Stops`, `Obstacles Elimination`), expand graph state to `(node, stops)` / `(r, c, k_left)`.

### Monotonic Deque: Sliding Window Extremes & Negative Prefix Sums

A **Monotonic Deque** solves **Sliding Window Maximum** in $O(N)$ total time (beating an $O(N \log K)$ heap or $O(N \cdot K)$ scan) by storing **indices** in strictly decreasing value order so `dq[0]` is always the current window maximum:
1. **Front expiry:** while `dq and dq[0] <= i - k: dq.popleft()` (evict indices outside `[i - k + 1, i]`).
2. **Back dominance:** while `dq and nums[dq[-1]] <= nums[i]: dq.pop()` (any older element smaller than or equal to `nums[i]` expires *sooner* than `i` and can never win a future window!).
3. **Append `i`** and record `nums[dq[0]]` once `i >= k - 1`.

**Why indices instead of values?** If you store values (`[3, 3]` or `[5, 1, 5]`), you lose track of *which* copy fell out of the window at `i - k`. Storing indices handles duplicates unambiguously (`dq[0] <= i - k`).

This exact structure also unlocks **Shortest Subarray with Sum at Least K** when negative numbers break two-pointer sliding windows: compute prefix sums $P[0..n]$ and maintain a **monotonically increasing deque** of prefix indices. Whenever `P[i] - P[dq[0]] >= k`, record `i - dq[0]` and **popleft** `dq[0]` (any later `j > i` paired with `dq[0]` would be strictly longer anyway!); then pop from the back while `P[dq[-1]] >= P[i]` because a later, smaller prefix is strictly superior for every future index.

---

## 3. Worked Step-by-Step Trace

### Trace A: `sliding_window_maximum` on `nums = [1, 3, -1, -3, 5, 3, 6, 7]`, `k = 3`

| `i` | `x` | Front Pop (`<= i-3`) | Back Pops (`nums[back] <= x`) | Deque After (`idx(val)`) | Output Emitted (`i >= 2`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `0` | `1` | — | — | `[0(1)]` | — |
| `1` | `3` | — | Pop `0(1)` (`1 <= 3`) | `[1(3)]` | — |
| `2` | `-1` | — | — | `[1(3), 2(-1)]` | **`3`** |
| `3` | `-3` | — | — | `[1(3), 2(-1), 3(-3)]` | **`3`** |
| `4` | `5` | Pop `1(3)` (`1 <= 4-3=1`) | Pop `3(-3)`, pop `2(-1)` | `[4(5)]` | **`5`** |
| `5` | `3` | — | — | `[4(5), 5(3)]` | **`5`** |
| `6` | `6` | — | Pop `5(3)`, pop `4(5)` | `[6(6)]` | **`6`** |
| `7` | `7` | — | Pop `6(6)` | `[7(7)]` | **`7`** |

Result: `[3, 3, 5, 5, 6, 7]`. Each of the `8` indices enters once and leaves once.

### Trace B: Two-Stack Queue (`MyQueue`) Lazy Refill

Sequence: `push(1), push(2), peek(), push(3), pop(), pop(), pop()`:

| Operation | `_push` Before | `_pop` Before | Refill Triggered? | `_push` After | `_pop` After | Return |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `push(1)` | `[]` | `[]` | No | `[1]` | `[]` | `None` |
| `push(2)` | `[1]` | `[]` | No | `[1, 2]` | `[]` | `None` |
| `peek()` | `[1, 2]` | `[]` | **Yes** (pour `[2, 1]`) | `[]` | `[2, 1]` | **`1`** |
| `push(3)` | `[]` | `[2, 1]` | No | `[3]` | `[2, 1]` | `None` |
| `pop()` | `[3]` | `[2, 1]` | No (`_pop` non-empty!) | `[3]` | `[2]` | **`1`** |
| `pop()` | `[3]` | `[2]` | No | `[3]` | `[]` | **`2`** |
| `pop()` | `[3]` | `[]` | **Yes** (pour `[3]`) | `[]` | `[]` | **`3`** |

Notice `push(3)` stays in `_push` until `_pop` drains completely—preserving exact FIFO `[1, 2, 3]` order without touching `_pop`.

---

## 4. Minimal Code Pattern

```python
from collections import deque


def bfs_level_order(adj: dict[int, list[int]], start: int) -> list[list[int]]:
    visited = {start}
    q: deque[int] = deque([start])
    levels: list[list[int]] = []
    while q:
        level: list[int] = []
        for _ in range(len(q)):  # snapshot current layer width
            u = q.popleft()
            level.append(u)
            for v in adj.get(u, ()):
                if v not in visited:
                    visited.add(v)  # mark BEFORE enqueue
                    q.append(v)
        levels.append(level)
    return levels


def sliding_window_maximum(nums: list[int], k: int) -> list[int]:
    if not nums or k <= 0:
        return []
    dq: deque[int] = deque()  # decreasing values; stores indices
    res: list[int] = []
    for i, x in enumerate(nums):
        while dq and dq[0] <= i - k:
            dq.popleft()
        while dq and nums[dq[-1]] <= x:
            dq.pop()
        dq.append(i)
        if i >= k - 1:
            res.append(nums[dq[0]])
    return res


class MonotonicQueue:
    """OOP decreasing helper tracking active window maxima."""

    def __init__(self) -> None:
        self._dq: deque[int] = deque()

    def push(self, val: int) -> None:
        while self._dq and self._dq[-1] < val:  # keep duplicates so pop(val) stays exact
            self._dq.pop()
        self._dq.append(val)

    def pop(self, val: int) -> None:
        if self._dq and self._dq[0] == val:
            self._dq.popleft()

    def get_max(self) -> int | None:
        return self._dq[0] if self._dq else None


def shortest_subarray_at_least_k(nums: list[int], k: int) -> int:
    n = len(nums)
    pref = [0] * (n + 1)
    for i, x in enumerate(nums):
        pref[i + 1] = pref[i] + x

    dq: deque[int] = deque()  # increasing prefix sums; stores indices
    best = n + 1
    for i, cur_sum in enumerate(pref):
        while dq and cur_sum - pref[dq[0]] >= k:
            best = min(best, i - dq.popleft())
        while dq and pref[dq[-1]] >= cur_sum:
            dq.pop()
        dq.append(i)
    return best if best <= n else -1


class MyQueue:
    def __init__(self) -> None:
        self._push: list[int] = []
        self._pop: list[int] = []

    def push(self, x: int) -> None:
        self._push.append(x)

    def _refill(self) -> None:
        if not self._pop:
            while self._push:
                self._pop.append(self._push.pop())

    def pop(self) -> int:
        self._refill()
        return self._pop.pop()

    def peek(self) -> int:
        self._refill()
        return self._pop[-1]

    def empty(self) -> bool:
        return not self._push and not self._pop


class CircularQueue:
    def __init__(self, k: int) -> None:
        if k <= 0:
            raise ValueError("capacity must be positive")
        self._data = [0] * k
        self._front = 0
        self._size = 0
        self._cap = k

    def enqueue(self, value: int) -> bool:
        if self._size == self._cap:
            return False
        rear = (self._front + self._size) % self._cap
        self._data[rear] = value
        self._size += 1
        return True

    def dequeue(self) -> bool:
        if self._size == 0:
            return False
        self._front = (self._front + 1) % self._cap
        self._size -= 1
        return True

    def front(self) -> int:
        return -1 if self._size == 0 else self._data[self._front]

    def rear(self) -> int:
        if self._size == 0:
            return -1
        return self._data[(self._front + self._size - 1) % self._cap]

    def is_empty(self) -> bool:
        return self._size == 0

    def is_full(self) -> bool:
        return self._size == self._cap
```

Practice these patterns on worked BFS and monotonic-deque problems in [Queue Practice Walkthroughs](../04-practice/data-structures/06-queue.md), run [Lab 02: Stack, Deque, Linked List & LRU](../labs/02_stack_deque_linkedlist_lru.py), and compare implementations in [Solved Python Problem Archive](../solutions/readme.md) and [Java Drills & OOP Practice](../java/README.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **`list.pop(0)` used as queue dequeue** | $O(N^2)$ TLE on $N = 10^5$ BFS/windows | Array shifts every remaining element on index-`0` pop | Always use `collections.deque().popleft()` |
| **Storing values instead of indices in `sliding_window_maximum`** | Wrong max retained when duplicate values appear | Cannot tell whether `dq[0]` left the window at `i - k` | Store indices in `dq` and check `dq[0] <= i - k` |
| **Off-by-one expiry `dq[0] < i - k`** | Keeps one expired element in window of size `k + 1` | Window `[i - k + 1, i]` already excludes `i - k` | Use `<=`: `while dq and dq[0] <= i - k: dq.popleft()` |
| **Marking BFS visited on dequeue** | Duplicate nodes flood queue, causing TLE/MLE | Multiple parent nodes enqueue the same unvisited neighbor | Add to `visited` immediately before `q.append(...)` |
| **Eager transfer in `MyQueue`** | Reverses queue order AND degrades to $O(N)$ per op | Poured `_push` into `_pop` while `_pop` still held elements | Transfer **only** `if not self._pop:` |
| **Wasted-slot full/empty collision in Ring Buffer** | Misclassifies full buffer as empty or drops 1 slot | Relied on `rear == front` without tracking count | Track explicit `self._size` alongside `self._front` and `self._cap` |
| **Using `dq[idx]` random access inside a loop** | Silent $O(N^2)$ slowdown | `collections.deque` indexing traverses 64-item block links ($O(N)$) | Only touch `dq[0]` and `dq[-1]`, or use a `list` |
| **`deque(maxlen=k)` without running sum** | `sum(dq)` each step turns $O(1)$ stream into $O(k)$ per call | `maxlen` evicts silently without returning evicted value | Check `len(dq) == k`, subtract `dq.popleft()`, then add new val |

### What Breaks First in Interviews

1. **Duplicate elements in OOP `MonotonicQueue`:** Notice `MonotonicQueue.push` above uses `<` rather than `<=` (`while self._dq and self._dq[-1] < val`)! If it evicted on `<=` when storing raw values, pushing `[5, 5]` and popping the first `5` would empty the queue prematurely while the second `5` is still inside the window!
2. **Empty queue / `k > len(nums)` bounds:** Guard `if not nums or k <= 0:` upfront (and remember `k == 1` returns `nums` unchanged).
3. **Confusing BFS queue with Dijkstra heap:** Running plain `deque` BFS when edge weights differ (`0`, `5`, `2`) returns fewest-*hops* path, not lowest-*cost* path.

---

## 6. Interview Angles

### Q1 [Easy]: Why is `list.pop(0)` $O(N)$ while `collections.deque.popleft()` is $O(1)$, and why is the Two-Stack Queue amortized $O(1)$ whereas Stack-from-Queues takes $O(N)$ per push?
**Answer:** A Python `list` stores pointers in one contiguous buffer, so removing index `0` requires shifting `N - 1` pointers left ($O(N)$). `collections.deque` stores blocks of 64 pointers linked as a doubly linked list, so adjusting the front block cursor and popping runs in $O(1)$ (while random middle access `dq[k]` becomes $O(N)$). In a **Two-Stack Queue**, lazy pouring from `_push` to `_pop` occurs only when `_pop` is empty—so every element enters `_push`, moves once to `_pop`, and leaves `_pop` ($\le 4$ stack ops total $\implies O(1)$ amortized). By contrast, implementing a **LIFO Stack using FIFO Queues** forces `push(x)` to enqueue `x` and cycle all `n - 1` existing elements behind it so `x` reaches the front—costing $O(N)$ per `push` (or $O(N)$ per `pop` if you rotate on pop instead).

**Cross-questions to expect:**
- *What if a latency SLA rejects the $O(N)$ occasional spike of Two-Stack `_refill()`?* -> Use a real linked-list queue or Circular Ring Buffer for strict worst-case $O(1)$ per call, or perform incremental step-by-step double-stack migration (real-time queue).
- *Why not use `queue.Queue` in DSA problems?* -> `queue.Queue` acquires a threading lock on every `put`/`get`, adding heavy overhead for single-threaded algorithms.

**Trap:** Pouring `_push` into `_pop` during `push()` or when `_pop` is still non-empty—that both breaks FIFO order and turns amortized $O(1)$ into $O(N^2)$ over $N$ calls.

---

### Q2 [Medium]: In `Sliding Window Maximum`, why must the deque store indices instead of values, and why does `MonotonicQueue` (value-based) use strict `<` instead of `<=`?
**Answer:** Index storage lets the loop detect expiry in $O(1)$ via `dq[0] <= i - k`: if `nums = [5, 2, 5, 1]` and `k = 3`, storing values could not distinguish whether `5` at `dq[0]` came from expired index `0` or still-active index `2`. Storing indices eliminates all ambiguity and guarantees each index enters and exits `dq` once ($O(N)$ total). When encapsulating values inside a value-only `MonotonicQueue` class (where `pop(leaving_val)` checks `dq[0] == leaving_val`), you **must** keep equal duplicates (`while dq[-1] < val`, not `<=`) so two equal maxima `[5, 5]` occupy two slots and popping the first `5` leaves the second `5` intact!

**Cross-questions to expect:**
- *How do you compute `Sliding Window Minimum` with the same template?* -> Flip the dominance check to `nums[dq[-1]] >= x` so the deque stays monotonically **increasing** and `dq[0]` holds the window minimum.
- *What if the window isn't fixed-size, e.g., "Longest Subarray with Absolute Diff `<= limit`"?* -> Maintain **two** monotonic deques simultaneously—one decreasing (window max) and one increasing (window min)—and shrink `left` while `max_dq[0] - min_dq[0] > limit`!

**Trap:** Checking `dq[0] < i - k` instead of `<=` retains an expired element one step too long, bloating the window to `k + 1` elements.

---

### Q3 [Hard]: How do you find the `Shortest Subarray with Sum at Least K` when negative numbers are present, and how would you harden `CircularQueue` for a high-throughput concurrent producer/consumer?
**Answer:** Negatives break plain sliding windows because shrinking `left` might discard a negative element that later boosts the sum, and plain Prefix Sum + HashMap only checks exact `== K`, not `>= K`. Pair prefix sums `pref[0..n]` with a **monotonically increasing deque** of prefix indices: at index `i`, (1) while `pref[i] - pref[dq[0]] >= k`, update `best = min(best, i - dq.popleft())` because no later `j > i` could get a *shorter* subarray from `dq[0]`; (2) while `pref[dq[-1]] >= pref[i]`, pop back because any older prefix $\ge \text{pref}[i]$ is both farther away *and* produces a smaller future difference `pref[j] - pref[old]` than `i` does. Every prefix enters and leaves once, giving $O(N)$ time! For a production **CircularQueue**, choose power-of-two capacity to replace `%` with `& (cap - 1)`, align read/write heads on separate cache lines to avoid false sharing, and guard `enqueue`/`dequeue` with either a mutex + condition variables (blocking bounded queue) or atomic CAS / acquire-release ring indices for single-producer/single-consumer lock-free throughput.

**Cross-questions to expect:**
- *Why doesn't popping `dq[0]` in step (1) lose a solution for a later index `j > i`?* -> Even if `pref[j] - pref[dq[0]] >= k`, its length `j - dq[0]` is strictly larger than `i - dq[0]` (`best` is already smaller!), so `dq[0]` can never improve the shortest length again!
- *How does `Constrained Subsequence Sum` (`LC 1425`) use a monotonic deque?* -> Set `dp[i] = nums[i] + max(0, max_in_last_k_dp)` and use a decreasing monotonic deque over `dp` indices `[i - k, i - 1]` to maintain the transition max in $O(1)$ amortized per step.

**Trap:** Trying to use `atMost` or standard two pointers on `Shortest Subarray with Sum at Least K` with negatives—only prefix sums paired with a monotonic increasing deque preserve $O(N)$ optimality.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Always use `collections.deque` (`popleft()` $O(1)$) instead of `list.pop(0)` ($O(N)$), and avoid middle indexing `dq[i]`.
  - BFS requires marking visited **on enqueue**; multi-source BFS seeds all sources at distance `0` for a single $O(V + E)$ sweep.
  - Monotonic deques store **indices** (pop front on `dq[0] <= i - k`, pop back when dominated) to solve `Sliding Window Maximum` and negative-number `Shortest Subarray >= K` in $O(N)$.
  - Ring buffers track `(front, size, cap)` cleanly; Two-Stack Queue transfers lazily only when `_pop` is empty for $O(1)$ amortized pops.
- **Next & Related Topics:**
  - Grid BFS & Multi-Source BFS applications: [Matrix & Grid Traversal](04-matrix.md)
  - Graph traversals, Kahn's topological sort, and shortest paths: [Graphs — Representations & Core Traversals](11-graphs.md)
  - When arrival order is replaced by priority order: [Heaps & Priority Queues](10-heap.md)
  - Monotonic stack duals & sliding window algorithm deep-dive: [Stacks & Monotonic Stack](05-stack.md) · [Sliding Window](../03-algorithms/03-sliding-window.md)
  - Practice & Lab: [Queue Practice Walkthroughs](../04-practice/data-structures/06-queue.md) · [Lab 02: Stack, Deque, Linked List & LRU](../labs/02_stack_deque_linkedlist_lru.py) · [Solved Python Problem Archive](../solutions/readme.md)
