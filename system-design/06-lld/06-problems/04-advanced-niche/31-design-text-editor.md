---
module: "System Design / Low-Level Design"
topic: "Design Text Editor"
subtopic: "Gap Buffer O(1) cursor edits, Command pattern undo/redo, Rope vs Gap Buffer, LineIndex"
prerequisites: ["../../03-design-patterns/03-behavioral/command-pattern.md", "../../03-design-patterns/03-behavioral/memento-pattern.md"]
difficulty: "hard"
tags: ["06-lld", "lld", "text-editor", "gap-buffer", "command-pattern", "undo-redo", "java"]
status: "unread"
---

# Design Text Editor

```mermaid
classDiagram
    class Editor {
        -GapBuffer buffer
        -Cursor cursor
        -Deque~Command~ undoStack
        -Deque~Command~ redoStack
        +insert(String text)
        +delete()
        +moveLeft()
        +moveRight()
        +undo()
        +redo()
        +getContent() String
    }
    class GapBuffer {
        -char[] buffer
        -int gapStart
        -int gapEnd
        +insert(char c)
        +delete() Character
        +moveCursor(int newPos)
        +toText() String
        +contentLength() int
    }
    class Cursor {
        -int position
        +getPosition() int
        +setPosition(int pos)
    }
    class Command {
        <<interface>>
        +execute(GapBuffer buffer, Cursor cursor)
        +undo(GapBuffer buffer, Cursor cursor)
    }
    class InsertCommand {
        -String text
        -int position
        +execute(GapBuffer buffer, Cursor cursor)
        +undo(GapBuffer buffer, Cursor cursor)
    }
    class DeleteCommand {
        -int position
        -Character deletedChar
        +execute(GapBuffer buffer, Cursor cursor)
        +undo(GapBuffer buffer, Cursor cursor)
    }
    Editor *-- GapBuffer
    Editor *-- Cursor
    Editor o-- Command : "undo/redo stacks"
    Command <|.. InsertCommand
    Command <|.. DeleteCommand
```

## 1. The Problem & Intuition

Design the backend engine of a text editor supporting character/string insertion, backspace deletion, cursor movement, multi-level undo/redo, and search/replace. Storing the document in a plain `String` or `ArrayList<Character>` breaks down on the hot path: typing at index `i` in a 1-million-character buffer forces an $O(N)$ copy or shift of every trailing character on every single keystroke.

The fix exploits **spatial locality**—users almost always type and delete repeatedly near the current cursor. A **Gap Buffer** allocates a contiguous `char[]` with an empty "gap" positioned right at the cursor, turning local inserts and deletes into $O(1)$ array writes. Moving the cursor $k$ characters shifts only $k$ elements across the gap. Pair that buffer with the [Command Pattern](../../03-design-patterns/03-behavioral/command-pattern.md) and two bounded stacks (`undoStack` and `redoStack`) so every edit encapsulates its exact inverse without storing full document snapshots.

### Clarifying Scope

- **Operations:** Insert text at cursor, delete character before cursor (backspace), move cursor left/right, undo/redo (capped at 100 levels), `getContent()`.
- **Document sizing:** Fits in memory (no disk paging); newlines `\n` are ordinary characters.
- **Data structure expectation:** Explain and justify Gap Buffer vs Rope vs plain array.
- **Out of scope:** Syntax highlighting, file I/O, multi-cursor selection (clipboard and find/replace covered as extensions).

## 2. First-Principles Mechanics

Six components divide storage, state, and history cleanly:

| Entity | Responsibility |
|---|---|
| `GapBuffer` | Contiguous `char[]` with `[gapStart, gapEnd)` free window at the cursor for $O(1)$ local edits |
| `Cursor` | Tracks logical offset (`0 .. contentLength`) |
| `Command` | Contract with `execute(buffer, cursor)` and `undo(buffer, cursor)` |
| `InsertCommand` | Inserts `text` at `position`; `undo` deletes `text.length()` chars from `position + text.length()` |
| `DeleteCommand` | Deletes char before `position` and records `deletedChar` during `execute()` for `undo()` |
| `Editor` | Orchestrates buffer, cursor, bounded 100-entry `undoStack`, and `redoStack` |

