---
module: "System Design"
topic: "Overview & Handbook Home"
subtopic: "HLD, LLD, Distributed Internals, Patterns, LLM Architecture & Study Roadmap"
prerequisites: []
difficulty: "beginner"
tags: ["system-design", "hld", "lld", "distributed-systems", "interview-prep"]
status: "unread"
---

# System Design Handbook: From First Principles to Staff Bar

Welcome to the **System Design Handbook** — a unified curriculum covering High-Level Design (**HLD**), Low-Level Design (**LLD**), distributed system internals (`Kafka`, `Redis`, `PostgreSQL`, `Cassandra`, `DynamoDB`), architecture patterns (`Outbox`, `Saga`, `CQRS`, `Bulkhead`), and frozen [LLM System Design Book Notes](llm-system-design/book-notes/README.md) paired with [AI Engineering](../ai-engineering/README.md).

> [!NOTE]
> **Unified Blueprint:** Every core lesson and HLD/LLD problem follows the 7-section progression aligned with [`ai-engineering/`](../ai-engineering/README.md): Intuition $\to$ First-Principles Mechanics $\to$ Worked Sizing / State Trace $\to$ Schema / Code $\to$ Failure Modes $\to$ Interview Angles $\to$ Connections.

---

## 1. Study Aids & Quick Cram Resources

| Resource | What It Covers | Entry Link |
|---|---|---|
| **Cheatsheet** | Back-of-the-envelope capacity math, latency ladder, DB/cache/queue trade-offs & GoF pattern triggers | [CHEATSHEET.md](CHEATSHEET.md) |
| **Flowcharts** | Mermaid decision trees and recall maps spanning HLD, scaling, and LLD | [FLOWCHARTS.md](FLOWCHARTS.md) |
| **Flashcards** | 90 active-recall Q&A cards across HLD, distributed internals, patterns & LLD | [FLASHCARDS.md](FLASHCARDS.md) |
| **Glossary** | 90 A–Z architecture, concurrency & OOP definitions linked cleanly to source lessons | [GLOSSARY.md](GLOSSARY.md) |
| **Learning Path** | Tracked week-by-week schedules (`SDE-1/2` vs `SDE-3`) + pre-interview checklists | [LEARNING-PATH.md](LEARNING-PATH.md) |
| **Master Index & Map** | Complete visual mindmap + GitBook table of contents across all 400+ files | [MINDMAP.md](MINDMAP.md) · [SUMMARY.md](SUMMARY.md) |

---

## 2. Curriculum Architecture

```mermaid
flowchart TD
    F["01 Foundations (CAP, Networking, Storage, Consensus)"] --> BB["02 Building Blocks (LB, Cache, Rate Limit, Sharding, Locks)"]
    BB --> SC["03 Scaling (LSM/B-Tree, Read Replicas, Global Multi-Region)"]
    SC --> ADV["04 Advanced Topics (Microservices, SRE, Kafka/Redis/Postgres/DynamoDB)"]
    ADV --> PAT["09 Patterns (Outbox, 2PC, Saga, CQRS, Bulkhead, Strangler Fig)"]
    PAT --> HLD["05 HLD Problems (36 Graded Designs + Methodology)"]
    F --> LLD["06 LLD (OOP, SOLID, 23 GoF Patterns, Concurrency & 44 Problems)"]
    HLD --> TMP["07 Interview Templates & 08 Reference Numbers"]
    LLD --> TMP
    TMP --> LLM["LLM Book Notes -> ai-engineering/ Deep Dives"]
```

---

## 3. Complete Section Map

| Section | Focus & Key Holdings | Canonical Entry |
|---|---|---|
| **Start & Strategy** | Quick triage, HLD/LLD timelines & master summary digest | [START-HERE.md](START-HERE.md) · [MASTER-SUMMARY.md](MASTER-SUMMARY.md) |
| **01 — Foundations** | Scalability axes, storage/network latencies, SQL vs NoSQL, OAuth/JWT, Consensus & CDC | [01-foundations](01-foundations/README.md) |
| **02 — Building Blocks** | Load balancers, CDN, caching, rate limiting, circuit breakers, consistent hashing, locks | [02-building-blocks](02-building-blocks/README.md) |
| **03 — Scaling** | Vertical/horizontal evolution, B-Tree/LSM/MVCC internals, sharding & active-active geo | [03-scaling](03-scaling/README.md) |
| **04 — Advanced & Internals** | Microservices, event-driven Sagas, observability/SLOs, and 10 system internals deep dives | [04-advanced-topics](04-advanced-topics/README.md) |
| **05 — HLD Problems (36)** | 8-step derivation methodology + `9` Easy, `7` Medium, `20` Hard full architecture cases | [05-hld-problems](05-hld-problems/README.md) · [Methodology](05-hld-problems/00-methodology/README.md) |
| **06 — LLD & Patterns (44)** | 8-step OOP derivation, SOLID, `23` GoF patterns, concurrency primitives & `44` coded problems | [06-lld](06-lld/README.md) · [LLD Methodology](06-lld/00-methodology/README.md) |
| **07 — Interview Templates** | 45–60 min HLD/LLD execution scripts, trade-off matrices, anti-patterns & mock banks | [07-interview-templates](07-interview-templates/README.md) · [HLD Framework](07-interview-templates/01-frameworks/01-hld-template.md) |
| **08 — Reference & Books** | Latency numbers, classical ML design, cloud cheat sheet, DDIA / Head First / GoF notes | [08-reference](08-reference/README.md) · [Numbers to Know](08-reference/numbers-to-know.md) |
| **09 — Architecture Patterns** | Transactional Outbox, 2PC vs Saga, CQRS + Event Sourcing, Bulkheads, Strangler Fig | [09-patterns](09-patterns/README.md) |
| **LLM System Design** | Frozen 31-chapter book notes; active LLM serving/RAG/Agent lessons in `ai-engineering/` | [llm-system-design](llm-system-design/book-notes/README.md) · [AI Engineering](../ai-engineering/README.md) |

