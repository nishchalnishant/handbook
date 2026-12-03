---
module: "03 — Algorithms"
topic: "Range Queries (Prefix Sum, Fenwick Tree, Segment Tree)"
subtopic: "1D & 2D Prefix Sums, Coordinate Compression, Fenwick Tree (BIT) & Binary Lifting, Iterative & Lazy Segment Trees, Sparse Table, and Merge-Sort Pair Counting"
prerequisites: ["../02-data-structures/01-array.md", "01-sorting.md", "04-binary-search.md"]
difficulty: "advanced"
tags: ["algorithms", "range-queries", "prefix-sum", "fenwick", "bit", "segment-tree", "lazy-propagation", "sparse-table"]
status: "unread"
---
# Range Queries (Prefix Sum, Fenwick Tree, Segment Tree)

> **Interview Calibration:** **1D/2D Prefix Sums** and **Difference Arrays** are **`⚡ T1`** must-masters at every level. **Merge-sort pair counting** and **`SortedList` / `bisect` sweeps** are **`🎯 T2`**. **Fenwick Trees (`BIT`)**, **Lazy Segment Trees**, and **Sparse Tables** are **`💤 T3`** at L3 and promoted to **`🎯 T2`** for L4/SDE-2+ and hard-round interviews.

```mermaid
flowchart TD
    RQ["Range Query Problem"] --> UPD{"Are elements updated dynamically?"}
    UPD -->|"No (Static Array)"| INV1{"Is Operation Invertible (sum / xor)?"}
    INV1 -->|"Yes"| PS["Prefix Sum 1D/2D O(1) Query (T1)"]
    INV1 -->|"No (min / max / gcd)"| SPT["Sparse Table O(1) Query (T3)"]
    UPD -->|"Offline Queries Known Upfront"| OFF["Difference Array / Merge Sort / Sweep + BIT (T2)"]
    UPD -->|"Yes (Online Updates & Queries)"| RNG{"Range Updates Needed?"}
    RNG -->|"Point Update + Invertible (sum/xor)"| BIT["Fenwick Tree (BIT) O(log N) (T3/L4 T2)"]
    RNG -->|"Point Update + Non-Invertible (min/max)"| ISEG["Iterative Segment Tree 2N O(log N) (T3)"]
    RNG -->|"Range Update + Range Query"| LSEG["Lazy Segment Tree 4N O(log N) (T3)"]
```

## 1. The Problem & Intuition

Suppose you must answer $Q = 10^5$ queries asking for the sum or minimum over arbitrary subarrays `[l, r]` of an array of length $N = 10^5$. Scanning `[l, r]` directly takes $O(N)$ per query—$10^{10}$ operations total. A **Prefix Sum array** solves static range sums in $O(1)$ per query (`P[r + 1] - P[l]`), yet breaks down the instant a single element updates, because rebuilding `P` forces an $O(N)$ cascade across every suffix entry.

**Hierarchical power-of-two blocking** resolves the tension between $O(1)$ static reads and $O(1)$ raw writes. By organizing aggregates into nested dyadic or binary-indexed blocks, *every single element* belongs to at most $O(\log N)$ blocks, and *every arbitrary range* `[l, r]` decomposes cleanly into at most $O(\log N)$ pre-aggregated blocks. Both point updates and range queries drop simultaneously to $O(\log N)$—cutting $10^{10}$ operations down to $\sim 1.7 \times 10^6$. Always reach for the **lightest structure** that solves the update/query mix: static problems stop at Prefix Sums (`⚡ T1`), offline pair-counting stops at Merge Sort (`🎯 T2`), and only genuinely interleaved online mutations need a Fenwick Tree or Segment Tree (`💤 T3` / L4 `🎯 T2`).

## 2. First-Principles Mechanics & Complexity

### Static Foundations: 1D/2D Prefix Sums, Difference Arrays & Sparse Table

