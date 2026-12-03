---
module: system-design
topic: Flashcards
subtopic: High-Level and Low-Level System Design Active Recall
prerequisites:
  - README.md
difficulty: mixed
tags:
  - system-design
  - flashcards
  - active-recall
status: complete
---

# System Design Flashcards — 90 Active-Recall Questions

Use these 90 expandable Q&A cards for spaced-repetition practice before coding or architecture interviews. Attempt each question mentally before expanding the answer, and follow up on weak cards in the linked study modules.

---

## 1. Foundations, Networking & Distributed Theory (Cards 1–15)

<details>
<summary>1. What do PACELC and CAP actually say when there is NO network partition?</summary>

- **CAP** only constrains behavior **during a partition (P)**: choose **CP** (reject writes/stale reads) or **AP** (serve potentially stale data).
- **PACELC** adds the normal-operation trade-off: **Else (E)**, even without a partition, choose between **Latency (L)** (e.g., async replication like Dynamo/Cassandra) and **Consistency (C)** (e.g., synchronous quorum or Raft/Spanner commit).

</details>

<details>
<summary>2. Why does TCP Slow Start hurt tail latency on new short-lived connections?</summary>

New TCP connections start with an initial congestion window (`iw10`, ~14.6 KB) and require extra round trips (TCP 3-way handshake + TLS handshake = 2–3 RTTs) before full bandwidth is reached. Connection pooling, keep-alive, HTTP/2 multiplexing, or QUIC (0-RTT/1-RTT) eliminate repeated slow-start stalls.

</details>

<details>
<summary>3. Contrast L4 (Transport) vs L7 (Application) Load Balancing.</summary>

- **L4 LB (TCP/UDP):** Routes by IP/port tuples without decrypting TLS or parsing HTTP. Extremely fast, lower CPU, preserves TCP streams via DSR or NAT, but cannot route by URL path, HTTP header, or cookie.
- **L7 LB (HTTP/gRPC):** Terminates TLS, inspects URI paths, headers, JWTs, and gRPC frames; enables smart routing, retries, canary weights, and WAF rules at higher CPU/memory cost.

</details>

<details>
<summary>4. What is the difference between Linearizability and Serializability?</summary>

- **Linearizability** is a **single-object, real-time guarantee**: once a write completes, every subsequent read across any client returns that value or a newer one.
- **Serializability** is a **multi-object transactional guarantee**: the result matches *some* serial execution order of transactions, without enforcing real-time ordering across transactions. Combining both gives **Strict Serializability** (external consistency, e.g., Google Spanner TrueTime).

</details>

<details>
<summary>5. Why is wall-clock time (`System.currentTimeMillis`) unsafe for ordering distributed events?</summary>

Physical clocks drift via NTP skew and can jump backward on leap seconds or NTP corrections, silently corrupting Last-Write-Wins (LWW) conflict resolution. Use **Lamport clocks**, **Vector Clocks** (to detect concurrent conflicts), or bounded-uncertainty **Hybrid Logical Clocks (HLC)** / TrueTime.

</details>

<details>
<summary>6. Explain the split-brain hazard in primary-replica clusters and how fencing tokens prevent it.</summary>

A paused primary (e.g., long GC stop-the-world pause) loses its lease while still believing it is primary, so a new primary is elected and two primaries write concurrently. A storage layer prevents corruption by issuing monotonically increasing **fencing tokens** per lease epoch and rejecting writes carrying an older token.

</details>

<details>
<summary>7. When do you choose gRPC over REST, and when is REST still better?</summary>

- **gRPC:** Best for internal service-to-service calls needing strict Protobuf schemas, low overhead, bi-directional streaming, and deadlines.
- **REST/JSON:** Better for public/browser APIs where human debuggability, HTTP CDN caching (`GET` + `ETag`), and broad firewall/client compatibility matter.

</details>

<details>
<summary>8. Compare Long Polling, Server-Sent Events (SSE), and WebSockets.</summary>

- **Long Polling:** Client opens HTTP request; server holds until event or timeout; higher header overhead under chatty streams.
- **SSE:** Standard HTTP/HTTPS unidirectional server-to-client text stream with built-in reconnection (`Last-Event-ID`); great for LLM token streaming and live feeds.
- **WebSockets:** Full-duplex persistent TCP frame channel; best for low-latency bidirectional chat, multiplayer state, or collaborative editing.

</details>

<details>
<summary>9. Why does quorum `W + R > N` NOT automatically make Dynamo-style stores linearizable?</summary>

Under sloppy quorums / hinted handoff, async read repair races, or concurrent writes with LWW clocks, two readers during read repair can observe new then old values (violating linearizability). Strict single-key linearizability requires consensus (Raft/Paxos) or synchronous read-repair before returning.

</details>

<details>
<summary>10. What happens in FLP impossibility and how do Raft/Paxos work around it?</summary>

FLP proves no deterministic consensus algorithm can guarantee both **safety** (never agree on wrong value) and **liveness** (always make progress) in a purely asynchronous network with even one unannounced crash. Raft/Paxos guarantee **safety always** and regain **liveness** via randomized election timeouts + partial synchrony assumptions.

</details>

<details>
<summary>11. Why does consistent hashing need virtual nodes (vnodes)?</summary>

With only 1 token per physical server, random hash placement produces uneven key skew (3x+ variance) and doubles load on a single neighbor when a node dies. Adding `100–200` virtual nodes per host smooths key distribution and spreads failover traffic evenly across all remaining servers.

