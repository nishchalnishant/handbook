---
module: "System Design / Low-Level Design"
topic: "Command Pattern"
subtopic: "Encapsulating requests as objects for undo/redo, queuing, logging, and macro composition"
prerequisites: ["../../02-solid-principles/01-single-responsibility.md", "../../02-solid-principles/02-open-closed.md"]
difficulty: "beginner"
tags: ["lld", "design-patterns", "behavioral", "command", "undo-redo", "java"]
status: "unread"
---

# Command Pattern

```mermaid
classDiagram
    class Command {
        <<interface>>
        +execute()
        +undo()
    }
    class RemoteControl {
        -Command[] slots
        -Deque~Command~ undoStack
        -Deque~Command~ redoStack
        +pressButton(int slot)
        +undo()
        +redo()
    }
    class Light {
        +on()
        +off()
    }
    class AC {
        +on()
        +off()
    }
    class LightOnCommand {
        -Light light
        +execute()
        +undo()
    }
    class ACOnCommand {
        -AC ac
        +execute()
        +undo()
    }
    class MacroCommand {
        -List~Command~ commands
        +execute()
        +undo()
    }
    Command <|.. LightOnCommand
    Command <|.. ACOnCommand
    Command <|.. MacroCommand
    RemoteControl o-- Command : "invokes & tracks"
    MacroCommand o-- Command : "composes"
    LightOnCommand --> Light : "receives"
    ACOnCommand --> AC : "receives"
```

## 1. The Problem & Intuition

You are building a `RemoteControl` for smart home devices (`Light`, `AC`). Product wants one-button control, multi-level undo, and a "Night Mode" macro button that triggers several devices at once. The direct approach wires the remote straight to each device and tracks a `lastAction` string:

```java
class NaiveRemoteControl {
    private final Light light;
    private final AC ac;
    private String lastAction = "";

    public void pressButton(String device, String action) {
        if (device.equals("LIGHT") && action.equals("ON")) {
            light.on();
            lastAction = "LIGHT_ON";
        } else if (device.equals("AC") && action.equals("ON")) {
            ac.on();
            lastAction = "AC_ON";
        }
        // adding Fan edits both pressButton() and undo()
    }

    public void undo() {
        if (lastAction.equals("LIGHT_ON")) light.off();
        else if (lastAction.equals("AC_ON")) ac.off();
    }
}
```

Four things break immediately. Every new device (`Fan`, `Blinds`) forces edits to both `pressButton` and `undo` (OCP violation). The `undo` method is a fragile mirror of `pressButton`, doubling maintenance per action. Tracking one `lastAction` string makes multi-level undo/redo and macros impossible. And `RemoteControl` is tightly coupled to every concrete device API (`light.on()`, `ac.on()`, `fan.setSpeed()`).

The constraint is that **an action must become a first-class object that carries its own receiver, parameters, execution logic, and inverse**. The **Command** pattern encapsulates a request as an object implementing `execute()` (and optionally `undo()`). Mental model: a restaurant order ticket. The waiter (Invoker) writes the order onto a ticket (Command) and drops it in the kitchen queue; the waiter does not cook, the kitchen (Receiver) does not care who took the order, tickets can be queued, logged, or cancelled before cooking starts.

## 2. First-Principles Mechanics

Four participants form the pattern:

| Participant | Role | Example |
|---|---|---|
| **Command** | Declares `execute()` and optional `undo()` | `Command` |
| **Concrete Command** | Binds a receiver + arguments; implements forward and inverse work | `LightOnCommand`, `InsertTextCommand` |
| **Receiver** | Domain object that performs the actual work | `Light`, `AC`, `TextDocument` |
| **Invoker** | Triggers `command.execute()` and manages history/queues; knows zero receivers | `RemoteControl` |

In Java, `Runnable` and `Callable` passed to `ExecutorService.submit()` are Commands without undo—since Java 8, simple one-off commands collapse cleanly to lambdas or method references. Once a request is an object, four capabilities come for free:

- **Multi-level undo/redo:** Push executed commands onto `undoStack`; `undo()` pops, calls `cmd.undo()`, and pushes onto `redoStack`. Any fresh `execute()` clears `redoStack` to prevent orphaned future branches.
- **Macros:** A `MacroCommand` holds `List<Command>` (Composite + Command): `execute()` runs forward `0..k-1`, and `undo()` reverses `k-1..0`.
- **Queuing & async workers:** Push serialized commands onto Kafka, Redis, or an `ExecutorService` queue for deferred execution and retry.
- **Audit & crash recovery:** Persist commands as a write-ahead log (WAL) and replay them to reconstruct state.

