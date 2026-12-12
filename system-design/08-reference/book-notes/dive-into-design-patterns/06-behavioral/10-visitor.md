---
module: "System Design / Reference"
topic: "Visitor"
subtopic: "Adding operations to a structure without modifying it"
difficulty: "advanced"
tags: ["system-design", "08-reference", "design-patterns", "behavioral", "visitor", "double-dispatch"]
status: "unread"
---

# Visitor

**The point.** You have a stable set of element classes (say, nodes of an expression tree) and keep needing new operations over them: evaluate, pretty-print, type-check, export. Instead of adding a method to every node class each time, move each operation into a visitor object and let the nodes "accept" it. New operation, new visitor class, no edits to the elements.

## Problem it solves

Adding `toXml()` to ten node classes pollutes them with unrelated concerns and means touching tested, possibly third-party code. Using `instanceof` chains in an external function avoids that but is brittle: nothing forces you to handle a new node type.

## Structure and double dispatch

Java picks overloads by the compile-time type of the argument, so `visitor.visit(node)` on a `Node` reference cannot find the right overload. Visitor fixes this with two virtual calls (double dispatch):

1. Client calls `node.accept(visitor)`, dispatching on the node's runtime class.
2. Inside, the node calls `visitor.visit(this)`, where `this` has a precise static type, so the matching overload is chosen.

```java
interface Expr { <R> R accept(Visitor<R> v); }
interface Visitor<R> { R visit(Num n); R visit(Add a); }

record Num(int v) implements Expr {
    public <R> R accept(Visitor<R> v) { return v.visit(this); }
}
record Add(Expr l, Expr r) implements Expr {
    public <R> R accept(Visitor<R> v) { return v.visit(this); }
}

class Eval implements Visitor<Integer> {
    public Integer visit(Num n) { return n.v(); }
    public Integer visit(Add a) { return a.l().accept(this) + a.r().accept(this); }
}
```

The visitor carries traversal state (a running total, an output buffer) in its own fields, and the structure (or the visitor) drives the traversal.

## Tradeoffs

- Easy to add operations; painful to add element types, since every visitor needs a new method. Pick Visitor only when the element hierarchy is stable.
- Visitors need access to element internals, which may force you to widen visibility and weaken encapsulation.
- Modern alternative: sealed interfaces plus pattern-matching `switch` (Java 21) give exhaustiveness checking without `accept` boilerplate. In Python, `functools.singledispatch` plays the same role.

## When not to use it

Skip it if the hierarchy changes often, if there are only one or two operations, or if your language has pattern matching over sum types.

## Versus nearest patterns

Iterator walks a structure but does the same thing to everything; Visitor does type-specific work per element and often rides on an iterator or recursion. Composite supplies the tree, Visitor supplies operations over it. Command encapsulates one request; Visitor encapsulates one operation across many types.

## Where this shows up in the handbook

- Lesson: [Visitor pattern](../../../../06-lld/03-design-patterns/03-behavioral/visitor-pattern.md)
- Related: [Iterator](../../../../06-lld/03-design-patterns/03-behavioral/iterator-pattern.md), [Interpreter](../../../../06-lld/03-design-patterns/03-behavioral/interpreter-pattern.md)
- Previous: [Template Method](09-template-method.md)
