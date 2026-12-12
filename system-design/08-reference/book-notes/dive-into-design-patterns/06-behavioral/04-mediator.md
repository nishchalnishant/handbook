---
module: "System Design / Reference"
topic: "Mediator"
subtopic: "Routing component communication through a central coordinator"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "behavioral", "mediator"]
status: "unread"
---

# Mediator

**The point.** When many objects talk directly to each other, the number of dependencies grows toward N squared, and no component can be changed or reused alone. Mediator takes those peer-to-peer references away. Components only know the mediator, and the mediator knows the rules about who reacts to what.

## Problem it solves

Think of a checkout form: ticking "gift" shows a message field, choosing "pickup" hides the address block, an invalid email disables the submit button. If every widget holds references to the others and toggles them, none of them works outside this form. The interaction rules are real, but they are smeared across every class.

## Structure

- **Mediator interface:** typically one method such as `notify(sender, event)`.
- **Concrete mediator:** owns references to the components and contains the coordination rules.
- **Components:** each holds only a reference to the mediator and reports events to it, never calling a sibling directly.

```python
class Form:
    def __init__(self):
        self.gift = Checkbox(self)
        self.message = TextBox(self)

    def notify(self, sender, event):
        if sender is self.gift and event == "toggle":
            self.message.visible = self.gift.checked

class Checkbox:
    def __init__(self, med):
        self.med, self.checked = med, False

    def click(self):
        self.checked = not self.checked
        self.med.notify(self, "toggle")

class TextBox:
    def __init__(self, med):
        self.med, self.visible = med, False

f = Form()
f.gift.click()
print(f.message.visible)
```

## The god-object risk

The mediator absorbs the interaction logic, so it can grow into the one class everybody fears editing. You have swapped a web of dependencies for a hub. Keep it manageable by splitting one mediator per cohesive group (one per dialog, one per chat room) and by keeping it to coordination rather than business rules.

## Tradeoffs and when not to use it

- Gain: components become reusable and testable alone; interaction logic lives in one place.
- Cost: the mediator is a single point of complexity and can hide control flow.
- Skip it if only two or three objects interact in a simple way; direct calls are clearer. Typical homes are UI dialogs, chat rooms, air-traffic style coordination, and message buses.

## How it differs from nearby patterns

- **Observer:** Observer is a one-way broadcast where subscribers choose to listen. Mediator is a two-way hub with rules. A mediator is often built on Observer: components publish to it as subscribers.
- **Facade:** a Facade is a one-directional simplified entry into a subsystem, and the subsystem does not know about it. Mediator's components know it and talk through it.
- **Command and Chain of Responsibility:** other ways of connecting senders and receivers; see the [overview](00-behavioral-overview.md).

## Where this shows up in the handbook

- Handbook lesson: [Mediator](../../../../06-lld/03-design-patterns/03-behavioral/mediator-pattern.md).
- Previous: [Iterator](03-iterator.md). Next: [Memento](05-memento.md).
