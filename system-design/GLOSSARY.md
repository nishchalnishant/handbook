---
module: "System Design"
topic: "Glossary"
subtopic: "90 essential A–Z HLD, Distributed Systems, Internals & LLD definitions with links"
prerequisites: []
difficulty: "beginner"
tags: ["glossary", "definitions", "hld", "lld", "distributed-systems", "system-design"]
status: "unread"
---

# System Design Glossary: A–Z Comprehensive Reference

90 essential High-Level Design, Low-Level Design, distributed systems, and database engineering terms organized A–Z with crisp definitions, production traps, and verified links to canonical modules.

---

## A

### Abstract Factory
- **Definition:** Creational GoF pattern exposing an interface for creating families of related, compatible objects (e.g., `GUIFactory` creating matching `Button` + `Checkbox`) without hardcoding concrete classes.
- **Production Trap:** Adding a new product type forces changes across every existing factory subclass.
- 🔗 *Related Lesson:* [Abstract Factory](06-lld/03-design-patterns/01-creational/abstract-factory-pattern.md)

### ACID vs. BASE
- **Definition:** Relational transaction guarantees (**Atomicity, Consistency, Isolation, Durability**) versus availability-oriented NoSQL semantics (**Basically Available, Soft state, Eventually consistent**).
- **Production Trap:** Choosing BASE carelessly for ledger debits allows double-spending across partitioned nodes.
- 🔗 *Related Lesson:* [Databases](01-foundations/03-database-foundations/01-databases.md)

### Adapter Pattern
- **Definition:** Structural pattern wrapping an incompatible legacy or third-party interface (`LegacyPayAPI`) inside the clean contract expected by new domain callers.
- **Production Trap:** Putting heavy business logic inside adapters blurs integration glue with core domain rules.
- 🔗 *Related Lesson:* [Adapter Pattern](06-lld/03-design-patterns/02-structural/adapter-pattern.md)

---

## B

### Backpressure
- **Definition:** Upstream flow-control signal (bounded queues, HTTP `429`, gRPC windowing, Kafka consumer pause) preventing fast producers from OOM-crashing slow consumers.
- **Production Trap:** Unbounded in-memory worker queues delay visibility until the entire server heap dies.
- 🔗 *Related Lesson:* [Distributed Concepts](04-advanced-topics/01-distributed-architecture/02-distributed-concepts.md)

### Bloom Filter
- **Definition:** Compact probabilistic bitset testing set membership via $k$ independent hashes with **zero false negatives** and tuned bounded false positives.
- **Production Trap:** Standard Bloom filters prohibit element deletion (`delete(x)` clears shared bits for other keys).
- 🔗 *Related Lesson:* [Bloom Filters](02-building-blocks/02-performance/04-bloom-filter.md)

### B+ Tree vs. LSM-Tree
- **Definition:** Read-optimized balanced disk tree updating pages in place (**B+ Tree**, Postgres/MySQL) versus sequential append-only **MemTable + SSTables** optimizing high write throughput (**LSM-Tree**, Cassandra/RocksDB).
- **Production Trap:** LSM range scans slow sharply under heavy tombstone accumulation from frequent overwrites/deletes.
- 🔗 *Related Lesson:* [Index Structures](04-advanced-topics/03-internals/01-index-structures.md)

### Bulkhead Pattern
- **Definition:** Failure-isolation partitioning separating thread pools, connection pools, or queues by downstream dependency so one slow vendor cannot starve healthy routes.
- **Production Trap:** Sharing one global HTTP client thread pool causes a single stalled payment gateway to freeze login/browse endpoints too.
- 🔗 *Related Lesson:* [Bulkhead Pattern](09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md)

### Builder Pattern
- **Definition:** Creational pattern constructing complex immutable or configurable objects (`HttpRequest`, `QueryPlan`, `PipelineConfig`) step-by-step while validating cross-field invariants inside `.build()`.
- **Production Trap:** Exposing a zero-validation telescoping constructor allows partially initialized invalid state into core workflows.
- 🔗 *Related Lesson:* [Builder Pattern](06-lld/03-design-patterns/01-creational/builder-pattern.md)

---

## C

### Cache-Aside (Lazy Loading)
- **Definition:** Default caching pattern where the app reads Redis first, falls back to DB on miss to populate cache (`TTL`), and invalidates keys after writes.
- **Production Trap:** Concurrent cold misses on a hot key launch thundering-herd DB storms unless serialized via **Single-Flight coalescing**.
- 🔗 *Related Lesson:* [Caching Layer](02-building-blocks/02-performance/01-caching-layer.md)

### Cache Stampede (Thundering Herd)
- **Definition:** Simultaneous expiration or eviction of a heavily requested cache key triggering thousands of duplicate database queries at once.
- **Production Trap:** Cascading retries double downstream DB CPU load during recovery (`use single-flight + jittered TTLs`).
- 🔗 *Related Lesson:* [Caching Layer](02-building-blocks/02-performance/01-caching-layer.md)

### CAP Theorem & PACELC
- **Definition:** Under network partitions (**P**), distributed stores choose Consistency (**C**) or Availability (**A**); **PACELC** adds that even *else* (**E**), systems trade Latency (**L**) vs Consistency (**C**).
- **Production Trap:** Treating CAP as an all-day binary choice misses normal-case quorum replication latency costs.
- 🔗 *Related Lesson:* [Consistency & Conflicts](01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md)

