---
module: "01 — First-Principles Foundations"
topic: "How to Think — Pattern Intuition from First Principles"
subtopic: "Four optimization levers, 10-step solve loop, 7 unsticking moves, pattern derivations, hard-problem seams, and escalation grammar"
prerequisites: ["../00-start-here/01-roadmap.md", "02-complexity-and-python.md"]
difficulty: "intermediate"
tags: ["patterns", "intuition", "first-principles", "four-levers", "solve-loop", "l3", "l4"]
status: "unread"
---
# How to Think — Building Pattern Intuition from First Principles

```mermaid
flowchart LR
    R["1. Restate + Constraints"] --> BF["2. Brute Force (Baseline)"]
    BF --> W["3. Name the Waste"]
    W --> L["4. Pull One of 4 Levers"]
    L --> INV["5. State Loop Invariant"]
    INV --> CODE["6. Code + Dry Run + Big-O"]
```

## 1. The Problem & Intuition

Every other note in a DSA handbook tells you *what* each pattern looks like. That creates a fragile illusion of readiness: when a problem resembles a template you solved last week, you breeze through; when the prompt changes one constraint—allowing negative numbers, disguising nodes as bus routes, or asking for online updates—recall freezes.

The cure is to treat patterns not as 200 independent tricks to memorize, but as **plugins running on one fixed operating system**. Every optimization you will ever discover in a coding interview is driven by removing **waste** from a brute-force baseline. Once you name the exact waste in the naive solution, the right data structure or algorithm follows mechanically.

### There Are Only Four Ways an Algorithm Gets Faster

When your brute force fails the constraint budget, ask these four questions in order:

| # | Lever | The Question You Ask | Patterns It Spawns |
|---|---|---|---|
| 1 | **Remember instead of recompute** | *"Am I calculating the same value or lookup twice?"* | Hashing, prefix sums, memoization / DP |
| 2 | **Exploit order** | *"If the data were sorted or processed in a specific direction, what becomes trivial?"* | Sorting, binary search, two pointers, greedy, sweep line, topological sort |
| 3 | **Discard provably useless work** | *"Can I prove a candidate or range can never be optimal?"* | Two pointers, sliding window, monotonic stack/deque, greedy exchange, pruning |
| 4 | **Pick a structure whose cheap op is your hot op** | *"Which operation executes millions of times, and what makes that op $O(1)$ or $O(\log N)$?"* | Heap, hash map, trie, Union-Find, deque, composed data structures |

Notice how naming the waste immediately identifies the lever: re-scanning an array for a partner element is lookup waste (Lever 1 $\to$ hash map); recomputing overlapping subarrays is range waste plus dominated starts (Levers 1 + 3 $\to$ sliding window); re-scanning right for the next taller bar is dominated-element waste (Lever 3 $\to$ monotonic stack); re-solving identical recursive calls is overlapping-subproblem waste (Lever 1 $\to$ DP).

### The 10-Step Solve Loop (Run This Every Single Time)

| Step | Action | Why It Matters |
|---|---|---|
| **1. Restate** | Repeat the problem in your own words; ask 2–3 constraint questions (empty input? duplicates? negatives? sorted?) | Prevents coding the wrong specification |
| **2. Constraints $\to$ Budget** | Read $n$ and map it to target Big-O via [Complexity Budgets](02-complexity-and-python.md) | Eliminates impossible complexity classes immediately |
| **3. Examples** | Work one small example slowly by hand and watch how your eyes find the answer | Your manual procedure usually reveals the algorithm |
| **4. Brute Force** | State the naive approach and its complexity out loud | Establishes a working anchor and exposes the waste |
| **5. Name the Waste** | Pinpoint *what* the brute force recomputes, re-scans, or re-checks | Directly names the lever and pattern |
| **6. Pull a Lever** | Apply one of the four levers to eliminate the named waste | Transitions cleanly from naive to optimal |
| **7. Invariant** | State one sentence that stays true before and after every step before writing code | Makes loops bug-free by construction |
| **8. Code** | Write the cleanest minimal version; extract helper functions for blocks $\ge 5$ lines | Signals engineering clarity |
| **9. Dry Run** | Trace your example plus one edge case through the actual code in a variable table | Catches off-by-one and state bugs before the interviewer does |
| **10. Complexity** | State time and space complexity unprompted (including recursion stack) | Closes the loop like a senior engineer |

