---
module: "System Design / HLD Problems"
topic: "Design Instagram"
subtopic: "Hybrid feed fan-out, presigned media upload pipeline, follow graph projections"
prerequisites: ["twitter-news-feed.md", "../../02-building-blocks/01-networking/05-cdn.md"]
difficulty: "intermediate"
tags: ["hld", "instagram", "feed", "media-storage", "cdn", "follow-graph", "fan-out"]
status: "unread"
---

# Design Instagram

```mermaid
flowchart LR
    C["Client"] -->|"1. request upload URL"| PS["Post Service"]
    C -->|"2. PUT media (presigned)"| S3["Object Storage (S3)"]
    S3 -->|"3. raw-media-uploaded"| K["Kafka"]
    K --> MW["Media Workers (resize, transcode)"]
    MW --> S3
    MW -->|"4. URLs, status=ready"| PG["Post Metadata (PostgreSQL)"]
    K --> FO["Fan-out Workers"]
    FO --> R["Redis Feeds (ZSET per user)"]
    C --> FS["Feed Service"]
    FS --> R
    S3 --> CDN["CDN"]
    CDN --> C
```

**Asked at:** Meta, Snap, Pinterest, TikTok. Difficulty: Medium.

## 1. The Problem & Intuition

Instagram is a Twitter-style feed with heavy media. Two problems dominate: moving and serving enormous bytes (photos up to 20 MB, videos up to 60 s) without routing them through app servers, and building feeds when some accounts have hundreds of millions of followers. The feed fan-out mechanics are the same as in [Twitter News Feed](twitter-news-feed.md); this lesson focuses on the differences: the media path and the follow graph.

### Requirements

**Functional:** upload photos and videos; follow and unfollow (directed); feed of followed accounts; like and comment; explore page; Stories (24-hour expiry).

**Non-functional**
- Scale: 500M DAU, 100M posts/day, 10B feed views/day.
- Latency: feed under 200 ms P99; upload under 2 s to acknowledge.
- Availability: 99.99%; feed reads survive partial DB failure.
- Consistency: eventual for feeds and counters.
- Storage: about 1 MB average compressed media per post.

### Why the naive design breaks

Uploading media through the API servers makes them a bandwidth bottleneck (100M uploads/day) and ties request latency to transcoding. Serving media from the origin would need roughly 11.6 GB/s of egress. Building each feed with a join of `follow` and `posts` at read time costs thousands of queries per user for a 1,000-follow account. Pure push breaks on celebrities. Each piece of the design below removes one of these.

## 2. First-Principles Mechanics

### Feed generation: hybrid fan-out

The 1M threshold here is higher than the 100K used in the Twitter lesson because Instagram posts far less often than Twitter accounts tweet (one to a few posts per day), so write amplification per follower is lower; the rule is the same, `followers x posts_per_day`. Push for ordinary accounts (fan-out workers `ZADD` post IDs into follower feeds), pull for celebrities (over about 1M followers here), merged at read time. The crossover exists because write amplification (O(followers)) overtakes read amplification (O(follows)). Redis structure: `feed:{user_id}` sorted set, score = timestamp, member = post_id, `ZREVRANGE feed:u 0 19` for the first page. Full discussion and the `celebrity_follows` index are in [Twitter News Feed](twitter-news-feed.md).

### Media pipeline: keep bytes off the app tier

1. Client calls `POST /posts/upload-url`; server returns a presigned S3 URL.
2. Client uploads directly to S3. App servers only see metadata.
3. S3 emits an event to Kafka (`raw-media-uploaded`).
4. A worker resizes photos (1080p, 720p, 400p) or transcodes video to HLS ladders (1080p, 720p, 480p, H.264) and writes to S3 `processed/`.
5. The worker updates the post row with URLs and flips `status` from `processing` to `ready`; only then does the post enter feeds.

Upload latency is thus decoupled from transcoding. Reads go through a CDN with S3 as origin. Media is immutable, so TTLs can be very long and cache hit rate above 95% is realistic. Lifecycle rules (S3 Intelligent-Tiering or Glacier after about 90 days) cut cost for the long tail. See [CDN](../../02-building-blocks/01-networking/05-cdn.md) and [Storage Fundamentals](../../01-foundations/02-hardware-and-networking/01-storage-fundamentals.md).

### Follow graph: one relation, several projections

"Follow" is queried three ways, and no single store serves all:
- Source of truth: `follow(follower_id, followee_id)` in PostgreSQL, indexed in both directions ("who do I follow", "who follows me").
- Hot lists: Redis SET `following:{user_id}` (TTL 1 h, invalidated on change) for fan-out workers.
- Counters: `follower_count:{user_id}` in Redis, reconciled periodically with the DB.
- Friends-of-friends and recommendations: a graph database (Neo4j, Neptune) as a read-only projection.
- Mutual-follow checks (DM eligibility): two indexed `EXISTS` lookups, optionally fronted by a [Bloom filter](../../02-building-blocks/02-performance/04-bloom-filter.md).

