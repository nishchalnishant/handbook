---
module: "03 · Algorithms"
topic: "Sorting & QuickSelect"
subtopic: "Comparison Sorts, $\\Omega(n \\log n)$ Lower Bound, QuickSelect, Dutch National Flag, Linear Sorts, and External K-Way Merge"
prerequisites: ["../02-data-structures/01-array.md"]
difficulty: "intermediate"
tags: ["sorting", "merge-sort", "quicksort", "quickselect", "counting-sort", "radix-sort", "timsort"]
status: "unread"
---
# Sorting & QuickSelect

```mermaid
flowchart TD
    Q0["Ordering or Rank Problem"] --> Q1{"Keys bounded small integers?"}
    Q1 -->|"Yes (K = O(N)) or fixed digits"| LIN["Counting Sort / Radix Sort O(N + K) or O(N*d)"]
    Q1 -->|"No (general comparables)"| Q2{"Need only Kth rank or Top-K?"}
    Q2 -->|"Yes, Kth element (mutable array)"| QS["QuickSelect O(N) Avg / O(1) Space"]
    Q2 -->|"Yes, streaming Top-K"| HP["Min-Heap of Size K O(N log K)"]
    Q2 -->|"No (full sort needed)"| Q3{"Stability, Linked List, or Data > RAM?"}
    Q3 -->|"Yes"| MS["Merge Sort / TimSort / K-Way External Merge"]
    Q3 -->|"No (fast in-place array)"| QKS["Randomized QuickSort (3-Way for Duplicates) / HeapSort O(1) Space"]
```

## 1. The Problem & Intuition

Unordered data forces an $O(N)$ linear scan for every lookup, duplicate check, or range threshold. Paying $O(N \log N)$ once to establish total order acts as a universal **algorithmic unlock**: once sorted, lookups drop to $O(\log N)$ via binary search, pair-sum searches drop from $O(N^2)$ to $O(N)$ via two pointers, and overlapping intervals collapse in a single sweep.

Every comparison-based sort faces an inescapable information-theoretic floor. Sorting $N$ distinct keys requires distinguishing among $N!$ possible initial permutations. Because each binary comparison (`a < b`) yields at most 1 bit of information, any comparison decision tree must have at least $N!$ leaves and therefore height at least $\log_2(N!) = \Theta(N \log N)$. You cannot beat $\Omega(N \log N)$ by comparing elements pairwise—you only break past it when keys expose bounded integer structure (`Counting` / `Radix` / `Bucket`) or when you only need a single rank rather than total order (`QuickSelect`).

Selecting the right sort under production constraints is equally important: **Merge Sort** guarantees $O(N \log N)$ stability and works seamlessly on linked lists or disk-backed streams, **Randomized QuickSort** dominates in-memory array throughput due to CPU cache locality, **HeapSort** guarantees $O(N \log N)$ worst case in strict $O(1)$ auxiliary space, and **TimSort** (Python and Java object default) harvests pre-existing sorted runs in real-world data.

---

## 2. First-Principles Mechanics & Invariants

### Comparison vs. Non-Comparison Trade-offs

| Algorithm | Avg Time | Worst Time | Aux Space | Stable? | Core Mechanism & Best Use Case |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Merge Sort** `🎯 T2` | $O(N \log N)$ | $O(N \log N)$ | $O(N)$ | **Yes** | Divide & merge; linked lists, inversion counting, external merge |
| **QuickSort (Randomized)** `🎯 T2` | $O(N \log N)$ | $O(N^2)$ | $O(\log N)$ stack | No | In-place partition; fastest in RAM via cache locality |
| **HeapSort** | $O(N \log N)$ | $O(N \log N)$ | **$O(1)$** | No | Max-heap build + $N$ extract-max; strict memory budget |
| **TimSort** (Python/Java objects) | $O(N \log N)$ | $O(N \log N)$ | $O(N)$ | **Yes** | Hybrid merge + insertion sort; $O(N)$ on nearly-sorted runs |
| **Counting Sort** | $O(N + K)$ | $O(N + K)$ | $O(K)$ | **Yes** | Prefix-sum placement; small integer range $[0, K]$ |
| **Radix Sort** | $O(N \cdot d)$ | $O(N \cdot d)$ | $O(N + B)$ | **Yes** | Digit-by-digit LSD stable sort ($d$ digits, base $B$) |
| **Bucket Sort** | $O(N + K)$ | $O(N^2)$ | $O(N + K)$ | **Yes** | Uniform floats in $[0, 1)$; Pigeonhole gap problems |