</details>

<details>
<summary>12. Compare Push (fanout-on-write) vs Pull (fanout-on-read) for social feeds.</summary>

- **Push (fanout-on-write):** Pre-computes followers' inbox lists on publish -> fast O(1) reads, terrible for celebrities with 50M followers (write amplification storm).
- **Pull (fanout-on-read):** Merges followees' timelines at read time -> fast writes, high read fan-in latency.
- **Production answer:** **Hybrid** — push for normal users, pull/merge on read only for celebrity accounts.

</details>

<details>
<summary>13. What problem do Bloom filters solve in storage engines and crawlers, and what is their failure mode?</summary>

A Bloom filter tests set membership in tiny RAM (~10 bits/key for 1% FP) so SSTable reads or URL-seen checks skip disk I/O for non-existent keys. It has **zero false negatives** and **bounded false positives** (`~1%`), and standard Bloom filters cannot delete items (use Counting or Cuckoo filters for deletions).

</details>

<details>
<summary>14. Why do Snowflake IDs encode timestamp bits in the MSB instead of pure random UUIDv4?</summary>

Putting the 41-bit timestamp in the most significant bits makes Snowflake IDs roughly time-ordered (**k-sorted**), which appends sequentially to B+Tree clustered indexes (avoiding page splits and random buffer-pool thrashing caused by UUIDv4). Modern alternative: **UUIDv7** (RFC 9562).

</details>

<details>
<summary>15. What is Little's Law and how do you size a thread/connection pool with it?</summary>

$L = \lambda \times W$: average concurrent in-flight requests ($L$) equals arrival rate ($\lambda$) times average service latency ($W$). If an API handles $2{,}000\text{ RPS}$ with $50\text{ ms}$ p99 latency, average concurrency is $2{,}000 \times 0.05 = 100$ active DB connections/workers plus headroom for bursts.

</details>

---

## 2. Databases, Storage Engines & Caching (Cards 16–30)

<details>
<summary>16. Compare B+Tree vs LSM-Tree storage engines at the disk I/O level.</summary>

- **B+Tree (PostgreSQL, InnoDB):** Updates pages **in place** using random I/O + WAL -> fast, predictable **point reads and range scans**, higher write amplification under random inserts.
- **LSM-Tree (RocksDB, Cassandra):** Buffers writes in MemTable + sequential WAL, flushes immutable SSTables sequentially -> massive **write throughput**, but reads may probe MemTable + multiple L0–Lk levels (mitigated by Bloom filters + compaction I/O).

</details>

<details>
<summary>17. How do Write-Ahead Logs (WAL) make databases both durable and fast?</summary>

Instead of flushing scattered dirty 8–16 KB B-Tree pages randomly on every commit, the engine appends committed mutations sequentially to a WAL (sequential disk I/O is orders of magnitude faster) and flushes dirty data pages lazily in the background; on crash, replaying the WAL from the last checkpoint recovers committed state.

</details>

<details>
<summary>18. What are Write Skew and Phantom Reads, and which isolation level prevents both?</summary>

- **Phantom Read:** Re-running a range query (`WHERE room = 1 AND date = X`) sees newly inserted matching rows from a concurrent transaction.
- **Write Skew:** Two transactions under Snapshot Isolation read overlapping sets and update disjoint rows (e.g., two doctors both going off-call concurrently), violating a cross-row invariant.
- **Fix:** **Serializable** isolation (e.g., 2PL with gap locks or Serializable Snapshot Isolation / SSI).

</details>

<details>
<summary>19. Compare Cache-Aside, Write-Through, and Write-Behind (Write-Back) caching.</summary>

- **Cache-Aside (Lazy Loading):** App checks cache -> on miss, loads DB -> populates cache. Simple, resilient, risk of brief staleness or thundering herd on miss.
- **Write-Through:** Writes go synchronously to cache and DB together -> cache stays warm/consistent, higher write latency.
- **Write-Behind:** App writes to cache only; cache flushes asynchronously to DB -> fastest writes, risks **data loss** if cache node crashes before flush.

</details>

<details>
<summary>20. How do you defeat Cache Stampede (Thundering Herd), Cache Penetration, and Cache Avalanche?</summary>

- **Stampede (hot key expires):** Per-key **singleflight / mutex coalescing**, or probabilistic early refresh (`XFetch`).
- **Penetration (queries for non-existent IDs):** Cache `NULL` sentinels with short TTL + **Bloom filter** in front.
- **Avalanche (mass expiry at once):** Add random **jitter** to TTLs (`base + rand(0, 20%)`) and circuit-break DB fallback.

</details>

<details>
<summary>21. Why does hot-partitioning happen in sharded databases, and how do you fix a celebrity shard?</summary>

Hash or range sharding routes all writes for a viral entity (`celebrity_id` or `today` date partition) to one physical node, saturating its CPU/IOPS while other shards sit idle. Fix with **write salting** (append `_00.._09` suffix on write and scatter-gather on read) or isolating hot tenants onto dedicated shards.

</details>

<details>
<summary>22. What is Zero-Copy (`sendfile`) and why do Kafka brokers rely on it?</summary>

Normally sending a disk file over a socket copies bytes 4 times across kernel/user space (`disk -> page cache -> user buffer -> socket buffer -> NIC`). `sendfile()` transfers data directly from the OS page cache via DMA to the NIC descriptor (`2` copies / zero user-space transitions), saturating 10GbE+ NICs with minimal CPU.

