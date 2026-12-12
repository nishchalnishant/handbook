---
module: "System Design / HLD Problems"
topic: "Real-Time Leaderboard"
subtopic: "Redis sorted sets (skip list), tie-breaking, windowed boards, top-N caching, percentile and nearby queries"
prerequisites: ["../../02-building-blocks/02-performance/01-caching-layer.md"]
difficulty: "beginner"
tags: ["hld", "leaderboard", "redis-sorted-set", "ranking", "real-time", "skip-list"]
status: "unread"
---

# Design a Leaderboard

```mermaid
flowchart LR
    G["Game Server"] -->|"POST /scores"| A["App Server"]
    A -->|"ZADD / ZINCRBY"| R["Redis Sorted Set (leaderboard:season)"]
    A -->|"publish score event"| K["Kafka"]
    K --> D["PostgreSQL (history, audit)"]
    K --> W["Window Consumers (weekly, regional)"]
    W --> R2["Other Redis Sorted Sets"]
    U["Reader"] -->|"GET top 100"| C["Cached top-100 string (TTL 1s)"]
    C -->|"miss"| R
    U -->|"GET my rank"| R
```

## 1. The Problem & Intuition

A leaderboard is a read-heavy cache problem (see [caching layer](../../02-building-blocks/02-performance/01-caching-layer.md)) where the cached object must also answer order queries, which is why a plain key-value cache is not enough. Asked at Amazon, Riot Games, Robinhood and Stripe. Players have scores that change continuously; the system shows the global top-N, each player's own rank, and the players around them.

**Functional requirements:** update a score (absolute set or incremental delta); top 100 globally; a player's rank and score; 5 players above and below a given player; percentile (for example top 5%).

**Non-functional requirements**

- Scale: 10M players, 1,000 score updates/s, 50,000 leaderboard reads/s.
- Latency: update under 5 ms, top-N under 10 ms P99.
- Freshness: reflected within 1 second.
- Availability: 99.99%, viewable even during DB maintenance.

**Why the naive design breaks.** In SQL, `SELECT ... ORDER BY score DESC LIMIT 100` is fine, but "what is my rank" is `SELECT COUNT(*) WHERE score > mine`, an index range count that grows with player count and runs under 1,000 writes/s hammering the same index. At 50K reads/s the database melts. We need one structure that supports ordered insert, rank lookup and range read, all in O(log N), kept in memory.

## 2. First-Principles Mechanics

### The Redis sorted set

A sorted set is a **skip list** (ordered by score, O(log N + K) range reads) plus a **hash map** (member to score, O(1) `ZSCORE`). Operations used:

| Command | Purpose | Cost |
|---|---|---|
| `ZADD key score member` | Set or update score | O(log N) |
| `ZINCRBY key delta member` | Atomic increment, no race | O(log N) |
| `ZREVRANK key member` | 0-indexed rank, highest score = 0 | O(log N) |
| `ZREVRANGE key start stop WITHSCORES` | Top-N or neighbors | O(log N + K) |
| `ZSCORE key member` | Player's score | O(1) |
| `ZCARD key` | Total players | O(1) |

Redis persistence matters here: with AOF `everysec` a crash loses up to about one second of writes, and with RDB snapshots alone it can lose minutes, so Kafka replay from the last checkpoint is the recovery path either way. Redis is the source of truth for live ranking; PostgreSQL gets every score event asynchronously via Kafka for history, season resets and dispute resolution, off the hot path.

### Tie-breaking

Equal scores sort lexicographically by member, which is arbitrary for games where the earlier achiever should win. Fold the tiebreak into the score: `score = integer_score + (1 - ts / MAX_TS)`. Higher integer wins; among ties the earlier timestamp has the larger fraction. Keep the fractional part within double precision (53 bits), for example use seconds relative to season start, and keep the integer part bounded. The alternative, a second sorted set of timestamps consulted on ties, costs an extra query.

### Multiple and windowed leaderboards

One sorted set per board, with the namespace encoding the dimension:

```text
leaderboard:global:alltime
leaderboard:season:2026-q2
leaderboard:weekly:2026-w26
leaderboard:region:na:weekly:2026-w26
leaderboard:mode:ranked:season:2026-q2
```

A score event goes to Kafka and a consumer group fans it out to every relevant board, so adding "regional weekly" is a new key, not new write-path code. Resets are a property of the key: `EXPIREAT leaderboard:weekly:2026-w26 <next_monday_unix>` deletes the board automatically with no cron job and no half-deleted state. Dump finished seasons to S3 before expiry; keep only active boards in memory. `ZUNIONSTORE` merges windows when needed.

### Read split: shared vs per-user

The top-100 is read 50K times/s but changes rarely, so cache the materialized list as a plain string with a 1 s TTL: at most 1 s of staleness (invisible on a leaderboard) turns 50K range queries into 50K O(1) GETs. "My rank" and "nearby" are per-user and must hit the sorted set live. Apply staleness only where it is free.

## 3. Worked Numerical / Trace Example

```text
Players:          10M
Memory per entry: ~8 B score + ~36 B player_id + overhead ~ 50 B
Sorted set:       10M * 50 B            = ~500 MB (a 16 GB instance holds ~30x that)
Writes:           1,000 updates/s       -> trivial for one Redis (>100K ops/s capable)
Reads:            50K/s; top-100 cached -> ~50K string GETs/s (single node ~100K ops/s)
  rank/nearby:    assume 20% of reads   = 10K/s * 2 commands = 20K sorted-set ops/s
Replicas:         1 primary + 2 replicas, reads spread -> ~7K ops/s per node
Score history:    1,000/s * 100 B       = 100 KB/s = ~8.6 GB/day = ~3.1 TB/yr in PostgreSQL
Percentile:       rank 1,541 (0-index) of 10M -> 100 * (1 - 1541/10,000,000) = 99.98
```

Trace for `POST /scores {p123, 4500}`: `ZADD leaderboard:season:2026-q2 4500 p123` (O(log 10M), about 23 levels); `ZREVRANK` returns 1541 so new rank is 1542 (1-indexed); the event is published to Kafka; consumers update the weekly and regional boards and write history to PostgreSQL.

## 4. Minimal Code / Config / Execution Pattern

```http
POST /api/v1/scores   {"player_id":"p123","score":4500,"season_id":"s2026"}
  -> 200 {"new_rank":1542,"previous_rank":1891,"score":4500}
GET  /api/v1/leaderboard?season_id=s2026&limit=100
  -> 200 {"leaderboard":[{"rank":1,"player_id":"p001","username":"xXSniper","score":99999}],"total_players":10000000}
GET  /api/v1/players/{player_id}/rank?season_id=s2026
  -> 200 {"rank":1542,"score":4500,"percentile":98.5,"nearby":[...]}
```

```python
import json
import time


def key(season_id):
    return f"leaderboard:{season_id}"


def update_score(redis, season_id, player_id, score, ts, season_start, max_span=10**8):
    # fold earlier-wins tiebreak into the score's fractional part
    frac = 1 - (ts - season_start) / max_span
    redis.zadd(key(season_id), {player_id: score + frac})


def get_rank(redis, season_id, player_id):
    r = redis.zrevrank(key(season_id), player_id)  # 0-indexed
    return None if r is None else r + 1


def get_percentile(redis, season_id, player_id):
    rank = redis.zrevrank(key(season_id), player_id)
    if rank is None:
        return None
    total = redis.zcard(key(season_id))
    return round(100 * (1 - rank / total), 1)


def get_nearby(redis, season_id, player_id, span=5):
    rank = redis.zrevrank(key(season_id), player_id)
    if rank is None:
        return []
    start = max(0, rank - span)
    return redis.zrevrange(key(season_id), start, rank + span, withscores=True)


def get_top100(redis, season_id):
    cached = redis.get(f"top100:{season_id}")
    if cached:
        return json.loads(cached)
    top = redis.zrevrange(key(season_id), 0, 99, withscores=True)
    redis.set(f"top100:{season_id}", json.dumps(top), ex=1)  # 1 s TTL
    return top
```