### Command versus its neighbours

| Pattern | Core representation | Undo mechanism | Memory per step | Best when |
|---|---|---|---|---|
| **Command** | Action + receiver + args (`execute`/`undo`) | Inverse operation | $O(1)$ delta (tiny) | Actions are cleanly reversible (`insert` <-> `delete`), queued, or batched |
| **[Memento](memento-pattern.md)** | Opaque snapshot of internal state | Load prior snapshot | $O(\text{state size})$ (heavy unless diffed) | Operations are irreversible or complex to invert (pixel brush, physics step) |
| **[Strategy](strategy-pattern.md)** | Pure interchangeable algorithm | Not applicable | $O(1)$ | Deciding *how* to compute one thing right now |
| **[Chain of Responsibility](chain-of-responsibility.md)** | Pipeline of candidate handlers | Not applicable | $O(1)$ | Sender does not know *who* will handle the request |

Real text editors combine Command and Memento: store lightweight Command objects for every keystroke, and save periodic Memento checkpoints every $N$ edits so long replays never stall.

## 3. Worked Numerical / Trace Example

Trace of `RemoteControl` starting with `Light = OFF`, `AC = OFF`, empty `undoStack` and `redoStack`:

| Step | Action | `Light` | `AC` | `undoStack` (top first) | `redoStack` (top first) |
|---|---|---|---|---|---|
| 1 | `pressButton(LightOn)` | ON | OFF | `[LightOn]` | `[]` |
| 2 | `pressButton(ACOn)` | ON | ON | `[ACOn, LightOn]` | `[]` |
| 3 | `pressButton(LightOff)` | OFF | ON | `[LightOff, ACOn, LightOn]` | `[]` |
| 4 | `undo()` | ON | ON | `[ACOn, LightOn]` | `[LightOff]` |
| 5 | `undo()` | ON | OFF | `[LightOn]` | `[ACOn, LightOff]` |
| 6 | `redo()` | ON | ON | `[ACOn, LightOn]` | `[LightOff]` |
| 7 | `pressButton(NightMacro)` | OFF | OFF | `[NightMacro, ACOn, LightOn]` | `[]` (cleared!) |

Notice step 7: executing a new command clears `[LightOff]` from `redoStack`, because the user started a new timeline branch.

**Memory comparison (undo history):** On a 1 MB document with 1,000 single-character inserts, a `Command` storing `(position, insertedText)` takes roughly `48 bytes * 1,000 = 48 KB`. Storing full `1 MB` state snapshots per keystroke would consume `1,000 MB` (about `1 GB`) for the exact same 1,000 edits—a ~20,000x memory difference.

## 4. Minimal Code / Config / Execution Pattern

Java smart remote with undo, redo, macro rollback, and stateful undo (`prevSpeed` capture before mutating the receiver):

```java
import java.util.*;

class Light {
    public void on()  { System.out.println("Light ON"); }
    public void off() { System.out.println("Light OFF"); }
}

class Fan {
    private int speed = 0; // 0=OFF, 1=LOW, 2=HIGH
    public void setSpeed(int speed) {
        this.speed = speed;
        System.out.println("Fan speed -> " + speed);
    }
    public int getSpeed() { return speed; }
}

interface Command {
    void execute();
    void undo();
}

class LightOnCommand implements Command {
    private final Light light;
    LightOnCommand(Light light) { this.light = light; }
    public void execute() { light.on(); }
    public void undo()    { light.off(); }
}

class LightOffCommand implements Command {
    private final Light light;
    LightOffCommand(Light light) { this.light = light; }
    public void execute() { light.off(); }
    public void undo()    { light.on(); }
}

class FanHighCommand implements Command {
    private final Fan fan;
    private int prevSpeed; // captured at execute() time for accurate undo

    FanHighCommand(Fan fan) { this.fan = fan; }

    public void execute() {
        prevSpeed = fan.getSpeed();
        fan.setSpeed(2);
    }

    public void undo() {
        fan.setSpeed(prevSpeed);
    }
}

class MacroCommand implements Command {
    private final List<Command> commands;
    MacroCommand(List<Command> commands) { this.commands = List.copyOf(commands); }

    public void execute() {
        for (Command c : commands) c.execute();
    }

    public void undo() {
        for (int i = commands.size() - 1; i >= 0; i--) {
            commands.get(i).undo(); // reverse order
        }
    }
}

class RemoteControl {
    private final Deque<Command> undoStack = new ArrayDeque<>();
    private final Deque<Command> redoStack = new ArrayDeque<>();

    public void submit(Command cmd) {
        cmd.execute();
        undoStack.push(cmd);
        redoStack.clear();
    }

    public void undo() {
        if (!undoStack.isEmpty()) {
            Command cmd = undoStack.pop();
            cmd.undo();
            redoStack.push(cmd);
        }
    }

    public void redo() {
        if (!redoStack.isEmpty()) {
            Command cmd = redoStack.pop();
            cmd.execute();
            undoStack.push(cmd);
        }
    }
}

public class Main {
    public static void main(String[] args) {
        Light light = new Light();
        Fan fan = new Fan();
        fan.setSpeed(1); // LOW

        RemoteControl remote = new RemoteControl();
        remote.submit(new LightOnCommand(light));
        remote.submit(new FanHighCommand(fan)); // remembers prevSpeed = 1
        remote.undo();                          // restores Fan to 1 (not 0)
        remote.redo();                          // back to 2
        remote.submit(new MacroCommand(List.of(new LightOffCommand(light))));
    }
}
```

