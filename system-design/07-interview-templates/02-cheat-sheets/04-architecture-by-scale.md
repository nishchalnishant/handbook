---
module: "System Design / Interview Templates"
topic: "Architecture by Scale"
subtopic: "What breaks first at 1K, 10K, 100K, 1M and 10M+ users and the matching architectural step"
prerequisites: ["02-capacity-estimation.md", "../../01-foundations/01-system-design-basics/01-fundamentals.md"]
difficulty: "intermediate"
tags: ["system-design", "scaling", "architecture", "caching", "sharding", "microservices", "interview-templates"]
status: "unread"
---

# Architecture by Scale

```mermaid
flowchart LR
    T0["1K users: one box"] -->|"CPU/RAM contention"| T1["10K: split app and DB"]
    T1 -->|"DB read load"| T2["100K: LB + cache + CDN + replicas"]
    T2 -->|"Primary write ceiling"| T3["1M: shards + queues"]
    T3 -->|"Team and latency limits"| T4["10M+: services + multi-region"]
```

## 1. The Problem & Intuition

Two failure modes sink scale answers. The first is over-engineering: opening with fifty microservices and Kafka for an internal tool. The second is hand-waving: saying "it's scalable" without naming what saturates. The antidote is one question asked at every tier: **what breaks first at this scale?** Each architectural component in this handbook exists because some resource ran out. If you can name the resource, you can justify the component, and if you cannot, you probably should not add it.

This sheet owns the "what breaks first" ladder; [the trade-offs sheet](01-trade-offs-cheat-sheet.md) owns the pairwise choices and [database selection](03-database-selection-tree.md) owns the store choice. User counts are a proxy; the real drivers are QPS, data size and team size (see [capacity estimation](02-capacity-estimation.md) and the scale bands in [numbers to know](../../08-reference/numbers-to-know.md)).

## 2. First-Principles Mechanics

| Tier | Typical load | What breaks first | Step taken | Cost of the step |
|---|---|---|---|---|
| 0: about 1K users | Single-digit QPS | Nothing; later, app and DB fight over RAM and CPU on one host | Single host, monolith | None |
| 1: about 10K | Tens of QPS | Resource contention; no independent scaling or backups | Separate DB host (managed, with backups); app tier now stateless | Network hop between app and DB |
| 2: about 100K | Hundreds to 1K+ QPS, read-heavy | Same hot rows read repeatedly; DB CPU and connections; static assets eating app bandwidth | Load balancer, multiple app servers, Redis cache, read replicas, CDN for media | Stale reads, replication lag, cache invalidation |
| 3: about 1M | Thousands of writes/s | Single primary write throughput; slow work blocking requests | Shard or partition the DB; message queue for slow or bursty work | Cross-shard queries, resharding, eventual consistency |
| 4: 10M+ | Tens of thousands QPS, hundreds of engineers | Codebase coordination; cross-ocean latency; blast radius | Services per domain, database per service, multi-region | Distributed transactions, data replication across regions |

### Why each step fixes exactly one thing

Splitting the database host removes resource contention and lets the app tier scale horizontally because it holds no state. A cache works because read popularity is skewed: a small hot set serves most reads, and a RAM hit (about 0.1-0.5 ms) is far cheaper than a database read; see [caching layer](../../02-building-blocks/02-performance/01-caching-layer.md). A CDN moves large immutable bytes to edges near users ([CDN](../../02-building-blocks/01-networking/05-cdn.md)). Caches fix reads only; when writes exceed one primary, the options are partitioning ([sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md)) or buffering through a queue ([message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md)) so spikes are absorbed and slow work leaves the request path. Microservices solve an organizational problem (many teams, independent deploys), not a throughput one; multi-region solves latency and disaster tolerance and introduces the hardest problem in the stack, cross-region consistency ([global distribution](../../03-scaling/04-global-distribution.md)).

## 3. Worked Numerical / Trace Example

**Write ceiling.** A product reaches 10,000 likes per second at peak. A well-tuned single SQL primary handles on the order of 5,000-10,000 simple writes per second, so it is at or over the limit. Shard 4 ways: 10,000 ÷ 4 = 2,500 writes/s per shard, a 4x margin against a 10K ceiling. For growth to 40,000/s, plan 8 shards (5,000 each). Alternatively buffer likes in a queue and apply them in batches of 100: the primary sees 10,000 / 100 = 100 batched writes/s instead of 10,000 single inserts, far below its limit, at the price of a few seconds of lag in counts. Batching and sharding compose: 4 shards plus batches of 100 is 25 batched writes/s per shard.

**Read ceiling.** 10 app servers generate 20,000 DB reads/s, of which 80% hit the same 5% of rows. With a cache at 90% hit rate the database sees 2,000 reads/s, a 10x reduction; average latency drops from about 10 ms to about 0.9 x 0.5 + 0.1 x 10.5 = 1.5 ms.

**Tier decision trace.** Prompt: "Internal expense tool, 500 users." Peak QPS around 1; one app instance plus a managed Postgres with daily backups. Adding Kafka would add a broker cluster for no resource that is scarce.

## 4. Minimal Code / Config / Execution Pattern

Tier 2 entry: stateless app servers behind a load balancer (NGINX), with static assets pushed to a CDN:

```nginx
upstream app_servers {
    least_conn;
    server 10.0.1.11:8080 max_fails=3 fail_timeout=10s;
    server 10.0.1.12:8080 max_fails=3 fail_timeout=10s;
    server 10.0.1.13:8080 max_fails=3 fail_timeout=10s;
}

server {
    listen 80;
    location /static/ { return 301 https://cdn.example.com$request_uri; }
    location / {
        proxy_pass http://app_servers;
        proxy_next_upstream error timeout http_502;
    }
}
```

Tier 2-3: send writes to the primary and reads to replicas, with a shard picked by key:

```python
import zlib

PRIMARIES = ["db-shard-0", "db-shard-1", "db-shard-2", "db-shard-3"]
REPLICAS = {p: [p + "-r1", p + "-r2"] for p in PRIMARIES}


def shard_for(user_id: str) -> str:
    return PRIMARIES[zlib.crc32(user_id.encode()) % len(PRIMARIES)]


def route(user_id: str, is_write: bool, rr: int = 0) -> str:
    primary = shard_for(user_id)
    return primary if is_write else REPLICAS[primary][rr % 2]
```

Modulo hashing remaps most keys when the shard count changes; production systems use [consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md).

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Premature microservices | Slow feature delivery, chatty calls, hard debugging | Distribution before team or load required it | Modular monolith; extract along team seams |
| Cache masks a slow DB | Latency fine until a cold start or flush, then outage | DB cannot serve the miss traffic | Warm caches, rate-limit misses, size DB for miss load |
| Replica lag | Users do not see their own writes | Reads routed to lagging replica | Read-your-writes routing, or read primary briefly after a write |
| Hot shard | One shard at 100% CPU | Skewed key (celebrity, tenant) | Better shard key, split hot keys, per-key caching |
| Resharding pain | Downtime or double-writes during growth | Modulo hashing, no plan | Consistent hashing, many logical shards over few hosts |
| Queue as hiding place | Backlog grows silently | Consumers slower than producers | Autoscale consumers, monitor lag, backpressure |
| Multi-region split brain | Conflicting writes in two regions | Active-active without conflict policy | Single-writer per entity, or CRDT/LWW with a stated policy |

**What breaks first in practice:** at most tiers it is the database, either reads (fixed by cache and replicas) or writes (fixed by sharding and queues). Second most often it is people: deployment coordination and incident ownership, which is the legitimate reason to split into services.

## 6. Interview Angles

**[Easy] How would you scale a web app from 1,000 to 100,000 users?**
Separate the database onto its own host, make the app tier stateless and put it behind a load balancer, add a Redis cache and read replicas for read-heavy paths, and serve static files through a CDN. Each step answers a measured bottleneck.
**Cross-questions to expect:** "Where does session state live?" (shared store or token); "How do you know when to add a replica?" (CPU, connection and replication metrics).
**Trap:** adding every component at once without naming the bottleneck.

**[Medium] Reads are cached but the database is still saturated. What now?**
The problem is writes (or cache misses). Check the write rate against single-primary capacity; if exceeded, shard by a high-cardinality key and move non-critical work to a queue with batching. Verify hot keys, because a skewed key overloads one shard whatever the shard count.
**Cross-questions to expect:** "How to choose the shard key?" (matches the dominant query, high cardinality, even distribution); "How to add shards later?" (consistent hashing or virtual shards).
**Trap:** adding more replicas, which scales reads and does nothing for writes.

**[Hard] When would you go multi-region, and what do you give up?**
When cross-ocean latency violates the SLO, or regional failure tolerance is required. Serve reads locally and route each entity's writes to a home region (single writer) to avoid conflicts; replicate asynchronously and accept replication lag and failover complexity. Active-active needs an explicit conflict policy and idempotent operations.
**Cross-questions to expect:** "What happens to the user in a failover?" (RPO/RTO trade-offs); "Where does global uniqueness come from?" (region-prefixed IDs).
**Trap:** claiming strong consistency across regions at low latency; the speed of light prevents it.

## 7. Takeaways & Connections

- Ask "what breaks first?" at each tier and add only the component that fixes it.
- Reads: replicas, cache, CDN. Writes: shard, queue, batch. Organization: services. Latency and disaster: regions.
- Stateless app tier is the precondition for horizontal scaling.
- Start with a monolith and a managed database unless numbers say otherwise.

Related: [queueing and tail latency](../../03-scaling/05-queueing-and-tail-latency.md), [overload control](../../03-scaling/06-overload-control-and-timeouts.md), [capacity estimation](02-capacity-estimation.md), [trade-offs cheat sheet](01-trade-offs-cheat-sheet.md), [database selection](03-database-selection-tree.md), [scaling fundamentals](../../03-scaling/01-scaling-fundamentals.md), [database scaling](../../03-scaling/03-database-scaling.md), [architecture composition](../../02-building-blocks/05-composition/01-architecture-composition.md), [strangler fig](../../09-patterns/03-migration-and-pitfalls/01-strangler-fig.md). Practice: [Twitter news feed](../../05-hld-problems/02-medium/twitter-news-feed.md), [WhatsApp](../../05-hld-problems/02-medium/whatsapp.md).
