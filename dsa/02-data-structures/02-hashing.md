---
module: "02 — Data Structures"
topic: "Hashing & Canonical Keys"
subtopic: "Hash Table Internals, Collision Resolution, Load Factor, Complement Lookup, Canonical Keys, Prefix-Sum Maps, and RandomizedSet"
prerequisites: ["01-array.md", "../01-foundations/02-complexity-and-python.md"]
difficulty: "beginner"
tags: ["hashing", "hash-map", "hash-set", "collisions", "canonical-keys", "prefix-sum", "bloom-filter", "consistent-hashing"]
status: "unread"
---
# Hashing & Canonical Keys

```mermaid
flowchart TD
    IN["Need O(1) Lookup by Key?"] --> Q1{"What Role Does the Map/Set Play?"}
    Q1 -->|"Find Partner (target - x)"| COMP["Complement Map (Check Before Insert)"]
    Q1 -->|"Group Equivalents / Count"| CAN["Canonical Key (tuple(sorted(s)) / 26-Count / gcd Slope)"]
    Q1 -->|"Subarray Sum = K (Negatives)"| PRE["Prefix Sum Map (seen[0]=1 or first[0]=-1)"]
    Q1 -->|"Sequence Start Guard"| SET["HashSet Guard (Only Expand if x-1 Not in Set)"]
    Q1 -->|"O(1) Insert, Delete & Random"| RAND["HashMap (val -> idx) + Array Swap-with-Last"]
    Q1 -->|"Approximate / Distributed Scale"| SYS["Bloom Filter (No False Negatives) / Consistent Hashing"]
```

## 1. The Problem & Intuition

Arrays give $O(1)$ lookup only when keys are dense integers $0, 1, \dots, N - 1$. Balanced binary search trees accept arbitrary comparable keys—strings, dates, user IDs—but drop lookup and insertion to $O(\log N)$ pointer traversals. **Hash tables achieve $O(1)$ expected lookup, insertion, and deletion for arbitrary immutable keys** by compressing the entire key universe into a fixed array of $M$ buckets through a deterministic hash function:

$$\text{bucket\_index} = \text{hash}(\text{key}) \bmod M$$

