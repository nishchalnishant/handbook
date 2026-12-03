---
module: "02 — Data Structures"
topic: "Trees & Binary Search Trees"
subtopic: "Return-Value Contracts, Tree DP, BST Bounds, Morris O(1) Traversal, Binary Lifting LCA, Serialization"
prerequisites: ["05-stack.md", "06-queue.md", "../03-algorithms/05-recursion.md"]
difficulty: "intermediate"
tags: ["tree", "binary-tree", "bst", "lca", "tree-dp", "morris-traversal", "binary-lifting"]
status: "unread"
---
# Trees & Binary Search Trees

```mermaid
flowchart TB
    ROOT["Tree Problem"] --> Q{"What does the answer depend on?"}
    Q -->|"Subtree aggregation or path"| DP["Post-Order Return-Value Contract"]
    Q -->|"Sorted order or range bounds"| BST["BST Invariant: Pass (lo, hi) or Inorder"]
    Q -->|"Level-by-level or min depth"| BFS["Level-Order BFS (snapshot queue size)"]
    Q -->|"O(1) extra space traversal"| MORRIS["Morris Threading (pred.right -> curr)"]
    Q -->|"Q ancestor queries on static tree"| LIFT["Binary Lifting: up[u][j] = 2^j ancestor"]

    DP --> NOTE1["Separate: arm returned up vs bent path global"]
    BST --> NOTE2["Never check only direct children"]
    MORRIS --> NOTE3["Temporary mutation restored on 2nd visit"]
```

## 1. The Problem & Intuition

Flat arrays and linked lists model sequences, where every element has at most one successor. They break the instant data is **hierarchical** (file systems, DOM trees, syntax ASTs, org charts) or when you need **both** sorted ordering and fast dynamic updates: a sorted array pays $O(N)$ shifting per insertion, while a linked list pays $O(N)$ traversal to search.

A **tree** is a connected, acyclic graph with a designated root, which guarantees two structural invariants: every non-root node has **exactly one parent**, and there is a **unique simple path** between any two nodes. In a **Binary Search Tree (BST)**, enforcing `all left < node.val < all right` lets each comparison discard half the remaining tree in $O(h)$ steps—giving $O(\log N)$ search, insert, and delete when balanced.

Why do candidates freeze on tree problems? Because they try to trace the entire call stack inside their head. The mental unlock is the **Return-Value Contract**: write code for **one node**, explicitly state what a recursive call *returns* to its parent (a height, a single-arm gain, a `(rob, skip)` tuple, or a found target), and trust recursion to fulfill that exact contract on `node.left` and `node.right`.

---

## 2. First-Principles Mechanics & Invariants

### 1. Traversals & The Return-Value Contract (Tree DP)
Every tree algorithm maps to one of four traversal contracts:

| Pattern | Order / Mechanism | Time & Stack Space | Primary Job |
|---|---|---|---|
| **Pre-order** (`Root, L, R`) | Top-down state passing | $O(N)$ time, $O(h)$ stack | Bounds checking `(lo, hi)`, path prefix sums, serialization |
| **In-order** (`L, Root, R`) | Sorted BST stream | $O(N)$ time, $O(h)$ stack | Kth smallest, Recover BST, BST $\to$ sorted list |
| **Post-order** (`L, R, Root`) | Bottom-up synthesis | $O(N)$ time, $O(h)$ stack | Height, Diameter, Max Path Sum, LCA, Tree DP |
| **Level-order (BFS)** | Queue + `len(q)` snapshot | $O(N)$ time, $O(W)$ queue | Shortest depth, right-side view, zigzag, vertical order |

In **Tree DP** (Bottom-Up Post-Order), bugs occur when a single node's local decision differs from what it is allowed to expose to its parent:
- **Path / Diameter problems:** A path passing *through* `node` can combine both `left` and `right` subtrees (`node.val + left_gain + right_gain`, updating a global optimum). However, a path extending *upward* to `node.parent` can choose **only one arm** (`node.val + max(left_gain, right_gain)`), because a simple path cannot fork at a parent! Drop negative branches via `max(0, gain)`.
- **Paired / Multi-State Returns:** When a parent's choice depends on whether a child was chosen (e.g., *House Robber III* where adjacent nodes cannot both be robbed), return a **tuple `(rob_node, skip_node)`** instead of a single scalar. For *Binary Tree Cameras*, return a 3-state enum (`0 = needs camera`, `1 = has camera`, `2 = covered`) and place cameras greedily on parents of uncovered leaves.

