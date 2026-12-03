---
module: "System Design / Interview Templates"
topic: "HLD Interview Framework (45-60 min)"
subtopic: "Timeboxed phases: requirements, estimates, API, data model, architecture, deep dives, bottlenecks, failure and trade-offs"
prerequisites: ["../02-cheat-sheets/02-capacity-estimation.md"]
difficulty: "intermediate"
tags: ["system-design", "interview-templates", "hld", "framework", "interview"]
status: "unread"
---

# HLD Interview Framework (45-60 min)

```mermaid
flowchart LR
    A["Requirements (0-5)"] --> B["Estimates (5-10)"]
    B --> C["API (10-15)"]
    C --> D["Data model (15-20)"]
    D --> E["High-level design (20-28)"]
    E --> F["Deep dives (28-40)"]
    F --> G["Bottlenecks, failure, trade-offs (40-45)"]
```

## 1. The Problem & Intuition

The prompt is one vague line: "Design Twitter." The most common way to fail is not a wrong database choice. It is a wrong use of the clock. Candidates start drawing load balancers in minute two, discover in minute thirty that they never asked whether the system is read-heavy, and then spend the last ten minutes defending boxes they cannot justify. The opposite failure is just as common: twenty-five minutes of requirements and arithmetic, leaving no time for the one hard component the interviewer actually wanted to see.

Treat the interviewer as a client and the session as a consulting engagement. A builder asked for a "skyscraper" asks how many floors and what budget before buying nails. The interviewer is scoring four things: whether you ask questions that change the design, whether you can name the trade-off behind each choice, whether you know the standard patterns (load balancing, caching, replication, queues), and whether you can zoom into one hard problem and go three levels deep.

The framework below exists to turn that scoring rubric into a clock. Each phase produces one concrete artifact (a feature list, a pair of QPS numbers, an endpoint list, a schema, a diagram, a deep dive), and each artifact constrains the next. Numbers justify the architecture; the architecture exposes the bottlenecks; the bottlenecks pick the deep dive. If a phase does not feed the next one, you are doing it for show.

**Hard rule:** do not draw a single box before roughly minute 15 to 20. Requirements and numbers come first because they are what make a box defensible.

## 2. First-Principles Mechanics

### The timeline

The 45-minute version compresses the 60-minute version proportionally. In both, the deep dive gets the largest single block, because that is where seniority is visible.

| Phase | 45 min | 60 min | What you produce | Say out loud |
|---|---|---|---|---|
| 1. Functional requirements | 0-5 | 0-5 | 3-5 user-facing features, explicit out-of-scope list | "Let me scope to the core flows." |
| 2. Non-functional + estimates | 5-10 | 5-10 | Latency/availability targets, read and write QPS, storage | "These numbers drive the architecture." |
| 3. API contract | 10-15 | 10-15 | 4-6 endpoints with params and status codes | "Here is what clients call." |
| 4. Data model | 15-20 | 15-20 | Tables or collections, store choice, partition key | "The access pattern is X, so I would pick Y." |
| 5. High-level design | 20-28 | 20-28 | Boxes and arrows; one write and one read traced | "Let me walk one write and one read." |
| 6. Deep dives | 28-40 | 28-45 | The 1-2 hardest components in detail | "Which piece do you want me to go deep on?" |
| 7. Bottlenecks, scale, failure, trade-offs | 40-45 | 45-60 | 2-4 bottlenecks, failure scenarios, 2-3 explicit trade-offs | "At 10x, this breaks first." |

If the interviewer says to skip the math, skip it, but still state the one conclusion the math would have given you ("read-heavy, so a cache tier").

### Phase 1: requirements

Pick at most three to five core features and get agreement. For a URL shortener: create a short link, redirect, optional analytics; everything else is explicitly out. Ask which user journey matters most, whether this is an MVP or a full product, and the single most useful question in the whole interview: "Is this read-heavy or write-heavy?"

