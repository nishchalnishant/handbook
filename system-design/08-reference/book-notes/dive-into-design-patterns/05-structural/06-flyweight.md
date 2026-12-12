---
module: "System Design / Reference"
topic: "Flyweight"
subtopic: "Intrinsic vs extrinsic state, shared immutable objects"
difficulty: "advanced"
tags: ["system-design", "08-reference", "design-patterns", "structural", "flyweight"]
status: "unread"
---

# Flyweight

**The point.** When you need a huge number of similar objects and RAM is the constraint, split each object's state into a part that is identical across many objects (store once, share) and a part that is unique (pass in when needed). It is a memory optimization, so reach for it only after measuring.

## Problem it solves

A map renderer holds 2 million tree markers. Each stores species name, a 4 KB sprite, and a texture (shared by only a few dozen species), plus an x/y position (truly unique).

## Intrinsic vs extrinsic

- **Intrinsic state:** constant, context-independent (species, sprite). Lives in the flyweight and must be immutable, since many holders share it.
- **Extrinsic state:** varies per use (x, y). Stored by the client or computed, and passed into methods.
- A **flyweight factory** keeps a pool keyed by intrinsic state and returns an existing instance when one matches.

## Memory arithmetic

- Naive: 2,000,000 markers x (4,096 B sprite + 16 B position) is about 8.2 GB.
- With 40 species: 40 x 4,096 B of shared sprites is about 160 KB. Each marker keeps a pointer (8 B) plus 16 B position: 2,000,000 x 24 B = 48 MB.
- Total about 48 MB, roughly 170x smaller. The savings come from `N x shared_bytes` collapsing to `distinct_kinds x shared_bytes`.

## Minimal example

```python
class TreeType:                      # flyweight, immutable
    def __init__(self, species: str, sprite: bytes):
        self.species, self.sprite = species, sprite
    def draw(self, x: int, y: int): print(self.species, x, y)

class TreeFactory:
    _pool: dict[str, TreeType] = {}
    @classmethod
    def get(cls, species: str) -> TreeType:
        if species not in cls._pool:
            cls._pool[species] = TreeType(species, b"\0" * 4096)
        return cls._pool[species]

forest = [(TreeFactory.get("oak"), i, i) for i in range(1000)]
for t, x, y in forest[:2]:
    t.draw(x, y)
```

## Tradeoffs

- Large RAM savings when counts are high and shared fraction is large.
- Trades memory for CPU (looking up or recomputing extrinsic state) and code clarity; the state split is awkward.
- Flyweights must be immutable and, in threaded code, the pool needs synchronization.

**When not to use it:** few objects, mostly unique state, or no memory pressure. Familiar real cases: Java's `Integer.valueOf` cache and interned strings.

**Differs from Singleton:** one shared instance of a class versus many shared instances keyed by state. **Differs from Prototype:** Prototype clones to make independent copies; Flyweight avoids copies.

## Where this shows up in the handbook

- Lesson: [Flyweight pattern](../../../../06-lld/03-design-patterns/02-structural/flyweight-pattern.md)
- Previous: [Facade](05-facade.md). Next: [Proxy](07-proxy.md)
