---
module: "02 — Data Structures"
topic: "Matrix & Grid Traversal"
subtopic: "Implicit Graphs, Row-Major Memory Layout, Direction Arrays, Multi-Source BFS, In-Place Index Algebra, Grid DP, and 2D Prefix Sums"
prerequisites: ["01-array.md", "06-queue.md"]
difficulty: "intermediate"
tags: ["matrix", "grid", "bfs", "multi-source-bfs", "dfs", "grid-dp", "2d-prefix-sum", "in-place"]
status: "unread"
---
# Matrix & Grid Traversal

```mermaid
flowchart TD
    IN["2D Grid / Matrix Problem"] --> Q1{"What Model Fits the Grid?"}
    Q1 -->|"Connected Regions / Flood Fill"| FF["DFS or BFS Flood Fill (O(mn))"]
    Q1 -->|"Shortest Unweighted Path / Nearest Target"| BFS["Single or Multi-Source BFS (Mark on Enqueue!)"]
    Q1 -->|"Path Constraint (<= k Obstacles / Keys)"| STATE["State-Space BFS: visited[(r, c, k)]"]
    Q1 -->|"Count / Optimize Paths or Squares"| DP["Grid DP (1D Rolling Row) or Memoized DAG DFS"]
    Q1 -->|"Many Submatrix Sum Queries"| PRE["2D Prefix Sum (Inclusion-Exclusion O(1))"]
    Q1 -->|"Rotate / Spiral / Set Zeroes"| ALG["In-Place Index Algebra (Bounds + Row/Col 0)"]
```

## 1. The Problem & Intuition

Suppose a grid has $500 \times 500 = 250{,}000$ cells and each cell connects to its four orthogonal neighbors. Building an explicit adjacency list (`dict[tuple, list[tuple]]`) allocates hundreds of thousands of tuples and list nodes before traversal even starts. **A grid is an implicit graph whose adjacency is pure coordinate arithmetic**: given `(r, c)`, its neighbors are simply `(r + dr, c + dc)` over `DIRS = ((0, 1), (1, 0), (0, -1), (-1, 0))`—giving full $O(V + E) = O(m \cdot n)$ graph traversal with zero graph-construction cost.

At the hardware level, 2D grids in C, NumPy, and Python (`list[list[int]]`) are laid out **row-major**: elements within a single row sit contiguously, while jumping down columns hops to separate row allocations. Always keep row `r` as the outer loop and column `c` as the inner loop when scanning dense numeric matrices so CPU cache lines stream sequentially. And conceptually, nearly every matrix interview problem collapses to one of four models: **implicit graph** (flood fill, shortest path, multi-source BFS), **DP table**, **2D prefix sum**, or **in-place index algebra**.

---

## 2. First-Principles Mechanics & Invariants

### Implicit Graph Traversal: BFS vs DFS & Enqueue Marking

