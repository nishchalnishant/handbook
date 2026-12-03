---
module: "02 — Data Structures"
topic: "Linked Lists & Pointer Manipulation"
subtopic: "Dummy Nodes, In-Place Reversal, Fast/Slow & Floyd Proof, DLL + HashMap Splice"
prerequisites: ["01-array.md", "02-hashing.md"]
difficulty: "intermediate"
tags: ["linked-list", "two-pointers", "floyd-cycle", "lru-cache", "pointer-manipulation"]
status: "unread"
---
# Linked Lists & Pointer Manipulation

```mermaid
flowchart TB
    START["Linked List Problem"] --> Q{"What breaks without pointers?"}
    Q -->|"Need O(1) splice at known node"| SPLICE["Dummy Head + Local Rewiring"]
    Q -->|"Reverse full / range / K-group"| REV["Three-Pointer Dance (save nxt first)"]
    Q -->|"Middle / Cycle / Entry / Duplicate"| FLOYD["Fast (2x) + Slow (1x) + Phase 2 Reset"]
    Q -->|"O(1) arbitrary remove + recency order"| DLL["Doubly Linked List + HashMap"]

    SPLICE --> INV1["Invariant: dummy.next always anchors head"]
    REV --> INV2["Invariant: nxt = curr.next before curr.next = prev"]
    FLOYD --> INV3["Invariant: Phase 2 F = mC - k meets at entry"]
    DLL --> INV4["Invariant: sentinel head/tail eliminate null branches"]
```

## 1. The Problem & Intuition

Contiguous arrays give $O(1)$ random access because every element sits at a calculable offset `base + i * elem_size`. That same physical contiguity becomes a liability the moment you need to insert or delete in the middle of a sequence, because every element after the edit index must shift by one slot in $O(N)$ time, and dynamic array resizing occasionally copies the entire buffer.

A **linked list** breaks contiguity on purpose: each node lives independently on the heap and holds a pointer to its neighbor(s). Decoupling logical order from physical memory address turns insertion or deletion at a known pointer into an $O(1)$ pointer-rewiring step with zero element shifting. The trade-off is steep and fundamental: you lose $O(1)$ index access (reaching index $k$ takes $O(k)$ sequential hops) and lose spatial cache locality, because every `node.next` dereference chases a heap pointer that may miss the CPU L1/L2 cache.

In coding interviews, linked list problems rarely test abstract data-structure trivia—they test **pointer surgery under strict invariants**. Almost every bug comes from mutating a link before saving the reference behind it, failing to guard an empty or single-node head change, or confusing value equality (`==`) with node identity (`is`). Mastering four composable primitives—dummy sentinels, three-pointer reversal, fast/slow pointers, and doubly linked splicing—covers virtually the entire interview space.

---

## 2. First-Principles Mechanics & Invariants

### Memory Layout & Variants

| Variant | Per-Node Links | Known-Node Insert | Known-Node Delete | Reverse Traversal | Primary Use Case |
|---|---|---|---|---|---|
| **Singly Linked (SLL)** | `val`, `next` | $O(1)$ after node | $O(N)$ (needs `prev`) | No | Stacks, chaining, merge/split |
| **Doubly Linked (DLL)** | `val`, `prev`, `next` | $O(1)$ before/after | $O(1)$ (has `prev`) | Yes | LRU/LFU caches, deque, undo history |
| **Circular LL** | `tail.next = head` | $O(1)$ | $O(1)$ (DLL) / $O(N)$ (SLL) | Optional | Round-robin schedulers, ring buffers |

Every valid acyclic list maintains two baseline invariants: `head` points to the first node (or `None` when empty), and the final node's `next` is `None`. In a DLL, bidirectional symmetry (`node.prev.next is node` and `node.next.prev is node`) must hold around every live node.

### 1. The Dummy (Sentinel) Node Invariant
Whenever the head node itself might be deleted, replaced, or reordered (merging two sorted lists, removing the $N$-th node from the end when $N = \text{length}$, reversing from `left = 1`, or deduplicating sorted runs), special-casing `head is None` or `head` updates duplicates logic and invites null-pointer bugs.

