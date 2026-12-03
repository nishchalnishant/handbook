---
module: "03 — Algorithms"
topic: "String Matching & Rolling Hash (KMP, Z, Rabin-Karp)"
subtopic: "KMP Prefix Function (LPS), Z-Box Optimization, Polynomial Rolling Hash & Double Hashing, Expand-Around-Center vs Manacher, and Suffix Array / Aho-Corasick Intuition"
prerequisites: ["../02-data-structures/03-string.md", "../02-data-structures/02-hashing.md", "03-sliding-window.md"]
difficulty: "intermediate"
tags: ["algorithms", "strings", "kmp", "z-algorithm", "rabin-karp", "rolling-hash", "manacher", "suffix-array"]
status: "unread"
---
# String Matching & Rolling Hash (KMP, Z, Rabin-Karp)

```mermaid
flowchart TD
    S["String Problem"] --> Q1{"What structure is queried?"}
    Q1 -->|"Character Counts / Anagrams / Window"| SW["Frequency Map / Sliding Window O(N)"]
    Q1 -->|"Subsequence Alignment / Edits"| DP["2D String DP (LCS / Edit Distance)"]
    Q1 -->|"Longest Palindromic Substring"| PAL{"Need Sub-Quadratic O(N)?"}
    PAL -->|"Standard Interview Bar"| EXP["Expand Around 2N-1 Centers O(N^2)"]
    PAL -->|"Explicit O(N) Follow-Up (T3)"| MAN["Manacher Symmetry Radii O(N)"]
    Q1 -->|"Exact Substring / Border / Duplicate"| MAT{"Single Pattern vs Duplicate / Multi-Pattern?"}
    MAT -->|"Single Pattern or Prefix=Suffix Border"| KMP["KMP LPS / Z-Algorithm O(N + M)"]
    MAT -->|"Duplicate Length / Rolling Check"| RK["Rabin-Karp Rolling / Double Hash O(N + M) exp"]
    MAT -->|"Many Dictionary Patterns / All Suffixes (T3)"| ADV["Trie / Aho-Corasick / Suffix Array + LCP"]
```

## 1. The Problem & Intuition

Suppose you are searching a gigabyte log stream of length $N$ for an error signature of length $M$. Brute force checks every offset `0 .. N - M`, comparing character by character from left to right. When `pattern` is `"aaaaab"` and `text` is `"aaaaaaaaab"`, brute force matches `M - 1` characters at every single offset before failing on the last character, then **rewinds the text pointer all the way back by `M - 1` steps** and throws away everything it just saw—degrading to $O(N \cdot M)$.

String matching algorithms break that quadratic barrier via two orthogonal ideas:
1. **Reuse self-similarity so the text pointer never backtracks (KMP & Z-Algorithm):** If you already matched `j` characters of `pattern` before hitting a mismatch, you know *exactly* what the last `j` characters of `text` are—they equal `pattern[0 : j]`. A precomputed border table (`lps`) tells you the longest prefix of `pattern` that is already aligned with the suffix of what you just read, jumping `j` in $O(1)$ amortized while `i` moves strictly forward in $O(N + M)$.
2. **Compress each $M$-character window into an algebraic fingerprint (Rabin-Karp):** Instead of reducing *where* you compare, make *each comparison* $O(1)$ by treating a substring as a polynomial in base $B$ modulo a prime $P$. Sliding the window by one character subtracts the outgoing digit and adds the incoming digit in $O(1)$—unlocking binary search over substring lengths (`Longest Duplicate Substring`).

One critical calibration warning before reaching for any heavy string machinery: **most interview "string" questions are actually hash-map or sliding-window problems wearing a character costume.** If order does not matter (`Valid Anagram`, `Permutation in String`), or if you want the shortest window containing a character multiset (`Minimum Window Substring`), KMP is the wrong tool—use a frequency map (`have == required` saturation) or sliding window instead. Likewise, remember that strings in Python and Java are **immutable** (`s += ch` inside a loop copies the entire string for $O(N^2)$ total time—always accumulate in a list and `"".join()`), and distinguish contiguous **substrings** (sliding window / KMP) from non-contiguous **subsequences** (2D DP like LCS or Edit Distance).

