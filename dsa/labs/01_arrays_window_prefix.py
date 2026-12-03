"""Lab 01 - Arrays, Two Pointers, Sliding Window & Prefix Sums from scratch.

Core invariants practiced here:
    1. Converging pointers (`two_sum_sorted`, `three_sum`): sorted order makes
       sum(lo, hi) monotone, so stepping one end eliminates an entire row/column
       of pairs in O(1).
    2. Variable sliding window (`length_of_longest_substring`, `min_window_substring`):
       expand `right` to satisfy/break the invariant; shrink `left` only forward.
       Never move `left` backward.
    3. Prefix sum + hash map (`subarray_sum_k`): subarray(l..r) = pref[r+1] - pref[l].
       Seed `counts[0] = 1` for the empty prefix, and query `pref - k` before
       recording `pref` (critical when `k == 0`).
    4. Kadane (`kadane_max_subarray`): local best ending at `i` is either `nums[i]`
       (start fresh) or `cur + nums[i]` (extend).
    5. Dutch National Flag (`dutch_flag_partition`): maintain four regions with
       `[0..low) < pivot`, `[low..mid) == pivot`, `[mid..high]` unknown, `(high..n-1] > pivot`.
    6. Difference array (`difference_array_apply`): `diff[l] += d; diff[r+1] -= d`
       turns O(N) range additions into O(1) edits plus a single O(N) prefix pass.

Pairs with: ../02-data-structures/01-array.md,
            ../02-data-structures/02-hashing.md,
            ../03-algorithms/02-two-pointers.md,
            ../03-algorithms/03-sliding-window.md
"""
from __future__ import annotations

from collections import Counter, defaultdict


def two_sum_sorted(nums: list[int], target: int) -> tuple[int, int] | None:
    """Return 0-based indices `(i, j)` with `i < j` and `nums[i] + nums[j] == target`.

    Invariant: `nums` is sorted non-decreasing. Every index `< lo` summed too
    small with `hi`, and every index `> hi` summed too large with `lo`.
    Time: O(N) | Space: O(1).
    """
    lo, hi = 0, len(nums) - 1
    while lo < hi:
        s = nums[lo] + nums[hi]
        if s == target:
            return (lo, hi)
        if s < target:
            lo += 1
        else:
            hi -= 1
    return None


def three_sum(nums: list[int], target: int = 0) -> list[list[int]]:
    """Return all unique sorted triplets `[a, b, c]` summing to `target`.

    Invariant: sorting lets us skip duplicate values at `i`, `lo`, and `hi` in
    O(1) per pointer move, without using a hash set of tuples.
    Time: O(N^2) | Space: O(N) for sorted copy (excluding output).
    """
    n = len(nums)
    if n < 3:
        return []
    arr = sorted(nums)
    out: list[list[int]] = []

    for i in range(n - 2):
        if i > 0 and arr[i] == arr[i - 1]:
            continue
        # Early bounds pruning: smallest and largest possible sums with arr[i].
        if arr[i] + arr[i + 1] + arr[i + 2] > target:
            break
        if arr[i] + arr[n - 2] + arr[n - 1] < target:
            continue

        lo, hi = i + 1, n - 1
        while lo < hi:
            s = arr[i] + arr[lo] + arr[hi]
            if s < target:
                lo += 1
            elif s > target:
                hi -= 1
            else:
                out.append([arr[i], arr[lo], arr[hi]])
                lo += 1
                hi -= 1
                while lo < hi and arr[lo] == arr[lo - 1]:
                    lo += 1
                while lo < hi and arr[hi] == arr[hi + 1]:
                    hi -= 1
    return out


def length_of_longest_substring(s: str) -> int:
    """Length of the longest substring without duplicate characters.

    Invariant: `s[left : right + 1]` contains strictly unique characters.
    Using `max(left, last_seen[ch] + 1)` prevents `left` from ever jumping
    backward (the classic `"abba"` bug).
    Time: O(N) | Space: O(min(N, |Sigma|)).
    """
    last_seen: dict[str, int] = {}
    left = 0
    best = 0
    for right, ch in enumerate(s):
        if ch in last_seen:
            left = max(left, last_seen[ch] + 1)
        last_seen[ch] = right
        best = max(best, right - left + 1)
    return best


def min_window_substring(s: str, t: str) -> str:
    """Shortest substring of `s` containing every character of `t` with multiplicity.

    Invariant: `formed == required` holds iff the current window `[left..right]`
    covers all required character counts from `t`.
    Time: O(|s| + |t|) | Space: O(|Sigma|).
    """
    if not t or len(t) > len(s):
        return ""

    need = Counter(t)
    required = len(need)
    window: dict[str, int] = defaultdict(int)
    formed = 0

    best_len = float("inf")
    best_span = (0, 0)
    left = 0

    for right, ch in enumerate(s):
        if ch in need:
            window[ch] += 1
            if window[ch] == need[ch]:
                formed += 1

        while formed == required:
            win_len = right - left + 1
            if win_len < best_len:
                best_len = win_len
                best_span = (left, right + 1)

            drop = s[left]
            left += 1
            if drop in need:
                if window[drop] == need[drop]:
                    formed -= 1
                window[drop] -= 1

    return "" if best_len == float("inf") else s[best_span[0] : best_span[1]]


