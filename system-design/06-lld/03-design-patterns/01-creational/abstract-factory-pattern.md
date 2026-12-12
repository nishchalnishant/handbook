---
module: "System Design / Low-Level Design"
topic: "Abstract Factory Pattern"
subtopic: "Creating families of related objects with guaranteed family consistency"
prerequisites: ["factory-pattern.md", "../../02-solid-principles/02-open-closed.md", "../../02-solid-principles/05-dependency-inversion.md"]
difficulty: "intermediate"
tags: ["06-lld", "design-patterns", "creational", "abstract-factory", "dip"]
status: "unread"
---

# Abstract Factory Pattern

```mermaid
classDiagram
    class RegionFactory {
        <<interface>>
        +createPaymentGateway(String gatewayType) PaymentGateway
        +createInvoice() Invoice
    }
    class IndiaFactory {
        +createPaymentGateway(String gatewayType) PaymentGateway
        +createInvoice() Invoice
    }
    class USFactory {
        +createPaymentGateway(String gatewayType) PaymentGateway
        +createInvoice() Invoice
    }
    class PaymentGateway {
        <<interface>>
        +processPayment(double amount)
    }
    class Invoice {
        <<interface>>
        +generateInvoice()
    }
    class CheckoutService {
        -PaymentGateway paymentGateway
        -Invoice invoice
        +completeOrder(double amount)
    }
    RegionFactory <|.. IndiaFactory
    RegionFactory <|.. USFactory
    PaymentGateway <|.. RazorpayGateway
    PaymentGateway <|.. PayUGateway
    PaymentGateway <|.. PayPalGateway
    PaymentGateway <|.. StripeGateway
    Invoice <|.. GSTInvoice
    Invoice <|.. USInvoice
    IndiaFactory ..> RazorpayGateway : "creates"
    IndiaFactory ..> GSTInvoice : "creates"
    USFactory ..> PayPalGateway : "creates"
    USFactory ..> USInvoice : "creates"
    CheckoutService --> PaymentGateway : "uses"
    CheckoutService --> Invoice : "uses"
    CheckoutService ..> RegionFactory : "depends on"
```

## 1. The Problem & Intuition

Suppose your e-commerce platform operates in both India and the US. India orders process INR payments through Razorpay or PayU and require a GST invoice; US orders process USD payments through PayPal or Stripe and require a US-norm invoice. The first instinct inside `CheckoutService` is to branch on region and gateway strings:

```java
class CheckoutService {
    private final String region;
    private final String gatewayType;

    CheckoutService(String region, String gatewayType) {
        this.region = region;
        this.gatewayType = gatewayType;
    }

    void checkOut(double amount) {
        PaymentGateway gateway;
        Invoice invoice;
        if (region.equals("IN")) {
            gateway = gatewayType.equals("razorpay") ? new RazorpayGateway() : new PayUGateway();
            invoice = new GSTInvoice();
        } else if (region.equals("US")) {
            gateway = gatewayType.equals("paypal") ? new PayPalGateway() : new StripeGateway();
            invoice = new USInvoice();
        } else {
            throw new IllegalArgumentException("Unknown region: " + region);
        }
        gateway.processPayment(amount);
        invoice.generateInvoice();
    }
}
```

Four problems appear immediately as regions and products grow:

1. **Silent family mismatch.** Nothing stops a developer from pairing `RazorpayGateway` (INR) with `USInvoice`, or in a UI toolkit pairing a `MacButton` with a `WinCheckbox`. The code compiles and fails only as a subtle business or rendering bug.
2. **Open/Closed violation.** Supporting Europe (SEPA + VAT invoice) forces edits inside `CheckoutService`, risking regressions in India and US paths.
3. **Tight coupling to concrete classes.** `CheckoutService` must import and know the constructor of every gateway and invoice across all countries.
4. **Untestable wiring.** You cannot inject a stubbed payment-plus-invoice pair for unit tests without altering the branching logic.

The constraint that solves all four is **family consistency**: group the creation of related products behind a single factory interface (`RegionFactory`), and let `CheckoutService` talk only to that abstraction. The mental model is shopping at IKEA versus Ashley Furniture—each store produces a matched set of chairs, tables, and sofas in one cohesive style, so you never assemble a room from incompatible halves.

## 2. First-Principles Mechanics

Abstract Factory provides an interface for creating **families of related or dependent objects** without specifying their concrete classes.

### Participants

- **Abstract Factory (`RegionFactory`, `GUIFactory`)**: declares creation methods for each product in the family (`createPaymentGateway()`, `createInvoice()`).
- **Concrete Factories (`IndiaFactory`, `USFactory`)**: each implements the full set of creation methods for one coherent family, guaranteeing that every object returned belongs together.
- **Abstract Products (`PaymentGateway`, `Invoice`)**: interfaces the client operates on.
- **Concrete Products (`RazorpayGateway`, `GSTInvoice`, `PayPalGateway`, `USInvoice`)**: region- or platform-specific implementations returned by their matching concrete factory.
- **Client (`CheckoutService`)**: receives a `RegionFactory` via dependency injection and depends solely on the factory and product interfaces.