## 2. First-Principles Mechanics & Complexity

### KMP Failure Function (`lps`)

Define `lps[i]` (Longest Proper Prefix which is also a Suffix) as the length of the longest **proper** prefix of `pattern[0..i]` that matches a suffix of `pattern[0..i]`. By definition, `lps[0] = 0` because a 1-character string has no non-empty proper prefix.

When matching `text[i]` against `pattern[j]` fails (`j > 0`), `pattern[0 : j]` is already verified in `text[i - j : i]`. Any valid next alignment that preserves all already-scanned text characters must have a prefix of `pattern` matching a suffix of `pattern[0 : j]`. The longest such shift is literally `j = lps[j - 1]`. Notice why building `lps` itself uses the same cascade: if `pattern[i] != pattern[length]`, you do **not** reset `length = 0`; you fall back along the shorter border `length = lps[length - 1]` until a match extends `length` or `length` hits `0`. Because `length` (or `j`) increases by at most 1 per loop step (`i += 1`) and every fallback strictly decreases it, the total number of fallbacks across the entire run cannot exceed the total number of increments—guaranteeing **$O(N + M)$ worst-case time**.

Beyond substring search, `lps` directly solves two classic structural problems:
- **Repeated Substring Pattern:** Let $k = n - \text{lps}[n - 1]$. A string of length $n$ is built by repeating a period of length $k$ if and only if $\text{lps}[n - 1] > 0$ and $n \bmod k == 0$ (equivalently, `s in (s + s)[1:-1]`).
- **Shortest Palindrome (prepend minimum chars):** Run `build_lps` on `s + "#" + s[::-1]`. The final entry `lps[-1]` gives the length of the longest palindromic **prefix** of `s` (the `#` sentinel is mandatory so a border cannot cross into the reversed half and exceed `len(s)`). Prepend the reversed unmatched suffix.

### Z-Algorithm (`[L, R)` Z-Box Optimization)

Define `z[i]` as the length of the longest substring starting at `i` that matches a prefix of `s` (`z[0] = len(s)` by convention). Maintain the **rightmost matching prefix box `[L, R)`** seen so far (`s[0 : R - L] == s[L : R)`). When computing `z[i]` for `i < R`, position `i` lies inside that known prefix copy, so `s[i..R-1]` matches `s[i - L .. R - L - 1]`. We immediately initialize:

$$z[i] = \min(R - i,\; z[i - L])$$

without reading a single character! Only if `i + z[i]` reaches or passes `R` do we run the explicit `while` comparison—and every successful match strictly advances `R` rightward. Because `R` moves at most $N$ times across the entire string, `z_function` runs in deterministic $O(N)$. Running it on `pattern + "$" + text` locates every match wherever `z[i] == len(pattern)`, and solving *Longest Happy Prefix* is just finding the largest `z[i]` satisfying `i + z[i] == len(s)`.

### Rabin-Karp Rolling Hash & Double Hashing

Interpret a window `s[i : i + m]` as a base-$B$ integer modulo prime $P$:

$$H(s[i..i+m-1]) = \left(\sum_{k=0}^{m-1} \text{val}(s[i + k]) \cdot B^{m - 1 - k}\right) \bmod P$$

Sliding one step right drops `s[i]` (multiplying by $B^{m-1} \bmod P$), shifts remaining digits left by multiplying by $B$, and adds `s[i + m]`:

$$H_{\text{next}} = \big((H_{\text{cur}} - \text{val}(s[i]) \cdot B^{m-1}) \cdot B + \text{val}(s[i + m])\big) \bmod P$$

If precomputing arbitrary slice queries `hash(l, r)` on a static string, store a prefix-hash array `pref[k+1] = (pref[k] * B + val(s[k])) % P` and query `(pref[r+1] - pref[l] * powB[r - l + 1]) % P` in $O(1)$.

