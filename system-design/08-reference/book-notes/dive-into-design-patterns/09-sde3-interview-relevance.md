---
module: "System Design / Reference"
topic: "Dive Into Design Patterns: SDE-3 Interview Relevance"
subtopic: "Tiering of GoF patterns by how often they surface in LLD and design rounds"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "interview", "book-notes"]
status: "unread"
---

# SDE-3 Interview Relevance

**The point.** Not all patterns earn equal prep time. This tiering is a judgment call based on what LLD and "walk me through your design" rounds tend to ask, not data. Tier 1 means code it from a blank page; Tier 2 means recognize it and apply it when the prompt fits; Tier 3 means give a clear definition and one example.

What interviewers grade is rarely the pattern name. They look for (1) recognizing the variation point from a vague prompt, (2) defending it against the simpler alternative (why not an `if`/`else`, why not a plain static), and (3) combining two or three patterns sensibly, such as Factory + Strategy + Observer in an order pipeline.

## Tier 1: code these cold

| Pattern | Typical prompt or use | Handbook lesson |
|---|---|---|
| Strategy | Pluggable pricing, routing, payment, sorting | [Strategy](../../../06-lld/03-design-patterns/03-behavioral/strategy-pattern.md) |
| Factory Method | Create notifiers, vehicles, connectors by type | [Factory](../../../06-lld/03-design-patterns/01-creational/factory-pattern.md) |
| Observer | Pub/sub, order status, stock ticker, chat | [Observer](../../../06-lld/03-design-patterns/03-behavioral/observer-pattern.md) |
| Decorator | Add-ons without subclass explosion; middleware chains | [Decorator](../../../06-lld/03-design-patterns/02-structural/decorator-pattern.md) |
| Singleton | Config, pool, logger; real test is thread safety | [Singleton](../../../06-lld/03-design-patterns/01-creational/singleton.md) |
| Builder | Many optional fields, immutable objects | [Builder](../../../06-lld/03-design-patterns/01-creational/builder-pattern.md) |
| Facade | A `BookingService` over payment, inventory, notifications | [Facade](../../../06-lld/03-design-patterns/02-structural/facade-pattern.md) |
| Adapter | Wrap a third-party or legacy API | [Adapter](../../../06-lld/03-design-patterns/02-structural/adapter-pattern.md) |

Singleton is the one interviewers use to probe concurrency: double-checked locking, enum or holder-class singletons. See [Thread-safe singleton](../../../06-lld/04-concurrency/thread-safe-singleton.md).

## Tier 2: recognize and apply

| Pattern | Typical prompt or use | Handbook lesson |
|---|---|---|
| State | Order lifecycle, vending machine, elevator, traffic light | [State](../../../06-lld/03-design-patterns/03-behavioral/state-pattern.md) |
| Command | Undo/redo, job queues, scheduling | [Command](../../../06-lld/03-design-patterns/03-behavioral/command-pattern.md) |
| Chain of Responsibility | Validation, approval flow, middleware | [Chain of Responsibility](../../../06-lld/03-design-patterns/03-behavioral/chain-of-responsibility.md) |
| Composite | File system, org chart, UI tree | [Composite](../../../06-lld/03-design-patterns/02-structural/composite-pattern.md) |
| Proxy | Caching, lazy load, access control; more often discussed in HLD (gateways) | [Proxy](../../../06-lld/03-design-patterns/02-structural/proxy-pattern.md) |
| Template Method | Report or pipeline skeleton; inheritance-based, so Strategy is often preferred | [Template Method](../../../06-lld/03-design-patterns/03-behavioral/template-method-pattern.md) |
| Abstract Factory | Themes, cross-platform UI kits | [Abstract Factory](../../../06-lld/03-design-patterns/01-creational/abstract-factory-pattern.md) |
| Mediator | Chat room, air traffic control | [Mediator](../../../06-lld/03-design-patterns/03-behavioral/mediator-pattern.md) |

## Tier 3: know the definition

| Pattern | Why it ranks low | Handbook lesson |
|---|---|---|
| Iterator | Built into languages | [Iterator](../../../06-lld/03-design-patterns/03-behavioral/iterator-pattern.md) |
| Bridge | Shows up as "how is it different from Adapter or Strategy" | [Bridge](../../../06-lld/03-design-patterns/02-structural/bridge-pattern.md) |
| Prototype | Cloning is rarely the main ask | [Prototype](../../../06-lld/03-design-patterns/01-creational/prototype-pattern.md) |
| Flyweight | Memory optimization niche; cited in caching discussions | [Flyweight](../../../06-lld/03-design-patterns/02-structural/flyweight-pattern.md) |
| Memento | Undo usually solved by copying state | [Memento](../../../06-lld/03-design-patterns/03-behavioral/memento-pattern.md) |
| Visitor | Double dispatch; mostly compilers and ASTs | [Visitor](../../../06-lld/03-design-patterns/03-behavioral/visitor-pattern.md) |
| Interpreter | Not in the book; grammar or expression evaluators | [Interpreter](../../../06-lld/03-design-patterns/03-behavioral/interpreter-pattern.md) |

## Where this shows up in the handbook

- [LLD problems](../../../06-lld/06-problems/README.md), [Interview playbook](../../../06-lld/00-methodology/07-interview-playbook.md)
- Previous: [Mnemonics](08-mnemonics-cheatsheet.md). Index: [book README](README.md)
