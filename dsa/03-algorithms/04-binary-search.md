---
module: "03 · Algorithms"
topic: "Binary Search & Search on Answer"
subtopic: "Monotone Predicates, Lower/Upper Bounds, Upper-Mid Loop Invariants, Rotated Arrays, Answer-Space Search, and 2D/Median Cuts"
prerequisites: ["01-sorting.md", "../02-data-structures/01-array.md"]
difficulty: "intermediate"
tags: ["binary-search", "lower-bound", "rotated-array", "binary-search-on-answer", "2d-matrix"]
status: "unread"
---
# Binary Search & Search on Answer

```mermaid
flowchart TD
    IN["Search Problem Over Ordered or Monotone Domain"] --> Q1{"Exact target match in sorted array?"}
    Q1 -->|"Yes"| EX["lo <= hi, hi = n - 1, mid ± 1"]
    Q1 -->|"No"| Q2{"Boundary, insertion point, or min/max feasible X?"}
    Q2 -->|"Yes (F..F T..T minimize)"| LB["lo < hi, hi = mid, lo = mid + 1"]
    Q2 -->|"Yes (T..T F..F maximize)"| UB["lo < hi, upper-mid (hi-lo+1)//2, lo = mid, hi = mid - 1"]
    Q2 -->|"No"| Q3{"Rotated sorted or local peak slope?"}
    Q3 -->|"Yes"| ROT["Check sorted half nums[lo] <= nums[mid] or compare mid vs hi"]
    Q3 -->|"2D Matrix / Partition Cut"| MAT["LC 74 flatten O(log MN) / LC 240 staircase / LC 4 partition cut"]
```

## 1. The Problem & Intuition

Linearly scanning $10^9$ candidates takes seconds and blows any coding-round time budget, even when each check is $O(1)$. Yet most search spaces carry hidden **monotonicity**: if speed `s = 6` bananas/hour finishes in time, then `s = 7, 8, ...` also finish in time; if `arr[mid] < target` in a sorted array, everything left of `mid` is also `< target`.

Binary search is therefore far broader than "lookup in a sorted array." It is **bisecting any monotone boolean predicate** across an interval `[lo, hi]`, discarding half the remaining domain on every probe in $\lceil \log_2(\text{hi} - \text{lo} + 1) \rceil$ steps. Even when an array is rotated or completely unsorted (as in *Find Peak Element* or *Koko Eating Bananas*), if a single local or feasibility test reliably rules out one side, binary search collapses $O(N)$ scans to $O(\log N)$ probes—or turns $O(N \cdot \text{range})$ optimization into $O(N \log(\text{range}))$.

---

## 2. First-Principles Mechanics & Invariants

### The Loop Invariant & Off-By-One Proof

Every bug-free binary search fixes the exact semantics of `[lo, hi]` **before** writing the `while` line:
1. **Invariant:** Whenever `lo` and `hi` are updated, the target (or boundary) still lies inside `[lo, hi]`.
2. **Strict Progress:** Every branch strictly shrinks `hi - lo` by at least `1` so the loop cannot stall when `hi == lo + 1`.

| Goal | `lo` Init | `hi` Init | Loop Guard | `mid` Formula | Feasible / Match Branch | Discard Branch | Return |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Exact Match** `⚡ T1` | `0` | `n - 1` | `lo <= hi` | `lo + (hi - lo) // 2` | `arr[mid] == target` $\to$ return `mid` | `lo = mid + 1` or `hi = mid - 1` | `-1` |
| **Lower Bound** (`arr[i] >= target`, `F..FT..T`) `⚡ T1` | `0` | `n` | `lo < hi` | `lo + (hi - lo) // 2` | `hi = mid` (keep `mid`) | `lo = mid + 1` | `lo` |
| **Upper Bound** (`arr[i] > target`) | `0` | `n` | `lo < hi` | `lo + (hi - lo) // 2` | `hi = mid` (when `arr[mid] > target`) | `lo = mid + 1` (when `<=`) | `lo` |
| **Minimize Answer** (`F..FT..T`) `⚡ T1` | tight min | tight max | `lo < hi` | `lo + (hi - lo) // 2` | `hi = mid` | `lo = mid + 1` | `lo` |
| **Maximize Answer** (`T..TF..F`) `🎯 T2` | tight min | tight max | `lo < hi` | **`lo + (hi - lo + 1) // 2`** | **`lo = mid`** | `hi = mid - 1` | `lo` |

