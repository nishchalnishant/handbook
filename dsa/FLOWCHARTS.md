---
module: "DSA Handbook"
topic: "Flowcharts"
subtopic: "10 Pattern Selection & Interview Debugging Decision Trees"
prerequisites: []
difficulty: "intermediate"
tags: ["flowcharts", "decision-trees", "pattern-selection", "debugging"]
status: "unread"
---

# DSA Flowcharts: Pattern Selection & Debugging Trees

Ten high-signal Mermaid decision trees to move from problem statement and constraints to the exact data structure, invariant, or bug fix under interview time pressure.

---

## 1. Problem Constraints & Input Shape $\to$ Core Pattern

```mermaid
flowchart TD
    Start["Read Problem Statement and Constraints"] --> NCheck{"What is input size N?"}
    NCheck -->|"N <= 20"| SmallN["Backtracking, Subsets, Permutations, or Bitmask DP"]
    NCheck -->|"N <= 1000"| MedN["O(N^2) or O(N^3) DP, Floyd-Warshall, or Pair Scan"]
    NCheck -->|"N >= 10^5"| LargeN{"What is the primary input structure?"}

    LargeN -->|"Array or String"| Seq["See Tree 2 (Subarray) or Tree 3 (Sorted / Search)"]
    LargeN -->|"Linked List or Stream"| Ptr["See Tree 4 (List, Stack, Deque) or Tree 9 (Design DS)"]
    LargeN -->|"Tree or Hierarchy"| TreeP["See Tree 5 (Tree / BST / Trie)"]
    LargeN -->|"Graph or Grid"| GraphP["See Tree 6 (Shortest Path, Topo, MST, DSU)"]
    LargeN -->|"Optimal Choices or Counting"| OptP{"Does Greedy pass a 3-element counterexample?"}
    OptP -->|"Yes (Exchange Proof)"| Greedy["Sort + Sweep Line or Dynamic Heap Greedy"]
    OptP -->|"No (Overlapping Subproblems)"| DP["See Tree 8 (Dynamic Programming)"]
```

---

## 2. Subarray / Substring: Fixed Window vs. Variable Window vs. Prefix Sum vs. Kadane

```mermaid
flowchart TD
    Start["Contiguous Subarray or Substring Problem"] --> Q1{"Is window length K fixed?"}
    Q1 -->|"Yes"| Q1A{"Need window extreme (min/max) or sum/count?"}
    Q1A -->|"Sum / Frequency"| FixedWin["Fixed Sliding Window O(N)"]
    Q1A -->|"Min / Max"| MonoDQ["Monotonic Deque (Store Indices) O(N)"]

    Q1 -->|"No (Variable Length)"| Q2{"Are all numbers >= 0 or is window validity monotone?"}
    Q2 -->|"Yes"| Q2A{"Looking for 'exact K' distinct or count?"}
    Q2A -->|"Longest / Shortest valid"| VarWin["Variable Sliding Window O(N)"]
    Q2A -->|"Exactly K"| AtMost["atMost(K) - atMost(K - 1)"]

    Q2 -->|"No (Negatives Present)"| Q3{"Optimization (max sum) or exact target sum?"}
    Q3 -->|"Max / Min Subarray Sum"| Kadane["Kadane's Algorithm (Reset on Negative Prefix)"]
    Q3 -->|"Count / Longest == Target"| PrefMap["Prefix Sum + HashMap (Seed {0: 1} or {0: -1})"]
```

---

## 3. Sorted / Search Space: Exact BS vs. Bounds vs. Rotated vs. BS on Answer

```mermaid
flowchart TD
    Start["Monotonicity or Sorted Array Detected"] --> Q1{"Are we searching an explicit array or an answer range?"}
    Q1 -->|"Answer Range (Min Max / Max Min)"| BSAnn["Binary Search on Answer + O(N) Greedy check(mid)"]
    Q1 -->|"Explicit Array"| Q2{"Is the array cleanly sorted or rotated / bitonic?"}
    Q2 -->|"Rotated or Peak"| Rot["Identify Which Half Is Sorted or Slope Direction"]
    Q2 -->|"Cleanly Sorted"| Q3{"Need exact match or first/last boundary?"}
    Q3 -->|"Exact Match Only"| Exact["Closed [lo, hi] with while lo <= hi and mid +/- 1"]
    Q3 -->|"First True (Lower Bound)"| LB["Convergent lo < hi with hi = mid, mid = (lo + hi) // 2"]
    Q3 -->|"Last True (Upper Bound)"| UB["Convergent lo < hi with lo = mid, mid = (lo + hi + 1) // 2"]
```

---

## 4. Linked List & Stack / Deque Selection

