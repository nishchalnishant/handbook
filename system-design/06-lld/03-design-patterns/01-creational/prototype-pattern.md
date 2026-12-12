---
module: "System Design / Low-Level Design"
topic: "Prototype Pattern"
subtopic: "Cloning pre-configured objects efficiently and handling shallow vs deep copy"
prerequisites: ["factory-pattern.md"]
difficulty: "intermediate"
tags: ["06-lld", "design-patterns", "creational", "prototype", "deep-copy"]
status: "unread"
---

# Prototype Pattern

```mermaid
classDiagram
    class EmailTemplate {
        #String subject
        #String htmlBody
        #List~String~ attachments
        +EmailTemplate(EmailTemplate source)
        +cloneCopy() EmailTemplate
        +setPersonalization(String content)
        +send(String to)
    }
    class WelcomeEmail {
        +WelcomeEmail()
    }
    class DiscountEmail {
        +DiscountEmail()
    }
    class EmailTemplateRegistry {
        -Map~String, EmailTemplate~ templates
        +getTemplate(String key)$ EmailTemplate
    }
    EmailTemplate <|-- WelcomeEmail
    EmailTemplate <|-- DiscountEmail
    EmailTemplateRegistry o-- EmailTemplate : "stores prototypes"
    Main ..> EmailTemplateRegistry : "requests clone"
    Main ..> EmailTemplate : "customizes clone"
```

## 1. The Problem & Intuition

Imagine sending a marketing campaign of 10,000 `EmailTemplate` objects. Each email shares the same 50 KB HTML layout loaded from disk, parsed header configuration from `email.cfg`, and sender metadata queried from the database, differing only in `recipient` and a short personalization line. Constructing every instance with `new` repeats the heavy initialization 10,000 times:

```java
for (String user : users) {
    // Repeats disk I/O, config parsing, and DB query 10,000 times!
    EmailTemplate t = new EmailTemplate(user, "Hi " + user);
    t.send();
}
```

Three issues emerge immediately:

1. **Redundant initialization cost.** You pay the I/O, parsing, and DB latency on every instance even though 99% of the object's state is identical.
2. **Tight coupling to concrete construction.** Callers must know how to assemble the complex object (or invoke every subclass constructor directly), even when they only want "another one like that, with a different recipient."
3. **Copying encapsulated state.** If a caller receives an already-configured object through an interface, external code cannot read its `private` fields to duplicate it from scratch.

The constraint that solves all three is **pay the expensive setup once, store the configured instance as a prototype, and clone it cheaply when creating variants**. The mental model is a Word document template or cell mitosis: you craft formatting, headers, and styles once in a master template, then duplicate it and edit only the specific numbers or recipient line for each new report.

## 2. First-Principles Mechanics

Prototype delegates object creation to the object itself (or a copy constructor/factory), usually paired with a **Prototype Registry** that caches pre-initialized base instances by key.

### Participants

- **Prototype (`EmailTemplate`)**: declares a cloning contract (`cloneCopy()` or `clone()`) so callers can duplicate an instance without coupling to its concrete subclass.
- **Concrete Prototypes (`WelcomeEmail`, `DiscountEmail`)**: run the expensive initialization once in their primary constructor and know how to copy their own fields cleanly.
- **Prototype Registry (`EmailTemplateRegistry`)**: a `Map<String, EmailTemplate>` built once at startup. Calling `getTemplate("welcome")` looks up the prototype and **always returns a fresh copy**, never the original reference.

### Shallow Copy vs. Deep Copy (The Core Trap)

- **Shallow copy:** duplicates primitive fields (`int`, `boolean`) and copies **references** for object fields. Immutable fields like Java `String` are safe to share, but **mutable nested fields** (`List<String> attachments`, `Map<String, String> headers`) are shared between the prototype and every clone. Mutating `clone.attachments.add("coupon.pdf")` silently corrupts the prototype and every future clone.
- **Deep copy:** duplicates mutable nested objects recursively so the clone's mutable state is completely independent of the prototype.

### Java Idiom: Why `Object.clone()` Is Avoided in Production

Java's built-in `Cloneable` + `Object.clone()` is widely regarded as a flawed legacy API: `Cloneable` is an empty marker interface (it declares no `clone()` method), `Object.clone()` is `protected`, it throws a checked `CloneNotSupportedException`, it performs only a field-by-field shallow copy, and it **bypasses constructors** (breaking `final` field guarantees or object invariants). In modern Java, prefer a **copy constructor** (`public EmailTemplate(EmailTemplate other)`) or a static `copyOf(...)` factory method; if you implement `Cloneable`, make `clone()` `public`, call `super.clone()`, and manually deep-copy every mutable nested collection or object. Python avoids this friction with `copy.copy()` and `copy.deepcopy()` from the standard library.

