---
module: "03 — Algorithms"
topic: "Union-Find (Disjoint Set Union)"
subtopic: "Path Compression, Union by Rank & Size, Undirected Cycle Detection, Kruskal's MST, Weighted DSU, and Rollback / Offline Reverse-Time Connectivity"
prerequisites: ["../02-data-structures/11-graphs.md"]
difficulty: "intermediate"
tags: ["algorithms", "union-find", "dsu", "kruskal", "mst", "dynamic-connectivity"]
status: "unread"
---
# Union-Find (Disjoint Set Union)

```mermaid
flowchart TD
    Q["Dynamic Grouping / Connectivity Problem"] --> DIR{"Directed Edges or Deletions?"}
    DIR -->|"Directed Graph"| TOPO["Use Kahn Topo Sort / Tarjan SCC"]
    DIR -->|"Online Edge Deletions"| LCT["Link-Cut / Euler Tour Tree (T3)"]
    DIR -->|"Offline Edge Deletions"| REV["Reverse-Time Replay (Deletions -> Unions)"]
    DIR -->|"Undirected Edge Additions / Ratios"| DSU{"Need Component Ratios or Undo?"}
    DSU -->|"Standard Merge & Same-Set Query"| OPT["DSU (Path Compression + Rank/Size) O(alpha(N))"]
    DSU -->|"Variable Ratios (a/b = k)"| WDSU["Weighted DSU (Accumulate Product on Find)"]
    DSU -->|"Rollback / Time Travel"| RB["Rollback DSU (Rank Only, No Compression)"]
```

## 1. The Problem & Intuition

Suppose a network receives edges one by one and repeatedly asks *"Are nodes $u$ and $v$ connected?"* or *"How many isolated clusters remain?"* Running BFS or DFS from scratch answers each query in $O(V + E)$, turning $Q$ interleaved updates and queries into $O(Q(V + E))$—far too slow when $V, Q \le 10^5$. Conversely, a one-shot DFS works fine if all edges are known upfront and nothing ever changes.

**Disjoint Set Union (DSU)** solves dynamic connectivity in practically $O(1)$ per operation by representing each connected component as a rooted tree whose root ID acts as the canonical component representative (`parent[root] == root`). Instead of scanning edges during a query, `find(x)` climbs parent pointers to the root; `connected(x, y)` simply checks `find(x) == find(y)`; and `union(x, y)` attaches one component's root directly beneath the other's. Think of friend circles where everyone points to their group leader: merging two circles only requires linking one leader to the other, leaving every member's identity intact.

Where DSU breaks is equally clear: it models **undirected equivalence classes** only. It cannot answer *"what is the shortest path between $u$ and $v$?"*, it fails on **directed reachability** (where `u -> v` does not imply `v -> u`), and standard DSU cannot **delete** an edge without either replaying deletions backward in time or dropping path compression in favor of an undo stack.

## 2. First-Principles Mechanics & Complexity

Left unoptimized, repeated `parent[rx] = ry` merges can produce a degenerate linked list of height $N$, pushing `find(x)` back to $O(N)$ per query and $O(N^2)$ overall. Two simple invariants eliminate this collapse:

1. **Union by Rank (or Size) — Bounding Tree Height to $O(\log N)$:**
   Attach the shallower (or smaller) root under the deeper (or larger) root. Why does this bound height? By induction, a tree of rank $r$ must contain at least $2^r$ nodes, because `rank` increases by 1 *only* when two trees of equal rank $r - 1$ merge ($2^{r-1} + 2^{r-1} = 2^r$). Therefore, for $N$ nodes, no tree ever exceeds depth $\lfloor \log_2 N \rfloor$. *(Crucial detail: never decrement or mutate `rank` during path compression—`rank` acts as an upper bound on depth, not exact height.)*
2. **Path Compression — Flattening Trees on Read:**
   During `find(x)`, once the root `r` is discovered, rewire every node along the traversed path directly to `r` (`self.parent[x] = self.find(self.parent[x])`), or use iterative path halving (`parent[x] = parent[parent[x]]`). Future lookups on any node along that chain jump straight to the root in $O(1)$.

Combining **both** optimizations yields an amortized time complexity of **$O(\alpha(N))$** per `find` and `union`, where $\alpha(N)$ is the **inverse Ackermann function**—growing so absurdly slowly that $\alpha(N) \le 4$ for every $N$ up to the number of atoms in the observable universe.

