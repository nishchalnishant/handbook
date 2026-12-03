---
module: "02 — Data Structures"
topic: "Heaps & Priority Queues"
subtopic: "Array Index Arithmetic, O(N) Heapify Proof, Top-K, K-Way Merge, Two-Heap Median & Lazy Deletion"
prerequisites: ["01-array.md", "08-tree.md"]
difficulty: "intermediate"
tags: ["heap", "priority-queue", "top-k", "k-way-merge", "two-heaps", "lazy-deletion"]
status: "unread"
---
# Heaps & Priority Queues

```mermaid
flowchart TB
    START["Repeated Extreme / Streaming Order"] --> Q{"What does the stream need?"}
    Q -->|"Keep top K items (K << N)"| TOPK["Size-K Opposite-Polarity Heap (O(N log K))"]
    Q -->|"Merge K sorted lists / arrays"| KWAY["K-Way Min-Heap Frontier (val, list_id, idx)"]
    Q -->|"Running median of stream"| TWO["Two Heaps: Max-Heap (lo) + Min-Heap (hi)"]
    Q -->|"Median / extremes with arbitrary deletes or updates"| LAZY["Heaps + Lazy Deletion Map + Logical Balance"]
    Q -->|"Greedy scheduling / unlocked tasks"| SCHED["Sort by unlock threshold + Available Heap"]

    TOPK --> INV1["Invariant: min-heap keeps K largest; max-heap keeps K smallest"]
    TWO --> INV2["Invariant: len(lo) - len(hi) in {0, 1} and max(lo) <= min(hi)"]
    LAZY --> INV3["Invariant: discard stale tombstones only when surfacing at heap[0]"]
```

## 1. The Problem & Intuition

Many algorithms—from ER hospital triage and task scheduling to Dijkstra's shortest path—do not need all $N$ items sorted; they only need to **repeatedly read and pop the current minimum (or maximum)** while new items keep arriving. Maintaining a fully sorted array pays $O(N)$ shifting on every insertion; keeping an unsorted array pays $O(N)$ linear scanning on every extraction.

A **Binary Heap** hits the sweet spot between unsorted chaos and total order by maintaining a **partial order**: every parent only needs to dominate its two children (`parent <= children` in a min-heap), while siblings have no ordering constraint against one another. Because the tree is kept **completely balanced** (filled level-by-level, left-to-right), its height is strictly $\lfloor \log_2 N \rfloor$. Reading the global extreme (`heap[0]`) is $O(1)$, and inserting or popping only repairs one root-to-leaf path in $O(\log N)$—with zero node pointers because the entire tree packs flat into a contiguous array.

---

## 2. First-Principles Mechanics & Invariants

### 1. Array-Backed Index Arithmetic & Sift Mechanics
Because a complete binary tree has no gaps before the final leaf, nodes map 1-to-1 onto a 0-indexed array with trivial bit/integer arithmetic:

$$\text{parent}(i) = \frac{i - 1}{2}, \qquad \text{left}(i) = 2i + 1, \qquad \text{right}(i) = 2i + 2$$

