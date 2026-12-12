---
module: "System Design / Low-Level Design"
topic: "Memento Pattern"
subtopic: "Opaque state snapshots without breaking encapsulation; full snapshot vs delta vs Command"
prerequisites: ["../../02-solid-principles/01-single-responsibility.md", "command-pattern.md"]
difficulty: "intermediate"
tags: ["lld", "design-patterns", "behavioral", "memento", "undo-redo", "java"]
status: "unread"
---

# Memento Pattern

```mermaid
classDiagram
    class Memento {
        <<interface>>
    }
    class TextDocument {
        -List~String~ content
        -int cursor
        +type(String text)
        +save() Memento
        +restore(Memento m)
    }
    class Snapshot {
        -List~String~ content
        -int cursor
    }
    class History {
        -Deque~Memento~ undoStack
        +backup(Memento m)
        +undo() Memento
    }
    Memento <|.. Snapshot
    TextDocument +-- Snapshot : "private nested"
    TextDocument ..> Snapshot : "creates & reads"
    History o-- Memento : "stores (opaque)"
```

## 1. The Problem & Intuition

You are building a text editor or vector canvas with **Ctrl+Z** undo and transactional checkpoints. The naive design lets an `UndoManager` read and mutate the editor's fields directly—or stores references to internal mutable collections:

```java
class Canvas {
    public List<Shape> shapes = new ArrayList<>();
    public int cursor = 0;
}

class NaiveUndoManager {
    private final Deque<Object[]> history = new ArrayDeque<>();

    public void backup(Canvas canvas) {
        // 1. Breaks encapsulation (reads internals)
        // 2. Aliasing bug: stores live reference to mutable list!
        history.push(new Object[] { canvas.shapes, canvas.cursor });
    }
}
```

Four things break here. **Encapsulation vanishes:** `UndoManager` is welded to the exact field names and types of `Canvas`, so adding a `selection` field or refactoring `shapes` breaks every caller. **Aliasing silently corrupts history:** `canvas.shapes.add(circle)` mutates the *live* list inside the saved `Object[]` tuple, so undo restores the broken future state. **Integrity is lost:** any holder of the tuple can mutate a past checkpoint. And **version history logic pollutes the domain model** if pushed back into `Canvas`.

The constraint is that **state snapshots must be created, read, and restored exclusively by the owning object, while the history manager stores them as opaque black boxes**. The **Memento** pattern externalizes a snapshot without exposing internal representation. Mental model: a video game save file. The game (Originator) writes and loads its own binary save format; the save-slot menu (Caretaker) stores, lists, and deletes save files (Mementos) without knowing or editing the bytes inside.

## 2. First-Principles Mechanics

Three participants enforce this encapsulation boundary:

| Participant | Role | Visibility rule |
|---|---|---|
| **Originator** (`TextDocument`) | Owns live state; creates mementos via `save()` and restores via `restore(m)` | Full access to its own Memento internals |
| **Memento** (`Snapshot`) | Immutable, defensively copied state capture | **Opaque** to everyone except the Originator |
| **Caretaker** (`History`) | Holds undo/redo stacks of mementos and decides *when* to save or restore | Sees only a narrow marker interface (`Memento`); cannot read or mutate fields |

In Java, the cleanest idiom is a **narrow marker interface** (`interface Memento {}`) implemented by a **`private static final class Snapshot`** nested inside the Originator. Outside `TextDocument`, `History` only holds `Memento` references—it cannot even cast to `Snapshot`! If the Originator owns mutable collections (`List`, `Map`, `byte[]`), both `save()` and `restore()` must make defensive copies (or use immutable snapshots) so live edits never alias saved history. Avoid raw Java `Serializable` for long-lived mementos unless you explicitly version schemas, because class changes break old serialized bytes.

### Memento versus its neighbours

