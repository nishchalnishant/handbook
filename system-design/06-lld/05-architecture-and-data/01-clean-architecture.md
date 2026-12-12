---
module: "System Design / Low-Level Design"
topic: "Clean Architecture in LLD"
subtopic: "Dependency Inversion, Hexagonal Architecture (Ports and Adapters), and Domain Isolation"
prerequisites: ["../02-solid-principles/05-dependency-inversion.md", "../02-solid-principles/01-single-responsibility.md"]
difficulty: "hard"
tags: ["06-lld", "clean-architecture", "hexagonal", "ddd", "dip"]
status: "unread"
---

# Clean Architecture in LLD

```mermaid
flowchart LR
    Web["REST Controller (Inbound Adapter)"] --> InPort["BookingUseCase (Inbound Port)"]
    CLI["CLI / Queue Worker (Inbound Adapter)"] --> InPort
    InPort --> Core["BookingService & Entities (Pure Core Domain)"]
    Core --> OutPort["ShowRepository / PaymentPort (Outbound Ports)"]
    PG["PostgresShowRepository (Outbound Adapter)"] -->|"implements"| OutPort
    Stripe["StripePaymentAdapter (Outbound Adapter)"] -->|"implements"| OutPort
```

## 1. The Problem & Intuition

The [Dependency Inversion Principle](../02-solid-principles/05-dependency-inversion.md) says high-level policy should not import low-level detail; this lesson applies it to a whole application. In a senior LLD interview, you design `Movie`, `Show`, `Seat`, and `BookingService` for BookMyShow—and then the interviewer asks: *"Okay, how does this actually talk to PostgreSQL and Stripe?"* A common misstep is injecting `JdbcTemplate` directly into `BookingService` or adding `.saveToDb()` onto `User`:

```java
// Tightly coupled: SQL and framework annotations leak into core business logic
public class BookingService {
    private final JdbcTemplate jdbcTemplate;

    public Ticket book(String userId, String showId) {
        String sql = "SELECT * FROM shows WHERE id = ?";
        Show show = jdbcTemplate.queryForObject(sql, ...);
        // Domain rules mixed with SQL mapping and connection handling
    }
}
```

Four problems hit immediately as the codebase grows:

1. **Framework & DB lock-in.** Switching from MySQL to MongoDB—or changing how seats are cached in Redis—forces edits inside core ticket-booking rules.
2. **Painful unit testing.** You cannot test `BookingService` seat-pricing or double-booking logic in milliseconds without mocking SQL strings or spinning up a database container.
3. **Violated Single Responsibility.** `BookingService` now handles both domain invariants (is the seat free? what is the surge price?) and infrastructure concerns (SQL syntax, `ResultSet` mapping, HTTP retries).
4. **No clear seam for team boundaries.** Backend, DB migration, and API controller changes collide in the same files.

