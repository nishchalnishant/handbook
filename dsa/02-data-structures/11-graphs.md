---
module: "02 — Data Structures"
topic: "Graphs — Representations & Core Traversals"
subtopic: "Graph Modeling, Adj List vs Matrix, Implicit Graphs, BFS, Multi-Source BFS, 3-Color DFS Cycle Detection, Topological Sort, Bipartite Check"
prerequisites: ["04-matrix.md", "05-stack.md", "06-queue.md", "08-tree.md"]
difficulty: "intermediate"
tags: ["graphs", "bfs", "multi-source-bfs", "dfs", "cycle-detection", "topological-sort", "bipartite"]
status: "unread"
---
# Graphs — Representations & Core Traversals

```mermaid
flowchart TB
    START["Graph / Connectivity Problem"] --> MODEL["Step 1: Define Node = State, Edge = Transition"]
    MODEL --> REP["Step 2: Adj List (sparse), Matrix (dense V<=1000), or Implicit Grid"]
    REP --> Q{"What is asked?"}

    Q -->|"Shortest unweighted path / min moves"| BFS["BFS (mark visited BEFORE enqueue)"]
    Q -->|"Distance to nearest X / simultaneous spread"| MSBFS["Multi-Source BFS (seed all sources at d=0)"]
    Q -->|"Components / flood fill / directed cycle"| DFS["DFS (3-Color for directed; parent for undirected)"]
    Q -->|"Dependency ordering / DAG cycle check"| TOPO["Topological Sort (Kahn's in-degree or DFS postorder)"]
    Q -->|"2-coloring / no odd cycles"| BIP["Bipartite BFS/DFS (color[v] = 1 - color[u])"]
    Q -->|"Weighted / MST / Bridges / SCC"| ALGO["Cross-link: Graph Algorithms Module"]
```

## 1. The Problem & Intuition

Trees enforce a strict rule: every non-root node has exactly one parent and cycles are forbidden. The moment a problem involves symmetric peer friendships, road networks with loops, multi-prerequisite build pipelines, or state transitions that can return to earlier configurations, trees break down completely.

A **graph** $G = (V, E)$ separates **entities** (vertices $V$) from arbitrary **pairwise relationships** (edges $E$), whether directed or undirected, cyclic or acyclic (DAG). Yet here is the single biggest revelation for interviews: **graph problems are rarely hard because of BFS or DFS—the traversal template is 10 lines. They are hard because the graph is hidden.**

Nodes do not have to be cities or people; nodes are **states**, and you must pick the node definition so that **one unweighted edge equals one unit of whatever cost you are minimizing**:
- *Word Ladder:* node = a word, edge = 1-character substitution.
- *Open the Lock:* node = 4-digit lock state, edge = turning one wheel by $\pm 1$.
- *Bus Routes:* if you want the minimum **number of buses** (not stops!), nodes should be **bus routes** (or track visited routes rather than re-expanding stops), because one bus hop traverses an entire route!
- *Grid with $k$ obstacle eliminations:* node = `(row, col, remaining_k)`, because arriving at `(r, c)` with 2 bombs left is strictly stronger than arriving with 0 bombs left.

Once you model $(V, E)$ and select the representation, every unweighted traversal, cycle check, dependency sort, and 2-coloring problem falls cleanly into mechanical templates. *(For weighted shortest paths like Dijkstra, Bellman-Ford, Floyd-Warshall, 0-1 BFS, Minimum Spanning Trees, Bridges, and Strongly Connected Components, see [Graph Algorithms](../03-algorithms/11-graph-algorithms.md) and [Union-Find](../03-algorithms/10-union-find.md).)*

---

## 2. First-Principles Mechanics & Invariants

### 1. Choosing the Graph Representation

| Representation | Space | Check Edge $(u, v)$ | Iterate Neighbors of $u$ | Best When |
|---|---|---|---|---|
| **Adjacency List** (`dict` / `list[list]`) | $O(V + E)$ | $O(\deg(u))$ | $O(\deg(u))$ | Sparse graphs ($E \ll V^2$) — default in 95% of interviews |
| **Adjacency Matrix** (`V x V`) | $O(V^2)$ | $O(1)$ | $O(V)$ | Dense graphs, $V \le 1000$, $O(1)$ edge queries, Floyd-Warshall |
| **Edge List** (`[(u, v, ...)]`) | $O(E)$ | $O(E)$ | $O(E)$ | Input format, Union-Find, Bellman-Ford, Kruskal's MST |
| **Implicit Graph** (`get_neighbors`) | $O(1)$ extra | $O(1)$ | $O(1)$ (4 or 8 dirs) | 2D grids, word edits, state-puzzle transitions |

