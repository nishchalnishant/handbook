---
module: "System Design / Reference"
topic: "Creational Design Patterns: Overview"
subtopic: "Choosing between Factory Method, Abstract Factory, Builder, Prototype, Singleton"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "creational"]
status: "unread"
---

# Creational Design Patterns: Overview

**The point.** Every `new ConcreteClass()` welds the calling code to one class. Creational patterns move that decision somewhere you can change it: into a subclass, a family object, a step-by-step assembler, a copy operation, or a single shared holder. Pick by asking which part of creation varies.

## The five side by side

| Pattern | What varies | Who decides | Typical trigger |
|---|---|---|---|
| Factory Method | Which concrete class one product is | A subclass (or a static method) | Framework code needs an object but only the app knows its type |
| Abstract Factory | Which whole family of products | The factory object chosen at startup | Several related objects must match (one theme, one vendor, one OS) |
| Builder | How a complex object is assembled | The director or the caller, step by step | Constructor with many optional or order-dependent parts |
| Prototype | Which object to clone | The caller, at runtime | Class unknown or costly to rebuild; copy a configured instance |
| Singleton | How many instances exist (one) | The class itself | One shared resource: config, pool, registry |

## How they relate

Most designs start with Factory Method because it is the simplest, then grow toward Abstract Factory, Prototype or Builder when requirements pile up. Abstract Factories are usually written as a set of factory methods, and can instead be built from prototypes. A Builder can hide the choice of which product to make, and a factory or builder is often itself a singleton.

Singleton is the odd one out. It controls *how many*, not *which*, and it is the one most likely to hurt testability.

## Reading order
Next: [Factory Method](01-factory-method.md).

## Where this shows up in the handbook
- [Creational patterns index](../../../../06-lld/03-design-patterns/01-creational/README.md)
- [Factory](../../../../06-lld/03-design-patterns/01-creational/factory-pattern.md), [Abstract Factory](../../../../06-lld/03-design-patterns/01-creational/abstract-factory-pattern.md), [Builder](../../../../06-lld/03-design-patterns/01-creational/builder-pattern.md), [Prototype](../../../../06-lld/03-design-patterns/01-creational/prototype-pattern.md), [Singleton](../../../../06-lld/03-design-patterns/01-creational/singleton.md)