### Buffer Structure Trade-offs

| Structure | Insert/Delete at cursor | Random jump + edit | Full render `toText()` | Best fit |
|---|---|---|---|---|
| **Plain `ArrayList` / `String`** | $O(N)$ shift/copy | $O(N)$ | $O(1)$ / $O(N)$ | Tiny strings only |
| **Gap Buffer** | **$O(1)$ amortized** | $O(k)$ for cursor jump of $k$ | $O(N)$ | Single-cursor local editing (Emacs) |
| **Piece Table** | $O(1)$ append + $O(P)$ piece split | $O(P)$ pieces | $O(N)$ | Large files + fast undo/mmap (VS Code) |
| **Rope (balanced tree)** | $O(\log N)$ | $O(\log N)$ | $O(N)$ | Huge multi-MB files with frequent random-access jumps |

**Gap Buffer invariants:** Characters `[0, gapStart)` precede the cursor; `[gapStart, gapEnd)` is unused gap space; `[gapEnd, buffer.length)` follows the cursor. Thus `contentLength = buffer.length - (gapEnd - gapStart)`. When `gapStart == gapEnd`, `growGap()` reallocates a larger gap (growing by a constant or exponential step; doubling gap size keeps amortized resize $O(1)$ for sequential appends).

**Undo/Redo invariants:** Every new edit clears `redoStack` because it starts a new timeline branch. Java's `ArrayDeque` has no built-in `maxlen`, so `pushUndo()` manually evicts the oldest bottom entry (`removeLast()`) when `size == 100`.

## 3. Worked Numerical / Trace Example

Trace of `GapBuffer` (starting `GAP_SIZE = 4` for clarity) and `Editor` stacks:

| Step | Operation | Logical buffer (`_` = gap) | `gap=[start,end)` | `cursor` | `undoStack` (top first) | `redoStack` |
|---|---|---|---|---|---|---|
| 1 | Init | `[_, _, _, _]` | `[0, 4)` | 0 | `[]` | `[]` |
| 2 | `insert("hello")` | `[h, e, l, l, o, _, _, _]` (grew gap) | `[5, 8)` | 5 | `[Insert("hello", 0)]` | `[]` |
| 3 | `moveLeft()` | `[h, e, l, l, _, _, _, o]` | `[4, 7)` | 4 | `[Insert("hello", 0)]` | `[]` |
| 4 | `moveRight()` | `[h, e, l, l, o, _, _, _]` | `[5, 8)` | 5 | `[Insert("hello", 0)]` | `[]` |
| 5 | `delete()` | `[h, e, l, l, _, _, _, _]` | `[4, 8)` | 4 | `[Delete(5,'o'), Insert("hello",0)]` | `[]` |
| 6 | `undo()` | `[h, e, l, l, o, _, _, _]` | `[5, 8)` | 5 | `[Insert("hello", 0)]` | `[Delete(5,'o')]` |
| 7 | `undo()` | `[_, _, _, _, _, _, _, _]` | `[0, 8)` | 0 | `[]` | `[Insert("hello",0), Delete(5,'o')]` |
| 8 | `redo()` | `[h, e, l, l, o, _, _, _]` | `[5, 8)` | 5 | `[Insert("hello", 0)]` | `[Delete(5,'o')]` |

**Memory footprint:** Storing 100 `Command` objects costs $O(100 \times \text{avg edit size})$—typically a few kilobytes—compared to $100 \times 1\text{ MB} = 100\text{ MB}$ if full-document Memento snapshots were saved per keystroke. Always batch a paste into one `InsertCommand(pastedText, pos)` rather than $N$ single-character commands so a 500-character paste occupies 1 slot instead of flushing the entire 100-entry undo buffer.

## 4. Minimal Code / Schema / Execution Pattern