**Why the Upper-Mid Rule Is Mandatory When `lo = mid`:** Suppose `lo = 4, hi = 5`. Floor division computes `mid = 4 + (5 - 4) // 2 = 4`. If `feasible(4)` is `True` and you execute `lo = mid`, `[lo, hi]` stays `[4, 5]` forever—an infinite loop! Adding `+ 1` (`mid = lo + (hi - lo + 1) // 2`) biases `mid` upward to `5`, so `lo = mid` advances `lo` to `5` (`lo == hi`, terminate) and `hi = mid - 1` drops `hi` to `4` (`lo == hi`, terminate).

**Why `mid = lo + (hi - lo) // 2`?** Python integers have arbitrary precision and never overflow, but in Java/C++ `(lo + hi) / 2` overflows 32-bit signed integers once `lo + hi > 2^31 - 1` (producing a negative index!). Writing `lo + (hi - lo) // 2` guarantees `mid` stays bounded inside `[lo, hi]`.

### Rotated Sorted Arrays & Peak Slopes

- **Search in Rotated Sorted Array (`LC 33`):** Splitting at `mid` partitions the rotated array into two halves where **at least one half is guaranteed sorted**. Test `nums[lo] <= nums[mid]` (note `<=` handles the 2-element case `lo == mid`!). If the left half `[lo..mid]` is sorted, check `nums[lo] <= target < nums[mid]` to decide whether to stay left (`hi = mid - 1`) or jump right (`lo = mid + 1`). If duplicates exist (`LC 81`) and `nums[lo] == nums[mid] == nums[hi]`, shrink both ends (`lo += 1; hi -= 1`), degrading worst-case to $O(N)$.
- **Find Minimum in Rotated Array (`LC 153`):** Compare `nums[mid]` against **`nums[hi]`**, never `nums[lo]`. Why? If `nums[mid] > nums[hi]`, the pivot drop strictly sits to the right of `mid` (`lo = mid + 1`). Otherwise `nums[mid] <= nums[hi]`, proving `mid` itself could be the minimum (`hi = mid`). Comparing against `nums[lo]` cannot distinguish `[1, 2, 3, 4, 5]` (unrotated, min at left) from `[3, 4, 5, 1, 2]` (rotated, min at right)!
- **Find Peak Element (`LC 162`):** Even with no global sort, comparing `nums[mid]` with `nums[mid + 1]` gives a local uphill slope: if `nums[mid] < nums[mid + 1]`, at least one peak is guaranteed in `[mid + 1, hi]` (the array ends at $-\infty$ boundary), so `lo = mid + 1`; else `hi = mid`.

### Binary Search on Answer & 2D / Partition Search

- **Search on Answer Checklist:** Identify (1) the **tightest provable bounds** `[lo, hi]` (in *Koko Eating Bananas*, `lo = 1, hi = max(piles)`; in *Split Array Largest Sum*, `lo = max(nums), hi = sum(nums)`—setting `lo = 0` or `1` breaks greedy `feasible()` when a single element exceeds `mid`!), (2) an $O(N)$ greedy `feasible(mid)` oracle, and (3) whether we minimize (`F..FT..T`) or maximize (`T..TF..F`).
- **2D Matrix (`LC 74` vs `LC 240`):** When every row's first element exceeds the previous row's last element (`LC 74`), the matrix is one flattened sorted 1D array of length `m * n`: map `mid` via `matrix[mid // n][mid % n]` in $O(\log(MN))$. When only rows and columns are individually sorted (`LC 240`), no 1D total order exists—use the $O(M + N)$ **staircase walk** starting at top-right `(0, n - 1)`.
- **Median of Two Sorted Arrays (`LC 4`, `💤 T3`):** Binary search the partition cut `i` in the **smaller** array `A` (`j = (m + n + 1) // 2 - i` in `B`) until `A_left <= B_right` and `B_left <= A_right` in $O(\log(\min(M, N)))$.

---

## 3. Worked Step-by-Step Trace

### Trace A: Lower Bound (`mid = lo + (hi - lo) // 2`) on `arr = [1, 2, 4, 4, 4, 7]`, `target = 4`

We seek the first index where `arr[i] >= 4`. Initialize `lo = 0`, `hi = 6` (`len(arr)` because answer can be `6` if all elements `< 4`). Loop runs while `lo < hi`:

