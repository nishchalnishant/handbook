---
module: "Labs"
topic: "DSA Coding Labs From Scratch"
subtopic: "Overview"
prerequisites: ["../01-foundations/01-how-to-think.md", "../01-foundations/02-complexity-and-python.md"]
difficulty: "intermediate"
tags: ["labs", "coding-from-scratch", "python", "interview-prep"]
status: "unread"
---
# DSA Labs — Coding From Scratch

Six runnable, zero-dependency Python labs built exclusively on the Python standard library. Each file implements a cluster of high-yield interview data structures and algorithms from first principles with explicit loop invariants, complexity contracts, and a standalone `__main__` trace demo. [`tests/test_dsa_labs.py`](tests/test_dsa_labs.py) pins edge cases, algebraic equivalences, and randomized fuzz invariants so you can refactor or extend any pattern fearlessly.

## Quickstart

Zero external packages, virtual environments, or network downloads are required — everything runs on Python 3.9+ standard library (`from __future__ import annotations` keeps modern union and generic type hints clean across Python 3.9–3.13).

Run the entire verification suite offline:

```bash
/usr/bin/python3 -m pytest dsa/labs/tests/test_dsa_labs.py -v
```

Run any individual lab demo directly (all 6 labs also accept `--help`):

```bash
/usr/bin/python3 dsa/labs/01_arrays_window_prefix.py
/usr/bin/python3 dsa/labs/02_stack_deque_linkedlist_lru.py
/usr/bin/python3 dsa/labs/03_trees_tries_heaps.py
/usr/bin/python3 dsa/labs/04_graphs_dijkstra_dsu.py
/usr/bin/python3 dsa/labs/05_binary_search_backtrack_dp.py
/usr/bin/python3 dsa/labs/06_strings_bits_range_queries.py
```

## Map of Labs & Interview Coding Rounds

