---
module: "System Design"
topic: "Cheatsheet"
subtopic: "Capacity math, latency ladder, storage/cache/queue trade-offs, GoF triggers & traps"
prerequisites: []
difficulty: "intermediate"
tags: ["cheatsheet", "capacity-estimation", "trade-offs", "patterns", "hld", "lld"]
status: "unread"
---

# System Design Cheatsheet: Math, Trade-Offs & Pattern Triggers

A single-page interview cram sheet pairing core numbers every engineer must compute cold, architecture fork rules, LLD SOLID/GoF pattern triggers, and fatal traps — all linked directly to canonical lessons.

---

## 1. Latency Numbers, Throughput & Capacity Math

Memorize exact orders of magnitude for live back-of-the-envelope calculations ([Numbers Every Engineer Should Know](08-reference/numbers-to-know.md), [Capacity Estimation](07-interview-templates/02-cheat-sheets/02-capacity-estimation.md)):

| Operation / Resource | Typical Latency / Bound | Design Consequence |
|---|---|---|
| **L1 / L2 Cache Reference** | `0.5 ns` / `7 ns` | CPU cache-line locality dominates hot inner loops |
| **Main Memory (RAM) Read** | `~100 ns` | In-memory Redis/indexes serve ~100K+ ops/sec/shard cleanly |
| **Redis / Intra-AZ Network RTT** | `0.25 – 0.5 ms` | Single cache check stays safely within `< 1 ms` budget |
| **NVMe SSD Random Read (`4 KB`)** | `~100 – 150 μs` | LSM/B-Tree lookups scale ~10x–50x faster than spinning disk |
| **Same-Region Cross-AZ RTT** | `~0.5 – 2 ms` | Quorum synchronous writes across 3 AZs cost `1–2 ms` |
| **Cross-Continent RTT (US-East $\leftrightarrow$ EU)** | `~70 – 150 ms` | Requires CDN edge termination + regional read replicas |

**Back-of-the-Envelope Shortcuts:**
- `1 Day` = `86,400 sec` ($\approx 10^5$ sec for quick division) $\implies$ **`1M req/day` $\approx$ `12 QPS`**, **`100M req/day` $\approx$ `1,150 QPS`**.
- **Peak multiplier:** Always budget `2x–3x` average QPS (or `5x–10x` for flash-sale / ticket drops).
- **Replication storage:** `Raw_records * bytes_per_record * replication_factor(3) * retention_years`.
- **80/20 Cache Rule:** Sizing RAM for **20% of daily active working set** serves ~80% of total reads ([Caching Layer](02-building-blocks/02-performance/01-caching-layer.md)).

---

## 2. Core HLD Architecture Forks & Deciding Questions

| Fork | Option A | Option B | Deciding Question ([Trade-offs](07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md)) |
|---|---|---|---|
| **Consistency vs. Availability (`CAP`/`PACELC`)** | **CP** (`Spanner`, `ZooKeeper`, `etcd`, quorum Postgres) — refuses writes under split | **AP** (`Cassandra`, `DynamoDB` eventual) — always writable, reconciles later | Cost of a wrong balance/double-booking vs. unavailability? |
| **SQL vs. NoSQL** | **RDBMS (`Postgres/MySQL`)** — ACID, joins, unique constraints | **Wide-Column / KV (`Cassandra/Dynamo`)** — linear sharded write scale | Need multi-row ACID invariants or arbitrary relational queries? |
| **Cache Pattern** | **Cache-Aside** (safe fallback, brief stale reads) | **Write-Through / Write-Behind** (hot cache, write penalty or async data-loss risk) | Can we lose un-flushed cache mutations on node crash? |
| **Fan-Out Delivery** | **Fan-Out on Write (Push)** — fast feed reads, write explosion on celebrities | **Fan-Out on Read (Pull)** — zero celebrity write amplification, heavy read fan-in | Hybrid: push normal users (<10K followers), pull celebrities! |
| **Sync vs. Async + Outbox** | **Sync REST/gRPC** — immediate user feedback, tight coupling | **Kafka + Transactional Outbox / Saga** — absorbs traffic bursts, decoupled retries | Must the HTTP response block on slow downstream side effects? |
| **Push Realtime Channel** | **SSE** (`1-way server -> client`, HTTP/2 multiplexed, LLM streaming) | **WebSockets** (`2-way persistent`, chat, games) | Does the client push high-frequency upstream frames continuously? |

---

## 3. Storage & Middleware Internals Matrix