def subarray_sum_k(nums: list[int], k: int) -> int:
    """Count contiguous subarrays summing to `k` (handles negative values and zeros).

    Invariant: `counts[p]` tracks how many prefixes strictly before the current
    index sum to `p`. Query `pref - k` before updating `counts[pref]` so an
    empty subarray is never counted when `k == 0`.
    Time: O(N) | Space: O(N).
    """
    counts: dict[int, int] = defaultdict(int)
    counts[0] = 1
    pref = 0
    total = 0
    for x in nums:
        pref += x
        total += counts.get(pref - k, 0)
        counts[pref] += 1
    return total


def kadane_max_subarray_range(nums: list[int]) -> tuple[int, int, int]:
    """Return `(max_sum, start_idx, end_idx)` for the maximum non-empty subarray.

    Invariant: `cur` is the maximum sum of any non-empty subarray ending at `i`.
    When `nums[i] > cur + nums[i]` (equivalently `cur < 0`), discarding the
    prefix strictly improves the sum.
    Time: O(N) | Space: O(1).
    """
    if not nums:
        raise ValueError("nums must be non-empty")

    cur = best = nums[0]
    cur_start = best_start = best_end = 0
    for i in range(1, len(nums)):
        if cur < 0:
            cur = nums[i]
            cur_start = i
        else:
            cur += nums[i]

        if cur > best:
            best = cur
            best_start = cur_start
            best_end = i
    return (best, best_start, best_end)


def kadane_max_subarray(nums: list[int]) -> int:
    """Maximum sum over all non-empty contiguous subarrays (handles all-negative input)."""
    return kadane_max_subarray_range(nums)[0]


def dutch_flag_partition(nums: list[int], pivot: int = 1) -> list[int]:
    """In-place 3-way partition into `< pivot`, `== pivot`, and `> pivot`.

    Invariant:
        nums[0 : low]      < pivot
        nums[low : mid]    == pivot
        nums[mid : high+1] unclassified
        nums[high+1 : n]   > pivot
    Note: swapping with `high` does NOT advance `mid` because `nums[high]` was
    unclassified.
    Time: O(N) | Space: O(1).
    """
    low = 0
    mid = 0
    high = len(nums) - 1

    while mid <= high:
        if nums[mid] < pivot:
            nums[low], nums[mid] = nums[mid], nums[low]
            low += 1
            mid += 1
        elif nums[mid] == pivot:
            mid += 1
        else:
            nums[mid], nums[high] = nums[high], nums[mid]
            high -= 1
    return nums


def difference_array_apply(
    n: int,
    updates: list[tuple[int, int, int]],
    initial: list[int] | None = None,
) -> list[int]:
    """Apply inclusive range additions `(left, right, delta)` in O(N + U).

    Invariant: `diff[i]` stores `out[i] - out[i - 1]` relative to `initial`.
    Adding `delta` at `left` and subtracting `delta` at `right + 1` shifts
    exactly the prefix sums on `[left .. right]`.
    Time: O(N + U) | Space: O(N).
    """
    if n < 0:
        raise ValueError("n must be non-negative")
    if initial is not None and len(initial) != n:
        raise ValueError("initial length must equal n")
    if n == 0:
        return []

    diff = [0] * (n + 1)
    for left, right, delta in updates:
        if not (0 <= left <= right < n):
            raise ValueError(f"invalid inclusive range ({left}, {right}) for n={n}")
        diff[left] += delta
        diff[right + 1] -= delta

    out = [0] * n
    running = 0
    for i in range(n):
        running += diff[i]
        out[i] = running + (initial[i] if initial is not None else 0)
    return out


def demo() -> None:
    print("=== Lab 01: Arrays, Sliding Window & Prefix Sums ===")
    arr = [-4, -1, -1, 0, 1, 2]
    print(f"two_sum_sorted([2, 7, 11, 15], 9) -> {two_sum_sorted([2, 7, 11, 15], 9)}")
    print(f"three_sum({arr}) -> {three_sum(arr)}")

    s = "ADOBECODEBANC"
    print(f"length_of_longest_substring('abba') -> {length_of_longest_substring('abba')}")
    print(f"min_window_substring({s!r}, 'ABC') -> {min_window_substring(s, 'ABC')!r}")

    nums_k = [1, -1, 0, 2, -2, 3]
    print(f"subarray_sum_k({nums_k}, k=0) -> {subarray_sum_k(nums_k, 0)}")

    kad_in = [-2, 1, -3, 4, -1, 2, 1, -5, 4]
    best_sum, l_idx, r_idx = kadane_max_subarray_range(kad_in)
    print(
        f"kadane({kad_in}) -> sum={best_sum}, slice={kad_in[l_idx : r_idx + 1]} "
        f"[{l_idx}..{r_idx}]"
    )

    flags = [2, 0, 2, 1, 1, 0]
    print(f"dutch_flag_partition([2, 0, 2, 1, 1, 0]) -> {dutch_flag_partition(flags)}")

    applied = difference_array_apply(5, [(1, 3, 2), (2, 4, 3), (0, 2, -1)])
    print(f"difference_array_apply(5, [(1,3,2), (2,4,3), (0,2,-1)]) -> {applied}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Lab 01: Arrays, Window & Prefix Sums demo.")
    parser.parse_args()
    demo()
