---
module: "System Design / HLD Problems"
topic: "Real-Time Gaming Leaderboard"
subtopic: "Sharded sorted sets, score-histogram ranks, friends scope, tournament lifecycle and idempotent score ingestion"
prerequisites: ["../01-easy/leaderboard.md", "../../04-advanced-topics/03-internals/04-redis-internals.md"]
difficulty: "advanced"
tags: ["leaderboard", "redis", "sorted-set", "gaming", "real-time", "sharding", "hld"]
status: "unread"
---

# Design a Real-Time Gaming Leaderboard

```mermaid
flowchart LR
    G["Game Servers"] -->|"match result"| K["Kafka (score-updates)"]
    K --> A["Score Aggregator (idempotent)"]
    A -->|"ZADD GT / ZINCRBY"| R["Redis Shards (ZSET per scope)"]
    A --> P["PostgreSQL (source of truth)"]
    C["Clients"] -->|"rank / top / friends"| S["Leaderboard API"]
    S --> R
    S --> H["Rank Histogram Cache (1s refresh)"]
    R --> F["Flink: top-20 snapshots"]
    F -->|"Pub/Sub"| W["WebSocket Gateway"]
    W --> C
```

The single-sorted-set fundamentals (ZADD, ZREVRANK, windows, percentile) are in [Leaderboard (easy)](../01-easy/leaderboard.md); this lesson assumes them and focuses on what changes at real-time scale: 100K writes/s, 1M rank reads/s, many scopes, and tournaments with money attached.

## 1. The Problem & Intuition

| | [Leaderboard (easy)](../01-easy/leaderboard.md) | This lesson |
|---|---|---|
| Write rate | Thousands per second, one Redis primary | 100K/s, writes sharded across primaries |
| Read pattern | Top-N and own rank | 1M rank reads/s, neighbors, friends scope |
| Rank accuracy | Exact everywhere | Exact at the top, histogram elsewhere |
| Ordering | Score only | Total order with deterministic tie-break |
| Money | None | Tournament prizes from an immutable snapshot |

Design a leaderboard for a competitive game with millions of concurrent players. Players earn points in matches; the system shows global, regional, friends-only, and per-tournament rankings, a player's exact rank, and the neighbors just above and below.

**Requirements.** 2M concurrent players; 100K score updates/s; 1M rank queries/s; update under 10 ms, rank under 20 ms, top-100 under 50 ms; rank accurate within 1 s of a score change; 99.99% availability; deterministic tie-breaking (equal scores ranked by earlier achievement time).

**Why the naive design breaks.**

- SQL `ORDER BY score DESC LIMIT 50 OFFSET n` costs O(offset): deep pages count past every skipped row. A rank query is `SELECT COUNT(*) WHERE score > x`, an index range count, and an index updated 100K times a second creates heavy write contention.
- The easy-version answer, one Redis sorted set, runs into physical limits: one Redis thread handles roughly 100K-200K ZSET commands/s unpipelined, so 100K writes plus 1M reads cannot share one primary, and one hot key cannot be spread over a cluster by hashing the key.
- Ties without a total order make pages non-deterministic: players flicker between pages on refresh.
- Friends scope cannot be precomputed per player without multiplying every write by friend count.
- A tournament start is a thundering herd of writes, and prize payout cannot depend on a cache TTL.

## 2. First-Principles Mechanics

### Core structure and tie-breaking

A Redis ZSET is a skip list plus hash map: `ZINCRBY` O(log N), `ZREVRANK` O(log N), `ZREVRANGE` O(log N + K). To make ordering total, pack score and inverse time into one float64: `packed = raw_score * 2^32 + (2^32 - 1 - ts_seconds)`. A float64 has a 53-bit mantissa, so raw_score must stay under 2^21 (about 2.1M) for exactness; larger scores need a lexicographic secondary key or a coarser time unit. Higher raw score wins; for equal scores the earlier timestamp yields a larger packed value.

### Making one hot ZSET scale

A global board cannot be sharded by leaderboard_id, because it is one board. Two real options:

