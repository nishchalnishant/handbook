---
module: "DSA Handbook"
topic: "Flashcards"
subtopic: "Active Recall Q&A Cards Across All DSA Modules"
prerequisites: []
difficulty: "intermediate"
tags: ["flashcards", "active-recall", "interview-prep", "dsa"]
status: "unread"
---

# DSA Flashcards: Active Recall

90 active-recall Q&A flashcards spanning every conceptual module (`01-foundations`, `02-data-structures` 01–12, `03-algorithms` 01–15, `05-review`, and `06-behavioral`) with collapsible `<details>` answers and verified relative lesson links.

---

## Domain 1: Foundations, Complexity & Python Toolkit

<details>
<summary><b>Q1: What are the Four Levers for deriving an optimal algorithm from a brute-force solution?</b></summary>
<br>
<b>Answer:</b> (1) <b>Avoid repeated work</b> (memoization / DP / prefix sums), (2) <b>Pre-process or index</b> (hashing / sorting / trie), (3) <b>Exploit monotonicity or structure</b> (two pointers / sliding window / binary search / monotonic stack), and (4) <b>Represent state compactly</b> (bitmasks / heap frontier / DSU).
<br>🔗 <i>Related Lesson:</i> [How to Think](01-foundations/01-how-to-think.md)
</details>

<details>
<summary><b>Q2: How should you map an input constraint $N$ to a target time complexity in Python?</b></summary>
<br>
<b>Answer:</b> Budget for $\sim 10^7\text{--}10^8$ operations per second: $N \le 12 \to O(N!)$; $N \le 20 \to O(2^N)$; $N \le 500 \to O(N^3)$; $N \le 5{,}000 \to O(N^2)$; $N \le 10^5 \to O(N \log N)$; $N \le 10^6 \to O(N)$; $N \ge 10^9 \to O(\log N)$ or $O(1)$.
<br>🔗 <i>Related Lesson:</i> [Complexity Budgets & Python Toolkit](01-foundations/02-complexity-and-python.md)
</details>

<details>
<summary><b>Q3: Why does `list.pop(0)` inside a BFS loop silently degrade complexity to $O(N^2)$, and what is the fix?</b></summary>
<br>
<b>Answer:</b> Python `list` is a contiguous dynamic array, so removing index `0` shifts all remaining $N - 1$ references left in $O(N)$ time. Always use `collections.deque` and `popleft()` for $O(1)$ FIFO removal.
<br>🔗 <i>Related Lesson:</i> [Complexity Budgets & Python Toolkit](01-foundations/02-complexity-and-python.md)
</details>

<details>
<summary><b>Q4: How do you prevent `TypeError: '&lt;' not supported between instances` in Python `heapq` when payloads tie?</b></summary>
<br>
<b>Answer:</b> Insert a unique monotonic tie-breaker counter between priority and payload: `(priority, seq_id, obj)`. Python never compares `obj` when `seq_id` is unique.
<br>🔗 <i>Related Lesson:</i> [Complexity Budgets & Python Toolkit](01-foundations/02-complexity-and-python.md)
</details>

<details>
<summary><b>Q5: What hidden space costs must you include in your final complexity statement?</b></summary>
<br>
<b>Answer:</b> Recursion call-stack frames ($O(H)$ for trees, $O(N)$ for skewed recursion), Timsort's $O(N)$ temporary merge buffer during `list.sort()`, and distinguishing auxiliary space from required output space.
<br>🔗 <i>Related Lesson:</i> [Complexity Budgets & Python Toolkit](01-foundations/02-complexity-and-python.md)
</details>

<details>
<summary><b>Q6: Why is `int(a / b)` preferred over `a // b` when implementing integer division that truncates toward zero?</b></summary>
<br>
<b>Answer:</b> Python's `//` performs floor division toward $-\infty$ (`-7 // 2 == -4`), whereas `int(a / b)` truncates toward zero (`int(-7 / 2) == -3`), matching C++/Java integer division semantics.
<br>🔗 <i>Related Lesson:</i> [Complexity Budgets & Python Toolkit](01-foundations/02-complexity-and-python.md)
</details>

---

## Domain 2: Arrays, Hashing, Strings & Matrices

<details>
<summary><b>Q7: Why does a standard Sliding Window fail on subarray sum problems containing negative numbers, and what replaces it?</b></summary>
<br>
<b>Answer:</b> Negative elements break monotonicity—shrinking `left` can *increase* the sum while expanding `right` can *decrease* it. Replace sliding window with **Prefix Sum + HashMap** (`seen = {0: 1}` for count or `{0: -1}` for length) or **Kadane's Algorithm** for maximum sum.
<br>🔗 <i>Related Lesson:</i> [Arrays](02-data-structures/01-array.md)
</details>

<details>
<summary><b>Q8: What invariant governs the 3-way Dutch National Flag partition (`lo`, `mid`, `hi`)?</b></summary>
<br>
<b>Answer:</b> `[0..lo-1]` holds `0`s, `[lo..mid-1]` holds `1`s, `[mid..hi]` is unexplored, and `[hi+1..n-1]` holds `2`s. When `nums[mid] == 2`, swap with `hi` and decrement `hi` **without** advancing `mid` because the swapped-in element is uninspected.
<br>🔗 <i>Related Lesson:</i> [Arrays](02-data-structures/01-array.md)
</details>

<details>
<summary><b>Q9: What is the difference between a Prefix Sum array and a Difference Array?</b></summary>
<br>
<b>Answer:</b> A Prefix Sum answers $O(1)$ static range sums after $O(N)$ build (`pref[r+1] - pref[l]`), whereas a Difference Array performs $O(1)$ offline range additions (`diff[l] += v; diff[r+1] -= v`) followed by a single $O(N)$ prefix-sum reconstruction.
<br>🔗 <i>Related Lesson:</i> [Arrays](02-data-structures/01-array.md)
</details>

<details>
<summary><b>Q10: Why can only immutable objects be dictionary keys in Python, and what contract must `__hash__` and `__eq__` obey?</b></summary>
<br>
<b>Answer:</b> Mutating a key after insertion would change its hash bucket and orphan the entry. Whenever `a == b` is true, `hash(a) == hash(b)` must also hold (hashable immutable keys include `int`, `str`, `tuple` of immutables, `frozenset`).
<br>🔗 <i>Related Lesson:</i> [Hashing & Canonical Keys](02-data-structures/02-hashing.md)
</details>

