---
module: "System Design / Reference"
topic: "Template Method"
subtopic: "Fixed algorithm skeleton with overridable steps"
difficulty: "beginner"
tags: ["system-design", "08-reference", "design-patterns", "behavioral", "template-method"]
status: "unread"
---

# Template Method

**The point.** Several classes run the same sequence of steps but differ in a few of them. Put the sequence in a base-class method, make the varying steps abstract or overridable, and let subclasses fill in only those. The base class calls the subclass, not the other way round (the "Hollywood principle": don't call us, we'll call you).

## Problem it solves

Three report exporters (CSV, PDF, JSON) each open a source, fetch rows, format, write, and close. The skeleton is copy-pasted three times, so a fix to error handling has to be made three times and the copies drift.

## Structure

- **Template method:** concrete, usually `final`, calls the steps in order.
- **Abstract steps:** must be implemented by every subclass.
- **Hooks:** optional steps with an empty or default body; subclasses override only if they care.
- **Concrete steps:** shared work done once in the base class.

```java
abstract class Exporter {
    public final void export(String target) {
        open(target);
        for (Row r : fetch()) write(format(r));
        close();
        afterExport();           // hook
    }
    protected abstract List<Row> fetch();
    protected abstract String format(Row r);
    protected void open(String t) { /* default */ }
    protected void write(String s) { /* default */ }
    protected void close() { }
    protected void afterExport() { }
}
```

Frameworks use this constantly: servlet `doGet`, JUnit `setUp`/`tearDown`, `AbstractList` skeletons.

## Tradeoffs

- Removes duplication and guarantees the order of steps.
- Clients are bound by the skeleton; changing its shape touches every subclass.
- Inheritance-based, so each variant is a class and the choice is made at compile time. Skeletons with many steps become hard to follow, and subclasses can break the Liskov contract by suppressing a default step.
- Keep abstract steps few. Too many hooks means the template is really a framework in disguise.

## Template Method vs Strategy

Both extract variation. Template Method uses inheritance, varies parts of one algorithm, and is static. Strategy uses composition, replaces the entire algorithm, and can change at runtime. If you find yourself wanting to swap the behavior on a live object, or the base class has become a dumping ground, switch to Strategy. Factory Method is often just a Template Method step that creates an object.

## When not to use it

When the variants share little beyond a name, or when you need to combine behaviors from several axes (inheritance only gives you one parent).

## Where this shows up in the handbook

- Lesson: [Template Method pattern](../../../../06-lld/03-design-patterns/03-behavioral/template-method-pattern.md)
- Compare: [Strategy pattern](../../../../06-lld/03-design-patterns/03-behavioral/strategy-pattern.md)
- Previous: [Strategy](08-strategy.md). Next: [Visitor](10-visitor.md)
