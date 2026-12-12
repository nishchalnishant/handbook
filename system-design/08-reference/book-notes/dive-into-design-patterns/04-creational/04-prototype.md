---
module: "System Design / Reference"
topic: "Prototype"
subtopic: "Cloning via a copy interface, prototype registries"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "creational", "prototype"]
status: "unread"
---

# Prototype

**The point.** To copy an object from the outside you must know its concrete class and reach its private fields, and sometimes you only hold an interface reference. Prototype gives each class a `clone()` method that knows how to copy itself, so callers duplicate objects without depending on their types.

## Problem it solves

A document editor has shapes with private state (style, coordinates, a cached render). "Duplicate selection" needs copies of whatever is selected, maybe subclasses you cannot name. Copying field by field externally breaks encapsulation and fails on private fields.

## Structure

- **Prototype interface**: declares `clone()`.
- **Concrete prototype**: implements it, usually by calling its own copy constructor so private fields are reachable.
- **Client**: calls `clone()` on any object implementing the interface.
- **Prototype registry** (optional): a map from names to pre-configured objects ("heading-style", "warning-box"). Clients fetch and clone instead of configuring from scratch.

```java
interface Shape { Shape copy(); }

class Circle implements Shape {
    private int x, y, radius;
    private List<String> tags = new ArrayList<>();
    Circle() {}
    private Circle(Circle src) {           // copy constructor sees private fields
        x = src.x; y = src.y; radius = src.radius;
        tags = new ArrayList<>(src.tags);  // deep copy mutable members
    }
    public Shape copy() { return new Circle(this); }
}
```

The trap is shallow versus deep copy. Copying a reference to a mutable list means the clone and original silently share it. Circular references make deep copies tricky.

## Tradeoffs

- Pro: clone without coupling to concrete classes; skip repeated initialization; get configured variants cheaply; fewer subclasses than a factory per preset.
- Con: deep copies of graphs with cycles are painful. Java's `Cloneable` and `Object.clone()` are widely considered broken (no interface method, shallow by default); prefer copy constructors or a custom `copy()`.

**When not to use it:** simple value objects. In Java, a `record` with a `with`-style helper does the same job. Python's `copy.deepcopy` covers most needs.

**Versus Factory Method:** a factory builds new objects from a class; Prototype copies an existing, already-configured instance and needs no subclassing.

## Where this shows up in the handbook
- [Prototype lesson](../../../../06-lld/03-design-patterns/01-creational/prototype-pattern.md)
- Previous: [Builder](03-builder.md). Next: [Singleton](05-singleton.md)
