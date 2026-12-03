---
module: "02 — Data Structures"
topic: "Stacks & Monotonic Stack"
subtopic: "LIFO Invariant, Call-Stack Replacement, Monotonic Increasing/Decreasing Stack, Histogram Widths, Contribution Counting, MinStack, and Expression Parsing"
prerequisites: ["01-array.md"]
difficulty: "intermediate"
tags: ["stack", "lifo", "monotonic-stack", "histogram", "expression-parsing", "min-stack", "iterative-dfs"]
status: "unread"
---
# Stacks & Monotonic Stack

```mermaid
flowchart TD
    IN["Stack / LIFO Problem"] --> Q1{"What Is Being Resolved?"}
    Q1 -->|"Next Greater or Next Smaller Element"| MONO["Monotonic Stack (Store Indices, O(N))"]
    Q1 -->|"Max Rectangle or Subarray Min Sum"| HIST["Monotonic Increasing Stack (L/R Bounds + Sentinel 0)"]
    Q1 -->|"Nested Brackets / Decode / DFS"| CTX["Context Stack (Match Open/Close or Save Frame)"]
    Q1 -->|"O(1) getMin() Alongside Push/Pop"| MIN["Parallel min_stack"]
    Q1 -->|"Math Expression (+, -, *, /, ())"| CALC["Operand / (Result, Sign) Stack"]
```

## 1. The Problem & Intuition

Suppose you are scanning a string of nested brackets `({[]})` or resolving function call frames. At any point, the *newest* open scope must finish before any older surrounding scope can close—so scanning the entire prefix to find the matching opener would cost $O(N^2)$. **A stack solves reverse-chronological dependency in $O(1)$ per step by restricting all insertions and removals to one end (the top).**