### CAS (Compare-And-Swap) & Optimistic Locking
- **Definition:** Atomic CPU or SQL conditional update (`UPDATE ... SET balance = 90, version = version + 1 WHERE version = 4`) detecting concurrent races without holding pessimistic locks.
- **Production Trap:** High-contention rows (celebrity inventory counters) suffer massive optimistic retry spin storms; use sharded counters or serialized workers instead.
- 🔗 *Related Lesson:* [High-Contention Counter](06-lld/06-problems/04-advanced-niche/36-design-high-contention-counter.md)

### Change Data Capture (CDC)
- **Definition:** Streaming committed database row mutations asynchronously directly from the WAL/binlog (`Debezium -> Kafka`) without double-writing in app code.
- **Production Trap:** Schema migrations altering source tables without consumer schema governance break downstream pipelines silently.
- 🔗 *Related Lesson:* [Change Data Capture](01-foundations/05-advanced-distributed-theory/03-change-data-capture.md)

### Chaos Engineering
- **Definition:** Controlled fault injection (`packet loss`, `AZ drain`, `broker kill`) run deliberately on staging/production under strict blast-radius stop triggers.
- **Production Trap:** Injecting failures without clear steady-state SLO assertions or automated aborts turns experiments into outages.
- 🔗 *Related Lesson:* [Chaos Engineering](04-advanced-topics/02-system-reliability/02-chaos-engineering.md)

### Circuit Breaker
- **Definition:** Finite-state resilience wrapper (`Closed -> Open -> Half-Open`) short-circuiting calls to degraded dependencies immediately after failure thresholds breach.
- **Production Trap:** Missing jitter on `Half-Open` probe timing causes synchronized probe bursts across all callers simultaneously.
- 🔗 *Related Lesson:* [Circuit Breakers](02-building-blocks/02-performance/03-circuit-breaker.md)

### Chain of Responsibility Pattern
- **Definition:** Behavioral pipeline passing requests along a sequence of decoupled handlers (`Auth -> RateLimit -> Validator -> Execute`) where each handler processes or short-circuits independently.
- **Production Trap:** Building deep middleware chains without explicit request-scoped deadlines obscures failure sources during outages.
- 🔗 *Related Lesson:* [Chain of Responsibility](06-lld/03-design-patterns/03-behavioral/chain-of-responsibility.md)

### Command Pattern
- **Definition:** Reifying an action request (`ExecutePayment`, `TextInsertCmd`) into a standalone object carrying receiver and parameters to support queueing, audit logs, macros, and `undo()`/`redo()`.
- **Production Trap:** Storing full snapshots inside every command bloats undo stacks — capture minimal inverse deltas instead.
- 🔗 *Related Lesson:* [Command Pattern](06-lld/03-design-patterns/03-behavioral/command-pattern.md)

### Clean Architecture / Dependency Inversion (DIP)
- **Definition:** Layering domain entities and business use cases strictly independent of databases/web frameworks by routing dependencies inward through interfaces (`Ports & Adapters`).
- **Production Trap:** Passing raw ORM database models cleanly into REST controllers leaks SQL schemas into external API contracts.
- 🔗 *Related Lesson:* [Clean Architecture](06-lld/05-architecture-and-data/01-clean-architecture.md)

### Composite Pattern
- **Definition:** Structural GoF pattern allowing individual leaf objects (`File`) and containers (`Directory`) to share one recursive tree interface uniformly.
- **Production Trap:** Deep cyclic parent/child bugs occur unless add/move methods reject ancestor loops.
- 🔗 *Related Lesson:* [Composite Pattern](06-lld/03-design-patterns/02-structural/composite-pattern.md)

### Consensus (`Raft` / `Paxos`)
- **Definition:** Fault-tolerant distributed protocol achieving majority-quorum agreement ($\lfloor N/2 \rfloor + 1$) on an ordered replicated state log (`etcd`, `ZooKeeper`).
- **Production Trap:** Deploying an even number (`2` or `4`) of nodes lowers fault tolerance while splitting ties reliably — always deploy odd quorum clusters (`3` or `5`).
- 🔗 *Related Lesson:* [Consensus Algorithms](01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md)

### Consistent Hashing
- **Definition:** Mapping keys and nodes onto a logical hash ring with virtual nodes (**vnodes**) so adding/removing 1 of $N$ nodes moves only $\sim 1/N$ of keys cleanly.
- **Production Trap:** Too few vnodes per physical machine skews key distribution heavily under small cluster sizes.
- 🔗 *Related Lesson:* [Consistent Hashing](02-building-blocks/03-data-partitioning/03-consistent-hashing.md)

### CQRS (Command Query Responsibility Segregation)
- **Definition:** Separating transactional write-optimized models (`Commands`) from asynchronously materialized denormalized read views (`Queries`).
- **Production Trap:** Introducing unnecessary eventual-consistency lag on simple CRUD apps when a single indexed relational database suffices.
- 🔗 *Related Lesson:* [CQRS + Event Sourcing](09-patterns/02-architecture-and-scaling/01-cqrs-event-sourcing.md)

### CRDT (Conflict-Free Replicated Data Type)
- **Definition:** Mathematically associative/commutative state structure (`PN-Counter`, `OR-Set`, text RGA) merging concurrent offline/multi-region edits deterministically with zero central coordination.
- **Production Trap:** Unbounded tombstone metadata inside complex CRDT documents inflates payloads without compaction.
- 🔗 *Related Lesson:* [Global Distribution](03-scaling/04-global-distribution.md)