<details>
<summary><b>Q11: What are the three canonical hash-key designs for grouping anagrams (`eat`, `tea`, `ate`)?</b></summary>
<br>
<b>Answer:</b> (1) Sorted string `"".join(sorted(w))` in $O(L \log L)$, (2) 26-letter frequency tuple `tuple(counts)` in $O(L)$ for lowercase ASCII, or (3) `frozenset(Counter(w).items())` for arbitrary Unicode.
<br>🔗 <i>Related Lesson:</i> [Hashing & Canonical Keys](02-data-structures/02-hashing.md)
</details>

<details>
<summary><b>Q12: Why does repeated `res += ch` inside a loop cost $O(N^2)$ in Python and Java, and how do you avoid it?</b></summary>
<br>
<b>Answer:</b> Strings are immutable, so each concatenation allocates a new buffer and copies all prior characters ($1 + 2 + \dots + N = O(N^2)$). Append pieces to a `list` and call `"".join(parts)` once at the end in $O(N)$.
<br>🔗 <i>Related Lesson:</i> [Strings & Memory Layout](02-data-structures/03-string.md)
</details>

<details>
<summary><b>Q13: When tracking the longest palindrome substring, why should you store `(best_l, best_r)` indices instead of slicing inside the loop?</b></summary>
<br>
<b>Answer:</b> Slicing `s[l:r+1]` copies $O(N)$ characters on every candidate update, inflating time/memory overhead. Saving `(best_l, best_r)` integers and slicing once at return keeps helper updates $O(1)$.
<br>🔗 <i>Related Lesson:</i> [Strings & Memory Layout](02-data-structures/03-string.md)
</details>

<details>
<summary><b>Q14: In grid BFS, why must you mark a cell visited when enqueuing it rather than when popping it?</b></summary>
<br>
<b>Answer:</b> Marking on pop lets multiple neighbors enqueue the same cell before it is popped, causing exponential duplicate insertions and Memory/Time Limit Exceeded. Marking on enqueue guarantees each cell enters the queue at most once.
<br>
🔗 <i>Related Lesson:</i> [Matrix & Grid Traversal](02-data-structures/04-matrix.md)
</details>

<details>
<summary><b>Q15: Why does `[[0] * cols] * rows` fail in Python, and how do you construct a 2D grid safely?</b></summary>
<br>
<b>Answer:</b> Multiplying a list of lists copies the *same inner list reference* `rows` times, so mutating `grid[0][0]` mutates `grid[r][0]` for every row `r`. Always use `[[0] * cols for _ in range(rows)]`.
<br>
🔗 <i>Related Lesson:</i> [Matrix & Grid Traversal](02-data-structures/04-matrix.md)
</details>

<details>
<summary><b>Q16: How do you encode an in-place matrix state transition (like Game of Life) without $O(M \cdot N)$ extra space?</b></summary>
<br>
<b>Answer:</b> Store both old and new states in spare bits of each cell (e.g., bit `0` = current state, bit `1` = next state via `board[r][c] |= 2`), read `cell & 1` during neighbor checks, then shift `board[r][c] >>= 1` in a final pass.
<br>
🔗 <i>Related Lesson:</i> [Matrix & Grid Traversal](02-data-structures/04-matrix.md)
</details>

<details>
<summary><b>Q17: What is the difference between expected $O(1)$ and worst-case $O(N)$ in a hash table?</b></summary>
<br>
<b>Answer:</b> Under a uniform hash function and bounded load factor $\alpha &lt; 0.7$, buckets stay $O(1)$ on average; under adversarial inputs or poor hash functions, all $N$ keys collide into one chain/probe sequence, degrading lookups to $O(N)$.
<br>
🔗 <i>Related Lesson:</i> [Hashing & Canonical Keys](02-data-structures/02-hashing.md)
</details>

<details>
<summary><b>Q18: Why should matrix traversals keep row index `r` outer and column index `c` inner?</b></summary>
<br>
<b>Answer:</b> Row-major languages (C, NumPy, contiguous arrays) lay out consecutive columns adjacently in memory; scanning `c` in the inner loop maximizes CPU cache-line spatial locality.
<br>
🔗 <i>Related Lesson:</i> [Matrix & Grid Traversal](02-data-structures/04-matrix.md)
</details>

---

## Domain 3: Stacks, Queues, Linked Lists & Design-a-DS

<details>
<summary><b>Q19: Why do monotonic stacks store indices instead of raw values, and why is the total runtime $O(N)$?</b></summary>
<br>
<b>Answer:</b> Storing indices gives you both the value (`nums[idx]`) and distance/width (`i - idx`) for spans and histogram rectangles. Each index is pushed once and popped at most once, bounding total stack work at $2N = O(N)$.
<br>
🔗 <i>Related Lesson:</i> [Stacks & Monotonic Stack](02-data-structures/05-stack.md)
</details>

<details>
<summary><b>Q20: In Largest Rectangle in Histogram, how does appending a sentinel `0` height simplify the monotonic stack loop?</b></summary>
<br>
<b>Answer:</b> The trailing `0` forces every remaining increasing bar on the stack to pop and compute its area (`height * (i - stack[-1] - 1)` when non-empty, else `i`) without writing a duplicate cleanup loop after the main pass.
<br>
🔗 <i>Related Lesson:</i> [Stacks & Monotonic Stack](02-data-structures/05-stack.md)
</details>

<details>
<summary><b>Q21: How does a `MinStack` support $O(1)$ `getMin()` alongside `push` and `pop`?</b></summary>
<br>
<b>Answer:</b> Either maintain a parallel `min_stack` pushing `min(val, min_stack[-1])` (or only when `val &lt;= min_stack[-1]`), or store `(val, current_min)` pairs on one stack.
<br>
🔗 <i>Related Lesson:</i> [Stacks & Monotonic Stack](02-data-structures/05-stack.md)
</details>

<details>
<summary><b>Q22: How does a Monotonic Decreasing Deque compute Sliding Window Maximum in $O(N)$?</b></summary>
<br>
<b>Answer:</b> Before pushing index `i`, pop indices from the back whose values are $\le \text{nums}[i]$ (dominated forever), pop from the front if `dq[0] &lt;= i - k` (expired), and read `nums[dq[0]]` once `i &gt;= k - 1`.
<br>
🔗 <i>Related Lesson:</i> [Queues, Deques & Monotonic Queue](02-data-structures/06-queue.md)
</details>

