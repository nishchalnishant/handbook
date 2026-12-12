---
module: "System Design / Reference"
topic: "Builder"
subtopic: "Step-by-step construction, director, fluent builders"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "creational", "builder"]
status: "unread"
---

# Builder

**The point.** Some objects need many parameters, most of them optional, or must be assembled in stages. Builder pulls construction out into a separate object that exposes one method per step and returns the finished product at the end. You stop writing constructors like `new Request(url, null, null, 30, true, null)`.

## Problem it solves

Two bad options exist without it. A giant constructor with a dozen parameters (many null at most call sites), or a subclass for every combination of options. Builder gives you a third: set only what you need, in readable calls.

## Structure

- **Builder interface**: the construction steps common to all variants.
- **Concrete builders**: implement the steps and hold the partial result. Different builders can yield products that are not even of the same class (an HTML document and a plain-text document from the same steps).
- **Product**: the finished object.
- **Director** (optional): a class that knows a recipe, i.e. which steps in which order, such as "minimal request" versus "authenticated JSON request". The client can also drive the builder directly.

```java
class HttpRequest {
    final String url; final int timeoutSec; final String body;
    private HttpRequest(Builder b) { url = b.url; timeoutSec = b.timeoutSec; body = b.body; }

    static class Builder {
        private final String url;          // required
        private int timeoutSec = 30;       // defaults
        private String body;
        Builder(String url) { this.url = url; }
        Builder timeout(int s) { this.timeoutSec = s; return this; }
        Builder body(String b) { this.body = b; return this; }
        HttpRequest build() { return new HttpRequest(this); }
    }
}
// new HttpRequest.Builder("https://x.io").timeout(5).body("{}").build();
```

Returning `this` from each step gives the fluent chain. Put validation in `build()` so you never hand out half-built objects. The product stays immutable because only the builder mutates.

## Tradeoffs

- Pro: readable calls, defaults, immutable products, reusable recipes, construction code isolated from business logic.
- Con: extra class per product; the code grows. Required fields are not compile-time enforced unless you use staged builders.

**When not to use it:** objects with two or three parameters. In modern Java a `record` or a plain constructor wins there.

**Versus Abstract Factory:** Abstract Factory returns a product right away and focuses on families; Builder assembles one product across several calls and returns it at the end.

## Where this shows up in the handbook
- [Builder lesson](../../../../06-lld/03-design-patterns/01-creational/builder-pattern.md)
- [Single responsibility](../../../../06-lld/02-solid-principles/01-single-responsibility.md)
- Previous: [Abstract Factory](02-abstract-factory.md). Next: [Prototype](04-prototype.md)
