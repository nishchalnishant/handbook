---
module: "03 — Algorithms"
topic: "Bit Manipulation"
subtopic: "Two's Complement, XOR Cancellation, Brian Kernighan n & (n-1), Lowbit n & -n, Python Unbounded Integer 0xFFFFFFFF Masking, Subset & Submask Enumeration, and Binary Bit Trie"
prerequisites: ["14-math-and-number-theory.md"]
difficulty: "intermediate"
tags: ["algorithms", "bit-manipulation", "xor", "twos-complement", "bitmask", "bit-trie"]
status: "unread"
---
# Bit Manipulation

```mermaid
flowchart TD
    B["Bit Manipulation Problem"] --> Q1{"What is the problem structure?"}
    Q1 -->|"Pairs / Triples / Missing Element"| XOR["XOR Cancellation (a^a=0) or Bit-Count Mod K"]
    Q1 -->|"Power of 2 / Popcount / Bit Checks"| BK["Brian Kernighan n & (n-1) / DP i >> 1"]
    Q1 -->|"Isolate Rightmost 1-Bit / Split Pair"| LSB["Lowbit n & -n (Two's Complement)"]
    Q1 -->|"Add Without + / 32-Bit Sign Wrap"| ADD["(a ^ b) + ((a & b) << 1) with & 0xFFFFFFFF"]
    Q1 -->|"Subsets / State DP (N <= 20)"| MASK["Bitmask Loop (1 << n) & Submask (sub - 1) & mask"]
    Q1 -->|"Max XOR of Any Two Array Elements"| TRIE["Prefix-Set Greedy or MSB->LSB Bit Trie"]
```

## 1. The Problem & Intuition

Hash sets and frequency counters find missing or unique elements in $O(N)$ time, yet they spend $O(N)$ extra heap memory tracking seen values. Bitwise operations pack up to 32 or 64 independent boolean flags—or an entire subset of $N \le 20$ items—into a single CPU word, executing comparisons, cancellations, and state transitions in $O(1)$ hardware cycles with $O(1)$ auxiliary memory.

The two recurring challenges in interviews are algebraic trickiness and **language integer width**. Algebraically, a tiny handful of identities (`a ^ a = 0`, `n & (n - 1)`, `n & -n`, and `(sub - 1) & mask`) solve almost the entire bit-manipulation category once you recognize why they work. Practically, **Python integers have arbitrary precision** rather than fixed 32-bit registers: negative numbers behave as if padded on the left with infinitely many `1`s, silently breaking C++/Java loops like `while n: n >>= 1` unless you explicitly mask with `0xFFFFFFFF`.

