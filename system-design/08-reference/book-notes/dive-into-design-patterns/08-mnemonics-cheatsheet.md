---
module: "System Design / Reference"
topic: "Dive Into Design Patterns: Mnemonics Cheatsheet"
subtopic: "Memory aids and one-line intents for the GoF patterns"
difficulty: "beginner"
tags: ["system-design", "08-reference", "design-patterns", "mnemonics", "book-notes"]
status: "unread"
---

# Mnemonics Cheatsheet

**The point.** Memory aids for recalling the pattern list and one-line intent of each. GoF defines 23 patterns: 5 creational, 7 structural, 11 behavioral. The book covers 22 because it leaves out Interpreter (behavioral); the handbook includes it, linked below. Counts in this sheet: 5 + 7 + 10 = 22 from the book, 23 with Interpreter.

## Creational (5)

Acronym **FAB PS**: **F**ive **A**rchitects **B**uild **P**erfect **S**ystems.

| Letter | Pattern | Intent |
|---|---|---|
| F | [Factory Method](../../../06-lld/03-design-patterns/01-creational/factory-pattern.md) | Subclass chooses the concrete class |
| A | [Abstract Factory](../../../06-lld/03-design-patterns/01-creational/abstract-factory-pattern.md) | Families of matching objects |
| B | [Builder](../../../06-lld/03-design-patterns/01-creational/builder-pattern.md) | Construct step by step |
| P | [Prototype](../../../06-lld/03-design-patterns/01-creational/prototype-pattern.md) | Clone an existing object |
| S | [Singleton](../../../06-lld/03-design-patterns/01-creational/singleton.md) | One instance, global access |

## Structural (7)

Acronym **ABCD FFP**: **A**ll **B**rave **C**ats **D**o **F**ly **F**or **P**rey.

| Letter | Pattern | Intent |
|---|---|---|
| A | [Adapter](../../../06-lld/03-design-patterns/02-structural/adapter-pattern.md) | Make incompatible interfaces cooperate |
| B | [Bridge](../../../06-lld/03-design-patterns/02-structural/bridge-pattern.md) | Split abstraction from implementation |
| C | [Composite](../../../06-lld/03-design-patterns/02-structural/composite-pattern.md) | Treat a tree like a single object |
| D | [Decorator](../../../06-lld/03-design-patterns/02-structural/decorator-pattern.md) | Add behavior by wrapping |
| F | [Facade](../../../06-lld/03-design-patterns/02-structural/facade-pattern.md) | Simple front for a complex subsystem |
| F | [Flyweight](../../../06-lld/03-design-patterns/02-structural/flyweight-pattern.md) | Share common state to save memory |
| P | [Proxy](../../../06-lld/03-design-patterns/02-structural/proxy-pattern.md) | Stand-in that controls access |

## Behavioral (10 in the book, 11 in GoF)

The original aid was written as "VIM COMICS S", which does not spell the pattern order. The phrase below does: take the first letters in alphabetical order, **CCIMMOSSTV**.

**C**razy **C**oding **I**nterviews **M**ake **M**e **O**bserve **S**tate **S**trategy **T**o **V**ictory.

| Letter | Pattern | Intent |
|---|---|---|
| C | [Chain of Responsibility](../../../06-lld/03-design-patterns/03-behavioral/chain-of-responsibility.md) | Handlers in a pipeline |
| C | [Command](../../../06-lld/03-design-patterns/03-behavioral/command-pattern.md) | Request as an object (queue, undo) |
| I | [Iterator](../../../06-lld/03-design-patterns/03-behavioral/iterator-pattern.md) | Traverse without exposing internals |
| M | [Mediator](../../../06-lld/03-design-patterns/03-behavioral/mediator-pattern.md) | Central hub for peer communication |
| M | [Memento](../../../06-lld/03-design-patterns/03-behavioral/memento-pattern.md) | Snapshot and restore state |
| O | [Observer](../../../06-lld/03-design-patterns/03-behavioral/observer-pattern.md) | Publish/subscribe |
| S | [State](../../../06-lld/03-design-patterns/03-behavioral/state-pattern.md) | Behavior follows internal state |
| S | [Strategy](../../../06-lld/03-design-patterns/03-behavioral/strategy-pattern.md) | Swappable algorithms |
| T | [Template Method](../../../06-lld/03-design-patterns/03-behavioral/template-method-pattern.md) | Fixed skeleton, overridable steps |
| V | [Visitor](../../../06-lld/03-design-patterns/03-behavioral/visitor-pattern.md) | New operations over a stable hierarchy |

The 11th GoF behavioral pattern, [Interpreter](../../../06-lld/03-design-patterns/03-behavioral/interpreter-pattern.md), models a small grammar as a class tree.  Treat it as a bonus item rather than rewriting the phrase.

## Look-alike pairs worth memorizing

- Strategy vs State: strategies are chosen by the client and don't know each other; states switch themselves.
- Decorator vs Proxy: decorator adds behavior; proxy controls access to the same interface.
- Adapter vs Facade: adapter fixes one interface mismatch; facade simplifies many classes.
- Factory Method vs Abstract Factory: one product via subclassing vs a family of products via composition.

## Where this shows up in the handbook

- [Design patterns overview](../../../06-lld/03-design-patterns/README.md)
- Previous: [Conclusion](07-conclusion.md). Next: [SDE-3 interview relevance](09-sde3-interview-relevance.md)