Rate-limit updates to about 1/s per `player_id` with a token bucket (see [rate limiter](rate-limiter.md)); buffer extras and apply the highest score.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Redis primary loss | Leaderboard empty or stale | In-memory only | Replicas plus AOF/RDB; rebuild from PostgreSQL/Kafka replay |
| Top-100 stampede | Redis CPU spikes each second | Cache expiry with many readers | Single-flight refresh, jittered TTL |
| Arbitrary tie order | Disputes over equal scores | Lexicographic member order | Fractional-timestamp tiebreak |
| Out-of-order events | Rank flickers, older score overwrites newer | Late match results applied last | Version/sequence per player, `ZADD GT` (valid only when the board keeps each player's best score) or a Lua conditional update |
| Hot key / single instance limit | Latency rises as boards grow | One huge sorted set on one node | Shard by game_id; for 1B players, bucket by score range |
| Score spam | One player floods updates | No throttle | Per-player token bucket |
| Memory growth | Eviction or OOM | Old boards never expire | `EXPIREAT`, archive to S3 |

**What breaks first in practice:** the top-100 read path and durability. Reads are cheap to cache, but if Redis is the live source of truth, a failover that loses recent writes needs a Kafka replay to reconcile, and out-of-order or duplicate events silently corrupt ranks unless updates are idempotent.

## 6. Interview Angles

**[Easy] What structure backs a Redis sorted set and what are its complexities?**
A skip list plus a hash map: insert, update and rank are O(log N), range is O(log N + K), `ZSCORE` is O(1). Rank comes from `ZREVRANK`.
**Cross-questions to expect:** How do you reset weekly boards? (`EXPIREAT` on a dated key.) Why not SQL?
**Trap:** Computing rank with `COUNT(*) WHERE score > x` in a database.

**[Medium] How do you handle ties and multiple concurrent leaderboards?**
Encode the earlier-wins tiebreak into a fractional score so ordering stays a single-key operation, being mindful of double precision. For multiple boards, use one sorted set per dimension and fan out each Kafka event through a consumer group, expiring windowed keys.
**Cross-questions to expect:** What is the memory footprint at 10M players? (About 500 MB.) How do you page results?
**Trap:** Using a second query for tiebreaks on every read.

**[Hard] Design for 1 billion players, or a friends-only leaderboard, with out-of-order events.**
One sorted set at 1B x 50 B is about 50 GB; shard by score range (top buckets small and exact, lower buckets approximate) and compute rank as the count of higher buckets plus in-bucket `ZREVRANK`. Friends-only boards are small: fetch each friend's score (`ZSCORE`/pipeline) and sort in the app, or keep per-user friend sets. For out-of-order events, carry a per-player sequence number and apply conditionally (Lua or `ZADD GT`), with Kafka replay for recovery.
**Cross-questions to expect:** How do you keep a durable 5 ms write? (Redis first, async Kafka and DB.) How do you compute global rank across shards?
**Trap:** Hash-sharding players across nodes, which breaks global rank and top-N because ordering is no longer in one structure.

## 7. Takeaways & Connections

- A sorted set gives O(log N) update, rank and range in one in-memory structure; SQL cannot match it for live rank.
- Fold tiebreaks into the score; let key expiry handle window resets.
- Cache the shared top-100 for a second; serve per-user rank and nearby live.
- Redis is the live ranking store; PostgreSQL via Kafka is durable history for replay.

Related: [Redis internals](../../04-advanced-topics/03-internals/04-redis-internals.md), [Overload control](../../03-scaling/06-overload-control-and-timeouts.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Caching layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md), [Real-time gaming leaderboard (hard)](../03-hard/realtime-gaming-leaderboard.md), [Autocomplete](autocomplete.md). Frameworks: [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs cheat sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