In an undirected graph, every edge $(u, v)$ appears in both `adj[u]` and `adj[v]`. When deep-copying an arbitrary graph with cycles (*Clone Graph*), map `old -> clone` and insert the clone **before** recursing into neighbors so back-edges resolve in $O(1)$ instead of spinning infinitely.

### 2. BFS Shortest Path, Multi-Source BFS & Bidirectional BFS
Because a FIFO `deque` processes all vertices at distance $d$ before dequeuing any vertex at distance $d + 1$, **the first time BFS discovers a vertex in an unweighted graph is guaranteed to be via a shortest path**.

- **Visited-before-enqueue invariant:** Mark `u` visited (or set `dist[v] = dist[u] + 1`) **immediately when pushing `v` into the queue**, *never* when popping `u`. Marking on pop allows multiple paths at depth $d$ to enqueue the same node $v$ repeatedly, exploding queue size and runtime to $O(V^2)$ on dense grids!
- **Multi-Source BFS:** When asked *"distance from every cell to the nearest exit / 0 / rotten orange"*, never run $S$ separate BFS passes ($O(S(V+E))$). Seed the initial queue with **all sources at `dist = 0` simultaneously**. All wavefronts advance in lockstep in one $O(V + E)$ pass. Reverse-BFS (*Pacific Atlantic Water Flow*, *Surrounded Regions*) applies the same trick by starting from boundaries inward instead of running DFS from every interior cell.
- **Bidirectional BFS:** When both a single `start` and `target` are known (*Word Ladder*), expanding from `start` and `target` simultaneously—always stepping the **smaller frontier**—slashes visited states from $O(b^d)$ down to $O(b^{d/2})$.

### 3. DFS Traversal & Cycle Detection (Directed 3-Color vs Undirected)
DFS explores a branch as deep as possible before backtracking ($O(V + E)$). Always remember: on a large $200 \times 200 = 40{,}000$-cell grid, recursive DFS overflows Python's 1000-frame call stack—switch to an explicit stack (`iterative DFS`) or state the `sys.setrecursionlimit` trade-off.

Cycle detection differs fundamentally between undirected and directed graphs:
- **Undirected graph:** Any edge to an already-visited neighbor `v` *other than the immediate `parent`* we arrived from indicates a cycle. (Dynamic edge streams can also use [Union-Find](../03-algorithms/10-union-find.md).)
- **Directed graph (3-Color DFS):** A single `visited` boolean **breaks** on directed graphs! In a diamond DAG (`0 -> 1`, `0 -> 2`, `1 -> 3`, `2 -> 3`), branch `0 -> 2 -> 3` sees `3` already visited even though there is **no cycle**. To distinguish a true **back-edge** from a harmless **cross/forward-edge**, maintain **three states**:
  - `0 = WHITE` (unvisited)
  - `1 = GRAY` (currently active on the recursion call stack)
  - `2 = BLACK` (fully explored—all descendants finished with no cycle)
  A cycle exists **if and only if** DFS encounters an edge pointing to a **GRAY** node! (This also directly solves *Find Eventual Safe States*.)

### 4. Topological Sort (Kahn's BFS vs DFS Post-Order)
A **topological ordering** (every directed edge $u \to v$ places $u$ before $v$) exists **if and only if** the graph is a **DAG**. Always confirm edge orientation first: for *"course `b` requires prerequisite `a`"*, the edge is **`a -> b`**, never `b -> a`!

1. **Kahn's Algorithm (BFS In-Degree):** Compute `in_degree[v]` for all nodes, enqueue every node with `in_degree == 0`, pop `u` into `order`, decrement `in_degree[v]` for neighbors, and enqueue any reaching `0`.
   - **Cycle detection:** Nodes trapped in or downstream of a directed cycle never drop to `in_degree == 0`, so `len(order) < n` $\iff$ a cycle exists!
   - **Uniqueness (*Sequence Reconstruction*):** The topological order is unique iff `len(queue) <= 1` at every single step.
   - **DAG DP hook:** Processing nodes in topological order guarantees all predecessors are finalized before computing `dp[v]` (*Longest Path in a DAG*, *Parallel Courses*).