Prepending a temporary sentinel `dummy = ListNode(0, head)` guarantees that **every real node has a non-null predecessor** (`dummy` sits at index `-1`). You mutate `dummy.next` uniformly through `prev` and return `dummy.next` at the end. In a doubly linked list (such as `LRUCache`), keeping permanent sentinel `head` and `tail` nodes (`head.next = tail`, `tail.prev = head`) ensures that `_remove(node)` and `_insert_front(node)` execute in 2–4 unconditional lines with zero `if node.prev is None` branches.

### 2. Three-Pointer Reversal & Sublist Variants
Reversing a singly linked list in-place requires $O(1)$ extra space because we only need to redirect each node's `next` pointer backward to its predecessor `prev`. Notice what breaks if you immediately write `curr.next = prev`: the sole reference to the remaining suffix vanishes. Therefore, the loop invariant is strict:

1. Save the suffix anchor: `nxt = curr.next`.
2. Flip the pointer: `curr.next = prev`.
3. Advance both pointers forward: `prev = curr`, `curr = nxt`.

When `curr` reaches `None`, `prev` points to the new head. This exact mechanic drives three major follow-ups:
- **Range Reversal (`reverse_between(head, left, right)`):** Use `dummy` to walk `pre` to position `left - 1`, then perform `right - left` head-insertion splices moving `nxt = curr.next` directly behind `pre`.
- **Palindrome & Reorder List:** Split the list at the middle with fast/slow pointers, reverse the second half in-place, then compare (palindrome—and restore the second half afterward to avoid mutating the caller's list!) or interleave nodes alternately (reorder).
- **Reverse in K-Groups:** Pre-scan `k` steps ahead *before* reversing. If fewer than `k` nodes remain, return `head` untouched; otherwise reverse `k` nodes and wire the group's original `head` (now its tail!) to the result of the next group.

### 3. Fast/Slow Pointers & Floyd's Cycle Entry Proof
Advancing `slow` by 1 step and `fast` by 2 steps solves three problems in $O(1)$ space:
- **Middle of list:** `while fast and fast.next:` lands `slow` at the *second* middle node on even lengths (e.g., node index 2 in `[0, 1, 2, 3]`, ideal for splitting into palindrome halves). To stop at the *first* (left) middle—needed when cutting a list cleanly in Merge Sort—use `while fast.next and fast.next.next:`.
- **Remove $N$-th from end:** Advance `fast` by $N$ steps from `dummy` first, then move `slow` and `fast` together until `fast.next is None`; `slow` lands directly before the victim node.
- **Cycle detection & entry proof:** On an infinite loop, `fast` closes the distance to `slow` by $2 - 1 = 1$ node per step, so they must collide inside the cycle (always compare with `slow is fast`, never `slow == fast`, which breaks on duplicate values!).

Why does resetting `slow = head` and moving both pointers by 1 step locate the **exact cycle entry** $E$? Let:
- $F$ = number of edges from `head` to cycle entry $E$,
- $C$ = number of edges in the cycle,
- $k$ = number of edges from entry $E$ forward to the Phase 1 meeting node $M$ ($0 \le k < C$).

When `slow` enters $E$ at step $F$, `fast` is already inside the cycle, so `slow` travels at most $C - 1$ steps before `fast` catches it (before `slow` completes even one full lap). At collision $M$:
- `slow` traveled $d_s = F + k$ steps.
- `fast` traveled $d_f = 2 d_s = 2(F + k)$ steps, and also lapped `slow` by $m \ge 1$ full cycles: $d_f - d_s = mC$.

Equating the two gives the exact identity:

$$F + k = mC \implies F = mC - k = (m - 1)C + (C - k)$$

Notice what $(m - 1)C + (C - k)$ means geometrically: starting from meeting node $M$ (which is $k$ steps past $E$), walking $C - k$ steps forward lands directly at $E$, and walking $(m-1)$ additional full cycles still ends at $E$. Meanwhile, walking $F$ steps from `head` also lands at $E$. Therefore, advancing both pointers 1 step at a time from `head` and $M$ guarantees they meet at the cycle entry node $E$! (This same proof solves *Find the Duplicate Number* in $O(1)$ space by treating `nums[i]` as a `next` pointer from index `0`.)

### 4. DLL + HashMap Splice & Arbitrary-Pointer Deep Copy
When an interview requires $O(1)$ access by key *plus* $O(1)$ eviction/repositioning in usage order (**LRU Cache**), a singly linked list fails because deleting a middle node found via HashMap still needs its predecessor ($O(N)$ scan). Pairing a **HashMap (`key -> DLLNode`)** with a **sentinel-bounded DLL** gives $O(1)$ lookup and $O(1)$ unlink-and-reinsert at the MRU front. See [Design a Data Structure](12-design-a-data-structure.md) for the full composition playbook and LFU generalization.

For **Copy List with Random Pointer**, a HashMap `old -> clone` in two passes handles cycles/arbitrary jumps cleanly in $O(N)$ space; to achieve $O(1)$ extra space, interleave each clone right after its original (`A -> A' -> B -> B'`), wire `A'.random = A.random.next`, then unweave the two chains. For **Intersection of Two Lists**, walking pointer `pA` over `A` then `B` and `pB` over `B` then `A` equalizes total distance ($|A| + |B|$) so both meet at the intersection node (or simultaneously hit `None`).

---

## 3. Worked Step-by-Step Trace

### Part A: Floyd's Cycle Detection & Entry Point (`F = C - k`)

Consider a 6-node list `0 -> 1 -> 2 -> 3 -> 4 -> 5 -> (back to 2)`.
- Non-cycle tail length: $F = 2$ (`0 -> 1 -> 2`, entry $E = 2$).
- Cycle length: $C = 4$ (`2 -> 3 -> 4 -> 5 -> 2`).

**Phase 1 (Find Meeting Point $M$):** Start `slow = 0, fast = 0`.

| Step | `slow` (`+1`) | `fast` (`+2`) | Relation inside Cycle |
|---|---|---|---|
| `0` | `0` | `0` | Both at `head` |
| `1` | `1` | `2` | `fast` reaches entry $E = 2$ |
| `2` | `2` | `4` | `slow` enters $E = 2$; `fast` at $2 + 2 = 4$ |
| `3` | `3` | `2` | `fast` steps `4 -> 5 -> 2` |
| `4` | `4` | `4` | **Collision at $M = 4$** (`slow is fast`) |

Verify the proof: meeting node $M = 4$ is $k = 2$ steps past entry $E = 2$ (`2 -> 3 -> 4`). Indeed, $C - k = 4 - 2 = 2 = F$!

**Phase 2 (Locate Entry $E$):** Reset `slow = 0` (`head`), keep `fast = 4` ($M$), advance both by 1:

| Step | `slow` (`+1` from `head`) | `fast` (`+1` from $M$) | Status |
|---|---|---|---|
| `0` | `0` | `4` | Distance to $E$: both $2$ steps |
| `1` | `1` | `5` | One step left |
| `2` | `2` | `2` | **Meet at $E = 2$** (`slow is fast`) $\to$ return `2` |

### Part B: Three-Pointer Reversal & DLL Sentinel Splice

Reversing `1 -> 2 -> 3 -> None` (`prev = None`, `curr = 1`):

| Iteration | `nxt = curr.next` | `curr.next = prev` (rewired state) | `prev, curr = curr, nxt` |
|---|---|---|---|
| `1` | `nxt = 2` | `1 -> None` (and `2 -> 3 -> None` via `nxt`) | `prev = 1`, `curr = 2` |
| `2` | `nxt = 3` | `2 -> 1 -> None` (and `3 -> None` via `nxt`) | `prev = 2`, `curr = 3` |
| `3` | `nxt = None` | `3 -> 2 -> 1 -> None` | `prev = 3`, `curr = None` $\to$ return `3` |

In a sentinel-bounded DLL (`H <-> A <-> B <-> T`), promoting `B` to front on `get(B)`:
1. `_remove(B)`: `B.prev.next = B.next` (`A.next = T`) and `B.next.prev = B.prev` (`T.prev = A`) $\implies$ `H <-> A <-> T`.
2. `_insert_front(B)`: `B.next = H.next` (`B.next = A`), `B.prev = H`, `H.next.prev = B` (`A.prev = B`), `H.next = B` $\implies$ `H <-> B <-> A <-> T`. Notice `H.next.prev = B` runs *before* overwriting `H.next = B` so we do not lose `A`!

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations
from typing import Optional


class ListNode:
    def __init__(self, val: int = 0, nxt: Optional[ListNode] = None):
        self.val = val
        self.next = nxt


def reverse_list(head: Optional[ListNode]) -> Optional[ListNode]:
    prev, curr = None, head
    while curr:
        nxt = curr.next  # Save remainder before cutting link
        curr.next = prev
        prev, curr = curr, nxt
    return prev


def reverse_between(head: Optional[ListNode], left: int, right: int) -> Optional[ListNode]:
    dummy = ListNode(0, head)
    pre = dummy
    for _ in range(left - 1):
        pre = pre.next
    curr = pre.next
    for _ in range(right - left):
        nxt = curr.next
        curr.next = nxt.next
        nxt.next = pre.next
        pre.next = nxt
    return dummy.next


def reverse_k_group(head: Optional[ListNode], k: int) -> Optional[ListNode]:
    dummy = ListNode(0, head)
    group_prev = dummy
    while True:
        kth = group_prev
        for _ in range(k):
            kth = kth.next
            if not kth:
                return dummy.next  # Fewer than k nodes left; leave intact
        group_next = kth.next
        prev, curr = group_next, group_prev.next
        while curr is not group_next:
            nxt = curr.next
            curr.next = prev
            prev, curr = curr, nxt
        old_head = group_prev.next
        group_prev.next = kth
        group_prev = old_head


def find_middle(head: Optional[ListNode], left_bias: bool = False) -> Optional[ListNode]:
    if not head:
        return None
    slow = fast = head
    if left_bias:
        while fast.next and fast.next.next:
            slow = slow.next
            fast = fast.next.next
    else:
        while fast and fast.next:
            slow = slow.next
            fast = fast.next.next
    return slow


def detect_cycle_entry(head: Optional[ListNode]) -> Optional[ListNode]:
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:  # Identity check, never ==
            break
    else:
        return None
    slow = head
    while slow is not fast:
        slow = slow.next
        fast = fast.next
    return slow


def merge_two_lists(l1: Optional[ListNode], l2: Optional[ListNode]) -> Optional[ListNode]:
    dummy = tail = ListNode()
    while l1 and l2:
        if l1.val <= l2.val:
            tail.next, l1 = l1, l1.next
        else:
            tail.next, l2 = l2, l2.next
        tail = tail.next
    tail.next = l1 or l2
    return dummy.next


class DLLNode:
    __slots__ = ("key", "val", "prev", "next")

    def __init__(self, key: int = 0, val: int = 0):
        self.key = key
        self.val = val
        self.prev: Optional[DLLNode] = None
        self.next: Optional[DLLNode] = None


class LRUCache:
    def __init__(self, capacity: int):
        self.cap = capacity
        self.cache: dict[int, DLLNode] = {}
        self.head, self.tail = DLLNode(), DLLNode()
        self.head.next, self.tail.prev = self.tail, self.head

    def _remove(self, node: DLLNode) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev

    def _insert_front(self, node: DLLNode) -> None:
        node.next = self.head.next
        node.prev = self.head
        self.head.next.prev = node  # Wire old front's prev BEFORE overwriting head.next
        self.head.next = node

    def get(self, key: int) -> int:
        if key not in self.cache:
            return -1
        node = self.cache[key]
        self._remove(node)
        self._insert_front(node)
        return node.val

    def put(self, key: int, value: int) -> None:
        if self.cap <= 0:
            return
        if key in self.cache:
            node = self.cache[key]
            node.val = value
            self._remove(node)
            self._insert_front(node)
            return
        if len(self.cache) == self.cap:
            lru = self.tail.prev
            self._remove(lru)
            del self.cache[lru.key]
        node = DLLNode(key, value)
        self.cache[key] = node
        self._insert_front(node)
```

For full problem walkthroughs and runnable benchmarks, see [Linked List Practice](../04-practice/data-structures/07-linked-list.md), [Lab 02: Stacks, Deques, Linked Lists & LRU](../labs/02_stack_deque_linkedlist_lru.py), and [Linked List Solutions Archive](../solutions/Data_Structures/2.%20Linked%20list/readme.md).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Cutting link before saving `nxt`** | Rest of list silently drops after node 1 | `curr.next = prev` runs before `nxt = curr.next` | Always read `nxt = curr.next` as line 1 of loop |
| **Value equality in Floyd's** | False cycle on duplicate node values | Checking `slow == fast` instead of identity | Use `slow is fast` in Python (`==` checks refs in C++/Java) |
| **Head mutation without dummy** | `NoneType` error or wrong head on `left=1` / delete head | Special-casing `head` inconsistently | Anchor with `dummy = ListNode(0, head)` and return `dummy.next` |
| **Wrong middle bias** | Infinite recursion in Merge Sort on 2-node list `[1, 2]` | `while fast and fast.next` returns node `2`, so left half stays `[1, 2]` | Use `while fast.next and fast.next.next` (`left_bias=True`) and cut `mid.next = None` |
| **Palindrome side effect** | Caller's original list stays reversed/severed | Forgot to restore second half after comparing | Call `reverse_list(second_half)` before returning result |
| **DLL pointer corruption** | Loop or orphaned node in `LRUCache` | Updating `head.next = node` before `head.next.prev = node` | Follow strict order: wire `node` first, then `head.next.prev`, then `head.next` |
| **Recursive K-group overflow** | `RecursionError` when $N = 10^5, k = 2$ | Recursion depth $N/k$ exceeds Python's 1000-frame limit | Use iterative `group_prev` loop shown above ($O(1)$ space) |

**What breaks first in interviews:** Candidates skip drawing a 2-node list (`[1, 2]`) and an empty/1-node list (`[]`, `[1]`). In `Merge Sort` on `[1, 2]`, right-biased `find_middle` fails to split the list and loops infinitely; in `Remove Nth From End`, removing the first node (`N = length`) crashes unless `slow` started on `dummy`.

---

## 6. Interview Angles

### Q1 (Easy): Why do we use a dummy head node, and how does `find_middle` differ between Palindrome Linked List and Merge Sort on a Linked List?
**Answer:** A dummy head (`dummy.next = head`) guarantees that even the real head has a non-null predecessor, eliminating special branches when deleting the head, merging empty lists, or reversing from index 1. For `find_middle`, a 2-node list `[1, 2]` exposes the bias: `while fast and fast.next` stops at `2` (the second middle), which cleanly starts the second half for a palindrome check or Reorder List, whereas Merge Sort must stop at `1` (the first/left middle via `while fast.next and fast.next.next`) so cutting `mid.next = None` splits `[1, 2]` into `[1]` and `[2]` instead of recursing infinitely on `[1, 2]`.

**Cross-questions to expect:**
- *Can you remove the Nth node from the end in one pass if $N$ equals the list length?* -> Yes: start both `slow` and `fast` at `dummy`, advance `fast` by $N$ steps, then walk until `fast.next is None`; `slow` stops at `dummy` right before the real head.
- *Why use iterative reversal instead of recursive reversal in production?* -> Recursive reversal consumes $O(N)$ call-stack frames and crashes with `RecursionError` in Python around $N \approx 1000$, whereas iterative reversal runs in $O(1)$ space.

**Trap:** Returning `head` instead of `dummy.next` at the end—if the head was deleted or swapped, returning `head` hands back a stale or severed node.

### Q2 (Medium): Prove why Floyd's Phase 2 finds the exact cycle entry node, and apply the same idea to "Find the Duplicate Number" in an immutable array.
**Answer:** Let $F$ be the head-to-entry distance, $C$ the cycle length, and $k$ the entry-to-meeting distance in Phase 1. Since `fast` travels twice `slow`'s distance and laps `slow` by $m \ge 1$ cycles, $2(F + k) - (F + k) = mC$, giving $F = (m - 1)C + (C - k)$. Resetting one pointer to `head` (distance $F$ to entry) and stepping the other from the meeting point (distance $C - k$ forward to entry plus $m-1$ full loops) at speed 1 guarantees both collide at the cycle entry. In *Find the Duplicate Number* (`n + 1` integers in `[1, n]`), treating `i -> nums[i]` as a `next` pointer creates a functional graph where the repeated value has in-degree $\ge 2$ (the cycle entry) and index `0` has in-degree `0` (guaranteed outside the cycle).

**Cross-questions to expect:**
- *Could `slow` finish more than one lap inside the cycle before `fast` catches it?* -> No: when `slow` reaches entry $E$, `fast` is already inside the cycle at some gap $< C$, and the gap shrinks by 1 every step, so collision occurs within $< C$ steps.
- *What happens if you detect cycles with `slow == fast` instead of `slow is fast` in Python?* -> Two distinct `ListNode` objects with equal `.val` could falsely trigger if `__eq__` compares values.

**Trap:** Trying to start the Floyd array reduction from index `1` instead of `0`—values are in `[1, n]`, so `1` could already lie inside the cycle while `0` is guaranteed to be on the acyclic tail!

### Q3 (Hard): Why does an LRU Cache require a Doubly Linked List instead of a Singly Linked List, and how would you deep-copy a linked list with random pointers in $O(1)$ extra space?
**Answer:** In an LRU Cache, `get(key)` locates a node in the middle via the HashMap in $O(1)$ and must unlink it to move it to the MRU front. Unlinking a middle node in a singly linked list requires finding its predecessor (`prev.next = node.next`), which takes an $O(N)$ linear scan unless the node also stores `prev`—so a Doubly Linked List is mandatory to keep `get` and `put` strictly $O(1)$. For *Copy List with Random Pointer* without an $O(N)$ HashMap, interleave each clone right after its original (`A -> A' -> B -> B'`), assign `A'.random = A.random.next` (since every original's clone sits immediately at `.next`), and finally unweave the alternating nodes back into the original list and cloned list.

