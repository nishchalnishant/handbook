---
module: "DSA Handbook"
topic: "Glossary"
subtopic: "A-Z Technical Data Structures & Algorithms Glossary"
prerequisites: []
difficulty: "beginner"
tags: ["glossary", "definitions", "invariants", "complexity", "dsa"]
status: "unread"
---

# DSA Glossary: A–Z Comprehensive Reference

Comprehensive A–Z Data Structures & Algorithms glossary covering 90 essential interview terms with crisp definitions, complexity/invariant notes, and verified relative lesson links.

---

## A

### Adjacency List
- **Definition:** A graph representation mapping each vertex $u$ to a list/set of its outgoing neighbors (and optional edge weights).
- **Complexity & Invariant:** $O(V + E)$ space and $O(\deg(u))$ neighbor iteration; default choice for sparse graphs.
- 🔗 *Related Lesson:* [Graphs — Representations & Core Traversals](02-data-structures/11-graphs.md)

### Adjacency Matrix
- **Definition:** A $V \times V$ 2D boolean or weight table where entry `(u, v)` indicates edge existence or weight.
- **Complexity & Invariant:** $O(V^2)$ space with $O(1)$ edge lookup; practical only for dense graphs ($V \le 1000$) or Floyd-Warshall.
- 🔗 *Related Lesson:* [Graphs — Representations & Core Traversals](02-data-structures/11-graphs.md)

### Amortized Analysis
- **Definition:** Average cost per operation over any worst-case sequence of operations (accounting/potential method), distinct from probabilistic "expected" runtime.
- **Complexity & Invariant:** Dynamic array `append` ($O(1)$ amortized despite $O(N)$ doublings) and Monotonic Stack ($O(1)$ amortized per push/pop).
- 🔗 *Related Lesson:* [Complexity Budgets & Python Toolkit](01-foundations/02-complexity-and-python.md)

---

## B

### Backtracking
- **Definition:** Depth-first exploration over an implicit configuration decision tree following **Choose $\to$ Explore $\to$ Unchoose** with early feasibility pruning.
- **Complexity & Invariant:** Exponential ($O(2^N)$ subsets or $O(N!)$ permutations); always snapshot `path[:]` at goals and invert mutations on return.
- 🔗 *Related Lesson:* [Backtracking & Search Pruning](03-algorithms/06-backtracking.md)

### Bellman-Ford Algorithm
- **Definition:** Single-source shortest-path algorithm relaxing all $E$ edges for $V - 1$ passes; a relaxation on pass $V$ proves a reachable negative cycle.
- **Complexity & Invariant:** $O(V \cdot E)$ time, $O(V)$ space; copy `prev = dist[:]` per wave when enforcing $\le K$ edge hops.
- 🔗 *Related Lesson:* [Graph Algorithms](03-algorithms/11-graph-algorithms.md)

### BFS (Breadth-First Search)
- **Definition:** Level-by-level FIFO queue traversal exploring all vertices at distance $d$ before distance $d + 1$.
- **Complexity & Invariant:** $O(V + E)$ time, $O(V)$ space; guarantees unweighted shortest paths and must mark `visited` **on enqueue**.
- 🔗 *Related Lesson:* [Queues, Deques & Monotonic Queue](02-data-structures/06-queue.md)

### Binary Exponentiation
- **Definition:** Computing $a^n \bmod m$ by squaring the base and halving the exponent in binary ($a^{2k} = (a^k)^2$).
- **Complexity & Invariant:** $O(\log n)$ multiplications, $O(1)$ space; turns $10^9$-scale powers and Fermat modular inverses into ~30 steps.
- 🔗 *Related Lesson:* [Math & Number Theory](03-algorithms/14-math-and-number-theory.md)

### Binary Lifting
- **Definition:** Precomputing $2^k$-th ancestor pointers (`up[u][k] = up[up[u][k-1]][k-1]`) for every node in a rooted tree.
- **Complexity & Invariant:** $O(N \log N)$ build, $O(\log N)$ per Lowest Common Ancestor (LCA) or $k$-th ancestor query.
- 🔗 *Related Lesson:* [Trees & Binary Search Trees](02-data-structures/08-tree.md)

### Binary Search on Answer
- **Definition:** Applying binary search over a bounded numeric answer range `[lo, hi]` paired with a monotonic feasibility predicate `can(mid)`.
- **Complexity & Invariant:** $O(T_{\text{check}} \cdot \log(\text{hi} - \text{lo}))$ time; unlocks minimax/maximin problems without explicit sorting.
- 🔗 *Related Lesson:* [Binary Search & Search on Answer](03-algorithms/04-binary-search.md)

### Bitwise Trie
- **Definition:** Binary prefix tree storing integers from Most Significant Bit (MSB) to Least Significant Bit (LSB).
- **Complexity & Invariant:** $O(B)$ ($B = 31$ or $32$) per insert/query; finds maximum XOR pair greedily by taking the opposite bit branch.
- 🔗 *Related Lesson:* [Tries (Prefix & Bitwise Trees)](02-data-structures/09-trie.md)