</details>

<details>
<summary>23. Compare Hash Sharding vs Range Sharding.</summary>

- **Hash Sharding (`hash(key) % N` or consistent hash):** Evenly distributes point lookups and writes, breaks range queries (`BETWEEN`) into scatter-gather across all shards.
- **Range Sharding (`user_id` or `timestamp` ranges):** Makes range scans single-shard and fast, but sequential keys (like timestamps) create **hot-spotting** on the latest tail shard.

</details>

<details>
<summary>24. What does `SELECT ... FOR UPDATE SKIP LOCKED` solve compared to plain `FOR UPDATE`?</summary>

Plain `FOR UPDATE` forces competing workers polling a job queue table to block behind row locks held by other workers. `SKIP LOCKED` skips already-locked rows and grabs the next unlocked pending row immediately, turning a Postgres table into a lock-contention-free FIFO worker queue.

</details>

<details>
<summary>25. Compare Redis RDB snapshots vs AOF (Append-Only File) persistence.</summary>

- **RDB:** Periodic fork-and-snapshot binary dump; compact, fast restarts, loses minutes of writes since last snapshot and causes brief `fork()` copy-on-write memory spikes.
- **AOF (`appendfsync everysec`):** Logs every write command; loses at most ~1s on crash, larger files requiring periodic background `BGREWRITEAOF`. Production setups often enable **both** (`RDB` preamble + `AOF`).

</details>

<details>
<summary>26. Explain MVCC (Multi-Version Concurrency Control) and PostgreSQL's Vacuum cost.</summary>

MVCC stores row versions tagged with transaction IDs (`xmin`/`xmax`) so **readers never block writers and writers never block readers**. The trade-off in PostgreSQL is tuple bloat on frequent updates, requiring **Autovacuum** to reclaim dead row versions and prevent transaction-ID wraparound.

</details>

<details>
<summary>27. When do you use Secondary Index Global vs Local Partitioned in a distributed database?</summary>

- **Local Secondary Index:** Each shard indexes only its own local rows -> fast writes (single-shard), slow reads (scatter-gather all shards unless partition key is supplied).
- **Global Secondary Index:** Partitioned by the indexed attribute itself -> fast single-shard queries on non-primary keys, expensive cross-shard distributed writes/async eventual updates.

</details>

<details>
<summary>28. How does Read-Your-Own-Writes consistency work with asynchronous read replicas?</summary>

Without sticky routing, a user updates their profile on the Primary and immediately reloads from a lagging Replica, seeing stale data. Solutions: (1) route user's own profile reads or writes within a `5s` post-write window to **Primary**, or (2) pass the client's committed **LSN/WAL watermark** so replicas wait before serving.

</details>

<details>
<summary>29. Contrast Columnar (Parquet/ClickHouse) vs Row-Oriented (Postgres/InnoDB) storage.</summary>

- **Row-Oriented:** Keeps all columns of one record contiguous -> optimal for OLTP (`INSERT`/`UPDATE`/fetch full user row by PK).
- **Columnar:** Stores each column's values contiguously -> enables RLE/delta/dictionary compression (5–10x smaller) and SIMD scans over millions of rows touching only 2–3 projected columns (OLAP analytics).

</details>

<details>
<summary>30. Why should distributed locks in Redis (Redlock) include TTLs and fencing tokens?</summary>

Without a TTL, a crashed worker holding a lock blocks the resource forever. With a TTL, a paused worker might wake up after its lease expired and corrupt shared storage anyway — so the backing store still needs a monotonically increasing **fencing token** (or compare-and-set version) for true mutual exclusion safety.

</details>

---

## 3. Messaging, Streaming & Distributed Patterns (Cards 31–45)

<details>
<summary>31. Why can two-phase commit (2PC) block across microservices, and how do Sagas solve it?</summary>

2PC holds database locks across participants while waiting on a coordinator; if the coordinator crashes after Phase 1 (`PREPARE`), participants stay wedged holding locks indefinitely. **Sagas** execute local ACID transactions sequentially and define explicit idempotent **compensating actions** to undo prior steps on downstream failure.

</details>

<details>
<summary>32. Compare Choreography vs Orchestration in Saga design.</summary>

- **Choreography:** Services react to domain events (`OrderCreated -> InventoryReserved`). Zero central coordinator, great for 2–4 simple steps, degrades into cyclic event spaghetti at scale.
- **Orchestration (Temporal / Step Functions):** Dedicated orchestrator commands each step and triggers compensations explicitly -> crystal-clear state machine, easy timeouts/observability, adds orchestrator state dependency.

</details>

<details>
<summary>33. What dual-write bug does the Transactional Outbox Pattern eliminate?</summary>

Updating Postgres AND publishing a Kafka event in separate network calls fails whenever one succeeds and the other crashes, leaving DB state and downstream consumers permanently out of sync. Writing the business row AND an `outbox` row inside the **same local ACID DB transaction**, then tailing `outbox` via CDC (Debezium) or polling, guarantees atomic event emission.

</details>

<details>
<summary>34. What does "Exactly-Once Processing" actually mean in practice?</summary>

True exactly-once delivery over an unreliable network is impossible (Two Generals Problem). Production pipelines achieve **effectively-once semantics** by pairing **at-least-once delivery** (retries + acks) with **idempotent consumers** (unique `idempotency_key` deduplicated inside the sink transaction or conditional `PUT`).

