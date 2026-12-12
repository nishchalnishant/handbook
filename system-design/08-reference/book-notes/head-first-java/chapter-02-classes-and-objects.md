---
module: "System Design / Reference"
topic: "Head First Java: Classes and Objects"
subtopic: "Class vs object, state, behavior, new"
difficulty: "beginner"
tags: ["08-reference", "system-design", "book-notes", "java"]
status: "unread"
---

# Chapter 02: Classes and Objects

The point: a class is a blueprint; an object is one instance with its own copy of the instance variables. Design starts by asking what a thing knows (state) and what it does (behavior). This is the same noun-to-class, verb-to-method step used in LLD rounds.

## Class vs object

- A class declares instance variables (state) and methods (behavior). It occupies no per-object memory until you call `new`.
- Each object has its own state. Two `Account` objects share method code but not balances.
- Methods can use instance variables directly, so the same method behaves differently on different objects.
- Fields get default values (`0`, `false`, `null`). Local variables do not, and using one before assignment is a compile error.

```java
class Account {
    private long balanceCents;

    void deposit(long cents) { balanceCents += cents; }
    long balance()           { return balanceCents; }
}

Account a = new Account();
Account b = new Account();
a.deposit(500);
// b.balance() is still 0
```

## Objects collaborating

A program is mostly objects calling methods on each other through the dot operator. A test class with `main` creates objects and drives them; the real logic stays in the domain classes. Keep `main` thin.

## Why OOP beats procedural here

Behavior lives next to the data it changes, so a change to how balances are stored touches one class. The book also introduces inheritance as the way to share behavior across classes; chapter 7 covers it, and note there that composition is usually the better first choice.

## Modern Java

Immutable data carriers no longer need getters, `equals`, `hashCode` and `toString` by hand:

```java
record Point(int x, int y) {}
```

A record's fields are final and its `equals` compares components. Use classes when you need mutable state or behavior-heavy design, records for values.

## Where this shows up in the handbook

- [Four pillars](../../../06-lld/01-oop-fundamentals/four-pillars.md), [nouns to classes](../../../06-lld/00-methodology/02-nouns-to-classes.md), [verbs to methods](../../../06-lld/00-methodology/04-verbs-to-methods-and-interfaces.md)
- Previous: [Chapter 01](./chapter-01-breaking-the-surface.md). Next: [Chapter 03](./chapter-03-primitives-and-references.md)
