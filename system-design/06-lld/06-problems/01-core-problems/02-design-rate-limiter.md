---
module: "System Design / Low-Level Design"
topic: "Design a Rate Limiter"
subtopic: "Strategy-pluggable Token Bucket (lazy refill), Sliding Window Log, Fixed Window, double-checked per-user isolation, and Composite multi-key limiting"
prerequisites: ["../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../04-concurrency/concurrency-patterns.md", "../../02-solid-principles/02-open-closed.md"]
difficulty: "intermediate"
tags: ["06-lld", "lld", "rate-limiter", "token-bucket", "sliding-window", "strategy", "concurrency"]
status: "unread"
---

# Design a Rate Limiter

```mermaid
classDiagram
    class RateLimiter {
        -algorithm_factory: Callable
        -user_store: dict~str, RateLimitAlgorithm~
        -store_lock: threading.Lock
        +allow(user_id) bool
        +get_or_create(user_id) RateLimitAlgorithm
    }
    class RateLimitAlgorithm {
        <<interface>>
        +allow() bool
    }
    class TokenBucket {
        -capacity: int
        -refill_rate: float
        -tokens: float
        -last_refill: float
        -lock: threading.Lock
        +allow() bool
    }
    class SlidingWindowLog {
        -max_requests: int
        -window_seconds: float
        -request_log: deque~float~
        -lock: threading.Lock
        +allow() bool
    }
    class FixedWindow {
        -max_requests: int
        -window_seconds: float
        -count: int
        -window_start: float
        -lock: threading.Lock
        +allow() bool
    }
    class CompositeRateLimiter {
        -rules: list~tuple~
        +allow(request) bool
    }
    RateLimiter "1" o-- "0..*" RateLimitAlgorithm
    RateLimitAlgorithm <|.. TokenBucket
    RateLimitAlgorithm <|.. SlidingWindowLog
    RateLimitAlgorithm <|.. FixedWindow
    CompositeRateLimiter "1" o-- "1..*" RateLimiter
```

## 1. The Problem & Intuition

The Strategy lesson swaps algorithms behind one interface; a rate limiter is the cleanest place to practice it, since token bucket, sliding window, and fixed window differ only in how they decide `allow`.

Asked at Amazon, Google, and Meta. Design an in-process rate limiter library with `allow(user_id) -> bool` that throttles per-user requests according to configurable limits (e.g., 100 requests/minute), supports pluggable throttling algorithms (Token Bucket default, Sliding Window Log, Fixed Window), and stays thread-safe under high concurrency.

**Clarifying Q&A and scope:**

- *Limiting key?* Per `user_id` first, structured so IP, API key, or composite multi-dimension checks plug in cleanly.
- *Refill model?* Lazy refill on `allow()` using elapsed monotonic time—no background timer threads waking up for millions of idle users.
- *Rejection contract?* Return `False` (caller maps to HTTP `429` or retries); single-node in-memory first, with distributed Redis Lua discussed as an extension.
- *Bursts?* Permitted up to bucket `capacity` in Token Bucket.

**Why naive designs break.** Spawning a background thread to refill every user's bucket wastes CPU and triggers lock contention across idle accounts. Forgetting to cap accumulated tokens at `capacity` lets an idle user hoard millions of tokens over a week and flood the server in one millisecond. Synchronizing the entire `RateLimiter` map on every `allow()` check serializes unrelated users behind one global mutex, while unsynchronized `get_or_create()` creates duplicate bucket objects on a user's first concurrent burst.

## 2. First-Principles Mechanics

### Core entities and algorithm tradeoffs

| Entity | Responsibility | Memory / Time Cost | Tradeoff |
|---|---|---|---|
| `RateLimitAlgorithm` | Strategy interface exposing `allow() -> bool` | — | Decouples `RateLimiter` from policy math |
| `TokenBucket` | Tracks `(tokens, last_refill)` with lazy refill capped at `capacity` | O(1) memory, O(1) time | Smooth sustained rate + controlled burst; floating-point monotonic elapsed check |
| `SlidingWindowLog` | `deque` of recent request timestamps pruned by `now - window` | O(max_requests) memory, O(1) amortized time | Exact sliding enforcement; high RAM at large limits |
| `FixedWindow` | Tracks `(window_start, count)` per discrete window | O(1) memory, O(1) time | Simplest counter, but permits 2x boundary bursts (`11:59:59` + `12:00:01`) |
| `RateLimiter` | Routes `user_id` to isolated per-user algorithm instance | O(active users) | Per-user locks prevent cross-user blocking |
| `CompositeRateLimiter` | Evaluates `(key_extractor, RateLimiter)` chains | O(dimensions) | Enforces IP + user + API-key quotas simultaneously |

