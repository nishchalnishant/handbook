"""Lab 04 - Graphs, Topological Sort, Shortest Paths, Union-Find & Kruskal MST.

Core invariants practiced here:
    1. Grid BFS (`num_islands_bfs`, `rotting_oranges_multisource_bfs`):
       mark cells visited *before* pushing onto the queue so the same cell is
       never queued multiple times. For multi-source BFS, seed all sources at t=0.
    2. Kahn's topological sort (`kahn_toposort`): maintain `indegree[v]`. Only
       zero-indegree nodes can go next. If `len(order) < num_nodes`, a cycle
       kept some vertices permanently blocked.
    3. `UnionFind`: path compression flattens `find(x)` chains; union-by-rank
       bounds tree height. Together they yield O(alpha(N)) amortized per op.
    4. Dijkstra (`dijkstra`): non-negative weights guarantee that when a node `u`
       is popped with minimum distance, `dist[u]` is final. Skip stale heap
       duplicates with `if d > dist[u]: continue`.
    5. Bellman-Ford (`bellman_ford`): `V - 1` relaxation passes find shortest
       paths up to `V - 1` edges even with negative weights; a V-th pass that
       still relaxes proves a reachable negative-weight cycle.
    6. 0-1 BFS (`zero_one_bfs`): edge weight 0 pushes to `deque` front, weight 1
       pushes to back — preserving non-decreasing distance order in O(V + E).
    7. Kruskal MST (`kruskal_mst`): sort edges by weight and greedily accept
       those joining distinct DSU components (cut property).

Pairs with: ../02-data-structures/11-graphs.md,
            ../03-algorithms/10-union-find.md,
            ../04-practice/data-structures/11-graph.md,
            ../04-practice/algorithms/11-graph-algorithms.md
"""
from __future__ import annotations

import heapq
import math
from collections import deque
from typing import Mapping, Sequence, Union

AdjInput = Union[
    Sequence[Sequence[tuple[int, int]]],
    Mapping[int, Sequence[tuple[int, int]]],
]


def _neighbors(adj: AdjInput, u: int) -> Sequence[tuple[int, int]]:
    if isinstance(adj, Mapping):
        return adj.get(u, ())
    return adj[u] if 0 <= u < len(adj) else ()


def num_islands_bfs(grid: list[list[str]]) -> int:
    """Count 4-directionally connected components of `'1'` without mutating `grid`.

    Time: O(R * C) | Space: O(R * C).
    """
    if not grid or not grid[0]:
        return 0
    rows, cols = len(grid), len(grid[0])
    visited = [[False] * cols for _ in range(rows)]
    islands = 0

    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != "1" or visited[r][c]:
                continue
            islands += 1
            visited[r][c] = True
            q: deque[tuple[int, int]] = deque([(r, c)])
            while q:
                cr, cc = q.popleft()
                for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nr, nc = cr + dr, cc + dc
                    if (
                        0 <= nr < rows
                        and 0 <= nc < cols
                        and grid[nr][nc] == "1"
                        and not visited[nr][nc]
                    ):
                        visited[nr][nc] = True
                        q.append((nr, nc))
    return islands


def rotting_oranges_multisource_bfs(grid: list[list[int]]) -> int:
    """Minutes until all fresh oranges (`1`) rot from initial rotten (`2`) sources.

    Returns `-1` if any fresh orange cannot be reached. Does not mutate `grid`.
    Time: O(R * C) | Space: O(R * C).
    """
    if not grid or not grid[0]:
        return 0
    rows, cols = len(grid), len(grid[0])
    state = [row[:] for row in grid]
    q: deque[tuple[int, int]] = deque()
    fresh = 0

    for r in range(rows):
        for c in range(cols):
            if state[r][c] == 2:
                q.append((r, c))
            elif state[r][c] == 1:
                fresh += 1

    if fresh == 0:
        return 0

    minutes = 0
    while q and fresh > 0:
        minutes += 1
        for _ in range(len(q)):
            cr, cc = q.popleft()
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nr, nc = cr + dr, cc + dc
                if 0 <= nr < rows and 0 <= nc < cols and state[nr][nc] == 1:
                    state[nr][nc] = 2
                    fresh -= 1
                    q.append((nr, nc))

    return minutes if fresh == 0 else -1


