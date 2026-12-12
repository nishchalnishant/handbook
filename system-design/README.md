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

Welcome to the **System Design Handbook** — a unified curriculum covering High-Level Design (**HLD**), Low-Level Design (**LLD**), distributed system internals (`Kafka`, `Redis`, `PostgreSQL`, `Cassandra`, `DynamoDB`), architecture patterns (`Outbox`, `Saga`, `CQRS`, `Bulkhead`), with LLM systems cross-linked to [AI Engineering](../ai-engineering/README.md).

> [!NOTE]
> **Unified Blueprint:** Every core lesson and HLD/LLD problem follows the 7-section progression aligned with [`ai-engineering/`](../ai-engineering/README.md): Intuition $\to$ First-Principles Mechanics $\to$ Worked Sizing / State Trace $\to$ Schema / Code $\to$ Failure Modes $\to$ Interview Angles $\to$ Connections.

---

## 1. Study Aids & Quick Cram Resources

| Resource | What It Covers | Entry Link |
|---|---|---|
| **Cheatsheet** | Back-of-the-envelope capacity math, latency ladder, DB/cache/queue trade-offs & GoF pattern triggers | [CHEATSHEET.md](CHEATSHEET.md) |
| **Flowcharts** | Mermaid decision trees and recall maps spanning HLD, scaling, and LLD | [FLOWCHARTS.md](FLOWCHARTS.md) |
| **Flashcards** | Active-recall Q&A cards across HLD, distributed internals, patterns & LLD | [FLASHCARDS.md](FLASHCARDS.md) |
| **Glossary** | A–Z architecture, concurrency & OOP definitions linked to source lessons | [GLOSSARY.md](GLOSSARY.md) |
| **Full Index** | GitBook table of contents for every lesson | [SUMMARY.md](SUMMARY.md) |

---

## 2. Curriculum Architecture

```mermaid
flowchart TD
    F["01 Foundations (CAP, Networking, Storage, Consensus)"] --> BB["02 Building Blocks (LB, Cache, Rate Limit, Sharding, APIs)"]
    BB --> SC["03 Scaling (Replicas, Sharding, Queueing, Overload Control)"]
    SC --> ADV["04 Advanced Topics (Microservices, SRE, Kafka/Redis/Postgres/DynamoDB)"]
    ADV --> PAT["09 Patterns (Outbox, 2PC, Saga, CQRS, Bulkhead, Strangler Fig)"]
    PAT --> HLD["05 HLD Problems (36 Graded Designs + Methodology)"]
    F --> LLD["06 LLD (OOP, SOLID, 23 GoF Patterns, Concurrency, 44 Problems)"]
    HLD --> TMP["07 Interview Templates & 08 Reference"]
    LLD --> TMP
    TMP --> LLM["LLM Systems -> ai-engineering/"]
```

---

## 3. Complete Section Map

| Section | Focus & Key Holdings | Canonical Entry |
|---|---|---|
| **01 — Foundations** | Scalability axes, storage/network latencies, SQL vs NoSQL, OAuth/JWT, consensus & CDC | [01-foundations](01-foundations/README.md) |
| **02 — Building Blocks** | Load balancers, CDN, caching, rate limiting, API contracts, consistent hashing, locks | [02-building-blocks](02-building-blocks/README.md) |
| **03 — Scaling** | Horizontal evolution, storage internals, sharding, geo, queueing math & overload control | [03-scaling](03-scaling/README.md) |
| **04 — Advanced & Internals** | Microservices, event-driven Sagas, observability/SLOs, system internals deep dives | [04-advanced-topics](04-advanced-topics/README.md) |
| **05 — HLD Problems (40)** | Derivation methodology + `9` Easy, `8` Medium, `23` Hard architecture cases | [05-hld-problems](05-hld-problems/README.md) · [Methodology](05-hld-problems/00-methodology/README.md) |
| **05 — ML Systems (8)** | ML design framework, recommendation, feed ranking, ad CTR, fraud, search ranking, model serving, feature stores | [04-ml-systems](05-hld-problems/04-ml-systems/README.md) |
| **Labs (9)** | Stdlib-only runnable labs for consistent hashing, rate limits, caches, queueing, probabilistic structures, Raft, CRDTs and IDs, with a pytest suite | [labs](labs/README.md) |
| **06 — LLD & Patterns (44)** | OOP derivation, SOLID, `23` GoF patterns, concurrency primitives & `44` coded problems | [06-lld](06-lld/README.md) · [LLD Methodology](06-lld/00-methodology/README.md) |
| **07 — Interview Templates** | 45–60 min HLD/LLD scripts, trade-off matrices, anti-patterns & mock banks | [07-interview-templates](07-interview-templates/README.md) · [HLD Framework](07-interview-templates/01-frameworks/01-hld-template.md) |
| **08 — Reference & Books** | Latency numbers, classical ML design, LLM case catalog, cloud map, Head First / GoF notes | [08-reference](08-reference/README.md) · [Numbers to Know](08-reference/numbers-to-know.md) |
| **09 — Architecture Patterns** | Transactional Outbox, 2PC vs Saga, CQRS + Event Sourcing, Bulkheads, Strangler Fig | [09-patterns](09-patterns/README.md) |
| **LLM System Design** | RAG, serving, agents and AI case designs live in `ai-engineering/`; the catalog maps classic book cases to them | [LLM Case Catalog](08-reference/llm-system-design-cheatsheet.md) · [AI Engineering](../ai-engineering/README.md) |