- **1D & 2D Prefix Sums (`⚡ T1`):** Pad `p` with a leading row/column of zeros (`len = n + 1`) so `left == 0` never needs special-casing. In 2D, inclusion-exclusion builds `p[i+1][j+1] = g[i][j] + p[i][j+1] + p[i+1][j] - p[i][j]` (subtracting `p[i][j]` because both top and left boxes already include it), and rectangular queries invert the signs: `p[r2+1][c2+1] - p[r1][c2+1] - p[r2+1][c1] + p[r1][c1]`. Pair 1D prefix sums with a hash map of seen prefixes to solve *Subarray Sum Equals K* in $O(N)$.
- **Difference Array (`⚡ T1`):** For offline batch range additions before final reads, mark `diff[l] += v` and `diff[r + 1] -= v`, then take one prefix sum in $O(N + Q)$.
- **Sparse Table (`💤 T3`):** For static *idempotent* operations (`min`, `max`, `gcd`, where overlapping elements do not change the answer: $\min(x, x) = x$), precompute `st[j][i]` covering `[i, i + 2^j)` in $O(N \log N)$. Any `[l, r]` query overlaps two blocks of size $2^k$ ($k = \lfloor \log_2(r - l + 1) \rfloor$) in **$O(1)$**. Cannot handle `sum`!

### Fenwick Tree (Binary Indexed Tree / BIT) (`💤 T3` / L4 `🎯 T2`)

A Fenwick tree is an implicit binary ladder indexed strictly from **`1` to `N`** (never `0`, because `0 & -0 == 0` loops forever). Let `lowbit(i) = i & -i` denote the value of `i`'s lowest set bit. Each bucket `tree[i]` stores the sum of the **`lowbit(i)` elements ending at `i`**, i.e., the half-open interval `(i - lowbit(i), i]`:
- **`prefix(i)` (sum of `[1..i]`):** Peel off the lowest set bit (`s += tree[i]; i -= i & -i`) until `i == 0`. Every number has at most $\lfloor \log_2 N \rfloor + 1$ set bits, taking $O(\log N)$ steps.
- **`add(i, delta)` (point delta update):** Climb to every interval that strictly contains `i` by adding its own lowbit (`tree[i] += delta; i += i & -i`) until `i > n`. Note that updating an array element to a new value requires passing the **delta** (`new_val - nums[i]`).
- **`range(l, r)`:** Requires an **invertible** operation (`sum`, `xor`) so `prefix(r) - prefix(l - 1)` cancels `[1..l-1]` cleanly—meaning Fenwick cannot support arbitrary range `min` or `max` queries.
- **Advanced BIT extensions:**
  - *Range add + point query:* Store a difference array inside one BIT (`add(l, v); add(r + 1, -v)`); point value at `i` is `prefix(i)`.
  - *Order statistics (`kth` smallest):* Maintain element counts in a BIT (often over **1-based coordinate-compressed ranks** mapping sparse values $\le 10^9$ into `1..U`), then **binary-lift** from the highest power of two down to `1` (`if pos + pw <= n and tree[pos + pw] < k: pos += pw; k -= tree[pos]`) in $O(\log N)$.
  - *Range add + range sum:* Maintain two BITs `(B1, B2)` (`prefix(i) = B1.prefix(i) * i - B2.prefix(i)`), though a Lazy Segment Tree is usually cleaner to code in interviews.

### Segment Tree & Lazy Propagation (`💤 T3`)

- **Iterative Bottom-Up Segment Tree (`2N` memory):** Store the $N$ leaves at indices `[n, 2n)` and build internal nodes backward from `n - 1` down to `1` (`t[i] = op(t[2*i], t[2*i + 1])`). Works for **any** associative merge (`min`, `max`, `gcd`, custom structs like max subarray sum) regardless of whether $N$ is a power of two. Keeping distinct `resl` and `resr` accumulators during `[l, r)` ascent even preserves order for non-commutative merges!
- **Recursive Lazy Segment Tree (`4N` memory):** Range updates like *"add `+v` to every element in `[l, r]`"* would touch $O(N)$ leaves if pushed eagerly. **Lazy propagation** parks deferred paperwork in a `lazy[o]` tag whenever `[lo, hi]` lies completely inside `[l, r]`, updating `sum[o] += v * (hi - lo + 1)` and returning immediately. Only when a *later* query or partial update must descend below node `o` does `_push(o)` flush `lazy[o]` down to `2o` and `2o + 1`. *(Gotcha: if the update is range **assign** rather than range add, `0` could mean "assign 0" instead of "empty", so initialize `lazy` with `None`!)*

