---
module: "System Design / Low-Level Design"
topic: "Template Method Pattern"
subtopic: "Fixed algorithm skeleton in a base class with abstract steps and optional hooks; Hollywood Principle"
prerequisites: ["../../02-solid-principles/02-open-closed.md", "../../02-solid-principles/03-liskov-substitution.md"]
difficulty: "beginner"
tags: ["lld", "design-patterns", "behavioral", "template-method", "inheritance", "java"]
status: "unread"
---

# Template Method Pattern

```mermaid
classDiagram
    class NotificationSender {
        <<abstract>>
        +send(String to, String rawMessage) void
        #rateLimitCheck(String to) void
        #validateRecipient(String to) void
        #formatMessage(String message) String
        #composeMessage(String formatted)* String
        #sendMessage(String to, String message)* void
        #postSendAnalytics(String to) void
    }
    class EmailNotification {
        #composeMessage(String formatted) String
        #sendMessage(String to, String message) void
    }
    class SMSNotification {
        #composeMessage(String formatted) String
        #sendMessage(String to, String message) void
        #postSendAnalytics(String to) void
    }
    NotificationSender <|-- EmailNotification
    NotificationSender <|-- SMSNotification
```

## 1. The Problem & Intuition

The [Open/Closed Principle](../../02-solid-principles/02-open-closed.md) says new behavior should arrive as new code, not as edits to old code. Template Method is the inheritance-based way to get that when many variants share one workflow.

You are building a notification service supporting Email and SMS. Every send follows the exact same workflow: check rate limit -> validate recipient -> trim/format message -> write audit log -> compose payload -> dispatch -> record analytics. Only payload composition, delivery transport, and optional custom analytics differ. The copy-paste implementation duplicates the workflow in every sender class:

```java
class EmailNotification {
    void send(String to, String raw) {
        rateLimitCheck(to);
        validate(to);
        String formatted = raw.strip();
        auditLog(to, formatted);
        String body = "<html><body>" + formatted + "</body></html>"; // differs
        smtpSend(to, body);                                          // differs
        defaultAnalytics(to);
    }
}

class SMSNotification {
    void send(String to, String raw) {
        rateLimitCheck(to);
        validate(to);
        String formatted = raw.strip();
        auditLog(to, formatted);
        String body = "[SMS] " + formatted;                         // differs
        twilioSend(to, body);                                        // differs
        customSmsAnalytics(to);                                      // optional hook
    }
}
```

Three things break as channels (`Push`, `Slack`, `WhatsApp`) are added. Shared boilerplate (rate limiting, formatting, audit logging) is duplicated across every class (DRY violation). Adding a mandatory security check requires editing every sender class, violating Open/Closed. Worst of all, **silent workflow drift** happens: a developer adds a compliance audit step to `EmailNotification` and forgets `SMSNotification`, causing inconsistent behavior in production.

The constraint is that **the sequence of steps must be locked in one place while letting subclasses customize specific steps**. The **Template Method** pattern defines the invariant algorithm skeleton in a `final` base-class method, delegating variable steps to `abstract` primitives and optional `protected` hooks. Mental model: a baking recipe. Preheat -> mix -> bake -> cool never reorders; Chocolate and Vanilla subclasses only change what goes into the mixing step.

## 2. First-Principles Mechanics

Four kinds of methods live in the abstract base class:

| Method Type | Modifier | Purpose | Example |
|---|---|---|---|
| **Template Method** | `final` (non-overridable) | Locks the invariant step sequence | `final void send(to, raw)` |
| **Concrete Operation** | `protected` / `private` | Shared fixed steps inherited unchanged | `rateLimitCheck()`, `preSendAuditLog()` |
| **Primitive Operation** | `abstract` | Required varying steps subclasses *must* implement | `composeMessage()`, `sendMessage()` |
| **Hook** | `protected` (default body / no-op) | Optional extension points subclasses *may* override | `postSendAnalytics()` |

This embodies the **Hollywood Principle** (*"Don't call us, we'll call you"*): the framework/superclass owns control flow and invokes subclass hooks at defined points, rather than subclasses orchestrating calls upward. Standard JDK and framework examples include `AbstractList` / `AbstractMap` (implement `get`/`size`, get `iterator`/`contains` free), `java.io.InputStream.read(byte[])` delegating to abstract `read()`, `HttpServlet.service()` dispatching to `doGet`/`doPost`, and Spring's `JdbcTemplate` (which modernizes the pattern using functional callbacks instead of subclassing).

