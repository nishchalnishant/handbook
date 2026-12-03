"""Lab 06 - String Matching, Bit Tricks, Fenwick Tree & Segment Tree.

Core invariants practiced here:
    1. KMP (`kmp_lps`, `kmp_search`): `lps[i]` is the longest proper prefix of
       `pattern[0..i]` that is also a suffix. On mismatch, cascade backward via
       `j = lps[j - 1]`; `i` in `text` never moves backward -> O(N + M) worst-case.
    2. Z-algorithm (`z_array`, `z_search`): `z[i]` is the longest common prefix
       between `s` and `s[i:]`. Maintaining the rightmost Z-box `[l, r]` gives
       strict O(N) runtime; using a sentinel object avoids delimiter collisions.
    3. Rabin-Karp (`rabin_karp_search`): double-mod polynomial rolling hash keeps
       collision odds negligible while verifying candidate slices in O(N + M) avg.
    4. Bit tricks (`count_set_bits`, `single_number_three`):
       - `n &= n - 1` clears the lowest set bit in O(popcount).
       - `xor_all & -xor_all` isolates a bit where two unique numbers differ,
         partitioning the array so each half contains one unique survivor.
    5. Fenwick Tree (`FenwickTree`): 1-indexed internal array where `tree[i]`
       owns the last `i & -i` elements `(i - lowbit(i), i]`.
    6. Segment Tree (`SegmentTree`): iterative `2N` bottom-up tree storing
       associative aggregates over dyadic intervals, supporting O(log N) range
       queries and point updates even for non-invertible operations (min/max/sum).

Pairs with: ../03-algorithms/12-string-algorithms.md,
            ../03-algorithms/13-bit-manipulation.md,
            ../03-algorithms/15-range-queries.md
"""
from __future__ import annotations

import operator
from typing import Any, Callable, Sequence

_MOD1 = 1_000_000_007
_BASE1 = 911_382_323
_MOD2 = 1_000_000_009
_BASE2 = 972_663_749


def kmp_lps(pattern: str) -> list[int]:
    """Longest proper prefix-suffix table `lps` for `pattern` in O(M) time."""
    m = len(pattern)
    lps = [0] * m
    length = 0
    i = 1
    while i < m:
        if pattern[i] == pattern[length]:
            length += 1
            lps[i] = length
            i += 1
        elif length > 0:
            length = lps[length - 1]
        else:
            lps[i] = 0
            i += 1
    return lps


def kmp_search(text: str, pattern: str) -> list[int]:
    """Return all 0-based start indices (including overlaps) of `pattern` in `text`.

    Time: O(N + M) worst-case | Space: O(M).
    """
    if not pattern or len(pattern) > len(text):
        return []
    lps = kmp_lps(pattern)
    matches: list[int] = []
    j = 0
    for i, ch in enumerate(text):
        while j > 0 and ch != pattern[j]:
            j = lps[j - 1]
        if ch == pattern[j]:
            j += 1
            if j == len(pattern):
                matches.append(i - len(pattern) + 1)
                j = lps[j - 1]
    return matches


def _z_array_seq(seq: Sequence[Any]) -> list[int]:
    n = len(seq)
    if n == 0:
        return []
    z = [0] * n
    l = r = 0
    for i in range(1, n):
        if i <= r:
            z[i] = min(r - i + 1, z[i - l])
        while i + z[i] < n and seq[z[i]] == seq[i + z[i]]:
            z[i] += 1
        if i + z[i] - 1 > r:
            l, r = i, i + z[i] - 1
    return z


def z_array(s: str) -> list[int]:
    """Compute Z-array where `z[i]` = LCP(`s`, `s[i:]`) for `i >= 1` (`z[0] = 0`).

    Time: O(N) | Space: O(N).
    """
    return _z_array_seq(s)


def z_search(text: str, pattern: str) -> list[int]:
    """Return all 0-based start indices of `pattern` in `text` via Z-algorithm.

    Uses a `None` sentinel inside a sequence so arbitrary characters (including
    `$` or `#`) inside `text`/`pattern` can never cause false delimiter matches.
    Time: O(N + M) | Space: O(N + M).
    """
    m = len(pattern)
    if m == 0 or m > len(text):
        return []
    combined: list[Any] = list(pattern) + [None] + list(text)
    z = _z_array_seq(combined)
    offset = m + 1
    return [i - offset for i in range(offset, len(combined)) if z[i] == m]