</details>

<details>
<summary>35. Why is a Kafka partition limited to at most one active consumer per Consumer Group?</summary>

Kafka guarantees strict **in-order offset delivery** per partition. Allowing two consumers in the same group to pull concurrently from one partition would break message ordering and complicate offset commits; horizontal consumer parallelism is bounded by **partition count**.

</details>

<details>
<summary>36. Contrast Kafka (Log-based Broker) vs RabbitMQ/SQS (Queue-based Broker).</summary>

- **Kafka:** Append-only immutable partitioned log with consumer offsets -> supports **replay**, multiple independent consumer groups at different speeds, high sequential throughput, ordering per partition key.
- **RabbitMQ / SQS:** Broker deletes messages once acknowledged -> great for **competing work queues** (`ack`/`nack`, per-message visibility timeouts, dynamic routing topologies) where replay is unnecessary.

</details>

<details>
<summary>37. How does Backpressure protect a distributed pipeline from cascading OOM crashes?</summary>

When downstream sinks slow down, unbounded in-memory queues fill heap and trigger OOM kills everywhere upstream. Backpressure propagates slowness upstream via bounded queues, HTTP `429 Retry-After`, TCP `WINDOW=0`, or reactive credit/pull protocols (`demand(N)`) plus load-shedding at the edge.

</details>

<details>
<summary>38. Compare Fixed Window, Sliding Window Log, Token Bucket, and Leaky Bucket rate limiters.</summary>

- **Fixed Window:** Simple O(1) counters, suffers **2x boundary burst spike**.
- **Sliding Window Log:** Exact timestamp tracking in Redis `ZSET`, high memory (`O(requests)`).
- **Token Bucket:** Allows controlled **short bursts** up to bucket capacity while enforcing steady refill rate (`API Gateways`).
- **Leaky Bucket:** Smooths output to a strict **constant drain rate** (`network traffic shaping`).

</details>

<details>
<summary>39. Why do retries need Exponential Backoff + Full Jitter + Retry Budgets?</summary>

Immediate or synchronized retries amplify a minor brownout into a **retry storm** (`3x–10x` traffic against an already dying DB). Adding exponential backoff spreads retries over time, **full jitter** breaks thundering-herd synchronization, and a **retry budget** (e.g., max 10% extra load) caps retry amplification.

</details>

<details>
<summary>40. State the three states of a Circuit Breaker and what triggers each transition.</summary>

- **Closed:** Requests flow normally while monitoring error rate/slow-call window.
- **Open:** Failure threshold exceeded -> fails fast locally without calling downstream until cooldown timer expires.
- **Half-Open:** Lets a small probe batch through -> all succeed resets to **Closed**; any failure re-trips **Open**.

</details>

<details>
<summary>41. How does CQRS (Command Query Responsibility Segregation) pair with Event Sourcing?</summary>

- **Event Sourcing** persists every state change as an append-only immutable log (`MoneyDeposited`, `OrderShipped`), making write appends fast and auditable, while awkward for ad-hoc queries.
- **CQRS** splits write-side validation from asynchronous **read-model projections** (e.g., denormalized Elasticsearch / Postgres views), trading strict immediacy (**eventual consistency**) for independent read/write scaling.

</details>

<details>
<summary>42. What is Dead Letter Queue (DLQ) poison-pill isolation and when should you NOT use it blindly?</summary>

A malformed message ("poison pill") that throws an unhandled error will block a FIFO queue or crash-loop a consumer forever if retried indefinitely; routing it after `N` retries to a **DLQ** preserves throughput for healthy traffic. Never rely on a DLQ alone without **alerting + replay tooling**, or silent data drops go unnoticed.

</details>

<details>
<summary>43. Compare Kafka `acks=0`, `acks=1`, and `acks=all` + `min.insync.replicas`.</summary>

- `acks=0`: Fire-and-forget -> highest throughput, high data loss risk.
- `acks=1`: Leader writes to local log and acks -> fast, loses un-replicated tail writes if leader crashes immediately.
- `acks=all` + `min.insync.replicas=2` (`RF=3`): Ensures durability across at least two nodes before returning success -> standard for payments and financial events.

</details>

<details>
<summary>44. How does a Bulkhead Pattern prevent one slow dependency from taking down an entire service?</summary>

Instead of sharing one global thread/connection pool across all endpoints, allocate isolated pools or semaphores per downstream dependency (`paymentsPool`, `recommendationsPool`). When `recommendations` hangs, its tiny pool saturates safely while `/checkout` keeps full capacity.

</details>

<details>
<summary>45. Explain Change Data Capture (CDC) via WAL tailing vs SQL query polling.</summary>

- **SQL Polling (`WHERE updated_at > ?`):** Misses hard deletes, misses updates happening within the same timestamp tick, and adds read load to OLTP tables.
- **Log-based CDC (Debezium):** Tails the database WAL/binlog asynchronously with zero query overhead, capturing every `INSERT`/`UPDATE`/`DELETE` strictly in commit order.

</details>

---

## 4. HLD Architecture & Domain Trade-Offs (Cards 46–60)

<details>
<summary>46. Why should a URL shortener use Base62 random/KGS tokens or counter encoding instead of MD5 truncation?</summary>

Truncating MD5/SHA-256 to 7 Base62 characters (`~3.5T` space) is deterministic (leaking that two users shortened the same URL unless salted) and risks hash collisions requiring DB checks + re-salting loops. A **Key Generation Service (KGS)** pre-allocating unused tokens or batched ZooKeeper/DB ranges encodes unique IDs cleanly with zero collisions.