| Strategy | Write path | Exact rank query | Weakness |
|---|---|---|---|
| Hash-shard players across N ZSETs | one shard per update | scatter-gather `ZCOUNT(shard, (score, +inf)` on all N, sum + 1 | N calls per rank, top-K needs N-way merge |
| Score-range shards (bucket by score band) | one shard, but moves shard when crossing a band (ZREM + ZADD, not atomic) | `Σ ZCARD(higher bands) + ZREVRANK(own band)`, cached band sizes | hot top band, cross-shard move races |
| Single primary + read replicas | all writes on one node | `ZREVRANK` on any replica | write ceiling about 100K/s, replication lag |

At 100K writes/s, the practical answer is hash-sharding the writes across about 4-8 shards with replicas for reads, then relieving the read path with the next idea.

### Precision is only needed at the top

Nobody can tell rank 1,204,331 from 1,204,350. Keep an exact ZSET for the top 10K-100K, and for everyone else serve rank from a **score histogram** refreshed every second: bucket the score axis, keep counts per bucket, and rank = (players in higher buckets) + interpolation within the bucket. Exact rank at the top, approximate rank beyond, constant-time and cacheable for the 1M-QPS read path. Players who are about to enter the top zone get an exact lookup.

### Scopes

- **Global / regional / tournament**: one ZSET (sharded as above) per scope key like `lb:{game}:{scope}:{id}`.
- **Friends**: a fan-out-on-write vs fan-out-on-read decision. Materializing a per-player friend ZSET multiplies every update by friend count: 100K x 200 = 20M writes/s, absurd for a rarely-opened tab. So default to read fan-out: pipeline 200 `ZSCORE` calls (one round trip, about 5 ms), sort in the app, cache for 30 s. Precompute only for accounts with very high in-degree.

### Ingestion and idempotency

Game servers emit results to Kafka keyed by player_id. The aggregator applies them to Redis and PostgreSQL (source of truth for history and payouts). `ZINCRBY` double-counts on a retry; use a per-(match, player) dedupe key (`SET match:{id}:{pid} NX EX 86400`) or, when scores are monotone, `ZADD ... GT` which is naturally idempotent. Pipelining 1,000 commands per round trip collapses 100K individual commands into 100 round trips per second.

### Time-windowed boards

Daily, weekly and seasonal boards are separate keys (`lb:{game}:daily:2026-12-12`), written together in the same pipeline and expired by TTL, so no reset job has to walk 2M members. An all-time board is rebuilt from PostgreSQL rather than from the windowed keys, and a rolling "last 7 days" board is either a `ZUNIONSTORE` over seven daily keys refreshed every minute (cost grows with members, so only for the top zone) or a sum computed in the stream job.

### Tournaments

Lifecycle: create ZSET at registration; accept updates between start and end; at close, snapshot final rankings to PostgreSQL (authoritative for prizes), then TTL the Redis key (e.g. 7 days). Live viewers get top-20 pushes: a Flink job reads the Kafka stream, every 5 s runs `ZREVRANGE ... 0 19` and publishes to a pub/sub channel, and the WebSocket gateway fans out (see [WebSockets and SSE](../../02-building-blocks/01-networking/06-websockets-sse.md)).

## 3. Worked Numerical / Trace Example

**Write load.** 100K updates/s x 60 bytes (player_id, delta, match_id, ts) = 6 MB/s into Kafka, trivial. Each ZSET update is O(log N): log2(2M) = about 21 skip-list steps.

**Single node check.** At about 150K commands/s capacity, 100K writes alone use 67% of one primary, leaving no room for reads. Shard writes across 4 primaries: 25K writes/s each, 17% utilization, plenty of headroom for burst and replication.

**Read load.** 1M rank queries/s. A replica serves about 100K `ZREVRANK`/s, so exact rank for everyone needs 1M / 100K = 10 replicas, and with 4 shards a scatter-gather rank multiplies the cost 4x to 4M ZCOUNT/s = 40 replicas. With the histogram, only top-zone and own-rank refreshes touch Redis; assume 5% of 1M = 50K exact lookups/s over 4 shards (200K sub-lookups/s) = about 2-3 replicas, and the other 950K/s are served from an in-memory histogram or 1-s API cache at microsecond cost.

**Memory.** 2M active players per global scope x about 100 B per ZSET entry = 200 MB; 20 scopes = 4 GB; fits on a few nodes. Regional boards are subsets of the global population, so total entries across region scopes are about equal to the global count, not 200x.

