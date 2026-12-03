---
module: "03 — Algorithms"
topic: "Graph Algorithms — Shortest Paths, MST & DAGs"
subtopic: "BFS & 0-1 BFS, Dijkstra, Bellman-Ford, Floyd-Warshall, Topological Sort & DAG DP, Kruskal & Prim MST, and T3 Hierholzer & Tarjan"
prerequisites: ["../02-data-structures/11-graphs.md", "10-union-find.md"]
difficulty: "intermediate"
tags: ["algorithms", "graphs", "shortest-path", "dijkstra", "bellman-ford", "floyd-warshall", "mst", "topological-sort", "hierholzer", "tarjan"]
status: "unread"
---
# Graph Algorithms — Shortest Paths, MST & DAGs

```mermaid
flowchart TD
    G["Graph Algorithm Problem"] --> Q1{"What is the goal?"}
    Q1 -->|"Task Ordering / DAG Longest or Shortest Path"| DAG["Kahn Topo Sort + DAG DP O(V + E)"]
    Q1 -->|"Connect All Nodes (Minimum Cost)"| MST{"Sparse vs Dense Graph?"}
    MST -->|"Edge List / Sparse (E ~ V)"| KRU["Kruskal + DSU O(E log E)"]
    MST -->|"Dense (E ~ V^2)"| PRI["Prim + Min-Heap O(E log V) or Array O(V^2)"]
    Q1 -->|"Visit Every Edge Once / Cut-Edges"| ADV["Hierholzer Eulerian O(V + E) / Tarjan Low-Link (T3)"]
    Q1 -->|"Shortest Path"| SP{"Edge Weights?"}
    SP -->|"Unweighted (Unit Cost)"| BFS["BFS / Multi-Source / Bidirectional O(V + E)"]
    SP -->|"Binary Weights {0, 1}"| ZOB["0-1 BFS with Deque O(V + E)"]
    SP -->|"Non-Negative Weights >= 0"| DIJ["Dijkstra + Min-Heap + Stale-Pop O(E log V)"]
    SP -->|"Negative Weights or K-Stop Cap"| BF["Bellman-Ford V-1 Rounds / Snapshot O(V * E)"]
    SP -->|"All Pairs (V <= 400)"| FW["Floyd-Warshall DP O(V^3)"]
```

## 1. The Problem & Intuition

Unweighted BFS solves shortest paths in $O(V + E)$ because hop count and path cost are identical: expanding outward layer by layer guarantees the first arrival is optimal. The moment edges carry **different weights**, fewest hops stops meaning lowest cost—a direct flight costing `10` loses to a two-hop detour costing `1 + 1 = 2`.

Every single-source shortest-path algorithm resolves this by maintaining upper-bound distance estimates `dist[v]` (initialized to $+\infty$, `dist[start] = 0`) and repeatedly applying **edge relaxation**:

$$\text{if } \text{dist}[u] + w(u, v) < \text{dist}[v], \quad \text{update } \text{dist}[v] \leftarrow \text{dist}[u] + w(u, v)$$

What separates BFS, 0-1 BFS, Dijkstra, DAG DP, and Bellman-Ford is purely **the order in which nodes and edges are relaxed**:
- If weights are `{0, 1}`, a double-ended queue keeps frontier monotonicity without paying $O(\log V)$ heap overhead (**0-1 BFS**).
- If all weights are $\ge 0$, popping the globally cheapest unvisited vertex via a min-heap locks its shortest distance forever (**Dijkstra**).
- If the graph is acyclic (**DAG**), a topological sort relaxes every edge in strict dependency order in $O(V + E)$—even with negative weights.
- If negative edges exist *with* cycles, no greedy pop is safe; you must sweep *all* edges up to $V - 1$ times (**Bellman-Ford**), or precompute all pairs with DP (**Floyd-Warshall**).

## 2. First-Principles Mechanics & Algorithm Selection

### Shortest Paths & Connectivity Master Table