def rabin_karp_search(text: str, pattern: str) -> list[int]:
    """Return all 0-based start indices of `pattern` in `text` via double rolling hash.

    Verifies exact slice equality on hash matches so results are 100% collision-proof.
    Time: O(N + M) expected | Space: O(1) extra (excluding output).
    """
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return []

    pow1 = pow(_BASE1, m - 1, _MOD1)
    pow2 = pow(_BASE2, m - 1, _MOD2)

    p_h1 = p_h2 = 0
    t_h1 = t_h2 = 0
    for i in range(m):
        pv = ord(pattern[i]) + 1
        tv = ord(text[i]) + 1
        p_h1 = (p_h1 * _BASE1 + pv) % _MOD1
        p_h2 = (p_h2 * _BASE2 + pv) % _MOD2
        t_h1 = (t_h1 * _BASE1 + tv) % _MOD1
        t_h2 = (t_h2 * _BASE2 + tv) % _MOD2

    matches: list[int] = []
    if t_h1 == p_h1 and t_h2 == p_h2 and text[:m] == pattern:
        matches.append(0)

    for i in range(m, n):
        out_v = ord(text[i - m]) + 1
        in_v = ord(text[i]) + 1
        t_h1 = ((t_h1 - out_v * pow1) * _BASE1 + in_v) % _MOD1
        t_h2 = ((t_h2 - out_v * pow2) * _BASE2 + in_v) % _MOD2
        start = i - m + 1
        if t_h1 == p_h1 and t_h2 == p_h2 and text[start : start + m] == pattern:
            matches.append(start)

    return matches


def count_set_bits(n: int) -> int:
    """Count `1` bits in non-negative integer `n` via Brian Kernighan's `n &= n - 1`."""
    if n < 0:
        raise ValueError("n must be non-negative")
    count = 0
    while n:
        n &= n - 1
        count += 1
    return count


def single_number_three(nums: list[int]) -> tuple[int, int]:
    """Find the two unique integers (sorted) where every other integer appears twice.

    Invariant: `xor_all = a ^ b != 0`. Isolating `diff_bit = xor_all & -xor_all`
    splits the numbers into two disjoint groups, leaving `a` in one and `b` in
    the other while all paired values cancel in their respective group.
    Time: O(N) | Space: O(1).
    """
    if len(nums) < 2:
        raise ValueError("nums must contain at least two elements")
    xor_all = 0
    for x in nums:
        xor_all ^= x
    if xor_all == 0:
        raise ValueError("expected two distinct unique numbers with non-zero XOR")

    diff_bit = xor_all & -xor_all
    a = b = 0
    for x in nums:
        if x & diff_bit:
            a ^= x
        else:
            b ^= x
    return (a, b) if a <= b else (b, a)


class FenwickTree:
    """Binary Indexed Tree (0-indexed public API, 1-indexed internally).

    Supports O(N) construction from initial list, O(log N) point `add`,
    O(log N) `prefix_sum`, and O(log N) inclusive `range_sum(left, right)`.
    """

    def __init__(self, size_or_nums: int | list[int]) -> None:
        if isinstance(size_or_nums, int):
            if size_or_nums < 0:
                raise ValueError("size must be non-negative")
            self.n = size_or_nums
            self.tree = [0] * (self.n + 1)
        else:
            self.n = len(size_or_nums)
            self.tree = [0] * (self.n + 1)
            for i in range(1, self.n + 1):
                self.tree[i] += size_or_nums[i - 1]
                parent = i + (i & -i)
                if parent <= self.n:
                    self.tree[parent] += self.tree[i]

    def add(self, idx: int, delta: int) -> None:
        if not (0 <= idx < self.n):
            raise IndexError(f"index {idx} out of range [0, {self.n})")
        i = idx + 1
        while i <= self.n:
            self.tree[i] += delta
            i += i & -i

    def prefix_sum(self, idx: int) -> int:
        """Inclusive prefix sum `arr[0..idx]` (`0` when `idx == -1`)."""
        if idx == -1:
            return 0
        if not (0 <= idx < self.n):
            raise IndexError(f"index {idx} out of range [-1, {self.n})")
        total = 0
        i = idx + 1
        while i > 0:
            total += self.tree[i]
            i -= i & -i
        return total

    def range_sum(self, left: int, right: int) -> int:
        """Inclusive sum `arr[left..right]` (`0` if `left > right`)."""
        if left > right:
            return 0
        if not (0 <= left and right < self.n):
            raise IndexError(f"invalid inclusive range [{left}, {right}] for n={self.n}")
        return self.prefix_sum(right) - self.prefix_sum(left - 1)