- **BFS for shortest unweighted paths, DFS for reachability:** BFS dequeues nodes in non-decreasing distance from the source set, guaranteeing that the *first* time a cell is popped, you have found its optimal unweighted distance. DFS wanders down one branch to exhaustion and will happily return a longer winding path. Use DFS (or [Union-Find](../03-algorithms/10-union-find.md) when edges arrive dynamically) for connected components (`Number of Islands`); use BFS whenever the prompt asks for *"shortest"*, *"minimum steps"*, or *"fewest moves"*.
- **Mark visited on ENQUEUE, never on DEQUEUE:** This is the single most common grid TLE bug. If you add `(nr, nc)` to `seen` only when popping it from the queue, up to four neighboring cells already in the current frontier can push the exact same `(nr, nc)` into the queue before it gets popped—causing duplicate wave explosions and $O(4^{mn})$ worst-case blowup on open grids. Marking immediately upon enqueue guarantees every cell enters the queue **at most once**.
- **Multi-Source BFS & Border Reversal:** Seeding the queue with **all** sources at `dist = 0` upfront lets all wavefronts expand concurrently in a single $O(m \cdot n)$ pass—turning $O((mn)^2)$ naive per-cell searches into linear time (`Rotting Oranges`, `01 Matrix`, `Walls and Gates`). Similarly, `Pacific Atlantic Water Flow` reverses the flow direction from the two borders uphill so two $O(mn)$ traversals intersect cleanly instead of searching downhill from all $mn$ interior cells.
- **State-Space BFS (`(r, c, k_left)`):** When transitions depend on path history—such as *"remove at most $k$ obstacles"*—revisiting `(r, c)` with **more** remaining elimination budget can unlock paths that earlier arrivals couldn't reach. Expand the node key to `(r, c, k_left)` and track visited states across $m \times n \times (k + 1)$ (or store `best_k_left[r][c]` to prune strictly worse arrivals!). If moves carry unequal weights, switch from plain BFS to 0-1 BFS (`deque` pushing `0`-cost moves to front and `1`-cost moves to back) or Dijkstra ([Graphs](11-graphs.md)).
- **Explicit Bounds Checks over Sentinel Padding:** Wrapping a grid in a border of sentinel cells removes bounds checks at the cost of $O(m + n)$ extra memory and `+1` coordinate shifts everywhere. Always prefer explicit guards `0 <= nr < m and 0 <= nc < n` before indexing `grid[nr][nc]`.

### In-Place Index Algebra & Marker Storage

- **Rotate Image ($90^\circ$ clockwise in place):** Transpose across the main diagonal (`c > r`, swapping `M[r][c]` and `M[c][r]`—never iterate all `r, c`, or you swap twice and undo!), then reverse each row. Reversing columns instead (or reversing rows *before* transposing) yields $90^\circ$ counter-clockwise.
- **Spiral Matrix:** Shrink four boundaries `top, bottom, left, right` layer by layer. On non-square grids ($1 \times N$ or $M \times 1$), you **must re-check** `if top <= bottom:` before sweeping right-to-left and `if left <= right:` before sweeping bottom-to-top, or the inner pass double-reads the same row/column.
- **Set Matrix Zeroes ($O(1)$ extra space):** Repurpose row `0` and column `0` as marker flags for interior zeroes—plus **one separate boolean `col0_zero`** so `grid[0][0]` isn't ambiguously overloaded for both row `0` and column `0`. Populate markers top-down, then apply zeroes **bottom-up** (`r` from `m-1` down to `0`, `c` from `n-1` down to `1`, handling `col0_zero` last) so markers in row `0` / col `0` aren't overwritten mid-pass!

### Grid DP, Memoized DAGs & 2D Prefix Sums

- **Rolling 1D Row Compression:** When `dp[r][c]` reads only `dp[r-1][c]` and `dp[r][c-1]` (`Unique Paths`, `Minimum Path Sum`), compressing to a 1D array `dp[c]` cuts space from $O(mn)$ to $O(n)$. Compression also works for `Maximal Square` (`1 + min(up, left, diag)`) if you cache the overwritten `prev_diag` in a temporary scalar; it breaks cleanly when recurrences read backward/future cells without careful order (`Dungeon Game`, which fills bottom-right to top-left).
- **Memoized DAG DFS (`Longest Increasing Path`):** Strictly increasing transitions (`grid[nr][nc] > grid[r][c]`) cannot form cycles—turning the grid into a **DAG**! Memoization on `(r, c)` runs in $O(mn)$ without needing any `visited` set.
- **2D Prefix Sum (Inclusion-Exclusion):** Precompute an `(m + 1) x (n + 1)` zero-padded prefix table `P[r+1][c+1] = grid[r][c] + P[r][c+1] + P[r+1][c] - P[r][c]`. Any rectangular sum `(r1, c1)..(r2, c2)` then evaluates in $O(1)$:

