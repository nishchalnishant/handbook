---
module: "System Design / Reference"
topic: "Head First OOA&D"
subtopic: "Ch 1: working software, then flexible software"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "ooad"]
status: "unread"
---

# Chapter 1: Well-Designed Apps Rock

**The point.** Software that satisfies today's customer is only step one. The chapter shows how a program that works can still be a bad design, because the first change request forces edits in many places. Good design means the next change touches one class.

## Three steps, in order

1. Make it do what the customer asked. A design that does not work is not interesting.
2. Apply basic OO ideas (encapsulation, polymorphism, inheritance) so the code is not a pile of procedures on public fields.
3. Hunt for duplication and for places where change will land, and restructure so those places are isolated.

Step 3 is where most candidates stop too early in interviews. They draw the classes for the happy path and never ask what the interviewer might change next.

## Mechanics that matter

**Encapsulate what varies.** Find the part of the code that changes most often and put a boundary around it. In a library system, the lookup rules (by title, by author, by ISBN, by availability) change constantly. Keep them in a `Catalog` class instead of scattering `if` checks through the UI.

**Delegate.** The caller asks the object that owns the data to do the work. A `Loan` does not compute its own fine; it asks a `FinePolicy`.

**Replace raw values with types.** Stringly-typed fields (`"hardcover"`, `"paperback"`) compare unreliably and hide typos. Enums, or better small classes, make the compiler catch them. Matching on a wider set of properties (a `BookSpec` object) beats adding more parameters to `search`.

```python
from dataclasses import dataclass
@dataclass(frozen=True)
class BookSpec:
    author: str | None = None
    binding: str | None = None
    def matches(self, other: "BookSpec") -> bool:
        return all(v is None or v == getattr(other, k) for k, v in self.__dict__.items())
```

## Tradeoffs

Do not abstract on speculation. Pulling a `BookSpec` out of `Book` pays off when search criteria are plausible to change; for a one-field lookup it is ceremony.

## Where this shows up in the handbook

- Encapsulation and delegation: [OOP four pillars](../../../06-lld/01-oop-fundamentals/four-pillars.md), [principles](../../../06-lld/01-oop-fundamentals/principles.md)
- Why one reason to change: [single responsibility](../../../06-lld/02-solid-principles/01-single-responsibility.md)
- Seeing the whole flow: [worked example end to end](../../../06-lld/00-methodology/06-worked-example-end-to-end.md)
- Previous: [Chapter 0](chapter-00-introduction.md); next: [Chapter 2](chapter-02-gathering-requirements.md)
