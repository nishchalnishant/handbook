---
module: "System Design / Low-Level Design"
topic: "Mediator Pattern"
subtopic: "Centralising many-to-many colleague communication; mediator vs observer; god-object risk"
prerequisites: ["../../02-solid-principles/01-single-responsibility.md", "observer-pattern.md"]
difficulty: "intermediate"
tags: ["lld", "design-patterns", "behavioral", "mediator", "java"]
status: "unread"
---

# Mediator Pattern

```mermaid
flowchart LR
    A["Alice (Colleague)"] -->|"makeChange"| M["CollaborativeDocument (Mediator)"]
    B["Bob (Colleague)"] -->|"makeChange"| M
    C["Charlie (Colleague)"] -->|"makeChange"| M
    M -->|"receiveChange"| A
    M -->|"receiveChange"| B
    M -->|"receiveChange"| C
```

## 1. The Problem & Intuition

A collaborative editor has Alice, Bob and Charlie. When one types, the others must see it. The direct implementation gives every `User` a list of peers:

```java
class User {
    private final String name;
    private final List<User> peers = new ArrayList<>();   // references to all others

    public void addPeer(User u) { peers.add(u); }

    public void type(String text) {
        for (User peer : peers) peer.receiveUpdate(name, text);
    }
    public void receiveUpdate(String fromUser, String text) { }
}
// alice.addPeer(bob); alice.addPeer(charlie); bob.addPeer(alice); ... six calls for three users
```

This breaks in four ways. Connections grow as N(N-1): 10 users means 90 directed peer references. Every user is coupled to every other and the references are circular. Adding Dave means editing every existing user's peer list. And `User` has three jobs (own its content, hold collaborators, route notifications), which violates SRP. There is also nowhere to put cross-cutting rules such as "viewers cannot broadcast edits", because every user can talk to every other user directly.

The Mediator's intent is to encapsulate how a set of objects interact in one object, so colleagues refer only to the mediator and never to each other. Mental model: air traffic control. Planes do not negotiate with each other; each talks only to the tower, which knows all positions and decides who lands, holds or takes off.

## 2. First-Principles Mechanics

Colleagues send events inward (`mediator.broadcastChange(change, this)`); the mediator decides who receives what and calls them back. The colleague knows one interface, the mediator knows all colleagues. This converts a many-to-many graph into a star.

| Participant | Role | Example |
|---|---|---|
| Mediator interface | Operations colleagues call to communicate | `DocumentSessionMediator` |
| Concrete mediator | Holds the colleagues, owns routing and rules | `CollaborativeDocument` |
| Colleague | Does its own work, talks only to the mediator | `User` |

| Pattern / alternative | Communication shape | Use when |
|---|---|---|
| Mediator | Many-to-many, bidirectional coordination logic in one place | Components have interdependent rules (UI dialogs, chat rooms, ATC) |
| Observer | One-to-many broadcast, subject does not coordinate | One source, independent listeners ([Observer](observer-pattern.md)) |
| Direct references | Peer-to-peer | 2-3 stable components |
| Facade | One-way simplification of a subsystem | Hiding a subsystem, not coordinating peers ([Facade](../02-structural/facade-pattern.md)) |

Because routing lives in one class, centralised rules (editor/viewer/admin checks, filtering, message transformation) go into the mediator without touching `User`. The price is that the mediator can accumulate all coordination logic and become a god object, and it is a single point of failure for communication.

## 3. Worked Numerical / Trace Example

Link counts. Without a mediator each pair of N colleagues is connected; counted as directed references that is N(N-1), as undirected links N(N-1)/2. With a mediator each colleague has one link.

| N colleagues | Peer references N(N-1) | Undirected links N(N-1)/2 | Mediator links N |
|---|---|---|---|
| 3 | 6 | 3 | 3 |
| 10 | 90 | 45 | 10 |
| 50 | 2,450 | 1,225 | 50 |