<details>
<summary><b>Q23: How does Multi-Source BFS compute the distance from the nearest `0` (or rotting orange) in one $O(V + E)$ sweep?</b></summary>
<br>
<b>Answer:</b> Enqueue *all* source cells simultaneously at distance `0` before the `while q:` loop starts. The FIFO wavefront expands synchronously in non-decreasing distance layers, so the first time any cell is reached is its global shortest distance.
<br>
🔗 <i>Related Lesson:</i> [Queues, Deques & Monotonic Queue](02-data-structures/06-queue.md)
</details>

<details>
<summary><b>Q24: What are the three mandatory pointer-hygiene rules for Linked List interviews?</b></summary>
<br>
<b>Answer:</b> (1) Attach a **dummy sentinel** node whenever `head` can change; (2) save `nxt = curr.next` *before* rewiring `curr.next`; (3) compare node identity with `is` (`a is b`), never value equality `==`.
<br>
🔗 <i>Related Lesson:</i> [Linked Lists & Pointer Manipulation](02-data-structures/07-linked-list.md)
</details>

<details>
<summary><b>Q25: Why does resetting `slow = head` after fast/slow collision guarantee they meet at the cycle entry?</b></summary>
<br>
<b>Answer:</b> Let $F$ be steps to cycle entry, $C$ be cycle length, and $a$ be steps past entry at collision. Since `fast` covered twice `slow`'s distance, $2(F + a) = F + a + kC \implies F = kC - a$, so walking $F$ steps from `head` and from collision lands both pointers at the entry.
<br>
🔗 <i>Related Lesson:</i> [Linked Lists & Pointer Manipulation](02-data-structures/07-linked-list.md)
</details>

<details>
<summary><b>Q26: How do you find the $K$-th node from the end of a singly linked list in one pass?</b></summary>
<br>
<b>Answer:</b> Advance `fast` by `k` steps from `dummy`, then advance `slow` and `fast` together until `fast.next is None`; `slow.next` is the target node (safe for deleting the head too).
<br>
🔗 <i>Related Lesson:</i> [Linked Lists & Pointer Manipulation](02-data-structures/07-linked-list.md)
</details>

<details>
<summary><b>Q27: Which two data structures compose an $O(1)$ `LRUCache`, and what is their sync invariant?</b></summary>
<br>
<b>Answer:</b> A `HashMap[key, Node]` for $O(1)$ lookup plus a sentinel **Doubly Linked List** for $O(1)$ move-to-front and tail eviction. Every node in the map exists in the DLL and vice versa; store `key` inside `Node` so tail eviction can delete from the map in $O(1)$.
<br>
🔗 <i>Related Lesson:</i> [Design a Data Structure](02-data-structures/12-design-a-data-structure.md)
</details>

<details>
<summary><b>Q28: How does `LFUCache` achieve strict $O(1)$ `get` and `put` without a heap?</b></summary>
<br>
<b>Answer:</b> Combine `key_to_node`, `freq_to_dll` (each frequency bucket is a sentinel DLL for LRU tie-breaking), and an integer `min_freq` pointer. Incrementing a node's frequency moves it to `freq + 1`; if the old `min_freq` bucket becomes empty, `min_freq += 1`; on new insert, `min_freq = 1`.
<br>
🔗 <i>Related Lesson:</i> [Design a Data Structure](02-data-structures/12-design-a-data-structure.md)
</details>

<details>
<summary><b>Q29: How does `RandomizedSet` achieve $O(1)$ `insert`, `remove`, and `getRandom`?</b></summary>
<br>
<b>Answer:</b> Pair a dynamic array `vals` with `val_to_idx`. On `remove(x)`, overwrite `vals[idx]` with `vals[-1]`, update `val_to_idx[last] = idx`, then `vals.pop()` and `del val_to_idx[x]` (works even when `x` is already the last element).
<br>
🔗 <i>Related Lesson:</i> [Design a Data Structure](02-data-structures/12-design-a-data-structure.md)
</details>

<details>
<summary><b>Q30: How does Lazy Deletion allow $O(\log N)$ amortized updates/removals on a binary heap?</b></summary>
<br>
<b>Answer:</b> Keep a hash map of current live values/counts (or a `delayed` deletion counter). Never search inside the heap to delete; instead, loop `while heap and delayed[heap[0]] &gt; 0:` to prune stale entries whenever peeking or popping.
<br>
🔗 <i>Related Lesson:</i> [Design a Data Structure](02-data-structures/12-design-a-data-structure.md)
</details>

---

## Domain 4: Trees, Tries, Heaps & Graphs

<details>
<summary><b>Q31: What is the Return-Value Contract in Binary Tree DP (e.g., Diameter or Maximum Path Sum)?</b></summary>
<br>
<b>Answer:</b> Separate what a recursive call *returns* upward (a single linear arm extendable by the parent, e.g., `node.val + max(left_gain, right_gain, 0)`) from the *forked* candidate (`node.val + left_gain + right_gain`) used only to update a nonlocal `best`.
<br>
🔗 <i>Related Lesson:</i> [Trees & Binary Search Trees](02-data-structures/08-tree.md)
</details>

<details>
<summary><b>Q32: Why is checking `left.val &lt; node.val &lt; right.val` insufficient for validating a BST?</b></summary>
<br>
<b>Answer:</b> A deep node inside `node.left.right` can exceed `node.val` while still satisfying immediate parent checks. Pass global `(lo, hi)` ancestor bounds down recursion (`(-inf, node.val)` left, `(node.val, +inf)` right) or verify strict increase during inorder traversal.
<br>
🔗 <i>Related Lesson:</i> [Trees & Binary Search Trees](02-data-structures/08-tree.md)
</details>

<details>
<summary><b>Q33: How does post-order recursion find the Lowest Common Ancestor (LCA) in a general binary tree?</b></summary>
<br>
<b>Answer:</b> Base case: return `node` if `node is None or node is p or node is q`. Recurse on `left` and `right`; if *both* return non-null, `node` is the LCA; otherwise bubble up whichever side is non-null.
<br>
🔗 <i>Related Lesson:</i> [Trees & Binary Search Trees](02-data-structures/08-tree.md)
</details>

<details>
<summary><b>Q34: Why do Tries outperform HashMaps on prefix queries and wildcard matching?</b></summary>
<br>
<b>Answer:</b> A HashMap requires hashing the full string and cannot enumerate keys sharing a prefix without scanning all $N$ keys. A Trie resolves `startsWith(prefix)` in $O(L)$ where $L$ is prefix length—independent of dictionary size $N$—and naturally branches on `.` wildcards.
<br>
🔗 <i>Related Lesson:</i> [Tries (Prefix & Bitwise Trees)](02-data-structures/09-trie.md)
</details>

