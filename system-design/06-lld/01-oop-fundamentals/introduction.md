---
module: "System Design / Low-Level Design"
topic: "OOP Introduction"
subtopic: "Why OOP exists: coupling, classes, objects, message passing"
prerequisites: []
difficulty: "beginner"
tags: ["lld", "oop", "coupling", "classes-objects", "encapsulation"]
status: "unread"
---

# OOP Introduction

```mermaid
flowchart LR
    A["Shared global state (any function can write)"] -->|"group data with its operations"| B["Class (blueprint)"]
    B -->|"instantiate"| C["Objects (own state)"]
    C -->|"call public methods"| D["Message passing (narrow interface)"]
    D --> E["Change one class, callers unaffected"]
```

## 1. The Problem & Intuition

You have a 5,000-line program in one file and must add a feature. A variable called `balance` is global, and 40 functions read or write it. A bug report says balances go negative. Which of the 40 functions is guilty, which of them are even allowed to write it, and how do you fix one without breaking the other 39? Without structure there is no answer, because there is no boundary: to understand any piece you must understand all of it.

The root constraint is **tight coupling**. Every function depends implicitly on the layout and meaning of shared data, so the cost of a change grows with the size of the program rather than with the size of the change. Testing one part means running all parts.

The minimal fix is to put data next to the only code allowed to touch it. `balance` moves inside a `BankAccount` unit, is hidden from the outside, and is modified only through methods like `withdraw()`. That unit is a **class**; an instantiated class is an **object**. The 5,000-line problem becomes many small, bounded problems.

Mental model: a city. Each building (class) has a purpose, private internals, and defined entrances. A hospital does not need to know how the power grid works; it asks for "electricity here". OOP is a discipline, not magic: a tangled city of interdependent buildings is worse than one well-organised room. The four pillars (see [four-pillars.md](four-pillars.md)) are the zoning rules that keep the city workable as it grows.

## 2. First-Principles Mechanics

An object is **state** (fields) plus **behaviour** (methods) bundled together. Four ideas follow from that bundling.

- **Class vs object.** A class is the blueprint and allocates no per-instance state; each `new` creates an object with its own independent copy of the fields. Methods are shared, state is not.
- **Message passing.** Objects communicate only by calling each other's public methods ("sending messages"). The caller knows the method signature, not the representation behind it, which is what lets the internals change freely.
- **Contract vs internals.** The public interface is a promise; everything else is private and free to change. Coupling is limited to the promise.
- **Extension by addition.** A new payment method or shape is a new class; existing classes stay untouched when callers depend on a shared interface.

| Aspect | Procedural / global state | Object-oriented |
|---|---|---|
| Who may modify a datum | Any function | Only the owning class's methods |
| Where an invariant lives | Copy-pasted at every call site | One method |
| Cost of a rule change | Grows with number of call sites | Constant (one class) |
| Unit of testing | Whole program | One class in isolation |
| Adding a variant | Edit every branch | Add a class |

When OOP is the wrong hammer: small scripts, pure data transforms, and problems with no long-lived state do not need class hierarchies. Common misuse is over-engineering with unnecessary hierarchies and "god classes" that accumulate unrelated behaviour, which recreates the original blob inside one class.

## 3. Worked Numerical / Trace Example

Take the global `balance` from Section 1 and say 6 of the 40 functions mutate it (deposit, withdraw, fee, interest, transfer, reversal). The new rule is "balance can never go negative".

Before (global state):
1. Find all writers: 6 sites, found by searching the whole 5,000 lines.
2. Add the check in each: 6 edits. Miss one and the bug survives silently.
3. Retest: the entire program, because any of the 40 readers may rely on the old behaviour.
4. Coupling count: 40 functions to 1 variable = 40 dependency edges.

After (encapsulated `BankAccount`):
1. `balance` is private; the 6 mutating behaviours become methods of one class, and they route through one private `debit()` guard.
2. Add the check once: 1 edit.
3. Retest: the `BankAccount` unit tests; callers see only `deposit()`, `withdraw()`, `getBalance()`.
4. Coupling count: callers depend on 3 public methods, not on the field. Edges to the variable drop from 40 to 0; edges to the contract are 3 methods, and they do not change when the internals do.

Change cost fell from "6 edits plus full regression" to "1 edit plus one unit test suite". That ratio, not syntax, is the payoff of OOP.

## 4. Minimal Code / Config / Execution Pattern

The Java version shows the before/after boundary.