### L3-Friendly Alternatives (Merge Sort Counting & `SortedList`)

When all queries are offline or ask *"for each `i`, count `j > i` satisfying some relation"* (`Count of Smaller Numbers After Self`, `Reverse Pairs`, `Count of Range Sum`), **Merge Sort split-and-count** solves the problem in $O(N \log N)$ without coordinate compression or trees—counting cross-half pairs before merging sorted subarrays of indices or prefix sums. For dynamic interval booking (`My Calendar I / II`, `Sliding Window Median`), `sortedcontainers.SortedList` gives $O(\log N)$ queries, though interviewers may prohibit third-party libraries; keep an explicit `bisect.insort` fallback ready and state its $O(N)$ list-shift worst case (fast `memmove` up to $\sim 10^5$, swap to Fenwick + compression if $N$ scales further).

| Structure | Build | Point / Range Update | Query | Space | Supports |
|---|---|---|---|---|---|
| **Prefix Sum (`1D`/`2D`)** `⚡ T1` | $O(N)$ / $O(MN)$ | $O(N)$ rebuild | $O(1)$ | $O(N)$ / $O(MN)$ | Invertible ops (`sum`, `xor`), static |
| **Sparse Table** `💤 T3` | $O(N \log N)$ | Rebuild | $O(1)$ | $O(N \log N)$ | Idempotent ops (`min`, `max`, `gcd`), static |
| **Fenwick Tree (BIT)** `💤 T3` | $O(N)$ | $O(\log N)$ point | $O(\log N)$ | $O(N)$ | Invertible ops (`sum`, `xor`) + `kth` order stats |
| **Iterative Segment Tree** `💤 T3` | $O(N)$ | $O(\log N)$ point | $O(\log N)$ | $O(2N)$ | Any associative merge (`min`, `max`, `gcd`, structs) |
| **Lazy Segment Tree** `💤 T3` | $O(N)$ | $O(\log N)$ range | $O(\log N)$ | $O(4N)$ | Composable range updates + range queries |
| **Merge Sort / Sweep + BIT** `🎯 T2` | $O(N \log N)$ | — | $O(N \log N)$ total | $O(N)$ | Offline inversion/pair counting, range counts |

## 3. Worked Step-by-Step Trace

### Trace A: 2D Prefix Sum Inclusion-Exclusion

Given `grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]` (`3 x 3`), `p` (`4 x 4`) fills row-by-row:
- `p[1][1] = 1`, `p[1][2] = 3`, `p[1][3] = 6`
- `p[2][1] = 5`, `p[2][2] = 5 + 3 + 5 - 1 = 12`, `p[2][3] = 6 + 6 + 12 - 3 = 21`
- `p[3][1] = 12`, `p[3][2] = 8 + 12 + 12 - 5 = 27`, `p[3][3] = 9 + 21 + 27 - 12 = 45`.
Query `rect(1, 1, 2, 2)` (bottom-right `[[5, 6], [8, 9]]`, sum `28`):
`p[3][3] - p[1][3] - p[3][1] + p[1][1] = 45 - 6 - 12 + 1 = 28`. Adding `p[1][1]` cancels the double subtraction of top-left cell `1`.

### Trace B: Fenwick Tree (`i & -i`) Ownership, `add(3, +5)`, and `prefix(7)`

Let 1-indexed array `a[1..8] = [3, 2, -1, 6, 5, 4, -3, 3]`. Each bucket `tree[i]` owns `(i - (i & -i), i]`:

| `i` | Binary | `lowbit(i) = i & -i` | Owned Range `(i - lowbit, i]` | Initial `tree[i]` |
|---|---|---|---|---|
| `1` | `0001` | `1` | `(0, 1]` = `[1]` | `3` |
| `2` | `0010` | `2` | `(0, 2]` = `[1..2]` | `5` (`3+2`) |
| `3` | `0011` | `1` | `(2, 3]` = `[3]` | `-1` |
| `4` | `0100` | `4` | `(0, 4]` = `[1..4]` | `10` (`3+2-1+6`) |
| `5` | `0101` | `1` | `(4, 5]` = `[5]` | `5` |
| `6` | `0110` | `2` | `(4, 6]` = `[5..6]` | `9` (`5+4`) |
| `7` | `0111` | `1` | `(6, 7]` = `[7]` | `-3` |
| `8` | `1000` | `8` | `(0, 8]` = `[1..8]` | `19` (`10+9-3+3`) |

1. **Point update `add(3, +5)` (adding `5` to `a[3]`):**
   - `i = 3 (0011)`: `tree[3] = -1 + 5 = 4`; next `i = 3 + 1 = 4 (0100)`.
   - `i = 4 (0100)`: `tree[4] = 10 + 5 = 15`; next `i = 4 + 4 = 8 (1000)`.
   - `i = 8 (1000)`: `tree[8] = 19 + 5 = 24`; next `i = 8 + 8 = 16 > 8` $\to$ stop!
2. **Query `prefix(7)` (sum of `a[1..7]` after the update):**
   - `i = 7 (0111)`: `s += tree[7] (-3)` $\to$ `i = 7 - 1 = 6 (0110)` *(peels `(6, 7]`)*.
   - `i = 6 (0110)`: `s += tree[6] (9)` $\to$ `i = 6 - 2 = 4 (0100)` *(peels `(4, 6]`)*.
   - `i = 4 (0100)`: `s += tree[4] (15)` $\to$ `i = 4 - 4 = 0` *(peels `(0, 4]`)*.
   Total: `-3 + 9 + 15 = 21` (matching `3 + 2 + 4 + 6 + 5 + 4 - 3 = 21`!).

### Trace C: Lazy Segment Tree (`a = [1, 2, 3, 4]`)

Tree nodes: `o=1` (`[0..3]`, `s=10`), `o=2` (`[0..1]`, `s=3`), `o=3` (`[2..3]`, `s=7`), leaves `o=4..7` (`[1, 2, 3, 4]`), `z = [0]*16`:
1. **`add(0, 1, +10)`:** Starts at `o=1 ([0..3])`, splits to `o=2 ([0..1])` and `o=3 ([2..3])`. `o=3` is outside `[0..1]`, returns. `o=2` satisfies `0 <= 0 and 1 <= 1` (fully covered!): `_apply(2, 0, 1, 10)` sets `s[2] = 3 + 10 * 2 = 23` and `z[2] = 10`, returning *without visiting leaves `4, 5`*! Parent `o=1` pulls up `s[1] = 23 + 7 = 30`.
2. **`sum(1, 3)`:** Visits `o=1`, descends to `o=2 ([0..1])` which only **partially** overlaps `[1..3]`. Before recursing, `_push(2)` flushes `z[2] = 10` down: `s[4] = 1 + 10 = 11`, `s[5] = 2 + 10 = 12`, and resets `z[2] = 0`. Leaf `o=5 ([1..1])` returns `12`, while `o=3 ([2..3])` is fully covered and immediately returns `s[3] = 7` $\implies$ `12 + 7 = 19`.

## 4. Minimal Code Pattern

