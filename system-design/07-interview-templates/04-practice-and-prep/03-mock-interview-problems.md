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

The [prep toolkit](./01-prep-toolkit.md) tells you how to study; this file is the part where you stop reading. Design skill shows up only under a clock, out loud, because the failure you are training against (freezing, drifting into breadth, forgetting to do the arithmetic) does not occur while you read a finished design. A bare prompt like "design Twitter" is also too vague to practise on. Real prompts carry constraints ("300 million users, feed in 200 ms") and those constraints pick the design. Each of the five problems below has explicit constraints and one decisive mechanism, so you can check afterwards whether you found it. Set a 45-minute timer, speak aloud, and do not open the outlines until it rings.

## 2. First-Principles Mechanics

Each problem is chosen to force one core mechanism, which is also what an interviewer is listening for.

| Problem | Constraint that drives design | Decisive mechanism | Full write-up |
|---|---|---|---|
| URL shortener | 100M new URLs/day, 10B redirects/day, 7 chars, under 10 ms | Unique ID to Base62, KV store, cache | [url-shortener](../../05-hld-problems/01-easy/url-shortener.md) |
| Twitter news feed | 300M users, 100M-follower celebrities, under 200 ms | Hybrid push/pull fan-out | [twitter-news-feed](../../05-hld-problems/02-medium/twitter-news-feed.md) |
| Rate limiter | 1,000 req/min per user across 100 gateways | Central Redis, sliding window | [rate-limiter](../../05-hld-problems/01-easy/rate-limiter.md) |
| Ticketmaster | 1M buyers, 50,000 seats, no double booking | Pessimistic row locking | [ticketmaster-seat-booking](../../05-hld-problems/03-hard/ticketmaster-seat-booking.md) |
| YouTube processing | 500 hours uploaded per minute, 3 resolutions, no buffering on seek | Async transcode pipeline, chunked segments | [youtube](../../05-hld-problems/02-medium/youtube.md) |

### What a strong answer covers

Grade each attempt against the same four questions, then against the problem-specific outline.

| Dimension | Weight | Full marks when you... |
|---|---|---|
| Requirements | 1 | State 3-5 functions, the numbers that matter, and one scope cut within 5 minutes |
| Estimation | 1 | Land on 2-3 numbers (QPS, storage, peak), each ending in a decision |
| Mechanism | 2 | Name the decisive mechanism in the table above and the alternative you rejected |
| Failure and scale | 1 | Volunteer a failure mode and the 10x bottleneck before being asked |

### Outlines

**1. URL shortener.** A random hash collides, and each collision costs a read plus a retry, so generate a unique ID (Snowflake-style, see [unique ID generator](../../05-hld-problems/01-easy/unique-id-generator.md)) and convert it to Base62. The only query is short code to long URL with no joins, so a key-value store such as DynamoDB fits. At 115k reads/s average the database should not see every redirect, so put Redis in front for the hottest URLs. A strong answer also picks 301 versus 302 (301 is cached by browsers and cuts load but hides click analytics) and says whether codes may be guessable.

**2. Twitter news feed.** Pushing one celebrity tweet into 100 million follower timelines is 100 million writes for a single event, which backs up the fan-out queue for minutes. Push is right for ordinary accounts (reads become one cache lookup), so use a hybrid: a reader's feed merges their precomputed timeline with a read-time pull of tweets from the few celebrities they follow. The threshold is roughly where `followers x posts_per_day` stops being cheaper than the extra read work.

**3. Rate limiter.** The limit is per user across 100 gateways, so per-gateway memory would allow up to 100 x 1,000 requests; use a central Redis that every gateway asks "how many requests has this user made in the last 60 seconds?" Use a sliding window, because a fixed window lets a user send 1,000 at 12:00:59 and 1,000 more at 12:01:01 (2,000 in two seconds). The sliding-window log stores up to 1,000 entries per active user, so mention the sliding-window counter as the cheaper approximation.

**4. Ticketmaster.** Use pessimistic locking in SQL (`SELECT ... FOR UPDATE`). When user A selects seat 1 the row is locked and user B a millisecond later waits or, with `NOWAIT`, fails immediately. Do not hold a DB lock while the user types a card number: convert the lock into a hold row with an expiry (5 minutes), and a sweeper releases expired holds. If A pays, B is told the seat is gone; if A's payment fails or the hold lapses, B can take it.