| Creation Strategy | Setup cost per $N$ instances | Subclass coupling | Handles private state | Risk |
|---|---|---|---|---|
| Direct `new` in loop | $N \times C_{\text{init}}$ | High | N/A | Slow when initialization hits I/O, DB, or heavy parsing |
| [Factory Pattern](factory-pattern.md) | $N \times C_{\text{init}}$ (unless cached) | Low | N/A | Still rebuilds complex runtime state from scratch |
| Prototype (Shallow) | $1 \times C_{\text{init}} + N \times C_{\text{ptr}}$ | Low (via registry) | Yes | **Shared mutable nested objects corrupt original** |
| **Prototype (Deep / Copy Constructor)** | **$1 \times C_{\text{init}} + N \times C_{\text{deep}}$** | **Low (via registry)** | **Yes** | Must maintain deep-copy logic when new mutable fields are added; cycles need visited map |

## 3. Worked Numerical / Trace Example

### Cost trace: 10,000-email campaign

Suppose constructing one `EmailTemplate` from scratch takes **15 ms** (5 ms disk read for 50 KB HTML, 2 ms config parse, 8 ms DB query), whereas cloning an in-memory template (sharing immutable `htmlBody` string reference and copying a small `headers` map + `attachments` list) takes **0.002 ms** ($2\,\mu\text{s}$):

- **Without Prototype:** $10{,}000 \times 15\text{ ms} = 150{,}000\text{ ms} = \mathbf{150\text{ seconds}}$ (plus 10,000 DB queries).
- **With Prototype Registry:** $15\text{ ms (startup)} + 10{,}000 \times 0.002\text{ ms} = \mathbf{35\text{ ms}}$ total (~4,200x faster, and 1 DB query instead of 10,000).

### Memory & mutation trace: Shallow vs. Deep Copy

Suppose `WelcomeEmail` prototype `P` sits at address `0x100` with `attachments` pointing to `ArrayList@0x900` (`["guide.pdf"]`):

| Step | Action | Shallow `clone()` result | Deep copy constructor result |
|---|---|---|---|
| 1 | `e1 = Registry.get("welcome")` | `e1` at `0x200`; `e1.attachments` $\rightarrow$ **`0x900`** (shared!) | `e1` at `0x200`; `e1.attachments` $\rightarrow$ **`0xA00`** (new list `["guide.pdf"]`) |
| 2 | `e1.attachments.add("vip.pdf")` | `0x900` becomes `["guide.pdf", "vip.pdf"]` | `0xA00` becomes `["guide.pdf", "vip.pdf"]`; `0x900` unchanged |
| 3 | `e2 = Registry.get("welcome")` | `e2.attachments` $\rightarrow$ `0x900` — **Bob unexpectedly receives `vip.pdf`!** | `e2.attachments` $\rightarrow$ `0xB00` (`["guide.pdf"]`) — **isolated and clean** |

## 4. Minimal Code / Config / Execution Pattern

### Java: Prototype Registry with Copy Constructor (Deep Copy)