2. **DFS Post-Order:** Append `u` to `order` *after* all outgoing neighbors finish, then reverse `order[::-1]`. Must pair with 3-color `GRAY` cycle detection, because naive post-order DFS does not halt on cycles cleanly.

### 5. Bipartite Check (2-Coloring)
A graph is **bipartite** (vertices partition into two sets $A, B$ with every edge crossing between $A$ and $B$) **if and only if it contains no odd-length cycle**. Assign `color[start] = 0` and traverse via BFS or DFS assigning `color[v] = 1 - color[u]`; if a neighbor already has `color[v] == color[u]`, return `False`. Because graphs may be disconnected, loop over **all $0 \dots n-1$** uncolored nodes!

### Algorithm Selection & Cross-Link Handoff

| Problem Signal | Tool | Complexity | Where Covered |
|---|---|---|---|
| Unweighted shortest path / minimum hops | BFS / Multi-Source BFS | $O(V + E)$ | **This Lesson (§2–§4)** |
| Directed dependency order / cycle check | Kahn's Topo Sort / 3-Color DFS | $O(V + E)$ | **This Lesson (§2–§4)** |
| 2-group conflict check (*Is Graph Bipartite?*) | 2-Color BFS/DFS | $O(V + E)$ | **This Lesson (§2–§4)** |
| Weighted shortest path ($\ge 0$ or negative) / 0-1 BFS | Dijkstra / Bellman-Ford / 0-1 Deque | $O(E \log V)$ / $O(VE)$ / $O(V+E)$ | [Graph Algorithms](../03-algorithms/11-graph-algorithms.md) |
| Minimum Spanning Tree / Bridges / SCC / Eulerian | Kruskal / Prim / Tarjan / Hierholzer | $O(E \log E)$ / $O(V+E)$ | [Graph Algorithms](../03-algorithms/11-graph-algorithms.md) |
| Dynamic undirected connectivity / account merge | Union-Find (DSU) | $O(\alpha(N))$ per op | [Union-Find](../03-algorithms/10-union-find.md) |

---

## 3. Worked Step-by-Step Trace

### Part A: Kahn's Topological Sort (`n = 5`, edges `0->1, 0->2, 1->3, 2->3, 3->4`)
Initial `in_degree = [0, 1, 1, 2, 1]`. Seed `queue = deque([0])`.

| Pop `u` | Neighbors Decremented | Newly 0 Enqueued | `queue` After | `in_degree` After | `order` |
|---|---|---|---|---|---|
| `—` | `—` | `0` | `[0]` | `[0, 1, 1, 2, 1]` | `[]` |
| `0` | `1, 2` | `1, 2` | `[1, 2]` | `[0, 0, 0, 2, 1]` | `[0]` |
| `1` | `3` (`2 -> 1`) | none | `[2]` | `[0, 0, 0, 1, 1]` | `[0, 1]` |
| `2` | `3` (`1 -> 0`) | `3` | `[3]` | `[0, 0, 0, 0, 1]` | `[0, 1, 2]` |
| `3` | `4` (`1 -> 0`) | `4` | `[4]` | `[0, 0, 0, 0, 0]` | `[0, 1, 2, 3]` |
| `4` | none | none | `[]` | `[0, 0, 0, 0, 0]` | `[0, 1, 2, 3, 4]` |

`len(order) == 5 == n` $\implies$ valid DAG order `[0, 1, 2, 3, 4]`. *(Notice `queue` held `[1, 2]` after popping `0`, proving the ordering is NOT unique since `[0, 2, 1, 3, 4]` is also valid.)* If we add edge `4 -> 1`, `in_degree[1]` starts at `2`, drops only to `1` when `0` finishes, and the queue empties at `order = [0, 2]` (`len < 5` $\implies$ **cycle detected!**).