$$\text{sum}(r_1..r_2, c_1..c_2) = P[r_2+1][c_2+1] - P[r_1][c_2+1] - P[r_2+1][c_1] + P[r_1][c_1]$$

| Prompt Signal | Technique | Time | Space |
| :--- | :--- | :--- | :--- |
| "Count islands / regions" | DFS or BFS flood fill | $O(mn)$ | $O(mn)$ (or $O(\min(m,n))$ BFS queue) |
| "Fewest steps / distance to nearest `0`" | Single / Multi-source BFS | $O(mn)$ | $O(mn)$ |
| "Shortest path removing $\le k$ walls" | State BFS `(r, c, k_left)` | $O(mnk)$ | $O(mnk)$ |
| "Count / min-cost path corner to corner" | Grid DP (1D rolling array) | $O(mn)$ | $O(n)$ |
| "Longest increasing path" | DFS + memo (DAG) | $O(mn)$ | $O(mn)$ |
| "Many submatrix sum queries" | 2D Prefix Sum | $O(mn)$ build, $O(1)$ query | $O(mn)$ |
| "Rotate / spiral / zero in place" | Index algebra / row-col 0 markers | $O(mn)$ | $O(1)$ |

---

## 3. Worked Step-by-Step Trace

### Trace A: Multi-Source BFS on `01 Matrix`

Input `3x3` grid (find distance from every cell to nearest `0`):
`grid = [[0, 1, 1], [1, 1, 1], [1, 1, 0]]`

- **Init (`dist = -1` for `1`s):** Seed queue with all `0`s at distance `0`: `q = [(0,0), (2,2)]`.
  `dist = [[0, -1, -1], [-1, -1, -1], [-1, -1, 0]]`
- **Wave `d = 0 -> 1` (pop `(0,0)` and `(2,2)`, marking on ENQUEUE):**
  - `(0,0)` enqueues `(0,1)` and `(1,0)` with `dist = 1`.
  - `(2,2)` enqueues `(1,2)` and `(2,1)` with `dist = 1`.
  - `q = [(0,1), (1,0), (1,2), (2,1)]`
- **Wave `d = 1 -> 2`:**
  - `(0,1)` checks `(0,2)` -> `dist[0][2] = 2`, enqueues `(0,2)`; checks `(1,1)` -> **`dist[1][1] = 2`, enqueues `(1,1)`**.
  - `(1,0)` checks `(1,1)` -> `dist[1][1]` is already `2 != -1` (**skipped!**) -> checks `(2,0)` -> `dist[2][0] = 2`, enqueues `(2,0)`.
  - `(1,2)` and `(2,1)` check `(1,1)` -> already `2`, both skipped!
- **Final `dist`:** `[[0, 1, 2], [1, 2, 1], [2, 1, 0]]`. Every cell entered `q` **exactly once**.

### Trace B: 2D Prefix Sum Query `(1, 1)..(2, 2)` on `[[1, 2, 3], [4, 5, 6], [7, 8, 9]]`

Build `(4 x 4)` table `P` (`row 0` and `col 0` padded with `0`s):
- Row 1 (`[1,2,3]`): `[0, 1, 3, 6]`
- Row 2 (`[4,5,6]`): `[0, 5, 12, 21]`
- Row 3 (`[7,8,9]`): `[0, 12, 27, 45]`
- Query `(r1=1, c1=1)` to `(r2=2, c2=2)` (bottom-right `[[5,6],[8,9]]`, true sum `28`):
  $$P[3][3] - P[1][3] - P[3][1] + P[1][1] = 45 - 6 - 12 + 1 = \mathbf{28}$$
  Adding `P[1][1]` restores the top-left corner `1` that was subtracted twice.

---

## 4. Minimal Code Pattern

