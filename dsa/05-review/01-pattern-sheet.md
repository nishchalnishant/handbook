---
module: "05 — Review & Interview Judgment"
topic: "Pattern Recognition Master Sheet"
subtopic: "60-second decision tree, DS/algorithm selection, core templates, pivot logic, implicit graphs, follow-up chains, hybrids, and phrase-to-technique lookup"
prerequisites: ["../01-foundations/01-how-to-think.md", "../01-foundations/02-complexity-and-python.md"]
difficulty: "intermediate"
tags: ["patterns", "cheatsheet", "decision-tree", "hybrids", "variants", "follow-ups"]
status: "unread"
---
# Pattern Recognition Master Sheet

Under a 45-minute clock, knowing twenty algorithms matters less than **selecting the right one in the first 60 seconds** and recognizing immediately when a hidden constraint forces a pivot. This sheet condenses the entire handbook into rapid classification trees, core templates, mental model shifts, common hybrids, and an exhaustive phrase-to-technique lookup.

```mermaid
flowchart TD
    IN["Read Constraints & Examples (N, Sorted?, Negatives?, Graph?)"] --> C1{"Contiguous Range?"}
    C1 -->|"Yes + Monotone"| SW["Sliding Window"]
    C1 -->|"Yes + Negatives / Exact Sum"| PH["Prefix Sum + Hash Map"]
    C1 -->|"No"| C2{"Sorted or Min-Max?"}
    C2 -->|"Yes"| BS["Binary Search / Two Pointers"]
    C2 -->|"No"| C3{"States, Grid, or Deps?"}
    C3 -->|"Yes"| GR["BFS / DFS / Topo / Dijkstra / DSU"]
    C3 -->|"No"| C4{"Top-K / Stream / O(1) Design?"}
    C4 -->|"Yes"| HP["Heap / Hash + DLL / Monotonic Stack"]
    C4 -->|"No"| DP["Backtracking (n <= 20) or DP (Overlapping Subproblems)"]
```