---

## D

### Dead-Letter Queue (DLQ)
- **Definition:** Isolated overflow topic storing poison-pill events that failed maximum retry budgets so healthy consumer partitions continue processing cleanly.
- **Production Trap:** Treating DLQs as write-only trash bins instead of alerting and replaying after bug fixes silently drops customer state.
- 🔗 *Related Lesson:* [Message Brokers](02-building-blocks/04-coordination/01-message-brokers.md)

### Decorator Pattern
- **Definition:** Structural pattern dynamically wrapping target implementations with cross-cutting behaviors (`logging`, `caching`, `retries`) conforming to the same interface.
- **Production Trap:** Deep multi-layer decorator stacks obscure stack traces and complicate runtime equality comparisons.
- 🔗 *Related Lesson:* [Decorator Pattern](06-lld/03-design-patterns/02-structural/decorator-pattern.md)

### Distributed Lock & Fencing Token
- **Definition:** Cluster-wide exclusion lease (`Redis Redlock`/`ZooKeeper`/`etcd`) paired with a strictly increasing **fencing token** checked by the downstream storage server.
- **Production Trap:** Omitting server-side fencing tokens lets a JVM GC-stalled client mutate storage after its lease already passed to another worker!
- 🔗 *Related Lesson:* [Distributed Locks](02-building-blocks/04-coordination/02-distributed-locks.md)

### Double-Checked Locking (DCL)
- **Definition:** Thread-safe lazy initialization checking `if instance is None` unlocked, acquiring a mutex, then re-checking inside (`volatile` mandatory in Java/C++ to forbid instruction reordering).
- **Production Trap:** Omitting `volatile` allows threads to read a non-null pointer to uninitialized memory cleanly.
- 🔗 *Related Lesson:* [Thread-Safe Singleton](06-lld/04-concurrency/thread-safe-singleton.md)

### Dual-Write Problem
- **Definition:** Race condition when a service mutates a database *and* publishes to a message broker separately without atomic commit guarantees—leaving the two systems permanently out of sync on crash.
- **Production Trap:** Trying distributed 2PC across Postgres + Kafka cripples availability; use **Transactional Outbox + CDC** instead.
- 🔗 *Related Lesson:* [Outbox Pattern](09-patterns/01-data-consistency/01-outbox-pattern.md)

---

## E

### Encapsulation vs. Abstraction
- **Definition:** **Encapsulation** hides internal fields and validates state invariants behind access controls; **Abstraction** exposes essential high-level interface operations while masking implementation detail.
- **Production Trap:** Exposing raw mutable collection getters (`getItems() -> List`) destroys encapsulation by letting callers mutate internal invariants silently.
- 🔗 *Related Lesson:* [Four Pillars of OOP](06-lld/01-oop-fundamentals/four-pillars.md)

### Event Sourcing
- **Definition:** Persisting every state transition strictly as an immutable append-only event stream (`OrderPlaced`, `OrderPaid`) and deriving current entities by replaying/snapshotting events.
- **Production Trap:** Evolving historical event schemas safely over years demands strict versioned upcasters cleanly.
- 🔗 *Related Lesson:* [CQRS + Event Sourcing](09-patterns/02-architecture-and-scaling/01-cqrs-event-sourcing.md)

### Eventual Consistency
- **Definition:** Replicas converge asymptotically onto identical values once writes cease, prioritizing availability and sub-ms local writes over instant read freshness.
- **Production Trap:** Showing stale read-replica profiles right after user edits (`"did my save work?"`) unless read-your-own-writes pinning is applied.
- 🔗 *Related Lesson:* [Consistency & Conflicts](01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md)

### Exponential Backoff with Full Jitter
- **Definition:** Waiting `random(0, min(cap, base * 2^attempt))` between transient failure retries so disconnected fleets spread reconnect traffic uniformly instead of spiking in lockstep.
- **Production Trap:** Fixed/deterministic exponential delays without jitter still synchronize **thundering herd retry waves** right onto recovering backends.
- 🔗 *Related Lesson:* [Retries, Backoff & Idempotency](09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md)

---

## F

### Facade Pattern
- **Definition:** Structural pattern offering one clean simplified entrypoint (`OrderCheckoutFacade`) coordinating complex multi-subsystem calls (`Inventory + Payment + Shipping`).
- **Production Trap:** Allowing facades to accumulate domain business rules turns them cleanly into bloated God objects.
- 🔗 *Related Lesson:* [Facade Pattern](06-lld/03-design-patterns/02-structural/facade-pattern.md)

### Factory Method & Simple Factory
- **Definition:** Decoupling object creation (`createNotification(type)`) behind dedicated builder factories so calling code stays open cleanly to new subtypes (**OCP**).
- **Production Trap:** Burying giant `switch/if-else` concrete imports directly inside business services violates OCP.
- 🔗 *Related Lesson:* [Factory Pattern](06-lld/03-design-patterns/01-creational/factory-pattern.md)

### Fan-Out on Write vs. Fan-Out on Read
- **Definition:** Pre-pushing posts eagerly into follower timeline caches at publish time (**Push**) versus querying followed authors lazily when a user opens their feed (**Pull**).
- **Production Trap:** Pure push chokes queues when a celebrity with 50M followers tweets (`hybrid Push normal + Pull celebrity` wins).
- 🔗 *Related Lesson:* [Twitter / News Feed](05-hld-problems/02-medium/twitter-news-feed.md)

