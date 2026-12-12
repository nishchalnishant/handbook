---
module: "System Design / HLD Problems"
topic: "HLD Interview Problems Catalog"
subtopic: "36 graded High-Level Design architecture case studies (9 Easy, 7 Medium, 20 Hard)"
prerequisites: ["../01-foundations/README.md", "../02-building-blocks/README.md"]
difficulty: "intermediate"
tags: ["system-design", "05-hld-problems", "hld", "catalog"]
status: "unread"
---

# HLD Interview Problems Catalog (36 Graded Designs)

This catalog organizes all **36** High-Level Design problems by progression tier (`9` Easy, `7` Medium, `20` Hard). If you recognize components individually yet stall on a fresh prompt, start at [Step 0 — Methodology](00-methodology/README.md) before reading solutions, and keep [Cheatsheet](../CHEATSHEET.md), [Flashcards](../FLASHCARDS.md), [Capacity Estimation](../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), and [Trade-Offs](../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md) open beside each timed run (`45 min` Easy/Medium, `60 min` Hard).

---

## 1. Easy Tier (9 Problems — Core Building Blocks)

Each Easy problem isolates one or two core mechanisms so you master hashing, Snowflake IDs, rate limiters, tries, and sorted sets before combining multiple subsystems.

| Order | Problem | File | Core Mechanism | Target Time |
|---|---|---|---|---|
| 1 | URL Shortener | [url-shortener.md](01-easy/url-shortener.md) | Base62 counter encoding, ticket server, Redis cache-aside, 302 analytics | 45 min |
| 2 | Unique ID Generator | [unique-id-generator.md](01-easy/unique-id-generator.md) | 64-bit Snowflake layout, monotonicity, ZK/etcd machine lease | 30 min |
| 3 | Rate Limiter | [rate-limiter.md](01-easy/rate-limiter.md) | Token bucket, sliding window counter, atomic Redis Lua, fail-open/closed | 45 min |
| 4 | Pastebin | [pastebin.md](01-easy/pastebin.md) | Object storage + metadata separation, CDN edge reads, TTL expiry | 45 min |
| 5 | Key-Value Store | [key-value-store.md](01-easy/key-value-store.md) | Consistent hashing, quorum $R + W > N$, LSM-tree WAL/SSTables, vector clocks | 45 min |
| 6 | Autocomplete | [autocomplete.md](01-easy/autocomplete.md) | Top-$k$ trie serialization, prefix caching, frequency decay pipeline | 45 min |
| 7 | Web Crawler | [web-crawler.md](01-easy/web-crawler.md) | Two-level front/back politeness frontier, Bloom dedup, SimHash | 60 min |
| 8 | Booking System | [booking-system.md](01-easy/booking-system.md) | Optimistic vs pessimistic inventory locking, idempotency, overbooking guards | 45 min |
| 9 | Leaderboard | [leaderboard.md](01-easy/leaderboard.md) | Redis Sorted Sets (`ZADD`/`ZREVRANK`), sharded top-$K$, windowed rollups | 45 min |

---

## 2. Medium Tier (7 Problems — Multi-Subsystem Flows)

Medium problems combine `3–5` building blocks (`caches`, `queues`, `sharded DBs`, `WebSockets`, `CDNs`) with explicit fan-out or backpressure trade-offs.

