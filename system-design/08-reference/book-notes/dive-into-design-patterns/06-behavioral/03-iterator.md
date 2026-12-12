---
module: "System Design / Reference"
topic: "Iterator"
subtopic: "Traversing a collection without exposing its structure"
difficulty: "beginner"
tags: ["system-design", "08-reference", "design-patterns", "behavioral", "iterator"]
status: "unread"
---

# Iterator

**The point.** Collections come in many shapes (arrays, linked lists, trees, graphs, paginated APIs), and clients should not have to know which. Iterator moves the "walk through it" logic into a separate object that exposes a uniform way to ask "is there more?" and "give me the next one."

## Problem it solves

A tree can be walked depth-first, breadth-first, or in sorted order. If the collection class holds all of those traversals, it stops being about storage. If clients write their own, every caller repeats the stack or queue bookkeeping, and any change to the internal layout breaks them. Separating the traversal gives you one place for the algorithm and lets client code stay the same when the structure changes.

## Structure

- **Iterator:** `has_next()` and `next()` (plus optionally `reset` or `remove`). Holds its own cursor, so several iterators can walk the same collection independently.
- **Collection:** a factory method that returns an iterator.
- **Concrete iterators:** one per traversal strategy (in-order, level-order, filtered).
- **Client:** depends only on the two interfaces.

```python
class Node:
    def __init__(self, v, left=None, right=None):
        self.v, self.left, self.right = v, left, right

def inorder(node):
    stack = []
    while stack or node:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        yield node.v
        node = node.right

tree = Node(2, Node(1), Node(3))
print(list(inorder(tree)))
```

The generator is an iterator whose state (the stack) lives in the suspended frame, which is the neatest way to write one in Python or any language with `yield`.

## Practical notes

- **Built-ins win.** In Java, implement `Iterable<T>` so a class works in a for-each loop; in Python, `__iter__` and `__next__` or a generator. Hand-rolling the interfaces is rare now.
- **Fail-fast behavior.** Standard Java collections throw `ConcurrentModificationException` if modified mid-iteration (except through the iterator's own `remove`). Python raises on dict size change. Collect changes and apply them afterward, or use a concurrent collection.
- **Lazy by design.** An iterator can produce items on demand, which makes infinite sequences, file streams and paged API results natural to model.
- **External vs internal.** The pattern here is external iteration, where the client drives. `forEach` and streams are internal iteration, where the collection drives.

## Tradeoffs and when not to use it

For a plain array or list, an index loop or built-in iteration already does it, and a custom iterator is overkill. A custom iterator is also less efficient than direct indexing for simple structures, and each live iterator carries state that can go stale if the collection mutates.

## Relations to other patterns

- **Composite:** iterators traverse recursive trees without the client recursing.
- **Factory Method:** the collection's iterator creator lets subclasses return matching iterator types.
- **Memento:** an iterator can capture a snapshot of its position to resume later.
- **Visitor:** an iterator walks the structure and a Visitor does something to each element; they combine well, but Visitor adds operations while Iterator only controls the order of access.

## Where this shows up in the handbook

- Handbook lesson: [Iterator](../../../../06-lld/03-design-patterns/03-behavioral/iterator-pattern.md).
- Previous: [Command](02-command.md). Next: [Mediator](04-mediator.md).
