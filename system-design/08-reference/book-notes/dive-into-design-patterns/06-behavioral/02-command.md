---
module: "System Design / Reference"
topic: "Command"
subtopic: "Turning a request into an object so it can be queued, logged, and undone"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "behavioral", "command"]
status: "unread"
---

# Command

**The point.** Normally a button, scheduler, or API handler calls a method directly, so it knows exactly what it is invoking. Command wraps "call this method on that object with these arguments" into an object of its own. Once an action is data, you can store it, queue it, send it elsewhere, log it, and reverse it.

## Problem it solves

A text editor has a toolbar button, a menu item, and a keyboard shortcut for "copy". If each widget subclass contains the copy logic, you get duplication, and the UI classes become coupled to the document model. Undo is worse: nothing remembers what was done, so there is nothing to reverse.

## Structure

- **Command interface:** usually a single `execute()`; add `undo()` if reversible.
- **Concrete command:** holds the receiver and the arguments, and calls the receiver in `execute()`.
- **Receiver:** the object that does the real work.
- **Invoker:** triggers commands without knowing what they do (button, queue worker, scheduler).
- **Client:** builds the command and wires it to the invoker.

The invoker should do nothing except call `execute()`. Business logic belongs in the receiver; a command that grows its own logic is a sign you merged the two roles.

```python
class Command:
    def execute(self): ...
    def undo(self): ...

class Deposit(Command):
    def __init__(self, account, amount):
        self.account, self.amount = account, amount

    def execute(self):
        self.account["bal"] += self.amount

    def undo(self):
        self.account["bal"] -= self.amount

acct = {"bal": 10}
history = []
cmd = Deposit(acct, 5)
cmd.execute()
history.append(cmd)
history.pop().undo()
print(acct)
```

## What the object form buys you

- **Undo/redo:** keep a stack of executed commands. Undo can either invert the operation (as above) or restore a Memento captured before running.
- **Queueing and scheduling:** serialize commands and run them later or on another machine; job queues are this pattern.
- **Logging and replay:** an append-only log of commands lets you rebuild state or audit history, which is the idea under event sourcing.
- **Macros and transactions:** a composite command runs several sub-commands, and a failure midway can roll back the ones that finished.
- **Parameterizing callers:** a button holds "some command" rather than a hardcoded method.

## Modern shortcut

If the action needs no undo and no serialization, a lambda or function reference is a Command with less ceremony. Reach for the full class form when you need state (arguments, previous value), `undo`, or persistence.

## Tradeoffs and when not to use it

Every action becomes a class, which is noise if you simply call a method and never queue, undo, or log. Undo is also harder than it looks: non-invertible operations (delete without a backup) require storing prior state, and long histories cost memory. Skip the pattern for simple synchronous calls.

## Relations to other patterns

- **Strategy:** both wrap behavior in an object, but a Strategy is one interchangeable way of doing a single job, while a Command represents a specific request to be executed, perhaps later.
- **Memento:** pairs with Command for undo.
- **Chain of Responsibility:** handlers can be commands.
- **Observer/Mediator:** other ways to wire senders and receivers; see the [overview](00-behavioral-overview.md).

## Where this shows up in the handbook

- Handbook lesson: [Command](../../../../06-lld/03-design-patterns/03-behavioral/command-pattern.md).
- Previous: [Chain of Responsibility](01-chain-of-responsibility.md). Next: [Iterator](03-iterator.md).