| System | Storage Engine / Write Path | Read / Scaling Sweet Spot | Critical Failure Trap ([Internals](04-advanced-topics/03-internals/README.md)) |
|---|---|---|---|
| **PostgreSQL / MySQL** | B+Tree + WAL (`MVCC` / Redo+Undo logs) | Complex relational ACID queries, read replicas | Idle long transactions stall `VACUUM` $\to$ table bloat & wraparound |
| **Cassandra / LSM-Trees** | Commit Log $\to$ MemTable $\to$ Immutable SSTables | Massive write throughput, time-series (`W+R > N` quorum) | Unbounded tombstones from frequent `DELETE`s murder range scans |
| **DynamoDB** | Consistent-hash partitions (`1,000 WCU` / `3,000 RCU` per shard) | Predictable key/sort-key reads & sparse GSIs | Hot partition key (`date=today`) throttles despite idle table capacity |
| **Redis** | Single-threaded event loop + Lua atomicity | `< 1 ms` caches, sorted-set leaderboards, counters | Slow `KEYS *` / O(N) Lua scripts block *all* concurrent clients |
| **Kafka** | Append-only partitioned segment logs + `sendfile` zero-copy | High-throughput ordered event streaming, replay | `min.insync.replicas` misset with `acks=1` silently loses data on leader crash |

---

## 4. LLD Principles, SOLID & GoF Pattern Triggers

| Need / Interview Trigger | GoF / Concurrency Pattern | Core Class Structure ([LLD Patterns](06-lld/03-design-patterns/README.md)) |
|---|---|---|
| **Only one shared coordinator / pool** | **Singleton** (`Enum` / Double-Checked `volatile`) | Private constructor + thread-safe `getInstance()` |
| **Swappable runtime pricing / eviction / rate-limit algorithm** | **Strategy** | Context composes `Algorithm` interface (`PricingStrategy`) |
| **Object behavior changes radically per lifecycle state** | **State** (`VendingMachine`, `Elevator`, `Order`) | Explicit `State` implementations handling transitions cleanly |
| **Broadcast changes across decoupled listeners** | **Observer** (`EventBus`, notifications, feeds) | Subject notifies subscribed `Observer` callbacks without tight coupling |
| **Wrap extra logging/auth/compression cleanly at runtime** | **Decorator** (`Logger`, coffee pricing, stream wrappers) | Implements same interface while wrapping delegate instance |
| **Uniform operations across trees (files & folders, org nodes)** | **Composite** (`S3/FileSystem`, nested menus) | `Component` interface implemented by `Leaf` and `Composite` |
| **Sequential validation / escalation handlers** | **Chain of Responsibility** (`Auth -> RateLimit -> WAF`) | Handler invokes `next.handle(req)` or short-circuits cleanly |
| **Decouple slow consumers from burst producers safely** | **Bounded Producer-Consumer** + `Condition` / `BlockingQueue` | Explicit lock + `not_full` / `not_empty` condition waits |

**SOLID One-Line Checks:** **SRP** (one stakeholder reason to change) $\to$ **OCP** (extend behavior without editing tested core) $\to$ **LSP** (subtypes never break parent contracts or throw unexpected unsupported ops) $\to$ **ISP** (small role interfaces prevent stub methods) $\to$ **DIP** (high-level policies depend on interfaces, never DB drivers).

---

## 5. High-Severity Interview Traps

1. **Ignoring Write Amplification / Hot Keys:** Caching 99% of reads still melts Redis if one celebrity post/key funnels 50K req/s onto a single Redis shard (`key + random shard suffix` or local in-proc micro-cache fixes it).
2. **Dual-Write DB + Kafka Race:** Writing to Postgres and separately publishing to Kafka inside an HTTP handler loses events on crash between steps — solve with **Transactional Outbox + CDC** ([Outbox Pattern](09-patterns/01-data-consistency/01-outbox-pattern.md)).
3. **`301` vs `302` Redirect in URL Shortener:** Using permanent `301` lets browsers cache redirects forever, blinding analytics completely.
4. **Polling Instead of Distributed Locks with Fencing Tokens:** Redis `SET NX` alone allows a stalled GC-paused client to overwrite storage *after* lock expiry — pair locks with monotonic **fencing tokens** checked at storage ([Distributed Locks](02-building-blocks/04-coordination/02-distributed-locks.md)).
5. **Forgetting Lock Ordering in LLD Transfer/Booking:** Transferring from account `A -> B` while another thread locks `B -> A` causes deadlock — always acquire locks in strict canonical order (`min(id), max(id)`).
