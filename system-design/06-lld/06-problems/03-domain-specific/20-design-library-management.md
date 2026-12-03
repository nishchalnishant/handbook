---
module: "System Design / Low-Level Design"
topic: "Design a Library Management System"
subtopic: "Book vs BookCopy separation, checkout/return state transitions, FIFO reservation holds, tier limits, and Strategy fine calculation"
prerequisites: ["../../03-design-patterns/03-behavioral/state-pattern.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../03-design-patterns/03-behavioral/observer-pattern.md"]
difficulty: "intermediate"
tags: ["06-lld", "lld", "library", "state-pattern", "strategy", "observer", "concurrency"]
status: "unread"
---

# Design a Library Management System

```mermaid
classDiagram
    class Library {
        -books: dict~str, Book~
        -members: dict~str, Member~
        -reservations: dict~str, deque~Reservation~~
        -fine_policy: FineStrategy
        +search_books(query, field) list~Book~
        +borrow_book(member_id, isbn) Borrowal
        +return_book(borrowal_id) int
        +reserve_book(member_id, isbn) Reservation
    }
    class Book {
        +isbn: str
        +title: str
        +author: str
        -copies: list~BookCopy~
        +available_copies() list~BookCopy~
    }
    class BookCopy {
        +copy_id: str
        +status: CopyStatus
        +active_borrowal: Borrowal
    }
    class Member {
        +member_id: str
        +tier: MemberTier
        +pending_fine_cents: int
        +can_borrow(today) bool
    }
    class Borrowal {
        +borrowal_id: str
        +borrow_date: date
        +due_date: date
        +return_date: date
        +overdue_days(today) int
    }
    class FineStrategy {
        <<interface>>
        +calculate_cents(borrowal) int
    }
    Library "1" *-- "0..*" Book
    Book "1" *-- "1..*" BookCopy
    Library "1" o-- "0..*" Member
    Borrowal "0..*" --> "1" Member
    Borrowal "0..*" --> "1" BookCopy
    Library --> FineStrategy : "computes fines"
```

## 1. The Problem & Intuition

Asked at Amazon and TCS. Design a library management system where members search a catalog by title, author, or ISBN, borrow and return physical book copies within membership limits, accrue capped late fines, and join a FIFO reservation queue when all copies are checked out.

**Clarifying Q&A and scope:**

- *Multiple physical copies per title?* Yes—track physical copies independently from the abstract title/ISBN record.
- *Membership tiers & eligibility?* `STANDARD` (3 active books) and `PREMIUM` (10 active books); block borrowing if the member has any overdue book or unpaid fines.
- *Fines?* Per-day rate (e.g., 100 cents/day) up to a maximum cap (e.g., 2,500 cents); must support alternative policies (e.g., weekday-only fines).
- *Reservations?* Per-ISBN FIFO queue; when a copy is returned and a reservation exists, hold the copy as `RESERVED` and notify the earliest reserver instead of letting walk-ins grab it.
- *Out of scope:* Digital e-books, inter-library transfers, and payment gateway settlement for fines.

**Why naive designs break.** Conflating `Book` (the catalog title) with `BookCopy` (the physical item) makes it impossible to represent "5 copies of *Clean Code*: 3 loaned, 1 reserved, 1 available." Returning a copy straight to `AVAILABLE` when a waitlist exists lets a concurrent walk-in borrower steal the copy ahead of the first person in the reservation queue. And without per-ISBN/per-copy locking, two members can check out the last copy simultaneously.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Classification | Responsibility & Ownership |
|---|---|---|
| `Library` | Facade | Owns catalog (`books`), `members`, `borrowals`, per-ISBN `reservations`, and per-ISBN locks |
| `Book` | Entity | Title-level catalog record (`isbn`, `title`, `author`, `genre`) owning `BookCopy` items |
| `BookCopy` | Entity | Physical item (`copy_id`, `CopyStatus`: `AVAILABLE`, `CHECKED_OUT`, `RESERVED`, `LOST`) |
| `Member` | Entity | Borrower profile, `MemberTier` (`STANDARD=3`, `PREMIUM=10`), `active_borrowals`, `pending_fine_cents` |
| `Borrowal` | Entity | Loan join record (`member`, `copy`, `borrow_date`, `due_date`, `return_date`) |
| `Reservation` | Entity | Queued title-level request (`member`, `isbn`, `reserved_date`, `hold_expires_at`) |
| `FineStrategy` | Interface | Swappable late-fee policy returning integer cents (`CappedDailyFine`, `WeekdayFine`) |
| `LibraryObserver` | Interface | Receives pickup and overdue notifications |