### DSU Variants & Alternatives

- **Cycle Detection & Kruskal's MST (`⚡ T1`):** Before adding an undirected edge `(u, v)`, check `find(u) == find(v)`. If equal, `u` and `v` already share a path, so `(u, v)` closes a cycle (`union` returns `False`). Sorting edges by weight and applying this check builds a Minimum Spanning Tree in $O(E \log E)$ time, stopping early once $N - 1$ edges are accepted.
- **Weighted / Ratio DSU (`Evaluate Division`, `⚡ T1`):** Store `weight[x] = value(x) / value(parent[x])` alongside `parent[x]`. During path compression, multiply weights upward (`parent[x], weight[x] = root, weight[x] * root_w`); when uniting `x / y = ratio`, set `parent[rx] = ry` and `weight[rx] = ratio * wy / wx` so `wx / wy` recovers `x / y` in $O(\alpha(N))$.
- **Offline Reverse-Time Deletion Replay (`🎯 T2`) & Rollback DSU (`💤 T3`):** Standard DSU breaks on edge deletions because path compression overwrites the intermediate parent edges you would need to split a component back apart.
  - When all deletions are known upfront (**offline**—like *Bricks Falling When Hit* or edge-removal component counting), **reverse time**: build the final surviving graph with *all* deleted edges removed, then walk the deletion list in reverse, turning every deletion into a DSU **union**!
  - When you must genuinely undo recent merges during backtracking or divide-and-conquer over time (**Rollback DSU**), disable path compression and keep union by rank alone ($O(\log N)$ per op), pushing `(ry, old_parent, rx, old_rank)` onto a history stack to restore in $O(1)$.
- **Production & Distributed Scale:** At billion-node graph scale (Spark GraphX, Ligra), **Shiloach-Vishkin** runs parallel DSU in $O(\log N)$ synchronous rounds using atomic compare-and-swap on parent pointers, while online dynamic deletions require **Euler Tour Trees** or **Link-Cut Trees** ($O(\log N)$ amortized).

| Structure / Approach | Add Edge (`union`) | Query (`same set?`) | Delete Edge / Undo | Best Use Case |
|---|---|---|---|---|
| **DSU (Compression + Rank)** | $O(\alpha(N)) \approx O(1)$ | $O(\alpha(N)) \approx O(1)$ | Unsupported (offline reverse only) | Dynamic connectivity, Kruskal MST, Accounts Merge |
| **Rollback DSU (Rank Only)** | $O(\log N)$ | $O(\log N)$ | $O(1)$ per rollback step | Segment-tree-over-time / undoable merges (`💤 T3`) |
| **BFS / DFS Traversal** | $O(1)$ adj append | $O(V + E)$ per query | $O(1)$ adj removal | One-shot static component count or path reconstruction |
| **Link-Cut / Euler Tour Tree** | $O(\log N)$ | $O(\log N)$ | $O(\log N)$ online | Fully dynamic trees/graphs with online cuts (`💤 T3`) |

## 3. Worked Step-by-Step Trace

### Trace A: Path Compression on a Worst-Case Chain (`find(4)`)

Suppose naive merges created the chain `4 -> 3 -> 2 -> 1 -> 0` (`parent = [0, 0, 1, 2, 3]`). Watch a single `find(4)` call descend to root `0` and flatten every intermediate pointer on the unwinding pass:

| Step | Call Stack / Action | `parent` Array After Step |
|---|---|---|
| `0` | Initial chain (`4 -> 3 -> 2 -> 1 -> 0`) | `[0, 0, 1, 2, 3]` |
| `1` | Descend `find(4) -> find(3) -> find(2) -> find(1) -> find(0)` (`parent[0] == 0`) | `[0, 0, 1, 2, 3]` |
| `2` | Unwind `find(1)`: `parent[1] = 0` | `[0, 0, 1, 2, 3]` |
| `3` | Unwind `find(2)`: `parent[2] = 0` | `[0, 0, 0, 2, 3]` |
| `4` | Unwind `find(3)`: `parent[3] = 0` | `[0, 0, 0, 0, 3]` |
| `5` | Unwind `find(4)`: `parent[4] = 0` | `[0, 0, 0, 0, 0]` |

