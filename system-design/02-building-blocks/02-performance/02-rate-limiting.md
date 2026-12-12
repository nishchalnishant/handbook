---
module: "System Design / Building Blocks"
topic: "Rate Limiting"
subtopic: "Token bucket, leaky bucket, fixed/sliding window, GCRA, atomic distributed enforcement"
prerequisites: ["../01-networking/03-api-gateway.md", "01-caching-layer.md"]
difficulty: "intermediate"
tags: ["rate-limiting", "token-bucket", "redis", "lua", "api-gateway", "http-429"]
status: "unread"
---

# Rate Limiting

```mermaid
flowchart LR
    C["Client"] --> G["API Gateway / Edge"]
    G -->|"check key"| L["Limiter (Redis + Lua)"]
    L -->|"allowed"| S["Backend Services"]
    L -.->|"denied: HTTP 429 + Retry-After"| C
```

## 1. The Problem & Intuition

A login endpoint is fine at 50 requests per second and falls over at 100,000. The excess may come from a credential-stuffing bot, a scraper, or a customer's buggy retry loop; the effect is identical: CPU hits 100%, queues grow, and well-behaved users stall behind abusive ones. Rate limiting is the bouncer at the door: each caller gets a budget, and requests beyond it are rejected cheaply with `HTTP 429 Too Many Requests` before they reach expensive code.