### Boyer-Moore Voting
- **Definition:** Streaming majority-element algorithm maintaining a `candidate` and `count`, cancelling mismatched pairs one-for-one.
- **Complexity & Invariant:** $O(N)$ time, $O(1)$ space; guarantees finding a $> N/2$ majority if one exists (verify in a second pass if existence is uncertain).
- 🔗 *Related Lesson:* [Arrays](02-data-structures/01-array.md)

---

## C

### Catalan Number
- **Definition:** Combinatorial sequence $C_n = \frac{1}{n+1}\binom{2n}{n}$ counting valid $n$-pair parentheses, structurally distinct BSTs, and full binary trees.
- **Complexity & Invariant:** Satisfies recurrence $C_n = \sum_{i=0}^{n-1} C_i C_{n-1-i}$ ($O(N^2)$ DP or $O(N)$ multiplicative formula).
- 🔗 *Related Lesson:* [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)

### Coordinate Compression
- **Definition:** Mapping sparse large values (e.g., $[-10^9, 10^9]$) onto dense ranks `0..M-1` via sorted unique deduplication and `bisect_left`.
- **Complexity & Invariant:** $O(N \log N)$ preprocessing; preserves relative order so Fenwick/Segment Trees fit in $O(N)$ memory.
- 🔗 *Related Lesson:* [Range Queries](03-algorithms/15-range-queries.md)

### Counting Sort
- **Definition:** Non-comparison integer sorting using a frequency/prefix-count bucket array over key range $K$.
- **Complexity & Invariant:** $O(N + K)$ time and space; iterate input **backward** when writing outputs to preserve stability for Radix Sort.
- 🔗 *Related Lesson:* [Sorting & QuickSelect](03-algorithms/01-sorting.md)

### Cycle Detection
- **Definition:** Identifying whether a graph or linked structure contains a closed loop.
- **Complexity & Invariant:** Directed graphs use 3-color DFS (`visiting` back-edge) or Kahn's `popped < V`; undirected graphs use DFS `parent` check or DSU; linked lists use Floyd's pointers.
- 🔗 *Related Lesson:* [Graphs — Representations & Core Traversals](02-data-structures/11-graphs.md)

---

## D

### DAG (Directed Acyclic Graph)
- **Definition:** A directed graph with zero directed cycles, guaranteeing at least one valid topological ordering and well-defined DP state dependencies.
- **Complexity & Invariant:** Enables $O(V + E)$ topological DP for longest/shortest paths regardless of negative edge weights.
- 🔗 *Related Lesson:* [Graph Algorithms](03-algorithms/11-graph-algorithms.md)

### Deque (Double-Ended Queue)
- **Definition:** Linear sequence container supporting $O(1)$ insertions and deletions at both front and back (`collections.deque` in Python).
- **Complexity & Invariant:** Powers BFS, 0-1 BFS, and Monotonic Queues; avoid random middle indexing `dq[i]` which is $O(N)$.
- 🔗 *Related Lesson:* [Queues, Deques & Monotonic Queue](02-data-structures/06-queue.md)

### Difference Array
- **Definition:** Auxiliary array `diff` where `diff[i] = a[i] - a[i - 1]`, converting range additions `[l, r] += v` into two $O(1)$ endpoint updates.
- **Complexity & Invariant:** $O(1)$ per range update, $O(N)$ final prefix-sum sweep to materialize values.
- 🔗 *Related Lesson:* [Arrays](02-data-structures/01-array.md)

### Dijkstra's Algorithm
- **Definition:** Greedy min-heap shortest-path algorithm for graphs with non-negative edge weights ($w \ge 0$).
- **Complexity & Invariant:** $O((V + E) \log V)$ time; skip superseded heap pops with `if d > dist[u]: continue`.
- 🔗 *Related Lesson:* [Graph Algorithms](03-algorithms/11-graph-algorithms.md)

### Disjoint Set Union (DSU)
- **Definition:** Forest structure maintaining disjoint equivalence classes under `find(x)` and `union(a, b)` operations.
- **Complexity & Invariant:** $O(\alpha(N)) \approx O(1)$ amortized when pairing **Path Compression** with **Union by Rank/Size**; undirected connectivity only.
- 🔗 *Related Lesson:* [Union-Find (Disjoint Set Union)](03-algorithms/10-union-find.md)

### Divide and Conquer
- **Definition:** Algorithmic paradigm splitting a problem into independent subproblems, solving recursively, and combining results (unlike DP, subproblems do not overlap).
- **Complexity & Invariant:** Runtime governed by the Master Theorem $T(n) = aT(n/b) + f(n)$ (e.g., Merge Sort, QuickSelect).
- 🔗 *Related Lesson:* [Recursion & Call-Stack Contracts](03-algorithms/05-recursion.md)