All leaves occupy indices $\lfloor N/2 \rfloor$ through $N - 1$, so the last internal (non-leaf) node is at $(N // 2) - 1$. That compact layout gives heap roots strong CPU L1/L2 cache locality compared to pointer-based balanced BSTs.

- **`push` (`sift_up`):** Append the new item at index `N`, then swap upward with `(i - 1) // 2` while it beats its parent ($O(\log N)$).
- **`pop` (`sift_down`):** Save `heap[0]`, move the final leaf `heap[-1]` into slot `0`, shrink the array, and swap downward with the *better* child until the heap property holds ($O(\log N)$).
- **Python `heapq` specifics:** `heapq` provides a **min-heap only**. Simulate a max-heap by negating numeric priorities (`-val`), or wrap complex items in a class implementing `__lt__`. When pushing tuples `(priority, obj)` where `obj` (like `ListNode`) is non-comparable, always insert a monotonic integer tie-breaker `(priority, tie_id, obj)` to prevent `TypeError` on equal priorities.

### 2. Why Bottom-Up `heapify` Is $O(N)$, Not $O(N \log N)$
Building a heap by calling `heappush` $N$ times pushes $N/2$ leaf elements up from maximum depth $\log_2 N$, costing $\Theta(N \log N)$. Instead, `heapq.heapify(arr)` works **bottom-up**: it skips all $N/2$ leaves (already trivial 1-node heaps) and runs `sift_down` from index $(N // 2) - 1$ down to $0$.

Each node at height $h$ above the leaves performs at most $h$ swaps, and there are at most $\lceil N / 2^{h+1} \rceil$ nodes at height $h$. Summing across all heights $h = 1 \dots \lfloor \log_2 N \rfloor$:

$$T(N) \le \sum_{h=1}^{\lfloor \log_2 N \rfloor} \frac{N}{2^{h+1}} \cdot h = \frac{N}{2} \sum_{h=1}^{\lfloor \log_2 N \rfloor} \frac{h}{2^h} < \frac{N}{2} \sum_{h=1}^{\infty} \frac{h}{2^h} = \frac{N}{2} \cdot 2 = O(N)$$

*(Using the geometric derivative identity $\sum_{h=1}^{\infty} h x^h = \frac{x}{(1-x)^2}$ evaluated at $x = 1/2$.)* Intuitively, half the nodes never move ($h=0$), a quarter move at most once, and only the single root travels $\log_2 N$ steps.

### 3. Pattern Playbook & Alternative Tradeoffs

| Use Case | Structure Choice | Time / Space | Why Not Alternative? |
|---|---|---|---|
| **Top-$K$ Largest (Stream / Small $K$)** | **Min-heap** of size $K$ | $O(N \log K)$ / $O(K)$ | Evicts smallest of the top $K$; handles unbounded streams |
| **$K$-th Largest (Static Array)** | QuickSelect (`partition`) | $O(N)$ avg, $O(N^2)$ worst / $O(1)$ | Faster average than heap, but mutates array and needs full data |
| **Top-$K$ Frequent Elements** | Bucket Sort (or size-$K$ heap) | $O(N)$ / $O(N)$ | Frequency $\le N$, so bucket array avoids $\log K$ factor |
| **Merge $K$ Sorted Lists** | Min-heap of size $K$ | $O(N \log K)$ / $O(K)$ | Pairwise sequential merge degrades to $O(NK)$ |
| **Sliding Window Max/Min** | Monotonic Deque | $O(N)$ / $O(K)$ | Heap costs $O(N \log K)$; see [Queues & Deques](06-queue.md) |
| **Dynamic Median + Deletions** | Two Heaps + Lazy Deletion | $O(N \log N)$ / $O(N)$ | `heapq` has no $O(\log N)$ arbitrary delete; lazy tombstones bridge the gap |

### 4. Two-Heap Median & The Lazy Deletion Invariant
To answer `find_median()` in $O(1)$ as numbers stream in, partition elements at the median into two heaps:
- `lo`: **max-heap** holding the smaller half,
- `hi`: **min-heap** holding the larger half.

Maintain two strict invariants after every insertion:
1. **Order partition:** Every item in `lo` $\le$ every item in `hi` (`-lo[0] <= hi[0]`).
2. **Size balance:** `len(lo) == len(hi)` or `len(lo) == len(hi) + 1`. (Achieved cleanly by pushing `num` to `lo`, popping `lo`'s max into `hi`, and popping `hi`'s min back to `lo` whenever `len(hi) > len(lo)`.)

**Now add deletions or value updates** (*Sliding Window Median*, *Stock Price Fluctuation*, *Food Rating System*): `heapq` cannot delete an element buried inside the array without an $O(N)$ scan (or maintaining an indexed binary heap with a position map). **Lazy deletion** solves this cleanly in $O(\log N)$ amortized time:
- Keep a **tombstone counter** `delayed[x] += 1` (or validate against a source-of-truth map `truth[key] == val` in *Stock Price*).
- **Critical Two-Heap Trap:** Tombstones sitting inside `lo` or `hi` inflate raw `len(lo)` and `len(hi)`! You **must** track a separate `balance` integer (`live_in_lo - live_in_hi`) using *logical* counts, adjust `balance` when adding/removing `out_val`, rebalance tops using `balance`, and **prune stale tops (`_prune(heap)`) right before reading `lo[0]` or `hi[0]`**.

---

## 3. Worked Step-by-Step Trace

### Part A: Bottom-Up `heapify([9, 4, 7, 1, 3, 6])` (Min-Heap)
Length $N = 6$. Last internal node index = `6 // 2 - 1 = 2`. Process `i = 2, 1, 0`:

| Step | Node `i` (val) | Children Indices (vals) | Swap Performed | Array State After |
|---|---|---|---|---|
| Init | — | — | Raw input | `[9, 4, 7, 1, 3, 6]` |
| `1` | `i=2` (`7`) | left `5` (`6`), right `6` (OOB) | `7 > 6` $\to$ swap `idx 2 <-> 5` | `[9, 4, 6, 1, 3, 7]` |
| `2` | `i=1` (`4`) | left `3` (`1`), right `4` (`3`) | Smallest child `1 < 4` $\to$ swap `idx 1 <-> 3` | `[9, 1, 6, 4, 3, 7]` |
| `3a` | `i=0` (`9`) | left `1` (`1`), right `2` (`6`) | Smallest child `1 < 9` $\to$ swap `idx 0 <-> 1` | `[1, 9, 6, 4, 3, 7]` |
| `3b` | `i=1` (`9`) | left `3` (`4`), right `4` (`3`) | Smallest child `3 < 9` $\to$ swap `idx 1 <-> 4` | `[1, 3, 6, 4, 9, 7]` |

Check all parents: `1 <= (3, 6)`, `3 <= (4, 9)`, `6 <= 7`. Valid min-heap in 4 swaps!

### Part B: Sliding Window Median with Lazy Deletion (`nums = [1, 3, -1, -3, 5]`, `k = 3`)

Target invariant: `lo` holds $\lceil k/2 \rceil = 2$ live items, `hi` holds $1$ live item, logical `balance = live_lo - live_hi` stays `0` before balancing (target `balance >= 0` for odd $k$ means `lo` has 1 extra item, i.e., `balance == 1` when `lo` has 2 and `hi` has 1; let's trace `balance` relative to exact target parity!).
Even simpler: maintain exact `live_lo - live_hi` and keep it in `{0, 1}` (for `k = 3`, after inserting 1 and removing 1, total live = 3, so `balance` must stabilize to `1`!).

1. **Initial window `[1, 3, -1]`:**
   - Insert `1` (`lo=[-1]`), `3` (`lo=[-1], hi=[3]`), `-1` (`lo=[-1, 1], hi=[3]`).
   - Note `-lo[0] = 1`, `hi[0] = 3`. `balance = 2 - 1 = 1`.
   - Window median = `-lo[0] = 1.0`.
2. **Slide (`out = 1`, `in = -3`) $\to$ `[3, -1, -3]`:**
   - Mark `delayed[1] = 1`. Was `1` in `lo`? Yes (`1 <= -lo[0] = 1`) $\to$ `balance -= 1` (`balance = 0`).
   - Notice `1` is at `lo[0]`! Notice also `in = -3 <= 1` $\to$ push `-3` to `lo` (`lo=[-1, 3]`), `balance += 1` (`balance = 1`). Wait: since `1` was pushed down or stayed at `lo[0]` (actually `lo` as max-heap has `1` on top above `-1` and `-3`), `_prune(lo)` pops stale `1` (`delayed[1] -> 0`), leaving `lo = [1, 3]` (representing `-1, -3`)!
   - `balance == 1` already! Live `lo = {-1, -3}`, `hi = {3}`. Median = `-lo[0] = -1.0`.
3. **Slide (`out = 3`, `in = 5`) $\to$ `[-1, -3, 5]`:**
   - Mark `delayed[3] = 1`. Since `3 > -lo[0]` (`-1`), `3` lived in `hi` $\to$ `balance += 1` (`balance = 2`).
   - Push `in = 5` to `hi` (`5 > -lo[0]`) $\to$ `balance -= 1` (`balance = 1`). Now `hi = [3, 5]`.
   - `_prune(hi)` sees `3` at `hi[0]` with `delayed[3] == 1` $\to$ pops `3` (`delayed[3] -> 0`), leaving `hi = [5]`.
   - Live `lo = {-1, -3}`, `hi = {5}`, `balance = 1`. Median = `-lo[0] = -1.0`.

Look how clean that invariant is: `1` and `3` were only popped once they surfaced to `heap[0]`, and `balance` prevented raw tombstones from triggering spurious rebalancing!

---

## 4. Minimal Code Pattern

```python
import heapq
from collections import defaultdict
from itertools import count
from typing import Any


def top_k_largest(nums: list[int], k: int) -> list[int]:
    if k <= 0 or not nums:
        return []
    if k >= len(nums):
        return sorted(nums, reverse=True)
    min_heap: list[int] = []
    for x in nums:
        if len(min_heap) < k:
            heapq.heappush(min_heap, x)
        elif x > min_heap[0]:
            heapq.heapreplace(min_heap, x)  # Faster single pop+push than push-then-pop
    return sorted(min_heap, reverse=True)


def k_way_merge(lists: list[list[Any]]) -> list[Any]:
    heap: list[tuple[Any, int, int, int]] = []
    tie = count()
    for list_idx, seq in enumerate(lists):
        if seq:
            heapq.heappush(heap, (seq[0], next(tie), list_idx, 0))
    merged: list[Any] = []
    while heap:
        val, _, list_idx, elem_idx = heapq.heappop(heap)
        merged.append(val)
        nxt = elem_idx + 1
        if nxt < len(lists[list_idx]):
            heapq.heappush(heap, (lists[list_idx][nxt], next(tie), list_idx, nxt))
    return merged


class MedianFinder:
    def __init__(self):
        self._lo: list[int] = []  # Max-heap (negated)
        self._hi: list[int] = []  # Min-heap

    def add_num(self, num: int) -> None:
        heapq.heappush(self._lo, -num)
        heapq.heappush(self._hi, -heapq.heappop(self._lo))
        if len(self._hi) > len(self._lo):
            heapq.heappush(self._lo, -heapq.heappop(self._hi))

    def find_median(self) -> float:
        if len(self._lo) > len(self._hi):
            return float(-self._lo[0])
        return (-self._lo[0] + self._hi[0]) / 2.0


def median_sliding_window(nums: list[int], k: int) -> list[float]:
    lo: list[int] = []  # Max-heap (negated)
    hi: list[int] = []  # Min-heap
    delayed: dict[int, int] = defaultdict(int)

    def prune(heap: list[int], sign: int) -> None:
        while heap:
            val = sign * heap[0]
            if delayed[val] > 0:
                delayed[val] -= 1
                heapq.heappop(heap)
            else:
                break

    for i in range(k):
        heapq.heappush(lo, -nums[i])
    for _ in range(k // 2):
        heapq.heappush(hi, -heapq.heappop(lo))

    medians: list[float] = []
    for i in range(k, len(nums) + 1):
        medians.append(float(-lo[0]) if k % 2 else (-lo[0] + hi[0]) / 2.0)
        if i == len(nums):
            break
        out_val, in_val = nums[i - k], nums[i]
        delayed[out_val] += 1
        # Track logical size balance: lo_live - hi_live delta
        balance = -1 if out_val <= -lo[0] else 1
        if in_val <= -lo[0]:
            heapq.heappush(lo, -in_val)
            balance += 1
        else:
            heapq.heappush(hi, in_val)
            balance -= 1
        if balance < 0:
            heapq.heappush(lo, -heapq.heappop(hi))
        elif balance > 0:
            heapq.heappush(hi, -heapq.heappop(lo))
        prune(lo, -1)
        prune(hi, 1)
    return medians


def ipo_maximize_capital(k: int, w: int, profits: list[int], capital: list[int]) -> int:
    projects = sorted(zip(capital, profits))
    available: list[int] = []
    i = 0
    for _ in range(k):
        while i < len(projects) and projects[i][0] <= w:
            heapq.heappush(available, -projects[i][1])
            i += 1
        if not available:
            break
        w += -heapq.heappop(available)
    return w
```

For full problem walkthroughs and runnable exercises, see [Heap Practice](../04-practice/data-structures/10-heap.md) and [Lab 03: Trees, Tries & Heaps](../labs/03_trees_tries_heaps.py).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Tuple tie-break `TypeError`** | `TypeError: '<' not supported between ListNode` | Equal priorities push Python to compare element 2 (`ListNode`) | Insert monotonic `next(tie)` counter as tuple index 1 |
| **Raw `len(heap)` with lazy delete** | Skewed median or `IndexError` on empty heap | Tombstones still inside heap inflate `len(lo)` / `len(hi)` | Maintain logical `balance` counter; ignore physical `len()` |
| **Unpruned `heap[0]` on read** | Returns stale deleted value as median/max | Forgot to call `prune(lo)` / `prune(hi)` after rebalancing | Always prune *both* tops before reading `lo[0]` / `hi[0]` |
| **Wrong heap polarity in Top-$K$** | $O(N \log N)$ time & $O(N)$ memory instead of $O(N \log K)$ | Used max-heap of size $N$ for top-$K$ largest | Always pick **opposite polarity** of size $K$ (min-heap for $K$ largest) |
| **Heap used for Sliding Window Max** | $O(N \log K)$ TLE on strict constraints | Ignored monotonic property | Use monotonic `deque` ($O(N)$); reserve heaps for median or non-monotonic updates |
| **Missing `k <= 0` or `k > len` check** | Crash on `heap[0]` or silently truncated output | Assumed $1 \le k \le N$ without guarding boundary | Validate `k <= 0` and `k >= len(nums)` upfront |
| **Assuming siblings are ordered** | Expects `heap[1] <= heap[2]` or sorted array | Confused partial heap invariant with BST inorder | Remember heap only orders parent vs child, never left vs right child |

**What breaks first in interviews:** In *Sliding Window Median*, forgetting to prune `lo` *before* testing `in_val <= -lo[0]` is subtle—Wait: notice in our code above, `lo[0]` was just read for the previous window's median, so `lo[0]` is **guaranteed live** right before `out_val` is marked delayed! Always keep that exact ordering: **prune $\to$ read median $\to$ mark `out_val` $\to$ compare `in_val <= -lo[0]` $\to$ rebalance $\to$ prune**.

---

## 6. Interview Angles

### Q1 (Easy): To find the $K$-th largest element in a stream, why use a min-heap of size $K$ rather than a max-heap of size $N$ or QuickSelect?
**Answer:** A max-heap of all $N$ elements takes $O(N)$ memory and $O(\log N)$ per arrival—unusable on an unbounded stream. A **min-heap of size $K$** stores only the top $K$ survivors seen so far; its root `heap[0]` is the smallest of the top $K$ (which is by definition the $K$-th largest!), giving $O(1)$ query, $O(\log K)$ update, and $O(K)$ bounded memory. QuickSelect achieves $O(N)$ average time on a static in-memory array without allocating a heap, yet mutates the array, degrades to $O(N^2)$ on adversarial pivots without median-of-three/randomization, and cannot answer streaming updates incrementally.

**Cross-questions to expect:**
- *What is the difference between `heappush` + `heappop` vs `heapq.heapreplace(heap, x)`?* -> `heapreplace` pops first and sifts down once (skipping an extra sift-up + sift-down), saving ~2x constant work whenever `x > heap[0]`; note `heappushpop(heap, x)` pushes first so it is safe even when `x <= heap[0]`.
- *How do you compute K Closest Points to the Origin without floating-point precision error?* -> Use exact squared Euclidean distance $x^2 + y^2$ in a size-$K$ max-heap (negated); `sqrt` is strictly monotone for non-negative reals and completely unnecessary.

**Trap:** Using `heapreplace` unconditionally without checking `if x > min_heap[0]:`—Wait: `heapreplace` pops `heap[0]` *before* pushing `x`, so if `x < heap[0]`, you just threw away a top-$K$ element! Use `heappushpop` if skipping the `if x > min_heap[0]` branch.

### Q2 (Medium): Prove why `heapq.heapify` runs in $O(N)$ time, and show how K-Way Merge beats pairwise merging on $K$ sorted arrays.
**Answer:** Calling `heappush` $N$ times pushes the bottom half of the tree up through $\log_2 N$ levels ($\Theta(N \log N)$). Bottom-up `heapify` skips the $N/2$ leaf nodes entirely and runs `sift_down` from $(N // 2) - 1$ up to $0$. At height $h$, at most $N / 2^{h+1}$ nodes travel at most $h$ swaps, so total work is bounded by $\frac{N}{2} \sum_{h=1}^{\infty} h / 2^h = N = O(N)$. For merging $K$ sorted lists of total size $N$, pairwise sequential merging re-scans elements up to $K$ times ($O(NK)$), whereas a min-heap of size $K$ holding one active head per list selects each global minimum in $O(\log K)$, yielding $O(N \log K)$ total (or divide-and-conquer pairwise tree merge in $O(N \log K)$ without heap overhead).

**Cross-questions to expect:**
- *How does "Smallest Range Covering Elements from K Lists" extend K-Way Merge?* -> Maintain the exact same size-$K$ min-heap plus a running `cur_max` updated on every push; at each step `[heap[0], cur_max]` is a valid candidate interval, and the loop stops the instant any list runs empty.
- *How does "Find K Pairs with Smallest Sums" avoid pushing $O(N^2)$ pairs?* -> Seed the heap with only the first column `(nums1[i] + nums2[0], i, 0)` (at most $K$ rows!) and on popping `(i, j)` push `(i, j + 1)`.

**Trap:** Explaining `heapify` as "half the nodes are leaves so it's $O(N/2 \log N)$"—that is still $O(N \log N)$! The geometric series convergence $\sum h / 2^h = 2$ is the real reason.

### Q3 (Hard): Walk through Sliding Window Median with Two Heaps and Lazy Deletion. What breaks its memory bound under millions of updates, and how do you fix it?
**Answer:** Because `heapq` cannot delete arbitrary interior values in $O(\log k)$, we record departing elements in a `delayed` map and only pop them when they reach `lo[0]` or `hi[0]`, using a separate logical `balance` counter (`-1` if `out_val` belonged to `lo`, `+1` if to `hi`; inverted on `in_val`) so buried tombstones never corrupt rebalancing. The subtle catch in long-running streams (like *Stock Price Fluctuation* or a $10^7$-step sliding window) is **memory bloat**: if deleted entries sit deep inside a heap without ever surfacing to `heap[0]`, heap size can grow to $O(N_{\text{total}})$ instead of $O(k)$ live elements—degrading operations to $O(\log N_{\text{total}})$ and bloating RAM. The production fix is **periodic compaction**: whenever `len(heap) > 2 * live_count`, filter out dead entries against the `delayed`/source-of-truth map and re-`heapify` in $O(k)$ time, keeping amortized op cost $O(\log k)$ and space strictly $O(k)$.

**Cross-questions to expect:**
- *What alternative gives true $O(\log k)$ deletion without tombstones?* -> A balanced BST / `SortedList` (via `sortedcontainers` or C++ `std::multiset`) or an **indexed binary heap** storing `val -> list_of_heap_indices` so `sift_up`/`sift_down` updates positions on swap.
- *How does the same lazy deletion pattern apply to Dijkstra's algorithm?* -> Python's `heapq` lacks `decrease-key`, so we push `(new_dist, v)` and ignore stale pops using `if d > dist[u]: continue`—matching $O((V + E) \log V)$ asymptotics cleanly.

**Trap:** Rebalancing `lo` and `hi` based on `len(lo)` and `len(hi)` instead of logical `balance`—as soon as one tombstone stays buried in `lo`, `lo` can physically outnumber `hi` while holding fewer live elements, returning the wrong median!

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Heaps store a complete binary tree in a flat array (`(i-1)//2`, `2i+1`, `2i+2`), giving $O(1)$ peek, $O(\log N)$ push/pop, and $O(N)$ bottom-up `heapify`.
  - Top-$K$ uses an **opposite-polarity heap of size $K$**; K-Way Merge tracks one frontier item per source with a unique tie-breaker; Two Heaps partition a stream at the median.
  - When `heapq` needs arbitrary deletes or updates, pair it with **lazy deletion** (a tombstone/truth map + logical `balance` + compaction if needed).
- **Next & Related Topics:**
  - Composing lazy-deletion heaps into real-time systems: [Design a Data Structure](12-design-a-data-structure.md)
  - Monotonic deque alternative for sliding window extremes: [Queues, Deques & Monotonic Queue](06-queue.md)
  - Dijkstra's priority queue & weighted graphs: [Graphs — Representations & Core Traversals](11-graphs.md) · [Graph Algorithms](../03-algorithms/11-graph-algorithms.md)
  - QuickSelect vs Heap tradeoffs: [Sorting & QuickSelect](../03-algorithms/01-sorting.md)
  - Practice problems & runnable lab: [Heap Practice](../04-practice/data-structures/10-heap.md) · [Lab 03: Trees, Tries & Heaps](../labs/03_trees_tries_heaps.py)