```mermaid
flowchart LR
    subgraph B["Before find(4)"]
        direction BT
        n4["4"] --> n3["3"] --> n2["2"] --> n1["1"] --> n0(("0"))
    end
    subgraph A["After find(4)"]
        direction BT
        m1["1"] --> m0(("0"))
        m2["2"] --> m0
        m3["3"] --> m0
        m4["4"] --> m0
    end
    B -->|"Path Compression"| A
```

Every node touched (`1, 2, 3, 4`) now points directly to `0`, reducing all future `find` calls on those nodes to $O(1)$.

### Trace B: Offline Reverse-Time Deletion Replay

Consider `n = 4` nodes with initial edges `[(0, 1), (1, 2), (2, 3)]`, and sequential deletion queries: `delete edge 1 (1, 2)`, then `delete edge 0 (0, 1)`. We want the component count *after* each deletion:

1. **Final state (apply all deletions upfront):** Only edge `2: (2, 3)` survives. Union `(2, 3)` $\implies$ `components = 3` (`{0}, {1}, {2, 3}`).
2. **Replay `delete (0, 1)` backward:** Record current `components = 3` (state *after* deleting `(0, 1)`), then add `(0, 1)` $\implies$ `components` drops to `2` (`{0, 1}, {2, 3}`).
3. **Replay `delete (1, 2)` backward:** Record current `components = 2` (state *after* deleting `(1, 2)`), then add `(1, 2)` $\implies$ `components` drops to `1` (`{0, 1, 2, 3}`).
4. **Reverse recorded answers:** Chronological component counts after each deletion are `[2, 3]`, computed in $O((E + Q)\alpha(N))$ with standard path-compressed DSU!

## 4. Minimal Code Pattern

```python
class DSU:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.rank = [0] * n
        self.size = [1] * n
        self.components = n

    def find(self, x: int) -> int:
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])  # path compression
        return self.parent[x]

    def find_iterative(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]  # path halving
            x = self.parent[x]
        return x

    def union(self, x: int, y: int) -> bool:
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return False  # already connected — undirected cycle detected
        if self.rank[rx] < self.rank[ry]:
            rx, ry = ry, rx
        self.parent[ry] = rx
        self.size[rx] += self.size[ry]
        if self.rank[rx] == self.rank[ry]:
            self.rank[rx] += 1
        self.components -= 1
        return True

    def connected(self, x: int, y: int) -> bool:
        return self.find(x) == self.find(y)

    def component_size(self, x: int) -> int:
        return self.size[self.find(x)]


def kruskal_mst(n: int, edges: list[tuple[int, int, int]]) -> int:
    edges_sorted = sorted(edges, key=lambda e: e[2])
    dsu = DSU(n)
    total_cost = edges_used = 0
    for u, v, w in edges_sorted:
        if dsu.union(u, v):
            total_cost += w
            edges_used += 1
            if edges_used == n - 1:
                break
    return total_cost if edges_used == n - 1 else -1


def offline_reverse_deletions(
    n: int, edges: list[tuple[int, int]], delete_indices: list[int]
) -> list[int]:
    removed = set(delete_indices)
    dsu = DSU(n)
    for idx, (u, v) in enumerate(edges):
        if idx not in removed:
            dsu.union(u, v)
    ans = []
    for idx in reversed(delete_indices):
        ans.append(dsu.components)  # count right after this deletion occurred
        u, v = edges[idx]
        dsu.union(u, v)
    return ans[::-1]


class WeightedDSU:
    def __init__(self, keys: list) -> None:
        self.parent = {k: k for k in keys}
        self.weight = {k: 1.0 for k in keys}  # val(x) / val(parent[x])

    def find(self, x) -> tuple:
        if self.parent[x] != x:
            root, w = self.find(self.parent[x])
            self.parent[x] = root
            self.weight[x] *= w
        return self.parent[x], self.weight[x]

    def union(self, x, y, ratio: float) -> None:
        rx, wx = self.find(x)
        ry, wy = self.find(y)
        if rx != ry:
            self.parent[rx] = ry
            self.weight[rx] = ratio * wy / wx

    def query(self, x, y) -> float:
        if x not in self.parent or y not in self.parent:
            return -1.0
        rx, wx = self.find(x)
        ry, wy = self.find(y)
        return wx / wy if rx == ry else -1.0


class RollbackDSU:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.rank = [0] * n
        self._history: list = []

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            x = self.parent[x]  # NO path compression — keeps undo exact in O(log N)
        return x

    def union(self, x: int, y: int) -> bool:
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            self._history.append(None)
            return False
        if self.rank[rx] < self.rank[ry]:
            rx, ry = ry, rx
        self._history.append((ry, self.parent[ry], rx, self.rank[rx]))
        self.parent[ry] = rx
        if self.rank[rx] == self.rank[ry]:
            self.rank[rx] += 1
        return True

    def rollback(self) -> None:
        entry = self._history.pop()
        if entry is not None:
            ry, old_parent, rx, old_rank = entry
            self.parent[ry] = old_parent
            self.rank[rx] = old_rank
```

