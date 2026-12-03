---
module: "02 — Data Structures"
topic: "Tries (Prefix & Bitwise Trees)"
subtopic: "Prefix Sharing, HashMap vs Array Children, Wildcard Backtracking, Word Search II Pruning, Bitwise XOR Trie, Radix Compression"
prerequisites: ["02-hashing.md", "03-string.md", "08-tree.md"]
difficulty: "intermediate"
tags: ["trie", "prefix-tree", "xor-trie", "backtracking", "autocomplete", "radix-tree"]
status: "unread"
---
# Tries (Prefix & Bitwise Trees)

```mermaid
flowchart TB
    START["String or Bitwise Lookup"] --> Q{"What does the query ask?"}
    Q -->|"Exact key match only"| HASH["HashSet / HashMap (O(L) avg, simplest)"]
    Q -->|"Prefix check / Autocomplete / Shortest Root"| TRIE["Standard Trie (O(L) independent of N)"]
    Q -->|"Wildcards '.' or Dict on 2D Grid"| PRUNE["Trie + DFS Backtracking + Leaf Pruning"]
    Q -->|"Max XOR Pair / Query <= m"| XOR["Binary Bitwise Trie (MSB -> LSB greedy)"]
    Q -->|"Long sparse chains / IP LPM"| RADIX["Compressed Radix / Patricia Trie"]

    TRIE --> INV1["Invariant: node = prefix, is_end = word boundary"]
    PRUNE --> INV2["Invariant: prune empty child nodes on unwind"]
    XOR --> INV3["Invariant: flipping MSB beats all lower bits"]
```

## 1. The Problem & Intuition

Hash maps excel at exact string equality (`word in dictionary`) in $O(L)$ average time, yet collapse the moment a query mentions **prefixes**: *"Return all products starting with `'pro'`"*, *"Replace every word with its shortest root prefix"*, or *"Prune a grid DFS as soon as no dictionary word starts with the current path."* A hash map can only hash complete strings, forcing an $O(N \cdot L)$ scan across all $N$ dictionary keys. Meanwhile, keeping the dictionary in a sorted array with binary search still pays $O(L \log N)$ because each of the $\log N$ bisection steps compares up to $L$ characters.

A **Trie** (prefix tree) eliminates both redundant work and $\log N$ comparisons by **factoring out shared prefixes into shared root-to-node paths**. Every edge adds one character; every node represents the prefix accumulated from the root (`""`). Whether the dictionary holds $100$ words or $10\text{ million}$ words, checking a prefix or inserting a word of length $L$ touches at most $L$ nodes—completely **independent of $N$**. Better yet, replacing ASCII characters with binary bits (`0` and `1`) turns the exact same prefix tree into a **Bitwise XOR Trie** that finds the maximum XOR pair in $O(32 N)$ instead of $O(N^2)$.

---

## 2. First-Principles Mechanics & Invariants

### 1. Structural Invariants & Child Representation Tradeoffs
Every `TrieNode` represents a prefix (never a standalone character—characters label the **edges**). Three invariants prevent bugs:
1. **Root = empty prefix (`""`)**.
2. **`is_end` vs `count`:** A node can simultaneously have `is_end = True` *and* outgoing children (`"app"` is a complete word sitting midway along `"apple"`). Never test `len(node.children) == 0` as a proxy for word completion; `count` tracks how many stored words pass through that prefix (or `end_count` for multi-set duplicates).
3. **Deletion pruning:** Unsetting `is_end = False` alone leaks dead nodes over long-running streams. Prune child links during recursive unwind whenever a node has `not node.is_end and len(node.children) == 0`.

How should `children` be stored? The choice trades pointer memory against lookup speed and alphabet flexibility:

| Representation | Lookup / Step | Node Memory | Best When |
|---|---|---|---|
| **Fixed Array `[None] * 26`** | $O(1)$ direct index (`ord(c) - 97`) | $26 \times \text{ptr}$ per node (often sparse!) | Tight lowercase ASCII (`Word Search II` speed) |
| **HashMap (`dict`)** | $O(1)$ expected | Proportional to actual branching | Sparse prefixes, Unicode, mixed symbols, or general interviews |
| **Compressed / Radix (Patricia) Trie** | $O(L)$ across merged edges | $\le 2N$ nodes total regardless of $L$ | Long strings with few branches, HTTP routers, IP longest-prefix match |

