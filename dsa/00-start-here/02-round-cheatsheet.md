---
module: "00 — Start Here & Track Strategy"
topic: "45-Minute Round Execution & Revision Cheatsheet"
subtopic: "Pacing clock, communication script, universal edge cases, complexity sound bites, and 7-day / 48-hour revision plans"
prerequisites: ["01-roadmap.md"]
difficulty: "beginner"
tags: ["cheatsheet", "round-execution", "revision", "edge-cases", "communication"]
status: "unread"
---
# Round Cheatsheet — 45-Minute Execution & Revision

Knowing an algorithm is only half the interview; **pacing and signal clarity** over a 45-minute clock decide whether that knowledge converts into a Hire rating. Candidates with identical DSA skills routinely diverge because one jumps into coding at minute 2 on a misunderstood edge case, while the other spends five disciplined minutes clarifying constraints, aligning on a design, and reserving the final ten minutes for a clean line-by-line dry run.

Reread this cheatsheet before every mock and every live interview so your round execution runs on autopilot.

```mermaid
flowchart LR
    C1["Min 0–5: Clarify & De-Risk (Restate, Constraints, Tricky Example)"] --> C2["Min 5–15: Design (Brute Force -> Waste -> Optimal + Green Light)"]
    C2 --> C3["Min 15–35: Code (Modular Helpers, Narrate Invariants)"]
    C3 --> C4["Min 35–45: Dry Run & Big-O (Line-by-Line Trace + Edge Cases)"]
```

## 1. The 45-Minute Execution Clock

| Phase | Time Window | Exact Actions | Failure Mode Prevented |
|---|---|---|---|
| **Clarify & De-Risk** | Min 0–5 | Restate the problem; confirm empty input, negatives, duplicates, sorted order, and size bounds; write one small tricky example | Solving the wrong problem or missing negative numbers |
| **Design** | Min 5–15 | State brute force + complexity; identify the waste; propose optimal approach with Big-O; draw state transitions; ask *"Does this approach sound good before I code?"* | Coding a 20-minute dead end without buy-in |
| **Code** | Min 15–35 | Write modular, readable Python with helper functions for logic $\ge 5$ lines; narrate non-obvious invariants rather than reading syntax aloud | Unmaintainable monoliths and silent coding |
| **Dry Run & Big-O** | Min 35–45 | Trace your custom example and one edge case line-by-line on paper/comments; state exact time and space complexity; fix any bugs calmly | Leaving an off-by-one bug for the interviewer to find |

To select the right pattern during minutes 5–10, pair constraint budgeting ([Complexity Budgets & Python Toolkit](../01-foundations/02-complexity-and-python.md)) with keyword triggers ([Pattern Recognition Master Sheet](../05-review/01-pattern-sheet.md)).

---

## 2. Universal Edge-Case Checklist

Run through the applicable row before finalizing your design and again during your minute-35 dry run:

| Data Shape | Mandatory Edge Cases to Test |
|---|---|
| **General** | Empty input (`[]`, `""`, `None`), single element, all identical values, negative numbers, integer limits / zero |
| **Array** | Already sorted, reverse sorted, duplicates, target missing, length 1 or 2 |
| **String** | Case sensitivity, leading/trailing spaces, non-alphanumeric characters, single character |
| **Linked List** | `None` head, single node, 2-node list, cycle at head vs middle, even vs odd length |
| **Trees & Graphs** | `None` root, skewed tree ($O(N)$ recursion depth), disconnected components, self-loops / cycles, single node |
| **Binary Search** | Target smaller than `arr[0]` or larger than `arr[-1]`, `lo <= hi` vs `lo < hi` boundary, infinite loop when `lo = mid` |

---

## 3. What to Skip at L3 (Scope Guardrail)

During an L3 sprint, do **not** spend coding hours on Segment Trees, Fenwick Trees (BIT), Tarjan/Kosaraju SCC, Floyd-Warshall, Bitmask/Digit DP, or System Design. Those live in the repository as `💤 T3` references ([Range Queries](../03-algorithms/15-range-queries.md) and [DP Patterns](../03-algorithms/08-dynamic-programming.md)) for L4+ follow-ups or competitive-leaning companies. Redirect every saved hour to **BFS/DFS, Heaps, Two Pointers, Sliding Window, and Binary Search on Answer**.

---

## 4. Google Coding Rubric & Complexity Sound Bites

Google interviewers score three pillars independently: **Problem-Solving** (clarify $\to$ brute force $\to$ optimize $\to$ test), **Communication** (think aloud, surface assumptions, ask before coding), and **Code Quality** (clean names, modular helpers, edge-case guards, accurate Big-O).

