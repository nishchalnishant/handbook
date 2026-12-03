---
module: "05 — Review & Interview Judgment"
topic: "Review & Interview Judgment Index"
subtopic: "60-second pattern recognition, 12 graded ladders, 25-problem mock rounds, and live decision-making"
prerequisites: ["../01-foundations/01-how-to-think.md", "../01-foundations/02-complexity-and-python.md"]
difficulty: "intermediate"
tags: ["module-overview", "review", "patterns", "ladders", "mocks", "judgment"]
status: "unread"
---
# 05 — Review & Interview Judgment

Learning a data structure in isolation builds *topic recall*, which fails the moment an interview prompt omits the topic label. Real interviews test three distinct layers under a 45-minute clock: recognizing the right pattern in 60 seconds, adapting its invariant when a constraint shifts, and making disciplined commit-vs-pivot decisions under pressure.

Use these three guides sequentially once you have completed the core modules in `02-data-structures/` and `03-algorithms/`.

```mermaid
flowchart LR
    PS["01-pattern-sheet.md (60s Recognition, Hybrids & Variants)"] --> LAD["02-ladders.md (12 Graded Single-Delta Ladders)"]
    LAD --> JDG["03-interview-judgment.md (Proofs, Hints, Mocks & Senior Chains)"]
```

## Core Review Guides

| Guide | Question It Answers | Study Mode |
|---|---|---|
| [01 — Pattern Recognition Master Sheet](01-pattern-sheet.md) | *"Which pattern fits these constraints and trigger phrases?"* | Lookup & pre-mock skim |
| [02 — Graded Pattern Ladders](02-ladders.md) | *"Can I adapt one invariant as each rung changes one assumption?"* | Sequential deliberate practice |
| [03 — Interview Judgment & Mock Rounds](03-interview-judgment.md) | *"Should I commit, pivot, take a hint, or escalate to a senior follow-up?"* | Timed mocks + live rubric |

Companion foundations: [How to Think](../01-foundations/01-how-to-think.md) · [Complexity Budgets & Python Toolkit](../01-foundations/02-complexity-and-python.md) · [Round Cheatsheet](../00-start-here/02-round-cheatsheet.md) · [Practice Index](../04-practice/README.md)

---

## Pattern $\to$ Canonical Lesson Cross-Reference

| Pattern | Trigger Signals | Canonical Lesson |
|---|---|---|
| **Prefix Sum & Array Tricks** | Range sum queries, subarray sum $= K$, product except self | [Arrays](../02-data-structures/01-array.md) |
| **Hashing & Canonical Keys** | Complement lookup, frequency counts, grouping anagrams/slopes | [Hashing & Canonical Keys](../02-data-structures/02-hashing.md) |
| **Two Pointers (Converging / Fast-Slow)** | Sorted pair/triplet sum, palindrome, cycle detection, list middle | [Two Pointers](../03-algorithms/02-two-pointers.md) |
| **Sliding Window & Monotonic Deque** | Longest/shortest contiguous subarray/substring, window max/min | [Sliding Window](../03-algorithms/03-sliding-window.md) |
| **Binary Search & Search on Answer** | Sorted/rotated lookup, *"minimize the maximum / maximize the minimum"* | [Binary Search](../03-algorithms/04-binary-search.md) |
| **Monotonic Stack & Parsing** | Next greater/smaller element, histogram area, nested brackets/calculators | [Stacks & Monotonic Stack](../02-data-structures/05-stack.md) |
| **Heap / Priority Queue** | Top-$K$, merge $K$ sorted lists, running median, task scheduling | [Heaps & Priority Queues](../02-data-structures/10-heap.md) |
| **Trie (Prefix & Bitwise Trees)** | Prefix matching, autocomplete, multi-word grid pruning, max XOR | [Tries](../02-data-structures/09-trie.md) |
| **BFS / DFS & Shortest Paths** | Grids, components, implicit state graphs, Dijkstra, Bellman-Ford, topo sort | [Graphs](../02-data-structures/11-graphs.md) · [Graph Algorithms](../03-algorithms/11-graph-algorithms.md) |
| **Union-Find (DSU)** | Dynamic connectivity, undirected cycle detection, Kruskal's MST | [Union-Find](../03-algorithms/10-union-find.md) |
| **Backtracking** | All subsets, permutations, combinations, $N$-Queens, Sudoku | [Backtracking](../03-algorithms/06-backtracking.md) |
| **Dynamic Programming** | 1D/2D recurrences, knapsack, LCS/edit distance, state-machine DP | [Recursion to DP](../03-algorithms/07-recursion-to-dp.md) · [DP Patterns](../03-algorithms/08-dynamic-programming.md) |
| **Greedy & Intervals** | Merge/insert intervals, sweep line, jump game, exchange proof | [Greedy, Intervals & Sweep Line](../03-algorithms/09-greedy.md) |
| **Divide & Conquer / Quickselect** | $K$-th element in $O(N)$ average, inversion counting, merge sort | [Sorting & QuickSelect](../03-algorithms/01-sorting.md) |
| **Design a Data Structure** | $O(1)$ cache/set, lazy deletion, versioned snapshots | [Design a Data Structure](../02-data-structures/12-design-a-data-structure.md) |

Jump straight to [Pattern Recognition Master Sheet — 60-Second Tree](01-pattern-sheet.md#60-second-problem-to-pattern-tree-canonical-links) to classify a new prompt in under a minute.