Why do Python (`list.sort()`, `sorted()`) and Java (`Arrays.sort(Object[])`) choose **TimSort**, while Java uses **Dual-Pivot QuickSort** for primitive arrays (`int[]`)? Equal primitive ints carry no distinguishable identity—stability is meaningless for `int[]`, so Java trades stability for zero extra allocation and tighter cache lines. For objects, multi-key sorting (`sort by score, then preserve original tie order`) relies on stability, making TimSort essential.

### Merge Sort & Counting Cross-Half Inversions

Merge Sort splits the array recursively until subarrays reach size 1, giving the recurrence $T(N) = 2T(N/2) + O(N) \implies O(N \log N)$. Its deeper interview power lies in the `_merge` step: because `left` and `right` are both sorted and every element in `left` originally preceded every element in `right`, picking `right[j] < left[i]` proves that `right[j]` forms an **inversion** (`idx_left < idx_right` yet `val_left > val_right`) with **every remaining element** in `left[i:]` simultaneously—adding `len(left) - i` to the inversion count in $O(1)$. The exact same pre-merge two-pointer sweep solves *Reverse Pairs* (`nums[i] > 2 * nums[j]`) and *Count of Range Sum* (prefix sums in `[lower, upper]`).

### QuickSort, 3-Way Partition & QuickSelect

Partitioning places a chosen pivot at its final sorted index $p$ with all elements $\le \text{pivot}$ to its left and $> \text{pivot}$ to its right. Two critical mechanics govern correctness and performance:
1. **Why pivot randomization matters:** Picking `nums[hi]` deterministically degrades to $T(N) = T(N-1) + O(N) = O(N^2)$ whenever the input is already sorted or reverse-sorted. Sampling a uniform random index swaps expected depth back to $O(\log N)$. Even with randomization, standard Lomuto partitioning degrades to $O(N^2)$ if *all elements are equal*; a **3-way Dutch National Flag partition** collapses equal keys into the middle band and avoids recursing on them.
2. **Why QuickSelect runs in $O(N)$ average time:** Instead of recursing on both sides like QuickSort, QuickSelect inspects where $p$ lands relative to `target = N - k` (for $k$-th largest) and recurses on **only one side**. With expected balanced splits, the work forms a geometric series $N + \frac{N}{2} + \frac{N}{4} + \dots = 2N = O(N)$ (worst case remains $O(N^2)$ unless using the $O(N)$ Median-of-Medians deterministic pivot, rarely coded in interviews). Note also that QuickSelect **mutates** the input array in-place.

### Dutch National Flag (3-Way Partition)

Sorting `{0, 1, 2}` in a single $O(N)$ pass with $O(1)$ space uses three pointers (`lo`, `mid`, `hi`) enforcing four zones at the start of every loop iteration:
- `nums[0 : lo]` contains only `0`s (finalized)
- `nums[lo : mid]` contains only `1`s (finalized)
- `nums[mid : hi + 1]` is **unknown** (actively scanned)
- `nums[hi + 1 : ]` contains only `2`s (finalized)

When `nums[mid] == 0`, swap with `lo` and advance both `lo` and `mid` (the element arriving from `lo` is guaranteed to be `1`, or `mid == lo`). When `nums[mid] == 2`, swap with `hi` and decrement `hi` **without advancing `mid`**, because the element coming back from `hi` came from the unchecked zone.

### Linear-Time Sorts & Custom Comparators