</details>

<details>
<summary>47. What makes Web Crawler politeness and URL frontier design surprisingly subtle?</summary>

A naive FIFO queue hits the same host thousands of times per second (causing DoS/IP bans). Production crawlers split the **URL Frontier** into **front queues (priority)** and **back queues (1 host per queue)** protected by a per-host next-crawl timestamp heap (`politeness delay`), plus a SimHash near-duplicate detector for infinite spider traps.

</details>

<details>
<summary>48. How does WhatsApp/Chat achieve low-latency delivery, offline storage, and 1-to-1 ordering?</summary>

Clients hold persistent **WebSocket** connections to stateful Gateway boxes mapped in a fast **session registry** (Redis). Messages pass through Chat Servers -> online users receive immediately via peer Gateway; offline users store in **Cassandra/HBase** partitioned by `(chat_id, msg_seq)` and fetch on reconnect; causal order uses server-assigned per-conversation sequence IDs or HLCs.

</details>

<details>
<summary>49. Explain Adaptive Bitrate Streaming (HLS/DASH) and why CDNs are essential for YouTube/Netflix.</summary>

Raw 4K video is huge and clients have varying bandwidth. Ingestion splits uploads into fixed GOP chunks (2–6s) encoded at multiple resolutions (`360p..4K`), exposing an `.m3u8`/`.mpd` manifest so the player swaps quality dynamically every few seconds. Edge **CDN PoPs** serve 90%+ of hot segments locally, preventing origin bandwidth collapse.

</details>

<details>
<summary>50. Compare Geohash vs QuadTree vs Uber H3 for proximity search (Uber / Yelp).</summary>

- **Geohash:** Encodes `(lat, lon)` as interleaved Base32 string prefixes -> easy SQL/Redis range queries, but suffers **edge discontinuity** (neighbors separated by grid boundary) and polar distortion.
- **QuadTree:** Dynamic in-memory 4-way split keeping leaf bucket density bounded (great for uneven city vs rural Yelp POI counts).
- **H3:** Uniform hexagonal grid (all 6 neighbors equidistant!) -> reduces directional bias in driver matching and surge pricing.

</details>

<details>
<summary>51. How do Distributed Counters and Top-K Heavy Hitters scale to 10M+ events/sec without DB row contention?</summary>

Updating one DB row `likes = likes + 1` serializes all concurrent writes on one row lock. Scale by: (1) batching counts in memory for `1–5s` or **sharded counters** (`rand(0..99)` sub-rows summed on read), and (2) using **Count-Min Sketch + min-heap** for approximate Top-K streaming leaderboards in bounded RAM.

</details>

<details>
<summary>52. How does a Payment System guarantee no double-charges AND exact double-entry accounting?</summary>

Every client checkout request sends a unique **`idempotency_key`** validated atomically in a unique DB index before calling the PSP (`Stripe/Adyen`). Internally, record immutable **double-entry ledger rows** (`debit buyer + credit merchant`) inside one ACID transaction alongside an **Outbox** record—never mutating running balance columns without ledger audit trails.

</details>

<details>
<summary>53. Why does Ticketmaster seat booking use short-lived Redis/DB reservations instead of holding DB locks during checkout?</summary>

Holding pessimistic SQL locks while a human takes 5 minutes to type credit card numbers ties up connections and crashes the DB on Taylor Swift drops. Instead, move seat state atomically (`AVAILABLE -> HELD` with 10-minute TTL in Redis/DB via optimistic `version` or `UPDATE ... WHERE status='AVAILABLE'`), then transition `HELD -> SOLD` only on payment webhook confirmation.

</details>

<details>
<summary>54. Compare Inverted Index posting lists vs Vector (HNSW) indexes for Search & RAG.</summary>

- **Inverted Index (BM25 / Lucene):** Maps exact tokens -> sorted doc IDs (`SkipList`/`RoaringBitmap`) -> unmatched for exact product SKUs, names, and boolean filters.
- **HNSW (Approximate Nearest Neighbor):** Multi-layer proximity graph over dense embeddings -> captures semantic similarity ("laptop" ~ "notebook"), terrible for exact IDs and expensive on filtered deletes. **Hybrid Search + RRF** combines both.

</details>

<details>
<summary>55. Why do Time-Series Metrics Databases (Prometheus / VictoriaMetrics) outpace InnoDB on ingestion?</summary>

Metrics arrive append-only at millions of `(metric{labels}, timestamp, value)` points/sec. TSDBs compress consecutive `(ts, val)` pairs per series using **Gorilla XOR + delta-of-delta encoding** (~1.37 bytes/sample), batch in memory, and index label pairs via inverted indexes—avoiding random B-Tree updates per data point.

</details>

<details>
<summary>56. How does Dropbox/Google Drive minimize bandwidth and storage for large file edits?</summary>

Clients split files into **4 MB content-addressed chunks** (SHA-256), optionally via Content-Defined Chunking (Rabin fingerprinting) so mid-file insertions don't shift every downstream chunk hash. Only missing chunk hashes are uploaded/downloaded over delta sync, enabling global deduplication and resumable transfers.

</details>

<details>
<summary>57. Explain Continuous Batching and PagedAttention in high-throughput LLM Serving.</summary>

