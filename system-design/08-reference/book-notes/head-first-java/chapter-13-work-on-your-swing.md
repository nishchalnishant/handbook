---
module: "System Design / Reference"
topic: "Book Summaries"
subtopic: "Head First Java: Ch 13, Work on Your Swing"
difficulty: "beginner"
tags: ["08-reference", "system-design", "book-notes", "java", "swing", "layout", "listeners"]
status: "unread"
---

# Ch 13: Work on Your Swing

The point: more Swing, covering layout managers and widgets, then a small music-sequencer project that ties it together. Swing is legacy, so this note is short. What transfers is that layout is delegated to a strategy object and that one listener class can serve many sources.

## Layout managers

Each container owns a layout manager that decides child sizes and positions, so you describe intent instead of pixel coordinates. That is a textbook [strategy pattern](../../../06-lld/03-design-patterns/03-behavioral/strategy-pattern.md): swap the layout object and the same children arrange differently.

| Manager | Behavior | Default for |
|---|---|---|
| `BorderLayout` | Five regions: north, south, east, west, center. Center takes leftover space. | `JFrame` |
| `FlowLayout` | Left to right, wrapping at the edge; each component keeps its preferred size. | `JPanel` |
| `BoxLayout` | One axis only (vertical or horizontal); respects each component's size. | none |

Nesting panels with different layouts is how real screens get built. `BorderLayout` stretches north and south components horizontally and east and west vertically, which is the usual source of "why is my button huge".

## Widgets

`JTextField`, `JTextArea` (put it in a `JScrollPane`), `JCheckBox`, `JList`, and `JButton`. Each fires its own event type: `ActionListener` for buttons and text fields, `ItemListener` for checkboxes, `ListSelectionListener` for lists. Same observer registration every time.

## One listener, several sources

When several buttons share behavior, either give each its own small lambda or register one listener class and ask the event which component fired (`e.getSource()`). The first scales better; the second becomes a big if-chain, a sign you should have used separate handlers or the [command pattern](../../../06-lld/03-design-patterns/03-behavioral/command-pattern.md).

## The BeatBox project

The book's capstone builds a step sequencer: a grid of checkboxes (one row per instrument, one column per beat), start/stop and tempo buttons, and the `javax.sound.midi` API to play the pattern. The design lesson is separation: the grid is just state, the sequencer reads that state and produces output, and the UI only mutates the state. Later chapters reuse it to show saving (serialization) and chat (sockets).

## What to take away

If you meet GUI code at work, it is probably JavaFX, Android, or a web framework, but the ideas hold: components emit events, layout is declarative, and the UI thread must never block. Do not spend interview time on Swing APIs.

## Where this shows up in the handbook

- Strategy: [strategy-pattern](../../../06-lld/03-design-patterns/03-behavioral/strategy-pattern.md); Command: [command-pattern](../../../06-lld/03-design-patterns/03-behavioral/command-pattern.md)
- Observer: [observer-pattern](../../../06-lld/03-design-patterns/03-behavioral/observer-pattern.md)
- Previous: [Ch 12](chapter-12-a-very-graphic-story.md). Next: [Ch 14](chapter-14-saving-objects.md)