### Flyweight Pattern
- **Definition:** Sharing heavy immutable intrinsic object state (`font glyphs`, `chess piece textures`, `map tree meshes`) across millions of lightweight extrinsic instance handles cleanly.
- **Production Trap:** Mutating shared intrinsic state corrupts every referencing entity across memory globally.
- 🔗 *Related Lesson:* [Flyweight Pattern](06-lld/03-design-patterns/02-structural/flyweight-pattern.md)

---

## G

### Geohash / Quadtree / S2 Cells
- **Definition:** Spatial indexing techniques projecting `(lat, lon)` 2D coordinates onto prefix-searchable 1D grid buckets or adaptive trees for fast nearby-driver/merchant radius lookups.
- **Production Trap:** Raw boundary edge cases between neighboring Geohash prefixes require querying **all 8 adjacent cells** alongside the center bucket.
- 🔗 *Related Lesson:* [Ride-Sharing (Uber)](05-hld-problems/03-hard/ride-sharing.md)

### gRPC & Protocol Buffers
- **Definition:** Binary HTTP/2 RPC framework pairing strongly typed compact `protobuf` wire contracts with multiplexed bidirectional streaming and native cancellation deadlines.
- **Production Trap:** Routing gRPC over an L4 load balancer pins long-lived HTTP/2 streams onto one backend pod — use L7 HTTP/2 balancing or client-side xDS.
- 🔗 *Related Lesson:* [Networking Fundamentals](01-foundations/02-hardware-and-networking/02-networking.md)

### GSI vs. LSI (DynamoDB)
- **Definition:** **LSI** shares the base table's partition key & `10 GB` item collection cap cleanly for strong-consistent alternate sorts; **GSI** uses an independent partition key enabling scalable cross-partition async lookups.
- **Production Trap:** Overwriting a sparse/throttled GSI spills backpressure straight onto primary base table writes!
- 🔗 *Related Lesson:* [DynamoDB Internals](04-advanced-topics/03-internals/08-dynamodb-internals.md)

---

## H

### Horizontal vs. Vertical Scaling
- **Definition:** Adding cheaper stateless/sharded machines horizontally versus upgrading RAM/CPU onto a single node vertically (**scaling up** hits hardware ceilings and SPOF limits).
- **Production Trap:** Trying to scale writes linearly past a single database primary simply by adding read replicas ignores primary lock contention.
- 🔗 *Related Lesson:* [Scaling Fundamentals](03-scaling/01-scaling-fundamentals.md)

### Hot Partition / Hot Key
- **Definition:** Skewed workload driving disproportionate traffic onto a single shard/Redis slot/Kafka partition (`celebrity user`, `today's date key`), stalling one server while 99 others sit idle.
- **Production Trap:** Aggregate cluster CPU reads `12%` while user latency collapses cleanly behind one saturated shard.
- 🔗 *Related Lesson:* [Database Scaling](03-scaling/03-database-scaling.md)

---

## I

### Idempotency Key
- **Definition:** Client-generated unique UUID (`Idempotency-Key`) stored transactionally with request status/response so network timeouts and retries never double-charge or double-create state.
- **Production Trap:** Caching the idempotency payload in Redis alone *without* DB uniqueness coupling risks duplicate charge on Redis flush!
- 🔗 *Related Lesson:* [Retries, Backoff & Idempotency](09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md) · [Payment System](05-hld-problems/03-hard/payment-system.md)

### Interface Segregation Principle (ISP)
- **Definition:** SOLID rule favoring focused client-specific interfaces (`Workable`, `Eatable`) over monolithic "fat" interfaces forcing classes (`Robot`) to implement dummy throws.
- **Production Trap:** Fat interfaces push implementers directly into `UnsupportedOperationException` stubs that break LSP substitutability.
- 🔗 *Related Lesson:* [Interface Segregation Principle](06-lld/02-solid-principles/04-interface-segregation.md)

### Inverted Index
- **Definition:** Full-text search mapping from normalized token terms to sorted posting lists of `(doc_id, positions, TF)` for sub-50 ms boolean & BM25 ranked queries (`Elasticsearch`).
- **Production Trap:** Deep offset pagination (`from=50000`) forces every shard to collect/merge `50k` rows — use **`search_after`** keyset cursors instead.
- 🔗 *Related Lesson:* [Elasticsearch Internals](04-advanced-topics/03-internals/09-elasticsearch-internals.md)

### ISR (In-Sync Replicas)
- **Definition:** Set of Kafka follower brokers caught up with the partition leader's log (`acks=all` commits only once all `min.insync.replicas` persist the batch).
- **Production Trap:** Configuring `acks=all` alongside `min.insync.replicas=1` gives zero durability guarantees beyond the single leader.
- 🔗 *Related Lesson:* [Kafka Internals](04-advanced-topics/03-internals/03-kafka-internals.md)

---

## K

### Keyset (Cursor) Pagination vs. Offset Pagination
- **Definition:** Seeking next pages via indexed sort-key cursors (`WHERE created_at < last_ts ORDER BY created_at DESC LIMIT 20`) instead of `OFFSET 100000`.
- **Production Trap:** Large `OFFSET` scans and discards `N` rows per page *and* duplicates/skips items cleanly when new rows insert mid-scroll.
- 🔗 *Related Lesson:* [API Design Template](07-interview-templates/01-frameworks/03-api-design-template.md)

---

## L

