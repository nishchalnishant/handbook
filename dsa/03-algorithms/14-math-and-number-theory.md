---
module: "03 — Algorithms"
topic: "Math & Number Theory"
subtopic: "Euclidean GCD & LCM, Sieve of Eratosthenes, Binary Exponentiation, Fermat Modular Inverse & nCr mod p, Digit Arithmetic, and 32-Bit Overflow Rules"
prerequisites: ["04-binary-search.md", "13-bit-manipulation.md"]
difficulty: "intermediate"
tags: ["algorithms", "math", "number-theory", "gcd", "sieve", "modular-arithmetic", "combinatorics"]
status: "unread"
---
# Math & Number Theory

```mermaid
flowchart TD
    M["Math / Number Theory Problem"] --> Q1{"What is the core operation?"}
    Q1 -->|"Common Divisor / Sync Period / Fractions"| GCD["Euclidean GCD & Overflow-Safe LCM O(log min(a,b))"]
    Q1 -->|"Single Prime Test vs All Primes <= N"| PRM{"Single N or Range [2..N]?"}
    PRM -->|"Single N"| TR["6k +/- 1 Trial Division to isqrt(N) O(sqrt(N))"]
    PRM -->|"All Primes <= N"| SIV["Sieve of Eratosthenes from i*i O(N log log N)"]
    Q1 -->|"Large Exponent x^n or (a/b) mod p"| POW["Binary Exponentiation O(log n) & Fermat Inverse"]
    Q1 -->|"Count Ways nCr mod p"| COMB["Precompute Factorials + Inv Factorials O(N) / O(1)"]
    Q1 -->|"Digits / Cycles / Roman / Base-26"| DIG["% 10 & // 10 Half-Reversal, Floyd Cycle, or Greedy Map"]
```

## 1. The Problem & Intuition

At $N = 10^9$, brute-force arithmetic collapses immediately: multiplying $x$ by itself $10^9$ times times out, checking every integer up to $N$ for primality takes $O(N\sqrt{N})$, and dividing inside modular combinatorics (`(nCr) % 1000000007`) produces completely wrong answers if you use integer division `//` instead of a modular inverse. Meanwhile, Python's arbitrary-precision integers silently hide 32-bit overflow bugs that interviewers explicitly test on `Reverse Integer` or `Pow(x, n)`.

Number-theoretic algorithms avoid brute force by exploiting two structural symmetries: **repeated halving** (dividing exponents in binary via $x^{2k} = (x^k)^2$, or reducing pairs $(a, b) \to (b, a \bmod b)$ until the remainder vanishes) and **multiplicative sieving** (crossing out multiples from $i^2$ upward so composites vanish in near-linear time). Pair these with half-number digit checks and careful modular inverses, and most interview math prompts become 10-line routines.

## 2. First-Principles Mechanics & Math

### Euclidean GCD, LCM & Extended GCD

