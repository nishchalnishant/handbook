---
module: "System Design / Low-Level Design"
topic: "Python OOP Mechanics"
subtopic: "Classes, dataclasses, @property, ABC vs Protocol, C3 MRO and super(), context managers, equality/hashing, mutable defaults"
prerequisites: ["introduction.md", "four-pillars.md"]
difficulty: "beginner"
tags: ["lld", "python", "dataclasses", "protocol", "mro", "property", "context-manager"]
status: "unread"
---

# Python OOP Mechanics

```mermaid
flowchart LR
    A["Call obj.attr or obj.method()"] --> B["Instance __dict__ or __slots__"]
    B --> C["Descriptor check (@property)"]
    C --> D["Class & C3 __mro__ chain"]
    E["abc.ABC (nominal inheritance)"] -.->|"runtime TypeError if missing"| D
    F["typing.Protocol (structural check)"] -.->|"duck typing + static safety"| D
```

This lesson covers the Python-specific OOP mechanics behind [four-pillars.md](four-pillars.md): how objects store attributes, how descriptors and protocols replace Java boilerplate, how `super()` walks the C3 MRO, and the Python traps that surface in LLD interviews.

## 1. The Problem & Intuition

Translating Java OOP line-for-line into Python produces clunky, error-prone code and misses traps unique to Python's runtime model. Five concrete mistakes account for most Python LLD bugs:

1. **Mutable default arguments.** Writing `def __init__(self, items=[]):` evaluates `[]` once at function definition time, so every instance silently shares the same list.
2. **Boilerplate getters and setters.** Writing `get_balance()` and `set_balance()` everywhere fights Python's attribute model, whereas `@property` lets you start with plain attributes and add validation later without breaking callers.
3. **Broken hashing after `__eq__`.** Defining `__eq__` without `__hash__` automatically sets `__hash__ = None`, crashing `set` and `dict` lookups with `TypeError: unhashable type`.
4. **Diamond inheritance skipping or duplicating `__init__`.** Calling `Parent.__init__(self)` directly in multiple inheritance runs the shared grandparent constructor twice; `super()` avoids this only when every class participates cooperatively.
5. **Unnecessary inheritance hierarchies.** Forcing unrelated classes to inherit from an `ABC` creates tight coupling when a structural `typing.Protocol` expresses the capability cleanly.

Mental model: in Python, an object is a dynamic namespace (`__dict__`, or a fixed-slot struct via `__slots__`) backed by a class lookup chain (`__mro__`), where interfaces are checked by *capabilities* (`Protocol`) or *explicit contracts* (`ABC`) rather than compiler access modifiers.

## 2. First-Principles Mechanics

### Object construction, `__dict__`, and `__slots__`

Python splits creation into two hooks: `__new__(cls, ...)` allocates and returns the instance (rarely overridden except for immutable subclasses or singletons), while `__init__(self, ...)` initializes attributes on `self`. By default, every instance stores attributes in a per-object hash table (`__dict__`), allowing dynamic attributes at runtime at the cost of extra memory.

Defining `__slots__ = ("x", "y")` replaces `__dict__` with fixed pointer slots on the instance, cutting memory overhead on high-volume value objects and preventing accidental attribute typos. Note that Python has no compiler-enforced `private`: `_name` signals internal convention, and `__name` triggers name mangling (`_ClassName__name`) to avoid subclass collisions, not true security.

### `@dataclass` and mutable defaults

`@dataclass` generates `__init__`, `__repr__`, and `__eq__` from type-annotated fields.

- `frozen=True` blocks attribute reassignment after construction (`FrozenInstanceError`) and auto-generates `__hash__` so the object works safely as a `dict` key or `set` element.
- `field(default_factory=list)` creates a fresh list per instance instead of sharing one mutable default.
- `slots=True` (available in **Python 3.10+**) generates `__slots__` automatically; on **Python 3.9**, declare `__slots__` manually on standard classes or combine it carefully with `@dataclass`.

### `@property`, `@classmethod`, and `@staticmethod`

| Construct | Receiver | Typical Use | Key Property |
|---|---|---|---|
| Instance method | `self` | Reads/mutates object state | Bound via descriptor on instance |
| `@classmethod` | `cls` | Alternative constructors (`from_json`) | Respects subclassing (`cls` is child) |
| `@staticmethod` | None | Pure helper namespaced on class | No access to `self` or `cls` |
| `@property` | `self` | Computed fields, validated writes | Attribute syntax (`acc.balance = 50`) |

