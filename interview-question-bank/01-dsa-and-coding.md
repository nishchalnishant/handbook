---
module: "Interview Question Bank"
topic: "Revision Questions"
subtopic: "DSA and coding: patterns, approach, complexity"
prerequisites: ["README.md"]
difficulty: "intermediate"
tags: ["interview-prep", "dsa", "coding-round", "question-bank"]
status: "unread"
---
# 1. DSA and coding

How to use this: for each problem, say the pattern out loud first, then the approach and complexity, before you look. Most AI engineering loops at senior level have one or two coding rounds at LeetCode medium, sometimes one hard. ★ means asked very often.

Every pattern has a deeper write-up elsewhere in the handbook: [pattern sheet](../dsa/05-review/01-pattern-sheet.md), [ladders](../dsa/05-review/02-ladders.md), and the [algorithms folder](../dsa/03-algorithms/README.md).

## How to run a coding round (say this structure every time)
1. Restate the problem and confirm input size, edge cases (empty, duplicates, negatives), and output format.
2. Give the brute force and its complexity in one line.
3. Name the pattern and the invariant that makes it faster.
4. Code it cleanly with good names. Talk while you code.
5. Dry-run on a small example, then edge cases. State final time and space.

## A. Arrays, hashing and prefix sums

**Q1 [Easy] ★ Two Sum.** Hash map from value to index; for each x, check if target − x is in the map before inserting x. O(n) time, O(n) space. Follow-up: sorted input → two pointers, O(1) space.

**Q2 [Medium] ★ Subarray Sum Equals K.** Prefix sum with a count map: answer += count[prefix − k]; start the map with {0: 1}. O(n). Trap: sliding window fails because of negative numbers.

**Q3 [Medium] ★ Top K Frequent Elements.** Count with a hash map, then a min-heap of size k (O(n log k)) or bucket sort by frequency (O(n)).

**Q4 [Medium] Product of Array Except Self.** Prefix products left to right, then suffix products right to left in the same output array. O(n), O(1) extra. No division (zeros break it).

**Q5 [Medium] ★ Group Anagrams.** Key each word by its sorted letters or a 26-count tuple. O(n·k log k) or O(n·k).

**Q6 [Medium] Longest Consecutive Sequence.** Put all numbers in a set; only start counting from x where x − 1 isn't in the set. O(n).

## B. Two pointers and sliding window

**Q7 [Medium] ★ Longest Substring Without Repeating Characters.** Sliding window with last-seen index map; move left to max(left, last[c] + 1). O(n).

**Q8 [Medium] ★ 3Sum.** Sort, fix i, two pointers on the rest, skip duplicates. O(n²).

**Q9 [Medium] Container With Most Water.** Two pointers from both ends; always move the shorter side, because the area can't grow while it stays the limit. O(n).

**Q10 [Hard] ★ Minimum Window Substring.** Window with a need-count map and a "formed" counter; expand right until valid, shrink left while valid. O(|s| + |t|).

## C. Binary search

**Q11 [Medium] ★ Search in Rotated Sorted Array.** At each mid, one half is sorted; check whether target lies in it, else go to the other half. O(log n).

**Q12 [Medium] Koko Eating Bananas / Capacity to Ship Packages.** Binary search on the answer: is speed s feasible? Feasibility is monotone. O(n log max).

**Q13 [Hard] Median of Two Sorted Arrays.** Binary search the partition on the shorter array so left halves hold half the elements and maxLeft ≤ minRight. O(log min(m, n)).

## D. Stacks, queues and heaps

**Q14 [Easy] ★ Valid Parentheses.** Stack; push openers, pop and match on closers; stack empty at the end.

**Q15 [Medium] ★ Daily Temperatures / Next Greater Element.** Monotonic decreasing stack of indices; pop while the current value is greater and record the gap. O(n).

**Q16 [Medium] ★ Kth Largest Element.** Min-heap of size k, O(n log k); or Quickselect, O(n) average.

**Q17 [Hard] ★ Merge K Sorted Lists.** Min-heap of (value, list index, node). O(N log k).

**Q18 [Hard] Find Median from Data Stream.** Max-heap for the lower half, min-heap for the upper half, sizes differ by at most one. Add O(log n), median O(1).

## E. Linked lists

**Q19 [Easy] ★ Reverse a Linked List.** Three pointers prev, cur, next. O(n), O(1). Be ready to do it recursively too.

**Q20 [Medium] Linked List Cycle II.** Floyd: fast and slow meet; reset one to head, move both one step, they meet at the cycle start.

**Q21 [Medium] ★ LRU Cache.** Hash map of key → node plus a doubly linked list ordered by recency; get and put O(1). In Python, OrderedDict with move_to_end is fine to mention, but expect to write the DLL.

## F. Trees

**Q22 [Easy] ★ Max Depth / Invert Binary Tree.** Recursion: 1 + max(depth(left), depth(right)); invert by swapping children recursively.

**Q23 [Medium] ★ Level Order Traversal.** BFS with a queue, process level by level using the queue length.

**Q24 [Medium] ★ Validate BST.** Pass (low, high) bounds down the recursion; in-order traversal must be strictly increasing.

**Q25 [Medium] Lowest Common Ancestor.** Recurse; if both sides return non-null, the current node is the LCA. In a BST, walk down by comparing values.

