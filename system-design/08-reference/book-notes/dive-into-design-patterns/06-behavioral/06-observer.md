---
module: "System Design / Reference"
topic: "Observer"
subtopic: "Subscription and notification between objects"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "behavioral", "observer"]
status: "unread"
---

# Observer

**The point.** One object's state changes and several others need to react, but the source should not know who they are or how many. Observer gives the source a subscriber list and a single `notify` loop, so listeners can be added or removed at runtime without touching the source. Also called Listener or Event-Subscriber.

## Problem it solves

Polling makes every consumer ask "anything new?" repeatedly. Hard-coding the source to call each consumer by name makes it depend on all of them. Observer inverts this: consumers register, the source broadcasts through one narrow interface.

## Structure

- **Publisher (subject):** holds state and a list of subscribers; exposes `subscribe`, `unsubscribe`, and calls `update` on each when something changes.
- **Subscriber interface:** usually one method, `update(event)`.
- **Concrete subscribers:** react however they like.
- **Payload choice:** push the changed data in the call, or pass the publisher and let subscribers pull what they need. Push is simpler; pull avoids sending data nobody wants.

```java
interface PriceListener { void onPrice(String symbol, double price); }

class Ticker {
    private final List<PriceListener> listeners = new CopyOnWriteArrayList<>();
    void subscribe(PriceListener l)   { listeners.add(l); }
    void unsubscribe(PriceListener l) { listeners.remove(l); }
    void publish(String symbol, double price) {
        for (PriceListener l : listeners) l.onPrice(symbol, price);
    }
}
```

`CopyOnWriteArrayList` matters: a listener that unsubscribes itself during `onPrice` would otherwise cause a `ConcurrentModificationException`.

## Tradeoffs

- Open/Closed: new subscribers need no change to the publisher.
- Notification order is not guaranteed and should not be relied on.
- Lapsed listeners: forgetting to unsubscribe leaks memory (the publisher keeps a strong reference). Use weak references or explicit lifecycle hooks.
- Cascades: a subscriber that mutates the publisher can trigger infinite or hard-to-trace update chains.
- Synchronous by default: one slow subscriber blocks the rest and the publisher.

## The distributed version

In-process Observer is a method call. Across services the same shape becomes pub/sub: publisher writes to a topic, a broker (Kafka, RabbitMQ, SNS) holds it, subscribers consume independently. What changes is everything the pattern ignores: delivery guarantees (at-least-once means subscribers must be idempotent), ordering (per partition in Kafka), replay, backpressure, and failure isolation, since a dead consumer no longer blocks the producer. See [message brokers](../../../../02-building-blocks/04-coordination/01-message-brokers.md).

## When not to use it

If there is exactly one consumer known at compile time, a direct call is clearer. If you need guaranteed order or a transactional outcome across listeners, Observer's loose coupling works against you.

## Versus nearest patterns

Mediator centralizes many-to-many communication in one coordinator that knows everyone; Observer is one-to-many and the publisher knows nobody. Chain of Responsibility passes one request along until someone handles it; Observer delivers to all.

## Where this shows up in the handbook

- Lesson: [Observer pattern](../../../../06-lld/03-design-patterns/03-behavioral/observer-pattern.md)
- Related: [Mediator](../../../../06-lld/03-design-patterns/03-behavioral/mediator-pattern.md), [message brokers](../../../../02-building-blocks/04-coordination/01-message-brokers.md)
- Previous: [Memento](05-memento.md). Next: [State](07-state.md)