**Tie-break trace.** Player A: 12,450 points at ts 1,000. Player B: 12,450 at ts 1,010. packed(A) = 12450 x 2^32 + (2^32 - 1 - 1000), packed(B) = 12450 x 2^32 + (2^32 - 1 - 1010). packed(A) is larger by 10, so A ranks above B, deterministically, on every page.

**Tournament start flood.** 500K entrants submit within the first minute: at 500K / 60 = about 8.3K/s average, far under the 100K/s design, so the herd mostly hits the first seconds; Kafka absorbs it and the aggregator drains at pipeline speed (1,000 per batch; 25K/s per shard = 25 batches/s).

**Friends request.** 200 `ZSCORE` in one pipeline: one RTT (about 0.5-1 ms in-DC) plus 200 x O(1) hash lookups, so about 5 ms with serialization; sort 200 items in microseconds.

## 4. Minimal Code / Config / Execution Pattern

```http
POST /api/v1/leaderboards/{lb_id}/scores        {"player_id":"p123","match_id":"m77","score_delta":450}
GET  /api/v1/leaderboards/{lb_id}/top?limit=100
GET  /api/v1/leaderboards/{lb_id}/players/{pid}/rank?neighbors=5
GET  /api/v1/leaderboards/{lb_id}/players/{pid}/friends
```

```sql
CREATE TABLE score_events (
  match_id   TEXT NOT NULL,
  player_id  BIGINT NOT NULL,
  lb_id      TEXT NOT NULL,
  delta      INT NOT NULL,
  ts         TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (match_id, player_id, lb_id)   -- idempotency key
);
CREATE TABLE final_rankings (
  tournament_id TEXT NOT NULL,
  player_id     BIGINT NOT NULL,
  final_rank    INT NOT NULL,
  final_score   BIGINT NOT NULL,
  PRIMARY KEY (tournament_id, player_id)
);
CREATE INDEX idx_final_rank ON final_rankings (tournament_id, final_rank);
```

