---
module: "02 — Data Structures"
topic: "Strings & Memory Layout"
subtopic: "Immutability, Concatenation Cost, ASCII vs Unicode, Frequency Arrays, Sliding Windows, Palindrome Centers, and Length-Prefixed Encoding"
prerequisites: ["01-array.md", "02-hashing.md"]
difficulty: "beginner"
tags: ["strings", "immutability", "unicode", "frequency-array", "sliding-window", "palindrome", "encode-decode"]
status: "unread"
---
# Strings & Memory Layout

```mermaid
flowchart TD
    IN["String Data Structure Problem"] --> Q1{"Need to Build / Modify String?"}
    Q1 -->|"Yes"| JOIN["Accumulate in List + ''.join() (Avoid O(N^2) +=)"]
    Q1 -->|"No"| Q2{"Character Counts / Anagrams?"}
    Q2 -->|"Lowercase a-z"| FREQ["26-Slot Array (ord(c) - ord('a'))"]
    Q2 -->|"General / Unicode"| CNT["Counter / Dict"]
    Q2 -->|"Substring Constraint?"| WIN["Sliding Window (Jump Index or need/have)"]
    Q2 -->|"Palindrome?"| PAL["Two Pointers or 2N-1 Expand Centers"]
    Q2 -->|"Serialize Arbitrary Strings?"| ENC["Length-Prefixed ('len#payload')"]
    Q2 -->|"Exact Pattern / Multi-Pattern Search?"| ALG["String Algorithms: KMP / Z / Rabin-Karp / Trie"]
```

## 1. The Problem & Intuition

At first glance, a string looks like an ordinary array of characters—so every [Array](01-array.md) lever (two pointers, sliding window, prefix counts) carries straight over. Two physical constraints, however, turn naive array habits into quadratic traps or encoding bugs: **immutability** and **alphabet/encoding width**.

In Python (`str`) and Java (`String`), strings are **immutable**. Immutability lets runtimes safely share string buffers across variables, intern literals, and cache `hash(s)` so strings work natively as dictionary keys. The bill arrives when you mutate: modifying index `i` directly is illegal, and appending inside a loop via `s += ch` allocates and copies a brand-new string of length $1, 2, \dots, N$ on every iteration:

$$\sum_{k=1}^{N} k = \frac{N(N+1)}{2} = O(N^2)$$

