---
module: "System Design / HLD Problems"
topic: "Design Twitter / News Feed"
subtopic: "Hybrid fan-out timelines, Snowflake IDs, tweet storage, trending topics"
prerequisites: ["../../02-building-blocks/02-performance/01-caching-layer.md", "../../02-building-blocks/03-data-partitioning/01-sharding.md"]
difficulty: "intermediate"
tags: ["hld", "twitter", "news-feed", "fan-out", "timeline", "redis", "snowflake", "trending"]
status: "unread"
---

# Design Twitter / News Feed

```mermaid
flowchart LR
    U["Client"] --> GW["API Gateway"]
    GW --> TW["Tweet Service"]
    GW --> TL["Timeline Service"]
    TW --> DB["Tweet Store (Cassandra / sharded SQL)"]
    TW -->|"tweet-created"| K["Kafka"]
    K --> FO["Fan-out Worker"]
    K --> ES["Elasticsearch Indexer"]
    K --> TR["Trending (Flink)"]
    FO -->|"ZADD tweet_id"| R["Redis Timelines"]
    TL --> R
    TL -->|"merge celebrity tweets"| DB
```

**Asked at:** Twitter, Meta, LinkedIn, Google. Difficulty: Medium.

## 1. The Problem & Intuition

The caching and sharding lessons gave us the primitives (a fast sorted-set cache and a partitioned store); this problem is about deciding what to precompute with them. Users post short tweets (280 chars plus media), follow other accounts, and read a home timeline of tweets from those they follow. The hard part is that reads outnumber writes about 100:1 while a single write (a celebrity tweet) can need to reach 100M readers.

### Requirements

**Functional:** post tweet (text, media, polls); home timeline ranked by recency or engagement; directed follow graph; retweet, like, reply; full-text search; real-time trends.

**Non-functional**
- Scale: 300M MAU, 500M tweets/day, 50B timeline reads/day.
- Latency: timeline under 200 ms P99.
- Availability: 99.99%; timelines load even when some services are degraded.
- Consistency: timelines are eventually consistent (a tweet may take seconds to appear).
- A 100M-follower tweet must not take a half hour to propagate.

### Why the naive design breaks

The obvious query is `SELECT tweets WHERE user_id IN (my follows) ORDER BY created_at DESC LIMIT 20`. A user following 1,000 accounts triggers a scatter-gather over many shards, and at 580K timeline reads/s that is untenable. Flip it: precompute each user's timeline on write. Now reads are one cache fetch, but a 100M-follower tweet becomes 100M cache writes. Neither pure strategy survives at both extremes, which is the core of this question.

## 2. First-Principles Mechanics

### Push versus pull, and the hybrid

- **Fan-out on write (push):** the worker `ZADD`s the tweet ID into every follower's Redis timeline. Reads are O(1); write cost is O(followers).
- **Fan-out on read (pull):** the timeline is assembled on demand from followees' recent tweets. Writes are cheap; read cost is O(follows).
- **Hybrid:** push for normal accounts, pull for celebrities (threshold on the order of 100K followers, tunable), merge at read time. Pick, per account, the direction whose cost is smaller.

The merge needs its own index. At follow time, if the followee is a celebrity, add them to a small Redis set `celebrity_follows:{user_id}`. On read, the timeline service fetches the precomputed sorted set, then does N direct fetches (capped around the top 10 celebrities) from the tweet store, and merges. Without that set it would scan all follows to find the celebrities, making reads O(follows) again.

**Where to put the threshold.** The break-even is per account: push costs `followers` writes per tweet, pull adds one extra tweet-store fetch for every read by every follower. A normal account with 200 followers tweeting 3 times a day causes 600 timeline writes/day, which is nothing. An account with 5M followers tweeting 20 times a day causes 100M writes/day. For a 100M-follower account the single burst is what hurts: 100M writes at the fleet-wide 1.16M/s rate take about 86 s while every other user's fan-out queues behind it. Pulling that account instead costs each of its followers one cached fetch per timeline load, and the celebrity's latest 20 tweets sit in one hot, replicated cache entry. So the threshold should be set on `followers x tweets_per_day` (write amplification), not on followers alone; accounts above it flip to pull, and accounts that cross it later are migrated lazily (stop fanning out new tweets, keep old pushed IDs until they age out).

A cheap trick for the active-user problem: only fan out to followers who have been active recently; inactive users rebuild their timeline on next login.

### Timeline storage

Redis sorted set `timeline:{user_id}` with member = tweet_id, score = timestamp (or the Snowflake ID itself). `ZREVRANGE timeline:u 0 19` returns the 20 newest. Cap length (about 800) and TTL (for example 7 days); older history falls back to the tweet store. Hot timelines live in Redis, colder ones in a durable store. See [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md).

### Tweet IDs and storage

Snowflake IDs (see the [ID generation lab](../../labs/09_id_generation.py)) are 64-bit: 41-bit timestamp, 10-bit machine ID, 12-bit sequence (4,096 IDs per millisecond per machine). They are roughly time-sorted, need no coordination, and double as identity, sort key, and pagination cursor, so there is no secondary index on `created_at`. Cost: dependence on clock sanity and a 41-bit timestamp that lasts about 69 years.