For full problem walkthroughs—including `Accounts Merge`, `Graph Valid Tree`, `Satisfiability of Equality Equations`, `Number of Islands II`, `Redundant Connection II`, and `Making a Large Island`—pair this lesson with [Union-Find Practice Problems](../04-practice/algorithms/10-union-find.md).

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Comparing `parent[u] == parent[v]`** | False negatives on components | `parent` holds stale pointers until `find` compresses them | Always compare `dsu.find(u) == dsu.find(v)` |
| **Missing `rx == ry` guard** | `components` goes negative; `size` doubles | Decrementing count or adding `size[rx] += size[ry]` on a self-loop / redundant edge | Return `False` immediately when `rx == ry` |
| **Path compression in `RollbackDSU`** | Corrupted state after `rollback()` | Compression overwrites multiple nodes without recording them | Never compress in rollback DSU; rely on union by rank ($O(\log N)$) |
| **Single-pass `Equations`** | `a != b` passes before `a == b` merges them | Inequality checks run before equality constraints finish merging | Two-pass mandatory: union all `==` pairs first, then validate all `!=` |
| **DSU on directed graphs** | Wrong cycle / tree detection | DSU treats edges symmetrically (`u -> v` merged like `u <-> v`) | Use Kahn's topo sort (`Course Schedule`) or check in-degree 2 first (`Redundant Connection II`) |
| **Duplicate grid `addLand` or missing offset** | Double-decrementing island count | Re-adding an already-land cell in `Number of Islands II` | Keep a `land` set; skip if `(r, c)` already exists; map `(r, c) -> r * cols + c` |

**What breaks first in interviews:** In `Graph Valid Tree`, candidates forget to check **both** conditions: $N$ nodes with $N - 1$ edges is a tree *if and only if* there is no cycle **and** `components == 1` (equivalently, `len(edges) == n - 1` and every `union` returned `True`). Checking only cycle freedom passes disconnected forests like `[(0, 1)]` on `n = 4` if you forget `len(edges) == n - 1`.

## 6. Interview Angles

### Q1 [Easy]: Why do we need *both* path compression and union by rank, and what is $\alpha(N)$?
- **Answer:** Union by rank alone caps tree height at $\lfloor \log_2 N \rfloor$ because rank $r$ implies size $\ge 2^r$, giving $O(\log N)$ worst-case `find`. Path compression flattens walked chains to the root, yet without rank-based merging you can still build deep chains before compressing, keeping amortized cost $O(\log N)$. Combining both keeps trees exponentially wide and flattens reads simultaneously, yielding $O(\alpha(N))$ amortized time per operation—where the inverse Ackermann function $\alpha(N) \le 4$ for every input size fitting in memory.
- **Cross-questions to expect:**
  - *Can we swap rank for component size (`union by size`)?* -> Yes, attaching the smaller-count tree under the larger-count tree achieves the identical $O(\log N)$ height bound and also tracks component sizes for free.
- **Trap:** Recalculating or decreasing `rank` inside `find`—`rank` is intentionally maintained only as an upper bound in `union`.