*(CPython attempts a fragile in-place optimization when a string's reference count is exactly `1`, which silently disappears the moment a second reference exists, across function boundaries, or in Java/Go.)* Always accumulate fragments in a mutable list (`parts.append(ch)`) and materialize once at the end with `"".join(parts)` (or `StringBuilder` in Java) for $O(N)$ time. Likewise, slicing `s[l:r]` in Python and modern Java copies $O(r - l)$ characters into a new allocation—unlike C++ `std::string_view`, which wraps `(ptr, len)` in $O(1)$.

---

## 2. First-Principles Mechanics & Invariants

### Encoding Width & Alphabet Bounds ($\sigma$)

Choosing the right character-counting container starts with knowing your alphabet $\Sigma$:

- **ASCII (`0..127`) & Lowercase `'a'..'z'` (`26`):** a fixed `[0] * 26` integer array indexed by `ord(c) - ord('a')` gives $O(1)$ space, zero hashing overhead, and $O(26) = O(1)$ equality checks—ideal when constraints guarantee lowercase English letters.
- **Unicode & UTF-8 Reality:** Unicode defines over $1.1\text{M}$ code points, encoded in UTF-8 using variable 1–4 byte sequences. In Python 3, `len("😀") == 1` (one code point) while `len("😀".encode("utf-8")) == 4` bytes; in Java, `String.length()` counts UTF-16 code units, so `"😀".length() == 2` (a surrogate pair!). Whenever inputs permit arbitrary Unicode, uppercase, digits, or punctuation, a `[0] * 26` array crashes with `IndexError`—use `collections.Counter` or `dict[str, int]`.

### Frequency Windows, Jump Pointers & Saturation Counters

Most interview string problems reduce to maintaining a valid substring window `[left, right]` without re-scanning:

1. **Fixed-Size Anagram Windows (`Find All Anagrams`, `Permutation in String`):**
   Maintain a window of width `len(p)` alongside a `matches` counter over the 26 characters (or compare `window == need`). Sliding one character forward updates only the entering and leaving character counts in $O(1)$ per step, yielding $O(N)$ total time.
2. **Last-Seen Index Jump (`Longest Substring Without Repeating Characters`):**
   Instead of shrinking `left` one step at a time while `freq[c] > 1`, store `last_seen[ch] = idx`. When a duplicate arrives inside the active window, jump directly past its previous occurrence: `left = max(left, last_seen[ch] + 1)`. Using `max(...)` is vital—if `last_seen[ch] < left`, that older copy is already outside the window, and assigning `last_seen[ch] + 1` blindly would move `left` *backward*!
3. **Frequency Saturation (`Minimum Window Substring`):**
   Track `need = Counter(t)` with `required = len(need)` distinct characters, and increment `formed` **only when `window[ch] == need[ch]`** (strict equality, not `>=`). Extra copies of `'a'` beyond what `t` demands never inflate `formed`. Similarly, decrement `formed` only when shrinking drops `window[ch] < need[ch]`. Record `(best_len, best_l, best_r)` indices instead of slicing `s[left:right+1]` inside the inner `while` loop so worst-case output slicing never turns $O(N)$ into $O(N^2)$.
4. **Stale Max-Frequency Window (`Longest Repeating Character Replacement`):**
   A window `[left, right]` can be made uniform with $\le k$ replacements iff `(right - left + 1) - max_freq <= k`. Because we only care about beating the longest valid window already found, `max_freq` does **not** need to be recomputed downward when `left` advances—a smaller `max_freq` could never certify a strictly wider valid window anyway.

### Palindrome Centers ($2N - 1$) vs Subsequences

Never confuse a **palindromic substring** (must be contiguous) with a **palindromic subsequence** (non-contiguous, solved via 2D DP or `LCS(s, reversed(s))`). Checking all substrings naively takes $O(N^3)$. Because every palindrome mirrors around a center—either one character `(i, i)` for odd lengths (`"aba"`) or the gap between two characters `(i, i + 1)` for even lengths (`"abba"`)—expanding outward from all $2N - 1$ centers solves Longest Palindromic Substring and Palindromic Substrings count in $O(N^2)$ time and $O(1)$ extra space. Return `(l + 1, r - 1)` indices from `expand` rather than intermediate slices so substring allocation happens **once** at the end.

### Length-Prefixed Serialization (`Encode and Decode Strings`)

Joining strings with a naive delimiter like `","` or `"#"` breaks the moment any string contains that delimiter (e.g., `["a#b", "c"]`), and backslash escaping (`\#`, `\\`) requires complex state machines. **Length-prefix framing** (`f"{len(s)}#{s}"`) eliminates escaping completely: the encoder writes `"3#a#b1#c"`, and the decoder reads digits strictly up to the first `'#'`, parses integer `length`, and jumps directly over `s[j + 1 : j + 1 + length]`—never inspecting `'#'` characters inside the payload itself! (For wire protocols over UTF-8 streams, frame using byte length `len(s.encode("utf-8"))` rather than character count.)

### Scope Boundary: String Data Structure vs Pattern Matching Algorithms

This lesson covers string memory layout, frequency keys, windows, palindromic centers, and parsing/framing. When the prompt shifts from character *counts* to **exact ordered pattern matching** (linear worst-case `strStr`, multi-pattern hashing, binary-search-on-length duplicate substring, or $O(N)$ Manacher palindromes), step up to [String Matching & Rolling Hash (KMP, Z, Rabin-Karp)](../03-algorithms/12-string-algorithms.md) or [Tries (Prefix & Bitwise Trees)](09-trie.md).

| Prompt Signal | Technique | Time / Extra Space | Watchout |
| :--- | :--- | :--- | :--- |
| Build string iteratively | `list.append` + `"".join` | $O(N)$ / $O(N)$ | Never `s += ch` in a loop |
| Check anagram / group by letters | `[0]*26` or `Counter` key | $O(N)$ or $O(N \cdot L)$ | Use `Counter` if non-`a..z` or Unicode |
| Longest unique-char substring | Sliding window + `last_seen` | $O(N)$ / $O(\min(N, \sigma))$ | `left = max(left, last_seen[ch] + 1)` |
| Min window containing `t` | Sliding window + `formed == required` | $O(|S| + |T|)$ / $O(\sigma)$ | Increment `formed` on `==`, slice once at end |
| Longest palindromic substring | Expand $2N - 1$ centers | $O(N^2)$ / $O(1)$ | Check both `(i, i)` and `(i, i+1)` |
| Serialize arbitrary string list | `len#payload` framing | $O(\sum |s_i|)$ | Read exact `length` after `#`; handles `""` & `#` |
| Exact substring search / borders | KMP / Z / Rabin-Karp | $O(N + M)$ | Covered in [String Algorithms](../03-algorithms/12-string-algorithms.md) |

---

## 3. Worked Step-by-Step Trace

### Trace A: `min_window_substring` on `s = "ADOBECODEBANC"`, `t = "ABC"`

Target `need = {'A': 1, 'B': 1, 'C': 1}` (`required = 3`). Watch how `formed` reacts only when a required character hits or drops below its exact target count:

| `right` | `ch` | `window` (Relevant `{A,B,C}`) | `formed` | Shrink Loop (`while formed == 3`) | `best` Window |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `0..5` | `A..C` | `{A:1, B:1, C:1}` | `3` | `left=0` (`"ADOBEC"`, len `6`); drop `A` -> `left=1`, `formed=2` | `"ADOBEC"` (`6`) |
| `6..8` | `O,D,E` | `{A:0, B:1, C:1}` | `2` | — | `"ADOBEC"` (`6`) |
| `9` | `B` | `{A:0, B:2, C:1}` | `2` | `B` hits `2 != 1`, so `formed` stays `2` | `"ADOBEC"` (`6`) |
| `10` | `A` | `{A:1, B:2, C:1}` | `3` | Shrink `left=1..5`: `B` at `3` drops to `1` (still `>=1`, stays valid!); drop `C` at `5` -> `left=6`, `formed=2` | `"ADOBEC"` (`6`) |
| `11` | `N` | `{A:1, B:1, C:0}` | `2` | — | `"ADOBEC"` (`6`) |
| `12` | `C` | `{A:1, B:1, C:1}` | `3` | Shrink `left=6..9`: `"ODEBANC"` (`7`), `"DEBANC"` (`6`), `"EBANC"` (`5`), **`"BANC"` (`4`)**; drop `B` -> `left=10`, `formed=2` | **`"BANC"` (`4`)** |

### Trace B: Length-Prefixed `encode` / `decode` on `["lint", "4#code", "", "#"]`

- **Encode:** `"4#lint"` + `"6#4#code"` + `"0#"` + `"1##"` -> `"4#lint6#4#code0#1##"`
- **Decode pointer trace (`i = 0`):**
  1. `j = find('#', 0) = 1` -> `length = int("4") = 4` -> slice `[2:6] = "lint"` -> `i = 6`.
  2. `j = find('#', 6) = 7` -> `length = int("6") = 6` -> slice `[8:14] = "4#code"` -> `i = 14` (internal `#` ignored!).
  3. `j = find('#', 14) = 15` -> `length = int("0") = 0` -> slice `[16:16] = ""` -> `i = 16`.
  4. `j = find('#', 16) = 17` -> `length = int("1") = 1` -> slice `[18:19] = "#"` -> `i = 19` (done!).

---

## 4. Minimal Code Pattern

```python
from collections import Counter


def build_filtered_alnum(s: str) -> str:
    parts: list[str] = []
    for ch in s:
        if ch.isalnum():
            parts.append(ch.lower())
    return "".join(parts)


def find_anagrams(s: str, p: str) -> list[int]:
    if len(p) > len(s):
        return []
    need = Counter(p)
    window: Counter[str] = Counter()
    res: list[int] = []
    k = len(p)
    for right, ch in enumerate(s):
        window[ch] += 1
        if right >= k:
            left_ch = s[right - k]
            window[left_ch] -= 1
            if window[left_ch] == 0:
                del window[left_ch]
        if window == need:
            res.append(right - k + 1)
    return res


def length_of_longest_substring(s: str) -> int:
    last_seen: dict[str, int] = {}
    left = best = 0
    for right, ch in enumerate(s):
        if ch in last_seen and last_seen[ch] >= left:
            left = last_seen[ch] + 1
        last_seen[ch] = right
        best = max(best, right - left + 1)
    return best


def min_window_substring(s: str, t: str) -> str:
    if not s or not t:
        return ""
    need = Counter(t)
    required = len(need)
    window: dict[str, int] = {}
    formed = 0
    best_len, best_l, best_r = len(s) + 1, 0, -1
    left = 0
    for right, ch in enumerate(s):
        window[ch] = window.get(ch, 0) + 1
        if ch in need and window[ch] == need[ch]:
            formed += 1
        while formed == required:
            if right - left + 1 < best_len:
                best_len = right - left + 1
                best_l, best_r = left, right
            lch = s[left]
            window[lch] -= 1
            if lch in need and window[lch] < need[lch]:
                formed -= 1
            left += 1
    return "" if best_r < best_l else s[best_l : best_r + 1]


def longest_palindromic_substring(s: str) -> str:
    if not s:
        return ""

    def expand(l: int, r: int) -> tuple[int, int]:
        while l >= 0 and r < len(s) and s[l] == s[r]:
            l -= 1
            r += 1
        return l + 1, r - 1

    best_l = best_r = 0
    for i in range(len(s)):
        for l, r in (expand(i, i), expand(i, i + 1)):
            if r - l > best_r - best_l:
                best_l, best_r = l, r
    return s[best_l : best_r + 1]


class StringCodec:
    def encode(self, strs: list[str]) -> str:
        return "".join(f"{len(s)}#{s}" for s in strs)

    def decode(self, payload: str) -> list[str]:
        res: list[str] = []
        i = 0
        while i < len(payload):
            j = payload.index("#", i)
            length = int(payload[i:j])
            start = j + 1
            res.append(payload[start : start + length])
            i = start + length
        return res
```

Practice these patterns on worked problems in [String Practice Walkthroughs](../04-practice/data-structures/03-string.md), step up to linear pattern search in [String Matching & Rolling Hash](../03-algorithms/12-string-algorithms.md), run [Lab 01: Arrays, Sliding Window & Prefix Sum](../labs/01_arrays_window_prefix.py), and browse [Solved Python Problem Archive](../solutions/readme.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **`s += ch` concatenation in a loop** | Time Limit Exceeded on $N \ge 10^5$ | Strings are immutable; every `+=` allocates and copies $O(k)$ chars ($O(N^2)$ total) | Append to `list[str]` and call `"".join(parts)` once |
| **Hardcoding `[0] * 26` on mixed input** | `IndexError` or negative index corruption | Uppercase, punctuation, whitespace, or Unicode breaks `ord(c) - ord('a')` | Verify alphabet constraint upfront; default to `Counter` |
| **Incrementing `formed` on `>=` in Min Window** | Stops shrinking early or miscounts duplicates | Extra copies of one char satisfy `formed == required` before missing chars arrive | Increment `formed` strictly when `window[ch] == need[ch]` |
| **Slicing `s[l:r+1]` inside inner loops** | Hidden $O(N^2)$ time and memory churn | Python slices copy $O(r - l)$ characters per update | Store `(best_l, best_r)` indices and slice once at `return` |
| **Moving `left` backward on stale duplicate** | Invalid window re-includes an older duplicate | `last_seen[ch] + 1 < left` pulls `left` backward | Use `left = max(left, last_seen[ch] + 1)` or `>= left` guard |
| **Only expanding odd palindrome centers `(i, i)`** | Misses `"abba"` and all even-length palindromes | Palindromes can center between two identical adjacent characters | Always expand both `(i, i)` and `(i, i + 1)` |
| **Comparing strings with `is` instead of `==`** | Works on tiny cached strings, fails at runtime | `is` checks object identity (`id`), not character equality; interning is non-guaranteed | Always compare strings with `==` |
| **Delimiter escaping without framing** | Fails on `"#"` or `""` inside input list | Splitting on raw delimiter breaks when delimiter occurs inside strings | Use length-prefixed framing `f"{len(s)}#{s}"` |

### What Breaks First in Interviews

1. **Empty string `""` and single-char `"a"` cases:** Calling `s[0]` or `expand(i, i + 1)` without guarding bounds, or failing `Codec.decode("")` / `Codec.encode([""])`.
2. **Substring vs Subsequence confusion:** Using DP when contiguous sliding window works, or trying sliding window when non-contiguous characters (subsequence) require DP.
3. **Parsing edge cases in `atoi` / calculator strings:** Missing leading/trailing whitespace, empty string after trimming, sign-only `"+"`, non-digit suffix `"42abc"`, and 32-bit clamping $[-2^{31}, 2^{31} - 1]$.

---

## 6. Interview Angles

### Q1 [Easy]: Why is `s += ch` inside a loop $O(N^2)$, why does Python `s1 is s2` fail unpredictably, and what breaks when assuming ASCII `ord(c) - ord('a')`?
**Answer:** Because Python `str` and Java `String` are immutable, appending one character creates a brand-new buffer copying all existing characters ($1 + 2 + \dots + N = O(N^2)$); accumulating in a list and calling `"".join()` drops total work to $O(N)$. Python's `is` tests pointer identity rather than character value—short identifiers may be interned automatically while dynamically built strings occupy distinct heap objects, so always use `==`. Finally, `ord(c) - ord('a')` assumes strictly lowercase `'a'..'z'`; uppercase, spaces, or UTF-8 characters (where `len()` counts Python code points vs Java UTF-16 code units vs UTF-8 bytes) break fixed 26-slot indexing unless you map with `Counter`.

**Cross-questions to expect:**
- *Doesn't CPython optimize `s += ch` in-place sometimes?* -> Only when the C refcount of `s` is `1` and no slice/variable aliases it—relying on it fails in interviews, nested calls, and Java/Go.
- *How do you compute the Longest Common Prefix of $K$ strings without extra trie memory?* -> Vertical scan across index `i`, stopping at the first mismatch or shortest string length ($O(K \cdot L_{\text{min}})$ time, $O(1)$ space), or lexicographically sort and compare only `strs[0]` and `strs[-1]`.

**Trap:** Explaining that `s[i:j]` is $O(1)$ in Python—unlike C++ `string_view`, Python slicing copies $O(j - i)$ characters every time.

---

### Q2 [Medium]: In `Minimum Window Substring`, why must `formed` increment only when `window[ch] == need[ch]`, and how does `Longest Repeating Character Replacement` avoid decrementing `max_freq`?
**Answer:** In `Minimum Window Substring`, `t` can contain repeated characters (e.g., `"AABC"`), so `required = len(need)` counts distinct required characters. Incrementing `formed` only at the exact saturation threshold `window[ch] == need[ch]` prevents extra `'A'`s from falsely signaling that `'B'` or `'C'` are satisfied; symmetrically, `formed` decrements only when shrinking drops `window[ch]` strictly below `need[ch]`. In `Longest Repeating Character Replacement`, validity requires `window_len - max_freq <= k`. When the window invalidates and `left` advances by 1, we do not need to scan the 26-char map to find a smaller `max_freq`, because we only seek a window **larger** than `best`, which strictly requires a larger `max_freq` later anyway.

**Cross-questions to expect:**
- *Why did `min_window_substring` in the template store `(best_len, best_l, best_r)` instead of `best = s[left:right+1]` inside the loop?* -> Repeatedly slicing inside the shrink loop can copy $O(N)$ per step when many valid windows shrink, degrading $O(N)$ to $O(N^2)$ worst case.
- *How does `find_anagrams` stay $O(N)$ if `window == need` compares dictionaries?* -> Over a bounded alphabet ($\sigma \le 26$ or $\sigma \le 128$), dict comparison is $O(\sigma) = O(1)$; for arbitrary Unicode alphabets, maintain a single `matches` integer counter instead of comparing full maps each step.

**Trap:** Forgetting `if window[left_ch] == 0: del window[left_ch]` when comparing `window == need` (`Counter` equality treats `{a: 0}` as unequal to `{}` unless deleted or checked via `+`!).

---

### Q3 [Medium]: How would you design `Encode and Decode Strings` to safely transport arbitrary UTF-8 strings (including `#`, digits, empty strings, and emojis), and when should you switch from sliding windows to KMP or Rabin-Karp?
**Answer:** Prefix each item with its length and a separator (`f"{len(s)}#{s}"`). Because the decoder parses the integer up to the first `#` and jumps straight across `start : start + length`, any `#`, digits, newlines, or empty strings inside the payload are skipped blindly without escaping ambiguities (use `len(s.encode("utf-8"))` if framing raw byte streams across mixed-language services). Switch from sliding windows/Counters to [String Algorithms](../03-algorithms/12-string-algorithms.md) when character **order** matters rather than character **counts**: exact single-pattern linear search (`KMP` / `Z-function`), binary-search-on-length duplicate substring detection (`Rabin-Karp` rolling hash), or linear all-palindromes (`Manacher`).

**Cross-questions to expect:**
- *What happens if an empty list `[]` vs `[""]` is encoded with `len#str`?* -> `[]` encodes to `""` (loop doesn't run, decodes to `[]`); `[""]` encodes to `"0#"` (reads length `0`, appends `""`, decodes to `[""]`)—zero ambiguity!
- *Can you decode a `len#str` stream chunked across TCP packets?* -> Yes: length-prefix framing is self-delimiting per record, so a streaming parser buffers until `#`, reads `N` bytes, and emits each string incrementally.

**Trap:** Reaching for KMP when a problem asks for "any permutation of `p` inside `s`"—KMP matches exact order and cannot express order-free multisets; use a fixed-size sliding window + frequency count.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Strings are immutable character arrays: build with `list` + `"".join()`, slice once via saved `(l, r)` indices, and always compare values with `==`.
  - Use `[0] * 26` only when lowercase ASCII is guaranteed; fall back to `Counter` for arbitrary Unicode (and beware `len()` code points vs UTF-8 bytes vs Java UTF-16 code units).
  - Master the three window idioms: fixed anagram window, last-seen jump (`max(left, last[ch] + 1)`), and saturation counter (`formed == required`).
  - Use `2N - 1` center expansion for palindromic substrings and `len#payload` length-prefixing for collision-free string framing.
- **Next & Related Topics:**
  - Exact pattern matching (KMP, Z, Rabin-Karp, Manacher): [String Matching & Rolling Hash](../03-algorithms/12-string-algorithms.md)
  - Prefix trees for multi-word autocomplete & grid search: [Tries (Prefix & Bitwise Trees)](09-trie.md)
  - Bracket matching & nested `Decode String`: [Stacks & Monotonic Stack](05-stack.md)
  - Practice & Lab: [String Practice Walkthroughs](../04-practice/data-structures/03-string.md) · [Lab 01: Arrays, Sliding Window & Prefix Sum](../labs/01_arrays_window_prefix.py) · [Solved Python Problem Archive](../solutions/readme.md)
