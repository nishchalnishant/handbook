---
module: "System Design / Low-Level Design"
topic: "Iterator Pattern"
subtopic: "Uniform traversal without exposing collection internals; fail-fast vs fail-safe; lazy vs eager"
prerequisites: ["../../02-solid-principles/01-single-responsibility.md", "../../00-methodology/05-spotting-the-pattern.md"]
difficulty: "intermediate"
tags: ["lld", "design-patterns", "behavioral", "iterator", "java"]
status: "unread"
---

# Iterator Pattern

```mermaid
classDiagram
    class Playlist {
        <<interface>>
        +createIterator() Iterator
    }
    class Iterator {
        <<interface>>
        +hasNext() boolean
        +next() Video
    }
    class YouTubePlaylist
    class YouTubePlaylistIterator
    Playlist <|.. YouTubePlaylist
    Iterator <|.. YouTubePlaylistIterator
    YouTubePlaylist ..> YouTubePlaylistIterator : creates
```

## 1. The Problem & Intuition

A `VideoLibrary` keeps its videos in an `ArrayList`, a `PlaylistLibrary` keeps them in a `LinkedList`, and a client must traverse both the same way. The naive move is a getter that returns the internal collection:

```java
class VideoLibrary {
    private List<Video> videos = new ArrayList<>();
    List<Video> getVideos() { return videos; }   // leaks the internal list
}
// Client must know the concrete type:
List<Video> vids = library.getVideos();
for (int i = 0; i < vids.size(); i++) process(vids.get(i));
```

Three things break at once. Encapsulation is gone: the client now depends on `List`, so swapping the field to a `Set` or a tree breaks every caller. There is no uniform traversal: a list is walked by index, a deque by `popleft`, a BST by a recursive walk, so each storage choice demands different client code. And the returned reference is live, so any caller can `clear()` the library. A fourth pain shows up later: two parts of the program traversing the same playlist need hand-managed index variables.

The intent of the Iterator pattern is to move traversal into a separate object that the collection hands out, so clients see only `hasNext()` and `next()`. Mental model: the channel-up button on a TV remote. You neither know nor care whether channels sit in an array, a linked list, or a satellite frequency table; you ask for "the next one".

## 2. First-Principles Mechanics

The pattern needs two cooperating contracts. The collection (aggregate) promises to produce an iterator; the iterator owns the cursor state (a position, a stack for a tree walk, a database cursor) and exposes the minimal protocol.

| Participant | Role | Example |
|---|---|---|
| Iterator interface | Declares `hasNext()` and `next()` | `Iterator<Video>` |
| Concrete iterator | Holds traversal state for one collection type | `YouTubePlaylistIterator` |
| Aggregate interface | Declares a factory for iterators | `Playlist` / `Iterable<T>` |
| Concrete aggregate | The real collection; returns an iterator, never its internals | `YouTubePlaylist` |
| Client | Uses only the two interfaces | `Main` |

Because the cursor lives in the iterator, you can have many independent traversals of the same collection, and you can add `ReversePlaylistIterator` or a filtering iterator without touching the collection (OCP), while the collection no longer carries traversal logic (SRP).

| Situation | Iterator | Alternative |
|---|---|---|
| Hide representation, allow swap of structure | Yes | Exposing `List` (couples callers) |
| Several simultaneous or alternative traversals | Yes | Index fields inside the collection (not reentrant) |
| Simple local list, no abstraction needed | Overkill | Plain enhanced for-loop |
| Need random access by position | Wrong tool | Expose `get(i)` on a `List` interface |
| Functional pipelines (map/filter) | Internal iteration | `Stream` |

Java builds this in: implement `Iterable<T>` and the enhanced for-each loop works. External iteration (caller drives `next()`) is what Java uses; internal iteration (`forEach`, streams) hides the loop. Collection iterators are fail-fast: they compare a `modCount` snapshot and throw `ConcurrentModificationException` if the collection is structurally modified mid-traversal, except through `Iterator.remove()`. `CopyOnWriteArrayList` and `ConcurrentHashMap` iterators are weakly consistent (fail-safe) and never throw it.

## 3. Worked Numerical / Trace Example

Traversing a 3-video playlist `[A, B, C]` with the refined iterator (`position` starts at 0):