`@property` is a **data descriptor**: callers write `acc.balance` and `acc.balance = 50`, so you can ship plain attributes today and add validation behind `@balance.setter` tomorrow without changing any call site.

### `abc.ABC` vs `typing.Protocol`

| Dimension | `abc.ABC` (Nominal Subtyping) | `typing.Protocol` (Structural Subtyping) |
|---|---|---|
| Coupling | Subclass must explicitly inherit `ABC` | Class only needs matching method signatures |
| Enforcement time | Runtime `TypeError` on instantiation if `@abstractmethod` missing | Static type checkers (`mypy`/`pyright`); optional `@runtime_checkable` |
| Shared code | Can mix concrete helper methods + state | Best as pure behavioral contract |
| Best fit in LLD | Template Method, shared base state | Strategy, Repository, Plugin boundaries |

### Multiple inheritance and C3 MRO

When a class inherits from multiple parents (`class D(B, C)`), Python computes a deterministic linear search order called the **C3 linearization** (`D.__mro__`). C3 guarantees two invariants: (1) every child precedes all of its parents, and (2) left-to-right base order (`B` before `C`) is preserved.

Note that `super()` does **not** mean "call my parent class"; it means "call the next class after me in `type(self).__mro__`." Cooperative multiple inheritance works only if every class in the hierarchy calls `super().__init__(**kwargs)` and forwards unused keyword arguments. This is also why mixins are risky in LLD; the default of composition in [principles.md](principles.md) sidesteps the problem.

### Equality, hashing, and context managers

- **`__repr__` vs `__str__`**: `__repr__` targets developers (unambiguous, e.g. `Money(amount=100, currency='USD')`); `__str__` targets user display. If `__str__` is omitted, Python falls back to `__repr__`.
- **`__eq__` and `__hash__`**: Equal objects must produce equal hashes ($a = b \implies \text{hash}(a) = \text{hash}(b)$). Overriding `__eq__` disables hashing (`__hash__ = None`) unless you also implement `__hash__` from immutable fields.
- **Context managers (`with`)**: Implementing `__enter__` and `__exit__(self, exc_type, exc, tb)` guarantees deterministic cleanup (locks, DB connections, files) even when exceptions occur, matching Java's `try-with-resources`.

## 3. Worked Numerical / Trace Example

### Trace 1: C3 MRO linearization on a diamond hierarchy

Consider `class A`, `class B(A)`, `class C(A)`, and `class D(B, C)`. Computing $L[D]$ via C3 merge:

1. $L[A] = [A, \text{object}]$
2. $L[B] = [B, A, \text{object}]$
3. $L[C] = [C, A, \text{object}]$
4. $L[D] = [D] + \text{merge}([B, A, \text{object}], [C, A, \text{object}], [B, C])$
   - Head `B` is not in the tail of any other list $\rightarrow$ pick `B`: `[D, B] + merge([A, object], [C, A, object], [C])`
   - Head `A` is in the tail of `[C, A, object]`, so skip it; head `C` is not in any tail $\rightarrow$ pick `C`: `[D, B, C] + merge([A, object], [A, object])`
   - Pick `A`, then `object` $\rightarrow$ **`D.__mro__ = (D, B, C, A, object)`**.

When `D()` runs cooperative `super().__init__()`: `D` calls `B`, `B` calls `C` (not `A` directly!), `C` calls `A`, and `A` calls `object`. `A.__init__` executes **1 time**, not 2.

### Trace 2: Mutable default trap vs `default_factory`

Suppose `class BadCart` has `def __init__(self, items=[]): self.items = items`:

| Step | Action | `id(c1.items)` vs `id(c2.items)` | `c1.items` | `c2.items` |
|---|---|---|---|---|
| 1 | `c1 = BadCart()` | `id = 0x100` | `[]` | - |
| 2 | `c1.items.append("book")` | `id = 0x100` | `["book"]` | - |
| 3 | `c2 = BadCart()` | both `0x100` (same list!) | `["book"]` | `["book"]` |

With `items: list[str] = field(default_factory=list)`, step 3 allocates a brand-new list at a distinct address (`0x200`), keeping `c2.items == []`.

### Trace 3: Memory & hash check on `__slots__` and `__eq__`

On 64-bit CPython (3.9 numbers; exact sizes vary by version), a plain instance is about 48 bytes and its small `__dict__` about 104 bytes, so roughly 150 bytes per object. Replacing `__dict__` with `__slots__ = ("x", "y")` stores 2 pointers directly in the object struct (about 56 bytes total), saving roughly 100 bytes per instance, or about 100 MB across 1,000,000 objects. Measure with `sys.getsizeof` before relying on the figure. Meanwhile, defining `__eq__` alone sets `Point.__hash__ = None`, so `len({Point(1, 2)})` immediately raises `TypeError`; using `@dataclass(frozen=True)` preserves both value equality and hashing so `{Point(1, 2), Point(1, 2)}` collapses to length `1`.