```python
from collections import deque

DIRS = ((0, 1), (1, 0), (0, -1), (-1, 0))


def multi_source_bfs_distances(grid: list[list[int]], target: int = 0) -> list[list[int]]:
    if not grid or not grid[0]:
        return []
    m, n = len(grid), len(grid[0])
    dist = [[-1] * n for _ in range(m)]
    q: deque[tuple[int, int]] = deque()
    for r in range(m):
        for c in range(n):
            if grid[r][c] == target:
                dist[r][c] = 0
                q.append((r, c))
    while q:
        r, c = q.popleft()
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < m and 0 <= nc < n and dist[nr][nc] == -1:
                dist[nr][nc] = dist[r][c] + 1  # mark on ENQUEUE
                q.append((nr, nc))
    return dist


def num_islands(grid: list[list[str]], mutate: bool = False) -> int:
    if not grid or not grid[0]:
        return 0
    m, n = len(grid), len(grid[0])
    seen: set[tuple[int, int]] = set()

    def flood_dfs(start_r: int, start_c: int) -> None:
        stack = [(start_r, start_c)]
        if mutate:
            grid[start_r][start_c] = "0"
        else:
            seen.add((start_r, start_c))
        while stack:
            r, c = stack.pop()
            for dr, dc in DIRS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < m and 0 <= nc < n and grid[nr][nc] == "1":
                    if mutate:
                        grid[nr][nc] = "0"
                        stack.append((nr, nc))
                    elif (nr, nc) not in seen:
                        seen.add((nr, nc))
                        stack.append((nr, nc))

    count = 0
    for r in range(m):
        for c in range(n):
            if grid[r][c] == "1" and (mutate or (r, c) not in seen):
                flood_dfs(r, c)
                count += 1
    return count


def rotate_clockwise(matrix: list[list[int]]) -> None:
    n = len(matrix)
    for r in range(n):
        for c in range(r + 1, n):  # upper triangle only (c > r)
            matrix[r][c], matrix[c][r] = matrix[c][r], matrix[r][c]
    for row in matrix:
        row.reverse()


def spiral_order(matrix: list[list[int]]) -> list[int]:
    if not matrix or not matrix[0]:
        return []
    top, bottom = 0, len(matrix) - 1
    left, right = 0, len(matrix[0]) - 1
    res: list[int] = []
    while top <= bottom and left <= right:
        for c in range(left, right + 1):
            res.append(matrix[top][c])
        top += 1
        for r in range(top, bottom + 1):
            res.append(matrix[r][right])
        right -= 1
        if top <= bottom:
            for c in range(right, left - 1, -1):
                res.append(matrix[bottom][c])
            bottom -= 1
        if left <= right:
            for r in range(bottom, top - 1, -1):
                res.append(matrix[r][left])
            left += 1
    return res


def set_zeroes(matrix: list[list[int]]) -> None:
    if not matrix or not matrix[0]:
        return
    m, n = len(matrix), len(matrix[0])
    col0_zero = False
    for r in range(m):
        if matrix[r][0] == 0:
            col0_zero = True
        for c in range(1, n):
            if matrix[r][c] == 0:
                matrix[r][0] = 0
                matrix[0][c] = 0
    for r in range(m - 1, -1, -1):
        for c in range(n - 1, 0, -1):
            if matrix[r][0] == 0 or matrix[0][c] == 0:
                matrix[r][c] = 0
        if col0_zero:
            matrix[r][0] = 0


def min_path_sum_1d(grid: list[list[int]]) -> int:
    m, n = len(grid), len(grid[0])
    dp = [float("inf")] * n
    dp[0] = 0
    for r in range(m):
        dp[0] += grid[r][0]
        for c in range(1, n):
            dp[c] = grid[r][c] + min(dp[c], dp[c - 1])
    return int(dp[-1])


class NumMatrix:
    def __init__(self, matrix: list[list[int]]) -> None:
        m = len(matrix)
        n = len(matrix[0]) if m else 0
        self._pref = [[0] * (n + 1) for _ in range(m + 1)]
        for r in range(m):
            for c in range(n):
                self._pref[r + 1][c + 1] = (
                    matrix[r][c]
                    + self._pref[r][c + 1]
                    + self._pref[r + 1][c]
                    - self._pref[r][c]
                )

    def sum_region(self, r1: int, c1: int, r2: int, c2: int) -> int:
        p = self._pref
        return p[r2 + 1][c2 + 1] - p[r1][c2 + 1] - p[r2 + 1][c1] + p[r1][c1]
```