---

## 4. Recommended 8-Week Execution Schedule

| Week | HLD & Distributed Focus | LLD & Pattern Focus | Verification & Review |
|---|---|---|---|
| **Week 1** | [HLD Framework](07-interview-templates/01-frameworks/01-hld-template.md), [Fundamentals](01-foundations/01-system-design-basics/01-fundamentals.md), [Numbers](08-reference/numbers-to-know.md) | [Four Pillars](06-lld/01-oop-fundamentals/four-pillars.md) & [Principles](06-lld/01-oop-fundamentals/principles.md) | Derive capacity math cold |
| **Week 2** | [Databases](01-foundations/03-database-foundations/01-databases.md), [Networking](01-foundations/02-hardware-and-networking/02-networking.md) & `02-building-blocks/` | All 5 [SOLID Principles](06-lld/02-solid-principles/README.md) in sequence | [Cheatsheet](CHEATSHEET.md) & [Flashcards](FLASHCARDS.md) Q1–Q30 |
| **Week 3** | All `01-easy/` HLD cases (`URL Shortener`, `Snowflake ID`, `Rate Limiter`, `Crawler`) | `Singleton`, `Factory`, `Strategy` + [Parking Lot](06-lld/06-problems/01-core-problems/01-design-parking-lot.md) | Solve Parking Lot 3x timed |
| **Week 4** | All `02-medium/` HLD cases (`Notification`, `Instagram`, `YouTube`, `WhatsApp`, `Twitter`) | `State`, `Observer` + [Vending Machine](06-lld/06-problems/01-core-problems/04-design-vending-machine.md) & [Tic-Tac-Toe](06-lld/06-problems/01-core-problems/03-design-tic-tac-toe.md) | Redraw flows via [FLOWCHARTS](FLOWCHARTS.md) |
| **Week 5** | Hard HLD Part 1 (`Distributed Cache`, `Chat`, `Search`) + [Scaling](03-scaling/README.md) | `Decorator`, `Composite`, `Chain` + [Rate Limiter](06-lld/06-problems/01-core-problems/02-design-rate-limiter.md) & [LRU Cache](06-lld/06-problems/02-frequent-problems/13-design-lru-cache.md) | [Flashcards](FLASHCARDS.md) Q31–Q60 |
| **Week 6** | Hard HLD Part 2 (`Payment`, `Uber`, `Drive`, `Kafka Queue`) + [Outbox](09-patterns/01-data-consistency/01-outbox-pattern.md) & [Saga](09-patterns/01-data-consistency/03-saga-pattern.md) | [Splitwise](06-lld/06-problems/01-core-problems/05-design-splitwise.md) + [Elevator](06-lld/06-problems/02-frequent-problems/09-design-elevator-system.md) | Trace concurrency locks cold |
| **Week 7** | [Microservices](04-advanced-topics/01-distributed-architecture/03-microservices.md), [Observability](04-advanced-topics/02-system-reliability/01-observability.md), [Kafka/Redis/Postgres Internals](04-advanced-topics/03-internals/README.md) | Tier-2 LLD (`Hotel`, `Comment`, `Locker`) + [Concurrency](06-lld/04-concurrency/README.md) | [Trade-Off Sheet](07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md) |
| **Week 8** | `Ad Click`, `Stock Exchange`, `Google Maps`, `LLM Chat`, `RAG` + [AI Systems](../ai-engineering/16-ai-system-design-cases/README.md) | Tier-3 LLD (`Concurrent LRU`, `Lock-Free Queue`, `Version Control`) | [Flashcards](FLASHCARDS.md) Q61–Q90 + Mocks |

---

## 5. High-Signal Interview Anchor Habits

1. **Trade-offs over tool names:** Never stop at *"Use Redis"* — state *"Redis sorted sets deliver sub-millisecond rank reads, trading volatile RAM capacity and requiring persistence/DB write-through recovery."*
2. **Capacity-driven bottlenecks:** Always compute Write QPS, Read QPS, `5`-year bytes, and peak egress Mbps upfront so bottleneck choices (`read replicas` vs `write sharding` vs `CDN`) follow arithmetic, never guesses.
3. **Production completeness:** Every design specifies failure isolation (`circuit breaker`, `bulkhead`, `timeout budgets`), idempotency/reconciliation, and SLO alerting before closing.
4. **LLM depth cross-linked:** Classical ML design stays in [ML System Design](08-reference/ml-system-design.md), while production RAG, KV-cache serving, and agents live in [AI Engineering](../ai-engineering/README.md).