Static batching wastes GPU cycles waiting for the longest output sequence in a batch, while contiguous KV-cache allocation wastes ~60–80% VRAM on pre-allocated fragmentation. **Continuous (iteration-level) batching** inserts/evicts requests at every token step, and **PagedAttention (vLLM)** stores KV blocks in non-contiguous fixed-size virtual pages like OS virtual memory.

</details>

<details>
<summary>58. Why does a Stock Exchange Matching Engine run single-threaded in RAM instead of using distributed SQL?</summary>

Distributed consensus/network locks add milliseconds per trade, whereas matching order books requires microsecond determinism. A matching engine uses **single-threaded LMAX Disruptor / ring buffer** over deterministic price-time-priority heaps (`buy max-heap` + `sell min-heap`) backed by replicated sequential event logs (Aeron/Raft) for failover recovery.

</details>

<details>
<summary>59. Compare Two-Tower Candidate Retrieval + Cross-Encoder Reranking in Recommendation Systems.</summary>

Scoring every pair `(user, item)` with a heavy model across 100M items takes minutes. **Two-Tower retrieval** embeds user and item separately so item vectors can be pre-indexed in **ANN (FAISS/ScaNN)** for `<20 ms` top-1000 retrieval, then heavy **GBDT / Cross-Encoder / DLRM** reranks the top few hundred candidates under strict latency SLAs.

</details>

<details>
<summary>60. How does a Distributed Job Scheduler prevent duplicate runs while recovering crashed workers?</summary>

Store jobs partitioned by scheduled fire-time bucket (`epoch_minute`); coordinator/workers claim jobs via **conditional lease update (`status='PENDING' -> 'RUNNING', lease_until=now+60s`)** or Raft state. Workers extend leases with heartbeats; a sweeper resets expired leases (`lease_until < now`) for retry (`idempotent` worker execution assumed).

</details>

---

## 5. OOP, SOLID & GoF Design Patterns (Cards 61–75)

<details>
<summary>61. Why should you prefer Composition over Inheritance ("has-a" over "is-a")?</summary>

Deep inheritance hierarchies tightly couple subclasses to base-class internals (the fragile base class problem) and block runtime behavior swaps. Composing small focused interfaces (`PaymentStrategy`, `RetryPolicy`) lets objects assemble and replace behaviors dynamically via Dependency Injection without subclass explosions.

</details>

<details>
<summary>62. State the Liskov Substitution Principle (LSP) using the classic Square-Rectangle violation.</summary>

Subtypes must be safely substitutable anywhere their base type is expected without breaking caller invariants. If `Square` inherits from mutable `Rectangle`, calling `rect.setWidth(5); rect.setHeight(4)` makes an area assertion (`5 * 4 == 20`) fail (`16`) because `Square` silently mutated width on `setHeight` — violating `Rectangle`'s contract.

</details>

<details>
<summary>63. Contrast Interface Segregation (ISP) and Single Responsibility (SRP).</summary>

- **SRP (Cohesion):** A module/class should have only one actor / reason to change (`InvoiceCalculator` vs `InvoicePdfPrinter`).
- **ISP (Client-facing contracts):** Do not force clients to implement fat interfaces with dummy/unsupported methods (`Printer`, `Scanner`, `Fax` instead of one `MultiFunctionMachine` interface).

</details>

<details>
<summary>64. How does Dependency Inversion Principle (DIP) unlock clean unit testing?</summary>

High-level policy (`OrderService`) and low-level details (`StripeGateway`, `PostgresRepo`) both depend on an **abstraction** (`PaymentProcessor` protocol/interface) owned by the domain layer. Tests swap in a fast deterministic in-memory fake/stub implementing that interface with zero network calls or monkeypatching.

</details>

<details>
<summary>65. How do you implement a thread-safe Singleton safely in Java vs Python?</summary>

