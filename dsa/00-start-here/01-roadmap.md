---
module: "00 — Start Here & Track Strategy"
topic: "Google L3 (SWE) AI/ML Loop Roadmap"
subtopic: "Tier 1/2/3 prioritization, high-yield templates, 4-week study schedule, and pattern quick-reference"
prerequisites: []
difficulty: "beginner"
tags: ["roadmap", "google-l3", "ai-ml-loop", "study-plan", "tier-list"]
status: "unread"
---
# Google L3 (SWE) AI/ML Loop — Hyper-Focused DSA Roadmap

Google L3 AI/ML software engineering loops are overwhelmingly **DSA-heavy**, not ML-theory-heavy. Across 4–5 coding rounds of 35–45 minutes each, interviewers expect one clean, bug-free LeetCode-style solve per round, with strong biases toward **graphs, BFS/DFS, binary search on answer space, heaps, sliding window, tries, and core DP**. System Design and formal Low-Level Design (LLD) are out of scope at L3.

Because time is finite, treating every algorithm equally is a losing strategy. The tier system below prevents you from burning weeks on low-yield competitive programming topics while your graph and sliding-window reflexes are still slow.

```mermaid
flowchart TD
    START["L3 DSA Topic Pool"] --> T1["Tier 1: Reflexive Mastery (BFS/DFS, Topo, DSU, BS on Answer, Heaps, Window, Two Pointers, Tries)"]
    START --> T2["Tier 2: Solid Fluency (1D/2D DP, Backtracking, Trees/BST, Greedy, Monotonic Stack, Linked Lists)"]
    START --> T3["Tier 3: Conceptual Only / Skip at L3 (Segment Tree, BIT, Tarjan SCC, Bitmask/Digit DP, System Design)"]
```

## Tier Legend

| Badge | Meaning | Action |
|---|---|---|
| `⚡ T1` | **TIER 1 — Must Master** | High-yield Google favorites; every L3 loop contains at least two of these. Build instant recall and bug-free coding speed. |
| `🎯 T2` | **TIER 2 — Build Fluency** | Highly probable secondary patterns. Know the core invariant and template cold; derive edge cases cleanly from the invariant. |
| `💤 T3` | **TIER 3 — Skim or Skip** | Overkill for L3. Know a 2-sentence conceptual summary at most; do not spend L3 prep hours coding these. |

---

## TIER 1: High-Yield Google Favorites (`⚡ T1`)

If you enter a Google L3 loop without these eight patterns being reflexive, you are gambling on luck. Each topic below appears in the majority of documented Google L3 loops.

### 1.1 Graph Traversals: BFS & DFS `⚡ T1`

Google frequently disguises graph traversals as grids, matrices, or word/state transformations. Internalize the split: **BFS** guarantees shortest paths on unweighted graphs via level-by-level expansion, while **DFS** excels at connected components, flood fill, reachability, and cycle detection. Both run in $O(V + E)$ time and $O(V)$ space.

| Problem | Pattern | Key Insight |
|---|---|---|
| **Number of Islands** `⚡ T1` | DFS / BFS on grid | Mark visited immediately on discovery; 4-directional flood fill |
| **Rotting Oranges** `⚡ T1` | Multi-source BFS | Enqueue **all** initial sources at `t = 0` before starting the loop |
| **Pacific Atlantic Water Flow** `⚡ T1` | Reverse DFS from borders | Flow uphill from both ocean borders and intersect reachable sets |
| **Word Ladder** `⚡ T1` | BFS on implicit graph | Generate neighbors by substituting each character `a..z` or wildcard buckets |
| **Shortest Path in Binary Matrix** `⚡ T1` | 8-directional BFS | First time a cell is dequeued equals its shortest unweighted distance |

**References:** [Graphs Concepts](../02-data-structures/11-graphs.md) · [Matrix & Grid Traversal](../02-data-structures/04-matrix.md) · [Graph Practice](../04-practice/data-structures/11-graph.md) · [Graph Algorithms Practice](../04-practice/algorithms/11-graph-algorithms.md)