Then walk the non-functional checklist so no dimension is forgotten.

| Dimension | What to clarify |
|---|---|
| Scale | Users, data growth, peak versus average (commonly 3x) |
| Performance | Latency target (for example P99 under 200 ms), throughput, tail latency |
| Availability | Uptime target (99.9% versus 99.99%), multi-region, planned maintenance |
| Consistency | Strong versus eventual; read-after-write requirement |
| Durability | Can we lose data? RPO/RTO if relevant |
| Security | Auth, PII, compliance such as GDPR |
| Cost | A budget or an "optimize for cost" constraint |

Different data inside one product can have different answers: "we can never lose a tweet, but losing a like is acceptable" is a stronger requirement statement than "high durability."

### Phase 2: estimates

State assumptions, do the arithmetic on the whiteboard, round to one significant figure, then state the consequence. The number matters less than the conclusion you draw. Estimate traffic (DAU, read:write ratio, peak QPS), storage (record size times retention times replication), and optionally bandwidth. The full method, unit shortcuts, and latency tables live in the [capacity estimation cheat sheet](../02-cheat-sheets/02-capacity-estimation.md) and [numbers to know](../../08-reference/numbers-to-know.md). A typical rule of thumb: divide by about 100,000 (rather than 86,400) to turn per-day into per-second.

### Phase 3: API contract

Write 4 to 6 endpoints, using nouns in paths, a versioned prefix, an idempotency key on every unsafe write, and cursor pagination (not offset) on every list. Offset pagination makes the database count past every skipped row, so deep pages get linearly slower; a cursor jumps straight to an indexed position. For the deeper treatment of protocol choice, status codes, and idempotency, see the [API design template](03-api-design-template.md).

### Phase 4: data model

Show the schema, then justify the store by access pattern, and name the partition key and why it avoids hotspots. Interviewers probe the partition key more than the engine.

| Access pattern | Store |
|---|---|
| Transactions, joins, strong consistency | Postgres / MySQL |
| High write volume, known key, no joins | DynamoDB / Cassandra |
| Full-text or faceted search | Elasticsearch |
| Hot key-value, sessions, counters | Redis |
| Append-only event stream | Kafka |
| Blobs and media | S3 + CDN |

The selection logic is expanded in the [database selection tree](../02-cheat-sheets/03-database-selection-tree.md).

### Phase 5: high-level design

Start from the standard skeleton and delete what you do not need:

```text
Client -> CDN -> Load Balancer -> API Gateway -> Service(s) -> Cache -> DB
                                                   |
                                                   v
                                           Queue -> Workers -> Blob store
```

Add queues and workers only if there is background work, label read versus write paths if they differ, and add replicas or shards only after you have stated the number that requires them ("10K reads/s needs replicas"). Aim for 5 to 10 boxes. Then trace one write and one read end to end in a single sentence each, naming which steps are synchronous and which are asynchronous. Most candidates draw the diagram and stop; the trace is what separates strong from average.

Components worth recognizing: the CDN serves static assets near the user, the load balancer spreads traffic across stateless app servers, the cache (Redis) shields the database from hot reads, the database is the system of record, and the queue (Kafka) decouples slow side effects such as notifications. See [load balancers](../../02-building-blocks/01-networking/01-load-balancers.md) and the [caching layer](../../02-building-blocks/02-performance/01-caching-layer.md).

### Phase 6: deep dives

Ask which component the interviewer wants. If they defer, pick the one with the hardest constraint. Usual suspects:

- ID generation: Snowflake versus UUIDv7 versus a database sequence.
- Cache strategy: cache-aside, TTL, invalidation, stampede protection.
- Fan-out: write fan-out versus read fan-out and the celebrity problem. A normal user with 500 followers copies a tweet to 500 timelines; an account with 100 million followers cannot. Do not push it; keep celebrity tweets in a cache and merge them in at read time (hybrid fan-out).
- Consistency: where eventual is acceptable and where it is not.
- Idempotency and exactly-once: dedupe key plus the [outbox pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md).
- Rate limiting: token bucket at the gateway.
- Search and ranking: index pipeline and freshness lag.

