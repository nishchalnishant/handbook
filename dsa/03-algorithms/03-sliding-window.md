---
module: "03 · Algorithms"
topic: "Sliding Window"
subtopic: "Fixed Windows, Variable Expand/Shrink Invariants, Match Counters, Exactly-K Subtraction, and Monotonic Deque"
prerequisites: ["02-two-pointers.md", "../02-data-structures/02-hashing.md", "../02-data-structures/06-queue.md"]
difficulty: "intermediate"
tags: ["sliding-window", "monotonic-deque", "substring", "subarray", "at-most-k"]
status: "unread"
---
# Sliding Window

```mermaid
flowchart TD
    IN["Contiguous Subarray / Substring Problem"] --> Q1{"Are values negative in a sum target?"}
    Q1 -->|"Yes (not monotone)"| PS["Prefix Sum + Hash Map or Kadane (Not Window!)"]
    Q1 -->|"No (monotone constraint)"| Q2{"Fixed window size K?"}
    Q2 -->|"Yes, max/min per window"| DQ["Monotonic Deque of Indices O(N)"]
    Q2 -->|"Yes, sum / anagram / freq"| FW["Fixed Window: +arr[i] -arr[i-k] O(N)"]
    Q2 -->|"No (variable size)"| Q3{"Constraint is Exactly K?"}
    Q3 -->|"Yes"| EX["atMost(K) - atMost(K - 1)"]
    Q3 -->|"No (longest or shortest valid)"| VW["Expand right -> Shrink left while invalid / valid"]
```

## 1. The Problem & Intuition

Brute-forcing every contiguous subarray `[left..right]` inspects $O(N^2)$ pairs and spends $O(N)$ per pair recomputing sums or character counts, ballooning to $O(N^3)$. Yet adjacent subarrays `[left..right]` and `[left..right+1]` share nearly every element: moving a boundary by one slot changes **only one incoming or outgoing element**. Maintaining an incremental aggregate (`sum`, `Counter`, `matches`, or a `deque`) drops recomputation to $O(1)$ per move.

Sliding window works if and only if the window constraint is **monotone under expansion**: adding an element on the right moves you consistently toward validity (for shortest-window problems like *Minimum Window Substring*) or consistently toward invalidity (for longest-window problems like *At Most K Distinct*). When negative numbers enter a subarray-sum problem, adding a negative number shrinks the sum back down, destroying monotonicity—which is why negative subarray sums immediately switch to **Prefix Sum + Hash Map** or **Kadane's Algorithm**.

---

## 2. First-Principles Mechanics & Invariants

### Window Taxonomy & Amortized $O(N)$ Proof

| Variant | Window Invariant `[left..right]` | When Answer Updates | Space | Canonical Problems |
| :--- | :--- | :--- | :--- | :--- |
| **Fixed Window** | `right - left + 1 == k` once `i >= k - 1` | Every step after window hits size `k` | $O(1)$ or $O(|\Sigma|)$ | Max Sum Size $K$, Find All Anagrams, Permutation in String |
| **Variable — Longest Valid** `⚡ T1` | Shrink `left` *while invalid* until `[left..right]` is valid | **After** inner `while` loop restores validity | $O(|\Sigma|)$ | Longest No-Repeat Substring, Longest $K$ Distinct, Max Consecutive Ones III, Char Replacement |
| **Variable — Shortest Valid** `⚡ T1` | Expand `right` until valid; shrink `left` *while valid* | **Inside** inner `while` loop before popping `left` | $O(|\Sigma|)$ | Minimum Window Substring, Minimum Size Subarray Sum |
| **Exactly-K Wrapper** | Non-monotone directly; decompose into two monotone windows | $\text{atMost}(K) - \text{atMost}(K - 1)$ | $O(|\Sigma|)$ | Subarrays with $K$ Different Integers, Binary Subarrays With Sum |
| **Monotonic Deque** `⚡ T1` | Deque stores window indices in strictly decreasing value order | `nums[dq[0]]` once `i >= k - 1` | $O(K)$ | Sliding Window Maximum, Jump Game VI |

**Why is a nested `while` inside `for right in range(n)` still $O(N)$?** Because `left` starts at `0` and only ever increments (`left += 1`). Across the entire execution of the outer loop, `right` steps $N$ times and `left` steps at most $N$ times total—giving at most $2N$ pointer movements amortized, not $N$ inner iterations per outer step.

### Three High-Signal Mechanics

