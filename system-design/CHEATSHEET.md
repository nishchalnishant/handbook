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

## 6. Overload, Queueing & API Contracts

Overload is a queueing problem before it is a capacity problem: once utilization passes the knee, every extra request adds waiting time for everyone. Bound the queue, shed early, and pass a shrinking deadline down the call chain.

| Quantity | Rule | Worked value |
|---|---|---|
| Little's Law | `L = λ × W` | 10,000 req/s × 0.200 s = 2,000 in flight |
| Utilization knee | latency multiplier `1 / (1 − ρ)` | 50% → 2x, 80% → 5x, 90% → 10x, 95% → 20x |
| Amdahl ceiling | max speedup `1 / s` | `s = 0.05` → 20x; N = 100 gives 16.8x |
| Fan-out tail | `1 − (1 − p)^n` | `p = 0.01`, `n = 100` → 63.4% of requests see a slow call |
| Hedged request | duplicate after p95, both slow | `0.01²` = 0.0001 per call; about 0.995% of 100-call requests stay slow (+5% load) |
| Queue wait | depth ÷ drain rate | 1,000 entries at 500/s = 2 s; cap at 500 for a 1 s client timeout |
| Admission cap | served = in-flight ÷ latency | 2,000 slots at 0.2 s = 10,000/s; 15,000/s offered rejects 5,000/s (33%) |
| Retry budget | fleet-wide retry share | 10–20% of total requests, not a per-request count |
| Research agent ceiling | tasks × per-task cap | 500K/day × $0.50 = $250K/day |
| E-commerce TTFT | sum of stages | 50 + 20 + 80 + 30 + 100 + 50 + 800 + 200 = 1,330 ms against a 1.5 s target |
| Password hashing | guess rate | plain SHA-256 ~10^10/s on GPU; bcrypt cost 12 ~250 ms per hash |
| DNS failover | TTL caching | 300 s to 86,400 s; a 24 h TTL can keep a dead IP for 24 h |

**Rules that follow from the table:**

- **Deadlines, not timeouts:** forward the absolute deadline and subtract elapsed time at each hop. A 4.0 s dependency timeout inside a 2 s user budget keeps doing work the client has abandoned.
- **Bound every queue:** cap depth at drain rate × client timeout. Entries past that point are dead on arrival.
- **Shedding order:** shed selectively > brownout > bounded queue > fall over. Shed at the edge by priority, before expensive work starts.
- **API writes:** insert the idempotency key row first under a unique constraint, and require `If-Match` on updates (`412` on mismatch, `428` when missing).

Sources: [Queueing and Tail Latency](03-scaling/05-queueing-and-tail-latency.md), [Overload Control and Timeouts](03-scaling/06-overload-control-and-timeouts.md), [API Design Contracts](02-building-blocks/05-composition/02-api-design-contracts.md), [Load Balancers](02-building-blocks/01-networking/01-load-balancers.md).

---

## 7. ML Systems, Probabilistic Structures & New Hard Designs

ML systems are judged on freshness, latency tails and training-serving consistency as much as on QPS. The numbers below come from the lessons; each derived value is worked out in the lesson it cites.

| Quantity | Rule | Worked value |
|---|---|---|
| Serving mode | Batch, online, streaming or hybrid | Batch about 1 ms lookup; online 10 to 100 ms; streaming seconds; hybrid 20 to 80 ms |
| Ad latency budget | Cheap pre-filter, then the full model on survivors | 100 ms end to end, judged at p99 |
| Negative sampling correction | `p_true = p_s / (p_s + (1 - p_s) / w)`, `w` = keep rate for negatives | `w = 0.1`, `p_s = 0.2` → `0.0244` |
| Calibration check | Predicted ÷ actual, per slice | Target about 1.0; a 2x gap misprices every auction |
| Fraud threshold | `c_FP / (c_FP + c_FN)` from the cost matrix, not 0.5 | $5 friction vs $95 loss → `0.05` |
| Cold item exploration | Quota of impressions to items under 1,000 views | 1 to 2% of impressions |
| Cold user adaptation | Session features from the first interactions | First 5 interactions |
| Reciprocal Rank Fusion | `score = Σ 1 / (k + rank)`, `k` = 60 | Rank 1 and rank 3 → `1/61 + 1/63` ≈ `0.0323` |
| Feature store reads | Online key lookup vs offline scan | Online 1 to 5 ms; offline minutes; online hundreds of GB; offline petabytes |

