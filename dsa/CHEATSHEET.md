---
module: "DSA Handbook"
topic: "Cheatsheet"
subtopic: "Complexity Budgets, Core Invariants, Python Idioms & Interview Clock"
prerequisites: []
difficulty: "intermediate"
tags: ["cheatsheet", "complexity", "invariants", "python", "interview-clock"]
status: "unread"
---

# DSA Cheatsheet: Budgets, Invariants & Python Idioms

A single-page interview cram reference linking every complexity budget, invariant, Python trap, and execution checkpoint back to its canonical lesson.

---

## 1. Constraint $\to$ Complexity Budget

Treat $\sim 10^8$ basic operations per second ($\sim 10^7$ interpreted operations per second in Python) as your online-judge / scale ceiling. Always read $N$ before choosing an algorithm ([Complexity Budgets & Python Toolkit](01-foundations/02-complexity-and-python.md)).

| Input Size ($N$) | Max Viable Complexity | Typical Pattern / Algorithm | Canonical Module |
| :--- | :--- | :--- | :--- |
| $N \le 12$ | $O(N!)$ or $O(N \cdot 2^N)$ | Permutations, TSP, Hamiltonian paths | [Backtracking](03-algorithms/06-backtracking.md) |
| $N \le 20\text{--}22$ | $O(2^N)$ or $O(N \cdot 2^N)$ | Subsets, Meet-in-the-Middle, Bitmask DP | [Bit Manipulation](03-algorithms/13-bit-manipulation.md) |
| $N \le 100$ | $O(N^4)$ or $O(N^3)$ | Floyd-Warshall, Interval / Matrix-Chain DP, 4Sum | [Graph Algorithms](03-algorithms/11-graph-algorithms.md) |
| $N \le 500\text{--}1000$ | $O(N^3)$ or $O(N^2)$ | Adjacency-matrix APSP, unindexed Prim, 2D Grid/Edit DP | [Dynamic Programming](03-algorithms/08-dynamic-programming.md) |
| $N \le 5{,}000$ | $O(N^2)$ | Pairwise DP (LIS naive, palindrome centers), $O(V^2)$ dense graph | [Recursion to DP](03-algorithms/07-recursion-to-dp.md) |
| $N \le 10^5$ | $O(N \log N)$ | Sorting, Binary Search on Answer, Heap, DSU, Segment/Fenwick Tree | [Sorting](03-algorithms/01-sorting.md) · [Binary Search](03-algorithms/04-binary-search.md) |
| $N \le 10^6\text{--}10^7$ | $O(N)$ | Two Pointers, Sliding Window, Monotonic Stack/Deque, Prefix Sum, KMP/Z, Sieve | [Two Pointers](03-algorithms/02-two-pointers.md) · [Sliding Window](03-algorithms/03-sliding-window.md) |
| $N \ge 10^9\text{--}10^{18}$ | $O(\log N)$ or $O(1)$ | Binary Search, Binary Exponentiation, GCD, Closed-Form Math | [Math & Number Theory](03-algorithms/14-math-and-number-theory.md) |

---

## 2. Data Structure & Algorithm Complexity Matrix

Pay close attention to **amortized / expected** vs. **worst-case** bounds—interviewers probe the worst case directly ([Arrays](02-data-structures/01-array.md), [Hashing](02-data-structures/02-hashing.md), [Heaps](02-data-structures/10-heap.md)).

### Data Structures