### 1.2 Topological Sort `⚡ T1`

Any problem framed around prerequisites, build orders, or dependency resolution reduces to a Directed Acyclic Graph (DAG). Kahn's BFS algorithm computes a valid ordering and detects cycles simultaneously: if the final order contains fewer than $n$ nodes, a cycle blocked the remaining in-degrees from reaching zero.

| Problem | Pattern | Key Insight |
|---|---|---|
| **Course Schedule** `⚡ T1` | Kahn's cycle check | `len(order) == n` iff no cycle exists |
| **Course Schedule II** `⚡ T1` | Kahn's order recovery | Append each popped zero-indegree node to `order` |
| **Alien Dictionary** `⚡ T1` | Edge extraction + Kahn's | First differing character between adjacent sorted words yields a directed edge |

```python
from collections import defaultdict, deque


def topo_sort(n: int, edges: list[tuple[int, int]]) -> list[int]:
    graph: dict[int, list[int]] = defaultdict(list)
    indegree = [0] * n
    for u, v in edges:
        graph[u].append(v)
        indegree[v] += 1

    q = deque(i for i in range(n) if indegree[i] == 0)
    order: list[int] = []
    while q:
        node = q.popleft()
        order.append(node)
        for nei in graph[node]:
            indegree[nei] -= 1
            if indegree[nei] == 0:
                q.append(nei)

    return order if len(order) == n else []  # Empty list signals a cycle
```

**References:** [Graph Algorithms](../03-algorithms/11-graph-algorithms.md) · [Graph Algorithms Practice](../04-practice/algorithms/11-graph-algorithms.md)

### 1.3 Union-Find (Disjoint Set Union) `⚡ T1`

When edges arrive dynamically or you need fast component grouping and undirected cycle detection, Disjoint Set Union (DSU) with path compression and union by rank gives $O(\alpha(n)) \approx O(1)$ amortized operations per query.

| Problem | Pattern | Key Insight |
|---|---|---|
| **Redundant Connection** `⚡ T1` | DSU cycle detection | The first edge where `union(u, v)` returns `False` creates the cycle |
| **Accounts Merge** `⚡ T1` | DSU grouping by key | Union all email indices sharing a user account, then group by `find(root)` |
| **Number of Provinces** `⚡ T1` | DSU components | Count distinct roots (`find(i) == i`) after processing all edges |

```python
class DSU:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x: int) -> int:
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])  # Path compression
        return self.parent[x]

    def union(self, x: int, y: int) -> bool:
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return False  # Already connected
        if self.rank[rx] < self.rank[ry]:
            rx, ry = ry, rx
        self.parent[ry] = rx
        if self.rank[rx] == self.rank[ry]:
            self.rank[rx] += 1
        return True
```

**References:** [Union-Find Concepts](../03-algorithms/10-union-find.md) · [Union-Find Practice](../04-practice/algorithms/10-union-find.md)

### 1.4 Binary Search on Solution Space `⚡ T1`

Candidates expect binary search only on sorted arrays, so Google disguises it inside optimization prompts: *"find the minimum X such that Y is feasible."* Whenever feasibility is **monotonic** (once `mid` works, every value above `mid` also works), bisect the answer space directly in $O(N \log R)$ time.

| Problem | Pattern | Key Insight |
|---|---|---|
| **Koko Eating Bananas** `⚡ T1` | BS on eating speed | `can_finish(speed)` transitions monotonically from `False` to `True` |
| **Capacity To Ship Packages** `⚡ T1` | BS on ship capacity | Greedy O(n) simulation checks if all weights fit in `D` days |
| **Split Array Largest Sum** `⚡ T1` | BS on max subarray sum | Classic "minimize the maximum" phrasing |
| **Search in Rotated Sorted Array** `⚡ T1` | BS with sorted-half check | At least one half around `mid` is strictly sorted; check if target lies inside it |

