---
module: "System Design / HLD Problems"
topic: "Distributed Rate Limiter"
subtopic: "Token bucket and sliding window in Redis Lua, fail-open policy, multi-region and hot-key handling"
prerequisites: ["../../02-building-blocks/02-performance/02-rate-limiting.md"]
difficulty: "intermediate"
tags: ["hld", "rate-limiter", "token-bucket", "sliding-window", "redis", "lua", "429"]
status: "unread"
---

# Design a Rate Limiter

```mermaid
flowchart LR
    C["Client"] --> GW["API Gateway / Middleware"]
    GW --> RC["Local Rule Cache (TTL 60s)"]
    GW -->|"EVALSHA (atomic Lua)"| R["Redis Cluster (counters)"]
    R -->|"allowed"| H["Handler"]
    R -->|"denied"| X["429 + Retry-After"]
    CFG["Config Service (rules by tier)"] -.->|"refresh"| RC
    GW -.->|"Redis down: fail open or closed"| H
```

## 1. The Problem & Intuition

Asked at Amazon, Stripe, Cloudflare and Uber. The [rate limiting lesson](../../02-building-blocks/02-performance/02-rate-limiting.md) explains how one bucket or window decides yes or no; this problem asks what happens when that decision must be made consistently by hundreds of servers in about a millisecond. A client that exceeds a configured threshold (for example 100 requests/minute) receives `429 Too Many Requests`. The limiter must work across a fleet of servers, not just one process.

**Functional requirements:** reject requests above a threshold; limit by user ID, API key, IP or endpoint; support token bucket (steady rate with burst) and sliding window (burst control); return `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` on every response and `Retry-After` on 429; rules configurable per endpoint and per tier without a deploy.

**Non-functional requirements**

- Latency: under 1 ms added at P99.
- Scale: 1M requests/s globally.
- Availability: the limiter must not be a single point of failure; fail open or closed by policy.
- Accuracy: under 0.1% over-limit is acceptable in exchange for the latency budget.
- Distributed: correct across many app servers.

**Why the naive design breaks.** Per-process counters let a user send one request per server: with 10 servers they get 10x the limit. A shared counter fixes that but introduces a Redis round-trip on every request, and a non-atomic read-modify-write on that counter lets concurrent requests slip through. The design is therefore: shared state in Redis, atomic check-and-update via Lua, a cheap approximate algorithm, and a deliberate failure policy.

## 2. First-Principles Mechanics

Algorithm depth (token bucket vs leaky bucket derivations, tuning) lives in [Rate limiting](../../02-building-blocks/02-performance/02-rate-limiting.md); this lesson covers the system around it.

### Algorithms compared

| Algorithm | State per key | Behavior | Weakness |
|---|---|---|---|
| Token bucket | `(tokens, last_refill)` | Bursts up to `capacity`, then steady `rate`; most common | Burst can hit downstream |
| Leaky bucket | queue / level | Smooth constant output | Adds queueing delay |
| Fixed window counter | one integer per window | `INCR` + `EXPIRE` on `ratelimit:{user}:{minute}` | Boundary burst: 100 at 11:59:59 plus 100 at 12:00:01 is 200 in 2 s |
| Sliding window log | sorted set of timestamps | Exact | About 16 B x requests per user (100 requests is 1.6 KB) |
| Sliding window counter | two integers | `prev x (1 - elapsed/window) + curr`; within about 1% of the log | Approximation |

The sliding-window counter is a deliberate approximation of the log: O(1) memory instead of O(requests), at a quantified error. Token bucket refill:

```text
tokens = min(capacity, tokens + rate * (now - last_refill))
last_refill = now
if tokens >= 1: tokens -= 1; allow
else: reject
```

### Distributed enforcement

All servers share one Redis cluster as the authority; Redis is single-threaded per shard, so a Lua script (read, compute, write) is atomic with no race. Redis P99 inside a datacenter is about 0.3 ms, inside the 1 ms budget. Rules (endpoint-and-tier, then tier default, then global default) live in a config service (for example DynamoDB) and are cached locally for 60 s, so only the counter check touches Redis. Envoy ships this split as two filters: a local rate limit (a per-proxy token bucket, no network call) and a global rate limit that calls an external gRPC service backed by Redis; the usual pattern is a generous local limit to shed floods cheaply and a global one for precise per-key quotas. Prefer enforcement at the gateway (Nginx, Envoy) for central control; add application-layer limits for fine-grained per-feature rules.

### When Redis is down

| Policy | Effect | Use for |
|---|---|---|
| Fail open | Allow all; protects availability, permits abuse | Public read APIs (alert on failure) |
| Fail closed | Reject all; protects the system | `/login`, `/charge`, payments and auth |
| Local fallback | Per-server counter; allows up to N x limit | Middle ground that caps the blast radius |

Choose the policy against the cost of what the limiter protects: bypass on auth is a security incident, not a revenue dip.

### Multi-region and hot keys