For the first-principles derivations behind these rules, pair this lookup sheet with [How to Think](../01-foundations/01-how-to-think.md) and [Complexity Budgets & Python Toolkit](../01-foundations/02-complexity-and-python.md). Tier tags follow the [Google L3 Roadmap](../00-start-here/01-roadmap.md#tier-legend).

---

## Quick Decision Trees

### By Keyword and Structural Constraint

| You Hear / See | Primary Pattern | Why It Fits |
|---|---|---|
| *"Contiguous subarray / substring"* | Sliding window, prefix sum | Window covers monotone ranges; prefix + map handles negatives in $O(1)$ per lookup |
| *"Subsequence"* | DP (take/skip), LIS | Non-contiguous choices depend on previous states |
| *"Sorted array"* | Binary search, two pointers | Order supports $O(\log N)$ halving or $O(N)$ end-convergence |
| *"Top K / Most frequent"* | Heap (size $K$), hash map, bucket sort | Heap keeps top $K$ in $O(N \log K)$; map counts frequencies |
| *"Dependencies / build order"* | Topological sort (DAG) | Directed edge $A \to B$ enforces prerequisite order |
| *"Shortest path"* (unweighted) | BFS | Level-by-level expansion hits shortest path first |
| *"Shortest path"* (weighted $\ge 0$) | Dijkstra | Min-heap always expands globally cheapest unvisited node |
| *"Maximize minimum / Minimize maximum"* | Binary search on answer | Bisect answer value and verify feasibility greedily |
| *"All possible ways"* vs *"Count ways"* | Backtracking (enumerate) vs DP (count) | Enumeration needs the tree; scalar counts cache overlapping subtrees |
| *"Kth smallest/largest"* (incl. sorted matrix) | Heap, Quickselect, BS on value | Heap $O(N \log K)$; Quickselect $O(N)$ avg; matrix BS counts $\le \text{mid}$ |
| *"Subarray sum $= K$"* | Prefix sum + hash map | `prefix_count[running_sum - K]` counts valid starts in $O(1)$ |
| *"Next greater / smaller"* | Monotonic stack | Pop and resolve stacked indices when newcomer breaks order |
| *"Dynamic connectivity / cycles"* | Union-Find (DSU) | Path-compressed `union` / `find` merges components in $O(\alpha(N))$ |
| *"Stream / running median"* | Two heaps | Max-heap (lower half) + min-heap (upper half) balanced within size 1 |
| *"Overlapping intervals / events"* | Sort + sweep / min-heap | Process sorted start/end events while tracking active intervals |
| *"Prefix lookup / max XOR pair"* | Trie | Walks shared character or bit prefixes once |
| *"Design a class with $O(1)$ ops"* | DS composition (map + DLL / array / heap) | Pair structures so each covers the other's slow op |

### 60-Second Problem $\to$ Pattern Tree (Canonical Links)

Identify the input shape and repeated operation, select a candidate below, state its invariant in one sentence, and verify on a 3-element example before coding:

| Problem Signal in First 60 Seconds | Pattern & Tier | Canonical Handbook Lesson |
|---|---|---|
| Contiguous subarray/substring with monotone validity | Sliding Window `⚡ T1` | [Sliding Window](../03-algorithms/03-sliding-window.md) · [Arrays](../02-data-structures/01-array.md) |
| Sorted input, pair/triplet sum, or palindrome convergence | Two Pointers `⚡ T1` | [Two Pointers](../03-algorithms/02-two-pointers.md) |
| Exact value in sorted/rotated array OR *"minimize max / maximize min"* | Binary Search & Search on Answer `⚡ T1` | [Binary Search](../03-algorithms/04-binary-search.md) |
| Unweighted shortest path, grid flood fill, or implicit states | BFS / DFS `⚡ T1` | [Graphs](../02-data-structures/11-graphs.md) · [Matrix](../02-data-structures/04-matrix.md) |
| Prerequisites, dependency ordering, or DAG cycle check | Topological Sort `⚡ T1` | [Graph Algorithms](../03-algorithms/11-graph-algorithms.md) · [Graphs](../02-data-structures/11-graphs.md) |
| Dynamic connectivity, grouping, or undirected cycle detection | Union-Find (DSU) `⚡ T1` | [Union-Find](../03-algorithms/10-union-find.md) |
| Weighted shortest path (non-negative or $\le K$ stops) | Dijkstra / Bellman-Ford `⚡ T1` | [Graph Algorithms](../03-algorithms/11-graph-algorithms.md) |
| Top-$K$, merge $K$ sorted lists, or running median | Heap / Priority Queue `⚡ T1` | [Heaps](../02-data-structures/10-heap.md) |
| Complement lookup, anagram grouping, or prefix-sum count | Hashing & Prefix Sum `⚡ T1` | [Hashing](../02-data-structures/02-hashing.md) · [Strings](../02-data-structures/03-string.md) |
| Prefix autocomplete, wildcard search, or max XOR | Trie `⚡ T1` | [Tries](../02-data-structures/09-trie.md) |
| Next greater/smaller, histogram area, or nested brackets | Monotonic Stack `⚡ T1` | [Stacks & Monotonic Stack](../02-data-structures/05-stack.md) |
| Overlapping intervals, scheduling, or sweep line | Sort + Greedy `🎯 T2` | [Greedy & Intervals](../03-algorithms/09-greedy.md) · [Sorting](../03-algorithms/01-sorting.md) |
| Enumerate all subsets, permutations, or constraint boards ($n \le 20$) | Backtracking `🎯 T2` | [Backtracking](../03-algorithms/06-backtracking.md) · [Recursion](../03-algorithms/05-recursion.md) |
| Optimal substructure + overlapping subproblems (1D, knapsack, grid, LCS) | Dynamic Programming `🎯 T2` | [Dynamic Programming](../03-algorithms/08-dynamic-programming.md) · [Recursion to DP](../03-algorithms/07-recursion-to-dp.md) |
| Design $O(1)$ cache, random set, snapshot, or rate limiter | DS Composition `⚡ T1 (L4)` | [Design a Data Structure](../02-data-structures/12-design-a-data-structure.md) |
| Exact substring matching, bit tricks, math, or mutable range queries | String / Bits / Math / Range Queries `💤 T3` | [Strings](../03-algorithms/12-string-algorithms.md) · [Bits](../03-algorithms/13-bit-manipulation.md) · [Math](../03-algorithms/14-math-and-number-theory.md) · [Range Queries](../03-algorithms/15-range-queries.md) |

---

## DS & Algorithm Selection

### Data Structure Selection & Upgrades

| Operation Needed | Primary Structure | Why / Notes |
|---|---|---|
| $O(1)$ lookup, membership, or frequency counts | HashMap / HashSet | Unordered; requires hashable keys |
| Ordered keys, floor / ceiling queries | Balanced BST / Sorted list + `bisect` | Preserves rank and predecessor/successor |
| Repeated $O(1)$ min or max peek with mutations | Heap (`heapq`) | Only maintains root extreme ($O(\log N)$ push/pop) |
| Running median | Two opposing heaps | Max-heap (left) + min-heap (right) |
| Push/pop at both ends, sliding-window max | `collections.deque` | $O(1)$ both ends; supports monotonic eviction |
| LIFO, nested parsing, next greater/smaller | Stack (monotonic) | Resolves most-recent unresolved items first |
| Prefix lookup / multi-word search pruning | Trie | $O(L)$ lookup independent of word count |
| Static range sums / batch range adds | Prefix sum / Difference array | $O(1)$ query or $O(1)$ deferred range update |
| Interleaved range updates and queries | Segment tree / BIT (`💤 T3`) | Out of L3/L4 scope—name conceptually and move on |
| Dynamic connectivity | Union-Find (DSU) | $O(\alpha(N))$ amortized union and find |

| Common Wrong Choice | Why It Fails |
|---|---|
| Linear array scan for key lookup | $O(N)$ per query; hash it to $O(1)$ |
| HashMap when range/floor/ceiling order is needed | Hash keys destroy ordering |
| Single heap for median | Median sits in the middle, not at either extreme |
| Adjacency matrix on sparse graphs | Wastes $O(V^2)$ memory and $O(V)$ neighbor iteration |
| Repeated substring checks across a dictionary | $O(N \cdot L)$ per query; Trie shares prefixes once |

### Algorithm Selection & Upgrades

| Upgrade Path | Complexity Jump |
|---|---|
| Nested loops over pairs $\to$ sort + two pointers | $O(N^2) \to O(N \log N)$ |
| Rescanning every window $\to$ sliding window | $O(N^2) \to O(N)$ |
| Exponential recursion $\to$ memoized DP | $O(2^N) \to O(\text{states} \times \text{work})$ |
| Repeated connectivity BFS $\to$ Union-Find | $O(Q \cdot V) \to O(Q \cdot \alpha(N))$ |
| Naive substring scan $\to$ KMP / Z / rolling hash | $O(N \cdot L) \to O(N + L)$ |

---

## Core Patterns at a Glance

### 1. Arrays & Strings

- **Prefix Sum:** Like a trip odometer—subtract two cumulative readings (`P[r + 1] - P[l]`) to measure any leg in $O(1)$. Pair with a frequency hash map seeded `{0: 1}` for subarray sum $= K$ with negatives.
- **Two Pointers:** Two readers closing from opposite ends (converging sums, *Container With Most Water*), fast/slow runners (cycles, midpoints), or same-direction reader/writer (in-place deduplication).
- **Sliding Window:** Expand `right` incrementally; `while invalid: shrink left`; record answer (`longest` outside the shrink loop, `shortest` inside a `while valid` shrink loop). Use a monotonic decreasing deque for sliding-window max.
- **Kadane's Algorithm:** Ride the current positive subarray (`curr = max(x, curr + x)`) and reset the moment cumulative prefix drops below zero (`global_max = max(global_max, curr)`).

### 2. Binary Search

- **Standard & Bounds:** Always verify loop invariant `[lo, hi]` and `mid = lo + (hi - lo) // 2`.
- **Rotated Sorted Array:** Compare `nums[mid]` with `nums[lo]` or `nums[hi]` to detect which half is strictly sorted, then test if `target` lies inside that sorted range.
- **Binary Search on Answer:** Bisect `[min_ans, max_ans]` using a monotonic `feasible(mid)` check (e.g., *Koko Eating Bananas*, *Split Array Largest Sum*).

### 3. Linked Lists

- **Fast/Slow Pointers:** `slow = fast = head; while fast and fast.next: slow = slow.next; fast = fast.next.next`. Meeting proves a cycle; resetting one pointer to `head` and stepping both by 1 finds the cycle entry.
- **In-Place Reversal:** Save `nxt = curr.next`, point `curr.next = prev`, advance `prev = curr; curr = nxt`.
- **Dummy Sentinel:** `dummy = ListNode(0, head)` removes head-deletion special cases cleanly.

### 4. Stack, Queue, Trees & Heaps

- **Monotonic Stack:** Store indices; pop while the incoming element resolves the top (*Daily Temperatures*, *Largest Rectangle in Histogram*).
- **Tree Traversals & Tree DP:** Preorder serializes/passes top-down bounds; Inorder walks BSTs in sorted order; Postorder aggregates bottom-up (`return single_arm_gain` while updating `global_best` with both arms).
- **Heaps:** Size-$K$ **min-heap** finds $K$ **largest**; two opposing heaps maintain streaming median; min-heap of `(val, list_idx, node)` merges $K$ sorted lists.

### 5. Graphs & Union-Find

- **BFS vs DFS vs Topo vs Dijkstra:** BFS computes unweighted shortest paths in $O(V + E)$; DFS explores components and cycles; Kahn's topological sort detects cycles when `len(order) < n`; Dijkstra solves non-negative weighted shortest paths in $O((V + E) \log V)$ (`if d > dist[u]: continue`).
- **DSU (Path Compression + Union by Rank):**

```python
def make_dsu(n: int):
    parent = list(range(n))
    rank = [0] * n

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]  # Path halving
            x = parent[x]
        return x

    def union(a: int, b: int) -> bool:
        ra, rb = find(a), find(b)
        if ra == rb:
            return False  # Already connected -> cycle detected
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1
        return True

    return find, union
```

### 6. Dynamic Programming, Greedy & Backtracking

- **DP Archetypes:** 1D linear (`House Robber`), 0/1 Knapsack (iterate capacity **backward** in 1D), Unbounded Knapsack (iterate capacity **forward**), LIS ($O(N^2)$ DP or $O(N \log N)$ `tails` + `bisect_left`), LCS/Edit Distance (2D `(i, j)` table), Interval DP (split point `k` inside `(l, r)`), Tree DP (`(take, skip)` tuple), Bitmask DP (`dp[mask]` for $N \le 20$, `💤 T3`).
- **Greedy:** Interval scheduling sorts by **end** time; Jump Game tracks `furthest`; Gas Station resets start whenever tank dips below zero. Always verify with a 30-second exchange proof.
- **Backtracking:** `choose -> recurse -> un-choose`; sort and skip equal siblings (`i > start and a[i] == a[i - 1]`) for duplicate inputs.

---

## If-Not-X-Then-Y & Mental Model Shifts

| If Stuck With... | Try Pivoting To... |
|---|---|
| Array $O(N^2)$ too slow | Hash map, sort + two pointers, sliding window, or prefix sums |
| Tree recursion feels tangled | Separate top-down parameters (preorder) vs bottom-up return contracts (postorder) |
| Graph has `0/1` edge weights | 0-1 BFS with `deque` (`appendleft` on weight 0, `append` on weight 1) |
| DP table exceeds memory/time | Roll 2D $\to$ 1D array, or compress state variables |
| Can't spot DP recurrence | Check greedy exchange proof or Binary Search on Answer |

| Problem Surface | Structural Reframe |
|---|---|
| Meeting rooms — can one person attend all? | Sort by start; check if any `start[i] < end[i - 1]` |
| Meeting rooms — minimum rooms needed? | Sort events `(t, +1/-1)` sweep, or sort by start + min-heap of end times |
| Word transformation | Implicit BFS (words = nodes, 1-char edit = edge) |
| Max area of `1`s in binary matrix | Row-by-row histogram heights + monotonic stack |
| Earliest time all nodes connect | Sort edges by timestamp, Union-Find until `components == 1` |
| Minimum swaps to sort an array | Permutation cycles (`index -> target_index`); swaps $= \sum (\text{cycle\_len} - 1)$ |

---

## Pre-Code Checks & Progression Cheatsheet

Before writing line 1, verify: (1) duplicates? (2) sorted? (3) empty/`None` input? (4) $O(1)$ space constraint? (5) negative numbers?

| Trap | Guardrail |
|---|---|
| Sliding window + negatives | Window monotonicity breaks; switch to Prefix Sum + Hash Map |
| Backtracking duplicates | Sort first, then `if i > start and nums[i] == nums[i - 1]: continue` |
| BFS visited timing | Mark visited **on enqueue**, never on dequeue |
| Topo sort cycle check | `len(order) < n` after Kahn's indicates a cycle |
| Tree DP return vs global | Return single downward arm; update global with two-arm arch |
| Dijkstra stale heap entries | `if d > dist[u]: continue` right after `heappop` |
| Shared `path` reference in backtracking | Always append `path[:]` (shallow copy) |
| Grid DFS recursion limit | Python recurses ~1,000 frames; use iterative stack or BFS for $10^5$ cells |

| Problem | Brute Force | Intermediate | Optimal |
|---|---|---|---|
| **Subarray Sum = K** | $O(N^2)$ pairs | — | $O(N)$ prefix sum + hash map |
| **Two Sum** | $O(N^2)$ pairs | $O(N \log N)$ sort + pointers | $O(N)$ hash map |
| **Sliding Window Max** | $O(N K)$ | $O(N \log K)$ lazy heap | $O(N)$ monotonic deque |
| **Top-K Frequent** | $O(N \log N)$ sort | $O(N \log K)$ size-$K$ heap | $O(N)$ frequency bucket sort |
| **Longest Increasing Subsequence** | $O(2^N)$ backtrack | $O(N^2)$ DP | $O(N \log N)$ patience sort |
| **Shortest Path (weights $\ge 0$)** | $O(V \cdot E)$ Bellman-Ford | — | $O((V + E) \log V)$ Dijkstra |
| **Kth Largest Element** | $O(N \log N)$ sort | $O(N \log K)$ min-heap | $O(N)$ avg Quickselect |
| **Next Greater Element** | $O(N^2)$ inner scan | — | $O(N)$ monotonic stack |

---

## Implicit Graph Pattern `⚡ T1`

An **implicit graph** exists whenever states transform via legal moves—lock wheels, word edits, board tiles—without an explicit adjacency list. Encode each state as a hashable string or tuple and run standard BFS for minimum steps:

```python
from collections import deque
from typing import Callable, Iterable, TypeVar

S = TypeVar("S")


def bfs_implicit(start: S, target: S, get_neighbors: Callable[[S], Iterable[S]]) -> int:
    if start == target:
        return 0
    visited: set[S] = {start}
    queue: deque[tuple[S, int]] = deque([(start, 0)])
    while queue:
        state, steps = queue.popleft()
        for next_state in get_neighbors(state):
            if next_state == target:
                return steps + 1
            if next_state not in visited:
                visited.add(next_state)
                queue.append((next_state, steps + 1))
    return -1
```

When branching factor $b$ and depth $d$ blow up, **Bidirectional BFS** (`🎯 T2`) expands whichever frontier is smaller, cutting $O(b^d)$ down to $O(b^{d/2})$.

---

## Follow-Up Chains & Hybrid Patterns

Interviewers escalate Tier-1 bases along predictable chains (for Senior chains, see [Interview Judgment Part E](03-interview-judgment.md#part-e--senior-follow-up-chains-t3)):

- **Two Sum family:** Two Sum (hash) $\to$ Two Sum II (sorted pointers) $\to$ 3Sum $\to$ 4Sum $\to$ Subarray Sum $= K$ (prefix + hash).
- **Sliding Window family:** Fixed size $K$ $\to$ $K$ distinct chars $\to$ Minimum Window Substring $\to$ Sliding Window Maximum (deque).
- **Binary Search family:** Exact match $\to$ Rotated array $\to$ Min in rotated $\to$ 2D matrix $\to$ Binary Search on Answer.
- **Tree DFS family:** Max depth $\to$ Path Sum $\to$ Path Sum III (prefix map in DFS) $\to$ LCA $\to$ Serialize/Deserialize.
- **DP Linear family:** Climbing Stairs $\to$ House Robber $\to$ House Robber II (circular) $\to$ Decode Ways $\to$ Jump Game II.
- **Graph BFS family:** Number of Islands $\to$ 01 Matrix / Rotting Oranges (multi-source) $\to$ Word Ladder (implicit) $\to$ Alien Dictionary (topo sort).
- **Intervals family:** Can attend all? $\to$ Merge Intervals $\to$ Insert Interval $\to$ Non-overlapping Intervals $\to$ Meeting Rooms II.
- **Heap family:** Kth Largest $\to$ K Closest $\to$ Top K Frequent $\to$ Merge K Lists $\to$ Stream Median $\to$ Task Scheduler.

| Hybrid Pairing | When You See It | Canonical Example |
|---|---|---|
| **DP + Binary Search** | Optimize recurrence over sorted intervals | Maximum Profit in Job Scheduling |
| **Graph / Grid + DP** | Shortest path with budget, DAG longest path | Cheapest Flights ($K$ stops), Longest Increasing Path |
| **Backtracking + Memo** | Overlapping recursive string splits | Word Break II, Palindrome Partitioning II |
| **Sort + Heap** | Sort by start/deadline, pick best by value/end | Meeting Rooms II, IPO, Course Schedule III |
| **BFS + Binary Search** | *"Minimize max threshold"* across grid path | Swim in Rising Water, Path With Minimum Effort |
| **Trie + DFS** | Batch dictionary search on board | Word Search II |
| **Union-Find + Sort** | Add edges in increasing cost order | Kruskal's MST, Min Cost to Connect All Points |

---

## Exhaustive Phrase $\to$ Technique Lookup

### Arrays, Strings & Searching

| Phrase / Shape | Technique |
|---|---|
| Sorted array, pair/triplet target sum | Converging two pointers |
| Longest / shortest contiguous range with condition | Variable sliding window |
| Count subarrays with **exactly** $K$ | `atMost(K) - atMost(K - 1)` |
| Subarray sum $= K$ with negative numbers | Prefix sum + frequency hash map |
| Maximum subarray sum | Kadane's algorithm |
| Majority element ($> n/2$ or $> n/3$) | Boyer–Moore voting |
| Values in `1..n`, find missing / duplicate | Cyclic sort / negative index marking / XOR |
| Sort 0s, 1s, 2s in place | Dutch National Flag (3 pointers) |
| Anagram / same character multiset | 26-element count tuple |
| Longest palindromic substring | Expand around center $O(N^2)$ (Manacher $O(N)$ `💤 T3`) |
| Exact substring search | KMP / Z-function / rolling hash |
| Minimize max / maximize min; monotone `f(x)` | Binary search on answer + greedy check |
| Peak / bitonic array | Binary search on slope |
| Median of two sorted arrays | Binary search on left-partition cut |
| Row- and column-sorted matrix | Staircase walk from top-right corner |
| Count inversions / reverse pairs | Augmented merge sort |

### Stacks, Heaps, Trees, Graphs, DP, Bits & Design

| Phrase / Shape | Technique |
|---|---|
| Next/previous greater or smaller; histogram area; sum of subarray mins | Monotonic stack (PSE/NSE contribution) |
| Sliding window max/min | Monotonic deque |
| Top $K$, merge $K$ sorted, stream median, task cooldown | Size-$K$ heap / Two heaps / Max-heap greedy |
| Height, diameter, max path sum | Post-order DFS returning single arm, updating global arch |
| Level order, right view, zigzag, min depth | BFS with `len(q)` snapshot |
| Validate BST, $K$-th smallest, floor/ceil | Pass `(lo, hi)` bounds or walk sorted inorder |
| Islands, flood fill, nearest exit / time to rot | Grid DFS/BFS; multi-source BFS from targets |
| Shortest path (unit vs non-negative vs negative/$\le K$ stops) | BFS vs Dijkstra vs Bellman-Ford ($K + 1$ rounds) |
| Prerequisites, build order, Alien Dictionary | Kahn's topological sort (`len(order) < n` $\implies$ cycle) |
| Bipartite / two-coloring | BFS/DFS 2-coloring |
| Dynamic connectivity / Kruskal MST | Union-Find (DSU) |
| All subsets / permutations / constraint placements | Backtracking (`start` vs `used`, sort + skip duplicates) |
| Number of ways / min cost / longest over choices | DP: recursion $\to$ memo $\to$ tabulation $\to$ space roll |
| Two unique numbers / every item twice except one | XOR all; split by lowest set bit `x & -x` |
| LRU / LFU / GetRandom $O(1)$ / Snapshots | HashMap + DLL / Array swap-with-last / Versioned list + `bisect` |

---

## Variants Playbook (Single-Invariant Mutations)

Almost every interview follow-up mutates **one** of four dimensions of a classic base problem: (1) relax/tighten a constraint (*at most $k$ distinct*), (2) change output (*count $\to$ enumerate all*), (3) change input shape (*1D $\to$ circular or 2D*), or (4) make data *online/streaming*.

| Base Problem | Core Move | Common Variants $\to$ Invariant Delta |
|---|---|---|
| **LIS** (`🎯 T2`) | $O(N \log N)$ `tails` + `bisect_left` | *Number of LIS* $\to$ carry `(len, count)` · *Russian Doll Envelopes* $\to$ sort `(w, -h)`, LIS on `h` |
| **Coin Change** (`⚡ T1`) | Unbounded 1D DP | *Coin Change II* (combinations) $\to$ coins outer loop · *Combination Sum IV* (permutations) $\to$ amount outer loop |
| **House Robber** (`⚡ T1`) | Rolling `take` / `skip` | *House Robber II* (circular) $\to$ max of `[0..n-2]` and `[1..n-1]` · *House Robber III* $\to$ Tree DP `(rob, skip)` |
| **Subarray Sum = K** (`⚡ T1`) | Prefix + count map `{0: 1}` | *Contiguous Array* $\to$ map `0 -> -1`, store first index · *Path Sum III* $\to$ backtrack DFS map |
| **3Sum** (`⚡ T1`) | Sort + fix `i` + converge | *3Sum Closest* $\to$ track min diff · *3Sum Smaller* $\to$ add `r - l` at once when `sum < target` |
| **Number of Islands** (`⚡ T1`) | Flood fill components | *Pacific Atlantic* $\to$ reverse BFS from both coasts · *Islands II* (online) $\to$ Union-Find |
| **Daily Temperatures** (`⚡ T1`) | Decreasing stack of indices | *Largest Rectangle* $\to$ increasing stack · *Remove K Digits* $\to$ pop larger digits while `k > 0` |
| **Implement Trie** (`⚡ T1`) | `children` map + `is_end` | *Wildcard Search* $\to$ branch all children on `.` · *Max XOR Pair* $\to$ bitwise trie greedy opposite bit |

---

## Rapid Active-Recall Prompts

1. **Dynamic median from a stream?** Two opposing heaps (max-heap lower, min-heap upper) kept within size difference $\le 1$.
2. **Next Greater Element in $O(N)$?** Monotonic decreasing stack of indices; incoming larger element pops and resolves smaller waiters.
3. **Why does variable sliding window fail with negative numbers on Subarray Sum $= K$?** Shrinking left is no longer guaranteed to reduce the sum; use Prefix Sum + Hash Map (`running_sum - K`).
4. **"Minimize the maximum" trigger?** Binary search on the answer range paired with a monotonic $O(N)$ greedy `feasible(mid)` check.
5. **When does BFS fail for shortest paths?** Whenever edge weights are unequal (`0/1` $\to$ 0-1 BFS deque; non-negative $\to$ Dijkstra; negative or $\le K$ stops $\to$ Bellman-Ford).

**Next:** Test these patterns sequentially on [Graded Pattern Ladders](02-ladders.md) or drill live pacing and follow-up chains in [Interview Judgment & Mock Rounds](03-interview-judgment.md), plus [Lab 01 — Arrays, Window & Prefix](../labs/01_arrays_window_prefix.py).