```python
def search_min_feasible(lo: int, hi: int, feasible) -> int:
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if feasible(mid):
            hi = mid      # Valid candidate; search left half including mid
        else:
            lo = mid + 1  # Invalid; strictly search right half
    return lo
```

**References:** [Binary Search Concepts](../03-algorithms/04-binary-search.md) · [Binary Search Practice](../04-practice/algorithms/04-binary-search.md)

### 1.5 Heaps & Priority Queues `⚡ T1`

Heaps dominate top-K queries, streaming medians, K-way merges, and greedy task scheduling. Remember Python's `heapq` is strictly a **min-heap**; negate values (or store `(-priority, item)`) when you need a max-heap.

| Problem | Pattern | Key Insight |
|---|---|---|
| **Kth Largest Element** `⚡ T1` | Min-heap of size $K$ | Evict root whenever size exceeds $K$; root holds the $K$-th largest |
| **K Closest Points to Origin** `⚡ T1` | Max-heap of size $K$ | Push `(-dist_sq, x, y)` so the farthest of the $K$ closest sits at the root |
| **Merge K Sorted Lists** `⚡ T1` | $K$-way heap merge | Push `(val, list_idx, node)` to break ties without comparing `ListNode` objects |
| **Find Median from Data Stream** `⚡ T1` | Two opposing heaps | Max-heap stores smaller half; min-heap stores larger half; keep `|len| <= 1` |
| **Task Scheduler** `⚡ T1` | Greedy + max-heap | Always schedule the highest-frequency available task; track cooldown in a queue |

**References:** [Heap Concepts](../02-data-structures/10-heap.md) · [Heap Practice](../04-practice/data-structures/10-heap.md)

### 1.6 Sliding Window `⚡ T1`

Contiguous subarray and substring optimizations collapse from $O(N^2)$ to $O(N)$ whenever window validity is monotonic—expanding the right boundary never fixes a violation once invalid (or never breaks validity once valid).

| Problem | Pattern | Key Insight |
|---|---|---|
| **Minimum Window Substring** `⚡ T1` | Shrink while valid | Track `have == need` count instead of scanning the full frequency map |
| **Longest Substring Without Repeating** `⚡ T1` | Expand & jump `left` | `last_seen[ch]` lets `left` jump past the previous duplicate in $O(1)$ |
| **Sliding Window Maximum** `⚡ T1` | Monotonic decreasing deque | Pop smaller indices from the back; evict out-of-window index from the front |
| **Permutation in String** `⚡ T1` | Fixed window size `len(p)` | Maintain a rolling `matches` count across 26 characters |

```python
def longest_valid_window(nums: list[int], is_invalid) -> int:
    left = 0
    best = 0
    for right, val in enumerate(nums):
        # Update window state with val
        while is_invalid(left, right):
            # Remove nums[left] from window state
            left += 1
        best = max(best, right - left + 1)
    return best
```

**References:** [Sliding Window Concepts](../03-algorithms/03-sliding-window.md) · [Sliding Window Practice](../04-practice/algorithms/03-sliding-window.md)

### 1.7 Two Pointers `⚡ T1`

Two pointers eliminate $O(N^2)$ pair scans whenever sorting or structural monotonicity lets you prove that advancing one pointer safely discards all impossible pairings.