| Iter | `[lo, hi]` | `mid = lo + (hi - lo) // 2` | `arr[mid]` | Predicate `arr[mid] < 4` | Update | Invariant Interpretation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | `[0, 6]` | `0 + (6 - 0) // 2 = 3` | `4` | `4 < 4` is `False` | `hi = 3` | `arr[3] >= 4`, keep `3` as candidate |
| **2** | `[0, 3]` | `0 + (3 - 0) // 2 = 1` | `2` | `2 < 4` is `True` | `lo = 2` | Indices `<= 1` cannot be `>= 4` |
| **3** | `[2, 3]` | `2 + (3 - 2) // 2 = 2` | `4` | `4 < 4` is `False` | `hi = 2` | `arr[2] >= 4`, keep `2` |
| **End** | `[2, 2]` | — | — | `lo == hi == 2` | Return **`2`** | First `4` is at index `2`! |

### Trace B: Binary Search on Answer — `Koko Eating Bananas`

Input: `piles = [3, 6, 7, 11]`, `h = 8`. Bounds: `lo = 1`, `hi = max(piles) = 11`. Predicate `feasible(s)`: `sum((p + s - 1) // s for p in piles) <= 8`.

| Iter | `lo` | `hi` | `mid = lo + (hi - lo) // 2` | Hours = $\sum \lceil p / \text{mid} \rceil$ | `feasible(mid)` | Action |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | `1` | `11` | `1 + 10 // 2 = 6` | `1 + 1 + 2 + 2 = 6 <= 8` | `True` | `hi = 6` (`6` is feasible; try slower) |
| **2** | `1` | `6` | `1 + 5 // 2 = 3` | `1 + 2 + 3 + 4 = 10 > 8` | `False` | `lo = 4` (`3` is too slow) |
| **3** | `4` | `6` | `4 + 2 // 2 = 5` | `1 + 2 + 2 + 3 = 8 <= 8` | `True` | `hi = 5` |
| **4** | `4` | `5` | `4 + 1 // 2 = 4` | `1 + 2 + 2 + 3 = 8 <= 8` | `True` | `hi = 4` (`lo == hi == 4` $\to$ return **`4`**) |

### Trace C: Rotated Sorted Array Search on `nums = [4, 5, 6, 7, 0, 1, 2]`, `target = 0`

| Iter | `lo` | `hi` | `mid` (`nums[mid]`) | Sorted Half Check (`nums[lo] <= nums[mid]`) | Range Check & Move |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | `0` (`4`) | `6` (`2`) | `3` (`7`) | `4 <= 7` $\to$ Left `[4, 5, 6, 7]` sorted | Is `4 <= 0 < 7`? `False` $\to$ `lo = 4` |
| **2** | `4` (`0`) | `6` (`2`) | `5` (`1`) | `0 <= 1` $\to$ Left `[0, 1]` sorted | Is `0 <= 0 < 1`? `True` $\to$ `hi = 4` |
| **3** | `4` (`0`) | `4` (`0`) | `4` (`0`) | `nums[4] == 0` | Return **`4`** |

---

## 4. Minimal Code Pattern

