---
module: "03 · Algorithms"
topic: "Dynamic Programming — Patterns & State Design"
subtopic: "Linear, Knapsack Loop-Order Proofs, LCS/Edit Distance, LIS Patience Sorting, Kadane, Interval/MCM, Grid, Tree, Stock State Machines, Bitmask & Optimizations"
prerequisites: ["05-recursion.md", "06-backtracking.md", "07-recursion-to-dp.md"]
difficulty: "advanced"
tags: ["dynamic-programming", "knapsack", "lcs", "lis", "kadane", "interval-dp", "tree-dp", "bitmask-dp"]
status: "unread"
---
# Dynamic Programming — Patterns & State Design

```mermaid
flowchart TD
    IN["Optimization or Counting Over Sequential Choices"] --> Q1{"Locally best always globally optimal?"}
    Q1 -->|"Yes (exchange proof)"| GR["Use Greedy (09-greedy.md) - Not DP!"]
    Q1 -->|"No (choices interact)"| Q2{"What is the state shape?"}
    Q2 -->|"1D line / suffix / budget"| P1["Linear / Kadane / 0-1 or Unbounded Knapsack / LIS"]
    Q2 -->|"2 sequences or 2D grid"| P2["LCS / Edit Distance / Grid Forward or Reverse"]
    Q2 -->|"Range [l, r] split at k"| P3["Interval / MCM / Palindrome DP (outer = length)"]
    Q2 -->|"Tree / Graph / Small Subset N <= 20"| P4["Tree Post-Order Tuple / Bitmask DP / State Machine"]
```

## 1. The Problem & Intuition

Exhaustive backtracking enumerates every branch of a choice tree in $O(2^N)$ or $O(N!)$, crashing against time limits once $N > 25$. Yet when a problem exhibits **optimal substructure** (the global optimum builds from optimal sub-solutions) and **overlapping subproblems** (distinct branches collide on identical `(index, constraint)` subproblems), the exponential tree collapses into a polynomial **DAG of states** where every distinct state is evaluated once.

In live interviews, speed comes from **pattern recognition before coding**: identifying within 30 seconds whether a problem is a 1D rolling recurrence, a 0/1 vs. Unbounded Knapsack reduction, a 2D two-sequence alignment, a patience-sorted LIS, a fixed-length interval split, a post-order Tree tuple, or a state machine—and knowing immediately when DP is the **wrong** tool.

### 30-Second Signal $\to$ Pattern Classifier

| Problem Signal | DP Pattern | Core State / Transition Trigger |
| :--- | :--- | :--- |
| `dp[i]` reads only `dp[i-1], dp[i-2]` | **Linear / Fibonacci** `🎯 T2` | `O(1)` space rolling variables |
| Pick items **at most once** + sum/capacity | **0/1 Knapsack** `🎯 T2` | 1D `dp[w]` iterating **`w` backward** |
| Pick items **unlimited times** + sum/capacity | **Unbounded Knapsack** `🎯 T2` | 1D `dp[w]` iterating **`w` forward**; coins outer = combinations |
| Two strings: align, edit, match, interleave | **LCS / 2D String** `🎯 T2` | Match $\to$ diagonal; mismatch $\to$ `max` or `1 + min` |
| One sequence: longest increasing / nesting | **LIS** `⚡ T1` | $O(N^2)$ `dp[i]` or $O(N \log N)$ `tails` + `bisect_left` |
| Contiguous max/min sum or product | **Kadane** `🎯 T2` | `cur = max(x, cur + x)`; init with `nums[0]`, never `0` |
| Split `[i..j]` at `k` or burst/print range | **Interval / MCM** `🎯 T2` | Fill by **increasing length**; base `dp[i][i]` |
| Grid paths, squares, health, 2 walkers | **Grid DP** `⚡ T1` | Forward row-major (Dungeon fills **reverse** from bottom-right) |
| Tree rob/skip, path bend, camera cover | **Tree DP** `🎯 T2` | Post-order DFS returning state tuple `(rob, skip)` |
| Buy/sell stock with cooldown, fee, or `k` | **State Machine** `🎯 T2` | Simultaneous transition from previous-day snapshot |
| $N \le 20$, visit all nodes / assign / cover | **Bitmask / Graph DP** `💤 T3` | `dp[mask][u]`; submask enum `sub = (sub - 1) & m` in $O(3^N)$ |
| Two optimal players; digit range `[L, R]` | **Game / Digit DP** `💤 T3` | Mover diff `gain - dp[next]`; `(pos, tight, started, extra)` |

**When NOT to use DP:** If the greedy choice is provably safe (interval scheduling, fractional knapsack $\to$ [Greedy](09-greedy.md)), if subproblems never overlap (Merge Sort $\to$ Divide & Conquer), if you need an explicit unweighted shortest path (BFS), or if $N \approx 10^9$ overflows state memory (closed-form math / binary search).

---

## 2. First-Principles Mechanics & Pattern Taxonomy

Every bottom-up DP obeys one rule: **when filling `dp[state]`, every dependency on the transition's RHS must already be finalized.** For example, two-sequence and grid tables depend on just three neighbors:

```mermaid
flowchart LR
    D["dp[i-1][j-1] — Diagonal (Match / Replace)"] --> X["dp[i][j]"]
    U["dp[i-1][j] — Up (Delete / Top)"] --> X
    L["dp[i][j-1] — Left (Insert / Left)"] --> X
```

Because `dp[i][j]` reads only row `i - 1` and left cell `[j - 1]`, row-major forward traversal guarantees readiness—and lets you collapse $O(M \cdot N)$ tables down to **$O(N)$ rolling space** as long as you preserve `prev_diag` (`dp[i-1][j-1]`) before overwriting `dp[j]`.

