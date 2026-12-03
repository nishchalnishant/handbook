---
module: "03 · Algorithms"
topic: "Recursion & Call-Stack Contracts"
subtopic: "Call-Stack Frames, Contract / Leap-of-Faith Design, Recurrence Trees, Master Theorem, Tail Recursion, and Explicit Stack Conversion"
prerequisites: ["01-sorting.md", "../01-foundations/01-how-to-think.md"]
difficulty: "beginner"
tags: ["recursion", "call-stack", "master-theorem", "divide-and-conquer", "tail-recursion"]
status: "unread"
---
# Recursion & Call-Stack Contracts

```mermaid
flowchart TD
    IN["Self-Similar Problem f(args)"] --> Q1{"What shape is the call tree?"}
    Q1 -->|"Single chain f(n-1) / Tail"| LIN["Linear O(N) - watch 1000-frame limit"]
    Q1 -->|"Split halves f(n/b) + O(n^d)"| DC["Divide & Conquer -> Master Theorem"]
    Q1 -->|"Tree / Graph structural DFS"| STR["Pass-Down Bounds or Post-Order Return Tuple"]
    Q1 -->|"Exhaustive choices / constraints"| BT["Backtracking (06-backtracking.md)"]
    LIN -->|"Depth > 10^3"| STK["Convert to Explicit Stack / Loop"]
    Q1 -->|"Repeating call labels?"| DP["Memoize -> Tabulate (07-recursion-to-dp.md)"]
```

## 1. The Problem & Intuition

Human working memory collapses around depth three when trying to mentally simulate nested function calls (`f(5)` calls `f(4)` calls `f(3)`...). Beginners who try to *trace* every recursive branch before writing code stall on linked lists, trees, and divide-and-conquer problems alike.

The antidote is understanding what the runtime actually executes—**a stack of frozen frames**—and designing exclusively by **contract** (mathematical induction in code). When `f(5)` calls `f(4)`, the CPU freezes `f(5)`'s local variables and instruction pointer onto the call stack, launches `f(4)` cleanly with private locals, and resumes `f(5)` only when `f(4)` returns. Because every frame is isolated until its child returns, you never trace the full tree to write a recursive function: you state **one contract sentence** defining what `f(args)` returns, verify the smallest base cases, and write the single inductive step assuming every recursive sub-call already satisfies that contract.

---

## 2. First-Principles Mechanics & Invariants

### Call-Stack Frame Anatomy & Information Flow

Every recursive function splits work across two traversal directions:
- **Going down (Pre-order / Pass-down):** Parent passes context downward through parameters (e.g., `(lo, hi)` bounds in *Validate BST*, `running_sum` in *Path Sum*).
- **Coming back up (Post-order / Return-up):** Children compute sub-answers first; parent executes **after** the recursive call returns, combining child return values (e.g., `1 + max(height(L), height(R))`, pointer re-wiring in `reverse_list`, or `(rob, skip)` tuples in *House Robber III*).

### The 4-Step Design Recipe (Contract + IP/OP)

1. **State the Contract:** Write one exact sentence for `f(args)` (e.g., *"`reverse(head)` returns the head of the reversed list starting at `head`."*). Most recursion bugs come from contract drift—claiming "returns height" while returning a node in one branch.
2. **Identify Base Cases via Identity Values:** Pick inputs small enough to solve without recursing (`None`, `n == 0`, `len <= 1`), returning the operation's identity (`0` for sum, `1` for product/ways, `True` for AND, `float("-inf")` for max).
3. **Articulate the One Step (IP/OP):** Make strictly smaller progress on the **Input (IP)** (index, remaining budget, subtree child) toward the base case, trusting sub-calls to honor the contract to build the **Output (OP)**.
4. **Check Tree Shape & Stack Depth:** Decide whether overlapping labels call for memoization ([Recursion to DP](07-recursion-to-dp.md)), pruning calls for [Backtracking](06-backtracking.md), or depth $> 10^3$ calls for an explicit stack.

### Five Recursion Types & Complexity via Recurrence Trees