In Java, each family is modeled as an `interface`, and each creation method inside a concrete factory is often implemented as a [Factory Method](factory-pattern.md). The JDK uses this pattern in `javax.xml.parsers.DocumentBuilderFactory.newInstance()` and `javax.xml.transform.TransformerFactory.newInstance()`, where a factory returns a consistent parser/transformer implementation family for the runtime platform.

### Abstract Factory vs. Factory Method and Neighbors

| Pattern | Scope of creation | Selection mechanism | Adding a new family/variant | Adding a new product type |
|---|---|---|---|---|
| Direct `new` in caller | Concrete single objects | Inline `if/else` | Edits every caller | Edits every caller |
| Simple Factory | One product interface | Static `create(type)` switch | Edits factory switch | New factory |
| [Factory Method](factory-pattern.md) | One product per creator | Subclass overrides `createX()` | New creator subclass (OCP clean) | Separate creator hierarchy |
| **Abstract Factory** | **Matched family of $N$ products** | Concrete factory object injected | **New factory class (OCP clean)** | **Edits interface + every concrete factory** |

That last column exposes the fundamental trade-off of Abstract Factory: it makes adding **new families** (e.g., `EUFactory`, `AUFactory`) trivial with zero changes to `CheckoutService`, at the cost of making it expensive to add a **new product dimension** (e.g., `createReceipt()`), which requires updating the `RegionFactory` interface and every existing concrete factory.

## 3. Worked Numerical / Trace Example

Consider a system with **2 regions** (`IN`, `US`) and **2 product types** (`PaymentGateway`, `Invoice`), tracing two checkouts and then measuring the blast radius of two different requirements.

### Execution trace

1. **India order:** `new CheckoutService(new IndiaFactory(), "razorpay")`
   - `CheckoutService` calls `factory.createPaymentGateway("razorpay")` $\rightarrow$ `IndiaFactory` returns `RazorpayGateway` (typed as `PaymentGateway`).
   - `CheckoutService` calls `factory.createInvoice()` $\rightarrow$ `IndiaFactory` returns `GSTInvoice` (typed as `Invoice`).
   - `completeOrder(1999.0)` prints:
     - `Processing INR payment via Razorpay: 1999.0`
     - `Generating GST Invoice for India.`
2. **US order:** `new CheckoutService(new USFactory(), "paypal")`
   - `CheckoutService` calls `factory.createPaymentGateway("paypal")` $\rightarrow$ `PayPalGateway`.
   - `CheckoutService` calls `factory.createInvoice()` $\rightarrow$ `USInvoice`.
   - `completeOrder(49.99)` prints:
     - `Processing USD payment via PayPal: 49.99`
     - `Generating Invoice as per US norms.`

Notice that `CheckoutService` contains zero `if` statements on region and zero imports of `RazorpayGateway`, `GSTInvoice`, `PayPalGateway`, or `USInvoice`.

### Change-impact math (when requirements evolve)

| Change request | Inline `if/else` | Abstract Factory | Verdict |
|---|---|---|---|
| Add 3rd family: `EU` (`SEPA` + `VATInvoice`) | Edit `CheckoutService` (new `else if` branch) | Add 1 `EUFactory` + 2 product classes; **0 existing files edited** | Abstract Factory wins |
| Add 3rd product: `TaxCalculator` across 5 regions | Edit all 5 branches in `CheckoutService` | Edit `RegionFactory` + **all 5 concrete factories** + 5 product classes | Expensive in both; Abstract Factory shows rigidity |

## 4. Minimal Code / Config / Execution Pattern

### Java: Multi-region checkout