### L4 vs. L7 Load Balancing
- **Definition:** Transport-layer forwarding inspecting IP/TCP tuples (`L4 NLB`, ultra-high throughput, TLS pass-through) vs application-layer routing parsing URLs/headers/cookies (`L7 ALB/Envoy`).
- **Production Trap:** Using L4 round-robin over long-lived HTTP/2 gRPC streams leaves all multiplexed RPCs pinned onto the exact same single backend pod!
- 🔗 *Related Lesson:* [Load Balancers](02-building-blocks/01-networking/01-load-balancers.md)

### Leaky Bucket vs. Token Bucket
- **Definition:** **Token Bucket** refills tokens at rate $r$ up to burst capacity $b$ cleanly permitting controlled bursts; **Leaky Bucket** drains requests out of a fixed FIFO queue at strict constant pacing.
- **Production Trap:** Confusing fixed-window counters (`2x` boundary burst glitch) with smooth Token/Sliding-Window enforcement.
- 🔗 *Related Lesson:* [Rate Limiting](02-building-blocks/02-performance/02-rate-limiting.md)

### Linearizability
- **Definition:** Strongest single-object consistency guarantee ensuring once any write completes, **all** subsequent reads globally see that write or a newer one in real-time order.
- **Production Trap:** Assuming simple single-leader async replication delivers linearizability (`lagged replicas serve stale reads!`).
- 🔗 *Related Lesson:* [Consistency & Conflicts](01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md)

### Liskov Substitution Principle (LSP)
- **Definition:** SOLID behavioral contract demanding subtypes (`Square` vs `Rectangle`, `ReadOnlyFile`) honor parent invariants cleanly without weakening preconditions or surprising callers.
- **Production Trap:** Subclassing `Square extends Rectangle` where `setWidth()` mutates `height` silently breaks caller area assertions.
- 🔗 *Related Lesson:* [Liskov Substitution Principle](06-lld/02-solid-principles/03-liskov-substitution.md)

---

## M

### Mediator Pattern
- **Definition:** Behavioral encapsulation centralizing chaotic $N$-to-$N$ peer communications (`chat rooms`, `air traffic tower`) cleanly through one hub object.
- **Production Trap:** Dumping all entity business rules inside the Mediator creates an unmaintainable monolithic god controller.
- 🔗 *Related Lesson:* [Mediator Pattern](06-lld/03-design-patterns/03-behavioral/mediator-pattern.md)

### Memento Pattern
- **Definition:** Behavioral snapshot capturing internal object state externally (`Undo/Redo` in text editors) without violating encapsulation by exposing private fields.
- **Production Trap:** Saving full state copies on huge canvases blows RAM quickly — store incremental delta commands or bounded history depth.
- 🔗 *Related Lesson:* [Memento Pattern](06-lld/03-design-patterns/03-behavioral/memento-pattern.md)

### Mutex vs. Semaphore
- **Definition:** **Mutex** grants strictly exclusive ownership (1 holder releases its own lock); **Semaphore** tracks $N$ anonymous concurrency permits across threads (`db connection pool`, `rate slot cap`).
- **Production Trap:** Calling `lock.acquire()` in inconsistent order (`A -> B` vs `B -> A`) causes circular thread deadlocks cleanly.
- 🔗 *Related Lesson:* [Concurrency Patterns](06-lld/04-concurrency/concurrency-patterns.md)

### MVCC (Multi-Version Concurrency Control)
- **Definition:** Maintaining row snapshots (`xmin/xmax` transaction IDs in Postgres, undo logs in InnoDB) so **readers never block writers and writers never block readers**.
- **Production Trap:** Long-running analytical transactions block PostgreSQL `VACUUM` from reclaiming old row versions, causing silent table bloat.
- 🔗 *Related Lesson:* [Database Internals](03-scaling/02-database-internals.md) · [PostgreSQL Internals](04-advanced-topics/03-internals/06-postgresql-internals.md)

---

## N

### Normalized vs. Denormalized Schema
- **Definition:** Minimizing duplicate updates cleanly via strict relational 3NF foreign keys versus duplicating pre-joined/computed summaries to serve read-heavy feeds in zero joins.
- **Production Trap:** Denormalizing financial ledgers invites inconsistent update anomalies where two fields disagree permanently.
- 🔗 *Related Lesson:* [Databases](01-foundations/03-database-foundations/01-databases.md)

---

## O

### Observer Pattern
- **Definition:** Behavioral publish-subscribe dependency notifying multiple registered listeners automatically whenever a subject's state mutates (`price ticks`, `status webhooks`).
- **Production Trap:** Failing to unregister expired listeners leaks memory indefinitely (**lapsed listener bug**).
- 🔗 *Related Lesson:* [Observer Pattern](06-lld/03-design-patterns/03-behavioral/observer-pattern.md)

### Open/Closed Principle (OCP)
- **Definition:** Entities stay open for extension (`plug in new PaymentMethod` via interface) yet closed for editing existing tested branching logic (`no edit to CheckoutService`).
- **Production Trap:** Adding another `elif method == "apple_pay"` inside core billing handlers for every product launch.
- 🔗 *Related Lesson:* [Open/Closed Principle](06-lld/02-solid-principles/02-open-closed.md)