```mermaid
flowchart TD
    Start["Linear Pointers, Parentheses, Next Greater, or List"] --> Q1{"Is the input a Linked List?"}
    Q1 -->|"Yes"| Q1A{"Cycle, midpoint, or structural rewiring?"}
    Q1A -->|"Cycle / Midpoint / K-th from end"| FastSlow["Slow/Fast Pointers (Reset to head for Floyd Entry)"]
    Q1A -->|"Reverse / Merge / Reorder / Delete Head"| Dummy["Dummy Sentinel Node + Save nxt = curr.next"]

    Q1 -->|"No (Array / Sequence)"| Q2{"Need 'Next Greater/Smaller' or Span?"}
    Q2 -->|"Yes"| MonoStack["Monotonic Stack (Push Indices, Pop Violators)"]
    Q2 -->|"No"| Q3{"Need FIFO, BFS frontier, or both-end expiry?"}
    Q3 -->|"Nested Pairs / Undo / Parsing"| Stack["LIFO Stack (Guard empty before peek/pop)"]
    Q3 -->|"Sliding Max/Min or BFS"| Deque["collections.deque (O(1) popleft and pop)"]
```

---

## 5. Tree Problem: BFS vs. Post-Order Contract vs. BST Bounds vs. Trie

```mermaid
flowchart TD
    Start["Tree, BST, or String Prefix Hierarchy"] --> Q1{"Prefix matching or bitwise XOR max on keys?"}
    Q1 -->|"Yes"| Trie["Prefix Trie or MSB-to-LSB Bitwise Trie"]
    Q1 -->|"No"| Q2{"Need level-by-level distance, right view, or min depth?"}
    Q2 -->|"Yes"| BFS["BFS Queue with len(q) Level Snapshot"]
    Q2 -->|"No"| Q3{"Is it a Binary Search Tree (BST)?"}
    Q3 -->|"Yes (Order / K-th / Range)"| Inorder["Inorder Traversal (Sorted) or Global (lo, hi) Bounds"]
    Q3 -->|"No (General Binary Tree)"| Q4{"Can node answer be computed purely from children?"}
    Q4 -->|"Yes (Height, Diameter, Max Path, LCA)"| PostOrder["Post-Order Return Contract (Single Arm Up vs Global Fork)"]
    Q4 -->|"No (Path Sum from Root, Ancestor State)"| PreOrder["Pre-Order Top-Down State Passing"]
```

---

## 6. Graph Traversal & Shortest Path Selection

```mermaid
flowchart TD
    Start["Graph or Grid Problem"] --> Q1{"Only connectivity, components, or dynamic edge union?"}
    Q1 -->|"Yes (Undirected)"| DSU["Disjoint Set Union (Path Compression + Rank/Size)"]
    Q1 -->|"No"| Q2{"Need dependency ordering on a DAG?"}
    Q2 -->|"Yes"| Topo["Kahn's BFS (Indegree == 0) or 3-Color DFS Cycle Check"]
    Q2 -->|"No"| Q3{"Minimum Spanning Tree (connect all nodes min cost)?"}
    Q3 -->|"Yes"| MST["Sparse: Kruskal + DSU | Dense: Unindexed Prim"]
    Q3 -->|"No (Shortest Path)"| W{"What are the edge weights?"}

    W -->|"Unweighted (All == 1)"| BFS["BFS (Mark Visited on Enqueue; Seed All Sources = 0)"]
    W -->|"Binary {0, 1}"| ZeroOne["0-1 BFS with Deque (0 -> appendleft, 1 -> append)"]
    W -->|"Non-Negative (w >= 0)"| Dijk["Dijkstra Min-Heap (Skip Stale: if d > dist[u]: continue)"]
    W -->|"Negative Weights or <= K Hops"| BF["Bellman-Ford (Copy prev = dist[:] for K-Hop Cap)"]
    W -->|"All-Pairs and V <= 400"| FW["Floyd-Warshall (k Loop Outermost)"]
```

---

## 7. Recursion & Backtracking Decision Tree

