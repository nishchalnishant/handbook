---
module: "System Design / Reference"
topic: "Bridge"
subtopic: "Abstraction vs implementation hierarchies, composition over inheritance"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "structural", "bridge"]
status: "unread"
---

# Bridge

**The point.** When a class hierarchy grows along two independent dimensions, inheritance multiplies classes (M x N). Bridge splits the dimensions into two hierarchies and connects them with a reference, so each can grow on its own (M + N).

## Problem it solves

A notification system has message kinds (Alert, Digest) and channels (Email, SMS, Push). With inheritance you write AlertEmail, AlertSms, AlertPush, DigestEmail, and so on: 6 classes now, and a fourth channel adds 2 more. Add a new kind and you edit every channel branch.

## Structure

- **Abstraction:** the high-level class the client uses (the message kind). Holds a reference to an implementation and delegates the platform-specific work.
- **Implementation interface:** a small set of primitive operations (`deliver(text)`).
- **Concrete implementations:** Email, SMS, Push.
- **Refined abstractions:** Alert, Digest, which extend the abstraction without caring which channel is behind it.

The "abstraction" and "implementation" here are not language interfaces versus classes. The abstraction is the control layer; the implementation does the real work.

## Minimal example

```python
from abc import ABC, abstractmethod

class Channel(ABC):
    @abstractmethod
    def deliver(self, text: str) -> None: ...

class Email(Channel):
    def deliver(self, text): print("email:", text)

class Sms(Channel):
    def deliver(self, text): print("sms:", text[:160])

class Notification:
    def __init__(self, channel: Channel):
        self.channel = channel
    def send(self, body: str): self.channel.deliver(body)

class Alert(Notification):
    def send(self, body: str): super().send("[ALERT] " + body)

Alert(Sms()).send("disk 95%")
```

## Tradeoffs

- 3 kinds x 3 channels is 6 classes instead of 9; the gap widens fast.
- Can switch the implementation at runtime.
- More indirection; overkill if there is only one dimension of variation.

**When not to use it:** if one axis will never vary, a plain interface plus one class is enough.

**Differs from Adapter:** Adapter fixes a mismatch after the fact; Bridge is a design-time split. Structurally it also resembles Strategy, but Bridge organizes whole hierarchies while Strategy swaps one algorithm.

## Where this shows up in the handbook

- Lesson: [Bridge pattern](../../../../06-lld/03-design-patterns/02-structural/bridge-pattern.md)
- Previous: [Adapter](01-adapter.md). Next: [Composite](03-composite.md)