**Collision Math & Double Hashing:** A single 32-bit prime like $P = 10^9 + 7$ fails birthday-paradox collision bounds at scale: hashing $N = 3 \times 10^4$ substrings gives $\binom{30000}{2} / 10^9 \approx 0.45$ expected false collisions! Always fix this in one of three ways: (1) verify `text[i:i+m] == pattern` explicitly on every hash hit, (2) use a 61-bit Mersenne prime `(1 << 61) - 1`, or (3) **double hash** with two independent pairs `(BASE1, 10^9 + 7)` and `(BASE2, 10^9 + 9)`, dropping false collision probability to $\sim 10^{-18}$.

### Palindromes & `💤 T3` Extensions (Manacher, Suffix Array, Aho-Corasick)

- **Expand Around Center (`⚡ T1`):** Every palindrome radiates from either a single character `(i, i)` (odd length) or a pair gap `(i, i + 1)` (even length)—yielding $2N - 1$ centers total. Expanding outward takes $O(N^2)$ worst-case time and $O(1)$ space, which is the standard interview solution (and also feeds *Palindrome Partitioning II* DP updates `dp[r+1] = min(dp[r+1], dp[l] + 1)`).
- **Manacher's Algorithm (`💤 T3`):** Only write this if pushed beyond $O(N^2)$. Insert sentinel `#` between characters and boundary markers (`"^#a#b#b#a#$"`) so *every* palindrome has odd length in the transformed string `T`. Maintain the current rightmost palindrome center `C` and right boundary `R`. For `i < R`, mirror index `mirror = 2*C - i` bounds the starting radius `P[i] = min(R - i, P[mirror])`, then expand and update `(C, R)` whenever `i + P[i] > R`. Because `R` advances at most $2N$ steps total, runtime is strictly $O(N)$.
- **Suffix Array + LCP & Aho-Corasick (`💤 T3`):** Know the capability and asymptotic cost:
  - A **Suffix Array** `SA[i]` stores the starting indices of all $N$ suffixes sorted lexicographically (built in $O(N \log N)$ via prefix doubling or $O(N)$ via SA-IS). Pairing it with Kasai's **LCP array** (`LCP[i] = lcp(SA[i], SA[i-1])`) unlocks longest repeated substring (`max(LCP)`) and number of distinct substrings ($\frac{N(N+1)}{2} - \sum \text{LCP}$).
  - **Aho-Corasick** generalizes KMP from 1 pattern to $K$ patterns simultaneously by building a [Trie](../02-data-structures/09-trie.md) with cross-branch failure links, scanning text once in $O(N + \sum |P_i| + \text{matches})$.

### Algorithm Comparison Table

| Algorithm | Preprocess | Search | Space | Best For |
|---|---|---|---|---|
| **Naive Scan** | $O(1)$ | $O(N \cdot M)$ | $O(1)$ | Tiny patterns; one-off checks |
| **KMP (`lps`)** `🎯 T2` | $O(M)$ | $O(N)$ worst-case | $O(M)$ | Single pattern streaming search, border tricks (`LC 214`, `LC 459`) |
| **Z-Algorithm** `🎯 T2` | $O(N + M)$ | $O(N + M)$ | $O(N + M)$ | Same power as KMP; clean prefix-match array |
| **Rabin-Karp** `⚡ T1` | $O(M)$ | $O(N + M)$ expected | $O(1)$ / $O(N)$ set | Binary search on length (`Longest Duplicate Substring`), multi-pattern |
| **Expand Around Center** `⚡ T1` | $O(1)$ | $O(N^2)$ | $O(1)$ | Longest palindromic substring & counting palindromes |
| **Manacher** `💤 T3` | $O(N)$ | $O(N)$ | $O(N)$ | Sub-quadratic $O(N)$ palindrome radii follow-up |
| **Sliding Window** `⚡ T1` | $O(\|\Sigma\|)$ | $O(N)$ | $O(\|\Sigma\|)$ | Anagrams, permutations, minimum window substring |
| **Suffix Array + LCP** `💤 T3` | $O(N \log N)$ | $O(M \log N)$ | $O(N)$ | Distinct substrings, longest repeated/common substring |

