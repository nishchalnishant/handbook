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

# System Design Flashcards — 150 Active-Recall Questions

Use these 150 expandable Q&A cards for spaced-repetition practice before coding or architecture interviews. Attempt each question mentally before expanding the answer, and follow up on weak cards in the linked study modules.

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
<summary>64. Why does the Dependency Inversion Principle (DIP) make unit testing easy?</summary>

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

---

## 7. Overload, Queueing, API Contracts, Caching, Networking & Security (Cards 91–110)

<details>
<summary>91. Why must an idempotency key be inserted before the business write, not recorded after it?</summary>

If the key is recorded after the work completes, two simultaneous retries both pass the check and both execute, double-charging the customer. Insert the key row first under a unique constraint, in the same transaction as the business write. The losing request waits and returns the stored result, or gets `409`. Reusing a key with a different body is a client bug and returns `422`. Content hashing is not a substitute, because two identical payments minutes apart can both be legitimate.

**Source:** [API Design Contracts](02-building-blocks/05-composition/02-api-design-contracts.md)

</details>

<details>
<summary>92. How does `ETag` with `If-Match` prevent a lost update, and what does the server return on a mismatch?</summary>

`GET` returns `ETag: "7"`. The update sends `If-Match: "7"`, and the server runs `UPDATE ... WHERE id=? AND version=7`, so the check and the write are one atomic step. On a mismatch it returns `412 Precondition Failed` (or `409`). A `428 Precondition Required` response can force clients to send `If-Match` at all.

**Source:** [API Design Contracts](02-building-blocks/05-composition/02-api-design-contracts.md)

</details>

<details>
<summary>93. By Little's Law, how many requests are in flight at 10,000 req/s with 200 ms latency, and what happens when latency doubles?</summary>

`L = λ × W = 10,000 × 0.200 = 2,000` in flight, so a 2,500-slot pool gives 25% headroom. If latency rises to 400 ms with traffic unchanged, `L = 4,000` and the 2,500-slot pool saturates. Latency is a multiplier on concurrency, so a slow dependency travels upstream as pool exhaustion even though no extra requests were sent.

**Source:** [Queueing and Tail Latency](03-scaling/05-queueing-and-tail-latency.md)

</details>

<details>
<summary>94. What is the utilization knee, and what latency multiplier does 90% utilization imply?</summary>

In the simple single-queue model, response time scales as `1 / (1 − ρ)` relative to an idle server: 50% gives 2x, 80% gives 5x, 90% gives 10x, and 95% gives 20x. The curve is non-linear, which is why latency-sensitive request paths target 50–70% utilization. CPU-based autoscaling is late because CPU is a lagging indicator; queue depth, in-flight concurrency, and p99 are leading indicators.

**Source:** [Queueing and Tail Latency](03-scaling/05-queueing-and-tail-latency.md)

</details>

<details>
<summary>95. A request fans out to 100 parallel calls, each fast with probability 0.99. What share of requests sees at least one slow call?</summary>

All 100 must be fast: `0.99^100 = 0.366`, so 63.4% of requests hit at least one slow dependency. The p99 of each dependency becomes the common case for the whole request. Caching helps the average, but the tail lives on the miss path, so the fixes are hedging, tied requests, and fewer calls.

**Source:** [Queueing and Tail Latency](03-scaling/05-queueing-and-tail-latency.md)

</details>

<details>
<summary>96. How do hedged requests cut fan-out tail latency, and when do they fail?</summary>

After the p95 latency has elapsed, send a duplicate to another replica and take the first response, which adds at most about 5% load. If each attempt is slow with probability 0.01 and replicas are independent, a call stays slow only when both attempts are slow (0.0001). For 100 fanned-out calls, the request-slow probability falls from 63% to about 1% (`1 − 0.9999^100 ≈ 0.00995`). Hedging fails when slowness is systemic, such as an overloaded fleet or a shared dependency, because each hedge adds load to a struggling system. It needs a budget and should stop under overload.

**Source:** [Queueing and Tail Latency](03-scaling/05-queueing-and-tail-latency.md)

</details>

