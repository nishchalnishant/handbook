---
module: "DSA Handbook"
topic: "Overview & Handbook Home"
subtopic: "Curriculum, Company Tracks, Tiers & 4-Week Schedule"
prerequisites: []
difficulty: "beginner"
tags: ["handbook", "dsa", "curriculum", "google-l3", "sde2", "interview-prep"]
status: "unread"
---

# DSA Handbook: From First Principles to Staff Bar

Welcome to the **DSA Handbook** — an authoritative, intuition-first curriculum engineered to take you from foundational data structures to clearing **Google L3/L4**, **Amazon SDE-2**, **Meta**, **Microsoft/Apple**, **Uber/Stripe**, and **Hard-Round** coding interviews without grinding 500 random problems.

> [!NOTE]
> **Base Track & Escalation:** The core path targets **Google L3** (4–5 coding rounds, one medium per 35–45 minutes). Higher levels (`L4` / `SDE-2` / `Senior`) and harder company loops layer directly on top via the explicit delta modules and `💤 T3` upgrades—never by restarting from scratch.

---

## 1. How Every Lesson Works

Every conceptual lesson in `01-foundations/`, `02-data-structures/`, and `03-algorithms/` follows a unified **7-Section Mastery Blueprint** paired with graded walkthroughs in `04-practice/` and runnable standard-library labs in `labs/`:

1. **The Problem & Intuition:** Why the naive approach fails or hits a quadratic wall, and the core mental shift that unlocks $O(N)$ or $O(N \log N)$.
2. **First-Principles Mechanics & Invariants:** Exact loop invariants, termination proofs, and time/space contracts (worst-case vs. amortized).
3. **Worked Step-by-Step Trace:** Concrete small inputs walked line by line across indices, pointers, stacks, heaps, or DP tables.
4. **Minimal Code Pattern:** Idiomatic, copy-ready Python verified against common edge cases, paired with sibling `04-practice/` and `labs/` drills.
5. **Failure Modes, Edge Cases & Complexity Traps:** Structured diagnostic tables plus *"What breaks first in interviews."*
6. **Interview Angles:** `[Easy]`, `[Medium]`, and `[Hard]` questions with model answers, cross-questions, and trap alerts.
7. **Takeaways & Connections:** High-signal synthesis and direct links to downstream patterns.

---

## 2. Priority Tiers & Company Loop Calibration

Focus your limited prep hours by tier first, then adapt pacing and topic emphasis to your target company format:

- **⚡ T1 (Must Master):** Non-negotiable patterns tested in virtually every loop—arrays, hashing, strings, grids, stacks/queues, linked lists, trees/BSTs, heaps, BFS/DFS, two pointers, sliding window, binary search, backtracking, core 1D/2D DP, greedy intervals.
- **🎯 T2 (Build Fluency):** High-frequency differentiators for L3+ and strong-hire signals—tries, design-a-data-structure composition, union-find, Dijkstra/0-1 BFS/Kahn's topological sort, QuickSelect, bit manipulation, modular arithmetic.
- **💤 T3 (Skip at L3, Promote for L4+ / Hard Rounds):** Segment trees, Fenwick (Binary Indexed) trees, Floyd-Warshall, Bellman-Ford negative-cycle variants, KMP/Z/Rabin-Karp, bitmask/interval/tree DP. See [Round Cheatsheet](00-start-here/02-round-cheatsheet.md) and [L4 & Amazon SDE-2 Delta](00-start-here/03-l4-sde2-delta.md).