A recursion's time cost equals **$(\text{number of call-tree nodes}) \times (\text{non-recursive work per node})$**:

| Type | Call Shape | Tree Nodes & Cost | Example |
| :--- | :--- | :--- | :--- |
| **Linear** | `f(n) -> f(n - 1)` | Chain of depth $N \implies O(N)$ time, $O(N)$ stack | Linked list walk, factorial, Josephus |
| **Binary / Structural** | `f(node) -> f(L), f(R)` | Visits every node once $\implies O(N)$ time, $O(h)$ stack | Tree height, diameter, LCA |
| **Divide & Conquer** | `f(n) -> a * f(n / b) + O(n^d)` | Governed by **Master Theorem** (below) | Merge Sort, Binary Search, `my_pow` |
| **Multi-Branch (Overlapping)** | `f(n) -> f(n-1), f(n-2), ...` | Exponential $O(b^d)$ unless memoized | Naive Fib, Coin Change, Decode Ways |
| **Tail Recursion** | Last operation is `return f(...)` | Accumulator carries result down; still $O(N)$ frames in Python | Accumulator-style factorial/Fib |

### Master Theorem Intuition ($T(n) = a\,T(n/b) + O(n^d)$)

Instead of memorizing formulas blindly, visualize the recurrence tree of height $\log_b n$ where level $k$ has $a^k$ subproblems each doing $(n / b^k)^d$ work—meaning total work per level scales by the geometric ratio $r = a / b^d$:

| Ratio vs. `1` | Condition | Intuition (Where Work Concentrates) | Asymptotic Bound | Example |
| :--- | :--- | :--- | :--- | :--- |
| $r < 1$ | $d > \log_b a$ | **Root-dominated:** top level dwarfs all descendants | $\Theta(n^d)$ | QuickSelect avg ($a=1, b=2, d=1 \implies O(n)$) |
| $r = 1$ | $d = \log_b a$ | **Balanced:** every one of $\log_b n$ levels does equal $O(n^d)$ work | $\Theta(n^d \log n)$ | Binary Search ($a=1, b=2, d=0 \implies O(\log n)$), Merge Sort ($a=2, b=2, d=1 \implies O(n \log n)$) |
| $r > 1$ | $d < \log_b a$ | **Leaf-dominated:** $n^{\log_b a}$ leaves dwarf the root | $\Theta(n^{\log_b a})$ | Tree traversal ($a=2, b=2, d=0 \implies O(n)$), Strassen ($a=7, b=2, d=2 \implies O(n^{2.81})$) |

### Tail Recursion & Python `RecursionError` Reality

In functional languages (Scheme, Haskell, Rust/C++ under `-O2`), **tail-call optimization (TCO)** reuses the current stack frame when the recursive call is the very last operation, turning $O(N)$ stack space into $O(1)$. **CPython deliberately does NOT implement TCO** (Guido van Rossum rejected it to preserve complete, debuggable stack traces).

Instead, CPython enforces a hard ceiling (`sys.getrecursionlimit()`, defaulting to **`1000`**) and raises `RecursionError` to protect the underlying C call stack. Raising `sys.setrecursionlimit(10**5)` is only a fragile stopgap—on deep frames or tight OS thread stacks (e.g., 8 MB Linux thread stack), deeply nested Python calls can cause a real **C-level segfault** without an exception! For any input where depth can exceed $\sim 10^3$ (such as a skewed $10^5$-node tree or linked list), convert the recursion into an **explicit stack loop** or **bottom-up DP**.

### Routing Specialized Recursion Topics

| Pattern | Where It Is Mastered |
| :--- | :--- |
| Subsets, Permutations, N-Queens, Word Search | [Backtracking & Search Pruning](06-backtracking.md) |
| Overlapping subproblems & `@lru_cache` $\to$ Tabulation | [Recursion to DP](07-recursion-to-dp.md) |
| Tree height, BST range checks, LCA, serialization | [Trees & BSTs](../02-data-structures/08-tree.md) |
| Graph DFS, flood fill, 3-color directed cycles, topo sort | [Graphs](../02-data-structures/11-graphs.md) |

