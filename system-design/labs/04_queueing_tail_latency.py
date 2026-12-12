"""Lab 04: queueing theory and tail latency.

Closed forms vs simulation:
  * M/M/1: mean time in system W = 1/(mu - lambda); response time is
    exponential with rate (mu - lambda), so p-quantile = -ln(1-p)/(mu-lambda).
  * M/M/c: Erlang C gives the probability an arrival must wait; mean wait
    Wq = C(c, a) / (c*mu - lambda).
  * Discrete-event simulation (FCFS, c servers) to check the formulas.
  * Fan-out amplification: a request touching N backends is slow if any one
    is slow: P(slow) = 1 - (1 - p)^N.
  * Hedging: send a duplicate after a delay, take the first response.
"""
from __future__ import annotations

import heapq
import math
import random


def mm1_mean_time(lam: float, mu: float) -> float:
    assert lam < mu
    return 1 / (mu - lam)


def mm1_quantile(lam: float, mu: float, q: float) -> float:
    return -math.log(1 - q) / (mu - lam)


def erlang_c(c: int, a: float) -> float:
    """P(wait) for M/M/c with offered load a = lambda/mu (requires a < c)."""
    assert a < c
    term, s = 1.0, 1.0
    for k in range(1, c):
        term *= a / k
        s += term
    top = term * a / c * (c / (c - a))     # a^c / c! * c/(c-a)
    return top / (s + top)


def mmc_mean_wait(lam: float, mu: float, c: int) -> float:
    return erlang_c(c, lam / mu) / (c * mu - lam)


def simulate_queue(lam: float, mu: float, c: int, n: int, seed: int = 0) -> list[float]:
    """FCFS M/M/c; returns per-request response times (wait + service)."""
    rng = random.Random(seed)
    free = [0.0] * c          # time each server becomes free
    heapq.heapify(free)
    t = 0.0
    out = []
    for _ in range(n):
        t += rng.expovariate(lam)
        start = max(t, heapq.heappop(free))
        done = start + rng.expovariate(mu)
        heapq.heappush(free, done)
        out.append(done - t)
    return out


def percentile(xs: list[float], q: float) -> float:
    s = sorted(xs)
    return s[min(len(s) - 1, int(q * len(s)))]


def fanout_slow_prob(p: float, n: int) -> float:
    return 1 - (1 - p) ** n


def backend_latency(rng: random.Random, p_slow: float = 0.01, fast: float = 10.0, slow: float = 500.0) -> float:
    base = rng.expovariate(1 / fast)
    return base + (slow if rng.random() < p_slow else 0.0)


def simulate_fanout(n_backends: int, trials: int, seed: int = 0, p_slow: float = 0.01,
                    hedge_after: float | None = None) -> list[float]:
    """Latency of a request = max over backends. Optional hedge duplicate after `hedge_after` ms."""
    rng = random.Random(seed)
    out = []
    for _ in range(trials):
        worst = 0.0
        for _ in range(n_backends):
            lat = backend_latency(rng, p_slow)
            if hedge_after is not None and lat > hedge_after:
                lat = min(lat, hedge_after + backend_latency(rng, p_slow))
            worst = max(worst, lat)
        out.append(worst)
    return out


if __name__ == "__main__":
    mu = 10.0
    print("M/M/1, mu=10/s: formula vs simulation (mean, p99 in seconds)")
    print(f"{'rho':>5} {'W theory':>9} {'W sim':>8} {'p99 th':>8} {'p99 sim':>8}")
    for rho in (0.5, 0.7, 0.9, 0.95):
        lam = rho * mu
        r = simulate_queue(lam, mu, 1, 200_000, seed=1)
        print(f"{rho:>5} {mm1_mean_time(lam, mu):>9.3f} {sum(r) / len(r):>8.3f} "
              f"{mm1_quantile(lam, mu, 0.99):>8.3f} {percentile(r, 0.99):>8.3f}")

    print("\nM/M/c at 80% utilization per server (mu=10/s): pooling helps")
    for c in (1, 2, 4, 8):
        lam = 0.8 * c * mu
        print(f"  c={c}: P(wait)={erlang_c(c, lam / mu):.3f}  Wq={mmc_mean_wait(lam, mu, c) * 1000:.1f} ms")

    print("\nFan-out: P(request hits a slow backend), p=1% per backend")
    for n in (1, 10, 100, 500):
        print(f"  N={n:<4} {fanout_slow_prob(0.01, n):.3f}")

    print("\nFan-out of 20, simulated latency in ms (p_slow=1%)")
    for label, h in (("no hedge", None), ("hedge@30ms", 30.0)):
        r = simulate_fanout(20, 5000, seed=3, hedge_after=h)
        print(f"  {label:<11} p50={percentile(r, .5):6.1f}  p99={percentile(r, .99):6.1f}")