Go three levels deep on one thing rather than one level on six, and say the trade-off aloud: "I used NoSQL here for write throughput; the cost is that ad hoc queries are hard."

### Phase 7: bottlenecks, scale, failure, trade-offs

Name two to four bottlenecks yourself, before the interviewer does, each with a one-line mitigation.

| Component | Risk | Mitigation |
|---|---|---|
| Single DB | Reads and writes saturate one node | Read replicas, then sharding with a stated shard key, then CQRS |
| Cache | Stampede on a hot miss, or cache outage | Cache-aside with TTL and jitter, request coalescing, DB fallback |
| App servers | CPU or memory spike | Stateless design, horizontal autoscale, rate limiting |
| Message queue | Consumer lag, deep backlog | More consumers, backpressure, dead-letter queue |
| External API | Latency or rate limits | Timeouts, [circuit breaker](../../02-building-blocks/02-performance/03-circuit-breaker.md), cache, queue |
| Hot keys | One shard takes the load | Local cache plus consistent hashing |

Then scaling: scale reads with replicas, cache, and CDN; scale writes with sharding, async writes through a queue, and batching. Horizontal is the default; vertical is fine early because it is simpler. Then failure: DB primary down means promote a replica; cache down means fall back to the DB and accept higher latency; app server down means the load balancer drops it with no session loss because the tier is stateless; queue backlog means scale consumers and alert on lag. Answer with graceful degradation ("if recommendations are down, show a default list"), never "it should be fine." Finish with monitoring (p99 latency, error rate, queue depth) and the one alert you would page on; see the [monitoring and SLO template](04-monitoring-slo-template.md).

Close with two or three explicit trade-offs: "I chose eventual consistency on the feed for write throughput; if the product needed read-your-writes I would pin the author to the primary for 30 seconds." Prefer a saga with idempotent steps over 2PC for cross-service work, and say why ([saga](../../09-patterns/01-data-consistency/03-saga-pattern.md), [2PC](../../09-patterns/01-data-consistency/02-two-phase-commit.md)).

### What to say when

| Situation | Response |
|---|---|
| Unclear scope | "Should we focus on the MVP or include analytics and custom aliases?" |
| Unclear scale | "What order of magnitude: 1K, 100K, or 1M DAU?" |
| After the diagram | "The main bottlenecks I see are ... I would address them by ..." |
| Choosing technology | "I would use X because ...; the trade-off is ..." |
| "What if X fails?" | "We would fail over / fall back / degrade; the impact would be ..." |
| Unfamiliar domain | "I have not built this exact system; let me reason from the access patterns." |
| Challenged | "That is fair. The alternative is X, which trades A for B. Given the requirement, I would switch." |
| Behind schedule | "I will keep the remaining components to one line each so we have time for the deep dive." |
| Out of time | "If we had more time, I would go deeper on ... and add ..." |

## 3. Worked Numerical / Trace Example

Apply every phase to a URL shortener, with the clock attached.

**Minutes 0-5, requirements.** Features: create short URL, redirect, optional click analytics (async). Out of scope: custom aliases, user accounts in v1. Targets: redirect P99 under 100 ms, 99.99% availability, redirects may be eventually consistent, creates must never hand out duplicates, URLs must never be lost once created.

**Minutes 5-10, estimates.** Assume 100M new URLs per month and 100:1 read:write.

```text
Writes/s      = 100M / (30 x 86,400 s) = 100M / 2.592M      ~ 38.6  ~ 40/s
Peak writes   = 3 x 40                                       ~ 120/s
Reads/s       = 40 x 100                                     = 4,000/s
Peak reads    = 3 x 4,000                                    = 12,000/s

URLs in 5 yrs = 100M x 12 x 5                                = 6B
Row size      ~ 500 B  ->  6B x 500 B                        = 3 TB
With 3x replication                                          = 9 TB
Code length   : 62^7 = 3.5 trillion > 6B, so 7 characters suffice

Reads/day     = 4,000 x 86,400                               ~ 345M
Cache 20% hot: 0.2 x 345M x 500 B                            ~ 35 GB  (one or two Redis nodes)
Egress at peak: 12,000 x 500 B                               = 6 MB/s ~ 48 Mbps
```