---

## 3. Worked Step-by-Step Trace

### Trace A: Call-Stack Frame Push & Unwind on `reverse(1 -> 2 -> 3 -> None)`

Contract: `reverse(head)` returns the head of the reversed list starting at `head`.

| Step | Phase | Active Frame (`head.val`) | Operation Executed | Call Stack (`bottom -> top`) | Pointer State After Step |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | Down | `head = 1` | Freeze at `new_head = reverse(2)` | `[f(1)]` | `1 -> 2 -> 3 -> None` |
| **2** | Down | `head = 2` | Freeze at `new_head = reverse(3)` | `[f(1), f(2)]` | `1 -> 2 -> 3 -> None` |
| **3** | Base | `head = 3` | `3.next is None` $\to$ return node `3` | `[f(1), f(2), f(3)]` | `3` returns as `new_head` |
| **4** | Unwind | `head = 2` | `new_head=3`; `2.next.next = 2` (`3.next = 2`), `2.next = None` | `[f(1), f(2)]` | `3 -> 2 -> None` (`1` still points to `2`) |
| **5** | Unwind | `head = 1` | `new_head=3`; `1.next.next = 1` (`2.next = 1`), `1.next = None` | `[f(1)]` | `3 -> 2 -> 1 -> None`; returns **`3`** |

Notice that `new_head = 3` is created at the base case and passed upward completely untouched, while each frame simply reverses **one link** on the way back up.

### Trace B: Recurrence Tree & Stack Calls on `my_pow(2.0, 10)`

| Call | `n` Parity | Sub-Call Issued | Return Value Computed on Unwind |
| :--- | :--- | :--- | :--- |
| `my_pow(2, 10)` | Even (`10 // 2 = 5`) | `half = my_pow(2, 5)` | `32 * 32 = 1024` |
| `my_pow(2, 5)` | Odd (`5 - 1 = 4`, or `5 // 2 = 2`) | `half = my_pow(2, 2)` | `2 * 4 * 4 = 32` |
| `my_pow(2, 2)` | Even (`2 // 2 = 1`) | `half = my_pow(2, 1)` | `2 * 2 = 4` |
| `my_pow(2, 1)` | Odd | `half = my_pow(2, 0)` | `2 * 1 * 1 = 2` |
| `my_pow(2, 0)` | Base (`n == 0`) | — | `1.0` |

Depth = $\lfloor \log_2 10 \rfloor + 1 = 4$ frames ($O(\log N)$ time & space). Crucially, storing `half = my_pow(x, n // 2)` and squaring `half * half` yields $a=1, b=2, d=0 \implies O(\log N)$; calling `my_pow(x, n // 2) * my_pow(x, n // 2)` twice turns $a=2 \implies \Theta(n^{\log_2 2}) = O(N)$!

---

## 4. Minimal Code Pattern

