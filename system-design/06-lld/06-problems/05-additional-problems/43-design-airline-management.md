---
module: "System Design / Low-Level Design"
topic: "Design an Airline Management System"
subtopic: "Two-phase seat hold with TTL expiry, per-flight locking, Itinerary multi-leg rollback, and fare Strategy"
prerequisites: ["../../03-design-patterns/03-behavioral/state-pattern.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "hard"
tags: ["06-lld", "lld", "airline-management", "flight-booking", "state-pattern", "concurrency"]
status: "unread"
---

# Design an Airline Management System

```mermaid
flowchart LR
    Search["FlightSearchService"] --> Flight["Flight (ReentrantLock + SeatHolds Map)"]
    Flight -->|"holdSeat(14C, P1)"| Hold["SeatHold (10-min TTL)"]
    Seat["Seat (AVAILABLE -> HELD -> BOOKED)"] --> Flight
    Hold -->|"confirmBooking + Payment"| Booking["Booking (CONFIRMED / CANCELLED)"]
    Flight -->|"uses"| Fare["FarePricingStrategy (Economy / Business / Dynamic)"]
    Itin["Itinerary (Sorted Lock Order)"] -->|"atomic holdAllLegs / rollback"| Flight
```

## 1. The Problem & Intuition

A seat hold is a lease: it protects inventory during slow checkout and must expire on its own, which is the same State-plus-timeout idea as the BookMyShow seat lock but with multi-leg itineraries that can fail halfway.

**Prompt:** Design the core booking engine of an airline management system: search flights by route and date, view the seat map by class (`ECONOMY`, `BUSINESS`), temporarily hold a specific seat (e.g., `14C`) while the passenger pays, confirm the booking once payment succeeds, expire abandoned holds automatically after a TTL (default 10 minutes), and cancel confirmed bookings with refunds.

### Clarifying Questions & Scope

- **Single vs. connecting flights:** Focus on a single flight leg (`origin`, `destination`, `flightNumber`), then extend to multi-leg `Itinerary` bookings.
- **Seat classes:** `ECONOMY` and `BUSINESS` with distinct seat blocks and pricing.
- **Seat assignment:** Explicit seat selection at booking time (`14C`).
- **Overbooking:** Strictly bounded by physical seat count in base design; cover overbooking + waitlist as an extension.
- **Cancellation & hold TTL:** Full refund on cancellation before departure; default 10-minute configurable hold TTL.
- **Concurrency:** High concurrent traffic on popular flights when a sale opens.

**In scope:** Flight search, seat map, atomic TTL-bound `holdSeat`, `confirmBooking`, lazy + scheduled `releaseExpiredHolds`, `cancelBooking`, `FarePricingStrategy`, multi-leg `Itinerary` rollback. **Out of scope:** Loyalty miles, baggage check-in, boarding passes, live payment gateway HTTP integration.

### The Core Naive Bug

Confirming a seat directly on click—or checking `seat.isAvailable()` while the user spends 2 minutes entering card details and 3D-Secure OTP—creates two opposite bugs: either another passenger steals seat `14C` mid-checkout, or locking the seat indefinitely without a TTL permanently leaks inventory whenever a user closes their browser tab. The canonical fix for perishable inventory (flights, concerts, hotels) is **two-phase reservation**: a soft, TTL-bounded `SeatHold` followed by atomic `confirmBooking` (or automatic expiry).

## 2. First-Principles Mechanics

### Core Entities & Ownership

| Entity | Responsibility | Key Fields / Invariants |
|---|---|---|
| `Flight` | Owns seat map (`seats`), active `seatHolds`, and a per-flight `ReentrantLock` | Single synchronization boundary for `holdSeat`, `confirmBooking`, `releaseExpiredHolds`, `cancelBooking` |
| `Seat` | Physical seat (`seatNumber`, `seatClass`, `status`) | Transitions cleanly: `AVAILABLE -> HELD -> BOOKED` (and back to `AVAILABLE` on expiry/cancel) |
| `SeatHold` | Soft reservation with `holdId`, `passengerId`, `createdAt`, `expiresAt` | Valid only while `now <= expiresAt` |
| `Booking` | Confirmed PNR/booking linking `flight`, `seat`, `passengerId`, `payment`, `status` | Created only after `PaymentStatus.SUCCESS` |
| `PaymentTransaction` | Records `amount`, `status` (`SUCCESS`, `FAILED`, `REFUNDED`) | Updated on booking or cancellation |
| `FarePricingStrategy` | Strategy interface returning fare by `SeatClass` (extensible to dynamic demand) | `FixedFarePricing` |
| `FlightSearchService` | Indexes flights by `flightId` and filters `(origin, destination, date)` | Read-only search across flights |

### Patterns Justified vs. Rejected

- **State (`SeatStatus` transitions on `Seat`):** Justified to govern `AVAILABLE`, `HELD`, and `BOOKED` transitions inside `Flight`'s lock without leaky flags.
- **Strategy (`FarePricingStrategy`):** Justified because cabin fares and dynamic/seasonal demand rules vary independently of booking mechanics.
- **Factory (Optional for aircraft seat-map templates):** Justified if `Boeing737Factory` vs `A350Factory` instantiate different cabin row layouts.
- **Observer (Extension for Waitlist):** Justified when `cancelBooking` notifies the next waitlisted passenger to claim a newly freed seat.
- **Singleton (Rejected for `Flight` / `Booking`):** Thousands of active flights run concurrently; scope locks per `Flight`.

## 3. Worked Numerical / Trace Example

Flight `AA100` (`JFK -> LAX`, `2026-09-01`), `holdTtl = 10 minutes`. `FixedFarePricing`: `ECONOMY = \$250.00`, `BUSINESS = \$900.00`.

| Step | Time | Call / Event | Lock & TTL Evaluation | Seat State |
|---|---|---|---|---|
| 1 | `10:00:00` | `holdSeat("14C", "P1")` | Acquires `AA100.lock`, `evictExpiredHolds()`, `14C` is `AVAILABLE` | `14C = HELD` (`H001`, expires `10:10:00`) |
| 2 | `10:01:00` | `holdSeat("14C", "P2")` | `14C` is `HELD` and `10:01 < 10:10` | Throws `SeatUnavailableException` |
| 3 | `10:03:00` | `confirmBooking("H001", txnSUCCESS)` | `10:03 < 10:10` (valid), `PaymentStatus.SUCCESS` | `14C = BOOKED`; `Booking B001` (`\$250.00`) |
| 4 | `10:20:00` | `cancelBooking(B001)` | `B001` is `CONFIRMED`; `txn -> REFUNDED` | `14C = AVAILABLE`, `B001 = CANCELLED` |
| 5 | `11:00:00` | `holdSeat("14D", "P2")` (abandoned) | `H002` expires `11:10:00` | `14D = HELD` |
| 6 | `11:11:00` | `holdSeat("14D", "P3")` | `evictExpiredHolds()` sees `11:11 > 11:10` $\rightarrow$ frees `14D` | `14D = HELD` by `P3` (`H003`); `H002` rejected if retried |

## 4. Minimal Code / Config / Execution Pattern

Self-contained compilable Java implementation including `FlightSearchService`, `FixedFarePricing`, `Itinerary` multi-leg sorted-lock rollback, scenario verification, and all 3 concurrency tests:

```java
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.*;
import java.util.concurrent.locks.ReentrantLock;

enum SeatStatus { AVAILABLE, HELD, BOOKED }
enum SeatClass { ECONOMY, BUSINESS }
enum PaymentStatus { SUCCESS, FAILED, REFUNDED }
enum BookingStatus { CONFIRMED, CANCELLED }

class SeatUnavailableException extends RuntimeException {
    public SeatUnavailableException(String message) { super(message); }
}

class HoldExpiredException extends RuntimeException {
    public HoldExpiredException(String message) { super(message); }
}

class PaymentFailedException extends RuntimeException {
    public PaymentFailedException(String message) { super(message); }
}

class ItineraryUnavailableException extends RuntimeException {
    public ItineraryUnavailableException(String message, Throwable cause) { super(message, cause); }
}

interface FarePricingStrategy {
    double getFare(SeatClass seatClass);
}

class FixedFarePricing implements FarePricingStrategy {
    private final Map<SeatClass, Double> fares = Map.of(
        SeatClass.ECONOMY, 250.0,
        SeatClass.BUSINESS, 900.0
    );

    @Override
    public double getFare(SeatClass seatClass) { return fares.get(seatClass); }
}

class Seat {
    private final String seatNumber;
    private final SeatClass seatClass;
    private volatile SeatStatus status = SeatStatus.AVAILABLE;

    public Seat(String seatNumber, SeatClass seatClass) {
        this.seatNumber = seatNumber;
        this.seatClass = seatClass;
    }

    public boolean isAvailable() { return status == SeatStatus.AVAILABLE; }
    public void markHeld() { status = SeatStatus.HELD; }
    public void markBooked() { status = SeatStatus.BOOKED; }
    public void markAvailable() { status = SeatStatus.AVAILABLE; }
    public String getSeatNumber() { return seatNumber; }
    public SeatClass getSeatClass() { return seatClass; }
    public SeatStatus getStatus() { return status; }
}

class SeatHold {
    private final String holdId;
    private final String flightId;
    private final String seatNumber;
    private final String passengerId;
    private final Instant createdAt;
    private final Instant expiresAt;

    public SeatHold(String holdId, String flightId, String seatNumber, String passengerId,
                    Instant createdAt, Instant expiresAt) {
        this.holdId = holdId;
        this.flightId = flightId;
        this.seatNumber = seatNumber;
        this.passengerId = passengerId;
        this.createdAt = createdAt;
        this.expiresAt = expiresAt;
    }

    public boolean isExpired() { return Instant.now().isAfter(expiresAt); }
    public String getHoldId() { return holdId; }
    public String getFlightId() { return flightId; }
    public String getSeatNumber() { return seatNumber; }
    public String getPassengerId() { return passengerId; }
}

class PaymentTransaction {
    private final String transactionId;
    private final double amount;
    private PaymentStatus status;

    public PaymentTransaction(String transactionId, double amount, PaymentStatus status) {
        this.transactionId = transactionId;
        this.amount = amount;
        this.status = status;
    }

    public double getAmount() { return amount; }
    public PaymentStatus getStatus() { return status; }
    public void setStatus(PaymentStatus status) { this.status = status; }
}

class Booking {
    private final String bookingId;
    private final Flight flight;
    private final Seat seat;
    private final String passengerId;
    private final PaymentTransaction payment;
    private BookingStatus status;
    private final Instant bookedAt;

    public Booking(String bookingId, Flight flight, Seat seat, String passengerId,
                   PaymentTransaction payment, BookingStatus status, Instant bookedAt) {
        this.bookingId = bookingId;
        this.flight = flight;
        this.seat = seat;
        this.passengerId = passengerId;
        this.payment = payment;
        this.status = status;
        this.bookedAt = bookedAt;
    }

    public Seat getSeat() { return seat; }
    public PaymentTransaction getPayment() { return payment; }
    public BookingStatus getStatus() { return status; }
    public void setStatus(BookingStatus status) { this.status = status; }
}

class Flight {
    private final String flightId;
    private final String origin;
    private final String destination;
    private final LocalDateTime departureTime;
    final Map<String, Seat> seats = new HashMap<>();
    final Map<String, SeatHold> seatHolds = new HashMap<>();
    private final ReentrantLock lock = new ReentrantLock();
    private final Duration holdTtl;

    public Flight(String flightId, String origin, String destination, LocalDateTime departureTime,
                  List<Seat> seatList, Duration holdTtl) {
        this.flightId = flightId;
        this.origin = origin;
        this.destination = destination;
        this.departureTime = departureTime;
        this.holdTtl = holdTtl;
        for (Seat s : seatList) seats.put(s.getSeatNumber(), s);
    }

    public String getFlightId() { return flightId; }
    public String getOrigin() { return origin; }
    public String getDestination() { return destination; }
    public LocalDateTime getDepartureTime() { return departureTime; }
    public Seat getSeat(String seatNumber) { return seats.get(seatNumber); }

    private void evictExpiredHolds() {
        Iterator<Map.Entry<String, SeatHold>> it = seatHolds.entrySet().iterator();
        while (it.hasNext()) {
            Map.Entry<String, SeatHold> entry = it.next();
            if (entry.getValue().isExpired()) {
                Seat seat = seats.get(entry.getKey());
                if (seat != null && seat.getStatus() == SeatStatus.HELD) seat.markAvailable();
                it.remove();
            }
        }
    }

    public SeatHold holdSeat(String seatNumber, String passengerId) {
        lock.lock();
        try {
            evictExpiredHolds();
            Seat seat = seats.get(seatNumber);
            if (seat == null) throw new NoSuchElementException("No such seat: " + seatNumber);
            if (!seat.isAvailable()) throw new SeatUnavailableException("Seat " + seatNumber + " is not available");
            Instant now = Instant.now();
            SeatHold hold = new SeatHold(
                UUID.randomUUID().toString(), flightId, seatNumber, passengerId, now, now.plus(holdTtl));
            seat.markHeld();
            seatHolds.put(seatNumber, hold);
            return hold;
        } finally {
            lock.unlock();
        }
    }

    public void releaseSeat(String seatNumber) {
        lock.lock();
        try {
            seatHolds.remove(seatNumber);
            Seat seat = seats.get(seatNumber);
            if (seat != null && seat.getStatus() == SeatStatus.HELD) seat.markAvailable();
        } finally {
            lock.unlock();
        }
    }

    private SeatHold findHoldById(String holdId) {
        for (SeatHold hold : seatHolds.values()) {
            if (hold.getHoldId().equals(holdId)) return hold;
        }
        return null;
    }

    public Booking confirmBooking(String holdId, PaymentTransaction payment) {
        lock.lock();
        try {
            SeatHold hold = findHoldById(holdId);
            if (hold == null) throw new NoSuchElementException("No such hold: " + holdId);
            if (hold.isExpired()) {
                seatHolds.remove(hold.getSeatNumber());
                Seat seat = seats.get(hold.getSeatNumber());
                if (seat != null) seat.markAvailable();
                throw new HoldExpiredException("Seat hold expired");
            }
            if (payment.getStatus() != PaymentStatus.SUCCESS) {
                throw new PaymentFailedException("Payment did not succeed");
            }
            Seat seat = seats.get(hold.getSeatNumber());
            seat.markBooked();
            seatHolds.remove(hold.getSeatNumber());
            return new Booking(UUID.randomUUID().toString(), this, seat, hold.getPassengerId(),
                payment, BookingStatus.CONFIRMED, Instant.now());
        } finally {
            lock.unlock();
        }
    }

    public int releaseExpiredHolds() {
        lock.lock();
        try {
            List<String> expired = new ArrayList<>();
            for (Map.Entry<String, SeatHold> entry : seatHolds.entrySet()) {
                if (entry.getValue().isExpired()) expired.add(entry.getKey());
            }
            for (String seatNumber : expired) {
                seatHolds.remove(seatNumber);
                Seat seat = seats.get(seatNumber);
                if (seat != null && seat.getStatus() == SeatStatus.HELD) seat.markAvailable();
            }
            return expired.size();
        } finally {
            lock.unlock();
        }
    }

    public void cancelBooking(Booking booking) {
        lock.lock();
        try {
            if (booking.getStatus() != BookingStatus.CONFIRMED) {
                throw new IllegalStateException("Only confirmed bookings can be cancelled");
            }
            booking.getPayment().setStatus(PaymentStatus.REFUNDED);
            booking.getSeat().markAvailable();
            booking.setStatus(BookingStatus.CANCELLED);
        } finally {
            lock.unlock();
        }
    }
}

class FlightSearchService {
    private final Map<String, Flight> flightsById = new HashMap<>();

    public void addFlight(Flight flight) { flightsById.put(flight.getFlightId(), flight); }

    public List<Flight> searchFlights(String origin, String destination, LocalDate date) {
        List<Flight> results = new ArrayList<>();
        for (Flight f : flightsById.values()) {
            if (f.getOrigin().equalsIgnoreCase(origin)
                    && f.getDestination().equalsIgnoreCase(destination)
                    && f.getDepartureTime().toLocalDate().equals(date)) {
                results.add(f);
            }
        }
        return results;
    }
}

class Itinerary {
    private final List<Flight> legs;

    public Itinerary(List<Flight> legs) {
        this.legs = new ArrayList<>(legs);
        // Canonical ordering avoids deadlocks if legs acquire concurrent locks
        this.legs.sort(Comparator.comparing(Flight::getFlightId));
    }

    public List<SeatHold> holdAllLegs(Map<String, String> seatByFlightId, String passengerId) {
        List<SeatHold> acquired = new ArrayList<>();
        Map<String, Flight> byId = new HashMap<>();
        for (Flight f : legs) byId.put(f.getFlightId(), f);
        try {
            for (Flight leg : legs) {
                acquired.add(leg.holdSeat(seatByFlightId.get(leg.getFlightId()), passengerId));
            }
            return acquired;
        } catch (SeatUnavailableException e) {
            for (SeatHold hold : acquired) {
                byId.get(hold.getFlightId()).releaseSeat(hold.getSeatNumber());
            }
            throw new ItineraryUnavailableException("Could not hold seats for full itinerary", e);
        }
    }
}

public class AirlineDemo {
    static Flight makeFlight(Duration ttl) {
        List<Seat> seats = new ArrayList<>();
        seats.add(new Seat("14C", SeatClass.ECONOMY));
        for (int i = 0; i < 20; i++) seats.add(new Seat("R" + i, SeatClass.ECONOMY));
        return new Flight("AA100", "JFK", "LAX", LocalDateTime.of(2026, 9, 1, 9, 0), seats, ttl);
    }

    static void testWorkedScenario() {
        FlightSearchService search = new FlightSearchService();
        Flight f = makeFlight(Duration.ofMinutes(10));
        search.addFlight(f);
        if (search.searchFlights("JFK", "LAX", LocalDate.of(2026, 9, 1)).size() != 1) {
            throw new AssertionError("Expected 1 flight");
        }
        SeatHold hold = f.holdSeat("14C", "P1");
        double fare = new FixedFarePricing().getFare(SeatClass.ECONOMY);
        Booking b = f.confirmBooking(hold.getHoldId(), new PaymentTransaction("T1", fare, PaymentStatus.SUCCESS));
        if (f.getSeat("14C").getStatus() != SeatStatus.BOOKED) throw new AssertionError("Expected BOOKED");
        f.cancelBooking(b);
        if (f.getSeat("14C").getStatus() != SeatStatus.AVAILABLE || b.getPayment().getStatus() != PaymentStatus.REFUNDED) {
            throw new AssertionError("Cancel/refund failed");
        }
    }

    static void testExactlyOneHoldWins() throws InterruptedException {
        Flight flight = makeFlight(Duration.ofMinutes(10));
        List<SeatHold> succeeded = Collections.synchronizedList(new ArrayList<>());
        List<Integer> failed = Collections.synchronizedList(new ArrayList<>());
        List<Thread> threads = new ArrayList<>();
        for (int i = 0; i < 50; i++) {
            final int idx = i;
            threads.add(new Thread(() -> {
                try {
                    succeeded.add(flight.holdSeat("14C", "PASSENGER-" + idx));
                } catch (SeatUnavailableException e) {
                    failed.add(idx);
                }
            }));
        }
        for (Thread t : threads) t.start();
        for (Thread t : threads) t.join();
        if (succeeded.size() != 1 || failed.size() != 49 || flight.getSeat("14C").getStatus() != SeatStatus.HELD) {
            throw new AssertionError("Hold race failed");
        }
    }

    static void testExpiredHoldReleasesSeat() throws InterruptedException {
        Flight flight = makeFlight(Duration.ofMillis(150));
        SeatHold hold = flight.holdSeat("R0", "PASSENGER-A");
        Thread.sleep(250);
        if (flight.releaseExpiredHolds() != 1 || flight.getSeat("R0").getStatus() != SeatStatus.AVAILABLE) {
            throw new AssertionError("Expiry sweep failed");
        }
        SeatHold newHold = flight.holdSeat("R0", "PASSENGER-B");
        if (newHold == null || flight.getSeat("R0").getStatus() != SeatStatus.HELD) {
            throw new AssertionError("Re-hold failed");
        }
        boolean rejected = false;
        try {
            flight.confirmBooking(hold.getHoldId(), new PaymentTransaction("TXN-1", 250.0, PaymentStatus.SUCCESS));
        } catch (NoSuchElementException | HoldExpiredException e) {
            rejected = true;
        }
        if (!rejected) throw new AssertionError("Stale hold should be rejected");
    }

    static void testConcurrentHoldAndConfirmDistinctSeats() throws InterruptedException {
        Flight flight = makeFlight(Duration.ofMinutes(10));
        List<Booking> bookings = Collections.synchronizedList(new ArrayList<>());
        List<Thread> threads = new ArrayList<>();
        for (int i = 0; i < 20; i++) {
            final String seatNo = "R" + i;
            threads.add(new Thread(() -> {
                SeatHold h = flight.holdSeat(seatNo, "P-" + seatNo);
                bookings.add(flight.confirmBooking(h.getHoldId(),
                    new PaymentTransaction("TXN-" + seatNo, 250.0, PaymentStatus.SUCCESS)));
            }));
        }
        for (Thread t : threads) t.start();
        for (Thread t : threads) t.join();
        if (bookings.size() != 20) throw new AssertionError("Expected 20 bookings");
    }

    public static void main(String[] args) throws InterruptedException {
        testWorkedScenario();
        testExactlyOneHoldWins();
        testExpiredHoldReleasesSeat();
        testConcurrentHoldAndConfirmDistinctSeats();
        System.out.println("AirlineDemo: all scenario & concurrency tests passed.");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Instant booking without hold | Seat stolen during 3D-Secure card prompt | No temporary `HELD` reservation state | Two-phase `holdSeat` (10-min TTL) $\rightarrow$ `confirmBooking` |
| Abandoned holds leak seats | Unpaid holds stay `HELD` forever on quiet flights | Relying only on lazy eviction during next `holdSeat` | Pair lazy eviction (`evictExpiredHolds()`) with a scheduled background sweeper (`releaseExpiredHolds()`) |
| Confirming at exact TTL boundary | Race between expiry sweeper and `confirmBooking` | `isExpired()` checked outside the flight lock | Check expiry and flip `SeatStatus` inside the same per-flight lock (or atomic DB `UPDATE ... WHERE expires_at > NOW()`) |
| Multi-leg itinerary partial booking | Passenger booked on `JFK->ORD`, fails on `ORD->LAX` | Holding legs sequentially without rollback | Wrap legs in `Itinerary.holdAllLegs()`, lock in sorted `flightId` order, and roll back acquired holds on failure |
| Payment fails on confirm | Hold destroyed prematurely, forcing user to lose seat | Removing `SeatHold` before checking `PaymentStatus.SUCCESS` | Retain `SeatHold` on payment failure until TTL expires so user can retry card |
| Stale GDS cache oversell | Partner travel agencies sell already-booked seats | External GDS caches availability asynchronously | Enforce authoritative inventory commit on the airline PSS (`confirm` against live DB) + bounded overbooking/reaccommodation policy |

**What breaks first in practice:** Irregular operations (IROPS) and GDS cache staleness. When one storm cancels a 200-seat flight, rebooking 200 passengers onto scarce remaining flights simultaneously exposes any lack of deterministic priority policies (cabin class, loyalty tier, connecting-flight urgency) and causes thundering-herd seat contention across partner GDS channels.

## 6. Interview Angles

**[Easy] Why use two-phase `holdSeat` + `confirmBooking` instead of booking in one call, and how does cancelling a hold differ from cancelling a booking?**
Payment flows (card entry, 3D-Secure, retries) take tens of seconds or minutes; without a TTL-bounded `SeatHold`, another passenger can snatch the seat mid-checkout, or a crashed client can lock a seat forever. Cancelling/expiring a hold is pure inventory cleanup with no money moved, whereas cancelling a confirmed `Booking` is a business event that triggers a `PaymentTransaction` refund and waitlist notification.
**Cross-questions to expect:** What happens if payment fails during `confirmBooking`? (Keep the hold alive until its TTL expires so the user can retry another card.)
**Trap:** Removing the `SeatHold` before verifying `PaymentStatus.SUCCESS`.

**[Medium] Explain per-flight locking, the TTL boundary race, and lazy vs. background hold expiry.**
Scoping `ReentrantLock` per `Flight` lets thousands of flights run concurrently without blocking each other while making `holdSeat`, `confirmBooking`, and `releaseExpiredHolds` mutually atomic on a single flight's seat map. Because `confirmBooking` checks `hold.isExpired()` inside that same lock, a hold can never both expire and confirm simultaneously. Lazy eviction inside `holdSeat` prevents stale holds from blocking new callers, while a periodic `ScheduledExecutorService` sweep cleans up quiet flights with no incoming requests.
**Cross-questions to expect:** How would you add overbooking + a waitlist? (Compare `bookedCount < classCapacity + overbookLimit` and notify waitlisted passengers via Observer on `cancelBooking`.)
**Trap:** Using a global lock across all flights, or relying solely on lazy eviction without a background sweeper.

**[Hard] Design multi-leg connecting itineraries without deadlocks, and handle irregular operations (mass flight cancellation) + stale GDS caches.**
For connecting flights (`Itinerary`), acquire holds across all legs in a globally consistent sorted order (`flightId`) and roll back any already-acquired `SeatHold`s inside a `catch` block if any downstream leg fails—or use a Saga with short holds in distributed microservices. For IROPS (one cancelled flight rebooking 200+ passengers), run an auditable priority-queue rebooking engine scoring passengers deterministically (tight connection $\rightarrow$ cabin/tier $\rightarrow$ check-in time) with an immutable audit log of seat assignments. For third-party GDS partners reading cached availability, treat GDS search as advisory only and enforce authoritative atomic CAS / `SELECT FOR UPDATE` at the airline core during `hold`/`confirm`, absorbing rare race oversells via configured overbooking buffers and automated upgrade/compensation rules.
**Cross-questions to expect:** Why sort legs by `flightId` before holding? (Eliminates circular wait deadlocks when two users book `A->B` and `B->A` concurrently.)
**Trap:** Leaving leg 1 `CONFIRMED` when leg 2 fails, stranding the traveler at a layover airport.

## 7. Takeaways & Connections

- **Two-phase inventory locking:** `holdSeat` (soft, TTL-bound) $\rightarrow$ `confirmBooking` (hard, payment-backed) protects seats during slow checkout without leaking abandoned inventory.
- **Dual expiry cleanup:** Combine lazy eviction on `holdSeat` with a background `releaseExpiredHolds()` sweep, both serialized under `Flight`'s lock.
- **Multi-leg & scaling:** Sort connecting legs by `flightId` with rollback on partial failure, and enforce authoritative DB/PSS atomic checks against stale partner caches.
- Patterns & concurrency: [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Factory Pattern](../../03-design-patterns/01-creational/factory-pattern.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md).
- Companion lessons & problems: [Design BookMyShow](../02-frequent-problems/06-design-bookmyshow.md), [Design Elevator System](../02-frequent-problems/09-design-elevator-system.md), [Database Schema Design](../../05-architecture-and-data/03-database-schema-design.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- HLD counterpart: [Ticketmaster Seat Booking](../../../05-hld-problems/03-hard/ticketmaster-seat-booking.md) covers hold TTLs with Redis and a database commit under flash-sale load.
