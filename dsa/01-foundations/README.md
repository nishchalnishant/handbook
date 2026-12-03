---
module: "01 — First-Principles Foundations"
topic: "Foundations Index"
subtopic: "The reasoning operating system, constraint budgets, and Python standard-library toolkit"
prerequisites: ["../00-start-here/01-roadmap.md"]
difficulty: "beginner"
tags: ["module-overview", "first-principles", "complexity", "python", "foundations"]
status: "unread"
---
# 01 — First-Principles Foundations

Most candidates study data structures as isolated recipes: memorize Sliding Window today, memorize Dijkstra tomorrow, and hope an interview prompt sounds familiar. That strategy breaks the moment an interviewer tweaks a constraint—adding negative numbers to a subarray problem, or asking for *k* stops in a shortest-path graph—because recipe memory cannot tell you which assumption broke.

This module installs the **operating system** beneath every DSA pattern. First, you learn how to derive any pattern from its brute-force waste using four optimization levers and a 10-step solve loop. Second, you learn to decode problem constraints into exact Big-O budgets in fifteen seconds and pair them with Python's $O(1)$ / $O(\log N)$ standard-library primitives.

```mermaid
flowchart LR
    C["02-complexity-and-python.md (Read n -> Pick Big-O Budget & Python Primitive)"] --> H["01-how-to-think.md (Name Waste -> Pull 4 Levers -> Derive Pattern)"]
    H --> DS["02-data-structures & 03-algorithms (Deep Mechanics & Code)"]
    DS --> REV["05-review (60s Pattern Sheet, Ladders & Judgment)"]
```

| Lesson | What It Covers | Difficulty |
|---|---|---|
| [01 — How to Think](01-how-to-think.md) | The 4 optimization levers, 10-step solve loop, 7 unsticking moves, first-principles derivations for 16 patterns, seam decomposition, and escalation grammar | intermediate |
| [02 — Complexity Budgets & Python Toolkit](02-complexity-and-python.md) | Mapping $n$ to the $10^8$ ops/sec budget, data structure & algorithm Big-O tables, complexity traps, and Python `heapq`/`deque`/`bisect`/`Counter` idioms | beginner |

**Prerequisites:** Basic Python syntax and familiarity with [Track Strategy](../00-start-here/README.md).

**Next module:** [02 — Data Structures](../02-data-structures/README.md) (or test your derivations directly with [Lab 01 — Arrays, Window & Prefix](../labs/01_arrays_window_prefix.py) and [Graded Pattern Ladders](../05-review/02-ladders.md)).