| Track / Company | Typical Round Format | How to Adjust Your Prep | Key References |
| :--- | :--- | :--- | :--- |
| **Google L3 / L4** | 1 medium(-hard) in 45 min; Google Doc / no autocomplete; escalating follow-ups | Narrate invariants, time/space tradeoffs, and streaming/scale upgrades cleanly | [Roadmap](00-start-here/01-roadmap.md) · [L4 Delta](00-start-here/03-l4-sde2-delta.md) |
| **Meta** | **2 medium problems in ~40 min**; speed and zero-bug execution dominate | Drill `⚡ T1` templates to sub-15 min recall; run timed double-problem mocks | [Pattern Sheet](05-review/01-pattern-sheet.md) · [Interview Judgment](05-review/03-interview-judgment.md) |
| **Amazon SDE-2** | 1–2 coding problems per round + deep **Leadership Principles (LP)** probes | Pair `🎯 T2` + Design-DS fluency with crisp STAR+LP behavioral stories | [Behavioral & LPs](06-behavioral/BEHAVIORAL_GOOGLINESS.md) · [Amazon Revision](amazon-sde2-revision/README.md) |
| **Microsoft / Apple** | Team-dependent mediums: trees, linked lists, strings, clean OOP class design | Emphasize `⚡ T1` breadth, sentinel pointer hygiene, and clean API decomposition | [Design-a-DS](02-data-structures/12-design-a-data-structure.md) · [Java & LLD](java/README.md) |
| **Uber / Stripe / Fintech** | Practical multi-step simulation, parsing, rate limiters, iterators, heap events | Master composition patterns, interval sweeps, and edge-case-proof code | [Design Practice](04-practice/data-structures/12-design.md) · [Greedy & Intervals](03-algorithms/09-greedy.md) |
| **Hard Rounds / Senior+** | Hard DP, range queries, multi-constraint graphs, amortized proofs | Promote `💤 T3` topics and practice Senior follow-up transformation chains | [Senior Delta](00-start-here/04-senior-delta.md) · [Range Queries](03-algorithms/15-range-queries.md) |

---

## 3. Curriculum Architecture

```mermaid
flowchart TD
    S0["00 Start Here (Roadmap, Clock & L4/Senior Deltas)"] --> S1["01 Foundations (Deriving Patterns & Python Toolkit)"]
    S1 --> S2["02 Data Structures (Arrays, Trees, Heaps, Graphs & Design)"]
    S2 --> S3["03 Algorithms (Two Pointers, BS, Backtracking, DP, Graphs & Strings)"]
    S3 --> S4["04 Practice Walkthroughs (200+ Tiered Problems)"]
    S3 --> LABS["Labs & Code Suites (Runnable Python, DP Patterns & Java)"]
    S4 --> S5["05 Review & Judgment (Pattern Sheet, Ladders & Mocks)"]
    S5 --> S6["06 Behavioral (Googliness & Amazon LPs)"]
    S6 --> AIDS["Quick Cram: Cheatsheet, Flowcharts, Flashcards & Glossary"]
```

---

## 4. Complete Module Map