<details>
<summary><b>Q35: How does a Bitwise Trie find the maximum XOR pair in $O(N \cdot B)$ time ($B = 31$)?</b></summary>
<br>
<b>Answer:</b> Insert numbers as 31-bit paths from MSB to LSB. To maximize `x ^ y`, walk from MSB to LSB greedily choosing the *opposite* bit (`1 - bit`) whenever that child exists, falling back to `bit` otherwise.
<br>
🔗 <i>Related Lesson:</i> [Tries (Prefix & Bitwise Trees)](02-data-structures/09-trie.md)
</details>

<details>
<summary><b>Q36: Why does bottom-up `heapq.heapify(arr)` run in $O(N)$ rather than $O(N \log N)$?</b></summary>
<br>
<b>Answer:</b> Half the nodes are leaves (0 swaps), a quarter sit at height 1 ($\le 1$ swap), and only 1 root sits at height $\log N$. The geometric series $\sum_{h=0}^{\log N} \frac{N}{2^{h+1}} \cdot h$ converges to $O(N)$.
<br>
🔗 <i>Related Lesson:</i> [Heaps & Priority Queues](02-data-structures/10-heap.md)
</details>

<details>
<summary><b>Q37: Which heap polarity finds the Top-$K$ largest elements in a stream of size $N$, and what is its complexity?</b></summary>
<br>
<b>Answer:</b> Use a **min-heap of size $K$** (opposite polarity!): the smallest of the top $K$ sits at `heap[0]`, acting as the gatekeeper. Time is $O(N \log K)$ and space is $O(K)$.
<br>
🔗 <i>Related Lesson:</i> [Heaps & Priority Queues](02-data-structures/10-heap.md)
</details>

<details>
<summary><b>Q38: How does the Two-Heaps pattern maintain a streaming median in $O(\log N)$ per insert and $O(1)$ peek?</b></summary>
<br>
<b>Answer:</b> Store the smaller half in a max-heap (`lo`, negated in Python) and the larger half in a min-heap (`hi`), preserving two invariants: `len(lo) == len(hi)` or `len(lo) == len(hi) + 1`, and `-lo[0] &lt;= hi[0]`.
<br>
🔗 <i>Related Lesson:</i> [Heaps & Priority Queues](02-data-structures/10-heap.md)
</details>

<details>
<summary><b>Q39: When is an Adjacency Matrix preferred over an Adjacency List?</b></summary>
<br>
<b>Answer:</b> Adjacency Lists use $O(V + E)$ space and dominate sparse graphs. Reserve an $O(V^2)$ Adjacency Matrix for dense graphs ($E \approx V^2$, $V \le 1000$) needing $O(1)$ edge-existence queries or Floyd-Warshall APSP.
<br>
🔗 <i>Related Lesson:</i> [Graphs — Representations & Core Traversals](02-data-structures/11-graphs.md)
</details>

<details>
<summary><b>Q40: How does 3-color DFS (`0=unvisited, 1=visiting, 2=visited`) detect cycles in a directed graph?</b></summary>
<br>
<b>Answer:</b> Hitting a neighbor in state `1` (`visiting`, currently on the active recursion stack) proves a back-edge and therefore a cycle; hitting a state `2` neighbor is merely a harmless cross/forward edge in a DAG.
<br>
🔗 <i>Related Lesson:</i> [Graphs — Representations & Core Traversals](02-data-structures/11-graphs.md)
</details>

<details>
<summary><b>Q41: How do you check whether an undirected graph is bipartite in $O(V + E)$?</b></summary>
<br>
<b>Answer:</b> 2-color the graph via BFS or DFS (remembering to iterate over all components): assign `color[v] = 1 - color[u]` on unvisited neighbors, and return `False` immediately if any edge connects two nodes of the same color (odd-length cycle).
<br>
🔗 <i>Related Lesson:</i> [Graphs — Representations & Core Traversals](02-data-structures/11-graphs.md)
</details>

<details>
<summary><b>Q42: In K-Way Merge using a min-heap, how do you keep heap size bounded at $K$ instead of $N$?</b></summary>
<br>
<b>Answer:</b> Push only the head element of each of the $K$ sorted lists initially: `(val, list_idx, elem_idx)`. Each time you pop the minimum, push only the next element from that *same* `list_idx`, yielding $O(N \log K)$ time and $O(K)$ space.
<br>
🔗 <i>Related Lesson:</i> [Heaps & Priority Queues](02-data-structures/10-heap.md)
</details>

<details>
<summary><b>Q43: Why must Trie nodes mark `is_end = True` instead of checking `len(node.children) == 0`?</b></summary>
<br>
<b>Answer:</b> One word can be a strict prefix of another (e.g., `"app"` inside `"apple"`). `"app"` has a non-empty `'p'` child, so only `is_end` distinguishes a complete word from an intermediate prefix.
<br>
🔗 <i>Related Lesson:</i> [Tries (Prefix & Bitwise Trees)](02-data-structures/09-trie.md)
</details>

<details>
<summary><b>Q44: When modeling a state-space problem (e.g., Word Ladder or Shortest Path with Keys) as a graph, what should one edge represent?</b></summary>
<br>
<b>Answer:</b> Design nodes as full states `(pos, key_mask)` (or `(row, col, eliminations_left)`) so that every legal transition corresponds to one unweighted edge of unit cost, letting plain BFS guarantee the minimum steps.
<br>
🔗 <i>Related Lesson:</i> [Graphs — Representations & Core Traversals](02-data-structures/11-graphs.md)
</details>

---

## Domain 5: Sorting, Two Pointers, Sliding Window & Binary Search

<details>
<summary><b>Q45: Why is the comparison-sorting lower bound $\Omega(N \log N)$, and which two techniques break it?</b></summary>
<br>
<b>Answer:</b> Any comparison sort induces a binary decision tree with at least $N!$ leaves, requiring height $\ge \log_2(N!) = \Omega(N \log N)$. You beat it only by exploiting key structure (**Counting / Radix Sort** in $O(N + K)$) or answering partial rank queries (**QuickSelect** in $O(N)$ expected).
<br>
🔗 <i>Related Lesson:</i> [Sorting & QuickSelect](03-algorithms/01-sorting.md)
</details>

