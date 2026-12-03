---
module: "System Design / Interview Templates"
topic: "Mock Interview Problem Set"
subtopic: "Five timed practice problems with constraints, solution outlines, and links to full HLD write-ups"
prerequisites: ["01-prep-toolkit.md"]
difficulty: "intermediate"
tags: ["mock-interview", "practice-problems", "url-shortener", "rate-limiter", "ticketmaster"]
status: "unread"
---

# Mock Interview Practice

```mermaid
flowchart LR
    P["Pick problem"] --> T["Start 45-min timer"]
    T --> S["Design aloud"]
    S --> R["Reveal outline"]
    R --> G["Grade with rubric"]
```

## 1. The Problem & Intuition

Reading about system design is like reading about riding a bike. Skill appears only under a clock, speaking aloud. A problem like "design Twitter" is also too vague; real prompts carry constraints ("100 million users, feed in 200 ms") that determine the design. These five problems each have explicit constraints and one decisive idea. Set a 45-minute timer and do not look at the outlines until it rings.

## 2. First-Principles Mechanics

Each problem is chosen to force one core mechanism, which is also what an interviewer is listening for.

| Problem | Constraint that drives design | Decisive mechanism | Full write-up |
|---|---|---|---|
| URL shortener | 100M new URLs/day, 10B redirects/day, 7 chars, under 10 ms | Unique ID to Base62, KV store, cache | [url-shortener](../../05-hld-problems/01-easy/url-shortener.md) |
| Twitter news feed | 300M users, 100M-follower celebrities, under 200 ms | Hybrid push/pull fan-out | [twitter-news-feed](../../05-hld-problems/02-medium/twitter-news-feed.md) |
| Rate limiter | 1,000 req/min per user across 100 gateways | Central Redis, sliding window | [rate-limiter](../../05-hld-problems/01-easy/rate-limiter.md) |
| Ticketmaster | 1M buyers, 50,000 seats, no double booking | Pessimistic row locking | [ticketmaster-seat-booking](../../05-hld-problems/03-hard/ticketmaster-seat-booking.md) |
| YouTube processing | 500 hours uploaded per minute, 3 resolutions, no buffering on seek | Async transcode pipeline, chunked segments | [youtube](../../05-hld-problems/02-medium/youtube.md) |

### Outlines

**1. URL shortener.** Do not use a random hash; collisions follow. Generate a unique ID (Snowflake-style) and convert to Base62. A key-value store such as DynamoDB fits since the only query is short URL to long URL; no joins. 10 billion clicks is too much for the database alone, so put Redis in front for the most popular URLs (top 10%).

**2. Twitter news feed.** If a celebrity tweets, pushing to 100 million follower timelines would crash the system. Use a pull model for celebrities: a regular user's feed merges their precomputed timeline with a real-time pull of celebrity tweets they follow.

**3. Rate limiter.** Limits must be shared across 100 gateways, so local memory is wrong; use a central Redis, which every gateway asks "how many requests has this user made in the last 60 seconds?" Use a sliding window; a fixed window lets users send 1,000 at 12:00:59 and 1,000 more at 12:01:01.

**4. Ticketmaster.** Use pessimistic locking in SQL (`SELECT ... FOR UPDATE`). When user A selects seat 1 the row is locked; user B a millisecond later must wait. If A buys, B gets an error; if A's card fails, the lock releases and B can try.

**5. YouTube processing.** Do not make the user wait: store raw video in object storage (S3), enqueue a message in Kafka, and let background workers transcode to 1080p, 720p, 360p. Serve video in 5-second chunks so seeking to the middle requests, say, chunk 100 rather than a 5 GB file.

## 3. Worked Numerical / Trace Example

Capacity for problem 1.

1. Writes: 100M/day / 86,400 s = **1,157 writes/s** average; at 5x peak, about 5,800/s.
2. Reads: 10B/day / 86,400 = **115,741 reads/s** average (100:1 read to write). At 5x peak, about 580,000/s.
3. Key space: 62^7 = 3,521,614,606,208 (about 3.5 trillion). At 100M/day = 36.5B/year, the space lasts about 96 years.
4. Storage: assume 500 bytes per record (URL plus metadata): 100M x 500 B = 50 GB/day, about 18.25 TB/year, 91 TB over 5 years.
5. Cache: if the hot set is 10% of one day's new URLs, 10M x 500 B = 5 GB, which fits in one Redis node. With a 90% hit rate, DB reads fall from 115,741/s to about 11,600/s.

