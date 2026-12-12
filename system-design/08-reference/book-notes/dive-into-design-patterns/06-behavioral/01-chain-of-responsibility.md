---
module: "System Design / Reference"
topic: "Chain of Responsibility"
subtopic: "Passing a request along handlers until one deals with it"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "behavioral", "chain-of-responsibility"]
status: "unread"
---

# Chain of Responsibility

**The point.** A request has to pass several independent checks or processing steps, and hard-wiring them into one method makes it grow forever and impossible to reuse. Chain of Responsibility turns each step into a handler with the same interface and a link to the next one. Each handler either deals with the request, stops it, or forwards it.

## Problem it solves

Picture an upload endpoint that must authenticate, rate-limit, validate size, scan for malware, and only then store the file. Written inline, it is one long function; adding a step means editing it, and a different endpoint that needs only auth and rate limiting cannot borrow the pieces. Checks also tend to depend on each other's order, and that order ends up buried in code.

## Structure

- **Handler interface:** one method (`handle(request)`) and a way to set the next handler.
- **Base handler (optional):** stores the next link and holds the forwarding boilerplate.
- **Concrete handlers:** do their one job, then decide whether to call the next.
- **Client:** assembles the chain once, usually in a factory or config, and sends requests to the head.

The client may start the request at any link, and handlers can be reordered or swapped without touching one another.

```python
class Handler:
    def __init__(self, nxt=None):
        self.nxt = nxt

    def handle(self, req):
        if self.nxt:
            return self.nxt.handle(req)
        return "ok"

class Auth(Handler):
    def handle(self, req):
        if not req.get("user"):
            return "401"
        return super().handle(req)

class RateLimit(Handler):
    def handle(self, req):
        if req.get("count", 0) > 100:
            return "429"
        return super().handle(req)

chain = Auth(RateLimit())
print(chain.handle({"user": "a", "count": 5}))
```

## Two meanings of "handled"

In the strict form, the first handler that can take the request does so and the chain stops (exception-style dispatch, approval escalation). In the pipeline form, every handler runs and any one may veto (servlet filters, middleware, logging pipelines). Know which one you are building; mixing them produces chains where nobody is sure whether a request was actually processed. Also decide what happens when the chain ends with nobody handling it: silently dropping a request is the classic bug, so give the chain an explicit default or error.

## Tradeoffs

- Gain: single-responsibility handlers, reorderable, configurable at runtime.
- Cost: no guarantee that a request gets handled; debugging means walking the chain; long chains add call-stack depth and latency.
- Order is behavior. Two chains with the same handlers in different order are different programs, so test the order.

## When not to use it

If you have two fixed steps, or the order never changes, a plain function calling two functions is clearer. Also avoid it when exactly one of N handlers is chosen by an obvious key; use a dictionary lookup or Strategy.

## Relations to other patterns

- **Command:** handlers can be Commands, or the request itself can be a Command object travelling through the chain.
- **Composite:** a leaf passes an event up through its parents; the parent links form the chain.
- **Decorator:** structurally close, but a decorator always delegates and adds behavior, while a chain handler may stop the request. That ability to cut off is the main difference.
- **Mediator and Observer:** the other ways to connect senders to receivers; see the [overview](00-behavioral-overview.md).

Real examples: servlet filters, Express/ASGI middleware, logging handler hierarchies, DOM event bubbling.

## Where this shows up in the handbook

- Handbook lesson: [Chain of Responsibility](../../../../06-lld/03-design-patterns/03-behavioral/chain-of-responsibility.md).
- Previous: [Behavioral overview](00-behavioral-overview.md). Next: [Command](02-command.md).