<details>
<summary><b>Q46: Why must Counting Sort iterate backward (`N-1` down to `0`) when building the output array?</b></summary>
<br>
<b>Answer:</b> Iterating backward preserves **stability** (relative order of equal keys), which is mandatory when Counting Sort serves as the inner pass of multi-digit Radix Sort.
<br>
🔗 <i>Related Lesson:</i> [Sorting & QuickSelect](03-algorithms/01-sorting.md)
</details>

<details>
<summary><b>Q47: Why does `QuickSelect` take $O(N)$ expected time instead of $O(N \log N)$, and what avoids $O(N^2)$ worst case?</b></summary>
<br>
<b>Answer:</b> Unlike QuickSort, QuickSelect recurses into only *one* side of the partition, giving $N + N/2 + N/4 + \dots = 2N = O(N)$. Always randomize the pivot and use 3-way partitioning when duplicates are heavy.
<br>
🔗 <i>Related Lesson:</i> [Sorting & QuickSelect](03-algorithms/01-sorting.md)
</details>

<details>
<summary><b>Q48: In converging Two Pointers (e.g., Container With Most Water), why is it safe to discard the shorter wall?</b></summary>
<br>
<b>Answer:</b> Area is `min(h[lo], h[hi]) * (hi - lo)`. Moving the *taller* wall inward strictly reduces width without ever increasing `min` height above the shorter wall, so every pair involving the shorter wall and an inner index is strictly dominated.
<br>
🔗 <i>Related Lesson:</i> [Two Pointers](03-algorithms/02-two-pointers.md)
</details>

<details>
<summary><b>Q49: In `3Sum`, why must duplicates be skipped at two separate levels?</b></summary>
<br>
<b>Answer:</b> Skip duplicate anchor values (`i &gt; 0 and nums[i] == nums[i-1]`) so you don't repeat the same target, AND skip duplicate `lo` / `hi` values *after* recording a valid triplet so identical pairs aren't emitted twice.
<br>
🔗 <i>Related Lesson:</i> [Two Pointers](03-algorithms/02-two-pointers.md)
</details>

<details>
<summary><b>Q50: In Sliding Window, when do you use `while invalid:` vs. `if invalid:` to advance `left`?</b></summary>
<br>
<b>Answer:</b> Use `while invalid:` whenever shrinking is required to restore validity (e.g., finding shortest subarray or valid substring); use `if invalid:` (monotonically non-shrinking window) when only the *maximum* valid length seen so far matters (e.g., Longest Repeating Character Replacement).
<br>
🔗 <i>Related Lesson:</i> [Sliding Window](03-algorithms/03-sliding-window.md)
</details>

<details>
<summary><b>Q51: How does the `atMost(K) - atMost(K - 1)` trick solve "exactly K distinct" subarrays in $O(N)$?</b></summary>
<br>
<b>Answer:</b> "Exactly $K$" is not monotone (expanding can break it, shrinking can fix or break it), but "at most $K$" *is* monotone: every prefix/suffix of a valid window is also valid, adding `right - left + 1` subarrays per step.
<br>
🔗 <i>Related Lesson:</i> [Sliding Window](03-algorithms/03-sliding-window.md)
</details>

<details>
<summary><b>Q52: When using `while lo &lt; hi:` in Binary Search, why does `lo = mid` with `mid = (lo + hi) // 2` infinite-loop, and how do you fix it?</b></summary>
<br>
<b>Answer:</b> When `hi == lo + 1`, `(lo + hi) // 2 == lo`, so `lo = mid` leaves `[lo, hi]` unchanged forever. Whenever setting `lo = mid`, always use upper-mid `mid = (lo + hi + 1) // 2` (or store `ans = mid` and advance `lo = mid + 1`).
<br>
🔗 <i>Related Lesson:</i> [Binary Search & Search on Answer](03-algorithms/04-binary-search.md)
</details>

<details>
<summary><b>Q53: How do you search a rotated sorted array with unique elements in $O(\log N)$?</b></summary>
<br>
<b>Answer:</b> At every `mid`, at least one half (`[lo..mid]` or `[mid..hi]`) is guaranteed sorted (`nums[lo] &lt;= nums[mid]` or `nums[mid] &lt;= nums[hi]`). Check whether `target` lies inside the sorted half's closed range; if not, discard that half.
<br>
🔗 <i>Related Lesson:</i> [Binary Search & Search on Answer](03-algorithms/04-binary-search.md)
</details>

<details>
<summary><b>Q54: What happens to Rotated Sorted Array search when duplicate elements exist?</b></summary>
<br>
<b>Answer:</b> If `nums[lo] == nums[mid] == nums[hi]`, you cannot tell which half holds the pivot, so shrink `lo += 1; hi -= 1`. Worst-case complexity degrades from $O(\log N)$ to $O(N)$.
<br>
🔗 <i>Related Lesson:</i> [Binary Search & Search on Answer](03-algorithms/04-binary-search.md)
</details>

<details>
<summary><b>Q55: What are the three ingredients of Binary Search on Answer (e.g., Koko Eating Bananas / Ship Capacity)?</b></summary>
<br>
<b>Answer:</b> (1) Tight feasibility bounds `[lo, hi]` (`max(weights)` to `sum(weights)`), (2) a monotonic predicate `can(mid)` that flips `False -&gt; True` (or `True -&gt; False`), and (3) a greedy $O(N)$ verification scan inside `can(mid)` for $O(N \log(\text{range}))$ total time.
<br>
🔗 <i>Related Lesson:</i> [Binary Search & Search on Answer](03-algorithms/04-binary-search.md)
</details>

<details>
<summary><b>Q56: In Find Peak Element, why is moving toward the higher neighbor (`nums[mid] &lt; nums[mid + 1] =&gt; lo = mid + 1`) guaranteed to find a peak?</b></summary>
<br>
<b>Answer:</b> Since out-of-bounds sentinels are $-\infty$, stepping onto a rising slope guarantees either you keep rising until hitting a drop or hit the right boundary—either way a local peak must exist in `[mid + 1, hi]`.
<br>
🔗 <i>Related Lesson:</i> [Binary Search & Search on Answer](03-algorithms/04-binary-search.md)
</details>

