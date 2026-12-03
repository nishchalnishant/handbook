---
module: "03 · Algorithms"
topic: "Recursion to DP — Memoization & Tabulation"
subtopic: "Fibonacci Call-Tree Autopsy, 5-Step Top-Down Method, 4-Step Mechanical Tabulation, Rolling-Row Compression, and State Discovery"
prerequisites: ["05-recursion.md", "06-backtracking.md"]
difficulty: "intermediate"
tags: ["recursion", "dynamic-programming", "memoization", "tabulation", "state-design", "space-optimization"]
status: "unread"
---
# Recursion to DP — From First Call to Bottom-Up Tables

```mermaid
flowchart LR
    D["1. Decision Sentence & Contract f(state)"] --> R["2. Brute Recursion + Identity Base"]
    R --> O{"3. Call Labels Repeat?"}
    O -->|"No (Disjoint Subproblems)"| DC["Divide & Conquer / Backtracking"]
    O -->|"Yes (Overlapping Subproblems)"| M["4. Top-Down Memoization (@lru_cache)"]
    M --> T["5. Bottom-Up Table (Dependency Order)"]
    T --> S["6. Space Optimization (Rolling Rows / Variables)"]
```

## 1. The Problem & Intuition

Dynamic Programming carries an undeserved aura of magic because learners jump straight to 2D tables (`dp[i][j]`) without seeing where the table came from. In reality, **every DP table is just a recursive call tree flattened into dependency order**—and the pivot from exponential recursion to polynomial DP comes from diagnosing a single disease.

Consider naive Fibonacci (`f(n) = f(n - 1) + f(n - 2)`). Calling `f(5)` splits into `f(4)` and `f(3)`, which split into overlapping descendants:

```mermaid
flowchart TD
    F5["f(5)"] --> F4["f(4)"]
    F5 --> F3B["f(3)"]
    F4 --> F3A["f(3)"]
    F4 --> F2A["f(2)"]
    F3A --> F2B["f(2)"]
    F3A --> F1A["f(1)"]
    F3B --> F2C["f(2)"]
    F3B --> F1B["f(1)"]
    F2A --> F1C["f(1)"]
    F2A --> F0A["f(0)"]
```

Count the call labels for `f(5)`: `f(3)` runs **2** times, `f(2)` runs **3** times, and `f(1)` runs **5** times. By `f(50)`, `f(2)` executes `Fib(49)` $\approx 7.8 \times 10^9$ times—and **every single call returns the exact same value `1`** because `f` is pure! The call tree holds $\Theta(1.618^n)$ nodes across only $n + 1$ distinct labels. **We are not doing exponential work; we are doing linear work exponentially many times.**

A problem is a **DP problem** if and only if its natural recursion has:
1. **Overlapping subproblems:** identical argument tuples recur across branches (otherwise memoizing buys nothing—Merge Sort has disjoint subproblems and is not DP).
2. **Optimal substructure:** the contract can be honored solely from sub-contract return values (the global optimum builds cleanly from sub-optima).

Nearly every DP recursion falls into one of five structural shapes. Before writing code, state the **decision sentence**—the single first or last choice at the current step:

| Shape | Contract Template | Decision Sentence Example | Canonical Problems |
| :--- | :--- | :--- | :--- |
| **1. Linear** | `f(i)` = answer for suffix/prefix from `i` | *"Rob house `i` and jump to `i+2`, or skip to `i+1`."* | Climbing Stairs, House Robber, Decode Ways, Word Break |
| **2. Two-Sequence** | `f(i, j)` = answer for `a[i:]` vs `b[j:]` | *"If `a[i]==b[j]`, match and advance both; else skip one."* | LCS, Edit Distance, Regex Matching |
| **3. Budget / Knapsack** | `f(i, rem)` = answer from `i` with `rem` left | *"Take item `i` (paying weight/cost) or skip it."* | Coin Change, Subset Sum, Target Sum |
| **4. Interval** | `f(l, r)` = optimal cost on span `(l, r)` | *"Pick which element `k` splits or pops **last** in `(l, r)`."* | Burst Balloons, Palindrome Subseq, MCM |
| **5. Structural (Tree)** | `f(node)` = tuple `(take, skip)` on subtree | *"Combine children's `(rob, skip)` pairs at parent."* | House Robber III, Binary Tree Cameras |

