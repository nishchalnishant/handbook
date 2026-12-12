---
module: "System Design / Reference"
topic: "Memento"
subtopic: "Snapshotting and restoring state without breaking encapsulation"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "behavioral", "memento"]
status: "unread"
---

# Memento

**The point.** Undo and checkpointing need a copy of an object's internal state, but the state is private for good reasons. Making fields public just so an external history class can copy them breaks encapsulation. Memento lets the object produce its own snapshot, an opaque token that others can store but not read, and later accept it back to restore itself.

## Problem it solves

A drawing tool wants multi-level undo. An external "history" class could copy every field before each edit, but that requires access to all of them, and any field added later silently goes missing from the copy. The object itself knows what its state is, so it should be the one to capture it.

## Structure

- **Originator:** the object whose state is saved; has `save()` returning a memento and `restore(m)`.
- **Memento:** an immutable value object holding the snapshot. Only the originator can read it.
- **Caretaker:** keeps a stack of mementos and decides when to save or restore, but never looks inside.

```python
class Editor:
    def __init__(self):
        self._text = ""

    def type(self, s):
        self._text += s

    def save(self):
        return _Snapshot(self._text)

    def restore(self, snap):
        self._text = snap._text

class _Snapshot:
    def __init__(self, text):
        self._text = text

ed, stack = Editor(), []
stack.append(ed.save())
ed.type("hello")
ed.restore(stack.pop())
print(repr(ed._text))
```

Python only signals privacy by convention. In Java you enforce it: a private nested class, or a public marker interface for callers with the real accessors visible only to the originator. The narrow interface hands out a handle that caretakers can store but not poke.

## Making it affordable

Full copies per edit add up quickly. Common mitigations: store diffs or deltas rather than whole states; cap the history length; snapshot only at coarse boundaries (per command, not per keystroke); and use structural sharing or persistent data structures so unchanged parts are not duplicated. Mementos must also be immutable and deep copies, otherwise later mutation corrupts old snapshots.

## Tradeoffs and when not to use it

- Gain: undo without exposing internals; originator keeps a simple interface.
- Cost: memory and copy time; caretakers must manage lifetimes or they leak.
- Skip it when the state is small and public anyway, or when an inverse operation is cheap and exact; a Command with `undo()` is lighter. Serialization (JSON, pickling) is a heavier alternative when snapshots must persist, but it exposes the format.

## Relations to other patterns

- **Command:** the usual partner. Command performs the action and a memento holds the pre-action state for undo. When an operation is cleanly invertible, Command alone suffices.
- **Iterator:** can use a memento to save its position.
- **Prototype:** if the state is simple and you do not mind exposing it, cloning the object can stand in for a memento.

## Where this shows up in the handbook

- Handbook lesson: [Memento](../../../../06-lld/03-design-patterns/03-behavioral/memento-pattern.md).
- Previous: [Mediator](04-mediator.md). Next: [Observer](06-observer.md).