Complete Java implementation with `GapBuffer`, `Command` hierarchy (including an undoable `ReplaceAllCommand` that snapshots the prior text, trading $O(N)$ memory for one undo slot), `Editor`, `LineIndex` for $O(\log L)$ `(line, col)` lookup (not wired into `Editor` here; it would be updated from `InsertCommand`/`DeleteCommand`), `Clipboard`, and right-to-left `replaceAll`:

```java
import java.util.*;

class Cursor {
    private int position;

    public Cursor(int position) { this.position = position; }
    public int getPosition() { return position; }
    public void setPosition(int position) { this.position = position; }
}

class GapBuffer {
    private static final int INITIAL_GAP = 128;
    private char[] buffer;
    private int gapStart;
    private int gapEnd;

    public GapBuffer() {
        this.buffer = new char[INITIAL_GAP];
        this.gapStart = 0;
        this.gapEnd = INITIAL_GAP;
    }

    public void insert(char c) {
        if (gapStart == gapEnd) {
            growGap();
        }
        buffer[gapStart++] = c;
    }

    public Character delete() {
        if (gapStart == 0) {
            return null;
        }
        char deleted = buffer[--gapStart];
        buffer[gapStart] = '\0';
        return deleted;
    }

    public void moveCursor(int newPos) {
        if (newPos < 0 || newPos > contentLength()) {
            throw new IndexOutOfBoundsException("Invalid cursor position: " + newPos);
        }
        while (newPos < gapStart) {
            buffer[--gapEnd] = buffer[--gapStart];
            buffer[gapStart] = '\0';
        }
        while (newPos > gapStart) {
            buffer[gapStart++] = buffer[gapEnd];
            buffer[gapEnd++] = '\0';
        }
    }

    public int contentLength() {
        return buffer.length - (gapEnd - gapStart);
    }

    public String toText() {
        StringBuilder sb = new StringBuilder(contentLength());
        sb.append(buffer, 0, gapStart);
        sb.append(buffer, gapEnd, buffer.length - gapEnd);
        return sb.toString();
    }

    private void growGap() {
        int len = contentLength();
        int addedGap = Math.max(INITIAL_GAP, len); // amortized O(1) growth
        char[] next = new char[len + addedGap];
        System.arraycopy(buffer, 0, next, 0, gapStart);
        int rightCount = buffer.length - gapEnd;
        System.arraycopy(buffer, gapEnd, next, gapStart + addedGap, rightCount);
        this.buffer = next;
        this.gapEnd = gapStart + addedGap;
    }
}

interface Command {
    void execute(GapBuffer buffer, Cursor cursor);
    void undo(GapBuffer buffer, Cursor cursor);
}

class InsertCommand implements Command {
    private final String text;
    private final int position;

    public InsertCommand(String text, int position) {
        this.text = text;
        this.position = position;
    }

    @Override
    public void execute(GapBuffer buffer, Cursor cursor) {
        buffer.moveCursor(position);
        for (int i = 0; i < text.length(); i++) {
            buffer.insert(text.charAt(i));
        }
        cursor.setPosition(position + text.length());
    }

    @Override
    public void undo(GapBuffer buffer, Cursor cursor) {
        buffer.moveCursor(position + text.length());
        for (int i = 0; i < text.length(); i++) {
            buffer.delete();
        }
        cursor.setPosition(position);
    }
}

class DeleteCommand implements Command {
    private final int position;
    private Character deletedChar;

    public DeleteCommand(int position) {
        this.position = position;
    }

    @Override
    public void execute(GapBuffer buffer, Cursor cursor) {
        buffer.moveCursor(position);
        this.deletedChar = buffer.delete();
        cursor.setPosition(position - 1);
    }

    @Override
    public void undo(GapBuffer buffer, Cursor cursor) {
        if (deletedChar != null) {
            buffer.moveCursor(position - 1);
            buffer.insert(deletedChar);
            cursor.setPosition(position);
        }
    }
}

class ReplaceAllCommand implements Command {
    private final String before;
    private final List<Integer> positions;
    private final String query;
    private final String replacement;
    private int cursorBefore;

    public ReplaceAllCommand(String before, List<Integer> positions, String query, String replacement) {
        this.before = before;
        this.positions = positions;
        this.query = query;
        this.replacement = replacement;
    }

    @Override
    public void execute(GapBuffer buffer, Cursor cursor) {
        cursorBefore = cursor.getPosition();
        // Replace right-to-left so earlier match indices remain valid
        for (int i = positions.size() - 1; i >= 0; i--) {
            int pos = positions.get(i);
            buffer.moveCursor(pos + query.length());
            for (int j = 0; j < query.length(); j++) buffer.delete();
            for (int j = 0; j < replacement.length(); j++) buffer.insert(replacement.charAt(j));
            cursor.setPosition(pos + replacement.length());
        }
    }

    @Override
    public void undo(GapBuffer buffer, Cursor cursor) {
        buffer.moveCursor(buffer.contentLength());
        while (buffer.delete() != null) { }
        for (int i = 0; i < before.length(); i++) buffer.insert(before.charAt(i));
        buffer.moveCursor(cursorBefore);
        cursor.setPosition(cursorBefore);
    }
}

class LineIndex {
    private final List<Integer> newlines = new ArrayList<>();

    public void onInsert(int pos, char c) {
        for (int i = 0; i < newlines.size(); i++) {
            if (newlines.get(i) >= pos) {
                newlines.set(i, newlines.get(i) + 1);
            }
        }
        if (c == '\n') {
            int idx = Collections.binarySearch(newlines, pos);
            if (idx < 0) idx = -(idx + 1);
            newlines.add(idx, pos);
        }
    }

    public int[] lineCol(int offset) {
        int line = lowerBound(newlines, offset);
        int prevNewline = line > 0 ? newlines.get(line - 1) : -1;
        return new int[] { line, offset - prevNewline - 1 };
    }

    private int lowerBound(List<Integer> sorted, int target) {
        int lo = 0, hi = sorted.size();
        while (lo < hi) {
            int mid = (lo + hi) >>> 1;
            if (sorted.get(mid) < target) lo = mid + 1;
            else hi = mid;
        }
        return lo;
    }
}

class Clipboard {
    private String content = "";
    public String getContent() { return content; }
    public void setContent(String content) { this.content = content; }
}

class Editor {
    private static final int MAX_UNDO = 100;
    private final GapBuffer buffer = new GapBuffer();
    private final Cursor cursor = new Cursor(0);
    private final Deque<Command> undoStack = new ArrayDeque<>();
    private final Deque<Command> redoStack = new ArrayDeque<>();
    private final Clipboard clipboard = new Clipboard();

    public void insert(String text) {
        if (text == null || text.isEmpty()) return;
        Command cmd = new InsertCommand(text, cursor.getPosition());
        cmd.execute(buffer, cursor);
        pushUndo(cmd);
        redoStack.clear();
    }

    public void delete() {
        if (cursor.getPosition() == 0) return;
        Command cmd = new DeleteCommand(cursor.getPosition());
        cmd.execute(buffer, cursor);
        pushUndo(cmd);
        redoStack.clear();
    }

    public void moveLeft() {
        if (cursor.getPosition() > 0) {
            cursor.setPosition(cursor.getPosition() - 1);
            buffer.moveCursor(cursor.getPosition());
        }
    }

    public void moveRight() {
        if (cursor.getPosition() < buffer.contentLength()) {
            cursor.setPosition(cursor.getPosition() + 1);
            buffer.moveCursor(cursor.getPosition());
        }
    }

    public void undo() {
        if (undoStack.isEmpty()) return;
        Command cmd = undoStack.pop();
        cmd.undo(buffer, cursor);
        redoStack.push(cmd);
    }

    public void redo() {
        if (redoStack.isEmpty()) return;
        Command cmd = redoStack.pop();
        cmd.execute(buffer, cursor);
        pushUndo(cmd);
    }

    public void copy(int start, int end) {
        clipboard.setContent(buffer.toText().substring(start, end));
    }

    public void paste() { insert(clipboard.getContent()); }

    public List<Integer> find(String query) {
        String text = buffer.toText();
        List<Integer> positions = new ArrayList<>();
        int idx = 0;
        while ((idx = text.indexOf(query, idx)) != -1) {
            positions.add(idx);
            idx += query.length();
        }
        return positions;
    }

    public void replaceAll(String query, String replacement) {
        if (query == null || query.isEmpty()) return;
        List<Integer> positions = find(query);
        if (positions.isEmpty()) return;
        Command cmd = new ReplaceAllCommand(buffer.toText(), positions, query, replacement);
        cmd.execute(buffer, cursor);
        pushUndo(cmd);
        redoStack.clear();
    }

    public String getContent() { return buffer.toText(); }
    public int getCursorPosition() { return cursor.getPosition(); }

    private void pushUndo(Command cmd) {
        if (undoStack.size() == MAX_UNDO) {
            undoStack.removeLast();
        }
        undoStack.push(cmd);
    }
}

public class Main {
    public static void main(String[] args) {
        Editor editor = new Editor();
        editor.insert("hello");
        editor.delete();
        System.out.println(editor.getContent()); // hell
        editor.undo();
        System.out.println(editor.getContent()); // hello
        editor.undo();
        System.out.println(editor.getContent()); // ""
        editor.redo();
        System.out.println(editor.getContent()); // hello
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Stale `redoStack` after edit** | Redo replays edits from an overwritten branch | `redoStack.clear()` omitted on `insert`/`delete` | Clear `redoStack` on every new mutating command |
| **Linear resize stall** | Typing pauses on large files | `growGap()` adds fixed `+128` chars instead of doubling | Grow gap exponentially (`Math.max(INITIAL_GAP, len)`) for amortized $O(1)$ |
| **Left-to-right `replaceAll` shift** | Later replacements overwrite wrong offsets | Replacing index 0 changes length of string for later matches | Iterate match positions right-to-left (`i = size - 1` down to `0`) |
| **Per-char paste fills undo stack** | 100-char paste wipes prior undo history | Creating 100 `InsertCommand` instances instead of 1 | Batch entire pasted string into one `InsertCommand` |
| **Unchecked cursor jump** | `ArrayIndexOutOfBoundsException` in `moveCursor` | Target position `< 0` or `> contentLength()` | Validate bounds before shifting characters across the gap |
| **`replaceAll` bypasses undo** | Undo after a replace corrupts text or throws | Buffer edited directly while earlier commands still hold old offsets | Wrap the whole replace in one `ReplaceAllCommand` that stores the prior text (shown in the code) |
| **UTF-16 surrogate split** | Emoji becomes two broken glyphs after backspace | `char` is a UTF-16 unit, not a code point | Delete by code point (`Character.charCount`) or store `int[]` code points |
| **`LineIndex` insert cost** | Typing in a long file slows down | `onInsert` shifts every later newline offset, $O(L)$ | Store line lengths in a Fenwick tree, or per-node newline counts in a rope |
| **Unbounded `ArrayDeque` OOM** | Heap grows endlessly over multi-hour session | No eviction on `undoStack` | Evict bottom element (`removeLast()`) when `size == MAX_UNDO` |

**What breaks first in practice:** replacing left-to-right without adjusting offsets, and splitting a pasted block into single-character commands (which overflows the undo cap and slows undo). Also note that `toText()` is $O(N)$—call it only on save or viewport queries, never per keystroke.

## 6. Interview Angles

**[Easy] Why is a Gap Buffer better than a plain `ArrayList` or `String` for a text editor?**
A plain array shifts $O(N)$ elements on every mid-document insert or backspace. A Gap Buffer places free space directly at the cursor so consecutive edits take $O(1)$ time, paying the $O(k)$ shift cost only when the user jumps the cursor by $k$ positions.
**Cross-questions to expect:** What is the complexity of `toText()`? How do you prevent `growGap()` from degenerating into $O(N^2)$ over $N$ appends?
**Trap:** Saying `GapBuffer` makes *all* edits $O(1)$ without mentioning the $O(k)$ cursor-jump penalty.

**[Medium] Gap Buffer vs Rope vs Piece Table, and how does undo/redo work with `Command`?**
Gap Buffer wins for simplicity and local single-cursor editing (one contiguous array, fast `toText()`); Rope (balanced tree of chunks) gives $O(\log N)$ everywhere for multi-MB files with frequent random jumps; Piece Table tracks an immutable original buffer plus an append-only add buffer (great for zero-copy file loading and trivial snapshot undo). Each mutating action builds a `Command` capturing the deleted char or inserted string + offset; `Editor` pushes executed commands onto a bounded `undoStack` and clears `redoStack` on every new edit.
**Cross-questions to expect:** How do you support `replaceAll` cleanly? How do you compute `(line, col)` in $O(\log L)$?
**Trap:** Forgetting to clear `redoStack` on a new edit, or letting a 1,000-character paste create 1,000 undo entries.

**[Hard] Extend this single-user editor for real-time collaborative editing. Compare OT vs CRDT and explain what happens to `GapBuffer` and `LineIndex`.**
Choose **CRDT (sequence CRDT like RGA or Yjs/Automerge run-length blocks)** for decentralized or offline-tolerant sync, or **OT (Operational Transformation)** when a central authoritative server orders operations (simpler memory footprint per character—no tombstone metadata per char, though transformation rules across concurrent insert/delete/cursor ops are notoriously subtle to prove associative). Neither `GapBuffer` nor offset-based `LineIndex` survives remote concurrent edits intact without wrapping: remote inserts at arbitrary positions trigger worst-case $O(N)$ gap thrashing, and integer character offsets shift asynchronously. Replace the local `GapBuffer` with a **Piece Table / B-tree Rope indexed by stable CRDT node IDs** (or run-length-compressed blocks) so remote edits splice in $O(\log N)$ without shifting a global gap, and store line breaks inside tree node summaries (each subtree tracks total chars + newline count) for $O(\log N)$ `(line, col)` lookup!
**Cross-questions to expect:** How do CRDT tombstones affect memory over months of edits, and how do you garbage-collect them? How does local `Ctrl+Z` behave when another user edited the same paragraph?
**Trap:** Assuming `InsertCommand(pos=42)` can be replayed verbatim under concurrent remote edits without transforming `pos` or anchoring to stable element IDs.

## 7. Takeaways & Connections

- **Gap Buffer** gives $O(1)$ amortized local edits at the cursor and $O(k)$ cursor movement; upgrade to a **Rope** or **Piece Table** when files grow huge or remote edits jump everywhere.
- **Command + two stacks** (`undoStack` capped at `MAX_UNDO`, `redoStack` cleared on fresh edits) cleanly handles multi-level undo/redo and macro/paste batching.
- Replace matches **right-to-left** so earlier offsets remain valid.
- A piece table (original buffer plus append-only add buffer, edits as piece-list splices) is what VS Code's text model descends from; a rope is the choice when the document is huge and edits land anywhere.
- HLD counterpart: [Design a Collaborative Editor](../../../05-hld-problems/03-hard/collaborative-editor.md), where OT or CRDTs replace the single-user undo stack.
- Patterns applied: [Command Pattern](../../03-design-patterns/03-behavioral/command-pattern.md), [Iterator Pattern](../../03-design-patterns/03-behavioral/iterator-pattern.md), [Memento Pattern](../../03-design-patterns/03-behavioral/memento-pattern.md).
- SOLID & practice: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [Design Version Control](29-design-version-control.md), [Design Search Engine](27-design-search-engine.md).
- Methodology & templates: [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md), [UML Diagrams](../../01-oop-fundamentals/uml-diagrams.md), [OOP Four Pillars](../../01-oop-fundamentals/four-pillars.md).