---

## 2. First-Principles Mechanics & Invariants

### The 5-Step Production Method (Top-Down First)

Run this exact sequence in an interview—narrating it out loud demonstrates complete command of correctness before optimization:

1. **Say the decision sentence:** Name the first (or last) choice cleanly (*"The last coin used in the optimal pile is one of `coins`."*).
2. **State the contract:** Define `f(state)` in one unambiguous sentence (*"`f(a)` = minimum coins to form amount `a`, or $\infty$ if impossible."*).
3. **Write the brute recursion with identity-loser base cases:** Impossible branches must return a sentinel that loses automatically (`float("inf")` for `min`, `float("-inf")` for `max`, `0` for count, `False` for OR), while empty valid targets return identity values (`0` coins for `a == 0`, `1` way to decode empty string `""`).
4. **Memoize on hashable state keys:** Add `@lru_cache(None)` (or `memo = {}`). **Never slice arrays or strings inside calls** (`f(s[1:])` copies $O(N)$ per call and makes cache keys $O(N^2)$ memory); pass integer indices `(i, j)` into closed-over input sequences.
5. **Compute complexity directly:**
   $$\text{Time} = (\text{number of distinct reachable states}) \times (\text{work per state excluding recursion})$$
   Fibonacci: $n \times O(1) = O(n)$. Coin Change: $\text{amount} \times O(\text{len(coins)})$. LCS: $n \cdot m \times O(1) = O(nm)$.

### The 4-Step Mechanical Translation: Top-Down $\to$ Bottom-Up

Top-down starts at the target query and lets the call stack resolve dependencies lazily. Bottom-up skips the call stack completely—eliminating Python's 1000-frame `RecursionError` and enabling rolling-row space optimization—by computing every cell in **dependency order** via a mechanical 4-step conversion:

1. **Allocate `dp` dimensioned by the argument tuple:** `f(i)` $\to$ `dp[n + 1]`; `f(i, j)` $\to$ `dp[m + 1][n + 1]` (the `+ 1` holds the empty-prefix/suffix base case).
2. **Seed base cases first:** Copy every base `return` branch directly into border cells (`dp[0]`, `dp[m][:]`, `dp[:][n]`).
3. **Derive loop direction strictly from RHS dependencies:** List every index expression `dp[...]` read on the right-hand side of the recurrence; every dependency must be written *before* the current cell.
4. **Read the answer from the original top-down call site:** Suffix contracts (`f(0)` / `f(0, 0)`) answer at `dp[0]` or `dp[0][0]`; prefix contracts (`f(n)` / `f(m, n)`) answer at `dp[n]` or `dp[m][n]`.

#### Iteration Order Cheat Sheet

| State Shape | Recursive Call Direction | Bottom-Up Fill Order | Why |
| :--- | :--- | :--- | :--- |
| `f(i)` suffix (`i..n-1`) | Calls `f(i + 1)`, `f(i + 2)` | `i` from **`n - 1` down to `0`** | Depends on larger (future) indices |
| `f(i)` prefix (`0..i`) | Calls `f(i - 1)`, `f(i - 2)` | `i` from **`0` up to `n`** | Depends on smaller (past) indices |
| `f(amt)` unbounded | Calls `f(amt - c)` | `amt` from **`0` up to `target`** | Depends on strictly smaller amounts |
| `f(i, w)` 0/1 knapsack | Calls `f(i + 1, w - wt)` | Outer `i`; 1D inner `w` **backward** (`W..wt`) | Must read *previous* item row before overwriting |
| `f(i, j)` two-string suffix | Calls `f(i + 1, j + 1)` | `i` **`m - 1` down to `0`**, `j` **`n - 1` down to `0`** | Depends on bottom, right, and bottom-right |
| `f(l, r)` interval | Splits at `k` into `(l, k)`, `(k, r)` | Outer **`length` ascending**, inner `l` | Shorter spans must finish before longer spans |
| `f(r, c)` grid paths | Calls `f(r - 1, c)`, `f(r, c - 1)` | `r` **`0..m-1`**, `c` **`0..n-1`** | Depends on top and left cells |

