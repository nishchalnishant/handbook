"""Lab 03 - Trees, Prefix & Bitwise Tries, and Dual-Heap Lazy Deletion.

Core invariants practiced here:
    1. `is_valid_bst`: every node in a BST must satisfy `low < node.val < high`
       inherited from ALL ancestors, not just immediate parent/child checks.
    2. `lca_binary_tree`: postorder returns the non-null witness from left/right;
       when both sides are non-null, the current node is the split point (LCA).
    3. `max_path_sum`: separate what a subtree *returns* to its parent (at most
       one positive arm) from the *global fork path* through the root (left + node + right).
    4. `Trie` & `BitwiseTrie`: share common prefixes along root-to-leaf paths;
       `BitwiseTrie` picks the opposite bit from MSB to LSB to maximize XOR.
    5. `MedianFinder` & `LazyDeletionDualHeap`: maintain `small` (max-heap) and
       `large` (min-heap) with `small_size in {large_size, large_size + 1}`.
       For sliding windows, never scan a heap to remove an outgoing value; mark it
       in `delayed` and prune lazily only when it surfaces to a heap top.

Pairs with: ../02-data-structures/08-tree.md,
            ../02-data-structures/09-trie.md,
            ../02-data-structures/10-heap.md,
            ../04-practice/data-structures/12-design.md
"""
from __future__ import annotations

import heapq
from collections import defaultdict, deque