## 3. Worked Step-by-Step Trace

### Trace A: KMP `lps` Build & Matching (`pattern = "ababc"`, `text = "ababdababc"`)

First, build `lps` for `pattern = "ababc"` (`lps[0] = 0`, `length = 0`, `i = 1`):

| `i` | `pat[i]` | `length` | `pat[length]` | Match? | Action | `lps` So Far |
|---|---|---|---|---|---|---|
| `1` | `'b'` | `0` | `'a'` | No (`length == 0`) | `lps[1] = 0`, `i = 2` | `[0, 0, 0, 0, 0]` |
| `2` | `'a'` | `0` | `'a'` | Yes | `length = 1`, `lps[2] = 1`, `i = 3` | `[0, 0, 1, 0, 0]` |
| `3` | `'b'` | `1` | `'b'` | Yes | `length = 2`, `lps[3] = 2`, `i = 4` | `[0, 0, 1, 2, 0]` |
| `4` | `'c'` | `2` | `'a'` | No (`length > 0`) | Cascade `length = lps[2 - 1] = lps[1] = 0` (`i` stays `4`!) | `[0, 0, 1, 2, 0]` |
| `4` | `'c'` | `0` | `'a'` | No (`length == 0`) | `lps[4] = 0`, `i = 5` | **`[0, 0, 1, 2, 0]`** |

Now scan `text = "ababdababc"` without ever decrementing `i`:
- `i=0..3` match `j=0..3` (`"abab"`), advancing `i=4, j=4`.
- At `i=4 ('d')` vs `j=4 ('c')`: mismatch! Because `j = 4 > 0`, jump `j = lps[3] = 2` (keeping `"ab"` aligned at `text[2:4]`).
- Compare `text[4] ('d')` vs `pattern[2] ('a')`: mismatch! Jump `j = lps[1] = 0`.
- Compare `text[4] ('d')` vs `pattern[0] ('a')`: mismatch with `j == 0` $\implies$ advance `i = 5`.
- `i=5..9` match `j=0..4` (`"ababc"`), hitting `j == 5` $\implies$ report match at **`i - j = 5`**!

### Trace B: Z-Algorithm `[L, R)` Box Reuse (`P = "aba"`, `T = "ababa"`)

Concatenate `S = "aba$ababa"` (indices `0..8`, `m = 3`). Initialize `L = R = 0`, `z[0] = 9`:

| `i` | `i < R`? | Initial `z[i] = min(R-i, z[i-L])` | Explicit Char Checks | Final `z[i]` | `[L, R)` After |
|---|---|---|---|---|---|
| `1..3` | No | `0` | `S[1]='b' != 'a'`, `S[2]='a'` then `'$'!='b'`, `S[3]='$'!='a'` | `0, 1, 0` | `[0, 0)` |
| `4` | No (`4 >= 0`) | `0` | `S[4..6] == "aba" == S[0..2]`, `S[7]='b' != S[3]='$'` | **`3`** (match at `4-3-1=0`) | `[4, 7)` |
| `5` | **Yes (`5 < 7`)** | `min(7-5, z[5-4]) = min(2, 0) = 0` | `S[5]='b' != S[0]='a'` | `0` | `[4, 7)` |
| `6` | **Yes (`6 < 7`)** | `min(7-6, z[6-4]) = min(1, z[2]) = 1` | Skip `S[6]`! Check `S[7]=='b'`, `S[8]=='a'`, end | **`3`** (match at `6-3-1=2`) | `[6, 9)` |
| `7..8` | Yes (`< 9`) | `min(2, z[1])=0`; `min(1, z[2])=1` | `S[7]='b'!='a'`; `S[8]` hits end | `0, 1` | `[6, 9)` |

At `i = 6`, knowing it sat inside box `[4, 7)` recycled `z[2] = 1` instantly without re-comparing `'a'`, then extended to `z[6] = 3`!

### Trace C: Rabin-Karp Arithmetic (`text = "abac"`, `pattern = "bac"`, `BASE = 31`, `MOD = 101`)