### Space Optimization & Loop-Order Semantics

When row `i` reads only row `i + 1` (or `i - 1`), drop the full 2D grid down to **two 1D rows** (`O(nm) -> O(m)` space), or even **one rolling row** if you save the diagonal scalar `prev_diag` before overwriting. Linear recurrences reading only 2 prior values collapse to **two variables** (`O(n) -> O(1)`).

The single most famous trap in 1D compression is **Knapsack capacity direction**:
- In **0/1 Knapsack** (each item used at most once), iterating capacity `w` **backward** ensures `dp[w - wt]` still holds the *previous item's* value; iterating forward lets `dp[w - wt]` be updated *during the current item's pass*, reusing the same item multiple times—which silently turns 0/1 Knapsack into **Unbounded Knapsack**!
- Similarly, in **counting DPs** (*Coin Change II* vs *Combination Sum IV*), nesting `coins` outer / `amount` inner commits each coin's count in order and counts **combinations**; nesting `amount` outer / `coins` inner lets every step pick any coin freely and counts **permutations**.

### State Design — The Creative Act (Diagnostic Rule)

> **The state is the minimal information about the past that makes the future solvable.**

Test any candidate state with one diagnostic question: *"If two different histories arrive at the same state key, is their optimal future identical?"* If yes, the state is complete. If no—if "it matters how I got here"—**the leaking fact is a missing state dimension.**

Watch state discovery happen live on **Best Time to Buy/Sell Stock with Cooldown**:
- Attempt 1: `f(i)` = best profit from day `i` onward. Write the body—and immediately hit a wall: *"Can I buy today, or am I holding a share, or did I sell yesterday?"*
- Name the leaks and promote them: add `holding: bool`, and handle the 1-day cooldown by jumping straight to `i + 2` whenever you sell! Thus `f(i, True) = max(prices[i] + f(i + 2, False), f(i + 1, True))` and `f(i, False) = max(-prices[i] + f(i + 1, True), f(i + 1, False))`. States = $n \times 2$.

When **forward decisions leak everywhere**, flip to deciding the **last action**. In *Burst Balloons* (`LC 312`), bursting balloon `k` first merges its left and right neighbors dynamically (history leaks across the entire array). Flipping the decision to *"which balloon `k` bursts **last** inside open interval `(l, r)`?"* fixes `k`'s neighbors permanently as `nums[l]` and `nums[r]`!

| Problem Flavor | What Leaks From the Past | Resulting State | Combiner From Question |
| :--- | :--- | :--- | :--- |
| Take/skip along line (House Robber) | Adjacent choice captured by `i + 2` jump | `i` | `"max profit"` $\to$ `max` (`base=0`) |
| Two sequences (LCS, Edit Distance) | Progress cursor in each string | `(i, j)` | `"longest / min ops"` $\to$ `max` / `min` |
| Budget constraint (Knapsack / Target Sum) | Remaining capacity or running sum | `(i, rem)` | `"ways / possible"` $\to$ `+` (`base=1`) / `or` (`base=True`) |
| Stock constraints | Holding status; remaining trades | `(i, holding)` / `(i, k, holding)` | `"max profit"` $\to$ `max` |
| Range / Palindrome / Burst Balloons | Remaining contiguous boundaries | `(l, r)` | `"max/min cost"` $\to$ `max` / `min` |

### Top-Down vs. Bottom-Up Interview Playbook

| Axis | Top-Down (Memoization) | Bottom-Up (Tabulation) |
| :--- | :--- | :--- |
| **Interview Default** | **Start here** — mirrors decision sentence directly; fewer off-by-one bugs | **Offer next** — removes recursion stack and unlocks rolling space |
| **State Coverage** | Computes only reachable states (wins on sparse DAGs) | Fills every table entry eagerly |
| **Stack Overflow Risk** | Hits Python `RecursionError` near depth $10^3$ | Zero call stack ($O(1)$ stack) |
| **Space Optimization** | Hard to drop past rows cleanly | Natural $O(nm) \to O(m)$ or $O(n) \to O(1)$ |

