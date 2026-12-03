---
module: "05 — Review & Interview Judgment"
topic: "Graded Pattern Ladders"
subtopic: "Twelve single-delta problem sequences designed to train invariant adaptation rather than lookalike memorization"
prerequisites: ["../01-foundations/01-how-to-think.md", "01-pattern-sheet.md"]
difficulty: "intermediate"
tags: ["patterns", "ladders", "practice", "invariants", "google-l3", "l4"]
status: "unread"
---
# Pattern Ladders — Graded Problem Sequences

Topic-first problem lists organize solutions by answer key, which silently trains **lookalike recognition** rather than reasoning. When an unseen interview prompt changes one constraint, lookalike recognition stalls. These twelve ladders build **invariant adaptation**: each ladder states one core invariant at the top, and each rung changes **exactly one assumption** from the rung before it. When an interview problem looks unfamiliar, you test which invariant survives rather than hunting memory for a twin.

```mermaid
flowchart LR
    INV["1. Read Ladder Invariant Only"] --> TRY["2. Attempt Rung 20 Min Cold"]
    TRY -->|"Stuck"| DELTA["3. Read 'What Changed' Hint + 10 Min"]
    TRY -->|"Solved"| NEXT["Advance to Next Single-Delta Rung"]
    DELTA --> LOG["4. Log Missed Trigger (+2d / +7d Rep)"]
```

## The Study Protocol (Non-Negotiable)

