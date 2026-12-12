---
module: "System Design / Reference"
topic: "Behavioral Design Patterns: Overview"
subtopic: "What each behavioral pattern decouples and when to reach for it"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "behavioral"]
status: "unread"
---

# Behavioral Design Patterns: Overview

**The point.** Creational patterns are about making objects and structural patterns about assembling them. Behavioral patterns are about who does what at runtime and how objects talk to each other. Almost all of them work by pulling one thing out of a class (a request, a traversal, an algorithm, a state, a subscription list) so that it can vary independently.

## The ten patterns in the book

| Pattern | What it decouples | One-line test: "you need this when..." |
|---|---|---|
| [Chain of Responsibility](01-chain-of-responsibility.md) | Sender from the specific handler | Several handlers might deal with a request, in order, and the set changes at runtime |
| [Command](02-command.md) | The caller of an action from its execution | You need to queue, log, undo, or pass an action around as data |
| [Iterator](03-iterator.md) | Traversal from the collection's internals | Clients loop over a structure whose layout you want to hide or swap |
| [Mediator](04-mediator.md) | Peers from each other | Components reference each other in a tangle and cannot be reused alone |
| [Memento](05-memento.md) | Snapshot/restore from the object's private fields | You need undo or checkpoints without exposing internals |
| [Observer](06-observer.md) | A publisher from its unknown set of listeners | One change must notify others that come and go |
| [State](07-state.md) | An object's behavior from a giant `if/switch` on a mode field | The same method does different things per mode and transitions are rule-bound |
| [Strategy](08-strategy.md) | An algorithm from the class that uses it | You have several interchangeable ways to do one job and pick at runtime |
| [Template Method](09-template-method.md) | The invariant skeleton from the varying steps | Several classes share an algorithm's order but differ in a few steps |
| [Visitor](10-visitor.md) | New operations from the class hierarchy they act on | You add operations often to a stable set of node types |

## Groupings that help recall

- **Moving a request around:** Chain of Responsibility, Command, Mediator, Observer. They differ in the wiring between sender and receiver: one-of-many in order, one-to-one as an object, many-to-many via a hub, one-to-many by subscription.
- **Swapping behavior:** Strategy, State, Template Method. Strategy swaps by composition and the client chooses; State swaps by composition and the object chooses; Template Method swaps by inheritance.
- **Traversal and snapshots:** Iterator, Memento, and Visitor (which traverses a structure to apply new operations).

## Interpreter

The classic Gang of Four catalogue has an eleventh behavioral pattern, Interpreter, for representing and evaluating a small grammar. The book leaves it out, since it is rarely hand-written today. The handbook has a lesson on it: [Interpreter](../../../../06-lld/03-design-patterns/03-behavioral/interpreter-pattern.md).

## Where this shows up in the handbook

- Pattern lessons with interview-style code: [behavioral patterns folder](../../../../06-lld/03-design-patterns/03-behavioral/README.md).
- Previous in the book: [Structural overview](../05-structural/00-structural-overview.md). Next: [Chain of Responsibility](01-chain-of-responsibility.md).
