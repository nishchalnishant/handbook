"""Comprehensive test suite for DSA labs 01..06.

Run: /usr/bin/python3 -m pytest dsa/labs/tests/test_dsa_labs.py -v
"""
from __future__ import annotations

import importlib.util
import math
import pathlib
import random
import statistics
import subprocess
import sys

import pytest

LABS_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(LABS_DIR) not in sys.path:
    sys.path.insert(0, str(LABS_DIR))


def load_lab(name: str):
    path = LABS_DIR / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"dsa_lab_{name}", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


lab01 = load_lab("01_arrays_window_prefix")
lab02 = load_lab("02_stack_deque_linkedlist_lru")
lab03 = load_lab("03_trees_tries_heaps")
lab04 = load_lab("04_graphs_dijkstra_dsu")
lab05 = load_lab("05_binary_search_backtrack_dp")
lab06 = load_lab("06_strings_bits_range_queries")

ALL_LAB_NAMES = [
    "01_arrays_window_prefix",
    "02_stack_deque_linkedlist_lru",
    "03_trees_tries_heaps",
    "04_graphs_dijkstra_dsu",
    "05_binary_search_backtrack_dp",
    "06_strings_bits_range_queries",
]


# =====================================================================
# Lab 01: Arrays, Sliding Window & Prefix Sums
# =====================================================================
def test_two_sum_sorted_edge_and_valid():
    assert lab01.two_sum_sorted([], 5) is None
    assert lab01.two_sum_sorted([3], 3) is None
    assert lab01.two_sum_sorted([-5, -1, 0, 3, 9], 2) == (1, 3)
    assert lab01.two_sum_sorted([1, 2, 3, 4], 100) is None


def test_three_sum_duplicates_and_empty():
    assert lab01.three_sum([]) == []
    assert lab01.three_sum([1, -1]) == []
    assert lab01.three_sum([0, 0, 0, 0]) == [[0, 0, 0]]
    assert lab01.three_sum([-1, 0, 1, 2, -1, -4]) == [[-1, -1, 2], [-1, 0, 1]]


def test_longest_substring_without_repeats():
    assert lab01.length_of_longest_substring("") == 0
    assert lab01.length_of_longest_substring("bbbbb") == 1
    assert lab01.length_of_longest_substring("abba") == 2  # left must never move backward
    assert lab01.length_of_longest_substring("pwwkew") == 3


def test_min_window_substring_edge_cases():
    assert lab01.min_window_substring("ADOBECODEBANC", "ABC") == "BANC"
    assert lab01.min_window_substring("a", "aa") == ""
    assert lab01.min_window_substring("abc", "") == ""
    assert lab01.min_window_substring("aaflslflsldkalskaaa", "aaa") == "aaa"


def test_subarray_sum_k_negatives_and_zero():
    assert lab01.subarray_sum_k([], 0) == 0
    assert lab01.subarray_sum_k([0, 0, 0], 0) == 6
    assert lab01.subarray_sum_k([1, -1, 1, -1], 0) == 4
    assert lab01.subarray_sum_k([3, 4, 7, 2, -3, 1, 4, 2], 7) == 4