That single LIFO invariant (*Last In, First Out*) powers two distinct interview worlds:
1. **Explicit state stacks** replace recursion (avoiding Python's ~1,000-frame call-stack limit on skewed trees or large grids) and track nested scopes in calculators, parsers, and collision simulations.
2. **Monotonic stacks** eliminate $O(N^2)$ brute-force scans whenever you ask *"for each element, what is the first larger or smaller element to its left or right?"* Because newly arriving elements permanently dominate older ones, keeping candidates sorted on the stack lets each element enter once and leave once in $O(N)$ total time.

In Python, implement a stack with a plain `list` (`append` and `pop` at the tail run in amortized $O(1)$ with contiguous cache locality)—avoid `collections.LifoQueue` in single-threaded interviews because its thread locks add unnecessary overhead.

---

## 2. First-Principles Mechanics & Invariants

### Monotonic Stack & Why It Runs in $O(N)$

Think of a monotonic stack as a bouncer enforcing height order in line: when a taller person walks in (for Next Greater Element), everyone shorter standing in front of them has just met their **next greater** neighbor and gets kicked out permanently. Because every array element is pushed onto the stack **at most once** and popped **at most once**, the nested `while` loop executes at most $N$ pops across the *entire* outer `for` loop—proving strict $O(N)$ time ($2N$ stack operations total) and $O(N)$ worst-case space.

- **Monotonic Decreasing Stack** (bottom largest $\to$ top smallest): pops whenever `nums[stack[-1]] < nums[i]`, resolving **Next Greater Element** and `Daily Temperatures`.
- **Monotonic Increasing Stack** (bottom smallest $\to$ top largest): pops whenever `nums[stack[-1]] > nums[i]`, resolving **Next Smaller Element**, `Largest Rectangle in Histogram`, and `Remove K Digits`.
- **Always push indices, never raw values:** distances (`i - j`), rectangle widths (`i - stack[-1] - 1`), and duplicate disambiguation all require the original position `i`.
- **Circular Arrays (`Next Greater Element II`):** iterate `i` from `0` to `2N - 1` using `idx = i % N`, but **only push `idx` during the first pass (`i < N`)** so elements are never evaluated twice.

### Two-Boundary Bars, Sentinels & Duplicate Tie-Breaking

When an increasing stack pops index `mid` because a strictly shorter bar `heights[i] < heights[mid]` arrives, **both** boundaries of `heights[mid]` are revealed simultaneously:
- **Right boundary:** index `i` (first shorter bar to the right).
- **Left boundary:** the *new* `stack[-1]` immediately underneath `mid` (first shorter/equal bar to the left), or `-1` if the stack just became empty!

Thus the widest rectangle of height `heights[mid]` spans width `i` (when stack is empty) or `i - stack[-1] - 1`. Appending a trailing sentinel `0` flushes every surviving bar left on the stack without needing a duplicate post-loop!

For **Sum of Subarray Minimums** (contribution counting: `sum += val * left_span * right_span`), equal values create a subtle double-counting trap: if `[2, 2]` uses `<` on both sides, both `2`s claim the subarray `[2, 2]`. Break ties asymmetrically by using **strict `<` on one side and non-strict `<=` on the other** so every subarray has a single canonical minimum owner.

### Nested Context, Calculators & Iterative DFS

| Problem Type | Stack Payload | Core Invariant / Watchout |
| :--- | :--- | :--- |
| **Valid Parentheses** | Opening chars `(`, `[`, `{` | Check `not stack` *before* `stack[-1]`; valid iff `not stack` at end |
| **Min Stack** | Parallel `_min_stack` (running min per depth) | Push `min(val, min_stack[-1])` and pop both atomically in $O(1)$ |
| **Basic Calculator I (`+`, `-`, `()`)** | Saved `(result, sign)` before `(` | On `)`, compute `prev_sign * inner + prev_result` |
| **Basic Calculator II (`+`, `-`, `*`, `/`)** | Pending additive terms (`int`) | Flush `+x` / `-x`; immediately combine `*` / `/` with `stack.pop()`, using `int(a / b)` to truncate toward zero! |
| **Decode String (`3[a2[c]]`)** | `(prefix_str, repeat_k)` at `[` | Accumulate multi-digit `k`; on `]`, `prev_str + prev_k * cur_str` |
| **Asteroid Collision** | Surviving right-moving (`> 0`) / left (`< 0`) | Collides **only** when `stack[-1] > 0 and ast < 0` (`while ... else`) |
| **Iterative DFS** | Node / frame references | Push neighbors in **reverse** order so leftmost child pops first |

---

## 3. Worked Step-by-Step Trace

### Trace A: `next_greater_element([2, 1, 2, 4, 3])`

Notice at `i = 2` (`nums[2] = 2`), strict `<` pops index `1` (`1 < 2`) and **stops** at index `0` (`2` is equal, not strictly smaller):

| `i` | `nums[i]` | Pops (`while stack and nums[top] < nums[i]`) | Stack After (`idx(val)`) | `result` |
| :--- | :--- | :--- | :--- | :--- |
| `0` | `2` | — | `[0(2)]` | `[-1, -1, -1, -1, -1]` |
| `1` | `1` | — (`2 < 1` false) | `[0(2), 1(1)]` | `[-1, -1, -1, -1, -1]` |
| `2` | `2` | Pop `1(1)` -> `result[1] = 2`; stop at `0(2)` | `[0(2), 2(2)]` | `[-1, 2, -1, -1, -1]` |
| `3` | `4` | Pop `2(2)` -> `result[2] = 4`; pop `0(2)` -> `result[0] = 4` | `[3(4)]` | `[4, 2, 4, -1, -1]` |
| `4` | `3` | — | `[3(4), 4(3)]` | `[4, 2, 4, -1, -1]` |

Leftover indices `[3, 4]` never encounter a greater element and keep `-1`.

### Trace B: `largest_rectangle_area([2, 1, 5, 6, 2, 3])` (Sentinel `0` at `i = 6`)

Using monotonic **increasing** stack over `heights + [0]`:

| `i` | `h` | Pops & Rectangle Calculation (`width = i if not stack else i - stack[-1] - 1`) | Stack After (`idx(h)`) | `best` |
| :--- | :--- | :--- | :--- | :--- |
| `0` | `2` | — | `[0(2)]` | `0` |
| `1` | `1` | Pop `0(2)`: stack empty -> `width = 1`, `area = 2 * 1 = 2` | `[1(1)]` | `2` |
| `2` | `5` | — | `[1(1), 2(5)]` | `2` |
| `3` | `6` | — | `[1(1), 2(5), 3(6)]` | `2` |
| `4` | `2` | Pop `3(6)`: `width = 4 - 2 - 1 = 1`, `area = 6`; Pop `2(5)`: `width = 4 - 1 - 1 = 2`, **`area = 10`** | `[1(1), 4(2)]` | **`10`** |
| `5` | `3` | — | `[1(1), 4(2), 5(3)]` | `10` |
| `6` | `0` | Pop `5(3)`: `w=1, a=3`; Pop `4(2)`: `w=6-1-1=4, a=8`; Pop `1(1)`: empty -> `w=6, a=6` | `[6(0)]` | **`10`** |

---

## 4. Minimal Code Pattern

```python
def next_greater_element(nums: list[int]) -> list[int]:
    result = [-1] * len(nums)
    stack: list[int] = []  # decreasing values; stores indices
    for i, x in enumerate(nums):
        while stack and nums[stack[-1]] < x:
            result[stack.pop()] = x
        stack.append(i)
    return result


def daily_temperatures(temps: list[int]) -> list[int]:
    result = [0] * len(temps)
    stack: list[int] = []
    for i, t in enumerate(temps):
        while stack and temps[stack[-1]] < t:
            j = stack.pop()
            result[j] = i - j
        stack.append(i)
    return result


def largest_rectangle_area(heights: list[int]) -> int:
    stack: list[int] = []  # increasing values; stores indices
    best = 0
    for i, h in enumerate(heights + [0]):  # trailing 0 flushes all remaining bars
        while stack and heights[stack[-1]] > h:
            height = heights[stack.pop()]
            width = i if not stack else i - stack[-1] - 1
            best = max(best, height * width)
        stack.append(i)
    return best


def is_valid_parentheses(s: str) -> bool:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[str] = []
    for ch in s:
        if ch in "([{":
            stack.append(ch)
        elif not stack or stack[-1] != pairs.get(ch):
            return False
        else:
            stack.pop()
    return not stack


class MinStack:
    def __init__(self) -> None:
        self._stack: list[int] = []
        self._min_stack: list[int] = []

    def push(self, val: int) -> None:
        self._stack.append(val)
        cur_min = min(val, self._min_stack[-1]) if self._min_stack else val
        self._min_stack.append(cur_min)

    def pop(self) -> None:
        self._stack.pop()
        self._min_stack.pop()

    def top(self) -> int:
        return self._stack[-1]

    def get_min(self) -> int:
        return self._min_stack[-1]


def calculate_with_parens(s: str) -> int:
    stack: list[int] = []
    res = 0
    sign = 1
    i = 0
    while i < len(s):
        ch = s[i]
        if ch.isdigit():
            num = 0
            while i < len(s) and s[i].isdigit():
                num = num * 10 + int(s[i])
                i += 1
            res += sign * num
            continue
        if ch == "+":
            sign = 1
        elif ch == "-":
            sign = -1
        elif ch == "(":
            stack.append(res)
            stack.append(sign)
            res, sign = 0, 1
        elif ch == ")":
            res = stack.pop() * res + stack.pop()
        i += 1
    return res


def calculate_precedence(s: str) -> int:
    stack: list[int] = []
    num = 0
    op = "+"
    for i, ch in enumerate(s):
        if ch.isdigit():
            num = num * 10 + int(ch)
        if ch in "+-*/" or i == len(s) - 1:
            if op == "+":
                stack.append(num)
            elif op == "-":
                stack.append(-num)
            elif op == "*":
                stack.append(stack.pop() * num)
            elif op == "/":
                stack.append(int(stack.pop() / num))  # truncate toward zero
            op = ch
            num = 0
    return sum(stack)


def asteroid_collision(asteroids: list[int]) -> list[int]:
    stack: list[int] = []
    for ast in asteroids:
        while stack and stack[-1] > 0 and ast < 0:
            if stack[-1] < -ast:
                stack.pop()
                continue
            if stack[-1] == -ast:
                stack.pop()
            break
        else:
            stack.append(ast)
    return stack
```

Drill full walkthroughs in [Stack Practice Walkthroughs](../04-practice/data-structures/05-stack.md), run [Lab 02: Stack, Deque, Linked List & LRU](../labs/02_stack_deque_linkedlist_lru.py), and compare implementations in [Solved Python Problem Archive](../solutions/readme.md) and [Java Drills & OOP Practice](../java/README.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Storing values instead of indices** | Cannot calculate spans (`i - j`) or widths | Position metadata discarded when pushing `nums[i]` | Always store indices `i` on monotonic stacks |
| **Peeking or popping an empty stack** | `IndexError: pop from empty list` | Closing bracket or unmatched operator hits empty stack | Guard every `stack[-1]` / `stack.pop()` with `if not stack:` |
| **Missing trailing sentinel `0` in Histogram** | Underestimates area on monotonically rising inputs (`[1, 2, 3]`) | Bars still on the stack at loop end are never popped and measured | Append `[0]` (or run post-loop flush with `i = n`) |
| **Symmetric bounds on `Sum of Subarray Minimums`** | Overcounts subarrays containing duplicate minimum values | Both `<` and `<` (or `<=` and `<=`) claim identical windows twice | Use `<` for left bound and `<=` for right bound (or vice versa) |
| **Using `a // b` for negative division in RPN / Calc II** | `-3 // 2 == -2` instead of `-1` | Python `//` floors toward $-\infty$, whereas expressions truncate toward `0` | Use `int(a / b)` (or exact integer sign handling) |
| **Double-pushing in Circular `Next Greater II`** | Corrupted stack indices or extra pops | Pushed `i % n` during the second wrap-around pass | Only push `if i < n: stack.append(i)` |
| **Colliding `(-, +)` asteroids** | Wrong collisions when left-mover precedes right-mover | Two asteroids moving away from each other never collide | Collide **only** while `stack and stack[-1] > 0 and ast < 0` |
| **Forward-order push in Iterative DFS** | Visits right subtree before left subtree | LIFO reverses push order | Push `reversed(neighbors)` onto explicit stack |

### What Breaks First in Interviews

1. **Multi-digit parsing & trailing spaces in expressions:** Reading `int(ch)` one digit at a time fails on `"12"`, and trailing whitespace in `"3+5 / 2 "` skips `i == len(s) - 1` flushing unless spaces are skipped or an EOF sentinel `'+'` is processed! *(Watch that subtle edge case in `calculate_precedence`: if `s` ends in a space `' '`, flush via `i == len(s) - 1` too—never skip `i == len(s) - 1` inside `if ch != ' '`!)*
2. **Leftover items after loop ends:** `Valid Parentheses` returning `True` instead of `return not stack` fails `"((("`, and `Remove K Digits` forgetting to trim `stack[:-k]` fails strictly increasing `"12345"` with `k = 2`.
3. **Recursion overflow on skewed trees:** Relying on recursive DFS over a $10^5$-node linked-list-shaped tree triggers `RecursionError`—switch to an explicit stack.

---

## 6. Interview Angles

### Q1 [Easy]: Why does a Monotonic Stack run in $O(N)$ despite the nested `while` loop, and why must iterative DFS push neighbors in reverse order?
**Answer:** The outer loop performs $N$ iterations, pushing each element onto the stack once. Each element can be popped by the inner `while` loop **at most once** across the entire algorithm—you can never pop an item that wasn't pushed, and popped items never re-enter. That caps total inner-loop work at $\le N$ pops across all iterations, giving $O(N)$ amortized time per element and $O(N)$ total. In iterative DFS, because a stack is LIFO (last in, first out), pushing `[left, right]` pops `right` first; pushing `reversed(neighbors)` places the leftmost neighbor at the top so traversal order matches standard left-to-right recursion.

**Cross-questions to expect:**
- *What happens if you only need `Valid Parentheses` for a single bracket type `'('` and `')'`?* -> You can drop the stack entirely and use an $O(1)$-space integer `balance` counter (never letting `balance < 0`, ending with `balance == 0`).
- *Why doesn't a scalar `balance` counter work when mixing `()`, `[]`, and `{}`?* -> `"([)]"` has balanced counts for both types yet is improperly nested—you need LIFO order to verify the most recent unclosed opener matches the next closer.

**Trap:** Claiming `MinStack` needs $O(N \log N)$ or a heap to maintain `getMin()`. Because removals only occur at the top in LIFO order, the history of minimums forms a stack aligned 1-to-1 with element depth (`O(1)` time per op!).

---

### Q2 [Medium]: Walk through why `width = i if not stack else i - stack[-1] - 1` is exact in `Largest Rectangle in Histogram`, and how `Maximal Rectangle` extends it to 2D binary matrices.
**Answer:** In an increasing monotonic stack, whenever bar `mid` pops upon seeing a shorter bar at `i`, index `i` is by definition the **first** bar to the right shorter than `heights[mid]`, and the exposed `stack[-1]` underneath `mid` is the **first** bar to the left shorter than or equal to `heights[mid]` (because anything taller between them would have popped earlier). Therefore, every bar strictly between `stack[-1]` and `i` has height $\ge \text{heights}[\text{mid}]$, giving exact exclusive interval width $(i - 1) - (\text{stack}[-1] + 1) + 1 = i - \text{stack}[-1] - 1$. If popping `mid` leaves the stack empty, no bar to the left of `mid` was shorter, so the left boundary is `-1` and `width = i`. For **Maximal Rectangle**, maintain a 1D `heights[c]` column histogram across matrix rows (`heights[c] += 1` on `'1'`, reset to `0` on `'0'`) and run `largest_rectangle_area(heights)` per row in $O(R \cdot C)$ total time.

**Cross-questions to expect:**
- *Can you solve `Trapping Rain Water` with a monotonic stack instead of opposite two pointers?* -> Yes: use a **decreasing** stack; when a taller bar `i` pops `mid`, water trapped horizontally above `mid` is `(min(h[i], h[stack[-1]]) - h[mid]) * (i - stack[-1] - 1)` (requires `stack` non-empty for a left wall!).
- *What happens if `heights` already ends with `0` or contains `0`s?* -> Everything still works cleanly; appending one extra sentinel `0` never creates positive area and guarantees full flush.

**Trap:** Returning `i - stack[-1]` (off-by-one) or forgetting to check `if not stack:` when computing `width`—the leftmost global minimum bar breaks immediately!

---

### Q3 [Hard]: How do you prevent double-counting equal values in `Sum of Subarray Minimums`, and how would you design a `FreqStack` (Maximum Frequency Stack) in $O(1)$ per operation?
**Answer:** In `Sum of Subarray Minimums`, an array like `[3, 1, 2, 1]` has two `1`s that could both claim `[1, 2, 1]` as their minimum subarray if both left and right boundaries stop only at strictly smaller values (`<`). Fix this by assigning tie-breaking ownership: find the previous **strictly smaller** element (`<`) on the left and the next **smaller-or-equal** element (`<=`) on the right (or vice versa)—guaranteeing each subarray has a unique leftmost minimum owner. For **`FreqStack`**, maintain `freq[val]`, a dictionary of frequency buckets `group[f] -> list[val]` (each bucket is itself a stack preserving recency!), and `max_freq`: `push(val)` increments `f = freq[val] + 1`, updates `max_freq = max(max_freq, f)`, and appends `val` to `group[f]` (leaving older copies in lower buckets intact!); `pop()` pops from `group[max_freq]`, decrements `freq[val]`, and decrements `max_freq` whenever `group[max_freq]` empties—achieving strict $O(1)$ `push` and `pop`.

**Cross-questions to expect:**
- *Why don't you remove `val` from `group[f - 1]` during `FreqStack.push(val)`?* -> Keeping `val` in `1..f` means when its `f`-th occurrence is popped, the remaining `f - 1` occurrences stay automatically positioned in bucket `f - 1` at their exact historical recency!
- *In `Basic Calculator III` (`+`, `-`, `*`, `/`, and nested `()`), how do you combine parentheses and precedence?* -> Either recursively evaluate inside `(...)` (advancing a shared index pointer `i` for $O(N)$ total) or maintain explicit operand + operator stacks checking operator precedence before pushing.

**Trap:** Thinking `FreqStack` needs a heap ($O(\log N)$) or doubly linked list; because frequencies change by strictly `+1` or `-1` per op, `max_freq` only ever rises by `1` or drops by `1` when its top bucket empties!

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Use Python `list` for LIFO stacks (`append`/`pop`), always guard `if not stack:` before `pop()` or `stack[-1]`, and push neighbors in reverse order for iterative DFS.
  - Monotonic stacks always store **indices** and run in $O(N)$ because each index is pushed and popped at most once.
  - Increasing stacks solve histograms/next-smaller (`width = i` on empty, else `i - stack[-1] - 1` with sentinel `0`); decreasing stacks solve next-greater/temperatures.
  - Watch expression traps: `int(a / b)` truncation on negatives in Python, trailing whitespace flushes, and asymmetric `<` vs `<=` tie-breaking in contribution counting.
- **Next & Related Topics:**
  - Two-ended queues, sliding window max/min, and two-stack queue reversal: [Queues, Deques & Monotonic Queue](06-queue.md)
  - Two-pointer alternative for `Trapping Rain Water`: [Arrays](01-array.md)
  - Recursive call-stack contracts & expression parsing: [Recursion & Call-Stack Contracts](../03-algorithms/05-recursion.md) · [Graphs (Iterative DFS)](11-graphs.md)
  - Practice & Lab: [Stack Practice Walkthroughs](../04-practice/data-structures/05-stack.md) · [Lab 02: Stack, Deque, Linked List & LRU](../labs/02_stack_deque_linkedlist_lru.py) · [Solved Python Problem Archive](../solutions/readme.md)