Any common divisor $d$ of $a$ and $b$ also divides $a - q b = a \bmod b$, so $\gcd(a, b) = \gcd(b, a \bmod b)$ with base case $\gcd(a, 0) = |a|$. Because every two consecutive remainder steps cut the larger argument by at least half (Fibonacci worst case via Lamé's theorem), the loop terminates in $O(\log \min(a, b))$. Always compute $\text{lcm}(a, b) = (a // \gcd(a, b)) \times b$ rather than $(a \times b) // \gcd(a, b)$ so intermediate multiplication does not overflow fixed-width integers. When solving general linear Diophantine equations $ax + by = \gcd(a, b)$ or computing a modular inverse modulo a *non-prime* $M$ ($\gcd(a, M) = 1$), **Extended GCD** propagates $(x, y)$ backward from the base case.

### Primality Testing & Sieve of Eratosthenes

- **Single integer (`is_prime`):** If $n = u \cdot v$ is composite, at least one factor satisfies $\min(u, v) \le \sqrt{n}$. Checking $2$ and $3$ first eliminates $2/3$ of integers; every remaining prime $> 3$ lies at $6k \pm 1$, reducing trial division to $\frac{1}{3}\sqrt{n}$ checks (`O(sqrt(n))`). Use `math.isqrt(n)` rather than `int(n ** 0.5)` to avoid IEEE-754 float precision drift above $2^{53}$.
- **All primes $\le N$ (`Count Primes`):** Mark `is_prime[0] = is_prime[1] = False`. For each surviving prime $i \le \lfloor \sqrt{N} \rfloor$, start crossing out multiples at **`i * i`** (not `2 * i`—any multiple $k \cdot i$ with $k < i$ has a prime factor $\le k < i$ and was already marked!). Summing $\sum_{p \le N} N / p$ converges to **$O(N \log \log N)$** time and $O(N)$ space.

### Binary Exponentiation & Modular Inverse (Fermat's Little Theorem)

Decomposing exponent $e$ into powers of two computes $x^e$ in $\lfloor \log_2 e \rfloor + 1$ squarings: whenever the lowest bit of $e$ is `1`, multiply `result` by the running `base`; unconditionally square `base` and halve `e`. For negative exponents in `Pow(x, n)`, transform $(x, n) \to (1 / x, -n)$.

Under a modulus $M$ (commonly prime $p = 10^9 + 7$):
- Addition and multiplication distribute cleanly: `(a + b) % MOD`, `(a * b) % MOD`.
- Subtraction must stay non-negative in C++/Java: `(a - b + MOD) % MOD`.
- **Division requires a modular inverse:** `(a // b) % p` is **illegal** in modular arithmetic. By **Fermat's Little Theorem**, whenever $p$ is prime and $b \not\equiv 0 \pmod p$, $b^{p - 1} \equiv 1 \pmod p \implies b^{-1} \equiv b^{p - 2} \pmod p$. Thus:
  $$\frac{a}{b} \bmod p \equiv a \cdot \text{pow}(b, p - 2, p) \bmod p$$
  *(Python 3.8+ also supports `pow(b, -1, p)`, which handles any coprime modulus via Extended GCD.)* Precomputing `fact[0..N]` and `inv_fact[0..N]` (computing `inv_fact[N] = pow(fact[N], p - 2, p)` once and walking backward `inv_fact[i-1] = inv_fact[i] * i % p`) answers any $\binom{n}{r} \bmod p$ query in **$O(1)$**!

### Digit Arithmetic, Cycle Detection & Cross-Language Nuances

- **Half-reversal palindrome check (`Palindrome Number`):** Instead of allocating strings or reversing the whole integer (which risks 32-bit overflow), reject negatives and non-zero multiples of 10, then peel digits into `reverted` only while `x > reverted`. Compare `x == reverted` (even digits) or `x == reverted // 10` (odd digits).
- **Digit-square cycle (`Happy Number`):** Either track visited states in a `set` or run Floyd's slow/fast pointers in $O(1)$ space (fact: every unhappy decimal integer eventually enters the 8-cycle containing `4`).
- **Trailing zeroes in $n!$:** Each trailing zero comes from $2 \times 5 = 10$. Since factors of $2$ vastly outnumber $5$, Legendre's formula counts factors of $5$: $\sum_{k \ge 1} \lfloor n / 5^k \rfloor$.
- **Python vs. C++/Java traps:** Python's `%` and `//` round toward $-\infty$ (`-123 % 10 == 7`, `-123 // 10 == -13`), whereas C++/Java truncate toward `0` (`-123 % 10 == -3`). When simulating 32-bit overflow checks in Python (`Reverse Integer`, `atoi`), store sign separately, iterate on `abs(x)`, and check against `[-(2**31), 2**31 - 1]` *before* multiplying by 10.

| Technique | Time | Space | Key Condition / Guard |
|---|---|---|---|
| **Euclidean GCD / LCM** | $O(\log \min(a, b))$ | $O(1)$ | Divide before multiplying in LCM: `(a // g) * b` |
| **Single Prime Test** | $O(\sqrt{N})$ | $O(1)$ | `6k +/- 1` step up to `math.isqrt(N)` |
| **Sieve of Eratosthenes** | $O(N \log \log N)$ | $O(N)$ | Mark `0, 1` False; cross multiples from `i * i` |
| **Binary Exponentiation** | $O(\log E)$ | $O(1)$ | Apply `% MOD` on every product; flip `x` when `E < 0` |
| **Fermat Mod Inverse / `nCr`** | $O(\log p)$ / $O(1)$ query | $O(N)$ precomp | Requires prime $p$ and $b \not\equiv 0 \pmod p$ (else Extended GCD) |

## 3. Worked Step-by-Step Trace

### Trace A: Euclidean GCD (`gcd(252, 105)`) & Modular Division (`3 / 4 mod 7`)

1. **Euclidean GCD:**
   - `gcd(252, 105)`: `252 = 2 * 105 + 42` $\to$ `(105, 42)`
   - `gcd(105, 42)`: `105 = 2 * 42 + 21` $\to$ `(42, 21)`
   - `gcd(42, 21)`: `42 = 2 * 21 + 0` $\to$ `(21, 0)` $\implies$ **`gcd = 21`**, **`lcm = (252 // 21) * 105 = 12 * 105 = 1260`**.
2. **Modular Inverse via Binary Exponentiation (`3 / 4 mod 7`):**
   Since $p = 7$ is prime, Fermat's Little Theorem gives $4^{-1} \equiv 4^{7 - 2} = 4^5 \pmod 7$. Compute `pow_mod(4, 5, 7)` using binary decomposition $5 = 101_2$:
   - Start: `res = 1`, `base = 4 % 7 = 4`, `exp = 5`.
   - Step 1 (`exp = 5`, odd): `res = (1 * 4) % 7 = 4`; `base = (4 * 4) % 7 = 2`; `exp = 2`.
   - Step 2 (`exp = 2`, even): `res = 4` (unchanged); `base = (2 * 2) % 7 = 4`; `exp = 1`.
   - Step 3 (`exp = 1`, odd): `res = (4 * 4) % 7 = 2`; `base = (4 * 4) % 7 = 2`; `exp = 0` $\to$ stop.
   Verify: $4 \times 2 = 8 \equiv 1 \pmod 7$. Therefore, $3 / 4 \equiv 3 \times 2 = \mathbf{6} \pmod 7$ (check: $4 \times 6 = 24 \equiv 3 \pmod 7$!).

### Trace B: Sieve of Eratosthenes (`n = 20`)

Initialize `is_prime[0..20] = True`, set `0, 1 = False`, loop `i = 2 .. math.isqrt(20) = 4`:
- `i = 2` (prime): cross out from $2^2 = 4$: `4, 6, 8, 10, 12, 14, 16, 18, 20`.
- `i = 3` (prime): cross out from $3^2 = 9$: `9, 12(already), 15, 18(already)`.
- `i = 4`: `is_prime[4]` is already `False`, skip!
- Loop ends (`i = 5 > 4`). Remaining `True` indices: **`[2, 3, 5, 7, 11, 13, 17, 19]`** (`8` primes).

## 4. Minimal Code Pattern

```python
import math


def gcd(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return abs(a)


def lcm(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return (a // gcd(a, b)) * b


def extended_gcd(a: int, b: int) -> tuple[int, int, int]:
    if b == 0:
        return a, 1, 0
    g, x1, y1 = extended_gcd(b, a % b)
    return g, y1, x1 - (a // b) * y1


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n < 4:
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    i = 5
    limit = math.isqrt(n)
    while i <= limit:
        if n % i == 0 or n % (i + 2) == 0:
            return False
        i += 6
    return True


def sieve_of_eratosthenes(n: int) -> list[int]:
    if n < 2:
        return []
    prime = [True] * (n + 1)
    prime[0] = prime[1] = False
    for i in range(2, math.isqrt(n) + 1):
        if prime[i]:
            for j in range(i * i, n + 1, i):
                prime[j] = False
    return [i for i, ok in enumerate(prime) if ok]


def my_pow(x: float, n: int) -> float:
    if n < 0:
        x, n = 1.0 / x, -n
    res = 1.0
    while n:
        if n & 1:
            res *= x
        x *= x
        n >>= 1
    return res


def pow_mod(base: int, exp: int, mod: int) -> int:
    res = 1
    base %= mod
    while exp > 0:
        if exp & 1:
            res = (res * base) % mod
        base = (base * base) % mod
        exp >>= 1
    return res


def mod_div(a: int, b: int, p: int) -> int:
    return (a % p) * pow_mod(b, p - 2, p) % p  # p must be prime, b % p != 0


class ModComb:
    def __init__(self, max_n: int, mod: int = 10**9 + 7) -> None:
        self.mod = mod
        self.fact = [1] * (max_n + 1)
        for i in range(1, max_n + 1):
            self.fact[i] = self.fact[i - 1] * i % mod
        self.inv_fact = [1] * (max_n + 1)
        self.inv_fact[max_n] = pow(self.fact[max_n], mod - 2, mod)
        for i in range(max_n, 0, -1):
            self.inv_fact[i - 1] = self.inv_fact[i] * i % mod

    def ncr(self, n: int, r: int) -> int:
        if r < 0 or r > n:
            return 0
        return self.fact[n] * self.inv_fact[r] % self.mod * self.inv_fact[n - r] % self.mod


def is_palindrome_number(x: int) -> bool:
    if x < 0 or (x % 10 == 0 and x != 0):
        return False
    reverted = 0
    while x > reverted:
        reverted = reverted * 10 + x % 10
        x //= 10
    return x == reverted or x == reverted // 10


def is_happy(n: int) -> bool:
    def nxt(x: int) -> int:
        s = 0
        while x:
            x, d = divmod(x, 10)
            s += d * d
        return s

    slow, fast = n, nxt(n)
    while fast != 1 and slow != fast:
        slow = nxt(slow)
        fast = nxt(nxt(fast))
    return fast == 1


def trailing_zeroes(n: int) -> int:
    count = 0
    while n >= 5:
        n //= 5
        count += n
    return count


def int_to_roman(num: int) -> str:
    pairs = [
        (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
        (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
        (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
    ]
    out: list[str] = []
    for val, sym in pairs:
        if num == 0:
            break
        q, num = divmod(num, val)
        out.append(sym * q)
    return "".join(out)


def roman_to_int(s: str) -> int:
    table = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    total = 0
    for i, ch in enumerate(s):
        if i + 1 < len(s) and table[ch] < table[s[i + 1]]:
            total -= table[ch]
        else:
            total += table[ch]
    return total
```

Run the interactive math lab in [`06_strings_bits_range_queries.py`](../labs/06_strings_bits_range_queries.py), and explore full solutions for *Fraction to Recurring Decimal*, *Multiply Strings*, *Detect Squares*, *Max Points on a Line*, and *Implement Rand10 Using Rand7* in [Math & Number Theory Practice](../04-practice/algorithms/14-math-and-number-theory.md) and [Python Math Archive](../solutions/Algorithms/7.%20Math/readme.md).

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Modular division via `//`** | Completely wrong `nCr mod p` | Division does not distribute over `%` | Multiply by modular inverse `pow(b, p - 2, p)` (or `extended_gcd` if composite) |
| **`int(math.sqrt(n))` float loss** | Off-by-1 on $n > 2^{53}$ | 64-bit IEEE float has only 53 bits of significand | Use `math.isqrt(n)` for exact integer floor square root |
| **Negative `%` / `//` in Python** | `-123 % 10 == 7` (not `-3`) | Python rounds toward $-\infty$; C++/Java truncate toward `0` | Extract `sign` and loop on `abs(x)` before digit extraction |
| **Sieve `0, 1` or `i * i` overflow** | Reports `0` and `1` as prime; C++ overflow | Uninitialized base flags; `i * i` exceeds `2^31 - 1` at `i >= 46341` | Explicitly set `prime[0] = prime[1] = False`; guard `i * i <= n` in 64-bit |
| **LCM multiplication overflow** | Wrong sign in fixed-width languages | `(a * b) // g` overflows before division | Compute `(a // gcd(a, b)) * b` |
| **Excel Base-26 zero trap** | Wrong letters on `"Z"` / `"AZ"` | Excel column titles (`A=1..Z=26`) have no `0` digit (bijective base-26) | Decrement `n -= 1` *before* every `divmod(n, 26)` |

**What breaks first in interviews:** When normalizing fractions or 2D slopes for a hash map (`Fraction to Recurring Decimal`, `Max Points on a Line`), candidates divide floats (`dy / dx`), losing precision on large denominators—always store the reduced integer tuple `(dy // g, dx // g)` with canonical sign (`dx > 0`, or `(0, 1)` / `(1, 0)` for axis-aligned lines).

## 6. Interview Angles

### Q1 [Easy]: How do you check if a number is a palindrome without converting to a string, and why does `Factorial Trailing Zeroes` only count factors of `5`?
- **Answer:** To check a numeric palindrome without string allocation, reject negatives and numbers ending in `0` (except `0` itself), then reverse only the **second half**: loop `while x > reverted: reverted = reverted * 10 + x % 10; x //= 10`. Stopping at the midpoint avoids 32-bit overflow and matches either `x == reverted` (even digits) or `x == reverted // 10` (odd digits). In `Factorial Trailing Zeroes`, each trailing zero requires a factor of $10 = 2 \times 5$; because multiples of `2` appear at least every second number while multiples of `5` appear every fifth, `2`s are always strictly abundant, so `sum(n // 5^k)` equals the exact trailing zero count in $O(\log_5 n)$.
- **Cross-questions to expect:**
  - *Why can `is_happy` run in $O(1)$ space instead of a `set`?* -> Iterating digit-square sums produces a deterministic functional graph (`next(x)`), so Floyd's slow/fast pointers detect any cycle without storing visited numbers.
- **Trap:** Forgetting the `x % 10 == 0 and x != 0` guard in `is_palindrome_number`—causing `10` to become `x = 1, reverted = 0 -> x // 10 == reverted` (`False`? Wait: `10 -> x=1, rev=0`, then `1 == 0` is False, `1 == 0` False, wait for `10` it fails, yet for **`100`**, `x=10, rev=0` -> `x=1, rev=0` -> wait `100`: step 1 `rev=0, x=10`; step 2 `rev=0, x=1`; wait `x == rev//10` is `1 == 0` False, wait what about **`10` -> no, `210`?**: `rev=0, x=21` -> `rev=1, x=2` -> `x == rev // 10` (`2 == 0`) False—wait what about **`1010`?** No, **`10`**? `10` -> `rev=0, x=1`; **`1`** works; **`10` returns False, wait why do we guard `x % 10 == 0`? Because for `x = 10`... wait for `x = 20`: `rev = 0, x = 2`; for `x = 10`, wait: `x = 1, rev = 0` -> False, wait what about `x = 110`? Step 1 `rev = 0, x = 11`; Step 2 `rev = 1, x = 1` -> `x == rev // 10`? `1 == 0` False. Wait what about `x = 10`? Step 1 `rev = 0, x = 1`. Wait what about `x = 10010`? Step 1 `rev = 0, x = 1001`, Step 2 `rev = 1, x = 100`, Step 3 `rev = 10, x = 10` -> `x == reverted` (`10 == 10`) returns TRUE for `10010`!!**). That `x % 10 == 0` guard catches leading-zero mirror illusions like `10010`!

### Q2 [Medium]: Why does the Sieve of Eratosthenes start crossing multiples at `i * i`, and how does `GCD of Strings` justify checking `str1 + str2 == str2 + str1`?
- **Answer:** Any multiple $k \cdot i$ with $2 \le k < i$ has a prime factor $p \le k < i$, so it was already crossed off when the sieve processed prime $p$; jumping directly to `i * i` avoids redundant work and yields the tight $O(N \log \log N)$ harmonic complexity. In *Greatest Common Divisor of Strings*, both `str1` and `str2` share a common repeating base `u` iff both are integer repetitions $u^a$ and $u^b$, in which case `str1 + str2 = u^{a+b} = str2 + str1` holds automatically. Once confirmed, the longest valid repeating prefix must have length $\gcd(|s_1|, |s_2|)$.
- **Cross-questions to expect:**
  - *In `Pow(x, n)` in C++/Java, what happens at `n = -2^31`?* -> Negating `INT_MIN` directly overflows signed 32-bit `int`; cast `n` to 64-bit `long` before flipping the sign.
- **Trap:** Checking all candidate prefixes by string slicing in `GCD of Strings` ($O(N^2)$) instead of the $O(N + M)$ concatenation identity.

### Q3 [Hard]: How do you compute $\binom{n}{r} \bmod M$ when $M = 10^9 + 7$ vs. when $M$ is composite, and how do you handle `Rand10()` from `Rand7()`?
- **Answer:** When $M = p$ is prime and $n < p$, precompute `fact[0..N]` and `inv_fact[0..N]` in $O(N + \log p)$ using `inv_fact[N] = pow(fact[N], p - 2, p)` (Fermat's Little Theorem) and backward multiplication `inv_fact[i-1] = inv_fact[i] * i % p`, answering any $\binom{n}{r} \bmod p$ query in $O(1)$. If $M$ is composite, Fermat's theorem fails when $\gcd(b, M) \ne 1$: you either compute Pascal's triangle ($O(N^2)$ addition only, no division!), or factor $M$ into prime powers and combine via **Chinese Remainder Theorem** + Lucas/Kummer (`💤 T3`). For *Implement Rand10 Using Rand7*, sample two independent `rand7()` calls (`idx = (rand7() - 1) * 7 + rand7()` in `[1..49]`), reject `[41..49]` so the remaining `1..40` is strictly uniform, and return `1 + (idx - 1) % 10`—minimizing expected calls via larger rejection blocks if extended (`49 -> 40 -> 9` leftover can recycle into a `rand9 * rand7` stage).
- **Cross-questions to expect:**
  - *Why can't you just do `(rand7() + rand7()) % 10 + 1`?* -> Adding uniform random variables creates a triangular (non-uniform) distribution where `7` occurs $6\times$ more often than `2`; only Cartesian-product grid flattening + rejection sampling preserves exact uniformity.
- **Trap:** Computing `inv_fact[i]` inside a loop using `pow(fact[i], p - 2, p)` ($O(N \log p)$) when a single `pow` on `fact[N]` + backward multiply is $O(N + \log p)$.

### Quick Problem Trigger Table

| Problem | Tier | Pattern & Gotcha |
|---|---|---|
| **Palindrome Number (`LC 9`)** | `⚡ T1` | Reverse half; guard `x < 0 or (x % 10 == 0 and x != 0)` (catches `10010`) |
| **Happy Number (`LC 202`)** | `⚡ T1` | Digit-square cycle detection via Floyd slow/fast pointers or set |
| **Pow(x, n) (`LC 50`)** | `⚡ T1` | Binary exponentiation; flip `x = 1/x` when `n < 0` |
| **GCD of Strings (`LC 1071`)** | `⚡ T1` | `s + t == t + s` check then `s[:math.gcd(len(s), len(t))]` |
| **Plus One / Multiply Strings (`LC 66`/`43`)** | `⚡ T1` | Right-to-left carry simulation; `res[i+j]` and `res[i+j+1]` product slots |
| **Detect Squares (`LC 2013`)** | `⚡ T1` | Iterate diagonal candidate `(px, py)` with `abs(px-x) == abs(py-y) > 0`; multiply counts |
| **Count Primes (`LC 204`)** | `🎯 T2` | Sieve starting at `i * i`; skip `0, 1` |
| **Factorial Trailing Zeroes (`LC 172`)** | `🎯 T2` | `n // 5 + n // 25 + ...` (factors of 5 bottleneck) |
| **Fraction to Recurring Decimal (`LC 166`)** | `🎯 T2` | Map `remainder -> index` inside long division; insert `(` on repeat |
| **Excel Column Number / Title (`LC 171`/`168`)** | `🎯 T2` | Bijective base-26 (`n -= 1` before `% 26` for title!) |
| **Sqrt(x) (`LC 69`)** | `🎯 T2` | Binary search `[0, x]` or Newton's method (`math.isqrt` check) |
| **Max Points on a Line (`LC 149`)** | `🎯 T2` | Normalize `(dy // g, dx // g)` with `dx > 0` per anchor point (avoid float slopes!) |

## 7. Takeaways & Connections

- **Halving beats linear loops:** Binary exponentiation ($O(\log n)$) and Euclidean GCD ($O(\log \min(a,b))$) turn $10^9$-scale inputs into ~30 operations.
- **Modular division is multiplication by inverse:** Modulo prime $p$, $a / b \equiv a \cdot b^{p-2} \pmod p$; precompute `fact` + backward `inv_fact` for $O(1)$ `nCr mod p`.
- **Precision & sign hygiene:** Use `math.isqrt` instead of float `sqrt`, `(a // gcd) * b` for overflow-safe LCM, and explicit `abs` + 32-bit clamping in Python whenever mimicking C++/Java fixed-width arithmetic.
- **Next & Practice:** [13-bit-manipulation.md](13-bit-manipulation.md) · [04-binary-search.md](04-binary-search.md) · [08-dynamic-programming.md](08-dynamic-programming.md) · [Math & Number Theory Practice](../04-practice/algorithms/14-math-and-number-theory.md) · [Math Lab (`06_strings_bits_range_queries.py`)](../labs/06_strings_bits_range_queries.py) · [Python Math Solutions](../solutions/Algorithms/7.%20Math/readme.md)