def test_kadane_all_negative_and_empty():
    with pytest.raises(ValueError):
        lab01.kadane_max_subarray([])
    assert lab01.kadane_max_subarray([-8, -3, -6, -2, -5, -4]) == -2
    assert lab01.kadane_max_subarray_range([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == (6, 3, 6)


def test_dutch_flag_partition_and_difference_array():
    assert lab01.dutch_flag_partition([]) == []
    assert lab01.dutch_flag_partition([2, 0, 2, 1, 1, 0]) == [0, 0, 1, 1, 2, 2]
    arr = [5, 1, 3, 9, 3, 0, 3]
    lab01.dutch_flag_partition(arr, pivot=3)
    assert arr[:2] == [0, 1] or set(arr[:2]) == {0, 1}
    assert arr[2:5] == [3, 3, 3]
    assert set(arr[5:]) == {5, 9}

    assert lab01.difference_array_apply(0, []) == []
    assert lab01.difference_array_apply(5, [(1, 3, 2), (2, 4, 3), (0, 2, -1)]) == [
        -1,
        1,
        4,
        5,
        3,
    ]
    assert lab01.difference_array_apply(3, [(0, 2, 5)], initial=[10, 20, 30]) == [
        15,
        25,
        35,
    ]


# =====================================================================
# Lab 02: Stack, Deque, Linked List, LRU & LFU
# =====================================================================
def test_min_stack_duplicate_mins_and_empty():
    ms = lab02.MinStack()
    with pytest.raises(IndexError):
        ms.pop()
    with pytest.raises(IndexError):
        ms.get_min()
    for v in (4, 2, 2, 5):
        ms.push(v)
    assert ms.get_min() == 2
    assert ms.pop() == 5
    assert ms.get_min() == 2
    assert ms.pop() == 2
    assert ms.get_min() == 2  # second 2 must remain the min
    assert ms.pop() == 2
    assert ms.get_min() == 4


def test_daily_temperatures_and_histogram():
    assert lab02.daily_temperatures([]) == []
    assert lab02.daily_temperatures([80, 70, 70, 60]) == [0, 0, 0, 0]
    assert lab02.daily_temperatures([73, 74, 75, 71, 69, 72, 76, 73]) == [
        1,
        1,
        4,
        2,
        1,
        1,
        0,
        0,
    ]
    assert lab02.largest_rectangle_histogram([]) == 0
    assert lab02.largest_rectangle_histogram([0, 0]) == 0
    assert lab02.largest_rectangle_histogram([2, 1, 5, 6, 2, 3]) == 10
    assert lab02.largest_rectangle_histogram([2, 4]) == 4


def test_sliding_window_maximum():
    assert lab02.sliding_window_maximum([], 3) == []
    assert lab02.sliding_window_maximum([1, 2], 5) == []
    assert lab02.sliding_window_maximum([1, 3, -1, -3, 5, 3, 6, 7], 3) == [
        3,
        3,
        5,
        5,
        6,
        7,
    ]
    assert lab02.sliding_window_maximum([9, 7, 5, 3], 1) == [9, 7, 5, 3]


def test_reverse_linked_list_and_floyd_cycle():
    assert lab02.reverse_linked_list(None) is None
    single = lab02.build_linked_list([42])
    assert lab02.linked_list_to_list(lab02.reverse_linked_list(single)) == [42]
    lst = lab02.build_linked_list([1, 2, 3, 4, 5])
    assert lab02.linked_list_to_list(lab02.reverse_linked_list(lst)) == [5, 4, 3, 2, 1]

    # Cycle detection edge cases: empty, acyclic, self-loop, head-cycle, mid-cycle
    assert lab02.detect_cycle_entry(None) is None
    assert lab02.detect_cycle_entry(lab02.build_linked_list([1, 2, 3])) is None

    self_loop = lab02.ListNode(7)
    self_loop.next = self_loop
    assert lab02.detect_cycle_entry(self_loop) is self_loop

    nodes = [lab02.ListNode(i) for i in range(6)]
    for i in range(5):
        nodes[i].next = nodes[i + 1]
    nodes[5].next = nodes[2]
    assert lab02.detect_cycle_entry(nodes[0]) is nodes[2]

    nodes[5].next = nodes[0]
    assert lab02.detect_cycle_entry(nodes[0]) is nodes[0]


def test_lru_cache_eviction_and_overwrite():
    zero_cache = lab02.LRUCache(0)
    zero_cache.put(1, 1)
    assert zero_cache.get(1) == -1

    lru = lab02.LRUCache(2)
    lru.put(1, 1)
    lru.put(2, 2)
    assert lru.get(1) == 1  # key 2 is now LRU
    lru.put(3, 3)  # evicts 2
    assert lru.get(2) == -1
    lru.put(3, 30)  # overwrite refreshes 3 without evicting 1
    assert lru.get(1) == 1
    lru.put(4, 4)  # key 3 is now LRU -> evict 3
    assert lru.get(3) == -1
    assert lru.get(4) == 4


def test_lfu_cache_freq_and_lru_tie_breaking():
    zero = lab02.LFUCache(0)
    zero.put(1, 10)
    assert zero.get(1) == -1

    lfu = lab02.LFUCache(2)
    lfu.put(1, 1)
    lfu.put(2, 2)
    assert lfu.get(1) == 1  # freq(1)=2, freq(2)=1
    lfu.put(3, 3)  # evicts 2
    assert lfu.get(2) == -1
    assert lfu.get(3) == 3  # freq(1)=2, freq(3)=2; 3 is MRU among freq=2
    lfu.put(4, 4)  # tie on freq=2 broken by LRU -> evicts 1!
    assert lfu.get(1) == -1
    assert lfu.get(3) == 3
    assert lfu.get(4) == 4

    # Updating existing key bumps frequency and advances min_freq
    lfu2 = lab02.LFUCache(2)
    lfu2.put(10, 100)
    lfu2.put(20, 200)
    lfu2.put(10, 101)  # freq(10)=2, freq(20)=1
    lfu2.put(30, 300)  # evicts 20 (min_freq=1)
    assert lfu2.get(20) == -1
    assert lfu2.get(10) == 101


# =====================================================================
# Lab 03: Trees, Tries & Heaps
# =====================================================================
def test_is_valid_bst_ancestor_bounds_and_duplicates():
    assert lab03.is_valid_bst(None) is True
    assert lab03.is_valid_bst(lab03.build_tree_level_order([2, 1, 3])) is True
    # Classic trap: 3 is < 6 (local ok) but < 5 (root violated!)
    assert lab03.is_valid_bst(lab03.build_tree_level_order([5, 4, 6, None, None, 3, 7])) is False
    # Duplicate values violate strict BST
    assert lab03.is_valid_bst(lab03.build_tree_level_order([2, 2, 3])) is False


def test_lca_binary_tree_by_identity():
    root = lab03.TreeNode(5)
    n1 = lab03.TreeNode(5)
    n2 = lab03.TreeNode(1)
    n3 = lab03.TreeNode(5)  # duplicate value!
    root.left = n1
    root.right = n2
    n1.left = n3
    assert lab03.lca_binary_tree(root, n1, n3) is n1
    assert lab03.lca_binary_tree(root, n3, n2) is root


def test_max_path_sum_all_negative_and_fork():
    with pytest.raises(ValueError):
        lab03.max_path_sum(None)
    assert lab03.max_path_sum(lab03.build_tree_level_order([-3])) == -3
    assert lab03.max_path_sum(lab03.build_tree_level_order([-10, -2, -3])) == -2
    assert lab03.max_path_sum(lab03.build_tree_level_order([-10, 9, 20, None, None, 15, 7])) == 42


def test_tree_serialize_deserialize_roundtrip():
    assert lab03.deserialize_tree(lab03.serialize_tree(None)) is None
    assert lab03.deserialize_tree("") is None
    t = lab03.build_tree_level_order([1, -2, 3, None, 4, -5, None])
    encoded = lab03.serialize_tree(t)
    decoded = lab03.deserialize_tree(encoded)
    assert lab03.serialize_tree(decoded) == encoded


def test_trie_and_bitwise_trie():
    trie = lab03.Trie()
    assert trie.search("") is False
    trie.insert("")
    assert trie.search("") is True
    trie.insert("apple")
    assert trie.search("apple") is True
    assert trie.search("app") is False
    assert trie.starts_with("app") is True
    trie.insert("app")
    assert trie.search("app") is True

    assert lab03.max_xor_pair([]) == 0
    assert lab03.max_xor_pair([5]) == 0
    assert lab03.max_xor_pair([3, 10, 5, 25, 2, 8]) == 28
    assert lab03.max_xor_pair([0, 0, 0]) == 0


def test_median_finder_stream():
    mf = lab03.MedianFinder()
    with pytest.raises(ValueError):
        mf.find_median()
    stream = [5, -1, 10, 2, 2, 100]
    seen = []
    for x in stream:
        mf.add_num(x)
        seen.append(x)
        assert mf.find_median() == pytest.approx(statistics.median(seen))


def test_lazy_deletion_dual_heap_and_fuzz():
    # Specific tricky sequence: duplicate values straddling split + buried deletions
    assert lab03.sliding_window_median([], 3) == []
    assert lab03.sliding_window_median([1, 2], 3) == []
    nums = [1, 3, -1, -3, 5, 3, 6, 7]
    assert lab03.sliding_window_median(nums, 3) == [1.0, -1.0, -1.0, 3.0, 5.0, 6.0]
    assert lab03.sliding_window_median([5, 5, 5, 5], 2) == [5.0, 5.0, 5.0]
    assert lab03.sliding_window_median([7, 2, 9], 1) == [7.0, 2.0, 9.0]

    # Randomized fuzz vs exact statistics.median with heavy duplicates and negatives
    rng = random.Random(2026)
    for k in (1, 2, 5, 8):
        arr = [rng.randint(-10, 10) for _ in range(80)]
        got = lab03.sliding_window_median(arr, k)
        expected = [float(statistics.median(arr[i : i + k])) for i in range(len(arr) - k + 1)]
        assert got == expected


# =====================================================================
# Lab 04: Graphs, Dijkstra, Bellman-Ford, 0-1 BFS, DSU & Kruskal
# =====================================================================
def test_num_islands_and_rotting_oranges_non_mutating():
    assert lab04.num_islands_bfs([]) == 0
    grid = [["1", "1", "0"], ["0", "1", "0"], ["1", "0", "1"]]
    snap = [r[:] for r in grid]
    assert lab04.num_islands_bfs(grid) == 3
    assert grid == snap

    assert lab04.rotting_oranges_multisource_bfs([[0, 2]]) == 0
    assert lab04.rotting_oranges_multisource_bfs([[2, 1, 1], [0, 1, 1], [1, 0, 1]]) == -1
    oranges = [[2, 1, 1], [1, 1, 0], [0, 1, 1]]
    o_snap = [r[:] for r in oranges]
    assert lab04.rotting_oranges_multisource_bfs(oranges) == 4
    assert oranges == o_snap


def test_kahn_toposort_dag_disconnected_and_cycles():
    assert lab04.kahn_toposort(0, []) == []
    # Disconnected DAG
    order = lab04.kahn_toposort(5, [(0, 1), (2, 3)])
    assert order is not None and len(order) == 5
    assert order.index(0) < order.index(1) and order.index(2) < order.index(3)
    # Self-loop & 3-cycle
    assert lab04.kahn_toposort(2, [(0, 0)]) is None
    assert lab04.kahn_toposort(3, [(0, 1), (1, 2), (2, 0)]) is None


def test_union_find_and_kruskal_disconnected():
    uf = lab04.UnionFind(4)
    assert uf.components == 4
    assert uf.union(0, 1) is True
    assert uf.union(1, 2) is True
    assert uf.union(0, 2) is False
    assert uf.components == 2
    assert uf.connected(0, 2) is True
    assert uf.connected(0, 3) is False

    # Disconnected graph returns None for MST
    assert lab04.kruskal_mst(4, [(0, 1, 1), (2, 3, 2)]) is None
    mst = lab04.kruskal_mst(4, [(0, 1, 10), (0, 2, 6), (0, 3, 5), (1, 3, 15), (2, 3, 4)])
    assert mst is not None and mst[0] == 19 and len(mst[1]) == 3


def test_dijkstra_stale_skip_and_disconnected():
    adj = {
        0: [(1, 10), (2, 1)],
        2: [(1, 2)],
        1: [(3, 4)],
        3: [],
    }
    d = lab04.dijkstra(5, adj, 0)
    assert d[:4] == [0.0, 3.0, 1.0, 7.0]
    assert d[4] == math.inf

    with pytest.raises(ValueError):
        lab04.dijkstra(2, {0: [(1, -1)], 1: []}, 0)


def test_bellman_ford_negative_weights_and_cycles():
    # Valid negative edge without cycle
    dist, has_neg = lab04.bellman_ford(4, [(0, 1, 4), (0, 2, 5), (1, 2, -3), (2, 3, 2)], 0)
    assert has_neg is False and dist == [0.0, 4.0, 1.0, 3.0]

    # Negative cycle reachable from source 0
    _, has_neg2 = lab04.bellman_ford(3, [(0, 1, 1), (1, 2, -2), (2, 1, -1)], 0)
    assert has_neg2 is True

    # Negative cycle disconnected from source 0
    dist3, has_neg3 = lab04.bellman_ford(4, [(0, 1, 2), (2, 3, -5), (3, 2, 1)], 0)
    assert has_neg3 is False and dist3 == [0.0, 2.0, math.inf, math.inf]


def test_zero_one_bfs():
    adj = {
        0: [(1, 1), (2, 0)],
        2: [(1, 0), (3, 1)],
        1: [(3, 0)],
        3: [],
    }
    assert lab04.zero_one_bfs(4, adj, 0) == [0.0, 0.0, 0.0, 0.0]
    with pytest.raises(ValueError):
        lab04.zero_one_bfs(2, {0: [(1, 2)], 1: []}, 0)


# =====================================================================
# Lab 05: Binary Search, Backtracking & DP
# =====================================================================
def test_binary_search_variants():
    assert lab05.binary_search_exact([], 5) == -1
    assert lab05.binary_search_exact([1, 3, 5, 7], 5) == 2
    assert lab05.binary_search_exact([1, 3, 5, 7], 4) == -1

    assert lab05.lower_bound([1, 3, 5, 5, 7], 5) == 2
    assert lab05.lower_bound([1, 3, 5, 5, 7], 10) == 5
    assert lab05.lower_bound([], 0) == 0

    assert lab05.search_rotated([], 1) == -1
    assert lab05.search_rotated([4, 5, 6, 7, 0, 1, 2], 0) == 4
    assert lab05.search_rotated([4, 5, 6, 7, 0, 1, 2], 3) == -1
    assert lab05.search_rotated([3, 1], 1) == 1


def test_koko_eating_speed():
    assert lab05.koko_min_eating_speed([], 5) == 0
    assert lab05.koko_min_eating_speed([3, 6, 7, 11], 8) == 4
    assert lab05.koko_min_eating_speed([30, 11, 23, 4, 20], 5) == 30
    with pytest.raises(ValueError):
        lab05.koko_min_eating_speed([1, 2, 3], 2)


def test_subsets_and_n_queens():
    assert lab05.subsets([]) == [[]]
    assert len(lab05.subsets([1, 2, 3])) == 8
    dups = lab05.subsets_with_dup([2, 1, 2])
    assert sorted(dups) == [[], [1], [1, 2], [1, 2, 2], [2], [2, 2]]
    assert lab05.n_queens_count(1) == 1
    assert lab05.n_queens_count(2) == 0
    assert lab05.n_queens_count(4) == 2
    assert lab05.n_queens_count(8) == 92


@pytest.mark.parametrize(
    ("coins", "amount", "expected"),
    [
        ([1, 2, 5], 0, 0),
        ([1, 3, 4], 6, 2),  # greedy picks 4+1+1=3; DP finds 3+3=2
        ([2], 3, -1),
        ([1, 2, 5], 11, 3),
        ([], 5, -1),
        ([5, 10], -2, -1),
    ],
)
def test_coin_change_memo_equals_tabulation(coins, amount, expected):
    tab = lab05.coin_change_min(coins, amount)
    memo = lab05.coin_change_min_memo(coins, amount)
    assert tab == memo == expected
    if expected > 0:
        cnt, _, used = lab05.coin_change_min_with_trace(coins, amount)
        assert cnt == expected and len(used) == expected and sum(used) == amount


def test_lcs_reconstruct_and_lis_patience():
    length, subseq, _ = lab05.lcs_table_and_reconstruct("AGGTAB", "GXTXAYB")
    assert length == 4 and len(subseq) == 4 and subseq == "GTAB"
    assert lab05.lcs_table_and_reconstruct("", "abc")[:2] == (0, "")

    assert lab05.lis_patience([]) == 0
    assert lab05.lis_patience([7, 7, 7, 7]) == 1  # strict inequality
    assert lab05.lis_patience([10, 9, 2, 5, 3, 7, 101, 18]) == 4


def test_knapsack_01_vs_unbounded():
    assert lab05.knapsack_01_1d([], [], 10) == 0
    assert lab05.knapsack_unbounded_1d([2], [5], 0) == 0
    w, v = [2, 3, 4], [4, 5, 7]
    # cap=6: 0/1 takes (2,4)+(4,7)=11; unbounded takes three copies of (2,4)=12
    assert lab05.knapsack_01_1d(w, v, 6) == 11
    assert lab05.knapsack_unbounded_1d(w, v, 6) == 12


# =====================================================================
# Lab 06: KMP, Z-algorithm, Rabin-Karp, Bits, Fenwick & Segment Tree
# =====================================================================
@pytest.mark.parametrize(
    ("text", "pattern", "expected"),
    [
        ("aaaa", "aa", [0, 1, 2]),
        ("ababaababa", "aba", [0, 2, 5, 7]),
        ("hello", "", []),
        ("", "a", []),
        ("abc", "abcd", []),
        ("a$b$a$b", "$b", [1, 5]),  # sentinel collision guard for Z-search
    ],
)
def test_string_matchers_agree_on_overlaps_and_edges(text, pattern, expected):
    assert lab06.kmp_search(text, pattern) == expected
    assert lab06.z_search(text, pattern) == expected
    assert lab06.rabin_karp_search(text, pattern) == expected


def test_kmp_lps_and_z_array_values():
    assert lab06.kmp_lps("") == []
    assert lab06.kmp_lps("ababaca") == [0, 0, 1, 2, 3, 0, 1]
    assert lab06.kmp_lps("aabaaac") == [0, 1, 0, 1, 2, 2, 0]
    assert lab06.z_array("") == []
    assert lab06.z_array("aabxaab") == [0, 1, 0, 0, 3, 1, 0]


def test_bit_manipulation():
    assert lab06.count_set_bits(0) == 0
    assert lab06.count_set_bits(29) == 4
    assert lab06.count_set_bits((1 << 20) - 1) == 20
    with pytest.raises(ValueError):
        lab06.count_set_bits(-1)

    assert lab06.single_number_three([1, 2, 1, 3, 2, 5]) == (3, 5)
    assert lab06.single_number_three([-10, 4, -10, 7, 4, -3]) == (-3, 7)


def test_fenwick_segment_tree_and_bruteforce_fuzz():
    # Edge cases: empty & single element & min SegmentTree
    empty_bit = lab06.FenwickTree(0)
    assert empty_bit.range_sum(1, 0) == 0
    empty_seg = lab06.SegmentTree([])
    assert empty_seg.range_query(1, 0) == 0

    seg_min = lab06.SegmentTree([5, 2, 8, 1, 4], merge=min, identity=10**9)
    assert seg_min.range_query(0, 2) == 2
    assert seg_min.range_query(2, 4) == 1
    seg_min.update(3, 9)
    assert seg_min.range_query(1, 4) == 2

    # Seeded randomized fuzz: FenwickTree == SegmentTree == brute force
    rng = random.Random(42)
    for n in (1, 7, 16, 37):
        raw = [rng.randint(-50, 50) for _ in range(n)]
        bit = lab06.FenwickTree(raw)
        seg = lab06.SegmentTree(raw)
        for _ in range(150):
            if rng.random() < 0.4:
                idx = rng.randrange(n)
                delta = rng.randint(-20, 20)
                raw[idx] += delta
                bit.add(idx, delta)
                seg.add(idx, delta)
            else:
                l = rng.randrange(n)
                r = rng.randrange(l, n)
                expected = sum(raw[l : r + 1])
                assert bit.range_sum(l, r) == expected
                assert seg.range_sum(l, r) == expected


# =====================================================================
# Subprocess CLI smoke checks on all 6 labs
# =====================================================================
@pytest.mark.parametrize("lab_name", ALL_LAB_NAMES)
def test_lab_cli_help_and_main_smoke(lab_name):
    script = LABS_DIR / f"{lab_name}.py"
    help_proc = subprocess.run(
        [sys.executable, str(script), "--help"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "usage:" in help_proc.stdout.lower()

    run_proc = subprocess.run(
        [sys.executable, str(script)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert run_proc.stdout.strip() != ""