### Outbox Pattern (Transactional Outbox)
- **Definition:** Writing business entity changes and an `outbox` event row inside the **exact same local ACID DB transaction**, leaving an async relay/Debezium worker to publish into Kafka reliably.
- **Production Trap:** Missing idempotency keys on consumers breaks duplicate event tolerance (`outbox gives at-least-once delivery!`).
- 🔗 *Related Lesson:* [Outbox Pattern](09-patterns/01-data-consistency/01-outbox-pattern.md)

---

## P

### Partitioning vs. Sharding
- **Definition:** **Partitioning** splits logical tables (`by month/hash`) inside or across storage engines cleanly; **Sharding** horizontally distributes rows across completely **independent physical database nodes** (`shared-nothing`).
- **Production Trap:** Cross-shard `JOIN`s and distributed transactions degrade tail latency dramatically; pick shard keys co-locating primary access paths!
- 🔗 *Related Lesson:* [Sharding](02-building-blocks/03-data-partitioning/01-sharding.md)

### Prefix Caching & KV-Cache Locality
- **Definition:** Reusing pre-computed system-prompt key/value transformer tensors across turns and routing multi-turn requests onto the exact GPU worker holding warm prefix caches.
- **Production Trap:** Random round-robin routing across LLM inference pods drops KV-cache hit rate cleanly to zero on long follow-ups!
- 🔗 *Related Lesson:* [LLM Chat System](05-hld-problems/03-hard/llm-chat-system.md)

### Producer-Consumer Pattern
- **Definition:** Decoupling concurrent generators and worker pools safely via a **bounded thread-safe queue** (`Condition` variables / `BlockingQueue`), capping memory while smoothing bursts.
- **Production Trap:** Neglecting graceful sentinel shutdown tokens (`poison pill`) orphans partially processed tasks during deploys.
- 🔗 *Related Lesson:* [Producer-Consumer](06-lld/04-concurrency/producer-consumer.md)

### Prototype Pattern
- **Definition:** Creational pattern cloning pre-initialized template objects (`clone()`) when object setup or cold resource allocation exceeds simple copy cost.
- **Production Trap:** Performing a shallow copy over nested mutable lists causes cloned instances to share state corruption silently.
- 🔗 *Related Lesson:* [Prototype Pattern](06-lld/03-design-patterns/01-creational/prototype-pattern.md)

### Proxy Pattern (Virtual, Protection, Caching)
- **Definition:** Structural surrogate implementing a target interface cleanly to enforce lazy initialization, access checks, or transparent remote/caching proxies before delegating.
- **Production Trap:** Confusing Decorator (stacks composable extra behavior) with Proxy (controls lifecycle or access to an underlying target).
- 🔗 *Related Lesson:* [Proxy Pattern](06-lld/03-design-patterns/02-structural/proxy-pattern.md)

---

## Q

### Quorum Replication ($R + W > N$)
- **Definition:** Dynamo-style replication tuning ensuring Read set ($R$) and Write set ($W$) overlap by at least one up-to-date node across $N$ replicas (`3` nodes: $W=2, R=2$).
- **Production Trap:** Strict overlap guarantees *a* fresh node was queried yet still needs **read repair / version vectors** to avoid stale sibling overwrites.
- 🔗 *Related Lesson:* [Replication](02-building-blocks/03-data-partitioning/02-replication.md)

---

## R

### Rate Limiter (Token / Sliding Counter)
- **Definition:** Edge gateway guardrail bounding client QPS (`Redis + atomic Lua EVALSHA`) using Token Bucket bursts or O(1) Sliding Window Counters to defend downstream availability.
- **Production Trap:** Non-atomic `GET -> INCR` sequences let concurrent bursts exceed limits; failing closed vs open depends cleanly on `/login` vs `/search` sensitivity.
- 🔗 *Related Lesson:* [Rate Limiter](05-hld-problems/01-easy/rate-limiter.md)

### Read-Through vs. Write-Behind Caching
- **Definition:** **Read-Through** delegates DB misses internally inside the cache library; **Write-Behind** acknowledges writes immediately from RAM while batching DB flushes asynchronously.
- **Production Trap:** Write-Behind silently drops un-flushed financial updates if a Redis shard crashes abruptly.
- 🔗 *Related Lesson:* [Caching Layer](02-building-blocks/02-performance/01-caching-layer.md)

### Reverse Proxy vs. API Gateway
- **Definition:** **Reverse Proxy** (`Nginx`, `Envoy`) routes HTTP connections, TLS termination, and load across backend servers; **API Gateway** adds auth (`JWT`/`OIDC`), schema checks, rate limiting, and per-tenant metrics.
- **Production Trap:** Cramming heavy domain orchestration inside Lua/JS gateway plugins creates an untestable distributed bottleneck.
- 🔗 *Related Lesson:* [Reverse Proxy](02-building-blocks/01-networking/02-reverse-proxy.md) · [API Gateways](02-building-blocks/01-networking/03-api-gateway.md)

### Retry Budget
- **Definition:** Capping maximum retries proportionally (`e.g., <= 10%` of live request volume) instead of blindly multiplying every failure $3\times$ across every microservice hop (**retry storm**).
- **Production Trap:** Three nested microservices retrying $3\times$ each amplify 1 slow DB call cleanly into $3^3 = \mathbf{27\times}$ load!
- 🔗 *Related Lesson:* [Retries, Backoff & Idempotency](09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md)