**Say this script out loud in interviews:** *"I'll define the recursive state and recurrence first as our proof of correctness, memoize on `[state keys]` for $O(\text{states} \times \text{work})$ time, and then—if you'd like—convert it to bottom-up tabulation to eliminate recursion depth and optimize space to $O(\dots)$."*

---

## 3. Worked Step-by-Step Trace

### Trace A: Coin Change (`amount = 7`) — Normal vs. `inf`-Poison Sentinels

Formula: `dp[a] = min(dp[a], 1 + dp[a - c])` for `c in coins`, initialized to `[0, inf, inf, ...]`.

- **With `coins = [1, 2, 5]`:**

| `a` | `0` | `1` | `2` | `3` | `4` | `5` | `6` | `7` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`dp[a]`** | `0` | `1` | `1` | `2` | `2` | `1` | `2` | **`2`** |
| **From** | base | `1+dp[0]` | `1+dp[0]` | `1+dp[1]` | `1+dp[2]` | `1+dp[0]` | `1+dp[1]` | `1+min(dp[6], dp[5], dp[2]) = 1+1` (`5+2`) |

- **With `coins = [2, 5]` (impossible odd amounts demonstrate `inf` poison):**

| `a` | `0` | `1` | `2` | `3` | `4` | `5` | `6` | `7` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`dp[a]`** | `0` | `inf` | `1` | `inf` | `2` | `1` | `3` | **`2`** |

Notice how `dp[1] = inf` and `dp[3] = inf` automatically lose every `min(...)` comparison (`1 + inf = inf`), while `dp[7]` finds `1 + dp[2] = 2` (`5 + 2`).

### Trace B: 2D LCS Table Filled Bottom-Right to Top-Left (`a = "abcde"`, `b = "ace"`)

Suffix contract `f(i, j)` = LCS of `a[i:]` and `b[j:]` reads `f(i+1, j+1)` on match and `max(f(i+1, j), f(i, j+1))` on mismatch, so fill `i` from `5` down to `0` and `j` from `3` down to `0`:

| `i \ j` | `0 ('a')` | `1 ('c')` | `2 ('e')` | `3 (end)` | Transition Note |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`5 (end)`** | `0` | `0` | `0` | `0` | Base row (`i == len(a)`) |
| **`4 ('e')`** | `1` | `1` | **`1`** | `0` | `'e' == 'e'` $\implies 1 + \text{dp}[5][3] = 1$; spreads left |
| **`3 ('d')`** | `1` | `1` | `1` | `0` | No match; copies `dp[4][j]` |
| **`2 ('c')`** | `2` | **`2`** | `1` | `0` | `'c' == 'c'` $\implies 1 + \text{dp}[3][2] = 2$ |
| **`1 ('b')`** | `2` | `2` | `1` | `0` | No match; copies `dp[2][j]` |
| **`0 ('a')`** | **`3`** | `2` | `1` | `0` | `'a' == 'a'` $\implies 1 + \text{dp}[1][1] = 3$ (Answer **`dp[0][0] = 3`**) |

### Trace C: Why 1D Knapsack Capacity Loop Direction Flips Problem Semantics

Single item `weight = 2`, `capacity = 4`, starting `dp = [T, F, F, F, F]`, update `dp[w] |= dp[w - 2]`:

| Loop Direction | `w` Visited | Reads | `dp` After Step | Result Semantics |
| :--- | :---: | :--- | :--- | :--- |
| **Forward** (`2 -> 4`) | `2` | `dp[0] = T` | `[T, F, T, F, F]` | Item used once |
| | `3` | `dp[1] = F` | `[T, F, T, F, F]` | — |
| | **`4`** | **`dp[2] = T` (written THIS pass!)** | **`[T, F, T, F, T]`** | **Item reused twice (Unbounded Knapsack)** |
| **Backward** (`4 -> 2`) | `4` | `dp[2] = F` (previous item row) | `[T, F, F, F, F]` | Safe |
| | `3` | `dp[1] = F` | `[T, F, F, F, F]` | Safe |
| | **`2`** | **`dp[0] = T`** | **`[T, F, T, F, F]`** | **Item used at most once (0/1 Knapsack)** |

---

## 4. Minimal Code Pattern

