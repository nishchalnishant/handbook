---
module: "03 · Algorithms"
topic: "Algorithms Index & Quick Pattern Triggers"
subtopic: "Study Order, One-Line Pattern Recognition, and L3 Must-Solve Problem List"
prerequisites: ["../01-foundations/01-how-to-think.md", "../02-data-structures/README.md"]
difficulty: "beginner"
tags: ["algorithms", "index", "pattern-triggers", "roadmap"]
status: "unread"
---
# Algorithms — Study Guide & Pattern Index

```mermaid
flowchart LR
    A["Core Linear Scans (01-04: Sort, 2-Ptr, Window, Binary Search)"] --> B["Recursive Search (05-06: Recursion & Backtracking)"]
    B --> C["Optimization & State (07-08: Memo, Tabulation, DP Patterns)"]
    C --> D["Structures & Paradigms (09-11: Greedy, Union-Find, Graphs)"]
    D --> E["Specialized Toolkit (12-15: Strings, Bits, Math, Range Queries)"]
```

Study the algorithms module in numbered order—each lesson builds directly on the invariants of the previous ones. Pair every conceptual lesson with its matching problem set in [`04-practice/`](../04-practice/README.md) and review the cross-topic map in [Pattern Recognition Master Sheet](../05-review/01-pattern-sheet.md).