The constraint that solves all four is the **Dependency Rule**: **source-code dependencies must point strictly inward toward the Core Domain; the Core depends on nothing external.** In traditional layered architecture, `Web -> Domain -> Database`, so Domain depends on Database. Clean Architecture (and Alistair Cockburn's **Hexagonal Architecture / Ports and Adapters**) flips that arrow using the [Dependency Inversion Principle](../02-solid-principles/05-dependency-inversion.md): the Core defines interfaces (**Ports**), and outer layers (**Adapters**) implement them.

## 2. First-Principles Mechanics

### Core Rings and Boundaries

1. **Core Domain (Entities & Domain Services):** pure OOP classes (`Movie`, `Show`, `Ticket`, `BookingService`) holding business rules and invariants. Zero `import java.sql.*`, zero HTTP status codes, zero framework annotations (`@Entity`, `@RestController`).
2. **Ports (Interfaces owned by the Core):**
   - **Inbound Ports (`BookingUseCase`):** define *what the application can do*—the entry points callers invoke.
   - **Outbound Ports (`ShowRepository`, `TicketRepository`, `PaymentPort`):** define *what the Core needs from the outside world* in domain terms (`findById`, `save`), never in SQL or HTTP terms.
3. **Adapters (Implementations outside the Core):**
   - **Inbound Adapters (`BookingController`, gRPC handler, Kafka consumer):** parse transport payloads into domain commands, call an Inbound Port, and serialize responses.
   - **Outbound Adapters (`PostgresShowRepository`, `InMemoryShowRepository`, `StripePaymentAdapter`):** implement Outbound Ports using concrete drivers (`JdbcTemplate`, JPA, HTTP clients) and map between DB rows and pure Domain Entities.

Notice the distinction between **compile-time dependency** and **runtime control flow**: at runtime `BookingService` invokes `showRepository.findById(...)`, which executes `PostgresShowRepository`. At compile time, however, `BookingService` only knows `ShowRepository` (inside the Core), while `PostgresShowRepository` (outside) imports and implements `ShowRepository`.

### Comparing Architectural Styles

| Architecture Style | Domain depends on DB? | Unit test speed | Boilerplate cost | Best fit |
|---|---|---|---|---|
| Traditional 3-Tier (`Web -> Service -> DAO`) | **Yes** (imports DAO/ORM) | Slow (needs DB or heavy ORM mocks) | Low | Simple CRUD apps with minimal domain rules |
| Active Record (`user.save()`) | **Yes** (entities inherit DB base) | Very slow | Lowest | Small scripts, rapid prototypes |
| **Clean / Hexagonal (Ports & Adapters)** | **No** (DB depends on Core port) | **Fast (in-memory fake ports)** | Moderate (port interfaces + mappers) | **Rich domain logic, multi-store/external integrations, SDE-3 LLD** |

### Package layout and the composition root

Dependencies are enforced by package structure, so the layout is part of the design. A typical Java module split is `domain` (entities, ports, `BookingService`, imports only `java.*`), `adapter.in.web` (controllers, DTOs), `adapter.out.persistence` (JPA entities, mappers, `PostgresShowRepository`) and `bootstrap` (the **composition root**, the only place that calls `new PostgresShowRepository(...)` and passes it to `new BookingService(...)`, or where Spring wires it). In a multi-module Gradle/Maven build you can make the rule mechanical: `domain` has no dependencies at all, so an illegal import fails the build instead of a code review. ArchUnit tests give the same guarantee in a single module.

### Transactions and slow external calls

A use case that writes two aggregates needs one atomic boundary, but the Core cannot import `java.sql.Connection`. The standard answer is a small `TransactionRunner` port owned by the application layer, implemented in an adapter with Spring's `TransactionTemplate` or a JDBC connection. Calls to slow third parties (a payment gateway taking 2 to 5 seconds) must stay outside that transaction, otherwise the DB connection and row locks are held for the full network call. The booking flow therefore uses two short transactions with a `HELD` state between them (seat locks and expiry are covered in [Database Schema Design for LLD](03-database-schema-design.md)).

## 3. Worked Numerical / Trace Example

Trace a single booking request `POST /shows/S101/bookings` (`userId="U42"`, `seats=["A1", "A2"]`, `250` per seat) across the hexagonal boundary, and compare test-suite latency against a coupled design.

### Boundary crossing trace

1. **Inbound Adapter (`BookingController`):** parses HTTP JSON `{"userId": "U42", "seatIds": ["A1", "A2"]}`, validates basic syntax, and calls `bookingUseCase.book("U42", "S101", ["A1", "A2"])`. (Translates domain exceptions to `409 Conflict` / `404 Not Found` on the way out.)
2. **Core Service (`BookingService`):** calls `showRepository.findById("S101")` through the Outbound Port.
3. **Outbound Adapter (`PostgresShowRepository`):** executes `SELECT` + row mapping, returns a pure `Show` entity to the Core.
4. **Core Entity (`Show`):** runs `show.reserveSeats(["A1", "A2"])` in memory—verifies both seats are `AVAILABLE`, marks them `BOOKED`, computes `totalAmount = 2 * 250 = 500`, and constructs `Ticket`.
5. **Outbound Ports:** `BookingService` calls `showRepository.save(show)` and `ticketRepository.save(ticket)`.
6. **Inbound Adapter:** maps returned `Ticket` to JSON `201 Created` response.

### Testing speed impact (200 domain edge-case tests)

- **Coupled `JdbcTemplate` design (H2/Testcontainers Postgres):** container boot ~8–12 s + ~100 ms per test transaction = **~28–32 seconds** per run.
- **Hexagonal design with `InMemoryShowRepository`:** 0 containers + ~0.1 ms per in-memory call = **~20 milliseconds** for all 200 domain tests (~1,500x faster feedback loop), leaving only ~10 integration tests to verify `PostgresShowRepository` SQL queries.

## 4. Minimal Code / Config / Execution Pattern

### Java: Outbound Port + Pure Core + Postgres Adapter + In-Memory Test Fake

```java
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

// ===== 1. CORE DOMAIN (No SQL, no Spring, no HTTP imports) =====
class Show {
    private final String id;
    private final Map<String, Boolean> seatAvailability;

    public Show(String id, Map<String, Boolean> seatAvailability) {
        this.id = id;
        this.seatAvailability = new HashMap<>(seatAvailability);
    }

    public String getId() { return id; }

    public void reserveSeats(List<String> seatIds) {
        for (String seat : seatIds) {
            if (!Boolean.TRUE.equals(seatAvailability.get(seat))) {
                throw new IllegalStateException("Seat unavailable: " + seat);
            }
        }
        for (String seat : seatIds) {
            seatAvailability.put(seat, false);
        }
    }
}

class Ticket {
    private final String userId;
    private final String showId;
    private final List<String> seats;

    public Ticket(String userId, String showId, List<String> seats) {
        this.userId = userId;
        this.showId = showId;
        this.seats = List.copyOf(seats);
    }

    public String getShowId() { return showId; }
    public List<String> getSeats() { return seats; }
}

// ===== 2. OUTBOUND PORTS (Defined inside the Core) =====
interface ShowRepository {
    Optional<Show> findById(String showId);
    void save(Show show);
}

interface TicketRepository {
    void save(Ticket ticket);
}

// ===== 3. APPLICATION / CORE SERVICE (Depends ONLY on Ports) =====
class BookingService {
    private final ShowRepository showRepository;
    private final TicketRepository ticketRepository;

    public BookingService(ShowRepository showRepository, TicketRepository ticketRepository) {
        this.showRepository = showRepository;
        this.ticketRepository = ticketRepository;
    }

    public Ticket book(String userId, String showId, List<String> seatIds) {
        Show show = showRepository.findById(showId)
                .orElseThrow(() -> new IllegalArgumentException("Show not found: " + showId));
        show.reserveSeats(seatIds);
        Ticket ticket = new Ticket(userId, showId, seatIds);
        showRepository.save(show);
        ticketRepository.save(ticket);
        return ticket;
    }
}

// ===== 4. ADAPTERS (Live outside the Core; depend inward on Ports) =====
class InMemoryShowRepository implements ShowRepository {
    private final Map<String, Show> store = new HashMap<>();

    public Optional<Show> findById(String showId) { return Optional.ofNullable(store.get(showId)); }
    public void save(Show show) { store.put(show.getId(), show); }
}

class InMemoryTicketRepository implements TicketRepository {
    private final List<Ticket> saved = new java.util.ArrayList<>();
    public void save(Ticket ticket) { saved.add(ticket); }
}

// Production adapter (e.g. PostgresShowRepository) implements ShowRepository using SQL/JDBC.
```

### Java: Transaction port and two-phase booking (hold, pay, confirm)

```java
import java.util.List;
import java.util.function.Supplier;

// Application-layer port: the Core never sees Connection or @Transactional
interface TransactionRunner {
    <T> T inTransaction(Supplier<T> work);
}

interface PaymentPort {
    boolean charge(String userId, long amountMinorUnits, String idempotencyKey);
}

interface HoldRepository {
    // atomic: AVAILABLE -> HELD with expiry; returns false if any seat was not free
    boolean tryHold(String showId, List<String> seatIds, String userId, long expiresAtEpochMs);
    void confirm(String showId, List<String> seatIds, String userId);
    void release(String showId, List<String> seatIds, String userId);
}

class TwoPhaseBookingService {
    private final TransactionRunner tx;
    private final HoldRepository holds;
    private final PaymentPort payments;

    TwoPhaseBookingService(TransactionRunner tx, HoldRepository holds, PaymentPort payments) {
        this.tx = tx;
        this.holds = holds;
        this.payments = payments;
    }

    public boolean book(String userId, String showId, List<String> seats, long amount, String key) {
        long expiry = System.currentTimeMillis() + 5 * 60_000L;
        // Transaction 1: short, no network I/O
        boolean held = tx.inTransaction(() -> holds.tryHold(showId, seats, userId, expiry));
        if (!held) return false;
        // Outside any DB transaction: slow external call
        boolean paid;
        try {
            paid = payments.charge(userId, amount, key);
        } catch (RuntimeException e) {
            tx.inTransaction(() -> { holds.release(showId, seats, userId); return null; });
            throw e;
        }
        // Transaction 2: confirm or release
        tx.inTransaction(() -> {
            if (paid) holds.confirm(showId, seats, userId); else holds.release(showId, seats, userId);
            return null;
        });
        return paid;
    }
}
```

### Python 3.9 equivalent (`Protocol` Port + Pure Domain + Adapter)

```python
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Protocol


@dataclass
class Show:
    show_id: str
    seats: Dict[str, bool] = field(default_factory=dict)

    def reserve(self, seat_ids: List[str]) -> None:
        for sid in seat_ids:
            if not self.seats.get(sid, False):
                raise ValueError(f"Seat unavailable: {sid}")
        for sid in seat_ids:
            self.seats[sid] = False


@dataclass(frozen=True)
class Ticket:
    user_id: str
    show_id: str
    seat_ids: List[str]


class ShowRepository(Protocol):
    def find_by_id(self, show_id: str) -> Optional[Show]: ...
    def save(self, show: Show) -> None: ...


class TicketRepository(Protocol):
    def save(self, ticket: Ticket) -> None: ...


class BookingService:
    def __init__(self, shows: ShowRepository, tickets: TicketRepository) -> None:
        self._shows = shows
        self._tickets = tickets

    def book(self, user_id: str, show_id: str, seat_ids: List[str]) -> Ticket:
        show = self._shows.find_by_id(show_id)
        if show is None:
            raise KeyError(f"Show not found: {show_id}")
        show.reserve(seat_ids)
        ticket = Ticket(user_id=user_id, show_id=show_id, seat_ids=list(seat_ids))
        self._shows.save(show)
        self._tickets.save(ticket)
        return ticket


class InMemoryShowRepo:
    def __init__(self) -> None:
        self._data: Dict[str, Show] = {}

    def find_by_id(self, show_id: str) -> Optional[Show]:
        return self._data.get(show_id)

    def save(self, show: Show) -> None:
        self._data[show.show_id] = show


class InMemoryTicketRepo:
    def __init__(self) -> None:
        self.items: List[Ticket] = []

    def save(self, ticket: Ticket) -> None:
        self.items.append(ticket)


shows = InMemoryShowRepo()
shows.save(Show("S101", {"A1": True, "A2": True}))
tickets = InMemoryTicketRepo()
service = BookingService(shows, tickets)
print(service.book("U42", "S101", ["A1", "A2"]))
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| ORM/Framework leakage into Core | `@Entity`, `@Column`, or `@JsonProperty` annotations on domain models | Reusing JPA/Pydantic DB models as Core Entities | Separate persistence models (`ShowEntity`) in the adapter and map cleanly to pure `Show` |
| Anemic Domain Model | `Show` has only getters/setters; `BookingService` has 400 lines of `if` logic | Treating entities as passive data bags | Push invariants (`show.reserveSeats(...)`) onto the domain entities themselves |
| Split-transaction inconsistency | `showRepository.save()` succeeds, `ticketRepository.save()` fails—seats stuck booked | No atomic transaction boundary wrapping multiple port calls | Use a `UnitOfWork` / `TransactionManager` port or wrap the application service in `@Transactional` at the adapter/wiring layer |
| Mapping ceremony for trivial CRUD | 4 identical DTO classes (`Request`, `Command`, `Domain`, `Entity`) for a simple lookup | Applying full Hexagonal overhead to read-only or trivial endpoints | Allow pragmatic shortcuts (e.g., CQRS read queries bypassing domain entities) |
| Leaky Port signatures | `ShowRepository.findBySqlWhere(String clause)` | Outbound port exposes SQL/storage concepts | Phrase ports strictly in domain language (`findAvailableShowsByCity(City, LocalDate)`) |
| Core imports an adapter by accident | `domain` package compiles only with Hibernate on the classpath | No mechanical boundary; IDE auto-import picked `infrastructure.*` | Separate Gradle module for `domain`, or an ArchUnit rule that fails CI |
| N+1 queries hidden behind Ports | `for (id : ids) repo.findById(id)` causes 500 DB round trips | Repository designed only for single-aggregate fetch | Add explicit batch port methods (`findAllByIds(Set<String> ids)`) without leaking SQL |

**What breaks first in practice:** Transaction boundaries and JPA entity leakage. Candidates cleanly draw a `ShowRepository` and `TicketRepository`, then forget that calling `.save()` on two separate repositories without a shared transaction leaves seats marked `BOOKED` if the `Ticket` insert fails. Keeping SQL transactions orchestrated at the application boundary (via a `UnitOfWork` interface or AOP `@Transactional` proxy outside the pure domain entities) preserves both atomicity and domain purity.

## 6. Interview Angles

**[Easy] Why shouldn't domain entities like `User` or `Show` have a `.saveToDb()` method?**
Adding `.saveToDb()` couples core business rules to a specific database technology, violates the Single Responsibility Principle, forces you to spin up a database to unit-test business logic, and makes swapping storage engines painful. Instead, the domain defines a `UserRepository` interface (Outbound Port), and an outer persistence adapter implements it.

**Cross-questions:** What is the difference between a Repository and a DAO? Where do domain validation rules live?
**Trap:** Saying "Clean Architecture means zero dependencies anywhere"—it means dependencies point **inward**; outer adapters freely depend on frameworks like Spring, Hibernate, or FastAPI.

**[Medium] Explain Inbound vs. Outbound Ports and how Dependency Inversion makes Clean Architecture work.**
Inbound Ports (e.g., `BookingUseCase`) expose what the core does; Inbound Adapters (REST controllers, CLI handlers) call them. Outbound Ports (e.g., `ShowRepository`, `PaymentPort`) declare what the core needs; Outbound Adapters (`PostgresShowRepository`, `StripeAdapter`) implement them. By placing the Outbound Port interface inside the Core and having the DB adapter implement it, compile-time dependency points from Adapter $\rightarrow$ Core (Dependency Inversion), even though runtime calls flow Core $\rightarrow$ Adapter.

**Cross-questions:** What does a unit test for `BookingService` look like with this setup? How does this relate to the [Adapter Pattern](../03-design-patterns/02-structural/adapter-pattern.md)?
**Trap:** Placing `ShowRepository` inside the `infrastructure/` package—if the Core imports an interface from `infrastructure/`, you have inverted nothing.

**[Hard] In BookMyShow, `BookingService` calls `showRepository.save(show)` and `ticketRepository.save(ticket)`. How do you guarantee they commit or roll back atomically without importing `java.sql.Connection` or Spring into the Core?**
Introduce a **Unit of Work / Transaction Port** (e.g., `TransactionRunner.runInTransaction(() -> { ... })`) defined as an interface inside the application layer, implemented by an outer `SpringTransactionRunner` or `SqlUnitOfWork` adapter that holds the DB `Connection` or `TransactionTemplate`. Alternatively, expose an aggregate-oriented port or decorate the Inbound Port (`TransactionalBookingUseCase` wrapper) at the composition root so the Core stays completely free of transaction framework imports.

**Cross-questions:** What if `PaymentPort.charge()` is an external HTTP call inside that DB transaction? How do you avoid holding DB locks during a 3-second Stripe call?
**Trap:** Calling an external payment gateway *inside* a `SERIALIZABLE` / `FOR UPDATE` DB transaction—instead, reserve the seat with a short-lived `HELD` status + expiry in transaction 1, call Stripe outside the DB lock, and confirm `BOOKED` in transaction 2.

## 7. Takeaways & Connections

- **Dependency Rule:** Source dependencies point **inward**; the Core Domain (`Entities` + `Use Cases`) imports zero DB, web, or framework packages.
- **Ports & Adapters:** Core owns **Ports** (interfaces); outer layers provide **Adapters** (REST controllers, Postgres repositories, Stripe clients) and translate between external formats and pure domain objects.
- **Fast tests:** Swapping `PostgresShowRepository` for `InMemoryShowRepository` lets you run hundreds of domain tests in milliseconds.
- **Pragmatism:** Use full Clean Architecture where domain complexity justifies it; guard transaction boundaries (`UnitOfWork` / outer `@Transactional` decorator) so multi-repository updates stay atomic.
- Concurrency and idempotency at the boundary: [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).
- Core principles: [Dependency Inversion](../02-solid-principles/05-dependency-inversion.md), [Single Responsibility](../02-solid-principles/01-single-responsibility.md), [Open/Closed](../02-solid-principles/02-open-closed.md).
- Related design patterns & lessons: [Adapter Pattern](../03-design-patterns/02-structural/adapter-pattern.md), [Facade Pattern](../03-design-patterns/02-structural/facade-pattern.md), [API Design for LLD](02-api-design-for-lld.md), [Database Schema Design for LLD](03-database-schema-design.md).
- Applied in: [Design BookMyShow](../06-problems/02-frequent-problems/06-design-bookmyshow.md), [Design a Parking Lot](../06-problems/01-core-problems/01-design-parking-lot.md), [LLD Template](../../07-interview-templates/01-frameworks/02-lld-template.md).