| Pattern / Variant | How rollback works | Memory cost per step | Best when |
|---|---|---|---|
| **Memento (Full Snapshot)** | Replace Originator state from saved snapshot | $O(\text{state size})$ | State is compact or operations are irreversible (e.g., pixel filter, game save) |
| **Memento (Incremental / Delta)** | Store diffs between keyframes | $O(\text{change size})$ | Large state with small localized edits |
| **[Command](command-pattern.md)** | Execute inverse operation (`insert` <-> `delete`) | $O(\text{op args})$ | Operations have clean, deterministic inverses |
| **[Prototype](../01-creational/prototype-pattern.md)** | Clone object into a new independent instance | $O(\text{object size})$ | You want a second live object, not historical rollback of the same object |

In production editors and databases, **Command + Memento** work together: record lightweight Commands per edit, and take a periodic Memento keyframe every $N$ steps for fast bounded rollback.

## 3. Worked Numerical / Trace Example

Trace of `TextDocument` with `History` (`save()`, `type()`, `undo()`):

| Step | Operation | Document text | `cursor` | `undoStack` (top first) | Snapshot content |
|---|---|---|---|---|---|
| 1 | `doc.type("Hello ")` | `"Hello "` | 6 | `[]` | - |
| 2 | `history.backup(doc.save())` | `"Hello "` | 6 | `[M1]` | `content=["Hello "], cursor=6` |
| 3 | `doc.type("World")` | `"Hello World"` | 11 | `[M1]` | - |
| 4 | `history.backup(doc.save())` | `"Hello World"` | 11 | `[M2, M1]` | `content=["Hello ", "World"], cursor=11` |
| 5 | `doc.type("!!!")` | `"Hello World!!!"` | 14 | `[M2, M1]` | - |
| 6 | `doc.restore(history.undo())` | `"Hello World"` | 11 | `[M1]` | Restored from `M2` |
| 7 | `doc.restore(history.undo())` | `"Hello "` | 6 | `[]` | Restored from `M1` |

**Memory sizing (Full vs Incremental + Bounded):** Suppose a document buffer is `10 MB` and a user makes `500` small `200-byte` edits:
- **Naive full snapshot per edit:** $500 \times 10\text{ MB} = 5{,}000\text{ MB}$ ($\approx 5\text{ GB}$) -> immediate OOM.
- **Keyframe every 50 edits + delta mementos:** $(10 \times 10\text{ MB}) + (500 \times 200\text{ B}) = 100.1\text{ MB}$ — a **98% memory reduction** while bounding recovery to at most 49 delta steps.
- **Bounded ring buffer (`maxHistory = 50`):** caps worst-case retained history deterministically regardless of session length.

## 4. Minimal Code / Config / Execution Pattern

Java implementation using a `private static` nested `Snapshot` behind an empty `Memento` interface—enforcing true compile-time opacity for the Caretaker:

```java
import java.util.*;

// Narrow public marker interface — Caretaker cannot read or mutate internals
interface Memento {}

class TextDocument {
    private List<String> chunks = new ArrayList<>();
    private int cursor = 0;

    // Private nested class: ONLY TextDocument can construct or inspect Snapshot
    private static final class Snapshot implements Memento {
        private final List<String> chunks;
        private final int cursor;

        private Snapshot(List<String> chunks, int cursor) {
            this.chunks = List.copyOf(chunks); // immutable defensive copy
            this.cursor = cursor;
        }
    }

    public void type(String text) {
        chunks.add(text);
        cursor += text.length();
    }

    public String render() {
        return String.join("", chunks);
    }

    public Memento save() {
        return new Snapshot(chunks, cursor);
    }

    public void restore(Memento memento) {
        if (!(memento instanceof Snapshot s)) {
            throw new IllegalArgumentException("Foreign memento");
        }
        this.chunks = new ArrayList<>(s.chunks); // fresh mutable copy for live edits
        this.cursor = s.cursor;
    }
}

class History {
    private final Deque<Memento> undoStack = new ArrayDeque<>();
    private final int maxCapacity;

    History(int maxCapacity) { this.maxCapacity = maxCapacity; }

    public void backup(Memento memento) {
        if (undoStack.size() == maxCapacity) {
            undoStack.removeLast(); // evict oldest checkpoint
        }
        undoStack.push(memento);
    }

    public Optional<Memento> pop() {
        return undoStack.isEmpty() ? Optional.empty() : Optional.of(undoStack.pop());
    }
}

public class Main {
    public static void main(String[] args) {
        TextDocument doc = new TextDocument();
        History history = new History(50);

        doc.type("Hello ");
        history.backup(doc.save());

        doc.type("World");
        history.backup(doc.save());

        doc.type("!!!");
        System.out.println(doc.render()); // Hello World!!!

        history.pop().ifPresent(doc::restore);
        System.out.println(doc.render()); // Hello World

        history.pop().ifPresent(doc::restore);
        System.out.println(doc.render()); // Hello 
    }
}
```