1. **`matches == required` Counter for Anagrams/Minimum Window:** Comparing two `Counter` dicts takes $O(|\Sigma|)$ work per step. Instead, maintain `matches` (how many distinct target characters currently have `window[ch] == need[ch]`) and update it in $O(1)$ when `ch` enters or leaves (`len(need)` required matches). In `Minimum Window Substring`, tracking `missing = len(t)` achieves the same $O(1)$ validity check: decrement `missing` only when `need[ch] > 0` before decrementing `need[ch]`.
2. **Why `Longest Repeating Character Replacement` (`LC 424`) Never Shrinks `max_freq`:** A window `[left..right]` can become all identical characters using $\le k$ flips iff `(right - left + 1) - max_freq <= k`. Keeping `max_freq` as the historical peak frequency (even if `left` drops a copy of that character) is valid because our objective is maximizing length: a shorter window with a smaller `max_freq` can never beat the best length already recorded; only a strictly larger `max_freq` later can widen the window further!
3. **Why `Exactly K` Needs Two Passes:** Suppose `k = 2` distinct characters and the window has `"aab"`. Adding `'c'` makes it `"aabc"` (3 distinct $\to$ invalid, must shrink), yet `"aab"` was valid too, and shrinking `left` stops too early or misses inner valid subarrays ending at `right`. By contrast, every valid window of $\le K$ distinct characters contributes `right - left + 1` valid subarrays ending at `right`, and subtracting $\text{atMost}(K - 1)$ isolates `== K` cleanly in $O(N)$.

---

## 3. Worked Step-by-Step Trace

### Trace A: Variable Window Shrink on `Minimum Window Substring`

Input: `s = "ADOBECODEBANC"`, `t = "ABC"` (`need = {A:1, B:1, C:1}`, `missing = 3`).