```python
from bisect import bisect_left, bisect_right, insort


def build_prefix(a: list[int]) -> list[int]:
    p = [0] * (len(a) + 1)
    for i, x in enumerate(a):
        p[i + 1] = p[i] + x
    return p


def build_prefix_2d(g: list[list[int]]) -> list[list[int]]:
    m, n = len(g), len(g[0])
    p = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m):
        for j in range(n):
            p[i + 1][j + 1] = g[i][j] + p[i][j + 1] + p[i + 1][j] - p[i][j]
    return p


def rect_sum(p: list[list[int]], r1: int, c1: int, r2: int, c2: int) -> int:
    return p[r2 + 1][c2 + 1] - p[r1][c2 + 1] - p[r2 + 1][c1] + p[r1][c1]


def compress(vals: list[int]) -> tuple[dict[int, int], list[int]]:
    sorted_unique = sorted(set(vals))
    return {v: i + 1 for i, v in enumerate(sorted_unique)}, sorted_unique  # 1-indexed


class BIT:
    def __init__(self, n: int) -> None:
        self.n = n
        self.t = [0] * (n + 1)

    def add(self, i: int, delta: int) -> None:  # 1-indexed point add
        while i <= self.n:
            self.t[i] += delta
            i += i & -i

    def prefix(self, i: int) -> int:  # sum of [1..i]
        s = 0
        while i > 0:
            s += self.t[i]
            i -= i & -i
        return s

    def range_sum(self, l: int, r: int) -> int:  # inclusive [l..r]
        return self.prefix(r) - self.prefix(l - 1)

    def kth(self, k: int) -> int:  # smallest 1-based idx with prefix(idx) >= k
        pos = 0
        pw = 1 << self.n.bit_length()
        while pw:
            nxt = pos + pw
            if nxt <= self.n and self.t[nxt] < k:
                pos = nxt
                k -= self.t[nxt]
            pw >>= 1
        return pos + 1


class RangeAddPointQueryBIT:
    def __init__(self, n: int) -> None:
        self.bit = BIT(n + 1)

    def add_range(self, l: int, r: int, v: int) -> None:  # 1-indexed inclusive [l..r]
        self.bit.add(l, v)
        self.bit.add(r + 1, -v)

    def get(self, i: int) -> int:
        return self.bit.prefix(i)


class SegTree:
    def __init__(self, data: list, op, identity) -> None:
        self.n = len(data)
        self.op = op
        self.e = identity
        self.t = [identity] * self.n + list(data)
        for i in range(self.n - 1, 0, -1):
            self.t[i] = op(self.t[2 * i], self.t[2 * i + 1])

    def update(self, i: int, val) -> None:  # 0-indexed point assign
        i += self.n
        self.t[i] = val
        while i > 1:
            i >>= 1
            self.t[i] = self.op(self.t[2 * i], self.t[2 * i + 1])

    def query(self, l: int, r: int):  # half-open [l, r)
        resl = resr = self.e
        l += self.n
        r += self.n
        while l < r:
            if l & 1:
                resl = self.op(resl, self.t[l])
                l += 1
            if r & 1:
                r -= 1
                resr = self.op(self.t[r], resr)
            l >>= 1
            r >>= 1
        return self.op(resl, resr)


class LazySeg:
    def __init__(self, a: list[int]) -> None:
        self.n = len(a)
        self.s = [0] * (4 * self.n)
        self.z = [0] * (4 * self.n)
        self._build(1, 0, self.n - 1, a)

    def _build(self, o: int, lo: int, hi: int, a: list[int]) -> None:
        if lo == hi:
            self.s[o] = a[lo]
            return
        mid = (lo + hi) // 2
        self._build(2 * o, lo, mid, a)
        self._build(2 * o + 1, mid + 1, hi, a)
        self.s[o] = self.s[2 * o] + self.s[2 * o + 1]

    def _apply(self, o: int, lo: int, hi: int, v: int) -> None:
        self.s[o] += v * (hi - lo + 1)
        self.z[o] += v

    def _push(self, o: int, lo: int, hi: int) -> None:
        if self.z[o]:
            mid = (lo + hi) // 2
            self._apply(2 * o, lo, mid, self.z[o])
            self._apply(2 * o + 1, mid + 1, hi, self.z[o])
            self.z[o] = 0

    def add(self, l: int, r: int, v: int, o: int = 1, lo: int = 0, hi: int | None = None) -> None:
        if hi is None:
            hi = self.n - 1
        if r < lo or hi < l:
            return
        if l <= lo and hi <= r:
            self._apply(o, lo, hi, v)
            return
        self._push(o, lo, hi)
        mid = (lo + hi) // 2
        self.add(l, r, v, 2 * o, lo, mid)
        self.add(l, r, v, 2 * o + 1, mid + 1, hi)
        self.s[o] = self.s[2 * o] + self.s[2 * o + 1]

    def query_sum(self, l: int, r: int, o: int = 1, lo: int = 0, hi: int | None = None) -> int:
        if hi is None:
            hi = self.n - 1
        if r < lo or hi < l:
            return 0
        if l <= lo and hi <= r:
            return self.s[o]
        self._push(o, lo, hi)
        mid = (lo + hi) // 2
        return self.query_sum(l, r, 2 * o, lo, mid) + self.query_sum(l, r, 2 * o + 1, mid + 1, hi)


class SparseMin:
    def __init__(self, a: list[int]) -> None:
        self.st = [list(a)]
        j = 1
        while (1 << j) <= len(a):
            prev, half = self.st[-1], 1 << (j - 1)
            self.st.append([min(prev[i], prev[i + half]) for i in range(len(a) - (1 << j) + 1)])
            j += 1

    def query(self, l: int, r: int) -> int:  # inclusive [l, r]
        j = (r - l + 1).bit_length() - 1
        return min(self.st[j][l], self.st[j][r - (1 << j) + 1])


def count_smaller_after_self(nums: list[int]) -> list[int]:
    n = len(nums)
    res = [0] * n
    idx = list(range(n))

    def sort(lo: int, hi: int) -> None:
        if hi - lo <= 1:
            return
        mid = (lo + hi) // 2
        sort(lo, mid)
        sort(mid, hi)
        merged: list[int] = []
        j = mid
        for i in range(lo, mid):
            while j < hi and nums[idx[j]] < nums[idx[i]]:
                merged.append(idx[j])
                j += 1
            res[idx[i]] += j - mid
            merged.append(idx[i])
        merged.extend(idx[j:hi])
        idx[lo:hi] = merged

    sort(0, n)
    return res


class FallbackSortedList:
    def __init__(self, it=()) -> None:
        self.a = sorted(it)

    def add(self, x) -> None:
        insort(self.a, x)  # O(N) memmove shift; fine up to ~1e5

    def remove(self, x) -> None:
        i = bisect_left(self.a, x)
        if i == len(self.a) or self.a[i] != x:
            raise ValueError(x)
        del self.a[i]

    def bisect_left(self, x) -> int:
        return bisect_left(self.a, x)

    def bisect_right(self, x) -> int:
        return bisect_right(self.a, x)

    def __getitem__(self, i: int):
        return self.a[i]

    def __len__(self) -> int:
        return len(self.a)
```

