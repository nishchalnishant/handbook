---
module: "02 — Data Structures"
topic: "Arrays"
subtopic: "Contiguous Memory, Cache Locality, Two Pointers, Sliding Window, Prefix Sum, Difference Array, Kadane, DNF, Boyer-Moore, and Cycle Detection"
prerequisites: ["../01-foundations/01-how-to-think.md", "../01-foundations/02-complexity-and-python.md"]
difficulty: "beginner"
tags: ["arrays", "two-pointers", "sliding-window", "prefix-sum", "difference-array", "kadane", "dutch-national-flag", "boyer-moore"]
status: "unread"
---
# Arrays

```mermaid
flowchart TD
    IN["Array Problem (O(N) Target)"] --> Q1{"Sorted or Symmetric Ends?"}
    Q1 -->|"Yes (Pair / Triplet / Water)"| TP["Opposite-End Two Pointers"]
    Q1 -->|"No"| Q2{"Contiguous Subarray Sum or Window?"}
    Q2 -->|"Monotone (Non-Negative / Distinct)"| SW["Sliding Window"]
    Q2 -->|"Negatives or Exact Sum = K"| PS["Prefix Sum + HashMap (seen[0]=1)"]
    Q2 -->|"Many Range-Add Updates, Final Read"| DA["Difference Array (diff[l]+=v, diff[r+1]-=v)"]
    Q2 -->|"Max Subarray Sum / Product"| KAD["Kadane's DP (Init nums[0])"]
    Q2 -->|"No Subarray Query"| Q3{"In-Place Linear Constraint?"}
    Q3 -->|"3 Groups (0/1/2)"| DNF["Dutch National Flag (lo / mid / hi)"]
    Q3 -->|"Majority > N/2, O(1) Space"| BM["Boyer-Moore Vote (+ Verify Pass)"]
    Q3 -->|"Read-Only Duplicate in [1..N]"| FLOYD["Floyd Cycle Detection (next = nums[i])"]
```

## 1. The Problem & Intuition

Suppose you store a million items in a linked list and need item `#500,000`. Because each node only knows the pointer to its successor, you have to chase half a million scattered heap addresses just to read one value, trashing the CPU cache on every hop. **Arrays eliminate pointer chasing by storing uniform-sized elements in one contiguous block of memory.** Because every slot has identical width, the address of index `i` is single-instruction arithmetic rather than traversal:

$$\text{addr}(i) = \text{base\_address} + i \times \text{element\_size}$$

That invariant explains both what arrays excel at and where they break. Random reads and writes by index run in true $O(1)$, and sequential scans ride 64-byte hardware cache lines so neighboring elements are prefetched before your loop even asks for them. Conversely, inserting or deleting anywhere in the middle forces up to $N$ trailing elements to shift by one slot ($O(N)$), and sparse non-integer keys waste memory unless compressed into a [Hash Map](02-hashing.md).

Modern dynamic arrays—like Python's `list` or Java's `ArrayList`—preserve $O(1)$ **amortized** tail appends by geometrically resizing (typically $1.5\times$ or $2\times$ capacity). Doubling capacity after $1, 2, 4, \dots, N$ appends copies $1 + 2 + 4 + \dots + N \approx 2N$ elements total across $N$ insertions, averaging $O(1)$ work per `append`. Note one Python subtlety: a Python `list` is a contiguous array of **object pointers** (`PyObject*`), so indexing `nums[i]` is $O(1)$ pointer arithmetic even if the pointed-to integers live elsewhere on the heap—unlike C arrays or NumPy buffers that pack primitive bytes inline.

---

## 2. First-Principles Mechanics & Invariants

Almost every $O(N)$ interview array algorithm works because it maintains an invariant that discards $O(N^2)$ redundant comparisons in one pass.

### Two Pointers (Opposite Ends & Read/Write)

Opposite-end pointers (`left = 0`, `right = n - 1`) rely on **monotonic elimination**. In a sorted `two_sum_sorted`, when `nums[left] + nums[right] < target`, increasing `left` is the *only* move that can increase the sum—and since `nums[right]` is already the largest available partner, `nums[left]` can never pair with any index `<= right`, so discarding `left` loses zero valid pairs. The exact same pruning logic solves `Container With Most Water`: area is $\min(h[l], h[r]) \times (r - l)$; moving the taller wall shrinks width $(r - l)$ while the height remains capped by the shorter wall, so only advancing the **shorter** wall can possibly improve the area.