Map `'a'->1, 'b'->2, 'c'->3`. Precompute `POW = 31^2 % 101 = 961 % 101 = 52`:
- `pat_hash("bac") = ((2 * 31 + 1) * 31 + 3) % 101 = (63 * 31 + 3) % 101 = 1956 % 101 = 37`.
- Initial window `"aba"`: `win_hash = ((1 * 31 + 2) * 31 + 1) % 101 = (33 * 31 + 1) % 101 = 1024 % 101 = 14`. (`14 != 37`, no hit.)
- Slide right by 1 (`out = 'a'(1)`, `in = 'c'(3)`):
  $$\text{win\_hash} = ((14 - 1 \times 52) \times 31 + 3) \bmod 101 = (-38 \times 31 + 3) \bmod 101 = (-1175) \bmod 101 = \mathbf{37}$$
  (`-1175 = -12 * 101 + 37`.) Hash matches `37`, and verifying `text[1:4] == "bac"` confirms the match at index `1`!

## 4. Minimal Code Pattern

```python
def build_lps(pattern: str) -> list[int]:
    n = len(pattern)
    lps = [0] * n
    length = 0
    i = 1
    while i < n:
        if pattern[i] == pattern[length]:
            length += 1
            lps[i] = length
            i += 1
        elif length:
            length = lps[length - 1]  # cascade fallback without advancing i
        else:
            lps[i] = 0
            i += 1
    return lps


def kmp_search(text: str, pattern: str) -> list[int]:
    if not pattern:
        return list(range(len(text) + 1))
    lps = build_lps(pattern)
    matches: list[int] = []
    i = j = 0
    while i < len(text):
        if text[i] == pattern[j]:
            i += 1
            j += 1
        if j == len(pattern):
            matches.append(i - j)
            j = lps[j - 1]
        elif i < len(text) and text[i] != pattern[j]:
            if j:
                j = lps[j - 1]
            else:
                i += 1
    return matches


def z_function(s: str) -> list[int]:
    n = len(s)
    z = [0] * n
    z[0] = n
    l = r = 0
    for i in range(1, n):
        if i < r:
            z[i] = min(r - i, z[i - l])
        while i + z[i] < n and s[z[i]] == s[i + z[i]]:
            z[i] += 1
        if i + z[i] > r:
            l, r = i, i + z[i]
    return z


def z_search(text: str, pattern: str) -> list[int]:
    if not pattern:
        return list(range(len(text) + 1))
    combined = pattern + "\0" + text  # sentinel absent from inputs
    z = z_function(combined)
    m = len(pattern)
    return [i - m - 1 for i in range(m + 1, len(combined)) if z[i] == m]


def rabin_karp(text: str, pattern: str) -> list[int]:
    n, m = len(text), len(pattern)
    if m == 0:
        return list(range(n + 1))
    if m > n:
        return []
    BASE, MOD = 257, (1 << 61) - 1  # large Mersenne prime avoids collisions
    power = pow(BASE, m - 1, MOD)
    pat_h = win_h = 0
    for i in range(m):
        pat_h = (pat_h * BASE + ord(pattern[i])) % MOD
        win_h = (win_h * BASE + ord(text[i])) % MOD
    matches = [0] if win_h == pat_h and text[:m] == pattern else []
    for i in range(1, n - m + 1):
        win_h = ((win_h - ord(text[i - 1]) * power) * BASE + ord(text[i + m - 1])) % MOD
        if win_h == pat_h and text[i : i + m] == pattern:  # always verify on hash hit
            matches.append(i)
    return matches


def longest_dup_substring_double_hash(s: str) -> str:
    n = len(s)
    nums = [ord(c) for c in s]
    B1, M1 = 131, 10**9 + 7
    B2, M2 = 137, 10**9 + 9

    def check(length: int) -> str:
        p1, p2 = pow(B1, length - 1, M1), pow(B2, length - 1, M2)
        h1 = h2 = 0
        for c in nums[:length]:
            h1 = (h1 * B1 + c) % M1
            h2 = (h2 * B2 + c) % M2
        seen = {(h1, h2)}
        for i in range(1, n - length + 1):
            h1 = ((h1 - nums[i - 1] * p1) * B1 + nums[i + length - 1]) % M1
            h2 = ((h2 - nums[i - 1] * p2) * B2 + nums[i + length - 1]) % M2
            if (h1, h2) in seen:
                return s[i : i + length]
            seen.add((h1, h2))
        return ""

    lo, hi, best = 1, n - 1, ""
    while lo <= hi:
        mid = (lo + hi) // 2
        cand = check(mid)
        if cand:
            best = cand
            lo = mid + 1
        else:
            hi = mid - 1
    return best


def longest_palindromic_substring(s: str) -> str:
    if not s:
        return ""
    start = end = 0

    def expand(left: int, right: int) -> tuple[int, int]:
        while left >= 0 and right < len(s) and s[left] == s[right]:
            left -= 1
            right += 1
        return left + 1, right - 1

    for i in range(len(s)):
        for l, r in (expand(i, i), expand(i, i + 1)):  # odd and even centers
            if r - l > end - start:
                start, end = l, r
    return s[start : end + 1]


def manacher_longest_palindrome(s: str) -> str:
    if not s:
        return ""
    t = "^#" + "#".join(s) + "#$"  # sentinels eliminate boundary checks
    p = [0] * len(t)
    center = right = 0
    for i in range(1, len(t) - 1):
        if i < right:
            p[i] = min(right - i, p[2 * center - i])
        while t[i + p[i] + 1] == t[i - p[i] - 1]:
            p[i] += 1
        if i + p[i] > right:
            center, right = i, i + p[i]
    max_len, center_idx = max((v, idx) for idx, v in enumerate(p))
    start = (center_idx - max_len) // 2
    return s[start : start + max_len]
```