### Part B: 3-Color DFS — Why Diamond DAG Passes While Cycle Fails
Compare **Diamond DAG** (`0->1, 0->2, 1->3, 2->3`) vs **Cycle** (add `3->0`):
1. Start `dfs(0)`: `color[0] = GRAY`. Visit `1`: `color[1] = GRAY`. Visit `3`: `color[3] = GRAY`. `3` has no edges in DAG $\to$ `color[3] = BLACK`, `color[1] = BLACK`.
2. Back at `0`, visit `2`: `color[2] = GRAY`. Edge `2 -> 3` sees `color[3] == BLACK` (already completely safe) $\to$ **NOT a cycle**! `color[2] = BLACK`, `color[0] = BLACK`.
3. Now add `3 -> 0`: when `3` inspects neighbor `0`, `color[0] == GRAY` (still active on call stack!) $\to$ **cycle detected immediately!**

### Part C: Multi-Source BFS (`Rotting Oranges` 3x3 Grid)
Grid (`2 = rotten`, `1 = fresh`, `0 = empty`):
Row 0: `[2, 1, 1]` · Row 1: `[1, 1, 0]` · Row 2: `[0, 1, 2]`
- **`t = 0`:** Seed queue with BOTH rotten cells `[(0,0), (2,2)]`; `fresh = 5`.
- **`t = 1` (level 1):** `(0,0)` rots `(0,1)` and `(1,0)`; `(2,2)` rots `(2,1)`. `fresh = 2`, queue `[(0,1), (1,0), (2,1)]`.
- **`t = 2` (level 2):** `(0,1)` rots `(0,2)` and `(1,1)`. `fresh = 0` $\implies$ return **`2` minutes**!

---

## 4. Minimal Code Pattern

```python
from collections import defaultdict, deque

DIRS_4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def build_adj(n: int, edges: list[tuple[int, int]], directed: bool = False) -> list[list[int]]:
    adj: list[list[int]] = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        if not directed:
            adj[v].append(u)
    return adj


def bfs_shortest_path(adj: list[list[int]], start: int, target: int) -> int:
    if start == target:
        return 0
    dist = {start: 0}
    q = deque([start])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in dist:          # Mark BEFORE enqueue
                if v == target:
                    return dist[u] + 1
                dist[v] = dist[u] + 1
                q.append(v)
    return -1


def multi_source_bfs(rows: int, cols: int, sources: list[tuple[int, int]]) -> list[list[int]]:
    dist = [[-1] * cols for _ in range(rows)]
    q: deque[tuple[int, int]] = deque()
    for r, c in sources:
        dist[r][c] = 0
        q.append((r, c))
    while q:
        r, c = q.popleft()
        for dr, dc in DIRS_4:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and dist[nr][nc] == -1:
                dist[nr][nc] = dist[r][c] + 1
                q.append((nr, nc))
    return dist


def dfs_iterative_components(n: int, adj: list[list[int]]) -> int:
    visited = [False] * n
    components = 0
    for start in range(n):
        if visited[start]:
            continue
        components += 1
        visited[start] = True
        stack = [start]
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if not visited[v]:
                    visited[v] = True
                    stack.append(v)
    return components


def has_cycle_directed(n: int, adj: list[list[int]]) -> bool:
    WHITE, GRAY, BLACK = 0, 1, 2
    color = [WHITE] * n

    def dfs(u: int) -> bool:
        color[u] = GRAY
        for v in adj[u]:
            if color[v] == GRAY:
                return True
            if color[v] == WHITE and dfs(v):
                return True
        color[u] = BLACK
        return False

    return any(color[i] == WHITE and dfs(i) for i in range(n))


def topological_sort_kahn(n: int, edges: list[tuple[int, int]]) -> list[int]:
    adj: list[list[int]] = [[] for _ in range(n)]
    in_degree = [0] * n
    for u, v in edges:  # u must precede v
        adj[u].append(v)
        in_degree[v] += 1
    q = deque(i for i in range(n) if in_degree[i] == 0)
    order: list[int] = []
    while q:
        u = q.popleft()
        order.append(u)
        for v in adj[u]:
            in_degree[v] -= 1
            if in_degree[v] == 0:
                q.append(v)
    return order if len(order) == n else []


def is_bipartite(n: int, adj: list[list[int]]) -> bool:
    color = [-1] * n
    for start in range(n):
        if color[start] != -1:
            continue
        color[start] = 0
        q = deque([start])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if color[v] == -1:
                    color[v] = 1 - color[u]
                    q.append(v)
                elif color[v] == color[u]:
                    return False
    return True
```