In exchange, you surrender sorted key ordering and accept a theoretical $O(N)$ worst case if an adversarial workload collides every key into the same bucket. For a hash map to stay correct, two invariants must never break: first, **consistency** (`a == b` must always imply `hash(a) == hash(b)`, and a key's hash must never mutate while stored in the table); second, **collision resolution** must preserve every colliding entry so no key silently overwrites another.

---

## 2. First-Principles Mechanics & Invariants

### Table Internals, Load Factor & Collision Strategies

By the pigeonhole principle, mapping an unbounded key space into $M$ slots guarantees collisions. How fast a table stays depends on its **load factor** $\alpha = n / M$ (stored items divided by bucket capacity) and its collision strategy:

- **Separate Chaining:** each bucket holds a linked list or dynamic bucket of `(key, value)` pairs. Chaining tolerates $\alpha \ge 1.0$, though tables typically resize around $\alpha > 0.75$. Java 8+ `HashMap` upgrades chains exceeding 8 nodes (when capacity $\ge 64$) into red-black trees to cap worst-case lookup at $O(\log N)$ instead of $O(N)$.
- **Open Addressing:** all entries live directly inside the main array—eliminating pointer allocations and boosting CPU cache locality. On collision at index $h$, probe $h + 1, h + 2, \dots$ (**linear probing**—highest cache locality, suffers primary clustering), $h + 1^2, h + 2^2, \dots$ (**quadratic probing**), or $h_1(k) + i \cdot h_2(k)$ (**double hashing**). Because empty slots are required to terminate probe searches, open addressing degrades steeply past $\alpha \approx 0.7$ (Python `dict` uses compact open addressing with pseudo-random probing, resizes near $\alpha \approx 2/3$, and preserves insertion order since Python 3.7). Crucially, deleting from an open-addressed table **cannot leave a plain empty slot**—that would break probe chains for keys inserted earlier past that slot—so deletion must write a **tombstone** marker!

When $\alpha$ crosses the threshold, the table allocates a new array ($2\times$ capacity, ideally prime under simple `key % M` modulo chaining) and rehashes every entry in $O(N)$, amortizing to $O(1)$ per insertion. (Python also randomizes string/byte hashes per process via SipHash `PYTHONHASHSEED` to defeat Hash-DoS collision attacks.)

| Structure | Lookup (Avg / Worst) | Insert / Delete | Ordering | Space / Tradeoff |
| :--- | :--- | :--- | :--- | :--- |
| **Separate Chaining** | $O(1)$ / $O(N)$* | $O(1)$ / $O(1)$ | Unordered | Extra node pointers; tolerates $\alpha > 1$ (*$O(\log N)$ if treeified) |
| **Open Addressing** | $O(1)$ / $O(N)$ | $O(1)$ / $O(1)$ | Insertion-ordered (compact Python `dict`) | Best cache locality; requires tombstones & $\alpha < 0.7$ |
| **Balanced BST (`TreeMap`)** | $O(\log N)$ / $O(\log N)$ | $O(\log N)$ | Sorted keys | Supports range/floor/ceiling queries |
| **Bloom Filter** | $O(k)$ / $O(k)$ | $O(k)$ / Not supported | None | Tiny bit-array; **false positives possible, zero false negatives** |

### The Four Core Interview Patterns & Canonical Keys

1. **Complement Lookup (`Two Sum`, `4Sum II`):**
   Check `target - x in seen` **before** inserting `seen[x] = i` so an index never pairs with itself. For `4Sum Count` across four arrays $A, B, C, D$, store frequencies of all $a + b$ pairs in a map and query `-(c + d)` across $C \times D$, cutting $O(N^4)$ down to $O(N^2)$ time and space.
2. **Canonical Keys & Bijection Validation:**
   Grouping problems live or die by the **hashable canonical key**:
   - **Anagrams:** `tuple(sorted(s))` costs $O(K \log K)$ per string and works on any Unicode text. For strictly lowercase ASCII `'a'..'z'`, a 26-integer frequency tuple runs in $O(K)$ time; for Unicode in $O(K + U \log U)$, use `tuple(sorted(Counter(s).items()))`.
   - **Bijection (`Isomorphic Strings`, `Word Pattern`):** a single map `char -> word` catches `a -> dog, a -> cat` (one-to-many) but **misses** `a -> dog, b -> dog` (many-to-one). True bijection requires checking **both** `a -> b` and `b -> a` (or comparing `len(set(zip(a, b))) == len(set(a)) == len(set(b))`).
   - **Geometry (`Max Points on a Line`):** floating-point slopes suffer precision loss (`0.1 + 0.2 != 0.3`). Normalize `(dy, dx)` by `g = math.gcd(dy, dx)`, enforce canonical sign (e.g., `dx > 0`, or `(1, 0)` for vertical and `(0, 1)` for horizontal), and count duplicate points separately.
   - **Bucket Sort by Frequency (`Top K Frequent Elements`):** invert `num -> freq` into an array of buckets `buckets[freq]`, scanning from `n` down to `1` in $O(N)$ time instead of an $O(N \log K)$ heap.
3. **Prefix Sum + Map (`Subarray Sum = K`, `Contiguous Array`):**
   Initialize `seen = {0: 1}` (counting) or `first_seen = {0: -1}` (max length). To find the longest subarray with equal `0`s and `1`s, transform `0 -> -1` so the target becomes longest subarray with sum `0`.
4. **Set Start-Guards & Composite $O(1)$ Structures:**
   - **Longest Consecutive Sequence:** insert all values into a `set`, then loop over unique elements `x` and **only expand `x + 1, x + 2, ...` when `x - 1 not in s`**. Every number is visited at most twice total ($O(N)$ instead of $O(N^2)$).
   - **`RandomizedSet` (`O(1)` Insert, Delete, GetRandom):** a hash map cannot sample uniformly in $O(1)$ because buckets are sparse; a dynamic array cannot delete an arbitrary value in $O(1)$ without shifting. Pair both: `_vals` holds values for $O(1)$ `random.choice`, and `_idx_map[val]` stores each value's array index. On deletion, overwrite the target slot with `_vals[-1]`, update `_idx_map[last] = idx` **before** deleting `val`, and `pop()` the tail in $O(1)$.

### System-Scale Extensions (L3/L4 Awareness)

- **Consistent Hashing:** plain `hash(key) % N` remaps nearly $100\%$ of keys whenever a server count $N$ changes. Mapping both servers (with virtual nodes for uniform balance) and keys onto a ring $[0, 2^{32})$ and routing clockwise means adding or removing one node moves only $\approx K / N$ keys.
- **Bloom Filters:** a bit array of $m$ bits with $k$ independent hashes marks membership in $O(k)$ space/time without storing keys. A `0` bit guarantees absence (**zero false negatives**), while colliding `1` bits allow tunable **false positives**—and standard Bloom filters cannot delete items (clearing a bit could erase another key).

---

## 3. Worked Step-by-Step Trace

### Trace A: `RandomizedSet` Swap-with-Last + Self-Delete Trap

Track `_vals` and `_idx_map` across `insert(10)`, `insert(20)`, `insert(30)`, `remove(10)`, `remove(20)`:

| Op | `_vals` Before | `_idx_map` Before | Internal Mechanics | `_vals` After | `_idx_map` After |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `insert(10)` | `[]` | `{}` | Append `10` at `0` | `[10]` | `{10: 0}` |
| `insert(20)` | `[10]` | `{10: 0}` | Append `20` at `1` | `[10, 20]` | `{10: 0, 20: 1}` |
| `insert(30)` | `[10, 20]` | `{10: 0, 20: 1}` | Append `30` at `2` | `[10, 20, 30]` | `{10: 0, 20: 1, 30: 2}` |
| `remove(10)` | `[10, 20, 30]` | `{10: 0, 20: 1, 30: 2}` | `idx=0`, `last=30`: set `_vals[0]=30`, `_idx_map[30]=0`, pop tail, `del _idx_map[10]` | `[30, 20]` | `{20: 1, 30: 0}` |
| `remove(20)` | `[30, 20]` | `{20: 1, 30: 0}` | **`val == last == 20`!** `idx=1`: set `_vals[1]=20`, `_idx_map[20]=1`, pop tail, **`del _idx_map[20]` LAST** | `[30]` | `{30: 0}` |

Notice why deleting `val` **after** updating `_idx_map[last] = idx` is mandatory: when `val` already sits at the tail (`remove(20)`), updating `_idx_map[last]` *after* `del _idx_map[val]` would resurrect the deleted key inside `_idx_map`!

### Trace B: `longest_consecutive` on `[100, 4, 200, 1, 3, 2]`

Set $S = \{1, 2, 3, 4, 100, 200\}$. Iterating unique `x in S`:

| `x` | Is `x - 1 in S`? | Action | Inner `while` Checks | Streak Found |
| :--- | :--- | :--- | :--- | :--- |
| `1` | `0 in S` -> **No** | Start chain! Check `2 (hit), 3 (hit), 4 (hit), 5 (miss)` | `4` | `4` |
| `2` | `1 in S` -> Yes | **Skip** | `0` | — |
| `3` | `2 in S` -> Yes | **Skip** | `0` | — |
| `4` | `3 in S` -> Yes | **Skip** | `0` | — |
| `100` | `99 in S` -> **No** | Start chain! Check `101 (miss)` | `1` | `1` |
| `200` | `199 in S` -> **No** | Start chain! Check `201 (miss)` | `1` | `1` |

Total lookups: `6` outer checks + `6` inner checks = `12` ($2N$), proving strict $O(N)$ linear work.

---

## 4. Minimal Code Pattern

```python
from collections import Counter, defaultdict
import random


def two_sum(nums: list[int], target: int) -> list[int]:
    seen: dict[int, int] = {}
    for i, x in enumerate(nums):
        comp = target - x
        if comp in seen:
            return [seen[comp], i]
        seen[x] = i
    return []


def four_sum_count(A: list[int], B: list[int], C: list[int], D: list[int]) -> int:
    ab_sums: dict[int, int] = defaultdict(int)
    for a in A:
        for b in B:
            ab_sums[a + b] += 1
    return sum(ab_sums.get(-(c + d), 0) for c in C for d in D)


def group_anagrams(strs: list[str]) -> list[list[str]]:
    groups: dict[tuple[int, ...] | tuple[str, ...], list[str]] = defaultdict(list)
    for s in strs:
        # Use 26-int count tuple for lowercase ASCII (O(K)); tuple(sorted(s)) for Unicode
        if s.isascii() and s.islower():
            counts = [0] * 26
            for ch in s:
                counts[ord(ch) - ord("a")] += 1
            groups[tuple(counts)].append(s)
        else:
            groups[tuple(sorted(s))].append(s)
    return list(groups.values())


def top_k_frequent(nums: list[int], k: int) -> list[int]:
    freq_map = Counter(nums)
    buckets: list[list[int]] = [[] for _ in range(len(nums) + 1)]
    for num, freq in freq_map.items():
        buckets[freq].append(num)
    res: list[int] = []
    for freq in range(len(buckets) - 1, 0, -1):
        res.extend(buckets[freq])
        if len(res) >= k:
            return res[:k]
    return res


def longest_subarray_sum_zero(nums: list[int]) -> int:
    first_seen: dict[int, int] = {0: -1}
    prefix = best = 0
    for i, x in enumerate(nums):
        prefix += x
        if prefix in first_seen:
            best = max(best, i - first_seen[prefix])
        else:
            first_seen[prefix] = i
    return best


def longest_consecutive(nums: list[int]) -> int:
    num_set = set(nums)
    best = 0
    for x in num_set:
        if x - 1 not in num_set:
            cur = x
            while cur + 1 in num_set:
                cur += 1
            best = max(best, cur - x + 1)
    return best


class RandomizedSet:
    def __init__(self) -> None:
        self._vals: list[int] = []
        self._idx_map: dict[int, int] = {}

    def insert(self, val: int) -> bool:
        if val in self._idx_map:
            return False
        self._idx_map[val] = len(self._vals)
        self._vals.append(val)
        return True

    def remove(self, val: int) -> bool:
        if val not in self._idx_map:
            return False
        idx = self._idx_map[val]
        last = self._vals[-1]
        self._vals[idx] = last
        self._idx_map[last] = idx  # must happen BEFORE del when val == last
        self._vals.pop()
        del self._idx_map[val]
        return True

    def get_random(self) -> int:
        return random.choice(self._vals)


class ChainingHashMap:
    def __init__(self, capacity: int = 16) -> None:
        self._cap = max(8, capacity)
        self._size = 0
        self._buckets: list[list[list[int]]] = [[] for _ in range(self._cap)]

    def _bucket(self, key: int) -> list[list[int]]:
        return self._buckets[hash(key) % self._cap]

    def _rehash(self) -> None:
        old_buckets = self._buckets
        self._cap *= 2
        self._buckets = [[] for _ in range(self._cap)]
        for bucket in old_buckets:
            for k, v in bucket:
                self._bucket(k).append([k, v])

    def put(self, key: int, value: int) -> None:
        bucket = self._bucket(key)
        for pair in bucket:
            if pair[0] == key:
                pair[1] = value
                return
        bucket.append([key, value])
        self._size += 1
        if self._size / self._cap > 0.75:
            self._rehash()

    def get(self, key: int) -> int:
        for k, v in self._bucket(key):
            if k == key:
                return v
        return -1

    def remove(self, key: int) -> None:
        bucket = self._bucket(key)
        for i, (k, _) in enumerate(bucket):
            if k == key:
                bucket[i] = bucket[-1]
                bucket.pop()
                self._size -= 1
                return
```

Practice these patterns end-to-end in [Hashing Practice Walkthroughs](../04-practice/data-structures/02-hashing.md), run [Lab 01: Arrays, Sliding Window & Prefix Sum](../labs/01_arrays_window_prefix.py), and review sibling implementations in [Solved Python Problem Archive](../solutions/readme.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Mutable dict/set key** | `TypeError: unhashable type: 'list'` | Lists/dicts/sets have no `__hash__` because mutating them corrupts bucket placement | Convert to `tuple` or `frozenset` |
| **Overriding `__eq__` without `__hash__`** | Object becomes unhashable in Python (`__hash__ = None`) | Python blocks default `id()` hashing if equality changes to prevent broken invariants | Implement `__hash__` using the same immutable fields as `__eq__` |
| **Deleting `val` before updating `last` in `RandomizedSet`** | Deleted tail element stays in `_idx_map` | Self-swap case `val == last` resurrects the key | Always execute `_idx_map[last] = idx` before `del _idx_map[val]` |
| **Zero-count keys left in window map** | `len(window) > k` triggers false shrink | Decremented `window[lc] -= 1` without removing key at `0` | `if window[lc] == 0: del window[lc]` |
| **Missing `x - 1 not in num_set` guard** | `Longest Consecutive` times out on large input | Re-walks every suffix of every chain ($O(N^2)$) | Only start chains at true sequence heads (`x - 1 not in num_set`) |
| **Float or un-normalized slope keys** | Collinear points split across different buckets | IEEE-754 rounding errors or `(-2, 4)` vs `(2, -4)` sign mismatch | Reduce `(dy, dx)` with `math.gcd` and normalize sign |
| **Iterating `nums` instead of `num_set`** | Redundant chain walks on duplicate inputs | Input contains many identical copies of a sequence head | Always iterate `for x in num_set:` |
| **Bloom filter deletion / capacity overflow** | Silent false negatives or high false-positive rate | Clearing bits deletes overlapping keys; saturating $m$ bits fills array with `1`s | Never delete from standard Bloom filters; size $m, k$ for peak $n$ |

### What Breaks First in Interviews

1. **Duplicate-element assumption in `Two Sum` vs `Longest Consecutive`:** Checking `target - x in seen` *after* inserting `seen[x] = i` pairs `[3]` with itself for `target = 6`. Conversely, iterating `nums` with duplicates in `Longest Consecutive` wastes work on identical heads—iterate `num_set`.
2. **One-directional bijection checks:** Writing `Isomorphic Strings` with only `s_to_t` fails `"ab"` vs `"aa"`; always enforce inverse uniqueness too.
3. **Treating `O(1)` as worst-case:** Confusing expected $O(1)$ with worst-case $O(1)$—in Java/C++, a hash-collision test with fixed hash seeds degrades unordered maps to $O(N)$ per op unless treeified or randomized.

---

## 6. Interview Angles

### Q1 [Easy]: Why can't a Python `list` or `dict` be a dictionary key, and what invariant breaks if a custom object overrides `__eq__` carelessly?
**Answer:** Hash tables place a key in bucket `hash(key) % M` at insertion time and later search that exact same bucket. If a mutable `list` were allowed as a key and later appended to, its hash would change—leaving it stranded in the old bucket and unreachable on lookup. Similarly, hash tables enforce the invariant $a == b \implies \text{hash}(a) == \text{hash}(b)$. In Python, defining `__eq__` automatically sets `__hash__ = None` unless you define `__hash__` over the exact same **immutable** attributes used in equality—otherwise equal objects could hash to different buckets and create duplicate keys in sets or dicts.

**Cross-questions to expect:**
- *If `hash(a) == hash(b)`, must `a == b`?* -> No; distinct objects can collide in hash value, which is why the bucket scan compares equality `==`.
- *How do you cleanly check string isomorphism or Word Pattern bijection?* -> Maintain both `a -> b` and `b -> a` maps (or check equal cardinalities `len(set(zip(a, b))) == len(set(a)) == len(set(b))`).

**Trap:** Thinking `a != b` implies `hash(a) != hash(b)`—collisions happen constantly; only equality guarantees equal hashes.

---

### Q2 [Medium]: Explain how `RandomizedSet` supports `insert`, `remove`, and `getRandom` in $O(1)$ time, and how you extend it if duplicate values are allowed (`RandomizedCollection`).
**Answer:** Store elements densely in a dynamic array `_vals` (enabling $O(1)$ uniform `random.choice`) and track positions in a dict `_idx_map[val] = idx`. Deletion swaps the target element at `idx` with `_vals[-1]`, updates `_idx_map[last] = idx` *before* deleting `val`, and pops the tail—avoiding the $O(N)$ array shift. If duplicates are allowed, one value maps to multiple positions, so replace `_idx_map` with `defaultdict(set)` storing all indices of `val`; on `remove(val)`, pop an arbitrary index `idx` from `_idx_map[val]`, swap with `last = _vals[-1]`, add `idx` to `_idx_map[last]`, and discard `len(_vals) - 1` from `_idx_map[last]` carefully in case `val == last`.

**Cross-questions to expect:**
- *Why do you need the array if Python's `dict` already exists?* -> A hash table has gaps between buckets and linked/probed slots, so picking a uniformly random live entry directly from buckets cannot run in strict $O(1)$ without extra structure.
- *What happens in `remove(val)` when `val` is already the last element of `_vals`?* -> Updating `_idx_map[last] = idx` before `del _idx_map[val]` ensures `val` is cleanly removed instead of re-inserted into the map.

**Trap:** Calling `random.choice(list(my_set))` inside `get_random()` silently degrades every query to $O(N)$ time and space!

---

### Q3 [Medium]: Compare Separate Chaining vs Open Addressing under high load, and explain how Python `dict` and Java `HashMap` avoid worst-case $O(N)$ lookups.
**Answer:** Separate chaining links colliding entries per bucket, staying functional even past $\alpha = 1.0$, at the cost of extra pointer chasing and cache misses. Open addressing packs entries flat inside one contiguous array (probing linearly, quadratically, or via double hashing), delivering superior CPU cache hits—but because probes must find empty slots to stop, it requires tombstones on deletion and must rehash around $\alpha \approx 0.66\text{–}0.7$ before clustering explodes probe lengths. To defend against adversarial worst-case $O(N)$ chains, Python randomizes hashes per process (`SipHash`), while Java 8+ `HashMap` converts any bucket exceeding 8 nodes into a balanced red-black tree ($O(\log N)$ worst case).

**Cross-questions to expect:**
- *Why can't you just set deleted slots to `None`/`EMPTY` in linear probing?* -> Later keys that collided with the deleted slot during insertion live further down the probe sequence; clearing the slot prematurely terminates searches for those keys with false misses.
- *Why is `Longest Consecutive Sequence` $O(N)$ despite its nested `while` loop?* -> The guard `if x - 1 not in num_set` ensures each sequence is traversed strictly once from its minimum element, bounding total `while` iterations across all loops to $N$.

**Trap:** Saying open addressing uses "less memory and is always faster." Above $\alpha > 0.7$, open-addressed probe chains suffer severe clustering and cache-line spills unless resized early.

---

### Q4 [Hard]: In a distributed cache or deduplication pipeline, when do you reach for Consistent Hashing or a Bloom Filter instead of a standard HashMap?
**Answer:** A standard `hash(key) % N` table fails horizontally across $N$ cache nodes because adding or removing one node alters the modulus and invalidates nearly every key's shard placement, causing a cache-miss stampede to the backing database. **Consistent hashing** places both nodes (with multiple virtual nodes to smooth skew) and keys onto a circular ring $[0, 2^{32})$ and routes clockwise, keeping key movement to roughly $K / N$. When memory is tight and you must filter billions of unseen keys before hitting disk or network (e.g., SSTable lookups or crawler URL dedup), a **Bloom filter** packs membership into a bit array with $k$ hashes: it guarantees **zero false negatives** (never skips a present key) while bounding false positives cleanly, though it cannot return values or support standard deletions.

**Cross-questions to expect:**
- *How do virtual nodes fix hot spots in consistent hashing?* -> Giving each physical machine 100–200 points around the ring prevents a skewed ring gap from overloading one server and lets heterogeneous machines carry proportional virtual-node counts.
- *How do you support deletes in a Bloom-like filter?* -> Replace each bit with a small counter (**Counting Bloom Filter**) and decrement on delete, accepting $3\text{–}4\times$ higher memory.

**Trap:** Claiming a Bloom filter can tell you "definitely present" or has "zero false positives." It can only prove **definitely absent** (`0` bit); a `1` bit means **probably present**.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Hash tables buy $O(1)$ **expected** lookup/insert/delete at the cost of unordered storage and $O(N)$ worst-case collisions; keep $\alpha < 0.7$ for open addressing and use tombstones on delete.
  - Only **immutable** types (`int`, `str`, `tuple`, `frozenset`) are valid keys; `__eq__` and `__hash__` must agree.
  - The four interview levers are **complement maps** (check before insert), **canonical keys** (count tuple / sorted tuple / `gcd` slope), **prefix-sum maps** (`{0: 1}` / `{0: -1}`), and **composite structures** (`HashMap + array` in `RandomizedSet`).
  - Use `if x - 1 not in num_set` to keep set chain walks strictly $O(N)$.
- **Next & Related Topics:**
  - Subarray patterns and two pointers: [Arrays](01-array.md)
  - Canonical keys for Unicode, sliding windows, and rolling hashes: [Strings & Memory Layout](03-string.md) · [String Matching & Rolling Hash](../03-algorithms/12-string-algorithms.md)
  - Doubly linked list + HashMap composition: [Linked Lists & Pointer Manipulation](07-linked-list.md) · [Design a Data Structure](12-design-a-data-structure.md)
  - Practice & Lab: [Hashing Practice Walkthroughs](../04-practice/data-structures/02-hashing.md) · [Lab 01: Arrays, Sliding Window & Prefix Sum](../labs/01_arrays_window_prefix.py) · [Pattern Sheet](../05-review/01-pattern-sheet.md)