```python
import zlib

SHARDS = 4
TS_MASK = (1 << 32) - 1

def pack(score: int, ts: int) -> float:
    assert score < (1 << 21), "float64 exactness limit"
    return float(score * (1 << 32) + (TS_MASK - ts))

def shard_of(player_id: str) -> int:
    return zlib.crc32(player_id.encode()) % SHARDS

def apply_update(redis_shards, lb, player_id, match_id, new_score, ts):
    r = redis_shards[shard_of(player_id)]
    if not r.set(f"dedupe:{match_id}:{player_id}", 1, nx=True, ex=86400):
        return False  # replayed event
    r.zadd(f"lb:{lb}", {player_id: pack(new_score, ts)}, gt=True)
    return True

def exact_rank(redis_shards, lb, packed_score):
    higher = sum(r.zcount(f"lb:{lb}", f"({packed_score}", "+inf") for r in redis_shards)
    return higher + 1

def histogram_rank(bucket_counts, bucket_width, score):
    """Approximate rank: players in strictly higher buckets, plus a half-bucket interpolation."""
    b = score // bucket_width
    higher = sum(c for i, c in bucket_counts.items() if i > b)
    within = bucket_counts.get(b, 0)
    frac_above = 1.0 - ((score % bucket_width) / bucket_width)
    return higher + int(within * frac_above) + 1

def friends_board(r, lb, friend_ids):
    pipe = r.pipeline()
    for fid in friend_ids:
        pipe.zscore(f"lb:{lb}", fid)
    scores = pipe.execute()
    ranked = sorted(((s, f) for s, f in zip(scores, friend_ids) if s is not None), reverse=True)
    return [(i + 1, f, s) for i, (s, f) in enumerate(ranked)]
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Double-counted score | Player jumps after retry | `ZINCRBY` replayed after consumer retry | Dedupe key on (match, player) or idempotent `ZADD GT` with absolute scores |
| Hot shard | One node CPU-bound at tournament start | Skewed hash or single hot board | More hash shards, pipeline batching, coalesce writes in 1-s windows |
| Wrong ranks across shards | Rank off by hundreds | Scatter-gather summed over shards at different replication lag | Read from primaries for top zone, accept bounded staleness elsewhere |
| Replica lag | Player does not see own new rank | Async replication | Read-your-writes: return rank from the write response, route own query to primary briefly |
| Redis node loss | Board empty or stale | Primary died, no persistence | Replica promotion, rebuild from Kafka replay and PostgreSQL |
| Non-deterministic pages | Duplicate/missing rows between pages | Tie without total order | Packed score with inverse timestamp |
| Prize dispute | Payout differs from displayed board | Prizes computed from expired cache | Snapshot to PostgreSQL at close; payouts read the snapshot only |
| Cheater tops the board | Impossible score jump, wrong player at rank 1 | Client-reported scores trusted | Server-authoritative match results, per-match score caps, quarantine queue for outliers before they reach the ZSET |
| Float precision loss | Different players share a packed score | Packed value beyond 2^53 | Bound raw score, or use secondary key / lexicographic ZSET |

**What breaks first in practice.** The read path, not writes. A million rank queries per second is dominated by clients polling their own rank; cache it per player for 1 s and push top-20 updates over WebSocket instead of letting clients poll. Next is the tournament-start spike and the temptation to compute prizes from the hot store. Treat Redis as a disposable serving tier that can be rebuilt from the log.

## 6. Interview Angles

**[Easy] Why a Redis sorted set rather than SQL ORDER BY?**
Skip-list ZSET gives O(log N) rank and O(log N + K) range at any depth; SQL OFFSET is O(offset) and an index that is updated 100K times per second suffers write contention. The ZSET lives in RAM; SQL stays as durable history.
**Cross-questions to expect:** Complexity of ZREVRANK? What if memory exceeds one node?
**Trap:** Saying Redis is "just faster"; the point is the asymptotic difference for deep ranks.

**[Medium] How do you break ties deterministically?**
Encode score and inverse achievement time into one float64: score x 2^32 + (2^32 - 1 - ts). Higher score wins, earlier time wins ties, and the order is total so pagination is stable. Mind the 2^53 exactness limit.
**Cross-questions to expect:** What if scores exceed 2^21? Can two players still tie?
**Trap:** Using `score * 1e10 + timestamp` that ranks later achievers higher or overflows precision.

**[Hard] 1M rank queries/s and 100K writes/s on one global board. Walk through sharding and rank correctness.**
Hash-shard writes across about 4 primaries with replicas; exact rank is the sum of `ZCOUNT` above the packed score over every shard plus one. That costs N calls per query, so keep an exact ZSET for the top 10K-100K and serve everyone else from a per-second score histogram with in-bucket interpolation; cache per-player rank for 1 s. Clients near the top zone get exact lookups.
**Cross-questions to expect:** Score-range sharding trade-offs (cross-shard moves)? How stale is the histogram acceptable? How do you recover a lost shard?
**Trap:** Sharding by leaderboard_id for a single global board, which does not split anything.

**[Hard] Design the friends leaderboard and the tournament payout flow.**
Friends: read fan-out with pipelined ZSCORE, 30-s cache, precompute only for high-degree accounts. Payout: ingest via Kafka with idempotent keys, snapshot rankings to PostgreSQL at close, pay from the snapshot, and let the Redis key expire later.
**Cross-questions to expect:** Late-arriving match results after close? Disqualification and re-ranking? Anti-cheat score validation?
**Trap:** Paying out from Redis or incrementing scores without idempotency.

## 7. Takeaways & Connections

- A ZSET gives O(log N) exact ranks, but one key cannot be spread over a cluster; shard writes by player hash, scale reads with replicas, and relieve them with a score histogram beyond the top zone.
- Total ordering (packed score + inverse time) is what makes pagination and tournaments fair.
- Friends scope is fan-out-on-read; precompute only for high in-degree players.
- Idempotent ingestion plus a durable snapshot makes Redis a rebuildable cache, not the record of truth.

Related: [Leaderboard (easy)](../01-easy/leaderboard.md) · [Redis internals](../../04-advanced-topics/03-internals/04-redis-internals.md) · [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md) · [Consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md) · [Caching layer](../../02-building-blocks/02-performance/01-caching-layer.md) · [WebSockets and SSE](../../02-building-blocks/01-networking/06-websockets-sse.md) · [Metrics monitoring system](metrics-monitoring-system.md) · [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md) · [Capacity estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md)