For problem 4: 1,000,000 buyers / 50,000 seats = 20 contenders per seat, which is why contention handling, not throughput, is the design.

## 4. Minimal Code / Config / Execution Pattern

Sliding-window rate limiter in Redis (Lua, atomic):

```lua
-- KEYS[1]=user key, ARGV[1]=now_ms, ARGV[2]=window_ms, ARGV[3]=limit, ARGV[4]=unique member
redis.call('ZREMRANGEBYSCORE', KEYS[1], 0, ARGV[1] - ARGV[2])
local count = redis.call('ZCARD', KEYS[1])
if count < tonumber(ARGV[3]) then
  redis.call('ZADD', KEYS[1], ARGV[1], ARGV[4])
  redis.call('PEXPIRE', KEYS[1], ARGV[2])
  return 1
end
return 0
```

Seat reservation (SQL):

```sql
BEGIN;
SELECT status FROM seats WHERE event_id = 42 AND seat_no = 1 FOR UPDATE;
-- if status = 'available':
UPDATE seats SET status = 'held', held_by = 1001, held_until = now() + interval '5 minutes'
 WHERE event_id = 42 AND seat_no = 1;
COMMIT;
```

Base62 encoding:

```python
ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

def to_base62(n: int) -> str:
    if n == 0:
        return ALPHABET[0]
    out = []
    while n:
        n, r = divmod(n, 62)
        out.append(ALPHABET[r])
    return "".join(reversed(out))
```

Opening line: "Could we clarify the constraints? Are we optimizing for a read-heavy system like a feed or a write-heavy one like an IoT dashboard?"

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Random hash for short URLs | Collisions, retry loops | No unique ID source | Snowflake ID plus Base62 |
| Pushing celebrity tweets | Fan-out storm, write amplification | Uniform push model | Pull (or hybrid) for high-follower accounts |
| Fixed-window limiter | Burst of 2x limit at the boundary | Window edges | Sliding window log or counter |
| Rate-limiter Redis down | All requests blocked or unmetered | No failure policy | Decide fail-open vs fail-closed explicitly |
| Held seats never released | Seats stuck unsold | No lock expiry | Hold TTL and release job |
| User waits during transcode | Timeouts on upload | Synchronous processing | Queue plus background workers |

What breaks first in practice: the hot spot the constraints hint at (celebrity, boundary burst, seat 1 on sale day), not the average path.

## 6. Interview Angles

**[Easy] Why not a random hash for short URLs?**
Collisions require checks and retries; a unique ID encoded in Base62 is collision-free by construction.
**Cross-questions to expect:** How do you generate IDs across servers? Why not a counter in SQL?
**Trap:** Ignoring that sequential IDs are guessable; mention scrambling if needed.

**[Medium] How does the feed avoid the celebrity fan-out problem?**
Hybrid fan-out: push to normal followers, pull celebrity posts at read time and merge.
**Cross-questions to expect:** Where is the follower-count threshold? How do you merge and rank?
**Trap:** Pure push or pure pull as the whole answer.

**[Hard] 1M users, 50,000 seats, two users click seat 1 simultaneously. Walk the locking.**
Row lock on seat 1 via `FOR UPDATE`; the loser blocks briefly or fails fast with `NOWAIT`; a hold with expiry covers payment; sharding by event keeps lock contention local. For the waiting-room and queueing layer, see the full write-up linked above.
**Cross-questions to expect:** Optimistic versus pessimistic? What if the DB node dies mid-lock?
**Trap:** Locking the whole event row instead of per-seat rows.

## 7. Takeaways & Connections

- Exactly five problems; each isolates one mechanism: ID generation, hybrid fan-out, shared-state limiting, pessimistic locking, async media pipeline.
- Do the capacity math first; it showed 100:1 reads and a 96-year key space.
- Grade yourself with the [Prep Toolkit](./01-prep-toolkit.md) rubric and pace with the [45-minute walkthrough](./06-45-minute-walkthrough.md).
- Full designs: [HLD problems index](../../05-hld-problems/README.md); worked dialogues: [Worked Examples](./04-worked-examples.md); method: [capacity estimation](../02-cheat-sheets/02-capacity-estimation.md).
