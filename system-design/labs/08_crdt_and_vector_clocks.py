"""Lab 08: vector clocks and CRDTs.

Vector clocks decide whether two events are ordered (happens-before) or
concurrent. CRDTs (conflict-free replicated data types) make concurrent
updates merge without coordination because `merge` is a join on a semilattice:
  commutative:  merge(a, b) == merge(b, a)
  associative:  merge(merge(a, b), c) == merge(a, merge(b, c))
  idempotent:   merge(a, a) == a
Implemented: VectorClock, GCounter, PNCounter, ORSet, LWWRegister.
All merges return new objects; `value()` is the observable state and `state()`
is a comparable snapshot used by tests.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class VectorClock:
    c: tuple[tuple[str, int], ...] = ()

    def _d(self) -> dict[str, int]:
        return dict(self.c)

    def tick(self, node: str) -> "VectorClock":
        d = self._d()
        d[node] = d.get(node, 0) + 1
        return VectorClock(tuple(sorted(d.items())))

    def merge(self, other: "VectorClock") -> "VectorClock":
        a, b = self._d(), other._d()
        return VectorClock(tuple(sorted((k, max(a.get(k, 0), b.get(k, 0))) for k in a.keys() | b.keys())))

    def happens_before(self, other: "VectorClock") -> bool:
        a, b = self._d(), other._d()
        return all(v <= b.get(k, 0) for k, v in a.items()) and a != b

    def concurrent(self, other: "VectorClock") -> bool:
        return self.c != other.c and not self.happens_before(other) and not other.happens_before(self)


@dataclass
class GCounter:
    counts: dict[str, int] = field(default_factory=dict)

    def inc(self, node: str, n: int = 1) -> "GCounter":
        d = dict(self.counts)
        d[node] = d.get(node, 0) + n
        return GCounter(d)

    def merge(self, o: "GCounter") -> "GCounter":
        return GCounter({k: max(self.counts.get(k, 0), o.counts.get(k, 0)) for k in self.counts.keys() | o.counts.keys()})

    def value(self) -> int:
        return sum(self.counts.values())

    def state(self):
        return tuple(sorted((k, v) for k, v in self.counts.items() if v))


@dataclass
class PNCounter:
    p: GCounter = field(default_factory=GCounter)
    n: GCounter = field(default_factory=GCounter)

    def inc(self, node: str, k: int = 1) -> "PNCounter":
        return PNCounter(self.p.inc(node, k), self.n)

    def dec(self, node: str, k: int = 1) -> "PNCounter":
        return PNCounter(self.p, self.n.inc(node, k))

    def merge(self, o: "PNCounter") -> "PNCounter":
        return PNCounter(self.p.merge(o.p), self.n.merge(o.n))

    def value(self) -> int:
        return self.p.value() - self.n.value()

    def state(self):
        return (self.p.state(), self.n.state())


@dataclass
class ORSet:
    """Observed-remove set: add wins over a concurrent remove of an unseen add.

    Each add creates a unique tag (node, counter). Remove tombstones only the
    tags it has observed.
    """
    adds: frozenset = frozenset()       # {(elem, tag)}
    removes: frozenset = frozenset()    # {(elem, tag)}

    def add(self, elem, node: str) -> "ORSet":
        n = 1 + max((t[1] for _, t in self.adds if t[0] == node), default=0)
        return ORSet(self.adds | {(elem, (node, n))}, self.removes)

    def remove(self, elem) -> "ORSet":
        seen = {(e, t) for e, t in self.adds if e == elem}
        return ORSet(self.adds, self.removes | seen)

    def merge(self, o: "ORSet") -> "ORSet":
        return ORSet(self.adds | o.adds, self.removes | o.removes)

    def value(self) -> frozenset:
        return frozenset(e for e, t in self.adds if (e, t) not in self.removes)

    def state(self):
        return (self.adds, self.removes)


@dataclass(frozen=True)
class LWWRegister:
    val: object = None
    ts: float = 0.0
    node: str = ""        # tie-break so merge is deterministic

    def set(self, val, ts: float, node: str) -> "LWWRegister":
        return self.merge(LWWRegister(val, ts, node))

    def merge(self, o: "LWWRegister") -> "LWWRegister":
        return o if (o.ts, o.node) > (self.ts, self.node) else self

    def value(self):
        return self.val

    def state(self):
        return (self.val, self.ts, self.node)


def check_merge_laws(a, b, c) -> dict[str, bool]:
    return {
        "commutative": a.merge(b).state() == b.merge(a).state(),
        "associative": a.merge(b).merge(c).state() == a.merge(b.merge(c)).state(),
        "idempotent": a.merge(a).state() == a.state(),
    }


if __name__ == "__main__":
    a = VectorClock().tick("A")
    b = a.tick("B")                    # B saw A's event
    c = a.tick("C")                    # C also saw A's event, independently of B
    print("vector clocks")
    print(f"  A -> B happens-before: {a.happens_before(b)}")
    print(f"  B vs C concurrent    : {b.concurrent(c)}")
    print(f"  merged               : {dict(b.merge(c).c)}")

    g1 = GCounter().inc("n1", 3)
    g2 = GCounter().inc("n2", 2)
    print(f"\nG-Counter merge: {g1.merge(g2).value()} (3 + 2)")

    p1 = PNCounter().inc("n1", 5).dec("n1", 1)
    p2 = PNCounter().dec("n2", 2)
    print(f"PN-Counter merge: {p1.merge(p2).value()} (5 - 1 - 2)")

    base = ORSet().add("x", "n1")
    r1 = base.remove("x")              # replica 1 removes x
    r2 = base.add("x", "n2")           # replica 2 concurrently re-adds x
    print(f"OR-Set: remove vs concurrent add -> {set(r1.merge(r2).value())} (add wins)")

    l1 = LWWRegister().set("red", 10.0, "n1")
    l2 = LWWRegister().set("blue", 12.0, "n2")
    print(f"LWW-Register: {l1.merge(l2).value()} (latest timestamp wins, older write silently lost)")

    print("\nmerge laws on sample states")
    for name, (x, y, z) in {
        "GCounter": (g1, g2, GCounter().inc("n1", 1).inc("n3", 4)),
        "PNCounter": (p1, p2, PNCounter().inc("n3", 7)),
        "ORSet": (base, r1, r2),
        "LWWRegister": (l1, l2, LWWRegister().set("green", 11.0, "n3")),
    }.items():
        print(f"  {name:<12} {check_merge_laws(x, y, z)}")
