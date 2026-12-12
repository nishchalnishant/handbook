---
module: "System Design / Reference"
topic: "Decorator"
subtopic: "Stackable wrappers that add behavior at runtime"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "structural", "decorator"]
status: "unread"
---

# Decorator

**The point.** A decorator wraps an object that has the same interface and adds behavior before or after delegating. Because every wrapper looks like the original, wrappers can be stacked in any order, picked at runtime, and combined without a subclass for each combination.

## Problem it solves

You have a `Logger` and want optional timestamping, JSON encoding, and redaction. Subclassing gives you one class per combination (2^3 = 8 and doubling per feature), and inheritance is fixed at compile time. Also, many languages forbid extending a final class.

## Structure

- **Component interface** shared by everything.
- **Concrete component:** the base object.
- **Base decorator:** implements the interface, holds a Component, forwards every call.
- **Concrete decorators:** override a method, add behavior, then call the wrapped object.

The client composes the stack: `Redact(Timestamp(ConsoleLogger()))`. Order matters: redacting before or after timestamping can give different output.

## Minimal example

```python
import time

class Logger:
    def log(self, msg: str) -> None: print(msg)

class Timestamped:
    def __init__(self, inner): self.inner = inner
    def log(self, msg): self.inner.log(f"{int(time.time())} {msg}")

class Redacted:
    def __init__(self, inner, secret: str):
        self.inner, self.secret = inner, secret
    def log(self, msg): self.inner.log(msg.replace(self.secret, "***"))

log = Redacted(Timestamped(Logger()), "hunter2")
log.log("password=hunter2")
```

Java's `BufferedReader(new InputStreamReader(...))` and `Collections.unmodifiableList` are the classic real instances; Python's `@decorator` syntax is the same idea applied to functions.

## Tradeoffs

- Add or remove behavior at runtime; single-purpose small classes.
- Hard to remove one wrapper from the middle of a stack; behavior can depend on order.
- Initialization code gets ugly (`A(B(C(x)))`); a builder or factory helps.
- Debugging stack traces become deep.

**When not to use it:** if there is a fixed, small set of variants, a flag or subclass is simpler.

**Differs from Proxy:** a decorator is assembled by the client to add features; a proxy manages access and often builds its own target. **Differs from Chain of Responsibility:** decorators always delegate, while a handler may stop the chain.

## Where this shows up in the handbook

- Lesson: [Decorator pattern](../../../../06-lld/03-design-patterns/02-structural/decorator-pattern.md)
- Previous: [Composite](03-composite.md). Next: [Facade](05-facade.md)