```java
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

abstract class EmailTemplate {
    protected String subject;
    protected String htmlBody;                // Immutable String: safe to share reference
    protected Map<String, String> headers;    // Mutable: must deep-copy
    protected List<String> attachments;       // Mutable: must deep-copy
    protected String personalization = "";

    protected EmailTemplate(String subject, String htmlBody,
                            Map<String, String> headers, List<String> attachments) {
        this.subject = subject;
        this.htmlBody = htmlBody;
        this.headers = new HashMap<>(headers);
        this.attachments = new ArrayList<>(attachments);
    }

    // Copy constructor avoids Cloneable pitfalls and guarantees deep copy of mutable fields
    protected EmailTemplate(EmailTemplate source) {
        this.subject = source.subject;
        this.htmlBody = source.htmlBody;
        this.headers = new HashMap<>(source.headers);
        this.attachments = new ArrayList<>(source.attachments);
        this.personalization = source.personalization;
    }

    public abstract EmailTemplate copy();

    public void setPersonalization(String text) { this.personalization = text; }
    public void addAttachment(String file) { this.attachments.add(file); }

    public void send(String to) {
        System.out.println("To=" + to + " | [" + subject + "] " + personalization
                + " | attachments=" + attachments);
    }
}

class WelcomeEmail extends EmailTemplate {
    public WelcomeEmail() {
        // Expensive disk/DB setup runs ONCE here
        super("Welcome!", "<html>...50KB...</html>",
              Map.of("From", "noreply@example.com"), List.of("guide.pdf"));
    }

    private WelcomeEmail(WelcomeEmail source) {
        super(source);
    }

    @Override
    public EmailTemplate copy() {
        return new WelcomeEmail(this);
    }
}

class DiscountEmail extends EmailTemplate {
    public DiscountEmail() {
        super("30% Off Today", "<html>...50KB...</html>",
              Map.of("From", "offers@example.com"), List.of());
    }

    private DiscountEmail(DiscountEmail source) {
        super(source);
    }

    @Override
    public EmailTemplate copy() {
        return new DiscountEmail(this);
    }
}

class EmailTemplateRegistry {
    private static final Map<String, EmailTemplate> TEMPLATES = new HashMap<>();

    static {
        TEMPLATES.put("welcome", new WelcomeEmail());
        TEMPLATES.put("discount", new DiscountEmail());
    }

    public static EmailTemplate getTemplate(String type) {
        EmailTemplate proto = TEMPLATES.get(type);
        if (proto == null) {
            throw new IllegalArgumentException("Unknown template: " + type);
        }
        return proto.copy(); // Always return a copy, never the original prototype
    }
}

public class Main {
    public static void main(String[] args) {
        EmailTemplate alice = EmailTemplateRegistry.getTemplate("welcome");
        alice.setPersonalization("Hi Alice!");
        alice.addAttachment("vip-voucher.pdf");
        alice.send("alice@example.com");

        EmailTemplate bob = EmailTemplateRegistry.getTemplate("welcome");
        bob.setPersonalization("Hi Bob!");
        bob.send("bob@example.com"); // Does NOT include vip-voucher.pdf
    }
}
```

### Python 3.9 equivalent (`copy.deepcopy` + Registry)