<details>
<summary><b>Q57: What is Timsort's complexity profile and why does Python use it?</b></summary>
<br>
<b>Answer:</b> Timsort is a hybrid Merge + Insertion Sort that detects existing ascending/descending runs. Worst-case is $O(N \log N)$ time and $O(N)$ space, while already/nearly sorted arrays drop to $O(N)$ time, and it is strictly **stable**.
<br>
🔗 <i>Related Lesson:</i> [Sorting & QuickSelect](03-algorithms/01-sorting.md)
</details>

<details>
<summary><b>Q58: How do `bisect_left(a, x)` and `bisect_right(a, x)` differ when `x` appears multiple times in `a`?</b></summary>
<br>
<b>Answer:</b> `bisect_left` returns the first index where `a[i] &gt;= x` (leftmost insertion point before duplicates); `bisect_right` returns the first index where `a[i] &gt; x` (rightmost insertion point after duplicates). Their difference `bisect_right - bisect_left` equals the frequency of `x`.
<br>
🔗 <i>Related Lesson:</i> [Binary Search & Search on Answer](03-algorithms/04-binary-search.md)
</details>

---

## Domain 6: Recursion, Backtracking & Dynamic Programming

<details>
<summary><b>Q59: Why is slicing `nums[1:]` inside a recursive function a hidden complexity trap?</b></summary>
<br>
<b>Answer:</b> `nums[1:]` allocates and copies $O(N)$ elements at each recursion frame, turning an $O(N)$ linear traversal into $O(N^2)$ time and space. Pass integer indices `(i, j)` instead.
<br>
🔗 <i>Related Lesson:</i> [Recursion & Call-Stack Contracts](03-algorithms/05-recursion.md)
</details>

<details>
<summary><b>Q60: What does the Master Theorem give for $T(n) = 2T(n/2) + O(n)$ vs. $T(n) = 2T(n/2) + O(1)$?</b></summary>
<br>
<b>Answer:</b> Here $\log_b a = \log_2 2 = 1$: when work per level is $O(n^1)$ (Merge Sort), balanced levels yield $O(n \log n)$; when work is $O(1)$ (full binary tree traversal), leaf work dominates at $O(n^1) = O(n)$.
<br>
🔗 <i>Related Lesson:</i> [Recursion & Call-Stack Contracts](03-algorithms/05-recursion.md)
</details>

<details>
<summary><b>Q61: What are the three steps of Backtracking, and why must you snapshot `path[:]` at goals?</b></summary>
<br>
<b>Answer:</b> **Choose $\to$ Explore $\to$ Unchoose** (inverting every state mutation upon return). `path` is mutated in place across branches, so appending `path` directly without copying (`path[:]`) leaves your result list full of empty/final references.
<br>
🔗 <i>Related Lesson:</i> [Backtracking & Search Pruning](03-algorithms/06-backtracking.md)
</details>

<details>
<summary><b>Q62: How do duplicate-skipping guards differ between Combination/Subsets (`start`-based) and Permutations (`used[]`-based)?</b></summary>
<br>
<b>Answer:</b> Sort `nums` first in both. For `start`-based combinations, skip `if i &gt; start and nums[i] == nums[i-1]: continue`. For `used[]`-based permutations, skip `if i &gt; 0 and nums[i] == nums[i-1] and not used[i-1]: continue` (forces identical elements to be chosen left-to-right).
<br>
🔗 <i>Related Lesson:</i> [Backtracking & Search Pruning](03-algorithms/06-backtracking.md)
</details>

<details>
<summary><b>Q63: In N-Queens, how do you check diagonal and anti-diagonal conflicts in $O(1)$?</b></summary>
<br>
<b>Answer:</b> Every cell on the same main diagonal shares `row - col`, and every cell on the same anti-diagonal shares `row + col`. Track `cols`, `diag1`, and `diag2` in three sets (or bitmasks).
<br>
🔗 <i>Related Lesson:</i> [Backtracking & Search Pruning](03-algorithms/06-backtracking.md)
</details>

<details>
<summary><b>Q64: How do you convert a pure top-down memoized recursion into a bottom-up DP table systematically?</b></summary>
<br>
<b>Answer:</b> (1) Keep the exact same state dimensions and recurrence; (2) initialize the base-case boundary cells; (3) choose loop directions so every RHS dependency (`i + 1`, `j - 1`, `w - weight`) is computed *before* the LHS state `dp[i][j]`.
<br>
🔗 <i>Related Lesson:</i> [Recursion to DP — Memoization & Tabulation](03-algorithms/07-recursion-to-dp.md)
</details>

<details>
<summary><b>Q65: What two questions unlock DP state design when your initial recurrence feels incomplete?</b></summary>
<br>
<b>Answer:</b> Ask: (1) *"What information leaks from the past that future choices depend on?"* (add that dimension, e.g., `holding_stock` or `prev_color`); or (2) *"What if I choose the last action instead of the first?"*
<br>
🔗 <i>Related Lesson:</i> [Recursion to DP — Memoization & Tabulation](03-algorithms/07-recursion-to-dp.md)
</details>

<details>
<summary><b>Q66: Why does 1D space-optimized 0/1 Knapsack loop capacity backward (`W` down to `w`) while Unbounded Knapsack loops forward (`w` up to `W`)?</b></summary>
<br>
<b>Answer:</b> Looping backward ensures `dp[c - w]` still holds the **previous item's** row (each item used $\le 1$ time). Looping forward lets `dp[c - w]` reflect the **current item** already added (each item reusable unlimited times).
<br>
🔗 <i>Related Lesson:</i> [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)
</details>

<details>
<summary><b>Q67: In Coin Change II vs. Combination Sum IV, how does loop nesting toggle between Combinations and Permutations?</b></summary>
<br>
<b>Answer:</b> `for coin in coins: for amt in range(coin, target+1)` enforces coin order and counts **combinations** (`[1,2]` once). `for amt in range(1, target+1): for coin in coins` allows any coin at any step and counts **permutations** (`[1,2]` and `[2,1]`).
<br>
🔗 <i>Related Lesson:</i> [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)
</details>

<details>
<summary><b>Q68: How does the Patience Sorting + `bisect_left` algorithm compute Longest Increasing Subsequence (LIS) in $O(N \log N)$?</b></summary>
<br>
<b>Answer:</b> Maintain `tails[k]` = smallest possible tail value of any increasing subsequence of length `k + 1`. For each `x`, replace `tails[bisect_left(tails, x)] = x` (or `bisect_right` for non-decreasing). Note: `tails` gives the exact length, not the actual subsequence!
<br>
🔗 <i>Related Lesson:</i> [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)
</details>

