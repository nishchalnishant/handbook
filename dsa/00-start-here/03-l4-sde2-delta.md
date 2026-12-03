---
module: "00 — Start Here & Track Strategy"
topic: "Google L4 & Amazon SDE-2 Delta"
subtopic: "Tier promotions, 35 gap problems, Amazon SDE-2 loop & LP integration, 6-week schedule, and follow-up chains"
prerequisites: ["01-roadmap.md", "02-round-cheatsheet.md"]
difficulty: "intermediate"
tags: ["l4-google", "amazon-sde2", "roadmap", "delta", "leadership-principles"]
status: "unread"
---
# Google L4 & Amazon SDE-2 Delta — Mid-Level Upgrade Layer

Everything in the [Google L3 Roadmap](01-roadmap.md) remains your foundation because mid-level loops draw from the exact same data-structure and algorithm pool. What changes at **Google L4** and **Amazon SDE-2** (roughly 3–5 years of experience) is **speed, follow-up depth, design-a-data-structure composition, and behavioral ownership**. You are no longer graded only on whether you can solve a Medium problem—you are graded on solving the base problem cleanly in ~20–25 minutes so you have room for constraint changes, scale pivots, and trade-off discussions.

```mermaid
flowchart LR
    BASE["L3 Foundation (T1 Reflexes)"] --> BAR["Mid-Level Delta (Speed + Follow-Up Chains)"]
    BAR --> G["Google L4 (Design-a-DS, Grid Dijkstra, Intervals, L4 DP)"]
    BAR --> A["Amazon SDE-2 (Working Code + System Design + 16 LPs)"]
```

---

## 1. What Actually Changes at Google L4 & Amazon SDE-2

| Dimension | L3 Bar | Google L4 Bar | Amazon SDE-2 Bar |
|---|---|---|---|
| **Loop Structure** | 4–5 DSA rounds + 1 Googliness | 4–5 DSA rounds (deep follow-up chains) + Googliness (no HLD until L5) | 2 Coding rounds + 1 System Design round + 1–2 dedicated LP behavioral rounds |
| **Coding Pacing** | Solve one Medium cleanly in 35–45 min | Solve base Medium in ~20–25 min, then absorb 1–2 harder follow-ups | Solve 1–2 Mediums cleanly in 45 min; clean working $O(N \log N)$ beats broken $O(N)$ |
| **Ambiguity & Trade-offs** | Clarify basic edge cases | Deliberately underspecified prompts; volunteer time/space trade-offs unprompted | Explicitly discuss trade-offs; interviewers look for *Dive Deep* and *Ownership* during coding |
| **Code Quality** | Correct and readable | Modular helper functions, clear naming, testable structure | Clean production-style code, descriptive names, proactive edge-case walk-through |
| **Topic Emphasis** | BFS/DFS, Window, BS, Heaps | + **Design-a-DS (`⚡ T1`)**, **Grid Dijkstra (`⚡ T1`)**, **Intervals (`⚡ T1`)**, **DP (`⚡ T1`)** | Strong focus on Medium arrays, trees, graphs, heaps, DP, and System Design; skip Bitmask/Digit DP, Segment/Fenwick, KMP/Z |
| **Behavioral Signal** | Collaboration & learning | Scope, ownership, handling disagreement, influencing without authority | **16 Leadership Principles (LPs)** with 2 layers of deep follow-up probing per story |

**Still out of scope at Google L4 and Amazon SDE-2:** Segment Trees / Fenwick (BIT) implementation, Tarjan SCC/bridges implementation, Bitmask DP, Digit DP, Game Theory DP, Max Flow, Manacher, and Suffix Automata. For Google L4, know that Segment Trees and Bellman-Ford exist conceptually; for Amazon SDE-2, keep focus tightly on core LeetCode Mediums plus System Design. (Companion code drills live in the [Amazon SDE-2 Revision Suite](../amazon-sde2-revision/README.md).)

**Hard-round companies (Meta E5, HFT, competitive-leaning teams):** Promote `💤 T3` material to `🎯 T2`—specifically [Range Queries](../03-algorithms/15-range-queries.md), [DP Patterns](../03-algorithms/08-dynamic-programming.md), and [Bit Manipulation](../03-algorithms/13-bit-manipulation.md).