### Full-Pipeline Implementations (Memo $\to$ Tabulation $\to$ Space-Opt)

```python
from functools import lru_cache


def coin_change_both(coins: list[int], amount: int) -> int:
    """1. Coin Change (min coins): Top-Down -> Bottom-Up translation."""
    # Top-Down Memoized:
    @lru_cache(maxsize=None)
    def f(rem: int) -> float:
        if rem == 0:
            return 0
        if rem < 0:
            return float("inf")
        return 1 + min(f(rem - c) for c in coins)

    # Bottom-Up Tabulation (reads smaller amounts -> iterate ascending):
    dp = [float("inf")] * (amount + 1)
    dp[0] = 0
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a and dp[a - c] != float("inf"):
                dp[a] = min(dp[a], 1 + dp[a - c])
    _ = f(amount)  # top-down reference verified identically
    return -1 if dp[amount] == float("inf") else int(dp[amount])


def lcs_space_opt(a: str, b: str) -> int:
    """2. LCS: Suffix 2D table compressed to O(min(m, n)) rolling row."""
    if len(a) < len(b):
        a, b = b, a
    m, n = len(a), len(b)
    nxt = [0] * (n + 1)
    for i in range(m - 1, -1, -1):
        cur = [0] * (n + 1)
        for j in range(n - 1, -1, -1):
            if a[i] == b[j]:
                cur[j] = 1 + nxt[j + 1]
            else:
                cur[j] = max(nxt[j], cur[j + 1])
        nxt = cur
    return nxt[0]


def climb_stairs(n: int) -> int:
    """3. Linear Fibonacci DP in O(1) space."""
    if n <= 2:
        return n
    a, b = 1, 2
    for _ in range(3, n + 1):
        a, b = b, a + b
    return b


def house_robber(nums: list[int]) -> int:
    """4. Take/Skip linear DP: suffix recursion -> O(1) rolling variables."""
    next2 = next1 = 0
    for i in range(len(nums) - 1, -1, -1):
        curr = max(nums[i] + next2, next1)
        next2, next1 = next1, curr
    return next1


def decode_ways(s: str) -> int:
    """5. Decode Ways: '0' acts as dead-branch poison."""
    if not s or s[0] == "0":
        return 0
    prev2, prev1 = 1, 1  # dp[i-2], dp[i-1]
    for i in range(2, len(s) + 1):
        curr = 0
        if s[i - 1] != "0":
            curr += prev1
        if 10 <= int(s[i - 2 : i]) <= 26:
            curr += prev2
        prev2, prev1 = prev1, curr
    return prev1


def subset_sum_01(nums: list[int], target: int) -> bool:
    """6. 0/1 Knapsack boolean: backward w enforces single use per item."""
    dp = [False] * (target + 1)
    dp[0] = True
    for num in nums:
        for w in range(target, num - 1, -1):
            dp[w] = dp[w] or dp[w - num]
    return dp[target]


def edit_distance(a: str, b: str) -> int:
    """7. Two-sequence suffix DP with explicit border initialization."""
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][n] = m - i
    for j in range(n + 1):
        dp[m][j] = n - j
    for i in range(m - 1, -1, -1):
        for j in range(n - 1, -1, -1):
            if a[i] == b[j]:
                dp[i][j] = dp[i + 1][j + 1]
            else:
                dp[i][j] = 1 + min(dp[i + 1][j], dp[i][j + 1], dp[i + 1][j + 1])
    return dp[0][0]


def unique_paths_opt(m: int, n: int) -> int:
    """8. Grid DP compressed to a single O(n) row."""
    row = [1] * n
    for _ in range(1, m):
        for c in range(1, n):
            row[c] += row[c - 1]
    return row[-1]


def max_profit_cooldown(prices: list[int]) -> int:
    """9. State discovery: (i, holding) top-down -> O(1) 3-state machine."""
    hold, sold, rest = float("-inf"), 0, 0
    for p in prices:
        prev_sold = sold
        sold = hold + p
        hold = max(hold, rest - p)
        rest = max(rest, prev_sold)
    return int(max(sold, rest))


def max_coins_burst_balloons(nums: list[int]) -> int:
    """10. Interval DP ('last burst' flip): fill by increasing length."""
    arr = [1] + nums + [1]
    n = len(arr)
    dp = [[0] * n for _ in range(n)]
    for length in range(2, n):
        for l in range(0, n - length):
            r = l + length
            for k in range(l + 1, r):
                dp[l][r] = max(dp[l][r], arr[l] * arr[k] * arr[r] + dp[l][k] + dp[k][r])
    return dp[0][n - 1]
```