Consequence, stated aloud: 12K peak reads/s is too much for one primary comfortably and highly cacheable, so we need a cache tier plus read replicas; 120 writes/s is trivial, so write scaling is not the first problem; 3 TB is comfortable on a few shards, so sharding is about growth and availability rather than capacity today.

A second calibration from the 60-minute playbook: 100M DAU x 10 reads/day = 1B reads/day, which is 1B / 86,400 ~ 12K QPS average and about 40K peak. With writes at 1/100 of reads, that is 10M writes/day, about 120 write QPS; at 1 KB per row this is 10 GB/day, about 3.6 TB/year. "40K read QPS means a cache tier and read replicas, not a single primary" is the sentence that earns credit.

**Minutes 10-15, API.** `POST /v1/urls` with an idempotency key returns 201 with the code; `GET /{code}` returns 301 or 302; `GET /v1/urls?cursor=&limit=` lists a user's links (details in section 4).

**Minutes 15-20, data model.** Access pattern is a point lookup by `short_code` with no joins and billions of rows, so a key-value or sharded relational store fits. Partition key `short_code` (hashed), so every redirect touches one shard; sequential IDs would hot-spot the newest shard.

**Minutes 20-28, high-level design and trace.**

- Read: client -> LB -> stateless app -> Redis `url:{code}`; on miss, DB shard -> backfill cache (TTL 24 h, LRU eviction) -> 302.
- Write: client -> LB -> app -> generate unique code -> insert into DB primary (unique constraint on `short_code`) -> 201. Click events go to a queue and are processed asynchronously.

**Minutes 28-40, deep dive: code generation and the cache.** A counter-based approach with range allocation (each app server leases a block of 1M IDs, then base62-encodes locally) avoids collisions and a per-write coordination hop; the cost is non-contiguous IDs and a guessable sequence, mitigated by a bijective shuffle. For the cache: cache-aside, key `url:{short_code}`, TTL plus jitter, single-flight on miss so a viral link produces one DB read per TTL instead of thousands.

**Minutes 40-45, bottlenecks, failure, trade-offs.** Bottlenecks: (1) cache stampede on a viral link, mitigated by TTL, jitter, request coalescing; (2) DB as single point of failure, mitigated by replicas and automated failover; (3) write capacity if we outgrow one node, mitigated by hash sharding on `short_code`. Failure: cache down means serve from the DB at higher latency; DB primary down means promote a replica, and redirects keep working from replicas and cache. Trade-off: eventual consistency and aggressive caching for redirects, strong uniqueness for creates.

Close: "We designed a highly available shortener for 12K peak reads/s. We separated the read path from the write path to exploit the 100:1 ratio, cached hot codes in Redis for sub-millisecond lookups, and accepted eventual consistency on redirects so the service never goes down on a replica lag." The full problem is worked in [Design a URL Shortener](../../05-hld-problems/01-easy/url-shortener.md).

## 4. Minimal Code / Config / Execution Pattern

The artifacts to put on the whiteboard for the example above. API contract:

```text
POST /v1/urls
  Headers: Idempotency-Key: <uuid>
  Body:    {"long_url": "https://example.com/a/very/long/path", "ttl_days": 365}
  201 Created  {"short_code": "aZ3kQ9x", "short_url": "https://sho.rt/aZ3kQ9x"}
  409 Conflict (alias taken) | 429 Too Many Requests | 400 Bad Request

GET /{short_code}
  302 Found  Location: <long_url>      (301 if permanent redirect is acceptable)
  404 Not Found | 410 Gone (expired)

GET /v1/urls?cursor=<opaque>&limit=20
  200 OK  {"items": [...], "next_cursor": "..."}
```