- **Java:** Prefer a single-element **`enum Singleton { INSTANCE; }`** (immune to reflection and serialization bugs) or initialization-on-demand holder idiom; double-checked locking requires **`volatile`**.
- **Python:** Module-level objects are already singletons via import lock; if a class is required, guard `__new__` with a `threading.Lock` using double-checked locking (or prefer explicit Dependency Injection so globals don't pollute tests).

</details>

<details>
<summary>66. Contrast Factory Method, Abstract Factory, and Builder.</summary>

- **Factory Method:** Defers creating *one* product subclass to subclasses/functions (`createNotification()`).
- **Abstract Factory:** Creates **compatible families** of related objects without binding concrete classes (`WinButton + WinCheckbox` vs `MacButton + MacCheckbox`).
- **Builder:** Constructs **one complex object step-by-step** with optional fields and invariants validated in `.build()` (`HttpRequest`, `QueryConfig`).

</details>

<details>
<summary>67. Contrast Strategy vs State Pattern — they share nearly identical UML diagrams!</summary>

- **Strategy:** Client injects interchangeable algorithms (`CreditCardStrategy` vs `UPIStrategy`); strategies have no awareness of each other and do not trigger transitions.
- **State:** Encapsulates behavior *and* state-transition rules inside `State` classes (`Idle -> HasCoin -> Dispensing` in a Vending Machine); the context delegates work and states swap themselves autonomously.

</details>

<details>
<summary>68. Contrast Decorator vs Proxy vs Adapter.</summary>

- **Adapter:** Converts an **incompatible interface** into the one the client expects (`LegacyXmlApi -> JsonAnalyticsPort`).
- **Decorator:** Wraps the **same interface** to dynamically stack extra responsibilities (`BufferedInputStream(GzipInputStream(FileInputStream))`).
- **Proxy:** Wraps the **same interface** to control access, lazy-load, cache, rate-limit, or remote-call the real subject.

</details>

<details>
<summary>69. How does the Command Pattern enable Undo/Redo, macros, and async queuing?</summary>

Reifying an action into a self-contained object (`execute()`, `undo()`) decouples the invoker (UI button / scheduler) from the receiver (text document / smart light). Pushing executed commands onto an `undo_stack` (and popped items onto a `redo_stack`) gives multi-level undo cleanly, and serializable commands become job-queue payloads.

</details>

<details>
<summary>70. Explain Observer Pattern memory leaks ("lapsed listener") and pull vs push notifications.</summary>

When subjects keep strong references to short-lived observers and subscribers forget to `unsubscribe()`, garbage collection leaks observers permanently (fix with **WeakRefs** or explicit `Disposable`/`Subscription` handles). **Push** delivers full event payloads directly; **Pull** sends a light notification and lets readers fetch what they need.

</details>

<details>
<summary>71. When should you reach for Flyweight vs Prototype?</summary>

- **Flyweight:** Share immutable **intrinsic state** (`TreeType(mesh, texture)`) across millions of lightweight objects while passing unique **extrinsic state** (`x, y`) at render time to slash RAM.
- **Prototype:** Clone a pre-configured expensive object (`clone()`) when constructor setup or DB/file initialization is costlier than copying.

</details>

<details>
<summary>72. Compare Chain of Responsibility vs Pipeline / Middleware Filters.</summary>

Classic **Chain of Responsibility** stops as soon as *one* handler claims the request (`SupportL1 -> L2 -> L3`), whereas HTTP/request **Middleware Pipelines** let every filter inspect/transform the request and pass downstream (`Auth -> RateLimit -> Logging -> Handler`), short-circuiting early on auth/limit failures.

</details>

<details>
<summary>73. Why use Facade when your codebase accumulates 12 interdependent subsystems?</summary>

A **Facade** exposes one clean, opinionated high-level API (`VideoConverter.convert("a.ogg", "mp4")`) hiding codec initialization, audio demuxing, and bitrate calibration—making callers easy to read and decouple without forbidding advanced callers from accessing lower-level classes directly.

</details>

<details>
<summary>74. Contrast Bridge Pattern vs multi-axis subclassing explosion.</summary>

With `M` shapes and `N` rendering backends (`Vector`, `Raster`), subclassing creates $M \times N$ classes. **Bridge** splits `Abstraction` (`Shape`) from `Implementor` (`Renderer`) via composition (`shape has-a renderer`), reducing class count to $M + N$ and letting both hierarchies evolve independently.

</details>

<details>
<summary>75. What does Memento preserve that JSON `dict` snapshots often break?</summary>

**Memento** lets an `Originator` (`TextEditor`) export an opaque snapshot object stored by a `Caretaker` (`History`) **without breaking encapsulation** or exposing private internal fields publicly—keeping state serialization tightly owned by the originator while enabling clean checkpoints and rollback.

</details>

---

## 6. Concurrency & Low-Level Design Problems (Cards 76–90)

<details>
<summary>76. Why is fine-grained locking risky when transferring funds `transfer(a, b, amount)`?</summary>

Acquiring `lock(a)` then `lock(b)` deadlocks immediately if another thread runs `transfer(b, a, amount)` (`ABBA` lock inversion). Prevent deadlock deterministically by acquiring locks in canonical **total lock ordering** (`min(a.id, b.id)` before `max(a.id, b.id)`).

</details>

<details>
<summary>77. Compare `while` loop vs `if` check around `Condition.wait()` in Producer-Consumer queues.</summary>

Always use **`while buffer.full(): not_full.wait()`**, never `if`. First, OS/JVM/Python threads can suffer **spurious wakeups**; second, between `notify()` and reacquiring the mutex, another competing consumer/producer may steal the newly freed slot (**Mesa monitor semantics**).

</details>

<details>
<summary>78. How do you model a Parking Lot cleanly so adding EV chargers, bikes, and multi-floor pricing takes zero core rewrites?</summary>

Separate concerns: `VehicleType` / `SpotType` compatibility matrix (or `SpotAllocationStrategy`: nearest entrance vs fill-by-floor), `FeeStrategy` (`Hourly`, `Flat`, `EVSurge`), `ParkingSpot` holding state transitions safely under spot/gate locks, and `Ticket` emitted on atomic `park()` claim (`ParkingService` orchestrator).

</details>

<details>
<summary>79. Which State + Strategy combinations power an Elevator Scheduler and Vending Machine?</summary>

- **Elevator:** **State** (`IDLE`, `MOVING_UP`, `MOVING_DOWN`, `MAINTENANCE`) + **Strategy** (`SCAN/LOOK` vs `NearestCar`) + Observer for floor display panels.
- **Vending Machine:** Pure **State** (`Idle -> HasMoney -> Dispensing -> OutOfStock/ReturnChange`) where invalid buttons fail gracefully without `if/elif` tag soup, backed by `Inventory` with atomic reserve-and-dispense.

</details>

<details>
<summary>80. How do Splitwise Debt Simplification and Uber Fare Splitting model balances cleanly?</summary>

Never compute naive $O(N^2)$ pairwise owes on settle-up. Aggregate net balance per user (`paid - owed`), partition into **creditors (`+`)** and **debtors (`-`)** heaps, and greedily match largest debtor with largest creditor in $O(U \log U)$ (`<= U - 1` transactions). Keep all money amounts in **integer minor units (cents/paise)** to avoid IEEE-754 float drift!

</details>

<details>
<summary>81. How does an O(1) Thread-Safe LRU Cache combine two data structures?</summary>

Pair a **HashMap (`key -> Node`)** for O(1) lookup with an intrusive **Doubly Linked List** (`head <-> ... <-> tail`) for O(1) promotion (`move_to_front`) and tail eviction (`pop_tail`)—guarded by a lock or striped shards (`ConcurrentHashMap` / segmented LRUs) when shared across threads.

</details>

<details>
<summary>82. Why does a Movie Ticket Booking (BookMyShow) LLD need Seat-Level Locks + TTL Expiry Sweeper?</summary>

Locking the entire theater serializes unrelated customers buying different rows. Lock individual `(show_id, seat_id)` tuples (or optimistic `version` CAS + `SeatStatus = AVAILABLE | LOCKED | BOOKED`), associate each lock with an expiry timestamp (`locked_until`), and release expired unpaid holds via lazy check or background sweeper.

</details>

<details>
<summary>83. How should a Chess / Tic-Tac-Toe Game Engine separate rules from board rendering?</summary>

`Board` holds piecewise grid state; each `Piece` (or Strategy `MovementValidator`) validates legal path moves cleanly (`check` detection checks king safety on simulated move without mutating live board unless valid); `GameController` manages turn loop, move history (Command/Memento for undo), and win/draw observers (`GameStatus`).

</details>

<details>
<summary>84. In a Logger Framework LLD, how do you support multiple log levels, formatters, and async disk sinks?</summary>

Use **Singleton/Registry** per logger name, **Chain of Responsibility** (`DEBUG -> INFO -> ERROR` levels), **Strategy/Formatter** (`JsonFormatter`, `PlainTextFormatter`), **Observer/Sink** (`ConsoleSink`, `FileSink`, `RotatingFileSink`), and a bounded **Producer-Consumer ring buffer** for non-blocking async I/O with drop-or-block backpressure policy.

</details>

<details>
<summary>85. How do you model a Multi-Level Cache LLD (`L1 -> L2 -> L3`) cleanly?</summary>

Chain `CacheLevel` nodes implementing `get(key)` and `put(key, val)` via **Chain of Responsibility + Eviction Strategy** (`LRU`, `LFU`, `FIFO`) per tier: on `L1` miss, probe `L2`, read-repair/write-back upward asynchronously or synchronously based on `WritePolicy` (`WriteThrough` vs `WriteBack`), tracking aggregate hit/miss telemetry.

</details>

<details>
<summary>86. Compare Optimistic Locking (CAS / Version) vs Pessimistic Locking (`Mutex` / `SELECT FOR UPDATE`) in LLD.</summary>

- **Pessimistic:** Acquires exclusive lock before reading -> best under **high contention** (e.g., last concert seat, busy inventory SKU) where optimistic retries would waste CPU looping.
- **Optimistic (`version` compare-and-swap):** Reads without lock, checks `version == expected` at commit -> higher concurrency under **low-to-medium contention** with zero lock-management deadlock risk.

</details>

<details>
<summary>87. Why must LLD money calculations NEVER use `float` or `double`?</summary>

Binary floating point cannot represent base-10 decimals like `0.10` or `0.30` exactly (`0.1 + 0.2 == 0.30000000000000004`), causing rounding penny discrepancies across ledgers and taxes. Always store amounts as **integer minor units (paise/cents)** or `Decimal`/`BigDecimal` with explicit rounding mode (`HALF_EVEN`), distributing remainder cents deterministically in splits.

</details>

<details>
<summary>88. How do you design a Rate Limiter LLD library that swaps algorithms per route without changing callers?</summary>

Define `RateLimiter.allowRequest(key: str) -> bool` behind a Factory keyed by config (`RuleConfig`), injecting implementations (`TokenBucketLimiter`, `SlidingWindowLogLimiter`, `FixedWindowCounterLimiter`). Keep clock access behind a `Clock` interface (`now_ms()`) so unit tests advance simulated time deterministically in microseconds with zero `time.sleep()`.

</details>

<details>
<summary>89. Why does Python's `asyncio` still hit race conditions even though it is single-threaded?</summary>

While no two coroutines execute Python bytecode simultaneously, **any `await` statement is a preemption point**. An async check-then-act (`bal = await db.get(); if bal >= x: await db.set(bal - x)`) allows two coroutines to interleave across the `await`, requiring `asyncio.Lock` or atomic DB conditional updates (`UPDATE ... WHERE bal >= x`).

</details>

<details>
<summary>90. What 4 questions should you clarify in the first 3 minutes of ANY LLD interview before writing a single class?</summary>

1. **Core Actors & Scope:** Which 3–5 concrete user actions belong in v1 vs out-of-scope (e.g., payments, notifications, persistence)?
2. **Concurrency Model:** Single-threaded library, multi-threaded single process, or multi-instance DB-backed?
3. **Extensibility Axis:** Which rules will likely vary next (pricing strategies, vehicle types, notification channels)?
4. **Error & Edge Behavior:** Return typed exceptions, error codes, or silent no-ops on invalid state transitions/exhausted resources?

</details>