*(Note: `num_islands` above uses an explicit iterative stack rather than recursion so a $10^5$-cell snake island cannot hit Python's default 1,000-frame recursion limit!)*

Walk through 12 grid problems in [Matrix Practice Walkthroughs](../04-practice/data-structures/04-matrix.md), pair with [Queues & BFS](06-queue.md) and [Graphs](11-graphs.md), and run [Lab 01: Arrays, Sliding Window & Prefix Sum](../labs/01_arrays_window_prefix.py) or browse [Solved Python Problem Archive](../solutions/readme.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Marking visited on dequeue** | Time Limit Exceeded / memory explosion | Same cell pushed by up to 4 neighbors before being popped | Add to `seen` / `dist` **immediately on enqueue** |
| **Swapping `m` and `n` on rectangular grid** | `IndexError` on `M x N` ($M \ne N$) | Wrote `0 <= nr < n` or initialized `[n] * m` backwards | Bind `m, n = len(grid), len(grid[0])` explicitly every time |
| **Using DFS for shortest grid path** | Returns wrong, longer path | DFS explores deep rather than by distance layer | Always use BFS for unweighted shortest paths |
| **Per-source BFS instead of multi-source** | $O((mn)^2)$ TLE on `01 Matrix` / `Rotting Oranges` | Launched separate BFS from every cell/source | Enqueue all sources upfront at distance `0` |
| **Spiral Matrix missing reverse bounds check** | Duplicates middle row/column on `1xN` or `Mx1` | `top` / `right` moved past `bottom` / `left` mid-loop | Re-check `if top <= bottom:` and `if left <= right:` |
| **Rotate Image swapping full `m x n` loop** | Matrix ends up unrotated (only reversed rows!) | Transposed both `(r, c)` and `(c, r)`, undoing the transpose | Only transpose `for c in range(r + 1, n)` |
| **Zeroes in `grid[0][0]` overwriting row/col markers** | Entire row 0 or col 0 wrongly zeroed | Overloaded `grid[0][0]` for both dimensions and wrote top-down | Separate `col0_zero` flag and fill bottom-up (`r = m-1..0`) |
| **Deep recursion DFS on large snake grid** | `RecursionError` at depth `~1000` | Python call stack limit on $10^5$-cell grid | Use iterative DFS stack or BFS queue on large grids |

### What Breaks First in Interviews

1. **String `'1'` vs integer `1`:** `Number of Islands` uses strings (`'1'`, `'0'`), while `01 Matrix` and `Shortest Path in Binary Matrix` use ints (`0`, `1`). Checking `grid[r][c] == 1` against strings silently returns `0` islands!
2. **Mutating input without asking:** Sinking `'1'` to `'0'` saves space, but in production/interview follow-ups the caller may expect `grid` untouched—always ask *"May I mutate the input grid in place, or should I use a `seen` set?"*
3. **Missing empty/blocked source/destination checks:** `Rotting Oranges` with `0` fresh oranges initially should return `0` immediately; `Shortest Path in Binary Matrix` where `(0, 0)` or `(n-1, n-1)` is blocked returns `-1`.

---

## 6. Interview Angles

### Q1 [Easy]: Why must grid BFS mark cells visited on enqueue instead of dequeue, and why are explicit bounds guards better than sentinel padding?
**Answer:** In a grid, up to four neighboring cells at distance `d` can share a common neighbor at distance `d + 1`. If you wait until dequeue to mark visited, all four neighbors enqueue copies of that shared cell before any `d + 1` node runs, causing redundant pushes that multiply across waves into $O(4^{mn})$ blowup. Marking immediately upon enqueue guarantees every cell enters the queue at most once, locking total runtime at $O(mn)$. Explicit bounds guards (`0 <= nr < m and 0 <= nc < n`) beat wrapping the grid in sentinel borders because sentinel padding allocates $O(mn)$ copied rows, costs $O(m + n)$ border space, and shifts every index by `+1`—inviting off-by-one bugs in coordinates returned to the caller.

**Cross-questions to expect:**
- *What happens in Dijkstra on a weighted grid—do you mark visited on enqueue there too?* -> No! Because edge weights differ, a shorter path to a queued cell can arrive later; in Dijkstra, pop the minimum distance and skip stale entries (`if d > dist[u]: continue`) instead of locking on enqueue.
- *What is the worst-case auxiliary space of BFS vs iterative DFS on an $m \times n$ grid?* -> BFS holds at most the perimeter wave ($O(\min(m, n))$ if careful, up to $O(mn)$ in general); DFS stack can reach $O(mn)$ on a winding snake path.

**Trap:** Thinking `dist[nr][nc] = dist[r][c] + 1` only matters for computing distances—skipping the write until dequeue breaks deduplication even if you don't care about path length!

---

### Q2 [Medium]: Why does `Pacific Atlantic Water Flow` reverse BFS from the borders instead of searching from each cell, and why doesn't `Longest Increasing Path` need a `visited` set?
**Answer:** Searching downhill from each cell in `Pacific Atlantic` tests up to $O(mn)$ steps per cell ($O((mn)^2)$ total), whereas running just **two** multi-source BFS/DFS passes *uphill* (`grid[nr][nc] >= grid[r][c]`)—one seeded with all Pacific border cells and one with all Atlantic border cells—finds both reachable sets in $O(mn)$ and returns their intersection. In `Longest Increasing Path`, every transition requires strictly increasing values (`grid[nr][nc] > grid[r][c]`), which makes cycles mathematically impossible. Because the grid acts as a Directed Acyclic Graph (DAG), DFS + memoization (`dp[r][c]`) evaluates each cell once in $O(mn)$ without needing a per-path `visited` set.

**Cross-questions to expect:**
- *What if `Longest Increasing Path` allowed non-decreasing (`>=`) moves?* -> Equal adjacent values create cycles, breaking the pure DAG property—you would need SCC condensation ([Graphs](11-graphs.md)) or cycle tracking.
- *In `Rotting Oranges`, how do you distinguish "0 minutes needed" from "impossible (`-1`)"?* -> Count `fresh` oranges upfront: if `fresh == 0`, return `0` before BFS; decrement `fresh` on each rot enqueue, and return `minutes` iff `fresh == 0` at termination.

**Trap:** Including the current path `visited` set inside the memoization key for `Longest Increasing Path`—not only unnecessary on a strict DAG, it destroys overlapping subproblems.

---

### Q3 [Medium]: How do you solve `Set Matrix Zeroes` in $O(1)$ space without corrupting row/column 0 markers, and when can't you compress Grid DP to a 1D row?
**Answer:** In `Set Matrix Zeroes`, store row-zero flags in column `0` and column-zero flags in row `0`, using a separate scalar `col0_zero` so `matrix[0][0]` unambiguously represents row `0` alone. Fill interior markers first, then sweep **bottom-up** (`r = m - 1` down to `0`, `c = n - 1` down to `1`, applying `col0_zero` last) so writing zeroes into row `0` or column `0` never destroys markers before interior cells read them. For Grid DP, 1D rolling row compression works whenever `dp[r][c]` depends only on `dp[r - 1][*]` and `dp[r][c - 1]` (or a saved scalar `prev_diag` in `Maximal Square`); it breaks if transitions read multiple non-adjacent earlier rows or require reverse/diagonal dependencies that overwrite unread state unless iterated in matching reverse order (like `Dungeon Game`).

**Cross-questions to expect:**
- *Can you rotate a rectangular $M \times N$ matrix in place?* -> Not via simple element swaps when $M \ne N$ without a new $N \times M$ allocation (`res[c][m - 1 - r] = M[r][c]`), because row lengths change! Only square $N \times N$ matrices rotate cleanly in place.
- *How do you rotate $90^\circ$ counter-clockwise in place?* -> Reverse each row first, then transpose upper triangle `c > r` (or transpose then reverse columns).

**Trap:** Sweeping top-down in `Set Matrix Zeroes`—if `matrix[0][0] == 0`, zeroing row `0` first wipes out every column marker `matrix[0][c]`, turning the entire matrix to zeroes!

---

### Q4 [Hard]: How does BFS handle *"Shortest Path in a Grid with Obstacles Elimination"* (`<= k` removals), and what if crossing water costs `1` while land costs `0`?
**Answer:** When paths can spend up to $k$ obstacle removals, reaching cell `(r, c)` in `6` steps with `2` removals remaining is strictly more valuable than reaching `(r, c)` in `5` steps with `0` removals remaining—so `(r, c)` alone cannot serve as the visited key. Lift the state to `(r, c, k_left)` (or maintain `best_k[r][c]`, pruning any arrival with `k_left <= best_k[r][c]`), keeping time at $O(mnk)$. If edge weights are binary (`0` or `1`, e.g., cost `0` to step on land, `1` to clear a wall), **0-1 BFS** replaces the priority queue with a `deque`: push `0`-cost neighbors via `appendleft` and `1`-cost neighbors via `append`, preserving $O(mn)$ linear shortest paths instead of Dijkstra's $O(mn \log(mn))$.

**Cross-questions to expect:**
- *If $k \ge m + n - 3$ in Obstacle Elimination, can you short-circuit in $O(1)$?* -> Yes! The Manhattan shortest path from `(0, 0)` to `(m - 1, n - 1)` takes `m + n - 2` steps and passes at most `m + n - 3` intermediate cells, so if `k >= m + n - 3`, return `m + n - 2` immediately!
- *In 0-1 BFS, do you still mark visited on enqueue?* -> No—like Dijkstra, a `1`-cost path might reach `(nr, nc)` before a longer-hop `0`-cost path settles it, so update `dist[nr][nc]` only on strict improvement (`new_d < dist[nr][nc]`).

**Trap:** Using plain `visited.add((r, c))` in Obstacle Elimination—burning all $k$ removals early blocks valid paths that saved removals for later walls!

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Grids are implicit graphs with $O(1)$-computed adjacency via `DIRS`; keep `r` outer and `c` inner for row-major cache hits.
  - BFS gives unweighted shortest paths; always mark visited **on enqueue** (`dist[nr][nc] = ...`), and seed all sources at `0` for multi-source BFS.
  - Guard bounds explicitly (`0 <= nr < m and 0 <= nc < n`), check string `'1'` vs int `1`, and re-check `top <= bottom` / `left <= right` in `Spiral Matrix`.
  - Lift `visited` to `(r, c, k_left)` when path budget matters, and drop to `0-1 BFS` (`deque`) when step weights are `{0, 1}`.
- **Next & Related Topics:**
  - Contiguous memory & prefix arrays: [Arrays](01-array.md)
  - BFS mechanics, deques, and multi-source templates: [Queues, Deques & Monotonic Queue](06-queue.md)
  - Dynamic grid connectivity & weighted graphs: [Union-Find](../03-algorithms/10-union-find.md) · [Graphs](11-graphs.md)
  - Dynamic programming on grids: [Dynamic Programming](../03-algorithms/08-dynamic-programming.md)
  - Practice & Lab: [Matrix Practice Walkthroughs](../04-practice/data-structures/04-matrix.md) · [Lab 01: Arrays, Sliding Window & Prefix Sum](../labs/01_arrays_window_prefix.py) · [Solved Python Problem Archive](../solutions/readme.md)