**Tier legend:** `⚡ T1` must master cold · `🎯 T2` build fluency · `💤 T3` skip at L3 / promote for L4+ ([roadmap details](../00-start-here/01-roadmap.md#tier-legend)).

---

## 1. Module Index (Study Order)

| # | Topic | File | Tier |
| :-- | :--- | :--- | :--- |
| 1 | Sorting & QuickSelect | [Sorting & QuickSelect](01-sorting.md) | `🎯 T2` |
| 2 | Two Pointers | [Two Pointers](02-two-pointers.md) | `⚡ T1` |
| 3 | Sliding Window | [Sliding Window](03-sliding-window.md) | `⚡ T1` |
| 4 | Binary Search & Search on Answer | [Binary Search & Search on Answer](04-binary-search.md) | `⚡ T1` |
| 5 | Recursion & Call-Stack Contracts | [Recursion & Call-Stack Contracts](05-recursion.md) | `⚡ T1` |
| 6 | Backtracking & Search Pruning | [Backtracking & Search Pruning](06-backtracking.md) | `⚡ T1` |
| 7 | Recursion to DP — Memoization & Tabulation | [Recursion to DP](07-recursion-to-dp.md) | `⚡ T1` |
| 8 | Dynamic Programming — Patterns & State Design | [Dynamic Programming](08-dynamic-programming.md) | `⚡ T1` |
| 9 | Greedy, Intervals & Sweep Line | [Greedy, Intervals & Sweep Line](09-greedy.md) | `🎯 T2` |
| 10 | Union-Find (Disjoint Set Union) | [Union-Find](10-union-find.md) | `🎯 T2` |
| 11 | Graph Algorithms — Shortest Paths, MST & DAGs | [Graph Algorithms](11-graph-algorithms.md) | `⚡ T1` / `🎯 T2` |
| 12 | String Matching & Rolling Hash | [String Algorithms](12-string-algorithms.md) | `🎯 T2` |
| 13 | Bit Manipulation | [Bit Manipulation](13-bit-manipulation.md) | `🎯 T2` |
| 14 | Math & Number Theory | [Math & Number Theory](14-math-and-number-theory.md) | `🎯 T2` |
| 15 | Range Queries (Prefix Sum, Fenwick, Segment Tree) | [Range Queries](15-range-queries.md) | `💤 T3` (prefix sums `⚡ T1`) |

---

## 2. Quick Pattern Triggers

Use this table for rapid interview-day recognition when reading a problem prompt for the first time.

| If you see... | Algorithm | Critical invariant |
| :--- | :--- | :--- |
| "Shortest path" in unweighted graph | BFS | Mark visited **before** enqueue |
| "Shortest path" weighted, non-negative edges | Dijkstra | Skip stale pops: `if d > dist[u]: continue` |
| "Negative edge weights" or "at most K stops" | Bellman-Ford ($K+1$ rounds) | Snapshot `dist` array each round |
| "Order tasks / prerequisites" | Kahn's Topological Sort | Cycle $\iff$ `len(order) < n` |
| "Minimize max / maximize min" with feasibility | Binary Search on Answer | Monotone `feasible(mid)`; keep valid via `hi = mid` or upper-mid |
| "Partition + pick items at most once" | 0/1 Knapsack | Inner capacity loop **backward** in 1D |
| "Partition + reuse items unlimitedly" | Unbounded Knapsack | Inner capacity loop **forward**; coins outer for combinations |
| "Two sequences — align & match" | LCS / Edit Distance DP | `dp[i][j] = 1 + dp[i-1][j-1]` on match; init borders |
| "All valid configurations / subsets" | Backtracking | Choose $\to$ explore $\to$ undo; copy `path[:]` at goal |
| "Locally optimal = globally optimal" | Greedy | Prove via exchange argument before coding |
| "Sorted array, find target or boundary" | Binary Search | `mid = lo + (hi - lo) // 2`; align `<` vs `<=` with update step |
| "Connected components / cycle in undirected graph" | Union-Find | `union()` returns `False` on first cycle edge |
| "XOR pair / single unique element" | Bit Manipulation (XOR) | `a ^ a = 0`; `a ^ 0 = a`; partition by lowest differing bit |
| "Touching interval boundary" | Greedy (sort by end) | Check `>=` vs `>` carefully on one tiny example |
| "Count inversions / cross-half pairs" | Merge Sort D&C | Count `len(left) - i` during `_merge`, not split |
| "All paths" in a DAG | DFS Backtracking (no visited) | Acyclic $\implies$ no infinite loops; still pop `path` |
| "State machine (hold / sell / cooldown)" | Multi-State DP | Compute all next states from previous step's snapshot |

---

## 3. L3 Must-Solve Problems (Algorithms)

Master these **28** core problems cold before entering coding loops.

| # | Problem | Topic | Core Pattern |
| :- | :--- | :--- | :--- |
| 1 | [Two Sum II (Sorted)](../04-practice/algorithms/02-two-pointers.md) | Two Pointers | Converging opposite-end scan |
| 2 | [3Sum](../04-practice/algorithms/02-two-pointers.md) | Two Pointers | Sort + converging inner scan + multi-level dedup |
| 3 | [Container With Most Water](../04-practice/algorithms/02-two-pointers.md) | Two Pointers | Move shorter wall (`min` height bottleneck) |
| 4 | [Trapping Rain Water](../04-practice/algorithms/02-two-pointers.md) | Two Pointers / Stack | Two-pointer `l_max`/`r_max` or monotonic stack |
| 5 | [Minimum Window Substring](../04-practice/algorithms/03-sliding-window.md) | Sliding Window | Variable expand/shrink + `need`/`missing` counter |
| 6 | [Sliding Window Maximum](../04-practice/algorithms/03-sliding-window.md) | Sliding Window | Monotonic decreasing index deque |
| 7 | [Binary Search (Exact)](../04-practice/algorithms/04-binary-search.md) | Binary Search | `lo <= hi`, `mid = lo + (hi - lo) // 2` |
| 8 | [Search in Rotated Sorted Array](../04-practice/algorithms/04-binary-search.md) | Binary Search | Identify sorted half (`nums[lo] <= nums[mid]`) first |
| 9 | [Koko Eating Bananas](../04-practice/algorithms/04-binary-search.md) | Binary Search | Binary search on answer + ceiling-division `feasible()` |
| 10 | [Climbing Stairs](../04-practice/algorithms/08-dynamic-programming.md) | Dynamic Programming | Linear / Fibonacci rolling variables |
| 11 | [Coin Change](../04-practice/algorithms/08-dynamic-programming.md) | Dynamic Programming | Unbounded knapsack (`inf` sentinel + `min`) |
| 12 | [Word Break](../04-practice/algorithms/08-dynamic-programming.md) | Dynamic Programming | Linear DP + word HashSet |
| 13 | [Longest Common Subsequence](../04-practice/algorithms/08-dynamic-programming.md) | Dynamic Programming | Two-sequence 2D table (optimizes to 1D row) |
| 14 | [Maximal Square](../04-practice/algorithms/08-dynamic-programming.md) | Dynamic Programming | Grid DP (`1 + min(up, left, diag)`) |
| 15 | [Subsets](../04-practice/algorithms/06-backtracking.md) | Backtracking | Include/exclude with `start` index |
| 16 | [Combination Sum](../04-practice/algorithms/06-backtracking.md) | Backtracking | Unbounded reuse — pass `i` instead of `i + 1` |
| 17 | [Word Search](../04-practice/algorithms/06-backtracking.md) | Backtracking | Grid DFS + in-place `'#'` mark and restore |
| 18 | [Generate Parentheses](../04-practice/algorithms/06-backtracking.md) | Backtracking | Track `open`/`close` counts; prune invalid branches |
| 19 | [N-Queens](../04-practice/algorithms/06-backtracking.md) | Backtracking | Constraint sets (`cols`, `r+c`, `r-c`) or bitmasks |
| 20 | [Course Schedule](../04-practice/algorithms/11-graph-algorithms.md) | Graphs | Kahn's topological sort or 3-color DFS |
| 21 | [Word Ladder](../04-practice/algorithms/11-graph-algorithms.md) | Graphs | Shortest unweighted path via BFS on implicit graph |
| 22 | [Pacific Atlantic Water Flow](../04-practice/algorithms/11-graph-algorithms.md) | Graphs | Reverse multi-source BFS/DFS from borders |
| 23 | [Redundant Connection](../04-practice/algorithms/10-union-find.md) | Union-Find | First edge whose endpoints already share a root |
| 24 | [Cheapest Flights Within K Stops](../04-practice/algorithms/11-graph-algorithms.md) | Graph Algorithms | Bellman-Ford ($K+1$ iterations) with temp array |
| 25 | [Merge Intervals](../04-practice/algorithms/09-greedy.md) | Greedy | Sort by `start`; merge overlapping `max(end, next_end)` |
| 26 | [Insert Interval](../04-practice/algorithms/09-greedy.md) | Greedy | Three-phase scan (before, overlap merge, after) |
| 27 | [Task Scheduler](../04-practice/algorithms/09-greedy.md) | Greedy | Max-frequency bucket slot formula |
| 28 | [Maximum Subarray](../04-practice/algorithms/08-dynamic-programming.md) | Kadane / D&C | Reset running sum when `x > cur + x` |

**Navigation:** [Data Structures Index](../02-data-structures/README.md) · [Practice Problem Index](../04-practice/README.md) · [Runnable Coding Labs](../labs/README.md) · [4-Week Roadmap](../00-start-here/01-roadmap.md)
