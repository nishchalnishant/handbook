---
module: "System Design / Reference"
topic: "Head First OOA&D"
subtopic: "Ch 8: DRY, OCP, SRP, LSP, delegation"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "ooad"]
status: "unread"
---

# Chapter 8: Design Principles

**The point.** Principles are the review checklist you run against a design to see why it is rigid. The book presents a handful and shows each one fixing a concrete smell. Treat them as questions, not laws.

## The principles, in practice

| Principle | The question | Smell it fixes |
|---|---|---|
| Open-closed | Can I add behaviour without editing tested code? | Long `if/elif` on type |
| Don't repeat yourself | Is each rule written once? | The same check copied in three places |
| Single responsibility | Does this class have one reason to change? | `Order` that formats, stores and emails |
| Liskov substitution | Can a subclass replace its parent without surprises? | Subclass that throws on an inherited method |
| Delegation / composition | Can the behaviour be swapped by passing an object? | Inheritance used only to reuse code |

## A concrete pass

A `PaymentProcessor` has `if method == "card": ... elif method == "upi": ...`. Adding wallets edits the class (OCP broken). Extract a `PaymentMethod` interface; the processor delegates. Later you notice both card and UPI repeat the validation of the amount (DRY); lift it to a shared function. A `Refundable` subclass of `PaymentMethod` whose `pay()` raises means the hierarchy is wrong (LSP): split the interface.

## Subtleties worth remembering

- DRY is about knowledge, not text. Two lines that look alike but change for different reasons should stay separate.
- LSP is about behavioural contracts (preconditions, postconditions), not just method signatures.
- Prefer composition: a subclass is locked to its parent at compile time.
- Do not apply a principle before the pain exists. OCP everywhere gives a pile of interfaces with one implementation each.

## Where this shows up in the handbook

- Each principle in depth: [SRP](../../../06-lld/02-solid-principles/01-single-responsibility.md), [OCP](../../../06-lld/02-solid-principles/02-open-closed.md), [LSP](../../../06-lld/02-solid-principles/03-liskov-substitution.md), [ISP](../../../06-lld/02-solid-principles/04-interface-segregation.md), [DIP](../../../06-lld/02-solid-principles/05-dependency-inversion.md)
- Short version: [OOP principles](../../../06-lld/01-oop-fundamentals/principles.md)
- Previous: [Chapter 7](chapter-07-architecture.md); next: [Chapter 9](chapter-09-iterating-and-testing.md)