Run the interactive range-queries lab in [`06_strings_bits_range_queries.py`](../labs/06_strings_bits_range_queries.py) and practice full solutions for *Count of Smaller Numbers After Self*, *Reverse Pairs*, *The Skyline Problem*, *My Calendar I–III*, and *Sliding Window Median* in [Range Queries Practice](../04-practice/algorithms/15-range-queries.md).

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **0-indexing a Fenwick Tree** | Infinite loop in `add` / `prefix` | `0 & -0 == 0` never advances | Strictly 1-index Fenwick arrays (`1..N`, array size `N + 1`) |
| **Passing value instead of delta to `BIT.add`** | Corrupt sums after updates | Fenwick accumulates increments rather than overwriting | Keep `nums[i]` copy and call `bit.add(i + 1, new_val - nums[i])` |
| **Querying `rank` instead of `rank - 1`** | Overcounts equal elements as strictly smaller | Duplicates map to the same compressed rank | Query `bit.prefix(rank - 1)` for `<`, then call `bit.add(rank, 1)` |
| **Missing coordinate compression** | `MemoryError` or `IndexError` | Values up to $\pm 10^9$ or negatives cannot index an array | Map `sorted(set(vals))` (plus `0` for prefix sums!) to `1..U` first |
| **Fenwick for `min`/`max` or Sparse Table for `sum`** | Wrong query outputs | `min`/`max` lack subtraction inverse; `sum` breaks idempotent overlap | Use `SegTree` for dynamic `min`/`max`; use Prefix Sum for static `sum` |
| **Lazy assign `z[o] = 0` sentinel clash** | Assigning `0` is ignored on `_push` | `0` conflated with "no pending assignment tag" | Use `None` as the sentinel (`if self.z[o] is not None:`) for range assignment |
| **Half-open `[l, r)` vs inclusive `[l, r]` drift** | Off-by-1 boundary bugs | Mixing iterative `SegTree` (`[l, r)`) with `LazySeg` (`[l, r]`) | State interval convention explicitly at the top of the class |

