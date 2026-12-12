---
module: "System Design / Reference"
topic: "Book Summaries"
subtopic: "Head First Java: Ch 12, A Very Graphic Story"
difficulty: "beginner"
tags: ["08-reference", "system-design", "book-notes", "java", "swing", "observer", "inner-classes"]
status: "unread"
---

# Ch 12: A Very Graphic Story

The point: Swing is legacy. New desktop work uses JavaFX or the web, and nobody asks you to write a `JFrame` in an interview. Keep the chapter for three ideas that transfer: event listeners are the Observer pattern, inner classes give a handler access to its owner's state, and GUI code runs on a single dedicated thread.

## The shape of a Swing program

A `JFrame` is the window. You add components to it (`JButton`, `JLabel`), set a size, and make it visible. Nothing happens until a user acts, so the program is a set of callbacks waiting for events rather than a top-to-bottom script.

## Listeners are Observer

A button does not know what should happen when clicked. You hand it an object implementing `ActionListener`, and it calls `actionPerformed` on every registered listener when the click arrives. The event source is the subject, the listeners are observers, and registration is `addActionListener`. Same three roles as in the [observer pattern](../../../06-lld/03-design-patterns/03-behavioral/observer-pattern.md): subscribe, notify all, source stays decoupled from what listeners do.

```java
button.addActionListener(e -> counter.increment());   // lambda: listener has one method
```

Since Java 8, a listener interface with a single method is a functional interface, so the lambda above replaces the anonymous classes the book writes.

## Inner classes

A non-static inner class instance is tied to an instance of its outer class and can read and write the outer's fields directly, including private ones. That is why handlers were written as inner classes: the handler needs the frame's state without passing it around. Anonymous classes are the same idea without a name. Lambdas capture variables too, but only effectively final locals; an inner class is still the tool if the handler needs its own fields.

Use a `static` nested class when you do not need the outer instance. A non-static inner class silently holds a reference to its outer object, which causes memory leaks when the inner object outlives it.

## Custom drawing

To draw, subclass `JPanel` and override `paintComponent(Graphics g)`. You never call it yourself; you call `repaint()` and the toolkit schedules the paint. Animation is: change state, call `repaint()`, wait a short interval, repeat.

## One thread owns the UI

Swing is not thread-safe. All component access must happen on the event dispatch thread (EDT), which pulls events off a queue and runs listeners one at a time. Two consequences carry over to any UI or event-loop system (Node, Android main thread, game loops):

- A slow handler freezes the whole interface, because nothing else on that thread runs. Push long work to a background thread (`SwingWorker` here).
- Updates from background threads must be handed back to the loop (`SwingUtilities.invokeLater`).

Single-threaded event handling is also why you rarely need locks inside the UI layer, and why you must never block it.

## Where this shows up in the handbook

- Observer: [observer-pattern](../../../06-lld/03-design-patterns/03-behavioral/observer-pattern.md)
- Threading and handing work between threads: [concurrency README](../../../06-lld/04-concurrency/README.md)
- Previous: [Ch 11](chapter-11-risky-behavior.md). Next: [Ch 13](chapter-13-work-on-your-swing.md)