class SegmentTree:
    """Iterative bottom-up Segment Tree (2N memory, 0-indexed inclusive queries).

    Defaults to range sum with `operator.add`, while supporting any associative
    `merge(left_val, right_val)` and `identity` (e.g., `min` with `math.inf`).
    """

    def __init__(
        self,
        nums: list[int],
        merge: Callable[[int, int], int] = operator.add,
        identity: int = 0,
    ) -> None:
        self.n = len(nums)
        self.merge = merge
        self.identity = identity
        self.tree = [identity] * (2 * self.n)
        for i, v in enumerate(nums):
            self.tree[self.n + i] = v
        for i in range(self.n - 1, 0, -1):
            self.tree[i] = merge(self.tree[2 * i], self.tree[2 * i + 1])

    def update(self, idx: int, value: int) -> None:
        """Set `arr[idx] = value` in O(log N)."""
        if not (0 <= idx < self.n):
            raise IndexError(f"index {idx} out of range [0, {self.n})")
        pos = idx + self.n
        self.tree[pos] = value
        pos //= 2
        while pos >= 1:
            self.tree[pos] = self.merge(self.tree[2 * pos], self.tree[2 * pos + 1])
            pos //= 2

    def add(self, idx: int, delta: int) -> None:
        """Increment `arr[idx] += delta` in O(log N)."""
        if not (0 <= idx < self.n):
            raise IndexError(f"index {idx} out of range [0, {self.n})")
        self.update(idx, self.tree[idx + self.n] + delta)

    def range_query(self, left: int, right: int) -> int:
        """Aggregate over inclusive `[left, right]` in O(log N)."""
        if left > right:
            return self.identity
        if not (0 <= left and right < self.n):
            raise IndexError(f"invalid inclusive range [{left}, {right}] for n={self.n}")

        res_left = self.identity
        res_right = self.identity
        l = left + self.n
        r = right + 1 + self.n
        while l < r:
            if l & 1:
                res_left = self.merge(res_left, self.tree[l])
                l += 1
            if r & 1:
                r -= 1
                res_right = self.merge(self.tree[r], res_right)
            l //= 2
            r //= 2
        return self.merge(res_left, res_right)

    def range_sum(self, left: int, right: int) -> int:
        """Alias for `range_query` when used as a sum segment tree."""
        return self.range_query(left, right)


def demo() -> None:
    print("=== Lab 06: String Matching, Bit Tricks & Range Queries ===")
    text, pat = "ababaababa", "aba"
    print(f"kmp_lps('ababaca') -> {kmp_lps('ababaca')}")
    print(
        f"overlap matches for {pat!r} in {text!r}: "
        f"KMP={kmp_search(text, pat)}, Z={z_search(text, pat)}, RK={rabin_karp_search(text, pat)}"
    )
    print(f"z_array('aabxaab') -> {z_array('aabxaab')}")

    print(f"count_set_bits(29 [11101b]) -> {count_set_bits(29)}")
    print(f"single_number_three([1,2,1,3,2,5]) -> {single_number_three([1,2,1,3,2,5])}")

    nums = [2, 1, 1, 3, 2, 3, 4, 5, 6, 7, 8, 9]
    bit = FenwickTree(nums)
    seg = SegmentTree(nums)
    bit.add(3, 6)
    seg.add(3, 6)
    print(
        f"range_sum(1, 5) after add(3, 6): Fenwick={bit.range_sum(1, 5)}, "
        f"SegmentTree={seg.range_sum(1, 5)}"
    )
    seg_min = SegmentTree([5, 2, 8, 1, 4], merge=min, identity=10**9)
    print(f"min SegmentTree([5,2,8,1,4]) query(0, 2)={seg_min.range_query(0, 2)}, query(1, 4)={seg_min.range_query(1, 4)}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Lab 06: Strings, Bits & Range Queries demo.")
    parser.parse_args()
    demo()