### 15-Problem Mechanical Conversion Reference

| # | Problem | State | Fill Order | Space-Opt | Key Conversion Lesson |
| :- | :--- | :--- | :--- | :--- | :--- |
| 1 | Climbing Stairs | `f(i)` ways to `i` | `i` $\uparrow$ | 2 vars | Smallest Fibonacci pipeline |
| 2 | Min Cost Climbing Stairs | `f(i)` min cost to `i` | `i` $\uparrow$ | 2 vars | Same shape, `min` + step cost |
| 3 | House Robber | `f(i)` max from `i..n-1` | `i` $\downarrow$ | 2 vars | Adjacency baked into `i + 2` |
| 4 | Decode Ways | `f(i)` ways for `s[i:]` | prefix `i` $\uparrow$ | 2 vars | `'0'` kills 1-digit branch |
| 5 | Coin Change | `f(amt)` min coins | `amt` $\uparrow$ | 1D array | Unbounded $\implies$ forward |
| 6 | Coin Change II | `f(i, amt)` ways from `i` | coins outer, `amt` $\uparrow$ | 1D array | Count = `+`; loop nesting matters |
| 7 | Subset Sum | `f(i, t)` reachable? | items outer, **`w` $\downarrow$** | 1D bool | 0/1 $\implies$ backward `w` |
| 8 | Partition Equal Subset | `f(i, sum//2)` | items outer, **`w` $\downarrow$** | 1D bool | Odd total $\to$ `False` upfront |
| 9 | Target Sum | `f(i, sum)` ways | item + offset / subset count | 1D array | Reduces to Subset Sum count |
| 10 | LCS | `f(i, j)` suffix LCS | `i` $\downarrow$, `j` $\downarrow$ | 1 row | Match adds diagonal `+ 1` |
| 11 | Edit Distance | `f(i, j)` min edits | `i` $\downarrow$, `j` $\downarrow$ | 1 row | Border row/col init required |
| 12 | Longest Palindromic Subseq | `f(l, r)` best in `[l, r]` | `length` $\uparrow$ | full table | Interval on single string |
| 13 | Unique Paths | `f(r, c)` paths | `r` $\uparrow$, `c` $\uparrow$ | 1 row | Top + left dependencies |
| 14 | Min Path Sum | `f(r, c)` min cost | `r` $\uparrow$, `c` $\uparrow$ | 1 row | Same grid, `min` combiner |
| 15 | Burst Balloons | `f(l, r)` max coins | `length` $\uparrow$ | full table | Decide **last** balloon popped |

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode / Bug | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Base case off-by-one / wrong identity** | Wrong answers on empty or 1-element inputs | Setting `"ways to make 0"` to `0` instead of `1` | Audit identity semantics: `ways(0)=1`, `min_cost(0)=0` |
| **Contract drift** | `i+1` and `i-1` mixed inside the same function | `f(i)` meant "suffix" in one branch and "prefix" in another | Re-state the single contract sentence and align every return |
| **Missing state dimension** | Fails whenever prior decisions constrain future ones | History leaks into the transition | Ask *"what leaks?"* and promote it to a parameter |
| **Wrong bottom-up fill direction** | Reads uninitialized zeros silently | Computed `dp[i]` before its RHS dependency was filled | Map every RHS index read $\to$ set loop direction strictly from that |
| **1D knapsack forward vs. backward flip** | Reuses items in 0/1 or undercounts in Unbounded | Same array updates in-place with opposite dependency semantics | `w` backward for 0/1; `w` forward for Unbounded |
| **Interval DP outer loop over `l`** | Returns `0` or misses split subintervals | `dp[l][r]` reads strictly shorter spans `(l, k)` and `(k, r)` | Outer loop = `length` ascending; inner = `l` |
| **Slicing inside `@lru_cache`** (`f(s[1:])`) | TLE or $O(N^2)$ memory bloat | Copies substring per frame and keys cache on $O(N)$ strings | Pass integer indices `(i, j)` into closed-over strings/lists |
| **Missing `inf` / `-inf` poison sentinel** | `min()` picks unreached `0` cells as free solutions | Unreachable cells left at `0` | Init impossible min states to `inf`; check `== inf` before return |
| **Reading answer from wrong cell** | Returns `0` or partial answer | Suffix contract read at `dp[n]` instead of `dp[0]` | Read at the exact cell corresponding to the initial top-down call |

