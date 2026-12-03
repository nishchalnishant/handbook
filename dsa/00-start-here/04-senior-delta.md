---
module: "00 — Start Here & Track Strategy"
topic: "SDE-3 & Senior FAANG Delta"
subtopic: "Self-driven follow-up chains, composed data structures, streaming/lazy deletion, concurrency discussion, and 100x scale reflexes"
prerequisites: ["01-roadmap.md", "03-l4-sde2-delta.md"]
difficulty: "advanced"
tags: ["sde3", "senior", "follow-ups", "scale", "concurrency", "design-ds"]
status: "unread"
---
# SDE-3 / Senior FAANG Delta — Follow-Up Chains & Scale Judgment

Moving from Google L4 / Amazon SDE-2 to **Senior (SDE-3 / L5)** barely changes the underlying algorithm syllabus. What changes is **who drives the room and how deep the escalation chain goes**. At mid-level, the interviewer asks one constraint change after your base solve. At Senior level, you are expected to surface trade-offs unprompted, anticipate the next scaling bottleneck before being asked, catch your own bugs during a self-directed dry run, and reason cleanly about memory bounds, streaming, and concurrency without derailing into a full System Design lecture.

```mermaid
flowchart LR
    B["Base Solve (20 Min Clean)"] --> F1["Follow-Up 1: Streaming / Online (Bounded State)"]
    F1 --> F2["Follow-Up 2: Updates / Deletions (Lazy Deletion / Versioning)"]
    F2 --> F3["Follow-Up 3: 100x Scale & Concurrency (Locking / Sketching Discussion)"]
```

Study the [Google L3 Roadmap](01-roadmap.md) and [Google L4 & Amazon SDE-2 Delta](03-l4-sde2-delta.md) first; layer this `T3` senior escalation layer on top last.

---

## 1. What Actually Changes at Senior Level

| Dimension | L4 / SDE-2 Bar | Senior (SDE-3 / L5) Bar |
|---|---|---|
| **Follow-up depth** | Handle one constraint or scale escalation prompted by the interviewer | **Full chain, self-driven**—propose the next constraint (*"this also breaks if values update..."*) unprompted |
| **Ambiguity & Trade-offs** | Clarify underspecified requirements and pick an optimal path | Surface hidden trade-offs unasked (*"if writes are rare, I'd batch invalidations here rather than..."*) |
| **Self-Recovery** | Optimal code; fix bugs cleanly when pointed out | **Self-directed dry run** catches bugs unprompted and names the bug class (invariant vs transcription) |
| **Bounded Systems Reasoning** | Not expected in coding rounds | Discuss memory budgets, lock granularity, and sharding/approximate trade-offs concisely inside DS design rounds |
| **Code Structure** | Clean helpers and naming | Testable seams—narrate edge-case unit tests you would write without building a test harness live |
| **Communication** | Explain your reasoning clearly | **Drive the room** like a senior code reviewer explaining why alternatives fail |

**Still out of scope in Senior coding rounds:** Full High-Level System Design (covered in dedicated HLD rounds), writing mutex/lock implementations from scratch, Segment Trees with lazy propagation, Tarjan SCC, Bitmask/Digit DP, and Suffix Automata. (For HFT or competitive-style hard loops, promote `💤 T3` topics per the [L4 Delta](03-l4-sde2-delta.md).)

---

## 2. Senior Follow-Up Tier (`T3` Promotions)