Follow the training rules from [How to Think](../01-foundations/01-how-to-think.md#7-takeaways--connections), specialized to single-delta ladders:

1. **Read only the invariant** at the top of a ladder—cover the rung annotations first.
2. **Attempt each rung cold for 20 minutes** before looking at any hint. Productive struggle stores the derivation differently than passive reading.
3. If stuck at minute 20, read **only** the *"What changed"* column and try for 10 more minutes.
4. Log every miss by cause (*"the trigger or assumption change I missed was..."*).
5. **Space-repeat triggers, not memorized code:** re-attempt missed rungs at **+2 days** and **+7 days**. If a rung falls cleanly in 5 minutes, advance immediately.

Tier badges (`⚡ T1` / `🎯 T2`) match the canonical interview priorities in the [Google L3 Roadmap](../00-start-here/01-roadmap.md#tier-legend).

---

## Ladder 1 — Sliding Window

**Invariant:** A contiguous window `[l, r]` maintains property $P$. Advance `r` to admit elements and advance `l` until $P$ is restored. Because both pointers move strictly forward, total work is $O(N)$—provided **$P$ is monotonic** (extending an invalid window keeps it invalid). If negative values can repair a violated sum, the invariant is dead; switch to prefix sums.

| # | Problem | What Changed From Previous Rung |
|---|---|---|
| 1 | Best Time to Buy/Sell Stock `🎯 T2` | Degenerate window: track minimum price seen so far (`l` stays at the min). |
| 2 | Longest Substring Without Repeating Characters `⚡ T1` | $P =$ *"no duplicates"*, tracked via a set or `last_seen` index map. |
| 3 | Max Consecutive Ones III `⚡ T1` | $P$ becomes a numeric **budget** ($\le k$ zeros inside the window). |
| 4 | Longest Repeating Character Replacement `⚡ T1` | Budget is derived: `window_len - max_freq <= k` (`max_freq` never needs to decrease). |
| 5 | Permutation in String `⚡ T1` | Window becomes **fixed-size**; maintain an incremental `matches` counter instead of comparing full maps. |
| 6 | Minimum Window Substring `⚡ T1` | Flip the objective: shrink **while still valid** to minimize length instead of maximize. |
| 7 | Sliding Window Maximum `⚡ T1` | Property needs a **monotonic deque** to discard dominated elements in $O(1)$ amortized. Bridges to Ladder 6. |

**Failure drill:** On *Subarray Sum Equals K* with negative numbers, explain in one sentence why the window fails and why Prefix Sum + Hash Map replaces it.

---

## Ladder 2 — Two Pointers (Converging)

**Invariant:** On a sorted (or structurally monotonic) sequence, comparing both ends lets you discard one candidate **with proof**—it can never belong to a strictly better solution. Total work is $O(N)$ because each step discards one element permanently.

| # | Problem | What Changed |
|---|---|---|
| 1 | Two Sum II (Sorted) `⚡ T1` | Base discard: sum too small $\to$ `l += 1`; sum too large $\to$ `r -= 1`. |
| 2 | Valid Palindrome `🎯 T2` | Same converging walk, testing character equality after skipping non-alphanumerics. |
| 3 | Container With Most Water `⚡ T1` | Discard proof on area: moving the **shorter** wall is safe because keeping it caps every narrower width. |
| 4 | 3Sum `⚡ T1` | Wrap converging two pointers inside an outer loop and add **duplicate skipping** at both levels. |
| 5 | Trapping Rain Water `⚡ T1` | Discard proof on running maxes: the side with smaller `max` fixes water depth regardless of the interior. |

---

## Ladder 3 — Binary Search (Index $\to$ Answer Space)

**Invariant:** Bisect any **monotonic predicate** `f(x)` shaped `False ... False, True ... True` to locate the exact boundary. A sorted array is merely `f(x) = (a[x] >= target)`. At L4, you invent `f(x)` over an answer range with no explicit array.

| # | Problem | What Changed |
|---|---|---|
| 1 | Binary Search / First & Last Position `⚡ T1` | Boundary template (`while l < r`) eliminating off-by-one ambiguity. |
| 2 | Search in Rotated Sorted Array `⚡ T1` | Global order breaks, yet **one half is always sorted**; test which half first. |
| 3 | Find Minimum in Rotated Sorted Array `⚡ T1` | Compare `mid` against `right` (`a[mid] <= a[right]`) to locate the rotation cliff. |
| 4 | Koko Eating Bananas `⚡ T1` | Search the **answer space** (speed $k$); predicate checks total hours in $O(N)$. |
| 5 | Split Array Largest Sum `⚡ T1` | Same answer-space search with a greedy partitioning feasibility check. |
| 6 | Median of Two Sorted Arrays `⚡ T1` | Search a **partition cut** where `left_max <= right_min`. L4 stretch rung. |

**Trigger to internalize:** *"Minimize the maximum"* or *"maximize the minimum"* almost always signals Binary Search on Answer.

---

## Ladder 4 — Hashing for $O(N)$ Lookups

**Invariant:** During a linear scan, trade $O(N)$ space to answer *"have I seen X before?"* in $O(1)$, where $X$ is **computable from the current element** (complement, canonical key, or target prefix).

| # | Problem | What Changed |
|---|---|---|
| 1 | Two Sum `⚡ T1` | Key = direct complement `target - x`. |
| 2 | Group Anagrams `⚡ T1` | Key = **canonical equivalence form** (sorted string or 26-count tuple). |
| 3 | Subarray Sum Equals K `⚡ T1` | Key = **prefix sum**; query `running_sum - k` seeded with `{0: 1}`. |
| 4 | Longest Consecutive Sequence `⚡ T1` | Set membership plus *"start counting only at sequence heads (`x - 1 not in s`)"*. |
| 5 | Contiguous Array `⚡ T1` | Prefix-sum key after transforming `0 -> -1` to find equal counts via repeated sums. |

---

## Ladder 5 — BFS / DFS on Grids & Implicit Graphs

**Invariant:** BFS expands in concentric distance rings, guaranteeing shortest paths **when all edges cost 1**. DFS explores exhaustively for components and cycles. The mid-level leap is recognizing an **implicit graph** where states are nodes and legal transitions are edges.

| # | Problem | What Changed |
|---|---|---|
| 1 | Number of Islands `⚡ T1` | Standard flood fill; mark visited on discovery. |
| 2 | Rotting Oranges `⚡ T1` | **Multi-source BFS**: enqueue every rotten orange at `t = 0`. |
| 3 | 01 Matrix / Walls and Gates `⚡ T1` | Reverse direction: run multi-source BFS **from targets outward**. |
| 4 | Word Ladder `⚡ T1` | **Implicit graph**: words are nodes, 1-character edits are edges. |
| 5 | Snakes and Ladders `🎯 T2` | Implicit graph plus a deterministic `square -> (row, col)` coordinate decode. |
| 6 | Bus Routes `🎯 T2` | Choose the **node granularity** to match the counted unit: nodes are routes, not stops. |
| 7 | Path With Minimum Effort `⚡ T1` | Unequal edge weights break BFS $\to$ pivot to **Dijkstra** (bridges to Ladder 8). |

---

## Ladder 6 — Monotonic Stack

**Invariant:** Scanning left-to-right, the stack holds unresolved elements sorted monotonically so newcomer `x` resolves and pops every element it dominates in $O(N)$ amortized total time.

| # | Problem | What Changed |
|---|---|---|
| 1 | Next Greater Element `🎯 T2` | Base pop-and-resolve loop. |
| 2 | Daily Temperatures `🎯 T2` | Push **indices** rather than values to compute wait distances. |
| 3 | Car Fleet `🎯 T2` | Sort by position; monotonic stack/scan tracks arrival times. |
| 4 | Largest Rectangle in Histogram `🎯 T2` | Popping computes **area** using the new stack top as the left boundary. |
| 5 | Sum of Subarray Minimums `🎯 T2` | Count **contributions** (`left_span * right_span * a[i]`) using `<` vs `<=` tie-breaking. |

---

## Ladder 7 — Heaps & Top-K

**Invariant:** Maintain only the extreme element of a mutating set in $O(\log N)$ per operation. For Top-$K$ **largest**, maintain a **min**-heap of size $K$ whose root acts as the eviction gatekeeper.

| # | Problem | What Changed |
|---|---|---|
| 1 | Kth Largest Element in a Stream `⚡ T1` | Size-$K$ min-heap gatekeeper. |
| 2 | K Closest Points / Top K Frequent `⚡ T1` | Heap keyed by derived metric (`-dist_sq` or `freq`); know $O(N)$ Quickselect exists. |
| 3 | Merge K Sorted Lists `⚡ T1` | Heap acts as a **$K$-way frontier**, pushing the next node from whichever list popped. |
| 4 | Task Scheduler / Reorganize String `⚡ T1` | **Greedy + max-heap**: spend the most constrained/frequent item first. |
| 5 | Find Median from Data Stream `⚡ T1` | **Two opposing heaps** partitioned around the median (`|left| - |right| <= 1`). |
| 6 | Stock Price Fluctuation `🎯 T2` | Two heaps + **lazy deletion** against a truth map. |

---

## Ladder 8 — Shortest Path Beyond BFS

**Invariant:** Dijkstra upgrades BFS's queue to a min-heap keyed by distance; it holds iff edge weights are **non-negative**. Negative edges or hop budgets break greedy finality, forcing Bellman-Ford.

| # | Problem | What Changed |
|---|---|---|
| 1 | Network Delay Time `🎯 T2` | Textbook Dijkstra (`(dist, node)` heap + `if d > dist[u]: continue`). |
| 2 | Path With Minimum Effort `⚡ T1` | Grid Dijkstra minimizing the **maximum edge weight** along a path instead of path sum. |
| 3 | Swim in Rising Water `⚡ T1` | Minimize max cell elevation (also solvable via Binary Search on Answer + BFS). |
| 4 | Cheapest Flights Within K Stops `⚡ T1` | Hop constraint breaks Dijkstra's visited check $\to$ run $K + 1$ **Bellman-Ford** rounds from a copied array. |

---

## Ladder 9 — Recursion $\to$ Backtracking

**Invariant:** Walk a decision tree via `choose -> recurse -> un-choose`, defining (1) partial state, (2) valid choices, and (3) pruning rules upfront.

| # | Problem | What Changed |
|---|---|---|
| 1 | Subsets `🎯 T2` | Forward-only `start` index prevents duplicate combinations. |
| 2 | Permutations `🎯 T2` | Any unused index is valid $\to$ track `used[]` instead of `start`. |
| 3 | Combination Sum `🎯 T2` | Element reuse allowed $\to$ recurse with `i` instead of `i + 1`. |
| 4 | Subsets II / Permutations II `🎯 T2` | **Duplicate values**: sort input and skip equal siblings at the same recursion depth. |
| 5 | Word Search `⚡ T1` | Grid backtracking (`un-choose` restores cell character). |
| 6 | Palindrome Partitioning `🎯 T2` | Choices are substring cut points pruned by palindrome validity. |
| 7 | N-Queens `🎯 T2` | Row-by-row placement pruned by column and diagonal sets. |

---

## Ladder 10 — Recursion $\to$ Dynamic Programming

**Invariant:** DP is Ladder 9's recursion when subproblems overlap and only a scalar aggregate is required. Always follow: **brute recurrence $\to$ state tuple $\to$ memoization $\to$ tabulation $\to$ space compression**.

| # | Problem | What Changed |
|---|---|---|
| 1 | Climbing Stairs `🎯 T2` | 1D index state $\to$ Fibonacci recurrence $\to$ $O(1)$ rolling variables. |
| 2 | House Robber `🎯 T2` | Add binary decision (`rob` vs `skip`) inside the recurrence. |
| 3 | Coin Change `🎯 T2` | State = remaining `amount`; minimize over all coin choices. |
| 4 | Longest Increasing Subsequence `⚡ T1` | Non-obvious state: *"LIS ending **exactly** at index `i`"* (plus $O(N \log N)$ `tails` upgrade). |
| 5 | Unique Paths $\to$ Minimum Path Sum `⚡ T1` | **2D grid state** combining top and left neighbors. |
| 6 | Longest Common Subsequence `🎯 T2` | 2D alignment state `(i, j)` over **two sequences**. |
| 7 | Edit Distance `🎯 T2` | Same `(i, j)` alignment grid with insert/delete/replace transitions. |
| 8 | Longest Increasing Path in a Matrix `⚡ T1` | Memoized DFS on an **implicit DAG**—combines Ladders 5 and 10. |

**Failure drill:** State in one plain-English sentence what `dp[...]` represents before coding any recurrence.

---

## Ladder 11 — Intervals & Sweep Line

**Invariant:** Two half-open intervals overlap iff `startA < endB and startB < endA`. Merging sorts by **start**; maximum non-overlapping selection sorts by **end**; peak concurrency sweeps `+1 / -1` endpoint events.

| # | Problem | What Changed |
|---|---|---|
| 1 | Merge Intervals `🎯 T2` | Sort by start; extend current interval or start a new one. |
| 2 | Insert Interval `🎯 T2` | Pre-sorted input $\to$ three-phase linear pass without sorting. |
| 3 | Non-overlapping Intervals `🎯 T2` | Greedy flip: sort by **end** time to leave maximum room. |
| 4 | Meeting Rooms II `🎯 T2` | **Sweep line** (+1 / -1 sorted events, or min-heap of end times). |
| 5 | Interval List Intersections `⚡ T1` | Two pointers over two sorted lists; advance whichever ends earlier. |
| 6 | My Calendar I $\to$ II `⚡ T1` $\to$ `🎯 T2` | **Online intervals**: II maintains a separate list of pairwise overlaps to catch triple bookings. |
| 7 | Employee Free Time `🎯 T2` | Flatten or $K$-way merge sorted schedules; output gaps between merged blocks. |

---

## Ladder 12 — Design-a-Data-Structure (L4 Signature)

**Invariant:** No single data structure satisfies every $O(1)/O(\log N)$ requirement, so **compose two structures** where each covers the other's bottleneck and maintain strict write synchronization.

| # | Problem | What Changed |
|---|---|---|
| 1 | Min Stack `🎯 T2` | Shadow stack mirrors running minimums in $O(1)$. |
| 2 | Logger Rate Limiter $\to$ Hit Counter `💤` $\to$ `⚡ T1` | Timestamp map/deque evicting expired entries; bounded-memory circular buffer follow-up. |
| 3 | Insert Delete GetRandom O(1) `⚡ T1` | Array (random index) + map (`val -> idx`); **swap-with-last** keeps delete $O(1)$. |
| 4 | LRU Cache `🎯 T2` | Hash map + **doubly linked list** synchronized on every `get`/`put`. |
| 5 | LFU Cache `⚡ T1` | LRU plus frequency buckets (`freq -> DLL`) and `min_freq` tracking. |
| 6 | Snapshot Array / Stock Price Fluctuation `🎯 T2` | Add **versioning** (`bisect` on `snap_id`) or **lazy deletion** across dual heaps. |
| 7 | Flatten Nested List Iterator `🎯 T2` | Enforce **lazy evaluation** inside `hasNext()` via an explicit stack of iterators. |

---

## After the Ladders

Once you climb all twelve ladders, verify breadth across [02 — Data Structures](../02-data-structures/README.md) and [03 — Algorithms](../03-algorithms/README.md), then pressure-test your pacing under realistic follow-ups in [Interview Judgment & Mock Rounds](03-interview-judgment.md#part-d--mock-rounds-25-problems--l4-chains) and the [L4 / SDE-2 Delta](../00-start-here/03-l4-sde2-delta.md). When a mock problem stumps you, never ask *"Which problem did I forget?"*—ask **"Which invariant did I fail to test?"**