```python
from functools import lru_cache
from typing import Optional


class ListNode:
    def __init__(self, val: int = 0, nxt: Optional["ListNode"] = None) -> None:
        self.val = val
        self.next = nxt


class TreeNode:
    def __init__(
        self,
        val: int = 0,
        left: Optional["TreeNode"] = None,
        right: Optional["TreeNode"] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right


def reverse_list(head: Optional[ListNode]) -> Optional[ListNode]:
    """Contract: returns new head of the reversed list starting at head."""
    if not head or not head.next:
        return head
    new_head = reverse_list(head.next)
    head.next.next = head
    head.next = None
    return new_head


def my_pow(x: float, n: int) -> float:
    """Fast exponentiation in O(log |n|) time; single recursive branch."""
    if n < 0:
        x = 1.0 / x
        n = -n

    def power(base: float, exp: int) -> float:
        if exp == 0:
            return 1.0
        half = power(base, exp // 2)
        return half * half if exp % 2 == 0 else base * half * half

    return power(x, n)


def hanoi(n: int, src: str, dst: str, aux: str) -> list[str]:
    """Tower of Hanoi: returns 2^n - 1 moves via post/in/pre contract."""
    moves: list[str] = []

    def solve(disks: int, s: str, d: str, a: str) -> None:
        if disks == 0:
            return
        solve(disks - 1, s, a, d)
        moves.append(f"Move disk {disks} from {s} to {d}")
        solve(disks - 1, a, d, s)

    solve(n, src, dst, aux)
    return moves


def josephus(n: int, k: int) -> int:
    """0-indexed survivor index in O(N) time; iterative avoids RecursionError."""
    ans = 0
    for i in range(2, n + 1):
        ans = (ans + k) % i
    return ans


def diff_ways_to_compute(expression: str) -> list[int]:
    """Divide & combine over operators with index memoization (no string slices)."""
    @lru_cache(maxsize=None)
    def solve(lo: int, hi: int) -> tuple[int, ...]:
        res: list[int] = []
        for i in range(lo, hi):
            ch = expression[i]
            if ch in "+-*":
                left_vals = solve(lo, i)
                right_vals = solve(i + 1, hi)
                for l_val in left_vals:
                    for r_val in right_vals:
                        if ch == "+":
                            res.append(l_val + r_val)
                        elif ch == "-":
                            res.append(l_val - r_val)
                        else:
                            res.append(l_val * r_val)
        if not res:
            res.append(int(expression[lo:hi]))
        return tuple(res)

    return list(solve(0, len(expression)))


# --- Iterative Explicit-Stack Conversions (RecursionError-Safe) ---

def preorder_iterative(root: Optional[TreeNode]) -> list[int]:
    if not root:
        return []
    stack, result = [root], []
    while stack:
        node = stack.pop()
        result.append(node.val)
        if node.right:
            stack.append(node.right)  # push right first (LIFO)
        if node.left:
            stack.append(node.left)
    return result


def inorder_iterative(root: Optional[TreeNode]) -> list[int]:
    stack: list[TreeNode] = []
    result: list[int] = []
    curr = root
    while curr or stack:
        while curr:
            stack.append(curr)
            curr = curr.left
        curr = stack.pop()
        result.append(curr.val)
        curr = curr.right
    return result


def postorder_iterative(root: Optional[TreeNode]) -> list[int]:
    """Root -> Right -> Left reversed yields Left -> Right -> Root."""
    if not root:
        return []
    stack, result = [root], []
    while stack:
        node = stack.pop()
        result.append(node.val)
        if node.left:
            stack.append(node.left)
        if node.right:
            stack.append(node.right)
    return result[::-1]
```