### Dutch National Flag
- **Definition:** Single-pass in-place 3-way partitioning algorithm (`lo`, `mid`, `hi`) grouping elements `< pivot`, `== pivot`, and `> pivot`.
- **Complexity & Invariant:** $O(N)$ time, $O(1)$ space; handles heavy duplicates in QuickSort and sorts 3 colors without counting passes.
- 🔗 *Related Lesson:* [Arrays](02-data-structures/01-array.md)

### Dynamic Programming
- **Definition:** Solving optimization or counting problems exhibiting **overlapping subproblems** and **optimal substructure** by caching or tabulating subproblem states.
- **Complexity & Invariant:** `Time = num_states * transition_cost`; state must capture all past information that future decisions depend on.
- 🔗 *Related Lesson:* [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)

---

## E

### Edit Distance (Levenshtein)
- **Definition:** Minimum insertions, deletions, and substitutions required to transform string $A$ into string $B$.
- **Complexity & Invariant:** $O(|A| \cdot |B|)$ time, $O(\min(|A|, |B|))$ space with rolling rows; `dp[i][j]` matches `dp[i-1][j-1]` on equal chars.
- 🔗 *Related Lesson:* [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)

### Euclidean GCD
- **Definition:** Recursive/iterative greatest common divisor reduction using $\gcd(a, b) = \gcd(b, a \bmod b)$ until $b = 0$.
- **Complexity & Invariant:** $O(\log \min(a, b))$ steps; pair with `(a // gcd(a, b)) * b` for overflow-safe LCM.
- 🔗 *Related Lesson:* [Math & Number Theory](03-algorithms/14-math-and-number-theory.md)

---

## F

### Fenwick Tree (BIT)
- **Definition:** Compact 1-indexed array tree storing partial prefix aggregates over power-of-two ranges of length `i & -i`.
- **Complexity & Invariant:** $O(\log N)$ point delta update and prefix query in $O(N)$ space; requires invertible ops (`+`, `^`) and strictly 1-based indexing.
- 🔗 *Related Lesson:* [Range Queries](03-algorithms/15-range-queries.md)

### Floyd Cycle Detection
- **Definition:** Tortoise-and-Hare pointer algorithm detecting cycles in functional graphs or linked lists and locating the cycle entry node.
- **Complexity & Invariant:** $O(N)$ time, $O(1)$ space; resetting `slow = head` after meeting guarantees second collision at entry ($F \equiv C - a \pmod C$).
- 🔗 *Related Lesson:* [Linked Lists & Pointer Manipulation](02-data-structures/07-linked-list.md)

### Floyd-Warshall Algorithm
- **Definition:** Dynamic programming algorithm computing shortest paths between all vertex pairs `(i, j)` in a weighted graph.
- **Complexity & Invariant:** $O(V^3)$ time, $O(V^2)$ space; intermediate vertex `k` **must** be the outermost loop; `dp[i][i] < 0` detects negative cycles.
- 🔗 *Related Lesson:* [Graph Algorithms](03-algorithms/11-graph-algorithms.md)

### Frequency Bucket
- **Definition:** Grouping items by occurrence count (array of lists indexed `0..N` or DLL buckets) to avoid $O(N \log N)$ sorting or heap overhead.
- **Complexity & Invariant:** Yields $O(N)$ Top-$K$ Frequent Elements via bucket scan and powers $O(1)$ `LFUCache` eviction.
- 🔗 *Related Lesson:* [Design a Data Structure](02-data-structures/12-design-a-data-structure.md)

---

## G

### Graph Coloring (Bipartite Check)
- **Definition:** Assigning vertices $2$ alternating colors along edges via BFS/DFS to verify a graph contains no odd-length cycles.
- **Complexity & Invariant:** $O(V + E)$ time; remember to loop over every unvisited component in disconnected graphs.
- 🔗 *Related Lesson:* [Graphs — Representations & Core Traversals](02-data-structures/11-graphs.md)

### Greedy Exchange Argument
- **Definition:** Proof technique showing any optimal solution can be transformed step-by-step into the greedy solution without worsening cost.
- **Complexity & Invariant:** Validates greedy sorting keys (e.g., earliest finish time); always test greedy hypotheses against a 3-element counterexample first.
- 🔗 *Related Lesson:* [Greedy Algorithms, Intervals & Sweep Line](03-algorithms/09-greedy.md)

---

## H

### Hash Collision & Probing
- **Definition:** Event where two distinct keys map to the same hash bucket, resolved via Separate Chaining or Open Addressing (linear/quadratic probing).
- **Complexity & Invariant:** Keeping load factor $\alpha &lt; 0.7$ maintains $O(1)$ expected lookup; open-addressed deletes require tombstones.
- 🔗 *Related Lesson:* [Hashing & Canonical Keys](02-data-structures/02-hashing.md)

### Heapify
- **Definition:** Bottom-up Floyd heap construction shifting non-leaf nodes down from index `N // 2 - 1` to `0`.
- **Complexity & Invariant:** Runs in **$O(N)$** time (not $O(N \log N)$) in-place, because most nodes sit near the leaves with height $0$ or $1$.
- 🔗 *Related Lesson:* [Heaps & Priority Queues](02-data-structures/10-heap.md)

