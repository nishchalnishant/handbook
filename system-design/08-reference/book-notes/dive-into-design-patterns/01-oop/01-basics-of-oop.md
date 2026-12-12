---
module: "System Design / Reference"
topic: "Dive Into Design Patterns: Basics of OOP"
subtopic: "Classes, objects, fields, methods, class hierarchies"
difficulty: "beginner"
tags: ["system-design", "08-reference", "oop", "book-notes"]
status: "unread"
---

# Basics of OOP

**The point.** Everything later in the book (patterns, SOLID) assumes you are fluent in four words: class, object, state, behavior. A class is the blueprint, an object is one live instance, and a hierarchy is how you stop copy-pasting shared fields between related classes. Skim this note if you already write OO code daily; reread it only for the vocabulary.

## Vocabulary

| Term | Meaning |
|---|---|
| Class | Blueprint: declares fields and methods |
| Object | One instance of a class, with its own field values |
| Field (attribute) | Data slot declared by the class |
| Method | Behavior declared by the class |
| Member | A field or a method |
| State | The current values of an object's fields |
| Behavior | The set of methods the object responds to |

Two instances of the same class have identical fields and differ only in values. Two `Invoice` objects both have `amount` and `dueDate`; one holds 40 and the other 900.

## Class hierarchies

Once you have `Invoice` and `CreditNote`, you notice both carry `id`, `customer` and `issuedOn`. Pull those into a base class (`Document`) and let the two children add only what differs. The base is the superclass, the children are subclasses, and the children inherit state and behavior from every ancestor. A subclass can also override an inherited method, either replacing it outright or doing extra work around the parent's version.

```python
class Document:
    def __init__(self, doc_id: str, customer: str):
        self.doc_id = doc_id
        self.customer = customer

    def render(self) -> str:
        return f"{self.doc_id} for {self.customer}"


class Invoice(Document):
    def __init__(self, doc_id: str, customer: str, amount: float):
        super().__init__(doc_id, customer)
        self.amount = amount

    def render(self) -> str:          # extends, does not discard, the parent
        return super().render() + f" owes {self.amount}"
```

Hierarchies buy reuse cheaply but couple every child to its parent. That cost is the subject of [Design Principles](../03-principles/02-design-principles.md).

## Where this shows up in the handbook

- [Introduction to OOP](../../../../06-lld/01-oop-fundamentals/introduction.md) and [Four pillars](../../../../06-lld/01-oop-fundamentals/four-pillars.md)
- [Python OOP](../../../../06-lld/01-oop-fundamentals/python-oops.md) and [Java OOP](../../../../06-lld/01-oop-fundamentals/java-oops.md)
- Next in this book: [Pillars of OOP](02-pillars-of-oop.md). Index: [book README](../README.md)