## 4. Minimal Code / Config / Execution Pattern

The snippet below targets **Python 3.9+** (3.9 is past end of life, so prefer 3.10+ for new code) (`from __future__ import annotations`) and demonstrates immutable value objects (`@dataclass(frozen=True)`), `@property` validation, `abc.ABC` vs `typing.Protocol`, cooperative C3 MRO with `super()`, and a context manager:

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


# 1. Immutable, hashable value object (safe for sets/dicts) + default_factory
@dataclass(frozen=True)
class Money:
    amount_cents: int
    currency: str = "USD"

    def add(self, other: Money) -> Money:
        if self.currency != other.currency:
            raise ValueError("Currency mismatch")
        return Money(self.amount_cents + other.amount_cents, self.currency)


@dataclass
class Order:
    order_id: str
    items: list[str] = field(default_factory=list)  # never use items=[]


# 2. Encapsulation with @property validation + __slots__ (3.9+ compatible)
class Wallet:
    __slots__ = ("_balance_cents",)

    def __init__(self, initial_cents: int = 0) -> None:
        self._balance_cents = 0
        self.balance_cents = initial_cents

    @property
    def balance_cents(self) -> int:
        return self._balance_cents

    @balance_cents.setter
    def balance_cents(self, value: int) -> None:
        if value < 0:
            raise ValueError("Balance cannot be negative")
        self._balance_cents = value


# 3. Structural contract (typing.Protocol) vs nominal contract (abc.ABC)
@runtime_checkable
class PaymentGateway(Protocol):
    def charge(self, money: Money) -> str: ...


class StripeGateway:  # No inheritance needed; satisfies PaymentGateway structurally
    def charge(self, money: Money) -> str:
        return f"stripe:{money.amount_cents}:{money.currency}"


class BaseNotifier(ABC):
    @abstractmethod
    def notify(self, message: str) -> None:
        ...


class ConsoleNotifier(BaseNotifier):
    def notify(self, message: str) -> None:
        print(f"[NOTIFY] {message}")


def checkout(gateway: PaymentGateway, notifier: BaseNotifier, total: Money) -> str:
    receipt = gateway.charge(total)
    notifier.notify(receipt)
    return receipt


