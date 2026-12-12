---
module: "System Design / Reference"
topic: "Structural Design Patterns: Overview"
subtopic: "Wrapper family comparison and pattern chooser"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "structural"]
status: "unread"
---

# Structural Design Patterns: Overview

**The point.** Structural patterns are about how objects get wired together: who holds a reference to whom, and what interface the caller sees. Four of the seven (Adapter, Decorator, Proxy, Facade) are wrappers, and they look nearly identical on a UML diagram. The difference is intent, so interviews usually probe that.

## The seven in one line each

| Pattern | Use it when |
|---|---|
| Adapter | You have a class that does the job but speaks the wrong interface. |
| Bridge | A class hierarchy is growing along two independent axes (say, shape x renderer). |
| Composite | Data is a tree and callers should treat a leaf and a subtree the same way. |
| Decorator | You need to stack optional behaviors on one object at runtime. |
| Facade | A subsystem has too many moving parts and most callers need three calls. |
| Flyweight | Millions of small objects share most of their state and RAM is the limit. |
| Proxy | You want to control access (lazy load, cache, auth, remote call) behind the same interface. |

## The wrapper family compared

| | Adapter | Decorator | Proxy | Facade |
|---|---|---|---|---|
| Interface changed? | Yes, converts A to B | No, same as wrapped | No, same as wrapped | Yes, a new simpler one |
| Behavior added? | None, translation only | Yes, extra responsibilities | Access control around the call | None, just orchestration |
| Wraps | One object | One object (often stacked) | One object | Many objects |
| Who creates the wrapped object? | Client passes it in | Client passes it in (that is what allows stacking) | Usually the proxy itself, or a factory | The facade builds and owns the subsystem |
| Lifecycle managed by wrapper? | No | No | Often yes (lazy init, release) | Yes |

Quick test: if the client could not have used the wrapped object directly because the types do not match, it is an Adapter. If it could, but you want to add features, Decorator. If it could, but you want to gate or defer access, Proxy. If there are many objects and the client wants fewer concepts, Facade.

## Choosing between lookalikes

- **Adapter vs Bridge:** same shape, different timing. Adapter is bolted on after the fact to make existing code fit. Bridge is designed up front so two hierarchies vary independently.
- **Composite vs Decorator:** both use recursive composition. Composite aggregates many children; Decorator wraps exactly one and adds behavior.
- **Facade vs Flyweight:** opposite scales. Facade fronts a whole subsystem; Flyweight deals with huge numbers of tiny objects.

## Where this shows up in the handbook

- Previous: [Singleton](../04-creational/05-singleton.md). First chapter: [Adapter](01-adapter.md).
- Lessons: [Adapter](../../../../06-lld/03-design-patterns/02-structural/adapter-pattern.md), [Bridge](../../../../06-lld/03-design-patterns/02-structural/bridge-pattern.md), [Composite](../../../../06-lld/03-design-patterns/02-structural/composite-pattern.md), [Decorator](../../../../06-lld/03-design-patterns/02-structural/decorator-pattern.md), [Facade](../../../../06-lld/03-design-patterns/02-structural/facade-pattern.md), [Flyweight](../../../../06-lld/03-design-patterns/02-structural/flyweight-pattern.md), [Proxy](../../../../06-lld/03-design-patterns/02-structural/proxy-pattern.md).
