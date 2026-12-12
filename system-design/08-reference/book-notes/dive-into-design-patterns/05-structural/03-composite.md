---
module: "System Design / Reference"
topic: "Composite"
subtopic: "Tree structures with a uniform component interface"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "structural", "composite"]
status: "unread"
---

# Composite

**The point.** If your data is naturally a tree, give leaves and containers one shared interface so client code can call the same method on either. The container forwards the call to its children and combines the results.

## Problem it solves

A file explorer needs the total size of a selection that may contain files and nested folders. Without a shared type the caller writes `if isinstance(x, Folder)`, loops, recurses, and repeats that logic for every operation (size, search, delete, render). The tree knowledge leaks into every caller.

## Structure

- **Component:** interface with the operations that make sense for both (`size()`).
- **Leaf:** does the real work, has no children.
- **Composite (container):** stores child components, implements the operation by delegating to each and aggregating.
- The client holds only a Component reference.

Because a composite holds Components, nesting is arbitrary depth for free.

## Minimal example

```python
from abc import ABC, abstractmethod

class Node(ABC):
    @abstractmethod
    def size(self) -> int: ...

class File(Node):
    def __init__(self, n: int): self.n = n
    def size(self): return self.n

class Folder(Node):
    def __init__(self, *kids: Node): self.kids = list(kids)
    def add(self, k: Node): self.kids.append(k)
    def size(self): return sum(k.size() for k in self.kids)

root = Folder(File(10), Folder(File(5), File(7)))
assert root.size() == 22
```

## Tradeoffs

- Client code stays free of type checks; new node types plug in.
- Design dilemma: where do `add`/`remove` live? On Component (transparent, but leaves must reject them) or only on Composite (safe, but clients need a cast). Most codebases pick safety.
- The interface can get over-general, forcing leaves to carry methods they never use.
- Deep recursion can overflow the stack on large trees; cache aggregate values if they are read often.

**When not to use it:** the structure is not really a tree, or leaves and containers have little behavior in common.

**Differs from Decorator:** both are recursive, but Composite sums up many children while Decorator wraps one and augments it.

## Where this shows up in the handbook

- Lesson: [Composite pattern](../../../../06-lld/03-design-patterns/02-structural/composite-pattern.md)
- Previous: [Bridge](02-bridge.md). Next: [Decorator](04-decorator.md)