Notice why **memory compression (Radix Tree)** works: in a standard trie, a single unique 1,000-character string creates 1,000 intermediate single-child nodes. Merging every non-branching `u -> v` chain (where `u` has 1 child and `not u.is_end`) into one edge labeled with a substring slice `(start, len)` caps the total node count at $O(N)$ rather than $O(N \cdot L)$.

### 2. Wildcard Search & Grid Pruning (`Word Search II`)
When a query contains a wildcard `.` (*Add and Search Word*), exact deterministic walking stops working: at `.`, DFS must **branch across all keys in `node.children`**. If there are $k$ wildcards and alphabet size $\Sigma$, worst-case query time grows to $O(\Sigma^k \cdot L)$—still drastically faster than scanning $N$ dictionary words when $k$ is small.

When searching a $R \times C$ board for $W$ dictionary words simultaneously (**Word Search II**), running grid DFS once per word costs $O(W \cdot R C \cdot 4^L)$. Instead, build one Trie over all $W$ words and carry a single `TrieNode` cursor along the grid DFS:
- Every grid step checks `board[r][c] in node.children` in $O(1)$, pruning dead paths for *all $W$ words at once*.
- Whenever `next_node.is_end` is hit, append the word and set `next_node.is_end = False` to deduplicate without a result `set`.
- **Critical optimization (Leaf Pruning):** Once backtracking returns from `next_node`, if `not next_node.children` (and `not next_node.is_end`), delete `node.children[ch]`. Once a word in a deep corner of the board is matched, its dead Trie branch disappears so later grid paths skip it immediately in $O(1)$.

### 3. Bitwise Trie (Maximum XOR Pair)
Given an array of non-negative integers, finding $\max_{i, j} (a_i \oplus a_j)$ naively takes $O(N^2)$. View every integer as a fixed-width binary string of $B$ bits (e.g., $B = 31$ or $32$ bits) from **Most Significant Bit (MSB) down to Least Significant Bit (LSB)**.

Why does **MSB-first greedy** produce the exact global maximum? Because in binary:

$$2^k > \sum_{j=0}^{k-1} 2^j = 2^k - 1$$

Winning bit $k$ (`1 ^ 0 = 1`) contributes more value than **all lower bits combined**. Therefore, when querying `num`, at each bit position $k$ from $B-1$ down to $0$, check if the **opposite bit** `want = 1 - b` exists in the current binary Trie node. If yes, take that branch and set bit $k$ of the answer (`xor |= 1 << k`); otherwise, you are forced to take bit `b`. Total time is $O(N \cdot B)$—effectively linear!

*Offline query extension (Max XOR with element $\le m$):* Sort both `nums` and queries `(x, m)` by `m` ascending, insert elements $\le m$ incrementally into the `XORTrie`, and query `x` on the fly.

---

## 3. Worked Step-by-Step Trace

### Part A: Wildcard Search on Standard Trie
Insert `["bad", "dad", "mad"]`. The root `""` has children `{'b', 'd', 'm'}`, each leading along `-> 'a' -> 'd' (is_end=True)`.

Trace `search(".ad")`:
1. `i = 0`, char `'.'` at `root`: branch over `['b', 'd', 'm']`.
2. Take `'b'` $\to$ `node("b")`. `i = 1`, char `'a'`: `'a' in children` $\to$ `node("ba")`.
3. `i = 2`, char `'d'`: `'d' in children` $\to$ `node("bad")`. End of word and `is_end == True` $\to$ return `True` immediately (pruning `'d'` and `'m'` branches).

### Part B: Bitwise XOR Trie Worked Trace
Let `nums = [3, 10, 5, 25]` using 5-bit unsigned binary (`bit = 4` down to `0`):
- `3  = 00011`
- `10 = 01010`
- `5  = 00101`
- `25 = 11001`

Inserted paths from root:
- Bit 4 = `0`: splits at Bit 3 into `0` (`3 = 00011`, `5 = 00101`) and `1` (`10 = 01010`).
- Bit 4 = `1`: path `1 -> 1 -> 0 -> 0 -> 1` (`25 = 11001`).