### GoF patterns applied and rejected

- **Strategy (`RateLimitAlgorithm`):** Swaps `TokenBucket`, `SlidingWindowLog`, and `FixedWindow` cleanly without touching `RateLimiter` store or concurrency wiring.
- **Composite (`CompositeRateLimiter`):** Chains multiple `RateLimiter` dimensions (e.g., 1,000/min by IP, 100/min by user ID, 500/min by API key) behind one `allow(request)` contract.
- **Rejected (`Singleton`):** Hardcoding a global Singleton `RateLimiter` prevents running different policies for `/login` vs `/search` in the same process. Pass an `algorithm_factory` into each `RateLimiter` instance instead.

### Concurrency design

Two separate locks prevent both cross-user blocking and bucket-creation races:

1. **Double-checked `get_or_create(user_id)` with `_store_lock`:** Fast-path read checks if `user_id` already exists; only cold-start misses acquire `_store_lock` and re-check before calling `algorithm_factory()` (using `dict.setdefault` under lock so 500 concurrent threads hitting a brand-new user share the exact same bucket object).
2. **Per-bucket `threading.Lock`:** `refill()` + `tokens >= 1` check + decrement execute atomically inside the user's own bucket lock, so User A's traffic burst never delays User B. Always use monotonic clock (`time.monotonic()`), never wall-clock `time.time()`, so NTP clock jumps never generate negative elapsed times or phantom tokens.

## 3. Worked Numerical / Trace Example

Trace `TokenBucket(capacity=5, refill_rate=1.0 token/sec)` starting full at `t = 0.0s`:

| Time `t` | Elapsed | Refill Added | `tokens` Before Check | Decision | `tokens` After |
|---|---|---|---|---|---|
| `0.0s` | `0.0s` | `+0.0` | `5.0` (capped at 5) | **Allow** (`5.0 >= 1`) | `4.0` |
| `0.1s` | `0.1s` | `+0.1` | `4.1` | **Allow** | `3.1` |
| `0.2s` | `0.1s` | `+0.1` | `3.2` | **Allow** | `2.2` |
| `0.3s` | `0.1s` | `+0.1` | `2.3` | **Allow** | `1.3` |
| `0.4s` | `0.1s` | `+0.1` | `1.4` | **Allow** | `0.4` |
| `0.5s` | `0.1s` | `+0.1` | `0.5` | **Reject** (`0.5 < 1`) | `0.5` |
| `1.6s` | `1.1s` | `+1.1` | `1.6` | **Allow** | `0.6` |

Compare `FixedWindow(max_requests=5, window=60s)`: 5 requests at `t=59.9s` plus 5 requests at `t=60.0s` both pass (10 requests in 0.1s—a 2x boundary spike), whereas `TokenBucket` and `SlidingWindowLog` block the second burst.

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque
import threading
import time
from typing import Callable, Optional


class RateLimitAlgorithm(ABC):
    @abstractmethod
    def allow(self) -> bool:
        raise NotImplementedError