State complexities crisply in complete causal sentences rather than muttering bare symbols:

- *"We visit each node and edge at most once, so BFS/DFS is $O(V + E)$ time and $O(V)$ space."*
- *"Dijkstra with a binary min-heap runs in $O((V + E) \log V)$ time because each edge relaxation pushes at most one entry."*
- *"Sorting dominates the single linear scan, giving $O(N \log N)$ time."*
- *"Hash-map lookup is $O(1)$ average, keeping the full pass $O(N)$ time and $O(N)$ space."*
- *"Binary search on the answer tests $O(\log R)$ candidates with an $O(N)$ feasibility check each, for $O(N \log R)$ total."*
- *"Sliding window moves both pointers strictly forward across $N$ elements, yielding $O(N)$ amortized time."*

---

## 5. Communication Script (Open, Narrate, Close)

Having clean transition phrases frees working memory for the actual algorithm:

1. **Open:** *"Let me restate the problem in my own words and confirm constraints: can the array be empty, can values be negative, and can I modify the input in place?"*
2. **Brute Force:** *"A naive solution checks all pairs in $O(N^2)$ time. The repeated work is re-scanning for the complement, so we can do better."*
3. **Optimize & Align:** *"If we trade $O(N)$ space for a hash map, lookup drops to $O(1)$ average and total time becomes $O(N)$. Does that trade-off work, or do we need $O(1)$ extra space?"*
4. **While Coding:** Narrate loop invariants, not syntax: *"`left` always marks the start of the longest valid window ending at `right`."*
5. **If Stuck:** Frame options concretely: *"I'm weighing BFS vs DFS here—since edges are unweighted and we need shortest distance, BFS guarantees first discovery is optimal."*
6. **Close:** *"Time is $O(\dots)$ and space is $O(\dots)$ including the recursion stack. Let's trace one normal case and an empty-input edge case. If this arrived as an unbounded stream, we could adapt it by..."*

---

## 6. Final-Week Revision Schedules

### 7-Day Sprint

| Day | Focus | Action |
|---|---|---|
| **Day 1** | Arrays & Hashing | Review [Array](../02-data-structures/01-array.md) and [Hashing](../02-data-structures/02-hashing.md); solve 4 Medium problems |
| **Day 2** | Strings & Window | Review [Strings](../02-data-structures/03-string.md) and [Sliding Window](../03-algorithms/03-sliding-window.md); solve 4 Medium problems |
| **Day 3** | Trees & BST | Review [Trees](../02-data-structures/08-tree.md); solve 3 problems (LCA, Validate BST, Max Path Sum) |
| **Day 4** | Graphs | Review [Graphs](../02-data-structures/11-graphs.md); drill BFS, DFS, and Kahn's topo sort across 4 problems |
| **Day 5** | Dynamic Programming | Review [Recursion to DP](../03-algorithms/07-recursion-to-dp.md) and [DP](../03-algorithms/08-dynamic-programming.md); solve 4 problems |
| **Day 6** | Heap, BS & Stack | Review [Heap](../02-data-structures/10-heap.md), [Binary Search](../03-algorithms/04-binary-search.md), and [Stack](../02-data-structures/05-stack.md); solve 4 problems |
| **Day 7** | Mixed Timed Mock | Run two 45-minute unseen Medium mocks back-to-back; log every judgment or bug miss |

### 48-Hour Countdown

- **Hours 0–4:** Review this cheatsheet and re-code two Medium problems you missed recently from scratch.
- **Hours 4–12:** Skim core invariants across arrays, trees, graphs, DP, heaps, and binary search using the [Pattern Recognition Master Sheet](../05-review/01-pattern-sheet.md).
- **Hours 12–24:** Complete one full 2-problem mock; drill only the gaps it exposes.
- **Hours 24–36:** Refresh Union-Find and Kahn's topological sort if shaky; review your 8 stories in [Behavioral & Googliness](../06-behavioral/BEHAVIORAL_GOOGLINESS.md).
- **Hours 36–48:** Sleep well, skim the universal edge-case table once, and solve zero new hard problems.

### Night Before & Post-Interview

The night before, skim edge cases and Big-O sound bites, review **at most one** familiar problem per weak area, and prepare 2–3 thoughtful questions for your interviewers (code review culture, model/infra ownership, on-call). Immediately after the interview, jot down the problem titles you saw and identify **one** pattern or judgment habit to tighten before your next loop.