```python
from typing import Callable


def binary_search(arr: list[int], target: int) -> int:
    """Standard exact match: returns index or -1."""
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = lo + (hi - lo) // 2
        if arr[mid] == target:
            return mid
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def lower_bound(arr: list[int], target: int) -> int:
    """First index i in [0, len(arr)] where arr[i] >= target."""
    lo, hi = 0, len(arr)
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def upper_bound(arr: list[int], target: int) -> int:
    """First index i in [0, len(arr)] where arr[i] > target."""
    lo, hi = 0, len(arr)
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if arr[mid] <= target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def binary_search_maximize(lo: int, hi: int, feasible: Callable[[int], bool]) -> int:
    """Largest x in [lo, hi] where feasible(x) is True (uses upper-mid)."""
    while lo < hi:
        mid = lo + (hi - lo + 1) // 2
        if feasible(mid):
            lo = mid
        else:
            hi = mid - 1
    return lo


def search_rotated(nums: list[int], target: int) -> int:
    """Search target in rotated distinct sorted array in O(log N)."""
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = lo + (hi - lo) // 2
        if nums[mid] == target:
            return mid
        if nums[lo] <= nums[mid]:  # left half sorted
            if nums[lo] <= target < nums[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:  # right half sorted
            if nums[mid] < target <= nums[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    return -1


def find_min_rotated(nums: list[int]) -> int:
    """Find minimum in rotated distinct sorted array: compare mid against hi."""
    lo, hi = 0, len(nums) - 1
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if nums[mid] > nums[hi]:
            lo = mid + 1
        else:
            hi = mid
    return nums[lo]


def min_eating_speed(piles: list[int], h: int) -> int:
    """Koko Eating Bananas: O(N log(max(piles)))."""
    lo, hi = 1, max(piles)
    while lo < hi:
        mid = lo + (hi - lo) // 2
        hours = sum((p + mid - 1) // mid for p in piles)
        if hours <= h:
            hi = mid
        else:
            lo = mid + 1
    return lo


def split_array(nums: list[int], k: int) -> int:
    """Split Array Largest Sum / Ship Packages: tight lower bound max(nums)."""
    def feasible(cap: int) -> bool:
        groups, curr = 1, 0
        for x in nums:
            if curr + x > cap:
                groups += 1
                curr = 0
            curr += x
        return groups <= k

    lo, hi = max(nums), sum(nums)
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if feasible(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def search_matrix_flattened(matrix: list[list[int]], target: int) -> bool:
    """LC 74: globally sorted rows flattened to O(log(M * N))."""
    if not matrix or not matrix[0]:
        return False
    m, n = len(matrix), len(matrix[0])
    lo, hi = 0, m * n - 1
    while lo <= hi:
        mid = lo + (hi - lo) // 2
        val = matrix[mid // n][mid % n]
        if val == target:
            return True
        if val < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return False


def search_matrix_staircase(matrix: list[list[int]], target: int) -> bool:
    """LC 240: row & col sorted only -> top-right staircase in O(M + N)."""
    if not matrix or not matrix[0]:
        return False
    r, c = 0, len(matrix[0]) - 1
    while r < len(matrix) and c >= 0:
        if matrix[r][c] == target:
            return True
        if matrix[r][c] > target:
            c -= 1
        else:
            r += 1
    return False


def find_median_sorted_arrays(a: list[int], b: list[int]) -> float:
    """LC 4: partition cut on smaller array in O(log(min(M, N)))."""
    if len(a) > len(b):
        a, b = b, a
    m, n = len(a), len(b)
    half = (m + n + 1) // 2
    lo, hi = 0, m
    while lo <= hi:
        i = lo + (hi - lo) // 2
        j = half - i
        a_left = a[i - 1] if i > 0 else float("-inf")
        a_right = a[i] if i < m else float("inf")
        b_left = b[j - 1] if j > 0 else float("-inf")
        b_right = b[j] if j < n else float("inf")
        if a_left <= b_right and b_left <= a_right:
            if (m + n) % 2 == 1:
                return float(max(a_left, b_left))
            return (max(a_left, b_left) + min(a_right, b_right)) / 2.0
        if a_left > b_right:
            hi = i - 1
        else:
            lo = i + 1
    return 0.0
```

Drill full problem sets in [Binary Search Problems](../04-practice/algorithms/04-binary-search.md) and Python's `bisect` module notes in [Complexity & Python Toolkit](../01-foundations/02-complexity-and-python.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode / Edge Case | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **`lo = mid` with floor-mid** | Infinite loop when `hi == lo + 1` | `mid` rounds down to `lo`, leaving `[lo, hi]` unchanged | Use upper-mid `lo + (hi - lo + 1) // 2` whenever a branch sets `lo = mid` |
| **`hi = mid - 1` on lower bound** | Skips the valid boundary index | Discards `mid` even though `arr[mid] >= target` holds | Use `hi = mid` paired with `lo < hi` |
| **`hi = len(arr) - 1` in `lower_bound`** | Never returns `len(arr)` when all elements `< target` | Insertion point can sit one past the end | Initialize `hi = len(arr)` for insertion/bound templates |
| **Loose `lo` in Answer Search** | `feasible(mid)` breaks on heavy elements | Setting `lo = 0` or `1` when `Split Array` requires `cap >= max(nums)` | Prove exact tight bounds: `lo = max(nums)`, `hi = sum(nums)` |
| **Comparing `nums[mid]` to `nums[lo]` in `find_min_rotated`** | Returns wrong value on already-sorted (unrotated) input | `[1, 2, 3]` has `nums[mid] >= nums[lo]`, matching rotated `[3, 4, 5, 1, 2]` | Always compare `nums[mid]` against `nums[hi]` |
| **`nums[lo] < nums[mid]` (strict `<`) in `search_rotated`** | Wrong branch on 2-element subarray (`lo == mid`) | When `lo == mid`, left side is trivially sorted of size 1 | Use `nums[lo] <= nums[mid]` |
| **Applying binary search to non-monotone predicate** | Silently returns arbitrary local answer | `feasible(x)` flips `T -> F -> T` or `F -> T -> F` | Verify global monotonicity before writing a single line of search |
| **Rotated array with duplicates (`LC 81`)** | Misses target when `nums[lo] == nums[mid] == nums[hi]` | Cannot identify sorted half from endpoints alone | Add `lo += 1; hi -= 1` fallback (note $O(N)$ worst-case complexity) |