Shard tweets by `user_id` so profile reads hit one partition. The consequence is that a home timeline would require scatter-gather across shards, which is exactly why timelines are precomputed. Cassandra fits this append-only shape: partition key `user_id`, clustering key `tweet_id DESC`. See [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md).

### Trending

Trending is about velocity, not volume (the counting side, including Count-Min Sketch and Space-Saving for exact-enough top-K over a stream, is worked through in [Top-K Heavy Hitters](top-k-heavy-hitters.md)). A tag moving 100 to 10,000 in 5 minutes outranks one sitting at 5,000. Kafka feeds a Flink job that counts hashtags in 5-minute sliding windows (sliding, because tumbling windows split a spike across a boundary), per region, with unique-author counting and log-scaling to resist bot bursts. Top-50 per region is cached in Redis and refreshed each minute. Search is a separate Elasticsearch index fed from Kafka (searchable in under 10 s).

| Strategy | Read cost | Write cost | Breaks when |
|---|---|---|---|
| Push | O(1) | O(followers) | Celebrity tweets (100M writes) |
| Pull | O(follows) | O(1) | Users following thousands |
| Hybrid | O(1) + N celeb fetches | O(followers) for non-celebs | Celebrity threshold misjudged |

## 3. Worked Numerical / Trace Example

**Throughput**
- Writes: 500M / 86,400 = about 5,800 tweets/s; at about 300 B each that is about 1.7 MB/s.
- Reads: 50B / 86,400 = about 580,000 timeline reads/s. Ratio 580K / 5.8K = 100:1.

**Fan-out load**
- Average 200 followers: 5,800 x 200 = about 1.16M timeline writes/s.
- A 100M-follower tweet at that rate: 100M / 1.16M = about 86 s to complete if it had the entire fleet to itself, and it competes with everyone else's fan-out. That is the case for pull on celebrities.

**Timeline cache**
- All MAU: 300M x 800 entries x 8 B = about 1.9 TB. Active users only (150M): 150M x 800 x 8 B = 960 GB. Caveat: a Redis ZSET entry costs well over 8 B (member plus score plus overhead, often 40-60 B), so real RAM is several times larger; this is why you shrink the list (for example 200-800 IDs), keep only active users hot, and tier older data to a durable store. At an assumed \$7/GB, 960 GB is about \$6.7K/month per replica set at raw size, so the raw-size estimate is the lower bound.

**Storage**
- Text: 500M x 365 x 300 B = about 55 TB/year.
- Media: 30% of tweets with 100 KB images: 500M x 0.3 x 100 KB = 15 TB/day, about 5.5 PB/year, kept in S3 behind a CDN, with only URLs in the tweet row.

**Trace: reader follows 2 celebrities and 500 normal accounts.**
1. `ZREVRANGE timeline:u 0 199` returns 200 IDs from push-delivered tweets.
2. `SMEMBERS celebrity_follows:u` returns {c1, c2}; fetch each one's latest 20 tweets from the tweet store (cache hits for hot celebrities).
3. Merge by Snowflake ID descending, take the top 20, batch-hydrate tweet bodies (Redis tweet cache, TTL 1 h), return `next_cursor` = the last tweet_id.

## 4. Minimal Code / Config / Execution Pattern

### API

```http
POST /api/v1/tweets            { "text": "Hello", "media_ids": [], "reply_to": null }
  201 { "tweet_id": "t123", "created_at": "..." }
GET  /api/v1/timeline?cursor=<tweet_id>&count=20
  200 { "tweets": [...], "next_cursor": "..." }
POST /api/v1/tweets/{id}/likes       201 { "like_count": 501 }
POST /api/v1/tweets/{id}/retweets    201 { "retweet_count": 42 }
GET  /api/v1/search?q=systemdesign&filter=latest
```

### Schema (Cassandra CQL and follow table)

```sql
CREATE TABLE tweets_by_user (
  user_id    bigint,
  tweet_id   bigint,
  text       text,
  media_urls list<text>,
  PRIMARY KEY ((user_id), tweet_id)
) WITH CLUSTERING ORDER BY (tweet_id DESC);

CREATE TABLE follows (
  follower_id bigint NOT NULL,
  followee_id bigint NOT NULL,
  created_at  timestamp,
  PRIMARY KEY (follower_id, followee_id)
);
CREATE INDEX idx_followers ON follows (followee_id);
```

### Fan-out worker and read merge