### When You Are Truly Stuck — The Seven Moves

If Step 5 stalls, run these seven diagnostic moves sequentially (under one minute each):

1. **Solve it by hand on a 10-element case.** Introspect *how* your eyes found the answer—did they sort mentally, track a running best, or jump to extremes?
2. **Sort it and look again.** Half of array problems simplify once order is imposed; if original indices matter, sort `(value, index)` pairs.
3. **Ask *"What would I precompute?"*** If you could build one $O(N)$ lookup table before answering queries, would prefix sums, a frequency map, or next-smaller indices make every query $O(1)$?
4. **Reverse the direction.** Walk right-to-left, leaves-to-root, ocean-to-land (*Pacific Atlantic*), or replay deletions backward as additions so Union-Find only merges.
5. **Reframe as an implicit graph.** Whenever a prompt describes states and valid moves (*Word Ladder*, *(position, fuel)*), model states as nodes and transitions as edges.
6. **Fix one variable and solve for the rest.** Asking *"For each right endpoint, what is the optimal left?"* turns a 2D search into $N$ 1D queries (sliding window and contribution counting).
7. **Binary search the answer.** When computing the optimum directly looks hard, check whether *verifying* a proposed value $x$ is monotonic and $O(N)$.

If all seven stall, drop one constraint (shrink to 1D, assume distinct values), solve the simpler version, and watch what breaks when you restore the constraint—that breakage reveals the missing state dimension.

---

## 2. First-Principles Mechanics & Pattern Derivations

Every core DSA pattern can be derived live from its **core question**, **waste removed**, **invariant**, and **failure boundary**.

### Hashing & Canonical Keys — Buy $O(1)$ Answers to "Have I Seen It?"

- **Core question:** Does $X$ exist, how many times has it appeared, or where was it last seen?
- **Derivation:** In *Two Sum*, the $O(N^2)$ inner loop searches for a **computable partner** (`target - x`). Replace the scan with a hash map populated as you sweep: check whether `target - x` is already recorded, then insert `x`.
- **Canonical keys:** Hashing groups equivalent objects by mapping them to an identical key—sorted string or 26-count tuple for anagrams, reduced integer fraction `(dy // g, dx // g)` (never floats) for collinear slopes, or tuple of adjacent character differences for shifted strings.
- **Prefix + Hash:** When sliding windows fail (e.g., subarray sum $= k$ with negative numbers), express a range sum as `prefix[j] - prefix[i - 1] = k`, then ask *"how many earlier prefixes equal `current_prefix - k`?"* Seed `{0: 1}` for empty prefixes.
- **Breaks when:** You need range/inequality queries (*"nearest value $\le x$"*)—hash tables have no order; switch to sorting, binary search, or a balanced BST.

### Two Pointers — Discard Candidates with a One-Line Proof

- **Core question:** Which pairs can I *prove* useless without inspecting them?
- **Derivation:** On a sorted array with pointers `l` and `r`, if `a[l] + a[r] < target`, every partner to the left of `r` yields an even smaller sum, so **all remaining pairs with `l` are dead** and `l += 1` is provably safe. This same discard proof drives *Container With Most Water* (always move the shorter wall because keeping it caps all narrower widths) and *3Sum* (fix one element, run two pointers on the suffix).
- **Three shapes:** (1) Opposite ends converging; (2) Same-direction reader/writer where everything left of `write` is final; (3) Two-sequence merge walk advancing the smaller head.
- **Breaks when:** Neither pointer move yields a provable discard, or sorting destroys required indices (sort `(val, idx)` or use hashing).