Run the string matching & rolling-hash lab in [`06_strings_bits_range_queries.py`](../labs/06_strings_bits_range_queries.py), review sliding-window/anagram foundations in [Strings (Data Structure)](../02-data-structures/03-string.md) and [Sliding Window](03-sliding-window.md), and solve curated problems in [String Algorithm Practice](../04-practice/algorithms/12-string-algorithms.md) and [Python String Solutions](../solutions/Algorithms/8.%20String/readme.md).

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **KMP `lps` reset or wrong index** | Misses matches or loops forever | Setting `length = 0` or `lps[length]` instead of `lps[length - 1]` | On mismatch with `length > 0`, always cascade `length = lps[length - 1]` |
| **Missing `#` sentinel in Shortest Palindrome** | `lps[-1]` exceeds `len(s)` | Border straddles join between `s` and `rev(s)` | Separate with a guaranteed non-alphabet sentinel (`s + "#" + s[::-1]`) |
| **Unverified single Rabin-Karp hash** | False positive match on large inputs | Birthday paradox collisions (~1 in $10^9$ pairs collide around $3 \times 10^4$) | Verify slice equality `text[i:i+m] == pattern` or use double hashing / $2^{61}-1$ |
| **Negative `%` after rolling subtraction** | Wrong hashes in C++/Java | `win_h - out * power` goes negative before `% MOD` | Add `MOD` before modulo in C++/Java: `((h % MOD) + MOD) % MOD` |
| **Missing even centers `(i, i + 1)`** | Fails on `"abba"` or `"cbbd"` | Only expanding around `(i, i)` | Test both `(i, i)` odd and `(i, i + 1)` even centers |
| **Concatenating `s += ch` in loop** | Unexpected $O(N^2)$ TLE | Python/Java string immutability allocates new buffer each step | Collect chunks in a `list` and call `"".join(parts)` at the end |
| **`[0] * 26` on Unicode / punctuation** | `IndexError` on `'A'`, `' '`, or CJK | `ord(c) - ord('a')` assumes lowercase ASCII only | Use `collections.Counter` / `dict` unless `a-z` is explicitly guaranteed; note `len()` counts code points, not UTF-8 bytes |