---

## 2. Amazon SDE-2 Loop & Leadership Principles (LP) Integration

Amazon evaluates **correctness, code quality, communication, and LP signal** simultaneously in every round. Silent perfect code fails if you do not narrate trade-offs, and an impressive System Design fails if you hand-wave operational ownership or metrics.

### Amazon 5-Step Coding Flow

1. **Clarify & Understand (2–3 min):** Restate the prompt, verify empty/negative/duplicate assumptions, and confirm output on one small example.
2. **State the Brute Force (1–2 min):** Name the naive $O(N^2)$ baseline so the interviewer knows you have a working anchor.
3. **Align on Optimal Plan (5–8 min):** State the pattern and Big-O, then ask explicitly: *"I'll solve this with a hash map in $O(N)$ time and $O(N)$ space—does that approach work?"*
4. **Implement Cleanly (15–20 min):** Prefer working, bug-free $O(N \log N)$ code over a fragile $O(N)$ optimization; use helper stubs (`def helper(): ...`) to keep momentum.
5. **Dry Run & Proactively Extend (3–5 min):** Catch your own boundary bugs before the interviewer points them out, then note a natural follow-up (streaming input or $O(1)$ space).

### High-Frequency Amazon Leadership Principles (SDE-2 Focus)

Prepare 5–6 versatile engineering stories mapped to multiple LPs, each with **two layers of "tell me more" follow-up detail** (technical root cause, alternatives rejected, and quantified outcome). Full STAR+L templates live in [Behavioral, Googliness & Amazon LPs](../06-behavioral/BEHAVIORAL_GOOGLINESS.md).

| Leadership Principle | What SDE-2 Interviewers Probe |
|---|---|
| **Ownership** | Stepping outside your ticket/team boundary to fix systemic reliability or product debt |
| **Dive Deep** | Tracing an ambiguous production bug or latency spike to a non-obvious root cause using metrics/logs |
| **Have Backbone; Disagree and Commit** | Pushing back respectfully with data, then aligning 100% once the final call is made |
| **Deliver Results** | Shipping high-impact work on time despite shifting constraints or blockers |
| **Bias for Action** | Making a reversible two-way-door decision quickly with incomplete information |
| **Invent and Simplify** | Eliminating accidental complexity or manual toil rather than adding another layer |
| **Are Right, A Lot** | Making sound architectural calls under uncertainty and acknowledging when data disproved an assumption |
| **Customer Obsession & Highest Standards** | Raising quality bars (latency, tests, UX) before customers feel the pain |

---

## 3. Tier Promotions (Google L3 $\to$ Google L4)

Update your mental priority table when stepping up from L3 to L4:

| Topic | L3 Tier | L4 Tier | Why It Promotes |
|---|---|---|---|
| **Dynamic Programming (1D, Grid, String)** | `🎯 T2` | `⚡ T1` | Appears directly or as a follow-up escalation in most L4 loops |
| **Dijkstra (including Grid Dijkstra)** | `🎯 T2` | `⚡ T1` | *Path With Minimum Effort* and *Swim in Rising Water* are classic Google L4 prompts |
| **Intervals & Sweep Line** | `🎯 T2` | `⚡ T1` | *My Calendar I/II* and difference-array sweeps test off-by-one precision |
| **Design-a-Data-Structure** | `🎯 T2` (LRU) | `⚡ T1` | Composing two structures under $O(1)$/$O(\log N)$ invariants is a signature L4 filter |
| **String Parsing & Simulation** | `🎯 T2` | `⚡ T1` | *Text Justification* and *Basic Calculator II* test clean decomposition under messy specs |
| **Monotonic Stack (Contribution)** | `🎯 T2` | `🎯 T2` | Add *Sum of Subarray Minimums* and *Car Fleet* |
| **Binary Search on Answer** | `⚡ T1` | `⚡ T1` | Same pattern, harder feasibility checks (*Split Array Largest Sum*) |

---