### Sliding Window — Two Pointers Where the Answer Is a Range

- **Core question:** What is the longest, shortest, or count of **contiguous** subarrays satisfying a condition?
- **Derivation:** Adjacent windows share $N - 1$ elements (update stats incrementally in $O(1)$), and when validity is **monotonic** (growing only breaks validity; shrinking only restores it), `left` never moves backward, keeping total pointer moves at $\le 2N$ for $O(N)$ amortized time.
- **Two power moves:** Convert *"exactly $k$"* into `atMost(k) - atMost(k - 1)`; maintain sliding-window max/min with a **monotonic deque** that evicts older, smaller elements from the back because they are dominated for every future window.
- **Breaks when:** Negative numbers break monotonicity of sum—use prefix sums + hash map (exact $k$) or prefix sums + monotonic deque (shortest sum $\ge k$).

### Prefix Sums & Difference Arrays — Answer Ranges by Subtracting

- **Core question:** How do we answer many static range sums, or apply many range updates before one read?
- **Derivation:** Precompute `P[i] = sum(a[0..i-1])` so any range `[l, r]` is `P[r + 1] - P[l]` in $O(1)$. Its dual, the **difference array**, turns each range add `[l, r] += v` into two $O(1)$ boundary edits (`diff[l] += v; diff[r + 1] -= v`), recovering final values in one prefix scan (*Car Pooling*, *Meeting Rooms II*).
- **Disguises:** *"Equal 0s and 1s"* (map `0 -> -1`, look for repeated prefix sums), 2D submatrix inclusion-exclusion, and *"product except self"* (prefix product $\times$ suffix product).
- **Breaks when:** Updates and queries interleave heavily (Segment Tree / Fenwick Tree territory—name it conceptually at L3/L4).

### Binary Search — Bisect a Monotone Predicate, Not an Array

- **Core question:** Where does an ordered predicate flip from `False` to `True`?
- **Derivation:** Sorted arrays are merely the special case `a[mid] >= target`. Any domain whose feasibility check `feasible(v)` is `F F F T T T` lets one midpoint probe discard half the search space. In **Binary Search on Answer** (*Koko Eating Bananas*, *Split Array Largest Sum*), you bisect the answer axis and run an $O(N)$ greedy feasibility check—triggered heavily by *"minimize the maximum"* or *"maximize the minimum"*. In **rotated arrays**, compare `a[mid]` to `a[hi]` to identify which half is strictly sorted, then check whether the target falls inside it.
- **Breaks when:** Feasibility flickers non-monotonically, or duplicates satisfy `a[lo] == a[mid] == a[hi]` (forcing $O(N)$ worst-case shrinking).

### Stacks & Monotonic Stacks — Deferred Work, Resolved Most-Recent-First

- **Core question:** Which unresolved items are waiting, and which newcomer resolves them?
- **Derivation:** Plain stacks fit nested scopes (brackets, *Decode String*, calculators): push outer state on enter, pop and combine on exit. In **monotonic stacks** (*Daily Temperatures*, *Largest Rectangle in Histogram*), scanning left-to-right pops every stacked element beaten by newcomer `x`—resolving their answer while discarding elements dominated by `x`. At L4, **contribution counting** (*Sum of Subarray Minimums*) computes `left_span * right_span * a[i]` using strict `<` on one side and `<=` on the other so duplicates are never double-counted.
- **Breaks when:** Resolution order is FIFO (queue) or priority-based (heap).

### Heaps — A Changing Collection Where Only the Extreme Matters

- **Core question:** How do we track the current min or max while elements enter and leave?
- **Derivation:** Full sorting maintains $N - 1$ ranks nobody asked for ($O(N \log N)$ per change); a heap enforces only the root invariant in $O(\log N)$. Keep these three idioms cold:
  - **$K$-gatekeeper:** $K$ largest requires a **min-heap** of size $K$ (the root is the smallest keeper waiting to be evicted).
  - **Two heaps:** Maintain a cut point (median) with a max-heap for the lower half and min-heap for the upper half, balanced within size 1.
  - **Lazy deletion (L4):** Because heaps lack $O(\log N)$ arbitrary deletion, record updates in a truth map and discard stale heap tops on `peek`/`pop`.

