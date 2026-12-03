---
module: "05 — Review & Interview Judgment"
topic: "Interview Judgment & Mock Rounds"
subtopic: "Reasoning tools, commit-vs-pivot rules, hint decoding, scripted bug recovery, 25-problem mock sets, and senior follow-up chains"
prerequisites: ["../01-foundations/01-how-to-think.md", "../00-start-here/02-round-cheatsheet.md"]
difficulty: "advanced"
tags: ["interview-judgment", "proofs", "counterexamples", "mocks", "senior", "l4", "follow-ups"]
status: "unread"
---
# Interview Judgment — Reasoning Tools, Live Decisions & Mock Rounds

[How to Think](../01-foundations/01-how-to-think.md) teaches you how to derive patterns from waste, and the [Round Cheatsheet](../00-start-here/02-round-cheatsheet.md) sets your 45-minute clock. Yet candidates with solid pattern knowledge still fail interviews because of **live judgment errors**: coding an unverified hunch at minute 8, defending a broken assumption when the interviewer hints at an edge case, or abandoning a viable approach out of anxiety at minute 22.

This guide trains both sides of interview execution: **Part A** installs pre-code verification tools (experimental examples, loop invariants, 30-second proofs, feasibility math); **Part B** scripts live decisions (commit vs pivot, hint decoding, recovery, trade-off menus); **Part D** provides 25 graded mock problems plus L4 follow-up chains; and **Part E** drills Senior (SDE-3) escalation axes.

```mermaid
flowchart LR
    EXP["Part A: Test Example + Invariant + 10^8 Check"] --> DEC{"Min 10 Checkpoint?"}
    DEC -->|"Viable Optimal"| CODE["Code + Menu Trade-Offs"]
    DEC -->|"Stalled"| BF["Ship Clean Brute Force -> Optimize Waste"]
    CODE --> HINT["Part B: Decode Hints & Script Bug Recovery"]
    HINT --> MOCK["Part D & E: 25 Mocks + L4 / Senior Chains"]
```

---

## PART A — Reasoning Tools (Run Before and While Coding)

### A1. Examples Are Experiments — Design Four Types Deliberately

Passive candidates only trace the prompt's sample input. Treat examples as **falsification instruments**:

| Example Type | Question It Answers | How to Construct It |
|---|---|---|
| **Smallest interesting case** | *"How does the core mechanism work without noise?"* | $n = 2$ or $3$ where a real decision occurs ($n = 0/1$ are boundary cases, not insight cases) |
| **Structure-revealing case** | *"What procedure do my eyes actually run?"* | ~8–10 elements solved manually, then introspected step-by-step |
| **Adversarial case** | *"What input breaks my assumption?"* | Attack your assumption directly: duplicates, negatives, ties, all-equal, sorted/reverse-sorted |
| **Boundary case** | *"Does the implementation survive edges?"* | Saved for the minute-35 dry run ([Universal Edge Cases](../00-start-here/02-round-cheatsheet.md#2-universal-edge-case-checklist)) |

**Counterexample-hunting procedure (60 seconds before coding):**
1. State your shortcut's hidden assumption explicitly (*"Always picking the largest coin first is safe"*).
2. Construct a 3–4 element input putting that assumption under tension (coins `{1, 3, 4}` for target `6`; or a long interval blocking two short intervals).
3. If no counterexample appears after two minutes and you can sketch an exchange argument, commit. If a counterexample breaks it, **announce the refutation out loud**—disproving your own flawed shortcut before writing code is a strong hire signal.

### A2. Invariants — One Sentence That Prevents Off-by-One Bugs

An **invariant** is one sentence that holds before and after every loop iteration:

- **Binary search:** *"The answer, if present, lies strictly inside `[lo, hi]`."* Every update to `lo` or `hi` preserves this or contains an off-by-one bug.
- **Reader/writer partition:** *"Everything strictly left of `write` is finalized output."*
- **Kadane's algorithm:** *"`curr` equals the maximum subarray sum ending **exactly** at the current index."*
- **Sliding window:** *"`[left, right]` is the longest valid window ending at `right`."*
- **Size-$K$ heap:** *"The heap holds the $K$ best elements seen so far, with the weakest keeper at the root."*

Speak this invariant sentence before writing the loop, then audit variables against that sentence during your dry run rather than re-deriving meaning from scratch.

### A3. The Three 30-Second Proof Moves

When an interviewer asks *"Why is this guaranteed to work?"*, every valid justification fits one of three patterns:

1. **Invariant + Induction (loops & recursion):** *"True at initialization; each iteration preserves it; at termination it implies the answer."* This is the loop dual of the recursive leap of faith in [Recursion to DP](../03-algorithms/07-recursion-to-dp.md).
2. **Exchange Argument (greedy):** *"Take any optimal solution differing from my first greedy choice; swap my choice in; total cost/count gets no worse; apply induction."*
3. **No-Candidate-Escapes (two pointers, monotonic stack, binary search):** *"Every discarded candidate is strictly dominated—here is why—so the true optimum can never be skipped."*

At L3, deliver these cleanly when asked; at L4+, volunteer move 2 or 3 in one crisp sentence *as* you choose the pointer rule.

### A4. The 30-Second Feasibility Check

Multiply **states $\times$ work per state** against $\sim 10^8$ simple operations per second *before* coding ([Complexity Budgets](../01-foundations/02-complexity-and-python.md)): *"With $n = 10^5$, an $O(n^2)$ double loop takes $10^{10}$ ops—dead on arrival, so I need $O(n \log n)$ or $O(n)$."* Never discover TLE at minute 38.

---

## PART B — Live Decision-Making Rules

### B1. Commit vs. Pivot — Evidence Over Discomfort

The two fatal extremes are grinding a dead approach for 25 minutes or thrashing across three half-baked ideas. Obey one rule:

> **Pivot only on *evidence*, never on *discomfort*.** Evidence means a concrete counterexample, a failed feasibility estimate (A4), or a missing operation you can name (*"heaps cannot delete arbitrary middle keys without lazy deletion"*). Discomfort (*"this feels messy"*) means push forward—switching only repeats the friction with fewer minutes left.

- **The 10-minute checkpoint:** If 10 minutes after reading the prompt you still lack an optimal approach passing A4, **stop searching silently** and implement the clean brute force first, then optimize its named waste. Zero working code at minute 25 is the #1 reject pattern.
- **The one-pivot budget:** Past minute 20, allow at most **one** evidence-backed pivot. After that, ship clean working code and state the optimal upgrade verbally—a clean working $O(N^2)$ with an articulate *"replacing this inner scan with a heap drops it to $O(N \log K)$"* beats broken $O(N \log K)$ code every time.

### B2. Choosing Between Two Plausible Approaches

When two approaches both pass feasibility math, optimize for **minute-30 debuggability**:

1. **Fewer moving parts under pressure** (BFS over Dijkstra when unweighted; sort + scan over custom balanced trees).
2. **Graceful degradation** over brittle all-or-nothing index gymnastics.
3. **Follow-up extendability** ([How to Think — Escalation Grammar](../01-foundations/01-how-to-think.md#2-first-principles-mechanics--pattern-derivations)) as a tiebreaker.

Then **offer the decision aloud**: *"I see an $O(\log N)$ two-heap design and a simpler $O(N \log N)$ sort-based version; given our 45-minute window, I recommend coding the two-heap design—or would you prefer the simpler version first?"*

### B3. Hints Are Data — Decode Them Immediately

| Interviewer Signal | What It Actually Means | Required Response |
|---|---|---|
| *"Are you sure that handles X?"* / *"Walk me through X"* | **X exposes a live bug.** | Stop coding and trace `X` line-by-line immediately; never brush it off from memory. |
| *"Is there input structure you aren't using?"* | You missed a key lever (sortedness, DAG, bounds). | Re-run the seven stuck moves with that exact property as the axis. |
| *"What is the complexity of this step?"* (mid-code) | Your current draft exceeds the target budget. | Recompute fresh, identify the bottleneck line, and propose the swap. |
| Silence while you stall | You have been quiet too long. | Narrate your two candidate models and ask a sharp comparison question. |

### B4. Scripted Recovery for Three Panic Moments

- **Bug found in minute-37 dry run:** Say *"Good—caught a bug"* calmly. Classify before editing: **transcription bug** (off-by-one, swapped args $\to$ fix locally) vs **invariant bug** (`while` vs `if`, wrong state $\to$ step back and fix cause). Re-trace from the failing step plus one edge case.
- **Approach collapses at minute 25:** Name *precisely* what broke (*"negative numbers break window monotonicity"*), ask **once** for a direction check on the replacement (*"Prefix sum + hash map fixes this—good to rebuild?"*), and reuse existing scaffolding.
- **Total freeze at minute 5:** Run Steps 3–5 of the Solve Loop: manually solve a 10-element case, state the brute force and its complexity aloud, and name its repeated work.

### B5. Trade-Offs as a Priced Menu

Present choices in three sentences: *"Option A sorts in place ($O(N \log N)$ time, $O(1)$ space, mutates input). Option B uses a hash map ($O(N)$ time, $O(N)$ extra space, preserves input). Unless memory is tight, I'll default to Option B—sound good?"*

### B6. Training Judgment Deliberately

Timestamp your mock decisions (commit time, doubt time, pivot reason), write a 1-sentence **pre-mortem** before coding (*"the most likely failure mode here is..."*), practice authoring 3 escalating hints per week for a familiar problem, and log mock misses by **decision error** (ignored 10-min checkpoint, silent trade-off, defended bug) rather than only by topic.

### The One-Card Judgment Summary

1. Build an **adversarial case** before coding—act as scientist, not lawyer.
2. State a one-sentence **loop invariant** before writing any loop.
3. Prove correctness via **invariant+induction**, **exchange argument**, or **no-candidate-escapes**.
4. Multiply **states $\times$ work** against $10^8$/sec *before* coding.
5. Pivot only on **evidence**, never discomfort; max one pivot after minute 20.
6. No optimal path at minute 10 $\to$ put a clean **brute force** on the board.
7. Choose the approach your **minute-30 self can debug**, and pitch alternatives aloud.
8. Treat hints as high-priority data; *"Are you sure about X?"* means trace `X` now.
9. Classify bugs as **invariant vs transcription** before patching.
10. Present trade-offs as a **priced menu + recommendation**.

---

## PART D — Mock Rounds (25 Problems + L4 Chains)

Solve these 25 problems **cold** (no notes, 35–45 minutes each) in order. Early problems unlock the patterns tested in later sets.

### Set 1: Must Solve Cleanly (No Hints)

| # | Problem | Pattern | Target Time | Key Check |
|---|---|---|---|---|
| 1 | **Two Sum** | Hash map | 5 min | Complement check before insert |
| 2 | **Longest Substring Without Repeating Characters** | Sliding window | 10 min | `last_seen` jump or set shrink |
| 3 | **Number of Islands** | Grid DFS / BFS | 15 min | Mark visited immediately |
| 4 | **Binary Tree Level Order Traversal** | Layered BFS | 10 min | Snapshot `len(q)` per level |
| 5 | **Course Schedule** | Kahn's topo sort | 20 min | Edge direction `prereq -> course` |
| 6 | **Coin Change** | 1D Unbounded DP | 20 min | `dp[0] = 0`, `inf` sentinel |
| 7 | **Merge Intervals** | Sort + sweep | 15 min | Sort by start; `start <= prev_end` |
| 8 | **Search in Rotated Sorted Array** | Binary search | 15 min | Identify sorted half first |
| 9 | **Valid Parentheses** | Stack | 10 min | Close-to-open map + empty stack check |
| 10 | **Group Anagrams** | Canonical hash key | 15 min | Sorted string or 26-count tuple |

### Set 2: Build Fluency (Clean First Attempt)

| # | Problem | Pattern | Target Time | Key Check |
|---|---|---|---|---|
| 11 | **Minimum Window Substring** | Sliding window + freq | 30 min | `have == need` incremental counter |
| 12 | **Longest Common Subsequence** | 2D DP | 25 min | `(i, j)` table from scratch |
| 13 | **Word Search** | Grid backtracking | 25 min | Mark cell visited, restore on exit |
| 14 | **Find Median from Data Stream** | Two heaps | 25 min | Keep `|max_h| - |min_h| <= 1` |
| 15 | **Lowest Common Ancestor (Binary Tree)** | Post-order DFS | 20 min | Both children non-null $\implies$ current is LCA |
| 16 | **Pacific Atlantic Water Flow** | Reverse multi-source BFS/DFS | 30 min | Flow uphill from coast borders; intersect |
| 17 | **Jump Game** | Greedy | 15 min | Track `furthest` reachable index |
| 18 | **Kth Largest Element in an Array** | Heap or Quickselect | 15 min | Size-$K$ min-heap |
| 19 | **Clone Graph** | BFS/DFS + old-to-new map | 20 min | Register clone before recursing |
| 20 | **Combination Sum** | Backtracking | 20 min | Pass `i` (reuse) instead of `i + 1` |

### Set 3: Stretch Problems (Strong Hire Signal)

| # | Problem | Pattern | Target Time | Key Check |
|---|---|---|---|---|
| 21 | **Word Ladder** | Implicit graph BFS | 35 min | Wildcard buckets or `a..z` edits |
| 22 | **Serialize and Deserialize Binary Tree** | Preorder DFS | 35 min | `None` markers + iterator consumption |
| 23 | **Trapping Rain Water** | Two pointers / mono stack | 25 min | Move side with smaller `max` |
| 24 | **Maximum Profit in Job Scheduling** | DP + Binary search | 40 min | Sort by end time; `bisect` compatible prior |
| 25 | **Alien Dictionary** | Topo sort + edge extraction | 35 min | Invalid prefix (`abc` before `ab`) $\implies$ `""` |

### Mock Scoring Guide & Weak-Area Drills

- **Clean (target $\ge 17/20$ on Sets 1+2):** Solved inside budget, bug-free or self-caught in dry run, accurate Big-O.
- **Partial:** Solved 5+ minutes over budget, or bug caught only after interviewer hint.
- **Fail:** Incomplete, required major structural hint, or wrong complexity.

| Weak Area | 3-Problem Repair Sequence |
|---|---|
| **Sliding Window** | Minimum Window Substring $\to$ Find All Anagrams $\to$ Longest Repeating Character Replacement |
| **Graph BFS / Topo** | Rotting Oranges $\to$ 01 Matrix $\to$ Course Schedule II $\to$ Alien Dictionary |
| **Tree DP** | Diameter of Binary Tree $\to$ Binary Tree Max Path Sum $\to$ House Robber III |
| **2D DP** | Unique Paths $\to$ Longest Common Subsequence $\to$ Edit Distance |
| **Backtracking & Heap** | Subsets $\to$ Permutations $\to$ N-Queens · Merge K Lists $\to$ Task Scheduler |
| **Binary Search** | Koko Eating Bananas $\to$ Find Minimum in Rotated Array $\to$ Split Array Largest Sum |

### L4 (SDE-2) Mock Rounds — Follow-Up Chains

An L4 round requires solving the **base in ~20–25 minutes** and clearing **Follow-Up 1** cleanly inside 45 minutes ([Google L4 & Amazon SDE-2 Delta](../00-start-here/03-l4-sde2-delta.md)):

| Round | Base (20–25 min) | Follow-Up 1 (On Bar) | Follow-Up 2 (Strong Hire) |
|---|---|---|---|
| **A** | Insert Delete GetRandom $O(1)$ | Allow duplicates | Weighted random pick (prefix + `bisect`) |
| **B** | Merge Intervals | Online arrivals (*My Calendar I*) | Allow double, reject triple (*My Calendar II*) |
| **C** | Network Delay Time (Dijkstra) | Grid min-max effort (*Path With Minimum Effort*) | At most $K$ stops (*Cheapest Flights*, Bellman-Ford) |
| **D** | LRU Cache | Frequency eviction (*LFU Cache*) | Thread safety (discuss locking, no code) |
| **E** | Word Search | Multi-word grid (*Word Search II*, Trie) | Prune matched Trie leaf nodes |
| **F** | Kth Largest in a Stream | Stream median (two heaps) | Corrected values (*Stock Price Fluctuation*, lazy delete) |
| **G** | Longest Increasing Subsequence | $O(N \log N)$ patience sort | 2D implicit DAG (*Longest Increasing Path in Matrix*) |
| **H** | Rotting Oranges | Nearest exit / distance (*01 Matrix*) | Node granularity shift (*Bus Routes*) |

---

## PART E — Senior Follow-Up Chains (`T3`)

At Senior (SDE-3 / L5) level, these seven escalation axes act as the **third link** on top of Part D. Propose the applicable axis unprompted before being asked ([SDE-3 / Senior Delta](../00-start-here/04-senior-delta.md)).

### 1. Count vs. Existence

| Base (Existence) | Follow-Up (Count) | Does Structure Transfer? |
|---|---|---|
| Word Search (`exists?`) | Count all board occurrences | **Yes** — remove early return, sum branches |
| Number of Islands | Max area / island sizes | **Yes** — accumulate DFS/BFS size |
| Course Schedule (`can finish?`) | Count all valid topological orders | **No** — combinatorial (`#P`-hard / bitmask DP; state so) |
| Two Sum (`pair exists?`) | Count pairs summing to target | **Yes** — store frequency counts instead of single index |

### 2. Streaming / Online

| Offline Base | Streaming Follow-Up | Key Mechanism |
|---|---|---|
| Kth Largest in Array | Kth Largest in Stream | Size-$K$ min-heap ($O(\log K)$ per insert) |
| Median of Two Sorted Arrays | Median from Data Stream | Two balanced heaps |
| Merge Intervals | My Calendar I / II | Binary search / sweep over live bookings |
| Top K Frequent Elements | Bounded-memory stream heavy hitters | Exact needs $O(U)$; unbounded stream $\to$ Count-Min Sketch + heap (approximate) |

### 3. Update-Heavy / Deletion-Heavy

- **Kth Largest $\to$ Corrected Values:** Maintain truth map + **lazy deletion** on heap pops (*Stock Price Fluctuation*).
- **LRU Cache $\to$ Explicit `delete(key)`:** Unlink DLL node and delete hashmap entry atomically.
- **Union-Find $\to$ Edge Deletions:** Classic DSU only merges; if deletions are known offline, replay backward as additions.

### 4. Memory-Constrained

- **Two Sum ($O(N)$ map):** If data exceeds RAM, external merge sort + two pointers in $O(1)$ extra memory.
- **BFS Visited Set:** Use **Bidirectional BFS** to shrink frontier from $O(b^d)$ to $O(b^{d/2})$, or bitsets for dense integer IDs.
- **Sliding Window Max:** Recognize aloud that a monotonic deque already bounds memory to $O(k)$.

### 5. Concurrency Discussion (Talk Only — Never Implement)

| Component | Shared Mutable State | Race Hazard | Production Fix (Name Only) |
|---|---|---|---|
| **LRU / LFU Cache** | Hash map + DLL pointers | Concurrent `get()`/`put()` corrupts DLL links | Coarse mutex, sharded locks, or RW lock (note `get` mutates recency) |
| **Rate Limiter** | Request counter / window log | Check-then-increment lets burst exceed limit | Atomic CAS / Redis Lua script / single-threaded actor |
| **Hit Counter** | Circular buckets / deque | Lost increments under parallel writes | Atomic counters per slot or per-thread sharded counters |

### 6. One-vs-All

- **Shortest path to one target $\to$ all targets:** Free with BFS/Dijkstra if you remove early exit.
- **Validate one BST $\to$ count valid BSTs of $n$ nodes:** Different problem class (Catalan numbers / DP).
- **Find one anagram $\to$ all start indices:** Same sliding window, collect every match index.

### 7. Scale-Change ($100\times$) Reflex

| Current Complexity at $n \sim 10^4$ | At $n \sim 10^7\text{–}10^9$ | Required Unprompted Action |
|---|---|---|
| $O(N^2)$ DP or scan | TLE ($10^{14}$) | Redesign to $O(N \log N)$ (e.g., LIS `tails`) or $O(N)$ |
| $O(N \log N)$ sort | Still viable (or external sort) | State it is fine and avoid over-engineering |
| In-memory hash set of all items | Exceeds RAM | Propose external sort, sharding, or Bloom filter / Count-Min Sketch |
| Recursive DFS | Stack overflow risk | Convert to explicit iterative stack |

**Connections:** [How to Think](../01-foundations/01-how-to-think.md) · [Pattern Recognition Master Sheet](01-pattern-sheet.md) · [Graded Pattern Ladders](02-ladders.md) · [Round Cheatsheet](../00-start-here/02-round-cheatsheet.md) · [Senior Delta](../00-start-here/04-senior-delta.md)