### GoF patterns applied and rejected

- **Strategy (`FineStrategy`):** Isolates late-fee math (`CappedDailyFine` vs `WeekdayFine`) so new fine rules never modify `Library.return_book()`.
- **Observer (`LibraryObserver`):** Decouples reservation-ready pickup alerts and daily overdue reminders from core loan transitions.
- **Facade (`Library`):** Coordinates search, borrow validation, return fine posting, and reservation handoff through one clean API.
- **State Enum (`CopyStatus`):** Used instead of heavy State subclasses because transitions are straightforward guards on `AVAILABLE -> CHECKED_OUT -> RESERVED/AVAILABLE` (plus `LOST`).
- **Rejected (`Factory`, `Singleton`):** `BookCopy` and `Borrowal` have uniform constructors without polymorphic families, and avoiding a global `Singleton` keeps `Library` easily testable across parallel suites.

## 3. Worked Numerical / Trace Example

Catalog holds 1 `Book("978-0132350884", "Clean Code")` with 1 physical copy `C1`. `FineStrategy` charges `100` cents/day capped at `2500` cents. Both `Alice` and `Bob` are `STANDARD` (limit = 3):

| Step | Date | Actor | Action & Guard Check | Resulting State |
|---|---|---|---|---|
| 1 | `2026-07-01` | `Alice` | `borrow_book("alice", isbn, loan_days=14)` | `C1: AVAILABLE -> CHECKED_OUT`; `B1` due `2026-07-15`; Alice active $= 1$ |
| 2 | `2026-07-03` | `Caro` & `Bob` | `Bob` calls `borrow_book(...)` $\rightarrow$ fails (`0 available`). `Bob` calls `reserve_book("bob", isbn)` | `reservations[isbn] = [R_bob]` |
| 3 | `2026-07-20` | `Alice` | `return_book(B1)` (`5` days overdue: `07-20 - 07-15`) | Fine $= \min(5 \times 100, 2500) = 500$ cents; Alice `pending_fine_cents = 500`; `reservations[isbn]` pops `R_bob` $\rightarrow$ `C1: CHECKED_OUT -> RESERVED` (not `AVAILABLE`!), Bob notified |
| 4 | `2026-07-20` | `Dave` | `borrow_book("dave", isbn)` | `available_copies()` ignores `RESERVED` $\rightarrow$ **rejected** (`C1` held for Bob) |
| 5 | `2026-07-21` | `Alice` | `borrow_book("alice", other_isbn)` | `Alice.can_borrow()` sees `pending_fine_cents == 500 > 0` $\rightarrow$ **rejected** |
| 6 | `2026-07-21` | `Bob` | `claim_reserved_copy("bob", isbn)` | Matches `C1.reserved_for == "bob"` $\rightarrow$ `C1: RESERVED -> CHECKED_OUT`, `B2` issued |

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import Enum, IntEnum, auto
import threading
from typing import Protocol
import uuid


class CopyStatus(Enum):
    AVAILABLE = auto()
    CHECKED_OUT = auto()
    RESERVED = auto()
    LOST = auto()


class MemberTier(IntEnum):
    STANDARD = 3
    PREMIUM = 10


class FineStrategy(Protocol):
    def calculate_cents(self, borrowal: Borrowal, as_of: date) -> int: ...


class CappedDailyFine:
    def __init__(self, daily_cents: int = 100, max_cents: int = 2500) -> None:
        self._daily_cents = daily_cents
        self._max_cents = max_cents

    def calculate_cents(self, borrowal: Borrowal, as_of: date) -> int:
        days = borrowal.overdue_days(as_of)
        return min(days * self._daily_cents, self._max_cents)


class WeekdayFine:
    def __init__(self, daily_cents: int = 100, max_cents: int = 2500) -> None:
        self._daily_cents = daily_cents
        self._max_cents = max_cents

    def calculate_cents(self, borrowal: Borrowal, as_of: date) -> int:
        end = borrowal.return_date or as_of
        if end <= borrowal.due_date:
            return 0
        total_days = (end - borrowal.due_date).days
        weekdays = sum(
            1
            for offset in range(total_days)
            if (borrowal.due_date + timedelta(days=offset)).weekday() < 5
        )
        return min(weekdays * self._daily_cents, self._max_cents)


