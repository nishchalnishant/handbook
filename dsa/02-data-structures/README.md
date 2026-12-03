---
module: "02 — Data Structures"
topic: "Module Overview & Study Roadmap"
subtopic: "Data Structure Selection, Study Order, L3/L4 Tiers, and Pattern Triggers"
prerequisites: ["../01-foundations/01-how-to-think.md", "../01-foundations/02-complexity-and-python.md"]
difficulty: "beginner"
tags: ["module-overview", "data-structures", "study-order", "pattern-triggers", "cheatsheet"]
status: "unread"
---
# Module 02 — Data Structures

Choosing the right data structure solves half the interview before you write a loop. Every brute-force scan exists because the underlying container forces $O(N)$ search, shifting, or recomputation; swapping in the right invariant turns that scan into $O(1)$ arithmetic, $O(\log N)$ navigation, or $O(N)$ amortized single-pass processing.

This module covers all twelve core structures from first principles—starting from contiguous memory and hashing, moving through linear and implicit-graph structures, and ending at trees, tries, heaps, graphs, and composite custom designs. For each lesson, read the mechanics, trace the worked example by hand, then solve the paired walkthroughs in [Data Structures Practice](../04-practice/README.md).

```mermaid
flowchart TD
    Q["What Access or Ordering Do You Need?"] -->|"O(1) by integer position / range ops"| ARR["Array or Matrix (01, 04)"]
    Q -->|"O(1) expected lookup by arbitrary key"| HASH["HashMap / HashSet (02)"]
    Q -->|"Immutable character sequences / windows"| STR["String (03)"]
    Q -->|"LIFO nesting or next greater / smaller"| STK["Stack / Monotonic Stack (05)"]
    Q -->|"FIFO / unweighted BFS / window extremes"| QUE["Queue / Monotonic Deque (06)"]
    Q -->|"O(1) node splicing at known pointer"| LL["Linked List (07)"]
    Q -->|"Hierarchy or O(log N) ordered lookup"| TREE["Tree / BST (08)"]
    Q -->|"Prefix queries or XOR bit trie"| TRIE["Trie (09)"]
    Q -->|"Repeatedly extract current min or max"| HEAP["Heap / Priority Queue (10)"]
    Q -->|"Arbitrary connections / dependencies"| GRAPH["Graph (11)"]
    Q -->|"Combine structures for O(1) contracts"| DES["Composite Design: LRU / LFU (12)"]
```

## Lessons (`01`–`12`)