- **Counting Sort Stability:** Tally frequencies in `counts[0..K]`, take prefix sums so `counts[v]` holds the exclusive upper bound index for value `v`, then iterate the input **in reverse** (`reversed(nums)`), decrementing `counts[v]` before placing `v`. Traversing backward guarantees that later copies land at higher indices, preserving stability—which **Radix Sort** depends on across every digit pass from least significant (`exp = 1`) to most significant.
- **Custom Comparators & Intervals:** Any custom comparator `compare(a, b)` must define a **strict weak ordering** (irreflexive, antisymmetric, transitive). In *Largest Number* (`a + b` vs `b + a`), transitivity holds over string concatenation, sorting `"9"` before `"34"` before `"3"`. For interval problems: sort by **`start`** when merging overlapping intervals, and sort by **`end`** when greedily maximizing non-overlapping intervals.
- **External & Distributed Sorting (Data > RAM):** When sorting 100 GB of logs on a 4 GB RAM machine, split the input into RAM-sized sorted runs on disk, then run a **K-way merge** with a min-heap of size $K$ holding one head iterator per run ($O(N \log K)$ time, $O(K)$ heap RAM). Across distributed MapReduce clusters, workers sort local shards and range-partition during shuffle; because timestamped logs skew heavily, estimate split quantiles first via **reservoir sampling** so no reducer melts down.

---

## 3. Worked Step-by-Step Trace

### Trace A: QuickSelect Partition on `nums = [3, 2, 1, 5, 6, 4]`, `k = 2` (2nd Largest)

We convert `k = 2` largest into zero-indexed target rank `target = 6 - 2 = 4`. Suppose random choice picks pivot `4` (already at `hi = 5`) on Pass 1, and pivot `5` on Pass 2:

| Pass | Active `[lo, hi]` | Pivot Chosen | Lomuto Scan (`i`, `j`) & Swaps | Array After Partition | `pivot_idx` vs `target=4` | Next Action |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | `[0, 5]` | `nums[5] = 4` | `3<=4` (`i=0`), `2<=4` (`i=1`), `1<=4` (`i=2`), `5>4`, `6>4`; swap `nums[3]` & `nums[5]` | `[3, 2, 1, 4, 6, 5]` | `3 < 4` | Discard left `[0..3]`; recurse `[4, 5]` |
| **2** | `[4, 5]` | `nums[5] = 5` | `6>5` (no increment); swap `nums[4]` & `nums[5]` | `[3, 2, 1, 4, 5, 6]` | `4 == 4` | Match! Return **`nums[4] = 5`** |

Notice how Pass 1 eliminated 4 of 6 elements in one linear pass and Pass 2 never touched `[0..3]`.

### Trace B: Dutch National Flag on `nums = [2, 0, 2, 1, 1, 0]`

Initial state: `lo = 0, mid = 0, hi = 5`. Loop runs while `mid <= hi`:

| Step | `lo` | `mid` | `hi` | `nums[mid]` | Action Taken | `nums` After Step |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | `0` | `0` | `5` | `2` | Swap `mid(0) ↔ hi(5)`; `hi -= 1` (**keep `mid=0`**) | `[0, 0, 2, 1, 1, 2]` |
| **2** | `0` | `0` | `4` | `0` | Swap `lo(0) ↔ mid(0)`; `lo += 1, mid += 1` | `[0, 0, 2, 1, 1, 2]` |
| **3** | `1` | `1` | `4` | `0` | Swap `lo(1) ↔ mid(1)`; `lo += 1, mid += 1` | `[0, 0, 2, 1, 1, 2]` |
| **4** | `2` | `2` | `4` | `2` | Swap `mid(2) ↔ hi(4)`; `hi -= 1` (**keep `mid=2`**) | `[0, 0, 1, 1, 2, 2]` |
| **5** | `2` | `2` | `3` | `1` | `mid += 1` | `[0, 0, 1, 1, 2, 2]` |
| **6** | `2` | `3` | `3` | `1` | `mid += 1` (`mid=4 > hi=3` $\to$ stop) | `[0, 0, 1, 1, 2, 2]` |