For `3Sum`, sort first ($O(N \log N)$), fix `i`, and run opposite-end pointers on `[i + 1, n - 1]`. Deduplication requires guards at **three separate sites**: skip duplicate fixed values `nums[i] == nums[i - 1]`, and after recording a valid triplet, advance both `left` and `right` past identical neighbors. Missing any single site produces duplicate triplets.

Same-direction two pointers (`slow` write cursor, `fast` scan cursor) compress elements in-place without extra memory (`Move Zeroes`, `Remove Duplicates from Sorted Array`): everything in `[0..slow-1]` satisfies the retained invariant while `fast` inspects `[fast..n-1]`.

### Sliding Window & The Monotonicity Boundary

A variable sliding window (`left`, `right`) expands `right` to include new elements and contracts `left` only when the window breaks or exceeds its target constraint. This gives $O(N)$ total time because each pointer advances monotonically from `0` to `n - 1` at most once.

**Where sliding window breaks:** it strictly requires **monotonicity**. If adding a new element can decrease a sum—as happens when **negative numbers** exist—shrinking `left` because `window_sum > k` might discard a negative prefix that would later cancel a negative arrival and hit `k`. Whenever negatives enter a subarray-sum problem, abandon sliding window and switch to **Prefix Sum + HashMap**.

Similarly, counting subarrays with **exact** $K$ distinct integers is non-monotonic (growing can push count above $K$, and shrinking can drop it below $K$). Convert the non-monotonic exact constraint into the difference of two monotonic constraints:

$$\text{exact}(K) = \text{atMost}(K) - \text{atMost}(K - 1)$$

### Prefix Sum & Difference Array (Inverse Operators)

Precomputing cumulative sums $P[0] = 0$, $P[i + 1] = P[i] + A[i]$ turns any static range query into $O(1)$ subtraction: $\sum_{k=l}^{r} A[k] = P[r + 1] - P[l]$. Pairing running prefix sums with a hash map (`seen[prefix]`) answers arbitrary subarray-sum queries in $O(N)$ even with negatives, because `prefix_j - prefix_i == k` rearranges to looking up `prefix_j - k`. Always initialize `seen = {0: 1}` (for counting) or `first_seen = {0: -1}` (for max length) so subarrays starting at index `0` are captured. For divisibility queries (`Subarray Sums Divisible by K`), store remainders; Python's `%` operator always yields $[0, K - 1]$, whereas Java/C++ require `(pref % k + k) % k` to normalize negative remainders.

A **Difference Array** is the exact dual of prefix sums for **bulk range-increment updates**: given $Q$ updates `(l, r, val)` on an array of size $N$, updating every element costs $O(Q \cdot N)$, whereas updating boundaries `diff[l] += val` and `diff[r + 1] -= val` costs $O(1)$ per update followed by one $O(N)$ prefix-sum pass to reconstruct the final array. Prefer a difference array over a Segment Tree whenever all updates complete before reads; switch to [Range Queries](../03-algorithms/15-range-queries.md) only when updates and queries interleave.

### Kadane's Algorithm & Sign / Circular Extensions

Kadane's algorithm solves Maximum Subarray via 1D dynamic programming where `cur` is the maximum sum of a non-empty subarray **ending at the current element**: $\text{cur}_i = \max(A[i],\, \text{cur}_{i-1} + A[i])$. Initializing `cur = best = 0` is a classic bug on all-negative inputs (`[-5, -2, -8]` would return `0` instead of `-2`); always initialize both to `nums[0]` and loop from index `1`.

Two extensions appear frequently:
- **Maximum Product Subarray:** a negative number flips the largest positive product into the most negative product and vice versa. Track **both** `max_prod` and `min_prod` at every step (swapping them when `x < 0`).
- **Maximum Circular Subarray:** the optimal subarray either stays contiguous inside `[0..n-1]` (standard `max_kadane`) or wraps across `n - 1` back to `0`, leaving a contiguous *minimum* subarray in the middle (`total_sum - min_kadane`). Return `max(max_kadane, total_sum - min_kadane)`—except when all elements are negative (`max_kadane < 0`), where `total_sum - min_kadane == 0` represents an illegal empty subarray, so return `max_kadane`.

### In-Place Linear Tricks (DNF, Boyer-Moore, Product, Floyd)