```python
CELEB_THRESHOLD = 100_000
TIMELINE_CAP = 800

def on_tweet_created(redis, followers_of, tweet):
    if tweet["author_followers"] >= CELEB_THRESHOLD:
        return  # pulled at read time
    pipe = redis.pipeline()
    for f in followers_of(tweet["author_id"]):
        key = "timeline:" + str(f)
        pipe.zadd(key, {tweet["id"]: tweet["id"]})
        pipe.zremrangebyrank(key, 0, -TIMELINE_CAP - 1)
    pipe.execute()

def read_timeline(redis, fetch_recent, user_id, cursor=None, count=20):
    key = "timeline:" + str(user_id)
    hi = "(" + str(cursor) if cursor else "+inf"
    ids = [int(i) for i in redis.zrevrangebyscore(key, hi, "-inf", start=0, num=count)]
    for celeb in redis.smembers("celebrity_follows:" + str(user_id)):
        ids.extend(fetch_recent(celeb, limit=20, before=cursor))
    return sorted(set(ids), reverse=True)[:count]
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Celebrity fan-out storm | Fan-out queue lag, delayed tweets | Push for 100M followers | Hybrid threshold; pull for celebrities |
| Hot key on celebrity tweet | One Redis shard saturated | Everyone reads the same tweet | Replicate hot tweets, local in-process cache |
| Timeline cache loss | Empty timelines, DB spike | Redis failover or eviction | Rebuild lazily from follows plus tweet store; rate-limit rebuilds |
| Unfollow/delete lag | Deleted or unfollowed tweets still shown | Pushed IDs persist in timelines | Filter on hydration (tombstones, follow check) |
| Skipped threshold | Mid-size accounts cause lag | Threshold too high | Tune with follower and tweet-rate product, not followers alone |
| Trending gamed | Bot-driven hashtags trend | Raw counts | Unique authors, log-scaling, velocity with spam filter |
| Clock skew | Out-of-order Snowflake IDs | Machine clock drift | NTP discipline, refuse to issue IDs on backwards clock |

**What breaks first in practice:** the fan-out queue during a viral event, not the read path. Reads are cache hits; writes amplify by follower count, and a burst of mid-sized accounts can lag worse than one huge celebrity. Monitor fan-out lag as the first-class SLI. Also account for the read-your-own-write case: show a user's own tweet immediately by merging it client-side or at read.

## 6. Interview Angles

**[Easy] Why not compute the timeline from scratch on each page load?**
It requires fetching recent tweets from every followee and merging them: scatter-gather across shards on every one of 580K reads/s. Precomputing moves cost to write time, where traffic is 100x lower.
**Cross-questions to expect:** What do you store in the timeline (IDs, not bodies)? What about cold users?
**Trap:** Storing full tweet bodies in each timeline, multiplying storage and making edits and deletes impossible.

**[Medium] Explain the hybrid fan-out and where you set the threshold.**
Push for accounts under roughly 100K followers, pull for celebrities, merging at read via `celebrity_follows:{user}` which keeps the read O(celebrities followed). The threshold is where write amplification (followers per tweet) overtakes the extra read work; tune it from fan-out lag and cache load, not a fixed number.
**Cross-questions to expect:** Why a per-user celebrity set? What if a user follows 500 celebrities (cap and sample)? Does ranking happen before or after merge?
**Trap:** Naming a threshold without justifying it.

**[Hard] A 100M-follower account tweets. Walk through the next 60 seconds.**
The tweet is written to the store and a Kafka event published; the fan-out worker sees the celebrity flag and skips. The tweet is searchable via the ES indexer within seconds. Followers open the app, and the timeline service merges the celebrity's latest tweets at read time, served from a hot replicated cache so the tweet store sees one miss, not 100M. Notifications to opted-in followers go through a separate rate-limited pipeline (see [Notification Service](notification-service.md)).
**Cross-questions to expect:** Hot-key mitigation? How is the celebrity cache invalidated on delete? What about a mid-size account just under the threshold?
**Trap:** Saying "fan out to 100M in the background" and ignoring the 86 s-plus cost and read-time staleness.

**[Hard] How do you design real-time trending with geographic segmentation?**
Stream tweets through Kafka to Flink, extract hashtags, count per region in 5-minute sliding windows, rank by velocity relative to baseline with unique-author dampening, cache top-N per region. Choose rate versus total first; the rest follows.
**Cross-questions to expect:** Tumbling vs sliding? Approximate counting (Count-Min Sketch)? Abuse resistance?
**Trap:** Ranking by raw count.

## 7. Takeaways & Connections

- Choose fan-out direction per account by which cost explodes: push for many small, pull for few huge.
- The read-side merge needs its own maintained index (`celebrity_follows`).
- Snowflake IDs give identity, ordering, and cursor in one column, with no coordinator.
- Timelines hold IDs only; hydrate and filter deletions at read.
- Trending is a rate problem; windowing, Flink, and regional counts all follow from that.

Related: [Top-K Heavy Hitters](top-k-heavy-hitters.md), [News Feed Ranking (ML)](../04-ml-systems/03-news-feed-ranking.md) for the ranked rather than chronological variant, [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [Redis Internals](../../04-advanced-topics/03-internals/04-redis-internals.md), [Global Distribution](../../03-scaling/04-global-distribution.md), [Instagram](instagram.md), [Chat System](../03-hard/chat-system.md), [Search System](../03-hard/search-system.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