**Q26 [Hard] Serialize and Deserialize Binary Tree.** Pre-order with null markers; rebuild with an iterator. O(n).

**Q27 [Medium] Implement a Trie (prefix search / autocomplete).** Node with children map and an end flag; insert and search O(length).

## G. Graphs

**Q28 [Medium] ★ Number of Islands.** DFS or BFS from each unvisited land cell, marking visited. O(rows·cols).

**Q29 [Medium] ★ Course Schedule (cycle detection / topological sort).** Kahn's algorithm: in-degree count, queue of zero in-degree nodes; if you process fewer than n nodes, there's a cycle. O(V + E).

**Q30 [Medium] Rotting Oranges.** Multi-source BFS from all rotten cells at once; minutes = BFS levels.

**Q31 [Medium] Number of Connected Components / Redundant Connection.** Union-Find with path compression and union by rank, nearly O(1) per operation.

**Q32 [Medium] Network Delay Time.** Dijkstra with a min-heap. O(E log V). Trap: Dijkstra fails with negative edges (use Bellman-Ford).

**Q33 [Hard] Word Ladder.** BFS over words, neighbours by wildcard patterns (h*t). O(N·L²).

## H. Backtracking

**Q34 [Medium] ★ Subsets / Permutations / Combination Sum.** Choose, recurse, un-choose. Subsets 2ⁿ, permutations n!. Sort first and skip duplicates for the "II" versions.

**Q35 [Medium] Word Search.** DFS from each cell with in-place visited marking; restore on return.

## I. Dynamic programming

**Q36 [Easy] ★ Climbing Stairs / House Robber.** dp[i] = dp[i−1] + dp[i−2]; robber: dp[i] = max(dp[i−1], dp[i−2] + nums[i]). O(n), O(1) with two variables.

**Q37 [Medium] ★ Coin Change.** Unbounded knapsack: dp[a] = min(dp[a − c] + 1). O(amount·coins).

**Q38 [Medium] ★ Longest Increasing Subsequence.** O(n²) DP, or O(n log n) with patience sorting (tails array + binary search).

**Q39 [Medium] ★ Longest Common Subsequence / Edit Distance.** 2D table; edit distance takes 1 + min(insert, delete, replace) on mismatch. O(m·n). Edit distance is a favourite in NLP-flavoured rounds.

**Q40 [Medium] Word Break.** dp[i] = any(dp[j] and s[j:i] in dict). O(n²) with a set.

**Q41 [Medium] ★ Maximum Subarray (Kadane).** cur = max(x, cur + x); best = max(best, cur). O(n).

## J. Intervals and greedy

**Q42 [Medium] ★ Merge Intervals.** Sort by start, merge when the next start ≤ current end. O(n log n).

**Q43 [Medium] Meeting Rooms II.** Sort starts; min-heap of end times; the heap's max size is the rooms needed.

**Q44 [Medium] Jump Game.** Greedy: track the farthest reachable index.

## K. AI-engineer flavoured coding (asked in AI and ML rounds)

These are asked more and more instead of a pure LeetCode problem. Full solutions: [coding interview patterns](../ai-engineering/18-interview-prep/03-coding-interview-patterns.md) and [ML coding patterns](../ml/15-interview-prep/11-ml-coding-patterns.md).

**Q45 [Medium] ★ Implement scaled dot-product attention in NumPy or PyTorch.** softmax(QKᵀ/√d_k + mask)·V. Subtract the row max before exp for stability; causal mask sets future positions to −inf.

**Q46 [Medium] ★ Implement a numerically stable softmax and cross-entropy.** Subtract max; use log-sum-exp for the loss.

**Q47 [Medium] ★ Retry with exponential backoff and jitter for an LLM API call.** Retry only 429, 5xx and timeouts; delay = random(0, base·2^attempt) capped; respect Retry-After; give up after N tries.

**Q48 [Medium] Token-bucket rate limiter.** Tokens refill at rate r up to capacity; a request spends tokens or waits. For LLMs, keep two buckets: requests per minute and tokens per minute.

**Q49 [Medium] ★ Cosine-similarity top-k search, then recall@k.** Normalise vectors, dot product, argpartition for top k. recall@k = relevant found in top k / total relevant.

**Q50 [Medium] Write a simple BPE tokenizer step.** Count adjacent pair frequencies, merge the most frequent pair, repeat.

**Q51 [Medium] Write a PyTorch training loop.** model.train(), zero_grad, forward, loss, backward, clip grads, step, scheduler; eval with model.eval() and torch.no_grad().

**Q52 [Medium] Chunk a document with overlap for RAG.** Slide a window of size w with stride w − overlap over tokens; keep sentence boundaries if possible.

**Q53 [Hard] Write a bounded ReAct agent loop.** Loop up to max steps: call the model, parse a tool call, validate arguments, run the tool with a timeout, append the result, stop on a final answer; idempotency keys for tools that write.

## Complexity cheat lines
- n ≤ 20 → exponential is fine (backtracking, bitmask). n ≤ 10³ → O(n²). n ≤ 10⁵–10⁶ → O(n log n) or O(n).
- Hash map lookup O(1) average; heap push/pop O(log n); sort O(n log n); BFS/DFS O(V + E).