| Technique | Invariant Maintained | Time / Extra Space | Watchout |
| :--- | :--- | :--- | :--- |
| **Dutch National Flag** | `[0..lo-1]=0`, `[lo..mid-1]=1`, `[mid..hi]=unseen`, `[hi+1..n-1]=2` | $O(N)$ / $O(1)$ | Do **not** increment `mid` after swapping with `hi` |
| **Boyer-Moore Vote** | Pairwise cancellation preserves any element appearing $> N/2$ times | $O(N)$ / $O(1)$ | Second verification pass mandatory unless majority is guaranteed |
| **Product Except Self** | Left prefix product $\times$ running right suffix product | $O(N)$ / $O(1)$* | Avoids division-by-zero bugs (*excluding output array) |
| **Rotate Array** | Reverse whole array, reverse `[0:k]`, reverse `[k:]` | $O(N)$ / $O(1)$ | Normalize `k %= len(nums)` upfront |
| **Floyd Array Cycle** | `next = nums[curr]`; index `0` has in-degree `0` for values in `[1..N]` | $O(N)$ / $O(1)$ | Read-only safe; handles duplicates appearing $> 2$ times |

---

## 3. Worked Step-by-Step Trace

### Trace A: Dutch National Flag (`sort_colors`) on `[2, 0, 2, 1, 1, 0]`

Notice what happens at `step 0` and `step 1` when `nums[mid] == 2`: swapping with `hi` pulls an **unexamined** element into `mid`, so `mid` stays put until that swapped value is inspected.

| Step | `(lo, mid, hi)` Before | `nums[mid]` | Action | Array After | `(lo, mid, hi)` After |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 0 | `(0, 0, 5)` | `2` | Swap `nums[0] <-> nums[5]`, `hi -= 1` | `[0, 0, 2, 1, 1, 2]` | `(0, 0, 4)` |
| 1 | `(0, 0, 4)` | `0` | Swap `nums[0] <-> nums[0]`, `lo += 1, mid += 1` | `[0, 0, 2, 1, 1, 2]` | `(1, 1, 4)` |
| 2 | `(1, 1, 4)` | `0` | Swap `nums[1] <-> nums[1]`, `lo += 1, mid += 1` | `[0, 0, 2, 1, 1, 2]` | `(2, 2, 4)` |
| 3 | `(2, 2, 4)` | `2` | Swap `nums[2] <-> nums[4]`, `hi -= 1` | `[0, 0, 1, 1, 2, 2]` | `(2, 2, 3)` |
| 4 | `(2, 2, 3)` | `1` | `mid += 1` | `[0, 0, 1, 1, 2, 2]` | `(2, 3, 3)` |
| 5 | `(2, 3, 3)` | `1` | `mid += 1` (now `mid > hi`, terminate) | `[0, 0, 1, 1, 2, 2]` | `(2, 4, 3)` |

### Trace B: Prefix Sum + Map (`subarray_sum_equals_k`) on `[1, -1, 2, 1]`, `k = 2`

Because `-1` breaks sliding-window monotonicity, we track running prefix sums starting from `seen = {0: 1}`:

| `i` | `x` | `prefix` | Lookup `prefix - 2` | Hits Added | `count` | `seen` After Step | Subarrays Found Ending at `i` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| init | — | `0` | — | — | `0` | `{0: 1}` | — |
| 0 | `1` | `1` | `-1` (0) | `0` | `0` | `{0: 1, 1: 1}` | — |
| 1 | `-1` | `0` | `-2` (0) | `0` | `0` | `{0: 2, 1: 1}` | — |
| 2 | `2` | `2` | `0` (**2**) | `2` | `2` | `{0: 2, 1: 1, 2: 1}` | `[1, -1, 2]` (via `0` at init) and `[2]` (via `0` at `i=1`) |
| 3 | `1` | `3` | `1` (**1**) | `1` | `3` | `{0: 2, 1: 1, 2: 1, 3: 1}` | `[-1, 2, 1]` (via `1` at `i=0`) |

All `3` subarrays (`[1, -1, 2]`, `[2]`, `[-1, 2, 1]`) are found in one $O(N)$ pass.

---

## 4. Minimal Code Pattern