class TokenBucket(RateLimitAlgorithm):
    def __init__(
        self,
        capacity: int,
        refill_rate: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if capacity <= 0 or refill_rate < 0:
            raise ValueError("capacity must be > 0 and refill_rate >= 0")
        self.capacity = capacity
        self.refill_rate = refill_rate
        self._clock = clock
        self.tokens: float = float(capacity)
        self.last_refill: float = clock()
        self._lock = threading.Lock()

    def _refill(self) -> None:
        now = self._clock()
        elapsed = max(0.0, now - self.last_refill)
        self.tokens = min(float(self.capacity), self.tokens + elapsed * self.refill_rate)
        self.last_refill = now

    def allow(self) -> bool:
        with self._lock:
            self._refill()
            if self.tokens >= 1.0:
                self.tokens -= 1.0
                return True
            return False


class SlidingWindowLog(RateLimitAlgorithm):
    def __init__(
        self,
        max_requests: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._clock = clock
        self._log: deque[float] = deque()
        self._lock = threading.Lock()

    def allow(self) -> bool:
        with self._lock:
            now = self._clock()
            cutoff = now - self.window_seconds
            while self._log and self._log[0] <= cutoff:
                self._log.popleft()
            if len(self._log) < self.max_requests:
                self._log.append(now)
                return True
            return False


class FixedWindow(RateLimitAlgorithm):
    def __init__(
        self,
        max_requests: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._clock = clock
        self._count = 0
        self._window_start = clock()
        self._lock = threading.Lock()

    def allow(self) -> bool:
        with self._lock:
            now = self._clock()
            if now - self._window_start >= self.window_seconds:
                self._window_start = now
                self._count = 0
            if self._count < self.max_requests:
                self._count += 1
                return True
            return False


class RateLimiter:
    def __init__(self, algorithm_factory: Callable[[], RateLimitAlgorithm]) -> None:
        self._factory = algorithm_factory
        self._store: dict[str, RateLimitAlgorithm] = {}
        self._store_lock = threading.Lock()

    def get_or_create(self, key: str) -> RateLimitAlgorithm:
        algo = self._store.get(key)
        if algo is not None:
            return algo
        with self._store_lock:
            algo = self._store.get(key)
            if algo is None:
                algo = self._factory()
                self._store[key] = algo
            return algo

    def allow(self, key: str) -> bool:
        return self.get_or_create(key).allow()


class CompositeRateLimiter:
    """Enforces multiple limit dimensions (e.g., IP + user_id + api_key)."""

    def __init__(self, checks: list[tuple[Callable[[dict[str, str]], str], RateLimiter]]) -> None:
        self._checks = checks

    def allow(self, request: dict[str, str]) -> bool:
        return all(limiter.allow(extractor(request)) for extractor, limiter in self._checks)


if __name__ == "__main__":
    # 1. Deterministic lazy-refill trace test
    fake_now = [0.0]
    tb = TokenBucket(capacity=5, refill_rate=1.0, clock=lambda: fake_now[0])
    for t in [0.0, 0.1, 0.2, 0.3, 0.4]:
        fake_now[0] = t
        assert tb.allow() is True
    fake_now[0] = 0.5
    assert tb.allow() is False
    fake_now[0] = 1.6
    assert tb.allow() is True

    # 2. Concurrency test: 200 threads race on capacity=100 -> exactly 100 pass
    limiter = RateLimiter(lambda: TokenBucket(capacity=100, refill_rate=0.0))
    results: list[bool] = []
    res_lock = threading.Lock()

    def fire(uid: str) -> None:
        ok = limiter.allow(uid)
        with res_lock:
            results.append(ok)

    threads = [threading.Thread(target=fire, args=("user-A",)) for _ in range(200)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    assert results.count(True) == 100 and results.count(False) == 100

    # 3. Single bucket object created under 200 concurrent cold-start calls
    cold_limiter = RateLimiter(lambda: TokenBucket(capacity=10, refill_rate=1.0))
    ids: set[int] = set()
    id_threads = [
        threading.Thread(
            target=lambda: ids.add(id(cold_limiter.get_or_create("brand-new-user")))
        )
        for _ in range(200)
    ]
    for th in id_threads:
        th.start()
    for th in id_threads:
        th.join()
    assert len(ids) == 1
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Race over-admits requests | 105 requests pass a `capacity=100` limit | Unsynchronized read of `tokens >= 1` then decrement | Wrap `_refill()` + check + decrement inside per-bucket `threading.Lock` (or Redis Lua script) |
| Duplicate bucket creation | First 10 requests each get a fresh full bucket | Unsynchronized `if key not in store: store[key] = ...` | Double-checked locking inside `get_or_create()` |
| Unbounded memory leak | Process OOMs after millions of unique IPs | User map grows forever with no eviction | Back `_store` with an LRU + idle TTL eviction policy |
| Clock jump corruption | Negative tokens or sudden full refills | Using wall-clock `time.time()` instead of monotonic time | Use `time.monotonic()` in-process or Redis `TIME` in Lua |
| Fixed-window 2x spike | Downstream sees double load at minute turn | Requests straddle `11:59:59` and `12:00:01` | Prefer `TokenBucket` or `SlidingWindowLog` (or sliding counter) |
| Composite partial burn | Request fails 2nd check after consuming 1st bucket token | Short-circuiting `all(...)` already decremented earlier limiter | Order cheapest/strictest checks first, or support two-phase `can_allow` + `consume` |

**What breaks first in practice:** **unbounded memory growth** in `_store` from one-off IP addresses (solved with LRU + TTL eviction) and **clock/eviction synchronization across nodes** once you move beyond a single host.

## 6. Interview Angles

**[Easy] How does Token Bucket with lazy refill work, and why avoid a background refill thread?**
Each bucket stores `(tokens, last_refill)` and starts at `capacity`. On `allow()`, compute `elapsed * refill_rate`, add it to `tokens` capped at `capacity`, and consume `1` if `tokens >= 1`. Lazy refill is O(1) with zero idle background threads or timer contention.
**Cross-questions to expect:** Why cap tokens at `capacity`? What happens with `FixedWindow` at minute boundaries?
**Trap:** Spawning a per-user timer thread or forgetting `min(capacity, ...)` so idle users accumulate infinite bursts.

**[Medium] Compare Token Bucket vs Sliding Window Log, and explain how `RateLimiter` avoids both cross-user blocking and cold-start races.**
Token Bucket uses O(1) memory and allows bursts up to `capacity`; Sliding Window Log uses O(max_requests) memory to store every timestamp and enforces exact sliding counts. Putting a dedicated lock on each bucket isolates users from each other, while double-checked locking on `_store_lock` ensures two threads hitting a new `user_id` simultaneously never allocate two separate buckets.
**Cross-questions to expect:** How do you rate-limit by IP, user ID, and API key together? How do you evict stale users?
**Trap:** Wrapping the entire `RateLimiter.allow()` in a single global lock, turning User A's check into User B's latency bottleneck.

**[Hard] Scale this library across 30 teams: distributed Redis Lua vs local-lease overshoot, and fail-open vs fail-closed contracts.**
Move shared state to Redis using an atomic `EVALSHA` Lua script (`HMGET` + refill + `HSET` + `EXPIRE`), costing ~0.3–1 ms RTT inside a datacenter; at 500K req/s, shard across ~8–16 Redis shards, or switch hot keys to **local token leases** (each app server leases batches of tokens every ~500 ms—cutting Redis QPS 100x while accepting small bounded overshoot). Expose a mandatory `FailurePolicy` enum (`FAIL_OPEN` with metrics/alerts for public reads, `FAIL_CLOSED` for `/login` and `/charge`, or `LOCAL_FALLBACK`) so 30 teams share one library without forking it.
**Cross-questions to expect:** Why can't you just `GET` then `SET` in Redis from Python? What happens when `CompositeRateLimiter` rejects on the third check after burning tokens on the first two?
**Trap:** Hardcoding a single global fail-open or fail-closed policy across both public search endpoints and payment/auth endpoints.

## 7. Takeaways & Connections

- **Lazy refill + capacity cap** gives O(1) per-user state with zero background threads.
- **Double-checked locking for creation + per-bucket locks for updates** prevents cold-start duplicate buckets without global contention.
- **Strategy + Composite** decouples throttling math (`TokenBucket`, `SlidingWindowLog`, `FixedWindow`) from multi-dimension composition (IP + user + API key).
- Use **`time.monotonic()`** in single-node implementations and **atomic Lua scripts** when moving state to Redis.

Related: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Design Notification System](../02-frequent-problems/16-design-notification-system.md), [Design High-Contention Counter](../04-advanced-niche/36-design-high-contention-counter.md), [Runnable lab: rate limiters](../../../labs/02_rate_limiters.py), [HLD Rate Limiter](../../../05-hld-problems/01-easy/rate-limiter.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