Python equivalent with frozen dataclass snapshots, defensive tuple copying, and a bounded `History` caretaker:

```python
from collections import deque
from dataclasses import dataclass
from typing import Protocol


class Memento(Protocol):
    pass


@dataclass(frozen=True)
class _DocSnapshot:
    chunks: tuple[str, ...]
    cursor: int


class TextEditor:
    def __init__(self) -> None:
        self._chunks: list[str] = []
        self._cursor: int = 0

    def type_text(self, text: str) -> None:
        self._chunks.append(text)
        self._cursor += len(text)

    def render(self) -> str:
        return "".join(self._chunks)

    def save(self) -> Memento:
        return _DocSnapshot(chunks=tuple(self._chunks), cursor=self._cursor)

    def restore(self, memento: Memento) -> None:
        if not isinstance(memento, _DocSnapshot):
            raise TypeError("Invalid memento for TextEditor")
        self._chunks = list(memento.chunks)
        self._cursor = memento.cursor


class CaretakerHistory:
    def __init__(self, limit: int = 50) -> None:
        self._undo: deque[Memento] = deque(maxlen=limit)
        self._redo: list[Memento] = []

    def checkpoint(self, editor: TextEditor) -> None:
        self._undo.append(editor.save())
        self._redo.clear()

    def undo(self, editor: TextEditor) -> bool:
        if not self._undo:
            return False
        self._redo.append(editor.save())
        editor.restore(self._undo.pop())
        return True

    def redo(self, editor: TextEditor) -> bool:
        if not self._redo:
            return False
        self._undo.append(editor.save())
        editor.restore(self._redo.pop())
        return True


editor = TextEditor()
history = CaretakerHistory(limit=10)
editor.type_text("Hello ")
history.checkpoint(editor)
editor.type_text("World")
print(editor.render())          # Hello World
history.undo(editor)
print(editor.render())          # Hello 
history.redo(editor)
print(editor.render())          # Hello World
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Mutable aliasing bug** | Undoing restores the *mutated* current list | Snapshot stored a reference to a live `List`/`Map` instead of a copy | Copy deeply / freeze into immutable collections on both `save()` and `restore()` |
| **Unbounded heap growth** | OOM after thousands of edits | Caretaker keeps every full snapshot forever | Cap stack (`maxlen`), store delta mementos, or use Copy-on-Write / persistent trees |
| **Encapsulation leak** | Caretaker inspects or mutates snapshot fields | Memento exposes public getters/setters | Use a narrow marker interface + `private static` nested class inside Originator |
| **Foreign memento mismatch** | `ClassCastException` on `restore()` | Memento from `EditorA` passed to `EditorB` | Check `instanceof Snapshot` (or origin ID) in `restore()` |
| **Fragile Java serialization** | Saved checkpoints fail after class refactor | Using `Serializable` without schema versioning | Serialize explicit DTOs with `schemaVersion` instead of raw binary object graphs |
| **Stale redo stack** | Redo jumps to overwritten history | `redoStack` not cleared on fresh checkpoint after undo | Clear `redoStack` whenever a new edit/checkpoint occurs |

**What breaks first in practice:** **mutable aliasing** (copying object references instead of cloning mutable nested state) and **unbounded full-state snapshots** blowing out heap memory under long editing sessions.

### When not to use it

Do not snapshot when the state is large and changes are small: a 50 MB document with a 1-byte edit should log a [Command](command-pattern.md) with an inverse operation (or a delta) instead of 50 MB per undo step. Avoid it when the originator holds external resources (open sockets, DB transactions, file handles) that a snapshot cannot restore, and when persistence across process restarts is required, where an event log or a real serialization format is the honest tool. If undo history is unbounded and nobody caps it, the caretaker becomes a memory leak.

## 6. Interview Angles

**[Easy] What is the Memento pattern and why does encapsulation matter here?**
Memento captures an object's internal state as an opaque snapshot so a caretaker (like an undo stack) can store and restore it later without ever seeing or depending on the object's private fields. Without that boundary, refactoring the Originator's internals breaks the history manager.
**Cross-questions:** Who are the three roles? How do you enforce opacity in Java?
**Trap:** Exposing `getContent()`/`getCursor()` publicly on the Memento, which turns it into a plain DTO and breaks the encapsulation goal.

**[Medium] Memento vs Command for implementing Undo/Redo?**
Command stores the *operation* and undoes by running its inverse (`$O(1)$` memory per step), which works when actions are cleanly reversible (`insert`/`delete`, `deposit`/`withdraw`). Memento stores a *state snapshot*, which works even for irreversible or complex multi-field changes (canvas filters, physics frames, game saves) at higher memory cost. Many systems combine both: Command for fine edits, Memento keyframes every $N$ steps.
**Cross-questions:** How do you support both Undo and Redo with Memento? What happens if the Originator contains mutable nested objects?
**Trap:** Claiming Memento always copies the entire application state, ignoring incremental/delta mementos and Copy-on-Write persistent structures.

**[Hard] Design undo/redo for a large 50 MB canvas/document editor without running out of memory.**
Avoid cloning 50 MB on every edit. Use **immutable structural sharing (Copy-on-Write / persistent trees)** for document blocks or canvas layers so unchanged subtrees are shared safely across snapshots in $O(\log N)$ or $O(1)$ space. Pair lightweight inverse Commands for local edits with periodic compressed delta Mementos (keyframes every 50 steps) inside a bounded ring buffer. For collaborative multi-user editing, distinguish **local undo** (inverting only your own operations via OT/CRDT operation logs) from naive global snapshot restoration, which would clobber other users' concurrent edits.
**Cross-questions:** Why does global Memento rollback break in Google Docs-style multiplayer editing? How do you evict old history cleanly?
**Trap:** Proposing naive full deep-copy snapshots per keystroke on a 50 MB document, or restoring whole-document snapshots over concurrent collaborators' edits.

## 7. Takeaways & Connections

- Memento = Originator (`save`/`restore`) + opaque immutable Memento + Caretaker (`History` stack that never peeks inside).
- Always deep-copy or freeze mutable collections on both capture and restore to prevent aliasing bugs.
- Bound history size and switch to deltas, structural sharing, or Command + keyframe hybrids when state is large.
- Sibling behavioral patterns: [Command](command-pattern.md), [State](state-pattern.md), [Strategy](strategy-pattern.md), [Observer](observer-pattern.md), [Mediator](mediator-pattern.md), [Chain of Responsibility](chain-of-responsibility.md), [Iterator](iterator-pattern.md), [Template Method](template-method-pattern.md), [Visitor](visitor-pattern.md), [Interpreter](interpreter-pattern.md).
- Creational cousin: [Prototype](../01-creational/prototype-pattern.md); principles: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md); framework: [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Design a Text Editor](../../06-problems/04-advanced-niche/31-design-text-editor.md), [Design a Version Control System](../../06-problems/04-advanced-niche/29-design-version-control.md), [Design Chess](../../06-problems/02-frequent-problems/07-design-chess.md), [Design Tic-Tac-Toe](../../06-problems/01-core-problems/03-design-tic-tac-toe.md).
- Condensed book notes: [Dive into Design Patterns, Memento](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/05-memento.md).