Multi-region: (1) route a user to a home region by hash (accurate, adds latency for distant users); (2) enforce independently per region (simple, allows up to 2x over-limit); (3) async-replicate counters globally (lag causes slight inaccuracy, practical for most APIs). Hot key: a celebrity key checked by every server concentrates load on one Redis slot. Shard it as `ratelimit:{user}:{server_id}:{window}` and sum periodically (about 1 s accounting lag), or give each server a local token lease. Redis Cluster adds one more constraint: a Lua script may only touch keys in the same hash slot, so the previous and current window keys must share a hash tag, for example `rl:{user42}:1735689` and `rl:{user42}:1735688`. Allowlists skip internal services and health checks; a local Bloom filter (refreshed every 60 s) denies known bad actors without a Redis call.

## 3. Worked Numerical / Trace Example

```text
Global traffic:     1M req/s (peak 2x = 2M/s)
Redis per shard:    ~80K Lua evals/s (conservative; plain INCR reaches ~100K+)
Shards:             2M / 80K = 25 -> 32 shards (power of two, headroom)
Per-request cost:   1 Redis RTT ~0.3 ms (same DC) -> within the 1 ms budget
Active keys:        50M users * 2 windows (sliding counter) * ~100 B = ~10 GB
                    -> ~0.3 GB per shard across 32 shards
Token bucket key:   hash with 2 fields ~ 100 B -> 50M * 100 B = 5 GB
Sliding log (cmp):  50M users * 1.6 KB       = 80 GB -> why the counter wins
Network:            2M req/s * ~100 B round trip = 200 MB/s = 1.6 Gbps across shards
Local-cache win:    rule lookups = 0 network hops (60s TTL), counters are the only Redis traffic
```

The Redis `TIME` call inside the script (rather than a server-supplied `now`) removes clock skew between app servers; with script effects replication (default since Redis 5) it is safe to call before writing.

Sliding-counter trace: limit 100/min, window length 60 s. Previous window count 80, current window count 30, we are 15 s into the current window (elapsed/window = 0.25). Estimated rate = 80 x (1 - 0.25) + 30 = 90 < 100, so allow and increment to 31. At 40 s in: 80 x (1 - 0.667) + 60 = 86.7 for example; once the estimate reaches 100, return 429 with `Retry-After` equal to the time until the estimate drops below the limit.

## 4. Minimal Code / Config / Execution Pattern

```text
Request -> Rate Limiter Middleware -> allowed -> Handler
                                   -> denied  -> 429

Always:      X-RateLimit-Limit: 100 | X-RateLimit-Remaining: 42 | X-RateLimit-Reset: 1735689600
On 429:      HTTP 429 Too Many Requests, Retry-After: 30
```

```http
PUT /admin/rules/{rule_id}
{ "scope": "user", "limit": 100, "window_seconds": 60, "algorithm": "sliding_window" }
```

```lua
-- Token bucket, atomic. KEYS[1]=bucket key; ARGV: now(s), rate/s, capacity
local now      = tonumber(ARGV[1])
local rate     = tonumber(ARGV[2])
local capacity = tonumber(ARGV[3])
local data     = redis.call('HMGET', KEYS[1], 'tokens', 'last')
local tokens   = tonumber(data[1])
local last     = tonumber(data[2])
if tokens == nil then tokens = capacity; last = now end   -- first request: full bucket
tokens = math.min(capacity, tokens + rate * (now - last))
local allowed = 0
if tokens >= 1 then tokens = tokens - 1; allowed = 1 end
redis.call('HSET', KEYS[1], 'tokens', tokens, 'last', now)
redis.call('EXPIRE', KEYS[1], math.ceil(capacity / rate) * 2)
return allowed
```

```python
import time


def sliding_window_counter(redis, key, limit, window=60):
    now = time.time()
    curr_win = int(now // window)
    curr_key = f"{key}:{curr_win}"
    prev_key = f"{key}:{curr_win - 1}"
    pipe = redis.pipeline()
    pipe.get(prev_key)
    pipe.get(curr_key)
    prev, curr = pipe.execute()
    prev = int(prev or 0)
    curr = int(curr or 0)
    elapsed = (now % window) / window
    estimate = prev * (1 - elapsed) + curr
    if estimate >= limit:
        return False
    pipe = redis.pipeline()
    pipe.incr(curr_key)
    pipe.expire(curr_key, window * 2)
    pipe.execute()
    return True
```

The Python version has a small race between read and increment, because two requests can both read 99 and both increment. The Lua port closes it and also returns the wait time for `Retry-After`:

```lua
-- Sliding window counter. KEYS[1]=prev window key, KEYS[2]=curr window key (same hash tag)
-- ARGV: limit, window_seconds
local limit  = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local t      = redis.call('TIME')
local now    = tonumber(t[1]) + tonumber(t[2]) / 1000000
local elapsed = (now % window) / window
local prev = tonumber(redis.call('GET', KEYS[1]) or '0')
local curr = tonumber(redis.call('GET', KEYS[2]) or '0')
local estimate = prev * (1 - elapsed) + curr
if estimate >= limit then
  return {0, math.ceil(window * (1 - elapsed))}   -- denied, upper bound on seconds until the window rolls
end
redis.call('INCR', KEYS[2])
redis.call('EXPIRE', KEYS[2], window * 2)
return {1, 0}
```

The `Retry-After` value here is a conservative upper bound (the end of the current window); computing the exact moment the estimate drops under the limit is possible but rarely worth the extra arithmetic.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Limiter outage takes down API | All requests error | Hard dependency on Redis | Fail open with alerts; fail closed only for auth/payments |
| N-times over-limit | Users exceed limit by server count | Per-process counters | Shared Redis state |
| Boundary burst | 2x limit in a short span | Fixed window | Sliding window counter or token bucket |
| Race over-admit | Slightly above limit under concurrency | Non-atomic read-modify-write | Lua script or `INCR` result check |
| Hot key | One Redis slot at 100% | Celebrity or shared API key | Shard key by server, local token leases |
| Slow checks | P99 above 1 ms | Cross-region Redis, no connection pooling | Same-AZ Redis, pipelining, local pre-check |
| Stale rules | New limit ignored for a minute | 60 s local cache TTL | Accept, or push invalidation |
| Retry storm | Denied clients retry immediately, load stays high | Clients ignore `Retry-After` | Return `Retry-After` with jitter, document exponential backoff, rate limit denials cheaply at the edge |
| Redis failover resets counters | Brief window of extra admits after a primary switch | Async replication loses the last counter updates | Accept (limits are soft), or keep strict counters only for billing-grade quotas |
| Cross-slot Lua error | `CROSSSLOT` errors on Redis Cluster | Keys for one user hash to different slots | Use a shared `{user}` hash tag |
| Clock skew | Bucket refill errors across servers | Server-supplied `now` | Use Redis `TIME` inside the script |

**What breaks first in practice:** the limiter's own dependency on Redis (latency tails and failover) and hot keys, not the algorithm. A missing failure-policy decision turns a Redis blip into a full API outage.

## 6. Interview Angles

**[Easy] Explain the token bucket and what status code a limited request gets.**
A bucket of `capacity` tokens refills at `rate`/s; each request takes one, empty means reject with HTTP 429 and `Retry-After`. It permits bursts up to capacity then enforces the steady rate.
**Cross-questions to expect:** What do the rate limit headers mean? Where do you put the limiter (gateway vs app)?
**Trap:** Calling a fixed window counter "accurate" ignoring the boundary burst.

**[Medium] Token bucket vs sliding window, and how do you make checks atomic?**
Token bucket allows bursts and is cheap (2 fields); sliding window counter smooths boundaries with about 1% error and 2 integers per key; the log is exact but costs O(requests). Atomicity comes from a Lua script (or `INCR` and check the return value), since Redis executes each script without interleaving.
**Cross-questions to expect:** Why does the fixed window fail at boundaries? How do you set `EXPIRE`? How do you pass time to the script?
**Trap:** Using GET then SET from the client, which races.

**[Hard] Multi-region users, Redis down, and byte-based streaming limits.**
Multi-region: home-region routing for accuracy, independent per-region limits for simplicity (2x slack), or async global replication. Redis down: decide per endpoint (open for reads, closed for login and payments) with a local per-server fallback to cap blast radius. Streaming APIs: meter bytes by consuming N tokens per message or chunk, with the bucket refilling in bytes/s, and apply backpressure instead of hard rejects. Fairness under load: layer per-tenant quotas under a global concurrency limit (weighted fair queuing).
**Cross-questions to expect:** How do you prevent one tenant starving others? How do you shard a hot key? How do you test limiter correctness?
**Trap:** Giving a single global fail-open answer without considering what the endpoint protects.

## 7. Takeaways & Connections

- Shared state plus an atomic Lua check is the core; per-process counters are wrong by a factor of N.
- Prefer token bucket or sliding window counter; know why fixed window bursts.
- The failure policy is the real design question: open, closed, or local fallback, chosen per endpoint.
- Cache rules locally so only the counter hits Redis; shard hot keys.

Run it: [Lab 02: rate limiters](../../labs/02_rate_limiters.py) implements the algorithms above so you can compare their burst behavior. Related: [Rate limiting (algorithms)](../../02-building-blocks/02-performance/02-rate-limiting.md), [Redis internals](../../04-advanced-topics/03-internals/04-redis-internals.md), [Circuit breaker](../../02-building-blocks/02-performance/03-circuit-breaker.md), [Overload control and timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [API gateway](../../02-building-blocks/01-networking/03-api-gateway.md), [Distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), [Unique ID generator](unique-id-generator.md), [Notification service (medium)](../02-medium/notification-service.md). Frameworks: [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs cheat sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