<details>
<summary><b>Q69: Why must Interval DP (e.g., Burst Balloons, Matrix Chain) iterate by subarray length $L = 2 \dots N$ instead of row-major `(i, j)`?</b></summary>
<br>
<b>Answer:</b> Computing `dp[i][j]` depends on shorter intervals `dp[i][k]` and `dp[k][j]`. Iterating outer length `L` from `2` to `N` guarantees both sub-intervals are already finalized before `[i, j]` is evaluated.
<br>
🔗 <i>Related Lesson:</i> [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)
</details>

<details>
<summary><b>Q70: In Edit Distance (`dp[i][j]`), what do the three transitions represent when `a[i-1] != b[j-1]`?</b></summary>
<br>
<b>Answer:</b> `1 + min(dp[i-1][j] (delete from a), dp[i][j-1] (insert into a), dp[i-1][j-1] (replace))`. When `a[i-1] == b[j-1]`, copy `dp[i-1][j-1]` with zero cost.
<br>
🔗 <i>Related Lesson:</i> [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)
</details>

<details>
<summary><b>Q71: How do you compress a 2D Grid DP `dp[r][c]` to $O(\min(R, C))$ space?</b></summary>
<br>
<b>Answer:</b> Whenever `dp[r][c]` depends only on row `r - 1` (and `c - 1` in the current row), keep a single 1D `row` array and iterate along the shorter dimension. Watch diagonal dependencies like `dp[r-1][c-1]` by saving `prev_diag` before overwriting `dp[c]`.
<br>
🔗 <i>Related Lesson:</i> [Dynamic Programming — Patterns & State Design](03-algorithms/08-dynamic-programming.md)
</details>

<details>
<summary><b>Q72: Why do top-down memoization and bottom-up tabulation occasionally differ in practical runtime?</b></summary>
<br>
<b>Answer:</b> Top-down visits only *reachable* states (faster on sparse state graphs) and is trivial to derive, while bottom-up avoids recursion overhead, avoids Python's 1000-frame limit, and enables $O(1)$-row space compression.
<br>
🔗 <i>Related Lesson:</i> [Recursion to DP — Memoization & Tabulation](03-algorithms/07-recursion-to-dp.md)
</details>

---

## Domain 7: Greedy, Union-Find & Graph Algorithms

<details>
<summary><b>Q73: Why do you sort by earliest `end` time for non-overlapping intervals, but by `start` time for merging intervals?</b></summary>
<br>
<b>Answer:</b> Picking the earliest `end` maximizes remaining timeline for future intervals (exchange argument). Merging intervals checks overlap against the previous interval's running `end`, which requires contiguous `start` ordering.
<br>
🔗 <i>Related Lesson:</i> [Greedy Algorithms, Intervals & Sweep Line](03-algorithms/09-greedy.md)
</details>

<details>
<summary><b>Q74: How does the Sweep Line (or Min-Heap) pattern find Minimum Meeting Rooms in $O(N \log N)$?</b></summary>
<br>
<b>Answer:</b> Either split into sorted `(time, +1/-1)` boundary events (processing `-1` ends *before* `+1` starts at equal timestamps for half-open intervals `[s, e)`) and track max active count, OR sort by `start` and track active end times in a min-heap.
<br>
🔗 <i>Related Lesson:</i> [Greedy Algorithms, Intervals & Sweep Line](03-algorithms/09-greedy.md)
</details>

<details>
<summary><b>Q75: What is the "Dynamic Greedy = Sort + Heap" pattern (e.g., IPO / Course Schedule III)?</b></summary>
<br>
<b>Answer:</b> When candidates unlock monotonically as time/capital grows, sort candidates by unlock threshold, push all newly unlocked options into a max-heap, and greedily pop the best reward (or swap out the worst committed choice).
<br>
🔗 <i>Related Lesson:</i> [Greedy Algorithms, Intervals & Sweep Line](03-algorithms/09-greedy.md)
</details>

<details>
<summary><b>Q76: Why does Disjoint Set Union (DSU) require BOTH Path Compression and Union by Rank/Size?</b></summary>
<br>
<b>Answer:</b> Either optimization alone still permits $\Theta(\log N)$ amortized trees on adversarial chains; combining both drops amortized operation cost to $O(\alpha(N)) \le 4$ for all practical $N$.
<br>
🔗 <i>Related Lesson:</i> [Union-Find (Disjoint Set Union)](03-algorithms/10-union-find.md)
</details>

<details>
<summary><b>Q77: When is DSU the WRONG tool, and how do you handle offline edge deletions with DSU?</b></summary>
<br>
<b>Answer:</b> DSU only tracks **undirected** equivalence classes—never use it for directed reachability or shortest paths. To handle offline deletions, reverse the query timeline and turn deletions into chronological unions (e.g., bricks falling).
<br>
🔗 <i>Related Lesson:</i> [Union-Find (Disjoint Set Union)](03-algorithms/10-union-find.md)
</details>

<details>
<summary><b>Q78: Why does Dijkstra's algorithm fail silently on negative edge weights, and how does 0-1 BFS beat Dijkstra on `{0, 1}` weights?</b></summary>
<br>
<b>Answer:</b> Dijkstra assumes popping the minimum distance finalizes a node permanently; a later negative edge can lower an already-popped distance. On `{0, 1}` weights, 0-1 BFS pushes `0`-edges to the *front* (`appendleft`) and `1`-edges to the *back* (`append`) of a `deque` in $O(V + E)$ without heap overhead.
<br>
🔗 <i>Related Lesson:</i> [Graph Algorithms](03-algorithms/11-graph-algorithms.md)
</details>

<details>
<summary><b>Q79: In Bellman-Ford for "Cheapest Flights Within K Stops", why must you snapshot `prev = dist[:]` each iteration?</b></summary>
<br>
<b>Answer:</b> Updating `dist` in place allows a path discovered earlier in the same wave to chain through subsequent edges in the same pass, exceeding the `k + 1` edge limit. Relaxing from `prev` enforces exact hop isolation per wave.
<br>
🔗 <i>Related Lesson:</i> [Graph Algorithms](03-algorithms/11-graph-algorithms.md)
</details>

<details>
<summary><b>Q80: In Floyd-Warshall, why MUST the intermediate vertex loop `k` be the outermost loop?</b></summary>
<br>
<b>Answer:</b> `dp[i][j]` after phase `k` represents shortest paths using intermediate vertices strictly from `{0..k}`. Putting `i` or `j` outside `k` reuses uncomputed higher-index paths and breaks the DP invariant.
<br>
🔗 <i>Related Lesson:</i> [Graph Algorithms](03-algorithms/11-graph-algorithms.md)
</details>