**What breaks first in interviews:** Candidates over-engineer anagram or sliding-window problems (`Permutation in String`, `Find All Anagrams`, `Minimum Window Substring` where `have` must increment only when `window[ch] == need[ch]`) using KMP, or write `build_lps` with `length = 0` instead of `lps[length - 1]`—failing immediately on patterns like `"aabaaac"`.

## 6. Interview Angles

### Q1 [Easy]: When is KMP the *wrong* instinct for a string problem, and why does `s + s` detect repeated substrings?
- **Answer:** KMP matches an *exact ordered sequence*, so it cannot answer character-multiset questions (`Valid Anagram`, `Permutation in String`, `Minimum Window Substring`), which belong to frequency maps and sliding windows, nor non-contiguous alignment (`Longest Common Subsequence`, `Edit Distance`), which belong to 2D DP. For `Repeated Substring Pattern`, if `s` is composed of $k \ge 2$ copies of block `u` (`s = u^k`), then `s + s` shifts `u` by one block cleanly inside `(s + s)[1:-1]`—yielding an $O(N)$ check via `kmp_search` or `n % (n - lps[-1]) == 0 and lps[-1] > 0`.
- **Cross-questions to expect:**
  - *Why does `(s + s)[1:-1]` not produce false positives if `s` is NOT periodic?* -> Any non-trivial match of `s` starting at shift $1 \le d < n$ forces `s[i] == s[(i + d) % n]` for all $i$, which mathematically partitions `s` into $\gcd(n, d)$ identical blocks of period $d$.
- **Trap:** Forgetting `lps[-1] > 0` in `n % (n - lps[-1]) == 0`—when `lps[-1] == 0`, `n % n == 0` would falsely return `True` for non-repeating strings!

### Q2 [Medium]: Compare KMP, Z-Algorithm, and Rabin-Karp for *Longest Duplicate Substring* (`LC 1044`) and *Shortest Palindrome* (`LC 214`).
- **Answer:** In *Shortest Palindrome*, we need the longest prefix of `s` that is also a palindrome (`s[:k] == rev(s)[:k]` backwards)—which translates directly into finding the longest border of `s + "#" + s[::-1]`, making **KMP's `lps[-1]`** or **Z-algorithm** (`i + z[i] == len(combined)`) exact and linear in $O(N)$. In *Longest Duplicate Substring*, the pattern length $L$ isn't fixed: because having a duplicate of length $L$ implies having duplicates of every length $< L$, monotonicity allows binary search over $L \in [1, N-1]$. Inside each step `check(L)`, **Rabin-Karp** slides a rolling hash in $O(N)$ total with a `set`—giving $O(N \log N)$ expected time, where KMP cannot even run without knowing the target pattern upfront.
- **Cross-questions to expect:**
  - *Why is single `MOD = 10^9 + 7` risky on *Longest Duplicate Substring* with $N = 3 \times 10^4$?* -> By the birthday paradox, $\binom{3 \times 10^4}{2} \approx 4.5 \times 10^8$ pairs produce frequent collisions modulo $10^9 + 7$; use double hashing (`10^9+7` and `10^9+9`) or `(1 << 61) - 1`, and verify substring slices on collision hits.
- **Trap:** Storing `s[i : i + L]` slices directly inside the `seen` set in *Longest Duplicate Substring*—that consumes $O(N \cdot L) = O(N^2)$ memory and blows time/memory limits.