### Heuristic / Branch Pruning
- **Definition:** Skipping backtracking or search subtrees early whenever remaining budget/bounds prove no valid or better solution exists.
- **Complexity & Invariant:** Preserves exactness while slashing practical branching factor (e.g., `rem_sum < 0`, sorted suffix pruning, bitmask conflicts).
- 🔗 *Related Lesson:* [Backtracking & Search Pruning](03-algorithms/06-backtracking.md)

---

## I

### Inorder Traversal
- **Definition:** Depth-first tree traversal visiting `Left -> Node -> Right`.
- **Complexity & Invariant:** $O(N)$ time, $O(H)$ stack space; emits nodes of a valid BST in strictly non-decreasing sorted order.
- 🔗 *Related Lesson:* [Trees & Binary Search Trees](02-data-structures/08-tree.md)

### Interval Scheduling / Sweep Line
- **Definition:** Sorting interval endpoints `(time, delta)` or `(start, end)` and sweeping left-to-right to merge overlaps, count concurrency, or minimize removals.
- **Complexity & Invariant:** $O(N \log N)$ sort + $O(N)$ sweep; break endpoint ties carefully (`-1` end before `+1` start for half-open `[s, e)`).
- 🔗 *Related Lesson:* [Greedy Algorithms, Intervals & Sweep Line](03-algorithms/09-greedy.md)

### Invariant
- **Definition:** A logical condition that holds true before, during, and after every iteration of a loop or recursive call, guaranteeing correctness and termination.
- **Complexity & Invariant:** Stating the invariant explicitly prevents off-by-one bugs in Binary Search, Two Pointers, Sliding Window, and Partitioning.
- 🔗 *Related Lesson:* [How to Think](01-foundations/01-how-to-think.md)

---

## K

### Kadane's Algorithm
- **Definition:** 1D DP / greedy scan computing maximum contiguous subarray sum via `cur = max(x, cur + x)`.
- **Complexity & Invariant:** $O(N)$ time, $O(1)$ space; initialize `best = nums[0]` (or `-inf`), never `0`, so all-negative arrays return the least-negative element.
- 🔗 *Related Lesson:* [Arrays](02-data-structures/01-array.md)

### Kahn's Algorithm
- **Definition:** BFS-based topological sort that repeatedly pops `indegree == 0` vertices and decrements outgoing neighbors' in-degrees.
- **Complexity & Invariant:** $O(V + E)$ time; a cycle exists in the directed graph if and only if `len(order) < V`.
- 🔗 *Related Lesson:* [Graphs — Representations & Core Traversals](02-data-structures/11-graphs.md)

### KMP / LPS Array
- **Definition:** Knuth-Morris-Pratt exact string matcher precomputing `lps[i]` (longest proper prefix-suffix of `pat[:i+1]`) to avoid rewinding the text pointer.
- **Complexity & Invariant:** $O(N + M)$ worst-case time and $O(M)$ space with zero hash collisions.
- 🔗 *Related Lesson:* [String Matching & Rolling Hash](03-algorithms/12-string-algorithms.md)

### Knapsack (0/1 vs. Unbounded)
- **Definition:** Subset capacity-constrained DP choosing items once (0/1) or infinitely many times (Unbounded).
- **Complexity & Invariant:** $O(N \cdot W)$ time, $O(W)$ space; iterate capacity **backward** (`W -> w`) for 0/1 and **forward** (`w -> W`) for Unbounded.
- 🔗 *Related Lesson:* [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)

### Kruskal's MST
- **Definition:** Minimum Spanning Tree algorithm sorting all edges by weight and greedily adding edges whose endpoints lie in different DSU components.
- **Complexity & Invariant:** $O(E \log E)$ time; ideal for sparse edge-list graphs, halting early once `V - 1` edges are chosen.
- 🔗 *Related Lesson:* [Graph Algorithms](03-algorithms/11-graph-algorithms.md)

---

## L

### Lazy Deletion
- **Definition:** Deferring removal from a heap or tree by recording deleted keys/counts in an auxiliary map and purging stale tops right before reading or popping.
- **Complexity & Invariant:** Preserves $O(\log N)$ amortized heap operations when arbitrary elements leave a sliding window or priority queue.
- 🔗 *Related Lesson:* [Design a Data Structure](02-data-structures/12-design-a-data-structure.md)

### LCA (Lowest Common Ancestor)
- **Definition:** The deepest node in a tree that is an ancestor of both target nodes `p` and `q` (a node may be its own ancestor).
- **Complexity & Invariant:** $O(N)$ single-query post-order DFS; $O(\log N)$ per query via Binary Lifting or BST value comparison.
- 🔗 *Related Lesson:* [Trees & Binary Search Trees](02-data-structures/08-tree.md)

