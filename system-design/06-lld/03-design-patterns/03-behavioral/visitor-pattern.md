---
module: "System Design / Low-Level Design"
topic: "Visitor Pattern"
subtopic: "Separating operations from a stable hierarchy via double dispatch; Expression Problem trade-off"
prerequisites: ["../../02-solid-principles/01-single-responsibility.md", "../../02-solid-principles/02-open-closed.md"]
difficulty: "advanced"
tags: ["lld", "design-patterns", "behavioral", "visitor", "double-dispatch", "ast", "java"]
status: "unread"
---

# Visitor Pattern

```mermaid
classDiagram
    class Item {
        <<interface>>
        +accept(ItemVisitor visitor)
    }
    class PhysicalProduct {
        -String name
        -double weight
        +accept(ItemVisitor visitor)
    }
    class DigitalProduct {
        -String name
        -int sizeMB
        +accept(ItemVisitor visitor)
    }
    class GiftCard {
        -String code
        -int amount
        +accept(ItemVisitor visitor)
    }
    class ItemVisitor {
        <<interface>>
        +visitPhysicalProduct(PhysicalProduct item)
        +visitDigitalProduct(DigitalProduct item)
        +visitGiftCard(GiftCard item)
    }
    class InvoiceVisitor {
        +visitPhysicalProduct(PhysicalProduct item)
        +visitDigitalProduct(DigitalProduct item)
        +visitGiftCard(GiftCard item)
    }
    class ShippingCostVisitor {
        +visitPhysicalProduct(PhysicalProduct item)
        +visitDigitalProduct(DigitalProduct item)
        +visitGiftCard(GiftCard item)
    }
    Item <|.. PhysicalProduct
    Item <|.. DigitalProduct
    Item <|.. GiftCard
    ItemVisitor <|.. InvoiceVisitor
    ItemVisitor <|.. ShippingCostVisitor
    Item ..> ItemVisitor : "accepts"
```

## 1. The Problem & Intuition

The [Open/Closed Principle](../../02-solid-principles/02-open-closed.md) is easy to satisfy along one axis and hard along two. Visitor picks the axis: operations stay open, element types stay closed.

You have a product hierarchy (`PhysicalProduct`, `DigitalProduct`, `GiftCard`) in an e-commerce cart, or AST node classes in a compiler. You need to run several unrelated operations across all items: generate invoices, compute shipping cost, calculate regional tax, and export JSON. Two naive options both hurt:

```java
// Option A: cram every operation onto the domain classes
abstract class Item {
    abstract void printInvoice();
    abstract double calculateShipping();
    // adding calculateTax() or exportJson() edits Item + every subclass
}

// Option B: centralize with instanceof chains
class ShippingCalculator {
    double compute(Item item) {
        if (item instanceof PhysicalProduct p) return p.getWeight() * 10;
        else if (item instanceof DigitalProduct) return 0;
        else if (item instanceof GiftCard) return 0;
        throw new IllegalArgumentException("Unknown item");
    }
}
```

Both approaches break as operations accumulate. **Option A** pollutes lean domain entities with formatting, tax, and shipping rules (SRP violation) and forces edits across every class in the hierarchy whenever a new operation arrives (OCP violation). **Option B** relies on fragile `instanceof` + casting chains: if a new item subtype appears, the compiler gives zero warning that `ShippingCalculator` forgot a branch, failing silently or throwing at runtime.

The constraint is that **new operations must be added as standalone classes without modifying element classes, while resolving both element type and operation type polymorphically without `instanceof`**. The **Visitor** pattern moves each operation into a separate `Visitor` class and uses **double dispatch** (`item.accept(visitor)` -> `visitor.visitPhysicalProduct(this)`). Mental model: a tax inspector visiting a Restaurant, a Retail Store, and a Tech Startup. Each business simply opens its doors (`accept(inspector)`); the inspector applies the tax rule specific to that business type, and adding a Safety Compliance Audit creates a new inspector without remodeling the businesses.

## 2. First-Principles Mechanics

Four participants carry the pattern:

| Participant | Role | Example |
|---|---|---|
| **Element** | Declares `accept(Visitor v)` | `Item` |
| **Concrete Element** | Implements `accept(v)` by calling the matching method on `v` with `this` | `PhysicalProduct`, `DigitalProduct`, `GiftCard` |
| **Visitor** | Declares one `visit*` method per concrete element type | `ItemVisitor` |
| **Concrete Visitor** | Implements one complete cross-hierarchy operation | `InvoiceVisitor`, `ShippingCostVisitor` |

### Why double dispatch is required

Java, C++, and Python use **single dispatch**: a virtual call selects an implementation using only the *receiver's* runtime type; overloaded method arguments are bound at *compile time* using static types. If you write `visitor.visit(item)` where `item` has static type `Item`, Java fails to pick `visit(PhysicalProduct)` vs `visit(DigitalProduct)` dynamically. Visitor executes **double dispatch** in two hops:

1. **First dispatch (runtime type of Element):** `item.accept(visitor)` dynamically invokes `PhysicalProduct.accept(visitor)`.
2. **Second dispatch (runtime type of Visitor + static type of `this`):** Inside `PhysicalProduct.accept`, `this` is statically known to be `PhysicalProduct`, so `visitor.visitPhysicalProduct(this)` (or overloaded `visitor.visit(this)`) dynamically invokes `InvoiceVisitor.visitPhysicalProduct(this)`.

### The Expression Problem trade-off

Visitor is the textbook answer to the **Expression Problem**, and interviewers test whether you know which side of the matrix it optimizes:

| Dimension | Standard OOP methods on elements | Visitor pattern | Java 21+ `sealed` + pattern matching `switch` |
|---|---|---|---|
| **Add a new operation** (Tax, Export) | Hard (edits every element class) | **Easy** (1 new `Visitor` class, 0 element edits) | **Easy** (1 new method with `switch`) |
| **Add a new element type** (Subscription) | **Easy** (1 new subclass) | Hard (edits `Visitor` interface + every Visitor) | Compiler-checked exhaustiveness (forces handling everywhere) |
| **Encapsulation** | High (logic stays inside element) | Lower (elements expose getters to visitors) | High / record destructuring |

Standard JDK examples: `java.nio.file.FileVisitor` (`Files.walkFileTree`) and annotation-processing `javax.lang.model.element.ElementVisitor` (both favor distinct method names like `visitFile` over overloading for readability).

### Visitor versus its neighbours

| Pattern | Scope | Primary purpose |
|---|---|---|
| **Visitor** | Heterogeneous hierarchy of stable element types | Add new cross-type operations cleanly via double dispatch |
| **[Iterator](iterator-pattern.md)** | Any collection (usually homogeneous) | Traverse elements uniformly without exposing backing storage |
| **[Strategy](strategy-pattern.md)** | Single operation / context | Swap one interchangeable algorithm |
| **[Composite](../02-structural/composite-pattern.md)** | Tree of parts and wholes | Supplies the structure that a visitor walks; the two are routinely paired |
| **[Interpreter](interpreter-pattern.md)** | Grammar AST | Often pairs with Visitor so AST nodes stay small while `EvalVisitor`, `PrintVisitor`, and `TypeCheckVisitor` add passes |

### When not to use it

Avoid Visitor when the element set changes more often than the operation set, because every new element type forces an edit to the `Visitor` interface and every concrete visitor. Avoid it when there are only one or two operations (a plain method on the element is simpler), when elements are few and a Java 21 `sealed` interface with a pattern-matching `switch` gives the same exhaustiveness check without the `accept` boilerplate, and when visitors would need private state that elements refuse to expose. The pattern also buys little in a language with multimethods or pattern matching built in.

## 3. Worked Numerical / Trace Example

Trace of `List<Item>` = `[PhysicalProduct("Shoes", 1.2kg), DigitalProduct("Ebook", 100MB), GiftCard("TUF500", 500)]` visited by `InvoiceVisitor` and `ShippingCostVisitor`:

| Item (static `Item`) | 1st Dispatch (`accept`) | 2nd Dispatch (`InvoiceVisitor`) | 2nd Dispatch (`ShippingCostVisitor`) | Computed shipping |
|---|---|---|---|---|
| `PhysicalProduct("Shoes", 1.2)` | `PhysicalProduct.accept` | `visitPhysicalProduct(this)` | `visitPhysicalProduct(this)` | `1.2 * 10 = Rs. 12.0` |
| `DigitalProduct("Ebook", 100)` | `DigitalProduct.accept` | `visitDigitalProduct(this)` | `visitDigitalProduct(this)` | `0.0` (digital) |
| `GiftCard("TUF500", 500)` | `GiftCard.accept` | `visitGiftCard(this)` | `visitGiftCard(this)` | `0.0` (email) |

**Change-impact count ($E = 3$ elements, $O = 2$ operations):**
- Adding a **3rd operation** (`TaxVisitor`): touches **1 new file** with Visitor vs **4 files** (`Item` + 3 subclasses) in standard OOP.
- Adding a **4th element** (`SubscriptionProduct`): touches **4 files** (`SubscriptionProduct`, `ItemVisitor`, `InvoiceVisitor`, `ShippingCostVisitor`) with Visitor vs **1 new file** in standard OOP. Use Visitor only when $E$ is stable and $O$ grows often.

## 4. Minimal Code / Config / Execution Pattern

Java implementation using double dispatch with distinct `visit*` methods (matching JDK `FileVisitor` clarity) and stateful accumulation inside `ShippingCostVisitor`:

```java
import java.util.*;

interface Item {
    void accept(ItemVisitor visitor);
}

class PhysicalProduct implements Item {
    private final String name;
    private final double weightKg;

    PhysicalProduct(String name, double weightKg) {
        this.name = name;
        this.weightKg = weightKg;
    }
    String getName()     { return name; }
    double getWeightKg() { return weightKg; }

    @Override
    public void accept(ItemVisitor visitor) {
        visitor.visitPhysicalProduct(this); // 2nd dispatch
    }
}

class DigitalProduct implements Item {
    private final String name;
    private final int sizeMB;

    DigitalProduct(String name, int sizeMB) {
        this.name = name;
        this.sizeMB = sizeMB;
    }
    String getName() { return name; }
    int getSizeMB()  { return sizeMB; }

    @Override
    public void accept(ItemVisitor visitor) {
        visitor.visitDigitalProduct(this);
    }
}

class GiftCard implements Item {
    private final String code;
    private final int amount;

    GiftCard(String code, int amount) {
        this.code = code;
        this.amount = amount;
    }
    String getCode() { return code; }
    int getAmount()  { return amount; }

    @Override
    public void accept(ItemVisitor visitor) {
        visitor.visitGiftCard(this);
    }
}

interface ItemVisitor {
    void visitPhysicalProduct(PhysicalProduct item);
    void visitDigitalProduct(DigitalProduct item);
    void visitGiftCard(GiftCard item);
}

class InvoiceVisitor implements ItemVisitor {
    public void visitPhysicalProduct(PhysicalProduct item) {
        System.out.println("Invoice: " + item.getName() + " (ship physical)");
    }
    public void visitDigitalProduct(DigitalProduct item) {
        System.out.println("Invoice: " + item.getName() + " (" + item.getSizeMB() + " MB download)");
    }
    public void visitGiftCard(GiftCard item) {
        System.out.println("Invoice: GiftCard " + item.getCode() + " value=" + item.getAmount());
    }
}

class ShippingCostVisitor implements ItemVisitor {
    private double totalShipping = 0.0;

    public void visitPhysicalProduct(PhysicalProduct item) {
        double cost = item.getWeightKg() * 10.0;
        totalShipping += cost;
        System.out.println("Shipping " + item.getName() + ": Rs. " + cost);
    }
    public void visitDigitalProduct(DigitalProduct item) {
        System.out.println(item.getName() + ": no shipping cost");
    }
    public void visitGiftCard(GiftCard item) {
        System.out.println("GiftCard " + item.getCode() + ": email delivery (0 shipping)");
    }
    public double getTotalShipping() { return totalShipping; }
}

public class Main {
    public static void main(String[] args) {
        List<Item> cart = List.of(
            new PhysicalProduct("Shoes", 1.2),
            new DigitalProduct("Ebook", 100),
            new GiftCard("TUF500", 500)
        );
        InvoiceVisitor invoice = new InvoiceVisitor();
        ShippingCostVisitor shipping = new ShippingCostVisitor();

        for (Item item : cart) {
            item.accept(invoice);
            item.accept(shipping);
        }
        System.out.println("Total shipping: Rs. " + shipping.getTotalShipping());
    }
}
```