### Template Method versus its neighbours

| Pattern | Mechanism | Granularity of change | Runtime swappable? | Best when |
|---|---|---|---|---|
| **Template Method** | Inheritance (`abstract` base + subclasses) | Specific steps inside a fixed skeleton | No (bound at compile time) | Workflow sequence is invariant and shared steps dominate |
| **[Strategy](strategy-pattern.md)** | Composition (injected interface/lambda) | Entire algorithm (or plugged callbacks) | Yes | Algorithm must swap at runtime or multiple steps vary independently |
| **[Factory Method](../01-creational/factory-pattern.md)** | Inheritance | Single object-creation step inside a template | No | Base workflow needs subclasses to instantiate a product |
| **[Builder](../01-creational/builder-pattern.md)** | Composition (Director + Builder) | Step-by-step construction of complex objects | Yes (swap builder) | Constructing multi-part immutable objects |

Note the modern Java/Python evolution: **callback-based Template Method** (like Spring `JdbcTemplate.execute(sql, rowMapper)`). The outer resource-acquire -> execute -> close skeleton stays fixed in one class, while the varying step arrives as a lambda/[Strategy](strategy-pattern.md) instead of requiring a new subclass.

### When not to use it

Skip Template Method when the variants share only one or two steps (the skeleton is then too thin to justify a hierarchy), when the variation must change at runtime (a subclass is chosen at construction and cannot be swapped), or when the language lets you pass a function (Python and modern Java lambdas make a callback parameter lighter than a subclass). It is also a poor fit when subclasses need to skip or reorder steps: that means the skeleton is not actually invariant, and `final` will fight you. Because subclasses depend on the base class's call order, a change to that order can break them silently, which is the fragile-base-class problem in the failure table below.

## 3. Worked Numerical / Trace Example

Step-by-step execution trace of `emailSender.send("john@example.com", "  Welcome!  ")` vs `smsSender.send("9876543210", "  OTP 4567  ")`:

| Step | Method called | Email execution owner | SMS execution owner | Output / Effect |
|---|---|---|---|---|
| 1 | `rateLimitCheck(to)` | `NotificationSender` (base) | `NotificationSender` (base) | Shared check runs identically |
| 2 | `validateRecipient(to)` | `NotificationSender` (base) | `NotificationSender` (base) | Shared validation runs |
| 3 | `formatMessage(raw)` | `NotificationSender` (base) | `NotificationSender` (base) | Trimmed to `"Welcome!"` / `"OTP 4567"` |
| 4 | `preSendAuditLog(...)` | `NotificationSender` (base) | `NotificationSender` (base) | Audit written before send |
| 5 | `composeMessage(fmt)` | `EmailNotification` (override) | `SMSNotification` (override) | HTML vs `[SMS] OTP 4567` |
| 6 | `sendMessage(to, msg)` | `EmailNotification` (override) | `SMSNotification` (override) | SMTP vs SMS dispatch |
| 7 | `postSendAnalytics(to)` | `NotificationSender` (default hook) | `SMSNotification` (hook override) | Default vs custom SMS metrics |

**Duplication math:** If the shared skeleton (steps 1-4 + 7) takes `80` lines and each channel's specific logic (steps 5-6) takes `20` lines, supporting `6` channels via copy-paste requires `6 * (80 + 20) = 600` lines, and every shared change touches `6` files. Template Method reduces this to `80 + (6 * 20) = 200` lines—a **67% reduction** with a single source of truth for step ordering.

## 4. Minimal Code / Config / Execution Pattern

Java implementation showing `final` template method, shared steps, `abstract` primitive steps, and an optional hook—plus a brief `JdbcTemplate`-style callback alternative:

```java
abstract class NotificationSender {
    // Template method: final locks the workflow sequence
    public final void send(String to, String rawMessage) {
        rateLimitCheck(to);
        validateRecipient(to);
        String formatted = formatMessage(rawMessage);
        preSendAuditLog(to, formatted);

        String composed = composeMessage(formatted);
        sendMessage(to, composed);

        postSendAnalytics(to);
    }

    protected void rateLimitCheck(String to) {
        System.out.println("Checking rate limits for: " + to);
    }

    protected void validateRecipient(String to) {
        if (to == null || to.isBlank()) {
            throw new IllegalArgumentException("Recipient cannot be blank");
        }
    }

    protected String formatMessage(String message) {
        return message.strip();
    }

    protected void preSendAuditLog(String to, String formatted) {
        System.out.println("Audit log: sending to " + to);
    }

    protected abstract String composeMessage(String formattedMessage);
    protected abstract void sendMessage(String to, String message);

    // Optional hook with default behavior
    protected void postSendAnalytics(String to) {
        System.out.println("Default analytics recorded for: " + to);
    }
}

class EmailNotification extends NotificationSender {
    @Override
    protected String composeMessage(String formatted) {
        return "<html><body><p>" + formatted + "</p></body></html>";
    }

    @Override
    protected void sendMessage(String to, String message) {
        System.out.println("Sending EMAIL to " + to + ": " + message);
    }
}

class SMSNotification extends NotificationSender {
    @Override
    protected String composeMessage(String formatted) {
        return "[SMS] " + formatted;
    }

    @Override
    protected void sendMessage(String to, String message) {
        System.out.println("Sending SMS to " + to + ": " + message);
    }

    @Override
    protected void postSendAnalytics(String to) {
        System.out.println("Custom SMS delivery analytics for: " + to);
    }
}

public class Main {
    public static void main(String[] args) {
        NotificationSender email = new EmailNotification();
        email.send("john@example.com", "  Welcome aboard!  ");

        System.out.println();

        NotificationSender sms = new SMSNotification();
        sms.send("9876543210", "  Your OTP is 4567.  ");
    }
}
```

Python equivalent using `abc.ABC`, `@abstractmethod`, and `typing.final` to signal that `send()` is the locked template method:

```python
from abc import ABC, abstractmethod
from typing import final


class NotificationSender(ABC):
    @final
    def send(self, recipient: str, raw_message: str) -> str:
        self._rate_limit_check(recipient)
        self._validate(recipient)
        formatted = self._format(raw_message)
        composed = self.compose_message(formatted)
        delivery = self.send_message(recipient, composed)
        self.post_send_analytics(recipient)
        return delivery

    def _rate_limit_check(self, recipient: str) -> None:
        if not recipient:
            raise ValueError("Empty recipient")

    def _validate(self, recipient: str) -> None:
        if len(recipient) < 3:
            raise ValueError(f"Invalid recipient: {recipient}")

    def _format(self, message: str) -> str:
        return message.strip()

    @abstractmethod
    def compose_message(self, formatted: str) -> str: ...

    @abstractmethod
    def send_message(self, recipient: str, payload: str) -> str: ...

    def post_send_analytics(self, recipient: str) -> None:
        pass  # optional hook


class EmailNotification(NotificationSender):
    def compose_message(self, formatted: str) -> str:
        return f"<p>{formatted}</p>"

    def send_message(self, recipient: str, payload: str) -> str:
        return f"EMAIL->{recipient}: {payload}"


class SMSNotification(NotificationSender):
    def compose_message(self, formatted: str) -> str:
        return f"[SMS] {formatted}"

    def send_message(self, recipient: str, payload: str) -> str:
        return f"SMS->{recipient}: {payload}"

    def post_send_analytics(self, recipient: str) -> None:
        print(f"SMS analytics recorded for {recipient}")


print(EmailNotification().send("john@example.com", "  Welcome!  "))
print(SMSNotification().send("9876543210", "  OTP 4567  "))
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Non-`final` template method** | Subclass overrides `send()` and skips `rateLimitCheck()` | Template method lacked `final`, letting children alter step order | Mark template method `final` (`@final` + type checker in Python) |
| **Liskov Substitution violation** | Subclass throws `UnsupportedOperationException` on an abstract step | Base class forced a step not applicable to all subclasses | Convert non-universal steps into optional hooks or split via [Strategy](strategy-pattern.md); see [LSP](../../02-solid-principles/03-liskov-substitution.md) |
| **Combinatorial subclass explosion** | 3 varying steps $\times$ 3 variants = 27 subclasses | Using inheritance across orthogonal axes | Replace subclass overrides with injected Strategy/callback parameters |
| **Fragile base class** | Adding a new `abstract` method breaks every existing subclass | Rigid compile-time inheritance coupling | Add new extension points as non-abstract hooks with safe defaults |
| **Overridable call in constructor** | `NullPointerException` when base constructor calls an `abstract` hook | Subclass fields are not initialized yet during `super()` | Never invoke overridable methods inside a base constructor |

**What breaks first in practice:** **subclass explosion** when multiple independent dimensions vary (for example, `Format` $\times$ `Transport` $\times$ `RetryPolicy`) and **forgetting `final`** on the template method, allowing a subclass to quietly bypass validation or audit steps.

## 6. Interview Angles

**[Easy] What is the Template Method pattern, and why should the template method be `final`?**
It defines the invariant skeleton of an algorithm in an abstract base class while letting subclasses override specific abstract steps or optional hooks. Marking the template method `final` prevents subclasses from overriding and reordering or bypassing mandatory steps like rate limiting, validation, or resource cleanup.
**Cross-questions:** What is the difference between an abstract primitive step and a hook? Name two JDK examples.
**Trap:** Explaining inheritance in general without highlighting that the *superclass controls execution order* (Hollywood Principle).

**[Medium] Template Method vs Strategy: when do you switch from one to the other?**
Template Method uses **inheritance** at compile time to vary *steps* inside one fixed skeleton. Strategy uses **composition** at runtime to swap an *entire algorithm* (or individual plugged callbacks). Switch from Template Method to Strategy as soon as you need runtime switching, or when multiple steps vary independently so subclassing would create a combinatorial explosion.
**Cross-questions:** How does Spring's `JdbcTemplate` combine Template Method and Strategy? What is the Hollywood Principle?
**Trap:** Claiming Template Method is obsolete because of "composition over inheritance"—a `final` template method using injected functional callbacks gives you locked sequencing *and* compositional flexibility.

**[Hard] You inherited a `DataImporter` abstract class with 18 subclasses (`CsvS3Importer`, `JsonGcsImporter`, `CsvLocalImporter`...). Adding a new format or storage source multiplies classes. Refactor it without breaking the guaranteed `open -> validate -> parse -> persist -> close` pipeline.**
Separate the invariant workflow from the orthogonal axes using a **Strategy-backed Template**: keep `DataImporter.importData()` as a `final` concrete pipeline orchestrator that composes a `SourceReader` strategy (S3, GCS, Local), a `FormatParser` strategy (CSV, JSON, Parquet), and an optional `ImportListener` hook for metrics—guaranteeing `try/finally` resource cleanup in one place while collapsing $M \times N$ subclasses into $M + N$ composable components. Keep old subclass names as thin deprecated adapters if external callers still extend them.
**Cross-questions:** How do you preserve backward compatibility during migration? Where do `try-with-resources` and retries live in the refactored pipeline?
**Trap:** Replacing the base class with 18 independent Strategy classes that each re-implement `open -> validate -> close`, which reintroduces the original workflow duplication.

## 7. Takeaways & Connections

- Template Method locks an invariant workflow in a `final` base method while delegating variable steps to `abstract` primitives and optional `protected` hooks.
- Remember the **Hollywood Principle** (*"Don't call us, we'll call you"*) and always keep overridable calls out of constructors.
- When multiple steps vary independently or need runtime swapping, inject callbacks/[Strategy](strategy-pattern.md) objects into the template rather than multiplying subclasses.
- Sibling behavioral patterns: [Strategy](strategy-pattern.md), [State](state-pattern.md), [Command](command-pattern.md), [Chain of Responsibility](chain-of-responsibility.md), [Observer](observer-pattern.md), [Mediator](mediator-pattern.md), [Iterator](iterator-pattern.md), [Memento](memento-pattern.md), [Visitor](visitor-pattern.md), [Interpreter](interpreter-pattern.md).
- Book notes: [Template Method (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/09-template-method.md) and the [behavioral overview](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/00-behavioral-overview.md).
- Creational cousin: [Factory Method](../01-creational/factory-pattern.md) (specialization of Template Method), [Builder](../01-creational/builder-pattern.md).
- Principles: [Open/Closed](../../02-solid-principles/02-open-closed.md), [Liskov Substitution](../../02-solid-principles/03-liskov-substitution.md); method & framework: [Spotting the pattern](../../00-methodology/05-spotting-the-pattern.md), [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