| Order | Problem | File | Key Challenge | Target Time |
|---|---|---|---|---|
| 10 | Notification Service | [notification-service.md](02-medium/notification-service.md) | Multi-channel fan-out, Kafka retries, DLQ isolation, user preferences | 60 min |
| 11 | Instagram | [instagram.md](02-medium/instagram.md) | Media object storage, CDN, hybrid news-feed cursor pagination | 60 min |
| 12 | YouTube | [youtube.md](02-medium/youtube.md) | Presigned multipart upload, GOP parallel FFmpeg DAG, HLS ABR + 3-tier CDN | 60 min |
| 13 | WhatsApp | [whatsapp.md](02-medium/whatsapp.md) | Pinned WebSockets, persist-then-route pub/sub, Cassandra, Signal E2EE | 60 min |
| 14 | Twitter News Feed | [twitter-news-feed.md](02-medium/twitter-news-feed.md) | Hybrid Push (normal users) + Pull (celebrities), tweet timeline merge | 60 min |
| 15 | Typeahead Search | [typeahead-search.md](02-medium/typeahead-search.md) | Real-time trie rebuild, personalized prefix weighting, client debounce | 60 min |
| 16 | E-Commerce Platform | [e-commerce-platform.md](02-medium/e-commerce-platform.md) | Inventory reservation TTLs, Saga checkout choreography, cart state | 60 min |

---

## 3. Hard Tier (20 Problems — Staff / SDE-3 Depth)

Hard problems stress multi-region durability, consensus, strict invariants, double-entry ledgers, LSM/timeseries engines, and ultra-low-latency streaming.

| Order | Problem | File | Key Distributed Challenge | Target Time |
|---|---|---|---|---|
| 17 | Distributed Cache | [distributed-cache.md](03-hard/distributed-cache.md) | Consistent hashing, hot-key salting, replication, eviction strategies | 60 min |
| 18 | Chat System | [chat-system.md](03-hard/chat-system.md) | Large group fan-out, presence heartbeats, multi-device sync | 75 min |
| 19 | Distributed Message Queue | [distributed-message-queue.md](03-hard/distributed-message-queue.md) | Append-only logs, `sendfile` zero-copy, ISR quorum, consumer rebalances | 75 min |
| 20 | Search System | [search-system.md](03-hard/search-system.md) | Distributed inverted indexes, scatter-gather query merge, BM25 + ranking | 75 min |
| 21 | Payment System | [payment-system.md](03-hard/payment-system.md) | Idempotency keys, double-entry ledger, Transactional Outbox, PSP reconciliation | 75 min |
| 22 | Ticketmaster Seat Booking | [ticketmaster-seat-booking.md](03-hard/ticketmaster-seat-booking.md) | Virtual waiting room, short-TTL seat locks, flash-sale queue absorption | 75 min |
| 23 | Ride Sharing (Uber) | [ride-sharing.md](03-hard/ride-sharing.md) | Spatial Geohash/H3 indexing, real-time location ingestion, surge & dispatch | 75 min |
| 24 | Google Drive | [google-drive.md](03-hard/google-drive.md) | Block chunking, metadata ACID + ACLs, long-poll notification sync | 75 min |
| 25 | Dropbox Sync | [dropbox-sync.md](03-hard/dropbox-sync.md) | Rabin CDC chunking, SHA-256 deduplication, CAS conflict branching | 75 min |
| 26 | Distributed Job Scheduler | [distributed-job-scheduler.md](03-hard/distributed-job-scheduler.md) | Time-bucket polling, Raft leases, worker crash heartbeats, idempotency | 75 min |
| 27 | Ad Click Aggregator | [ad-click-aggregator.md](03-hard/ad-click-aggregator.md) | Sub-second streaming tumbling windows, watermarks, exact billing vs fast stats | 75 min |
| 28 | Metrics & Monitoring System | [metrics-monitoring-system.md](03-hard/metrics-monitoring-system.md) | TSDB Gorilla compression, cardinality bounds, PromQL recording rules, alerting | 75 min |
| 29 | Google Maps | [google-maps.md](03-hard/google-maps.md) | Contraction hierarchies routing, S2/tile CDN serving, live traffic ETA | 75 min |
| 30 | CDN Design | [cdn-design.md](03-hard/cdn-design.md) | Anycast BGP routing, edge cache invalidation, origin shielding | 75 min |
| 31 | Hotel Booking | [hotel-booking.md](03-hard/hotel-booking.md) | Inventory date-range locking, serializable overbooking guards, dynamic rates | 75 min |
| 32 | GitHub Code Repo | [github-code-repo.md](03-hard/github-code-repo.md) | Content-addressed Git object store, packfile deltas, PR diff & CI triggers | 75 min |
| 33 | Real-Time Gaming Leaderboard | [realtime-gaming-leaderboard.md](03-hard/realtime-gaming-leaderboard.md) | Ultra-high write ingest, sharded score trees, approximate percentile ranks | 75 min |
| 34 | Stock Exchange | [stock-exchange.md](03-hard/stock-exchange.md) | Single-threaded LMAX order book, Raft log replication, deterministic UDP multicast | 75 min |
| 35 | LLM Chat System | [llm-chat-system.md](03-hard/llm-chat-system.md) | SSE backpressure, continuous batching, PagedAttention & KV-cache routing | 75 min |
| 36 | RAG System | [rag-system.md](03-hard/rag-system.md) | Hybrid BM25 + HNSW retrieval, ACL filtering, chunking & grounding evals | 75 min |
| 37 | Top-K / Heavy Hitters | [top-k-heavy-hitters.md](02-medium/top-k-heavy-hitters.md) | Count-Min Sketch, Space-Saving, sliding windows | 60 min |
| 38 | Proximity Service | [proximity-service.md](03-hard/proximity-service.md) | Geohash and quadtree indexes, read replicas | 75 min |
| 39 | Collaborative Editor | [collaborative-editor.md](03-hard/collaborative-editor.md) | OT vs CRDT convergence, operation log, presence | 75 min |
| 40 | Object Storage (S3) | [object-storage.md](03-hard/object-storage.md) | Metadata/data split, erasure coding, durability math | 75 min |

