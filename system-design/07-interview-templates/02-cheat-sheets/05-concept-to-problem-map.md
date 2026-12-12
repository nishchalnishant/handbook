---
module: "System Design / Interview Templates"
topic: "Concept to Problem Map"
subtopic: "Which building blocks and algorithms each HLD problem exercises, and what to revise before each prompt"
prerequisites: ["../../05-hld-problems/README.md"]
difficulty: "beginner"
tags: ["system-design", "cross-reference", "navigation", "study-plan", "interview-templates"]
status: "unread"
---

# Concept to Problem Map

```mermaid
flowchart LR
    W["Weak concept (e.g. message queues)"] --> M["This map"]
    M --> P["Problem that forces it (e.g. YouTube)"]
    P --> R["Study the problem, then revisit the concept lesson"]
```

## 1. The Problem & Intuition

This sheet owns one job: routing you between concepts and problems. It builds on the [problem index](../../05-hld-problems/README.md). Reading about consistent hashing in isolation produces recognition, and the skill only appears when a prompt forces you to choose it under constraints. The reverse problem also hurts: facing "Design Ticketmaster" you may not know which three concepts decide the answer. This map is a two-way index. Go from a weak concept to the problems that stress it, or from an upcoming prompt to the concepts you must be fluent in first.

## 2. First-Principles Mechanics

Problems are grouped by the concept that carries the design, not by product. For the lesson behind each concept, use the building-block folders: [caching](../../02-building-blocks/02-performance/01-caching-layer.md), [rate limiting](../../02-building-blocks/02-performance/02-rate-limiting.md), [sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), [WebSockets](../../02-building-blocks/01-networking/06-websockets-sse.md), and [Bloom filters](../../02-building-blocks/02-performance/04-bloom-filter.md). Every link on this page resolves to a lesson in this repo.

### 2.1 Building blocks to problems

| Concept | Why it matters | Problems that exercise it |
|---|---|---|
| Caching (Redis) | Absorb skewed reads | [URL shortener](../../05-hld-problems/01-easy/url-shortener.md), [Twitter news feed](../../05-hld-problems/02-medium/twitter-news-feed.md), [leaderboard](../../05-hld-problems/01-easy/leaderboard.md), [distributed cache](../../05-hld-problems/03-hard/distributed-cache.md) |
| CDN | Move large immutable bytes close to users | [YouTube](../../05-hld-problems/02-medium/youtube.md), [Instagram](../../05-hld-problems/02-medium/instagram.md), [CDN design](../../05-hld-problems/03-hard/cdn-design.md) |
| Message queues (Kafka) | Decouple slow or bursty work | [YouTube](../../05-hld-problems/02-medium/youtube.md) (transcoding), [notification service](../../05-hld-problems/02-medium/notification-service.md), [distributed message queue](../../05-hld-problems/03-hard/distributed-message-queue.md), [ad click aggregator](../../05-hld-problems/03-hard/ad-click-aggregator.md) |
| Sharding and partitioning | Scale writes and storage | [URL shortener](../../05-hld-problems/01-easy/url-shortener.md), [WhatsApp](../../05-hld-problems/02-medium/whatsapp.md), [key-value store](../../05-hld-problems/01-easy/key-value-store.md), [chat system](../../05-hld-problems/03-hard/chat-system.md) |
| Rate limiting | Protect shared capacity | [rate limiter](../../05-hld-problems/01-easy/rate-limiter.md) |
| Distributed locks and reservations | Prevent double booking | [Ticketmaster seat booking](../../05-hld-problems/03-hard/ticketmaster-seat-booking.md), [hotel booking](../../05-hld-problems/03-hard/hotel-booking.md), [booking system](../../05-hld-problems/01-easy/booking-system.md) |
| Idempotency and ACID transactions | Never charge twice | [payment system](../../05-hld-problems/03-hard/payment-system.md), [e-commerce platform](../../05-hld-problems/02-medium/e-commerce-platform.md) |
| WebSockets / long-lived connections | Server push | [WhatsApp](../../05-hld-problems/02-medium/whatsapp.md), [chat system](../../05-hld-problems/03-hard/chat-system.md), [ride sharing](../../05-hld-problems/03-hard/ride-sharing.md) |
| Fan-out (push vs pull) | Feed delivery | [Twitter news feed](../../05-hld-problems/02-medium/twitter-news-feed.md), [Instagram](../../05-hld-problems/02-medium/instagram.md) |
| File chunking and sync | Large uploads, deltas | [Dropbox sync](../../05-hld-problems/03-hard/dropbox-sync.md), [Google Drive](../../05-hld-problems/03-hard/google-drive.md) |
| Conflict resolution (OT, CRDT) | Concurrent edits to one object | [collaborative editor](../../05-hld-problems/03-hard/collaborative-editor.md) |
| Time-series ingestion and aggregation | High-rate writes, windowed rollups | [metrics monitoring](../../05-hld-problems/03-hard/metrics-monitoring-system.md), [ad click aggregator](../../05-hld-problems/03-hard/ad-click-aggregator.md) |
| Matching engines and ordering | Strict sequencing, low latency | [stock exchange](../../05-hld-problems/03-hard/stock-exchange.md) |
| Object storage plus TTL | Large blobs, expiry | [pastebin](../../05-hld-problems/01-easy/pastebin.md) |