```mermaid
flowchart TD
    Start["Combinatorial Search or Exhaustive Configuration"] --> Q1{"Do subproblems repeat identical (idx, state)?"}
    Q1 -->|"Yes (Count or Optimal Value)"| Memo["Convert to Memoized Recursion / DP (See Tree 8)"]
    Q1 -->|"No (Enumerate All Valid Paths)"| Q2{"Order matters (Permutations) or Order-independent?"}

    Q2 -->|"Order Matters"| Perm["Track used[] Boolean Array; Loop i from 0..N-1"]
    Q2 -->|"Order Independent (Subsets / Combinations)"| Comb["Pass start Index; Recurse (i + 1) or (i) if Reusable"]

    Perm --> Dup1{"Input has duplicates?"}
    Dup1 -->|"Yes"| Guard1["Sort First + Skip if i > 0 and nums[i] == nums[i-1] and not used[i-1]"]
    Dup1 -->|"No"| Copy1["Snapshot path[:] at Goal + Unchoose on Return"]

    Comb --> Dup2{"Input has duplicates?"}
    Dup2 -->|"Yes"| Guard2["Sort First + Skip if i > start and nums[i] == nums[i-1]"]
    Dup2 -->|"No"| Copy2["Snapshot path[:] at Goal + Prune Infeasible Branches Early"]
```

---

## 8. Dynamic Programming Pattern Selection

```mermaid
flowchart TD
    Start["Overlapping Subproblems + Optimal Substructure"] --> Shape{"What is the state shape?"}
    Shape -->|"1D Sequence / Choices"| Lin["Linear DP (House Robber, Jump, Decode Ways)"]
    Shape -->|"Target Capacity / Sum"| Knap{"Can each item be reused?"}
    Knap -->|"At Most Once (0/1)"| K01["0/1 Knapsack: Loop Capacity Backward (W -> w)"]
    Knap -->|"Unlimited (Unbounded)"| KUnb["Unbounded: Loop Capacity Forward (w -> W)"]

    Shape -->|"Two Sequences (A[i], B[j])"| TwoSeq["2D Grid DP (LCS, Edit Distance, Regex Matching)"]
    Shape -->|"Subarray [i..j] Merge Cost"| IntDP["Interval DP: Loop Length L = 2..N, Split k in i..j-1"]
    Shape -->|"Tree Subtree Choices"| TreeDP["Post-Order Tree DP Returning State Tuple (Take, Skip)"]
    Shape -->|"Small Set N <= 20"| BitDP["Bitmask DP: dp[mask][last] (Submask Loop O(3^N))"]
    Shape -->|"Longest Increasing Subseq."| LIS["Patience Sorting + bisect_left O(N log N) for Length"]
```

---

## 9. Design-a-Data-Structure Composition Matrix

```mermaid
flowchart TD
    Start["Design Custom DS with O(1) or O(log N) Ops"] --> Ops{"Which operations bottleneck?"}
    Ops -->|"O(1) Insert, Delete, GetRandom"| SwapLast["HashMap (val -> idx) + Dynamic Array (Swap with Last)"]
    Ops -->|"O(1) Get, Put, Recency Evict (LRU)"| DLLMap["HashMap (key -> Node) + Sentinel Doubly Linked List"]
    Ops -->|"O(1) LFU Evict or All O(1) Inc/Dec"| FreqDLL["Key Map + Freq-Bucket DLL Map + min_freq Pointer"]
    Ops -->|"Update/Delete + Stream Min/Max"| LazyHeap["HashMap (Current Truth) + Heap + Delayed Delete Counter"]
    Ops -->|"Snapshot / Time-Travel KV"| TimeKV["HashMap (key -> [(ts, val)]) + bisect_right"]
    Ops -->|"Weighted Random Pick / Range Sum"| PrefBin["Prefix Sum Array + bisect_right (or Fenwick if Mutable)"]
```

---

## 10. WA / TLE / RecursionError Interview Debugging Tree

```mermaid
flowchart TD
    Fail["Code Fails Test Case or Hits Limit"] --> Type{"What is the failure mode?"}
    Type -->|"TLE (Time Limit Exceeded)"| TLE{"Check complexity vs N"}
    TLE -->|"Hidden O(N) inside loop"| PyTrap["Fix list.pop(0), s += ch, or slicing inside recursion"]
    TLE -->|"Algorithmic complexity too high"| AlgFix["Missing visited-on-enqueue, Dijkstra stale skip, or DP memo"]

    Type -->|"RecursionError / Stack Overflow"| Rec["Base case unreachable, cycle without visited, or N > 1000 chain -> Iterative"]

    Type -->|"WA (Wrong Answer)"| WA{"Narrow down symptom"}
    WA -->|"Off-by-one / Infinite Loop"| LoopFix["Check lo < hi vs lo <= hi, mid rounding, or 1-index BIT (0 & -0)"]
    WA -->|"Works on positive, fails negative"| NegFix["Check int(a/b) vs //, Kadane init -inf, or Sliding Window -> Prefix Map"]
    WA -->|"State leaks across cases / paths"| MutFix["Forgot path.pop(), shallow [[0]*n]*m copy, or @lru_cache clear"]
    WA -->|"Greedy fails on 3-item example"| GrFix["Greedy choice blocks global opt -> Switch to Heap or DP"]
```