### 2. BST Global Bounds & Self-Balancing Trees
The #1 BST bug is checking only `node.left.val < node.val < node.right.val`. Consider root `10` with right child `15`, whose left child is `6`: locally `6 < 15`, yet `6` sits in `10`'s right subtree, violating the BST property. Every node must satisfy a **global interval `(lo, hi)`** inherited from all ancestors: recursing left tightens the upper bound to `(lo, node.val)`, and recursing right tightens the lower bound to `(node.val, hi)`.

Balanced trees (AVL with strict $|\text{balance}| \le 1$, Red-Black trees powering `TreeMap`/`std::map` with $O(\log N)$ amortized rotations, and wide-branching B-Trees on disk) guarantee $h = O(\log N)$. Without self-balancing, sorted insertions degenerate a BST into a linked list of height $h = N$, turning every $O(h)$ operation into $O(N)$ and risking Python's 1000-frame recursion limit.

### 3. Morris Traversal — $O(1)$ Auxiliary Space
Recursion and explicit-stack DFS both require $O(h)$ space solely to remember the return address after finishing a left subtree. **Morris Traversal** eliminates that stack by temporarily borrowing the `None` right pointer of a node's **inorder predecessor** (the rightmost node of `curr.left`):

1. If `curr.left is None`, visit `curr` and step to `curr.right`.
2. Otherwise, walk to `pred`, the rightmost node in `curr.left` (stopping before `pred.right is curr`):
   - **First visit (`pred.right is None`):** Thread `pred.right = curr` so we can return later, then descend `curr = curr.left`. (*Preorder* records `curr.val` here, before descending left.)
   - **Second visit (`pred.right is curr`):** Left subtree is complete! Cut the thread (`pred.right = None`) to restore the original tree, visit `curr` (*Inorder* records `curr.val` here), and step `curr = curr.right`.

Why is Morris $O(N)$ time and not $O(N \log N)$? Each node's left subtree's right spine is walked at most twice (once to create the thread, once to remove it), and across the entire binary tree these right spines are **edge-disjoint**—so total pointer steps across all edges cannot exceed $3N$.

### 4. LCA: Single-Query Post-Order vs Multi-Query Binary Lifting
- **Single-query Binary Tree LCA:** Post-order returns `root` if `root is p or root is q`; if both `left` and `right` calls return non-null, `p` and `q` split across subtrees, so `root` is the LCA; otherwise bubble up whichever side is non-null. *(Note: assumes both `p` and `q` exist in the tree; track a boolean match count if either could be absent.)* In a BST, exploit ordering in $O(h)$ time and $O(1)$ space by walking left if both `< root.val`, right if both `> root.val`, and stopping at divergence.
- **Multi-Query Static LCA (Binary Lifting):** Answering $Q = 10^5$ LCA queries on an $N = 10^5$ tree via $O(N)$ DFS each time takes $O(NQ) = 10^{10}$ operations (TLE). **Binary Lifting** precomputes `up[u][j]` = the $2^j$-th ancestor of node `u` ($0 \le j \le \lfloor \log_2 N \rfloor$) via dynamic programming:

$$\text{up}[u][0] = \text{parent}[u], \qquad \text{up}[u][j] = \text{up}\big[\text{up}[u][j-1]\big][j-1]$$

To answer `lca(u, v)` in $O(\log N)$:
1. Equalize depths by lifting the deeper node `u` upward by `diff = depth[u] - depth[v]` using set bits of `diff`.
2. If `u == v`, return `u`.
3. Otherwise, scan $j$ from `LOG - 1` down to `0`: whenever `up[u][j] != up[v][j]`, jump both up simultaneously (`u = up[u][j]`, `v = up[v][j]`). After the loop, `u` and `v` sit just below their LCA, so return `up[u][0]`.

