---
module: "System Design / Reference"
topic: "State"
subtopic: "Behavior that changes with internal state"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "behavioral", "state"]
status: "unread"
---

# State

**The point.** An object behaves differently depending on which mode it is in, and the code for that has turned into a thicket of `if (status == X)` checks repeated across methods. State moves each mode into its own class and makes the object delegate to whichever one is current. It is the object-oriented form of a finite state machine.

## Problem it solves

Take an order with states `NEW`, `PAID`, `SHIPPED`, `CANCELLED`. Every method (`pay`, `ship`, `cancel`) begins with a switch over the status, and each new state touches every method. Transitions are scattered, so nobody can see the whole machine at once.

## Structure

- **Context:** holds a reference to the current state object and forwards operations to it.
- **State interface:** declares the operations that vary by mode.
- **Concrete states:** implement them for one mode each, and decide the next state.
- **Who triggers transitions:** usually the states themselves (they call `context.setState(...)`), which keeps transition rules next to the behavior they govern. Letting the context decide is fine for tiny machines.

```java
interface OrderState { void pay(Order o); void ship(Order o); }

class New implements OrderState {
    public void pay(Order o)  { o.setState(new Paid()); }
    public void ship(Order o) { throw new IllegalStateException("not paid"); }
}
class Paid implements OrderState {
    public void pay(Order o)  { /* idempotent: ignore */ }
    public void ship(Order o) { o.setState(new Shipped()); }
}
```

States with no instance fields can be shared singletons.

## Tradeoffs

- Wins when there are many states and transitions that change often. Illegal transitions become impossible by construction, since the method simply does not exist or throws in that state.
- Overkill for two or three states that rarely change; an enum plus a switch is shorter and easier to read.
- Class count grows with states, and the whole machine is spread over files.

## State vs Strategy

Structurally identical (context delegates to an interchangeable object), different in intent and in who knows what.

| | State | Strategy |
|---|---|---|
| Who picks the object | The states, as a result of events | The client, from outside |
| Do variants know each other | Yes, they name successor states | No, fully independent |
| Changes during object life | Constantly | Rarely, usually set once |
| Question answered | "What mode am I in?" | "Which algorithm should I use?" |

## When not to use it

Skip it when transitions are data, not code (a transition table or a workflow engine fits better), or when you only have a flag and two behaviors.

## Where this shows up in the handbook

- Lesson: [State pattern](../../../../06-lld/03-design-patterns/03-behavioral/state-pattern.md)
- Compare: [Strategy pattern](../../../../06-lld/03-design-patterns/03-behavioral/strategy-pattern.md)
- Previous: [Observer](06-observer.md). Next: [Strategy](08-strategy.md)
