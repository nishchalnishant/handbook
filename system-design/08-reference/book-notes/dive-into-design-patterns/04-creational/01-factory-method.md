---
module: "System Design / Reference"
topic: "Factory Method"
subtopic: "Virtual constructor, creator/product hierarchies"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "creational", "factory-method"]
status: "unread"
---

# Factory Method

**The point.** Base-class code needs to create and use an object, but the concrete type should be chosen by subclasses. You replace the direct `new` call with a call to an overridable method, so the surrounding logic never names a concrete class. Also called Virtual Constructor.

## Problem it solves

Imagine a report exporter that hard-codes `new PdfWriter()`. Adding CSV means editing every place that creates a writer, with conditionals piled around it. The exporter's real logic (gather rows, format, write) has nothing to do with which writer it is.

## Structure

- **Product**: the interface all writers share.
- **Concrete products**: `PdfWriter`, `CsvWriter`.
- **Creator**: declares the factory method `createWriter()` and holds the logic that uses the product. Its name is misleading: the creator's main job is business logic, creation is a side concern.
- **Concrete creators**: override the factory method to return a specific product.

```java
interface Writer { void write(String data); }
class PdfWriter implements Writer { public void write(String d) { /* ... */ } }
class CsvWriter implements Writer { public void write(String d) { /* ... */ } }

abstract class Exporter {
    protected abstract Writer createWriter();   // the factory method
    public void export(String data) {
        Writer w = createWriter();
        w.write(data);
    }
}
class PdfExporter extends Exporter {
    protected Writer createWriter() { return new PdfWriter(); }
}
```

The factory method need not be abstract. A default implementation in the base class is fine, and subclasses override only when needed. It can also return pooled or cached objects instead of fresh ones, which a bare `new` can never do.

## Tradeoffs

- Pro: decouples creator from concrete products, keeps Single Responsibility and Open/Closed (new product means a new subclass, no edits).
- Con: a subclass per product can bloat the hierarchy. Fix by passing a parameter to one factory method, or by using a plain static factory.

**When not to use it:** a single product type that will not change. A constructor is clearer.

**Versus Abstract Factory:** Factory Method yields one product via inheritance; Abstract Factory yields a family via object composition.

## Where this shows up in the handbook
- [Factory pattern lesson](../../../../06-lld/03-design-patterns/01-creational/factory-pattern.md)
- [Open/Closed principle](../../../../06-lld/02-solid-principles/02-open-closed.md)
- Previous: [Overview](00-creational-overview.md). Next: [Abstract Factory](02-abstract-factory.md)