Python equivalent implementing the classic AST interview challenge (`NumberNode`, `AddNode`, `MulNode` with `EvalVisitor` and `PrintVisitor` via double dispatch):

```python
from abc import ABC, abstractmethod


class ASTNode(ABC):
    @abstractmethod
    def accept(self, visitor: "ASTVisitor"): ...


class NumberNode(ASTNode):
    def __init__(self, value: int) -> None:
        self.value = value

    def accept(self, visitor: "ASTVisitor"):
        return visitor.visit_number(self)


class AddNode(ASTNode):
    def __init__(self, left: ASTNode, right: ASTNode) -> None:
        self.left, self.right = left, right

    def accept(self, visitor: "ASTVisitor"):
        return visitor.visit_add(self)


class MulNode(ASTNode):
    def __init__(self, left: ASTNode, right: ASTNode) -> None:
        self.left, self.right = left, right

    def accept(self, visitor: "ASTVisitor"):
        return visitor.visit_mul(self)


class ASTVisitor(ABC):
    @abstractmethod
    def visit_number(self, node: NumberNode): ...
    @abstractmethod
    def visit_add(self, node: AddNode): ...
    @abstractmethod
    def visit_mul(self, node: MulNode): ...


class EvalVisitor(ASTVisitor):
    def visit_number(self, node: NumberNode) -> int:
        return node.value

    def visit_add(self, node: AddNode) -> int:
        return node.left.accept(self) + node.right.accept(self)

    def visit_mul(self, node: MulNode) -> int:
        return node.left.accept(self) * node.right.accept(self)


class PrintVisitor(ASTVisitor):
    def visit_number(self, node: NumberNode) -> str:
        return str(node.value)

    def visit_add(self, node: AddNode) -> str:
        return f"({node.left.accept(self)} + {node.right.accept(self)})"

    def visit_mul(self, node: MulNode) -> str:
        return f"({node.left.accept(self)} * {node.right.accept(self)})"


# Represents: 3 + (4 * 2)
expr = AddNode(NumberNode(3), MulNode(NumberNode(4), NumberNode(2)))
print(expr.accept(PrintVisitor()), "=", expr.accept(EvalVisitor()))
# (3 + (4 * 2)) = 11
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Volatile element hierarchy** | Adding a new domain type breaks 10+ visitor files | Used Visitor on a fast-changing entity set | Do not use Visitor when element types churn; use standard OOP or Acyclic Visitor |
| **Encapsulation erosion** | Elements add public getters solely for visitors | Visitor lives outside element classes | Expose minimal read-only views or immutable value fields |
| **Infinite loop on cyclic graphs** | `StackOverflowError` when traversing object graph | Visitor recursively walks `A -> B -> A` | Maintain a `Set<Object> visited` inside the visitor instance |
| **Leaked accumulator state** | Second cart totals include first cart's shipping | Reusing stateful `ShippingCostVisitor` without reset | Create a fresh visitor per traversal or return values directly from `accept` |
| **Bypassing `accept` with overloaded `visit`** | Always hits fallback or fails to compile | Calling `visitor.visit(item)` directly instead of `item.accept(visitor)` | Enforce entry through `item.accept(visitor)` or use distinct `visitX` names |

**What breaks first in practice:** applying Visitor to an **unstable entity hierarchy** that adds new product/node types every sprint—turning every entity change into a multi-file Visitor edit—and reusing stateful accumulator visitors across requests without resetting them.

## 6. Interview Angles

**[Easy] What is the Visitor pattern and when should you use it?**
Visitor separates operations from the object hierarchy they operate on by moving each operation into a `Visitor` class. Use it when the **element hierarchy is stable** (like AST node types or fixed document elements) and you **frequently add new operations** (evaluate, pretty-print, optimize, export). Avoid it when element types change often.
**Cross-questions:** Name a real JDK example (`FileVisitor` / `ElementVisitor`). Why does Visitor break encapsulation slightly?
**Trap:** Claiming Visitor makes both new elements and new operations easy—it explicitly trades element extensibility for operation extensibility.

**[Medium] Explain double dispatch and why Java needs `accept(visitor)` for it.**
Java uses single dispatch: calling `visitor.visit(item)` resolves `visitor`'s runtime class, but picks the `visit(...)` overload using `item`'s *compile-time* type (`Item`), not its runtime type (`PhysicalProduct`). Calling `item.accept(visitor)` first dispatches dynamically on `item`'s runtime type; inside `PhysicalProduct.accept`, `this` has compile-time type `PhysicalProduct`, so `visitor.visitPhysicalProduct(this)` dispatches dynamically on `visitor`'s runtime type.
**Cross-questions:** How does Java 21+ `sealed interface` + pattern-matching `switch` compare to Visitor? What is the Expression Problem?
**Trap:** Saying "method overloading in Java is dynamic dispatch"—overloading is resolved statically at compile time; overriding is dynamic at runtime.

**[Hard] Design an extensible AST traversal pipeline (`Eval`, `TypeCheck`, `PrettyPrint`, `CodeGen`) for a language whose expression node types may still grow via plugins.**
Classic GoF Visitor breaks if third-party plugins add new node types, because `ASTVisitor` hardcodes every subtype. Two production fixes exist: (1) **Acyclic Visitor**—define a degenerate marker `interface Visitor {}` and per-node interfaces (`AddNodeVisitor { visit(AddNode) }`); `AddNode.accept(v)` checks `if (v instanceof AddNodeVisitor av) av.visit(this)`, letting plugins add new node types without editing a monolithic visitor interface (trading one `instanceof` for decoupled extensibility); or (2) in **Java 21+** with a closed core AST, replace `accept` boilerplate with `sealed interface Expr` + exhaustive pattern-matching `switch` so the compiler verifies every operation covers every node type.
**Cross-questions:** How do you avoid stack overflow on a 50,000-node AST? How do you pass inherited attributes down and synthesized results up in a visitor?
**Trap:** Writing `switch` over an unsealed hierarchy without compiler exhaustiveness, reintroducing the exact runtime bug Visitor was meant to prevent.

## 7. Takeaways & Connections

- Visitor optimizes the **Expression Problem** for **new operations** over a **stable element hierarchy** via **double dispatch** (`item.accept(visitor)` -> `visitor.visitX(this)`).
- Never use Visitor when element types change frequently; prefer standard OOP polymorphism, Acyclic Visitor, or Java 21+ `sealed` pattern matching.
- Pair with [Composite](../02-structural/composite-pattern.md) and [Interpreter](interpreter-pattern.md) for multi-pass AST processing (`eval`, `print`, `typeCheck`).
- Sibling behavioral patterns: [Iterator](iterator-pattern.md), [Interpreter](interpreter-pattern.md), [Strategy](strategy-pattern.md), [Command](command-pattern.md), [State](state-pattern.md), [Observer](observer-pattern.md), [Mediator](mediator-pattern.md), [Chain of Responsibility](chain-of-responsibility.md), [Memento](memento-pattern.md), [Template Method](template-method-pattern.md).
- Principles: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md); framework: [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Book notes: [Visitor (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/10-visitor.md) and the [behavioral overview](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/00-behavioral-overview.md).
- Applied in: [Design a Search Engine](../../06-problems/04-advanced-niche/27-design-search-engine.md).