**Cross-questions to expect:**
- *How do you Merge K Sorted Lists without modifying `ListNode` to implement `__lt__`?* -> Push `(node.val, list_idx, node)` into `heapq`; the unique `list_idx` breaks value ties so Python never compares `ListNode` instances directly.
- *What changes if we evict by Least Frequently Used (LFU) instead of LRU?* -> One DLL is no longer enough; you partition nodes into per-frequency DLL buckets plus a `min_freq` tracker (covered in [Design a Data Structure](12-design-a-data-structure.md)).

**Trap:** Leaving the input list interleaved or failing to check `if orig.random:` before reading `orig.random.next` in the $O(1)$-space Random Pointer copy.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Linked lists trade $O(1)$ random access and cache locality for $O(1)$ pointer splicing at a known reference.
  - Anchor head-mutating operations with a **dummy sentinel**, save `nxt = curr.next` before reversing, and compare node pointers with `is`.
  - Floyd's Phase 2 works solely because $F = (m - 1)C + (C - k)$, matching head-to-entry and meeting-to-entry distances modulo $C$.
  - Pairing a **HashMap** (`$O(1)$` locate) with a **sentinel DLL** (`$O(1)$` unlink/move) is the blueprint for LRU caches and ordered eviction structures.
- **Next & Related Topics:**
  - Dual-structure composition, LFU caches, and concurrency sharding: [Design a Data Structure](12-design-a-data-structure.md)
  - Merging $K$ sorted lists with a min-heap: [Heaps & Priority Queues](10-heap.md)
  - Two-pointer patterns on contiguous arrays: [Two Pointers](../03-algorithms/02-two-pointers.md)
  - Practice problems & runnable lab: [Linked List Practice](../04-practice/data-structures/07-linked-list.md) · [Lab 02: Stacks, Deques, Linked Lists & LRU](../labs/02_stack_deque_linkedlist_lru.py)