| `right` | `s[right]` | `need` After Add | `missing` | Inner Shrink (`need[s[left]] < 0` or pop to continue) | `best` Window |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `0..4` | `A..E` | `{A:0, B:0, C:1, D:-1, O:-1, E:-1}` | `1` | Not valid yet (`missing > 0`) | `""` |
| `5` | `'C'` | `{A:0, B:0, C:0, ...}` | **`0`** | `need['A']==0` (can't shrink); record **`"ADOBEC"`** (len 6); advance `left=1` (`need['A']=1, missing=1`) | `"ADOBEC"` |
| `6..9` | `O..E` | `{A:1, B:-1, C:0, ...}` | `1` | Waiting for `'A'` | `"ADOBEC"` |
| `10` | `'A'` | `{A:0, B:-1, C:0, ...}` | **`0`** | Shrink `left` past `D,O,B,E,C`? Stops at `left=5` (`'C'`, `need['C']==0`) $\to$ `"CODEBA"` (len 6); advance `left=6` (`missing=1`) | `"ADOBEC"` |
| `11` | `'N'` | `{..., C:1, N:-1}` | `1` | Waiting for `'C'` | `"ADOBEC"` |
| `12` | `'C'` | `{A:0, B:0, C:0, O:-1, D:-1, E:-1, N:-1}` | **`0`** | Shrink `left=6..8` (`O,D,E` `<0`), stops at `left=9` (`'B'`, `need['B']==0`) $\to$ **`"BANC"`** (len 4)! | **`"BANC"`** |

Notice how `need[ch] < 0` marks surplus characters we can safely discard from `left` without losing validity, while `need[s[left]] == 0` identifies the tightest minimal boundary.

### Trace B: Monotonic Decreasing Deque on `Sliding Window Maximum`

Input: `nums = [1, 3, -1, -3, 5, 3, 6, 7]`, `k = 3`. Deque `dq` holds **indices** sorted by strictly decreasing `nums[idx]`.

| `i` | `val` | Expired Front Check (`dq[0] < i-2`) | Dominated Back Pops (`nums[dq[-1]] <= val`) | `dq` Indices (Values) | Window Max (`i >= 2`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `0` | `1` | — | — | `[0]` (`[1]`) | — |
| `1` | `3` | — | Pop `0` (`1 <= 3`) | `[1]` (`[3]`) | — |
| `2` | `-1` | `1 >= 0` (ok) | — | `[1, 2]` (`[3, -1]`) | **`3`** |
| `3` | `-3` | `1 >= 1` (ok) | — | `[1, 2, 3]` (`[3, -1, -3]`) | **`3`** |
| `4` | `5` | `1 < 2` $\to$ pop `1` | Pop `3` (`-3 <= 5`), pop `2` (`-1 <= 5`) | `[4]` (`[5]`) | **`5`** |
| `5` | `3` | `4 >= 3` (ok) | — | `[4, 5]` (`[5, 3]`) | **`5`** |
| `6` | `6` | `4 >= 4` (ok) | Pop `5` (`3 <= 6`), pop `4` (`5 <= 6`) | `[6]` (`[6]`) | **`6`** |
| `7` | `7` | `6 >= 5` (ok) | Pop `6` (`6 <= 7`) | `[7]` (`[7]`) | **`7`** |

---

## 4. Minimal Code Pattern

```python
from collections import Counter, defaultdict, deque


def max_sum_fixed_window(arr: list[int], k: int) -> int:
    """Maximum sum over any contiguous subarray of fixed size k."""
    if k <= 0 or k > len(arr):
        return 0
    window_sum = sum(arr[:k])
    best = window_sum
    for i in range(k, len(arr)):
        window_sum += arr[i] - arr[i - k]
        best = max(best, window_sum)
    return best


def find_anagrams(s: str, p: str) -> list[int]:
    """All start indices of anagrams of p in s using O(1) match counter."""
    if len(p) > len(s):
        return []
    need = Counter(p)
    window: dict[str, int] = defaultdict(int)
    matches, required = 0, len(need)
    result: list[int] = []
    k = len(p)

    for right, ch in enumerate(s):
        window[ch] += 1
        if ch in need and window[ch] == need[ch]:
            matches += 1
        if right >= k:
            out = s[right - k]
            if out in need and window[out] == need[out]:
                matches -= 1
            window[out] -= 1
        if matches == required:
            result.append(right - k + 1)
    return result


def length_of_longest_substring(s: str) -> int:
    """Longest substring without repeating characters: jump left past duplicate."""
    last_seen: dict[str, int] = {}
    left = best = 0
    for right, ch in enumerate(s):
        if ch in last_seen and last_seen[ch] >= left:
            left = last_seen[ch] + 1
        last_seen[ch] = right
        best = max(best, right - left + 1)
    return best


def longest_k_distinct(s: str, k: int) -> int:
    """Longest substring with at most k distinct characters."""
    if k <= 0:
        return 0
    freq: dict[str, int] = defaultdict(int)
    left = best = 0
    for right, ch in enumerate(s):
        freq[ch] += 1
        while len(freq) > k:
            lch = s[left]
            freq[lch] -= 1
            if freq[lch] == 0:
                del freq[lch]
            left += 1
        best = max(best, right - left + 1)
    return best


def subarrays_with_k_distinct(nums: list[int], k: int) -> int:
    """Exactly K distinct integers = atMost(K) - atMost(K - 1)."""
    def at_most(bound: int) -> int:
        if bound <= 0:
            return 0
        freq: dict[int, int] = defaultdict(int)
        left = total = 0
        for right, val in enumerate(nums):
            freq[val] += 1
            while len(freq) > bound:
                freq[nums[left]] -= 1
                if freq[nums[left]] == 0:
                    del freq[nums[left]]
                left += 1
            total += right - left + 1  # subarrays ending at right
        return total

    return at_most(k) - at_most(k - 1)


def min_window(s: str, t: str) -> str:
    """Minimum Window Substring: O(|s| + |t|) time, O(|alphabet|) space."""
    if not s or not t or len(t) > len(s):
        return ""
    need = Counter(t)
    missing = len(t)
    left = 0
    best_start, best_len = 0, float("inf")

    for right, ch in enumerate(s):
        if need[ch] > 0:
            missing -= 1
        need[ch] -= 1
        while missing == 0:
            if right - left + 1 < best_len:
                best_start = left
                best_len = right - left + 1
            lch = s[left]
            need[lch] += 1
            if need[lch] > 0:
                missing += 1
            left += 1
    return "" if best_len == float("inf") else s[best_start : best_start + int(best_len)]


def max_sliding_window(nums: list[int], k: int) -> list[int]:
    """Monotonic decreasing index deque: O(N) time, O(K) space."""
    if not nums or k <= 0:
        return []
    dq: deque[int] = deque()
    result: list[int] = []
    for i, val in enumerate(nums):
        if dq and dq[0] < i - k + 1:
            dq.popleft()
        while dq and nums[dq[-1]] <= val:
            dq.pop()
        dq.append(i)
        if i >= k - 1:
            result.append(nums[dq[0]])
    return result
```

Full walkthroughs and harder variations live in [Sliding Window Problems](../04-practice/algorithms/03-sliding-window.md) and [Queue & Monotonic Deque](../02-data-structures/06-queue.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode / Edge Case | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Negative numbers in sum window** | Skips valid subarrays or never shrinks properly | Adding a negative element decreases sum, breaking monotonicity | Use **Prefix Sum + Hash Map** (`prefix[j] - target`) or **Kadane's** |
| **Stale `last_seen[ch] < left` jump** | `left` jumps *backward* in `LC 3`, creating duplicate chars in window | Character was seen before current `left` | Guard `if ch in last_seen and last_seen[ch] >= left:` (or `left = max(left, last_seen[ch] + 1)`) |
| **Zero-count keys left in `freq` dict** | `len(freq)` stops shrinking (`> k` stays true forever) | Decrementing `freq[s[left]] -= 1` leaves key with value `0` | Always `del freq[lch]` when count hits `0` (or track `distinct` counter) |
| **Single window for `"Exactly K"`** | Under-counts inner valid windows ending at `right` | Equality is non-monotone under expansion/shrink | Compute `at_most(k) - at_most(k - 1)` |
| **Comparing `Counter` dicts inside loop** | $O(N \cdot |\Sigma|)$ instead of true $O(N)$ | `window == need` scans all alphabet keys every iteration | Track integer `matches` vs `len(need)` |
| **Storing values instead of indices in deque** | Cannot tell when maximum expired past `i - k + 1` | Duplicate values make expiration ambiguous | Always store **indices** inside `dq`, reading `nums[dq[0]]` |
| **Edge inputs (`k > len(arr)`, no match)** | `IndexError` or returns `inf` | Missing early guard or sentinel check | Return `""` / `0` / `[]` cleanly when `k > n` or `best_len == inf` |

**What breaks first in interviews:** Jumping `left = last_seen[ch] + 1` without checking `last_seen[ch] >= left` (sending `left` backward on `"abba"`!) and attempting a single sliding window on an array with negative integers or an `"exactly K"` requirement.

---

## 6. Interview Angles

### Rapid Problem-Trigger Reference

| Problem | Pattern | Click Moment / Gotcha |
| :--- | :--- | :--- |
| **Longest Substring Without Repeat** (`LC 3`) `⚡ T1` | Variable Jump | Only jump `left` if `last_seen[ch] >= left` |
| **Minimum Window Substring** (`LC 76`) `⚡ T1` | Variable Shortest | Track `missing`; record inside `while missing == 0:` before popping `left` |
| **Longest Repeating Char Replacement** (`LC 424`) `⚡ T1` | Variable Longest | Valid iff `(right - left + 1) - max_freq <= k`; `max_freq` never needs decrement |
| **Max Consecutive Ones III** (`LC 1004`) `⚡ T1` | Variable Longest | Count zeros in window; shrink while `zeros > k` |
| **Find All Anagrams / Permutation in String** (`LC 438` / `567`) `⚡ T1` | Fixed Window | Size `len(p)`; update `matches` in $O(1)$ |
| **Subarrays with K Different Integers** (`LC 992`) `⚡ T1` | `atMost` Trick | `atMost(K) - atMost(K - 1)`; each valid `right` adds `right - left + 1` |
| **Sliding Window Maximum** (`LC 239`) `⚡ T1` | Monotonic Deque | Store **indices**; pop expired front, pop `<= val` from back |
| **Min Size Subarray Sum** (`LC 209`) `🎯 T2` | Variable Shortest | Works *only* because all numbers are positive |

### Q1 (Easy): Why is a variable sliding window with a `while` loop inside a `for` loop $O(N)$ rather than $O(N^2)$—and when could a sliding window actually take $O(N \cdot |\Sigma|)$?
- **Answer:** Both `left` and `right` are monotonically non-decreasing over `[0, N]`. Each element enters the window once when `right` passes it and leaves at most once when `left` passes it, capping total inner-loop iterations across the whole run at $N$ (giving $\le 2N$ pointer steps). However, if each step compares two full frequency maps (`window == need`), every iteration pays $O(|\Sigma|)$ dictionary work, making total time $O(N \cdot |\Sigma|)$—avoided by maintaining a scalar `matches` counter.
- **Cross-questions to expect:**
  - *In `Minimum Window Substring`, why slice `s[best_start : best_start + best_len]` only at the end instead of `best = s[left : right + 1]` inside the loop?* $\to$ Slicing strings inside the loop copies $O(N)$ characters repeatedly, risking $O(N^2)$ work in the worst case; storing `(best_start, best_len)` keeps the loop strictly $O(N)$.
- **Trap:** Copying `s[left : right + 1]` inside the inner `while` loop when the alphabet/window is large.

### Q2 (Medium): Why does Sliding Window fail on `"subarray sum == K"` when the array contains negative numbers, and why can't a single window solve `"subarrays with exactly K distinct"`?
- **Answer:** A sliding window requires monotonicity: expanding `right` must monotonically push the window toward or past the constraint so shrinking `left` can restore it unambiguously. With negative numbers, expanding `right` might decrease a sum below `K` and then a later element raises it back, meaning shrinking `left` could prematurely discard a longer valid subarray that only becomes valid after absorbing a future negative value—so you must use Prefix Sums + Hash Map ($O(N)$). Similarly, `"exactly K distinct"` is non-monotone because once a window has `K` distinct elements, both expanding (could keep `K` if duplicate) and shrinking can produce valid subarrays; decomposing it into `atMost(K) - atMost(K - 1)` restores monotonicity on both subproblems.
- **Cross-questions to expect:**
  - *If all elements are non-negative (zeros allowed), does `"subarray sum == K"` work with `atMost(K) - atMost(K - 1)`?* $\to$ Yes! Since prefix sums are non-decreasing, `sum <= K` is monotone, so `atMost(K) - atMost(K - 1)` counts exact-sum subarrays in $O(N)$ time and $O(1)$ space (beating a $O(N)$-space hash map).
- **Trap:** Trying to handle negatives by adding special `if nums[right] < 0` patches inside a sliding window—it cannot recover skipped subarrays cleanly.

### Q3 (Hard): In *Longest Repeating Character Replacement* (`LC 424`), why don't we recompute `max_freq` when shrinking `left`? And in *Sliding Window Maximum*, why pop `<= val` instead of `< val`?
- **Answer:** In `LC 424`, a window is valid when `window_len - max_freq <= k`. Even if the outgoing character at `left` dropped the true maximum frequency inside the current window, any shorter or equal-length window with a smaller `max_freq` cannot beat the `best` length already discovered. Our answer only improves when a future character pushes `max_freq` strictly *higher* than our historical peak, so keeping `max_freq` monotonically non-decreasing is provably exact and avoids a 26-letter scan on every shrink. In *Sliding Window Maximum*, popping `<= val` (rather than `< val`) removes older indices that have equal or smaller values—since the newer index `i` is both at least as large **and** expires later, the older index can never become the maximum of any future window.
- **Cross-questions to expect:**
  - *Can *Longest Repeating Character Replacement* return the actual substring in $O(N)$ if asked?* $\to$ Yes: track `(best_start, best_len)` whenever `right - left + 1` beats `best_len`; because `best_len` only increases at genuinely valid windows where `max_freq` just reached a new peak, the recorded `(best_start, best_len)` slice is always a valid window!
- **Trap:** Decreasing `max_freq` by scanning the 26-bucket frequency array inside the shrink loop (slows down by $26\times$) or leaving stale `dq` entries when `val == nums[dq[-1]]` in problems asking for the *rightmost* index.

---

## 7. Takeaways & Connections

- **Sliding Window = Two Same-Direction Pointers + Monotone Invariant**; every element enters once and leaves once for amortized $O(N)$.
- **Switch patterns instantly on triggers:** negatives in sum $\to$ Prefix Sum / Kadane; `"exactly K"` $\to$ `atMost(K) - atMost(K - 1)`; window extreme $\to$ Monotonic Index Deque.
- **Next:** [Binary Search & Search on Answer](04-binary-search.md) replaces linear scans over monotone predicates with $O(\log N)$ probes.
- **Practice & Related:** [Sliding Window Problems](../04-practice/algorithms/03-sliding-window.md) · [Lab 01 — Sliding Window & Prefix Hashing](../labs/01_arrays_window_prefix.py) · [Lab 02 — Monotonic Deque Max](../labs/02_stack_deque_linkedlist_lru.py) · [Arrays](../02-data-structures/01-array.md) · [Strings](../02-data-structures/03-string.md) · [Queues & Monotonic Deque](../02-data-structures/06-queue.md)