For full problem walkthroughs and runnable weighted/DSU labs, see [Graph Practice](../04-practice/data-structures/11-graph.md), [Graph Algorithms](../03-algorithms/11-graph-algorithms.md), and [Lab 04: Graphs, Dijkstra & DSU](../labs/04_graphs_dijkstra_dsu.py).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Marking visited on BFS dequeue** | Memory Limit / TLE on dense grids | Multiple parents push the same cell before it pops | Set `visited.add(v)` / `dist[v]` **before** `q.append(v)` |
| **2-state DFS for directed cycles** | False cycle on diamond DAG (`A->B, A->C, B->D, C->D`) | Treated finished node `D` identically to active ancestor | Track 3 states (`WHITE=0, GRAY=1, BLACK=2`); cycle iff hitting `GRAY` |
| **Reversed prerequisite edge** | Topo sort outputs dependents before prerequisites | Added `course -> prereq` instead of `prereq -> course` | State aloud: *"u -> v means u must happen before v"* |
| **Ignoring disconnected components** | Misses cycles, bipartite conflicts, or components | Ran BFS/DFS starting only from node `0` | Always wrap traversals in `for i in range(n):` |
| **Recursive DFS on huge grid** | Python `RecursionError` on $200 \times 200$ board | Depth reaches $40{,}000 > 1000$ frame limit | Use iterative DFS (`stack`) or BFS |
| **BFS on non-uniform edge costs** | Wrong shortest cost when some moves are free ($0$) or weighted | Unweighted queue assumes every edge costs `1` | Use `0-1 BFS` (deque) or Dijkstra (`heapq`); see [Graph Algorithms](../03-algorithms/11-graph-algorithms.md) |
| **Flood Fill same-color loop** | Infinite loop mutating grid in-place | `newColor == grid[sr][sc]` never changes cell marker | Short-circuit `if old == new: return grid` upfront |

**What breaks first in interviews:** In *Alien Dictionary*, failing two subtle cases: (1) an invalid prefix order like `["abc", "ab"]` (longer word before its strict prefix must return `""` immediately!), and (2) disconnected characters with zero edges (all distinct characters present across all words must enter the graph/in-degree table, not just the two characters at a mismatch!).

---

## 6. Interview Angles

### Q1 (Easy): When do you choose BFS over DFS on an unweighted graph, and why must `visited` be marked before enqueueing?
**Answer:** Choose **BFS** whenever you need the **minimum number of hops / shortest unweighted path** or simultaneous multi-source spreading, because its FIFO queue explores nodes in strictly non-decreasing distance layers. Choose **DFS** (or Union-Find) when exploring complete paths, backtracking, or checking directed cycles via recursion stack colors—both run in $O(V + E)$ time. Marking `visited` on *enqueue* rather than *dequeue* guarantees each node enters the queue at most once; marking on dequeue allows multiple neighbors at depth $d$ to enqueue the same depth-$(d+1)$ node repeatedly, causing massive duplicate work and TLE on grids.

**Cross-questions to expect:**
- *What if a graph is disconnected when running Bipartite Check or Connected Components?* -> Wrap the BFS/DFS in a loop over all vertices `0..n-1` skipping already-visited nodes.
- *Why can `Clone Graph` loop forever on cycles if you recurse before caching?* -> You must insert `clones[node] = Node(node.val)` into the map *before* iterating `node.neighbors` so back-edges find the existing clone immediately.

**Trap:** Using BFS on a graph where some transitions are free (weight `0`) and others cost `1`—first reach is no longer guaranteed cheapest! Switch to `0-1 BFS` or Dijkstra.

### Q2 (Medium): Explain Kahn's Topological Sort vs 3-Color DFS, and show why a standard `visited` set breaks on directed cycle detection.
**Answer:** In an undirected graph, any visited neighbor other than `parent` proves a cycle. In a **directed** graph (`0->1, 0->2, 1->3, 2->3`), `3` is visited via `0->1->3` and seen again via `0->2->3`, yet there is no cycle—only a cross/forward path in a diamond DAG. Thus DFS needs **3 colors** (`WHITE` unvisited, `GRAY` on current active path, `BLACK` completely finished) and flags a cycle only when encountering a `GRAY` node. **Kahn's Algorithm** achieves the same $O(V+E)$ check iteratively by tracking `in_degree`: only acyclic nodes eventually reach `in_degree == 0`, so `len(order) < n` detects cycles cleanly, and checking `len(queue) <= 1` at every step tests whether the topological ordering is unique.

