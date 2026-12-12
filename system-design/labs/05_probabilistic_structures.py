"""Lab 05: probabilistic data structures.

  * BloomFilter: no false negatives; false-positive rate (FPR) about
    (1 - e^(-kn/m))^k. Optimal m = -n ln p / (ln 2)^2 and k = (m/n) ln 2.
  * CountMinSketch: frequency estimates that never undercount; error
    <= eps*N with probability 1-delta for width ceil(e/eps), depth ceil(ln 1/delta).
    A small heap-less top-k tracker finds heavy hitters.
  * HyperLogLog: distinct count in m=2^b one-byte registers with standard
    error about 1.04/sqrt(m).
"""
from __future__ import annotations

import hashlib
import math
import random


def h64(data: str, seed: int = 0) -> int:
    d = hashlib.blake2b(data.encode(), digest_size=8, salt=seed.to_bytes(8, "big")).digest()
    return int.from_bytes(d, "big")


def bloom_optimal(n: int, p: float) -> tuple[int, int]:
    m = math.ceil(-n * math.log(p) / (math.log(2) ** 2))
    k = max(1, round(m / n * math.log(2)))
    return m, k


def bloom_theoretical_fpr(m: int, k: int, n: int) -> float:
    return (1 - math.exp(-k * n / m)) ** k


class BloomFilter:
    def __init__(self, n: int, p: float) -> None:
        self.m, self.k = bloom_optimal(n, p)
        self.bits = bytearray((self.m + 7) // 8)

    def _idx(self, item: str):
        # Kirsch-Mitzenmacher double hashing: g_i = h1 + i*h2
        h1, h2 = h64(item, 1), h64(item, 2) | 1
        return ((h1 + i * h2) % self.m for i in range(self.k))

    def add(self, item: str) -> None:
        for i in self._idx(item):
            self.bits[i >> 3] |= 1 << (i & 7)

    def __contains__(self, item: str) -> bool:
        return all(self.bits[i >> 3] >> (i & 7) & 1 for i in self._idx(item))


class CountMinSketch:
    def __init__(self, eps: float = 0.001, delta: float = 0.01) -> None:
        self.w = math.ceil(math.e / eps)
        self.d = math.ceil(math.log(1 / delta))
        self.t = [[0] * self.w for _ in range(self.d)]
        self.total = 0
        self.top: dict[str, int] = {}
        self.top_k = 0

    def add(self, item: str, c: int = 1) -> None:
        self.total += c
        for r in range(self.d):
            self.t[r][h64(item, r) % self.w] += c
        if self.top_k:
            est = self.estimate(item)
            if item in self.top or len(self.top) < self.top_k:
                self.top[item] = est
            else:
                lo = min(self.top, key=self.top.get)
                if est > self.top[lo]:
                    del self.top[lo]
                    self.top[item] = est

    def estimate(self, item: str) -> int:
        return min(self.t[r][h64(item, r) % self.w] for r in range(self.d))

    def heavy_hitters(self) -> list[tuple[str, int]]:
        return sorted(self.top.items(), key=lambda kv: -kv[1])


class HyperLogLog:
    def __init__(self, b: int = 12) -> None:
        self.b, self.m = b, 1 << b
        self.reg = [0] * self.m
        self.alpha = 0.7213 / (1 + 1.079 / self.m)

    def add(self, item: str) -> None:
        x = h64(item, 7)
        idx = x >> (64 - self.b)
        rest = x & ((1 << (64 - self.b)) - 1)
        rank = (64 - self.b) - rest.bit_length() + 1   # position of leftmost 1-bit
        self.reg[idx] = max(self.reg[idx], rank)

    def count(self) -> float:
        est = self.alpha * self.m * self.m / sum(2.0 ** -r for r in self.reg)
        zeros = self.reg.count(0)
        if est <= 2.5 * self.m and zeros:
            return self.m * math.log(self.m / zeros)   # small-range correction
        return est

    def std_error(self) -> float:
        return 1.04 / math.sqrt(self.m)


def measure_bloom_fpr(n: int, p: float, probes: int = 20000) -> tuple[float, float]:
    bf = BloomFilter(n, p)
    for i in range(n):
        bf.add(f"in-{i}")
    fp = sum(f"out-{i}" in bf for i in range(probes))
    return fp / probes, bloom_theoretical_fpr(bf.m, bf.k, n)


if __name__ == "__main__":
    n = 10000
    for p in (0.1, 0.01, 0.001):
        m, k = bloom_optimal(n, p)
        meas, theo = measure_bloom_fpr(n, p)
        print(f"Bloom n={n} target={p:<6} m={m} ({m / n:.1f} bits/item) k={k} "
              f"measured={meas:.4f} theory={theo:.4f}")

    rng = random.Random(0)
    cms = CountMinSketch(eps=0.002, delta=0.01)
    cms.top_k = 5
    stream = rng.choices(range(2000), weights=[1 / (i + 1) for i in range(2000)], k=50000)
    truth: dict[str, int] = {}
    for x in stream:
        s = f"item-{x}"
        truth[s] = truth.get(s, 0) + 1
        cms.add(s)
    print(f"\nCount-Min w={cms.w} d={cms.d}, N={cms.total}; heavy hitters (est vs true)")
    for item, est in cms.heavy_hitters():
        print(f"  {item:<10} est={est:<6} true={truth[item]}")

    print("\nHyperLogLog (b=12, 4096 registers)")
    hll = HyperLogLog(12)
    for i in range(100000):
        hll.add(f"user-{i}")
    est = hll.count()
    print(f"  true=100000 est={est:.0f} err={abs(est - 100000) / 100000:.3%} (std err ~{hll.std_error():.3%})")