### Linked Lists — Pointer Surgery Under an Invariant

- **Core question:** How do we rewire pointers in $O(1)$ extra space without dropping the list?
- **Derivation:** Draw 3 boxes before coding. Always save `nxt = cur.next` before overwriting `cur.next`. Use a **dummy sentinel node** whenever the head could change or be deleted. Use **fast & slow pointers** (speed 2 vs 1 closes any cycle gap by 1 per step) for cycle detection and midpoints, and offset pointers by $k$ for $k$-th from end.

### Trees & Recursion — Trust the Contract, Don't Trace the Calls

- **Core question:** What single contract does a subtree return to its parent?
- **Derivation:** Stop simulating deep call stacks; define the function contract inductively: (1) what does `dfs(node)` return, (2) how do children's returns combine with `node`, and (3) what is the null base case? For **path problems** (*Diameter*, *Max Path Sum*), separate what the **parent needs** (best single downward arm) from what the **global answer needs** (best two-arm arch through `node`). For **BSTs**, exploit sorted inorder traversal or pass `(lo, hi)` bounds top-down. Use **BFS** whenever level/depth order governs the objective.

### Tries — Pay for Each Prefix Once

- **Core question:** How do we share work across thousands of strings sharing prefixes?
- **Derivation:** Merge words into a character tree (`children: dict`, `is_end: bool`) so prefix lookup runs in $O(L)$ independent of dictionary size. In **Word Search II**, carry a single Trie node pointer through one grid DFS so `char not in node.children` prunes every dictionary word at once.

### Graphs — The Skill Is Modeling; the Algorithms Are a Lookup Table

- **Core question:** What are the nodes and edges?
- **Derivation:** Graph problems are rarely hard because of BFS (10 lines); they are hard because the graph is **implicit**. Pick the node representation so that **one edge equals one unit of the quantity you minimize** (in *Bus Routes*, nodes are bus routes rather than stops because the answer counts buses). Then select from the matrix below:

| Objective | Unweighted Edges | Non-Negative Weights | Negative Weights or $\le K$ Stops |
|---|---|---|---|
| **Shortest Path** | **BFS** (mark visited on enqueue) | **Dijkstra** (`if d > dist[u]: continue`) | **Bellman-Ford** ($K + 1$ rounds) |
| **Components / Flood Fill** | DFS or BFS | DFS or BFS | — |
| **Dependency Ordering / Cycle** | **Kahn's Topological Sort** (`processed < n` $\implies$ cycle) | — | — |
| **Dynamic Connectivity** | **Union-Find (DSU)** | — | — |

### Backtracking & Recursion $\to$ DP

- **Backtracking** searches exhaustive trees ($n \le 20$) via `choose -> recurse -> un-choose`, differentiated by choice scope (`start` forward index for subsets/combinations vs `used[]` for permutations) and sibling-duplicate pruning after sorting (`if i > start and a[i] == a[i - 1]: continue`).
- **Dynamic Programming** is the same recursive tree when subproblems **overlap** and only an aggregate value (count, min, max, boolean) is needed. Never jump straight to a 2D table: (1) write the brute-force recurrence by articulating the last/first decision; (2) inspect the argument tuple—that *is* your Markov state (`(i)`, `(i, j)`, `(i, cap)`, `(i, mode)`, or `(l, r)`); (3) memoize; (4) tabulate and compress space only if needed.

### Greedy, Intervals & Design-a-Data-Structure