### RPO & RTO
- **Definition:** Disaster recovery targets: **RPO** (maximum permissible data loss measured backward in time, e.g., `< 5s`) and **RTO** (maximum downtime window to restore healthy serving).
- **Production Trap:** Zero RPO multi-region requires synchronous cross-region writes, multiplying tail write latency by WAN speed-of-light RTT!
- 🔗 *Related Lesson:* [Failure Recovery Playbook](07-interview-templates/03-pitfalls-and-recovery/02-failure-recovery-playbook.md)

---

## S

### Saga Pattern (`Choreography` vs `Orchestration`)
- **Definition:** Decomposing distributed workflows cleanly into sequences of local ACID transactions paired with compensating undo steps (`Reserve -> Charge -> Refund on fail`) without blocking `2PC` locks.
- **Production Trap:** Compensations can fail (`network blip during refund`); every compensating step must stay **retriable and idempotent** indefinitely!
- 🔗 *Related Lesson:* [Saga Pattern](09-patterns/01-data-consistency/03-saga-pattern.md)

### Service Discovery (`Client-Side` vs `Server-Side`)
- **Definition:** Dynamic registry tracking healthy ephemeral pod/instance IPs via heartbeats (`Consul`, `etcd`, Kubernetes `EndpointSlices`) so callers never hardcode IPs.
- **Production Trap:** Aggressive health-check timeouts declare healthy GC-pausing nodes dead prematurely, causing stampeding restarts (**flapping**).
- 🔗 *Related Lesson:* [Service Discovery](02-building-blocks/01-networking/04-service-discovery.md)

### Single-Flight Request Coalescing
- **Definition:** In-process deduplication collapsing $1,000$ simultaneous identical cache misses cleanly into **one** downstream database call shared across awaiting goroutines/threads.
- **Production Trap:** Sharing a single failing database error cleanly across callers demands strict bounded deadlines so one caller's cancel doesn't abort peers silently.
- 🔗 *Related Lesson:* [Caching Layer](02-building-blocks/02-performance/01-caching-layer.md)

### Single Responsibility Principle (SRP)
- **Definition:** SOLID rule stating a class/module should serve **one stakeholder/reason to change** cleanly (`SalaryCalculator` vs `EmployeeRepository`), minimizing merge conflicts and regression blast radius.
- **Production Trap:** Misreading SRP as *"one tiny method per class"* explodes simple apps into sterile boilerplate wrappers.
- 🔗 *Related Lesson:* [Single Responsibility Principle](06-lld/02-solid-principles/01-single-responsibility.md)

### Snowflake ID (Distributed Unique ID)
- **Definition:** 64-bit monotonic K-sorted distributed integer ID (`1 sign + 41ms timestamp + 5 DC + 5 machine + 12 sequence = 4,096 IDs/ms/node`) generated coordination-free per node.
- **Production Trap:** NTP clock step-backwards corrupts uniqueness unless nodes wait out backward drift cleanly or fail fast!
- 🔗 *Related Lesson:* [Unique ID Generator](05-hld-problems/01-easy/unique-id-generator.md)

### SSE (Server-Sent Events) vs. WebSockets
- **Definition:** Standard HTTP/HTTPS unidirectional event stream (`text/event-stream`, auto-reconnecting via `Last-Event-ID`, zero framing overhead for feeds & LLMs) vs full-duplex binary/text WebSockets.
- **Production Trap:** Picking WebSockets for simple unidirectional AI token streaming complicates L7 load balancing unnecessarily.
- 🔗 *Related Lesson:* [WebSockets, SSE & Long Polling](02-building-blocks/01-networking/06-websockets-sse.md)

### State Pattern
- **Definition:** Behavioral encapsulation replacing massive `if state == X:` switches cleanly with polymorphic state subclasses (`IdleState`, `HasCoinState`, `DispensingState`).
- **Production Trap:** Leaving transition ownership blurry between `Context` and `State` objects creates hidden tight coupling cleanly.
- 🔗 *Related Lesson:* [State Pattern](06-lld/03-design-patterns/03-behavioral/state-pattern.md)

### Strangler Fig Pattern
- **Definition:** Incrementally routing endpoints one slice at a time behind an edge gateway from a legacy monolith onto extracted microservices without high-risk big-bang rewrites.
- **Production Trap:** Sharing legacy tables directly between monolith and extracted services turns migrations into brittle **Distributed Monoliths**.
- 🔗 *Related Lesson:* [Strangler Fig](09-patterns/03-migration-and-pitfalls/01-strangler-fig.md)

### Strategy Pattern
- **Definition:** Behavioral encapsulation injecting swappable algorithms (`ShortestPathRouting`, `TokenBucketRateLimit`, `HourlyPricing`) cleanly via composition cleanly honoring OCP.
- **Production Trap:** Overusing Strategy for one immutable 3-line formula adds needless interface indirection.
- 🔗 *Related Lesson:* [Strategy Pattern](06-lld/03-design-patterns/03-behavioral/strategy-pattern.md)

---

## T

### Tail Latency Amplification (Fan-Out)
- **Definition:** Calling $N$ parallel independent backends to render one response amplifies slow odds dramatically: even if each service hits `99%` `< 10 ms`, calling $100$ pushes request probability of seeing `>=1` slow call to $1 - 0.99^{100} \approx \mathbf{63\%}$!
- **Production Trap:** Mitigate via **hedged requests** (retry second replica after p95 delay cleanly) and flat shallow fan-out designs.
- 🔗 *Related Lesson:* [Numbers Every Engineer Should Know](08-reference/numbers-to-know.md)

