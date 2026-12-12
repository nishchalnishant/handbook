---
module: "System Design / Low-Level Design"
topic: "Worked Example End to End"
subtopic: "Gym membership and class booking through all five steps"
prerequisites: ["05-spotting-the-pattern.md"]
difficulty: "intermediate"
tags: ["06-lld", "methodology", "worked-example", "strategy", "concurrency"]
status: "unread"
---

# Step 6: Worked Example, End to End

```mermaid
classDiagram
    Member "1" --> "1" Membership
    Booking "0..*" --> "1" Member
    Booking "0..*" --> "1" GymClass
    GymClass *-- TimeSlot
    Booking ..> CancellationFeePolicy : uses
    CancellationFeePolicy <|.. FreeWithinWindowPolicy
    CancellationFeePolicy <|.. FlatFeePolicy
```

## 1. The Problem & Intuition

[Step 5](05-spotting-the-pattern.md) ended the method on the ride-sharing running example. The doubt that remains is whether the process transfers to a problem you have never seen. This lesson runs all five steps back to back on a fresh prompt. Try Steps 2 to 5 yourself from the requirements list before reading on.

**Prompt:** "Design a gym membership and class booking system. Members hold a membership, book into scheduled group classes (yoga, spin) up to capacity, and cancel a booking. The gym wants to experiment with different cancellation-fee policies over time."

## 2. First-Principles Mechanics

Four mechanical filters do all the work: underline nouns and classify them, ask the four relationship questions, underline verbs and apply the ownership test, and look up signals with the justification check. Nothing needs prior knowledge of gym systems.

### Step 1: requirements

Clarifications: one location; tiers Basic and Premium; at capacity, everyone goes on a FIFO waitlist with no bumping (simplified); fee is free if cancelled more than 24h before class, otherwise flat, and must be swappable without touching booking code; cancellation auto-promotes the next waitlisted member; concurrent attempts on the same class are possible; payment processing and trainer scheduling are out of scope (fee calculation only).

1. Member holds exactly one Membership (Basic or Premium).
2. GymClass has a time slot and fixed capacity.
3. Member books a GymClass; at capacity the booking is waitlisted.
4. Waitlist is FIFO regardless of tier.
5. Member can cancel a booking.
6. On cancellation, the next waitlisted member is promoted.
7. Cancellation fee is a swappable policy.
8. Concurrent bookings must not overbook.
9. Out of scope: payments, trainer scheduling.

## 3. Worked Numerical / Trace Example

### Step 2: nouns to classes

| Candidate | Classification | Why |
|---|---|---|
| Member | Entity | Identity across bookings |
| Membership | Entity (arguably value object) | Tier plus validity; has its own lifecycle (renew, expire) |
| MembershipTier | Enum | BASIC, PREMIUM |
| GymClass | Entity | Two same-time same-name classes are distinct sessions |
| TimeSlot | Value Object | Fully defined by start/end |
| Booking | Entity | Join entity with status and timestamp |
| BookingStatus | Enum | CONFIRMED, WAITLISTED, CANCELLED |
| CancellationFeePolicy | Interface | "Swappable" signal |
| Waitlist | Not a class | `Queue<Booking>` owned by `GymClass` |

### Step 3: relationships

- Member to Membership: association (membership can be renewed or swapped independent of the member record).
- Booking to Member and Booking to GymClass: associations; Booking is the join entity of the many-to-many, carrying status and timestamp.
- GymClass to TimeSlot: composition.
- GymClass to Booking: aggregation or composition are both defensible; state your reasoning.
- Booking to CancellationFeePolicy: association, used at cancellation time.

### Step 4: verbs

| Verb | Owner | Method | Interface? |
|---|---|---|---|
| member books | GymClass (owns capacity, waitlist) | `GymClass.book(Member): Booking` | No |
| waitlist at capacity | GymClass | internal branch of `book()` | No |
| member cancels | Booking (owns status) | `Booking.cancel(CancellationFeePolicy): Money` | No |
| promote waitlisted | GymClass | `promoteNextWaitlisted()` | No |
| fee swappable | Policy | `CancellationFeePolicy.calculateFee(Booking): Money` | Yes (req 7) |
| no overbooking | GymClass | synchronized capacity mutation; see [concurrency patterns](../04-concurrency/concurrency-patterns.md) | No |

### Step 5: patterns

- Strategy on `CancellationFeePolicy`: confirmed by requirement 7.
- Factory for `Booking`: rejected; one kind of booking, trivial construction.
- Observer for promotion: borderline, skipped. Requirement 6 describes one reaction, so a direct method call suffices; upgrade if notification, billing, and analytics must all react.
- Thread safety: synchronized method or an `AtomicInteger` spot counter on `GymClass`; see [thread-safe singleton](../04-concurrency/thread-safe-singleton.md) for the shared-counter vocabulary.

Final count: 6 classes, 1 interface, 1 pattern, 1 concurrency guard. Stating why Factory and Observer were rejected is itself a signal of judgment.

## 4. Minimal Code / Config / Execution Pattern

