---
module: "System Design / Low-Level Design"
topic: "Flyweight Pattern"
subtopic: "Minimizing RAM footprint by sharing immutable intrinsic state across millions of contexts carrying extrinsic state"
prerequisites: ["../../02-solid-principles/01-single-responsibility.md", "../01-creational/factory-pattern.md"]
difficulty: "intermediate"
tags: ["lld", "design-patterns", "structural", "flyweight", "memory-optimization", "immutability"]
status: "unread"
---

# Flyweight Pattern

```mermaid
classDiagram
    class TreeType {
        -String name
        -String color
        -byte[] texture
        +draw(int x, int y)
    }
    class Tree {
        -int x
        -int y
        -TreeType type
        +draw()
    }
    class TreeFactory {
        -Map~String, TreeType~ cache$
        +getTreeType(String name, String color, byte[] texture)$ TreeType
    }
    class Forest {
        -List~Tree~ trees
        +plantTree(int x, int y, String name, String color, byte[] texture)
        +draw()
    }
    Tree o-- TreeType : "shares immutable intrinsic state"
    TreeFactory o-- TreeType : "pools"
    Forest --> Tree : "owns 1M extrinsic instances"
    Forest ..> TreeFactory : "uses"
```

## 1. The Problem & Intuition

You are rendering a 2D map or forest with 1,000,000 `Tree` objects. Each tree carries `type` (`Oak`, `Pine`, `Birch`), a 50 KB bark/leaf `texture`, `color`, and coordinates `(x, y)`. Storing every field directly inside each `Tree` object copies the 50 KB texture a million times:

```java
for (int i = 0; i < 1_000_000; i++) {
    trees.add(new Tree("Oak", loadTexture("oak.png"), "green", x, y));
}
// 1,000,000 x 50 KB = 50 GB RAM -> OutOfMemoryError
```

Three things break immediately. Duplicating identical textures exhausts RAM (50 GB for 1M trees). Garbage collection pauses spike scanning 1M heavy heap allocations. And loading/parsing `oak.png` repeatedly burns CPU and I/O at startup.

The **Flyweight pattern** collapses memory from `O(instances * heavy_state)` to `O(distinct_types * heavy_state + instances * tiny_coords)` by splitting every object's state into **intrinsic** (shared, immutable) state stored once in a pooled flyweight (`TreeType`) and **extrinsic** (unique, per-instance) state (`x, y`) passed in at draw time.

## 2. First-Principles Mechanics

Four participants carry the pattern:

- **Flyweight (`TreeType`, font `CharacterGlyph`)**: stores immutable **intrinsic state** (`name`, `color`, `50 KB texture`) that never depends on where the object is used.
- **Flyweight Factory (`TreeFactory`)**: caches flyweights in a `Map<Key, Flyweight>` (or `computeIfAbsent`), guaranteeing identical intrinsic keys share the exact same instance.
- **Context (`Tree`)**: stores only unique **extrinsic state** (`x`, `y`, `health`) plus a pointer to the shared `TreeType`.
- **Client (`Forest`)**: creates contexts via `TreeFactory` and passes extrinsic coordinates into `treeType.draw(x, y)`.

### Why immutability is non-negotiable

Because 1,000,000 `Tree` instances share one `TreeType` reference, mutating `treeType.color = "red"` on one tree silently turns the entire forest red. Flyweights **must be immutable**.

Real-world & JDK examples:

- **Java `String` pool & `Integer.valueOf(-128..127)`**: identical string literals and boxed integers in `-128..127` return cached flyweights—which is why `Integer.valueOf(100) == Integer.valueOf(100)` is `true` while `Integer.valueOf(200) == Integer.valueOf(200)` is `false`!
- **Text editors (Word / VS Code)**: 500,000 characters on a document reuse ~100 shared `(font, size, bold)` glyph flyweights while each character cell holds only `(char_code, row, col)`.
- **Google Maps / Uber**: 10,000 car/restaurant map pins share 10 cached icon bitmaps; only `(lat, lng, heading)` are per-pin extrinsic fields.

## 3. Worked Numerical / Trace Example

Compare memory for `N = 1,000,000` trees across `K = 3` species (`Oak`, `Pine`, `Birch`), each with a `50 KB` texture:

| Design | Shared Intrinsic Memory | Per-Instance Memory | Total RAM |
|---|---|---|---|
| Naive (`Tree` owns texture) | `0` | `1,000,000 x ~50 KB` | **~50 GB (crash)** |
| **Flyweight** (`3 TreeType` + `1M Tree`) | `3 x 50 KB = 150 KB` | `1,000,000 x ~24 bytes` (`x, y, ref + header`) | **~24 MB (~99.95% saved)** |

**Call trace (`forest.plantTree(10, 20, "Oak", "Green", oakBytes)` twice, then `"Pine"`):**

1. Call 1: `TreeFactory.getTreeType("Oak:Green")` misses cache -> allocates `TreeType #1`, caches it (`cacheSize = 1`), creates `Tree(10, 20, #1)`.
2. Call 2: `forest.plantTree(55, 80, "Oak", "Green", oakBytes)` -> hits cache -> returns `TreeType #1` (zero texture allocation), creates `Tree(55, 80, #1)`.
3. Call 3: `forest.plantTree(90, 12, "Pine", "DarkGreen", pineBytes)` -> misses cache -> allocates `TreeType #2` (`cacheSize = 2`). Across 1.5M trees of two species, `TreeFactory.cacheSize()` stays **2**.

## 4. Minimal Code / Config / Execution Pattern

```java
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

// 1. Flyweight — immutable intrinsic state shared across millions of contexts
final class TreeType {
    private final String name;
    private final String color;
    private final String texture;

    TreeType(String name, String color, String texture) {
        this.name = name;
        this.color = color;
        this.texture = texture;
    }

    // Extrinsic state (x, y) passed in per call
    void draw(int x, int y) {
        System.out.println("Drawing " + name + " (" + color + ") at (" + x + ", " + y + ")");
    }
}

// 2. Flyweight Factory — pools and reuses distinct TreeType keys
class TreeFactory {
    private static final Map<String, TreeType> CACHE = new HashMap<>();

    static TreeType getTreeType(String name, String color, String texture) {
        String key = name + "|" + color + "|" + texture;
        return CACHE.computeIfAbsent(key, k -> new TreeType(name, color, texture));
    }

    static int cacheSize() {
        return CACHE.size();
    }
}

// 3. Context — holds lightweight extrinsic state + shared reference
class Tree {
    private final int x;
    private final int y;
    private final TreeType type;

    Tree(int x, int y, TreeType type) {
        this.x = x;
        this.y = y;
        this.type = type;
    }

    void draw() {
        type.draw(x, y);
    }
}

class Forest {
    private final List<Tree> trees = new ArrayList<>();

    void plantTree(int x, int y, String name, String color, String texture) {
        trees.add(new Tree(x, y, TreeFactory.getTreeType(name, color, texture)));
    }
}
```

Python equivalent using frozen `@dataclass` (enforcing immutability) and `dict` pooling:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class TreeType:
    name: str
    color: str
    texture_id: str

    def render(self, x: int, y: int) -> str:
        return f"{self.name}({self.color})@({x},{y})"


class TreeFactory:
    def __init__(self) -> None:
        self._pool: dict[tuple[str, str, str], TreeType] = {}

    def get_tree_type(self, name: str, color: str, texture_id: str) -> TreeType:
        key = (name, color, texture_id)
        if key not in self._pool:
            self._pool[key] = TreeType(name, color, texture_id)
        return self._pool[key]

    def pool_size(self) -> int:
        return len(self._pool)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Mutable flyweight leak | Changing one tree's color mutates 500,000 trees | Adding setters or exposing mutable arrays (`byte[]`) | Make flyweight fields `final` / `frozen=True` and copy defensive buffers |
| Unbounded factory cache OOM | Factory `HashMap` grows forever over app lifetime | High-cardinality or dynamic keys never evicted from pool | Use weak/soft references (`WeakHashMap`) or bounded LRU eviction |
| Thread-unsafe pool race | Two threads create duplicate flyweights or corrupt `HashMap` | Unsynchronized `HashMap` in `TreeFactory` | Use `ConcurrentHashMap.computeIfAbsent` (and avoid `==` assumptions on non-interned objects) |
| Premature optimization | Added factory & split-state complexity for 50 objects | Applying Flyweight when object count is small | Profile memory first; optimize only when `N >> K` creates measurable RAM/GC pressure |
| Identity vs equality bug | `Integer.valueOf(200) == Integer.valueOf(200)` returns `false` | Relying on flyweight pointer equality outside pool bounds | Always compare value objects with `.equals()`, never `==` |

### When not to use it