### 5. Serialization Uniqueness
Why do **Preorder + explicit null markers (`N`)** reconstruct a binary tree uniquely while **Inorder + null markers** fails? Inorder visits left, root, right—so two structurally distinct trees can emit identical sequences! For example, `root=1, right=2` and `root=2, left=1` both produce the exact same null-padded inorder string `"N,1,N,2,N"`. Preorder always places the root first before its entire left subtree and right subtree, making reconstruction via a sequential token iterator unambiguous in $O(N)$ time.

---

## 3. Worked Step-by-Step Trace

### Part A: Tree DP Return Contract (Max Path Sum)
Input tree: root `-10`, left `9`, right `20` (with `20.left = 15`, `20.right = 7`).

| Node Visited | Left Arm Gain | Right Arm Gain | Global `best` Update (Forked Path) | Value Returned to Parent (Single Arm) |
|---|---|---|---|---|
| `9` (leaf) | `0` | `0` | `max(-inf, 9 + 0 + 0) = 9` | `9 + max(0, 0) = 9` |
| `15` (leaf) | `0` | `0` | `max(9, 15 + 0 + 0) = 15` | `15` |
| `7` (leaf) | `0` | `0` | `max(15, 7 + 0 + 0) = 15` | `7` |
| `20` | `max(0, 15) = 15` | `max(0, 7) = 7` | `max(15, 20 + 15 + 7) = 42` | `20 + max(15, 7) = 35` *(NOT 42!)* |
| `-10` (root) | `max(0, 9) = 9` | `max(0, 35) = 35` | `max(42, -10 + 9 + 35) = 42` | `-10 + 35 = 25` (unused) |

Final answer: **`42`** (`15 -> 20 -> 7`). Notice why returning `42` from `20` would corrupt the path at `-10`: `-10 -> 20` cannot branch into *both* `15` and `7`.

### Part B: Morris Inorder Threading Trace
Tree: root `4`, `4.left = 2` (`2.left = 1, 2.right = 3`), `4.right = 5`.

| Step | `curr` | `pred` | Action | Output `res` | Active Temp Thread |
|---|---|---|---|---|---|
| `1` | `4` | `3` | `3.right` is `None` $\to$ thread `3.right = 4`, move `curr = 2` | `[]` | `3 -> 4` |
| `2` | `2` | `1` | `1.right` is `None` $\to$ thread `1.right = 2`, move `curr = 1` | `[]` | `3 -> 4`, `1 -> 2` |
| `3` | `1` | — | `1.left` is `None` $\to$ emit `1`, follow thread `curr = 2` | `[1]` | `3 -> 4`, `1 -> 2` |
| `4` | `2` | `1` | `1.right is 2` $\to$ cut `1.right = None`, emit `2`, `curr = 3` | `[1, 2]` | `3 -> 4` |
| `5` | `3` | — | `3.left` is `None` $\to$ emit `3`, follow thread `curr = 4` | `[1, 2, 3]` | `3 -> 4` |
| `6` | `4` | `3` | `3.right is 4` $\to$ cut `3.right = None`, emit `4`, `curr = 5` | `[1, 2, 3, 4]` | none (restored!) |
| `7` | `5` | — | `5.left` is `None` $\to$ emit `5`, `curr = None` | `[1, 2, 3, 4, 5]` | none |

### Part C: Binary Lifting LCA Trace
Tree rooted at `0`: `0 -> 1 -> 2 -> 4 -> 5`, and `1 -> 3`. Depths: `d[0]=0, d[1]=1, d[2]=2, d[3]=2, d[4]=3, d[5]=4`.
Parent table `up[u][0..2]`:
- `up[5] = [4, 2, 0]`, `up[4] = [2, 1, None]`, `up[3] = [1, 0, None]`, `up[2] = [1, 0, None]`.

Query `lca(5, 3)`:
1. `diff = depth[5] - depth[3] = 4 - 2 = 2` (binary `10`). Jump `5` by $2^1$: `u = up[5][1] = 2`. Now `depth[2] == depth[3] == 2`.
2. Scan `j = 2, 1, 0`:
   - `j=2`: `up[2][2] == up[3][2] == None` $\to$ skip.
   - `j=1`: `up[2][1] == 0 == up[3][1]` $\to$ skip (both already at or above LCA).
   - `j=0`: `up[2][0] = 1 == up[3][0] = 1` $\to$ skip.
3. Return `up[2][0] = 1`!

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations
from typing import Optional


