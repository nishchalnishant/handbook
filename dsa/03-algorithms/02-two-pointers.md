---
module: "03 · Algorithms"
topic: "Two Pointers"
subtopic: "Converging Opposite-End Scans, Floyd's Fast/Slow Pointers, Same-Direction Write Pointers, and Monotonic Discard Proofs"
prerequisites: ["01-sorting.md", "../02-data-structures/01-array.md", "../02-data-structures/07-linked-list.md"]
difficulty: "beginner"
tags: ["two-pointers", "floyd-cycle", "3sum", "in-place", "partition"]
status: "unread"
---
# Two Pointers

```mermaid
flowchart TD
    IN["Linear Sequence / Linked List Problem"] --> Q1{"Sorted array or pair optimization from ends?"}
    Q1 -->|"Yes"| CONV["Converging Opposite-End Pointers (lo=0, hi=n-1)"]
    Q1 -->|"No"| Q2{"Linked list cycle, middle, or Nth-from-end?"}
    Q2 -->|"Yes"| FS["Fast / Slow Pointers (Floyd Tortoise & Hare)"]
    Q2 -->|"No"| Q3{"In-place filter, deduplication, or partition?"}
    Q3 -->|"Yes"| SD["Same-Direction Read / Write Pointers"]
    Q3 -->|"No (unsorted pair lookup)"| HM["Use Hash Map O(N) Time / O(N) Space"]
```

## 1. The Problem & Intuition

Scanning every pair $(i, j)$ in an array takes $O(N^2)$ comparisons because the inner loop ignores everything the outer loop already learned. When data is **sorted** (or when an extreme boundary controls the objective, like height in *Container With Most Water*), two indices moving monotonically eliminate entire rows or columns of candidate pairs in $O(1)$ per step. Because neither pointer ever reverses direction, total pointer movements cannot exceed $N$ (or $2N$), compressing $O(N^2)$ work into $O(N)$ time and $O(1)$ space.

Every valid two-pointer algorithm rests on a **one-line discard proof**: before you advance `lo += 1` or `hi -= 1`, you must be able to prove that every pair involving the discarded element is either strictly worse than what you already saw or mathematically incapable of hitting the target. Whenever you cannot state that proof—for example, on an unsorted array without sorting first—two pointers will silently skip valid answers.

---

## 2. First-Principles Mechanics & Invariants

### The Three Two-Pointer Variants

