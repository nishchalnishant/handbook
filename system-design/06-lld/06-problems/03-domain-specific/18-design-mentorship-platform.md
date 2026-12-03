---
module: "System Design / Low-Level Design"
topic: "Design a Mentorship Platform"
subtopic: "Recurring availability + overrides, UTC interval overlap detection, per-mentor locking, Strategy matching, and Observer notifications"
prerequisites: ["../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../03-design-patterns/03-behavioral/observer-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "intermediate"
tags: ["06-lld", "lld", "mentorship-platform", "scheduling", "conflict-resolution", "strategy", "observer"]
status: "unread"
---

# Design a Mentorship Platform

```mermaid
classDiagram
    class BookingService {
        -availability_svc: AvailabilityService
        -matcher: MentorMatchStrategy
        -observers: list~BookingObserver~
        +book(mentor_id, mentee_id, start_utc, end_utc) Booking
        +cancel(booking_id, now_utc) Booking
    }
    class AvailabilityService {
        -recurring: dict~str, list~RecurringWindow~~
        -overrides: dict~tuple, DateOverride~
        +get_open_slots(mentor_id, day, duration_min) list~TimeSlot~
        +is_within_availability(mentor_id, start_utc, end_utc) bool
    }
    class Mentor {
        -mentor_id: str
        -timezone: str
        -skills: set~str~
    }
    class Booking {
        -booking_id: str
        -slot: TimeSlot
        -status: BookingStatus
    }
    class TimeSlot {
        +start_utc: datetime
        +end_utc: datetime
        +overlaps(other) bool
    }
    class MentorMatchStrategy {
        <<interface>>
        +score(mentee, mentor) float
    }
    class BookingObserver {
        <<interface>>
        +on_booking_event(booking, event) None
    }
    BookingService --> AvailabilityService : "checks windows"
    BookingService --> MentorMatchStrategy : "ranks mentors"
    BookingService o-- BookingObserver : "notifies"
    Booking "1" *-- "1" TimeSlot
    Booking "0..*" --> "1" Mentor
```

## 1. The Problem & Intuition

Asked at Amazon, Coursera, and LinkedIn. Design a mentorship platform where mentors publish recurring weekly availability and specific date overrides, mentees search open 1:1 slots and book sessions without double-booking, and cancellations enforce a 24-hour cutoff.

**Clarifying Q&A and scope:**

- *Recurring availability or one-off slots?* Both—weekly recurring windows (e.g., Mondays 09:00–17:00 UTC) plus per-date overrides (including full-day vacation blocks).
- *Session duration limits?* 30 minutes minimum, 2 hours (120 minutes) maximum.
- *Cancellation policy?* Allowed only when more than 24 hours remain before `start_utc`.
- *Timezone handling?* Store and compare all intervals in UTC (`datetime.timezone.utc`); convert to the user's IANA timezone only at the API presentation boundary.
- *In scope:* Availability & date overrides, open-slot enumeration, overlap-free atomic booking, 24-hour cancellation, and pluggable mentor recommendation.
- *Out of scope:* Payment checkout, video conferencing rooms, and multi-attendee billing (group sessions are covered in Interview Angles).

**Why naive designs break.** Storing times as formatted local strings breaks on Daylight Saving Time (DST) transitions and cross-timezone comparisons. Checking exact timestamp equality (`b.start == req_start`) misses partial overlaps like 10:00–11:00 colliding with 10:30–11:30. Finally, checking conflicts and inserting a booking without per-mentor synchronization lets two concurrent mentees book overlapping slots on the same mentor.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Classification | Responsibility & Ownership |
|---|---|---|
| `Mentor` / `Mentee` | Entities | User identities, IANA timezone string, skill/interest tags |
| `TimeSlot` | Value Object | Immutable UTC `[start_utc, end_utc)` interval with `overlaps()` |
| `RecurringWindow` | Value Object | `day_of_week`, `start_time`, `end_time`, `effective_from`, `effective_to` |
| `DateOverride` | Value Object | Specific `date` override (`is_blocked=True` or custom `[start, end)`) |
| `Booking` | Entity | Join entity linking `mentor_id` + `mentee_id` + `TimeSlot` + `BookingStatus` |
| `AvailabilityService` | Service | Resolves `DateOverride` over `RecurringWindow` and slices open slots |
| `BookingService` | Facade / Service | Guards per-mentor booking locks, conflict checks, and 24h cancellations |

### Interval overlap & GoF patterns

Two half-open UTC intervals $[s_1, e_1)$ and $[s_2, e_2)$ overlap if and only if:

$$s_1 < e_2 \quad \land \quad e_1 > s_2$$

Using strict inequalities (`<` and `>`) means back-to-back sessions (`[10:00, 11:00)` and `[11:00, 12:00)`) do **not** collide (`10:00 < 12:00` is true, but `11:00 > 11:00` is false).

- **Strategy (`MentorMatchStrategy`):** Decouples mentor ranking (e.g., `SkillAndAvailabilityMatchStrategy`) from `BookingService` so an ML ranker can drop in later.
- **Observer (`BookingObserver`):** Notifies email/calendar listeners on `CONFIRMED` and `CANCELLED` transitions without coupling notification code into booking transactions.
- **State enum (`BookingStatus`):** `CONFIRMED` and `CANCELLED` suffice for two states—full State pattern classes are intentionally **rejected** here to avoid boilerplate until `REQUESTED`, `IN_PROGRESS`, and `NO_SHOW` transitions appear.
- **Rejected (`Singleton`, `Factory`):** Inject `BookingService` and `AvailabilityService` via constructors for isolated parallel testing; `Booking` construction is a single call.

## 3. Worked Numerical / Trace Example

Mentor `Alice` sets recurring availability `Monday 09:00–12:00 UTC` and blocks `2026-07-13` via a `DateOverride(is_blocked=True)`. Trace concurrent booking requests on `2026-07-06` (Monday):

| Step | Thread / Caller | Operation | Check & State Transition |
|---|---|---|---|
| 1 | `AvailabilityService` | `get_open_slots("alice", 2026-07-06, 60)` | No override on `07-06` $\rightarrow$ uses Mon `09:00–12:00` $\rightarrow$ `[09–10, 10–11, 11–12]` |
| 2 | `AvailabilityService` | `get_open_slots("alice", 2026-07-13, 60)` | Override `is_blocked=True` shadows recurring rule $\rightarrow$ `[]` |
| 3 | Thread A (`Bob`) | `book("alice", "bob", 10:00, 11:00)` | Acquires `mentor_lock["alice"]`; duration $= 60\text{ min} \in [30, 120]$; inside `09:00–12:00`; 0 conflicts $\rightarrow$ creates `B1 (CONFIRMED)` |
| 4 | Thread B (`Carol`) | `book("alice", "carol", 10:30, 11:30)` | Waits on `mentor_lock["alice"]`; checks `B1`: `10:00 < 11:30` and `11:00 > 10:30` $\rightarrow$ **raises `SlotConflictError`** |
| 5 | `Bob` (`t = 2026-07-05 15:00`) | `cancel(B1)` | Hours remaining $= 19\text{ h} < 24\text{ h}$ $\rightarrow$ **raises `CancellationWindowError`** |
| 6 | `Bob` (`t = 2026-07-05 08:00`) | `cancel(B1)` | Hours remaining $= 26\text{ h} \ge 24\text{ h}$ $\rightarrow$ `B1.status = CANCELLED`, notifies observers |

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from enum import Enum, auto
import threading
from typing import Protocol
import uuid
from zoneinfo import ZoneInfo


class BookingStatus(Enum):
    CONFIRMED = auto()
    CANCELLED = auto()


class InvalidSlotError(ValueError):
    pass


class SlotUnavailableError(RuntimeError):
    pass


class SlotConflictError(RuntimeError):
    pass


class CancellationWindowError(RuntimeError):
    pass


@dataclass(frozen=True)
class TimeSlot:
    start_utc: datetime
    end_utc: datetime

    def __post_init__(self) -> None:
        if self.start_utc.tzinfo != timezone.utc or self.end_utc.tzinfo != timezone.utc:
            raise ValueError("TimeSlot requires UTC datetimes")
        if self.end_utc <= self.start_utc:
            raise InvalidSlotError("end_utc must be after start_utc")

    @property
    def duration_minutes(self) -> int:
        return int((self.end_utc - self.start_utc).total_seconds() // 60)

    def overlaps(self, other: TimeSlot) -> bool:
        return self.start_utc < other.end_utc and self.end_utc > other.start_utc

    def format_local(self, iana_tz: str) -> str:
        tz = ZoneInfo(iana_tz)
        s = self.start_utc.astimezone(tz).strftime("%Y-%m-%d %H:%M")
        e = self.end_utc.astimezone(tz).strftime("%H:%M")
        return f"{s}-{e} {iana_tz}"


@dataclass(frozen=True)
class RecurringWindow:
    day_of_week: int  # 0 = Monday .. 6 = Sunday
    start_time: time
    end_time: time
    effective_from: date
    effective_to: date | None = None


@dataclass(frozen=True)
class DateOverride:
    day: date
    is_blocked: bool
    start_time: time | None = None
    end_time: time | None = None


@dataclass
class Mentor:
    mentor_id: str
    name: str
    timezone_name: str
    skills: set[str] = field(default_factory=set)


@dataclass
class Mentee:
    mentee_id: str
    name: str
    interests: set[str] = field(default_factory=set)


@dataclass
class Booking:
    booking_id: str
    mentor_id: str
    mentee_id: str
    slot: TimeSlot
    status: BookingStatus = BookingStatus.CONFIRMED
    cancelled_at: datetime | None = None


class BookingObserver(Protocol):
    def on_booking_event(self, booking: Booking, event: str) -> None: ...


class MentorMatchStrategy(Protocol):
    def score(self, mentee: Mentee, mentor: Mentor, open_slot_count: int) -> float: ...


class SkillAndAvailabilityMatcher:
    def score(self, mentee: Mentee, mentor: Mentor, open_slot_count: int) -> float:
        if not mentee.interests:
            skill_ratio = 0.0
        else:
            skill_ratio = len(mentee.interests & mentor.skills) / len(mentee.interests)
        avail_bonus = min(open_slot_count, 5) / 5.0
        return 0.7 * skill_ratio + 0.3 * avail_bonus


class AvailabilityService:
    def __init__(self) -> None:
        self._recurring: dict[str, list[RecurringWindow]] = {}
        self._overrides: dict[tuple[str, date], DateOverride] = {}

    def add_recurring(self, mentor_id: str, window: RecurringWindow) -> None:
        self._recurring.setdefault(mentor_id, []).append(window)

    def set_override(self, mentor_id: str, override: DateOverride) -> None:
        self._overrides[(mentor_id, override.day)] = override

    def windows_for_day(self, mentor_id: str, day: date) -> list[TimeSlot]:
        ov = self._overrides.get((mentor_id, day))
        if ov is not None:
            if ov.is_blocked or ov.start_time is None or ov.end_time is None:
                return []
            return [
                TimeSlot(
                    datetime.combine(day, ov.start_time, tzinfo=timezone.utc),
                    datetime.combine(day, ov.end_time, tzinfo=timezone.utc),
                )
            ]
        slots: list[TimeSlot] = []
        for w in self._recurring.get(mentor_id, []):
            if w.day_of_week == day.weekday() and w.effective_from <= day:
                if w.effective_to is None or day <= w.effective_to:
                    slots.append(
                        TimeSlot(
                            datetime.combine(day, w.start_time, tzinfo=timezone.utc),
                            datetime.combine(day, w.end_time, tzinfo=timezone.utc),
                        )
                    )
        return slots

    def is_within_availability(self, mentor_id: str, req: TimeSlot) -> bool:
        day = req.start_utc.date()
        if req.end_utc.date() != day and req.end_utc.time() != time(0, 0):
            return False  # keep single-day window check simple
        return any(
            w.start_utc <= req.start_utc and req.end_utc <= w.end_utc
            for w in self.windows_for_day(mentor_id, day)
        )


class BookingService:
    def __init__(self, availability: AvailabilityService) -> None:
        self._availability = availability
        self._bookings: dict[str, Booking] = {}
        self._by_mentor: dict[str, list[Booking]] = {}
        self._mentor_locks: dict[str, threading.Lock] = {}
        self._registry_lock = threading.Lock()
        self._observers: list[BookingObserver] = []

    def add_observer(self, observer: BookingObserver) -> None:
        self._observers.append(observer)

    def _lock_for(self, mentor_id: str) -> threading.Lock:
        with self._registry_lock:
            return self._mentor_locks.setdefault(mentor_id, threading.Lock())

    def _notify(self, booking: Booking, event: str) -> None:
        for obs in self._observers:
            obs.on_booking_event(booking, event)

    def get_open_slots(self, mentor_id: str, day: date, duration_min: int = 60) -> list[TimeSlot]:
        step = timedelta(minutes=duration_min)
        with self._lock_for(mentor_id):
            active = [
                b.slot
                for b in self._by_mentor.get(mentor_id, [])
                if b.status == BookingStatus.CONFIRMED
            ]
        open_slots: list[TimeSlot] = []
        for win in self._availability.windows_for_day(mentor_id, day):
            cur = win.start_utc
            while cur + step <= win.end_utc:
                cand = TimeSlot(cur, cur + step)
                if not any(cand.overlaps(existing) for existing in active):
                    open_slots.append(cand)
                cur += step
        return open_slots

    def book(self, mentor_id: str, mentee_id: str, slot: TimeSlot) -> Booking:
        if not (30 <= slot.duration_minutes <= 120):
            raise InvalidSlotError("Session must be 30 to 120 minutes")
        if not self._availability.is_within_availability(mentor_id, slot):
            raise SlotUnavailableError("Requested slot outside mentor availability")

        with self._lock_for(mentor_id):
            existing = self._by_mentor.get(mentor_id, [])
            for b in existing:
                if b.status == BookingStatus.CONFIRMED and b.slot.overlaps(slot):
                    raise SlotConflictError("Time slot already booked")
            booking = Booking(str(uuid.uuid4()), mentor_id, mentee_id, slot)
            self._bookings[booking.booking_id] = booking
            self._by_mentor.setdefault(mentor_id, []).append(booking)

        self._notify(booking, "BOOKED")
        return booking

    def cancel(self, booking_id: str, now_utc: datetime) -> Booking:
        booking = self._bookings.get(booking_id)
        if booking is None:
            raise KeyError("Booking not found")
        with self._lock_for(booking.mentor_id):
            if booking.status == BookingStatus.CANCELLED:
                raise RuntimeError("Booking already cancelled")
            if booking.slot.start_utc - now_utc < timedelta(hours=24):
                raise CancellationWindowError("Cannot cancel within 24 hours of session")
            booking.status = BookingStatus.CANCELLED
            booking.cancelled_at = now_utc
        self._notify(booking, "CANCELLED")
        return booking


if __name__ == "__main__":
    events: list[str] = []

    class AuditObserver:
        def on_booking_event(self, booking: Booking, event: str) -> None:
            events.append(f"{event}:{booking.mentee_id}")

    avail = AvailabilityService()
    monday = date(2026, 7, 6)
    avail.add_recurring("alice", RecurringWindow(0, time(9, 0), time(12, 0), date(2026, 7, 1)))
    avail.set_override("alice", DateOverride(date(2026, 7, 13), is_blocked=True))

    svc = BookingService(avail)
    svc.add_observer(AuditObserver())
    assert len(svc.get_open_slots("alice", monday, 60)) == 3
    assert svc.get_open_slots("alice", date(2026, 7, 13), 60) == []

    # Concurrent double-book attempt on overlapping slots
    s1 = TimeSlot(datetime(2026, 7, 6, 10, 0, tzinfo=timezone.utc), datetime(2026, 7, 6, 11, 0, tzinfo=timezone.utc))
    s2 = TimeSlot(datetime(2026, 7, 6, 10, 30, tzinfo=timezone.utc), datetime(2026, 7, 6, 11, 30, tzinfo=timezone.utc))
    outcomes: list[str] = []
    out_lock = threading.Lock()

    def try_book(mentee: str, sl: TimeSlot) -> None:
        try:
            svc.book("alice", mentee, sl)
            with out_lock:
                outcomes.append("ok")
        except SlotConflictError:
            with out_lock:
                outcomes.append("conflict")

    t1 = threading.Thread(target=try_book, args=("bob", s1))
    t2 = threading.Thread(target=try_book, args=("carol", s2))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    assert sorted(outcomes) == ["conflict", "ok"]

    # Cancellation cutoff check + local timezone formatting
    b_ok = next(iter(svc._bookings.values()))
    assert "2026-07-06" in b_ok.slot.format_local("Asia/Kolkata")
    svc.cancel(b_ok.booking_id, datetime(2026, 7, 5, 8, 0, tzinfo=timezone.utc))
    assert len(svc.get_open_slots("alice", monday, 60)) == 3
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Double-booked overlapping slot | Two confirmed bookings overlap for one mentor | Check-then-insert outside lock or unique index only on exact `(start, end)` | Per-mentor lock in memory; PostgreSQL `EXCLUDE USING gist` range constraint in DB |
| Local time stored instead of UTC | Recurring slots shift by 1 hour across DST or fail across timezones | Storing naive wall-clock datetimes or pre-expanded UTC timestamps | Store recurring rules as `(local_wall_time, iana_tz)` and materialize UTC slots dynamically |
| Boundary rejection of back-to-back slots | 11:00–12:00 fails when 10:00–11:00 is booked | Using `<=` / `>=` instead of `<` / `>` in overlap check | Half-open intervals `[start, end)` with `s1 < e2 and e1 > s2` |
| Global lock across all mentors | Booking Mentor A stalls Mentor B | Single `BookingService` lock | Partition locks by `mentor_id` |
| Observer failure aborts booking | Email SMTP timeout rolls back confirmed booking | Calling synchronous I/O observers inside critical section | Notify observers after releasing lock, or publish to async outbox |

What breaks first in practice: **DST transitions on recurring availability** and **partial-overlap races**. Storing recurring rules as fixed UTC offsets causes a mentor's "09:00 AM New York" slot to jump to 08:00 AM or 10:00 AM when clocks change, and unique SQL constraints on `(mentor_id, start_at, end_at)` miss staggered overlaps like `10:00–11:00` vs `10:30–11:30` (requiring PostgreSQL range exclusion constraints or `SELECT ... FOR UPDATE` on the mentor row).

## 6. Interview Angles

**[Easy] Why do we check `a.start < b.end and a.end > b.start` instead of exact equality?**
Because a booking at `10:30–11:30` does not match `10:00–11:00` by start/end timestamps yet still overlaps by 30 minutes. Using strict inequalities covers partial left, partial right, and full containment while allowing adjacent back-to-back sessions (`10:00–11:00` and `11:00–12:00`) cleanly.
**Cross-questions to expect:** How do you query overlaps in SQL efficiently? (Index on `(mentor_id, start_at)` and filter `start_at < req_end AND end_at > req_start`.)
**Trap:** Using `<=` and `>=`, which wrongly blocks back-to-back appointments.

**[Medium] How do recurring weekly schedules, date overrides, and multi-timezone users interact?**
Evaluate `DateOverride` first for a requested calendar day—if a blocked override exists, return empty; if a custom window override exists, use it instead of `RecurringWindow`. For multi-timezone support across DST boundaries, store recurring rules as local wall-clock time plus the mentor's IANA timezone (`America/New_York`), materialize concrete `TimeSlot`s into UTC instants for conflict checks and bookings, and convert UTC back to each viewer's IANA zone on display.
**Cross-questions to expect:** What happens during the 01:00–02:00 AM DST fall-back hour? (Disambiguate via `fold=0` / standard rule so the recurring slot maps deterministically.)
**Trap:** Storing recurring rules as UTC `time(9, 0)` permanently—that drifts by an hour twice a year for mentors in DST zones.

**[Hard] How do you prevent double-booking at database scale, and how do you extend this to group sessions?**
In a single service, per-mentor locks serialize conflict checks; across stateless API servers, lock the `mentor` row with `SELECT ... FOR UPDATE` inside a transaction or enforce a PostgreSQL `EXCLUDE USING gist (mentor_id WITH =, tstzrange(start_at, end_at) WITH &&) WHERE (status = 'CONFIRMED')` constraint so overlapping inserts fail atomically at the DB engine. To support group sessions, add `max_capacity: int` and `attendees: list[str]` to `Session`, and reject new bookings only when `len(attendees) >= max_capacity` (while checking that the same mentee is not double-booked).
**Cross-questions to expect:** What about back-fill migration if old recurring slots were stored in raw UTC? (Map each mentor's historical UTC window through their IANA zone on `effective_from` to recover intended local wall time.)
**Trap:** Relying on a standard `UNIQUE (mentor_id, start_at, end_at)` index, which still lets `10:00–11:00` and `10:30–11:30` both insert.

## 7. Takeaways & Connections

- Half-open UTC intervals (`s1 < e2 and e1 > s2`) detect every overlap case while permitting back-to-back sessions.
- Evaluate `DateOverride` before `RecurringWindow`, and store recurring rules with IANA timezone context if DST applies.
- Guard conflict-check-plus-insert atomically per `mentor_id` (or with DB range exclusion constraints).
- Patterns & SOLID: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md).
- Practice next: [Design Ride-Sharing](22-design-ride-sharing.md), [Design Food Delivery](../02-frequent-problems/14-design-food-delivery.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