### Trace C: Merge-Sort Inversion Count on `[2, 4, 1, 3, 5]`

Split into `[2, 4, 1]` and `[3, 5]`. Left recursively resolves `[2, 4]` (0 inversions) merged with `[1]`: picking `1` while `left[i=0] = 2` (`[2, 4]` remaining) adds `len(left) - 0 = 2` inversions (`(2,1), (4,1)`). Right `[3, 5]` has 0 inversions. Final merge compares `left = [1, 2, 4]` and `right = [3, 5]`:
- `1 < 3` $\to$ take `1` (+0)
- `2 < 3` $\to$ take `2` (+0)
- `4 > 3` $\to$ take `3` (+`len(left) - 2 = 1` inversion: `(4, 3)`)
- `4 < 5` $\to$ take `4` (+0), append `5`. Total inversions = $2 + 1 = \mathbf{3}$.

---

## 4. Minimal Code Pattern

```python
import heapq
import random
from functools import cmp_to_key


def merge_sort_inversions(nums: list[int]) -> tuple[list[int], int]:
    """Stable merge sort returning (sorted_array, inversion_count) in O(N log N)."""
    if len(nums) <= 1:
        return nums[:], 0
    mid = len(nums) // 2
    left, inv_l = merge_sort_inversions(nums[:mid])
    right, inv_r = merge_sort_inversions(nums[mid:])

    merged: list[int] = []
    i = j = 0
    inv = inv_l + inv_r
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            inv += len(left) - i  # every remaining left[i:] > right[j]
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged, inv


def _partition(nums: list[int], lo: int, hi: int) -> int:
    """Randomized Lomuto partition: O(1) extra space."""
    rand_idx = random.randint(lo, hi)
    nums[rand_idx], nums[hi] = nums[hi], nums[rand_idx]
    pivot = nums[hi]
    i = lo - 1
    for j in range(lo, hi):
        if nums[j] <= pivot:
            i += 1
            nums[i], nums[j] = nums[j], nums[i]
    nums[i + 1], nums[hi] = nums[hi], nums[i + 1]
    return i + 1


def quick_sort(nums: list[int], lo: int = 0, hi: int | None = None) -> None:
    if hi is None:
        hi = len(nums) - 1
    if lo >= hi:
        return
    p = _partition(nums, lo, hi)
    quick_sort(nums, lo, p - 1)
    quick_sort(nums, p + 1, hi)


def find_kth_largest(nums: list[int], k: int) -> int:
    """QuickSelect in O(N) average time. Mutates a copy to protect caller."""
    arr = nums[:]
    target = len(arr) - k
    lo, hi = 0, len(arr) - 1
    while lo < hi:
        p = _partition(arr, lo, hi)
        if p == target:
            return arr[p]
        if p < target:
            lo = p + 1
        else:
            hi = p - 1
    return arr[lo]


def sort_colors(nums: list[int]) -> None:
    """Dutch National Flag: single-pass 3-way partition in O(N) time, O(1) space."""
    lo, mid, hi = 0, 0, len(nums) - 1
    while mid <= hi:
        if nums[mid] == 0:
            nums[lo], nums[mid] = nums[mid], nums[lo]
            lo += 1
            mid += 1
        elif nums[mid] == 1:
            mid += 1
        else:
            nums[mid], nums[hi] = nums[hi], nums[mid]
            hi -= 1  # swapped element from hi is unchecked


def counting_sort(nums: list[int], max_val: int) -> list[int]:
    """Stable linear sort for non-negative integers in [0, max_val]."""
    if not nums:
        return []
    counts = [0] * (max_val + 1)
    for num in nums:
        counts[num] += 1
    for i in range(1, len(counts)):
        counts[i] += counts[i - 1]
    result = [0] * len(nums)
    for num in reversed(nums):  # backward pass preserves stability
        counts[num] -= 1
        result[counts[num]] = num
    return result


def radix_sort(nums: list[int]) -> list[int]:
    """LSD Radix Sort for non-negative integers: O(N * digits)."""
    if not nums:
        return []
    arr = nums[:]
    max_num = max(arr)
    exp = 1
    while max_num // exp > 0:
        counts = [0] * 10
        for num in arr:
            counts[(num // exp) % 10] += 1
        for i in range(1, 10):
            counts[i] += counts[i - 1]
        out = [0] * len(arr)
        for num in reversed(arr):
            digit = (num // exp) % 10
            counts[digit] -= 1
            out[counts[digit]] = num
        arr = out
        exp *= 10
    return arr


def largest_number(nums: list[int]) -> str:
    """Custom comparator sorting concatenation order; guards all-zeros."""
    strs = sorted(map(str, nums), key=cmp_to_key(lambda a, b: 1 if a + b < b + a else -1))
    return "0" if not strs or strs[0] == "0" else "".join(strs)


def k_way_merge(sorted_runs: list[list[int]]) -> list[int]:
    """External-sort merge phase using a size-K min-heap: O(N log K)."""
    heap: list[tuple[int, int]] = []
    iters = [iter(run) for run in sorted_runs]
    for idx, it in enumerate(iters):
        val = next(it, None)
        if val is not None:
            heapq.heappush(heap, (val, idx))
    result: list[int] = []
    while heap:
        val, idx = heapq.heappop(heap)
        result.append(val)
        nxt = next(iters[idx], None)
        if nxt is not None:
            heapq.heappush(heap, (nxt, idx))
    return result
```