---

## 4. Pick Your Track

| Track | Who | Sequence | Time |
|---|---|---|---|
| **Beginner** | 0–6 months | [Fundamentals](01-foundations/01-system-design-basics/01-fundamentals.md) → [Networking](01-foundations/02-hardware-and-networking/02-networking.md) → [Storage](01-foundations/02-hardware-and-networking/01-storage-fundamentals.md) → [Databases](01-foundations/03-database-foundations/01-databases.md) → [Load Balancers](02-building-blocks/01-networking/01-load-balancers.md) → [Caching](02-building-blocks/02-performance/01-caching-layer.md) → Easy HLD ([URL Shortener](05-hld-problems/01-easy/url-shortener.md), [Pastebin](05-hld-problems/01-easy/pastebin.md), [Rate Limiter](05-hld-problems/01-easy/rate-limiter.md), [Unique ID](05-hld-problems/01-easy/unique-id-generator.md)) | 20–30 h |
| **Intermediate** | 6 months – 2 years | [Consistency](01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md) → [OAuth/JWT](01-foundations/04-security/02-oauth-jwt.md) → [Sharding](02-building-blocks/03-data-partitioning/01-sharding.md) → [Message Brokers](02-building-blocks/04-coordination/01-message-brokers.md) → [Scaling](03-scaling/01-scaling-fundamentals.md) → [DB Scaling](03-scaling/03-database-scaling.md) → [API Gateway](02-building-blocks/01-networking/03-api-gateway.md) → all Medium HLD | 40–60 h |
| **SDE-3 / Staff** | 2+ years | [HLD Methodology](05-hld-problems/00-methodology/README.md) → [Consensus](01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md) → [CDC](01-foundations/05-advanced-distributed-theory/03-change-data-capture.md) → [Kafka Internals](04-advanced-topics/03-internals/03-kafka-internals.md) → [Queueing & Tail Latency](03-scaling/05-queueing-and-tail-latency.md) → [Overload Control](03-scaling/06-overload-control-and-timeouts.md) → [Observability](04-advanced-topics/02-system-reliability/01-observability.md) → all Hard HLD + concurrency LLD | 60–100 h |

If you recognize the material but freeze on a fresh prompt, that is a derivation gap, not a knowledge gap: start with the [HLD](05-hld-problems/00-methodology/README.md) and [LLD](06-lld/00-methodology/README.md) methodology folders.

### 2-Week Crash Track

1. Learn the [HLD Template](07-interview-templates/01-frameworks/01-hld-template.md) and [45-Minute Walkthrough](07-interview-templates/04-practice-and-prep/06-45-minute-walkthrough.md) cold.
2. Drill [Capacity Estimation](07-interview-templates/02-cheat-sheets/02-capacity-estimation.md) and [Numbers to Know](08-reference/numbers-to-know.md).
3. Study all of [02 — Building Blocks](02-building-blocks/README.md) with the [Cheatsheet](CHEATSHEET.md).
4. Solve the `9` Easy HLD cases, then Notification, Instagram, WhatsApp, Twitter, then 3–4 Hard cases (Payment, Uber, Search, Ticketmaster).
5. Review [SOLID](06-lld/02-solid-principles/README.md) plus Singleton, Factory, Strategy, Observer, State, and code the Tier 1 LLD problems below.

