"""Lab 03: cache eviction policies and cache stampedes.

Part 1: LRU, LFU and a TTL cache with jitter, compared on a Zipf workload.
Part 2: a hot key expires while many clients are asking for it. Without
protection every client misses and hits the origin. Three mitigations:
  * single-flight (request coalescing): one client recomputes, others wait,
  * XFetch (probabilistic early expiration, Vattani et al.): each reader
    refreshes early with probability rising as expiry nears,
  * TTL jitter: spread expirations of many keys (shown in the TTL cache).
Everything runs on a simulated clock with seeded randomness.
"""
from __future__ import annotations

import math
import random
from collections import OrderedDict, defaultdict
from typing import Callable


class LRUCache:
    def __init__(self, capacity: int) -> None:
        self.cap = capacity
        self.d: OrderedDict[object, object] = OrderedDict()

    def get(self, k):
        if k in self.d:
            self.d.move_to_end(k)
            return self.d[k]
        return None

    def put(self, k, v) -> None:
        self.d[k] = v
        self.d.move_to_end(k)
        if len(self.d) > self.cap:
            self.d.popitem(last=False)


class LFUCache:
    """LFU with LRU tie-break; O(1) per op via frequency buckets."""

    def __init__(self, capacity: int) -> None:
        self.cap = capacity
        self.vals: dict[object, object] = {}
        self.freq: dict[object, int] = {}
        self.buckets: defaultdict[int, OrderedDict] = defaultdict(OrderedDict)
        self.min_freq = 0

    def _touch(self, k) -> None:
        f = self.freq[k]
        del self.buckets[f][k]
        if not self.buckets[f] and self.min_freq == f:
            self.min_freq += 1
        self.freq[k] = f + 1
        self.buckets[f + 1][k] = None

    def get(self, k):
        if k not in self.vals:
            return None
        self._touch(k)
        return self.vals[k]

    def put(self, k, v) -> None:
        if self.cap == 0:
            return
        if k in self.vals:
            self.vals[k] = v
            self._touch(k)
            return
        if len(self.vals) >= self.cap:
            victim, _ = self.buckets[self.min_freq].popitem(last=False)
            del self.vals[victim], self.freq[victim]
        self.vals[k], self.freq[k] = v, 1
        self.buckets[1][k] = None
        self.min_freq = 1


class TTLCache:
    """Entries expire at now + ttl * (1 + U(-jitter, +jitter))."""

    def __init__(self, ttl: float, now: Callable[[], float], jitter: float = 0.0,
                 rng: random.Random | None = None) -> None:
        self.ttl, self.now, self.jitter = ttl, now, jitter
        self.rng = rng or random.Random(0)
        self.d: dict[object, tuple[object, float]] = {}

    def put(self, k, v) -> float:
        exp = self.now() + self.ttl * (1 + self.rng.uniform(-self.jitter, self.jitter))
        self.d[k] = (v, exp)
        return exp

    def get(self, k):
        item = self.d.get(k)
        if item is None or item[1] <= self.now():
            self.d.pop(k, None)
            return None
        return item[0]


def zipf_keys(n_items: int, n_requests: int, s: float, rng: random.Random) -> list[int]:
    weights = [1 / (i + 1) ** s for i in range(n_items)]
    return rng.choices(range(n_items), weights=weights, k=n_requests)


def hit_rate(cache, workload: list[int]) -> float:
    hits = 0
    for k in workload:
        if cache.get(k) is not None:
            hits += 1
        else:
            cache.put(k, k)
    return hits / len(workload)


def ttl_expiry_spread(n_keys: int, ttl: float, jitter: float, seed: int = 0) -> int:
    """Number of distinct whole-second expiry buckets for keys inserted at t=0."""
    t = [0.0]
    c = TTLCache(ttl, lambda: t[0], jitter, random.Random(seed))
    return len({int(c.put(i, i)) for i in range(n_keys)})


def simulate_stampede(strategy: str, *, duration: float = 60.0,
                      ttl: float = 10.0, fetch_time: float = 0.5, beta: float = 1.0,
                      req_rate: float = 20.0, seed: int = 0) -> int:
    """Count origin fetches for one hot key under steady Poisson-ish traffic.

    strategy: 'naive' | 'single_flight' | 'xfetch'.
    A fetch takes `fetch_time`; during it, naive clients all miss and each
    calls the origin, single_flight clients wait for the one in-flight call.
    """
    rng = random.Random(seed)
    t = 0.0
    expiry = -1.0          # cached value valid until `expiry`
    fetch_done = -1.0      # in-flight fetch finishes at this time
    origin_hits = 0
    while t < duration:
        t += rng.expovariate(req_rate)
        if t >= duration:
            break
        if fetch_done > t:  # a refresh is in flight
            if strategy == "naive" and expiry <= t:
                origin_hits += 1   # every missing client goes to the origin
            continue
        if fetch_done >= 0 and fetch_done <= t and expiry < fetch_done:
            expiry = fetch_done + ttl
        need = expiry <= t
        if strategy == "xfetch" and not need:
            # refresh early with prob rising as expiry approaches (delta = fetch_time)
            need = t - fetch_time * beta * math.log(1 - rng.random()) >= expiry
        if need:
            origin_hits += 1
            fetch_done = t + fetch_time
            if strategy == "xfetch" and expiry > t:
                expiry = max(expiry, fetch_done + ttl)  # old value keeps serving meanwhile
                fetch_done = -1.0
            elif strategy == "xfetch":
                expiry = fetch_done + ttl
                fetch_done = -1.0
    return origin_hits


def stampede_burst(strategy: str, clients: int = 200, fetch_time: float = 0.5, seed: int = 0) -> int:
    """`clients` arrive uniformly during the `fetch_time` after the key expires."""
    rng = random.Random(seed)
    arrivals = sorted(rng.uniform(0, fetch_time) for _ in range(clients))
    if strategy == "naive":
        return len(arrivals)          # all miss before the first fetch completes
    return 1                          # single-flight: only the first goes through


if __name__ == "__main__":
    rng = random.Random(42)
    work = zipf_keys(10_000, 100_000, 1.1, rng)
    print("Zipf(s=1.1) workload, 10k items, 100k requests")
    for cap in (100, 500, 2000):
        print(f"  capacity {cap:<5} LRU {hit_rate(LRUCache(cap), work):.3f}   LFU {hit_rate(LFUCache(cap), work):.3f}")

    print("\nTTL jitter: 1000 keys, ttl=60s -> distinct expiry seconds")
    print(f"  no jitter: {ttl_expiry_spread(1000, 60, 0.0)}   20% jitter: {ttl_expiry_spread(1000, 60, 0.2)}")

    print("\nExpiry burst, 200 clients arrive during a 0.5s refresh -> origin hits")
    print(f"  naive: {stampede_burst('naive')}   single-flight: {stampede_burst('single_flight')}")

    print("\nSteady traffic, 60s, ttl 10s, fetch 0.5s, 20 req/s -> origin hits")
    for s in ("naive", "single_flight", "xfetch"):
        print(f"  {s:<14} {simulate_stampede(s)}")
