---
module: "System Design / Reference"
topic: "Head First OOA&D"
subtopic: "Ch 3: requirements change, use case revisions"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "ooad"]
status: "unread"
---

# Chapter 3: Requirements Change

**The point.** Requirements will change after you think you are finished. The chapter shows that the cheap response is a design where the change is a small, local edit, and that a good use case makes it easy to see which edit that is. Treat "what if the requirement changes" as a design question, not a complaint.

## Use cases as the change detector

When a new requirement arrives, do it in this order:

1. Update the use case first. Add or alter steps, add an alternate flow.
2. Compare the new use case with the old one and with the code. The diff points to the classes affected.
3. Change the smallest set of classes, then re-check the other use cases still hold.

If a tiny use-case edit forces edits across six classes, that is design feedback: responsibilities are spread out.

## Example

A library lends books for 14 days. A new rule: reference books can only be used in the building. Step "issue the loan" gets an alternate flow that refuses when `item.is_reference`. If the check has to be copied into the kiosk, the web app and the librarian tool, the rule belongs in one place, probably `LendingPolicy.can_lend(item, member)`.

## Where design pays off or hurts

- Change that is local: add a subclass or policy object.
- Change that cascades: public fields, duplicated checks, the UI deciding business rules.
- Avoid the opposite error. Do not guess every future rule and build configuration for it. Isolate the likely-to-change area and wait.

## Tradeoff note

One use case per goal keeps diffs readable. A use case that mixes member flow, librarian flow and system jobs is hard to revise.

## Where this shows up in the handbook

- Choosing the extension point: [open/closed principle](../../../06-lld/02-solid-principles/02-open-closed.md)
- Decomposing the new requirement: [problem decomposition](../../../06-lld/00-methodology/01-problem-decomposition.md)
- Practice with follow-up changes: [practice drills](../../../06-lld/00-methodology/08-practice-drills.md)
- Previous: [Chapter 2](chapter-02-gathering-requirements.md); next: [Chapter 4](chapter-04-analysis.md)
