"""Lab 01: consistent hashing.

Problem: with `hash(key) % N`, changing N remaps almost every key, so a cache
fleet loses nearly all its contents when one node is added. Consistent hashing
places nodes and keys on the same ring; a key belongs to the next node
clockwise, so only about 1/N of keys move when a node joins or leaves.

This lab implements:
  * HashRing with virtual nodes (vnodes) to smooth out load,
  * rendezvous (highest random weight) hashing,
  * jump consistent hash (Lamping & Veach),
  * a bounded-load variant (Mirrokni et al.) that caps any node at
    ceil(c * average load).
"""
from __future__ import annotations

import bisect
import hashlib
import math
import statistics


def h64(s: str) -> int:
    """Stable 64-bit hash (Python's built-in hash() is salted per process)."""
    return int.from_bytes(hashlib.md5(s.encode()).digest()[:8], "big")


class HashRing:
    def __init__(self, nodes: list[str] | None = None, vnodes: int = 100) -> None:
        self.vnodes = vnodes
        self._points: list[int] = []
        self._owner: dict[int, str] = {}
        self.nodes: set[str] = set()
        for n in nodes or []:
            self.add(n)

    def add(self, node: str) -> None:
        self.nodes.add(node)
        for i in range(self.vnodes):
            p = h64(f"{node}#{i}")
            self._owner[p] = node
            bisect.insort(self._points, p)

    def remove(self, node: str) -> None:
        self.nodes.discard(node)
        for i in range(self.vnodes):
            p = h64(f"{node}#{i}")
            self._owner.pop(p, None)
            idx = bisect.bisect_left(self._points, p)
            if idx < len(self._points) and self._points[idx] == p:
                self._points.pop(idx)

    def get(self, key: str) -> str:
        i = bisect.bisect(self._points, h64(key)) % len(self._points)
        return self._owner[self._points[i]]

    def get_bounded(self, key: str, loads: dict[str, int], cap: int) -> str:
        """Walk clockwise from the key's point until a node under `cap` is found."""
        n = len(self._points)
        start = bisect.bisect(self._points, h64(key))
        for step in range(n):
            node = self._owner[self._points[(start + step) % n]]
            if loads.get(node, 0) < cap:
                return node
        raise RuntimeError("all nodes at capacity")


def rendezvous(key: str, nodes: list[str]) -> str:
    return max(nodes, key=lambda n: h64(f"{n}|{key}"))


def jump_hash(key: int, buckets: int) -> int:
    """Jump consistent hash: O(log N) time, zero memory, buckets numbered 0..N-1."""
    b, j = -1, 0
    key &= 0xFFFFFFFFFFFFFFFF
    while j < buckets:
        b = j
        key = (key * 2862933555777941757 + 1) & 0xFFFFFFFFFFFFFFFF
        j = int((b + 1) * (1 << 31) / ((key >> 33) + 1))
    return b


def keys(n: int) -> list[str]:
    return [f"key-{i}" for i in range(n)]


def moved_fraction(before: dict[str, str], after: dict[str, str]) -> float:
    return sum(before[k] != after[k] for k in before) / len(before)


def load_stddev(assign: dict[str, str], nodes: list[str]) -> float:
    """Std-dev of per-node load as a fraction of the mean (coefficient of variation)."""
    counts = {n: 0 for n in nodes}
    for n in assign.values():
        counts[n] += 1
    vals = list(counts.values())
    return statistics.pstdev(vals) / statistics.mean(vals)


def modulo_move_fraction(n_keys: int, n_nodes: int) -> float:
    ks = keys(n_keys)
    a = {k: h64(k) % n_nodes for k in ks}
    b = {k: h64(k) % (n_nodes + 1) for k in ks}
    return sum(a[k] != b[k] for k in ks) / n_keys


def ring_move_fraction(n_keys: int, n_nodes: int, vnodes: int, remove: bool = False) -> float:
    names = [f"node-{i}" for i in range(n_nodes)]
    ks = keys(n_keys)
    ring = HashRing(names, vnodes)
    before = {k: ring.get(k) for k in ks}
    if remove:
        ring.remove(names[0])
    else:
        ring.add("node-new")
    after = {k: ring.get(k) for k in ks}
    return moved_fraction(before, after)


def bounded_load_assign(n_keys: int, n_nodes: int, vnodes: int, c: float) -> dict[str, int]:
    names = [f"node-{i}" for i in range(n_nodes)]
    ring = HashRing(names, vnodes)
    cap = math.ceil(c * n_keys / n_nodes)
    loads: dict[str, int] = {n: 0 for n in names}
    for k in keys(n_keys):
        loads[ring.get_bounded(k, loads, cap)] += 1
    return loads


if __name__ == "__main__":
    N, K = 10, 20000
    print(f"Keys moved when going from {N} to {N + 1} nodes (ideal = {1 / (N + 1):.3f})")
    print(f"  modulo hashing     : {modulo_move_fraction(K, N):.3f}")
    print(f"  ring, 200 vnodes   : {ring_move_fraction(K, N, 200):.3f}")
    names = [f"node-{i}" for i in range(N)]
    r1 = {k: rendezvous(k, names) for k in keys(K)}
    r2 = {k: rendezvous(k, names + ["node-new"]) for k in keys(K)}
    print(f"  rendezvous         : {moved_fraction(r1, r2):.3f}")
    j1 = {k: str(jump_hash(h64(k), N)) for k in keys(K)}
    j2 = {k: str(jump_hash(h64(k), N + 1)) for k in keys(K)}
    print(f"  jump hash          : {moved_fraction(j1, j2):.3f}")
    print(f"Removing a node (ring, 200 vnodes, ideal = {1 / N:.3f}): {ring_move_fraction(K, N, 200, True):.3f}")

    print("\nLoad imbalance (std-dev / mean) vs vnodes per node")
    for v in (1, 10, 50, 200, 1000):
        ring = HashRing(names, v)
        print(f"  vnodes={v:<5d} cv={load_stddev({k: ring.get(k) for k in keys(K)}, names):.3f}")

    print("\nBounded load, 1 vnode per node (hot spots without a cap)")
    for c in (1.05, 1.25, 10.0):
        loads = bounded_load_assign(K, N, 1, c)
        print(f"  c={c:<5} max/avg={max(loads.values()) / (K / N):.2f}")