**ML systems track:** [ML Systems — HLD Problems](04-ml-systems/README.md) covers the framework plus recommendation, feed ranking, ad CTR, fraud, search ranking, model serving and feature stores.

---

## 4. Recurring Patterns Across HLD Problems

| Cross-Cutting Pattern | Representative Cases | Underlying Module |
|---|---|---|
| **Cache-Aside + Hot-Key Salting** | URL Shortener, Twitter, Instagram, Leaderboard | [Caching Layer](../02-building-blocks/02-performance/01-caching-layer.md) |
| **Consistent Hashing & Sharding** | Distributed Cache, Key-Value Store, URL Shortener | [Consistent Hashing](../02-building-blocks/03-data-partitioning/03-consistent-hashing.md) |
| **Kafka Partitioning & Async Fan-Out** | Notification, YouTube, Metrics, Ad Clicks | [Message Brokers](../02-building-blocks/04-coordination/01-message-brokers.md) |
| **Idempotency + Transactional Outbox** | Payment System, Booking, Order Management | [Outbox Pattern](../09-patterns/01-data-consistency/01-outbox-pattern.md) |
| **Bloom Filter & Probabilistic Sketch** | Web Crawler, Key-Value Store, Metrics TSDB | [Bloom Filter](../02-building-blocks/02-performance/04-bloom-filter.md) |
| **Leader Leases & Consensus** | Job Scheduler, Stock Exchange, Distributed Locks | [Consensus Algorithms](../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md) |

---

## 5. High-Frequency Company Mapping

| Company Tier | Representative Problems to Drill |
|---|---|
| **Google** | Web Crawler, Autocomplete, Search System, Distributed Cache, Google Maps, Ad Click Aggregator |
| **Meta** | Twitter News Feed, Instagram, WhatsApp, Chat System, Notification Service |
| **Amazon** | Rate Limiter, Distributed Message Queue, Unique ID Generator, E-Commerce Platform, Locker/S3 |
| **Uber** | Ride Sharing, Distributed Message Queue, Distributed Job Scheduler, Booking System |
| **Stripe / FinTech** | Payment System, Stock Exchange, Ad Click Aggregator |
| **OpenAI / Anthropic / AI Infra** | LLM Chat System, RAG System ([AI Engineering System Cases](../../ai-engineering/17-ai-system-design-cases/README.md)) |