Practice drills and language variations live in [Sorting Problems](../04-practice/algorithms/01-sorting.md) and the [Solved Archive](../solutions/readme.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode / Edge Case | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Deterministic last-element pivot** | TLE ($O(N^2)$) on sorted or reverse-sorted inputs | Splits become $(N-1, 0)$ every level | Randomize pivot (`random.randint(lo, hi)`) or use 3-way partition on duplicate-heavy data |
| **Lomuto QuickSelect on all-equal arrays** | Degrades to $O(N^2)$ even with random pivot | `<= pivot` pushes all equal keys to one side | Use 3-way partition (`< pivot`, `== pivot`, `> pivot`) or min-heap of size $K$ |
| **QuickSelect mutates input array** | Caller's downstream logic sees scrambled data | In-place swaps alter original indices | Copy input (`nums[:]`) or document mutation explicitly |
| **Counting Sort when $K \gg N$** | `MemoryError` or $O(K)$ time explosion | Range $[0, 10^9]$ allocates a billion-slot array | Switch to Radix Sort ($B=256$ or $10$), Bucket Sort, or comparison sort |
| **Forward scan in Counting Sort** | Multi-key sort breaks tie ordering | Reverses original positions of equal keys | Iterate `reversed(nums)` during final placement |
| **Non-transitive custom comparator** | Wrong order or runtime crash | Violating strict weak ordering (`a < b < c` inconsistent) | Use tuple keys (`key=lambda x: (...)`) or prove transitivity before `cmp_to_key` |
| **Interval start vs. end confusion** | Fails overlapping count / scheduling | Merging uses `start`; max non-overlapping uses `end` | Trace a nested interval `([1, 10], [2, 3], [4, 5])` before sorting |
| **Dutch Flag advances `mid` on `2`** | Leaves `0`s trapped in the `1` zone | Value swapped back from `hi` hasn't been inspected | Only increment `mid` after handling `0` or `1`, never `2` |
| **`[0, 0]` in Largest Number** | Returns `"00"` instead of `"0"` | Leading zeros after concatenation | Check `if strs[0] == "0": return "0"` |

**What breaks first in interviews:** Implementing QuickSelect cleanly on distinct elements and then freezing when the interviewer asks *"what if the array has 99% duplicate values, or the caller forbids mutating the input?"* Mentioning 3-way partitioning (which keeps duplicate blocks out of recursion) and min-heap $O(N \log K)$ for immutable/streaming inputs turns a trap into a strong-hire signal.

---

## 6. Interview Angles

### Rapid Problem-Trigger Reference

| Problem | Pattern | Click Moment / Gotcha |
| :--- | :--- | :--- |
| **Sort Colors** (`LC 75`) `⚡ T1` | Dutch National Flag | `mid` stays put when swapping `2` with `hi` |
| **Kth Largest Element** (`LC 215`) `⚡ T1` | QuickSelect / Min-Heap | QuickSelect is $O(N)$ avg; min-heap of size $K$ handles streams |
| **Merge Intervals** (`LC 56`) `🎯 T2` | Sort by `start` + Sweep | Update `end = max(end, next_end)`, not `next_end` blindly |
| **Meeting Rooms II** (`LC 253`) `🎯 T2` | Sort starts & ends / Min-Heap | Two-pointer sweep counts peak concurrent overlap |
| **Largest Number** (`LC 179`) `🎯 T2` | Custom Comparator | Compare `a + b` vs `b + a`; guard `[0, 0]` $\to$ `"0"` |
| **Maximum Gap** (`LC 164`) `🎯 T2` | Bucket Sort (Pigeonhole) | Allocate $N-1$ buckets; max gap spans an empty bucket |
| **Russian Doll Envelopes** (`LC 354`) `🎯 T2` | Sort `(w asc, h desc)` + LIS | Descending `h` prevents stacking equal-width envelopes |
| **Wiggle Sort II** (`LC 324`) | QuickSelect median + 3-way | Virtual index mapping `(1 + 2 * i) % (n \| 1)` |
| **Count of Range Sum / Reverse Pairs** (`LC 327` / `493`) | Merge Sort + 2-Ptr Pre-Merge | Count cross-half pairs *before* standard merge |

### Q1 (Easy): Why does Python use TimSort while Java uses Dual-Pivot QuickSort on primitives (`int[]`) and TimSort on objects?
- **Answer:** TimSort combines Merge Sort and Insertion Sort to exploit naturally sorted runs in real-world data, giving $O(N \log N)$ worst-case time, $O(N)$ best-case on sorted runs, and **stability** (preserving relative order of equal keys). For Java's `Object[]`, stability is mandatory because callers sort by multiple attributes sequentially. For `int[]`, two equal integers are indistinguishable, so stability adds zero value—allowing Java to use in-place Dual-Pivot QuickSort with zero $O(N)$ buffer allocation and tighter CPU cache locality.
- **Cross-questions to expect:**
  - *How does Counting Sort preserve stability?* $\to$ After building prefix sums of frequencies, placing elements while scanning the input **from right to left** ensures equal keys land in their original left-to-right order.
  - *Which comparison sort achieves both $O(N \log N)$ worst-case time and $O(1)$ auxiliary space?* $\to$ **HeapSort**, though its scattered heap jumps destroy spatial cache locality compared to QuickSort.
- **Trap:** Claiming QuickSort is $O(1)$ space—recursive stack frames still consume $O(\log N)$ average and $O(N)$ worst-case stack space.

### Q2 (Medium): Why is QuickSelect $O(N)$ average while QuickSort is $O(N \log N)$, and when does a Min-Heap beat QuickSelect?
- **Answer:** QuickSort recurses into **both** halves around the pivot, processing $N$ elements at each of $\log_2 N$ levels for $O(N \log N)$ total work. QuickSelect inspects the pivot index against `target = N - k` and recurses into **only one half**, so expected work decays geometrically ($N + N/2 + N/4 + \dots = 2N = O(N)$). However, QuickSelect mutates the array, requires random access (fails on streams), and hits $O(N^2)$ worst-case on adversarial inputs without 3-way partitioning or Median-of-Medians. Maintaining a min-heap of size $K$ takes $O(N \log K)$ worst-case, uses $O(K)$ memory, leaves inputs immutable, and works seamlessly over unbounded streams.
- **Cross-questions to expect:**
  - *How do you eliminate QuickSelect's $O(N^2)$ behavior on arrays full of identical values?* $\to$ Replace Lomuto's 2-way partition with a 3-way Dutch National Flag partition (`< pivot`, `== pivot`, `> pivot`); if `target` falls inside the middle `== pivot` band, return immediately.
- **Trap:** Forgetting that `find_kth_largest` needs `(len(nums) - k)` in 0-indexed ascending order, or passing the raw array to QuickSelect without copying when the caller forbids mutation.

### Q3 (Medium): How do you count inversions (`i < j` and `nums[i] > nums[j]`) or Reverse Pairs (`nums[i] > 2 * nums[j]`) in $O(N \log N)$ without a Fenwick tree?
- **Answer:** Augment Merge Sort. During `_merge(left, right)`, every element in `left` originally came strictly before every element in `right`. Whenever `right[j] < left[i]`, because `left` is sorted, all remaining elements `left[i:]` are also strictly greater than `right[j]`—so add `len(left) - i` inversions in $O(1)$. For asymmetric conditions like `nums[i] > 2 * nums[j]`, the ordering condition for counting differs from `<=` used for merging, so run a separate two-pointer sweep across sorted `left` and `right` **before** executing the standard merge.
- **Cross-questions to expect:**
  - *Why can't you count `nums[i] > 2 * nums[j]` inside the merge comparison itself?* $\to$ Because `left[i] > right[j]` can be true while `left[i] <= 2 * right[j]`, so placing `right[j]` would skip valid counts for later `left` elements unless you advance an independent pointer over `j`.
- **Trap:** Trying to modify QuickSort to count inversions—non-adjacent swaps destroy the relative index invariant.

### Q4 (Hard): How do you sort 100 GB of server logs on a single machine with 4 GB of RAM, and what breaks when scaling that to a distributed cluster?
- **Answer:** Use **External K-Way Merge Sort**: stream the 100 GB file in ~3 GB chunks (leaving headroom for overhead), sort each chunk in RAM, and flush $K \approx 34$ sorted runs to disk. Then open buffered read iterators on all $K$ runs and feed one head entry per run into a size-$K$ min-heap, popping the global minimum into the output stream and replenishing from that run's buffer ($O(N \log K)$ CPU, sequential disk I/O). Across a distributed cluster (MapReduce/Spark), workers sort local partitions and shuffle keys via range partitioning into reducers; the hardest failure mode is **key skew** (e.g., bursty timestamps overloading one reducer), fixed by running **reservoir sampling** across mappers first to compute balanced quantile split points.
- **Cross-questions to expect:**
  - *What if $K$ is huge (e.g., 10,000 tiny runs) so random disk seeks across $K$ files bottleneck throughput?* $\to$ Perform a **multi-pass K-way merge** (fan-in $B$, e.g., 16 or 32 runs per pass with large read buffers) to keep sequential I/O throughput high.
- **Trap:** Suggesting QuickSort on disk—random access across 100 GB of disk blocks triggers catastrophic page-fault thrashing.

---

## 7. Takeaways & Connections

- **Comparison sorting lower bound is $\Omega(N \log N)$**; break it only via key structure (`Counting`/`Radix`, $O(N+K)$) or partial rank queries (`QuickSelect`, $O(N)$ avg).
- **Randomize pivots (and use 3-way partitioning for heavy duplicates)** whenever implementing QuickSort/QuickSelect; **iterate backward** in Counting Sort to preserve stability.
- **Next:** [Two Pointers](02-two-pointers.md) turns sorted arrays into $O(N)$ pair and partition scans, and [Binary Search](04-binary-search.md) turns sorted order into $O(\log N)$ lookups.
- **Practice & Review:** [Sorting Problems](../04-practice/algorithms/01-sorting.md) · [Lab 01 — Dutch Flag & Partitioning](../labs/01_arrays_window_prefix.py) · [Heap Data Structure](../02-data-structures/10-heap.md) · [Pattern Recognition Master Sheet](../05-review/01-pattern-sheet.md)