Now query `max_xor(5)` where `5 = 00101₂`:

| Bit $k$ | Bit of `5` (`b`) | Desired (`1 - b`) | Available in Node? | Branch Taken | Bit $k$ of XOR | Running XOR |
|---|---|---|---|---|---|---|
| `4` | `0` | `1` | Yes (`25` branch) | `1` | `1` (`+16`) | `16` |
| `3` | `0` | `1` | Yes (`11xxx` exists) | `1` | `1` (`+8`) | `24` |
| `2` | `1` | `0` | Yes (`110xx` exists) | `0` | `1` (`+4`) | `28` |
| `1` | `0` | `1` | No (only `0` exists) | `0` (forced) | `0` | `28` |
| `0` | `1` | `0` | No (only `1` exists) | `1` (forced) | `0` | `28` |

Result for `5`: `5 ^ 25 = 28` (`11100₂`). Checking all pairs confirms: `3^25 = 26`, `10^25 = 19`, `3^10 = 9`, `5^25 = 28` (global max!).

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations
from typing import Optional


class TrieNode:
    __slots__ = ("children", "is_end", "prefix_count")

    def __init__(self):
        self.children: dict[str, TrieNode] = {}
        self.is_end: bool = False
        self.prefix_count: int = 0


class Trie:
    def __init__(self):
        self.root = TrieNode()

    def insert(self, word: str) -> None:
        node = self.root
        for ch in word:
            if ch not in node.children:
                node.children[ch] = TrieNode()
            node = node.children[ch]
            node.prefix_count += 1
        node.is_end = True

    def _walk(self, prefix: str) -> Optional[TrieNode]:
        node = self.root
        for ch in prefix:
            if ch not in node.children:
                return None
            node = node.children[ch]
        return node

    def search(self, word: str) -> bool:
        node = self._walk(word)
        return node is not None and node.is_end

    def starts_with(self, prefix: str) -> bool:
        return self._walk(prefix) is not None

    def count_prefix(self, prefix: str) -> int:
        node = self._walk(prefix)
        return node.prefix_count if node else 0

    def search_wildcard(self, pattern: str) -> bool:
        def dfs(i: int, node: TrieNode) -> bool:
            if i == len(pattern):
                return node.is_end
            ch = pattern[i]
            if ch == ".":
                return any(dfs(i + 1, child) for child in node.children.values())
            if ch not in node.children:
                return False
            return dfs(i + 1, node.children[ch])

        return dfs(0, self.root)

    def delete(self, word: str) -> bool:
        if not self.search(word):
            return False

        def _prune(node: TrieNode, depth: int) -> bool:
            if depth == len(word):
                node.is_end = False
                return len(node.children) == 0
            ch = word[depth]
            child = node.children[ch]
            child.prefix_count -= 1
            if _prune(child, depth + 1):
                del node.children[ch]
            return node is not self.root and not node.is_end and len(node.children) == 0

        _prune(self.root, 0)
        return True


def find_words_in_board(board: list[list[str]], words: list[str]) -> list[str]:
    trie = Trie()
    for w in words:
        trie.insert(w)
    rows, cols = len(board), len(board[0])
    found: list[str] = []

    def dfs(r: int, c: int, parent: TrieNode, path: list[str]) -> None:
        ch = board[r][c]
        if ch not in parent.children:
            return
        curr = parent.children[ch]
        path.append(ch)
        if curr.is_end:
            found.append("".join(path))
            curr.is_end = False  # Deduplicate without an extra set
        board[r][c] = "#"
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and board[nr][nc] != "#":
                dfs(nr, nc, curr, path)
        board[r][c] = ch
        path.pop()
        if not curr.children and not curr.is_end:  # Critical leaf pruning
            del parent.children[ch]

    for r in range(rows):
        for c in range(cols):
            dfs(r, c, trie.root, [])
    return found