**What breaks first in interviews:** Forgetting to include the empty prefix `0` before coordinate-compressing prefix sums (`Count of Range Sum`), or mixing `new_val` vs `delta = new_val - old_val` in `Range Sum Query - Mutable`.

## 6. Interview Angles

### Q1 [Easy]: Why do 1D and 2D Prefix Sums pad with an extra `0` row/column, and when should you stop immediately at a Prefix Sum instead of building a tree?
- **Answer:** Padding `p` with a leading zero (`len = n + 1` in 1D, `(m + 1) x (n + 1)` in 2D) eliminates `left == 0` and `r1 == 0` boundary conditionals because `p[0]` naturally represents the empty prefix `0`. Whenever the underlying array is **immutable** (zero updates between queries), a Prefix Sum gives optimal $O(1)$ query time with $O(N)$ build and zero tree overhead—reaching for a Fenwick or Segment Tree on a static array wastes both build constant factor and $O(\log N)$ query time.
- **Cross-questions to expect:**
  - *How do you query subarray sums equal to `k` when elements can be negative?* -> Store frequencies of seen prefix sums in a hash map seeded with `{0: 1}` and add `seen[cur_sum - k]` at each step (`Subarray Sum Equals K`), since sliding window shrinks break on negative numbers.
- **Trap:** Using `p[r] - p[l - 1]` without padding when `l == 0`, triggering `p[-1]` wrap-around in Python!

### Q2 [Medium]: Compare Fenwick Tree, Merge Sort Split-and-Count, and `SortedList` for *Count of Smaller Numbers After Self* (`LC 315`).
- **Answer:** All three solve *Count of Smaller Numbers After Self* in $O(N \log N)$ time and $O(N)$ space. **Merge sort** tracks `(val, orig_idx)` pairs and adds `j - mid` to `res[idx[i]]` right before placing each left-half element during merge—requiring zero coordinate compression and generalizing cleanly to *Reverse Pairs* (`nums[i] > 2 * nums[j]`). **Fenwick + coordinate compression** compresses values to ranks `1..U`, scans right-to-left, queries `bit.prefix(rank - 1)` for strictly smaller elements, and adds `1` at `rank`. **`SortedList`** inserts from right-to-left and reads `bisect_left(x)` directly, though if `sortedcontainers` isn't allowed, falling back to `bisect.insort` degrades list insertion to $O(N)$ shifts ($O(N^2)$ worst case, even with fast C `memmove` up to $10^5$).
- **Cross-questions to expect:**
  - *Why can't you count `Reverse Pairs` (`a[i] > 2 * a[j]`) inside the merge loop itself?* -> The merge loop compares `a[i]` against `a[j]`, whereas `a[i] > 2 * a[j]` decouples from `a[i] <= a[j]`; always run a separate two-pointer pass across the two already-sorted halves *before* merging them.
- **Trap:** Querying `bit.prefix(rank)` instead of `bit.prefix(rank - 1)`, which counts duplicates (`<=`) instead of strictly smaller elements (`<`).

