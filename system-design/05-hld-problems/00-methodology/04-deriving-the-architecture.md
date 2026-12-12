---
module: "System Design / HLD Problems"
topic: "Step 4: Deriving the Architecture"
subtopic: "Signal table from symptoms to components, request-path build order, justified diagram"
prerequisites: ["03-api-and-data-model.md"]
difficulty: "intermediate"
tags: ["hld", "methodology", "architecture", "components"]
status: "unread"
---

# Step 4: Deriving the Architecture

```mermaid
flowchart LR
    C["Client"] -->|"static content"| CDN["CDN"]
    C --> LB["Load Balancer"]
    LB --> API["App/API tier"]
    API --> CA["Cache"]
    CA --> DB["Metadata DB (sharded by userId)"]
    API --> Q["Message Queue"]
    Q --> W["Worker pool"]
    W --> OS["Object Storage"]
    W -->|"status: ready"| DB
    CDN --> OS
```

## 1. The Problem & Intuition

You have requirements ([Step 1](01-requirements-and-scope.md)), numbers ([Step 2](02-capacity-estimation.md)), and a contract ([Step 3](03-api-and-data-model.md)). The temptation now is to draw every component you have ever heard of. The failure mode is a diagram where boxes exist "for scale" with no number attached, or a queue floating with no arrow showing what feeds it. The fix is to treat architecture as a lookup: each component is forced by a symptom you already wrote down, and if you cannot point to the symptom in your own list, you are reciting a memorized design, not deriving one.

## 2. First-Principles Mechanics

### The signal table

| Symptom (from Steps 1-3) | Component it forces | Why it fits |
|---|---|---|
| QPS beyond one box | **Load balancer** | Spreads requests over scaled instances; health-check failover |
| Reads far exceed writes (10:1+) | **Cache** (Redis/Memcached) or **CDN** for static/media | Absorbs read load from the primary; cache-aside is the default |
| Multi-TB volume or large binary content | **Object storage** | Relational DBs are not built for blob volume; keep a reference in the row |
| Slow, unreliable, or non-blocking operation (fetch, transcode, email) | **Queue + workers** | Decouples fast sync path from slow async work; smooths spikes |
| One DB exceeds storage or write QPS of a machine | **Sharding / partitioning** | Splits data by a key (user, region, hash) |
| Read-heavy DB beyond what cache absorbs; writes on one primary | **Read replicas** | Scale reads independently; introduces replication lag |
| "User must see own write immediately" | **Route read-after-write to primary** (or sticky/token reads) | A stale replica read breaks this explicitly |
| Eventual consistency tolerated | **Async replication is fine** | Avoids consensus machinery nothing asked for |
| Nodes join/leave; find owner among many | **Consistent hashing** | Minimal redistribution vs `hash % N` |
| Global users or explicit multi-region | **CDN + multi-region** | Content near users; multi-region duplicates the stack, so only if Step 1 asked |
| Free-text or many-attribute search | **Search index** | `LIKE '%term%'` does not scale |
| Real-time push to many clients | **WebSockets/long-poll + pub-sub fanout** | HTTP request/response cannot push |
| Many writers hitting one hot key | **Batching/buffering or counter service** | Avoids lock contention on one row |

Cache policy details (write-through, write-around, stampede) are in [caching layer](../../02-building-blocks/02-performance/01-caching-layer.md). Building blocks are explained in [02-building-blocks](../../02-building-blocks/README.md); the decision trees and glossary are in [decision trees](../../08-reference/decision-trees.md) and the [glossary](../../08-reference/system-design-glossary.md). For scale tiers see [architecture by scale](../../07-interview-templates/02-cheat-sheets/04-architecture-by-scale.md).

### Build order

Draw left to right along the request path: client, CDN (if static/media heavy), load balancer, app tier, cache with primary DB (plus replicas or shards if justified), object storage if blobs, then branch off the async path (queue, workers, writes back). Request path first and async last mirrors real processing and stops you front-loading infrastructure before showing why the synchronous path alone is insufficient.

## 3. Worked Numerical / Trace Example

Applying the table to the read-it-later numbers (4,500 peak read QPS, 1,500 peak write QPS, 10 TB/day content, 25 GB/day metadata, async save, eventual-sync tolerant):

