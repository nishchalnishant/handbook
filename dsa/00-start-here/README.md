---
module: "00 — Start Here & Track Strategy"
topic: "Track Strategy & Execution Index"
subtopic: "Google L3, Google L4 / Amazon SDE-2, and SDE-3 / Senior delta guides plus the 45-minute round cheatsheet"
prerequisites: []
difficulty: "beginner"
tags: ["module-overview", "roadmap", "l3", "l4", "sde2", "senior", "cheatsheet"]
status: "unread"
---
# 00 — Start Here & Track Strategy

Every technical interview loop tests the same underlying data structures and algorithms, yet candidates routinely waste weeks studying the wrong topics for their target level. Preparing for Google L3 by grinding Segment Trees and Digit DP starves the Graph, Sliding Window, and Binary Search reflexes that actually decide your hire packet. Conversely, treating an L4 or Amazon SDE-2 loop like an L3 single-problem sprint leaves you exposed when the interviewer shifts the constraints mid-round, asks for a composed data structure, or probes Leadership Principles under pressure.

This module calibrates your preparation before you write a single line of code. Start with the L3 roadmap to lock in the core 80/20 foundation, adopt the 45-minute execution clock for every practice session, and then layer on only the level-specific deltas required for Google L4, Amazon SDE-2, or Senior (SDE-3) loops.

```mermaid
flowchart LR
    L3["01-roadmap.md (L3 Base: T1 / T2 / Skip T3)"] --> CLOCK["02-round-cheatsheet.md (45-Min Clock & Edge Cases)"]
    CLOCK --> L4["03-l4-sde2-delta.md (Google L4 & Amazon SDE-2 Bar)"]
    L4 --> SR["04-senior-delta.md (SDE-3 Follow-Up Chains & Scale)"]
```

| Guide | Who It Is For | What You Master | Target Level |
|---|---|---|---|
| [01 — Google L3 Roadmap](01-roadmap.md) | All candidates building the core foundation | Tier 1/2/3 topic priorities, templates, 4-week sprint schedule | L3 / Entry / Base |
| [02 — Round Cheatsheet](02-round-cheatsheet.md) | Anyone running timed mocks or in final-week prep | 45-minute execution clock, communication scripts, universal edge cases, 7-day / 48-hour plans | All levels |
| [03 — L4 & Amazon SDE-2 Delta](03-l4-sde2-delta.md) | Mid-level candidates (3–5 YOE) | Tier promotions, 35 gap problems (Design-a-DS, Intervals, Grid Dijkstra), Amazon SDE-2 loop & LP integration, 6-week plan | Google L4 / Amazon SDE-2 |
| [04 — SDE-3 / Senior Delta](04-senior-delta.md) | Senior candidates (5+ YOE) | Self-driven follow-up chains, composed structures, streaming, bounded concurrency & 100x scale reasoning | Google L5 / SDE-3 |

**Prerequisites:** Basic Python syntax and familiarity with standard loops, lists, and dictionaries.

**Next module:** [01 — First-Principles Foundations](../01-foundations/README.md), where you learn the four optimization levers, the 10-step solve loop, and how to translate problem constraints directly into Big-O complexity budgets.
