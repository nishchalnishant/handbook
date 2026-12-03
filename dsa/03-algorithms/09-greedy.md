---
module: "03 — Algorithms"
topic: "Greedy Algorithms, Intervals & Sweep Line"
subtopic: "Greedy Choice Property, Exchange Arguments, Interval Scheduling, Sweep Line, Jump Reach, Circular Circuits, and Heap Greedy"
prerequisites: ["01-sorting.md"]
difficulty: "intermediate"
tags: ["algorithms", "greedy", "intervals", "sweep-line", "heap", "exchange-argument"]
status: "unread"
---
# Greedy Algorithms, Intervals & Sweep Line

```mermaid
flowchart TD
    IN["Optimization Problem"] --> Q1{"Can a local choice block a better global combo?"}
    Q1 -->|"Yes (Counterexample Found)"| DP["Switch to DP or Backtracking"]
    Q1 -->|"No (Exchange / Stays-Ahead Proof)"| Q2{"What is the problem shape?"}
    Q2 -->|"Intervals: Merge / Max Overlap"| S1["Sort by Start / Sweep Line Events"]
    Q2 -->|"Intervals: Max Kept / Min Arrows"| S2["Sort by End Time (Earliest Finish)"]
    Q2 -->|"Reach / Circular Deficit"| S3["Single Linear Scan (Farthest / Tank Reset)"]
    Q2 -->|"Dynamic Pool / Unlocking Items"| S4["Sort + Priority Queue (Min/Max Heap)"]
```

## 1. The Problem & Intuition

Exhaustive optimization over $N$ decisions explores up to $2^N$ combinations, and dynamic programming spends $O(N^2)$ time tabulating subproblem states so it never misses a delayed payoff. Whenever you can prove that taking the locally best choice right now *never* forecloses a globally optimal continuation, you can discard backtracking and DP tables altogether and decide in a single pass—usually $O(N)$ or $O(N \log N)$ after sorting.

Think of greedy like driving at night with high beams: if reaching mile 10 automatically lets you reach every rest stop before mile 10, you never need to record *how* you arrived there; you only track the farthest mile your headlights can reach. The catch is that greedy looks seductively right on problems where it is silently wrong. For example, making change for `6` with coins `[1, 3, 4]` causes a greedy algorithm to grab `4 + 1 + 1` (3 coins), missing the optimal `3 + 3` (2 coins) because taking `4` immediately locked out the better pair. Before writing a line of greedy code in an interview, your very first move is trying to break your own rule with a three-element counterexample.

## 2. First-Principles Mechanics & Proofs

A greedy algorithm is valid only when two structural properties hold simultaneously: **optimal substructure** (an optimal solution contains optimal solutions to its remaining subproblems) and the **greedy choice property** (some globally optimal solution actually starts with the greedy choice). In Senior and Staff interviews, intuition is not enough—you are expected to justify *why* your greedy rule cannot miss a better answer using one of two proof templates:

1. **Exchange Argument (The Gold Standard):** Suppose an optimal solution $O$ disagrees with your greedy algorithm at the first differing choice, picking $x$ instead of the greedy choice $g$. Prove that swapping $x \to g$ inside $O$ preserves feasibility and does not worsen the objective. In *Activity Selection / Non-overlapping Intervals*, if $O$ picks an interval $x$ whose end time is later than the earliest-ending interval $g$, replacing $x$ with $g$ ends *earlier*, so $g$ cannot collide with any later interval in $O$—leaving the count unchanged and valid.
2. **Greedy Stays Ahead:** Define a progress metric after $k$ steps and show by induction that the greedy partial solution is always at least as far along as any competing solution. In *Jump Game*, at every index $i$, tracking `farthest` covers a strict superset of positions reachable by any sequence of jumps of length $\le k$. *(Formally, problems whose feasible sets form a Matroid—such as Kruskal's MST—also guarantee greedy optimality.)*

### Interval & Sweep Line Mechanics

Almost half of interview greedy problems boil down to intervals `[start, end]`. In arbitrary order, checking pairwise overlaps requires $O(N^2)$ comparisons; sorting reveals adjacency so one $O(N)$ pass suffices. Notice how the **sort key and boundary operator flip the problem completely**:

| Problem Shape | Sort Key / Structure | Boundary Rule (`[1,2], [2,3]`) | Why This Key Works |
|---|---|---|---|
| **Merge / Insert Intervals** `⚡ T1` | Sort by `start` ascending | `s <= prev_end` merges (touching overlaps) | Adjacent starts guarantee any mergeable interval meets `out[-1]` |
| **Max Concurrent / Min Rooms** `🎯 T2` | Sweep events `(t, ±1)` or min-heap of ends | Process `(t, -1)` **before** `(t, +1)` | Leaving a room at time $t$ frees it before the next meeting starts at $t$ |
| **Remove Fewest / Max Kept** `🎯 T2` | Sort by `end` ascending | Overlap iff `s < last_end` (strict) | Earliest finish leaves maximum remaining timeline for future intervals |
| **Min Arrows to Burst Balloons** `🎯 T2` | Sort by `end` ascending | New arrow iff `s > arrow_pos` (strict) | Shooting at earliest end pops all overlapping balloons; touching shares 1 arrow |
| **Static Range Adds (Car Pooling)** `🎯 T2` | Difference array (`+v` at `s`, `-v` at `e`) | Sweep sorted timestamps or array indices | Avoids building intervals; one prefix sum yields peak occupancy |

### Greedy vs. Alternatives & Production Scaling

| Pattern | Time | Space | When Correct / Production Angle |
|---|---|---|---|
| **Single-Pass Greedy** (`Jump Game`, `Gas Station`) | $O(N)$ | $O(1)$ | Running invariant (`farthest` or deficit reset) strictly dominates alternatives |
| **Sort-Based Greedy** (`Intervals`, `Partition Labels`) | $O(N \log N)$ | $O(1)$ to $O(N)$ | Sorting once exposes monotonic order; partition cuts extend to `last[ch]` |
| **Two-Pass Greedy** (`Candy`) | $O(N)$ | $O(N)$ | Left-neighbor and right-neighbor constraints are independent; merge via `max` |
| **Priority-Queue Greedy** (`IPO`, `Refueling`, `Sticks`) | $O(N \log N)$ | $O(N)$ | Candidate pool unlocks dynamically as capacity/capital grows, or online streaming |
| **Dynamic Programming** (`0/1 Knapsack`, `Coin Change`) | $O(N \cdot W)$ | $O(W)$ | Counterexample breaks greedy choice; must carry subproblem states |

At distributed scale, offline sorting gives way to **online greedy** with a min-heap (streaming interval scheduling), **Longest Processing Time (LPT)** greedy for multi-machine makespan scheduling, and **Borůvka's parallel MST** where each component picks its lightest outgoing edge concurrently.

## 3. Worked Step-by-Step Trace

### Trace A: Interval Scheduling — Why Start Sort Fails & End Sort Wins

Consider `intervals = [[1, 10], [2, 3], [4, 5], [6, 7]]` where we want the **minimum removals** to make the rest non-overlapping:
- **Start-time sort failure:** Sorted order is `[1, 10], [2, 3], [4, 5], [6, 7]`. Keeping `[1, 10]` forces `last_end = 10`, which collides with all three remaining short intervals—giving `3` removals (keeping only `1`!).
- **End-time sort (`[[2, 3], [4, 5], [6, 7], [1, 10]]`):** Start with `last_end = 3`, `kept = 1`:
  1. `[4, 5]`: `4 >= 3` -> keep, `last_end = 5`, `kept = 2`.
  2. `[6, 7]`: `6 >= 5` -> keep, `last_end = 7`, `kept = 3`.
  3. `[1, 10]`: `1 < 7` -> overlaps, drop (`removals = 1`).
  Result: `1` removal (`3` kept).

### Trace B: Jump Game II (`nums = [2, 3, 1, 1, 4]`) & Gas Station (`gas = [1,2,3,4,5], cost = [3,4,5,1,2]`)

For **Jump Game II**, we do not jump inside every `i`; we expand the BFS-like frontier `farthest` across the current jump's reach `[0..current_end]` and increment `jumps` only when `i == current_end` (scanning `0 .. len(nums) - 2`):

| Step `i` | `nums[i]` | `farthest = max(farthest, i + nums[i])` | `i == current_end`? | `jumps` | New `current_end` |
|---|---|---|---|---|---|
| `0` | `2` | `max(0, 0+2) = 2` | Yes (`0 == 0`) | `1` | `2` |
| `1` | `3` | `max(2, 1+3) = 4` | No (`1 != 2`) | `1` | `2` |
| `2` | `1` | `max(4, 2+1) = 4` | Yes (`2 == 2`) | `2` | `4` |
| `3` | `1` | `max(4, 3+1) = 4` | No (`3 != 4`) | `2` | `4` |

Loop stops before index `4` (`len - 1`) and returns **`2` jumps** (`0 -> 1 -> 4`).

For **Gas Station**, the per-station net deltas are `diff = [1-3, 2-4, 3-5, 4-1, 5-2] = [-2, -2, -2, +3, +3]`. Total `sum(diff) = 0 >= 0`, so a solution must exist:
- `i=0`: `tank = -2 < 0` -> cannot start at `0`, reset `start = 1, tank = 0`.
- `i=1`: `tank = -2 < 0` -> reset `start = 2, tank = 0`.
- `i=2`: `tank = -2 < 0` -> reset `start = 3, tank = 0`.
- `i=3`: `tank = +3`, `i=4`: `tank = +6`. Loop finishes -> `start = 3`.
Why didn't we re-test starting at intermediate stations if a failure happened later? Because any intermediate station $m \in [start, i]$ was entered from `start` with `tank >= 0`; starting fresh at $m$ with `tank = 0` gives *less or equal* fuel, so it would also run dry at or before $i$!

## 4. Minimal Code Pattern

```python
import heapq
from collections import Counter


def erase_overlap_intervals(intervals: list[list[int]]) -> int:
    if not intervals:
        return 0
    intervals.sort(key=lambda x: x[1])  # sort by END time
    removals = 0
    last_end = intervals[0][1]
    for s, e in intervals[1:]:
        if s < last_end:  # touching [1,2] & [2,3] does not overlap
            removals += 1
        else:
            last_end = e
    return removals


def min_arrows_to_burst_balloons(points: list[list[int]]) -> int:
    if not points:
        return 0
    points.sort(key=lambda x: x[1])
    arrows = 1
    arrow_pos = points[0][1]
    for start, end in points[1:]:
        if start > arrow_pos:  # strict > because touching pops on same arrow
            arrows += 1
            arrow_pos = end
    return arrows


def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:
    intervals.sort(key=lambda x: x[0])  # sort by START time
    out = [list(intervals[0])]
    for s, e in intervals[1:]:
        if s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out


def min_meeting_rooms(intervals: list[list[int]]) -> int:
    events: list[tuple[int, int]] = []
    for s, e in intervals:
        events.append((s, 1))
        events.append((e, -1))
    events.sort()  # (t, -1) precedes (t, 1): room frees before next starts
    cur = best = 0
    for _, delta in events:
        cur += delta
        best = max(best, cur)
    return best


def can_jump(nums: list[int]) -> bool:
    farthest = 0
    for i, jump in enumerate(nums):
        if i > farthest:
            return False
        farthest = max(farthest, i + jump)
    return True


def jump_min(nums: list[int]) -> int:
    jumps = current_end = farthest = 0
    for i in range(len(nums) - 1):
        farthest = max(farthest, i + nums[i])
        if i == current_end:
            jumps += 1
            current_end = farthest
    return jumps


def can_complete_circuit(gas: list[int], cost: list[int]) -> int:
    if sum(gas) < sum(cost):
        return -1
    tank = start = 0
    for i in range(len(gas)):
        tank += gas[i] - cost[i]
        if tank < 0:
            start = i + 1
            tank = 0
    return start


def least_interval(tasks: list[str], n: int) -> int:
    if n == 0:
        return len(tasks)
    freq = Counter(tasks)
    max_freq = max(freq.values())
    count_max = sum(1 for f in freq.values() if f == max_freq)
    min_slots = (max_freq - 1) * (n + 1) + count_max
    return max(min_slots, len(tasks))


def candy(ratings: list[int]) -> int:
    n = len(ratings)
    candies = [1] * n
    for i in range(1, n):
        if ratings[i] > ratings[i - 1]:
            candies[i] = candies[i - 1] + 1
    for i in range(n - 2, -1, -1):
        if ratings[i] > ratings[i + 1]:
            candies[i] = max(candies[i], candies[i + 1] + 1)
    return sum(candies)


def partition_labels(s: str) -> list[int]:
    last = {ch: i for i, ch in enumerate(s)}
    partitions: list[int] = []
    start = end = 0
    for i, ch in enumerate(s):
        end = max(end, last[ch])
        if i == end:
            partitions.append(end - start + 1)
            start = i + 1
    return partitions


def find_maximized_capital(k: int, w: int, profits: list[int], capital: list[int]) -> int:
    projects = sorted(zip(capital, profits))  # unlock order by required capital
    max_heap: list[int] = []
    i, n = 0, len(projects)
    for _ in range(k):
        while i < n and projects[i][0] <= w:
            heapq.heappush(max_heap, -projects[i][1])
            i += 1
        if not max_heap:
            break
        w += -heapq.heappop(max_heap)
    return w
```

Full worked solutions for interval coverage (`Video Stitching`, `Minimum Taps`), heap-based greedy (`Reorganize String`, `Min Cost to Connect Sticks`, `Minimum Refueling Stops`), and two-pointer / sorting greedy (`Boats to Save People`, `Two City Scheduling`, `Queue Reconstruction by Height`) live in [Greedy Practice Problems](../04-practice/algorithms/09-greedy.md).

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Wrong interval sort key** | Passes small samples, fails nested/long-early cases | Sorting by `start` when maximizing non-overlapping intervals | Sort by `end` for scheduling/arrows; sort by `start` for merging/covering |
| **Touch boundary `>` vs `>=`** | Off-by-1 error on touching intervals `[1,2], [2,3]` | Mixing up inclusive vs exclusive overlap specs | Check `[1,2],[2,3]`: Merge uses `s <= end`; Removals uses `s < end`; Arrows uses `s > pos` |
| **Sweep tie-breaking order** | Room count inflated by 1 at exact boundary | Sorting `(t, +1)` before `(t, -1)` | Use `-1` for departures and `+1` for arrivals so tuples sort departures first |
| **Missing `len(tasks)` cap** | Task Scheduler returns smaller value than total tasks | Plenty of distinct tasks fill every idle slot and overflow frame | Always return `max((max_f - 1) * (n + 1) + count_max, len(tasks))` |
| **Single-pass `Candy`** | Wrong sums on descending slopes or V-valleys | Left and right rating rules are independent | Use two passes (`L->R`, then `R->L` with `max(...)`) |
| **Greedy applied to DP problem** | Fails `0/1 Knapsack` or `Coin Change([1,3,4], 6)` | Local optimum blocks globally superior combination | Construct a 3-item counterexample first; switch to DP if greedy fails |

**What breaks first in interviews:** Candidates skip validating touching boundaries (`[1,2],[2,3]`) or forget that `Jump Game II` must stop its loop at `len(nums) - 2`—iterating through `len(nums) - 1` triggers an extra spurious jump right as you land on the finish line (`i == current_end == n - 1`).

## 6. Interview Angles

### Q1 [Easy]: Why do we sort by `end` time for *Non-overlapping Intervals* but by `start` time for *Merge Intervals* (and *Video Stitching*)?
- **Answer:** In *Non-overlapping Intervals*, every kept interval eliminates future contenders only until its finish line; picking the earliest-finishing interval strictly dominates any later-finishing interval via the exchange argument. In *Merge Intervals* and *Video Stitching*, we must ensure no gap opens at the left frontier: sorting by `start` lets us inspect every interval that begins at or before our current covered endpoint and push that endpoint as far right as possible.
- **Cross-questions to expect:**
  - *What happens on `[1, 2], [2, 3]` in `Merge`, `Non-overlapping Intervals`, and `Minimum Arrows`?* -> `Merge` combines them (`<=`), `Non-overlapping` keeps both (`<`), and `Minimum Arrows` pops both with one arrow (`>` triggers new arrow only when `s > arrow_pos`).
- **Trap:** Copying `s <= prev_end` blindly across all three problems without reading whether touching endpoints count as overlapping.

### Q2 [Medium]: In *Gas Station*, why can `start` jump straight from `0` to `i + 1` instead of trying `1, 2, ..., i`? And why does `sum(gas) >= sum(cost)` guarantee a valid circuit?
- **Answer:** When starting at `s` and running negative at station `i`, every intermediate station $m \in (s, i]$ had `tank >= 0` upon arrival. Restarting from $m$ with `tank = 0` yields even less gas at every subsequent stop, guaranteeing failure at or before `i`, so no index in `[s, i]` can work. Furthermore, if `sum(gas) >= sum(cost)`, any negative-sum prefix `[0..k]` must be compensated by a positive-sum suffix `[k+1..n-1]`; resetting after the final deficit leaves a suffix whose cumulative surplus exceeds the preceding deficit.
- **Cross-questions to expect:**
  - *What if multiple starting points exist?* -> Problem constraints guarantee a unique start when total surplus is zero or minimum index is picked right after the last deficit reset.
- **Trap:** Writing an $O(N^2)$ simulation starting at every station where `gas[i] >= cost[i]`—that still degrades to $O(N^2)$ on inputs like `[1,1,1,...,1000]`.

### Q3 [Hard]: How do *IPO (Maximize Capital)* and *Minimum Refueling Stops* share the exact same dynamic greedy pattern, and how do you prove it?
- **Answer:** Both problems unlock candidates incrementally as a threshold (`capital` or `distance`) advances. By sorting candidates by their unlock threshold (`capital[i]` or `station_pos[i]`) and pushing every newly unlocked candidate's reward (`profit` or `fuel`) into a **max-heap**, we defer choosing until we actually need the next boost, then greedily pop the largest reward available. By an exchange argument, taking any smaller unlocked reward now can never unlock more future options than taking the maximum reward—so swapping in the heap's max always preserves validity and reaches equal or higher capacity in equal or fewer steps.
- **Cross-questions to expect:**
  - *What is the complexity of `IPO` vs `Minimum Refueling Stops`?* -> Sorting + pushing/popping each element once gives $O(N \log N)$ time and $O(N)$ space for both.
  - *How does `Task Scheduler` fail if you forget `len(tasks)`?* -> With `tasks = [A,B,C,D,E,F], n = 1`, the frame formula gives `(1-1)*(2) + 6 = 6`, whereas `tasks = [A,A,B,B,C,C,D,D], n = 1` gives `(2-1)*2 + 2 = 4 < 8`; `max(..., len(tasks))` handles overflowed frames with zero idle slots.
- **Trap:** Pushing all stations/projects into the max-heap upfront without gating by reachability/affordability, or using `min(len(tasks), formula)` instead of `max(...)`.

### Quick Problem Trigger Table

| Problem | Click Moment | Core Logic & Gotcha |
|---|---|---|
| **Assign Cookies** / **Max Units on Truck** `[E]` | Match smallest or load richest | Sort & two pointers (`Assign Cookies`); sort units/box desc & clamp last batch |
| **Lemonade Change** `[E]` | Give `\$5`/`\$10` change | Always spend `\$10 + \$5` before `\$5 + \$5 + \$5` for `\$20` bills (`\$5` is more flexible) |
| **Boats to Save People** `[M]` | Pair at most 2 per boat $\le$ limit | Sort; pair lightest + heaviest if sum $\le$ limit, else heaviest rides alone |
| **Two City Scheduling** `[M]` | Half go to A, half to B | Sort by `cost_A - cost_B`; first `N` go to A, last `N` to B |
| **Queue Reconstruction by Height** `[M]` | `(h, k)` pairs | Sort `(-h, k)`; insert each person at index `k` (shorter elements added later don't shift taller counts) |
| **Score After Flipping Matrix** `[M]` | Maximize binary row sums | Flip row if MSB is 0; then flip column if `zeros > ones` |
| **Wiggle Subsequence** `[M]` | Longest alternating slopes | Count direction flips in $O(N)$ single pass (no $O(N^2)$ DP needed) |
| **Car Pooling** `[M]` | Trips vs capacity $C$ | Difference array on stops; check running prefix never exceeds $C$ |
| **Connect Sticks / Reorganize String** `[M]` | Merge smallest / avoid adjacent | Min-heap merge two smallest (`Huffman`); max-heap + 1-step cooldown wait |

## 7. Takeaways & Connections

- **Never assume greedy:** Test every greedy rule against a 3-element counterexample; if a locally optimal pick can block a globally better combination, switch to DP.
- **Exchange argument & stays-ahead:** Practice stating your 2-sentence proof aloud before coding; sorting key (`start` vs `end`) and strict vs non-strict boundary (`<` vs `<=` vs `>`) decide interval correctness.
- **Dynamic greedy = sort + heap:** Whenever candidates unlock monotonically over time or capital, sort by unlock threshold and select greedily from a max-heap.
- **Next & Practice:** [01-sorting.md](01-sorting.md) · [08-dynamic-programming.md](08-dynamic-programming.md) · [Arrays (Difference Array)](../02-data-structures/01-array.md) · [Greedy Practice Problems](../04-practice/algorithms/09-greedy.md) · [Python Greedy Pattern Code](../solutions/Coding%20patterns/Greedy/readme.md) · [Pattern Master Sheet](../05-review/01-pattern-sheet.md)