### 2.1 Linear & Fibonacci DP
`dp[i]` depends on a constant window of prior indices, collapsing to $O(1)$ scalar variables. **House Robber II** breaks circular adjacency (first and last house cannot both be robbed) by taking `max(rob_linear(nums[:-1]), rob_linear(nums[1:]))`. **Decode Ways** treats `'0'` as a dead single-digit branch while validating `10 <= two_digit <= 26`. **Word Break** checks `dp[i] = any(dp[j] and s[j:i] in words)` in $O(N^2)$ (or $O(N \cdot L_{\max})$).

### 2.2 0/1 & Unbounded Knapsack (Loop-Order & Reduction Proofs)
Both compress from `dp[i][w]` to a single 1D array `dp[w]`:
- **0/1 Knapsack (`w` backward `W -> wt`):** Guarantees `dp[w - wt]` still holds the **previous item's** value so item `i` is selected at most once.
- **Unbounded Knapsack (`w` forward `wt -> W`):** Intentionally reads `dp[w - wt]` **already updated in the current round**, allowing unlimited copies.
- **Counting loop order:** In *Coin Change II* (combinations), put `coins` outer / `w` inner so each coin's picks occur together (`[1, 2]` counted once). Putting `w` outer / `coins` inner counts permutations (`Combination Sum IV`).

| Reduction | `dp[w]` Meaning | Init | Transition | Classic Problems |
| :--- | :--- | :--- | :--- | :--- |
| **Max Value** | Max value $\le w$ | `0` | `max(dp[w], val + dp[w - wt])` | 0/1 Knapsack, Rod Cutting |
| **Reachability** | Can sum to `w`? | `dp[0]=True`, else `False` | `dp[w] \|= dp[w - num]` | Subset Sum, Partition Equal Subset (`sum // 2`) |
| **Count Ways** | Ways summing to `w` | `dp[0]=1`, else `0` | `dp[w] += dp[w - num]` | Target Sum (`(total + target) // 2`), Coin Change II |
| **Min Count** | Fewest items summing to `w` | `dp[0]=0`, else `inf` | `min(dp[w], 1 + dp[w - coin])` | Coin Change I, Perfect Squares |

**Ones and Zeroes (`LC 474`)** generalizes 0/1 Knapsack to two capacities `(m zeros, n ones)`: iterate **both** `z` and `o` backward!

### 2.3 LCS Family & 2D String Matching
`dp[i][j]` models prefixes `s1[:i]` and `s2[:j]`:
- **LCS** adds `1 + dp[i-1][j-1]` on match, else `max(dp[i-1][j], dp[i][j-1])`. From LCS directly come **Shortest Common Supersequence** (length `m + n - LCS`, reconstruct by walking back), **Longest Palindromic Subsequence** (`LCS(s, s[::-1])`), and **Min Insertions/Deletions for Palindrome** (`len(s) - LPS(s)`).
- **Edit Distance (`LC 72`)** seeds borders `dp[i][0] = i` and `dp[0][j] = j` (converting to/from empty string) and takes `1 + min(delete dp[i-1][j], insert dp[i][j-1], replace dp[i-1][j-1])` on mismatch.
- **Substring vs. Subsequence:** Subsequences preserve skipping (`max(up, left)`) and answer at `dp[m][n]`; **Longest Common Substring** demands contiguity, so mismatch **resets `dp[i][j] = 0`** and the answer is `max` across the whole table.
- **Regex (`LC 10`) vs. Wildcard (`LC 44`):** In regex, `*` modifies the **preceding** token (`p[j-2]`): zero copies skips both (`dp[i][j-2]`), one-or-more copies requires `p[j-2] in ('.', s[i-1])` and reads `dp[i-1][j]`. In wildcard, `*` stands alone (`dp[i-1][j] or dp[i][j-1]`).

### 2.4 Longest Increasing Subsequence (LIS) & Patience Sorting
- **$O(N^2)$ DP:** `dp[i] = length of LIS ending at index i = 1 + max(dp[j] for j < i if nums[j] < nums[i])`. Answer is `max(dp)`, not `dp[-1]`. Required when counting number of LIS (`LC 673`) or reconstructing parents.
- **$O(N \log N)$ Patience Sorting (`tails[]`):** `tails[L - 1]` stores the **smallest possible ending value** of any increasing subsequence of length `L`. Because `tails` stays sorted, binary search each `x` with `bisect_left(tails, x)` (strict `<`) or `bisect_right` (non-decreasing `<=`), replacing `tails[pos] = x` or appending. Crucially, **`tails` gives the exact length, NOT a valid subsequence itself!**
- **2D Nesting (*Russian Doll Envelopes*, `LC 354`):** Sort widths ascending and **heights descending on ties**, then run 1D `bisect_left` LIS on heights. Descending tie height guarantees two equal-width envelopes can never chain.

### 2.5 Kadane's Family (Contiguous Subarrays)
- **Standard Max Subarray:** `cur = max(x, cur + x)` initialized to `nums[0]` (NOT `0`, which breaks all-negative arrays).
- **Max Product Subarray:** A negative number swaps best and worst! Track both `cur_max` and `cur_min` from `(x, cur_max * x, cur_min * x)` simultaneously.
- **Max Circular Subarray:** Either stays inside `[0..n-1]` (`max_straight`) or wraps around (`total - min_subarray`), guarding the all-negative edge case (`max_wrap == 0` when `total == min_subarray`).

