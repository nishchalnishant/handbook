"""Lab 02: rate limiting algorithms with an injectable clock.

Five classic limiters, all exposing `allow(n=1) -> bool` and driven by a
`Clock` so tests and demos are deterministic (no sleeping).

  * TokenBucket: refill at `rate`/s up to `capacity`; allows bursts.
  * LeakyBucket: queue drains at a constant rate; smooths output.
  * FixedWindow: counter per aligned window; cheap, but allows 2x bursts
    across a window boundary.
  * SlidingWindowLog: stores every timestamp; exact, O(limit) memory.
  * SlidingWindowCounter: weights the previous window by its overlap;
    approximate, O(1) memory.
"""
from __future__ import annotations

from collections import deque


class Clock:
    def __init__(self, t: float = 0.0) -> None:
        self.t = t

    def now(self) -> float:
        return self.t

    def advance(self, dt: float) -> None:
        self.t += dt


class TokenBucket:
    def __init__(self, rate: float, capacity: float, clock: Clock) -> None:
        self.rate, self.capacity, self.clock = rate, capacity, clock
        self.tokens = capacity
        self.last = clock.now()

    def allow(self, n: float = 1) -> bool:
        now = self.clock.now()
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens >= n:
            self.tokens -= n
            return True
        return False


class LeakyBucket:
    """Leaky bucket as a meter: water level drains at `rate`, requests add 1."""

    def __init__(self, rate: float, capacity: float, clock: Clock) -> None:
        self.rate, self.capacity, self.clock = rate, capacity, clock
        self.level = 0.0
        self.last = clock.now()

    def allow(self, n: float = 1) -> bool:
        now = self.clock.now()
        self.level = max(0.0, self.level - (now - self.last) * self.rate)
        self.last = now
        if self.level + n <= self.capacity:
            self.level += n
            return True
        return False


class FixedWindow:
    def __init__(self, limit: int, window: float, clock: Clock) -> None:
        self.limit, self.window, self.clock = limit, window, clock
        self.win_id = -1
        self.count = 0

    def allow(self, n: int = 1) -> bool:
        wid = int(self.clock.now() // self.window)
        if wid != self.win_id:
            self.win_id, self.count = wid, 0
        if self.count + n <= self.limit:
            self.count += n
            return True
        return False


class SlidingWindowLog:
    def __init__(self, limit: int, window: float, clock: Clock) -> None:
        self.limit, self.window, self.clock = limit, window, clock
        self.log: deque[float] = deque()

    def allow(self, n: int = 1) -> bool:
        now = self.clock.now()
        while self.log and self.log[0] <= now - self.window:
            self.log.popleft()
        if len(self.log) + n <= self.limit:
            self.log.extend([now] * n)
            return True
        return False


class SlidingWindowCounter:
    def __init__(self, limit: int, window: float, clock: Clock) -> None:
        self.limit, self.window, self.clock = limit, window, clock
        self.win_id = -1
        self.curr = 0
        self.prev = 0

    def allow(self, n: int = 1) -> bool:
        now = self.clock.now()
        wid = int(now // self.window)
        if wid != self.win_id:
            self.prev = self.curr if wid == self.win_id + 1 else 0
            self.curr, self.win_id = 0, wid
        frac = (now % self.window) / self.window
        estimate = self.prev * (1 - frac) + self.curr
        if estimate + n <= self.limit:
            self.curr += n
            return True
        return False


def count_allowed(limiter, clock: Clock, times: list[float]) -> int:
    ok = 0
    for t in times:
        clock.t = t
        ok += limiter.allow()
    return ok


def boundary_burst(limit: int = 10, window: float = 1.0) -> dict[str, int]:
    """Send `limit` requests just before and `limit` just after the boundary at t=1.0.

    A correct limiter should allow about `limit` requests in any 1s span.
    Fixed window allows 2*limit inside ~0.1s.
    """
    times = [0.95 + i * 0.001 for i in range(limit)] + [1.00 + i * 0.001 for i in range(limit)]
    out: dict[str, int] = {}
    for name, make in {
        "fixed_window": lambda c: FixedWindow(limit, window, c),
        "sliding_log": lambda c: SlidingWindowLog(limit, window, c),
        "sliding_counter": lambda c: SlidingWindowCounter(limit, window, c),
        "token_bucket": lambda c: TokenBucket(limit / window, limit, c),
        "leaky_bucket": lambda c: LeakyBucket(limit / window, limit, c),
    }.items():
        clock = Clock()
        out[name] = count_allowed(make(clock), clock, times)
    return out


if __name__ == "__main__":
    print("20 requests squeezed into 0.06s around a window boundary, limit 10/s")
    for name, n in boundary_burst().items():
        print(f"  {name:<16} allowed {n:>2} of 20")

    clock = Clock()
    tb = TokenBucket(rate=5, capacity=10, clock=clock)
    burst = sum(tb.allow() for _ in range(15))
    clock.advance(1.0)
    after = sum(tb.allow() for _ in range(15))
    print(f"\nToken bucket (5/s, cap 10): burst allowed {burst}, then {after} after 1s refill")