<details>
<summary>97. Why propagate a shrinking deadline instead of a static timeout at each hop?</summary>

A deadline is an absolute point in time. Each hop subtracts elapsed time and forwards the remainder, keeping a reserve for its own response. Example: the client deadline is `t = 5.0 s` and the service calls its dependency at `t = 0.5`, leaving 4.5 s; keeping 0.5 s in reserve gives a dependency timeout of 4.0 s. Static 3 s timeouts across 3 hops can reach 9 s, far beyond a 5 s client budget that is already gone. Over HTTP the deadline travels in a header; gRPC carries it natively.

**Source:** [Overload Control and Timeouts](03-scaling/06-overload-control-and-timeouts.md)

</details>

<details>
<summary>98. How do you size a queue bound from the client timeout?</summary>

Queue depth is latency: depth divided by drain rate is the wait of the last entry. A 1,000-entry queue drained at 500/s makes the last entry wait `1000 / 500 = 2 s`. With a 1 s client timeout, every entry beyond position 500 is dead on arrival, so cap the queue near 500, or near 250 if half the budget should remain for processing. Choose the full-queue policy explicitly: block the producer, drop, use a timed offer, or reject with `503`.

**Source:** [Overload Control and Timeouts](03-scaling/06-overload-control-and-timeouts.md)

</details>

<details>
<summary>99. State the load-shedding ladder in order.</summary>

**Shed selectively > degrade features > queue (bounded) > fall over.** Shed early at the edge by declared priority, so background refreshes go before checkout. Degrade next with brownout (stale cache, no recommendations, smaller page). Propagate backpressure through bounded queues that reject when full, and cap concurrency at the entry with admission control. Clients back off on `503` using `Retry-After` with jitter. Criticality tiers must be declared in advance, not decided mid-incident.

**Source:** [Overload Control and Timeouts](03-scaling/06-overload-control-and-timeouts.md)

</details>

<details>
<summary>100. With capacity of 2,000 in-flight slots and 15,000 req/s offered, what does an admission cap change?</summary>

Without admission control the backlog grows by 5,000/s, and with a 2 s client timeout the wait passes the timeout at a backlog of 20,000, after 4 s; goodput then approaches zero. With an in-flight cap of 2,000 the system serves 10,000/s and rejects 5,000/s (33%) with fast `503`s, and every admitted request completes in about 200 ms. Rate limiting is the per-caller form of the same rung.

**Source:** [Overload Control and Timeouts](03-scaling/06-overload-control-and-timeouts.md)

</details>

<details>
<summary>101. What cost ceiling does the autonomous research agent case imply, and which controls contain it?</summary>

500K tasks/day at a hard cap of \$0.50 per task gives a worst-case ceiling of \$250K/day, so the cap must be enforced per task rather than assumed from averages. The design wraps every call in a budget controller and loop detector, limits the run to a 15-step ceiling, and bounds each tool call to 30 s, with a p95 target under 5 minutes.

**Source:** [LLM System Design Case Catalog](08-reference/llm-system-design-cheatsheet.md)

</details>

<details>
<summary>102. How does the personalized e-commerce assistant's TTFT budget add up?</summary>

Query understanding 50 + embed 20 + ANN 80 + constraints 30 + rerank 100 + assembly 50 + LLM 800 + cards 200 = **1,330 ms**, inside a TTFT target of under 1.5 s. The 48M queries/day average about 555 QPS and peak near 2,780. The catalog of 50M products at 768-d FP32 is about 150 GB, or about 225 GB with HNSW overhead.

**Source:** [LLM System Design Case Catalog](08-reference/llm-system-design-cheatsheet.md)

</details>

<details>
<summary>103. Why does delete-on-write still leave a cache race, and which fixes actually close it?</summary>

A reader misses the cache and reads `v1` from the database. A writer then updates to `v2` and deletes the key. The reader's stale `SET cache = v1` lands after the delete, so the cache holds `v1` while the database holds `v2`, and nothing self-corrects. A TTL only bounds how long the error lasts. A delayed double delete mostly closes the window but is hacky. Versioned keys (`user:123:v7`, bumped on write) and CDC invalidation from the binlog close it fully. Never dual-write with `UPDATE db` followed by `SET cache`.