## 4. Gap Problems Beyond the L3 Track (`L4 / SDE-2`)

### 4.1 Design-a-Data-Structure `⚡ T1` — The Biggest L3 $\to$ L4 Gap

The unifying principle behind every design problem is **composition**: pair two structures so each covers the other's slow operation, and keep both synchronized on every mutation. Full implementations live in [Design a Data Structure](../02-data-structures/12-design-a-data-structure.md) and [Design Practice](../04-practice/data-structures/12-design.md).

- **Insert Delete GetRandom O(1)** (`⚡ T1` · Medium): Dynamic array (for $O(1)$ random index) + `val -> idx` hash map; delete by swapping the target with the last element and popping. Update the moved element's index *before* deleting the victim.
- **LFU Cache** (`⚡ T1` · Hard): `key -> node` hash map + `freq -> DoublyLinkedList` buckets + `min_freq` pointer.
- **Random Pick with Weight** (`⚡ T1` · Medium): Prefix-sum array + `bisect_left` over `[1, total]`.
- **Design Hit Counter** (`⚡ T1` · Medium): Timestamp deque evicting `< t - 300`; high-traffic follow-up uses a 300-slot circular buffer `(timestamp, count)`.
- **Snapshot Array** (`🎯 T2` · Medium): Store `[(snap_id, val)]` per index and binary search `snap_id` on `get` instead of copying the full array.
- **Stock Price Fluctuation** (`🎯 T2` · Medium): Latest-price hash map + min-heap and max-heap using **lazy deletion** (validate heap top against the map on pop).
- **Peeking Iterator / Flatten Nested List Iterator** (`🎯 T2` · Medium): Cache one lookahead item, or maintain a stack of iterators flattened lazily inside `hasNext()`.
- **Logger Rate Limiter** (`💤 Warm-up` · Easy): `message -> last_timestamp` map as a 5-minute warm-up.

### 4.2 Intervals & Sweep Line `⚡ T1`

Full walkthroughs live in [Greedy & Intervals](../03-algorithms/09-greedy.md) and [Greedy Practice](../04-practice/algorithms/09-greedy.md).

- **Insert Interval** (`⚡ T1` · Medium): Three linear phases (strictly before, merge overlapping, strictly after)—no re-sort needed.
- **Interval List Intersections** (`⚡ T1` · Medium): Two pointers yielding `[max(s1, s2), min(e1, e2)]` when valid; advance whichever interval ends first.
- **My Calendar I / II** (`⚡ T1` · Medium): I checks `start < e and s < end`; II tracks pairwise `overlaps` separately so a third booking fails only against `overlaps`; III generalizes to a sweep-line diff map.
- **Employee Free Time** (`🎯 T2` · Hard): Flatten + sort intervals (or $K$-way heap merge); gaps between merged intervals are free windows.
- **Car Pooling** (`🎯 T2` · Medium): Difference array `+passengers` at pickup, `-passengers` at drop-off, then prefix-scan against capacity.

### 4.3 Hard Graphs & Grid Dijkstra `⚡ T1`

Full walkthroughs live in [Graph Algorithms](../03-algorithms/11-graph-algorithms.md), [Graph Practice](../04-practice/data-structures/11-graph.md), and [Matrix Practice](../04-practice/data-structures/04-matrix.md).

- **Longest Increasing Path in a Matrix** (`⚡ T1` · Hard): DFS + memoization; strict inequality makes the grid an implicit DAG, eliminating cycles and `visited` sets.
- **Network Delay Time / Path With Minimum Effort / Swim in Rising Water** (`⚡ T1` · Medium–Hard): Implement Dijkstra cold from memory (`(cost, node)` min-heap + stale-entry skip).
- **Cheapest Flights Within K Stops** (`⚡ T1` · Medium): Stop limit invalidates Dijkstra's greedy finality; run $K + 1$ Bellman-Ford relaxations from a copy of the previous round's distances.
- **Snakes and Ladders** (`🎯 T2` · Medium): Boustrophedon `square -> (row, col)` decoding + unweighted BFS.
- **Bus Routes** (`🎯 T2` · Hard): Model **bus routes** (not stops) as BFS nodes because the objective counts buses taken.
- **Word Ladder II** (`🎯 T2` · Hard): Run BFS to record first-level `parents`, then backtrack paths from target to source.