### 2.6 Interval / MCM & Palindrome DP
When `dp[i][j]` splits an interval `[i..j]` at every midpoint `k`, short intervals must exist before longer ones—so **always iterate `length` ascending in the outer loop**, `i` inside, `j = i + length - 1`. Includes *Matrix Chain Multiplication*, *Burst Balloons*, *Longest Palindromic Subsequence*, and *Palindrome Partitioning II / III*. For *Longest Palindromic Substring* (`LC 5`), expand-around-center across `2n - 1` centers runs in $O(N^2)$ time with **$O(1)$ space** (Manacher's achieves $O(N)$ if explicitly requested).

### 2.7 Grid DP & Two-Walker Compression
Forward grids (`Unique Paths`, `Min Path Sum`, `Maximal Square` via `1 + min(up, left, diag)`) fill top-left to bottom-right and compress to one $O(N)$ row. Two essential twists:
1. **Reverse Grid (`Dungeon Game`, `LC 174`):** Knowing minimum starting HP requires knowing future damage ahead—impossible forward, trivial backward from `(m-1, n-1)` using `max(1, min(right, down) - cell)`.
2. **Two Walkers (`Cherry Pickup I / II`, `LC 741 / 1463`):** Greedy "best trip twice" fails because trip 1 steals cherries trip 2 needs. Running both walkers simultaneously after `t` steps (`c1 = t - r1`, `c2 = t - r2`) tracks `(t, r1, r2)` in $O(N^3)$ time and $O(N^2)$ space, counting shared cells once.

### 2.8 Tree DP (Post-Order Tuple Contracts)
Subtrees are independent subproblems solved via **post-order DFS** in $O(N)$ time and $O(h)$ stack space:
- **House Robber III (`LC 337`):** Return `(rob_node, skip_node)` so parent computes `rob = val + l_skip + r_skip` and `skip = max(l) + max(r)`.
- **Binary Tree Max Path Sum (`LC 124`) & Diameter (`LC 543`):** Clamp negative arms to `0`, update global `best` using **both** arms (`val + left + right`), and return **only one arm** (`val + max(left, right)`) to parent.
- **Binary Tree Cameras (`LC 968`):** Post-order greedy 3-state (`0=COVERED`, `1=HAS_CAMERA`, `2=NOT_COVERED`), adding a camera at root if still `NOT_COVERED`.

### 2.9 Stock Trading State Machine
Every stock variant collapses into `dp[i][k][holding]`. Decrement `k` on **buy**; in 1D *Stock IV*, loop `j` **backward** (`k` down to `1`) so a same-day sale cannot unlock another buy. In **Stock with Cooldown (`LC 309`)**, snapshot `prev_sold = sold` before updating `sold = hold + p` and `rest = max(rest, prev_sold)`.

### 2.10 Graph & Bitmask DP (`💤 T3`)
When $N \le 20$, represent the visited subset as an $N$-bit integer `mask`:
- **TSP / Shortest Path Visiting All Nodes (`LC 847`):** `dp[mask][u]` transitions to `mask | (1 << v)` in $O(2^N \cdot N^2)$.
- **Canonical Assignment (`LC 1879` Min XOR Sum):** `i = mask.bit_count()` identifies the next unassigned element automatically, dropping complexity to **$O(2^N \cdot N)$**.
- **Group Partition via Submask Enumeration (`LC 1986`):** When peeling an arbitrary group (`sub` of `m`), iterate `sub = (sub - 1) & m` in **$O(3^N)$** total across all masks (each bit is either unused, in `m ^ sub`, or in `sub`).
- **DP on DAGs:** Process vertices in topological order (`dp[v] = max(dp[v], dp[u] + w)`) for longest paths in DAGs.

### 2.11 Game / Minimax, Digit DP & Advanced Optimizations (`💤 T3`)
- **Game / Minimax (`LC 486 / 1140`):** Store `(mover score - opponent score)` so `dp[l][r] = max(nums[l] - dp[l+1][r], nums[r] - dp[l][r-1])`; minus sign flips perspective without a min layer.
- **Digit DP (`LC 902 / 1012`):** Count numbers in `[0, N]` via `go(pos, extra, tight, started)` and answer `[A, B]` as `f(B) - f(A - 1)`.
- **Window / Monotonic Deque DP (`Jump Game VI`, `LC 1696`):** When `dp[i] = nums[i] + max(dp[i-k .. i-1])`, maintain a decreasing `deque` of indices for $O(N)$ total time.
- **Inverted-State DP (`Super Egg Drop`, `LC 887`):** Flip `dp[moves][eggs] = dp[moves-1][eggs-1] + dp[moves-1][eggs] + 1` (max floors testable in `moves`).

### Complexity & Space-Optimization Master Reference

| Pattern | Time | Unoptimized Space | Optimized Space | Inner Loop / Key Rule |
| :--- | :--- | :--- | :--- | :--- |
| **Linear / Kadane / Stock** | $O(N)$ | $O(N)$ | **$O(1)$** | Roll variables; snapshot `prev_sold` |
| **0/1 Knapsack** | $O(N \cdot W)$ | $O(N \cdot W)$ | **$O(W)$** | `w` **backward** (`W -> wt`) |
| **Unbounded Knapsack** | $O(N \cdot W)$ | $O(N \cdot W)$ | **$O(W)$** | `w` **forward** (`wt -> W`); coins outer |
| **LCS / Edit Distance** | $O(M \cdot N)$ | $O(M \cdot N)$ | **$O(\min(M, N))$** | Save `prev_diag` in 1-row roll |
| **LIS ($O(N \log N)$)** | $O(N \log N)$ | $O(N)$ | $O(N)$ | `bisect_left` on `tails` (length only) |
| **Interval / MCM** | $O(N^3)$ | $O(N^2)$ | $O(N^2)$ | Outer loop = **`length` ascending** |
| **Grid (Forward / Reverse)** | $O(M \cdot N)$ | $O(M \cdot N)$ | **$O(N)$** | Dungeon runs reverse bottom-right $\to$ `(0, 0)` |
| **Tree DP** | $O(N)$ | $O(h)$ stack | $O(h)$ | Post-order DFS returning state tuple |
| **Bitmask Assign / Partition** | $O(2^N \cdot N)$ / $O(3^N)$ | $O(2^N)$ | $O(2^N)$ | `sub = (sub - 1) & m` for partitions |

---

## 3. Worked Step-by-Step Trace

### Trace A: 0/1 vs. Unbounded Knapsack 1D Array (`items = [(wt=2, val=3), (wt=3, val=4)]`, `W = 5`)

Initial: `dp = [0, 0, 0, 0, 0, 0]` (`w = 0..5`).

**1. 0/1 Knapsack (Backward `w`):**
- Item 1 `(2, 3)` for `w = 5, 4, 3, 2`:
  - `dp[5] = max(0, 3+dp[3]=3) = 3`, `dp[4] = 3`, `dp[3] = 3`, `dp[2] = 3` $\implies$ `[0, 0, 3, 3, 3, 3]` (notice `dp[4]` stayed `3`, NOT `6`!).
- Item 2 `(3, 4)` for `w = 5, 4, 3`:
  - `dp[5] = max(3, 4 + dp[2]=7) = 7`, `dp[4] = max(3, 4 + dp[1]=4) = 4`, `dp[3] = max(3, 4 + dp[0]=4) = 4` $\implies$ `[0, 0, 3, 4, 4, 7]`. Optimal = **`7`**.

**2. Unbounded Knapsack (Forward `w`):**
- Item 1 `(2, 3)` for `w = 2, 3, 4, 5`:
  - `dp[2] = 3`, `dp[3] = 3`, **`dp[4] = max(0, 3 + dp[2]) = 6`**, `dp[5] = 6` $\implies$ `[0, 0, 3, 3, 6, 6]`.
- Item 2 `(3, 4)` for `w = 3, 4, 5`:
  - `dp[3] = 4`, `dp[4] = 6`, `dp[5] = max(6, 4 + dp[2]=7) = 7` $\implies$ Optimal `7` at `W=5`, and `6` (two copies of Item 1!) at `W=4`.

### Trace B: Edit Distance 2D Table (`word1 = "horse"`, `word2 = "ros"`)

`dp[i][j]` = min edits to convert `word1[:i]` into `word2[:j]`. Borders: `dp[i][0] = i`, `dp[0][j] = j`.

| `i \ j` | `0 ("")` | `1 ('r')` | `2 ('o')` | `3 ('s')` | Cell Calculation Highlight |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`0 ("")`** | `0` | `1` | `2` | `3` | Insert `j` chars |
| **`1 ('h')`** | `1` | `1` | `2` | `3` | `'h'!='r'` $\to$ `1 + min(1, 1, 0) = 1` (replace) |
| **`2 ('o')`** | `2` | `2` | **`1`** | `2` | `'o'=='o'` $\to$ `dp[1][1] = 1` (free diagonal!) |
| **`3 ('r')`** | `3` | `2` | `2` | `2` | `'r'=='r'` $\to$ `dp[2][0] = 2` |
| **`4 ('s')`** | `4` | `3` | `3` | **`2`** | `'s'=='s'` $\to$ `dp[3][2] = 2` |
| **`5 ('e')`** | `5` | `4` | `4` | **`3`** | `'e'!='s'` $\to$ `1 + min(dp[4][3]=2, dp[5][2]=4, dp[4][2]=3) = 3` (delete `'e'`) |

Result: **`dp[5][3] = 3`** (`horse -> rorse -> rose -> ros`).

### Trace C: LIS $O(N \log N)$ Patience Sorting (`tails[]`)

Input: `nums = [10, 9, 2, 5, 3, 7, 101, 18]`.

| `x` | `pos = bisect_left(tails, x)` | Action | `tails` After Step | Meaning (`len(tails)`) |
| :--- | :---: | :--- | :--- | :--- |
| `10` | `0` | Append | `[10]` | Best tail of len 1 is `10` |
| `9` | `0` | Replace `tails[0]` | `[9]` | Lower tail improves future extension |
| `2` | `0` | Replace `tails[0]` | `[2]` | Best len-1 tail is now `2` |
| `5` | `1` | Append | `[2, 5]` | Best len-2 tail is `5` |
| `3` | `1` | Replace `tails[1]` | `[2, 3]` | `[2, 3]` dominates `[2, 5]` |
| `7` | `2` | Append | `[2, 3, 7]` | Len 3 |
| `101` | `3` | Append | `[2, 3, 7, 101]` | Len 4 |
| `18` | `3` | Replace `tails[3]` | **`[2, 3, 7, 18]`** | Final LIS length = **`4`** |

**Counterexample proving `tails` is NOT always the LIS:** On `[10, 20, 5]`, `tails` evolves `[10] -> [10, 20] -> [5, 20]`. Length `2` is exact (`[10, 20]`), yet `[5, 20]` is not an increasing subsequence in input order!

---

## 4. Minimal Code Pattern

### 4.1 Linear, Kadane & Stock State Machines

```python
from bisect import bisect_left, bisect_right
from collections import deque
from functools import lru_cache
from typing import Optional


def house_robber_ii(nums: list[int]) -> int:
    """Circle houses: max of dropping last vs dropping first."""
    if len(nums) == 1:
        return nums[0]

    def rob_linear(arr: list[int]) -> int:
        prev2 = prev1 = 0
        for x in arr:
            prev2, prev1 = prev1, max(prev1, prev2 + x)
        return prev1

    return max(rob_linear(nums[:-1]), rob_linear(nums[1:]))


def word_break(s: str, word_dict: list[str]) -> bool:
    words = set(word_dict)
    max_len = max((len(w) for w in words), default=0)
    dp = [False] * (len(s) + 1)
    dp[0] = True
    for i in range(1, len(s) + 1):
        for j in range(max(0, i - max_len), i):
            if dp[j] and s[j:i] in words:
                dp[i] = True
                break
    return dp[-1]


def max_product_subarray(nums: list[int]) -> int:
    """Kadane variant tracking cur_max and cur_min for negative sign flips."""
    cur_max = cur_min = best = nums[0]
    for x in nums[1:]:
        cands = (x, cur_max * x, cur_min * x)
        cur_max, cur_min = max(cands), min(cands)
        best = max(best, cur_max)
    return best


def max_circular_subarray(nums: list[int]) -> int:
    def kadane(arr: list[int]) -> int:
        cur = best = arr[0]
        for x in arr[1:]:
            cur = max(x, cur + x)
            best = max(best, cur)
        return best

    straight = kadane(nums)
    wrap = sum(nums) + kadane([-x for x in nums])
    return max(straight, wrap) if wrap != 0 else straight


def max_profit_k_transactions(k: int, prices: list[int]) -> int:
    """Stock IV: backward j loop prevents same-day buy-after-sell reuse."""
    n = len(prices)
    if n < 2 or k == 0:
        return 0
    if k >= n // 2:
        return sum(max(0, prices[i] - prices[i - 1]) for i in range(1, n))
    dp = [[0, float("-inf")] for _ in range(k + 1)]
    for p in prices:
        for j in range(k, 0, -1):
            dp[j][0] = max(dp[j][0], dp[j][1] + p)
            dp[j][1] = max(dp[j][1], dp[j - 1][0] - p)
    return int(dp[k][0])


def max_profit_cooldown(prices: list[int]) -> int:
    """Stock Cooldown: snapshot prev_sold before updating sold."""
    hold, sold, rest = float("-inf"), 0, 0
    for p in prices:
        prev_sold = sold
        sold = hold + p
        hold = max(hold, rest - p)
        rest = max(rest, prev_sold)
    return int(max(sold, rest))
```

### 4.2 0/1 & Unbounded Knapsack (With Reconstruction)

```python
def knapsack_01_and_reconstruct(
    weights: list[int], values: list[int], capacity: int
) -> tuple[int, list[int]]:
    """2D table allows item index reconstruction; 1D backward saves space."""
    n = len(weights)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        wt, val = weights[i - 1], values[i - 1]
        for w in range(capacity + 1):
            dp[i][w] = dp[i - 1][w]
            if wt <= w:
                dp[i][w] = max(dp[i][w], val + dp[i - 1][w - wt])
    chosen: list[int] = []
    w = capacity
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            chosen.append(i - 1)
            w -= weights[i - 1]
    return dp[n][capacity], chosen[::-1]


def can_partition(nums: list[int]) -> bool:
    """Partition Equal Subset Sum: 0/1 reachability with backward w loop."""
    total = sum(nums)
    if total % 2 != 0:
        return False
    target = total // 2
    dp = [False] * (target + 1)
    dp[0] = True
    for num in nums:
        for w in range(target, num - 1, -1):
            dp[w] = dp[w] or dp[w - num]
    return dp[target]


def coin_change_combinations(coins: list[int], amount: int) -> int:
    """Coin Change II: coins outer + amount forward counts unordered combinations."""
    dp = [0] * (amount + 1)
    dp[0] = 1
    for c in coins:
        for w in range(c, amount + 1):
            dp[w] += dp[w - c]
    return dp[amount]
```

### 4.3 LCS, Edit Distance, Pattern Matching & LIS $O(N \log N)$

```python
def edit_distance_1d(w1: str, w2: str) -> int:
    """Edit Distance in O(M * N) time and O(N) space saving prev_diag."""
    m, n = len(w1), len(w2)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev_diag = dp[0]
        dp[0] = i
        for j in range(1, n + 1):
            temp = dp[j]
            if w1[i - 1] == w2[j - 1]:
                dp[j] = prev_diag
            else:
                dp[j] = 1 + min(dp[j], dp[j - 1], prev_diag)
            prev_diag = temp
    return dp[n]


def is_match_regex(s: str, p: str) -> bool:
    """LC 10: '*' repeats preceding p[j-2] zero or more times."""
    m, n = len(s), len(p)
    dp = [[False] * (n + 1) for _ in range(m + 1)]
    dp[0][0] = True
    for j in range(2, n + 1):
        if p[j - 1] == "*":
            dp[0][j] = dp[0][j - 2]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if p[j - 1] == "*":
                dp[i][j] = dp[i][j - 2]
                if p[j - 2] in (".", s[i - 1]):
                    dp[i][j] = dp[i][j] or dp[i - 1][j]
            elif p[j - 1] in (".", s[i - 1]):
                dp[i][j] = dp[i - 1][j - 1]
    return dp[m][n]


def lis_length(nums: list[int], strict: bool = True) -> int:
    """Patience sorting in O(N log N). tails gives length, not the sequence."""
    tails: list[int] = []
    search = bisect_left if strict else bisect_right
    for x in nums:
        pos = search(tails, x)
        if pos == len(tails):
            tails.append(x)
        else:
            tails[pos] = x
    return len(tails)


def max_envelopes(envelopes: list[list[int]]) -> int:
    """Russian Doll Envelopes: sort width asc, height desc on ties -> LIS."""
    envelopes = sorted(envelopes, key=lambda e: (e[0], -e[1]))
    return lis_length([h for _, h in envelopes], strict=True)
```

### 4.4 Interval/MCM, Grid, Tree & Advanced (`💤 T3`) Patterns

```python
def matrix_chain_multiplication(dims: list[int]) -> int:
    """Interval DP: fill strictly by increasing subchain length."""
    n = len(dims) - 1
    dp = [[0] * (n + 1) for _ in range(n + 1)]
    for length in range(2, n + 1):
        for i in range(1, n - length + 2):
            j = i + length - 1
            dp[i][j] = float("inf")  # type: ignore[assignment]
            for k in range(i, j):
                cost = dp[i][k] + dp[k + 1][j] + dims[i - 1] * dims[k] * dims[j]
                dp[i][j] = min(dp[i][j], cost)
    return dp[1][n]


def maximal_square(matrix: list[list[str]]) -> int:
    """Grid DP compressed to O(N) row + scalar prev_diag."""
    if not matrix or not matrix[0]:
        return 0
    m, n = len(matrix), len(matrix[0])
    dp = [0] * (n + 1)
    max_side = 0
    for r in range(1, m + 1):
        prev_diag = 0
        for c in range(1, n + 1):
            temp = dp[c]
            if matrix[r - 1][c - 1] == "1":
                dp[c] = 1 + min(dp[c], dp[c - 1], prev_diag)
                max_side = max(max_side, dp[c])
            else:
                dp[c] = 0
            prev_diag = temp
    return max_side * max_side


def calculate_minimum_hp(dungeon: list[list[int]]) -> int:
    """Dungeon Game (LC 174): reverse fill from bottom-right to top-left."""
    m, n = len(dungeon), len(dungeon[0])
    dp = [float("inf")] * (n + 1)
    dp[n - 1] = 1
    for r in range(m - 1, -1, -1):
        for c in range(n - 1, -1, -1):
            need = min(dp[c], dp[c + 1]) - dungeon[r][c]
            dp[c] = max(1, int(need))
    return int(dp[0])


def cherry_pickup(grid: list[list[int]]) -> int:
    """LC 741: two simultaneous down-right walkers with c = t - r."""
    n = len(grid)
    neg = float("-inf")
    dp = [[neg] * n for _ in range(n)]
    dp[0][0] = grid[0][0]
    for t in range(1, 2 * n - 1):
        nxt = [[neg] * n for _ in range(n)]
        lo = max(0, t - n + 1)
        hi = min(n - 1, t)
        for r1 in range(lo, hi + 1):
            for r2 in range(r1, hi + 1):
                c1, c2 = t - r1, t - r2
                if grid[r1][c1] == -1 or grid[r2][c2] == -1:
                    continue
                best = max(
                    dp[r1][r2],
                    dp[r1 - 1][r2] if r1 else neg,
                    dp[r1][r2 - 1] if r2 else neg,
                    dp[r1 - 1][r2 - 1] if r1 and r2 else neg,
                )
                if best != neg:
                    gain = grid[r1][c1] + (grid[r2][c2] if r1 != r2 else 0)
                    nxt[r1][r2] = best + gain
        dp = nxt
    return int(max(0, dp[n - 1][n - 1]))


class TreeNode:
    def __init__(
        self,
        val: int = 0,
        left: Optional["TreeNode"] = None,
        right: Optional["TreeNode"] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right


def house_robber_iii(root: Optional[TreeNode]) -> int:
    """Tree DP: post-order DFS returning (rob_node, skip_node)."""
    def dfs(node: Optional[TreeNode]) -> tuple[int, int]:
        if not node:
            return 0, 0
        l_rob, l_skip = dfs(node.left)
        r_rob, r_skip = dfs(node.right)
        return node.val + l_skip + r_skip, max(l_rob, l_skip) + max(r_rob, r_skip)

    return max(dfs(root))


def tsp_bitmask(dist: list[list[int]]) -> int:
    """T3 Bitmask DP: shortest Hamiltonian cycle over N <= 20 nodes."""
    n = len(dist)
    full = (1 << n) - 1

    @lru_cache(maxsize=None)
    def dp(mask: int, u: int) -> int:
        if mask == full:
            return dist[u][0]
        return min(
            dist[u][v] + dp(mask | (1 << v), v)
            for v in range(n)
            if not (mask >> v & 1)
        )

    return dp(1, 0)


def min_sessions_submask(tasks: list[int], session_time: int) -> int:
    """T3 Partition Bitmask DP: enumerate submasks in O(3^N)."""
    n = len(tasks)
    full = 1 << n
    need = [0] * full
    for m in range(1, full):
        low = (m & -m).bit_length() - 1
        need[m] = need[m & (m - 1)] + tasks[low]
    dp = [float("inf")] * full
    dp[0] = 0
    for m in range(1, full):
        sub = m
        while sub:
            if need[sub] <= session_time:
                dp[m] = min(dp[m], dp[m ^ sub] + 1)
            sub = (sub - 1) & m
    return int(dp[full - 1])


def jump_game_vi(nums: list[int], k: int) -> int:
    """Monotonic Deque DP: O(N) sliding window max over dp[i-k .. i-1]."""
    dp = [0] * len(nums)
    dp[0] = nums[0]
    dq: deque[int] = deque([0])
    for i in range(1, len(nums)):
        while dq[0] < i - k:
            dq.popleft()
        dp[i] = nums[i] + dp[dq[0]]
        while dq and dp[dq[-1]] <= dp[i]:
            dq.pop()
        dq.append(i)
    return dp[-1]


def count_no_repeat_digits(limit: int) -> int:
    """T3 Digit DP: (pos, used_mask, tight, started) on [0, limit]."""
    s = str(limit)

    @lru_cache(maxsize=None)
    def go(pos: int, used: int, tight: bool, started: bool) -> int:
        if pos == len(s):
            return 1
        hi = int(s[pos]) if tight else 9
        total = 0
        for d in range(hi + 1):
            nt = tight and d == hi
            if not started and d == 0:
                total += go(pos + 1, used, nt, False)
            elif not (used >> d & 1):
                total += go(pos + 1, used | (1 << d), nt, True)
        return total

    return go(0, 0, True, False)
```

For all 86 pattern implementations and full walkthroughs, open [DP Patterns & 86 Python Implementations](../dp-patterns/readme.md), [DP Practice Walkthroughs](../04-practice/algorithms/08-dynamic-programming.md), and the runnable [Binary Search, Backtracking & DP Lab](../labs/05_binary_search_backtrack_dp.py).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| # | Failure Mode / Edge Case | Symptom | Fix |
| :- | :--- | :--- | :--- |
| 1 | **1D Knapsack loop direction flipped** | Reuses item twice in 0/1 or misses reuse in Unbounded | 0/1 loops `w` **backward**; Unbounded loops `w` **forward** |
| 2 | **Counting DP base `dp[0] = 0`** | Multiplies/adds zero everywhere $\implies$ returns `0` | `dp[0] = 1` (one empty way); check `MOD = 10**9 + 7` on every `+=` |
| 3 | **Kadane initialized at `0`** | Returns `0` instead of `-1` on `[-3, -1, -5]` | Initialize `cur = best = nums[0]` and iterate from `nums[1:]` |
| 4 | **Returning `dp[-1]` on ending-at-`i` DP** | Understates LIS (`LC 300`) when best sequence ends earlier | Return `max(dp)`, not `dp[-1]` |
| 5 | **Reading `tails` as actual LIS** | Invalid element order (`[5, 20]` from `[10, 20, 5]`) | Use `tails` only for length; store `parent[]` in $O(N^2)$ to reconstruct |
| 6 | **Missing `prev_diag` in 1-row 2D compression** | Overwrites `dp[j-1]` before diagonal reads it | Snapshot `temp = dp[j]` before update; assign `prev_diag = temp` |
| 7 | **Stock Cooldown overwrites `sold` in place** | Lets `rest` use same-day sale | Snapshot `prev_sold = sold` before updating `sold` and `rest` |
| 8 | **Dungeon Game written forward** | Fails to ensure HP stays $\ge 1$ along future path | Fill **backward** from `(m-1, n-1)` to `(0, 0)` |
| 9 | **Interval DP loops outer on `l`** | Reads uncomputed longer subintervals as `0` | Outer loop = **`length` ascending**; inner = `l` |
| 10 | **Regex `*` omits zero-occurrence skip** | Rejects `""` or `"b"` against `"a*b"` | Check `dp[i][j-2]` (skipping `p[j-2:j]`) and init `dp[0][j] = dp[0][j-2]` |
| 11 | **Substring vs. Subsequence reset** | Counts non-contiguous matches in Longest Common Substring | Reset `dp[i][j] = 0` on mismatch and track global `max` |
| 12 | **Digit DP omits `started` flag** | Treats `7` as `007`, falsely rejecting `0` as repeated | Keep `started = False` while consuming leading zeros |

**What breaks first in interviews:** Collapsing a 2D state into 1D or scalar variables prematurely—overwriting `prev_diag` (Edit Distance / Maximal Square), overwriting `sold` (Stock Cooldown), or looping `w` forward in 0/1 Knapsack—before verifying the unoptimized 2D table.

---

## 6. Interview Angles

### 8-Step L3 DP Communication Script & Rapid Problem Table

In a live round: **(1)** Restate objective (`max`/`min`/`count`), **(2)** Name the DP family, **(3)** State `dp[...]` in one exact sentence, **(4)** Give the transition, **(5)** Anchor base cases, **(6)** Derive loop direction, **(7)** Code cleanly, **(8)** Offer space compression.

| Tier | Problem | Pattern | Gotcha |
| :- | :--- | :--- | :--- |
| `⚡ T1` | **LIS** (`LC 300`) | $O(N^2)$ / Patience `bisect_left` | Answer is `max(dp)`; `tails` is length-only |
| `⚡ T1` | **Unique Paths / Min Path Sum** (`LC 62` / `64`) | Grid DP | Init row 0 / col 0 as `1`s or prefix sums |
| `🎯 T2` | **Climbing Stairs / House Robber I & II** | Linear DP | Circle splits into `[:-1]` vs `[1:]`; $O(1)$ space |
| `🎯 T2` | **Coin Change I & II** (`LC 322` / `518`) | Unbounded Knapsack | I: `min` + `inf` sentinel; II: `+=`, coins outer |
| `🎯 T2` | **Partition Equal Subset / Target Sum** | 0/1 Knapsack | `w` backward; Target Sum checks parity of `(total + t) // 2` |
| `🎯 T2` | **LCS / Edit Distance / LPS** | 2D String DP | Edit Distance borders = `i` and `j`; LPS = `LCS(s, s[::-1])` |
| `🎯 T2` | **Maximal Square** (`LC 221`) | Grid DP | `1 + min(top, left, diag)`; return `side * side` |
| `🎯 T2` | **House Robber III / Tree Max Path Sum** | Tree DP | Return `(rob, skip)`; Max Path clamps negative arms to `0` |
| `🎯 T2` | **Stock Cooldown / Stock IV** (`LC 309` / `188`) | State Machine | Save `prev_sold`; backward `k` in Stock IV |
| `🎯 T2` | **Russian Doll / Jump Game VI / Dungeon** | Optimized / Reverse | `(w asc, h desc)`; monotonic deque; reverse fill |
| `💤 T3` | **Bitmask / Stone Game / Super Egg / Digit DP** | Advanced L4+ | Submask $O(3^N)$; mover-diff; `dp[moves][eggs]` |

### Q1 (Easy): How do you tell Kadane's Algorithm apart from Sliding Window, and why does initializing Kadane to `0` fail?
- **Answer:** Both scan contiguous subarrays in $O(N)$, but **Sliding Window** requires a monotone constraint on *non-negative* elements or character counts so expanding never shrinks a sum; **Kadane** handles arbitrary negative and positive numbers by deciding at each index `i` whether continuing `cur + x` helps or hurts compared to starting fresh at `x` (`cur = max(x, cur + x)`). Initializing `cur = best = 0` implicitly allows an empty subarray of sum `0`, which falsely beats every element on an all-negative array like `[-3, -1, -5]` (true answer `-1`); initializing both to `nums[0]` fixes it cleanly.
- **Cross-questions to expect:**
  - *Why can't `Max Product Subarray` store only `cur_max`?* $\to$ A large negative `cur_min` multiplied by a negative `nums[i]` immediately flips into the largest positive product, so both `cur_max` and `cur_min` must be updated from the same snapshot.
- **Trap:** Returning `0` on `[-3, -1, -5]` or updating `cur_max` before computing `cur_min` using the *already overwritten* `cur_max`.

### Q2 (Medium): In *Russian Doll Envelopes* (`LC 354`), why sort width ascending and height *descending*, and why doesn't `tails[]` store the actual LIS?
- **Answer:** Sorting `(w, -h)` maps strict 2D nesting `(w1 < w2 and h1 < h2)` into a 1D strict LIS over heights `h`. If equal-width envelopes (`[3, 4]`, `[3, 5]`) were sorted ascending by height, LIS would illegally chain `[3, 4]` inside `[3, 5]` even though `3 < 3` is false; sorting heights **descending** (`[3, 5]` before `[3, 4]`) guarantees at most one envelope per width can appear in any strictly increasing height subsequence. In patience sorting, `tails[L - 1]` minimizes the ending value for length `L` across *all* subsequences seen so far, so overwriting `tails[0]` on `[10, 20, 5]` yields `tails = [5, 20]`—accurate length `2`, but invalid index order.
- **Cross-questions to expect:**
  - *How do you reconstruct the actual LIS in $O(N \log N)$ if required?* $\to$ Store `(val, index)` in `tails` (or maintain `tail_indices[L-1]`) plus a `parent[i]` array pointing to `tail_indices[pos - 1]` when placing `nums[i]`, then walk `parent` backward from `tail_indices[-1]`.
- **Trap:** Using `bisect_right` instead of `bisect_left` on strict LIS (allowing equal numbers `[2, 2]` to stack).

### Q3 (Medium): Why is *Dungeon Game* (`LC 174`) impossible to compute forward from `(0, 0)`, whereas *Min Path Sum* works forward?
- **Answer:** *Min Path Sum* tracks a pure additive cost where prefixes don't invalidate future prefixes (`0` clamping doesn't exist). In *Dungeon Game*, the knight must maintain `HP >= 1` at **every** cell: forward DP would need to track *both* current accumulated HP and the historical lowest dip, and a path with higher current HP could still require higher initial HP if its early dip was deeper—breaking optimal substructure forward! Working **backward** from `(m - 1, n - 1)` defines `dp[r][c]` cleanly as *"minimum HP needed **upon entering** `(r, c)` to survive to the end"*: `max(1, min(right, down) - dungeon[r][c])`, which depends solely on future cells.
- **Cross-questions to expect:**
  - *Can *Dungeon Game* still be space-optimized to $O(N)$?* $\to$ Yes! Because row `r` reads only `dp[r + 1][c]` and `dp[r][c + 1]`, looping `r` bottom-up and `c` right-to-left updates a single 1D row of size `n + 1` in place.