```python
def two_sum_sorted(nums: list[int], target: int) -> list[int]:
    left, right = 0, len(nums) - 1
    while left < right:
        s = nums[left] + nums[right]
        if s == target:
            return [left, right]
        if s < target:
            left += 1
        else:
            right -= 1
    return []


def three_sum(nums: list[int]) -> list[list[int]]:
    nums.sort()
    res: list[list[int]] = []
    n = len(nums)
    for i in range(n - 2):
        if i > 0 and nums[i] == nums[i - 1]:
            continue
        if nums[i] > 0:  # sorted remainder cannot sum to 0
            break
        l, r = i + 1, n - 1
        while l < r:
            s = nums[i] + nums[l] + nums[r]
            if s == 0:
                res.append([nums[i], nums[l], nums[r]])
                while l < r and nums[l] == nums[l + 1]:
                    l += 1
                while l < r and nums[r] == nums[r - 1]:
                    r -= 1
                l += 1
                r -= 1
            elif s < 0:
                l += 1
            else:
                r -= 1
    return res


def max_subarray(nums: list[int]) -> int:
    if not nums:
        raise ValueError("nums must be non-empty")
    cur = best = nums[0]
    for x in nums[1:]:
        cur = max(x, cur + x)
        best = max(best, cur)
    return best


def subarray_sum_equals_k(nums: list[int], k: int) -> int:
    count = 0
    prefix = 0
    seen: dict[int, int] = {0: 1}
    for x in nums:
        prefix += x
        count += seen.get(prefix - k, 0)
        seen[prefix] = seen.get(prefix, 0) + 1
    return count


def apply_range_updates(n: int, updates: list[tuple[int, int, int]]) -> list[int]:
    diff = [0] * (n + 1)
    for left, right, val in updates:
        diff[left] += val
        if right + 1 < n:
            diff[right + 1] -= val
    out = [0] * n
    running = 0
    for i in range(n):
        running += diff[i]
        out[i] = running
    return out


def sort_colors(nums: list[int]) -> None:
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
            hi -= 1  # swapped element from hi has not been inspected yet


def majority_element(nums: list[int], guaranteed: bool = True) -> int | None:
    candidate: int | None = None
    count = 0
    for num in nums:
        if count == 0:
            candidate = num
            count = 1
        elif num == candidate:
            count += 1
        else:
            count -= 1
    if guaranteed:
        return candidate
    return candidate if candidate is not None and nums.count(candidate) > len(nums) // 2 else None


def find_duplicate(nums: list[int]) -> int:
    slow = fast = nums[0]
    while True:
        slow = nums[slow]
        fast = nums[nums[fast]]
        if slow == fast:
            break
    slow = nums[0]
    while slow != fast:
        slow = nums[slow]
        fast = nums[fast]
    return slow


def product_except_self(nums: list[int]) -> list[int]:
    n = len(nums)
    ans = [1] * n
    prefix = 1
    for i in range(n):
        ans[i] = prefix
        prefix *= nums[i]
    suffix = 1
    for i in range(n - 1, -1, -1):
        ans[i] *= suffix
        suffix *= nums[i]
    return ans
```

