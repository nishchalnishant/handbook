"""Lab 05 - Binary Search, Backtracking & Dynamic Programming from scratch.

Core invariants practiced here:
    1. Binary search (`binary_search_exact`, `lower_bound`, `search_rotated`,
       `koko_min_eating_speed`):
       - Exact search uses closed `[lo, hi]` with `lo <= hi`.
       - Lower bound / search on answer shrinks a monotone boundary `[lo, hi)`
         or `[lo, hi]` where `feasible(hi)` stays True.
       - Rotated array check: at least one of `[lo..mid]` or `[mid..hi]` is sorted.
    2. Backtracking (`subsets`, `subsets_with_dup`, `n_queens_count`):
       sort first for duplicate skipping (`i > start and nums[i] == nums[i-1]`);
       use O(1) conflict sets `(cols, r - c, r + c)` in N-Queens.
    3. Memoization vs Tabulation (`coin_change_min_memo`, `coin_change_min`):
       identical state transitions (`min(1 + f(rem - c))`); top-down explores
       reachable states while bottom-up builds `0..amount` iteratively.
    4. Sequence DP (`lcs_table_and_reconstruct`, `lis_patience`):
       - LCS aligns prefixes `(i, j)` in O(MN) and walks back to reconstruct.
       - LIS patience sorting maintains `tails[len-1]` = minimum possible tail
         of an increasing subsequence of length `len`, giving O(N log N).
    5. Knapsack loop direction (`knapsack_01_1d` vs `knapsack_unbounded_1d`):
       the *only* structural code change is inner loop backward (use each item
       at most once) vs forward (reuse items freely).

Pairs with: ../03-algorithms/04-binary-search.md,
            ../03-algorithms/06-backtracking.md,
            ../03-algorithms/07-recursion-to-dp.md,
            ../03-algorithms/08-dynamic-programming.md
"""
from __future__ import annotations

from bisect import bisect_left
from functools import lru_cache


