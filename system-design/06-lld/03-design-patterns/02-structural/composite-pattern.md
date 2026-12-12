---
module: "System Design / Low-Level Design"
topic: "Composite Pattern"
subtopic: "Part-whole tree hierarchies treating leaves and recursive containers through one uniform Component contract"
prerequisites: ["../../02-solid-principles/02-open-closed.md", "../../02-solid-principles/03-liskov-substitution.md"]
difficulty: "beginner"
tags: ["lld", "design-patterns", "structural", "composite", "tree-hierarchy"]
status: "unread"
---

# Composite Pattern

```mermaid
classDiagram
    class CartItem {
        <<interface>>
        +getPrice() double
        +display(String indent)
    }
    class Product {
        -String name
        -double price
        +getPrice() double
        +display(String indent)
    }
    class ProductBundle {
        -String bundleName
        -List~CartItem~ items
        +addItem(CartItem item)
        +getPrice() double
        +display(String indent)
    }
    CartItem <|.. Product
    CartItem <|.. ProductBundle
    ProductBundle o-- CartItem : "contains (recursive)"
```

## 1. The Problem & Intuition

An e-commerce cart holds single `Product` items and `ProductBundle` gift sets—and a bundle can contain nested bundles to arbitrary depth. Without a common contract, client loops devolve into `instanceof` branching and hand-rolled recursion:

```java
for (Object item : cart) {
    if (item instanceof Product p) {
        total += p.getPrice();
    } else if (item instanceof ProductBundle b) {
        for (Object inner : b.getItems()) {
            // manual recursion repeated everywhere...
        }
    }
}
```

Three things break. Every caller duplicates tree-traversal logic, adding a new item type (`DigitalBundle` or `SubscriptionBox`) breaks every `instanceof` chain across the codebase, and `List<Object>` discards compile-time type safety.

The **Composite pattern** models part-whole hierarchies as a tree where both **Leaf** objects (`Product`, `File`) and **Composite** containers (`ProductBundle`, `Folder`) implement the exact same `Component` interface (`CartItem`, `FileSystemNode`). Calling `getPrice()` or `getSize()` on any node executes uniformly without callers caring whether they hold one leaf or a nested subtree of a thousand nodes.

## 2. First-Principles Mechanics

Three roles define the pattern:

- **Component (`CartItem`)**: common interface declaring shared operations (`getPrice()`, `display()`).
- **Leaf (`Product`)**: atomic node with no children; implements operations directly.
- **Composite (`ProductBundle`)**: holds `List<CartItem>` (leaves or nested composites) and implements each operation by delegating recursively across its children.

### The core design tension: Transparency vs Safety

Where should child-management methods (`add(CartItem)`, `remove(CartItem)`) live?

| Design Choice | Where `add()` Lives | Pros | Cons |
|---|---|---|---|
| **Transparency** (GoF default) | On `Component` (`CartItem`) | Clients treat leaves and composites 100% identically (`item.add(...)`) | Leaves must throw `UnsupportedOperationException` or no-op (mild LSP friction) |
| **Type Safety** | Only on `Composite` (`ProductBundle`) | Compile-time error if someone tries `product.add(...)` | Callers building trees must hold/cast to `ProductBundle` |

State this tradeoff explicitly in interviews: **safety** prevents illegal `product.add()` calls at compile time, while **transparency** keeps traversal and manipulation completely uniform. In practice, put read/compute operations (`getPrice()`, `getSize()`) on `Component` and keep `addItem()` on `ProductBundle` unless clients manipulate arbitrary subtrees uniformly.

JDK & real-world equivalents: Swing/AWT (`Component` / `Container` / `JPanel`), HTML DOM trees, file systems (`File` / `Directory`), and nested comment threads or rule engines.

## 3. Worked Numerical / Trace Example

Consider a cart holding `book (499)`, `iphoneCombo` (`phone 79999 + earbuds 15999 + charger 1999`), and a nested `holidayBox` containing `iphoneCombo` plus `giftWrap (100)`:

| Step | Call | Node Type | Action | Returned Value |
|---|---|---|---|---|
| 1 | `book.getPrice()` | Leaf | Returns own field | `499` |
| 2 | `holidayBox.getPrice()` | Composite | Loops over `[iphoneCombo, giftWrap]` | Delegates |
| 3 | `iphoneCombo.getPrice()` | Composite | Sums `79999 + 15999 + 1999` | `97997` |
| 4 | `giftWrap.getPrice()` | Leaf | Returns own field | `100` |
| 5 | `holidayBox.getPrice()` finishes | Composite | `97997 + 100` | `98097` |

Total cart calculation runs one 3-line loop over `List<CartItem>` with **zero `instanceof` checks**, regardless of nesting depth.

## 4. Minimal Code / Config / Execution Pattern

```java
import java.util.ArrayList;
import java.util.List;

// 1. Component — uniform contract for leaves and composites
interface CartItem {
    double getPrice();
    void display(String indent);
}

// 2. Leaf — atomic item with no children
class Product implements CartItem {
    private final String name;
    private final double price;

    Product(String name, double price) {
        this.name = name;
        this.price = price;
    }

    @Override
    public double getPrice() { return price; }

    @Override
    public void display(String indent) {
        System.out.println(indent + "Product: " + name + " (" + price + ")");
    }
}

// 3. Composite — contains CartItems (Products or nested ProductBundles)
class ProductBundle implements CartItem {
    private final String bundleName;
    private final List<CartItem> items = new ArrayList<>();

    ProductBundle(String bundleName) {
        this.bundleName = bundleName;
    }

    public void addItem(CartItem item) {
        if (item == this) {
            throw new IllegalArgumentException("Cannot add bundle to itself");
        }
        items.add(item);
    }

    @Override
    public double getPrice() {
        double total = 0;
        for (CartItem item : items) {
            total += item.getPrice(); // recursive polymorphism
        }
        return total;
    }

    @Override
    public void display(String indent) {
        System.out.println(indent + "Bundle: " + bundleName);
        for (CartItem item : items) {
            item.display(indent + "  ");
        }
    }
}
```

Python equivalent using `Protocol`:

```python
from typing import List, Protocol


class CartItem(Protocol):
    def get_price(self) -> float: ...


class Product:
    def __init__(self, name: str, price: float) -> None:
        self.name = name
        self.price = price

    def get_price(self) -> float:
        return self.price


class ProductBundle:
    def __init__(self, name: str) -> None:
        self.name = name
        self._items: List[CartItem] = []

    def add(self, item: CartItem) -> None:
        if item is self:
            raise ValueError("Cycle detected: cannot add bundle to itself")
        self._items.append(item)

    def get_price(self) -> float:
        return sum(item.get_price() for item in self._items)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Cycle in graph (`A -> B -> A`) | `StackOverflowError` on `getPrice()` | Adding an ancestor composite inside a descendant | Track parent pointers or visited set; reject ancestor insertion |
| O(N) recomputation on deep trees | `getSize()` or `getPrice()` lags on large directories | Every call traverses millions of unchanged nodes | Cache/memoize aggregate on composite and invalidate upward on edit |
| Overly general `Component` | Leaves throw `UnsupportedOperationException` on 10 methods | Forcing child-mutation methods onto leaf classes | Prefer type-safe child methods on `Composite`, or minimal shared interface |
| Overkill on flat lists | Extra interface boilerplate when nesting never happens | Applying Composite to a 1-level `Order -> OrderLine` list | Use a plain collection until recursive nesting is an actual requirement |
| Visitor coupling omission | Adding a new tree operation forces editing every leaf & composite | Operations multiply faster than node types | Pair Composite with [Visitor](../03-behavioral/visitor-pattern.md) when node types are stable |

### When not to use it

Skip Composite when the structure is flat or when leaves and containers genuinely differ in behavior. An `Order` with `OrderLine` rows never nests, so a plain `List<OrderLine>` is simpler and keeps the type system honest. If clients mostly need to distinguish leaves from containers (a file picker that must open folders but preview files), the uniform interface hides exactly the distinction they care about, and a sealed hierarchy with pattern matching is clearer.

### Where it shows up in real systems

The HTML DOM (`Node` with `childNodes`), Swing `Container`, Terraform module trees, Kubernetes owner references (Deployment -> ReplicaSet -> Pod, where deleting the root cascades) and nested permission groups in IAM all rely on one uniform node contract with recursive aggregation. Versus [Decorator](decorator-pattern.md): Composite fans out to many children and aggregates, Decorator wraps exactly one target and enriches it.

**What breaks first in practice:** **cyclic compositions** (a user moving folder A into its own subfolder B, triggering infinite recursion) and **O(N) un-cached traversals** on huge file trees. Always enforce cycle detection on `add()` and cache rollups with dirty-flag invalidation upward when subtrees grow deep.

## 6. Interview Angles

**[Easy] What is the Composite pattern and when do you reach for it?**
Composite organizes part-whole tree structures so clients treat single objects (`Leaf`) and nested containers (`Composite`) through the exact same interface (`Component`), eliminating `instanceof` chains. Reach for it immediately whenever an interview mentions file systems, org charts, nested comments, product bundles, or UI component trees.
**Cross-questions to expect:** Walk through how `Directory.getSize()` works recursively. When is Composite overkill?
**Trap:** Using Composite for a flat 1-to-many list where containers never contain other containers.

**[Medium] Explain the Transparency vs Safety tradeoff, and how Composite differs from Decorator.**
Transparency puts `add()`/`remove()` on the base `Component` interface so all nodes share one API, forcing leaves to throw `UnsupportedOperationException` (violating strict LSP). Safety puts `add()`/`remove()` only on `Composite`, keeping types clean at the cost of callers distinguishing composites when building the tree. Structurally Composite and Decorator both recurse via composition, but Composite models a *1-to-many part-whole tree* aggregating children (`sum`), whereas Decorator wraps *1 object* to layer additional responsibilities.
**Cross-questions to expect:** How do you guard against cycles? When do you add a `parent` reference to `Component`?
**Trap:** Putting `add()` on `Component` without explaining why leaves throw or how that relates to LSP.

**[Hard] Design a scalable file system or coupon-expression tree where trees reach 1M nodes and need new operations (XML export, tax audit) frequently.**
Keep `FileSystemNode` minimal and safe (`getSize()`, `accept(Visitor)`). Maintain a `parent` pointer on each node to prevent cycles on `move()` (`O(depth)` ancestor check) and to propagate dirty-bit cache invalidation upward when a leaf size changes, making repeated `getSize()` calls `O(1)` when clean. When operations (`export`, `audit`, `search`) change more often than node types (`File`, `Folder`, `Symlink`), pair Composite with [Visitor](../03-behavioral/visitor-pattern.md) so new operations add one visitor class instead of modifying every node class.
**Cross-questions to expect:** How do you handle symlinks (which turn a tree into a DAG)? How would you iterate lazily without overflowing the call stack?
**Trap:** Recursive DFS without a visited set when symlinks exist, or un-memoized `getSize()` on a 1M-node root directory.

## 7. Takeaways & Connections

- Composite eliminates `instanceof` branching by giving `Leaf` and `Composite` one shared `Component` interface.
- Know the **transparency vs safety** tradeoff (`add()` on `Component` vs `Composite`), and guard `add()`/`move()` against cycles.
- Memoize aggregates on large trees (invalidate upward via `parent` pointers) and combine with [Visitor](../03-behavioral/visitor-pattern.md) when adding frequent new tree operations.
- Siblings: [Decorator](decorator-pattern.md) (1-to-1 wrapper adding behavior), [Flyweight](flyweight-pattern.md) (sharing immutable leaves across many tree nodes).
- Principles & method: [Open/Closed](../../02-solid-principles/02-open-closed.md), [Liskov Substitution](../../02-solid-principles/03-liskov-substitution.md), [Spotting the pattern](../../00-methodology/05-spotting-the-pattern.md), [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Nested Comment System](../../06-problems/02-frequent-problems/10-design-comment-system.md), [Coupon System](../../06-problems/02-frequent-problems/17-design-coupon-system.md), [S3 Object Storage](../../06-problems/04-advanced-niche/26-design-s3-object-storage.md), [Version Control](../../06-problems/04-advanced-niche/29-design-version-control.md).
- Condensed book notes: [Composite (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/05-structural/03-composite.md); overview of the family in [structural overview](../../../08-reference/book-notes/dive-into-design-patterns/05-structural/00-structural-overview.md).