Walk through full worked problems in [Array Practice Walkthroughs](../04-practice/data-structures/01-array.md), run [Lab 01: Arrays, Sliding Window & Prefix Sum](../labs/01_arrays_window_prefix.py), and compare implementations in [Solved Python Problem Archive](../solutions/readme.md) and [Java Drills & OOP Practice](../java/README.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Sliding window with negatives** | Drops valid subarrays containing negative cancellations | Window sum is non-monotonic; shrinking discards needed negatives | Switch to Prefix Sum + HashMap (or monotonic deque if bounded) |
| **Kadane initialized to `0`** | Returns `0` on `[-5, -2, -8]` instead of `-2` | Treats empty subarray as valid | Initialize `cur = best = nums[0]`, loop from index `1` |
| **DNF incrementing `mid` on `2`-swap** | `0` or `2` left stranded in the middle `1` region | Element swapped down from `hi` was never inspected | Leave `mid` unchanged when `nums[mid] == 2` |
| **3Sum partial duplicate skip** | Duplicate triplets appear in output | Skipped `i` only, forgetting inner `left`/`right` skips | Deduplicate at all three sites (`i`, `left`, `right`) |
| **Missing `seen[0] = 1` in prefix map** | Misses valid subarrays anchored at index `0` | Empty prefix `0` was never counted as seen once | Initialize `seen = {0: 1}` (or `{0: -1}` for max length) |
| **Unverified Boyer-Moore vote** | Returns arbitrary non-majority element | Pairwise cancellation leaves *some* candidate even without $> N/2$ majority | Run second $O(N)$ verification count unless guaranteed |
| **Unnormalized `k` in rotation / negative `%`** | `IndexError` on `k > n` or negative buckets in Java/C++ | `k` exceeds length or `%` preserves negative dividend sign | Normalize `k %= n` and use `(pref % k + k) % k` |
| **Python slice inside loop (`nums[l:r]`)** | Silent $O(N^2)$ time or memory overhead | Python slices copy $O(r - l)$ elements; `r` is exclusive | Pass index bounds `(l, r)` instead of slicing inside recursion/loops |

### What Breaks First in Interviews

1. **Empty or single-element indexing:** Calling `nums[0]` or `l, r = 0, len(nums) - 1` without checking `if not nums:` or `len(nums) < 2`.
2. **Mutating while iterating:** Deleting or inserting into a list mid-iteration shifts indices and skips elements—use a read/write two-pointer index (`slow`/`fast`) or build a separate output.
3. **Confusing `atMost(K)` vs `exact(K)`:** Trying to force a single sliding window directly onto `Subarrays with K Different Integers` instead of `atMost(K) - atMost(K - 1)`.

---

## 6. Interview Angles

### Q1 [Easy]: Why does Kadane's algorithm fail on all-negative arrays if initialized to `0`, and how do you adapt it for Maximum Product Subarray and Maximum Circular Subarray?
**Answer:** Initializing `cur = best = 0` implicitly allows an empty subarray of sum `0`, which beats any negative element. Initializing both to `nums[0]` and iterating from `nums[1:]` guarantees at least one element is chosen. For **Maximum Product Subarray**, negative numbers flip signs, so track both `max_prod` and `min_prod` at every element (swapping them when `x < 0` before multiplying). For **Maximum Circular Subarray**, a wrapping subarray equals `total_sum - min_subarray_sum`, so return `max(max_kadane, total_sum - min_kadane)` unless `max_kadane < 0` (all elements negative, where subtracting `min_kadane` would leave an empty subarray of `0`), in which case return `max_kadane`.

**Cross-questions to expect:**
- *How do you return the actual `[start, end]` indices of the max subarray, not just the sum?* -> Update `temp_start = i` whenever starting fresh (`x > cur + x`), and snapshot `(best_start, best_end) = (temp_start, i)` whenever `cur > best`.
- *What happens in Maximum Product Subarray if `nums` contains `0`?* -> Both `max_prod` and `min_prod` reset naturally at `0` via `max(x, ...)` and `min(x, ...)`.

**Trap:** Blindly returning `max(max_kadane, total_sum - min_kadane)` on `[-3, -2, -3]` yields `0` instead of `-2` because `total_sum == min_kadane == -8`.

---

### Q2 [Medium]: Why does Sliding Window solve "Minimum Size Subarray Sum" on positive numbers in $O(N)$ yet fail on "Subarray Sum Equals K" when negatives appear?
**Answer:** On strictly positive arrays, expanding `right` monotonically increases the window sum and advancing `left` monotonically decreases it—meaning once a window exceeds `target`, keeping `left` fixed and moving `right` further can never improve it. With negative integers, a later negative element can pull an oversized window back down to `K`, so advancing `left` earlier prematurely discards valid solutions. Replacing sliding window with a running `prefix` sum plus frequency map (`seen = {0: 1}`) converts every check into `count += seen.get(prefix - k, 0)` in $O(N)$ time and $O(N)$ space regardless of element signs.

**Cross-questions to expect:**
- *What if the prompt asks for "Shortest Subarray with Sum at Least K" AND allows negative numbers (LC 862)?* -> Neither plain sliding window nor plain prefix-sum equality works; pair prefix sums with a **monotonic increasing deque** over prefix indices (covered in [Queues](06-queue.md)).
- *How do you count subarrays with sum divisible by `K`?* -> Store `prefix % K` in `seen` (normalized via `(pref % k + k) % k` in C++/Java) instead of raw sums.

**Trap:** Forgetting `seen[0] = 1` misses every valid subarray starting at index `0`, and inserting `seen[prefix] += 1` *before* checking `prefix - k` incorrectly matches an empty zero-length range when `k == 0`.

---

### Q3 [Medium]: When should you pick a Difference Array over a Segment Tree, and how do you solve "Product of Array Except Self" without division in $O(1)$ extra space?
**Answer:** Choose a **Difference Array** whenever range additions `[l, r] += val` happen in a batch before a single final readout—each update touches only two indices (`diff[l] += val`, `diff[r + 1] -= val`) in $O(1)$ and reconstructs via one $O(N)$ prefix scan, avoiding Segment Tree code complexity and $O(\log N)$ per-op factors. Reserve Segment Trees or Fenwick Trees for interleaved online updates and queries. For **Product of Array Except Self**, division breaks when `nums` contains zeros (one zero zeroes out the whole product; two zeros make every answer zero), so compute left prefix products directly into the output array `ans`, then sweep backward with a scalar `suffix` multiplier to avoid any extra $O(N)$ buffer.

**Cross-questions to expect:**
- *Can you handle 2D range-add updates before reading a matrix?* -> Yes: 2D difference array updates four corners `(r1, c1) += v`, `(r1, c2+1) -= v`, `(r2+1, c1) -= v`, `(r2+1, c2+1) += v` and recovers the matrix via 2D prefix sums.
- *Why doesn't the output array count against "O(1) extra space" in Product Except Self?* -> Interview convention excludes the required return structure from auxiliary space; only temporary buffers count.

**Trap:** Updating `diff[r + 1]` without checking `r + 1 < n` (or sizing `diff` as `n + 1`) triggers an out-of-bounds write when `r == n - 1`.

---

### Q4 [Hard]: Prove why Floyd's Cycle Detection finds a duplicate in a read-only array of size $N+1$ with values in $[1, N]$ in $O(N)$ time and $O(1)$ space, and contrast it with "Trapping Rain Water."
**Answer:** Interpret the array as a directed functional graph where node `i` points to `nums[i]`. Because values lie strictly in `[1, N]`, no index points to `0`, so index `0` is guaranteed to sit outside any cycle while every path from `0` enters a cycle caused by the repeated target value (in-degree $\ge 2$). In Phase 1, advancing `slow = nums[slow]` and `fast = nums[nums[fast]]` guarantees a collision inside the cycle; in Phase 2, resetting `slow = nums[0]` and advancing both one step at a time meets at the cycle entry—which is the duplicate number, even if it appears three or more times (where XOR and sum-difference tricks break!). For **Trapping Rain Water**, opposite-end pointers track running `l_max` and `r_max`; advancing the side with the *smaller* max is exact because the trapped water at that side is bounded by its own `max` regardless of how tall the unseen middle bars rise.

**Cross-questions to expect:**
- *Why not negate `nums[abs(x)]` to mark visited elements in `O(1)` space?* -> That mutates the input array, violating read-only / immutable-input constraints.
- *When is Binary Search on `[1..N]` an alternative for Find the Duplicate Number?* -> Count elements `<= mid` in $O(N)$ per step for $O(N \log N)$ time, $O(1)$ space—slower than Floyd's $O(N)$, though useful if the interviewer restricts graph modeling.

**Trap:** Initializing Phase 1 at `slow = fast = 0` and resetting Phase 2 to `0` also works only if you start the `while True` loop before comparing; mixing `slow = nums[0]` in Phase 1 with `slow = 0` in Phase 2 desynchronizes the step count by one and misses the cycle entrance!

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Contiguous layout makes indexing $O(1)$ arithmetic and maximizes CPU cache hits, at the cost of $O(N)$ mid-array shifts.
  - Sliding window requires **monotonicity**; negative numbers break it—switch to Prefix Sum + HashMap (`seen = {0: 1}`) or Monotonic Deque.
  - Difference arrays give $O(1)$ offline range additions + $O(N)$ reconstruction; Segment/Fenwick trees handle online interleaved updates.
  - Never initialize Kadane to `0`, never increment `mid` after swapping with `hi` in DNF, and always verify Boyer-Moore unless $> N/2$ majority is guaranteed.
- **Next & Related Topics:**
  - Pair arbitrary keys and prefix sums cleanly: [Hashing & Canonical Keys](02-hashing.md)
  - Immutable character arrays and substring windows: [Strings & Memory Layout](03-string.md)
  - Multi-dimensional index algebra and implicit graphs: [Matrix & Grid Traversal](04-matrix.md)
  - Algorithm deep-dives: [Two Pointers](../03-algorithms/02-two-pointers.md) · [Sliding Window](../03-algorithms/03-sliding-window.md) · [Binary Search](../03-algorithms/04-binary-search.md) · [Range Queries](../03-algorithms/15-range-queries.md)
  - Practice & Lab: [Array Practice Walkthroughs](../04-practice/data-structures/01-array.md) · [Lab 01: Arrays, Sliding Window & Prefix Sum](../labs/01_arrays_window_prefix.py) · [Pattern Sheet](../05-review/01-pattern-sheet.md)