### LCS (Longest Common Subsequence)
- **Definition:** Longest sequence appearing in the same relative order (not necessarily contiguous) inside two sequences $A$ and $B$.
- **Complexity & Invariant:** $O(|A| \cdot |B|)$ time, $O(\min(|A|, |B|))$ space; forms the backbone of diff tools, Edit Distance, and Shortest Common Supersequence.
- 🔗 *Related Lesson:* [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)

### LFU Cache
- **Definition:** Least Frequently Used eviction cache evicting the lowest-frequency key, breaking ties by Least Recently Used order.
- **Complexity & Invariant:** $O(1)$ `get` and `put` using `key -> Node`, `freq -> sentinel DLL`, and `min_freq` tracking.
- 🔗 *Related Lesson:* [Design a Data Structure](02-data-structures/12-design-a-data-structure.md)

### LIS (Patience Sorting)
- **Definition:** Computing Longest Increasing Subsequence length by maintaining minimal tail values `tails[k]` per length `k + 1` via `bisect_left`.
- **Complexity & Invariant:** $O(N \log N)$ time vs. $O(N^2)$ DP; use `bisect_right` for non-decreasing subsequences and parent pointers to reconstruct elements.
- 🔗 *Related Lesson:* [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)

### Load Factor & Rehashing
- **Definition:** Ratio $\alpha = \text{entries} / \text{buckets}$ triggering table resizing (typically $2\times$ buckets and re-hashing every key) when $\alpha$ crosses threshold ($\sim 0.7$).
- **Complexity & Invariant:** Rehash spikes $O(N)$ individually but amortizes to $O(1)$ per insertion.
- 🔗 *Related Lesson:* [Hashing & Canonical Keys](02-data-structures/02-hashing.md)

### LRU Cache
- **Definition:** Least Recently Used eviction cache promoting accessed keys to head and evicting the tail on capacity overflow.
- **Complexity & Invariant:** $O(1)$ `get` and `put` by pairing a `HashMap[key, Node]` with a sentinel Doubly Linked List (or `OrderedDict`).
- 🔗 *Related Lesson:* [Design a Data Structure](02-data-structures/12-design-a-data-structure.md)

---

## M

### Manacher's Algorithm
- **Definition:** Linear-time palindrome finder exploiting symmetry around the rightmost-reaching palindrome center `(C, R)` over `#`-interleaved characters.
- **Complexity & Invariant:** $O(N)$ time and space vs. $O(N^2)$ expand-around-center; know the mirror invariant conceptually for hard follow-ups.
- 🔗 *Related Lesson:* [String Matching & Rolling Hash](03-algorithms/12-string-algorithms.md)

### Master Theorem
- **Definition:** Closed-form asymptotic solver for divide-and-conquer recurrences $T(n) = aT(n/b) + f(n)$ comparing leaf branching $n^{\log_b a}$ against level work $f(n)$.
- **Complexity & Invariant:** Immediately classifies Merge Sort ($O(n \log n)$), Binary Search ($O(\log n)$), and tree scans ($O(n)$).
- 🔗 *Related Lesson:* [Recursion & Call-Stack Contracts](03-algorithms/05-recursion.md)

### Matrix Chain / Interval DP
- **Definition:** DP over contiguous ranges `dp[i][j]` computing optimal split `k` across sub-intervals `[i..k]` and `[k+1..j]`.
- **Complexity & Invariant:** Typically $O(N^3)$ time and $O(N^2)$ space; outer loop **must** sweep interval length `L = 2..N`.
- 🔗 *Related Lesson:* [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)

### Memoization
- **Definition:** Top-down caching (`@lru_cache` or `memo` dict) attached to a pure recursive contract so each distinct state evaluates at most once.
- **Complexity & Invariant:** `Time = reachable_states * work_per_state`; clear caches between tests if state relies on outer variables.
- 🔗 *Related Lesson:* [Recursion to DP — Memoization & Tabulation](03-algorithms/07-recursion-to-dp.md)

### Merge Sort
- **Definition:** Stable divide-and-conquer comparison sort recursively sorting halves and merging them in linear time.
- **Complexity & Invariant:** Guaranteed $O(N \log N)$ worst-case time, $O(N)$ auxiliary space; naturally counts inversions and sorts linked lists in $O(\log N)$ stack space.
- 🔗 *Related Lesson:* [Sorting & QuickSelect](03-algorithms/01-sorting.md)

### Modular Inverse
- **Definition:** Integer $b^{-1}$ such that $b \cdot b^{-1} \equiv 1 \pmod p$, turning modular division $(a / b) \bmod p$ into multiplication.
- **Complexity & Invariant:** For prime $p$, $b^{-1} \equiv b^{p-2} \pmod p$ via binary exponentiation in $O(\log p)$.
- 🔗 *Related Lesson:* [Math & Number Theory](03-algorithms/14-math-and-number-theory.md)

### Monotonic Deque
- **Definition:** Double-ended queue storing **indices** whose values remain strictly increasing or decreasing while expiring out-of-window fronts.
- **Complexity & Invariant:** $O(N)$ total time across all window slides (`popleft` expires `dq[0]`, `pop` evicts dominated backs).
- 🔗 *Related Lesson:* [Queues, Deques & Monotonic Queue](02-data-structures/06-queue.md)

