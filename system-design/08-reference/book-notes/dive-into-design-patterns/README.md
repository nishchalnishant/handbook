---
module: "System Design / Reference"
topic: "Dive Into Design Patterns: Index"
subtopic: "Chapter index and pattern-selection quick reference"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "book-notes"]
status: "unread"
---

# Dive Into Design Patterns

**The point.** Study notes on Alexander Shvets' *Dive Into Design Patterns* (Refactoring.Guru): OOP refresher, design principles, then 22 of the 23 GoF patterns. These notes are condensed and written in my own words; they are for revision, not a replacement for the book. Interpreter is the one GoF pattern the book skips, so it is covered in the handbook instead.

## Foundations

| Note | What it covers |
|---|---|
| [Basics of OOP](01-oop/01-basics-of-oop.md) | Classes, objects, hierarchies |
| [Pillars of OOP](01-oop/02-pillars-of-oop.md) | Abstraction, encapsulation, inheritance, polymorphism |
| [Relations between objects](01-oop/03-relations-between-objects.md) | Dependency to inheritance, UML arrows |
| [What is a design pattern](02-patterns-intro/01-what-is-a-design-pattern.md) | Pattern vs algorithm, classification, GoF history |
| [Why learn patterns](02-patterns-intro/02-why-should-i-learn-patterns.md) | Toolkit and shared vocabulary |
| [Features of good design](03-principles/01-features-of-good-design.md) | Reuse levels and extensibility |
| [Design principles](03-principles/02-design-principles.md) | Encapsulate what varies, interfaces, composition |
| [SOLID principles](03-principles/03-solid-principles.md) | SRP, OCP, LSP, ISP, DIP |

## Patterns

**Creational** ([overview](04-creational/00-creational-overview.md)), mnemonic FAB PS:
[Factory Method](04-creational/01-factory-method.md), [Abstract Factory](04-creational/02-abstract-factory.md), [Builder](04-creational/03-builder.md), [Prototype](04-creational/04-prototype.md), [Singleton](04-creational/05-singleton.md).

**Structural** ([overview](05-structural/00-structural-overview.md)), mnemonic ABCD FFP:
[Adapter](05-structural/01-adapter.md), [Bridge](05-structural/02-bridge.md), [Composite](05-structural/03-composite.md), [Decorator](05-structural/04-decorator.md), [Facade](05-structural/05-facade.md), [Flyweight](05-structural/06-flyweight.md), [Proxy](05-structural/07-proxy.md).

**Behavioral** ([overview](06-behavioral/00-behavioral-overview.md)), mnemonic CCIMMOSSTV:
[Chain of Responsibility](06-behavioral/01-chain-of-responsibility.md), [Command](06-behavioral/02-command.md), [Iterator](06-behavioral/03-iterator.md), [Mediator](06-behavioral/04-mediator.md), [Memento](06-behavioral/05-memento.md), [Observer](06-behavioral/06-observer.md), [State](06-behavioral/07-state.md), [Strategy](06-behavioral/08-strategy.md), [Template Method](06-behavioral/09-template-method.md), [Visitor](06-behavioral/10-visitor.md).

## Study aids

- [Mnemonics cheatsheet](08-mnemonics-cheatsheet.md)
- [SDE-3 interview relevance](09-sde3-interview-relevance.md)
- [What to study next](07-conclusion.md)

## Which pattern for which problem

| Situation | Reach for |
|---|---|
| Exactly one shared instance | Singleton |
| Subclass decides which class to build | Factory Method |
| Families of products that must match | Abstract Factory |
| Many optional constructor arguments | Builder |
| Copying beats constructing | Prototype |
| Incompatible interface | Adapter |
| Two independent axes of variation | Bridge |
| Part-whole tree used uniformly | Composite |
| Add behavior by wrapping at runtime | Decorator |
| Hide a complicated subsystem | Facade |
| Too many similar objects in memory | Flyweight |
| Control access, lazy init, caching | Proxy |
| Ordered optional handlers | Chain of Responsibility |
| Request as object, undo, queue | Command |
| Traverse a collection uniformly | Iterator |
| Many peers tangled together | Mediator |
| Snapshot and restore | Memento |
| Notify many on change | Observer |
| Behavior depends on internal state | State |
| Swap algorithms from outside | Strategy |
| Fixed skeleton, varying steps | Template Method |
| New operations on a stable class tree | Visitor |

Handbook companion: [LLD pattern lessons](../../../06-lld/03-design-patterns/README.md). Parent index: [book notes](../README.md).