Python equivalent for a text editor with `InsertCommand` and `DeleteCommand` supporting multi-level undo/redo:

```python
from collections import deque
from typing import Protocol


class Command(Protocol):
    def execute(self) -> None: ...
    def undo(self) -> None: ...


class TextDocument:
    def __init__(self) -> None:
        self.text = ""

    def insert(self, pos: int, s: str) -> None:
        self.text = self.text[:pos] + s + self.text[pos:]

    def delete(self, pos: int, length: int) -> str:
        removed = self.text[pos : pos + length]
        self.text = self.text[:pos] + self.text[pos + length :]
        return removed


class InsertCommand:
    def __init__(self, doc: TextDocument, pos: int, s: str) -> None:
        self._doc, self._pos, self._s = doc, pos, s

    def execute(self) -> None:
        self._doc.insert(self._pos, self._s)

    def undo(self) -> None:
        self._doc.delete(self._pos, len(self._s))


class DeleteCommand:
    def __init__(self, doc: TextDocument, pos: int, length: int) -> None:
        self._doc, self._pos, self._length = doc, pos, length
        self._deleted = ""

    def execute(self) -> None:
        self._deleted = self._doc.delete(self._pos, self._length)

    def undo(self) -> None:
        self._doc.insert(self._pos, self._deleted)


class EditorHistory:
    def __init__(self, max_history: int = 100) -> None:
        self._undo: deque[Command] = deque(maxlen=max_history)
        self._redo: list[Command] = []

    def run(self, cmd: Command) -> None:
        cmd.execute()
        self._undo.append(cmd)
        self._redo.clear()

    def undo(self) -> None:
        if self._undo:
            cmd = self._undo.pop()
            cmd.undo()
            self._redo.append(cmd)

    def redo(self) -> None:
        if self._redo:
            cmd = self._redo.pop()
            cmd.execute()
            self._undo.append(cmd)


doc = TextDocument()
history = EditorHistory()
history.run(InsertCommand(doc, 0, "Hello "))
history.run(InsertCommand(doc, 6, "World"))
history.run(DeleteCommand(doc, 5, 6))
print(doc.text)  # "Hello"
history.undo()
print(doc.text)  # "Hello World"
history.redo()
print(doc.text)  # "Hello"
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Missing pre-state capture** | `FanHighCommand.undo()` turns fan OFF instead of back to LOW | Command assumed binary state instead of reading `prevSpeed` inside `execute()` | Snapshot the exact delta (`prevSpeed`, `deletedText`) during `execute()` |
| **Stale redo branch** | Redo replays edits from an abandoned timeline | `redoStack` not cleared when a new command executes after `undo()` | Always `redoStack.clear()` inside `submit()` |
| **Unbounded history memory leak** | Long-lived editor hits OOM | `undoStack` grows forever with every action | Use a bounded `deque(maxlen=N)` or compact older commands into a snapshot |
| **Macro partial failure** | First 2 steps ran, 3rd threw, state left half-applied | No rollback on exception inside `MacroCommand.execute()` | Wrap loop in `try/catch` and `undo()` completed prefix `[i-1..0]` |
| **Non-reversible side effects** | `undo()` called on "Send Email" or "Charge Card" | External I/O cannot be un-executed in memory | Model explicit compensating commands (Saga) or mark `isUndoable() == false` |
| **Class proliferation** | Dozens of tiny 10-line command classes | One class per trivial action without undo/queue | Use lambdas/`Runnable` when undo/serialization are not needed |

### When not to use it

If an action needs no undo, queueing, logging or serialization, a lambda or `Runnable` is the whole pattern and a class hierarchy is ceremony. Command also fits poorly when the operation cannot be reversed and you try to force an `undo()` (charging a card, sending email): use a compensating command or mark it non-undoable. When the question is only "which algorithm computes this", use [Strategy](strategy-pattern.md): a strategy is stateless and chosen by the caller, a command carries its receiver and arguments and has a lifecycle (created, queued, executed, maybe undone).

### Where it shows up in real systems

Job queues are commands over the wire: a Celery or Sidekiq task, a Kafka message describing "charge order 42", or an SQS payload is a serialized command whose invoker is a worker pool. Event-sourced stores and database write-ahead logs persist commands so state can be replayed. Editor undo stacks, `ExecutorService.submit(Runnable)` and CLI tools with `--dry-run` follow the same shape. Idempotency keys matter once commands cross a network, because at-least-once delivery will execute some twice.

**What breaks first in practice:** commands that forget to capture prior state inside `execute()` (producing subtle corruption on undo, especially when the same command instance is clicked twice) and forgetting to clear `redoStack` on a new edit.

## 6. Interview Angles

**[Easy] What is the Command pattern and what problem does it solve?**
It turns a request (receiver + method + arguments) into a standalone object with `execute()` (and often `undo()`). This decouples the invoker (button, scheduler, queue) from the receiver and enables multi-level undo/redo, macros, queuing, and audit logging.
**Cross-questions:** What is the JDK's built-in Command? How do you implement `MacroCommand`?
**Trap:** Only mentioning UI buttons and missing the three big payoffs: undo/redo stacks, deferred queuing/scheduling, and transaction/WAL replay.

**[Medium] Command vs Strategy vs Memento?**
Strategy encapsulates *how* to compute something right now; Command encapsulates *a request to perform (and possibly undo or queue) an operation* on a receiver. For undo, Command reverses the operation via an inverse (`$O(1)$` delta memory), whereas Memento restores an opaque snapshot (`$O(\text{state})$` memory) when no inverse exists.
**Cross-questions:** Why do real editors use both Command and Memento? What happens to the redo stack when a user types after undoing?
**Trap:** Claiming Command is always lighter than Memento without noting that irreversible operations (like blurring an image) cannot be undone cleanly via Command alone.

**[Hard] Design a distributed task queue / transactional workflow engine using Commands (with retries, idempotency, and rollback).**
Serialize each command as an immutable payload (`commandId`, `type`, `args`, `idempotencyKey`) rather than raw Java object serialization so schema evolution does not break queued jobs. Workers execute idempotently (deduplicating on `commandId`) and emit dead-letter events after bounded exponential backoff. Multi-step workflows use a Saga: each step pairs a forward command with a compensating command (`ReserveInventory` / `ReleaseInventory`) executed in reverse order on failure.
**Cross-questions:** How do you avoid non-deterministic replay if a command reads `System.currentTimeMillis()`? How do you handle poison-pill commands?
**Trap:** Attempting `Serializable` Java closures over live socket/DB handles—queued commands must carry serializable data, with dependencies resolved by the worker at execution time.

## 7. Takeaways & Connections

- Command turns actions into data: objects you can store on a stack, compose into macros, enqueue across threads/networks, and replay from logs.
- Capture pre-execution deltas inside `execute()`, clear `redoStack` on any fresh action, and bound history length.
- Pair with [Composite](../02-structural/composite-pattern.md) for `MacroCommand`; combine with [Memento](memento-pattern.md) for periodic undo checkpoints.
- Sibling behavioral patterns: [Strategy](strategy-pattern.md), [Chain of Responsibility](chain-of-responsibility.md), [State](state-pattern.md), [Observer](observer-pattern.md), [Mediator](mediator-pattern.md), [Iterator](iterator-pattern.md), [Template Method](template-method-pattern.md), [Visitor](visitor-pattern.md), [Interpreter](interpreter-pattern.md).
- Principles: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md); framework: [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Design a Vending Machine](../../06-problems/01-core-problems/04-design-vending-machine.md), [Design an Order Management System](../../06-problems/03-domain-specific/21-design-order-management.md), [Design a Pub-Sub Messaging System](../../06-problems/03-domain-specific/23-design-pub-sub.md), [Design Tetris](../../06-problems/04-advanced-niche/28-design-tetris.md), [Design Version Control System](../../06-problems/04-advanced-niche/29-design-version-control.md), [Design Text Editor](../../06-problems/04-advanced-niche/31-design-text-editor.md), [Design Download Manager](../../06-problems/04-advanced-niche/32-design-download-manager.md).
- Condensed book notes: [Command (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/02-command.md); overview of the family in [behavioral overview](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/00-behavioral-overview.md).