### Monotonic Stack
- **Definition:** Stack storing **indices** in strictly increasing or decreasing value order to locate nearest greater/smaller elements in one pass.
- **Complexity & Invariant:** $O(N)$ amortized time because each index is pushed once and popped at most once.
- 🔗 *Related Lesson:* [Stacks & Monotonic Stack](02-data-structures/05-stack.md)

### Morris Traversal
- **Definition:** Threaded binary tree traversal creating temporary predecessor-to-current right links to visit nodes without recursion or an explicit stack.
- **Complexity & Invariant:** $O(N)$ time and **$O(1)$** auxiliary space; always restore mutated `pred.right = None` links cleanly.
- 🔗 *Related Lesson:* [Trees & Binary Search Trees](02-data-structures/08-tree.md)

### Multi-Source BFS
- **Definition:** BFS initialized with all source nodes enqueued at distance `0` simultaneously rather than running separate traversals per source.
- **Complexity & Invariant:** Single $O(V + E)$ sweep computing every node's shortest distance to its nearest source.
- 🔗 *Related Lesson:* [Matrix & Grid Traversal](02-data-structures/04-matrix.md)

---

## N

### N-Queens Backtracking
- **Definition:** Constraint-satisfaction backtracking placing $N$ non-attacking queens row by row using `cols`, `diag1 (r - c)`, and `diag2 (r + c)` conflict checks.
- **Complexity & Invariant:** $O(N!)$ worst-case search heavily pruned by $O(1)$ set or bitmask checks per placement.
- 🔗 *Related Lesson:* [Backtracking & Search Pruning](03-algorithms/06-backtracking.md)

---

## O

### Optimal Substructure
- **Definition:** Structural property where an optimal global solution can be assembled from optimal solutions to its subproblems.
- **Complexity & Invariant:** Necessary condition for both Greedy and Dynamic Programming (fails on longest simple path in cyclic graphs).
- 🔗 *Related Lesson:* [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)

---

## P

### Path Compression
- **Definition:** Flattening DSU parent chains during `find(x)` by setting `parent[x] = find(parent[x])` directly to the component root.
- **Complexity & Invariant:** Combined with union by rank/size gives $O(\alpha(N))$; omit compression when implementing rollback DSU.
- 🔗 *Related Lesson:* [Union-Find (Disjoint Set Union)](03-algorithms/10-union-find.md)

### Post-Order Return Contract
- **Definition:** Explicit separation in Tree DP between the local value returned to a parent (single arm / subtree tuple) and any forked global optimum updated in place.
- **Complexity & Invariant:** Prevents invalid double-branching paths when computing Tree Diameter or Binary Tree Maximum Path Sum.
- 🔗 *Related Lesson:* [Trees & Binary Search Trees](02-data-structures/08-tree.md)

### Prefix Sum
- **Definition:** Cumulative array `pref[i + 1] = pref[i] + nums[i]` enabling $O(1)$ range sums `pref[r + 1] - pref[l]`.
- **Complexity & Invariant:** $O(N)$ build; pair with a HashMap (`seen = {0: 1}`) to count subarrays summing to $K$ even with negative numbers.
- 🔗 *Related Lesson:* [Range Queries](03-algorithms/15-range-queries.md)

### Prim's MST
- **Definition:** Minimum Spanning Tree algorithm growing one connected tree outward from a start vertex by greedily attaching the lightest crossing edge.
- **Complexity & Invariant:** $O(E \log V)$ with a binary heap, or $O(V^2)$ unindexed—beating Kruskal on dense graphs ($E \approx V^2$).
- 🔗 *Related Lesson:* [Graph Algorithms](03-algorithms/11-graph-algorithms.md)

### Priority Queue (Binary Heap)
- **Definition:** Complete binary tree flattened into an array (`parent=(i-1)//2`, `left=2i+1`, `right=2i+2`) maintaining the heap-order invariant.
- **Complexity & Invariant:** $O(1)$ min/max peek, $O(\log N)$ push/pop, $O(N)$ bottom-up `heapify`; Python `heapq` is strictly a min-heap.
- 🔗 *Related Lesson:* [Heaps & Priority Queues](02-data-structures/10-heap.md)

---

## Q

### QuickSelect
- **Definition:** Hoare/Lomuto partition-based selection finding the $K$-th smallest/largest element by recursing into only the target half.
- **Complexity & Invariant:** $O(N)$ expected time, $O(1)$ iterative space; always randomize pivots and use 3-way partition on duplicate-heavy arrays to avoid $O(N^2)$.
- 🔗 *Related Lesson:* [Sorting & QuickSelect](03-algorithms/01-sorting.md)