**Source:** [Caching Layer](02-building-blocks/02-performance/01-caching-layer.md)

</details>

<details>
<summary>104. What is Power of Two Choices (P2C), and why is it preferred over exact least connections at scale?</summary>

Pick two backends at random and send the request to the one with fewer connections. Exact least connections needs every load-balancer instance to hold live state for every backend, a synchronization problem that is stale by the time it is read. P2C needs two local lookups and no shared state, and its maximum load stays within a constant factor of the true minimum. Pair it with outlier detection, because least connections misreads a fast-failing host (instant 500s, near-zero connections) as the most available one.

**Source:** [Load Balancers](02-building-blocks/01-networking/01-load-balancers.md)

</details>

<details>
<summary>105. How should a retry budget be set, and why is a per-request count of 3 dangerous?</summary>

Cap retries fleet-wide at about 10–20% of total requests, which Envoy and gRPC implement. Isolated failures retry freely, while widespread failure exhausts the budget and stops retries on its own. A per-request count of 3 is still a 3x load multiplier when every backend is failing, which turns a partial outage into a total one. Add jittered exponential backoff and retry only idempotent requests or those carrying an idempotency key.

**Source:** [Load Balancers](02-building-blocks/01-networking/01-load-balancers.md)

</details>

<details>
<summary>106. What is the claim-check pattern, and when do you use it?</summary>

Store a large payload in object storage and send only its URL or key through the broker. Message bodies stay small, so the broker is not used as a file transport, and the consumer fetches the blob by reference when it needs it. Use it whenever payloads are large enough that copying them through the queue on every hop costs more than the extra lookup.

**Source:** [Message Brokers](02-building-blocks/04-coordination/01-message-brokers.md)

</details>

<details>
<summary>107. Why can a DNS change take hours to propagate, and what does that mean for failover?</summary>

Each record carries a TTL, typically 300 s to 86,400 s, and resolvers may keep the answer that long. A 24-hour TTL means some resolvers keep the old IP for up to 24 hours, so DNS is a slow failover mechanism. For fast failover, put a load balancer with a stable virtual IP behind the name. Before a migration, lower the TTL (for example to 60 s) a few days ahead.

**Source:** [Networking](01-foundations/02-hardware-and-networking/02-networking.md)

</details>

<details>
<summary>108. What is GeoDNS, and how does it differ from anycast?</summary>

GeoDNS returns a different IP per client location (for example in Route 53 or Cloudflare) so each client reaches the nearest healthy region. Its control point is DNS, so TTL caching applies. Anycast announces one IP from many places via BGP, and the network routes each packet to the nearest announcer, so failover happens without DNS changes. Anycast suits CDNs and public resolvers, while GeoDNS gives more explicit control over region selection.

**Source:** [Networking](01-foundations/02-hardware-and-networking/02-networking.md)

</details>

<details>
<summary>109. What is the difference between a salt and a pepper in password storage?</summary>

A **salt** is a per-user random value stored alongside the hash. It defeats precomputed rainbow tables and makes identical passwords hash differently. A **pepper** is an additional secret kept outside the database, in KMS or application config, so a stolen database dump alone is not enough to crack the hashes. The work factor (iterations or memory cost) makes each guess deliberately slow.

**Source:** [Security](01-foundations/04-security/01-security.md)

</details>

<details>
<summary>110. Why is plain SHA-256 unacceptable for passwords, and what do the lesson's numbers show?</summary>

A GPU can compute on the order of `10^10` plain SHA-256 hashes per second, so an 8-character lowercase password space (about `2 × 10^11`) falls in seconds. bcrypt at cost 12 takes roughly 250 ms per hash, which limits an attacker to thousands of guesses per second per device and stretches seconds into years. The defender pays about 250 ms once per login. Prefer Argon2id, with bcrypt as a strong alternative.

**Source:** [Security](01-foundations/04-security/01-security.md)

</details>

---

## 8. ML Systems, Probabilistic Structures & New Hard Designs (Cards 111–150)