**What breaks first in interviews:** Jumping straight to coding `dp[i][j]` loops before stating the recursive decision sentence and contract—causing wrong fill order, missing border initializations (e.g., Edit Distance), or an upside-down 1D knapsack loop.

---

## 6. Interview Angles

### Practice Ladder (Solve in Order With the 5-Step Method)

| # | Problem | What It Teaches |
| :- | :--- | :--- |
| 1 | Climbing Stairs `🎯 T2` $\to$ House Robber I/II `🎯 T2` | Complete R $\to$ M $\to$ B $\to$ S pipeline; circle split (`[:-1]` vs `[1:]`) |
| 2 | Decode Ways `🎯 T2` | Identity base `1` vs `'0'` poison sentinel |
| 3 | Coin Change I `🎯 T2` $\to$ Coin Change II `🎯 T2` | `inf`-poison vs count-combiner; combinations vs permutations nesting |
| 4 | Unique Paths `⚡ T1` $\to$ Min Path Sum `⚡ T1` | Same 2D grid, different combiners, single-row compression |
| 5 | Partition Equal Subset Sum `🎯 T2` | `(i, rem)` state + 1D backward loop |
| 6 | LCS `🎯 T2` $\to$ Edit Distance `🎯 T2` | Two-sequence shape + border initialization |
| 7 | Word Break `🎯 T2` $\to$ LIS `⚡ T1` | Variable choice set $\to$ $O(N \log N)$ binary-search crossover |
| 8 | Stock with Cooldown `🎯 T2` $\to$ Burst Balloons `🎯 T2` | Live state discovery $\to$ "last choice" interval inversion |
| 9 | Max Profit in Job Scheduling `🎯 T2` | DP + binary search seam ([How to Think](../01-foundations/01-how-to-think.md)) |

### Q1 (Easy): How do you compute the complexity of a memoized DP solution, and why can `@lru_cache` on `solve(s[1:])` silently violate that bound?
- **Answer:** A pure memoized recursion computes each reachable state's non-recursive body at most once, so $\text{Time} = (\text{distinct states}) \times (\text{work per state})$ and $\text{Space} = (\text{distinct states}) \times (\text{key/value size}) + O(\text{stack depth})$. If you pass a slice `s[1:]` instead of index `i`, Python copies $O(N)$ characters on every call and stores $O(N)$ string keys across $N$ states—silently inflating a $O(N)$ linear DP into $O(N^2)$ time and $O(N^2)$ cache memory.
- **Cross-questions to expect:**
  - *What happens if you pass a `list` argument to `@lru_cache`?* $\to$ Python raises `TypeError: unhashable type: 'list'`; keep mutable inputs in an outer scope and pass only hashable indices/integers into the recursive helper.
- **Trap:** Claiming memoized DP is "faster than tabulation" asymptotically—both share identical asymptotic time; memoization can even run slower due to Python function-call overhead when the state space is dense.

### Q2 (Medium): Explain mechanically why 0/1 Knapsack iterates capacity backward in 1D while Unbounded Knapsack iterates forward—and why loop nesting order flips combinations vs. permutations in counting DP.
- **Answer:** A 1D array collapses two logical rows (`dp_prev` and `dp_curr`) into one buffer. In **0/1 Knapsack**, computing `dp[w]` requires `dp_prev[w - wt]` (from the previous item); looping `w` **backward** (`W` down to `wt`) guarantees `dp[w - wt]` has not yet been updated in the current item's iteration, enforcing single use. Looping `w` **forward** reads `dp_curr[w - wt]` already updated by the current item, enabling arbitrary reuse (**Unbounded Knapsack**). For **counting** unbounded coins, putting `coins` in the outer loop commits all copies of coin 1 before ever considering coin 2, counting **combinations** (`[1, 2]` once); putting `amount` in the outer loop lets every amount freely append any coin at the end, counting **permutations** (`[1, 2]` and `[2, 1]` separately).
- **Cross-questions to expect:**
  - *Can you also optimize LCS (`O(nm) -> O(m)`) to a SINGLE 1D array instead of two rows?* $\to$ Yes: iterate `j` forward while holding `prev_diag` (the saved value of `dp[j]` from the previous row before it gets overwritten by `cur[j]`) so diagonal `dp[i-1][j-1]` remains accessible!