- **Greedy** is a *claim* requiring an **exchange argument** (*swap greedy's choice into any optimal solution and show it gets no worse*). If you cannot sketch the exchange proof or counterexample-test it in 30 seconds (*coin denominations `{1, 3, 4}` for `6`*), default to DP.
- **Intervals** rest on three primitives: overlap test `startA < endB and startB < endA`; sort by **start** to merge vs sort by **end** to select max non-overlapping; and `(time, +1/-1)` event sweep / difference array for peak concurrency.
- **Design-a-Data-Structure** composes two structures so each covers the other's slow operation (`hash + DLL` for LRU, `array + val->idx map` with swap-with-last for *RandomizedSet*, `truth map + dual heaps` with lazy deletion for *Stock Price Fluctuation*) and enforces strict mutation sync order.

### Hard Problems Are Two Patterns with a Seam (Composition & Escalation)

Genuinely hard problems are almost always two patterns joined at a **seam**—an outer shell and an inner subproblem—while L4/Senior follow-ups apply one of five **escalation transformations** to a Tier 1 base:

| Hard Problem | Outer Pattern | Inner Pattern (Seam) |
|---|---|---|
| **Max Profit in Job Scheduling** | Linear DP sorted by end time | Binary search (`bisect`) for last compatible job |
| **Word Search II** | Grid backtracking | Trie carrying all dictionary prefixes |
| **Word Ladder II** | BFS recording level parents | Backtracking from target to source |
| **Sliding Window Median** | Fixed sliding window | Two heaps + lazy deletion |
| **Minimum Days for $m$ Bouquets** | Binary search on answer | Linear greedy feasibility pass |

| Follow-Up Escalation | What Changes | Standard Response |
|---|---|---|
| *"It's a stream now"* | No random access / second pass | Wrap incremental state in a class (`add` / `query`) |
| *"Doesn't fit in memory"* | No single-host full table | Discuss sharded partials + merge, external sort, or sketches |
| *"Now there are updates"* | Precomputation goes stale | Versioning (*Snapshot Array*), lazy deletion, or conceptual Segment Tree |
| *"Return all paths, not count"* | Reconstruction needed | Store parent pointers / choices forward, backtrack backward |
| *"At most $k$ of them"* | Budget constraint | Add `k` dimension to DP state, size-$k$ heap, or $k + 1$ Bellman-Ford rounds |

---

## 3. Worked Numerical / Trace Example

Suppose an interviewer asks: *"Given an integer array `nums` (which may contain negatives) and an integer `k`, return the total number of contiguous subarrays whose sum equals `k`."*

Let us walk the **10-Step Solve Loop** on `nums = [3, 4, -7, 1, 3, 3, 1, -4]` and `k = 7`:

1. **Constraints & Naive Baseline:** If $N \le 10^5$, brute force enumerates all $O(N^2)$ pairs `(l, r)` and sums them ($10^{10}$ ops $\to$ TLE).
2. **Try & Falsify Sliding Window:** *"Contiguous subarray sum"* initially suggests Sliding Window, **but `-7` breaks monotonicity**—expanding right can *decrease* the sum, and shrinking left can *increase* it, so we have no safe discard proof.
3. **Name the Waste & Pull Lever 1 (Remember):** Every range sum is `prefix[r] - prefix[l - 1]`. Recomputing sums from scratch repeats additions; instead, maintain `running_sum` and ask in $O(1)$ via a hash map: *"How many prior prefixes equal `running_sum - k`?"*
4. **State the Invariant:** *"Before processing index `i`, `prefix_counts[s]` holds the exact number of prefixes ending before `i` with sum `s`, seeded with `{0: 1}` for the empty prefix."*
5. **Step-by-Step Trace (`k = 7`):**

| Step `i` | `num` | `running_sum` | Needed (`running_sum - 7`) | Matches Added | `ans` | `prefix_counts` After Step |
|---|---|---|---|---|---|---|
| Init | — | `0` | — | — | `0` | `{0: 1}` |
| `0` | `3` | `3` | `-4` | `0` | `0` | `{0: 1, 3: 1}` |
| `1` | `4` | `7` | `0` | `1` (from `{0: 1}` $\to$ `[3, 4]`) | `1` | `{0: 1, 3: 1, 7: 1}` |
| `2` | `-7` | `0` | `-7` | `0` | `1` | `{0: 2, 3: 1, 7: 1}` |
| `3` | `1` | `1` | `-6` | `0` | `1` | `{0: 2, 3: 1, 7: 1, 1: 1}` |
| `4` | `3` | `4` | `-3` | `0` | `1` | `{0: 2, 3: 1, 7: 1, 1: 1, 4: 1}` |
| `5` | `3` | `7` | `0` | `2` (`[3,4,-7,1,3,3]` and `[1,3,3]`) | `3` | `{0: 2, 3: 1, 7: 2, 1: 1, 4: 1}` |
| `6` | `1` | `8` | `1` | `1` (`[3,3,1]`) | `4` | `{0: 2, 3: 1, 7: 2, 1: 1, 4: 1, 8: 1}` |
| `7` | `-4` | `4` | `-3` | `0` | `4` | `{0: 2, 3: 1, 7: 2, 1: 1, 4: 2, 8: 1}` |

The trace confirms all 4 valid subarrays (`[3,4]`, `[3,4,-7,1,3,3]`, `[1,3,3]`, `[3,3,1]`) in a single $O(N)$ pass!

---

## 4. Minimal Code Pattern

```python
from collections import defaultdict


def subarray_sum_equals_k(nums: list[int], k: int) -> int:
    """Count contiguous subarrays summing to k in O(N) time and O(N) space."""
    prefix_counts: dict[int, int] = defaultdict(int)
    prefix_counts[0] = 1  # Empty prefix enables subarrays starting at index 0

    running_sum = 0
    total_subarrays = 0
    for num in nums:
        running_sum += num
        total_subarrays += prefix_counts[running_sum - k]
        prefix_counts[running_sum] += 1

    return total_subarrays
```

Practice deriving and running this family live in [Lab 01 — Arrays, Window & Prefix](../labs/01_arrays_window_prefix.py) and [Hashing Practice](../04-practice/data-structures/02-hashing.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Sliding window with negative values** | Misses valid subarrays or shrinks past optimum | Adding/removing elements is no longer monotonic | Pivot to Prefix Sum + Hash Map (or monotonic deque for $\ge k$) |
| **Missing `prefix_counts[0] = 1`** | Misses every valid subarray starting at index `0` | Forgot the empty prefix before index `0` | Always seed `{0: 1}` (or `{0: -1}` for longest-length variants) |
| **Greedy without exchange proof** | Passes sample cases, fails hidden tests | Local choice changes future option costs non-monotonically | Try 30s counterexample hunt (`{1, 3, 4}` for `6`); pivot to DP |
| **BFS marking visited on dequeue** | TLE / memory explosion on dense grids | Same neighbor pushed multiple times before pop | Mark `visited.add(nxt)` immediately **upon enqueue** |
| **Missing DP state dimension** | Wrong answer when *"it matters how we got here"* | State violates Markov property | Add the missing mode (`holding`, `k_left`, `prev_idx`) to state tuple |
| **Design-a-DS stale map sync** | KeyError or corrupted index during `swap-with-last` | Deleted victim key before updating moved last element | Update moved element's index *first*, then pop and delete victim |

**What breaks first in interviews:** Jumping straight to coding at Step 8 without executing Steps 4, 5, and 7 (brute force $\to$ waste $\to$ invariant). When a candidate skips naming the invariant, every off-by-one bug during the dry run turns into guesswork instead of auditing against a clear rule.

---

## 6. Interview Angles

- **[Easy] Why state a brute-force solution you do not intend to code?**
  - **Model answer:** Stating the brute force takes 30 seconds, proves you understand the problem specification, anchors a baseline complexity, and exposes the exact repeated computation (waste) that motivates the optimal data structure. It also guarantees an immediate fallback if your optimal path stalls at the 10-minute mark.
  - **Cross-questions to expect:** *"What is the exact bottleneck in your brute force?"* / *"If $N$ were 20 instead of $10^5$, would you still optimize?"*
  - **Trap:** Spending five minutes coding the brute force before checking $N$ or asking if the interviewer wants to see the optimal design first.

- **[Medium] You see "contiguous subarray" in a prompt. How do you decide among Sliding Window, Two Pointers, and Prefix Sum + Hash Map?**
  - **Model answer:** First check monotonicity: if expanding the right pointer only pushes the window metric in one direction (e.g., all non-negative numbers with sum $\le k$, or character counts), Sliding Window runs in $O(N)$ time and $O(1)/O(k)$ space. If negative numbers break monotonicity and the query is an exact sum or divisibility target, Prefix Sum + Hash Map solves it in $O(N)$ time and $O(N)$ space. Two Pointers (converging) applies when order is sorted and you are picking pairs rather than contiguous ranges.
  - **Cross-questions to expect:** *"What if the array has negatives AND asks for the shortest subarray with sum $\ge k$?"* (Prefix sums + monotonic increasing deque!)
  - **Trap:** Defaulting to Sliding Window solely because the prompt contains the word *"subarray"*.

- **[Hard] How do you crack an unfamiliar Hard problem and survive L4/Senior follow-ups in the same 45-minute round?**
  - **Model answer:** Look for the **seam** splitting the problem into an outer shell and an inner Tier-1 subproblem (for example, DP over end-times with an inner binary search, or grid backtracking with an inner Trie). Solve and state the invariant for the base case within 20–25 minutes, then proactively analyze the five escalation axes—streaming input, memory bounds, online updates (lazy deletion / versioning), path reconstruction, and $100\times$ scale shifts.
  - **Cross-questions to expect:** *"How does your solution change if elements arrive as an unbounded stream or updates overwrite earlier entries?"*
  - **Trap:** Trying to invent a brand-new algorithm from scratch instead of recognizing two composed Tier-1 patterns.

---

## 7. Takeaways & Connections

### The Training Protocol

1. **Derivation reps (15 min/day):** Pick one pattern, blank sheet of paper, write its core question, derive it from brute force, state its invariant, and check against §2.
2. **Visible Solve Loop:** Speak Steps 4 (brute force), 5 (waste), and 7 (invariant) out loud on every practice problem.
3. **Log misses by cause:** Record *which step failed* (wrong budget? missed waste? missing state dimension?) and drill matching rungs in [Graded Pattern Ladders](../05-review/02-ladders.md).
4. **The 20-minute rule:** Stuck past 20 minutes? Read *only* the key insight, never the code, then implement from the insight alone.

### The 9-Sentence Interview-Day Card

1. Constraints first: **$n$ names the complexity, complexity names the pattern family.**
2. State brute force, then **name its waste**—the waste names the lever.
3. Contiguous + monotone $\to$ sliding window; negatives kill windows $\to$ prefix + hash.
4. Sorted $\to$ two pointers / binary search; **"minimize the max" $\to$ binary search on answer.**
5. Nearest greater/smaller or subarray contribution $\to$ monotonic stack.
6. $k$ / top / stream extremes $\to$ heap; middles need two heaps; deletions are lazy.
7. States + moves $\to$ implicit graph; **pick nodes so edges equal the counted quantity.**
8. Choices affecting later $\to$ recursion + memo $\to$ DP; **state = minimal Markov summary.**
9. Greedy only with a spoken exchange proof; no proof $\to$ DP.

**Connections:** [Complexity Budgets & Python Toolkit](02-complexity-and-python.md) · [Pattern Recognition Master Sheet](../05-review/01-pattern-sheet.md) · [Graded Pattern Ladders](../05-review/02-ladders.md) · [Interview Judgment](../05-review/03-interview-judgment.md) · [Google L4 & Amazon SDE-2 Delta](../00-start-here/03-l4-sde2-delta.md) · [Lab 01 — Arrays, Window & Prefix](../labs/01_arrays_window_prefix.py)