Study in tier priority—master `⚡ T1` structures cold before moving to `🎯 T2` fluency and `💤 T3` L4+ depth (see [Tier Legend](../00-start-here/01-roadmap.md#tier-legend)).

| # | Lesson | Core Invariants & Patterns | Tier | Practice Walkthroughs |
| :--- | :--- | :--- | :--- | :--- |
| 01 | [Arrays](01-array.md) | Contiguous memory, two pointers, sliding window, prefix sum, difference array, Kadane, DNF, Boyer-Moore, Floyd cycle | `⚡ T1` | [Array Problems](../04-practice/data-structures/01-array.md) |
| 02 | [Hashing & Canonical Keys](02-hashing.md) | Chaining vs open addressing, load factor, complement maps, canonical anagram/slope keys, prefix maps, `RandomizedSet` | `⚡ T1` | [Hashing Problems](../04-practice/data-structures/02-hashing.md) |
| 03 | [Strings & Memory Layout](03-string.md) | Immutability `O(N^2)` concat trap, ASCII vs UTF-8/UTF-16, rolling counts, palindrome centers, length-prefix encoding | `🎯 T2` | [String Problems](../04-practice/data-structures/03-string.md) |
| 04 | [Matrix & Grid Traversal](04-matrix.md) | Implicit graphs, row-major cache layout, enqueue-time visited marking, multi-source BFS, in-place rotation/zeroing, 2D prefix sum | `⚡ T1` | [Matrix Problems](../04-practice/data-structures/04-matrix.md) |
| 05 | [Stacks & Monotonic Stack](05-stack.md) | LIFO context, monotonic increasing/decreasing `O(N)` bounds, histogram widths, subarray min contributions, calculators | `🎯 T2` | [Stack Problems](../04-practice/data-structures/05-stack.md) |
| 06 | [Queues, Deques & Monotonic Queue](06-queue.md) | FIFO, `deque` vs `list.pop(0)`, circular ring buffers, two-stack queue, level-order/multi-source BFS, monotonic deque | `🎯 T2` | [Queue Problems](../04-practice/data-structures/06-queue.md) |
| 07 | [Linked Lists & Pointer Manipulation](07-linked-list.md) | Dummy heads, three-pointer reversal, Floyd slow/fast cycle + midpoint, merge, LRU DLL splicing | `🎯 T2` | [Linked List Problems](../04-practice/data-structures/07-linked-list.md) |
| 08 | [Trees & Binary Search Trees](08-tree.md) | Recursive return contracts, preorder/inorder/postorder, BST invariants, LCA, tree DP, serialization | `⚡ T1` | [Tree Problems](../04-practice/data-structures/08-tree.md) |
| 09 | [Tries (Prefix & Bitwise Trees)](09-trie.md) | Character prefix trees, `is_end` vs prefix reachability, dead-branch pruning, XOR bitwise tries | `⚡ T1` | [Trie Problems](../04-practice/data-structures/09-trie.md) |
| 10 | [Heaps & Priority Queues](10-heap.md) | Binary heap array indexing, top-K, K-way merge, two-heap streaming median, lazy deletion | `⚡ T1` | [Heap Problems](../04-practice/data-structures/10-heap.md) |
| 11 | [Graphs — Representations & Core Traversals](11-graphs.md) | Adjacency lists, cycle detection (undirected vs 3-color directed), Kahn's topological sort, Dijkstra, MST | `⚡ T1` | [Graph Problems](../04-practice/data-structures/11-graph.md) |
| 12 | [Design a Data Structure (Composition & Lazy Deletion)](12-design-a-data-structure.md) | Combining HashMaps + DLLs + heaps + arrays, tombstone/lazy deletion, snapshotting, thread-safety angles | `🎯 T2` | [Design Problems](../04-practice/data-structures/12-design.md) |

## Study Sequence & L3 / L4 Scope

Big-company coding rounds (35–45 minutes per problem) score problem decomposition, invariant clarity, clean code, dry-running edge cases, and honest complexity analysis—not memorizing esoteric structures.

| Week | Focus | Core Lessons | Practice Bar |
| :--- | :--- | :--- | :--- |
| **1** | Contiguous & Graph Foundations | [Arrays](01-array.md), [Hashing](02-hashing.md), [Matrix](04-matrix.md), [Graphs](11-graphs.md) | Solve top T1 problems cold in under 25 minutes |
| **2** | Ordering, Queues & Prefix Trees | [Queues](06-queue.md), [Tries](09-trie.md), [Heaps](10-heap.md) | Explain BFS vs Dijkstra and heap sizing out loud |
| **3** | Hierarchies & Linear Pointer Structures | [Stacks](05-stack.md), [Linked Lists](07-linked-list.md), [Trees](08-tree.md) | Write monotonic stack, three-pointer reverse, and LCA without notes |
| **4** | Strings, Custom Design & Integration Mocks | [Strings](03-string.md), [Design](12-design-a-data-structure.md) | Combine with timed mocks in [Interview Judgment](../05-review/03-interview-judgment.md) |

At L3, skip implementing **Segment Trees** and **Fenwick Trees (BIT)**—prefix sums, sorting + binary search, heaps, and monotonic deques solve L3 versions cleanly. Promote them alongside Tarjan SCC and advanced DP only when preparing for L4+ or hard-round loops (see [Round Cheatsheet](../00-start-here/02-round-cheatsheet.md) and [L4 & Amazon SDE-2 Delta](../00-start-here/03-l4-sde2-delta.md)).

### L3 Readiness Checklist

Before onsite rounds, verify you can trace and code every item below without hints:

- [ ] **Array & Hashing:** Two Sum, Subarray Sum Equals K (`seen = {0: 1}`), 3Sum (3 duplicate-skipping sites)
- [ ] **Matrix & Graphs:** Number of Islands, Rotting Oranges (multi-source BFS), Course Schedule (Kahn's), Word Ladder, Pacific Atlantic
- [ ] **Heap & Trie:** Kth Largest Element, Merge K Sorted Lists, Find Median from Data Stream, Implement Trie, Word Search II
- [ ] **Tree & Linked List:** LCA, Validate BST `(lo, hi)`, Binary Tree Level Order, Max Path Sum, Reverse Linked List, Floyd Cycle, LRU Cache
- [ ] **Stack & Queue:** Valid Parentheses, Daily Temperatures, Sliding Window Maximum (index-based monotonic deque)
- [ ] **Edge-Case Hygiene:** Proactively check empty inputs, single elements, duplicates, negative numbers, disconnected graphs, and skewed trees

## Quick Pattern Triggers (Morning Review)

| Signal in Prompt | Structure / Pattern | Critical Edge Case |
| :--- | :--- | :--- |
| "Two numbers sum to target" | Complement HashMap (`target - x`) | Check before inserting; clarify indices vs values |
| "Count subarrays with sum = K" (negatives allowed) | Prefix sum + frequency HashMap | Initialize `seen = {0: 1}` for empty prefix |
| "Maximum subarray" or "best profit" | Kadane's algorithm | Initialize to `nums[0]`, never `0`; track `min_prod` for product variant |
| "Many range-add updates, read final values" | Difference array | Requires all updates to finish before reading |
| "All words starting with prefix" | Trie | `is_end` differs from prefix reachability; prune dead leaves |
| "Shortest path (unweighted)" / "simultaneous spread" | BFS / Multi-source BFS (`deque`) | Mark visited **on enqueue**; never `list.pop(0)` |
| "Max/Min in sliding window of size K" | Monotonic deque (store indices) | Pop front when `dq[0] <= i - k`; pop back while dominated |
| "Next greater / smaller" or "histogram rectangle" | Monotonic stack (store indices) | Append sentinel `0` in histogram; check empty stack width = `i` |
| "Dynamic min/max" or "K-way merge" | Min-heap (`heapq`; negate for max) | Add tie-breaker index when payloads are incomparable |
| "Streaming median" | Lower max-heap + upper min-heap | Rebalance so `0 <= len(lo) - len(hi) <= 1` |
| "Cycle in linked list" / "read-only `[1..N]` duplicate" | Floyd's slow/fast pointers | Reset `slow` to start in Phase 2; advance both at speed 1 |
| "`O(1)` insert, delete, getRandom" | HashMap (`val -> idx`) + dynamic array | Swap target with last element and update map before popping |

## L3 Must-Solve 28

Solve these cold before your interview loop; every walkthrough lives inside [Data Structures Practice](../04-practice/README.md).

| # | Problem | Lesson | Core Pattern |
| :- | :--- | :--- | :--- |
| 1 | Two Sum | [Hashing](02-hashing.md) | One-pass complement map |
| 2 | Subarray Sum Equals K | [Arrays](01-array.md) / [Hashing](02-hashing.md) | Prefix sum + count map |
| 3 | 3Sum | [Arrays](01-array.md) | Sort + opposite-end two pointers |
| 4 | Trapping Rain Water | [Arrays](01-array.md) / [Stacks](05-stack.md) | Two-pointer `l_max`/`r_max` or monotonic stack |
| 5 | Insert Interval | [Arrays](01-array.md) | Three-phase left / merge / right scan |
| 6 | Minimum Window Substring | [Strings](03-string.md) | Variable sliding window + saturation count |
| 7 | Number of Islands | [Matrix](04-matrix.md) | DFS/BFS flood fill |
| 8 | Rotting Oranges | [Matrix](04-matrix.md) / [Queues](06-queue.md) | Multi-source BFS |
| 9 | Pacific Atlantic Water Flow | [Matrix](04-matrix.md) | Reverse BFS from borders |
| 10 | Course Schedule | [Graphs](11-graphs.md) | Kahn's topological sort |
| 11 | Word Ladder | [Queues](06-queue.md) / [Graphs](11-graphs.md) | BFS on implicit 1-edit graph |
| 12 | Clone Graph | [Graphs](11-graphs.md) | DFS/BFS + `old -> clone` map |
| 13 | Redundant Connection | [Graphs](11-graphs.md) | Disjoint Set Union (Union-Find) |
| 14 | Kth Largest Element | [Heaps](10-heap.md) | Min-heap of size `K` |
| 15 | Merge K Sorted Lists | [Heaps](10-heap.md) | K-way merge heap `(val, idx, node)` |
| 16 | Find Median from Data Stream | [Heaps](10-heap.md) | Two balanced heaps |
| 17 | Implement Trie | [Tries](09-trie.md) | `children` map + `is_end` |
| 18 | Word Search II | [Tries](09-trie.md) | Trie + grid DFS + branch pruning |
| 19 | Binary Tree Level Order | [Trees](08-tree.md) | BFS level-size snapshot |
| 20 | LCA of Binary Tree | [Trees](08-tree.md) | Postorder return contract |
| 21 | Validate BST | [Trees](08-tree.md) | DFS with `(lo, hi)` bounds |
| 22 | Binary Tree Max Path Sum | [Trees](08-tree.md) | Postorder single-arm return + global max |
| 23 | Reverse Linked List | [Linked Lists](07-linked-list.md) | Three-pointer iterative reversal |
| 24 | Linked List Cycle | [Linked Lists](07-linked-list.md) | Floyd's fast/slow |
| 25 | LRU Cache | [Design](12-design-a-data-structure.md) | Doubly linked list + HashMap |
| 26 | Valid Parentheses | [Stacks](05-stack.md) | Open/close match stack |
| 27 | Daily Temperatures | [Stacks](05-stack.md) | Monotonic decreasing index stack |
| 28 | Sliding Window Maximum | [Queues](06-queue.md) | Monotonic decreasing index deque |

## Companion Code & Navigation

- **Algorithms Module:** [Module 03 — Algorithms](../03-algorithms/README.md)
- **Pattern Review & Ladders:** [Pattern Recognition Master Sheet](../05-review/01-pattern-sheet.md) · [Graded Pattern Ladders](../05-review/02-ladders.md)
- **Runnable Python Labs:** [Lab 01: Arrays, Sliding Window & Prefix Sum](../labs/01_arrays_window_prefix.py) · [Lab 02: Stack, Deque, Linked List & LRU](../labs/02_stack_deque_linkedlist_lru.py)
- **Archive & Java Drills:** [Solved Python Problem Archive](../solutions/readme.md) · [Java Drills & OOP Practice](../java/README.md) · [Behavioral & Googliness](../06-behavioral/BEHAVIORAL_GOOGLINESS.md)
