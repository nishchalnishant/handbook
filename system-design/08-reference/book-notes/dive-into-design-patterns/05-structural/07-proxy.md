---
module: "System Design / Reference"
topic: "Proxy"
subtopic: "Virtual, protection, caching, remote proxies"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "structural", "proxy"]
status: "unread"
---

# Proxy

**The point.** A proxy implements the same interface as a real service object and stands in for it, so it can do something before or after forwarding the call: create the object late, check permissions, cache, log, or cross a network. The client cannot tell the difference, so existing code needs no change.

## Problem it solves

An image-heavy report loads a 50 MB scan only if someone opens the page. Loading all of them at startup wastes seconds and RAM. You cannot edit the loader class (third-party), and you do not want `if loaded` checks in every caller.

## Common kinds

| Kind | What it does |
|---|---|
| Virtual | Delays expensive creation until first use |
| Protection | Checks caller rights before forwarding |
| Caching | Stores results of repeated requests |
| Remote | Local stand-in for an object in another process or host (gRPC stubs, RMI) |
| Logging / smart reference | Records calls, counts references, releases resources |

## Structure

A shared **service interface**, the **real service**, and a **proxy** that holds (or lazily creates) a real service and implements the same interface. Clients depend only on the interface.

## Minimal example

```python
from abc import ABC, abstractmethod

class Image(ABC):
    @abstractmethod
    def render(self) -> str: ...

class RealImage(Image):
    def __init__(self, path): self.path = path; print("loading", path)
    def render(self): return f"pixels of {self.path}"

class LazyImage(Image):
    def __init__(self, path): self.path, self._real = path, None
    def render(self):
        if self._real is None:
            self._real = RealImage(self.path)
        return self._real.render()

img = LazyImage("scan.png")   # nothing loaded yet
img.render()                  # loads now, once
```

## Tradeoffs

- Control over lifecycle and access without touching the service or its clients.
- Extra class and latency; the first call through a lazy proxy can be slow.
- A remote proxy hides the network but not its failures: timeouts and partial errors still surface, so the abstraction leaks.

**When not to use it:** if there is no access concern, plain direct calls are clearer.

**Differs from Decorator:** same interface, but a proxy usually manages the lifecycle of its target and controls access, whereas a decorator is composed by the client to add features. **Differs from Adapter:** a proxy keeps the interface.

## Where this shows up in the handbook

- Lesson: [Proxy pattern](../../../../06-lld/03-design-patterns/02-structural/proxy-pattern.md)
- Previous: [Flyweight](06-flyweight.md). Next chapter: [Behavioral overview](../06-behavioral/00-behavioral-overview.md)