```java
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.List;

record Money(long amountMinor, String currency) {}
record Member(String id) {}
enum BookingStatus { CONFIRMED, WAITLISTED, CANCELLED }

interface CancellationFeePolicy { Money calculateFee(Booking b); }

class FlatFeePolicy implements CancellationFeePolicy {
    public Money calculateFee(Booking b) { return new Money(1000, "USD"); }
}
class FreeWithinWindowPolicy implements CancellationFeePolicy {
    public Money calculateFee(Booking b) {
        boolean early = Duration.between(Instant.now(), b.gymClass().startsAt())
                                .compareTo(Duration.ofHours(24)) > 0;
        return early ? new Money(0, "USD") : new Money(1000, "USD");
    }
}

class Booking {
    private final Member member;
    private final GymClass gymClass;
    private BookingStatus status;
    Booking(Member m, GymClass c) { this.member = m; this.gymClass = c; }
    GymClass gymClass() { return gymClass; }
    void confirm() { status = BookingStatus.CONFIRMED; }
    void waitlist() { status = BookingStatus.WAITLISTED; }

    Money cancel(CancellationFeePolicy policy) {      // Booking owns its status
        if (status == BookingStatus.CANCELLED)
            throw new IllegalStateException("already cancelled");
        Money fee = policy.calculateFee(this);       // compute before status flips
        gymClass.cancel(this);                       // frees seat, promotes under lock
        status = BookingStatus.CANCELLED;
        return fee;
    }
}

class GymClass {
    private final Instant startsAt;
    private final int capacity;
    private final List<Booking> confirmed = new ArrayList<>();
    private final Deque<Booking> waitlist = new ArrayDeque<>();
    GymClass(Instant startsAt, int capacity) { this.startsAt = startsAt; this.capacity = capacity; }
    Instant startsAt() { return startsAt; }

    synchronized Booking book(Member m) {
        Booking b = new Booking(m, this);
        if (confirmed.size() < capacity) { b.confirm(); confirmed.add(b); }
        else { b.waitlist(); waitlist.addLast(b); }
        return b;
    }

    synchronized void cancel(Booking b) {
        if (confirmed.remove(b)) {
            Booking next = waitlist.pollFirst();     // null when the waitlist is empty
            if (next != null) { next.confirm(); confirmed.add(next); }
        } else {
            waitlist.remove(b);                      // cancelling while still waitlisted
        }
    }
}
```

The earlier version of `cancel` ignored a waitlisted booking being cancelled, which would leave a ghost entry that later gets promoted. Handling that branch is the kind of edge case a follow-up probes.

### Trace: capacity 2, three members

Class Y1 has capacity 2, `FlatFeePolicy` in force, and Ana, Raj and Mei book in that order.

| Call | confirmed | waitlist | Result |
|---|---|---|---|
| `book(Ana)` | [Ana] | [] | CONFIRMED (1 of 2) |
| `book(Raj)` | [Ana, Raj] | [] | CONFIRMED (2 of 2, full) |
| `book(Mei)` | [Ana, Raj] | [Mei] | WAITLISTED, no overbooking |
| `Ana.cancel(policy)` | [Raj, Mei] | [] | fee 1000 minor units; Mei promoted inside the same `synchronized` call |

Because the seat release and the promotion happen in one critical section, no third thread can slip a `book()` in between and take the freed seat ahead of Mei. The lock is per `GymClass`, so a full yoga class never blocks booking into spin.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Overbooking last spot | Capacity exceeded | Unsynchronized check-then-add | Synchronize or atomic counter in `GymClass` |
| Factory/Observer added reflexively | Extra classes with one use | No requirement line | Run the justification check |
| Lock scope too wide | All classes contend | One global lock | Lock per `GymClass`, as here |
| Waitlist promotion skipped | Spot empty with people waiting | Cancel path forgot promotion | Promote inside the same critical section |
| Fee logic inside booking | Policy change edits `Booking` | Missed Strategy | Inject `CancellationFeePolicy` |

What breaks first in practice is the race on the last spot, because check-then-act is easy to write without a guard. At scale it moves from an in-memory counter to an atomic DB decrement.

## 6. Interview Angles

**[Easy] Why is Waitlist not a class?**
It is a queue owned by `GymClass` with no independent identity or behavior.
**Cross-questions to expect:** When would it become a class? (Priority rules, persistence, separate lifecycle.)
**Trap:** A class per noun.

**[Medium] Why is Observer rejected for promotion?**
Only one reaction exists, so a direct call is simpler. Adopt Observer once several independent listeners must react.
**Cross-questions to expect:** What would change with notifications?
**Trap:** Adding patterns for appearances.

**[Hard] How do you prevent two members taking the last spot?**
Make the capacity check and the add one atomic step on `GymClass`; across processes use an atomic DB decrement or a unique constraint.
**Cross-questions to expect:** Deadlocks? Fairness of the waitlist?
**Trap:** Locking at the whole-system level.

## 7. Takeaways & Connections

- Four filters, applied mechanically, produced the whole design.
- Rejections with reasons are as valuable as chosen patterns.
- Previous: [Step 5](05-spotting-the-pattern.md). Next: [Step 7, Interview Playbook](07-interview-playbook.md). See [Strategy](../03-design-patterns/03-behavioral/strategy-pattern.md), [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md).