```java
// Before: public field, every caller can break the invariant
class BadAccount {
    public double balance;
}
// someone writes: acct.balance -= 500;  // can go negative, nobody stops it

// After: one place owns the rule
class BankAccount {
    private double balance;

    public BankAccount(double initialBalance) {
        this.balance = initialBalance;
    }

    public boolean withdraw(double amount) {
        if (amount > 0 && amount <= balance) {
            balance -= amount;
            return true;
        }
        return false;
    }

    public double getBalance() { return balance; }
}

// Two objects, one class, independent state
BankAccount a = new BankAccount(100);
BankAccount b = new BankAccount(900);
```

The same idea in Python, where privacy is by convention:

```python
class BankAccount:
    def __init__(self, initial_balance: float) -> None:
        self._balance = initial_balance  # leading underscore: internal

    def withdraw(self, amount: float) -> bool:
        if 0 < amount <= self._balance:
            self._balance -= amount
            return True
        return False

    @property
    def balance(self) -> float:
        return self._balance


a = BankAccount(100)
b = BankAccount(900)
assert a.withdraw(150) is False and b.withdraw(150) is True
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| God class | One class with 30 methods across unrelated concerns | Grouping by "it is all about orders" instead of by one reason to change | Split by responsibility ([SOLID](../02-solid-principles/README.md)) |
| Anemic objects | Public getters/setters everywhere, logic in "service" classes | Encapsulation applied to syntax, not invariants | Move rules into the class that owns the data |
| Deep hierarchy | Changing a base class breaks distant subclasses | Inheritance used for reuse | Prefer composition ([four-pillars.md](four-pillars.md)) |
| Speculative abstraction | Interfaces with a single implementation and no variation | Designing for imagined requirements | YAGNI: abstract at the second real use |
| Shared mutable globals | Spooky action at a distance | Objects reaching for singletons instead of receiving collaborators | Pass dependencies in explicitly |

What breaks first in practice: not the model of the real world but the boundaries. Teams create classes and then let callers reach through them (`a.getB().getC().x`), which rebuilds the coupling that classes were meant to remove. Watch for getters that expose internals and for classes that grow unrelated methods one "quick addition" at a time.

## 6. Interview Angles

**[Easy] What problem does OOP solve, and what is the difference between a class and an object?**
Model answer: OOP manages change cost by bundling state with the only code allowed to modify it, so a change touches one class instead of every caller. A class is the blueprint (fields declared, methods defined); an object is an instance with its own state. Many objects come from one class, each with independent field values.
**Cross-questions to expect:** What does an object hold per instance versus share across instances? Where does `static` state fit?
**Trap:** Saying "OOP is about inheritance." Inheritance is one tool; the core value is encapsulation and a narrow interface.

**[Medium] Your `Order` class has grown to 2,000 lines and every feature edits it. What is wrong and how do you fix it?**
Model answer: It is a god class: multiple reasons to change in one unit, so unrelated features collide and tests need heavy setup. Identify clusters of fields and methods that change together (pricing, shipping, notification), extract each into its own class, and let `Order` delegate. Count dependencies before and after; the goal is each class having one reason to change and callers seeing a narrow API.
**Cross-questions to expect:** How do you decide what to extract first? How do you avoid breaking callers during the split?
**Trap:** Splitting by technical layer (all getters in one class) instead of by responsibility.

**[Hard] Encapsulation is in place, yet changing `Customer`'s address type still breaks 30 call sites. Why?**
Model answer: Callers chain through it (`order.getCustomer().getAddress().getCity()`), so they depend on the internal structure even though fields are private. Fix with the Law of Demeter (worked in detail in [principles.md](principles.md)): expose `order.getCustomerCity()` or a tell-don't-ask method so the structure can change behind it. Private fields alone do not limit coupling; the shape of the public API does.
**Cross-questions to expect:** When is chaining acceptable (fluent builders)? How do you detect Demeter violations in review?
**Trap:** Believing getters equal encapsulation.

## 7. Takeaways & Connections

- OOP exists to make the cost of change independent of program size, by bounding who can touch which data.
- An object is state plus behaviour behind a narrow public interface; objects collaborate by message passing.
- Encapsulation is judged by the API shape and where invariants live, not by the presence of `private`.
- Structure can be misused: god classes and speculative hierarchies recreate the blob.

Next: [four-pillars.md](four-pillars.md) for encapsulation, abstraction, inheritance, polymorphism; [principles.md](principles.md) for DRY/KISS/YAGNI/Demeter; then [SOLID](../02-solid-principles/README.md) and [design patterns](../03-design-patterns/README.md). Interview framing for LLD rounds: [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md).