### Q2 [Medium]: How do you model `Accounts Merge` and `Regions Cut by Slashes` with DSU?
- **Answer:** In *Accounts Merge*, the DSU elements are **emails**, not account indices: map each email to an integer ID (or use a string-keyed parent dict), union the first email of each account with every other email in that account, then group all emails by `find(email)` and sort each group under its owner name. In *Regions Cut by Slashes*, each $1 \times 1$ grid cell splits into 4 triangular sub-regions `(top=0, right=1, bottom=2, left=3)`: `/` unions `(0, 3)` and `(1, 2)`, `\` unions `(0, 1)` and `(2, 3)`, `' '` unions all four, and neighboring cells union `right <-> left` and `bottom <-> top`.
- **Cross-questions to expect:**
  - *In `Redundant Connection`, multiple edges can close a cycle—which one do you return?* -> Returning the first edge where `dsu.union(u, v)` returns `False` in left-to-right scan returns the last edge in the cycle in input order, matching the problem requirement.
  - *In `Largest Component Size by Common Factor`, how do you avoid $O(N^2)$ pairwise GCD checks?* -> Factor each number up to $\sqrt{v}$ (or via smallest-prime-factor sieve) and union the number with its prime factors (using synthetic nodes or value IDs), noting `1` has no prime factors.
- **Trap:** Unioning accounts by *person name* instead of *email* (`Accounts Merge` allows two different people to share the same name `"John"`).

### Q3 [Hard]: Standard DSU cannot delete edges. Explain two ways to handle deletions—Offline Reverse-Time Replay vs. Rollback DSU—and how Weighted DSU solves `Evaluate Division`.
- **Answer:** For **offline edge deletions**, process the timeline in reverse: initialize DSU with only the edges that survive every deletion, then walk the deletion list backward, recording `dsu.components` right before re-inserting each deleted edge via `union`—converting un-supported cuts into standard $O(\alpha(N))$ merges. When deletions are **interleaved with queries in a backtracking or segment-tree-over-time solver**, use `RollbackDSU`: drop path compression (keeping $O(\log N)$ union by rank) and log `(ry, old_parent, rx, old_rank)` on a stack so `rollback()` reverts merges cleanly. For **Evaluate Division**, `WeightedDSU` stores each node's multiplier relative to its parent (`val(x) / val(parent[x])`), compounding multipliers down the recursion stack during path compression and reconciling cross-tree ratios on `union`.
- **Cross-questions to expect:**
  - *Why can't `RollbackDSU` keep path compression?* -> Path compression mutates arbitrarily many intermediate parent pointers during a single `find`, destroying the compact $O(1)$ undo invariant (unless you log every compressed edge too, complicating rollback).
- **Trap:** In `Minimize Malware Spread`, assuming removing *any* malware node in the largest component helps—it only saves nodes if that component contains **exactly one** initial malware source.

### Quick Problem Trigger Table

| Problem | Click Moment | Core Logic & Gotcha |
|---|---|---|
| **Redundant Connection `⚡ T1`** | Tree + 1 extra edge | Return first edge where `not dsu.union(u, v)` |
| **Graph Valid Tree `⚡ T1`** | Is undirected graph a tree? | Require `len(edges) == n - 1` **and** zero cycles (`components == 1`) |
| **Accounts Merge `⚡ T1`** | Shared email $\implies$ same person | Union emails within each account; group by `find(email)` |
| **Number of Islands II `⚡ T1`** | Dynamic land adds + count | `r * cols + c` ID; ignore duplicate land cells; union 4-neighbors |
| **Satisfiability of Equations `⚡ T1`** | `a==b` and `a!=b` constraints | Two passes: union all `==` first, then fail if `find(a) == find(b)` on `!=` |
| **Smallest String With Swaps `🎯 T2`** | Transitive index swaps | Union swappable index pairs; sort characters independently within each component |
| **Network Connected Operations `🎯 T2`** | Min cable moves to connect | Return `components - 1` if `len(edges) >= n - 1` else `-1` |
| **Swim in Rising Water `🎯 T2`** | Min elevation threshold $T$ | Sort cells by height, union wet 4-neighbors until `connected(0, n*n - 1)` (or BS / Dijkstra) |

## 7. Takeaways & Connections

- **Path compression + union by rank/size** gives $O(\alpha(N)) \approx O(1)$ amortized connectivity for undirected edge additions; omit either and worst-case degrades to $O(\log N)$ or $O(N)$.
- **Undirected equivalence only:** Never use DSU for directed reachability or shortest paths; use Kahn's topo sort, BFS, or Dijkstra instead.
- **Deletions are not dead ends:** Reverse offline deletions into unions when possible, or drop path compression for an $O(\log N)$ rollback stack.
- **Next & Practice:** [11-graph-algorithms.md](11-graph-algorithms.md) · [01-sorting.md](01-sorting.md) · [Graphs (Data Structure)](../02-data-structures/11-graphs.md) · [Union-Find Practice Problems](../04-practice/algorithms/10-union-find.md) · [Python Union-Find Template](../solutions/Coding%20patterns/Graph_Traversal/union_find.py) · [Pattern Master Sheet](../05-review/01-pattern-sheet.md)