class XORTrie:
    def __init__(self, bits: int = 31):
        self.bits = bits
        self.root: dict[int, dict] = {}

    def insert(self, num: int) -> None:
        node = self.root
        for b_idx in range(self.bits - 1, -1, -1):
            bit = (num >> b_idx) & 1
            if bit not in node:
                node[bit] = {}
            node = node[bit]

    def max_xor(self, num: int) -> int:
        node = self.root
        if not node:
            return 0
        ans = 0
        for b_idx in range(self.bits - 1, -1, -1):
            bit = (num >> b_idx) & 1
            want = 1 - bit
            if want in node:
                ans |= 1 << b_idx
                node = node[want]
            else:
                node = node[bit]
        return ans


def find_maximum_xor(nums: list[int]) -> int:
    if len(nums) < 2:
        return 0
    bits = max(1, max(nums).bit_length())
    trie = XORTrie(bits=bits)
    best = 0
    trie.insert(nums[0])
    for x in nums[1:]:
        best = max(best, trie.max_xor(x))
        trie.insert(x)
    return best
```

For full problem walkthroughs and runnable practice, see [Trie Practice](../04-practice/data-structures/09-trie.md) and [Lab 03: Trees, Tries & Heaps](../labs/03_trees_tries_heaps.py).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Confusing prefix with word** | `search("app")` returns `True` when only `"apple"` was inserted | Checked node existence instead of `node.is_end` | Always inspect `node.is_end` for exact search; omit only in `starts_with` |
| **Missing dead-leaf pruning** | Time Limit Exceeded on dense `Word Search II` boards | Re-exploring branches whose words were already collected | Delete empty non-terminal `parent.children[ch]` on DFS backtrack |
| **Duplicate results on board** | Same word returned twice from two board paths | Left `curr.is_end = True` after recording match | Flip `curr.is_end = False` immediately on match |
| **Wrong bit order in XOR Trie** | Suboptimal XOR result | Processed LSB (`0`) $\to$ MSB (`30`) instead of MSB $\to$ LSB | Always loop `range(bits - 1, -1, -1)` so higher powers of 2 win first |
| **Fixed array memory bloat** | OOM on long sparse strings or Unicode | Allocated 26+ pointers at every single node ($O(N \cdot L \cdot \Sigma)$) | Switch to `dict` children, or Radix/Patricia compression for single-child chains |
| **Decrementing `prefix_count` blindly** | Negative prefix counts on failed `delete` | Decremented counts before confirming `word` existed | Guard `delete` with `if not self.search(word): return False` first |
| **Wildcard explosion** | Exponential slowdown on `"......."` | Unbounded branching across $\Sigma$ per `.` | Only branch over populated `node.children.values()`; cap wildcard count in specs |

**What breaks first in interviews:** Forgetting that **`find_maximum_xor` queries and inserts sequentially** (inserting `nums[0]` first, then querying `max_xor(x)` against previously inserted elements before inserting `x`). Querying an empty Trie crashes with `KeyError`, and querying with fixed `bits=31` on negative numbers fails unless masked to 32-bit unsigned (`num & 0xFFFFFFFF`).

---

## 6. Interview Angles

### Q1 (Easy): Compare a HashSet, a Sorted Array + Binary Search, and a Trie for dictionary lookups and autocomplete.
**Answer:** For pure exact-word lookup (`search`), a HashSet wins on simplicity and speed ($O(L)$ average, no per-node pointer tree). However, a HashSet cannot enumerate words by prefix without scanning all $N$ keys ($O(N \cdot L)$). A sorted array supports prefix range search via binary search, taking $O(L \log N)$ comparisons because each comparison inspects up to $L$ characters. A Trie walks the prefix once in $O(L)$ time—independent of $N$—and immediately sits at the subtree root containing all matching words, returning $K$ completions in $O(L + \text{output})$ via DFS (or $O(L)$ if top-$K$ results are cached on each node).

**Cross-questions to expect:**
- *If `"app"` is deleted from a Trie that also contains `"apple"`, what happens to the nodes?* -> Only `node("app").is_end` flips to `False`; no nodes are deleted because `'l'` still has a live child chain.
- *When is a Trie worse than a Sorted Array?* -> When strings share almost no prefixes and memory is tight—a packed sorted array has far better CPU cache locality and zero node-object allocation overhead.

**Trap:** Claiming Trie `search` is $O(1)$. Hashing and walking a Trie both depend on string length $L$ ($O(L)$); what the Trie eliminates is the $\log N$ or $N$ dependence on dictionary size.

### Q2 (Medium): How do you scale a Search Autocomplete System (top-3 hottest sentences per prefix) so keystroke queries don't run a full subtree DFS?
**Answer:** Running DFS from the prefix node on every keystroke still scans $O(\text{subtree size})$, which degrades to $O(N)$ on 1-character prefixes like `'a'`. Instead, maintain a bounded **top-3 cached list** (or min-heap of size 3) of `(freq, sentence)` directly inside every `TrieNode` along a sentence's path. On `input(c)`, advance a single cursor pointer by one edge and read its cached top-3 list in **$O(1)$ per keystroke**; when `#` finishes a query, increment that sentence's frequency and update the top-3 lists along its path in $O(L)$.