It serves three goals at once: protecting backends from overload, enforcing fairness among tenants, and capping cost (paid downstream APIs, LLM tokens). Where it sits matters. Enforce at the outermost layer, the [API gateway](../01-networking/03-api-gateway.md) or reverse proxy, so abusive traffic is dropped before it consumes application threads or internal bandwidth. Rate limiting protects a service from the outside; a [circuit breaker](03-circuit-breaker.md) protects callers from a failing dependency. In overload terms it is admission control, the first rung of the shed, degrade, queue, collapse ladder in [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md): it caps demand per caller before shared capacity (sized with Little's Law) is exhausted.

## 2. First-Principles Mechanics

Every algorithm answers one question: given this caller's history, is this request within budget? They differ in what state they keep, how bursty traffic is treated, and how accurately they enforce the limit.

### Token bucket

A bucket holds up to `capacity` tokens and refills at `rate` tokens per second. Each request spends a token; if none remain it is rejected. Tokens accumulate while a caller is idle, so short bursts up to `capacity` are allowed while the long-run average is capped at `rate`. State is two numbers per key: tokens and last-refill time. Lazy refill avoids a timer: on each request compute `tokens = min(capacity, tokens + (now - last) x rate)`. Used by Amazon and Stripe.

### Leaky bucket

Requests enter a queue (the funnel) that drains at a constant rate; if the queue is full the request is dropped. Output is perfectly smooth, which protects fragile downstreams, but bursts are not accommodated: they are delayed or dropped.

### Fixed window counter

Count requests per calendar window (for example per minute) and reset at the boundary. It is cheap (one counter) but has the boundary spike flaw: a client sends 10 requests at 1:00:59 and another 10 at 1:01:01, so 20 pass within 2 seconds against a limit of 10 per minute.

### Sliding window log

Store a timestamp per request and count those within the last 60 seconds. It is exact, but memory is proportional to the limit times the number of users, which is expensive.

### Sliding window counter (the practical hybrid)

Keep two fixed-window counters and weight the previous window by how much of it still overlaps the sliding window: `estimate = prev x (1 - elapsed/window) + curr`. It uses two counters per key and approximates the log closely.

### GCRA (Generic Cell Rate Algorithm)

Borrowed from telecom scheduling. Store one value per key, the theoretical arrival time (TAT). With emission interval `T = 1/rate` and burst tolerance `tau`: allow if `now >= TAT - tau`, then set `TAT = max(TAT, now) + T`. It gives the same burst-plus-steady-rate behavior as token bucket with a single timestamp, and its check is a compare-and-set on one value, so it is atomic by construction (the `redis-cell` module implements it). The cost is that the arithmetic is harder to explain on a whiteboard.

| Algorithm | State per key | Bursts | Accuracy | Notes |
|---|---|---|---|---|
| Token bucket | tokens + timestamp | Yes, up to capacity | Exact long-run rate | Default choice |
| Leaky bucket | queue / counter | No (smoothed) | Exact output rate | Protects fragile downstream |
| Fixed window | 1 counter | 2x at boundary | Poor | Cheapest |
| Sliding log | N timestamps | Exact | Perfect | Memory heavy |
| Sliding window counter | 2 counters | Approx. | Very good | Common production hybrid |
| GCRA | 1 timestamp | Yes | Exact | Atomic without Lua |

### Atomicity is the interview trap

With N gateways each holding an in-process counter, a user gets up to N times the limit by spreading requests across them, so the authoritative counter must be shared. That adds a round trip per request (about 0.3 ms in the same datacenter) and a new failure mode. In a distributed setup, many gateway instances share one counter store. A naive `GET`, compute, `SET` lets two instances read the same count and both allow a request. The check-and-update must be atomic: a Redis Lua script (Redis runs scripts atomically), `INCR` with `EXPIRE`, or an algorithm like GCRA. Choose the key by what you protect: user ID, API key, IP, or route. Real APIs usually stack several limits (per second to stop bursts, per minute and per day for quota, plus a per-IP limit before authentication), and a request must pass all of them.

### What the client sees

A rejected request returns `429 Too Many Requests` with a `Retry-After` header (seconds or an HTTP date). Successful responses should also carry the budget so well-behaved clients can pace themselves: `X-RateLimit-Limit` (the window size), `X-RateLimit-Remaining` and `X-RateLimit-Reset` (seconds or epoch time until the budget refills). These `X-` names are a long-standing convention (GitHub, Twitter); the IETF draft standardizes them as `RateLimit-Limit`, `RateLimit-Remaining` and `RateLimit-Reset`. Without `Retry-After`, clients guess, and the guess is usually "immediately".

## 3. Worked Numerical / Trace Example

### Token bucket trace

Capacity 5, refill 1 token per second, starting full.

| Time (s) | Event | Tokens before refill | Refilled | Decision | Tokens after |
|---|---|---|---|---|---|
| 0.0 | 5 requests burst | 5 | 0 | all 5 allowed | 0 |
| 0.5 | 1 request | 0 | +0.5 | denied (0.5 < 1) | 0.5 |
| 1.0 | 1 request | 0.5 | +0.5 | allowed (1.0 >= 1) | 0 |
| 4.0 | 1 request | 0 | +3.0 | allowed | 2.0 |
| 20.0 | 1 request | 2.0 | +16 capped to 5 | allowed | 4.0 |

The idle period never lets the bucket exceed capacity 5, so the worst burst is 5 and the sustained rate is 1 per second.

### Fixed window versus sliding window counter

Limit 100 per 60 s. In the previous window a client sent 84; in the current window 36 so far, and we are 15 s into the window (45 s of the previous window still overlap). Estimate: `84 x (45/60) + 36 = 63 + 36 = 99`, under 100, so the request is allowed; the next one reaches 100 and is denied. A fixed window would see only 36 and let the client slip an extra burst across the boundary.

### Sliding window log in Redis

When a limit is low-volume and must be exact (for example 5 password attempts per 15 minutes), a sorted set per key is the standard implementation. The Lua script trims old entries, counts, and conditionally adds, all atomically:

```lua
-- KEYS[1] = log key; ARGV[1] = window ms, ARGV[2] = limit, ARGV[3] = unique request id
local t   = redis.call('TIME')
local now = tonumber(t[1]) * 1000 + math.floor(tonumber(t[2]) / 1000)
redis.call('ZREMRANGEBYSCORE', KEYS[1], 0, now - tonumber(ARGV[1]))
if redis.call('ZCARD', KEYS[1]) < tonumber(ARGV[2]) then
  redis.call('ZADD', KEYS[1], now, ARGV[3])
  redis.call('PEXPIRE', KEYS[1], ARGV[1])
  return 1
end
return 0
```

Denied requests are not recorded, so an attacker hammering the endpoint cannot extend their own lockout.

### Memory comparison

For 10 million active users with a limit of 100 requests per minute: a sliding log stores up to `10,000,000 x 100 x 8 B = 8 GB` of timestamps (before structure overhead); a token bucket stores about `10,000,000 x 16 B = 160 MB`. That 50x difference is why logs are reserved for low-volume, high-value limits.

## 4. Minimal Code / Config / Execution Pattern

Atomic token bucket in Redis Lua. It reads the clock from Redis `TIME` so all gateways share one time source (no client clock skew), and the whole read-refill-spend-write runs as one atomic step.

```lua
-- KEYS[1] = bucket key
-- ARGV[1] = capacity, ARGV[2] = refill rate (tokens/sec), ARGV[3] = cost
local capacity = tonumber(ARGV[1])
local rate     = tonumber(ARGV[2])
local cost     = tonumber(ARGV[3])

local t   = redis.call('TIME')
local now = tonumber(t[1]) + tonumber(t[2]) / 1000000

local data   = redis.call('HMGET', KEYS[1], 'tokens', 'ts')
local tokens = tonumber(data[1])
local ts     = tonumber(data[2])
if tokens == nil then
  tokens = capacity
  ts = now
end

tokens = math.min(capacity, tokens + (now - ts) * rate)

local allowed = 0
if tokens >= cost then
  tokens = tokens - cost
  allowed = 1
end

redis.call('HSET', KEYS[1], 'tokens', tokens, 'ts', now)
redis.call('EXPIRE', KEYS[1], math.ceil(capacity / rate) * 2)
return {allowed, math.floor(tokens)}
```

Calling it from Python:

```python
import redis

r = redis.Redis()
with open("token_bucket.lua") as f:
    token_bucket = r.register_script(f.read())


def allow(user_id: str, capacity: int = 5, rate: float = 1.0) -> bool:
    allowed, _remaining = token_bucket(keys=[f"rl:{user_id}"], args=[capacity, rate, 1])
    return bool(allowed)
```

The `EXPIRE` of twice the full-refill time lets idle buckets vanish: after that long the bucket would be full anyway, so forgetting it changes nothing.

In a Redis Cluster the script touches one key, so it runs on the single shard that owns the key's hash slot; never write a script that spans keys on different slots. Cost-weighted limits (an LLM call that consumes 1,500 tokens, a bulk export that costs 50 units) fall out of the same script by passing `cost` greater than 1. To cut Redis round trips at 1M requests per second, a gateway can lease a batch of tokens (say 100) from Redis and spend them locally, accepting that the limit may be exceeded by up to one batch per gateway.

Runnable implementations of all five algorithms, with a burst-versus-boundary comparison, are in [Lab 02: Rate Limiters](../../labs/02_rate_limiters.py).

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Race on shared counter | Limit exceeded by a factor of the gateway count | Non-atomic `GET` then `SET` | Lua script, `INCR`+`EXPIRE`, or GCRA |
| Boundary spike | 2x limit allowed across a window edge | Fixed window reset | Sliding window counter or token bucket |
| Limiter store down | Everything blocked, or everything allowed | No failure policy for Redis outage | Decide fail-open vs fail-closed per route; local fallback limiter |
| Hot limiter key | One Redis shard saturated | One tenant or IP gets huge traffic | Shard keys, local pre-limiting, coarse local token batches |
| Clock skew | Inconsistent allow/deny across nodes | Using each client's wall clock | Use store time (`TIME`) or monotonic server clock |
| Retry storms after 429 | Load rises after limiting begins | Clients retry immediately | `Retry-After`, exponential backoff with jitter ([retry lesson](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md)) |
| Shared IP unfairness | Legitimate users behind one NAT blocked | Keying on IP only | Key on authenticated identity, then IP as fallback |

When the limiter store is down there are three policies: fail open (protects revenue, permits abuse), fail closed (protects the system, blocks paying customers), or fall back to per-instance local counting (allows up to N times the limit but avoids a total outage). Most APIs fail open with alerting; payment and auth endpoints fail closed. Rejections should be fast `429` or `503` responses carrying `Retry-After`, the contract clients use to back off.

What breaks first in practice: the limiter's own dependency. A Redis round trip on every request adds latency and a new single point of failure, so teams end up with local in-memory limiters for the first line of defense, a distributed limiter for global accuracy, and an explicit fail-open policy for non-critical routes (fail-closed for login and payments).

## 6. Interview Angles

**[Easy] What status code does a rate limiter return, and what should the response include?**
`HTTP 429 Too Many Requests`, ideally with a `Retry-After` header and `X-RateLimit-Limit/Remaining/Reset` headers so clients can back off intelligently.

**Cross-questions to expect:** Why not 503? Should the limit be per user, per IP, or per API key?

**Trap:** Returning 500 or silently dropping the connection, which clients treat as a failure to retry aggressively.

**[Medium] Explain the token bucket and why it is popular.**
A bucket holds up to `capacity` tokens and refills at a constant rate; each request consumes one and is rejected when empty. It needs two numbers of state per key, permits bursts up to capacity, and enforces the average rate, matching how real clients behave.

**Cross-questions to expect:** How do you pick capacity versus rate? How do you do it without a timer thread? How is it different from the leaky bucket?

**Trap:** Describing a refill timer per user; refill is computed lazily on each request.

**[Hard] Design a distributed rate limiter for 1M requests per second across many gateways.**
Use a token bucket keyed by identity, enforced atomically in Redis with Lua, with the key sharded across a Redis cluster using [consistent hashing](../03-data-partitioning/03-consistent-hashing.md). Add a local in-memory limiter that handles the clearly over-limit callers without a network hop, and sync approximate counts or lease token batches to Redis. Decide fail-open for low-risk routes and fail-closed for sensitive ones.

**Cross-questions to expect:** How accurate must it be? What happens in a partition between gateway and Redis? How do you avoid one hot key melting a shard?

**Trap:** Proposing GET-then-SET on Redis without atomicity, or one global Redis node as a bottleneck and SPOF.

**[Medium] Why can fixed-window counting allow double the limit?**
Because the counter resets at the boundary: a full quota can be spent just before and just after it. A sliding window counter or token bucket removes the cliff.

**Cross-questions to expect:** How does the sliding window counter approximate the exact log? What error does it introduce?

**Trap:** Assuming sliding log is the answer at any scale; its memory cost is prohibitive for large user bases.

## 7. Takeaways & Connections

- Token bucket is the default: bursts allowed, average rate enforced, two numbers of state.
- Fixed windows are cheap but spiky; the sliding window counter is the practical accurate hybrid; GCRA is the single-timestamp, atomic-by-design option.
- The check-and-update must be atomic; Redis Lua is the standard answer.
- Fixed-window `INCR` is one command; sliding log is exact but costs memory per request; GCRA and token bucket need one small hash or one number per key.
- Put limiters at the edge, key on identity, return 429 with `Retry-After`, and choose fail-open or fail-closed deliberately.

Related lessons: [Bloom Filter](04-bloom-filter.md) (another cheap pre-check in front of expensive work), [Consistent Hashing](../03-data-partitioning/03-consistent-hashing.md) (spreading limiter keys over Redis shards), [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [API Gateway](../01-networking/03-api-gateway.md), [Circuit Breaker](03-circuit-breaker.md), [Caching Layer](01-caching-layer.md), [Retries, Backoff, and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [Bulkhead Pattern](../../09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md). Applied in: [Design a Rate Limiter](../../05-hld-problems/01-easy/rate-limiter.md), [Web Crawler](../../05-hld-problems/01-easy/web-crawler.md), [Notification Service](../../05-hld-problems/02-medium/notification-service.md), [LLM Chat System](../../05-hld-problems/03-hard/llm-chat-system.md).