<details>
<summary>111. What are the seven steps of an ML system design answer, in order?</summary>

Problem framing, metrics (offline, online and guardrail), data and labels, features, training pipeline, serving, then monitoring and feedback loops. Each step constrains the next, so the interviewer listens for the order as much as the content.

**Source:** [ML System Design Framework](05-hld-problems/04-ml-systems/01-ml-system-design-framework.md)

</details>

<details>
<summary>112. Which serving modes does the framework name, and what latency does each allow?</summary>

Batch precompute serves a stored result in about 1 ms after an offline run that takes hours. Online inference takes 10 to 100 ms. Streaming reacts within seconds to an event. Hybrid precomputes candidates and ranks online in 20 to 80 ms, which is the usual shape for recommenders.

**Source:** [ML System Design Framework](05-hld-problems/04-ml-systems/01-ml-system-design-framework.md)

</details>

<details>
<summary>113. Why does the framework rank point-in-time correctness above model choice?</summary>

Labels arrive late and are biased by the policy that logged them, and a feature computed one way in training and another way in serving degrades the model silently. A stronger architecture cannot repair a leaked or skewed training set, so the data path comes first.

**Source:** [ML System Design Framework](05-hld-problems/04-ml-systems/01-ml-system-design-framework.md)

</details>

<details>
<summary>114. Why do recommenders use a retrieval, ranking and re-ranking funnel?</summary>

A heavy model cannot score a whole catalog within the latency budget. Retrieval narrows the catalog cheaply, a ranker scores the survivors with rich features, and re-ranking applies diversity and business rules to the final list.

**Source:** [Recommendation System](05-hld-problems/04-ml-systems/02-recommendation-system.md)

</details>

<details>
<summary>115. What does two-tower plus ANN buy, and what does it cost?</summary>

Items are embedded offline, so serving only embeds the user and runs an approximate nearest-neighbour search. The cost is version coupling between the two towers and no feature crosses between user and item at retrieval time.

**Source:** [Recommendation System](05-hld-problems/04-ml-systems/02-recommendation-system.md)

</details>

<details>
<summary>116. How does a recommender handle a new item that has no interactions yet?</summary>

A content-based item tower (text, image or audio embeddings) gives the item a vector immediately. An exploration quota sends 1 to 2 percent of impressions to items with under 1000 views, using bandit logic so the exploration is measured rather than random.

**Source:** [Recommendation System](05-hld-problems/04-ml-systems/02-recommendation-system.md)

</details>

<details>
<summary>117. How does a feed ranker combine many predictions into one score?</summary>

It uses an explicit, tunable value model over calibrated multi-task predictions, such as the probability of a click, a like or a hide. Negative signals like hide and report are terms in the score, not afterthoughts, and the weights are product decisions that can be tuned.

**Source:** [News Feed Ranking](05-hld-problems/04-ml-systems/03-news-feed-ranking.md)

</details>

<details>
<summary>118. How is freshness handled in a news feed?</summary>

Freshness is a decay on item age combined with a quota reserved for new items, so an engagement-only score does not bury recent posts. The counters that feed freshness and engagement need a shared stream pipeline.

**Source:** [News Feed Ranking](05-hld-problems/04-ml-systems/03-news-feed-ranking.md)

</details>

<details>
<summary>119. Why measure a feed ranker against long-term holdouts instead of the weekly click metric?</summary>

A ranker tuned for clicks can raise short-term engagement while lowering retention. A holdout group that keeps the old ranker shows what happens over weeks, which the click metric cannot reveal.

**Source:** [News Feed Ranking](05-hld-problems/04-ml-systems/03-news-feed-ranking.md)

</details>

<details>
<summary>120. Why is ad click prediction a calibration problem as well as a ranking problem?</summary>

The predicted click probability multiplied by the bid is the expected revenue of an impression, so a probability that is off by 2x misprices every auction. Ranking quality alone does not guarantee this, so calibrate per slice and monitor the ratio of predicted to actual clicks.

**Source:** [Ad Click Prediction](05-hld-problems/04-ml-systems/04-ad-click-prediction.md)