**What breaks first in interviews:** Mixing `lo <= hi` with `hi = mid` (infinite loop on exit), forgetting upper-mid when maximizing (`lo = mid`), and under-specifying `lo = 0` instead of `lo = max(weights)` in *Capacity to Ship / Split Array*.

---

## 6. Interview Angles

### Rapid Problem-Trigger Reference

| Problem | Variant | Click Moment / Gotcha |
| :--- | :--- | :--- |
| **Binary Search** (`LC 704`) `⚡ T1` | Exact Match | `lo <= hi`, `mid = lo + (hi - lo) // 2`, return `-1` on exit |
| **First Bad Version** (`LC 278`) `⚡ T1` | Lower Bound | `lo = 1, hi = n`; `lo < hi`, keep `hi = mid` |
| **Search in Rotated Array** (`LC 33`) `⚡ T1` | Rotated | `nums[lo] <= nums[mid]` checks whether left half is sorted |
| **Find Min in Rotated** (`LC 153`) `⚡ T1` | Rotated Bound | Compare `nums[mid]` to `nums[hi]` (`>` $\to$ `lo = mid + 1`, else `hi = mid`) |
| **Koko Eating Bananas** (`LC 875`) `⚡ T1` | BS on Answer | `lo = 1, hi = max(piles)`; ceiling division `(p + mid - 1) // mid` |
| **Capacity to Ship / Split Array** (`LC 1011` / `410`) `🎯 T2` | BS on Answer | `lo = max(nums), hi = sum(nums)` (tight lower bound!) |
| **Find Peak Element** (`LC 162`) `🎯 T2` | Local Slope | Compare `nums[mid]` with `nums[mid + 1]` in `lo < hi` |
| **Search 2D Matrix I / II** (`LC 74` / `240`) | Flatten vs Staircase | `LC 74` is $O(\log MN)$ binary search; `LC 240` is $O(M+N)$ staircase |
| **Median of Two Sorted Arrays** (`LC 4`) `💤 T3` | Partition Cut | Binary search smaller array; `maxL <= minR` across cut with $\pm\infty$ sentinels |

### Q1 (Easy): Explain when to use `lo <= hi` vs `lo < hi`, why `mid = lo + (hi - lo) // 2`, and when you need `(hi - lo + 1) // 2`.
- **Answer:** Use `lo <= hi` with `hi = n - 1` when searching for an **exact element** and returning immediately inside the loop (`mid ± 1`, returning `-1` if `lo > hi`). Use `lo < hi` when finding a **boundary or optimal answer** inside `[lo, hi]` so the interval shrinks down to a single survivor `lo == hi` (`return lo`). Always write `lo + (hi - lo) // 2` to avoid 32-bit signed integer overflow in languages like Java/C++. Whenever your boundary update keeps `lo = mid` (for example, maximizing a feasible value), you must pair it with the upper-mid `lo + (hi - lo + 1) // 2`, otherwise `hi == lo + 1` causes `mid == lo` and loops forever.
- **Cross-questions to expect:**
  - *Why does `lower_bound` initialize `hi = len(arr)` instead of `len(arr) - 1`?* $\to$ Because the insertion point for a target strictly larger than every element is `len(arr)`, which must lie inside the initial search interval `[0, len(arr)]`.
- **Trap:** Copying `hi = mid` from a lower-bound template into a `while lo <= hi:` loop—once `lo == hi == target_idx`, `hi = mid` never shrinks and hangs forever.

### Q2 (Medium): In *Find Minimum in Rotated Sorted Array*, why compare `nums[mid]` with `nums[hi]` rather than `nums[lo]`, and how do duplicates (`LC 154`) break the $O(\log N)$ bound?
- **Answer:** On a distinct rotated array, `nums[mid] > nums[hi]` unambiguously proves a wrap-around drop lies strictly to the right of `mid`, so `lo = mid + 1` is lossless; `nums[mid] <= nums[hi]` guarantees the minimum cannot lie strictly past `mid` inside `(mid, hi]`, so `hi = mid` is safe. By contrast, `nums[mid] >= nums[lo]` holds **both** on `[1, 2, 3, 4, 5]` (where min is on the left) and `[3, 4, 5, 1, 2]` (where min is on the right), making `nums[lo]` useless without extra checks. When duplicates exist (`[2, 2, 2, 0, 2]`), `nums[mid] == nums[hi]` cannot tell which side holds `0`, forcing `hi -= 1` one step at a time and degrading worst-case runtime to $O(N)$.
- **Cross-questions to expect:**
  - *If duplicates are present in `LC 154`, should you decrement `hi -= 1` or also increment `lo += 1`?* $\to$ Decrementing `hi -= 1` alone preserves correctness even without checking `lo` (Wait: if `nums[mid] == nums[hi]`, dropping `hi` cannot lose the unique min value since `nums[mid]` still holds a copy of that value!).