| Variant | Pointer Setup | Core Invariant | Complexity | Canonical Problems |
| :--- | :--- | :--- | :--- | :--- |
| **1. Converging (Opposite Ends)** `⚡ T1` | `lo = 0`, `hi = n - 1` | Every discarded outer index cannot form a better/valid pair with anything in `[lo, hi]` | $O(N)$ ($O(N^2)$ in 3Sum) / $O(1)$ | Two Sum II, 3Sum, Container With Most Water, Trapping Rain Water, Valid Palindrome II |
| **2. Fast / Slow (Floyd's)** `🎯 T2` | `slow = head`, `fast = head` | Speed differential (2:1 or fixed $k$-gap) measures structure without storing visited nodes | $O(N)$ / $O(1)$ | Linked List Cycle I & II, Middle of List, Happy Number, Find Duplicate Number |
| **3. Same-Direction (Read / Write)** `⚡ T1` | `write = 0`, `read = 0..n-1` | `nums[:write]` is finalized valid output; `read` inspects each element once | $O(N)$ / $O(1)$ | Remove Duplicates Sorted, Move Zeroes, Sort Colors (3-way) |

### Converging Discard Proofs

1. **Sorted Pair Sum (`arr[lo] + arr[hi]` vs `target`):** Suppose `arr[lo] + arr[hi] < target`. Because `arr` is sorted, for every $j \in (\text{lo}, \text{hi})$, $\text{arr}[\text{lo}] + \text{arr}[j] \le \text{arr}[\text{lo}] + \text{arr}[\text{hi}] < \text{target}$. No remaining partner for `lo` can ever reach `target`, so advancing `lo += 1` discards zero valid pairs. Symmetrically, if the sum exceeds `target`, `hi -= 1` discards zero valid pairs.
2. **Container With Most Water (`area = min(h[lo], h[hi]) * (hi - lo)`):** Suppose `h[lo] < h[hi]`. Any inner partner $j < \text{hi}$ decreases the width $(j - \text{lo}) < (\text{hi} - \text{lo})$ while height remains capped at $\min(h[\text{lo}], h[j]) \le h[\text{lo}]$. Thus moving the *taller* pointer can strictly **never** increase area; only advancing the shorter side (`lo += 1`) can find a taller wall that compensates for lost width.
3. **Trapping Rain Water (`l_max`, `r_max`):** Water above index $i$ equals $\max(0, \min(\text{leftMax}(i), \text{rightMax}(i)) - h[i])$. If `l_max <= r_max`, then for `lo`, its true right-side ceiling is at least `r_max >= l_max`, so $\min(\text{trueLeftMax}, \text{trueRightMax}) = \text{l\_max}$ is **already determined** without scanning the unknown middle!

### Why Floyd's Cycle Entry Reset Works (Algebraic Proof)

Let $F$ be the number of edges from `head` to the cycle entry node, $C$ be the cycle length, and $a$ be the distance past the cycle entry where `slow` (1 step/iter) and `fast` (2 steps/iter) first meet inside the cycle. At meeting time after $t$ steps:
- `slow` traveled $t = F + a$ edges.
- `fast` traveled $2t = F + a + kC$ edges for some integer $k \ge 1$.

Subtracting the two gives $F + a = kC$, or:

$$F = kC - a = (k - 1)C + (C - a)$$

Resetting `slow` to `head` and advancing **both** pointers 1 step at a time means after $F$ steps `slow` lands at the cycle entry, while `fast` (starting $a$ steps past the entry) advances $F \equiv C - a \pmod C$ steps and lands at **the exact same cycle entry node**.

---

## 3. Worked Step-by-Step Trace

### Trace A: Converging `3Sum` with Duplicate Skipping

Input: `nums = [-1, 0, 1, 2, -1, -4]` $\xrightarrow{\text{sort}}$ `[-4, -1, -1, 0, 1, 2]`. Target sum is `0`.

| Anchor `i` (`nums[i]`) | `lo` (`nums[lo]`) | `hi` (`nums[hi]`) | Sum | Decision & Dedup Rule | `result` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `0` (`-4`) | `1` (`-1`) | `5` (`2`) | `-3 < 0` | `lo += 1` until `lo == 5` (no match) | `[]` |
| `1` (`-1`) | `2` (`-1`) | `5` (`2`) | `0 == 0` | Record `[-1, -1, 2]`; skip dups; `lo=3, hi=4` | `[[-1, -1, 2]]` |
| `1` (`-1`) | `3` (`0`) | `4` (`1`) | `0 == 0` | Record `[-1, 0, 1]`; `lo=4, hi=3` $\to$ stop | `[[-1, -1, 2], [-1, 0, 1]]` |
| `2` (`-1`) | — | — | — | `nums[2] == nums[1]` $\to$ **skip duplicate anchor!** | `[[-1, -1, 2], [-1, 0, 1]]` |
| `3` (`0`) | `4` (`1`) | `5` (`2`) | `3 > 0` | `hi -= 1` $\to$ `lo == hi` stop (`nums[3] > 0` early break) | `[[-1, -1, 2], [-1, 0, 1]]` |

### Trace B: Floyd's Cycle Detection & Entry on `3 -> 2 -> 0 -> -4 -> (back to 2)`

Here $F = 1$ (node `3` to `2`), cycle `2 -> 0 -> -4 -> 2` has $C = 3$.

- **Phase 1 (Meet inside cycle, 1 vs 2 steps):**
  - Start: `slow = 3`, `fast = 3`
  - Step 1: `slow = 2`, `fast = 0`
  - Step 2: `slow = 0`, `fast = 2`
  - Step 3: `slow = -4`, `fast = -4` $\to$ **Meet at `-4`** ($a = 2$ steps past entry `2`).
- **Phase 2 (Reset `slow = 3`, both step by 1):**
  - Step 1: `slow = 2`, `fast` moves from `-4` $\to$ `2` $\to$ **Meet at `2` (cycle entry!)**. Check algebra: $F = 1$, $C - a = 3 - 2 = 1$.

---

## 4. Minimal Code Pattern

```python
from typing import Optional


class ListNode:
    def __init__(self, val: int = 0, nxt: Optional["ListNode"] = None) -> None:
        self.val = val
        self.next = nxt


def two_sum_sorted(nums: list[int], target: int) -> tuple[int, int]:
    """Converging pointers on sorted array: O(N) time, O(1) space."""
    lo, hi = 0, len(nums) - 1
    while lo < hi:
        s = nums[lo] + nums[hi]
        if s == target:
            return lo, hi
        if s < target:
            lo += 1
        else:
            hi -= 1
    return -1, -1


def three_sum(nums: list[int]) -> list[list[int]]:
    """Sort + anchor + converging scan with multi-level deduplication: O(N^2)."""
    nums = sorted(nums)
    result: list[list[int]] = []
    n = len(nums)
    for i in range(n - 2):
        if nums[i] > 0:
            break  # smallest value > 0 cannot sum to 0
        if i > 0 and nums[i] == nums[i - 1]:
            continue  # skip duplicate anchor
        lo, hi = i + 1, n - 1
        while lo < hi:
            s = nums[i] + nums[lo] + nums[hi]
            if s == 0:
                result.append([nums[i], nums[lo], nums[hi]])
                while lo < hi and nums[lo] == nums[lo + 1]:
                    lo += 1
                while lo < hi and nums[hi] == nums[hi - 1]:
                    hi -= 1
                lo += 1
                hi -= 1
            elif s < 0:
                lo += 1
            else:
                hi -= 1
    return result


def max_area(height: list[int]) -> int:
    """Container With Most Water: discard shorter wall in O(N)."""
    lo, hi = 0, len(height) - 1
    best = 0
    while lo < hi:
        best = max(best, min(height[lo], height[hi]) * (hi - lo))
        if height[lo] < height[hi]:
            lo += 1
        else:
            hi -= 1
    return best


def trap_rain_water(height: list[int]) -> int:
    """Trapping Rain Water in O(N) time, O(1) space using converging bounds."""
    if not height:
        return 0
    lo, hi = 0, len(height) - 1
    l_max, r_max = height[lo], height[hi]
    water = 0
    while lo < hi:
        if l_max <= r_max:
            lo += 1
            l_max = max(l_max, height[lo])
            water += l_max - height[lo]
        else:
            hi -= 1
            r_max = max(r_max, height[hi])
            water += r_max - height[hi]
    return water


def find_middle(head: Optional[ListNode]) -> Optional[ListNode]:
    """Upper-middle node for even lengths; exact middle for odd."""
    slow = fast = head
    while fast and fast.next:
        slow = slow.next  # type: ignore[union-attr]
        fast = fast.next.next
    return slow


def detect_cycle_start(head: Optional[ListNode]) -> Optional[ListNode]:
    """Floyd's cycle entry in O(N) time, O(1) space."""
    slow = fast = head
    while fast and fast.next:
        slow = slow.next  # type: ignore[union-attr]
        fast = fast.next.next
        if slow is fast:
            slow = head
            while slow is not fast:
                slow = slow.next  # type: ignore[union-attr]
                fast = fast.next  # type: ignore[union-attr]
            return slow
    return None


def remove_duplicates_sorted(nums: list[int]) -> int:
    """Same-direction read/write pointers returning new unique length."""
    if not nums:
        return 0
    write = 1
    for read in range(1, len(nums)):
        if nums[read] != nums[read - 1]:
            nums[write] = nums[read]
            write += 1
    return write


def move_zeroes(nums: list[int]) -> None:
    """In-place stable compaction of non-zeros to front."""
    write = 0
    for read in range(len(nums)):
        if nums[read] != 0:
            nums[write], nums[read] = nums[read], nums[write]
            write += 1
```

Practice walkthroughs live in [Two Pointers Problems](../04-practice/algorithms/02-two-pointers.md) and [Linked Lists](../02-data-structures/07-linked-list.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode / Edge Case | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Converging scan on unsorted input** | Silently misses valid pairs | Monotonicity assumption fails | Sort first ($O(N \log N)$) or use a hash map ($O(N)$ time / space) if indices must stay original |
| **`while lo <= hi` on pair search** | Pairs element `nums[lo]` with itself | Allows `lo == hi` as a two-element pair | Use `while lo < hi` when indices must be distinct; use `<=` only for single-element checks like binary search or midpoint palindromes |
| **Incomplete duplicate skipping in 3Sum / 4Sum** | Duplicate triplets like `[-1, 0, 1]` or `[0, 0, 0]` repeat | Skipped anchor `i` but forgot inner `lo`/`hi` skip (or vice versa) | Guard anchor (`i > 0 and nums[i] == nums[i-1]`) **and** advance `lo`/`hi` past equal neighbors after recording |
| **3Sum complexity misstated as $O(N)$** | Interviewer flags complexity error | Outer anchor loop runs $N$ times over an $O(N)$ inner scan | State **$O(N^2)$ time** ($O(N \log N)$ sort + $O(N^2)$ scan) and $O(\log N)$ or $O(N)$ sorting space |
| **Missing `fast.next` null guard** | `AttributeError: 'NoneType' has no attribute 'next'` | `fast` is valid at the tail, so `fast.next.next` crashes | Always guard `while fast and fast.next:` |
| **Phase-2 Floyd reset wrong speed/pointer** | Loops infinitely or returns wrong node | Advancing `fast` by 2 instead of 1 after meeting | Reset one pointer to `head` and advance **both** by 1 step |
| **Wrong `write` return off-by-one** | Drops last unique element or returns wrong count | Returning `write` when `write` tracks last-written index vs next-free slot | Initialize `write = 1` (next free slot) so `write` equals the final length |

**What breaks first in interviews:** Duplicate skipping on inputs like `[0, 0, 0, 0]` or `[-2, 0, 0, 2, 2]` in `3Sum`, and conflating `lo < hi` (distinct pair pointers) with `lo <= hi`. Always trace `[0, 0, 0, 0]` before declaring your 3Sum dry run complete.

---

## 6. Interview Angles

### Rapid Problem-Trigger Reference

| Problem | Variant | Click Moment / Gotcha |
| :--- | :--- | :--- |
| **Two Sum II** (`LC 167`) `⚡ T1` | Converging | Sorted input unlocks $O(1)$ space vs hash map; check 1-based indexing |
| **3Sum / 4Sum** (`LC 15` / `18`) `⚡ T1` | Sort + Converging | Skip duplicates at every fixed anchor **and** both inner pointers |
| **Container With Most Water** (`LC 11`) `⚡ T1` | Converging | Always advance the shorter side |
| **Trapping Rain Water** (`LC 42`) `⚡ T1` | Converging / Stack | Two-pointer $O(1)$ space advances smaller of `l_max`, `r_max` |
| **Valid Palindrome II** (`LC 680`) | Converging | On first mismatch, test skipping `lo` **or** skipping `hi` (`is_pal(lo+1, hi) or is_pal(lo, hi-1)`) |
| **Linked List Cycle II** (`LC 142`) `🎯 T2` | Fast / Slow | Meet point $\ne$ cycle start; reset one pointer to `head` and step by 1 |
| **Remove Duplicates Sorted** (`LC 26`) `⚡ T1` | Same-Direction | `write` advances only on `nums[read] != nums[read - 1]` |

### Q1 (Easy): Two Sum takes an unsorted array and asks for indices, whereas Two Sum II takes a sorted array. Why do the optimal solutions differ?
- **Answer:** On an unsorted array, sorting first costs $O(N \log N)$ and scrambles original indices (requiring `(val, idx)` tuples and $O(N)$ extra space anyway), whereas a single-pass hash map finds complements in $O(N)$ time and $O(N)$ space. On an already-sorted array, converging two pointers exploit monotonicity to run in $O(N)$ time with **$O(1)$ auxiliary space**, beating the hash map on memory without sacrificing runtime.
- **Cross-questions to expect:**
  - *What if you have 10 million integers sorted on disk or tight memory constraints?* $\to$ Two pointers use $O(1)$ memory and sequential boundary scans; a hash map for 10M entries burns hundreds of MBs in bucket overhead.
- **Trap:** Using two pointers on unsorted input without sorting, or forgetting to preserve original indices if sorting a copy.

### Q2 (Medium): In *Container With Most Water*, how do you prove that moving the shorter wall inward can never skip the global maximum?
- **Answer:** At pointers `(lo, hi)` with `h[lo] <= h[hi]`, the current area is $h[\text{lo}] \cdot (\text{hi} - \text{lo})$. Every other pair anchored at `lo` with an interior index $j \in (\text{lo}, \text{hi})$ has strictly smaller width $(j - \text{lo}) < (\text{hi} - \text{lo})$ and height $\min(h[\text{lo}], h[j]) \le h[\text{lo}]$, so its area is strictly smaller than the current area. Because `lo` has already achieved its best possible partner at `hi`, discarding `lo` (`lo += 1`) is mathematically lossless.
- **Cross-questions to expect:**
  - *What if `h[lo] == h[hi]`?* $\to$ Moving either pointer (or even both, though moving one suffices and keeps code clean) is safe, because neither `lo` nor `hi` can ever achieve a strictly taller bounding height with a narrower partner inside `(lo, hi)`! (Actually wait: if `h[lo] == h[hi]`, can `lo` pair with some interior `j`? Its height is still $\le h[\text{lo}]$ and width is smaller! So *both* `lo` and `hi` have seen their best possible area when paired with each other.)
- **Trap:** Claiming "we move the shorter wall hoping the next wall is taller" as a heuristic rather than proving all discarded pairs are strictly dominated.

### Q3 (Hard): Compare the Two-Pointer $O(1)$-space approach and the Monotonic Stack approach for *Trapping Rain Water*. When does each win?
- **Answer:** Both run in $O(N)$ time. The **Two-Pointer** solution maintains `l_max` and `r_max` from opposite ends; whenever `l_max <= r_max`, the true right wall for `lo` is at least `r_max >= l_max`, locking in `l_max - height[lo]` water immediately in **$O(1)$ extra space**. The **Monotonic Decreasing Stack** computes horizontal water layers whenever a taller right bar pops a valley bottom, costing **$O(N)$ space**. Two pointers wins on memory efficiency for static arrays; the Monotonic Stack generalizes cleanly to streaming bar arrivals (one pass left-to-right without knowing `right` boundaries upfront) and 2D histogram variants like *Largest Rectangle in Histogram*.
- **Cross-questions to expect:**
  - *Why can't two pointers solve Largest Rectangle in Histogram?* $\to$ Rectangle area uses `min` height *across* the entire span, which is not monotone from the endpoints—a short bar in the middle destroys the ceiling, whereas rain water uses `max` walls on either side.
- **Trap:** Updating `water += min(l_max, r_max) - height[lo]` using a stale `l_max` before updating `l_max = max(l_max, height[lo])` (producing negative trapped water).

---

## 7. Takeaways & Connections

- **Two pointers replace $O(N^2)$ pair scans with $O(N)$ single passes** whenever sorted order, boundary maxima, or speed differentials let you discard candidates monotonically.
- **Never advance a pointer without a discard proof**; remember `lo < hi` for distinct pairs and multi-level duplicate skips in `3Sum`/`4Sum`.
- **Next:** [Sliding Window](03-sliding-window.md) extends two same-direction pointers to maintain dynamic state across contiguous ranges.
- **Practice & Related:** [Two Pointers Problems](../04-practice/algorithms/02-two-pointers.md) · [Lab 01 — Arrays & Two Pointers](../labs/01_arrays_window_prefix.py) · [Lab 02 — Floyd Cycle Entry](../labs/02_stack_deque_linkedlist_lru.py) · [Hashing & Canonical Keys](../02-data-structures/02-hashing.md) · [Linked Lists](../02-data-structures/07-linked-list.md) · [Pattern Recognition Master Sheet](../05-review/01-pattern-sheet.md)