| Structure | Access / Peek | Search | Insert | Delete | Space | Notes (Amortized vs. Worst Case) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Dynamic Array** (`list`) | $O(1)$ | $O(N)$ | $O(1)$ amort. end / $O(N)$ mid | $O(1)$ end / $O(N)$ mid | $O(N)$ | Resize spikes $O(N)$ on capacity doubling; `pop(0)` is $O(N)$ |
| **HashMap / HashSet** | — | $O(1)$ exp. / $O(N)$ worst | $O(1)$ exp. / $O(N)$ worst | $O(1)$ exp. / $O(N)$ worst | $O(N)$ | Keys must be immutable; adversarial hash collisions degrade to $O(N)$ |
| **Deque** (`collections.deque`) | $O(1)$ ends / $O(N)$ mid | $O(N)$ | $O(1)$ both ends | $O(1)$ both ends | $O(N)$ | Doubly-linked block array; avoid `dq[i]` in tight loops |
| **Linked List** (Singly / Doubly) | $O(N)$ | $O(N)$ | $O(1)$ at node | $O(1)$ at node | $O(N)$ | Singly needs predecessor to delete; Doubly + Map powers $O(1)$ LRU |
| **Binary Heap** (`heapq`) | $O(1)$ min/max | $O(N)$ | $O(\log N)$ | $O(\log N)$ top / $O(N)$ arb. | $O(N)$ | Bottom-up `heapify` is **$O(N)$**; arbitrary delete uses lazy deletion |
| **Balanced BST** | $O(\log N)$ | $O(\log N)$ | $O(\log N)$ | $O(\log N)$ | $O(N)$ | Unbalanced BST degrades to $O(N)$ on sorted inserts |
| **Trie** (Prefix Tree) | — | $O(L)$ | $O(L)$ | $O(L)$ | $O(\Sigma \cdot \text{nodes})$ | Lookup depends on key length $L$, independent of dictionary size $N$ |
| **Disjoint Set Union** (DSU) | — | $O(\alpha(N))$ amort. | $O(\alpha(N))$ amort. | N/A (offline reverse) | $O(N)$ | Requires **both** path compression and union by rank/size; $O(\log N)$ rollback without compression |
| **Fenwick Tree** (BIT) | $O(\log N)$ prefix | — | $O(\log N)$ point delta | — | $O(N)$ | Strictly 1-indexed (`0 & -0 == 0` loops forever); invertible ops (`+`, `^`) |
| **Segment Tree** | $O(\log N)$ range | — | $O(\log N)$ point/range | — | $O(4N)$ / $O(2N)$ | Supports non-invertible monoids (`min`, `max`, `gcd`); lazy tags for range updates |

### Core Algorithms

| Algorithm | Time (Expected / Amortized) | Time (Worst Case) | Space | Key Precondition / Tradeoff |
| :--- | :--- | :--- | :--- | :--- |
| **Merge Sort / Timsort** | $O(N \log N)$ | $O(N \log N)$ | $O(N)$ | Stable; Timsort hits $O(N)$ on nearly sorted runs |
| **QuickSort / QuickSelect** | $O(N \log N)$ / $O(N)$ | $O(N^2)$ | $O(\log N)$ / $O(1)$ | Randomize pivot + 3-way partition for heavy duplicates |
| **Counting / Radix Sort** | $O(N + K)$ / $O(d(N+B))$ | $O(N + K)$ | $O(N + K)$ | Non-comparison; iterate backward in Counting Sort for stability |
| **BFS / DFS / Kahn's Topo** | $O(V + E)$ | $O(V + E)$ | $O(V)$ | Mark visited **on enqueue** in BFS; cycle iff Kahn pops $< V$ |
| **0-1 BFS** (Deque) | $O(V + E)$ | $O(V + E)$ | $O(V)$ | Edge weights strictly in $\{0, 1\}$ |
| **Dijkstra** (Binary Heap) | $O((V + E) \log V)$ | $O((V + E) \log V)$ | $O(V + E)$ | Non-negative edge weights only ($w \ge 0$) |
| **Bellman-Ford** | $O(V \cdot E)$ | $O(V \cdot E)$ | $O(V)$ | Handles negative weights & detects negative cycles; snapshot for $\le K$ hops |
| **Floyd-Warshall** | $O(V^3)$ | $O(V^3)$ | $O(V^2)$ | All-pairs shortest paths; `k` **must** be outermost loop |
| **Kruskal / Prim (Heap)** | $O(E \log E)$ | $O(E \log E)$ | $O(V + E)$ | Undirected MST; unindexed $O(V^2)$ Prim wins on dense graphs |
| **KMP / Z-Algorithm** | $O(N + M)$ | $O(N + M)$ | $O(M)$ / $O(N + M)$ | Zero hash collisions; worst-case linear string matching |
| **Rabin-Karp** | $O(N + M)$ | $O(N \cdot M)$ | $O(1)$ | Pair with Binary Search on Length or double-mod rolling hash |

---

## 3. All Core Invariants (One Line per Pattern)