def binary_search_exact(nums: list[int], target: int) -> int:
    """Return an index where `nums[idx] == target` in sorted `nums`, or `-1`.

    Time: O(log N) | Space: O(1).
    """
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = lo + (hi - lo) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def lower_bound(nums: list[int], target: int) -> int:
    """Smallest index `i` in sorted `nums` with `nums[i] >= target` (or `len(nums)`).

    Invariant: half-open `[lo, hi)` keeps all elements `< lo` strictly `< target`
    and all elements `>= hi` guaranteed `>= target`.
    Time: O(log N) | Space: O(1).
    """
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def search_rotated(nums: list[int], target: int) -> int:
    """Search `target` in a rotated sorted array with distinct elements (`-1` if absent).

    Time: O(log N) | Space: O(1).
    """
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = lo + (hi - lo) // 2
        if nums[mid] == target:
            return mid
        if nums[lo] <= nums[mid]:
            if nums[lo] <= target < nums[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:
            if nums[mid] < target <= nums[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    return -1


def koko_min_eating_speed(piles: list[int], h: int) -> int:
    """Minimum integer eating speed `k` so all piles finish in `<= h` hours.

    Invariant: `feasible(k)` is monotone non-decreasing in `k`. Binary search
    keeps `hi` always feasible and converges on the smallest feasible `k`.
    Time: O(N log(max(piles))) | Space: O(1).
    """
    if not piles:
        return 0
    if h < len(piles):
        raise ValueError("impossible: hours h cannot be less than number of piles")

    def feasible(speed: int) -> bool:
        hours = 0
        for p in piles:
            hours += (p + speed - 1) // speed
        return hours <= h

    lo, hi = 1, max(piles)
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if feasible(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def subsets(nums: list[int]) -> list[list[int]]:
    """All `2^N` subsets of distinct integers via backtracking."""
    res: list[list[int]] = []
    path: list[int] = []

    def dfs(start: int) -> None:
        res.append(path[:])
        for i in range(start, len(nums)):
            path.append(nums[i])
            dfs(i + 1)
            path.pop()

    dfs(0)
    return res


def subsets_with_dup(nums: list[int]) -> list[list[int]]:
    """All unique subsets when `nums` may contain duplicates."""
    arr = sorted(nums)
    res: list[list[int]] = []
    path: list[int] = []

    def dfs(start: int) -> None:
        res.append(path[:])
        for i in range(start, len(arr)):
            if i > start and arr[i] == arr[i - 1]:
                continue
            path.append(arr[i])
            dfs(i + 1)
            path.pop()

    dfs(0)
    return res


def n_queens_count(n: int) -> int:
    """Number of valid placements of `n` non-attacking queens on an `n x n` board."""
    if n <= 0:
        return 0
    cols: set[int] = set()
    diag1: set[int] = set()  # r - c
    diag2: set[int] = set()  # r + c

    def place(row: int) -> int:
        if row == n:
            return 1
        total = 0
        for col in range(n):
            d1 = row - col
            d2 = row + col
            if col in cols or d1 in diag1 or d2 in diag2:
                continue
            cols.add(col)
            diag1.add(d1)
            diag2.add(d2)
            total += place(row + 1)
            cols.remove(col)
            diag1.remove(d1)
            diag2.remove(d2)
        return total

    return place(0)


def coin_change_min_memo(coins: list[int], amount: int) -> int:
    """Minimum coins to sum to `amount` using top-down memoization (`-1` if impossible)."""
    if amount < 0:
        return -1
    if amount == 0:
        return 0
    usable = sorted({c for c in coins if 0 < c <= amount})
    inf = amount + 1

    @lru_cache(maxsize=None)
    def dp(rem: int) -> int:
        if rem == 0:
            return 0
        best = inf
        for c in usable:
            if c > rem:
                break
            sub = dp(rem - c)
            if sub + 1 < best:
                best = sub + 1
        return best

    ans = dp(amount)
    return -1 if ans >= inf else ans


def coin_change_min_with_trace(
    coins: list[int], amount: int
) -> tuple[int, list[int], list[int]]:
    """Bottom-up tabulation returning `(min_coins, dp_table, chosen_coins)`.

    Time: O(amount * len(coins)) | Space: O(amount).
    """
    if amount < 0:
        return (-1, [], [])
    if amount == 0:
        return (0, [0], [])

    usable = [c for c in coins if 0 < c <= amount]
    inf = amount + 1
    dp = [inf] * (amount + 1)
    parent = [-1] * (amount + 1)
    dp[0] = 0

    for a in range(1, amount + 1):
        for c in usable:
            if c <= a and dp[a - c] + 1 < dp[a]:
                dp[a] = dp[a - c] + 1
                parent[a] = c

    if dp[amount] >= inf:
        return (-1, dp, [])

    chosen: list[int] = []
    cur = amount
    while cur > 0:
        coin = parent[cur]
        chosen.append(coin)
        cur -= coin
    return (dp[amount], dp, chosen)


def coin_change_min(coins: list[int], amount: int) -> int:
    """Minimum coins to sum to `amount` via bottom-up tabulation (`-1` if impossible)."""
    return coin_change_min_with_trace(coins, amount)[0]


def lcs_table_and_reconstruct(
    a: str, b: str
) -> tuple[int, str, list[list[int]]]:
    """Longest common subsequence length, reconstructed string, and DP table.

    Time: O(|a| * |b|) | Space: O(|a| * |b|).
    """
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = dp[i - 1][j] if dp[i - 1][j] >= dp[i][j - 1] else dp[i][j - 1]

    chars: list[str] = []
    i, j = m, n
    while i > 0 and j > 0:
        if a[i - 1] == b[j - 1]:
            chars.append(a[i - 1])
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            i -= 1
        else:
            j -= 1
    chars.reverse()
    return (dp[m][n], "".join(chars), dp)


def lis_patience(nums: list[int]) -> int:
    """Length of longest strictly increasing subsequence in O(N log N).

    Invariant: `tails[k]` holds the smallest ending value among all strictly
    increasing subsequences of length `k + 1` seen so far. Using `bisect_left`
    enforces strict inequality (`<`).
    Time: O(N log N) | Space: O(N).
    """
    tails: list[int] = []
    for x in nums:
        pos = bisect_left(tails, x)
        if pos == len(tails):
            tails.append(x)
        else:
            tails[pos] = x
    return len(tails)


def knapsack_01_1d(weights: list[int], values: list[int], capacity: int) -> int:
    """0/1 knapsack (each item used at most once) with 1D backward DP.

    Invariant: iterating `w` from `capacity` down to `wt` ensures `dp[w - wt]`
    still reflects row `i - 1` (without item `i`).
    Time: O(N * capacity) | Space: O(capacity).
    """
    if len(weights) != len(values):
        raise ValueError("weights and values must have equal length")
    if capacity <= 0 or not weights:
        return 0

    dp = [0] * (capacity + 1)
    for wt, val in zip(weights, values):
        if wt <= capacity:
            for w in range(capacity, wt - 1, -1):
                cand = dp[w - wt] + val
                if cand > dp[w]:
                    dp[w] = cand
    return dp[capacity]


def knapsack_unbounded_1d(
    weights: list[int], values: list[int], capacity: int
) -> int:
    """Unbounded knapsack (unlimited copies per item) with 1D forward DP.

    Invariant: iterating `w` from `wt` up to `capacity` lets `dp[w - wt]`
    already include copies of the current item.
    Time: O(N * capacity) | Space: O(capacity).
    """
    if len(weights) != len(values):
        raise ValueError("weights and values must have equal length")
    if capacity <= 0 or not weights:
        return 0

    dp = [0] * (capacity + 1)
    for wt, val in zip(weights, values):
        if wt <= 0:
            if val > 0:
                raise ValueError("zero/negative weight with positive value gives unbounded gain")
            continue
        if wt <= capacity:
            for w in range(wt, capacity + 1):
                cand = dp[w - wt] + val
                if cand > dp[w]:
                    dp[w] = cand
    return dp[capacity]


def demo() -> None:
    print("=== Lab 05: Binary Search, Backtracking & Dynamic Programming ===")
    sorted_arr = [1, 3, 5, 5, 7, 9]
    print(f"binary_search_exact({sorted_arr}, 7) -> {binary_search_exact(sorted_arr, 7)}")
    print(f"lower_bound({sorted_arr}, 5) -> {lower_bound(sorted_arr, 5)}")
    print(f"search_rotated([4,5,6,7,0,1,2], 0) -> {search_rotated([4,5,6,7,0,1,2], 0)}")
    print(f"koko_min_eating_speed([3,6,7,11], h=8) -> {koko_min_eating_speed([3,6,7,11], 8)}")

    print(f"subsets([1,2,3]) count={len(subsets([1,2,3]))}")
    print(f"subsets_with_dup([1,2,2]) -> {subsets_with_dup([1,2,2])}")
    print(f"n_queens_count(4)={n_queens_count(4)}, n_queens_count(8)={n_queens_count(8)}")

    min_c, dp_tbl, used = coin_change_min_with_trace([1, 3, 4], 6)
    memo_c = coin_change_min_memo([1, 3, 4], 6)
    print(f"coin_change([1,3,4], 6): tab={min_c}, memo={memo_c}, dp={dp_tbl}, used={used}")

    lcs_len, lcs_str, _ = lcs_table_and_reconstruct("abcde", "ace")
    print(f"lcs('abcde', 'ace') -> len={lcs_len}, subseq={lcs_str!r}")
    print(f"lis_patience([10,9,2,5,3,7,101,18]) -> {lis_patience([10,9,2,5,3,7,101,18])}")

    w, v, cap = [2, 3, 4], [4, 5, 7], 6
    print(
        f"knapsack cap={cap}: 0/1={knapsack_01_1d(w, v, cap)}, "
        f"unbounded={knapsack_unbounded_1d(w, v, cap)}"
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Lab 05: Binary Search, Backtracking & DP demo.")
    parser.parse_args()
    demo()