Schema and indexes:

```sql
CREATE TABLE urls (
    short_code  VARCHAR(8)   PRIMARY KEY,          -- shard key: hash(short_code) % N
    long_url    TEXT         NOT NULL,
    user_id     BIGINT,
    created_at  TIMESTAMP    NOT NULL DEFAULT now(),
    expires_at  TIMESTAMP
);
CREATE INDEX idx_urls_user_created ON urls (user_id, created_at DESC);
```

Base62 encoding of an allocated ID, and the quick arithmetic check used above:

```python
ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

def base62(n: int) -> str:
    if n == 0:
        return ALPHABET[0]
    out = []
    while n:
        n, r = divmod(n, 62)
        out.append(ALPHABET[r])
    return "".join(reversed(out))

writes_per_s = 100_000_000 / (30 * 86_400)
peak_reads = writes_per_s * 100 * 3
assert 62 ** 7 > 6_000_000_000
```

Cache-aside read path, in pseudo-code:

```text
get(code):
    v = redis.GET("url:" + code)
    if v: return v
    v = single_flight(code, lambda: db.select_long_url(code))   # one DB call per key
    redis.SETEX("url:" + code, 86400 + random(0, 3600), v)       # TTL with jitter
    return v
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Boxes before requirements | Design does not match what interviewer wants; late rework | Skipped scoping and the read/write question | Spend 5 minutes on 3-5 features and ask "read-heavy or write-heavy?" |
| Estimate ignored | Numbers on the board, architecture unchanged | Treated math as ritual | After each number, state the design consequence |
| Technology without reason | "I would use Kafka" and nothing else | Pattern recall instead of access-pattern reasoning | Name the access pattern, the choice, and the cost |
| Diagram never traced | Boxes with no flow; interviewer asks "what happens on a write?" | Stopped at the picture | Narrate one write and one read end to end |
| Over-complicated first diagram | 15 boxes by minute 20, no time for depth | Adding replicas/shards before stating the need | Start with 5-7 boxes; add scale components with a number |
| Shallow breadth | Six topics, none defended | Fear of silence | Go three levels deep on one component |
| No failure discussion | Interviewer asks "what if the cache dies?" and you improvise | Only designed the happy path | Prepare 2-3 failure scenarios with degradation behavior |
| Clock mismanaged | 25 minutes on requirements, deep dive skipped | No timeboxes | Check the clock at each phase boundary; compress later phases to one line each |
| Monologue | Interviewer disengaged or steering you late | Never checked scope | Ask 2-3 questions, confirm scope, then offer choices for the deep dive |

**What breaks first in practice:** time. Almost no candidate fails on a missing component; they fail because phases 1 and 2 expanded to 25 minutes and the deep dive (where seniority shows) got five. The second most common break is the unjustified estimate: numbers that never change a decision signal rehearsal rather than reasoning. Protect the deep dive by naming a hard stop for each phase and, when behind, saying out loud that you will keep remaining components to one line each.

Scoring signals interviewers use:

| Green | Red |
|---|---|
| Estimated, then used the number | Estimated, then ignored it |
| Justified every DB choice | "I would use Kafka" with no reason |
| Traced a request end to end | Drew boxes, never connected them |
| Named the bottleneck unprompted | Waited for the interviewer to find it |
| Stated trade-offs both ways | Presented one design as obviously correct |
| Managed the clock | Spent 25 minutes on requirements |

## 6. Interview Angles

**[Easy] You get "Design Twitter" with no other detail. What do you do in the first five minutes?**
Do not draw. Ask for scope (post, follow, timeline; DMs, search, and ads out), who the users are, and whether the system is read-heavy or write-heavy. Then list non-functional targets: latency (timeline under 200 ms), availability (99.99%), scale (DAU), consistency (feed can be eventual; posts must never be lost). Confirm the list, because it becomes your checklist for the wrap-up.
**Cross-questions to expect:** "Which requirement is the most expensive?" "What would you cut for an MVP?"
**Trap:** Spending ten minutes here. Five minutes, three to five features, then move.

**[Medium] Why do you estimate before designing, and how do you present it?**
Scale selects the architecture: whether a single DB suffices, whether a cache tier is mandatory, whether writes need sharding. State assumptions, round aggressively (86,400 s is about 10^5), compute read and write QPS with a 3x peak, compute storage with replication, and end each calculation with a design consequence ("12K peak reads/s means cache and replicas; 120 writes/s means write sharding is not the first problem").
**Cross-questions to expect:** "Why 3x peak?" "How would storage change if rows were 10 KB?" "What if the interviewer says skip math?"
**Trap:** Computing precisely and then not using the result. Another: forgetting replication (3x) and retention in storage.

**[Hard] Your design is done at minute 28. The interviewer says "pick the hardest part." How do you choose and run the deep dive?**
Pick the component with the hardest constraint that your own estimates exposed (for a feed: fan-out and the celebrity problem; for a shortener: unique ID generation and cache stampede). Go three levels deep: mechanism (hybrid fan-out, range-leased counters), failure mode (stampede, hot shard, replica lag), quantified trade-off (extra read-time merge cost versus write amplification of 100M copies), and the rejected alternative with its trigger. Then volunteer one weakness of your own design before the interviewer does.
**Cross-questions to expect:** "What if the celebrity threshold changes?" "How do you detect a hot key?" "What breaks at 10x?"
**Trap:** Surveying six topics shallowly, or defending a single design as the only correct one. See [staff signal convention](05-staff-signal-convention.md).

**[Medium] How do you use the last five minutes?**
Summarize with numbers and name two or three explicit trade-offs ("eventual consistency on the feed for write throughput; if read-your-writes were needed I would pin the author to the primary for 30 seconds"). Name the one alert you would page on and the biggest risk you would revisit with more time.
**Cross-questions to expect:** "What would you do differently with a month?" "Which decision is hardest to reverse?"
**Trap:** Ending with a recap of components instead of decisions.

## 7. Takeaways & Connections

- The clock is the design problem: five minutes each for scope, estimates, API, and data model; the largest block goes to the deep dive.
- Every artifact feeds the next: numbers justify boxes, boxes expose bottlenecks, bottlenecks pick the deep dive.
- Trace one write and one read; justify every store by access pattern and name the partition key.
- Name bottlenecks and failure behavior unprompted, and close with explicit "we choose X because Y" trade-offs.
- Capacity method: [capacity estimation](../02-cheat-sheets/02-capacity-estimation.md); latency and throughput numbers: [numbers to know](../../08-reference/numbers-to-know.md).
- Companion frameworks: [LLD framework](02-lld-template.md), [API design template](03-api-design-template.md), [monitoring and SLO template](04-monitoring-slo-template.md), [staff signal convention](05-staff-signal-convention.md).
- Trade-off and architecture aids: [trade-offs cheat sheet](../02-cheat-sheets/01-trade-offs-cheat-sheet.md), [architecture by scale](../02-cheat-sheets/04-architecture-by-scale.md), [45-minute walkthrough](../04-practice-and-prep/06-45-minute-walkthrough.md), [anti-patterns](../03-pitfalls-and-recovery/01-interview-anti-patterns.md).
- Practice problems: [URL shortener](../../05-hld-problems/01-easy/url-shortener.md), [rate limiter](../../05-hld-problems/01-easy/rate-limiter.md), [key-value store](../../05-hld-problems/01-easy/key-value-store.md), [leaderboard](../../05-hld-problems/01-easy/leaderboard.md), [pastebin](../../05-hld-problems/01-easy/pastebin.md), [unique ID generator](../../05-hld-problems/01-easy/unique-id-generator.md).