class LibraryObserver(Protocol):
    def notify(self, member: Member, message: str) -> None: ...


@dataclass
class Book:
    isbn: str
    title: str
    author: str
    genre: str
    copies: list[BookCopy] = field(default_factory=list)

    def add_copy(self, copy_id: str) -> BookCopy:
        copy = BookCopy(copy_id=copy_id, book=self)
        self.copies.append(copy)
        return copy

    def available_copies(self) -> list[BookCopy]:
        return [c for c in self.copies if c.status == CopyStatus.AVAILABLE]


@dataclass
class BookCopy:
    copy_id: str
    book: Book
    status: CopyStatus = CopyStatus.AVAILABLE
    active_borrowal: Borrowal | None = None
    reserved_for_member_id: str | None = None
    hold_expires_on: date | None = None


@dataclass
class Member:
    member_id: str
    name: str
    tier: MemberTier = MemberTier.STANDARD
    active_borrowals: list[Borrowal] = field(default_factory=list)
    pending_fine_cents: int = 0

    def borrow_limit(self) -> int:
        return int(self.tier)

    def can_borrow(self, today: date) -> bool:
        has_overdue = any(b.is_overdue(today) for b in self.active_borrowals)
        return (
            not has_overdue
            and self.pending_fine_cents == 0
            and len(self.active_borrowals) < self.borrow_limit()
        )


@dataclass
class Borrowal:
    borrowal_id: str
    member: Member
    copy: BookCopy
    borrow_date: date
    due_date: date
    return_date: date | None = None

    def is_overdue(self, today: date) -> bool:
        check = self.return_date or today
        return check > self.due_date

    def overdue_days(self, today: date) -> int:
        if not self.is_overdue(today):
            return 0
        check = self.return_date or today
        return (check - self.due_date).days


@dataclass(frozen=True)
class Reservation:
    reservation_id: str
    member: Member
    isbn: str
    reserved_date: date