class TreeNode:
    def __init__(self, val: int = 0, left: Optional[TreeNode] = None, right: Optional[TreeNode] = None):
        self.val = val
        self.left = left
        self.right = right


def max_path_sum(root: Optional[TreeNode]) -> int:
    best = float("-inf")

    def dfs(node: Optional[TreeNode]) -> int:
        nonlocal best
        if not node:
            return 0
        left_gain = max(0, dfs(node.left))
        right_gain = max(0, dfs(node.right))
        best = max(best, node.val + left_gain + right_gain)  # Forked path through node
        return node.val + max(left_gain, right_gain)         # Single arm up to parent

    dfs(root)
    return int(best)


def rob_house_tree(root: Optional[TreeNode]) -> int:
    def dfs(node: Optional[TreeNode]) -> tuple[int, int]:
        if not node:
            return 0, 0  # (rob_this, skip_this)
        l_rob, l_skip = dfs(node.left)
        r_rob, r_skip = dfs(node.right)
        return node.val + l_skip + r_skip, max(l_rob, l_skip) + max(r_rob, r_skip)

    return max(dfs(root))


def is_valid_bst(root: Optional[TreeNode], lo: float = float("-inf"), hi: float = float("inf")) -> bool:
    if not root:
        return True
    if not (lo < root.val < hi):
        return False
    return is_valid_bst(root.left, lo, root.val) and is_valid_bst(root.right, root.val, hi)


def kth_smallest_bst(root: Optional[TreeNode], k: int) -> int:
    stack: list[TreeNode] = []
    curr = root
    while stack or curr:
        while curr:
            stack.append(curr)
            curr = curr.left
        curr = stack.pop()
        k -= 1
        if k == 0:
            return curr.val
        curr = curr.right
    raise ValueError("k exceeds tree size")


def lowest_common_ancestor(root: Optional[TreeNode], p: TreeNode, q: TreeNode) -> Optional[TreeNode]:
    if not root or root is p or root is q:
        return root
    left = lowest_common_ancestor(root.left, p, q)
    right = lowest_common_ancestor(root.right, p, q)
    if left and right:
        return root
    return left or right


class BinaryLiftingLCA:
    def __init__(self, n: int, adj: list[list[int]], root: int = 0):
        self.log = max(1, n.bit_length())
        self.depth = [0] * n
        self.up = [[-1] * self.log for _ in range(n)]
        stack: list[tuple[int, int, int]] = [(root, -1, 0)]
        order: list[int] = []
        while stack:
            u, p, d = stack.pop()
            self.up[u][0] = p
            self.depth[u] = d
            order.append(u)
            for v in adj[u]:
                if v != p:
                    stack.append((v, u, d + 1))
        for j in range(1, self.log):
            for u in order:
                mid = self.up[u][j - 1]
                if mid != -1:
                    self.up[u][j] = self.up[mid][j - 1]

    def query(self, u: int, v: int) -> int:
        if self.depth[u] < self.depth[v]:
            u, v = v, u
        diff = self.depth[u] - self.depth[v]
        for j in range(self.log):
            if (diff >> j) & 1:
                u = self.up[u][j]
        if u == v:
            return u
        for j in range(self.log - 1, -1, -1):
            if self.up[u][j] != self.up[v][j]:
                u = self.up[u][j]
                v = self.up[v][j]
        return self.up[u][0]


def morris_inorder(root: Optional[TreeNode]) -> list[int]:
    result: list[int] = []
    curr = root
    while curr:
        if not curr.left:
            result.append(curr.val)
            curr = curr.right
        else:
            pred = curr.left
            while pred.right and pred.right is not curr:
                pred = pred.right
            if not pred.right:
                pred.right = curr
                curr = curr.left
            else:
                pred.right = None  # Restore tree before visiting
                result.append(curr.val)
                curr = curr.right
    return result


def iterative_postorder(root: Optional[TreeNode]) -> list[int]:
    result: list[int] = []
    stack: list[TreeNode] = []
    curr, last_visited = root, None
    while curr or stack:
        if curr:
            stack.append(curr)
            curr = curr.left
        else:
            peek = stack[-1]
            if peek.right and last_visited is not peek.right:
                curr = peek.right
            else:
                result.append(peek.val)
                last_visited = stack.pop()
    return result


