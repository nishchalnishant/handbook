---
module: "System Design / Reference"
topic: "Head First OOA&D"
subtopic: "Ch 9: iterative development, feature- vs use-case-driven, tests"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "ooad"]
status: "unread"
---

# Chapter 9: Iterating and Testing

**The point.** Design is not done in one pass. The chapter compares two ways to iterate through a big project and shows how tests double as checks that the design still satisfies the requirements. Know both so you can say how you would build the system after the interview diagram.

## Two ways to drive development

- **Feature-driven**: pick a feature, design and code it, test it, move to the next. Good for many small, loosely coupled capabilities (an inventory of independent reports).
- **Use-case-driven**: take one use case end to end, covering all the scenarios in it, then the next. Good when the user value is a flow ("reserve, pay, check in") and features only make sense together.

Neither is universal. Look at the system: independent features suggest the first, tightly coupled flows the second. Either way you iterate: analysis, design, code, test, then return with what you learned.

## Tests as design feedback

- **Test against the contract**: a method's documented behaviour, not its implementation. Tests written this way survive refactoring.
- **Cover the alternate paths** from your use case, not just the main flow.
- **Write the test from the use case.** If you cannot, the use case is vague.
- Prefer the smallest interface that can be faked. A class that is hard to test is usually too coupled.

```python
def test_full_lot_refuses_ticket():
    lot = ParkingLot(spots=[])
    assert lot.issue_ticket("KA01", "car") is None
```

## Connecting to the earlier chapters

The programming-by-contract idea ties back to LSP: a subclass should satisfy the same tests as its parent. Each failed test is either a missing requirement, a wrong design, or a bug; classify before fixing.

## Where this shows up in the handbook

- Contract thinking: [Liskov substitution](../../../06-lld/02-solid-principles/03-liskov-substitution.md)
- Interview use: asking what to build first, [interview playbook](../../../06-lld/00-methodology/07-interview-playbook.md)
- Rehearse: [practice drills](../../../06-lld/00-methodology/08-practice-drills.md)
- Previous: [Chapter 8](chapter-08-design-principles.md); next: [Chapter 10](chapter-10-the-ooad-lifecycle.md)