**Cross-questions to expect:**
- *How do you solve "Find Eventual Safe States" (nodes from which all paths terminate rather than entering a cycle)?* -> Either run 3-color DFS (any node that finishes `BLACK` without hitting `GRAY` is safe), or reverse all edges and run Kahn's algorithm from terminal nodes (`out_degree == 0`).
- *Why doesn't topological sort require `visited` when computing Longest Increasing Path in a Matrix?* -> Strict inequality (`grid[nr][nc] > grid[r][c]`) makes the implicit grid a **DAG**, so cycles are impossible and top-down memoized DFS computes exact DP values in $O(RC)$.

**Trap:** Flipping prerequisite edges backward (`course -> prereq`), or forgetting `in_degree` entries for isolated vertices with zero edges.

### Q3 (Hard): Why is node modeling the hardest step in problems like Bus Routes, Word Ladder, and Grid With Obstacles Elimination, and how does Bidirectional BFS cut Word Ladder latency?
**Answer:** BFS minimizes the **number of edges** traversed. If you model *Bus Routes* with bus **stops** as nodes, one edge moves one stop—not one bus—so BFS finds fewest stops instead of fewest buses! Modeling **routes** as nodes (or deduplicating *visited routes* while expanding stops) aligns edge count with bus transfers. Similarly, in *Shortest Path in a Grid with Obstacles Elimination*, reaching `(r, c)` with `k=2` remaining eliminations vs `k=0` yields completely different future reachability, so the graph node must be the augmented state `(r, c, rem_k)`. In *Word Ladder*, expanding BFS from one end explores $O(b^d)$ words for branching factor $b$ and depth $d$; **Bidirectional BFS** expands from both `beginWord` and `endWord`—always stepping the smaller frontier set—shrinking explored nodes to $O(b^{d/2})$ while still guaranteeing the shortest path.

**Cross-questions to expect:**
- *How do you construct `Word Ladder II` (all shortest transformation sequences) without blowing up memory?* -> Never copy partial paths inside the BFS queue; instead record a `parents[word]` DAG during level-synchronized BFS (marking level words visited only *after* the entire layer finishes!), then backtrack from `endWord` to `beginWord`.
- *When do you switch away from BFS/DFS to Dijkstra, Bellman-Ford, or Union-Find?* -> Switch to **Dijkstra** for non-negative edge weights, **Bellman-Ford** for negative edges or bounded $\le K$ stops, **0-1 BFS** for $\{0, 1\}$ weights, and **Union-Find** for incremental edge additions/cycle checks in undirected graphs.

**Trap:** Marking a word visited *inside* the level loop of *Word Ladder II* prunes alternate equal-length parent edges to the same word, missing valid shortest sequences! Always batch-remove a layer's newly discovered words after finishing that depth.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Model the graph **first**: choose node states so one unweighted edge equals one unit of the target objective.
  - Default to an **Adjacency List** ($O(V+E)$) or **implicit neighbor generator** on grids; reserve Adjacency Matrices for dense $V \le 1000$ checks.
  - Enforce the three mechanical disciplines: mark `visited` **before enqueue** in BFS, loop over **all components**, and use **3-color DFS (`GRAY`)** or **Kahn's (`len(order) < n`)** for directed cycles.
- **Next & Related Topics:**
  - Weighted shortest paths (Dijkstra, Bellman-Ford, Floyd-Warshall, 0-1 BFS), MST & Bridges: [Graph Algorithms](../03-algorithms/11-graph-algorithms.md)
  - Dynamic undirected connectivity & Kruskal's DSU: [Union-Find (DSU)](../03-algorithms/10-union-find.md)
  - Implicit grid traversals & directions: [Matrix & Grid Traversal](04-matrix.md)
  - Practice problems & runnable lab: [Graph Practice](../04-practice/data-structures/11-graph.md) · [Lab 04: Graphs, Dijkstra & DSU](../labs/04_graphs_dijkstra_dsu.py)