def serialize(root: Optional[TreeNode]) -> str:
    out: list[str] = []

    def pre(node: Optional[TreeNode]) -> None:
        if not node:
            out.append("N")
            return
        out.append(str(node.val))
        pre(node.left)
        pre(node.right)

    pre(root)
    return ",".join(out)


def deserialize(data: str) -> Optional[TreeNode]:
    tokens = iter(data.split(","))

    def build() -> Optional[TreeNode]:
        tok = next(tokens)
        if tok == "N":
            return None
        node = TreeNode(int(tok))
        node.left = build()
        node.right = build()
        return node

    return build()
```

For full problem deep dives and runnable exercises, see [Tree Practice](../04-practice/data-structures/08-tree.md) and [Lab 03: Trees, Tries & Heaps](../labs/03_trees_tries_heaps.py).

---

## 5. Failure Modes, Edge Cases & Complexity Traps

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Local BST validation** | Accepts invalid BST where grandchild crosses ancestor bound | Checked only `left.val < node.val < right.val` | Pass `(lo, hi)` bounds recursively or verify strict inorder ascent |
| **Returning forked path in Tree DP** | Overcounts `max_path_sum` across branches | Returned `node.val + L + R` instead of `node.val + max(L, R)` | Separate global forked optimum from single-arm return value |
| **Skewed tree `RecursionError`** | Crashes at $N > 1000$ in Python | Linear chain depth $h = N$ overflows call stack | Switch to iterative stack traversal or BFS |
| **Missing `q` in Binary Tree LCA** | Returns `p` even when `q` is not in the tree | Short-circuit `if root is p: return root` never inspects `p`'s subtree | Track `(lca_node, count)` or verify both targets exist |
| **Breaking early out of Morris** | Tree pointers remain circularly threaded | Returned early (e.g., on `k == 0`) before unthreading `pred.right` | Complete the traversal or explicitly unthread on exit |
| **Dynamic queue length in BFS** | Merges adjacent tree levels | Iterated `while queue:` instead of snapshotting `len(queue)` | Snapshot `level_size = len(queue)` before inner loop |
| **1-stack postorder infinite loop** | Re-enters `peek.right` forever | Missing `last_visited` guard on right child | Check `if peek.right and last_visited is not peek.right:` |

**What breaks first in interviews:** Confusing **height** (max edges down to a leaf) with **depth** (edges from root down to a node), and forgetting negative values in *Max Path Sum* (initializing `best = 0` fails when every node in the tree is negative—always initialize `best = float("-inf")` and use `max(0, child)` only for optional branches).

---

## 6. Interview Angles

### Q1 (Easy): How do you validate a Binary Search Tree, and what happens if duplicate values are allowed?
**Answer:** Pass strict open bounds `(lo, hi)` down through a preorder recursion (`lo < node.val < hi`), narrowing to `(lo, node.val)` on the left and `(node.val, hi)` on the right—because every descendant, not just immediate children, must obey all ancestor constraints. Alternatively, an iterative inorder traversal must produce strictly increasing values. If duplicates are allowed on one side (say `left <= root < right`), tighten the inclusive vs strict inequality consistently across the `(lo, hi)` contract, because standard inorder alone can no longer distinguish `2` as a left child of `2` from `2` as a right child of `2`.

**Cross-questions to expect:**
- *If two nodes in a valid BST were accidentally swapped (Recover BST), how do you find them in $O(1)$ space?* -> Run Morris inorder traversal: the first time `prev.val > curr.val`, mark `first = prev` and `second = curr`; if a second inversion occurs later, overwrite `second = curr`, then swap `first.val` and `second.val`.
- *How do you compute Path Sum III (paths starting and ending anywhere downward)?* -> Maintain a running prefix-sum frequency map during preorder DFS (`count += freq[curr_sum - target]`) and **decrement** `freq[curr_sum]` on backtrack so sibling subtrees do not leak into each other.

**Trap:** Using `float("-inf")` as `prev` works for `Recover BST`, whereas validating only `node.left.val < node.val < node.right.val` is immediately rejected by an interviewer counterexample.

### Q2 (Medium): Explain the Return-Value Contract on Tree DP problems like Binary Tree Maximum Path Sum or House Robber III.
**Answer:** In Tree DP, each node finishes its children before computing its own state (post-order), and the key design step is choosing what minimal state tuple the parent needs. For *Maximum Path Sum*, a path passing through `node` may combine both `left` and `right` arms (`node.val + max(0, L) + max(0, R)`) to update a global maximum, but `node` may only return **one arm** (`node.val + max(0, L, R)`) to its parent because a simple path cannot split three ways. For *House Robber III*, returning a single scalar fails because the parent needs to know both choices separately—so each call returns `(rob_this, skip_this)`.

**Cross-questions to expect:**
- *How does Binary Tree Cameras extend the paired-return contract?* -> With 3 mutually exclusive states per subtree (`0 = uncovered`, `1 = has camera`, `2 = covered without camera`), letting us greedily install cameras at parents of `0`-children.
- *How do you compute the shortest path directions from `startValue` to `destValue` in a binary tree?* -> Either find their LCA and climb `'U'` from `start` then `'L'`/`'R'` down to `dest`, or generate root-to-node strings for both and strip their longest common prefix.

**Trap:** Forgetting `max(0, child_gain)` in Max Path Sum forces negative subtrees onto positive parents instead of terminating paths cleanly.

### Q3 (Hard): Prove why Morris Traversal runs in $O(N)$ time despite the inner `while` loop, and contrast single-query post-order LCA with Binary Lifting.
**Answer:** In Morris Traversal, finding the rightmost node `pred` of `curr.left` climbs along a chain of right pointers inside `curr.left`. Notice that each tree edge $(u, u.\text{right})$ belongs to the right spine of at most one ancestor's left subtree, so across the entire execution each edge is traversed at most twice by `pred` (threading and unthreading) plus once by `curr`—yielding $\le 3N = O(N)$ total steps in $O(1)$ space. For LCA, a single post-order DFS takes $O(N)$ per query; if an online service receives $Q = 10^5$ queries on a static tree of $N = 10^5$ nodes, **Binary Lifting** pays $O(N \log N)$ once to build `up[u][j]` ($2^j$-th ancestors) and answers every `lca(u, v)` query in $O(\log N)$ by equalizing depths and jumping both pointers downward from $j = \lfloor \log_2 N \rfloor$ to $0$.

**Cross-questions to expect:**
- *What if the tree is mutated after serialization—why does Preorder + null markers succeed where Inorder + null markers fails?* -> Preorder identifies the root first before its left and right blocks; Inorder + nulls yields identical sequences for distinct shapes like `root=1, right=2` and `root=2, left=1` (`N,1,N,2,N`).
- *How do you find all nodes at distance $K$ from a target node in a binary tree?* -> Build a `parent` map via one BFS/DFS pass, converting the tree into an undirected graph, then run BFS outward from `target` with a `visited` set up to layer $K$.

**Trap:** Calling `sys.exit` or returning early inside Morris Traversal (e.g., exiting `kth_smallest` once `k == 0`) leaves temporary `pred.right` cycles dangling in the caller's tree! Always unthread or finish the loop if mutating a shared tree.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Define the **Return-Value Contract** for one node first—separate what is returned upward (single arm / state tuple) from what updates a global optimum.
  - Validate BSTs with global `(lo, hi)` ancestor bounds; never rely on immediate child comparisons alone.
  - Use **Morris threading** for $O(1)$-space $O(N)$-time traversals, **1-stack `last_visited`** for iterative post-order, and **Binary Lifting** when answering $Q$ LCA queries on a static tree.
  - Preorder (or postorder) with explicit null markers guarantees lossless tree serialization; inorder does not.
- **Next & Related Topics:**
  - Generalizing trees with cycles & multiple parents: [Graphs — Representations & Core Traversals](11-graphs.md)
  - Character-indexed prefix trees: [Tries (Prefix & Bitwise Trees)](09-trie.md)
  - Mastering recursion contracts & Tree DP: [Recursion & Call-Stack Contracts](../03-algorithms/05-recursion.md) · [Dynamic Programming](../03-algorithms/08-dynamic-programming.md)
  - Practice problems & runnable lab: [Tree Practice](../04-practice/data-structures/08-tree.md) · [Lab 03: Trees, Tries & Heaps](../labs/03_trees_tries_heaps.py)