</details>

<details>
<summary>121. How do you correct a CTR model trained on down-sampled negatives?</summary>

If negatives are kept with rate w, the corrected probability is p_true = p_s / (p_s + (1 - p_s) / w), where p_s is the predicted value on the sampled data. With w = 0.1 and p_s = 0.2, p_true is about 0.0244. The correction is then checked per slice.

**Source:** [Ad Click Prediction](05-hld-problems/04-ml-systems/04-ad-click-prediction.md)

</details>

<details>
<summary>122. How does the 100 ms budget shape an ad ranking design?</summary>

It forces a cascade: a cheap pre-filter cuts the candidate set, and the full model scores only the survivors. The budget applies to the tail, so p99 latency, not the mean, decides whether the design fits.

**Source:** [Ad Click Prediction](05-hld-problems/04-ml-systems/04-ad-click-prediction.md)

</details>

<details>
<summary>123. Why set a fraud threshold from a cost matrix instead of 0.5?</summary>

A missed fraud and a blocked good payment have different costs, so the best cut-off depends on both. For a calibrated score, the cost-minimizing threshold is c_FP / (c_FP + c_FN). With $5 of friction against a $95 loss, the threshold is 0.05.

**Source:** [Fraud Detection](05-hld-problems/04-ml-systems/05-fraud-detection.md)

</details>

<details>
<summary>124. Why are velocity features central to fraud detection, and what is their main risk?</summary>

Counts such as transactions per card in the last minute or hour are among the strongest fraud signals. The risk is skew: the streaming window used in serving must match the batch window used in training exactly, or the model behaves differently in production.

**Source:** [Fraud Detection](05-hld-problems/04-ml-systems/05-fraud-detection.md)

</details>

<details>
<summary>125. How should a team train a fraud model when labels are late and biased?</summary>

Train on matured data, meaning events whose chargeback window has closed. Keep a random audit sample that humans review, so you can measure what the rules and model missed. Use rules, anomaly detection and supervised models together because each reacts at a different speed.

**Source:** [Fraud Detection](05-hld-problems/04-ml-systems/05-fraud-detection.md)

</details>

<details>
<summary>126. What are the three learning-to-rank loss families?</summary>

Pointwise regresses or classifies each document and ignores list structure. Pairwise, as in RankNet, penalizes misordered pairs. Listwise, as in LambdaMART, weights each gradient by how much NDCG would change if two items were swapped.

**Source:** [Search Ranking](05-hld-problems/04-ml-systems/06-search-ranking.md)

</details>

<details>
<summary>127. What does Reciprocal Rank Fusion do, and what is a worked value?</summary>

RRF merges ranked lists from lexical and dense retrieval by summing 1 / (k + rank) for each list an item appears in, with k commonly 60. It needs no score calibration between BM25 and cosine similarity. An item ranked 1st in one list and 3rd in another scores 1/61 + 1/63, about 0.0323.

**Source:** [Search Ranking](05-hld-problems/04-ml-systems/06-search-ranking.md)

</details>

<details>
<summary>128. What is position bias, and why does it matter for search labels?</summary>

Users click higher results more because they see them, not only because they are more relevant. Treating raw clicks as relevance labels teaches the ranker to copy the current order, so the bias is handled explicitly with position features or inverse propensity weighting.

**Source:** [Search Ranking](05-hld-problems/04-ml-systems/06-search-ranking.md)

</details>

<details>
<summary>129. Why do batching and utilization decide model serving economics?</summary>

An idle GPU is expensive, and batching spreads fixed per-call overhead over many requests, which raises throughput per GPU. The cost is queueing delay, so the batch window has to fit inside the latency budget.

**Source:** [Model Serving Platform](05-hld-problems/04-ml-systems/07-model-serving-platform.md)

</details>

<details>
<summary>130. What should autoscaling watch, and what risk does model loading add?</summary>

Scale on queue depth rather than CPU, because queue depth shows waiting requests before latency climbs. Loading a large model can take minutes, so capacity has to be added before demand arrives, and the plan must allow for slow cold starts.