**Cross-questions to expect:**
- *How do you handle `Add and Search Word` when queries have wildcards like `b.d`?* -> Recurse with index `i`; on `'.'`, iterate over `node.children.values()` and return `True` if any child branch finishes at `is_end`.
- *How does a Trie solve "Replace Words" (replace derivatives with shortest root)?* -> Insert all roots into a Trie; for each word in the sentence, walk character by character and stop at the **first** node with `is_end = True` (returning the prefix immediately rather than walking further).

**Trap:** Storing full strings at every node in the top-3 cache duplicates memory $O(L)$ times per word; in production, store integer word IDs or references into a central table instead of raw string copies.

### Q3 (Hard): Explain why the Bitwise XOR Trie works from MSB to LSB, how to extend it to offline threshold queries (`nums[j] <= m`), and how Radix compression shrinks Trie memory.
**Answer:** Because $2^k > 2^{k-1} + \dots + 1$, maximizing the highest differing bit strictly outweighs all lower bits combined. Walking a binary Trie from MSB to LSB and greedily taking `1 - bit` whenever that child exists guarantees the maximum possible XOR partner in $O(B)$ steps per query ($B = \text{bit width}$). For **Maximum XOR With an Element From Array** (`queries = [(x, m)]`), offline-sort both `nums` and `queries` by `m` ascending: insert all `nums[i] <= m` incrementally using a single advancing pointer, then query `max_xor(x)` against only eligible numbers. Finally, to fix standard Trie memory bloat on long sparse words (or IP routing tables), a **Compressed Radix (Patricia) Trie** collapses single-child non-terminal chains into single substring-labeled edges, bounding total nodes by $2N - 1$ for $N$ stored strings.

**Cross-questions to expect:**
- *What happens if all `nums` exceed `m` for a query in the offline XOR problem?* -> The Trie is empty when queried, so return `-1` before walking the root.
- *Why can't a standard Trie handle arbitrary substring search (e.g., `"iss"` inside `"mississippi"`) in $O(L)$?* -> Standard Tries only index prefixes; substring queries require a **Suffix Trie / Suffix Automaton** (or rolling hash / KMP for single patterns).

**Trap:** Forgetting to check if the Trie is empty before calling `max_xor(x)` in the offline `(x, m)` variant causes a `KeyError` on the first bit when no element is $\le m$.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Tries trade node/pointer memory for **$O(L)$ prefix lookup independent of dictionary size $N$**.
  - Edges hold characters, nodes hold prefixes, and `is_end` separates complete words from intermediate prefixes.
  - Prune dead child branches on backtrack in **Word Search II** and **delete** to prevent TLE and memory leaks.
  - Walking bits **MSB $\to$ LSB** turns the exact same tree into a **Bitwise XOR Trie** solving max-XOR in $O(N \log(\max A))$ time.
- **Next & Related Topics:**
  - Exact lookup alternative: [Hashing & Canonical Keys](02-hashing.md)
  - Multi-branch search pruning: [Backtracking & Search Pruning](../03-algorithms/06-backtracking.md)
  - Bit-level identities & masks: [Bit Manipulation](../03-algorithms/13-bit-manipulation.md)
  - Practice problems & runnable lab: [Trie Practice](../04-practice/data-structures/09-trie.md) · [Lab 03: Trees, Tries & Heaps](../labs/03_trees_tries_heaps.py)