class Library:
    def __init__(self, fine_policy: FineStrategy | None = None, hold_days: int = 3) -> None:
        self._books: dict[str, Book] = {}
        self._members: dict[str, Member] = {}
        self._borrowals: dict[str, Borrowal] = {}
        self._reservations: dict[str, deque[Reservation]] = {}
        self._fine_policy: FineStrategy = fine_policy or CappedDailyFine()
        self._hold_days = hold_days
        self._isbn_locks: dict[str, threading.Lock] = {}
        self._global_lock = threading.Lock()
        self._observers: list[LibraryObserver] = []

    def add_observer(self, obs: LibraryObserver) -> None:
        self._observers.append(obs)

    def _lock_for_isbn(self, isbn: str) -> threading.Lock:
        with self._global_lock:
            return self._isbn_locks.setdefault(isbn, threading.Lock())

    def add_book(self, book: Book) -> None:
        self._books[book.isbn] = book
        self._reservations.setdefault(book.isbn, deque())

    def add_member(self, member: Member) -> None:
        self._members[member.member_id] = member

    def search_books(self, query: str, field_name: str = "title") -> list[Book]:
        q = query.lower()
        matches: list[Book] = []
        for book in self._books.values():
            val = getattr(book, field_name, "")
            if q in str(val).lower():
                matches.append(book)
        return matches

    def borrow_book(self, member_id: str, isbn: str, today: date, loan_days: int = 14) -> Borrowal:
        member = self._members[member_id]
        book = self._books[isbn]
        with self._lock_for_isbn(isbn):
            if not member.can_borrow(today):
                raise RuntimeError("Member ineligible to borrow (limit, overdue, or unpaid fine)")
            # Prefer a copy held specifically for this member first, then any AVAILABLE copy
            held = [
                c for c in book.copies
                if c.status == CopyStatus.RESERVED and c.reserved_for_member_id == member_id
            ]
            candidates = held or book.available_copies()
            if not candidates:
                raise RuntimeError("No available copies; join reservation queue")
            copy = candidates[0]
            copy.reserved_for_member_id = None
            copy.hold_expires_on = None
            borrowal = Borrowal(
                borrowal_id=str(uuid.uuid4()),
                member=member,
                copy=copy,
                borrow_date=today,
                due_date=today + timedelta(days=loan_days),
            )
            copy.status = CopyStatus.CHECKED_OUT
            copy.active_borrowal = borrowal
            member.active_borrowals.append(borrowal)
            self._borrowals[borrowal.borrowal_id] = borrowal
            return borrowal

    def return_book(self, borrowal_id: str, today: date) -> int:
        borrowal = self._borrowals[borrowal_id]
        isbn = borrowal.copy.book.isbn
        notify_target: tuple[Member, str] | None = None
        with self._lock_for_isbn(isbn):
            if borrowal.return_date is not None:
                raise RuntimeError("Copy already returned")
            borrowal.return_date = today
            fine_cents = self._fine_policy.calculate_cents(borrowal, today)
            if fine_cents > 0:
                borrowal.member.pending_fine_cents += fine_cents
            borrowal.member.active_borrowals.remove(borrowal)
            copy = borrowal.copy
            copy.active_borrowal = None

            q = self._reservations[isbn]
            if q:
                nxt = q.popleft()
                copy.status = CopyStatus.RESERVED
                copy.reserved_for_member_id = nxt.member.member_id
                copy.hold_expires_on = today + timedelta(days=self._hold_days)
                notify_target = (nxt.member, f"Copy {copy.copy_id} of '{copy.book.title}' is held for pickup")
            else:
                copy.status = CopyStatus.AVAILABLE

        if notify_target is not None:
            for obs in self._observers:
                obs.notify(*notify_target)
        return fine_cents

    def reserve_book(self, member_id: str, isbn: str, today: date) -> Reservation:
        member = self._members[member_id]
        with self._lock_for_isbn(isbn):
            if isbn not in self._books:
                raise KeyError("Unknown ISBN")
            res = Reservation(str(uuid.uuid4()), member, isbn, today)
            self._reservations[isbn].append(res)
            return res

    def expire_holds(self, today: date) -> int:
        released = 0
        for isbn, book in self._books.items():
            with self._lock_for_isbn(isbn):
                for copy in book.copies:
                    if copy.status == CopyStatus.RESERVED and copy.hold_expires_on and today > copy.hold_expires_on:
                        q = self._reservations[isbn]
                        if q:
                            nxt = q.popleft()
                            copy.reserved_for_member_id = nxt.member.member_id
                            copy.hold_expires_on = today + timedelta(days=self._hold_days)
                        else:
                            copy.status = CopyStatus.AVAILABLE
                            copy.reserved_for_member_id = None
                            copy.hold_expires_on = None
                        released += 1
        return released


if __name__ == "__main__":
    alerts: list[str] = []

    class CaptureObserver:
        def notify(self, member: Member, message: str) -> None:
            alerts.append(f"{member.member_id}:{message}")

    lib = Library()
    lib.add_observer(CaptureObserver())
    book = Book("978-0132350884", "Clean Code", "Robert Martin", "Software")
    book.add_copy("C1")
    lib.add_book(book)
    alice = Member("alice", "Alice", MemberTier.STANDARD)
    bob = Member("bob", "Bob", MemberTier.STANDARD)
    dave = Member("dave", "Dave", MemberTier.STANDARD)
    for m in (alice, bob, dave):
        lib.add_member(m)

    b1 = lib.borrow_book("alice", book.isbn, date(2026, 7, 1), loan_days=14)
    lib.reserve_book("bob", book.isbn, date(2026, 7, 3))
    fine = lib.return_book(b1.borrowal_id, date(2026, 7, 20))
    assert fine == 500
    assert alice.pending_fine_cents == 500
    assert book.copies[0].status == CopyStatus.RESERVED
    assert len(alerts) == 1 and alerts[0].startswith("bob:")

    # Walk-in Dave cannot steal Bob's held copy, and Alice is blocked by unpaid fine
    try:
        lib.borrow_book("dave", book.isbn, date(2026, 7, 20))
        raise AssertionError("Should reject walk-in on reserved copy")
    except RuntimeError:
        pass
    assert not alice.can_borrow(date(2026, 7, 21))

    # Bob claims his reserved copy cleanly
    b2 = lib.borrow_book("bob", book.isbn, date(2026, 7, 21))
    assert b2.copy.copy_id == "C1" and book.copies[0].status == CopyStatus.CHECKED_OUT
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Conflating `Book` and `BookCopy` | Cannot track individual barcode status or lost copies | Storing only `quantity: int` on `Book` | Separate title-level `Book` from physical `BookCopy` |
| Walk-in steals reserved copy | Queued reserver arrives to empty shelf | `return_book()` sets copy `AVAILABLE` instead of `RESERVED` | Transition directly to `RESERVED` with `reserved_for_member_id` and `hold_expires_on` |
| Last-copy race condition | Two members check out the same `BookCopy` | Unsynchronized `available_copies()` scan + status write | Lock per `isbn` in memory (or `SELECT ... FOR UPDATE SKIP LOCKED` on copy rows) |
| Floating-point fine drift | `\$0.01` mismatches when summing daily/fractional fees | Storing money in `float` | Store `pending_fine_cents` as exact integers |
| Zombie holds forever | Copy stays `RESERVED` indefinitely if reserver never picks it up | Missing hold-TTL reaper | Periodic `expire_holds()` promotes next reserver or marks `AVAILABLE` |