Adding the 11th user to the 10-user group touches 10 existing users plus the new one without a mediator (20 new references), versus one `join()` call with a mediator.

Event trace, Alice types "Added project title" with users `[Alice, Bob, Charlie]`:

1. `alice.makeChange(text)` prints her own edit and calls `doc.broadcastChange(text, alice)`.
2. The mediator iterates `users`; `Alice == sender` is skipped.
3. `bob.receiveChange(text, alice)` and `charlie.receiveChange(text, alice)` run.

Result: N-1 = 2 deliveries, 1 inbound call, 3 mediator calls in total. For N = 10 each edit costs 9 deliveries, still O(N) per message.

## 4. Minimal Code / Config / Execution Pattern

```java
import java.util.*;

interface DocumentSessionMediator {
    void broadcastChange(String change, User sender);
    void join(User user);
}

class CollaborativeDocument implements DocumentSessionMediator {
    private final List<User> users = new ArrayList<>();

    @Override
    public void join(User user) { users.add(user); }

    @Override
    public void broadcastChange(String change, User sender) {
        for (User user : users) {
            if (user != sender) {
                user.receiveChange(change, sender);
            }
        }
    }
}

// User only knows the mediator, never other users
class User {
    private final String name;
    private final DocumentSessionMediator mediator;

    public User(String name, DocumentSessionMediator mediator) {
        this.name = name;
        this.mediator = mediator;
    }

    public void makeChange(String change) {
        System.out.println(name + " edited the document: " + change);
        mediator.broadcastChange(change, this);
    }

    public void receiveChange(String change, User sender) {
        System.out.println(name + " saw change from " + sender.name + ": \"" + change + "\"");
    }
}

public class Main {
    public static void main(String[] args) {
        CollaborativeDocument doc = new CollaborativeDocument();
        User alice = new User("Alice", doc);
        User bob = new User("Bob", doc);
        User charlie = new User("Charlie", doc);
        doc.join(alice);
        doc.join(bob);
        doc.join(charlie);

        alice.makeChange("Added project title");
        bob.makeChange("Corrected grammar in paragraph 2");
    }
}
```

A Python sketch that shows centralised role checks, the thing direct references cannot give you:

```python
class ChatRoom:
    def __init__(self):
        self._members = {}          # name -> (user, role)

    def join(self, user, role="editor"):
        self._members[user.name] = (user, role)

    def leave(self, user):
        self._members.pop(user.name, None)

    def broadcast(self, sender, text):
        _, role = self._members[sender.name]
        if role == "viewer":
            return 0                # rule lives here, not in User
        delivered = 0
        for name, (user, _) in self._members.items():
            if name != sender.name:
                user.receive(sender.name, text)
                delivered += 1
        return delivered


class User:
    def __init__(self, name, room):
        self.name, self._room, self.inbox = name, room, []

    def type(self, text):
        return self._room.broadcast(self, text)

    def receive(self, sender, text):
        self.inbox.append((sender, text))


room = ChatRoom()
a, b, c = User("Alice", room), User("Bob", room), User("Charlie", room)
room.join(a); room.join(b); room.join(c, role="viewer")
print(a.type("hi"), c.type("blocked"))   # 2 0
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| God object | Mediator file grows to thousands of lines | All coordination rules accumulate in one class | Split by domain (one mediator per dialog or room), push local rules back into colleagues |
| Single point of failure | One bug or crash stops all communication | Everything routes through one object | Keep mediator stateless/simple, add monitoring, shard rooms |
| Mediator becomes bottleneck | Latency grows with N | Sequential broadcast O(N) per message | Async fan-out, partition by room |
| Memory leak | Departed users still receive and are retained | No `leave()` or unsubscribe path | Provide and call `leave`, use weak references |
| Re-entrant loops | Stack overflow or infinite echo | Receiver triggers `makeChange` which broadcasts again | Skip sender, guard against re-entrancy, queue events |
| Hidden coupling | Colleagues cast mediator to concrete type | Interface too thin or too wide | Keep the mediator interface small and event-based |

What breaks first in practice: the mediator quietly becoming a god object. The honest test is whether colleagues have any behaviour left; if every decision is in the mediator, you have rebuilt a procedural script.

### Mediator versus Observer versus pub/sub, and when not to use it

The three get confused because all of them reduce direct references. Observer is a one-way broadcast: the subject does not know who listens and has no rules about who should hear what. Mediator is a coordinator: it knows every colleague and encodes interaction rules ("when the country dropdown changes, reset the city list and disable submit"). Pub/sub through a broker removes even the in-process reference and adds durability, routing and delivery guarantees (see [Message Brokers](../../../02-building-blocks/04-coordination/01-message-brokers.md)). A chat room server is a mediator in-process but becomes pub/sub the moment it is spread across nodes.

Do not introduce a mediator for two or three stable components that talk directly; the extra indirection hides a call path that was obvious. Do not let it absorb business rules that belong to a single colleague, or you have built a god object with passive data classes around it.

## 6. Interview Angles

**[Easy] What does the Mediator pattern do and why use it?**
It routes all communication between peer objects through one coordinator, so peers hold one reference (the mediator) instead of N-1. Coupling drops from N(N-1) references to N, and adding or removing a colleague touches only the mediator.
**Cross-questions to expect:** real examples (chat room, ATC, UI dialog controller, auction); how a new colleague joins; where role rules go.
**Trap:** saying the mediator removes the coupling entirely; colleagues are now coupled to the mediator interface.

**[Medium] Mediator vs Observer: when is each right?**
Observer is a one-way broadcast: a subject notifies independent subscribers and holds no coordination logic. Mediator is many-to-many with bidirectional logic owned by the coordinator ("A clicked, so disable B, enable C, clear D"). Mediators are often implemented with observer-like callbacks internally.
**Cross-questions to expect:** can they combine; which has more coupling risk; how does a message bus relate.
**Trap:** treating them as synonyms because both involve notification.

**[Hard] Your chat mediator is now 3,000 lines and has 40 colleague types. How do you fix it?**
Decompose: one mediator per cohesive group (room, dialog), move colleague-local rules back into colleagues, extract rule policies as [Strategy](strategy-pattern.md) objects and routing as [Chain of Responsibility](chain-of-responsibility.md). For scale, replace direct calls with an event queue so delivery is async and the mediator is not a synchronous bottleneck.
**Cross-questions to expect:** how to test a mediator; ordering guarantees; handling slow colleagues; distributed version (broker).
**Trap:** concluding the pattern is bad; the failure is unbounded responsibility, not the pattern.

## 7. Takeaways & Connections

- Mediator turns an N(N-1) mesh into an N-link star and gives interaction rules one home.
- Its main risk is the god object; watch mediator size and split by domain.
- Prefer [Observer](observer-pattern.md) for one-way broadcast; prefer Mediator for bidirectional coordination.
- Sibling behavioral patterns: [Iterator](iterator-pattern.md), [Memento](memento-pattern.md), [Visitor](visitor-pattern.md), [Interpreter](interpreter-pattern.md), [Command](command-pattern.md), [State](state-pattern.md), [Strategy](strategy-pattern.md), [Chain of Responsibility](chain-of-responsibility.md), [Template Method](template-method-pattern.md).
- Related structure: [Facade](../02-structural/facade-pattern.md), [Singleton](../01-creational/singleton.md) (often how a mediator is obtained).
- Principles: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md); recognition: [Spotting the pattern](../../00-methodology/05-spotting-the-pattern.md); framework: [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Condensed book notes: [Dive into Design Patterns, Mediator](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/04-mediator.md).
- Distributed counterpart: [Message Brokers](../../../02-building-blocks/04-coordination/01-message-brokers.md).