Keep one writable source; derive read-optimized copies per query shape.

### Engagement

Like and comment counts live in Redis counters with asynchronous persistence; like and comment records go to Cassandra (write-heavy, append-friendly). Counts may lag.

| Concern | Choice | Reason | Cost |
|---|---|---|---|
| Upload | Presigned direct-to-S3 | No app-tier bandwidth | Extra round trip, async processing |
| Delivery | CDN, immutable media | >95% hits, low P99 | Invalidation needs new URLs |
| Feed | Hybrid fan-out | Both extremes survive | Two read paths |
| Graph | Postgres plus projections | Right store per query | Sync lag in projections |
| Counters | Redis, reconcile | Fast writes | Drift, needs repair |

## 3. Worked Numerical / Trace Example

**Traffic**
- Writes: 100M / 86,400 = about 1,150 posts/s.
- Reads: 10B / 86,400 = about 115,700 feed loads/s. Ratio about 100:1.

**Fan-out**
- Average 200 followers: 1,150 x 200 = 230,000 feed writes/s.
- Feed cache: 500M users x 20 items x 8 B = 80 GB of raw IDs (real Redis overhead is several times larger, so budget perhaps 3-5x and keep only active users hot).
- A 100M-follower celebrity post: 100M / 230,000 = about 435 s, about 7 minutes of dedicated fan-out capacity. This is why they use pull.

**Media storage**
- Ingest: 100M x 1 MB = 100 TB/day, so 100 TB / 86,400 = about 1.16 GB/s inbound.
- Renditions multiply stored bytes (for example three photo sizes) and 3x durability replication is typically internal to the object store; plan for the per-day figure to be the final stored size including renditions, and treat anything beyond it as an explicit assumption.
- Seven-year retention: 100 TB x 365 x 7 = about 255,500 TB = about 255 PB.
- Cost shape: with 90 days hot (100 TB x 90 = 9 PB) at \$23/TB-month is about \$207K/month; the remaining 246 PB cold at \$4/TB-month is about \$984K/month. Total at year 7 is about \$1.2M/month, a handful of dollars per user-year at this scale (prices illustrative).

**Egress**
- Average 10 views per upload: 100 TB x 10 = 1 PB/day, 1 PB / 86,400 = about 11.6 GB/s (about 93 Gbps) aggregate.
- With a 95% CDN hit rate, origin serves 5%: 11.6 x 0.05 = about 580 MB/s.

**Trace: upload.** Client gets URL (50 ms), PUTs 1 MB to S3 (about 200-800 ms, directly), receives `201 {status: processing}`. Worker finishes in a few seconds, row set to `ready`, a `post-ready` event triggers fan-out to follower feeds; followers' next feed refresh includes it.

## 4. Minimal Code / Config / Execution Pattern

### API

```http
POST /api/v1/posts/upload-url    { "content_type": "image/jpeg", "size": 1048576 }
  200 { "upload_url": "https://s3...?X-Amz-Signature=...", "media_id": "m1" }
POST /api/v1/posts               { "media_id": "m1", "caption": "...", "tags": [] }
  201 { "post_id": "p123", "status": "processing" }
GET  /api/v1/feed?cursor=<post_id>&limit=20
  200 { "posts": [{ "post_id": "...", "user": {...}, "media_url": "...", "like_count": 4200 }], "next_cursor": "..." }
POST /api/v1/posts/{post_id}/likes      201 { "like_count": 4201 }
POST /api/v1/users/{user_id}/follow     { "followee_id": "u789" }   201
```

### Schema

```sql
CREATE TABLE posts (
  post_id     BIGINT PRIMARY KEY,           -- Snowflake-style, time-ordered
  user_id     BIGINT NOT NULL,
  caption     TEXT,
  media_urls  JSONB,
  status      TEXT NOT NULL DEFAULT 'processing',
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_posts_user ON posts (user_id, post_id DESC);

CREATE TABLE follow (
  follower_id BIGINT NOT NULL,
  followee_id BIGINT NOT NULL,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (follower_id, followee_id)
);
CREATE INDEX idx_follow_followee ON follow (followee_id, follower_id);

-- Mutual follow check
SELECT EXISTS (SELECT 1 FROM follow WHERE follower_id = :a AND followee_id = :b)
   AND EXISTS (SELECT 1 FROM follow WHERE follower_id = :b AND followee_id = :a);
```

### Feed read and ready-hook