### Decision Shortcuts

| Question | Reference |
|---|---|
| Which database (Postgres vs Cassandra vs DynamoDB vs Redis)? | [Database Selection Tree](07-interview-templates/02-cheat-sheets/03-database-selection-tree.md) |
| Which GoF pattern fits this requirement? | [Design Patterns Guide](06-lld/03-design-patterns/README.md) |
| Which trade-off justifies my choice? | [Trade-Offs Cheat Sheet](07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md) |
| How do I size QPS, RAM, shards, bandwidth fast? | [Capacity Estimation](07-interview-templates/02-cheat-sheets/02-capacity-estimation.md) |
| How do failures propagate and get isolated? | [Failure Recovery Playbook](07-interview-templates/03-pitfalls-and-recovery/02-failure-recovery-playbook.md) |
| Which file covers concept X? | [Concept-to-Problem Map](07-interview-templates/02-cheat-sheets/05-concept-to-problem-map.md) |

### LLD Problem Priority

| Tier | Problems | Mechanisms Practiced |
|---|---|---|
| **Tier 1 (must code)** | [Parking Lot](06-lld/06-problems/01-core-problems/01-design-parking-lot.md), [Rate Limiter](06-lld/06-problems/01-core-problems/02-design-rate-limiter.md), [Tic-Tac-Toe](06-lld/06-problems/01-core-problems/03-design-tic-tac-toe.md), [Vending Machine](06-lld/06-problems/01-core-problems/04-design-vending-machine.md), [Splitwise](06-lld/06-problems/01-core-problems/05-design-splitwise.md) | Factory, Strategy, State, atomic locks, debt-graph simplification |
| **Tier 2 (frequent)** | [BookMyShow](06-lld/06-problems/02-frequent-problems/06-design-bookmyshow.md), [Elevator](06-lld/06-problems/02-frequent-problems/09-design-elevator-system.md), [LRU Cache](06-lld/06-problems/02-frequent-problems/13-design-lru-cache.md), [Food Delivery](06-lld/06-problems/02-frequent-problems/14-design-food-delivery.md), [Notification](06-lld/06-problems/02-frequent-problems/16-design-notification-system.md) | Seat locks + TTL, SCAN/LOOK scheduling, DLL + HashMap, Observer |
| **Tier 3 (niche)** | [Locker](06-lld/06-problems/02-frequent-problems/15-design-locker-service.md), [S3 Storage](06-lld/06-problems/04-advanced-niche/26-design-s3-object-storage.md), [Search Engine](06-lld/06-problems/04-advanced-niche/27-design-search-engine.md), [Version Control](06-lld/06-problems/04-advanced-niche/29-design-version-control.md), [Concurrent LRU](06-lld/06-problems/04-advanced-niche/35-design-concurrent-lru-cache.md), [Lock-Free Queue](06-lld/06-problems/04-advanced-niche/34-design-lock-free-queue.md) | Composite, inverted index, DAG hashing, striped locks & CAS |

---

## 5. Recommended 8-Week Execution Schedule