| Module | Topic / Domain | What Is Inside | Canonical Entry |
| :--- | :--- | :--- | :--- |
| **00** | **Start Here & Strategy** | 4-week plan, 45-min clock, L3 skip list, L4/SDE-2 & Senior follow-up deltas | [00-start-here](00-start-here/README.md) · [Roadmap](00-start-here/01-roadmap.md) |
| **01** | **First-Principles Foundations** | Four Levers solve loop, $N \to$ complexity budget, Python traps (`pop(0)`, tie-breakers) | [01-foundations](01-foundations/README.md) · [How to Think](01-foundations/01-how-to-think.md) |
| **02** | **Data Structures (12 Lessons)** | Arrays, Hashing, Strings, Matrix, Stack, Queue/Deque, Linked List, Trees/BST, Tries, Heaps, Graphs, Design-DS | [02-data-structures](02-data-structures/README.md) · [Design-DS](02-data-structures/12-design-a-data-structure.md) |
| **03** | **Algorithms (15 Lessons)** | Sorting/QuickSelect, Two Pointers, Sliding Window, Binary Search, Recursion, Backtracking, Memo $\to$ DP, DP Patterns, Greedy, DSU, Graph Algos, Strings (KMP/Z/RK), Bits, Math, Range Queries | [03-algorithms](03-algorithms/README.md) · [DP Patterns](03-algorithms/08-dynamic-programming.md) |
| **04** | **Practice Walkthroughs** | 200+ tier-tagged problem walkthroughs paired 1:1 with `02` and `03` | [04-practice](04-practice/README.md) · [Design Practice](04-practice/data-structures/12-design.md) |
| **05** | **Review & Judgment** | Master trigger-to-pattern sheet, graded difficulty ladders, mock rounds & follow-up chains | [05-review](05-review/README.md) · [Pattern Sheet](05-review/01-pattern-sheet.md) |
| **06** | **Behavioral & Leadership** | Googliness rubrics, Amazon 16 Leadership Principles, STAR story bank | [06-behavioral](06-behavioral/README.md) · [Behavioral Guide](06-behavioral/BEHAVIORAL_GOOGLINESS.md) |
| **Labs** | **Runnable Python Labs** | 6 zero-dependency stdlib labs + `pytest` invariant & fuzz suite | [labs/README.md](labs/README.md) |
| **DP** | **DP Patterns Archive** | 86 focused DP implementations organized across 11 sub-patterns | [dp-patterns/readme.md](dp-patterns/readme.md) |
| **SDE-2** | **Amazon SDE-2 Revision** | Timed revision sheets, topic sprints & master L3/SDE-2 prep guide | [amazon-sde2-revision/README.md](amazon-sde2-revision/README.md) |
| **Java** | **Java Drills & LLD** | Java collections drills, OOP proofs, and low-level design notes | [java/README.md](java/README.md) |
| **Archive** | **Solved Python Archive** | Standalone reference implementations across patterns and structures | [solutions/readme.md](solutions/readme.md) |

---

## 5. 4-Week Execution Schedule

| Week | Primary Focus | Practice & Labs | Active Recall & Review |
| :--- | :--- | :--- | :--- |
| **Week 1** | Foundations (`01`), Arrays, Hashing, Strings, Matrices, Two Pointers, Sliding Window, Graph BFS/DFS | `04-practice` Arrays/Hashing/Window + Lab 01 | [Flowcharts](FLOWCHARTS.md) #1–#2 + [Flashcards](FLASHCARDS.md) Q1–Q25 |
| **Week 2** | Heaps, Tries, Queues/Deques, Binary Search & Search on Answer, Sorting/QuickSelect | `04-practice` Heaps/Tries/BS + Labs 03 & 05 | [Cheatsheet](CHEATSHEET.md) Invariants + [Flashcards](FLASHCARDS.md) Q26–Q50 |
| **Week 3** | Trees/BST, Stacks/Monotonic Stack, Linked Lists, Design-DS, Union-Find, Greedy/Intervals | `04-practice` Trees/Design/Graphs + Labs 02 & 04 | [Pattern Sheet](05-review/01-pattern-sheet.md) + [Flashcards](FLASHCARDS.md) Q51–Q75 |
| **Week 4** | Recursion $\to$ DP, Core DP Patterns, Backtracking, String/Bit/Math refresh + **4–6 timed mocks** | [Graded Ladders](05-review/02-ladders.md) + Lab 06 + Behavioral | [Behavioral](06-behavioral/BEHAVIORAL_GOOGLINESS.md) + [Flashcards](FLASHCARDS.md) Q76–Q90 |

For day-by-day pacing, compressed 7-day crunch plans, and L4/Senior add-ons, start with the [Roadmap](00-start-here/01-roadmap.md).

---

## 6. Quick Study Aids & Cram Tools

- [Cheatsheet — Complexity, Budgets, Invariants & Python Traps](CHEATSHEET.md)
- [Flowcharts — 10 Pattern Selection & Debugging Decision Trees](FLOWCHARTS.md)
- [Flashcards — 90 Active-Recall Collapsible Q&A Cards](FLASHCARDS.md) *(replaces inline `#flashcard` tags with a single structured active-recall deck)*
- [Glossary — 90 A–Z Core DSA Terms & Invariants](GLOSSARY.md)
- [Hands-On Runnable Coding Labs](labs/README.md)