- **Sliding Window:** Expand `right`, restore validity by advancing `left` while broken; requires monotonicity (for exact $K$ distinct, compute `atMost(K) - atMost(K - 1)`) ([Sliding Window](03-algorithms/03-sliding-window.md)).
- **Two Pointers:** Never move `lo` or `hi` without proving the skipped candidate pairs are strictly dominated or impossible; use `lo < hi` for distinct indices ([Two Pointers](03-algorithms/02-two-pointers.md)).
- **Binary Search (`lo <= hi` vs. `lo < hi`):** Use `lo <= hi` with `mid ± 1` when returning an exact probe; use `lo < hi` with `hi = mid` (lower-mid `(lo + hi) // 2`) or `lo = mid` (upper-mid `(lo + hi + 1) // 2`) to converge onto a boundary without infinite loops ([Binary Search](03-algorithms/04-binary-search.md)).
- **Kadane's Algorithm:** `cur = max(x, cur + x)`—start a fresh subarray at `x` iff the running prefix sum has turned negative ([Arrays](02-data-structures/01-array.md)).
- **Monotonic Stack / Deque:** Always store **indices**, pop elements violating strict/non-strict monotonicity (and expire out-of-window front indices on a deque) so every index enters and exits at most once in $O(N)$ ([Stack](02-data-structures/05-stack.md), [Queue & Deque](02-data-structures/06-queue.md)).
- **Slow / Fast Floyd Cycle:** After collision at $k$ steps into cycle $C$, distance from `head` to entry equals $F \equiv C - k \pmod C$, so advancing one pointer from `head` and one from the meeting point at speed `1` meets at the cycle entry ([Linked Lists](02-data-structures/07-linked-list.md)).
- **Tree Return Contract:** Define what a node returns *upward* (usually a single-arm path or `(height, valid, ...)` state) separately from updating any global optimum that *forks* through `left + node + right` ([Trees & BST](02-data-structures/08-tree.md)).
- **Heap Lazy Deletion:** Record pending removals in a hash map or `delayed` counter and pop stale heap tops (`while heap and delayed[heap[0]] > 0`) right before peeking or popping ([Design-a-Data-Structure](02-data-structures/12-design-a-data-structure.md)).
- **Kahn Cycle Check:** Seed queue with `indegree == 0` nodes and decrement neighbors on pop; the directed graph has a cycle iff `len(order) < V` ([Graphs](02-data-structures/11-graphs.md)).
- **Dijkstra Stale Pop:** Immediately run `if d > dist[u]: continue` upon popping `(d, u)` to skip superseded heap entries without a decrease-key operation ([Graph Algorithms](03-algorithms/11-graph-algorithms.md)).
- **Bellman-Ford Snapshot:** Copy `prev = dist[:]` at the start of each relaxation pass so edge relaxations cannot chain within the same wave and violate a $\le K$-edge hop limit ([Graph Algorithms](03-algorithms/11-graph-algorithms.md)).
- **DSU Inverse Ackermann:** Pair `find` path compression (`parent[x] = find(parent[x])`) with `union` by rank or size to keep tree height effectively constant ($O(\alpha(N))$) ([Union-Find](03-algorithms/10-union-find.md)).
- **0/1 vs. Unbounded Knapsack Loop Order:** Iterate capacity **backward** (`W` down to `w`) for 0/1 Knapsack (reuse prev row) and **forward** (`w` up to `W`) for Unbounded Knapsack; `coins` outer loop counts combinations while `amount` outer loop counts permutations ([Dynamic Programming](03-algorithms/08-dynamic-programming.md)).
- **KMP `lps` Array:** `lps[i]` stores the length of the longest proper prefix of `pat[:i + 1]` that is also a suffix; on mismatch, fall back `j = lps[j - 1]` without rewinding the text pointer ([String Algorithms](03-algorithms/12-string-algorithms.md)).
- **Fenwick `i & -i`:** Index strictly from `1..N`; `i += i & -i` propagates point deltas up to responsible ancestors, and `i -= i & -i` sums disjoint power-of-two blocks down to `0` ([Range Queries](03-algorithms/15-range-queries.md)).

---

## 4. Python Whiteboarding Stdlib Idioms & Traps

### Essential Stdlib Idioms