### 2.2 Algorithms and data structures to problems

| Algorithm | What it solves | Problems |
|---|---|---|
| Trie | Fast prefix lookup | [autocomplete](../../05-hld-problems/01-easy/autocomplete.md), [typeahead search](../../05-hld-problems/02-medium/typeahead-search.md) |
| Inverted index | Find documents by term | [search system](../../05-hld-problems/03-hard/search-system.md) |
| Quadtree / geohash | Nearby lookup on a map | [proximity service](../../05-hld-problems/03-hard/proximity-service.md), [ride sharing](../../05-hld-problems/03-hard/ride-sharing.md), [Google Maps](../../05-hld-problems/03-hard/google-maps.md) |
| Snowflake-style IDs | Unique ordered IDs without coordination | [unique ID generator](../../05-hld-problems/01-easy/unique-id-generator.md), [URL shortener](../../05-hld-problems/01-easy/url-shortener.md) |
| Token bucket / sliding window | Per-client request limits | [rate limiter](../../05-hld-problems/01-easy/rate-limiter.md) |
| Heap / sorted set | Top-K and ranking | [leaderboard](../../05-hld-problems/01-easy/leaderboard.md), [realtime gaming leaderboard](../../05-hld-problems/03-hard/realtime-gaming-leaderboard.md), [distributed job scheduler](../../05-hld-problems/03-hard/distributed-job-scheduler.md) |
| BFS plus Bloom filter | Crawl without revisiting pages | [web crawler](../../05-hld-problems/01-easy/web-crawler.md) |

### 2.3 Prompt to prerequisites

| If the prompt is | Be fluent in first |
|---|---|
| URL shortener | Base62 encoding, ID generation, sharding, cache-aside |
| Rate limiter | Token bucket, sliding window, Redis atomic scripts |
| Autocomplete | Trie, top-K per prefix, caching prefixes |
| Web crawler | BFS frontier, Bloom filter, politeness and robots rules |
| Twitter or Instagram feed | Fan-out on write versus read, CDN, sorted sets |
| YouTube | Chunked upload, transcoding pipeline, CDN |
| WhatsApp or chat | WebSockets, message ordering, offline delivery |
| Ride sharing | Geohash or quadtree, matching, live location |
| Ticketmaster or hotel booking | ACID, reservations with TTL, distributed locks |
| Payment system | Idempotency keys, double-entry ledger, reconciliation |
| Collaborative whiteboard or editor | Conflict resolution (OT versus CRDT), WebSockets, presence, version history |
| Recommendation, fraud or ranking | The [ML systems framework](../../05-hld-problems/04-ml-systems/01-ml-system-design-framework.md): features, training, serving, feedback loops |
| LLM chat or RAG | See [ai-engineering](../../../ai-engineering/README.md); problems: [LLM chat system](../../05-hld-problems/03-hard/llm-chat-system.md), [RAG system](../../05-hld-problems/03-hard/rag-system.md) |

## 3. Worked Numerical / Trace Example

**Planning a study week.** Suppose you self-rate weak on three concepts: queues, locks and geo-indexing. Pick one anchor problem per concept: YouTube (queues), Ticketmaster (locks), ride sharing (geo). Seven days, one problem per concept plus review: day 1-2 YouTube, day 3-4 Ticketmaster, day 5-6 ride sharing, day 7 redo the weakest from a blank page. Each anchor touches 2 to 4 of the other concepts as well, so three problems cover roughly 8 to 10 table rows above.