**5. YouTube processing.** Transcoding takes longer than a request timeout, so do not make the user wait: upload the raw video straight to object storage (S3) with a presigned URL, enqueue a message in Kafka, and let background workers transcode to 1080p, 720p and 360p in parallel. Split into roughly 5-second segments (HLS/DASH) so seeking to the middle fetches, say, segment 100 rather than a 5 GB file, and so the player can switch resolution between segments.

## 3. Worked Numerical / Trace Example

Capacity for problem 1.

1. Writes: 100M/day / 86,400 s = **1,157 writes/s** average; at 5x peak, about 5,800/s.
2. Reads: 10B/day / 86,400 = **115,741 reads/s** average (100:1 read to write). At 5x peak, about 580,000/s.
3. Key space: 62^7 = 3,521,614,606,208 (about 3.5 trillion). At 100M/day = 36.5B/year, the space lasts about 96 years.
4. Storage: assume 500 bytes per record (URL plus metadata): 100M x 500 B = 50 GB/day, about 18.25 TB/year, 91 TB over 5 years.
5. Cache: if the hot set is 10% of one day's new URLs, 10M x 500 B = 5 GB, which fits in one Redis node. With a 90% hit rate, DB reads fall from 115,741/s to about 11,600/s.

For problem 4: 1,000,000 buyers / 50,000 seats = 20 contenders per seat on average, and far more for the front rows, which is why contention handling, not throughput, is the design.

For problem 3: a log-based sliding window at 1,000 requests/min holds up to 1,000 sorted-set entries per user. At roughly 50 bytes per entry that is about 50 KB per user, so 1M active users would need about 50 GB. That number is the reason to propose the two-bucket sliding counter (a few bytes per user) when memory is the constraint.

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

A scoring script keeps self-grading honest. Record your 0-2 score per dimension after each attempt and watch the weakest dimension, not the total.

```python
WEIGHTS = {"requirements": 1, "estimation": 1, "mechanism": 2, "failure_and_scale": 1}

def score(marks: dict) -> tuple[float, str]:
    """marks: dimension -> 0, 1 or 2. Returns (percent, weakest dimension)."""
    total = sum(WEIGHTS[d] * m for d, m in marks.items())
    best = sum(w * 2 for w in WEIGHTS.values())
    weakest = min(marks, key=lambda d: marks[d])
    return round(100 * total / best, 1), weakest

print(score({"requirements": 2, "estimation": 1, "mechanism": 2, "failure_and_scale": 0}))
# (70.0, 'failure_and_scale')
```

Opening line for any attempt: "Could we clarify the constraints? Are we optimizing for a read-heavy system like a feed or a write-heavy one like an IoT dashboard?"

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Random hash for short URLs | Collisions, retry loops | No unique ID source | Snowflake ID plus Base62 |
| Pushing celebrity tweets | Fan-out storm, write amplification | Uniform push model | Pull (or hybrid) for high-follower accounts |
| Fixed-window limiter | Burst of 2x limit at the boundary | Window edges | Sliding window log or counter |
| Rate-limiter Redis down | All requests blocked or unmetered | No failure policy | Decide fail-open vs fail-closed explicitly (see [worked examples](./04-worked-examples.md)) |
| Held seats never released | Seats stuck unsold | No lock expiry | Hold TTL and release job |
| Estimation skipped | Cannot justify cache or sharding | Went straight to boxes | Do the capacity math first, end each number in a decision |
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

- Five problems, each isolating one mechanism: ID generation, hybrid fan-out, shared-state limiting, pessimistic locking, async media pipeline.
- Do the capacity math first; here it showed 100:1 reads and a 96-year key space, which settled the cache and the ID length.
- Grade with the table in section 2 and pace with the [45-minute walkthrough](./06-45-minute-walkthrough.md); hear what a passing conversation sounds like in [Worked Examples](./04-worked-examples.md).
- Full designs: [URL shortener](../../05-hld-problems/01-easy/url-shortener.md), [rate limiter](../../05-hld-problems/01-easy/rate-limiter.md), [Twitter news feed](../../05-hld-problems/02-medium/twitter-news-feed.md), [YouTube](../../05-hld-problems/02-medium/youtube.md), [Ticketmaster](../../05-hld-problems/03-hard/ticketmaster-seat-booking.md); method: [capacity estimation](../02-cheat-sheets/02-capacity-estimation.md); more reps: [Prep Toolkit](./01-prep-toolkit.md).
