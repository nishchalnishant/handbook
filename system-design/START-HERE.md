---
module: "System Design"
topic: "Start Here"
subtopic: "2-week crash path, 4-week complete study track, key decision tables, and LLD problem tiers"
prerequisites:
  - README.md
difficulty: "beginner"
tags: ["system-design", "start-here", "study-track", "hld", "lld"]
status: "unread"
---

# Start Here: System Design Triage Guide

Use this quick-start guide to pick the right preparation track across High-Level Design (**HLD**), Low-Level Design (**LLD**), distributed internals, and interview execution templates—using verified study aids (`CHEATSHEET`, `FLOWCHARTS`, `FLASHCARDS`, `GLOSSARY`).

---

## 1. Repository Section Triage

| Section | What It Covers | Entry |
|---|---|---|
| **Quick Cram Study Aids** | Formulas, latency ladder, decision Mermaid trees, 90 Q&A cards, 90 A–Z definitions | [Cheatsheet](CHEATSHEET.md) · [Flowcharts](FLOWCHARTS.md) · [Flashcards](FLASHCARDS.md) · [Glossary](GLOSSARY.md) |
| **01 — Foundations** | System basics, hardware/networking, databases, OAuth/JWT, consensus & CDC | [01-foundations](01-foundations/README.md) |
| **02 — Building Blocks** | Load balancers, caching, rate limiting, circuit breakers, consistent hashing, brokers, locks | [02-building-blocks](02-building-blocks/README.md) |
| **03 — Scaling** | Vertical vs horizontal scaling, B+Tree/LSM/MVCC internals, DB sharding, global geo | [03-scaling](03-scaling/README.md) |
| **04 — Advanced & Internals** | Microservices, Sagas, observability/SLOs, and internals (`Kafka`, `Redis`, `Postgres`, `Cassandra`, `DynamoDB`) | [04-advanced-topics](04-advanced-topics/README.md) |
| **05 — HLD Problems (36)** | 8-step derivation methodology + `9` Easy, `7` Medium, `20` Hard complete designs | [05-hld-problems](05-hld-problems/README.md) |
| **06 — LLD & Patterns (44)** | 8-step OOP derivation, SOLID, `23` GoF patterns, concurrency & `44` coded problems | [06-lld](06-lld/README.md) |
| **07 — Interview Templates** | 45–60 min HLD/LLD execution scripts, trade-off cheat sheets, anti-patterns & mocks | [07-interview-templates](07-interview-templates/README.md) |
| **08 — Reference & Books** | Numbers to know, classical ML system design, cloud map, DDIA / Head First / GoF notes | [08-reference](08-reference/README.md) |
| **09 — Architecture Patterns** | Outbox, 2PC vs Saga, CQRS + Event Sourcing, Bulkhead, Retries, Strangler Fig | [09-patterns](09-patterns/README.md) |
| **LLM System Design** | Frozen 31-chapter book notes; live RAG/Serving/Agents curriculum in `ai-engineering/` | [LLM Book Notes](llm-system-design/book-notes/README.md) · [AI Engineering](../ai-engineering/README.md) |

---

## 2. Fastest Path to Interview-Ready

### 2-Week Crash Track (Minimum Viable Prep)

1. Learn [HLD Interview Template](07-interview-templates/01-frameworks/01-hld-template.md) and [45-Minute Walkthrough](07-interview-templates/04-practice-and-prep/06-45-minute-walkthrough.md) cold.
2. Drill [Capacity Estimation](07-interview-templates/02-cheat-sheets/02-capacity-estimation.md) and memorize [Numbers to Know](08-reference/numbers-to-know.md).
3. Study all of [02 — Building Blocks](02-building-blocks/README.md) + [Cheatsheet](CHEATSHEET.md).
4. Solve all `9` Easy HLD cases, then top Medium cases (`Notification`, `Instagram`, `WhatsApp`, `Twitter`), then `3–4` Hard cases (`Payment`, `Uber`, `Search`, `Ticketmaster`).
5. Review [SOLID Principles](06-lld/02-solid-principles/README.md) + top 5 GoF patterns (`Singleton`, `Factory`, `Strategy`, `Observer`, `State`) and implement Tier 1 LLD problems (`Parking Lot`, `Rate Limiter`, `Tic-Tac-Toe`, `Vending Machine`, `Splitwise`).
6. Run active-recall drills daily via [Flashcards](FLASHCARDS.md) and [FLOWCHARTS](FLOWCHARTS.md).

### 4+ Week Complete Track

Follow the full `8`-week schedule in [README.md](README.md) and [LEARNING-PATH.md](LEARNING-PATH.md).

---

## 3. High-Leverage Decision Shortcuts

| Question / Fork | Reference File |
|---|---|
| Which database (`Postgres` vs `Cassandra` vs `DynamoDB` vs `Redis`)? | [Database Selection Tree](07-interview-templates/02-cheat-sheets/03-database-selection-tree.md) |
| Which GoF design pattern fits this requirement? | [Design Patterns Guide](06-lld/03-design-patterns/README.md) |
| Which architectural trade-off justifies my choice? | [Trade-Offs Cheat Sheet](07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md) |
| How do I size QPS, RAM, shards, and bandwidth fast? | [Capacity Estimation](07-interview-templates/02-cheat-sheets/02-capacity-estimation.md) |
| How do failures propagate and get isolated in production? | [Failure Recovery Playbook](07-interview-templates/03-pitfalls-and-recovery/02-failure-recovery-playbook.md) |

---

## 4. LLD Problem Prioritization (44 Problems)

| Tier | Priority Problems | Key Patterns & Mechanisms Practiced |
|---|---|---|
| **Tier 1 (Must Code)** | [Parking Lot](06-lld/06-problems/01-core-problems/01-design-parking-lot.md), [Rate Limiter](06-lld/06-problems/01-core-problems/02-design-rate-limiter.md), [Tic-Tac-Toe](06-lld/06-problems/01-core-problems/03-design-tic-tac-toe.md), [Vending Machine](06-lld/06-problems/01-core-problems/04-design-vending-machine.md), [Splitwise](06-lld/06-problems/01-core-problems/05-design-splitwise.md) | Factory, Strategy, State, Atomic Locks, Debt Graph Simplification |
| **Tier 2 (Frequent)** | [BookMyShow](06-lld/06-problems/02-frequent-problems/06-design-bookmyshow.md), [Elevator](06-lld/06-problems/02-frequent-problems/09-design-elevator-system.md), [LRU Cache](06-lld/06-problems/02-frequent-problems/13-design-lru-cache.md), [Food Delivery](06-lld/06-problems/02-frequent-problems/14-design-food-delivery.md), [Notification](06-lld/06-problems/02-frequent-problems/16-design-notification-system.md) | Seat Locks + TTL, SCAN/LOOK Scheduling, DLL+HashMap, Observer |
| **Tier 3 (Domain & Niche)** | [Locker Service](06-lld/06-problems/02-frequent-problems/15-design-locker-service.md), [S3 Storage](06-lld/06-problems/04-advanced-niche/26-design-s3-object-storage.md), [Search Engine](06-lld/06-problems/04-advanced-niche/27-design-search-engine.md), [Version Control](06-lld/06-problems/04-advanced-niche/29-design-version-control.md), [Concurrent LRU](06-lld/06-problems/04-advanced-niche/35-design-concurrent-lru-cache.md) | Composite, Inverted Index, DAG Hashing, Striped Locks & CAS |
