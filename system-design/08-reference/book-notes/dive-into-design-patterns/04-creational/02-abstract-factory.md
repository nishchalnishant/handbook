---
module: "System Design / Reference"
topic: "Abstract Factory"
subtopic: "Families of related products behind one factory interface"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-patterns", "creational", "abstract-factory"]
status: "unread"
---

# Abstract Factory

**The point.** When code must create several related objects that only make sense together (a connection, a query builder and a migrator for the same database), a factory interface with one creation method per product type guarantees you never mix vendors. The client sees only interfaces and one factory.

## Problem it solves

Suppose a data layer needs `Connection`, `QueryBuilder` and `Migrator`, in Postgres and MySQL flavors. Scattering `new PgConnection()` and `new MySqlMigrator()` through the code invites mismatches, and adding SQLite means hunting down every site.

## Structure

- One interface per product type (`Connection`, `QueryBuilder`, `Migrator`).
- One concrete class per product per variant.
- An abstract factory interface listing a creation method for each product type.
- One concrete factory per variant, returning only that variant's products.
- The client takes a factory and uses only the abstract types. Something at startup (config, environment) picks which factory to instantiate.

```java
interface DbFactory {
    Connection connection();
    QueryBuilder queryBuilder();
}
class PgFactory implements DbFactory {
    public Connection connection() { return new PgConnection(); }
    public QueryBuilder queryBuilder() { return new PgQueryBuilder(); }
}
class Repo {
    private final DbFactory f;
    Repo(DbFactory f) { this.f = f; }
    void run() { f.connection().open(); /* ... */ }
}
```

## Tradeoffs

- Pro: products from one factory are compatible by construction; swapping the whole family is a one-line change.
- Con: adding a new product type forces edits to the interface and every concrete factory. The pattern is easy to extend by variant, hard by product kind.
- Con: lots of interfaces for modest gain if you only ever have one variant.

**When not to use it:** one family only, or unrelated products. A single factory method is enough.

**Versus Factory Method:** each creation method inside an abstract factory is typically a factory method, so the pattern is a bundle of them. If the variants must be configured at runtime from templates, Prototype can replace the subclass-per-variant approach.

## Where this shows up in the handbook
- [Abstract Factory lesson](../../../../06-lld/03-design-patterns/01-creational/abstract-factory-pattern.md)
- [Dependency inversion](../../../../06-lld/02-solid-principles/05-dependency-inversion.md)
- Previous: [Factory Method](01-factory-method.md). Next: [Builder](03-builder.md)