```python
import heapq
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict, deque
from functools import lru_cache
import math

# 1. Heap with tie-breaker (avoids TypeError when payloads aren't comparable)
pq: list[tuple[int, int, str]] = []
heapq.heappush(pq, (priority, seq_id, node_name))

# 2. Bounded sliding-window deque
dq: deque[int] = deque()  # append(), pop(), popleft(), appendleft() are O(1)

# 3. Binary search insertion points on sorted list `a`
lo_idx = bisect_left(a, x)   # first index >= x
hi_idx = bisect_right(a, x)  # first index > x

# 4. Frequency & adjacency containers
freq = Counter(nums)
adj: dict[int, list[int]] = defaultdict(list)

# 5. Top-down DP memoization (clear between test runs if state depends on globals)
@lru_cache(maxsize=None)
def solve(i: int, cap: int) -> int:
    return 0

# 6. Sentinels & integer math
INF = math.inf
root = math.isqrt(n)  # exact floor(sqrt(n)) without float precision loss
```

### Silent Python Traps to Catch Before Running

| Trap | Why It Breaks | Safe Idiom |
| :--- | :--- | :--- |
| **`a // b` on negatives** | `-7 // 2 == -4` (floors toward $-\infty$, not $0$) | `int(a / b)` truncates toward zero (watch `float` precision for huge ints $> 2^{53}$) |
| **`list.pop(0)` / `insert(0, x)`** | Shifts all elements in $O(N)$ $\to$ silent $O(N^2)$ BFS | `collections.deque` with `popleft()` / `appendleft()` |
| **`[[0] * n] * m` matrix** | Duplicates the **same** row reference $m$ times | `[[0] * n for _ in range(m)]` |
| **Negative bit shifts / two's complement** | Python ints have infinite leading `1`s when negative | Mask with `& 0xFFFFFFFF`; recover signed via `(x ^ 0x80000000) - 0x80000000` |
| **`s += ch` inside loop** | Allocates new string every step $\to$ $O(N^2)$ | Collect into `parts: list[str]` and finish with `"".join(parts)` |
| **Operator precedence on `&`** | `n & 1 == 0` parses as `n & (1 == 0)` (`n & False`) | Always parenthesize: `(n & 1) == 0` |
| **Recursion depth `> 1000`** | Raises `RecursionError` on skewed $10^5$-node chains | Convert linear/tree DFS to explicit stack or raise limit carefully |
| **Mutable default arguments** | `def f(seen=[]):` shares one list across all calls | `def f(seen: list[int] | None = None):` |

---

## 5. 45-Minute Interview Execution Clock & Checklist

| Window | Phase | Concrete Goal |
| :--- | :--- | :--- |
| **0:00 – 0:04** | **Clarify & Bound** | Restate problem; ask about $N$ bounds, value ranges (negatives, zeros, duplicates), graph directedness/cycles, and mutability |
| **0:04 – 0:11** | **Design & Prove** | State brute force in 20s, pinpoint repeated/wasted work, derive optimal invariant, confirm Time & Space complexity against $N$ |
| **0:11 – 0:14** | **Dry-Run Small Trace** | Walk a tricky 4–5 element case (not a trivial sorted one) on your state variables before writing code |
| **0:14 – 0:34** | **Code Cleanly** | Write helper-factored Python/Java top-down; narrate loop invariants and guard empty/null inputs as you type |
| **0:34 – 0:42** | **Verify & Debug** | Trace code line-by-line (never assume!) across normal, empty, single-element, duplicate, and boundary cases; restate final complexity |
| **0:42 – 0:45** | **Follow-Ups** | Pivot smoothly to streaming, distributed scale, memory caps, or path reconstruction ([Senior Delta](00-start-here/04-senior-delta.md)) |

### Pre-Code & Post-Code Checklist

- [ ] **Constraints decoded?** Verified worst-case $N$ fits your $O(\cdot)$ budget under $10^7\text{--}10^8$ ops/sec.
- [ ] **Invariant stated aloud?** Can explain in one sentence why pointers, heap, stack, or DP states never miss the answer.
- [ ] **Hidden space counted?** Included recursion call stack $O(H)$, Timsort's $O(N)$ temp buffer, and output vs. auxiliary space.
- [ ] **Boundary audit complete?** Checked `[]`, `[x]`, all-equal elements, negative numbers, disconnected graphs, self-loops, and `k = 0` / `k > N`.

*References:* [Round Cheatsheet](00-start-here/02-round-cheatsheet.md) · [Pattern Recognition Master Sheet](05-review/01-pattern-sheet.md) · [Interview Judgment](05-review/03-interview-judgment.md)