Here `T3` marks **Senior Follow-Up Fluency**: patterns rarely asked cold as a standalone base problem, yet routinely required as the second or third escalation link. Full chain drills live in [Interview Judgment Part E](../05-review/03-interview-judgment.md#part-e--senior-follow-up-chains-t3).

| Capability | L4 Tier | Senior (`T3`) Requirement | Why It Matters |
|---|---|---|---|
| **Follow-up chains on any T1 base** | Bonus | Mandatory | The chain itself—not the initial Medium solve—determines the Senior hire signal |
| **Layered / Composed Design-a-DS** | Single composition | Stack a second constraint (e.g., LFU + TTL, Sliding Window Rate Limiter) | Tests multi-invariant consistency |
| **Concurrency Discussion (Talk Only)** | Absent | Mandatory for shared-state designs | Must identify race windows and lock granularity without writing lock code |
| **Streaming / Online Variants** | Occasional | Systematic | Every offline `⚡ T1` problem needs an immediate streaming counterpart |
| **100x Scale Reflex** | Rare | Mandatory | Jumping from $n = 10^4$ to $n = 10^9$ must trigger an instant complexity redesign |

---

## 3. Senior-Only Escalation Families (`T3`)

### 3.1 Layered Design-a-Data-Structure `T3`

These extend the base compositions in [Design a Data Structure](../02-data-structures/12-design-a-data-structure.md) and [Design Practice](../04-practice/data-structures/12-design.md) by adding a second operational constraint:

- **LFU Cache + TTL Eviction (`T3` · Hard):** Combine base LFU (`key -> node`, `freq -> DLL`, `min_freq`) with a min-heap or sorted bucket keyed by `expires_at`. Prefer **lazy eviction on read/write** over background sweep threads in single-process interviews, and explicitly narrate the stale-memory vs background-lock contention trade-off.
- **Rate Limiter: Sliding Window Log $\to$ Sliding Window Counter (`T3` · Medium):** A naive timestamp deque uses $O(\text{requests})$ memory. When asked to bound memory under spike traffic, pivot to fixed sub-window buckets with weighted overlap across the previous bucket and state the accuracy-vs-memory trade-off.
- **Sharded Hit Counter (`T3` · Medium, discussion):** When *Design Hit Counter* scales across hosts, discuss exact per-host aggregation vs approximate streaming structures (Count-Min Sketch) rather than trying to implement a sketch live.

### 3.2 Streaming & Online Escalations `T3`

See the full mapping in [Interview Judgment — Streaming / Online](../05-review/03-interview-judgment.md#2-streaming--online):

- **Kth Largest in a Stream $\to$ Sliding Window Median with Corrections (`T3` · Hard):** Two heaps + **lazy deletion** (validate heap tops against a `pending_delete` map or source-of-truth table on peek/pop).
- **Top K Frequent in an Unbounded Stream (`T3` · Hard):** Exact counts require $O(U)$ memory for $U$ unique keys; under bounded RAM, pivot conceptually to a **Count-Min Sketch + bounded min-heap** of heavy hitters and explicitly note the approximate guarantee.

### 3.3 Concurrency Discussion (Narrate, Never Implement) `T3`

When an interviewer asks *"How would you make this LRU Cache or Rate Limiter thread-safe?"* follow the 3-step script from [Interview Judgment — Concurrency](../05-review/03-interview-judgment.md#5-concurrency-discussion-talk-only--never-implement):

1. **Name the shared mutable state:** e.g., hashmap + doubly linked list pointers, or request counter.
2. **Name the exact race condition:** e.g., two threads simultaneously evicting and promoting corrupt DLL pointers; check-then-increment lets two concurrent requests exceed the rate limit.
3. **Compare locking primitives:** Coarse mutex vs read-write lock (note that even `get()` mutates DLL recency in LRU, whereas read-heavy caches without recency updates benefit from RW locks!) vs striped/sharded locks vs atomic compare-and-swap / single-threaded actor ownership.

### 3.4 100x Scale-Change Reflex Drills `T3`

Whenever you finish any `⚡ T1` problem, mentally multiply $N$ by $100\times$ (full table in [Interview Judgment — Scale-Change](../05-review/03-interview-judgment.md#7-scale-change-100times-reflex)):

- **$O(N \log N)$ sort-based solution at $10^7$:** Still viable in memory or via external merge sort—state that explicitly and avoid over-engineering.
- **$O(N^2)$ DP or pair scan at $10^6$:** Immediately propose the structural swap (e.g., LIS $O(N^2) \to O(N \log N)$ patience sorting, or $O(N)$ streaming/hashing) unprompted.
- **Recursive DFS at $10^5$ depth:** Flag call-stack overflow risk immediately and note the iterative explicit-stack conversion.

---

## 4. Senior Behavioral Delta

Use the same story bank in [Behavioral, Googliness & Amazon LPs](../06-behavioral/BEHAVIORAL_GOOGLINESS.md), ensuring your stories operate at **multi-team or system-wide scope** rather than single-feature execution:

- **Judgment under high ambiguity:** Designing the right abstraction or cut-line when product/infra requirements conflicted.
- **Systemic failure ownership:** Cross-service outage diagnosis, blameless postmortem, and permanent architectural prevention.
- **Technical leadership without authority:** Aligning multiple teams around a shared RFC, migration, or deprecation without managerial authority.

---

## 5. Integrating Senior Prep into Your Study Loop

1. Lock in `⚡ T1` mastery across the [Google L3 Roadmap](01-roadmap.md) and the [Google L4 & Amazon SDE-2 Delta](03-l4-sde2-delta.md).
2. Run timed L4 chain mocks in [Interview Judgment](../05-review/03-interview-judgment.md#l4-sde-2-mock-rounds--follow-up-chains) until `Base + Follow-Up 1 + Follow-Up 2` finish cleanly inside 45 minutes.
3. Add this guide's `T3` escalations as **Follow-Up 3** (streaming, lazy deletion, concurrency narration, or 100x scale redesign) and log every failed chain link on a 2/7/21-day spaced repetition cycle.