---

## Domain 8: String Algorithms, Bits, Math & Range Queries

<details>
<summary><b>Q81: What does `lps[i]` represent in KMP, and how does it guarantee $O(N + M)$ worst-case matching?</b></summary>
<br>
<b>Answer:</b> `lps[i]` is the length of the longest proper prefix of `pattern[:i+1]` that is also a suffix. On a mismatch at `j`, falling back `j = lps[j - 1]` reuses already-matched characters so the text pointer `i` never moves backward.
<br>
🔗 <i>Related Lesson:</i> [String Matching & Rolling Hash](03-algorithms/12-string-algorithms.md)
</details>

<details>
<summary><b>Q82: Why pair Rabin-Karp with Binary Search on Length to find the Longest Duplicate Substring?</b></summary>
<br>
<b>Answer:</b> KMP needs a known pattern upfront, whereas Rabin-Karp computes $O(1)$-update polynomial rolling hashes of length `L` in $O(N)$ per probe. Binary searching `L` yields $O(N \log N)$ total time (use double-mod hashing to prevent birthday-paradox collisions).
<br>
🔗 <i>Related Lesson:</i> [String Matching & Rolling Hash](03-algorithms/12-string-algorithms.md)
</details>

<details>
<summary><b>Q83: Distinguish the two classic bit identities `n &amp; (n - 1)` and `n &amp; -n` (plus `Single Number III`).</b></summary>
<br>
<b>Answer:</b> `n &amp; (n - 1)` **clears** the lowest set bit (Brian Kernighan popcount & power-of-2 check `n &gt; 0 and (n &amp; (n - 1)) == 0`). `n &amp; -n` **isolates** the lowest set bit—used by Fenwick Trees and to partition `xor_all` in Single Number III into two groups.
<br>
🔗 <i>Related Lesson:</i> [Bit Manipulation](03-algorithms/13-bit-manipulation.md)
</details>

<details>
<summary><b>Q84: How do you compute modular division $(a / b) \bmod p$ when $p$ is prime, and how do you compute $\binom{n}{k} \bmod p$ in $O(1)$ per query?</b></summary>
<br>
<b>Answer:</b> By Fermat's Little Theorem, $b^{-1} \equiv b^{p-2} \pmod p$, computed in $O(\log p)$ via `pow(b, p - 2, p)`. For combinations, precompute `fact[0..N]` forward and `inv_fact[N]` via one `pow`, then walk backward: `inv_fact[i-1] = inv_fact[i] * i % p`.
<br>
🔗 <i>Related Lesson:</i> [Math & Number Theory](03-algorithms/14-math-and-number-theory.md)
</details>

<details>
<summary><b>Q85: What are the three non-negotiables when implementing a Fenwick Tree (Binary Indexed Tree)?</b></summary>
<br>
<b>Answer:</b> (1) Strictly **1-index** (`0 &amp; -0 == 0` loops forever); (2) pass **deltas** (`new_val - nums[i]`), not replacement values; (3) apply **coordinate compression** when values/indices span $10^9$.
<br>
🔗 <i>Related Lesson:</i> [Range Queries](03-algorithms/15-range-queries.md)
</details>

<details>
<summary><b>Q86: When must you choose a Segment Tree over a Fenwick Tree?</b></summary>
<br>
<b>Answer:</b> Fenwick Trees require an *invertible* operator (`+`, `^`) for `query(r) - query(l-1)`. Choose a Segment Tree for non-invertible range queries (`min`, `max`, `gcd`) or $O(\log N)$ lazy range updates.
<br>
🔗 <i>Related Lesson:</i> [Range Queries](03-algorithms/15-range-queries.md)
</details>

---

## Domain 9: Review, Interview Judgment & Behavioral

<details>
<summary><b>Q87: What should you do in the first 3 minutes of a coding round BEFORE proposing any data structure?</b></summary>
<br>
<b>Answer:</b> Clarify input bounds $N$, value constraints (negatives, zeros, duplicates, ASCII vs. Unicode), graph properties (directed, weighted, cycles, disconnected), and whether in-place mutation is allowed—then map $N$ to your complexity budget.
<br>
🔗 <i>Related Lesson:</i> [Pattern Recognition Master Sheet](05-review/01-pattern-sheet.md)
</details>

<details>
<summary><b>Q88: How do Graded Pattern Ladders accelerate prep compared to solving random LeetCode problems?</b></summary>
<br>
<b>Answer:</b> Ladders sequence Easy $\to$ Medium $\to$ Hard variations of the *exact same invariant* (e.g., Binary Search exact $\to$ rotated $\to$ Search on Answer $\to$ Median of Two Sorted Arrays), exposing the exact boundary where each variant shifts.
<br>
🔗 <i>Related Lesson:</i> [Graded Pattern Ladders](05-review/02-ladders.md)
</details>

<details>
<summary><b>Q89: At Senior / L4+ levels, what are the top three follow-up pivots interviewers throw after your initial $O(N)$ solution works?</b></summary>
<br>
<b>Answer:</b> (1) **Streaming / Infinite input** ($O(1)$ or bounded $O(K)$ memory, lazy deletion, reservoir sampling), (2) **Dynamic updates** (turn static prefix/sort into Fenwick/Segment Tree or Balanced BST), and (3) **Multi-machine / Sharded scale** (map-reduce mergeable summaries, Top-$K$ per shard).
<br>
🔗 <i>Related Lesson:</i> [Interview Judgment & Senior Follow-Up Chains](05-review/03-interview-judgment.md)
</details>

<details>
<summary><b>Q90: How should you structure behavioral answers for Google (Googliness) and Amazon (Leadership Principles) so they land with strong-hire signal?</b></summary>
<br>
<b>Answer:</b> Use tight **STAR + Metrics + Tradeoff/Reflection**: state the ambiguous/high-stakes Situation & Task in 20 seconds, focus 60% on *your* concrete Actions ("I" not "we", alternatives rejected, technical tradeoffs), and close with quantified Results plus what you'd change today.
<br>
🔗 <i>Related Lesson:</i> [Behavioral, Googliness & Amazon Leadership Principles](06-behavioral/BEHAVIORAL_GOOGLINESS.md)
</details>