class TreeNode:
    """Binary tree node."""

    def __init__(
        self,
        val: int = 0,
        left: TreeNode | None = None,
        right: TreeNode | None = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return f"TreeNode({self.val})"


def build_tree_level_order(values: list[int | None]) -> TreeNode | None:
    """Build a binary tree from LeetCode-style BFS level-order list."""
    if not values or values[0] is None:
        return None
    root = TreeNode(values[0])
    q: deque[TreeNode] = deque([root])
    idx = 1
    while q and idx < len(values):
        node = q.popleft()
        if idx < len(values) and values[idx] is not None:
            node.left = TreeNode(values[idx])  # type: ignore[arg-type]
            q.append(node.left)
        idx += 1
        if idx < len(values) and values[idx] is not None:
            node.right = TreeNode(values[idx])  # type: ignore[arg-type]
            q.append(node.right)
        idx += 1
    return root


def is_valid_bst(root: TreeNode | None) -> bool:
    """Validate strict BST property using inherited `(low, high)` ancestor bounds.

    Time: O(N) | Space: O(H) recursion stack.
    """

    def dfs(node: TreeNode | None, low: float, high: float) -> bool:
        if node is None:
            return True
        if not (low < node.val < high):
            return False
        return dfs(node.left, low, node.val) and dfs(node.right, node.val, high)

    return dfs(root, float("-inf"), float("inf"))


def lca_binary_tree(
    root: TreeNode | None, p: TreeNode, q: TreeNode
) -> TreeNode | None:
    """Lowest common ancestor in a general binary tree (compares by node identity).

    Assumes `p` and `q` reside in `root`.
    Time: O(N) | Space: O(H).
    """
    if root is None or root is p or root is q:
        return root
    left = lca_binary_tree(root.left, p, q)
    right = lca_binary_tree(root.right, p, q)
    if left is not None and right is not None:
        return root
    return left if left is not None else right


def max_path_sum(root: TreeNode | None) -> int:
    """Maximum sum along any non-empty simple path in a binary tree.

    Invariant: `gain(node)` returns the best *single-branch* downward sum starting
    at `node` (>= 0 because negative branches can be clipped), while updating
    `best` with the forked path `node.val + left_gain + right_gain`.
    Time: O(N) | Space: O(H).
    """
    if root is None:
        raise ValueError("tree must be non-empty")

    best = float("-inf")

    def gain(node: TreeNode | None) -> int:
        nonlocal best
        if node is None:
            return 0
        left_gain = max(0, gain(node.left))
        right_gain = max(0, gain(node.right))
        best = max(best, node.val + left_gain + right_gain)
        return node.val + max(left_gain, right_gain)

    gain(root)
    return int(best)


def serialize_tree(root: TreeNode | None) -> str:
    """Encode a binary tree as a comma-separated preorder string with `#` nulls."""
    tokens: list[str] = []

    def preorder(node: TreeNode | None) -> None:
        if node is None:
            tokens.append("#")
            return
        tokens.append(str(node.val))
        preorder(node.left)
        preorder(node.right)

    preorder(root)
    return ",".join(tokens)


def deserialize_tree(data: str) -> TreeNode | None:
    """Decode a preorder string produced by `serialize_tree`."""
    if not data:
        return None
    it = iter(data.split(","))

    def build() -> TreeNode | None:
        tok = next(it, "#")
        if tok == "#":
            return None
        node = TreeNode(int(tok))
        node.left = build()
        node.right = build()
        return node

    return build()


class _TrieNode:
    __slots__ = ("children", "is_end")

    def __init__(self) -> None:
        self.children: dict[str, _TrieNode] = {}
        self.is_end: bool = False


class Trie:
    """Prefix tree supporting O(L) `insert`, `search`, and `starts_with`."""

    def __init__(self) -> None:
        self.root = _TrieNode()

    def insert(self, word: str) -> None:
        node = self.root
        for ch in word:
            if ch not in node.children:
                node.children[ch] = _TrieNode()
            node = node.children[ch]
        node.is_end = True

    def _walk(self, prefix: str) -> _TrieNode | None:
        node = self.root
        for ch in prefix:
            node = node.children.get(ch)  # type: ignore[assignment]
            if node is None:
                return None
        return node

    def search(self, word: str) -> bool:
        node = self._walk(word)
        return node is not None and node.is_end

    def starts_with(self, prefix: str) -> bool:
        return self._walk(prefix) is not None


class _BitTrieNode:
    __slots__ = ("bit0", "bit1")

    def __init__(self) -> None:
        self.bit0: _BitTrieNode | None = None
        self.bit1: _BitTrieNode | None = None


class BitwiseTrie:
    """Fixed-width MSB-to-LSB binary trie for O(W) maximum XOR queries."""

    def __init__(self, num_bits: int = 31) -> None:
        if num_bits <= 0:
            raise ValueError("num_bits must be positive")
        self.num_bits = num_bits
        self.root = _BitTrieNode()
        self._empty = True

    def insert(self, num: int) -> None:
        if num < 0:
            raise ValueError("BitwiseTrie expects non-negative integers")
        node = self.root
        for shift in range(self.num_bits - 1, -1, -1):
            b = (num >> shift) & 1
            if b == 0:
                if node.bit0 is None:
                    node.bit0 = _BitTrieNode()
                node = node.bit0
            else:
                if node.bit1 is None:
                    node.bit1 = _BitTrieNode()
                node = node.bit1
        self._empty = False

    def max_xor_with(self, num: int) -> int:
        if self._empty:
            raise ValueError("BitwiseTrie is empty")
        if num < 0:
            raise ValueError("BitwiseTrie expects non-negative integers")
        node = self.root
        best = 0
        for shift in range(self.num_bits - 1, -1, -1):
            b = (num >> shift) & 1
            want = 1 - b
            if want == 1:
                if node.bit1 is not None:
                    best |= 1 << shift
                    node = node.bit1
                else:
                    assert node.bit0 is not None
                    node = node.bit0
            else:
                if node.bit0 is not None:
                    best |= 1 << shift
                    node = node.bit0
                else:
                    assert node.bit1 is not None
                    node = node.bit1
        return best


def max_xor_pair(nums: list[int]) -> int:
    """Maximum XOR `nums[i] ^ nums[j]` over all pairs `(i, j)` in O(N * W) time."""
    if not nums:
        return 0
    max_val = max(nums)
    if min(nums) < 0:
        raise ValueError("max_xor_pair expects non-negative integers")
    bits = max(1, max_val.bit_length())
    trie = BitwiseTrie(num_bits=bits)
    best = 0
    trie.insert(nums[0])
    for x in nums[1:]:
        best = max(best, trie.max_xor_with(x))
        trie.insert(x)
    return best


class MedianFinder:
    """Streaming median via two balanced heaps.

    Invariant:
        1. `len(small) == len(large)` or `len(small) == len(large) + 1`.
        2. Every element in `small` <= every element in `large`.
    `small` stores negated values to act as a max-heap over Python's `heapq`.
    """

    def __init__(self) -> None:
        self.small: list[int] = []  # max-heap (negated)
        self.large: list[int] = []  # min-heap

    def add_num(self, num: int) -> None:
        heapq.heappush(self.small, -num)
        heapq.heappush(self.large, -heapq.heappop(self.small))
        if len(self.small) < len(self.large):
            heapq.heappush(self.small, -heapq.heappop(self.large))

    def find_median(self) -> float:
        if not self.small:
            raise ValueError("no numbers added yet")
        if len(self.small) > len(self.large):
            return float(-self.small[0])
        return (-self.small[0] + self.large[0]) / 2.0


class LazyDeletionDualHeap:
    """Dual-heap supporting O(log N) amortized insert, delete, and median queries.

    Invariant:
        - `small_size` and `large_size` count only *live* (non-deleted) elements.
        - `small_size == large_size` or `small_size == large_size + 1`.
        - After `_rebalance()`, the top of each non-empty heap is guaranteed live
          because `_prune()` runs whenever an element reaches the top.
    """

    def __init__(self) -> None:
        self.small: list[int] = []  # max-heap (negated)
        self.large: list[int] = []  # min-heap
        self.delayed: dict[int, int] = defaultdict(int)
        self.small_size = 0
        self.large_size = 0

    def _prune_small(self) -> None:
        while self.small and self.delayed[-self.small[0]] > 0:
            val = -heapq.heappop(self.small)
            self.delayed[val] -= 1
            if self.delayed[val] == 0:
                del self.delayed[val]

    def _prune_large(self) -> None:
        while self.large and self.delayed[self.large[0]] > 0:
            val = heapq.heappop(self.large)
            self.delayed[val] -= 1
            if self.delayed[val] == 0:
                del self.delayed[val]

    def _rebalance(self) -> None:
        # Maintain small_size == large_size or small_size == large_size + 1
        if self.small_size > self.large_size + 1:
            self._prune_small()
            val = -heapq.heappop(self.small)
            self.small_size -= 1
            heapq.heappush(self.large, val)
            self.large_size += 1
        elif self.small_size < self.large_size:
            self._prune_large()
            val = heapq.heappop(self.large)
            self.large_size -= 1
            heapq.heappush(self.small, -val)
            self.small_size += 1
        self._prune_small()
        self._prune_large()

    def add(self, num: int) -> None:
        self._prune_small()
        if not self.small or num <= -self.small[0]:
            heapq.heappush(self.small, -num)
            self.small_size += 1
        else:
            heapq.heappush(self.large, num)
            self.large_size += 1
        self._rebalance()

    def remove(self, num: int) -> None:
        if self.small_size + self.large_size == 0:
            raise ValueError("cannot remove from empty LazyDeletionDualHeap")
        self._prune_small()
        self.delayed[num] += 1
        if self.small and num <= -self.small[0]:
            self.small_size -= 1
            if num == -self.small[0]:
                self._prune_small()
        else:
            self.large_size -= 1
            self._prune_large()
        self._rebalance()

    def median(self) -> float:
        if self.small_size + self.large_size == 0:
            raise ValueError("LazyDeletionDualHeap is empty")
        self._prune_small()
        self._prune_large()
        if self.small_size > self.large_size:
            return float(-self.small[0])
        return (-self.small[0] + self.large[0]) / 2.0


def sliding_window_median(nums: list[int], k: int) -> list[float]:
    """Median of every contiguous window of length `k` in O(N log N) time."""
    if k <= 0:
        raise ValueError("k must be positive")
    if not nums or k > len(nums):
        return []

    dh = LazyDeletionDualHeap()
    for i in range(k):
        dh.add(nums[i])
    out = [dh.median()]
    for i in range(k, len(nums)):
        dh.add(nums[i])
        dh.remove(nums[i - k])
        out.append(dh.median())
    return out


def demo() -> None:
    print("=== Lab 03: Trees, Tries & Dual Heaps ===")
    bst = build_tree_level_order([5, 3, 7, 2, 4, 6, 8])
    bad_bst = build_tree_level_order([5, 4, 6, None, None, 3, 7])
    print(f"is_valid_bst(valid)={is_valid_bst(bst)}, is_valid_bst(3 under 6)={is_valid_bst(bad_bst)}")

    path_tree = build_tree_level_order([-10, 9, 20, None, None, 15, 7])
    print(f"max_path_sum([-10,9,20,null,null,15,7]) -> {max_path_sum(path_tree)}")

    enc = serialize_tree(path_tree)
    dec = deserialize_tree(enc)
    print(f"serialize round-trip: {enc!r} -> {serialize_tree(dec) == enc}")

    assert bst is not None and bst.left is not None and bst.right is not None
    lca = lca_binary_tree(bst, bst.left.left, bst.left.right)  # type: ignore[arg-type]
    print(f"lca(2, 4) -> {lca}")

    trie = Trie()
    trie.insert("apple")
    print(
        f"Trie('apple'): search('apple')={trie.search('apple')}, "
        f"search('app')={trie.search('app')}, starts_with('app')={trie.starts_with('app')}"
    )

    xor_nums = [3, 10, 5, 25, 2, 8]
    print(f"max_xor_pair({xor_nums}) -> {max_xor_pair(xor_nums)}")

    mf = MedianFinder()
    stream = [5, 15, 1, 3]
    medians = []
    for x in stream:
        mf.add_num(x)
        medians.append(mf.find_median())
    print(f"MedianFinder stream {stream} -> {medians}")

    sw_nums = [1, 3, -1, -3, 5, 3, 6, 7]
    print(f"sliding_window_median({sw_nums}, k=3) -> {sliding_window_median(sw_nums, 3)}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Lab 03: Trees, Tries & Heaps demo.")
    parser.parse_args()
    demo()