What breaks first in practice: **walk-in vs reservation races and uncollected holds**. If `return_book()` sets a copy to `AVAILABLE` and sends an async email, another borrower checks out the copy milliseconds later; setting `RESERVED` atomically in the return transaction plus running `expire_holds()` closes both gaps.

## 6. Interview Angles

**[Easy] Why separate `Book` from `BookCopy`, and why use internal UUIDs/copy IDs alongside ISBN?**
`Book` represents the bibliographic title (title, author, ISBN) while `BookCopy` represents one physical copy on a shelf that can be independently loaned, reserved, damaged, or marked `LOST`. ISBN identifies an edition, not individual physical barcodes; tracking distinct `copy_id`s lets the library retire a damaged copy or buy a new copy of the same edition cleanly.
**Cross-questions to expect:** How do you support searching by title, author, and ISBN? (Maintain secondary inverted/prefix indexes instead of scanning `books.values()` at scale.)
**Trap:** Putting `is_borrowed` directly on `Book`, which breaks as soon as the library owns two copies of the same book.

**[Medium] How do you prevent a walk-in borrower from taking a returned copy that someone else reserved?**
Inside the same per-ISBN critical section in `return_book()`, check the FIFO reservation queue before releasing the copy. If a reservation exists, pop it and transition the `BookCopy` directly from `CHECKED_OUT` to `RESERVED` tagged with `reserved_for_member_id` and a pickup deadline (`hold_expires_on`)—never passing through `AVAILABLE`—and notify that member after releasing the lock.
**Cross-questions to expect:** What happens if the notified reserver never picks it up? (Background `expire_holds` passes the hold to the next waiter or releases to `AVAILABLE`.)
**Trap:** Returning the copy to `AVAILABLE` first and relying on the reserver to race in and borrow it after reading an email.

**[Hard] Fine policies now vary by genre, member tier, holiday calendars, and promotional caps. How do you evolve `FineStrategy` without a class explosion or deploys per tweak?**
Replace hardcoded strategy subclasses with a **declarative rule/policy engine** where rules are stored as versioned data (`(genre, tier, daily_cents, grace_days, cap_cents, exclude_weekends)`), evaluated in deterministic priority order by a single `RuleBasedFineEvaluator` implementing `FineStrategy`. Librarians author changes in an admin UI that runs dry-run replay tests against historical closed borrowals and validates bounds (non-negative, capped) before promoting a rule version live.
**Cross-questions to expect:** How do you prevent a member from borrowing while a renewal is requested and a reservation is pending? (Block `renew()` whenever `len(reservations[isbn]) > 0`.)
**Trap:** Creating 24 subclasses like `PremiumSciFiHolidayFineCalculator` instead of composing rules or data-driven policy tables.

## 7. Takeaways & Connections

- Always model **Title (`Book`)** vs **Physical Copy (`BookCopy`)** separately so status and loans attach to physical items.
- Hold the per-ISBN lock across `return_book()` $\rightarrow$ reservation pop $\rightarrow$ `RESERVED` transition so walk-ins never jump the queue.
- Use integer cents for fines and run periodic hold expiration so `RESERVED` copies never stall indefinitely.
- Patterns & SOLID: [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Factory Pattern](../../03-design-patterns/01-creational/factory-pattern.md), [Open/Closed](../../02-solid-principles/02-open-closed.md).
- Practice next: [Design Hotel Management](../02-frequent-problems/11-design-hotel-management.md), [Design Inventory Management](24-design-inventory-management.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