| Operator | Symbol | Example | Result | Semantics & Precedence Warning |
|---|---|---|---|---|
| **AND** | `&` | `5 & 3` | `1` | `1` only where both bits are `1` (`==` binds tighter than `&`!) |
| **OR** | `\|` | `5 \| 3` | `7` | `1` where either bit is `1` |
| **XOR** | `^` | `5 ^ 3` | `6` | `1` where bits differ (`a ^ a = 0`, `a ^ 0 = a`) |
| **NOT** | `~` | `~5` | `-6` | Flips all bits (`~x == -x - 1` in two's complement) |
| **Left Shift** | `<<` | `1 << 3` | `8` | Multiplies by $2^k$ (`+`/`-` bind tighter than `<<`!) |
| **Right Shift** | `>>` | `8 >> 2` | `2` | Arithmetic right shift (sign-extending on negatives; Java `>>>` is logical zero-fill) |

## 2. First-Principles Mechanics & The 8 Essential Tricks

### Two's Complement & Python's Arbitrary-Width Trap

In $w$-bit signed two's complement arithmetic, negating an integer flips every bit and adds `1`:

$$-n = \sim n + 1$$

Because Java and C++ `int` values are fixed at 32 bits, `~0` is `-1` (`0xFFFFFFFF`) and carrying past bit 31 overflows cleanly. In Python, integers expand arbitrarily, so `-5` behaves as `...11111011` with an endless prefix of `1` bits:
- Arithmetic right shift `(-5) >> 1` evaluates to `-3`, and repeating `n >>= 1` eventually gets stuck at `-1` forever (`-1 >> 1 == -1`)!
- In *Sum of Two Integers* (`get_sum`), carry bits above bit 31 keep propagating leftward infinitely on negative inputs unless masked each step with `MASK = 0xFFFFFFFF`, then sign-restored at the end (`a if a <= 0x7FFFFFFF else ~(a ^ MASK)`).

### The 8 Essential Bit Tricks

1. **XOR Cancellation (`Single Number`, `Missing Number`, `Single Number II / III`):** XOR is associative, commutative, and self-inverse (`a ^ a = 0`, `a ^ 0 = a`). Folding all elements cancels pairs in $O(N)$ time and $O(1)$ space. When elements appear *three* times (`Single Number II`), track `(ones, twos)` per bit modulo 3 (`ones = (ones ^ x) & ~twos; twos = (twos ^ x) & ~ones`), or sum bit positions mod 3. When *two* singles exist (`Single Number III`), `xor_all = a ^ b` has at least one set bit where `a` and `b` differ; partition the array by `xor_all & -xor_all` and XOR each group.
2. **Power of Two / Power of Four:** A positive power of two has *exactly one* `1`-bit. Subtracting `1` flips that bit to `0` and all trailing zeros to `1`, so `(n & (n - 1)) == 0` iff `n > 0` has one bit set (`n > 0` is mandatory because `0 & -1 == 0`). For **Power of Four**, additionally require the single bit to sit at an even position: `(n & 0xAAAAAAAA) == 0` (or `n % 3 == 1`).
3. **Brian Kernighan Popcount (`n & (n - 1)`):** Because `n & (n - 1)` always clears *exactly* the lowest set bit, looping `while n: n &= n - 1` runs in $O(\text{popcount}(n))$ steps instead of 32. For *Counting Bits* (`0..n`), DP reuses shifted prefixes: `dp[i] = dp[i >> 1] + (i & 1)` (or `dp[i] = dp[i & (i - 1)] + 1`) in $O(N)$ total.
4. **Single-Bit Manipulation (`get`, `set`, `clear`, `toggle`):**
   - Get bit `i`: `(n >> i) & 1`
   - Set bit `i`: `n | (1 << i)`
   - Clear bit `i`: `n & ~(1 << i)`
   - Toggle bit `i`: `n ^ (1 << i)`
5. **Lowest Set Bit (`n & -n`):** Substituting `-n = ~n + 1`, every bit strictly *below* the rightmost `1` of `n` is `0` in `n`, flips to `1` in `~n`, and overflows to `0` when adding `+1`—which carries into the rightmost `1` position itself (`1` in both `n` and `~n + 1`), while every bit strictly *above* stays inverted (`b & ~b == 0`). Hence `n & -n` isolates the exact lowest set bit, powering Fenwick Trees and `Single Number III`.
6. **Reverse Bits (32-Bit Shift/OR):** Extract LSB `n & 1`, append to `res = (res << 1) | (n & 1)`, shift `n >>= 1`, and loop **all 32 iterations** even after `n` reaches `0` so leading zeros shift into the reversed low bits.
7. **Binary Addition Without `+` (`Sum of Two Integers`):** Bitwise addition separates into carry-free sum (`a ^ b`) and carry propagation (`(a & b) << 1`). Repeat while carry is non-zero (masked to `0xFFFFFFFF` in Python).
8. **Subset & Submask Enumeration (`(sub - 1) & mask`):** Every integer `mask` in `0 .. (1 << n) - 1` encodes a subset of `n` elements (`mask & (1 << i)`). Better yet, iterating over every submask of a given `mask` does **not** require testing all $2^n$ candidates—loop `sub = mask; while sub: ...; sub = (sub - 1) & mask`, which skips every unset bit of `mask` via binary borrow. Across all $2^n$ outer masks, the total number of inner iterations is $\sum_{k=0}^{n} \binom{n}{k} 2^k = (1 + 2)^n = \mathbf{3^n}$ rather than $4^n$!

Beyond those 8, two recurring medium/hard bit patterns complete the toolkit: **Bitwise AND of Numbers Range** (the AND of `[left..right]` is their shared binary prefix—shift both right until equal, then shift left), and **Maximum XOR of Two Numbers** (either greedily test candidate prefix bits from MSB `31` down to `0` using a hash set of prefixes, or insert numbers MSB-to-LSB into a 2-child **Binary Bit Trie** and greedily branch toward `1 - bit`).

## 3. Worked Step-by-Step Trace

### Trace A: `n & (n - 1)` vs. `n & -n` (8-Bit Two's Complement on `n = 12`)

Represent `n = 12` in 8-bit binary: `00001100`.
- **Brian Kernighan (`n & (n - 1)`):**
  1. `12 = 00001100`, `11 = 00001011` $\implies$ `12 & 11 = 00001000 (8)` (`count = 1`, lowest bit at position 2 cleared).
  2. `8 = 00001000`, `7 = 00000111` $\implies$ `8 & 7 = 00000000 (0)` (`count = 2`, lowest bit at position 3 cleared). Loop terminates after 2 iterations!
- **Lowbit (`n & -n`):**
  1. `~12 = 11110011`.
  2. `-12 = ~12 + 1 = 11110100`.
  3. `12 & -12 = 00001100 & 11110100 = 00000100 (4)` — isolating bit 2 ($2^2 = 4$).

### Trace B: `get_sum(-1, 2)` in Python With `0xFFFFFFFF` Masking

Let `MASK = 0xFFFFFFFF`:
- Start: `a = -1 & MASK = 0xFFFFFFFF`, `b = 2 & MASK = 0x00000002`.
- Step 1: `carry = ((0xFFFFFFFF & 2) << 1) & MASK = 4`; `a = (0xFFFFFFFF ^ 2) & MASK = 0xFFFFFFFD`; `b = 4`.
- Step 2: `carry = ((0xFFFFFFFD & 4) << 1) & MASK = 8`; `a = 0xFFFFFFF9`; `b = 8`.
- ...Carry ripples upward through `0x00000008, ..., 0x80000000` until `0x80000000 << 1 & 0xFFFFFFFF == 0`!
- Final: `a = 0x00000001`, `b = 0`. Since `a <= 0x7FFFFFFF`, return `1`. (If final `a` were `0xFFFFFFFE` from `-3 + 1`, `a > 0x7FFFFFFF` triggers `~(a ^ MASK)` $\implies$ `-2`.)

### Trace C: Submask Enumeration `sub = (sub - 1) & mask` (`mask = 0b1011`)

Start `sub = 1011`:
1. Visit `1011` $\to$ `(1011 - 1) & 1011 = 1010 & 1011 = 1010`.
2. Visit `1010` $\to$ `(1010 - 1) & 1011 = 1001 & 1011 = 1001`.
3. Visit `1001` $\to$ `(1001 - 1) & 1011 = 1000 & 1011 = 1000`.
4. Visit `1000` $\to$ `(1000 - 1) & 1011 = 0111 & 1011 = 0011` *(borrowing across bit 2 jumps straight over `01xx`!)*.
5. Visit `0011 -> 0010 -> 0001 -> 0000` (stop, handle empty subset `0` separately if needed).

All 7 non-empty submasks of a 3-bit mask visited in 7 $O(1)$ steps—zero wasted checks!

## 4. Minimal Code Pattern

```python
from functools import reduce
from operator import xor


def single_number(nums: list[int]) -> int:
    return reduce(xor, nums, 0)  # pairs cancel via a ^ a = 0


def single_number_ii(nums: list[int]) -> int:
    ones = twos = 0
    for n in nums:
        ones = (ones ^ n) & ~twos  # update ones using old twos
        twos = (twos ^ n) & ~ones  # update twos using new ones
    return ones


def single_number_iii(nums: list[int]) -> list[int]:
    xor_all = reduce(xor, nums, 0)
    lowbit = xor_all & -xor_all  # lowest bit where the two singles differ
    a = 0
    for n in nums:
        if n & lowbit:
            a ^= n
    return [a, xor_all ^ a]


def missing_number(nums: list[int]) -> int:
    res = len(nums)
    for i, v in enumerate(nums):
        res ^= i ^ v
    return res


def is_power_of_two(n: int) -> bool:
    return n > 0 and (n & (n - 1)) == 0


def is_power_of_four(n: int) -> bool:
    return n > 0 and (n & (n - 1)) == 0 and (n & 0xAAAAAAAA) == 0


def hamming_weight(n: int) -> int:
    n &= 0xFFFFFFFF  # guard against negative sign extension
    count = 0
    while n:
        n &= n - 1  # Brian Kernighan: clears lowest set bit
        count += 1
    return count


def count_bits(n: int) -> list[int]:
    dp = [0] * (n + 1)
    for i in range(1, n + 1):
        dp[i] = dp[i >> 1] + (i & 1)
    return dp


def bit_ops_demo(n: int, i: int) -> tuple[int, int, int, int, int]:
    get_b = (n >> i) & 1
    set_b = n | (1 << i)
    clear_b = n & ~(1 << i)
    toggle_b = n ^ (1 << i)
    lsb = n & -n
    return get_b, set_b, clear_b, toggle_b, lsb


def reverse_bits(n: int) -> int:
    result = 0
    for _ in range(32):
        result = (result << 1) | (n & 1)
        n >>= 1
    return result


def get_sum(a: int, b: int) -> int:
    MASK = 0xFFFFFFFF
    MAX_INT = 0x7FFFFFFF
    a &= MASK
    b &= MASK
    while b:
        carry = ((a & b) << 1) & MASK
        a = (a ^ b) & MASK
        b = carry
    return a if a <= MAX_INT else ~(a ^ MASK)


def range_bitwise_and(left: int, right: int) -> int:
    shift = 0
    while left < right:
        left >>= 1
        right >>= 1
        shift += 1
    return left << shift


def reverse_integer_32bit(x: int) -> int:
    INT_MAX = 2**31 - 1
    sign = -1 if x < 0 else 1
    x = abs(x)
    res = 0
    while x:
        digit = x % 10
        x //= 10
        if res > INT_MAX // 10 or (res == INT_MAX // 10 and digit > (7 if sign > 0 else 8)):
            return 0
        res = res * 10 + digit
    return sign * res


def all_subsets(nums: list[int]) -> list[list[int]]:
    n = len(nums)
    return [[nums[i] for i in range(n) if mask & (1 << i)] for mask in range(1 << n)]


def iter_submasks(mask: int) -> list[int]:
    subs: list[int] = []
    sub = mask
    while sub:
        subs.append(sub)
        sub = (sub - 1) & mask
    subs.append(0)
    return subs


class BitTrieNode:
    __slots__ = ("child",)

    def __init__(self) -> None:
        self.child: list[BitTrieNode | None] = [None, None]


def find_maximum_xor(nums: list[int]) -> int:
    root = BitTrieNode()
    for n in nums:
        node = root
        for i in range(31, -1, -1):
            bit = (n >> i) & 1
            if node.child[bit] is None:
                node.child[bit] = BitTrieNode()
            nxt = node.child[bit]
            assert nxt is not None
            node = nxt
    best = 0
    for n in nums:
        node = root
        curr = 0
        for i in range(31, -1, -1):
            bit = (n >> i) & 1
            want = 1 - bit
            if node.child[want] is not None:
                curr |= 1 << i
                nxt = node.child[want]
            else:
                nxt = node.child[bit]
            assert nxt is not None
            node = nxt
        best = max(best, curr)
    return best
```

Practice these tricks in [`06_strings_bits_range_queries.py`](../labs/06_strings_bits_range_queries.py), work through the problem deep dives in [Bit Manipulation Practice](../04-practice/algorithms/13-bit-manipulation.md), and inspect standalone drills in [Python Bit Manipulation Patterns](../solutions/Coding%20patterns/Bit_Manipulation/readme.md).

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Python unbounded negative `>>`** | Infinite loop on negative `n` | `-1 >> 1 == -1` forever in arbitrary precision | Mask to 32 bits (`n &= 0xFFFFFFFF`) before bit-shifting loops |
| **Missing `0xFFFFFFFF` in `get_sum`** | TLE or wrong sign on `-1 + 2` | Carry overflows past bit 31 instead of wrapping | Mask `a`, `b`, `carry` with `0xFFFFFFFF`; sign-restore via `~(a ^ 0xFFFFFFFF)` |
| **Operator precedence bug** | `(n & 1 == 0)` evaluates to `0` | `==` and `+`/`-` bind tighter than `&` and `<<` | Always parenthesize `(n & 1) == 0` and `(1 << n) - 1` |
| **Power-of-two missing `n > 0`** | Returns `True` for `0` (and `INT_MIN` traps) | `0 & -1 == 0` | Always guard with `n > 0 and (n & (n - 1)) == 0` |
| **Using XOR-all on triples** | Wrong remainder in `Single Number II` | `x ^ x ^ x == x`, not `0` | Use `(ones, twos)` mod-3 state machine or 32-bit frequency mod 3 |
| **32-slot counting sign bug in Python** | Positive `2^32 - 3` instead of `-3` | Rebuilding bit 31 sets `2^31` positively in Python | After rebuilding 32 bits, apply `if res >= 1 << 31: res -= 1 << 32` |

**What breaks first in interviews:** Writing `if n & 1 == 0:` (which Python parses as `n & (1 == 0)` $\to$ `n & False` $\to$ `0`!) or forgetting `0xFFFFFFFF` masking in `Sum of Two Integers` when the judge tests negative inputs like `a = -1, b = 1`.

## 6. Interview Angles

### Q1 [Easy]: Explain intuitively why `n & (n - 1)` clears the lowest set bit while `n & -n` isolates it, and name one edge case where naive `n & (n - 1) == 0` breaks.
- **Answer:** Subtracting `1` from `n` borrows from the rightmost `1`-bit—turning that bit into `0` and all trailing `0` bits after it into `1`s, while leaving higher bits untouched. AND-ing `n` with `n - 1` cancels the rightmost `1` and everything below it, clearing strictly the lowest set bit. By contrast, `-n = ~n + 1` flips all bits and adds `1`, which ripples a carry across all trailing `1`s in `~n` until hitting the original rightmost `1`—making that single bit match `n` while every higher bit remains inverted, so `n & -n` isolates the lowest set bit alone. Testing `n & (n - 1) == 0` for powers of two breaks at `n = 0` (`0 & -1 == 0`) unless guarded by `n > 0`.
- **Cross-questions to expect:**
  - *How does `Counting Bits` avoid $O(N \log N)$ per-number popcount?* -> Either `dp[i] = dp[i >> 1] + (i & 1)` (strip LSB) or `dp[i] = dp[i & (i - 1)] + 1` (strip lowest set bit), both strictly $O(N)$.
- **Trap:** Claiming `bin(n).count('1')` works on negative integers—`bin(-5)` is `'-0b101'`, which only counts two `'1'`s instead of 32-bit two's complement bits (`30`).

### Q2 [Medium]: Why does `Sum of Two Integers` without `+` hang in Python on negative numbers when the identical `while b:` loop passes in Java/C++?
- **Answer:** In 32-bit two's complement (Java/C++), adding `-1 + 1` produces a carry out of bit 31 that wraps off the fixed 32-bit register to `0`, terminating the loop. Because Python integers have infinite arbitrary precision, `-1` has infinitely many leading `1` bits; adding `1` pushes a carry bit upward at bit 32, 33, 34 forever without ever reaching zero. Masking `a`, `b`, and `carry` with `0xFFFFFFFF` emulates a 32-bit register, and checking `if a > 0x7FFFFFFF: return ~(a ^ 0xFFFFFFFF)` recovers Python's negative sign via two's complement inversion.
- **Cross-questions to expect:**
  - *How does `Single Number III` recover *two* unique elements in $O(N)$ time and $O(1)$ space?* -> XORing the array gives `xor_all = a ^ b`; since `a != b`, `xor_all` has at least one set bit. Taking `lowbit = xor_all & -xor_all` splits all numbers into two buckets (`num & lowbit != 0` vs `0`); duplicates fall into the same bucket and cancel, while `a` and `b` fall into opposite buckets, leaving `a` in bucket 1 and `xor_all ^ a` as `b`.
- **Trap:** Using `abs(n)` or shifting negative `n >> 1` until `n == 0` in Python—`n >> 1` converges to `-1`, creating an infinite loop.

### Q3 [Hard]: In `Maximum XOR of Two Numbers` (`LC 421`) and Bitmask DP (`N <= 20`), compare the Bit Trie vs. Prefix-Set Greedy, and prove why iterating submasks with `sub = (sub - 1) & mask` takes $O(3^N)$ total time.
- **Answer:** For *Maximum XOR*, building a 32-level binary Trie (`0/1` edges from MSB `31` down to `0`) lets each query pick the opposite bit whenever that branch exists in $O(32 N)$ worst-case time; alternatively, testing candidate answer bits MSB-to-LSB using a hash set of `num >> k` prefixes achieves the same $O(32 N)$ asymptotic with tiny code (`target = best | (1 << k)`; check if `p ^ target in prefixes`). For Bitmask DP submask loops, a mask with $k$ set bits has exactly $2^k$ submasks, and `sub = (sub - 1) & mask` visits each one in $O(1)$ without touching unset bits. Summing across all $\binom{n}{k}$ masks of size $k$ gives $\sum_{k=0}^{n} \binom{n}{k} 2^k = (1 + 2)^n = 3^n$ total operations—handling $N \le 15$ easily under interview limits where $4^N$ TLEs.
- **Cross-questions to expect:**
  - *Explain the state transitions of `ones = (ones ^ x) & ~twos; twos = (twos ^ x) & ~ones` in `Single Number II`.* -> Each bit cycles cleanly across three states `(twos, ones)`: `00 -> 01 -> 10 -> 00` whenever an incoming `1` bit arrives; `ones` updates first using old `twos`, then `twos` updates using the *new* `ones` so state `10` never flips back into `01` on the same number.
- **Trap:** Updating `twos` before `ones` or forgetting `~twos`—breaking the 3-state cycle invariant.

### Quick Problem Trigger Table

| Problem | Diff | Tier | Click Moment & Core Logic |
|---|---|---|---|
| **Single Number (`LC 136`)** | Easy | `⚡ T1` | Pairwise duplicates cancel: XOR fold all values |
| **Number of 1 Bits (`LC 191`)** | Easy | `⚡ T1` | `n &= n - 1` clears lowest set bit; mask negatives with `0xFFFFFFFF` |
| **Counting Bits (`LC 338`)** | Easy | `⚡ T1` | `dp[i] = dp[i >> 1] + (i & 1)` in $O(N)$ |
| **Missing Number (`LC 268`)** | Easy | `⚡ T1` | XOR indices `0..n` with array values (avoids sum overflow) |
| **Power of Two / Four (`LC 231`/`342`)** | Easy | `⚡ T1` | `n > 0 and (n & (n - 1)) == 0`; Power of 4 adds `& 0xAAAAAAAA == 0` |
| **Reverse Bits (`LC 190`)** | Easy | `🎯 T2` | 32-iteration `(res << 1) \| (n & 1)` and `n >>= 1` |
| **Sum of Two Integers (`LC 371`)** | Med | `🎯 T2` | `a ^ b` + `(a & b) << 1` loop with `0xFFFFFFFF` mask |
| **Single Number II / III (`LC 137`/`260`)** | Med | `🎯 T2` | `(ones, twos)` mod-3 states; LSB `xor_all & -xor_all` bucket split |
| **Bitwise AND of Range (`LC 201`)** | Med | `🎯 T2` | Shift `left, right` right until equal (common binary prefix), shift back |
| **Subsets / Bitmask DP (`LC 78`)** | Med | `⚡ T1` | `for mask in range(1 << n)` and `sub = (sub - 1) & mask` |
| **Maximum XOR of Two Numbers (`LC 421`)** | Hard | `⚡ T1` | MSB-to-LSB greedy prefix set or Binary Bit Trie ($O(32 N)$) |

## 7. Takeaways & Connections

- **Two workhorse identities:** `n & (n - 1)` clears the lowest set bit (Kernighan popcount & power-of-two test); `n & -n` isolates the lowest set bit (Fenwick Trees & `Single Number III` partitioning).
- **Python 32-bit hygiene:** Always mask with `& 0xFFFFFFFF` when simulating 32-bit unsigned/signed shifts or carry loops, and always parenthesize `(n & 1) == 0` and `(1 << k) - 1`.
- **Submask speedup:** Enumerating all submasks of all masks takes $O(3^N)$ via `sub = (sub - 1) & mask` instead of $O(4^N)$.
- **Next & Practice:** [14-math-and-number-theory.md](14-math-and-number-theory.md) · [15-range-queries.md](15-range-queries.md) · [08-dynamic-programming.md](08-dynamic-programming.md) · [06-backtracking.md](06-backtracking.md) · [Bit Manipulation Practice](../04-practice/algorithms/13-bit-manipulation.md) · [Bits & Range Queries Lab (`06_strings_bits_range_queries.py`)](../labs/06_strings_bits_range_queries.py) · [Python Bit Manipulation Templates](../solutions/Coding%20patterns/Bit_Manipulation/readme.md)