Drill structural and mathematical recursion in [Recursion Problems](../04-practice/algorithms/05-recursion.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

All **15 classic recursion bugs** plus when NOT to use recursion:

| # | Failure Mode / Bug | Symptom | Fix |
| :--- | :--- | :--- | :--- |
| 1 | **Missing list snapshot** (`res.append(path)`) | Final result contains $N$ empty `[]` lists | Append a copy: `res.append(path[:])` |
| 2 | **Mutable default argument** (`def f(path=[])`) | State leaks across separate calls/test cases | Default to `None`, then `path = [] if path is None else path` |
| 3 | **Unhashable args in `@lru_cache`** | `TypeError: unhashable type: 'list'` | Pass scalar indices `(lo, hi)` or `tuple(...)`; call `.cache_clear()` between runs if module-level |
| 4 | **Wrong subset/combo dedup guard** (`i > 0`) | Drops valid combos that reuse equal values deeper | Use `i > start` (same depth only) |
| 5 | **Wrong permutation dedup guard** | Generates duplicate permutations on `[1, 1, 2]` | Sort + `if i > 0 and nums[i] == nums[i-1] and not used[i-1]: continue` |
| 6 | **Missing state undo** (`path.pop()` omitted) | Sibling branches inherit stale choices | Restore every mutable change (`pop()`, `used[i] = False`, unmark cell) |
| 7 | **Combination reuse mix-up** (`i + 1` vs `i`) | Silently drops solutions allowing reuse (`LC 39`) | Recurse with `i` for unbounded reuse; `i + 1` for single-use |
| 8 | **Python `RecursionError` (>1000 frames)** | Crash on skewed trees or $10^5$-length chains | Convert to explicit stack or bottom-up DP (avoid relying on `setrecursionlimit` in prod) |
| 9 | **Regex `*` zero-occurrence omitted** | Fails patterns like `a*b` matching `"b"` | Include skip branch `dp(i, j + 2)` alongside `first_match and dp(i + 1, j)` |
| 10 | **BST validation checking parent only** | Accepts `[5, 1, 6, null, null, 3, 7]` (3 < 5!) | Pass `(lo, hi)` bounds down the recursion |
| 11 | **Graph DFS marking visited *after* recursing** | Infinite recursion or exponential revisits on cycles | Mark `visited.add(u)` immediately upon entry |
| 12 | **Single `visited` set on directed cycle check** | Misclassifies valid DAG diamond cross-edges as cycles | Use 3-color states: `0` unvisited, `1` gray (in-stack), `2` black (finished) |
| 13 | **Null check after `.val` access in LCA** | `AttributeError: 'NoneType' object has no attribute 'val'` | Always check `if not root:` before reading `root.val` |
| 14 | **Recomputing recursive half twice** (`f(n//2) * f(n//2)`) | Turns $O(\log N)$ `my_pow` into $O(N)$ | Store `half = f(n // 2)` in a local variable |
| 15 | **Empty input base returns `[""]` instead of `[]`** | *Letter Combinations of a Phone Number* fails `""` | Guard `if not digits: return []` before entering helper |

**When NOT to use recursion:** Switch to **bottom-up DP** when you only need a count/optimum over overlapping subproblems; **explicit stack** when depth $> 10^4$; **BFS queue** for shortest unweighted paths/level order; **Union-Find** for dynamic connectivity; and a plain loop for simple linear scans.

**What breaks first in interviews:** Slicing strings or lists inside recursive calls (`solve(s[1:])` turns an $O(N)$ recursion into $O(N^2)$ time/memory and bloats memo keys), calling `solve(n // 2) * solve(n // 2)` twice without caching `half`, and blowing CPython's 1000-frame limit on skewed $10^5$-node inputs.

---

## 6. Interview Angles

### Rapid Problem-Trigger Reference

| Problem | Pattern | Click Moment / Gotcha |
| :--- | :--- | :--- |
| **Pow(x, n)** (`LC 50`) `🎯 T2` | Divide & Square | Cache `half = power(x, n // 2)`; handle `n < 0` safely |
| **Different Ways to Add Parentheses** (`LC 241`) `🎯 T2` | Divide & Combine | Split at every operator; memoize `(lo, hi)` indices |
| **Decode String** (`LC 394`) `🎯 T2` | Recursive Descent / Stack | `[` starts sub-parse returning `(decoded, next_idx)` |
| **Validate BST** (`LC 98`) `⚡ T1` | Pass-Down Range | Pass `(lo, hi)` ancestry bounds, never just parent value |
| **LCA of Binary Tree** (`LC 236`) `⚡ T1` | Post-Order Sentinel | Check `if not root or root in (p, q): return root` first |
| **Course Schedule I/II** (`LC 207` / `210`) `⚡ T1` | 3-Color Graph DFS | Gray back-edge = cycle; reverse post-order = topo sort |
| **Regular Expression Matching** (`LC 10`) `💤 T3` | Memoized String Recursion | `*` repeats preceding char: `dp(i, j+2)` or `match and dp(i+1, j)` |

### Q1 (Easy): What physically happens on the call stack during recursion, and why does Python still raise `RecursionError` on tail-recursive functions?
- **Answer:** Each recursive call pushes a fresh stack frame containing its local variables, parameters, and return address onto the call stack; returning pops that frame and resumes the caller right after the call site. Tail-call optimization (TCO) overwrites the current frame when the recursive call is the very last operation, turning stack space from $O(N)$ into $O(1)$. Python deliberately omits TCO so full tracebacks remain intact during debugging, and caps frame depth at `1000` by default (`sys.getrecursionlimit()`), raising `RecursionError` even on tail-recursive functions.
- **Cross-questions to expect:**
  - *Is `sys.setrecursionlimit(10**6)` safe for production code?* $\to$ No. Raising Python's soft limit lets deep recursion exhaust the fixed OS thread C-stack and trigger an unrecoverable segmentation fault; convert deep linear/tree recursions to an explicit `list` stack on the heap.
- **Trap:** Assuming writing `return helper(n - 1, acc * n)` runs in $O(1)$ stack space in Python or Java.

### Q2 (Medium): Using the Master Theorem, analyze `my_pow(x, n)` written with `half = f(n//2); return half * half` versus `return f(n//2) * f(n//2)`, and compare passing `s[1:]` vs index `i`.
- **Answer:** Storing `half` issues $a = 1$ call of size $n / 2$ with $O(1)$ multiply ($d = 0$): since $\log_2 1 = 0 = d$, Master Theorem Case 2 gives $O(\log n)$ time. Calling `f(n // 2) * f(n // 2)` twice sets $a = 2$ with $d = 0$: $\log_2 2 = 1 > d$, so Case 3 gives $\Theta(n^1) = O(n)$ time! Similarly, passing `s[1:]` down an $N$-step string recursion copies $N + (N-1) + \dots + 1 = O(N^2)$ characters across frames and keys any `@lru_cache` on full substrings—passing index `i` keeps both time and cache keys $O(N)$.
- **Cross-questions to expect:**
  - *Does Master Theorem apply to `T(n) = T(n-1) + T(n-2) + O(1)` (Fibonacci)?* $\to$ No—Master Theorem requires multiplicative subproblem reduction $n / b$, not additive $n - c$; Fibonacci's recurrence tree expands exponentially at $\Theta(\phi^n)$ unless memoized.
- **Trap:** Claiming `f(s[1:])` is $O(N)$ because "there are only $N$ recursive calls."

### Q3 (Hard): Why does Graph DFS fail for directed cycle detection with a single boolean `visited` set, and how do you convert recursive tree/graph DFS to iterative?
- **Answer:** In an undirected graph, hitting any visited vertex other than the immediate parent proves a cycle. In a **directed** graph, two paths `A -> B -> D` and `A -> C -> D` form a legal diamond DAG where `D` is already finished (`visited`) when `C` reaches it—not a cycle! You need **3 colors** (or two sets `visiting`/`visited`): white (`0` unvisited), gray (`1` currently active on the call stack), and black (`2` finished). A cycle exists iff an edge lands on a **gray** node. To convert DFS iteratively for depth $> 10^4$, push explicit frames `(node, state)` onto a Python list stack—for post-order actions like topological sort or `TreeNode` aggregation, push `(node, False)` then `(node, True)` before children so the post-visit marker runs only after all descendants finish.
- **Cross-questions to expect:**
  - *In topological sort via 3-color DFS, why append nodes when turning black and reverse at the end?* $\to$ Turning black guarantees every prerequisite/descendant has already finished, so post-order places dependents before dependencies; reversing produces valid topological order.
- **Trap:** Checking `if neighbor in visited:` on a directed graph and declaring a cycle when `neighbor` was merely finished in an earlier branch.

---

## 7. Takeaways & Connections

- **Design recursion by contract and identity base cases**, never by mentally simulating depth $> 3$.
- **Avoid Python's 1000-frame `RecursionError` and $O(N^2)$ slice bugs** by passing indices, keeping `@lru_cache` keys hashable, and converting deep linear/tree paths to explicit stacks.
- **Next:** [Backtracking & Search Pruning](06-backtracking.md) turns recursive choice trees into pruned configuration search, and [Recursion to DP](07-recursion-to-dp.md) cures overlapping subproblems via memoization and tabulation.
- **Practice & Related:** [Recursion Problems](../04-practice/algorithms/05-recursion.md) · [Trees & BSTs](../02-data-structures/08-tree.md) · [Graphs](../02-data-structures/11-graphs.md)