### Q3 [Hard]: What mathematical property allows Lazy Propagation to run in $O(\log N)$ per range update, and how does `LazySeg` handle range-assign + range-max vs. range-add + range-sum?
- **Answer:** Lazy propagation works in $O(\log N)$ per range update whenever two invariants hold: (1) an update tag applied to a node `[lo, hi]` updates that node's stored aggregate in **$O(1)$** without visiting descendants, and (2) multiple pending updates **compose** in $O(1)$ into a single tag. For **range-add + range-sum**, `sum += v * (hi - lo + 1)` and `lazy += v` compose additively; for **range-add + range-max**, `mx += v` omits the `(hi - lo + 1)` length multiplier. For **range-assign**, new assignments overwrite old `lazy` tags (`z[o] = v`) rather than adding, and `lazy` must initialize to a `None` sentinel so assigning `0` isn't mistaken for an empty tag.
- **Cross-questions to expect:**
  - *How do you handle sparse coordinate ranges up to $10^9$ in problems like `My Calendar III` or `Range Module`?* -> Either offline **coordinate compress** all endpoints upfront into a `4N` static segment tree, sweep sorted boundary deltas `(+1, -1)` in $O(N \log N)$, or build a **dynamic/sparse segment tree** allocating child nodes lazily on demand (`💤 T3`).
- **Trap:** Multiplying `v * (hi - lo + 1)` inside `_apply` when the query aggregate is `min` or `max` instead of `sum`!

### Quick Problem Trigger Table

| Problem | Tier | Pattern & Gotcha |
|---|---|---|
| **Range Sum Query - Immutable (`LC 303`)** | `⚡ T1` | Padded 1D prefix sum `P[r + 1] - P[l]` |
| **Range Sum Query 2D - Immutable (`LC 304`)** | `⚡ T1` | 2D inclusion-exclusion; `+ p[r1][c1]` restores double subtraction |
| **My Calendar I (`LC 729`) / II (`731`) / III (`732`)** | `⚡ T1` / `🎯 T2` | Half-open `[s, e)` bisect neighbor check; sweep boundary deltas |
| **Range Sum Query - Mutable (`LC 307`)** | `🎯 T2` | BIT delta update `new - old` or iterative `SegTree` (`2n`) |
| **Count of Smaller Numbers After Self (`LC 315`)** | `🎯 T2` | Right-to-left compressed BIT (`prefix(rank - 1)`) or merge sort |
| **Reverse Pairs (`LC 493`)** | `🎯 T2` | Two-pointer cross-half count *before* merging (`x > 2 * y`) |
| **The Skyline Problem (`LC 218`)** | `🎯 T2` | Sweep x-events + max-heap `(-h, end)` lazy pop; process all ties at `x` first |
| **Sliding Window Median (`LC 480`)** | `🎯 T2` | Two heaps with lazy-delete counts (handle duplicates) or `SortedList` |
| **Count of Range Sum (`LC 327`)** | `💤 T3` | Prefix sums (include `0`!) + merge sort or compressed BIT `[s - hi, s - lo]` |
| **Falling Squares / Range Module (`LC 699`/`715`)** | `💤 T3` | Coordinate-compressed lazy segment tree (`max` / `assign`) |

## 7. Takeaways & Connections

- **Pick the lightest structure that fits:** Static sums $\to$ Prefix Sum (`⚡ T1`), static `min`/`max` $\to$ Sparse Table, offline pair relations $\to$ Merge Sort (`🎯 T2`), dynamic point sum $\to$ Fenwick Tree, dynamic `min`/`max` or range updates $\to$ Iterative / Lazy Segment Tree (`💤 T3` at L3, `🎯 T2` at L4+).
- **Fenwick non-negotiables:** Always 1-index (`0 & -0 == 0` loops forever), pass **deltas** rather than replacement values, coordinate-compress sparse inputs, and reserve Fenwick for invertible ops (`+`, `^`).
- **Offline beats trees:** Before building a dynamic segment tree in an interview, check if sorting events + sweeping or merge sort eliminates the tree completely.
- **Next & Practice:** [Arrays (Prefix Sums & Difference Array)](../02-data-structures/01-array.md) · [01-sorting.md](01-sorting.md) · [04-binary-search.md](04-binary-search.md) · [10-union-find.md](10-union-find.md) · [Heaps (Skyline & Median)](../02-data-structures/10-heap.md) · [Range Queries Practice](../04-practice/algorithms/15-range-queries.md) · [Range Queries Lab (`06_strings_bits_range_queries.py`)](../labs/06_strings_bits_range_queries.py)