| Algorithm | Edge / Graph Constraint | Core Mechanism | Time | Space | Handles Negatives? |
|---|---|---|---|---|---|
| **BFS / Multi-Source / Bidirectional** `⚡ T1` | Unweighted (unit cost) | Queue expands concentric hop shells; bidirectional shrinks $O(b^d) \to O(b^{d/2})$ | $O(V + E)$ | $O(V)$ | N/A |
| **0-1 BFS** `🎯 T2` | Weights strictly in `{0, 1}` | Deque pushes `0`-cost neighbors to front, `1`-cost to back | $O(V + E)$ | $O(V)$ | N/A |
| **Dijkstra (Lazy Deletion)** `⚡ T1` | Non-negative weights ($w \ge 0$) | Min-heap pops `(d, u)`; `if d > dist[u]: continue` drops stale entries | $O(E \log V)$ | $O(V + E)$ | **No** (silently wrong!) |
| **Bellman-Ford** `⚡ T1` / `🎯 T2` | Any edge weights; hop limits | Relax all $E$ edges $V - 1$ times; $V$-th round improvement $\implies$ negative cycle | $O(V \cdot E)$ | $O(V)$ | **Yes** |
| **Floyd-Warshall** `🎯 T2` | All-pairs, $V \le 400$ | DP `dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j])` | $O(V^3)$ | $O(V^2)$ | **Yes** (`dist[i][i] < 0` = neg cycle) |
| **DAG Shortest / Longest Path** `🎯 T2` | Directed Acyclic Graph | Kahn's topological order + single relaxation pass (`min` or `max`) | $O(V + E)$ | $O(V)$ | **Yes** (no cycles) |
| **Kruskal's MST** `⚡ T1` | Undirected, edge list / sparse | Sort edges ascending; DSU `union(u, v)` adds $N - 1$ non-cycle edges | $O(E \log E)$ | $O(V + E)$ | **Yes** |
| **Prim's MST** `🎯 T2` | Undirected, adj list / dense | Min-heap frontier grows tree from arbitrary root ($O(V^2)$ array for dense) | $O(E \log V)$ | $O(V + E)$ | **Yes** |
| **Hierholzer Eulerian Path** `🎯 T2` | Visit every edge exactly once | Post-order DFS exhausts all edges from $u$, appends $u$, reverses route | $O(V + E)$ | $O(V + E)$ | N/A |
| **Tarjan Bridges / SCC** `💤 T3` | Cut-edges or directed SCCs | `disc[u]` discovery time & `low[u]` earliest reachable ancestor | $O(V + E)$ | $O(V)$ | N/A |

### Critical Mechanics Under the Hood