**Tracing one prompt.** "Design Ticketmaster": the table says reservations with TTL, ACID, locks. Derive: a seat has states available, held (TTL 10 min), sold; a hold is a conditional update `WHERE status='available'`; the TTL expiry job or key expiry releases it; payment confirmation moves held to sold atomically. Check the numbers: a 50,000-seat venue with 500,000 users arriving at on-sale opens at roughly 10 users per seat, so the hold path, not the read path, is the bottleneck, and a waiting room that admits users in batches protects it. Three table rows turned into a design skeleton in a minute.

## 4. Minimal Code / Config / Execution Pattern

A tiny lookup you can adapt into your own study tracker (concept to anchor problem files):

```python
ANCHORS = {
    "queues": "05-hld-problems/02-medium/youtube.md",
    "locks": "05-hld-problems/03-hard/ticketmaster-seat-booking.md",
    "geo": "05-hld-problems/03-hard/ride-sharing.md",
    "rate-limiting": "05-hld-problems/01-easy/rate-limiter.md",
    "fan-out": "05-hld-problems/02-medium/twitter-news-feed.md",
    "idempotency": "05-hld-problems/03-hard/payment-system.md",
}


def plan(weak):
    return [ANCHORS[c] for c in weak if c in ANCHORS]


if __name__ == "__main__":
    print(plan(["queues", "locks", "geo"]))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Concept without a problem | Can define consistent hashing, cannot place it in a design | Passive study | Redo an anchor problem from a blank page |
| Problem memorization | Falls apart when the prompt changes slightly | Studied answers, not decisions | Map each problem to its deciding concepts and trade-offs |
| Skipping easy problems | Weak on fundamentals under time pressure | Chasing hard problems | Fluent on easy tier first |
| One concept per problem assumed | Misses secondary requirements (idempotency in booking) | Table treated as exclusive | Read each problem for 2 to 4 concepts |
| Stale mapping | Links break as lessons move | Hand-maintained index | Check links when files are renamed |

**What breaks first in practice:** transfer. People can reproduce the YouTube design but cannot adapt its queue and CDN reasoning to a new prompt such as a podcast platform. Practice by changing a constraint (10x writes, strict consistency) and redesigning.

## 6. Interview Angles

**[Easy] Which problems should you practice to learn caching?**
URL shortener (read-heavy, cache-aside), Twitter feed (cached timelines), leaderboard (sorted sets). Between them you meet TTLs, invalidation and hot keys.
**Cross-questions to expect:** "What about a stampede?"; "What do you cache in the feed?"
**Trap:** only describing "put Redis in front".

**[Medium] You have two days. How do you pick problems?**
Choose by coverage: one problem per major concept family (queue/async, locking/consistency, geo or search, fan-out), ideally medium or hard so they touch several rows. Finish with one full timed run using the [HLD template](../01-frameworks/01-hld-template.md).
**Cross-questions to expect:** "What if you only know easy ones?"; "How do you assess progress?"
**Trap:** reading solutions without drawing one yourself.

**[Hard] An unfamiliar prompt appears (design a collaborative whiteboard). How do you use this map?**
Decompose into concepts: real-time push (WebSockets), concurrent edits (conflict resolution, covered in [consistency and conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md)), presence, persistence and history. Then borrow the closest anchor designs ([collaborative editor](../../05-hld-problems/03-hard/collaborative-editor.md) for edits, chat for fan-out of events, Dropbox for versioning) and state the new trade-offs.
**Cross-questions to expect:** "OT versus CRDT?"; "How many users per document?"
**Trap:** searching for the exact problem rather than composing known pieces.

## 7. Takeaways & Connections

- Study by concept via anchor problems; check by redesigning under changed constraints.
- Each hard problem touches several concepts; use the tables in both directions.
- Algorithms (trie, geohash, token bucket) are the details that separate good answers from generic ones.

Related: [HLD methodology](../../05-hld-problems/00-methodology/01-requirements-and-scope.md), [HLD problems index](../../05-hld-problems/README.md), [easy](../../05-hld-problems/01-easy/README.md), [medium](../../05-hld-problems/02-medium/README.md), [hard](../../05-hld-problems/03-hard/README.md), [trade-offs](01-trade-offs-cheat-sheet.md), [capacity estimation](02-capacity-estimation.md), [database selection](03-database-selection-tree.md), [architecture by scale](04-architecture-by-scale.md).