### 4.4 String Parsing, Contribution Monotonic Stack, Randomization & L4 DP

- **String Parsing (`⚡ T1`):** *Text Justification* (left-heavy space distribution `total // gaps` + `total % gaps`), *Basic Calculator II*, *Decode String*, *Atoi* (`🎯 T2`), and *Valid Number* (`🎯 T2` state flags). See [String Practice](../04-practice/data-structures/03-string.md).
- **Contribution Monotonic Stack (`🎯 T2`):** *Sum of Subarray Minimums* (`left_dist * right_dist * a[i]` with strict `<` on one side and `<=` on the other) and *Car Fleet*. See [Stack Practice](../04-practice/data-structures/05-stack.md).
- **Randomization (`🎯 T2`):** *Reservoir Sampling* (keep item $i$ with probability $1/i$) and *Fisher–Yates Shuffle* (`n!` uniform outcomes vs biased $n^n$).
- **L4 DP (`🎯 T2`):** *Maximum Profit in Job Scheduling* (sort by end time + `bisect` inside DP) and *Partition to K Equal Sum Subsets* (bucket backtracking + symmetry pruning). See [DP Practice](../04-practice/algorithms/08-dynamic-programming.md).

---

## 5. L4 / SDE-2 6-Week Schedule & Follow-Up Drills

Weeks 1–4 follow the [L3 Roadmap](01-roadmap.md) with two upgrades: promote **DP to Tier 1** starting Week 3, and **implement Dijkstra cold in Week 1**. Then run Weeks 5–6:

| Week | Focus | Execution |
|---|---|---|
| **Week 5** | Design-a-DS (§4.1), Intervals (§4.2), and String Parsing (§4.4) | One 45-minute timed mock mid-week; narrate mutation-sync order explicitly |
| **Week 6** | Hard Graphs (§4.3), Contribution Stack, L4 DP, and **Follow-Up Drills** | Complete 3 timed chain mocks from [Interview Judgment](../05-review/03-interview-judgment.md#l4-sde-2-mock-rounds--follow-up-chains) |

Every mid-level solve should immediately be followed by this follow-up drill aloud:

| Base Problem | Standard Follow-Up Chain |
|---|---|
| **Two Sum** | Sorted input (two pointers) $\to$ data arrives as a stream (design class) $\to$ count pairs |
| **Kth Largest** | Stream (size-$K$ heap class) $\to$ distributed shards (per-shard heaps + merge) |
| **Merge Intervals** | Online arrivals (*My Calendar I/II*) $\to$ max concurrent overlap (sweep line / diff array) |
| **Number of Islands** | Huge sparse grid (hash set of land) $\to$ dynamic land additions (Union-Find, *Islands II*) |
| **LRU Cache** | Frequency eviction (*LFU*) $\to$ thread safety (discuss coarse vs read-write locks, don't code) |
| **Word Search** | Many words at once (Trie + grid DFS, *Word Search II*) $\to$ prune matched Trie leaves |
| **Course Schedule** | Return build order (*II*) $\to$ minimum parallel semesters (level-by-level Kahn's) |

---

## 6. Behavioral Delta at L4 / SDE-2

Use the same story bank in [Behavioral, Googliness & Amazon LPs](../06-behavioral/BEHAVIORAL_GOOGLINESS.md), upgraded from *"I completed my ticket well"* to **scope, architectural ownership, and cross-person impact**. Ensure at least three stories demonstrate:

1. **Driving a decision through disagreement** using data or a prototype.
2. **Owning an outage or failure end-to-end** (detection, root cause, mitigation, and permanent guardrail).
3. **Influencing without authority** across peers, senior engineers, or partner teams.

**Next step:** Review [SDE-3 & Senior Delta](04-senior-delta.md) if targeting Senior loops, or drill the graded follow-up chains in [Interview Judgment](../05-review/03-interview-judgment.md).