**Source:** [Model Serving Platform](05-hld-problems/04-ml-systems/07-model-serving-platform.md)

</details>

<details>
<summary>131. How do you roll out a new model, and why is rollback cheap?</summary>

Go in stages: shadow first, where the new model scores live traffic but its output is not served; then a canary on a small share; then a ramp. Both versions stay deployed, so rollback is a routing change rather than a redeploy.

**Source:** [Model Serving Platform](05-hld-problems/04-ml-systems/07-model-serving-platform.md)

</details>

<details>
<summary>132. How do the offline and online feature stores differ?</summary>

The offline store (Iceberg or Delta on S3, BigQuery, Hive) holds petabytes of history and is scanned for training in minutes. The online store (Redis, DynamoDB, Cassandra, Bigtable) holds hundreds of GB of latest values and serves key lookups in 1 to 5 ms.

**Source:** [Feature Store and Training Pipeline](05-hld-problems/04-ml-systems/08-feature-store-and-training-pipeline.md)

</details>

<details>
<summary>133. What is a point-in-time join, and what goes wrong without one?</summary>

Each training label is joined to the feature values that existed at its event time, not to the latest values. Joining to the latest values leaks future information into training, so offline metrics look better than the live system delivers.

**Source:** [Feature Store and Training Pipeline](05-hld-problems/04-ml-systems/08-feature-store-and-training-pipeline.md)

</details>

<details>
<summary>134. Why must backfills be idempotent and run through the production feature code?</summary>

An idempotent backfill gives the same result when rerun, so retries do not duplicate rows. Running the production code path avoids a second implementation that drifts, which is a common source of training-serving skew.

**Source:** [Feature Store and Training Pipeline](05-hld-problems/04-ml-systems/08-feature-store-and-training-pipeline.md)

</details>

<details>
<summary>135. Why does a two-column lat/lng B-tree index fail for nearby search?</summary>

A range on latitude and a range on longitude each return a wide slab, and intersecting the two scans far more rows than the answer needs. The fix is one space-filling key in which a shared prefix means a shared 2D cell.

**Source:** [Proximity Service](05-hld-problems/03-hard/proximity-service.md)

</details>

<details>
<summary>136. How does a geohash work, and what is its main weakness?</summary>

Bits from latitude and longitude are interleaved and written in base 32, so a shared prefix means a shared enclosing cell. Cells have boundary discontinuities, so two points on either side of an edge can have very different prefixes. The fix is to query the cell and its neighbours, then filter by exact distance.

**Source:** [Proximity Service](05-hld-problems/03-hard/proximity-service.md)

</details>

<details>
<summary>137. When would you choose a quadtree over a geohash?</summary>

A quadtree splits a node into four once it holds more than about 100 businesses, so dense areas get finer cells automatically and k-nearest queries are natural. It lives in memory, is rebuilt on restart and is harder to shard, and skew is handled with adaptive cells.

**Source:** [Proximity Service](05-hld-problems/03-hard/proximity-service.md)

</details>

<details>
<summary>138. What is the central difference between OT and CRDT for collaborative editing?</summary>

OT relies on a server to order operations and transforms concurrent ones against each other. A CRDT gives each character a stable id so operations commute and no coordinator is needed. The CRDT price is per-character metadata, meaning ids and tombstones.

**Source:** [Collaborative Editor](05-hld-problems/03-hard/collaborative-editor.md)

</details>

<details>
<summary>139. Why is central OT the simplest scalable path for a Google Docs style editor?</summary>

One owner orders each document's operations, so the transform logic only reconciles concurrent edits against that order, and the metadata stays small. The operation log is the source of truth, and snapshots keep reads and history cheap.

**Source:** [Collaborative Editor](05-hld-problems/03-hard/collaborative-editor.md)

</details>

<details>
<summary>140. How is document ownership kept safe during failover?</summary>

Each document is routed to one owner through a lease, and a fencing token lets storage reject writes from a stale owner that was paused, for example by a GC pause. Presence and cursors stay ephemeral and throttled, and cursor positions are transformed with the operations.

**Source:** [Collaborative Editor](05-hld-problems/03-hard/collaborative-editor.md)