| Symptom | Component |
|---|---|
| 4,500 peak read QPS exceeds one server | Load balancer + horizontally scaled app tier |
| Reads about 3x writes; cleaned content immutable once written | Cache in front of metadata (about 50 GB for 2 days of rows); CDN for cleaned content |
| 10 TB/day content | Object storage; DB keeps `contentRef` |
| `POST /articles` triggers slow, failure-prone fetch-and-clean | Queue + worker pool; API returns `202` |
| Read-state sync tolerates seconds of lag | Async replication; no strong-consistency machinery |
| 9.1 TB/year, 18B rows/year metadata | Partition by `userId`; explicit decision, though QPS alone (1,500/s) would not demand it |

Request trace for a save: client to LB to API; API inserts `Article(status=processing)`, enqueues job, returns `202` (a few ms). Worker pops job, fetches origin, cleans, writes object, updates row to `ready`. Trace for a read: client to CDN; on miss, to object storage via `contentRef`; metadata list goes API to cache, falling back to its shard.

Every box has a one-line citation to a requirement or number; that traceability is the deliverable, not diagram polish.

## 4. Minimal Code / Config / Execution Pattern

The cache-aside read path for the metadata list, and shard routing, in a sketch:

```python
import hashlib

N_SHARDS = 16


def shard_for(user_id: int) -> int:
    h = hashlib.md5(str(user_id).encode()).digest()
    return int.from_bytes(h[:4], "big") % N_SHARDS


def list_articles(user_id, cursor, cache, shards):
    key = f"list:{user_id}:{cursor}"
    hit = cache.get(key)
    if hit is not None:
        return hit
    rows = shards[shard_for(user_id)].query_page(user_id, cursor, limit=20)
    cache.set(key, rows, ttl=60)
    return rows
```

Cache invalidation is deliberately cheap here: the 60 s TTL bounds staleness, and a mark-read simply deletes the user's first-page keys. Add jitter to the TTL so keys written together do not expire together, and use single-flight on a miss if one user's list is hot enough to stampede the shard. Note `hash % N` is only acceptable if the shard count is fixed; if shards will be added, use consistent hashing or a directory to avoid mass reshuffling.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Component in isolation | Queue with no producer/consumer arrows | Added by reflex | Trace each box on the request path |
| "For scale" justification | Cannot cite a number | No Step 2 link | Cite the figure ("10 TB/day") |
| Silent on sharding | Interviewer asks "why not shard?" | No explicit decision | State shard or not, with the number |
| Over-strong consistency | Raft added where seconds of lag was fine | Ignoring Step 1 | Match the stated tolerance |
| Under-strong consistency | Users miss own writes | Replica read after write | Route to primary or use tokens |

What breaks first in practice is justification, not technology: the diagram is usually plausible, but half the boxes cannot answer "which requirement forced you?"

## 6. Interview Angles

**[Easy] Why cache and a CDN in the same design?**
Model answer: the cache fronts hot metadata reads for the DB; the CDN serves immutable content near users and offloads object storage bandwidth.
**Cross-questions to expect:** Eviction policy? What do you invalidate on mark-read?
**Trap:** Caching 10 TB of content in memory.

**[Medium] Why a queue only for the save path?**
Model answer: fetch-and-clean is slow and dependent on arbitrary origins; the queue decouples it and absorbs bursts. Metadata writes at 1,500/s do not need one.
**Cross-questions to expect:** At-least-once or exactly-once? (At-least-once with idempotent workers; see [retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).) What if the queue backs up?
**Trap:** Putting every write behind a queue.

**[Hard] Two rows conflict: read-your-writes versus read replicas. How do you resolve it?**
Model answer: the requirement says only read state may lag; the article list after a save must show the new row. Route the post-save list read to the primary (or carry a version token), and leave other reads on replicas. State the cost: extra primary load for a short window.
**Cross-questions to expect:** How long do you pin? What about multi-region?
**Trap:** Choosing strong consistency globally to avoid thinking about it.

## 7. Takeaways & Connections

- Each component is the answer to a written symptom; no symptom, no box.
- Draw along the request path first, async branches last.
- State "no sharding yet" or "shard by user" as an explicit, number-backed decision.
- Previous: [03-api-and-data-model.md](03-api-and-data-model.md) (the `202` and `contentRef` there are why the queue and object store appear). Next: [05-identifying-the-bottleneck.md](05-identifying-the-bottleneck.md).
- Lookup side of LLD: [spotting the pattern](../../06-lld/00-methodology/05-spotting-the-pattern.md). Framework: [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md).