| Problem | Pattern | Key Insight |
|---|---|---|
| **3Sum** `⚡ T1` | Sort + converging pointers | Fix `nums[i]`, run two pointers on `(i + 1 .. n - 1)`, skip duplicate values |
| **Trapping Rain Water** `⚡ T1` | Converging maxes | Water at the smaller-max end depends only on its own `left_max` or `right_max` |
| **Container With Most Water** `⚡ T1` | Greedy inward step | Always move the shorter wall; keeping it caps every future container height |
| **Linked List Cycle** `🎯 T2` | Fast / slow (Floyd's) | Speed difference of 1 closes any cycle gap by 1 per step |

**References:** [Two Pointers Concepts](../03-algorithms/02-two-pointers.md) · [Two Pointers Practice](../04-practice/algorithms/02-two-pointers.md)

### 1.8 Tries (Prefix Trees) `⚡ T1`

Prefix lookup, wildcard dictionary search, and multi-word grid pruning all depend on sharing prefix nodes so you pay once per prefix rather than once per word.

| Problem | Pattern | Key Insight |
|---|---|---|
| **Implement Trie** `⚡ T1` | Children map + `is_end` | Walk characters sequentially in $O(L)$ independent of dictionary size |
| **Word Search II** `⚡ T1` | Grid DFS + Trie pruning | Prune immediately when `char not in node.children`; clear `is_end` after match |
| **Add and Search Word** `⚡ T1` | Trie + wildcard DFS | Branch across all `node.children.values()` whenever character is `.` |

```python
class TrieNode:
    def __init__(self) -> None:
        self.children: dict[str, TrieNode] = {}
        self.is_end: bool = False


class Trie:
    def __init__(self) -> None:
        self.root = TrieNode()

    def insert(self, word: str) -> None:
        node = self.root
        for ch in word:
            node = node.children.setdefault(ch, TrieNode())
        node.is_end = True

    def search(self, word: str) -> bool:
        node = self.root
        for ch in word:
            if ch not in node.children:
                return False
            node = node.children[ch]
        return node.is_end
```

**References:** [Trie Concepts](../02-data-structures/09-trie.md) · [Trie Practice](../04-practice/data-structures/09-trie.md)

---

## TIER 2: Highly Probable — Build Fluency (`🎯 T2`)

For Tier 2 topics, prioritize deriving the state contract and core invariant rather than memorizing exotic edge variants.

### 2.1 Dynamic Programming `🎯 T2`

| DP Family | Representative Problems | Core State & Transition |
|---|---|---|
| **1D Linear DP** | Climbing Stairs, House Robber, Coin Change, Word Break | `dp[i]` depends on a fixed lookback or coin choices |
| **0/1 Knapsack** | Partition Equal Subset Sum, Target Sum | Iterate capacity **backward** in 1D so each item is used at most once |
| **Grid DP** | Unique Paths, Minimum Path Sum, Maximal Square | `dp[r][c]` combines top `(r - 1, c)` and left `(r, c - 1)` |
| **LCS / Edit Distance** | Longest Common Subsequence, Edit Distance | 2D table over prefixes `(i, j)`; diagonal on match, min/max of neighbors otherwise |
| **LIS** | Longest Increasing Subsequence | $O(N^2)$ suffix/prefix DP or $O(N \log N)$ patience-sorting `tails` + `bisect_left` |
| **Stock State Machine** | Best Time to Buy/Sell Stock (cooldown, fee, $k$ tx) | Track `(day, holding)` states explicitly |

**Skip at L3:** Bitmask DP, Digit DP, Burst Balloons Interval DP, and complex Rerooting Tree DP.  
**References:** [Recursion to DP](../03-algorithms/07-recursion-to-dp.md) · [Dynamic Programming Patterns](../03-algorithms/08-dynamic-programming.md) · [DP Practice](../04-practice/algorithms/08-dynamic-programming.md)

### 2.2 Backtracking `🎯 T2`

Every backtracking problem follows `choose -> recurse -> un-choose`. Differentiate problems by how you restrict choices:

| Variant | Representative Problems | Pruning & Duplicate Rule |
|---|---|---|
| **Subsets** | Subsets, Subsets II | Pass `start` index forward; sort and skip `nums[i] == nums[i - 1]` when `i > start` |
| **Permutations** | Permutations, Permutations II | Track `used[i]`; sort and skip equal sibling unless previous equal was used |
| **Combination Sum** | Combination Sum I / II | Reuse allows passing `i`; single-use passes `i + 1` |
| **Grid Backtracking** | Word Search, N-Queens | Mark cell/column/diagonals before recursing; restore cleanly on backtrack |

```python
def backtrack(start: int, path: list[int], choices: list[int], result: list[list[int]]) -> None:
    result.append(path[:])
    for i in range(start, len(choices)):
        if i > start and choices[i] == choices[i - 1]:
            continue
        path.append(choices[i])
        backtrack(i + 1, path, choices, result)
        path.pop()
```

**References:** [Backtracking Concepts](../03-algorithms/06-backtracking.md) · [Backtracking Practice](../04-practice/algorithms/06-backtracking.md)

### 2.3 Binary Trees, BSTs, Greedy, Stacks & Linked Lists `🎯 T2`

| Family | Must-Know Problems | Core Invariant | Reference |
|---|---|---|---|
| **Trees & BST** | LCA of Binary Tree, Serialize/Deserialize, Max Path Sum, Level Order, Validate BST, Diameter | Return single-arm gain upward; update global answer across both arms; validate BST via `(lo, hi)` bounds | [Trees](../02-data-structures/08-tree.md) · [Practice](../04-practice/data-structures/08-tree.md) |
| **Greedy** | Merge Intervals, Jump Game, Gas Station | Sort by start (merge) or end (non-overlapping); justify local choice via exchange argument | [Greedy](../03-algorithms/09-greedy.md) · [Practice](../04-practice/algorithms/09-greedy.md) |
| **Stacks** | Valid Parentheses, Daily Temperatures, Largest Rectangle in Histogram | Monotonic stack holds unresolved indices; pop when newcomer resolves them | [Stack](../02-data-structures/05-stack.md) · [Practice](../04-practice/data-structures/05-stack.md) |
| **Linked Lists** | Reverse Linked List, Merge Two Sorted Lists, LRU Cache, Cycle Detection | Save `nxt = cur.next` before rewiring; use dummy head to eliminate head special cases | [Linked List](../02-data-structures/07-linked-list.md) · [Practice](../04-practice/data-structures/07-linked-list.md) |

---

## TIER 3: Overkill / Skim Only for L3 (`💤 T3`)

Do not spend coding practice hours on these during an L3 sprint. Know what problem each solves in 2 sentences in case it surfaces as a theoretical follow-up.

| Topic | Conceptual Summary (L3 Scope) | L3 Action |
|---|---|---|
| **Segment Tree & Fenwick (BIT)** | Range aggregate queries with point/range updates in $O(\log N)$ time | Skip coding ([Range Queries](../03-algorithms/15-range-queries.md)) |
| **Tarjan / Kosaraju SCC** | Strongly connected components and bridges via DFS discovery/low-link timestamps | Skip entirely |
| **Bellman-Ford & Floyd-Warshall** | Negative-weight shortest paths ($O(VE)$) and all-pairs shortest paths ($O(V^3)$) | Know concept only ([Graph Algorithms](../03-algorithms/11-graph-algorithms.md)) |
| **Bitmask DP / Digit DP** | Subset-state DP for $N \le 20$ or digit-bounded counting with a `tight` flag | Skip coding |
| **Suffix Array / KMP / Z** | Linear-time string matching and suffix indexing | Skim conceptual idea ([String Algorithms](../03-algorithms/12-string-algorithms.md)) |
| **Concurrency, SQL, System Design, OOP** | Multi-threaded locking, relational queries, HLD, and SOLID class design | Out of scope for Google L3 DSA rounds |

---

## L3 Study Schedule (4-Week Sprint)

Run every day on a fixed **105-minute cadence**: **30 min concept review + 60 min timed solving (2 problems) + 15 min mistake logging**.

### Week 1 — Tier 1 Core: Graphs, Binary Search & DSU

| Day | Topic | Target Problems | Concept & Practice Links |
|---|---|---|---|
| Day 1 | BFS on grids & graphs | Number of Islands, Rotting Oranges | [Graphs](../02-data-structures/11-graphs.md) · [Graph Practice](../04-practice/data-structures/11-graph.md) |
| Day 2 | DFS on grids & borders | Pacific Atlantic Water Flow, Flood Fill | [Matrix](../02-data-structures/04-matrix.md) · [Matrix Practice](../04-practice/data-structures/04-matrix.md) |
| Day 3 | Topological Sort | Course Schedule, Course Schedule II | [Graph Algorithms](../03-algorithms/11-graph-algorithms.md) · [Queue Practice](../04-practice/data-structures/06-queue.md) |
| Day 4 | Union-Find (DSU) | Redundant Connection, Accounts Merge | [Union-Find](../03-algorithms/10-union-find.md) · [DSU Practice](../04-practice/algorithms/10-union-find.md) |
| Day 5 | Binary Search on Answer | Koko Eating Bananas, Capacity to Ship Packages | [Binary Search](../03-algorithms/04-binary-search.md) · [BS Practice](../04-practice/algorithms/04-binary-search.md) |
| Day 6 | Rotated Binary Search | Search in Rotated Sorted Array, Find Min in Rotated | [Binary Search](../03-algorithms/04-binary-search.md) · [BS Practice](../04-practice/algorithms/04-binary-search.md) |
| Day 7 | Weak-spot review | Redo 3 missed Week 1 problems cold | [Pattern Ladders](../05-review/02-ladders.md) |

### Week 2 — Tier 1 Core: Heaps, Sliding Window, Two Pointers & Tries

| Day | Topic | Target Problems | Concept & Practice Links |
|---|---|---|---|
| Day 8 | Top-K Heaps | K Closest Points, Kth Largest Element | [Heaps](../02-data-structures/10-heap.md) · [Heap Practice](../04-practice/data-structures/10-heap.md) |
| Day 9 | $K$-way Merge & Two Heaps | Merge K Sorted Lists, Find Median from Data Stream | [Heaps](../02-data-structures/10-heap.md) · [Queue Practice](../04-practice/data-structures/06-queue.md) |
| Day 10 | Variable Sliding Window | Minimum Window Substring, Longest Substring Without Repeating | [Sliding Window](../03-algorithms/03-sliding-window.md) · [Window Practice](../04-practice/algorithms/03-sliding-window.md) |
| Day 11 | Monotonic Deque & Fixed Window | Sliding Window Maximum, Permutation in String | [Queue & Deque](../02-data-structures/06-queue.md) · [Window Practice](../04-practice/algorithms/03-sliding-window.md) |
| Day 12 | Two Pointers | 3Sum, Trapping Rain Water | [Two Pointers](../03-algorithms/02-two-pointers.md) · [TP Practice](../04-practice/algorithms/02-two-pointers.md) |
| Day 13 | Tries | Implement Trie, Word Search II | [Tries](../02-data-structures/09-trie.md) · [Trie Practice](../04-practice/data-structures/09-trie.md) |
| Day 14 | Mock Check | 1 timed T1 problem (35 min, no notes) | [Round Cheatsheet](02-round-cheatsheet.md) |

### Week 3 — Tier 2: Dynamic Programming, Backtracking & Trees

| Day | Topic | Target Problems | Concept & Practice Links |
|---|---|---|---|
| Day 15 | 1D DP | House Robber, Coin Change | [Recursion to DP](../03-algorithms/07-recursion-to-dp.md) · [DP Practice](../04-practice/algorithms/08-dynamic-programming.md) |
| Day 16 | 0/1 Knapsack | Partition Equal Subset Sum, Target Sum | [Dynamic Programming](../03-algorithms/08-dynamic-programming.md) · [DP Practice](../04-practice/algorithms/08-dynamic-programming.md) |
| Day 17 | Grid DP | Unique Paths, Minimum Path Sum | [Dynamic Programming](../03-algorithms/08-dynamic-programming.md) · [DP Practice](../04-practice/algorithms/08-dynamic-programming.md) |
| Day 18 | 2D String DP | Longest Common Subsequence, Edit Distance | [Dynamic Programming](../03-algorithms/08-dynamic-programming.md) · [DP Practice](../04-practice/algorithms/08-dynamic-programming.md) |
| Day 19 | Backtracking | Subsets, Permutations, Combination Sum | [Backtracking](../03-algorithms/06-backtracking.md) · [Backtracking Practice](../04-practice/algorithms/06-backtracking.md) |
| Day 20 | Tree Traversals & LCA | LCA of Binary Tree, Level Order Traversal | [Trees](../02-data-structures/08-tree.md) · [Tree Practice](../04-practice/data-structures/08-tree.md) |
| Day 21 | Tree DP & BST | Max Path Sum, Validate BST, Serialize/Deserialize | [Trees](../02-data-structures/08-tree.md) · [Tree Practice](../04-practice/data-structures/08-tree.md) |

### Week 4 — Integration, Behavioral & Mocks

| Day | Topic | Action | Concept & Practice Links |
|---|---|---|---|
| Day 22 | Greedy & Monotonic Stack | Merge Intervals, Largest Rectangle in Histogram | [Greedy](../03-algorithms/09-greedy.md) · [Stack](../02-data-structures/05-stack.md) |
| Day 23 | Linked Lists & LRU | Reverse Linked List, LRU Cache | [Linked List](../02-data-structures/07-linked-list.md) · [Design Practice](../04-practice/data-structures/12-design.md) |
| Day 24 | Mixed T1 + T2 | 3 random unseen Medium problems | [Pattern Sheet](../05-review/01-pattern-sheet.md) |
| Day 25 | Full Mock Pair | 2 timed problems (70 min) narrated aloud | [Interview Judgment](../05-review/03-interview-judgment.md) |
| Day 26 | Behavioral + Postmortem | Re-code wrong answers + drill 8 STAR+L stories | [Behavioral & Googliness](../06-behavioral/BEHAVIORAL_GOOGLINESS.md) |
| Day 27 | Final Mocks | 2 timed mocks + review complexity sound bites | [Round Cheatsheet](02-round-cheatsheet.md) |
| Day 28 | Rest & Light Skim | Skim edge cases only; zero new problems | [Round Cheatsheet](02-round-cheatsheet.md) |

---

## Quick-Reference: "What Pattern Is This?"

| Problem Signal | First Pattern to Test | Primary Reference |
|---|---|---|
| "Shortest path", "minimum steps" (unweighted) | BFS | [Graphs](../02-data-structures/11-graphs.md) |
| "Connected components", "flood fill", "all paths" | DFS | [Graphs](../02-data-structures/11-graphs.md) |
| "Prerequisites", "dependencies", "valid order" | Topological Sort (Kahn's) | [Graph Algorithms](../03-algorithms/11-graph-algorithms.md) |
| "Dynamic connectivity", "merge groups" | Union-Find (DSU) | [Union-Find](../03-algorithms/10-union-find.md) |
| "Minimize maximum X", "find boundary" | Binary Search on Answer | [Binary Search](../03-algorithms/04-binary-search.md) |
| "Kth largest/smallest", "top K", "stream median" | Heap / Two Heaps | [Heaps](../02-data-structures/10-heap.md) |
| "Longest/shortest contiguous subarray/substring" | Sliding Window | [Sliding Window](../03-algorithms/03-sliding-window.md) |
| "Pair sum in sorted array", "palindrome" | Two Pointers | [Two Pointers](../03-algorithms/02-two-pointers.md) |
| "All subsets / permutations / combinations" | Backtracking | [Backtracking](../03-algorithms/06-backtracking.md) |
| "Prefix lookup", "autocomplete", "word dictionary" | Trie | [Tries](../02-data-structures/09-trie.md) |
| "How many ways / min cost", overlapping choices | Dynamic Programming | [Dynamic Programming](../03-algorithms/08-dynamic-programming.md) |
| "Next greater/smaller", "largest rectangle" | Monotonic Stack | [Stacks](../02-data-structures/05-stack.md) |

**Next steps:** Lock in your round execution timing with the [Round Cheatsheet](02-round-cheatsheet.md), prepare your story bank in [Behavioral & Googliness](../06-behavioral/BEHAVIORAL_GOOGLINESS.md), or upgrade to [Google L4 & Amazon SDE-2 Delta](03-l4-sde2-delta.md) once your Tier 1 base is solid.