</details>

<details>
<summary>141. Why split metadata from data in an object store?</summary>

Metadata is small, ordered and needs strong consistency. Data is large and bulk and suits erasure coding. Separate paths let each be replicated, scaled and repaired in the way that fits it.

**Source:** [Object Storage](05-hld-problems/03-hard/object-storage.md)

</details>

<details>
<summary>142. What is the write ordering rule for an object put?</summary>

Write the data first and commit the metadata second. If the metadata commit fails, the data is an orphan that garbage collection removes. Reversing the order could expose metadata that points at bytes which were never written.

**Source:** [Object Storage](05-hld-problems/03-hard/object-storage.md)

</details>

<details>
<summary>143. How does erasure coding change storage overhead, and what does it cost?</summary>

Triple replication stores 3 bytes per byte of data. Erasure coding brings that to about 1.5x. The price is repair bandwidth when a disk fails, since rebuilding needs reads from many fragments, and weaker handling of small objects. Durability depends on repair speed and on spreading fragments across failure domains.

**Source:** [Object Storage](05-hld-problems/03-hard/object-storage.md)

</details>

<details>
<summary>144. Why not keep an exact counter map for trending topics?</summary>

The key space is unbounded, so memory grows with every distinct key seen. Fixed-memory sketches such as Count-Min, or Space-Saving counters, bound the memory and give approximate counts in return.

**Source:** [Top-K and Heavy Hitters](05-hld-problems/02-medium/top-k-heavy-hitters.md)

</details>

<details>
<summary>145. What is the division of labor between a sketch and a candidate table?</summary>

The sketch estimates the count of any key but cannot list the keys. A heap or table of candidates tracks the likely heavy keys, and their ranking comes from the sketch's estimates.

**Source:** [Top-K and Heavy Hitters](05-hld-problems/02-medium/top-k-heavy-hitters.md)

</details>

<details>
<summary>146. How do you build a trending window, and when is a Lambda architecture worth it?</summary>

Use per-minute buckets merged linearly across the window, or exponential decay. Lambda adds an exact batch pipeline next to the streaming approximation, which gives exactness but doubles the pipelines, so it is worth the cost only when exact counts are required.

**Source:** [Top-K and Heavy Hitters](05-hld-problems/02-medium/top-k-heavy-hitters.md)

</details>

<details>
<summary>147. Which probabilistic structure fits which question?</summary>

Membership: Bloom, or Cuckoo when deletes are needed. Frequency: Count-Min. Distinct count: HyperLogLog. Quantiles: t-digest. Set similarity: MinHash, usually with LSH for near-duplicates.

**Source:** [Probabilistic Data Structures](02-building-blocks/02-performance/05-probabilistic-data-structures.md)

</details>

<details>
<summary>148. How much memory does a Bloom filter need at a 1 percent false-positive rate?</summary>

About 9.6 bits per item, from m/n = -ln(p) / (ln 2)^2, with about 7 hash functions. One million items fit in roughly 1.2 MB. A Bloom filter never returns a false negative, but about 1 in 100 absent keys reports as present.

**Source:** [Probabilistic Data Structures](02-building-blocks/02-performance/05-probabilistic-data-structures.md)

</details>

<details>
<summary>149. What does HyperLogLog give you, and what can it not do?</summary>

It counts distinct items in about 12 KB per counter in Redis, with a standard error of about 0.81 percent from 1.04 / sqrt(m) with m = 16,384 registers. Sketches merge by taking the register maximum. It does not give exact intersections, so overlap between two sets is not reliable.

**Source:** [Probabilistic Data Structures](02-building-blocks/02-performance/05-probabilistic-data-structures.md)

</details>

<details>
<summary>150. Which lab exercises the probabilistic structures, and what does it check?</summary>

labs/05_probabilistic_structures.py checks the Bloom filter's measured false-positive rate against its sizing, runs Count-Min Sketch heavy-hitter detection, and measures HyperLogLog error. The nine labs are stdlib-only, and labs/tests/test_labs.py pins their invariants with pytest.

**Source:** [System Design Labs](labs/README.md)

</details>