- **Trap:** Reversing outer/inner loops in *Coin Change II* without realizing it converts combinations into permutations.

### Q3 (Medium): When should you choose Top-Down memoization over Bottom-Up tabulation in a live interview?
- **Answer:** Start with **Top-Down** whenever designing from scratch under time pressure—especially on **sparse state spaces** (where bottom-up wastes time filling unreachable cells) or awkward dependency shapes like **Interval DP** and **Tree DP**. Switch to **Bottom-Up** whenever linear depth risks hitting CPython's `~1000`-frame `RecursionError` ($N > 10^3$), when tight loop constants matter, or when the interviewer asks the standard follow-up to **compress space from $O(N \cdot M)$ to $O(M)$ or $O(1)$**.
- **Cross-questions to expect:**
  - *Give a concrete problem where Top-Down beats Bottom-Up on runtime.* $\to$ *Target Sum* or *Stone Game II* with large arbitrary step jumps where most `(i, sum)` pairs are unreachable from `(0, 0)`.
- **Trap:** Raising `sys.setrecursionlimit(10**6)` instead of offering clean bottom-up tabulation when `n = 10^5`.

### Q4 (Hard): Why does a naive 1D state `f(i)` fail on *Stock with Cooldown* and *Burst Balloons*, and what principle systematically repairs each?
- **Answer:** The state diagnostic asks: *"Do all histories landing here share the exact same optimal future?"* On **Stock with Cooldown**, `f(i)` leaks two facts from the past: whether you currently hold a share and whether you sold yesterday—solved by adding `holding` to the state and jumping `i + 2` after a sale (`f(i, holding)`). On **Burst Balloons**, deciding which balloon pops *first* dynamically alters the neighbors of every surviving balloon across `(l, r)` so history leaks everywhere; flipping the decision to **which balloon pops last** inside `(l, r)` guarantees its left and right neighbors are fixed as `nums[l]` and `nums[r]`, restoring clean independent subproblems `(l, k)` and `(k, r)`.
- **Cross-questions to expect:**
  - *How can Stock with Cooldown compress from $n \times 2$ states down to $O(1)$ space?* $\to$ Track 3 scalar states per day (`hold`, `sold`, `rest`) updating simultaneously from the previous day's snapshot (`prev_sold`).
- **Trap:** Trying to burst the *first* balloon inside `f(l, r)` in *Burst Balloons*—the subintervals `(l, k)` and `(k, r)` are no longer independent!

---

## 7. Takeaways & Connections

- **Design recursion by contract, never by trace**; a DP problem is simply a pure recursive contract whose call tree repeats labels.
- **Top-down = recursion + hashable state cache** (`Time = states * work_per_state`); **Bottom-up = the exact same recurrence filled in dependency order.**
- **Stuck on state design?** Ask *"what leaks from the past?"* (add a dimension) or *"what if I decide the last action instead of the first?"*
- **Next:** [Dynamic Programming — Patterns & State Design](08-dynamic-programming.md) catalogs all 15 interview DP families, reductions, and $O(N \log N)$ / bitmask optimizations.
- **Practice & Review:** [DP Practice Walkthroughs](../04-practice/algorithms/08-dynamic-programming.md) · [Lab 05 — Binary Search, Backtracking & DP](../labs/05_binary_search_backtrack_dp.py) · [How to Think — Recursion & DP](../01-foundations/01-how-to-think.md) · [Graded Pattern Ladders](../05-review/02-ladders.md) · [Recursion Foundations](05-recursion.md)