| Call | position before | Check | Returns | position after |
|---|---|---|---|---|
| `hasNext()` | 0 | 0 < 3 | true | 0 |
| `next()` | 0 | | A | 1 |
| `hasNext()` | 1 | 1 < 3 | true | 1 |
| `next()` | 1 | | B | 2 |
| `next()` | 2 | | C | 3 |
| `hasNext()` | 3 | 3 < 3 | false | 3 |
| `next()` | 3 | hasNext false | throws `NoSuchElementException` | 3 |

Lazy vs eager memory, for a library of 1,000,000 videos with 8-byte references. An eager approach (copy the list into a snapshot for each traversal) allocates 8,000,000 bytes, about 8 MB, per traversal; ten concurrent traversals cost about 80 MB before touching any `Video` object. The lazy iterator stores one reference to the list and one `int`: O(1) extra space per traversal regardless of size, so ten traversals cost on the order of hundreds of bytes. A database `ResultSet` is the same idea: it fetches rows on demand rather than materialising the result.

Fail-fast trace: list `[A, B, C]` has `modCount = 3` after three adds. An iterator captures `expectedModCount = 3`. After `next()` returns A, code calls `list.remove(B)` so `modCount = 4`. The next `next()` compares 4 != 3 and throws `ConcurrentModificationException`. Calling `iterator.remove()` instead updates `expectedModCount` too, so it is safe.

## 4. Minimal Code / Config / Execution Pattern

Step 1 leaves a leak: the client builds `new YouTubePlaylistIterator(playlist.getVideos())`, so the internal list is still exposed. The refined version has the collection create its own iterator:

```java
class Video {
    private final String title;
    Video(String title) { this.title = title; }
    String getTitle() { return title; }
}

interface Playlist extends Iterable<Video> {
    Iterator<Video> createIterator();
    default Iterator<Video> iterator() { return createIterator(); }
}

class YouTubePlaylistIterator implements Iterator<Video> {
    private final List<Video> videos;
    private int position = 0;

    YouTubePlaylistIterator(List<Video> videos) { this.videos = videos; }

    public boolean hasNext() { return position < videos.size(); }

    public Video next() {
        if (!hasNext()) throw new NoSuchElementException();
        return videos.get(position++);
    }
}

class YouTubePlaylist implements Playlist {
    private final List<Video> videos = new ArrayList<>();

    void addVideo(Video video) { videos.add(video); }

    public Iterator<Video> createIterator() {
        return new YouTubePlaylistIterator(videos);   // no getVideos() anymore
    }
}

public class Main {
    public static void main(String[] args) {
        YouTubePlaylist playlist = new YouTubePlaylist();
        playlist.addVideo(new Video("LLD Tutorial"));
        playlist.addVideo(new Video("System Design Basics"));

        Iterator<Video> iterator = playlist.createIterator();
        while (iterator.hasNext()) {
            System.out.println(iterator.next().getTitle());
        }
        for (Video v : playlist) {          // works because Playlist is Iterable
            System.out.println(v.getTitle());
        }
    }
}
```

The same idea in Python, where a generator makes the iterator lazy for free and a BST in-order walk (the classic interview exercise) keeps its state on an explicit stack:

```python
class Node:
    def __init__(self, val, left=None, right=None):
        self.val, self.left, self.right = val, left, right


class BSTIterator:
    """In-order iterator: O(h) memory, O(1) amortised next()."""

    def __init__(self, root):
        self._stack = []
        self._push_left(root)

    def _push_left(self, node):
        while node:
            self._stack.append(node)
            node = node.left

    def __iter__(self):
        return self

    def __next__(self):
        if not self._stack:
            raise StopIteration
        node = self._stack.pop()
        self._push_left(node.right)
        return node.val


class Playlist:
    def __init__(self):
        self._videos = []

    def add(self, v):
        self._videos.append(v)

    def __iter__(self):
        yield from self._videos   # lazy, internal list never exposed


tree = Node(2, Node(1), Node(3))
print(list(BSTIterator(tree)))   # [1, 2, 3]
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| ConcurrentModificationException | Crash in a loop that removes elements | Structural change bypassing the iterator's `modCount` | Use `Iterator.remove()`, `removeIf`, or a concurrent collection |
| Leaked internals | Callers mutate or depend on the backing list | `getVideos()` returns the live list | Return an iterator or `Collections.unmodifiableList` |
| Stale or inconsistent view | Missing or duplicated elements under concurrency | Weakly-consistent (fail-safe) iterator reads a snapshot | Accept it, or lock around the traversal |
| Shared iterator state | Two loops interfere | One iterator instance reused across traversals | Create a fresh iterator per traversal |
| Boilerplate overkill | Extra classes for a trivial list | Pattern applied where a for-loop suffices | Just implement `Iterable` or use the language's built-in |
| Wrong abstraction | Need `get(i)` but only have `next()` | Iterator hides positional info | Expose an indexed interface instead |

What breaks first in practice: mutating a collection while iterating over it. Interview answers should name fail-fast behaviour and the single safe removal path, and note that a custom iterator for a tree needs explicit state (a stack) because it cannot rely on recursion across `next()` calls.

### When not to use it

Do not write a custom iterator for an in-memory list or array that callers only loop over once; the language's `Iterable` and enhanced `for` already are the pattern. Do not use it either when the client needs random access or the collection size (an `ArrayList` index loop is clearer), or when the real need is an operation applied to every node of a heterogeneous structure, which is a [Visitor](visitor-pattern.md) over a [Composite](../02-structural/composite-pattern.md). An iterator pays off when traversal order is non-trivial (tree in-order, graph BFS, paged API results) or when the elements are produced lazily and you cannot afford to materialise them.

## 6. Interview Angles

**[Easy] What problem does the Iterator pattern solve, and how does Java support it?**
It gives a uniform `hasNext()`/`next()` traversal without exposing the collection's representation. Java builds it in via `Iterable<T>` and `Iterator<T>`, which power the for-each loop; `Collection`, `Scanner`, and `ResultSet`-style cursors all follow it.
**Cross-questions to expect:** internal vs external iteration; can you have two iterators on one list; why does the aggregate create the iterator rather than the client.
**Trap:** having the client construct the iterator from `getVideos()`, which still leaks the internal list.

**[Medium] Explain fail-fast vs fail-safe iterators and the safe way to delete during iteration.**
Fail-fast iterators (`ArrayList`, `HashMap`) snapshot `modCount` and throw `ConcurrentModificationException` when it differs, on a best-effort basis. Fail-safe or weakly consistent ones (`CopyOnWriteArrayList`, `ConcurrentHashMap`) iterate over a snapshot or tolerate concurrent change without throwing. Deleting safely means `Iterator.remove()` or `Collection.removeIf`.
**Cross-questions to expect:** is fail-fast guaranteed; cost of copy-on-write; what do streams do.
**Trap:** claiming fail-fast is a thread-safety mechanism; it is only a debugging aid.

**[Hard] Implement an in-order iterator for a binary search tree with O(h) memory and amortised O(1) `next()`.**
Keep an explicit stack: push the leftmost chain on construction; `next()` pops a node, pushes the leftmost chain of its right child, and returns the value. Each node is pushed and popped once, so n calls cost O(n) total, and the stack never exceeds the tree height h.
**Cross-questions to expect:** support `hasPrevious`; make it work on a composite tree with mixed node types; make it thread-safe; relation to the Visitor pattern for tree operations.
**Trap:** flattening the tree into a list first, which is O(n) memory and defeats laziness.

## 7. Takeaways & Connections

- The collection hands out an iterator; the iterator owns the cursor; the client sees two methods.
- Lazy iteration costs O(1) extra space per traversal versus O(n) for a copy.
- Know fail-fast vs fail-safe and `Iterator.remove()` cold.
- Pair with Composite for uniform tree traversal: [Composite](../02-structural/composite-pattern.md); use Visitor when you need operations rather than just traversal: [Visitor](visitor-pattern.md).
- Sibling behavioral patterns: [Mediator](mediator-pattern.md), [Memento](memento-pattern.md), [Interpreter](interpreter-pattern.md), [Strategy](strategy-pattern.md), [Observer](observer-pattern.md), [State](state-pattern.md), [Command](command-pattern.md), [Chain of Responsibility](chain-of-responsibility.md), [Template Method](template-method-pattern.md).
- Creational neighbour: [Factory](../01-creational/factory-pattern.md) (`createIterator()` is a factory method).
- Principles: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open-Closed](../../02-solid-principles/02-open-closed.md); recognition: [Spotting the pattern](../../00-methodology/05-spotting-the-pattern.md); framework: [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Design Search Engine](../../06-problems/04-advanced-niche/27-design-search-engine.md), [Design Text Editor](../../06-problems/04-advanced-niche/31-design-text-editor.md).
- Condensed book notes: [Dive into Design Patterns, Iterator](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/03-iterator.md).