# 4. Cooperative multiple inheritance (C3 MRO)
class Loggable:
    def __init__(self, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.logs: list[str] = []


class Timestamped(Loggable):
    def __init__(self, created_at: str, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.created_at = created_at


class Auditable(Loggable):
    def __init__(self, actor: str, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.actor = actor


class AuditEvent(Timestamped, Auditable):
    def __init__(self, event_name: str, created_at: str, actor: str) -> None:
        super().__init__(created_at=created_at, actor=actor)
        self.event_name = event_name


# 5. Deterministic resource cleanup via Context Manager
class LockGuard:
    def __init__(self, name: str) -> None:
        self.name = name
        self.locked = False

    def __enter__(self) -> LockGuard:
        self.locked = True
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> bool:
        self.locked = False
        return False  # never swallow exceptions silently


if __name__ == "__main__":
    p1, p2 = Money(500), Money(500)
    assert len({p1, p2}) == 1
    assert [c.__name__ for c in AuditEvent.__mro__] == [
        "AuditEvent", "Timestamped", "Auditable", "Loggable", "object"
    ]
    evt = AuditEvent("PAID", "2026-01-01", "alice")
    assert evt.actor == "alice" and evt.created_at == "2026-01-01"

    guard = LockGuard("inventory")
    with guard:
        assert guard.locked is True
        receipt = checkout(StripeGateway(), ConsoleNotifier(), p1.add(p2))
        assert receipt == "stripe:1000:USD"
    assert guard.locked is False
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Mutable default argument | Instances share list/dict state across calls | Default evaluated once at `def` time | Use `None` sentinel or `field(default_factory=list)` |
| `__eq__` without `__hash__` | `TypeError: unhashable type` in `set`/`dict` | Python sets `__hash__ = None` when `__eq__` is defined | Use `@dataclass(frozen=True)` or define `__hash__` on immutable fields |
| Mutating object while in `set` | Key appears "lost" during lookup | Mutating hashed field moves it out of its bucket | Freeze keys (`frozen=True`) before inserting into sets/dicts |
| Breaking `super()` chain | Diamond grandparent `__init__` runs twice or never | Calling `Parent.__init__(self)` directly or skipping `super()` | Use `super().__init__(**kwargs)` in every mixin |
| Inconsistent MRO | `TypeError: Cannot create a consistent MRO` | Conflicting base order across subclasses (`(A, B)` vs `(B, A)`) | Keep inheritance shallow; prefer composition over mixins |
| `@dataclass` with `eq=True`, not frozen | `TypeError: unhashable type` on a dataclass instance | `eq=True` without `frozen=True` sets `__hash__ = None` | `frozen=True`, or `unsafe_hash=True` only if you guarantee immutability |
| `@dataclass(slots=True)` on 3.9 | `TypeError` at import time | `slots=True` on `@dataclass` added in Python 3.10 | Declare `__slots__` manually on 3.9 or target 3.10+ |
| Over-trusting `@runtime_checkable` | `isinstance(x, Proto)` returns `True` on wrong types | Runtime check inspects method names only, not parameter/return types | Run `mypy` / `pyright` in CI for signature enforcement |

What breaks first in practice: **mutable defaults and hidden shared state**. Because Python has no compiler-enforced `private` or `final`, leaking a mutable list attribute or mutating a shared class variable causes subtle cross-request contamination in web workers. Prefer `@dataclass(frozen=True)` for value objects and explicit `typing.Protocol` boundaries for services.

## 6. Interview Angles

**[Easy] Why does Python forbid `items: list[str] = []` in a `@dataclass`, and how do you fix it?**
Default values in Python function signatures are evaluated once when the class or function is defined, not on each instantiation, so every object would alias the same list in memory. `@dataclass` catches this at decoration time with a `ValueError`. Fix it with `field(default_factory=list)` (or `items=None` inside a manual `__init__`).
**Cross-questions:** Does this trap also apply to immutable defaults like `int` or `str`? What about `dict` or `set`?
**Trap:** Writing `def __init__(self, items=[]):` manually without `@dataclass`, which Python silently accepts and corrupts across instances.

**[Medium] When would you choose `typing.Protocol` over `abc.ABC` in a Python LLD interview?**
Choose `typing.Protocol` when modeling a capability (`PaymentGateway`, `CacheBackend`, `Notifier`) that third-party or unrelated classes should satisfy without inheriting from a shared base class. This avoids tight coupling and preserves Pythonic duck typing with static type checking. Choose `abc.ABC` when subclasses genuinely share concrete template methods or state and you want instantiation to fail immediately (`TypeError`) if a required method is omitted.
**Cross-questions:** What does `@runtime_checkable` actually check at runtime? How does `ABCMeta` enforce `@abstractmethod`?
**Trap:** Claiming `isinstance(obj, MyProtocol)` validates argument and return types at runtime; it only checks attribute/method presence.

**[Hard] Walk through how `super()` resolves a diamond hierarchy `D(B, C)` where both `B` and `C` inherit from `A`.**
Python computes a C3 linearization `D -> B -> C -> A -> object` at class creation. `super()` inside `B` does not jump straight to `A`; it delegates to the next class in `D.__mro__`, which is `C`, and `C`'s `super()` delegates to `A`, ensuring `A.__init__` runs once. For cooperative multiple inheritance to accept differing constructor arguments cleanly, each class must accept `**kwargs` and forward unconsumed arguments via `super().__init__(**kwargs)`.
**Cross-questions:** What happens if `C` forgets to call `super().__init__`? Why can `class E(A, B)` raise `TypeError` when `B(A)`?
**Trap:** Saying "`super()` calls the immediate parent class". In multiple inheritance, `super()` calls the next class in the *instance's* MRO, which can be a sibling branch.

## 7. Takeaways & Connections

- Prefer `@dataclass(frozen=True)` for immutable, hashable value objects, and always use `field(default_factory=...)` for mutable fields.
- Use `@property` to keep attribute syntax while preserving the freedom to add validation later.
- Default to `typing.Protocol` for decoupled LLD service contracts and `abc.ABC` when sharing template logic or enforcing runtime instantiation checks.
- Understand `super()` as MRO-driven cooperative dispatch, not direct parent lookup, and keep hierarchies shallow via composition.
- Concepts: [four-pillars.md](four-pillars.md), [principles.md](principles.md). Java counterpart: [java-oops.md](java-oops.md). Next: [SOLID principles](../02-solid-principles/README.md), [design patterns](../03-design-patterns/README.md), and the [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md).
