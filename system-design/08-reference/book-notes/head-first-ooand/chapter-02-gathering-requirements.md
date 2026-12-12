---
module: "System Design / Reference"
topic: "Head First OOA&D"
subtopic: "Ch 2: requirements, features, use cases"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "ooad"]
status: "unread"
---

# Chapter 2: Gathering Requirements

**The point.** A design is only correct relative to what the customer needs. The chapter separates what the system must do from how a user walks through it, and says to write that walk-through down before touching classes. In an interview this is the first five minutes.

## Features, requirements, use cases

- A **feature list** is a short inventory of capabilities in the customer's vocabulary: "reserve a book", "return a book", "charge late fees".
- A **requirement** is a testable statement attached to a feature.
- A **use case** is one goal of one actor, written as a main flow plus alternate paths. It is a story of an actor and the system, not a design.

A use case has a name, an actor, a starting condition, numbered steps, and the extension paths. Example for a parking lot:

| Step | Actor action | System response |
|---|---|---|
| 1 | Driver arrives at entry gate | Finds a free spot sized for the vehicle |
| 2 | (none) | Issues a ticket with entry time and spot |
| Alt 1a | No free spot | Displays "lot full" and refuses a ticket |

The alternate paths are where most bugs hide. Ask "what if it fails" at every step.

## Check the use case against reality

Two checks the book repeats: does the use case actually satisfy the customer goal, and did you capture every edge the customer knows but forgot to say? A final read-through with a user (or the interviewer) catches both.

## Interview habits

- State actors out loud (driver, attendant, admin).
- Write two or three use cases, not twenty. Pick the ones that drive the core objects.
- Declare what is out of scope (payments gateway, hardware sensors).

## Where this shows up in the handbook

- Turning vague prompts into scope: [problem decomposition](../../../06-lld/00-methodology/01-problem-decomposition.md)
- The clarification and timing script: [interview playbook](../../../06-lld/00-methodology/07-interview-playbook.md)
- Applied to a real prompt: [design a parking lot](../../../06-lld/06-problems/01-core-problems/01-design-parking-lot.md)
- Previous: [Chapter 1](chapter-01-well-designed-apps-rock.md); next: [Chapter 3](chapter-03-requirements-change.md)