### Tail-Based vs. Head-Based Sampling
- **Definition:** **Head-based** tracing decides whether to keep a trace at ingress (`1%` fixed overhead); **tail-based** buffers full traces until completion so errors and `>p99` slow outliers are captured at `100%`.
- **Production Trap:** Tail-based collector pipelines run out of RAM under sudden latency spikes unless memory-bounded ring buffers drop normal traces early.
- 🔗 *Related Lesson:* [Observability & SLOs](04-advanced-topics/02-system-reliability/01-observability.md)

### Template Method Pattern
- **Definition:** Behavioral pattern locking an invariant skeleton execution pipeline inside an abstract superclass (`validate -> execute -> audit`) while subclasses override bounded hooks.
- **Production Trap:** Rigid inheritance hierarchies lock callers cleanly into compile-time skeletons where Strategy composition scales better.
- 🔗 *Related Lesson:* [Template Method](06-lld/03-design-patterns/03-behavioral/template-method-pattern.md)

### Tombstone (Distributed Deletes)
- **Definition:** Deletion marker written into append-only LSM-trees or Dynamo/Cassandra replicas so offline nodes returning later don't resurrect deleted data (**zombie rows**).
- **Production Trap:** Heavy queue-style insert-then-delete tables fill disks with millions of unread tombstones blocking compaction & queries.
- 🔗 *Related Lesson:* [Cassandra Internals](04-advanced-topics/03-internals/05-cassandra-internals.md)

### Two-Phase Commit (2PC)
- **Definition:** Blocking atomic commit protocol (`Prepare -> Commit/Abort`) driven by a single coordinator across distributed participants.
- **Production Trap:** If the coordinator crashes after `Prepare` votes `YES`, participants hold exclusive row locks indefinitely (`blocking availability hazard`)!
- 🔗 *Related Lesson:* [Two-Phase Commit](09-patterns/01-data-consistency/02-two-phase-commit.md)

---

## U

### UML Class Diagram Relationships
- **Definition:** Standard modeling notation separating **Association** (`uses`), **Aggregation** (`shared has-a`), **Composition** (`exclusive lifetime owns-a`, filled diamond), **Inheritance** (`extends`), and **Realization** (`implements`).
- **Production Trap:** Drawing inheritance arrows everywhere where runtime Composition (`Strategy`/`HAS-A`) makes designs flexible.
- 🔗 *Related Lesson:* [UML Diagrams](06-lld/01-oop-fundamentals/uml-diagrams.md) · [UML Relationships](06-lld/01-oop-fundamentals/UML-terms.md)

---

## V

### Vector Clock / Lamport Timestamp
- **Definition:** Logical partial-ordering clocks tracking causal event ancestry cleanly across distributed nodes without relying on fragile physical wall-clock synchronization.
- **Production Trap:** High-churn keys accumulate exploding vector metadata per client unless pruned with dotted version vectors or HLC bounds.
- 🔗 *Related Lesson:* [Core Distributed Concepts](04-advanced-topics/01-distributed-architecture/02-distributed-concepts.md)

### Visitor Pattern
- **Definition:** Double-dispatch behavioral pattern letting callers add new external operations (`PDFExportVisitor`, `AreaCalculatorVisitor`) cleanly across stable object hierarchies without modifying element classes.
- **Production Trap:** Adding one new `Element` subclass breaks every single existing `Visitor` interface implementation (`trade-off opposite OCP on Elements!`).
- 🔗 *Related Lesson:* [Visitor Pattern](06-lld/03-design-patterns/03-behavioral/visitor-pattern.md)

---

## W

### WAL (Write-Ahead Log)
- **Definition:** Sequential append-only durability log persisted safely to disk *before* updating in-memory B-tree pages or caches so crashes replay cleanly in seconds.
- **Production Trap:** Uncapped WAL segments (`failed replication slot / dead replica`) fill primary disk `100%` taking down the entire database!
- 🔗 *Related Lesson:* [PostgreSQL Internals](04-advanced-topics/03-internals/06-postgresql-internals.md)

### Write Amplification
- **Definition:** Ratio of total physical bytes rewritten onto SSDs (via WAL + LSM SSTable compaction + B-Tree page splits + indexes) per `1` byte of logical user write.
- **Production Trap:** Over-indexing high-write SQL tables multiplies write amplification 10x+, prematurely stalling disk IOPS!
- 🔗 *Related Lesson:* [Database Storage Internals](03-scaling/02-database-internals.md)

### Write Skew & Phantom Reads
- **Definition:** Anomalies surviving Snapshot Isolation where two concurrent transactions read an overlapping range/invariant and write disjoint rows (**Write Skew**) or insert new rows matching a repeated query (**Phantom**).
- **Production Trap:** Assuming `REPEATABLE READ` in Postgres Snapshot Isolation prevents cross-row invariant bugs (requires **`SERIALIZABLE` / SSI** or explicit row locks).
- 🔗 *Related Lesson:* [Databases](01-foundations/03-database-foundations/01-databases.md)

---

## Z

### Zero-Copy (`sendfile`)
- **Definition:** Kernel OS syscall (`Kafka` broker read optimization) transferring disk page-cache blocks straight onto the NIC DMA buffer **without copying bytes through user-space JVM RAM**.
- **Production Trap:** Enabling broker-side TLS termination or decompression forces user-space decryption, disabling `sendfile` zero-copy gains!
- 🔗 *Related Lesson:* [Kafka Internals](04-advanced-topics/03-internals/03-kafka-internals.md)
