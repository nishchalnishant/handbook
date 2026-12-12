---
module: "System Design / Reference"
topic: "Dive Into Design Patterns: Pillars of OOP"
subtopic: "Abstraction, encapsulation, inheritance, polymorphism"
difficulty: "beginner"
tags: ["system-design", "08-reference", "oop", "book-notes"]
status: "unread"
---

# Pillars of OOP

**The point.** The four pillars are the standard interview opener, and every design pattern leans on at least one. The useful way to remember them is by the problem each solves: abstraction decides what to model, encapsulation decides what to hide, inheritance reuses code, polymorphism lets callers ignore the concrete type.

## Abstraction

A class is a model of something real, limited to one context. A `Flight` in a booking system needs a seat map and fares. The same flight in a simulator needs altitude, fuel and thrust. Neither model is wrong, and neither tries to be complete. Over-modeling is the usual failure: fields nobody reads that someone must still maintain.

## Encapsulation

An object exposes a small public interface and keeps the rest private. Callers press "start"; they never touch the fuel pump. Access modifiers (`private`, `protected`, public) are the mechanism. The payoff is that you can rewrite internals without breaking callers.

Terminology trap: "interface" means both the public surface of any object and the language construct (`interface` in Java, `Protocol` in Python). The construct is a contract describing behavior only, which is why interfaces cannot hold instance fields. If a class `Airport` accepts anything implementing `FlyingTransport.fly(...)`, it works with planes, helicopters and whatever you add later, as long as the signature holds.

## Inheritance

Build a new class on an existing one to reuse its code. The costs are easy to miss:

- The subclass exposes the parent's full interface; you cannot hide an inherited method.
- You must implement every abstract method, even ones that make no sense for the child.
- Most languages allow one superclass but many interfaces.
- If a superclass implements an interface, every subclass implements it too.

## Polymorphism

Code calls a method on a reference of a general type; the runtime picks the implementation of the actual class.

```python
from abc import ABC, abstractmethod


class Shape(ABC):
    @abstractmethod
    def area(self) -> float: ...


class Square(Shape):
    def __init__(self, s: float):
        self.s = s

    def area(self) -> float:
        return self.s ** 2


class Circle(Shape):
    def __init__(self, r: float):
        self.r = r

    def area(self) -> float:
        return 3.14159 * self.r ** 2


total = sum(s.area() for s in [Square(2), Circle(1)])   # no isinstance checks
```

The test for whether you have used polymorphism properly: no `if type == ...` chains in the caller. Strategy, State, Command and most other behavioral patterns are this idea packaged.

| Pillar | Question it answers | Typical mistake |
|---|---|---|
| Abstraction | What do we model? | Modeling everything |
| Encapsulation | What do we hide? | Public mutable fields |
| Inheritance | How do we reuse? | Deep hierarchies for reuse alone |
| Polymorphism | How do callers stay generic? | Type-checking instead of dispatching |

## Where this shows up in the handbook

- [Four pillars](../../../../06-lld/01-oop-fundamentals/four-pillars.md), [Principles](../../../../06-lld/01-oop-fundamentals/principles.md)
- [Java OOP](../../../../06-lld/01-oop-fundamentals/java-oops.md), [Python OOP](../../../../06-lld/01-oop-fundamentals/python-oops.md)
- Previous: [Basics of OOP](01-basics-of-oop.md). Next: [Relations between objects](03-relations-between-objects.md)