```java
// Abstract Products
interface PaymentGateway {
    void processPayment(double amount);
}

interface Invoice {
    void generateInvoice();
}

// India Product Family
class RazorpayGateway implements PaymentGateway {
    public void processPayment(double amount) {
        System.out.println("Processing INR payment via Razorpay: " + amount);
    }
}

class PayUGateway implements PaymentGateway {
    public void processPayment(double amount) {
        System.out.println("Processing INR payment via PayU: " + amount);
    }
}

class GSTInvoice implements Invoice {
    public void generateInvoice() {
        System.out.println("Generating GST Invoice for India.");
    }
}

// US Product Family
class PayPalGateway implements PaymentGateway {
    public void processPayment(double amount) {
        System.out.println("Processing USD payment via PayPal: " + amount);
    }
}

class StripeGateway implements PaymentGateway {
    public void processPayment(double amount) {
        System.out.println("Processing USD payment via Stripe: " + amount);
    }
}

class USInvoice implements Invoice {
    public void generateInvoice() {
        System.out.println("Generating Invoice as per US norms.");
    }
}

// Abstract Factory
interface RegionFactory {
    PaymentGateway createPaymentGateway(String gatewayType);
    Invoice createInvoice();
}

// Concrete Factories — each guarantees a matched family
class IndiaFactory implements RegionFactory {
    public PaymentGateway createPaymentGateway(String gatewayType) {
        if ("razorpay".equals(gatewayType)) {
            return new RazorpayGateway();
        }
        if ("payu".equals(gatewayType)) {
            return new PayUGateway();
        }
        throw new IllegalArgumentException("Unsupported gateway for India: " + gatewayType);
    }

    public Invoice createInvoice() {
        return new GSTInvoice();
    }
}

class USFactory implements RegionFactory {
    public PaymentGateway createPaymentGateway(String gatewayType) {
        if ("paypal".equals(gatewayType)) {
            return new PayPalGateway();
        }
        if ("stripe".equals(gatewayType)) {
            return new StripeGateway();
        }
        throw new IllegalArgumentException("Unsupported gateway for US: " + gatewayType);
    }

    public Invoice createInvoice() {
        return new USInvoice();
    }
}

// Client — depends only on interfaces
class CheckoutService {
    private final PaymentGateway paymentGateway;
    private final Invoice invoice;

    CheckoutService(RegionFactory factory, String gatewayType) {
        this.paymentGateway = factory.createPaymentGateway(gatewayType);
        this.invoice = factory.createInvoice();
    }

    void completeOrder(double amount) {
        paymentGateway.processPayment(amount);
        invoice.generateInvoice();
    }
}

public class Main {
    public static void main(String[] args) {
        CheckoutService indiaCheckout = new CheckoutService(new IndiaFactory(), "razorpay");
        indiaCheckout.completeOrder(1999.0);

        CheckoutService usCheckout = new CheckoutService(new USFactory(), "paypal");
        usCheckout.completeOrder(49.99);
    }
}
```

### Python 3.9 equivalent (`Protocol` + dependency injection)