def kahn_toposort(num_nodes: int, edges: list[tuple[int, int]]) -> list[int] | None:
    """Topological ordering of `0..num_nodes-1` for directed edges `(u, v)`, or `None` on cycle.

    Time: O(V + E) | Space: O(V + E).
    """
    if num_nodes < 0:
        raise ValueError("num_nodes must be non-negative")
    adj: list[list[int]] = [[] for _ in range(num_nodes)]
    indegree = [0] * num_nodes
    for u, v in edges:
        if not (0 <= u < num_nodes and 0 <= v < num_nodes):
            raise ValueError(f"edge ({u}, {v}) out of bounds for {num_nodes} nodes")
        adj[u].append(v)
        indegree[v] += 1

    q: deque[int] = deque(i for i in range(num_nodes) if indegree[i] == 0)
    order: list[int] = []
    while q:
        u = q.popleft()
        order.append(u)
        for v in adj[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                q.append(v)

    return order if len(order) == num_nodes else None


class UnionFind:
    """Disjoint Set Union with iterative path compression and union by rank."""

    def __init__(self, n: int) -> None:
        if n < 0:
            raise ValueError("n must be non-negative")
        self.parent = list(range(n))
        self.rank = [0] * n
        self.components = n

    def find(self, x: int) -> int:
        if not (0 <= x < len(self.parent)):
            raise IndexError(f"node {x} out of bounds")
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:
            nxt = self.parent[x]
            self.parent[x] = root
            x = nxt
        return root

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        self.components -= 1
        return True

    def connected(self, a: int, b: int) -> bool:
        return self.find(a) == self.find(b)


def dijkstra(num_nodes: int, adj: AdjInput, source: int) -> list[float]:
    """Single-source shortest paths for non-negative weights via min-heap.

    Stale-entry invariant: a node can be pushed multiple times as better paths
    are found, so on pop we immediately skip `if d > dist[u]: continue`.
    Time: O((V + E) log V) | Space: O(V + E).
    """
    if num_nodes < 0 or not (0 <= source < num_nodes):
        raise ValueError("invalid num_nodes or source")

    dist = [math.inf] * num_nodes
    dist[source] = 0.0
    pq: list[tuple[float, int]] = [(0.0, source)]

    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in _neighbors(adj, u):
            if w < 0:
                raise ValueError("Dijkstra does not support negative edge weights")
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist


def bellman_ford(
    num_nodes: int,
    edges: list[tuple[int, int, int]],
    source: int,
) -> tuple[list[float], bool]:
    """Shortest paths with negative weights; detects negative cycles reachable from `source`.

    Returns `(dist, has_negative_cycle)`.
    Time: O(V * E) | Space: O(V).
    """
    if num_nodes <= 0 or not (0 <= source < num_nodes):
        raise ValueError("invalid num_nodes or source")

    dist = [math.inf] * num_nodes
    dist[source] = 0.0

    for _ in range(num_nodes - 1):
        updated = False
        for u, v, w in edges:
            if dist[u] != math.inf and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                updated = True
        if not updated:
            break

    for u, v, w in edges:
        if dist[u] != math.inf and dist[u] + w < dist[v]:
            return (dist, True)
    return (dist, False)


def zero_one_bfs(num_nodes: int, adj: AdjInput, source: int) -> list[float]:
    """Single-source shortest paths when all edge weights are `0` or `1`.

    Invariant: pushing 0-weight relaxations to the front and 1-weight
    relaxations to the back keeps `dq` sorted non-decreasing by distance.
    Time: O(V + E) | Space: O(V).
    """
    if num_nodes <= 0 or not (0 <= source < num_nodes):
        raise ValueError("invalid num_nodes or source")

    dist = [math.inf] * num_nodes
    dist[source] = 0.0
    dq: deque[int] = deque([source])

    while dq:
        u = dq.popleft()
        for v, w in _neighbors(adj, u):
            if w not in (0, 1):
                raise ValueError(f"0-1 BFS requires weights in {{0, 1}}, got {w}")
            nd = dist[u] + w
            if nd < dist[v]:
                dist[v] = nd
                if w == 0:
                    dq.appendleft(v)
                else:
                    dq.append(v)
    return dist


def kruskal_mst(
    num_nodes: int,
    edges: list[tuple[int, int, int]],
) -> tuple[int, list[tuple[int, int, int]]] | None:
    """Minimum spanning tree for undirected weighted edges `(u, v, w)`.

    Returns `(total_weight, chosen_edges)` or `None` if the graph is disconnected.
    Time: O(E log E) | Space: O(V + E).
    """
    if num_nodes < 0:
        raise ValueError("num_nodes must be non-negative")
    if num_nodes <= 1:
        return (0, [])

    uf = UnionFind(num_nodes)
    chosen: list[tuple[int, int, int]] = []
    total = 0

    for u, v, w in sorted(edges, key=lambda e: e[2]):
        if uf.union(u, v):
            chosen.append((u, v, w))
            total += w
            if len(chosen) == num_nodes - 1:
                break

    return (total, chosen) if len(chosen) == num_nodes - 1 else None


def demo() -> None:
    print("=== Lab 04: Graphs, Dijkstra, Bellman-Ford, 0-1 BFS & Kruskal ===")
    grid = [
        ["1", "1", "0", "0"],
        ["1", "0", "0", "1"],
        ["0", "0", "1", "1"],
    ]
    print(f"num_islands_bfs -> {num_islands_bfs(grid)}")

    oranges = [[2, 1, 1], [1, 1, 0], [0, 1, 1]]
    print(f"rotting_oranges -> {rotting_oranges_multisource_bfs(oranges)} minutes")

    print(f"kahn_toposort(4, [(0,1),(0,2),(1,3),(2,3)]) -> {kahn_toposort(4, [(0,1),(0,2),(1,3),(2,3)])}")
    print(f"kahn_toposort cycle -> {kahn_toposort(3, [(0,1),(1,2),(2,0)])}")

    adj = {
        0: [(1, 4), (2, 1)],
        1: [(3, 1)],
        2: [(1, 2), (3, 5)],
        3: [],
    }
    print(f"dijkstra(from 0) -> {dijkstra(4, adj, 0)}")

    neg_edges = [(0, 1, 4), (0, 2, 5), (1, 2, -2), (2, 3, 3)]
    print(f"bellman_ford(from 0) -> {bellman_ford(4, neg_edges, 0)}")

    adj01 = {0: [(1, 1), (2, 0)], 2: [(1, 0), (3, 1)], 1: [(3, 0)], 3: []}
    print(f"zero_one_bfs(from 0) -> {zero_one_bfs(4, adj01, 0)}")

    mst_edges = [(0, 1, 10), (0, 2, 6), (0, 3, 5), (1, 3, 15), (2, 3, 4)]
    print(f"kruskal_mst -> {kruskal_mst(4, mst_edges)}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Lab 04: Graphs, Shortest Paths & DSU demo.")
    parser.parse_args()
    demo()
