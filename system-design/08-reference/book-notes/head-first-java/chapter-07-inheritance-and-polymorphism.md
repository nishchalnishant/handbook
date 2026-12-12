---
module: "System Design / Reference"
topic: "Head First Java: Inheritance and Polymorphism"
subtopic: "IS-A vs HAS-A, overriding, polymorphic references"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "java"]
status: "unread"
---

# Chapter 07: Inheritance and Polymorphism

The point: a subclass inherits the superclass's members and can override its methods. Polymorphism means a variable of a supertype can hold any subtype, and the overridden method that runs is chosen by the object's actual class at runtime. Interviewers check that you can separate overriding from overloading and that you reach for composition when inheritance does not fit.

## Inheritance in practice

- `class Dog extends Animal`. Java has single class inheritance only; everything ultimately extends `Object`.
- Private members are not inherited. Constructors are not inherited either.
- Use inheritance only for a true IS-A that holds for every inherited method (Liskov). If it merely reuses code, use HAS-A: hold a field and delegate.
- Design for inheritance means: pull common state and behavior up, keep subclasses specific, and ask whether each subclass can honor the superclass contract.

## Overriding vs overloading

| | Overriding | Overloading |
|---|---|---|
| Where | subclass redefines a parent method | same class (or hierarchy), same name |
| Signature | identical parameters | different parameter list |
| Return type | same or covariant (subtype) | can differ, but return type alone is not enough |
| Access | same or wider, never narrower | free |
| Exceptions | no new broader checked exceptions | free |
| Resolved | runtime, by actual object | compile time, by declared argument types |

Practical rules:
- Use `@Override`; it turns a typo or signature mismatch into a compile error.
- `static`, `private` and `final` methods cannot be overridden. A static method with the same signature in a subclass hides, not overrides.
- Fields are not polymorphic. Accessing `animal.name` uses the declared type's field, even if the subclass declares its own.
- Overload resolution happens at compile time, so `print(Object)` vs `print(String)` called with a variable declared `Object` picks `Object` even if it holds a string.

```java
class Animal { String sound() { return "..."; } }
class Dog extends Animal { @Override String sound() { return "woof"; } }

Animal a = new Dog();
a.sound();      // "woof": runtime type decides
// a.fetch();   // does not compile: Animal has no fetch()
```

Use `super.method()` to extend rather than replace parent behavior. `final class` stops subclassing; `final` method stops overriding.

## Polymorphic arguments

A method taking `Animal` accepts any subtype, so you can add new subclasses without changing it. That open-for-extension property is the payoff.

## Modern Java

Sealed classes (17) restrict who can extend, giving a closed hierarchy the compiler can check:

```java
sealed interface Shape permits Circle, Rect {}
record Circle(double r) implements Shape {}
record Rect(double w, double h) implements Shape {}

double area(Shape s) {
    return switch (s) {
        case Circle c -> Math.PI * c.r() * c.r();
        case Rect r   -> r.w() * r.h();
    };   // exhaustive: no default needed
}
```

Pattern matching for `switch` (21) replaces many `instanceof` chains and visitor patterns, though a growing `switch` over types is still a smell if the hierarchy is open.

## Where this shows up in the handbook

- [Four pillars](../../../06-lld/01-oop-fundamentals/four-pillars.md), [Java OOP](../../../06-lld/01-oop-fundamentals/java-oops.md), [principles](../../../06-lld/01-oop-fundamentals/principles.md)
- [Liskov substitution](../../../06-lld/02-solid-principles/03-liskov-substitution.md), [open/closed](../../../06-lld/02-solid-principles/02-open-closed.md)
- Previous: [Chapter 06](./chapter-06-using-the-java-library.md). Next: [Chapter 08](./chapter-08-interfaces-and-abstract-classes.md)