1. **Why Lazy Dijkstra Is $O(E \log V)$ Without Decrease-Key:** Python's `heapq` has no $O(\log V)$ decrease-key operation. Instead, whenever a shorter path to $v$ is found, push `(dist[v], v)` again and guard pops with `if d > dist[u]: continue`. At most $E$ pushes ever occur, so heap height stays $\le \log_2 E \le 2 \log_2 V$, giving $O(E \log V)$ time with zero priority-queue index tracking.
2. **Why Dijkstra Fails Negative Weights:** Dijkstra assumes that once `u` is the minimum-distance node in the heap, no multi-hop detour through another unpopped node `w` (`dist[w] >= dist[u]`) can later lower `dist[u]`. That invariant holds *only* when path costs never decrease as edges are appended ($w \ge 0$). A negative edge `w -> u` makes a longer-so-far path drop below an already-finalized `dist[u]`, producing silently wrong results rather than an error.
3. **Bellman-Ford's Round Invariant & The $K$-Stops Snapshot:** After round $i$ of relaxing all edges from a **snapshot** of round $i - 1$'s distances, `dist[v]` equals the cheapest path using **at most $i$ edges**. On *Cheapest Flights Within K Stops* (`⚡ T1`), at most $K$ stops means at most $K + 1$ edges—so running $K + 1$ rounds on `temp = dist.copy()` blocks chaining 2+ hops inside one iteration. (If computing standard shortest paths without hop bounds, updating `dist` in-place is fine and early-exits as soon as a round makes zero updates.)
4. **Topological Sort & DAG Path DP:** In Kahn's algorithm, an edge `u -> v` means `u` **must precede** `v`. Queue holds nodes with `in_degree == 0`. Cycle detection is automatic: a valid ordering exists iff `len(order) == n`, and uniqueness (`Sequence Reconstruction`) holds iff `len(queue) <= 1` at every pop. Once ordered, both shortest and longest paths in a DAG (including negative edges!) take one linear sweep.
5. **Kruskal vs. Prim for MST:** By the Cut Property, the minimum-weight edge crossing any cut $(S, V \setminus S)$ belongs to some MST. **Kruskal** sorts all edges globally and uses DSU to grow components safely; **Prim** grows a single connected tree $S$ from node `0`, popping the cheapest edge crossing $(S, V \setminus S)$. On dense complete graphs ($E \approx V^2$, like *Min Cost to Connect All Points* with Manhattan distance), heapless $O(V^2)$ Prim beats Kruskal's $O(V^2 \log V)$ edge sort.
6. **`💤 T3` L4+/Hard-Round Tools (Hierholzer & Tarjan):**
   - **Hierholzer's Eulerian Path (`Reconstruct Itinerary`):** A directed graph has an Eulerian path iff at most one vertex has `out - in = +1` (start), at most one has `in - out = +1` (end), and all others have `in == out`. Pre-order DFS dead-ends on branches without returning to close cycles; popping edges lazily and appending `u` in **post-order** (then reversing) splices every sub-cycle cleanly.
   - **Tarjan's Bridges & Articulation Points (`Critical Connections`):** Track discovery timestamp `disc[u]` and `low[u]` (smallest `disc` reachable from $u$'s subtree via at most one back-edge). Undirected edge `(u, v)` is a **bridge** iff `low[v] > disc[u]` (no back-edge from $v$'s subtree climbs to $u$ or higher). With parallel edges, skip the parent **edge ID**, not the parent vertex. For **Strongly Connected Components (SCCs)** in directed graphs, push nodes onto an active stack and pop an SCC whenever `low[u] == disc[u]`.

## 3. Worked Step-by-Step Trace

### Trace A: Lazy Dijkstra + Stale-Pop Guard + Negative-Edge Counterexample

Consider weighted directed graph with `n = 4` (`start = 0`): edges `0->1 (4)`, `0->2 (1)`, `2->1 (2)`, `1->3 (1)`, `2->3 (5)`. Initialize `dist = [0, inf, inf, inf]`, `heap = [(0, 0)]`:

| Pop `(d, u)` | `d > dist[u]`? | Neighbor Relaxations | `dist` After | `heap` After |
|---|---|---|---|---|
| `(0, 0)` | No (`0 == 0`) | `1: 0+4=4 < inf`, `2: 0+1=1 < inf` | `[0, 4, 1, inf]` | `[(1, 2), (4, 1)]` |
| `(1, 2)` | No (`1 == 1`) | `1: 1+2=3 < 4` (push!), `3: 1+5=6 < inf` | `[0, 3, 1, 6]` | `[(3, 1), (4, 1), (6, 3)]` |
| `(3, 1)` | No (`3 == 3`) | `3: 3+1=4 < 6` (push!) | `[0, 3, 1, 4]` | `[(4, 1), (4, 3), (6, 3)]` |
| `(4, 1)` | **Yes (`4 > 3`) — Skip!** | Stale entry discarded in $O(1)$ | `[0, 3, 1, 4]` | `[(4, 3), (6, 3)]` |
| `(4, 3)` | No (`4 == 4`) | No outgoing edges | `[0, 3, 1, 4]` | `[(6, 3)]` |
| `(6, 3)` | **Yes (`6 > 4`) — Skip!** | Stale entry discarded | `[0, 3, 1, 4]` | `[]` |

Notice what happens if we introduce a negative edge on a 3-node graph: `0->1 (2)`, `0->2 (5)`, `2->1 (-10)`. Dijkstra pops `(0, 0)`, then pops `(2, 1)` first (finalizing `dist[1] = 2`), and never re-expands `1` cleanly if nodes are marked visited—missing `0 -> 2 -> 1` with total cost `5 + (-10) = -5`!

### Trace B: Bellman-Ford Snapshot ($K = 1$ Stop = $2$ Edges) vs. In-Place Bug

Input: `n = 4, flights = [[0,1,100], [1,2,100], [1,3,600], [2,3,200]], src = 0, dst = 3, k = 1`.
Initialize `dist = [0, inf, inf, inf]`:
- **Round 1 ($\le 1$ edge):** Snapshot `temp = [0, inf, inf, inf]`. Relaxing `dist[u]` into `temp`: `0->1` sets `temp[1] = 100`. Edges out of `1` and `2` see `dist[1] == inf` in the *old* snapshot, so `dist` becomes `[0, 100, inf, inf]`. *(Without snapshot, `1->2` and `2->3` would immediately chain inside Round 1!)*
- **Round 2 ($\le 2$ edges):** Snapshot `temp = [0, 100, inf, inf]`. `1->2` sets `temp[2] = 200`, `1->3` sets `temp[3] = 700`; `2->3` sees `dist[2] == inf`. Final `dist = [0, 100, 200, 700]` $\implies$ answer **`700`** (`0->1->3`).

### Trace C: Kahn's Topological Sort + Weighted DAG Shortest/Longest Path

Input: `n = 5`, weighted edges `0->1(2), 0->2(4), 1->3(7), 2->3(1), 3->4(3)`. Initial `in_degree = [0, 1, 1, 2, 1]`:
- **Kahn pass:** Queue starts `[0]`. Pop `0` (`order=[0]`) -> decrement `1, 2` -> enqueue `[1, 2]`. Pop `1` (`order=[0,1]`) -> `in_degree[3]` becomes `1`. Pop `2` (`order=[0,1,2]`) -> `in_degree[3]` hits `0`, enqueue `[3]`. Pop `3` -> enqueue `[4]`. Final topological order: `[0, 1, 2, 3, 4]`.
- **Shortest path from `0`:** Initialize `dist = [0, inf, inf, inf, inf]`. Relax in order `[0, 1, 2, 3, 4]`: `dist[1]=2, dist[2]=4`, then `dist[3] = min(2+7, 4+1) = 5`, then `dist[4] = 5+3 = 8`. (Swap `min` for `max` initialized to `-inf` to get **Longest Path in DAG** = `2 + 7 + 3 = 12`!)

## 4. Minimal Code Pattern

```python
import heapq
from collections import defaultdict, deque


def zero_one_bfs(n: int, adj: dict[int, list[tuple[int, int]]], start: int, target: int) -> int:
    dist = [float("inf")] * n
    dist[start] = 0
    dq = deque([start])
    while dq:
        u = dq.popleft()
        if u == target:
            return int(dist[u])
        for v, cost in adj[u]:
            if dist[u] + cost < dist[v]:
                dist[v] = dist[u] + cost
                if cost == 0:
                    dq.appendleft(v)  # 0-cost move stays at front
                else:
                    dq.append(v)      # 1-cost move goes to back
    return -1


def dijkstra(n: int, adj: dict[int, list[tuple[int, int]]], start: int) -> list[float]:
    dist = [float("inf")] * n
    dist[start] = 0.0
    heap: list[tuple[float, int]] = [(0.0, start)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue  # mandatory stale-pop guard
        for v, w in adj[u]:
            if d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(heap, (dist[v], v))
    return dist


def bellman_ford(n: int, edges: list[tuple[int, int, int]], start: int) -> tuple[list[float], bool]:
    dist = [float("inf")] * n
    dist[start] = 0.0
    for _ in range(n - 1):
        changed = False
        for u, v, w in edges:
            if dist[u] != float("inf") and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                changed = True
        if not changed:
            break
    has_neg_cycle = any(
        dist[u] != float("inf") and dist[u] + w < dist[v] for u, v, w in edges
    )
    return dist, has_neg_cycle


def find_cheapest_price(n: int, flights: list[list[int]], src: int, dst: int, k: int) -> int:
    INF = float("inf")
    dist = [INF] * n
    dist[src] = 0
    for _ in range(k + 1):
        snap = dist.copy()  # critical snapshot: restricts to <= i edges
        for u, v, price in flights:
            if dist[u] != INF and dist[u] + price < snap[v]:
                snap[v] = dist[u] + price
        dist = snap
    return -1 if dist[dst] == INF else int(dist[dst])


def floyd_warshall(n: int, edges: list[tuple[int, int, int]]) -> list[list[float]]:
    dist = [[float("inf")] * n for _ in range(n)]
    for i in range(n):
        dist[i][i] = 0.0
    for u, v, w in edges:
        dist[u][v] = min(dist[u][v], float(w))
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if dist[i][k] != float("inf") and dist[k][j] != float("inf"):
                    dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j])
    return dist


def dag_shortest_paths(
    n: int, adj: dict[int, list[tuple[int, int]]], start: int
) -> list[float]:
    in_deg = [0] * n
    for u in range(n):
        for v, _ in adj[u]:
            in_deg[v] += 1
    q = deque(i for i in range(n) if in_deg[i] == 0)
    order: list[int] = []
    while q:
        u = q.popleft()
        order.append(u)
        for v, _ in adj[u]:
            in_deg[v] -= 1
            if in_deg[v] == 0:
                q.append(v)
    if len(order) < n:
        return []  # cycle exists; not a DAG
    dist = [float("inf")] * n
    dist[start] = 0.0
    for u in order:
        if dist[u] != float("inf"):
            for v, w in adj[u]:
                dist[v] = min(dist[v], dist[u] + w)
    return dist


def prim_mst(n: int, adj: dict[int, list[tuple[int, int]]]) -> int:
    heap = [(0, 0)]
    visited: set[int] = set()
    total = 0
    while heap and len(visited) < n:
        cost, u = heapq.heappop(heap)
        if u in visited:
            continue
        visited.add(u)
        total += cost
        for v, w in adj[u]:
            if v not in visited:
                heapq.heappush(heap, (w, v))
    return total if len(visited) == n else -1


def find_itinerary(tickets: list[list[str]]) -> list[str]:
    graph: dict[str, list[str]] = defaultdict(list)
    for src, dst in sorted(tickets, reverse=True):
        graph[src].append(dst)  # smallest lexical destination popped last via .pop()
    route: list[str] = []

    def dfs(u: str) -> None:
        while graph[u]:
            dfs(graph[u].pop())
        route.append(u)  # post-order: append only after exhausting all outgoing edges

    dfs("JFK")
    return route[::-1]


def tarjan_bridges(n: int, connections: list[list[int]]) -> list[list[int]]:
    adj: dict[int, list[tuple[int, int]]] = defaultdict(list)
    for eid, (u, v) in enumerate(connections):
        adj[u].append((v, eid))
        adj[v].append((u, eid))
    disc = [-1] * n
    low = [0] * n
    bridges: list[list[int]] = []
    timer = 0

    def dfs(u: int, parent_eid: int) -> None:
        nonlocal timer
        disc[u] = low[u] = timer
        timer += 1
        for v, eid in adj[u]:
            if eid == parent_eid:
                continue  # skip exact edge used to arrive (handles parallel edges)
            if disc[v] == -1:
                dfs(v, eid)
                low[u] = min(low[u], low[v])
                if low[v] > disc[u]:
                    bridges.append([u, v])
            else:
                low[u] = min(low[u], disc[v])

    for i in range(n):
        if disc[i] == -1:
            dfs(i, -1)
    return bridges
```

Run the interactive shortest-path & MST lab in [`04_graphs_dijkstra_dsu.py`](../labs/04_graphs_dijkstra_dsu.py) and explore full worked solutions in [Graph Algorithms Practice](../04-practice/algorithms/11-graph-algorithms.md) and [Python Shortest Path Templates](../solutions/Coding%20patterns/Graph_Traversal/shortest_path.py).

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Missing Dijkstra stale-pop guard** | Exponential re-expansion / TLE | Old `(d, u)` entries stay in heap after `dist[u]` improves | Always include `if d > dist[u]: continue` right after `heappop` |
| **Dijkstra on negative edges** | Silently wrong shortest paths | Popped node gets undercut later by negative edge | Switch to Bellman-Ford, or DAG DP if graph has no cycles |
| **In-place Bellman-Ford for $K$ stops** | Returns cheaper path exceeding $K$ stops | Relaxing `dist[v]` immediately lets one round chain 2+ hops | Copy `snap = dist.copy()` before each round and write into `snap` |
| **Reversed Kahn edge direction** | Returns backwards dependency order | Building `course -> prereq` instead of `prereq -> course` | Confirm `u -> v` means "`u` must come before `v`" |
| **Floyd-Warshall wrong loop order** | Misses multi-hop shortest paths | Putting `k` inside `(i, j)` instead of outermost loop | `k` (intermediate vertex) MUST be the outermost loop |
| **Disconnected MST silent bug** | Returns partial forest sum instead of `-1` | Failing to verify all $N$ vertices were spanned | Check `edges_used == n - 1` (Kruskal) or `len(visited) == n` (Prim) |
| **Tarjan skipping parent node** | Misses non-bridges on parallel edges | Checking `v == parent` treats a 2nd parallel edge as parent | Skip `eid == parent_eid` (edge index) instead of vertex ID |

**What breaks first in interviews:** On `Cheapest Flights Within K Stops`, candidates instinctively write plain Dijkstra with `dist[node]`—which discards a slightly pricier 1-stop route in favor of a cheaper 2-stop route that runs out of stops before reaching `dst`. Either use Bellman-Ford's $K + 1$ snapshot loop or key Dijkstra's state on `(node, stops_used)`.

## 6. Interview Angles

### Q1 [Easy]: How do you pick between BFS, 0-1 BFS, Dijkstra, and Bellman-Ford in the first 30 seconds of reading a prompt?
- **Answer:** Read the edge weights first. Unweighted edges always use BFS ($O(V + E)$), and binary `{0, 1}` weights upgrade directly to 0-1 BFS with a deque ($O(V + E)$) instead of paying Dijkstra's $O(\log V)$ heap factor. Non-negative arbitrary weights use Dijkstra ($O(E \log V)$), while negative weights (or strict hop caps like $K$ stops) require Bellman-Ford ($O(V \cdot E)$)—unless the graph is a DAG, in which case topological sort + DP solves *any* weight sign in $O(V + E)$.
- **Cross-questions to expect:**
  - *In `Path With Maximum Probability`, probabilities lie in `[0, 1]` and multiply along paths—how do you apply Dijkstra?* -> Either maximize product with a max-heap (`(-prob, node)`) since multiplying by $p \le 1$ is monotonically non-increasing, or transform edge weights to $-\log(p) \ge 0$ and run standard min-sum Dijkstra.
- **Trap:** Using Dijkstra on an unweighted grid or `Word Ladder`—it adds an unnecessary $O(\log V)$ factor and obscures BFS's cleaner multi-source/bidirectional scaling.

### Q2 [Medium]: Why does *Min Cost to Connect All Points* (complete graph of $N$ 2D points) favor Prim's $O(V^2)$ variant over Kruskal's?
- **Answer:** A complete graph of $N$ points has $E = \frac{N(N-1)}{2} = \Theta(V^2)$ edges. Kruskal's must materialize and sort all $E$ edges in $O(V^2 \log V)$ time and $O(V^2)$ memory. Prim's using a flat `min_dist[v]` array (scanning unvisited nodes each step rather than pushing $O(V^2)$ edges onto a heap) finds the MST in $O(V^2)$ time and $O(V)$ memory—strictly faster and cleaner on dense graphs.
- **Cross-questions to expect:**
  - *When does Kruskal beat Prim?* -> On sparse graphs ($E \approx V$) given as an edge list, where sorting $E$ edges and running DSU takes $O(E \log E)$ with tiny memory overhead and handles disconnected components gracefully.
- **Trap:** Using `heapq` Prim without guarding `if u in visited: continue`, or pushing $O(V^2)$ edges into a heap when `V = 1000` blows memory limits.

### Q3 [Hard]: Explain why Hierholzer's algorithm appends vertices in post-order, and why Tarjan's bridge check uses `low[v] > disc[u]` (strictly greater) rather than `>=` (used for articulation points).
- **Answer:** In Hierholzer's algorithm (`Reconstruct Itinerary`), greedily taking edges in pre-order can walk into the sink vertex before exhausting an attached cycle—stranding the traversal. Appending `u` in **post-order** (after `while graph[u]` empties) places the dead-end sink at the front of `route`, then backtracks to splice every remaining cycle right ahead of it; reversing `route` yields the exact valid Eulerian path. In Tarjan's algorithm, `low[v] > disc[u]` asks whether *any* vertex in $v$'s DFS subtree has a back-edge reaching $u$ or an ancestor of $u$. If `low[v] == disc[u]`, subtree $v$ can reach $u$ itself via another edge, so `(u, v)` is part of a cycle and **not** a bridge—even though $u$ might still be an **articulation point** whose removal traps $v$'s subtree (`low[v] >= disc[u]`).
- **Cross-questions to expect:**
  - *How do you detect negative cycles globally in Floyd-Warshall vs. Bellman-Ford?* -> In Floyd-Warshall, any `dist[i][i] < 0` proves a negative cycle passing through $i$; in Bellman-Ford from a single `start`, only negative cycles *reachable from `start`* trigger on the $V$-th round unless you initialize all nodes to `0` (`super-source`).
- **Trap:** Confusing Longest Path in a **general graph** (NP-hard!) with Longest Path in a **DAG** ($O(V + E)$ via topological sort + DP).

### Quick Problem Trigger Table

| Problem | Click Moment | Core Logic & Gotcha |
|---|---|---|
| **Network Delay Time `🎯 T2`** | Max shortest dist from source | Dijkstra from `k`; return `-1` if any `dist == inf` |
| **Cheapest Flights Within K Stops `⚡ T1`** | Min cost with $\le K$ stops | Bellman-Ford `K + 1` rounds on snapshot copy (or state `(node, stops)`) |
| **Min Cost Valid Path in Grid `🎯 T2`** | Follow arrow free (`0`), flip costs `1` | 0-1 BFS with deque (`0` -> `appendleft`, `1` -> `append`) |
| **Swim in Rising Water `🎯 T2`** | Min `max(elevation)` on path | Dijkstra tracking `max(d, grid[nr][nc])` (or BS + BFS / DSU) |
| **Word Ladder / II `⚡ T1`** | Shortest edits in dictionary | Bidirectional BFS (`O(b^(d/2))`); Word Ladder II clears layer-by-layer |
| **Alien Dictionary `⚡ T1`** | Infer char order from sorted words | Edge from first differing char of adjacent words; check invalid `"abc" < "ab"` prefix |
| **Find Eventual Safe States `⚡ T1`** | Nodes never hitting a cycle | Reverse edges + Kahn's topo sort (or 3-color white/gray/black DFS) |
| **Reconstruct Itinerary `🎯 T2`** | Use every flight ticket once | Hierholzer post-order DFS on reverse-sorted neighbors, then reverse |
| **Critical Connections `💤 T3`** | Edges splitting network if cut | Tarjan `low[v] > disc[u]` bridge check |

## 7. Takeaways & Connections

- **Weights dictate the engine:** Unweighted $\to$ BFS, `{0,1}` $\to$ 0-1 BFS deque, $\ge 0$ $\to$ Dijkstra (`if d > dist[u]: continue`), negative / hop-capped $\to$ Bellman-Ford, all-pairs $V \le 400$ $\to$ Floyd-Warshall, acyclic $\to$ Topo Sort + DAG DP.
- **MST boils down to density:** Kruskal + DSU shines on sparse edge lists; unindexed $O(V^2)$ Prim dominates complete graphs.
- **Silent failure warning:** Dijkstra gives wrong answers without errors on negative weights, and in-place Bellman-Ford breaks $K$-stop bounds—always snapshot `dist` per hop round.
- **Next & Practice:** [Core Graph Traversals (BFS / DFS / Grid)](../02-data-structures/11-graphs.md) · [10-union-find.md](10-union-find.md) · [Graph Algorithms Practice](../04-practice/algorithms/11-graph-algorithms.md) · [Graph Traversal Practice](../04-practice/data-structures/11-graph.md) · [Graph Lab (`04_graphs_dijkstra_dsu.py`)](../labs/04_graphs_dijkstra_dsu.py) · [Shortest Path Solutions](../solutions/Coding%20patterns/Graph_Traversal/shortest_path.py)