```python
from typing import Protocol


class PaymentGateway(Protocol):
    def process_payment(self, amount: float) -> None: ...


class Invoice(Protocol):
    def generate_invoice(self) -> None: ...


class RegionFactory(Protocol):
    def create_payment_gateway(self, gateway_type: str) -> PaymentGateway: ...
    def create_invoice(self) -> Invoice: ...


class RazorpayGateway:
    def process_payment(self, amount: float) -> None:
        print(f"Processing INR via Razorpay: {amount}")


class GSTInvoice:
    def generate_invoice(self) -> None:
        print("Generating GST Invoice for India.")


class StripeGateway:
    def process_payment(self, amount: float) -> None:
        print(f"Processing USD via Stripe: {amount}")


class USInvoice:
    def generate_invoice(self) -> None:
        print("Generating Invoice as per US norms.")


class IndiaFactory:
    def create_payment_gateway(self, gateway_type: str) -> PaymentGateway:
        if gateway_type == "razorpay":
            return RazorpayGateway()
        raise ValueError(f"Unsupported India gateway: {gateway_type}")

    def create_invoice(self) -> Invoice:
        return GSTInvoice()


class USFactory:
    def create_payment_gateway(self, gateway_type: str) -> PaymentGateway:
        if gateway_type == "stripe":
            return StripeGateway()
        raise ValueError(f"Unsupported US gateway: {gateway_type}")

    def create_invoice(self) -> Invoice:
        return USInvoice()


class CheckoutService:
    def __init__(self, factory: RegionFactory, gateway_type: str) -> None:
        self.gateway = factory.create_payment_gateway(gateway_type)
        self.invoice = factory.create_invoice()

    def complete_order(self, amount: float) -> None:
        self.gateway.process_payment(amount)
        self.invoice.generate_invoice()


CheckoutService(IndiaFactory(), "razorpay").complete_order(1999.0)
CheckoutService(USFactory(), "stripe").complete_order(49.99)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Mixing product families | `RazorpayGateway` paired with `USInvoice` | Caller instantiates one product directly instead of using the factory | Route every product in the family through the same `RegionFactory` instance |
| Adding new product breaks all factories | Adding `createReceipt()` forces edits across 10 concrete factories | Abstract Factory fixes the product set at interface compile time | Keep families small and cohesive; split unrelated products into separate factories |
| God-factory bloat | One `AppFactory` has 15 unrelated `createX()` methods | Treating Abstract Factory as a service locator | Group only products that *must* vary together under one factory interface |
| Selection logic leaks back to caller | `if (region.equals("IN"))` repeated in multiple controllers | Factory selection not centralized at composition root | Select the concrete factory once at startup / DI container configuration |
| Over-engineering a single product | `ButtonFactory` with only `createButton()` | Only one product exists—no family constraint | Use [Factory Method](factory-pattern.md) or a simple registry |
| Stringly-typed sub-selection | `"RazorPay"` typo fails at runtime inside `IndiaFactory` | Free-form `String gatewayType` parameter | Pass a typed `enum` (e.g., `IndiaGateway.RAZORPAY`) or dedicated factory method |

**What breaks first in practice:** Product-dimension creep. Teams adopt Abstract Factory for 2 products across 3 themes or regions, then keep adding tangential methods (`createLogger()`, `createValidator()`, `createNotifier()`) until every concrete factory becomes a bloated catch-all and adding a new test mock requires stubbing 12 methods. When products do not strictly depend on each other for compatibility, split them into independent single-product factories or inject them individually via DI.

### Versus the nearest pattern, and when not to use it

The nearest neighbour is Factory Method: it varies one product through subclassing, while Abstract Factory varies a whole family through composition. If you only ever have one product axis, the extra factory interface is ceremony. Skip Abstract Factory when there is a single product type, when families will never be swapped at runtime or wiring time, or when new product kinds (a fourth member of the family) are likely, because adding one forces a change to the factory interface and every concrete factory. A plain DI-wired set of collaborators is usually enough for two or three regions.

## 6. Interview Angles

**[Easy] What is the difference between Factory Method and Abstract Factory?**
Factory Method creates **one** product and lets subclasses decide which concrete class to instantiate (via inheritance). Abstract Factory creates a **family of related products** (`PaymentGateway` + `Invoice`, or `Button` + `Checkbox`) through an injected factory object (via composition), guaranteeing that all products from that factory are compatible with one another.

**Cross-questions:** Can an Abstract Factory use Factory Methods internally? When is Abstract Factory overkill?
**Trap:** Saying Abstract Factory "just creates more objects." The defining reason it exists is enforcing **family consistency** so incompatible variants cannot be mixed.

**[Medium] When would you choose Abstract Factory in an LLD interview?**
Whenever requirements specify multiple cohesive environments, themes, or regions where components must match—such as a cross-platform UI toolkit (`MacFactory` vs `WinFactory`), dark/light theme components, or multi-country checkout (`IndiaFactory` vs `USFactory`). It lets you swap an entire product suite at wiring time without touching business services.

**Cross-questions:** Where is the concrete factory (`IndiaFactory` vs `USFactory`) chosen? How do you unit test `CheckoutService`?
**Trap:** Putting `if (region == "IN")` inside `CheckoutService` alongside the factory—factory selection belongs at the application boundary or DI config.

**[Hard] Your `RegionFactory` already has 6 regional implementations (`IN`, `US`, `EU`, `UK`, `SG`, `JP`). Product now asks for a new `TaxCalculator` in some regions and region-specific `FraudChecker` only in `US` and `EU`. How do you evolve the design?**
Adding `createTaxCalculator()` and `createFraudChecker()` to `RegionFactory` forces edits across all 6 factories and creates no-op/null hacks where a feature doesn't apply (Interface Segregation violation). Instead, keep `RegionFactory` strictly for universally coupled products, split optional capabilities into separate capability interfaces (or a `CapabilityRegistry` keyed by region), and provide default/no-op implementations via composition rather than inflating one monolithic factory.

**Cross-questions:** How does Interface Segregation (ISP) apply to Abstract Factory? Would a DI container replace Abstract Factory here?
**Trap:** Returning `null` or throwing `UnsupportedOperationException` from `IndiaFactory.createFraudChecker()`, which violates Liskov Substitution and forces `null` checks in callers.

## 7. Takeaways & Connections

- Abstract Factory enforces **family consistency**: products created by one factory (`IndiaFactory` $\rightarrow$ `RazorpayGateway` + `GSTInvoice`) are guaranteed to belong together.
- It optimizes for **adding new families** (zero edits to clients) at the expense of **adding new product types** (edits to the factory interface and every concrete factory).
- Prefer composition + Dependency Inversion: inject `RegionFactory` at the application root so domain services never import concrete implementations.
- Sibling creational patterns: [Factory Pattern](factory-pattern.md) (single product), [Builder Pattern](builder-pattern.md) (many optional parameters), [Prototype Pattern](prototype-pattern.md) (cloning costly pre-built objects), [Singleton Pattern](singleton.md) (single shared instance).
- Principle backing: [Open/Closed Principle](../../02-solid-principles/02-open-closed.md), [Interface Segregation](../../02-solid-principles/04-interface-segregation.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md).
- Methodology & overview: [Creational Patterns Overview](README.md), [Spotting the Pattern](../../00-methodology/05-spotting-the-pattern.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Condensed book notes: [Abstract Factory (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/04-creational/02-abstract-factory.md).