### Q3 [Hard]: Why is Manacher's Algorithm $O(N)$ despite the inner `while` loop, and when would you invoke Suffix Array + LCP or Aho-Corasick?
- **Answer:** Manacher maintains the rightmost palindrome `[C - P[C], R]` discovered so far. Whenever `i < R`, its mirror `2*C - i` already reflects the palindrome inside `[C - P[C], R]`, so `P[i]` starts at `min(R - i, P[2*C - i])`. The inner `while` loop executes character comparisons *only* beyond `R`, and every matching comparison strictly increments `R` by 1. Since `R` never decreases and caps at `2N + 2`, total inner loop iterations across the entire algorithm are at most $O(N)$. At L4+/Hard rounds, use **Suffix Array + Kasai's LCP** ($O(N \log N)$) for deterministic exact duplicate substrings, $k$-repeated substrings, or counting distinct substrings ($\frac{N(N+1)}{2} - \sum \text{LCP}$), and **Aho-Corasick** ($O(N + \sum|P_i|)$) to stream-match a static dictionary of thousands of patterns simultaneously.
- **Cross-questions to expect:**
  - *How do Trie variants solve `Stream of Characters` without full Aho-Corasick?* -> Insert dictionary words into the Trie **in reverse**, buffer the last `max_word_len` characters of the stream, and walk backward from the newest character.
- **Trap:** Volunteering full Manacher code unprompted in a standard interview when clean 10-line expand-around-center ($O(N^2)$) is expected—state Manacher's $O(N)$ existence and offer to derive it only if asked for linear time.

### Quick Problem Trigger Table

| Problem | Pattern | Click Moment & Gotcha |
|---|---|---|
| **Implement `strStr()` (`LC 28`) `⚡ T1`** | KMP / Z | Build `lps` or Z-box; return `0` if needle empty |
| **Longest Happy Prefix (`LC 1392`) `🎯 T2`** | KMP `lps` / Z | Literally `s[:lps[-1]]`—no search phase needed! |
| **Repeated Substring Pattern (`LC 459`) `🎯 T2`** | KMP `lps` / `s+s` | `lps[-1] > 0 and n % (n - lps[-1]) == 0` |
| **Shortest Palindrome (`LC 214`) `🎯 T2`** | KMP `lps` | `lps` of `s + '#' + s[::-1]`; `#` prevents crossing midpoint |
| **Repeated DNA Sequences (`LC 187`) `🎯 T2`** | Rolling hash / 2-bit mask | Fixed length 10; 4 letters encode in 20 bits |
| **Longest Duplicate Substring (`LC 1044`) `⚡ T1`** | Binary search + Rabin-Karp | Double hash or `2^61 - 1` + slice verify |
| **Distinct Echo Substrings (`LC 1316`) `💤 T3`** | Prefix rolling hash | `O(N^2)` slice hashes checking `hash(i, i+L) == hash(i+L, i+2L)` |
| **Longest Palindromic Substring (`LC 5`) `⚡ T1`** | Expand / Manacher | Try both `(i, i)` and `(i, i + 1)` centers; track `(start, end)` |
| **Palindrome Partitioning II (`LC 132`) `🎯 T2`** | Expand + 1D DP | Expand around each center and relax `dp[r + 1] = min(dp[r + 1], dp[l] + 1)` |
| **Map Sum Pairs / Stream of Chars `🎯 T2`** | Trie extensions | Store subtree delta on Trie nodes / insert reversed words |

## 7. Takeaways & Connections

- **Check the cheap pattern first:** Anagrams, permutations, and character windows are frequency-map / sliding-window problems (`O(N)`), not KMP.
- **KMP & Z reuse borders; Rabin-Karp fingerprints windows:** KMP guarantees worst-case $O(N + M)$ with zero collisions; Rabin-Karp unlocks binary search on unknown pattern length ($O(N \log N)$) when paired with double hashing or exact verification.
- **Palindrome calibration:** Master $O(N^2)$ expand-around-center cold (`2N - 1` odd/even centers), and know Manacher's $O(N)$ mirror invariant conceptually for follow-ups.
- **Next & Practice:** [Strings (Data Structure & Window Foundations)](../02-data-structures/03-string.md) · [03-sliding-window.md](03-sliding-window.md) · [08-dynamic-programming.md](08-dynamic-programming.md) · [Trie](../02-data-structures/09-trie.md) · [String Algorithms Practice](../04-practice/algorithms/12-string-algorithms.md) · [String Lab (`06_strings_bits_range_queries.py`)](../labs/06_strings_bits_range_queries.py) · [Python String Archive](../solutions/Algorithms/8.%20String/readme.md)