**Probabilistic structures** ([lesson](02-building-blocks/02-performance/05-probabilistic-data-structures.md)):

| Structure | Question | Size or error | Worked value |
|---|---|---|---|
| Bloom | Membership | `m/n = -ln(p) / (ln 2)²` ≈ 9.6 bits per item at 1% | 1M items ≈ 1.2 MB; about 7 hash functions |
| Cuckoo | Membership with delete | About 12 bits per item at 1% | Use when items leave the set |
| Count-Min | Frequency | `w = ⌈e/ε⌉`, `d = ⌈ln(1/δ)⌉`; overestimate ≤ `εN` | `ε = 0.001`, `δ = 0.01` → 2,719 × 5 counters; error ≤ 10⁶ at `N = 10⁹` |
| HyperLogLog | Distinct count | Standard error `1.04 / √m`; 12 KB in Redis | `m = 16,384` → about 0.81%; merges by register max |
| t-digest | Quantiles | A few KB; most accurate in the tails | Read p99 and p99.9 from centroids |
| MinHash | Jaccard similarity | `√(J(1 − J) / k)` | `J = 0.5`, `k = 100` → standard error 0.05 |

**New HLD forks:**

| Problem | Option A | Option B | Number to remember |
|---|---|---|---|
| [Proximity service](05-hld-problems/03-hard/proximity-service.md) | Geohash prefix (any KV or SQL store) | Quadtree in memory (adapts to density) | Split a node into four above about 100 businesses; replicate the small data set rather than shard it |
| [Collaborative editor](05-hld-problems/03-hard/collaborative-editor.md) | OT behind a central server | CRDT with no coordinator | OT transforms against concurrent ops; CRDT keeps an id and a tombstone per character |
| [Object storage](05-hld-problems/03-hard/object-storage.md) | 3x replication | Erasure coding | About 1.5x overhead; write data first, commit metadata second, then garbage-collect orphans |
| [Top-K heavy hitters](05-hld-problems/02-medium/top-k-heavy-hitters.md) | Exact counter map | Space-Saving or Count-Min plus a candidate heap | Memory fixed regardless of key count; per-minute buckets for a trending window |

**Rules that follow from the tables:**

- **Freshness is a product decision:** pick the serving mode from the staleness the product can tolerate, not from the model's size.
- **Thresholds come from costs:** a fraud or ad cut-off is the point where expected cost is minimized.
- **Match sketch to question:** Count-Min for heavy hitters only, HyperLogLog for counts but not intersections, t-digest for tails, MinHash plus LSH for near-duplicates.

Sources: [ML Systems](05-hld-problems/04-ml-systems/README.md), [ML System Design Framework](05-hld-problems/04-ml-systems/01-ml-system-design-framework.md), [Feature Store and Training Pipeline](05-hld-problems/04-ml-systems/08-feature-store-and-training-pipeline.md), [Search Ranking](05-hld-problems/04-ml-systems/06-search-ranking.md), [Ad Click Prediction](05-hld-problems/04-ml-systems/04-ad-click-prediction.md), [Fraud Detection](05-hld-problems/04-ml-systems/05-fraud-detection.md), [Proximity Service](05-hld-problems/03-hard/proximity-service.md), [Object Storage](05-hld-problems/03-hard/object-storage.md), [Top-K Heavy Hitters](05-hld-problems/02-medium/top-k-heavy-hitters.md).