- **Trap:** Returning `nums[mid]` instead of `nums[lo]` after `while lo < hi:` terminates, or comparing against `nums[lo]`.

### Q3 (Medium): How do you apply Binary Search to an optimization problem (*Koko Eating Bananas*, *Split Array Largest Sum*) or an unsorted array (*Find Peak Element*)?
- **Answer:** Binary search requires a **monotone predicate**, not a sorted array. In answer-space problems, ask whether verifying a candidate answer `x` is fast (typically an $O(N)$ greedy pass `feasible(x)`) and whether `feasible` flips once (`F...F T...T` or `T...T F...F`). Tightly bound `[lo, hi]`, verify `feasible(mid)`, and narrow the range for $O(N \log(\text{hi} - \text{lo}))$ total time. In *Find Peak Element*, adjacent elements differ (`nums[i] != nums[i+1]`), so comparing `nums[mid]` with `nums[mid + 1]` reveals an uphill side bounded by $-\infty$ outside the array—guaranteeing at least one peak inside the kept half.
- **Cross-questions to expect:**
  - *Can you binary search over floating-point answers (e.g., `Sqrt` to $10^{-6}$ precision or cutting ribbons)?* $\to$ Yes: run a fixed number of iterations (e.g., `for _ in range(100):`, shrinking range by $2^{-100} \approx 10^{-30}$) instead of `while hi - lo > eps:` to avoid floating-point ULP precision stalls!
- **Trap:** Using `while lo < hi:` on floating-point numbers (`lo = mid` / `hi = mid` can stall once precision rounds `(lo + hi) / 2` to `lo`).

### Q4 (Hard): Derive the partition invariant for *Median of Two Sorted Arrays* (`LC 4`) in $O(\log(\min(M, N)))$ time.
- **Answer:** Combining `A` (length $m \le n$) and `B` (length $n$) puts `half = (m + n + 1) // 2` elements into the combined left half. Picking `i` elements from `A` forces `j = half - i` elements from `B`. Because both halves are internally sorted, the cut is valid iff every element on the left is $\le$ every element on the right: `a[i - 1] <= b[j]` and `b[j - 1] <= a[i]` (using $\pm\infty$ sentinels at indices `0` and `m`/`n`). If `a[i - 1] > b[j]`, `i` is too large so move `hi = i - 1`; otherwise `lo = i + 1`. Because we only search `i` across `[0, m]` on the shorter array, runtime is $O(\log(\min(M, N)))$ with $O(1)$ space.
- **Cross-questions to expect:**
  - *Why set `half = (m + n + 1) // 2` instead of `(m + n) // 2`?* $\to$ For odd $m + n$, putting the extra middle element on the left lets the odd branch simply return `max(a_left, b_left)` without special-casing `min(a_right, b_right)`.
- **Trap:** Binary searching on the larger array so `j = half - i` becomes negative or exceeds `len(b)`.

---

## 7. Takeaways & Connections

- **Binary search bisects any monotone boolean predicate** in $O(\log N)$ probes—anchor `[lo, hi]` and align `<` vs `<=` with `hi = mid` vs upper-mid.
- **Rotated and peak arrays rely on local structural invariants**, while **Binary Search on Answer** pairs tight `[lo, hi]` bounds with an $O(N)$ greedy check.
- **Next:** [Recursion & Call-Stack Contracts](05-recursion.md) introduces the call-stack frame model and Master Theorem divide-and-conquer recurrences (`T(n) = T(n/2) + O(1)`).
- **Practice & Related:** [Binary Search Problems](../04-practice/algorithms/04-binary-search.md) · [Lab 05 — Binary Search, Backtracking & DP](../labs/05_binary_search_backtrack_dp.py) · [Sorting & QuickSelect](01-sorting.md) · [Pattern Recognition Master Sheet](../05-review/01-pattern-sheet.md)