```python
CELEB_FOLLOWERS = 1_000_000

def on_post_ready(redis, followers_of, post):
    if post["author_followers"] >= CELEB_FOLLOWERS:
        return
    pipe = redis.pipeline()
    for f in followers_of(post["author_id"]):
        pipe.zadd("feed:" + str(f), {post["id"]: post["ts"]})
        pipe.zremrangebyrank("feed:" + str(f), 0, -1001)
    pipe.execute()

def read_feed(redis, celeb_posts, user_id, limit=20):
    ids = redis.zrevrange("feed:" + str(user_id), 0, limit - 1, withscores=True)
    merged = list(ids)
    for celeb in redis.smembers("celebrity_follows:" + str(user_id)):
        merged.extend(celeb_posts(celeb, limit))
    merged.sort(key=lambda p: p[1], reverse=True)
    return [pid for pid, _ in merged[:limit]]
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Celebrity fan-out lag | Post appears minutes late | Push for huge accounts | Hybrid: pull for celebrities |
| Stuck "processing" posts | Posts never appear | Worker crash, poison media | Retries plus DLQ, status timeout, user-visible retry |
| Orphan uploads | S3 objects with no post | Client abandons after upload | Lifecycle rule on unclaimed prefix |
| CDN origin stampede | Origin bandwidth spikes | Cold viral post | Request coalescing, origin shield, pre-warm |
| Counter drift | Like counts wrong | Lost Redis increments | Periodic reconcile from Cassandra |
| Stale follow cache | Feed shows unfollowed user | TTL window | Invalidate on change; filter on read |
| Redis feed loss | Empty feeds | Failover or eviction | Rebuild lazily via pull fallback |

**What breaks first in practice:** the media pipeline's backlog (video transcoding is CPU-expensive and bursty), not the feed. Size workers on video minutes, autoscale from queue depth, and make "ready" an explicit state so the feed never references unprocessed media. After that, the celebrity fan-out tail.

## 6. Interview Angles

**[Easy] Why use a presigned S3 URL for uploads?**
It lets the client upload directly to object storage, so the 100M uploads/day of media bandwidth never touches app servers; they handle only metadata. It also lets processing run asynchronously.
**Cross-questions to expect:** How is the URL scoped and expired? How do you validate content type and size?
**Trap:** Proxying uploads through the API tier "for security" and creating a bandwidth bottleneck.

**[Medium] Explain hybrid fan-out and how it applies to Instagram.**
Push to followers' Redis feeds for accounts under about 1M followers, skip fan-out for celebrities and merge their recent posts at read time via a per-user celebrity-follow set. It balances O(followers) writes against O(follows) reads.
**Cross-questions to expect:** How do you pick the threshold? What about inactive followers? How do ranked (non-chronological) feeds change this?
**Trap:** Presenting push versus pull as a single global choice.

**[Hard] A celebrity with 500M followers posts. What happens in the next 60 seconds?**
Post is created and the media pipeline completes first, then the `ready` event arrives. Fan-out skips the celebrity. Followers loading feeds fetch the post via the celebrity merge path from a heavily replicated cache; CDN serves the media. Push notifications go through the rate-limited [Notification Service](notification-service.md) path. Naive push would need 500M / 230K = about 36 minutes of full fan-out capacity.
**Cross-questions to expect:** Hot key mitigation? Cache stampede on first read? Ranking?
**Trap:** Forgetting that media availability gates visibility.

**[Hard] Design Stories (24-hour expiry, view tracking).**
Store stories with TTL (a Cassandra TTL or Redis expiry plus object lifecycle) and keep a per-user "active stories" index. Show a tray via read-time pull of followees' active stories (small sets, so pull is cheap). Track views as an append-only stream, deduplicated per viewer.
**Cross-questions to expect:** How do you make expiry exact? Privacy controls? Storage cleanup?
**Trap:** Fan-out on write for stories, which wastes work on content that vanishes in 24 hours.

## 7. Takeaways & Connections

- Keep media bytes off app servers on both write (presigned upload) and read (CDN).
- A post becomes visible only after processing finishes; model that as an explicit state.
- Choose feed fan-out per account by which cost explodes.
- One authoritative follow table, with projections per query shape.
- Estimate with real numbers: 7-minute fan-out for 100M followers and 11.6 GB/s of egress drive the architecture.

Related: [News Feed Ranking (ML)](../04-ml-systems/03-news-feed-ranking.md) for ranked feeds and the Explore page, [CDN](../../02-building-blocks/01-networking/05-cdn.md), [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [Storage Fundamentals](../../01-foundations/02-hardware-and-networking/01-storage-fundamentals.md), [Twitter News Feed](twitter-news-feed.md), [YouTube](youtube.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