| Lab | What It Implements | Interview Patterns & Invariants | Companion Lessons |
|---|---|---|---|
| [`01_arrays_window_prefix.py`](01_arrays_window_prefix.py) | `two_sum_sorted`, `three_sum`, `length_of_longest_substring`, `min_window_substring`, `subarray_sum_k`, `kadane_max_subarray`, `dutch_flag_partition`, `difference_array_apply` | **Linear Scans & In-Place Partitioning**: converging pointers, monotone sliding windows, `counts[0]=1` prefix hashing, 4-region Dutch Flag invariants, difference arrays | [How to think](../01-foundations/01-how-to-think.md), [Complexity & Python](../01-foundations/02-complexity-and-python.md), [Arrays](../02-data-structures/01-array.md), [Hashing](../02-data-structures/02-hashing.md), [Two pointers](../03-algorithms/02-two-pointers.md), [Sliding window](../03-algorithms/03-sliding-window.md) |
| [`02_stack_deque_linkedlist_lru.py`](02_stack_deque_linkedlist_lru.py) | `MinStack`, `daily_temperatures`, `largest_rectangle_histogram`, `sliding_window_maximum`, `reverse_linked_list`, `detect_cycle_entry`, `LRUCache`, `LFUCache` | **Monotonic Structures & O(1) Cache Design**: monotonic stack/deque, Floyd's `F = C - k` proof, sentinel DLL + map for `O(1)` LRU and frequency-bucket `O(1)` LFU | [Stack](../02-data-structures/05-stack.md), [Queue & Deque](../02-data-structures/06-queue.md), [Linked List](../02-data-structures/07-linked-list.md), [Design practice](../04-practice/data-structures/12-design.md) |
| [`03_trees_tries_heaps.py`](03_trees_tries_heaps.py) | `TreeNode`, `is_valid_bst`, `lca_binary_tree`, `max_path_sum`, `serialize_tree` / `deserialize_tree`, `Trie`, `BitwiseTrie` (`max_xor_pair`), `MedianFinder`, `LazyDeletionDualHeap` (`sliding_window_median`) | **Hierarchical & Streaming Order**: inherited BST bounds, single-arm vs forked tree DP, MSB-to-LSB bitwise XOR greediness, two-heap balancing + lazy heap pruning | [Trees & BST](../02-data-structures/08-tree.md), [Tries](../02-data-structures/09-trie.md), [Heaps](../02-data-structures/10-heap.md), [Design practice](../04-practice/data-structures/12-design.md) |
| [`04_graphs_dijkstra_dsu.py`](04_graphs_dijkstra_dsu.py) | `num_islands_bfs`, `rotting_oranges_multisource_bfs`, `kahn_toposort`, `UnionFind`, `dijkstra`, `bellman_ford`, `zero_one_bfs`, `kruskal_mst` | **Connectivity & Shortest Paths**: visit-on-enqueue BFS, multi-source wavefronts, Kahn cycle detection, path-compressed DSU, stale-heap Dijkstra, Bellman-Ford negative cycles, 0-1 deque BFS, Kruskal MST | [Graphs](../02-data-structures/11-graphs.md), [Union-Find](../03-algorithms/10-union-find.md), [Graph algorithm practice](../04-practice/algorithms/11-graph-algorithms.md) |
| [`05_binary_search_backtrack_dp.py`](05_binary_search_backtrack_dp.py) | `binary_search_exact`, `lower_bound`, `search_rotated`, `koko_min_eating_speed`, `subsets`, `subsets_with_dup`, `n_queens_count`, `coin_change_min` (memo vs tabulation), `lcs_table_and_reconstruct`, `lis_patience`, `knapsack_01_1d`, `knapsack_unbounded_1d` | **Search Space Reduction & DP**: closed vs half-open BS bounds, monotonic feasibility search, duplicate-free backtracking, memo-tabulation parity, O(N log N) LIS, backward vs forward 1D knapsack loops | [Binary Search](../03-algorithms/04-binary-search.md), [Backtracking](../03-algorithms/06-backtracking.md), [Recursion to DP](../03-algorithms/07-recursion-to-dp.md), [Dynamic Programming](../03-algorithms/08-dynamic-programming.md) |
| [`06_strings_bits_range_queries.py`](06_strings_bits_range_queries.py) | `kmp_lps`, `kmp_search`, `z_array`, `z_search`, `rabin_karp_search`, `count_set_bits`, `single_number_three`, `FenwickTree`, `SegmentTree` | **Exact Linear Matching, Bits & Range Queries**: LPS fallback cascades, Z-box reuse, double-mod rolling hash, XOR bit partitioning, 1-indexed BIT (`i & -i`), iterative 2N Segment Tree | [String Algorithms](../03-algorithms/12-string-algorithms.md), [Bit Manipulation](../03-algorithms/13-bit-manipulation.md), [Range Queries](../03-algorithms/15-range-queries.md) |
| [`tests/test_dsa_labs.py`](tests/test_dsa_labs.py) | Unit tests, edge-case traps, randomized fuzzing, and CLI smoke tests across Labs 01–06 | Verifies empty/negative/cyclic inputs, LRU/LFU tie-breaks, lazy deletion, memo vs tab DP, Fenwick == SegmentTree == brute force | — |

## Try This Next

- **01 Arrays & Window.** Extend `two_sum_sorted` to return *all* unique pairs summing to `target`, and generalize `three_sum` into recursive `k_sum(nums, target, k)`.
- **02 Stack, List & Cache.** Add TTL expiration to `LRUCache` without breaking $O(1)$ amortized `get`/`put`, and test `LFUCache` with `capacity=1` eviction chains.
- **03 Trees, Tries & Heaps.** Extend `BitwiseTrie` to answer online `max_xor_with(x)` queries with an upper limit `m` (offline query sorting + incremental insertion).
- **04 Graphs & DSU.** Extend `bellman_ford` to reconstruct the negative cycle vertices or limit path length to at most `k` stops (Cheapest Flights Within K Stops).
- **05 Binary Search & DP.** Reconstruct the actual subsequence in `lis_patience` using a `parent` index array alongside `tail_indices`.
- **06 Strings & Range Queries.** Upgrade `SegmentTree` with lazy propagation to support $O(\log N)$ range additions alongside range sum queries.