### QuickSort (3-Way Partition)
- **Definition:** In-place randomized divide-and-conquer sort partitioning elements into `< pivot`, `== pivot`, and `> pivot`.
- **Complexity & Invariant:** $O(N \log N)$ expected, $O(\log N)$ stack space; 3-way partition prevents $O(N^2)$ collapse on all-equal arrays.
- 🔗 *Related Lesson:* [Sorting & QuickSelect](03-algorithms/01-sorting.md)

---

## R

### Rabin-Karp Algorithm
- **Definition:** Substring matching using polynomial rolling hashes updated in $O(1)$ per character slide (`(h - old * B^(m-1)) * B + new`).
- **Complexity & Invariant:** $O(N + M)$ expected time, $O(N \cdot M)$ worst-case on collisions; pair with Binary Search on Length or double-mod hashing.
- 🔗 *Related Lesson:* [String Matching & Rolling Hash](03-algorithms/12-string-algorithms.md)

### Radix Sort
- **Definition:** Non-comparison digit-by-digit integer/string sort applying a stable Counting Sort from Least Significant Digit to Most Significant Digit.
- **Complexity & Invariant:** $O(d \cdot (N + B))$ time for $d$ digits in base $B$; beats $O(N \log N)$ for fixed-width 32/64-bit keys.
- 🔗 *Related Lesson:* [Sorting & QuickSelect](03-algorithms/01-sorting.md)

### Radix Tree (Compressed Trie)
- **Definition:** Space-optimized Trie compressing chains of single-child nodes into multi-character edge labels.
- **Complexity & Invariant:** Cuts pointer count from $O(\text{total chars})$ to $O(\text{words})$, powering IP routing tables and memory-tight dictionaries.
- 🔗 *Related Lesson:* [Tries (Prefix & Bitwise Trees)](02-data-structures/09-trie.md)

### Reservoir Sampling
- **Definition:** Single-pass $O(1)$-space (or $O(K)$-space) randomized algorithm selecting uniformly random samples from an unbounded stream of unknown length $N$.
- **Complexity & Invariant:** Keep item $i$ with probability $K / i$ (replacing a uniform slot in `0..K-1`), guaranteeing exact uniform $K / N$ selection probability.
- 🔗 *Related Lesson:* [Complexity Budgets & Python Toolkit](01-foundations/02-complexity-and-python.md)

### Rolling Hash
- **Definition:** Hash function computed over a sliding window where removing the outgoing character and appending the incoming character takes $O(1)$ modular arithmetic.
- **Complexity & Invariant:** Always reduce modulo large primes (ideally two independent primes) to suppress birthday-paradox collisions.
- 🔗 *Related Lesson:* [String Matching & Rolling Hash](03-algorithms/12-string-algorithms.md)

---

## S

### Segment Tree
- **Definition:** Complete binary tree over an array supporting associative range queries (`sum`, `min`, `max`, `gcd`) and point/lazy-range updates.
- **Complexity & Invariant:** $O(N)$ build, $O(\log N)$ query/update, $O(2N)$ iterative or $O(4N)$ recursive space; handles non-invertible operations unlike Fenwick.
- 🔗 *Related Lesson:* [Range Queries](03-algorithms/15-range-queries.md)

### Sentinel / Dummy Node
- **Definition:** Placeholder node prepended (or appended) to a linked list or DLL so head/tail operations execute uniformly with zero `None` special cases.
- **Complexity & Invariant:** Eliminates edge-case head bugs; return `dummy.next` at the end.
- 🔗 *Related Lesson:* [Linked Lists & Pointer Manipulation](02-data-structures/07-linked-list.md)

### Sieve of Eratosthenes
- **Definition:** Iterative prime-finding sieve marking multiples of each prime $p \le \sqrt{N}$ starting from $p^2$.
- **Complexity & Invariant:** $O(N \log \log N)$ time and $O(N)$ space; starting inner loop at `p * p` avoids redundant re-marking of smaller multiples.
- 🔗 *Related Lesson:* [Math & Number Theory](03-algorithms/14-math-and-number-theory.md)

### Sliding Window
- **Definition:** Same-direction two-pointer technique expanding `right` and advancing `left` to maintain a dynamic contiguous invariant.
- **Complexity & Invariant:** Amortized $O(N)$ time; requires monotonicity (fails with negative sums; compute `exactly(K)` via `atMost(K) - atMost(K - 1)`).
- 🔗 *Related Lesson:* [Sliding Window](03-algorithms/03-sliding-window.md)

### Sparse Table
- **Definition:** Static DP table `st[k][i]` precomputing aggregates over power-of-two ranges $[i, i + 2^k - 1]$.
- **Complexity & Invariant:** $O(N \log N)$ build and **$O(1)$** query for idempotent operations (`min`, `max`, `gcd`) on immutable arrays.
- 🔗 *Related Lesson:* [Range Queries](03-algorithms/15-range-queries.md)

### State Compression (Bitmask DP)
- **Definition:** Packing a small boolean subset ($N \le 20$) into an integer bitmask `0..(1 << N) - 1` used directly as a DP index.
- **Complexity & Invariant:** Turns factorial subset/permutation searches (e.g., TSP) into $O(N^2 \cdot 2^N)$ or $O(N \cdot 2^N)$ tabulated transitions.
- 🔗 *Related Lesson:* [Bit Manipulation](03-algorithms/13-bit-manipulation.md)