Skip Flyweight when the object count is in the thousands rather than millions, when most state is extrinsic anyway (little is actually shared, so you pay the factory lookup for no saving), or when objects need to be mutated independently. Measure first: a heap histogram showing that one class dominates retained size is the trigger, not a hunch. The lookup cost on every creation and the split between intrinsic and extrinsic state are real complexity that only pays back at scale.

### Where it shows up in real systems

Beyond `String` interning and `Integer` caching, database and network layers use the same idea: Netty's pooled buffers, interned symbol tables in compilers, and the shared glyph and style tables in rendering engines. Note the difference from an object pool: a pool hands out exclusive instances that are returned, while flyweights are shared concurrently and must be immutable.

**What breaks first in practice:** **accidental mutability** (one shared setter or mutable `byte[]` corrupting thousands of instances simultaneously) and **unbounded cache leaks** when keys include user-generated or high-cardinality styles that are never evicted.

## 6. Interview Angles

**[Easy] Explain intrinsic vs extrinsic state with a concrete example.**
**Intrinsic state** is constant, context-independent data shared safely across many instances (a tree's species, color, and 50 KB mesh, or a font's glyph bitmap). **Extrinsic state** is unique per instance (`x, y` coordinates, or row/column in a document) and is passed into the flyweight's methods at call time rather than stored inside it.
**Cross-questions to expect:** Why must flyweights be immutable? Give two JDK examples (`String` intern pool, `Integer.valueOf(-128..127)`).
**Trap:** Storing `(x, y)` inside the shared `TreeType` object, which overwrites every tree's position on every `plantTree()` call.

**[Medium] How does `TreeFactory` guarantee reuse safely under concurrency, and how do you prevent memory leaks in the cache?**
Use a `ConcurrentHashMap` keyed by canonical intrinsic attributes via `computeIfAbsent` so concurrent threads share one `TreeType` instance without races. To avoid pinning obsolete flyweights (e.g., unused custom fonts) forever in RAM, back the pool with `WeakHashMap` / weak-value references or a bounded LRU cache so unreferenced flyweights can be garbage-collected.
**Cross-questions to expect:** When is Flyweight overkill? Compare Flyweight vs [Singleton](../01-creational/singleton.md).
**Trap:** Confusing Flyweight with Singleton: Singleton allows *at most one* instance globally (often mutable), whereas Flyweight pools *many distinct immutable* instances (one per unique intrinsic key).

**[Hard] Design a collaborative text editor storing 10M characters with rich formatting (font, size, color, bold, italic).**
Separate `CharacterStyle` (intrinsic flyweight: `(font, size, color, flags)`, pooled via `StyleFactory` so 10M characters share ~50 style objects) from the document buffer storing lightweight `(char, style_ref)` pairs or piece-table runs. Pair Flyweight with [Composite](composite-pattern.md) for paragraph/block layout trees, and keep `Style` strictly immutable so undo/redo snapshots (Memento/CRDT ops) can share style pointers safely across document revisions with zero defensive copying.
**Cross-questions to expect:** How does CPU-vs-RAM tradeoff change when passing extrinsic state on every draw? How do you handle per-character edits without mutating shared flyweights?
**Trap:** Creating one mutable `Character` object per keystroke with full font/color metadata, causing multi-GB heap bloat and GC stalls.

## 7. Takeaways & Connections

- Flyweight trades a small factory lookup and extrinsic argument passing for massive RAM/GC savings when `N` instances share `K` distinct immutable templates (`N >> K`).
- **Intrinsic = shared, immutable, stored in flyweight**; **Extrinsic = unique, passed in by client**.
- Always enforce immutability, thread-safe pooling (`ConcurrentHashMap`), and bounded/weak eviction when keys are dynamic.
- Siblings & contrast: [Singleton](../01-creational/singleton.md) (one global instance vs many pooled keys), [Composite](composite-pattern.md) (frequently shares Flyweight leaves in trees), [Factory](../01-creational/factory-pattern.md) (pools flyweights).
- Principles & method: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Spotting the pattern](../../00-methodology/05-spotting-the-pattern.md), [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Design a Text Editor](../../06-problems/04-advanced-niche/31-design-text-editor.md).
- Condensed book notes: [Flyweight (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/05-structural/06-flyweight.md); overview of the family in [structural overview](../../../08-reference/book-notes/dive-into-design-patterns/05-structural/00-structural-overview.md).