```python
import copy
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class EmailTemplate:
    subject: str
    html_body: str
    headers: Dict[str, str] = field(default_factory=dict)
    attachments: List[str] = field(default_factory=list)
    personalization: str = ""

    def clone(self) -> "EmailTemplate":
        return copy.deepcopy(self)

    def send(self, recipient: str) -> None:
        print(
            f"To={recipient} | [{self.subject}] {self.personalization} "
            f"| attachments={self.attachments}"
        )


class EmailTemplateRegistry:
    def __init__(self) -> None:
        self._prototypes: Dict[str, EmailTemplate] = {}

    def register(self, key: str, prototype: EmailTemplate) -> None:
        self._prototypes[key] = prototype

    def get(self, key: str) -> EmailTemplate:
        if key not in self._prototypes:
            raise KeyError(f"Unknown template: {key}")
        return self._prototypes[key].clone()


registry = EmailTemplateRegistry()
registry.register(
    "welcome",
    EmailTemplate(
        subject="Welcome!",
        html_body="<html>...50KB...</html>",
        headers={"From": "noreply@example.com"},
        attachments=["guide.pdf"],
    ),
)

alice = registry.get("welcome")
alice.personalization = "Hi Alice!"
alice.attachments.append("vip-voucher.pdf")
alice.send("alice@example.com")

bob = registry.get("welcome")
bob.personalization = "Hi Bob!"
bob.send("bob@example.com")
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Returning the prototype itself | Mutating `e1` changes `e2` and all future lookups | Registry returns `TEMPLATES.get(type)` directly without cloning | Always call `proto.copy()` / `.clone()` inside the registry getter |
| Shallow copy on mutable nested objects | `e1.attachments.add(...)` leaks into `e2` | Using default `super.clone()` or `copy.copy()` on objects holding lists/maps | Deep-copy mutable fields in a copy constructor or `copy.deepcopy()` |
| Circular references during deep clone | `StackOverflowError` (Java) or infinite recursion | Object graph `A -> B -> A` cloned naively | Track cloned nodes in an `IdentityHashMap<Object, Object>` (Python `deepcopy` handles `memo` automatically) |
| Java `Cloneable` constructor bypass | `final` fields or invariant checks skipped; checked exception clutter | Implementing `java.lang.Cloneable` and calling `super.clone()` | Prefer a copy constructor `new Foo(other)` or static `copyOf` factory |
| Shared `50 MB` payload duplicated needlessly | Heap explodes when cloning 10,000 instances | Blindly deep-copying *immutable* blobs like `htmlBody` or read-only textures | Share immutable state (Flyweight style) and deep-copy only mutable fields |
| Prototype for cheap objects | Boilerplate `copy()` on a 2-field POJO | Pattern applied where constructor takes nanoseconds | Use `new` or a simple factory until creation cost is measurably expensive |

**What breaks first in practice:** Half-deep copies when a class evolves. Version 1 of `EmailTemplate` has only `String` fields, so `super.clone()` works cleanly; six months later someone adds `List<String> attachments` or `Metadata config` and forgets to update `clone()` / the copy constructor. Adding a unit test that mutates every collection on a clone and asserts the prototype remained unchanged catches this immediately.

### Versus the nearest pattern, and when not to use it

Prototype is the creational pattern closest to Factory, but a factory builds from scratch while a Prototype copies a configured instance, so it pays off only when construction is expensive (remote fetch, parsing, heavy initialization) or when the runtime configuration cannot be recreated from a class name. Do not use it for cheap objects (allocation plus a few fields is faster than a deep copy), for objects holding unclonable resources such as sockets, file handles or threads, or for graphs with cycles unless the copy logic tracks visited nodes. For immutable types, sharing the same instance (Flyweight) beats copying.

## 6. Interview Angles

**[Easy] When would you choose Prototype over a Factory or plain constructor?**
Choose Prototype when creating an object from scratch is expensive (DB lookups, file I/O, heavy parsing, complex runtime graph assembly) and you need many similar instances with minor per-instance edits—or when you need to copy an object at runtime knowing only its interface, without coupling to its concrete class.

**Cross-questions:** Give two real-world examples (game enemy spawners, email/document templates, pre-warmed config objects). When is Prototype overkill?
**Trap:** Using Prototype for trivial value objects; copying takes almost as long as `new` while adding cloning bugs.

**[Medium] Explain shallow vs. deep copy and why Java's `Cloneable` is considered broken.**
Shallow copy copies primitives by value and object fields by reference, so mutable nested objects (`List`, `Map`, child entities) are shared between original and clone. Deep copy recursively duplicates mutable nested objects so clones are isolated. Java's `Cloneable` is considered broken because it is an empty marker interface, `Object.clone()` is `protected`, it throws a checked exception, it defaults to shallow copy, and it bypasses constructors. A **copy constructor** (`copy()`) is cleaner and type-safe.

**Cross-questions:** How would you avoid duplicating a 10 MB read-only asset during deep cloning? What happens if a class has `final` mutable fields in `Object.clone()`?
**Trap:** Claiming Java serialization (`ObjectOutputStream`) is a great general deep-clone trick—it is orders of magnitude slower than copy constructors and requires every nested class to implement `Serializable`.

**[Hard] How do you deep-clone an object graph that contains cycles (e.g., a doubly-linked workflow graph or social nodes) without infinite recursion?**
Maintain a `visited` map keyed by **object identity** (`IdentityHashMap<Node, Node>` in Java, `memo` dict by `id(obj)` in Python), never by `.equals()`. Before cloning a node, check `visited.get(original)`: if present, return the existing clone immediately; otherwise create the empty clone, **insert `(original, clone)` into `visited` before recursing on children**, and then populate its references.

**Cross-questions:** Why `IdentityHashMap` instead of `HashMap`? How do you make a Prototype Registry thread-safe if templates can be hot-reloaded?
**Trap:** Using a standard `HashMap`, which calls `.hashCode()`/`.equals()` on partially initialized clones or treats two distinct equal objects as the same graph node.

## 7. Takeaways & Connections

- Prototype creates new objects by **cloning a pre-configured instance** rather than repeating expensive I/O, parsing, or DB initialization.
- Pair it with a **Prototype Registry** (`getTemplate(key)` returns `proto.copy()`, never the stored original).
- Always **deep-copy mutable nested fields** and **share immutable fields**; in Java, prefer copy constructors over `Object.clone()`.
- Sibling creational patterns: [Factory Pattern](factory-pattern.md) (build from scratch by subtype), [Abstract Factory](abstract-factory-pattern.md) (build matched families), [Builder Pattern](builder-pattern.md) (step-by-step construction of optional fields), [Singleton Pattern](singleton.md) (exactly one instance).
- Related structural pattern for shared immutable state: [Flyweight Pattern](../02-structural/flyweight-pattern.md).
- Methodology & overview: [Creational Patterns Overview](README.md), [Spotting the Pattern](../../00-methodology/05-spotting-the-pattern.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Condensed book notes: [Prototype (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/04-creational/04-prototype.md).
- Principle backing: [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md) (clients copy through an abstraction, not a concrete class) and [Open/Closed](../../02-solid-principles/02-open-closed.md) (new prototypes register without editing callers).