### Submask Enumeration
- **Definition:** Iterating strictly over all set submasks of a bitmask via `sub = (sub - 1) & mask`.
- **Complexity & Invariant:** Enumerating every submask of every mask in $0..2^N-1$ takes $O(3^N)$ total steps rather than $O(4^N)$ because each bit is `(0,0)`, `(1,0)`, or `(1,1)`.
- 🔗 *Related Lesson:* [Bit Manipulation](03-algorithms/13-bit-manipulation.md)

---

## T

### Tabulation (Bottom-Up DP)
- **Definition:** Iterative DP filling table entries in strict topological dependency order from base cases up to the target state.
- **Complexity & Invariant:** Eliminates recursion-stack overflow and enables 1D/rolling-variable space optimization.
- 🔗 *Related Lesson:* [Recursion to DP — Memoization & Tabulation](03-algorithms/07-recursion-to-dp.md)

### Timsort
- **Definition:** Hybrid adaptive stable sort combining natural run merging with binary insertion sort (Python's built-in `sort()` / `sorted()`).
- **Complexity & Invariant:** $O(N \log N)$ worst-case, $O(N)$ on nearly sorted inputs, and $O(N)$ worst-case temporary buffer space.
- 🔗 *Related Lesson:* [Sorting & QuickSelect](03-algorithms/01-sorting.md)

### Topological Sort
- **Definition:** Linear ordering of DAG vertices such that for every directed edge $u \to v$, vertex $u$ precedes $v$.
- **Complexity & Invariant:** $O(V + E)$ via Kahn's BFS or post-order DFS reversal; exists if and only if the graph is acyclic.
- 🔗 *Related Lesson:* [Graphs — Representations & Core Traversals](02-data-structures/11-graphs.md)

### Tree DP
- **Definition:** Bottom-up post-order DP on rooted trees where each node combines children's state tuples (e.g., `(rob_this, skip_this)`).
- **Complexity & Invariant:** $O(N)$ time, $O(H)$ recursion stack; handles House Robber III, Binary Tree Cameras, and rerooting distances.
- 🔗 *Related Lesson:* [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)

### Trie (Prefix Tree)
- **Definition:** Multi-way tree storing characters on edges and marking complete words on nodes with `is_end`.
- **Complexity & Invariant:** $O(L)$ insert/search/prefix lookup independent of dictionary size $N$.
- 🔗 *Related Lesson:* [Tries (Prefix & Bitwise Trees)](02-data-structures/09-trie.md)

### Two Pointers
- **Definition:** Maintaining two indices (converging `lo`/`hi` or parallel slow/fast) to replace $O(N^2)$ pair scans with an $O(N)$ single pass.
- **Complexity & Invariant:** Every pointer advance requires a discard proof showing skipped pairs cannot beat or satisfy the target.
- 🔗 *Related Lesson:* [Two Pointers](03-algorithms/02-two-pointers.md)

---

## U

### Union by Rank / Size
- **Definition:** DSU heuristic always attaching the shallower (or smaller) tree root underneath the deeper (or larger) tree root.
- **Complexity & Invariant:** Bounds tree height at $O(\log N)$ alone and $O(\alpha(N))$ when combined with Path Compression.
- 🔗 *Related Lesson:* [Union-Find (Disjoint Set Union)](03-algorithms/10-union-find.md)

### Upper / Lower Bound
- **Definition:** Binary search boundary probes returning the first index $\ge x$ (`bisect_left` / lower bound) or first index $> x$ (`bisect_right` / upper bound).
- **Complexity & Invariant:** $O(\log N)$ time; `upper_bound - lower_bound` gives exact multiplicity of `x` in a sorted array.
- 🔗 *Related Lesson:* [Binary Search & Search on Answer](03-algorithms/04-binary-search.md)

---

## Z

### Z-Algorithm
- **Definition:** Linear-time string algorithm computing `Z[i]` = length of the longest substring starting at `i` matching a prefix of `S`, reusing a sliding `[L, R]` Z-box.
- **Complexity & Invariant:** $O(N + M)$ worst-case time on `pat + "$" + text`; clean alternative to KMP for prefix-overlap queries.
- 🔗 *Related Lesson:* [String Matching & Rolling Hash](03-algorithms/12-string-algorithms.md)

### Zero-One BFS (0-1 BFS)
- **Definition:** Shortest-path traversal for graphs whose edge weights are strictly in $\{0, 1\}$, pushing `0`-edges to the deque front and `1`-edges to the back.
- **Complexity & Invariant:** Runs in **$O(V + E)$** time, beating Dijkstra's $O((V + E) \log V)$ factor by preserving deque distance monotonicity.
- 🔗 *Related Lesson:* [Graph Algorithms](03-algorithms/11-graph-algorithms.md)