| Week | HLD & Distributed Focus | LLD & Pattern Focus | Verification & Review |
|---|---|---|---|
| **Week 1** | [HLD Framework](07-interview-templates/01-frameworks/01-hld-template.md), [Fundamentals](01-foundations/01-system-design-basics/01-fundamentals.md), [Numbers](08-reference/numbers-to-know.md) | [Four Pillars](06-lld/01-oop-fundamentals/four-pillars.md) & [Principles](06-lld/01-oop-fundamentals/principles.md) | Derive capacity math cold |
| **Week 2** | [Databases](01-foundations/03-database-foundations/01-databases.md), [Networking](01-foundations/02-hardware-and-networking/02-networking.md) & `02-building-blocks/` | All 5 [SOLID Principles](06-lld/02-solid-principles/README.md) in sequence | [Cheatsheet](CHEATSHEET.md) & [Flashcards](FLASHCARDS.md) Q1–Q30 |
| **Week 3** | All `01-easy/` HLD cases (`URL Shortener`, `Snowflake ID`, `Rate Limiter`, `Crawler`) | `Singleton`, `Factory`, `Strategy` + [Parking Lot](06-lld/06-problems/01-core-problems/01-design-parking-lot.md) | Solve Parking Lot 3x timed |
| **Week 4** | All `02-medium/` HLD cases (`Notification`, `Instagram`, `YouTube`, `WhatsApp`, `Twitter`) | `State`, `Observer` + [Vending Machine](06-lld/06-problems/01-core-problems/04-design-vending-machine.md) & [Tic-Tac-Toe](06-lld/06-problems/01-core-problems/03-design-tic-tac-toe.md) | Redraw flows via [FLOWCHARTS](FLOWCHARTS.md) |
| **Week 5** | Hard HLD Part 1 (`Distributed Cache`, `Chat`, `Search`) + [Scaling](03-scaling/README.md) | `Decorator`, `Composite`, `Chain` + [Rate Limiter](06-lld/06-problems/01-core-problems/02-design-rate-limiter.md) & [LRU Cache](06-lld/06-problems/02-frequent-problems/13-design-lru-cache.md) | [Flashcards](FLASHCARDS.md) Q31–Q60 |
| **Week 6** | Hard HLD Part 2 (`Payment`, `Uber`, `Drive`, `Kafka Queue`) + [Outbox](09-patterns/01-data-consistency/01-outbox-pattern.md) & [Saga](09-patterns/01-data-consistency/03-saga-pattern.md) | [Splitwise](06-lld/06-problems/01-core-problems/05-design-splitwise.md) + [Elevator](06-lld/06-problems/02-frequent-problems/09-design-elevator-system.md) | Trace concurrency locks cold |
| **Week 7** | [Microservices](04-advanced-topics/01-distributed-architecture/03-microservices.md), [Observability](04-advanced-topics/02-system-reliability/01-observability.md), [Kafka/Redis/Postgres Internals](04-advanced-topics/03-internals/README.md) | Tier-2 LLD (`Hotel`, `Comment`, `Locker`) + [Concurrency](06-lld/04-concurrency/README.md) | [Trade-Off Sheet](07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md) |
| **Week 8** | `Ad Click`, `Stock Exchange`, `Google Maps`, `LLM Chat`, `RAG` + [AI Systems](../ai-engineering/17-ai-system-design-cases/README.md) | Tier-3 LLD (`Concurrent LRU`, `Lock-Free Queue`, `Version Control`) | [Flashcards](FLASHCARDS.md) Q61–Q110 + Mocks |

---

## 6. High-Signal Interview Anchor Habits

1. **Trade-offs over tool names:** Never stop at *"Use Redis"* — state *"Redis sorted sets deliver sub-millisecond rank reads, trading volatile RAM capacity and requiring persistence/DB write-through recovery."*
2. **Capacity-driven bottlenecks:** Always compute Write QPS, Read QPS, `5`-year bytes, and peak egress Mbps upfront so bottleneck choices (`read replicas` vs `write sharding` vs `CDN`) follow arithmetic, never guesses.
3. **Production completeness:** Every design specifies failure isolation (`circuit breaker`, `bulkhead`, `timeout budgets`), idempotency/reconciliation, and SLO alerting before closing.
4. **LLM depth cross-linked:** Classical ML design stays in [ML System Design](08-reference/ml-system-design.md), while production RAG, KV-cache serving, and agents live in [AI Engineering](../ai-engineering/README.md).

---

## 7. Final Two Weeks Before the Interview

- **Week −2:** re-read consistency, Kafka and Raft; solve 3–4 Hard HLD problems from a blank page, then compare with the lesson; review the Interview Angles section of each building block.
- **Week −1:** mock interviews on your weakest components; re-read [System Reliability](04-advanced-topics/02-system-reliability/README.md), since observability and SLOs signal seniority; practice storage, bandwidth and QPS estimation until the orders of magnitude are automatic.
