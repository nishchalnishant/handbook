---
module: "System Design / Reference"
topic: "Head First Java: Interfaces and Abstract Classes"
subtopic: "abstract, Object, casting, interfaces, default methods"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "java"]
status: "unread"
---

# Chapter 08: Interfaces and Abstract Classes

The point: some types should never be instantiated on their own (`Animal`, `Shape`), and some capabilities cut across hierarchies (`Comparable`, `Runnable`). Abstract classes cover the first case; interfaces cover the second and are the main tool for decoupling in LLD.

## Abstract classes

- `abstract class` cannot be instantiated. It may mix concrete methods, fields, constructors and `abstract` methods (no body).
- A concrete subclass must implement every inherited abstract method, or itself be abstract.
- An abstract method forces a contract while letting a base class hold shared state and template logic (the template method pattern).

## Interfaces

- Define a capability: `interface Payable { long amountDue(); }`. A class can implement many.
- Members are `public` by default; fields are `public static final` constants.
- Since Java 8, interfaces can have `default` methods (with body) and `static` methods; Java 9 added `private` helper methods. Defaults let you add a method to a published interface without breaking implementors.
- Diamond problem: if two interfaces provide the same default, the class must override and may pick one with `A.super.m()`. A class method always wins over an interface default.
- An interface with one abstract method is a functional interface; lambdas implement it.

## Abstract class vs interface

| | Abstract class | Interface |
|---|---|---|
| Instance state | yes | no (constants only) |
| Constructors | yes | no |
| Inheritance | one | many |
| Use when | closely related types sharing code and state | unrelated types sharing a capability |

Default to an interface for the contract and offer an abstract skeleton (for example `AbstractList` next to `List`) if sharing code helps. In an LLD round, "program to an interface" is the standard answer for anything you may need to swap, such as payment gateways or eviction policies.

## `Object` and casting

Every class inherits `equals`, `hashCode`, `toString`, `getClass`. A variable typed `Object` can hold anything, but you may call only `Object` methods on it until you cast. A downcast is checked at runtime, so guard it:

```java
if (shape instanceof Circle c) {   // pattern matching, Java 16+
    return c.radius();
}
```

Overusing `Object` parameters loses compile-time checking; generics (chapter 16) are the fix.

## Modern Java

- Sealed interfaces and records give a closed, data-oriented alternative to abstract class hierarchies.
- Default methods blur the old "interfaces have no behavior" rule, but they still have no instance state. Do not use them to build a hidden abstract class.

## Where this shows up in the handbook

- [Four pillars: abstraction](../../../06-lld/01-oop-fundamentals/four-pillars.md), [Java OOP](../../../06-lld/01-oop-fundamentals/java-oops.md)
- [Interface segregation](../../../06-lld/02-solid-principles/04-interface-segregation.md), [dependency inversion](../../../06-lld/02-solid-principles/05-dependency-inversion.md), [template method](../../../06-lld/03-design-patterns/03-behavioral/template-method-pattern.md)
- Previous: [Chapter 07](./chapter-07-inheritance-and-polymorphism.md). Next: [Chapter 09](./chapter-09-life-and-death-of-an-object.md)