- **Trap:** Clamping to `max(0, ...)` instead of `max(1, ...)`—having `0` HP means the knight is dead!

### Q4 (Hard): Compare Bitmask DP assignment ($O(2^N \cdot N)$) vs. group partition submask enumeration ($O(3^N)$), and explain why *Super Egg Drop* inverts the DP state.
- **Answer:** When assigning items in canonical index order (`i = mask.bit_count()`, e.g., *Minimum XOR Sum*), each mask knows *which* item comes next, so transitions loop over $N$ remaining choices in $O(2^N \cdot N)$ total. When partitioning items into unordered groups (*Minimum Work Sessions*, `LC 1986`), any subset `sub` of `mask` can form the next session, requiring submask enumeration `sub = (sub - 1) & mask`; across all $2^N$ masks, the sum $\sum_{k=0}^N \binom{N}{k} 2^k = 3^N$ bounds runtime cleanly at $O(3^N)$. In *Super Egg Drop* (`LC 887`), `dp[eggs][floors]` costs $O(K N^2)$ (or $O(K N \log N)$ with binary search); inverting the state to `dp[moves][eggs]` = max floors distinguishable via `dp[m-1][e-1] + 1 + dp[m-1][e]` cuts both time and space to $O(K \cdot \text{moves}) \le O(K \log N)$.
- **Cross-questions to expect:**
  - *Why does `sub = (sub - 1) & mask` visit every non-empty submask of `mask` in strictly descending order without extra branches?* $\to$ Subtracting `1` clears the lowest set bit of `sub` and sets all lower bits to `1`; masking `& mask` zeroes out bits outside `mask`, landing cleanly on the exact next smaller submask!
- **Trap:** Double-counting the same subset or running $O(4^N)$ nested loops (`for sub in range(mask)`) instead of the $O(3^N)$ `(sub - 1) & mask` idiom.

---

## 7. Takeaways & Connections

- **Every DP reduces to state design + fill order:** state captures only what leaks from the past; bottom-up fill order computes every RHS dependency before the cell that reads it.
- **Master the five signature switches:** 0/1 backward vs. Unbounded forward, coins-outer combinations vs. amount-outer permutations, `tails` length-only in LIS, reverse fill in *Dungeon Game*, and `prev_sold` / `prev_diag` snapshots in rolling optimizations.
- **Next:** [Greedy, Intervals & Sweep Line](09-greedy.md) covers when local choices beat DP via exchange arguments.
- **Practice, Code & Labs:** [DP Practice Walkthroughs](../04-practice/algorithms/08-dynamic-programming.md) · [DP Patterns & 86 Python Implementations](../dp-patterns/readme.md) · [Runnable Lab 05 — Binary Search, Backtracking & DP](../labs/05_binary_search_backtrack_dp.py) · [Recursion to DP](07-recursion-to-dp.md) · [Pattern Recognition Master Sheet](../05-review/01-pattern-sheet.md)
