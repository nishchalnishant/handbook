---
module: "System Design / Low-Level Design"
topic: "Design a Car Rental System"
subtopic: "Half-open interval overlap scheduling, per-vehicle locking, RentalAgreement billing, and PricingStrategy"
prerequisites: ["../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../03-design-patterns/01-creational/factory-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "medium"
tags: ["06-lld", "lld", "car-rental", "strategy", "factory", "concurrency"]
status: "unread"
---

# Design a Car Rental System

```mermaid
flowchart LR
    CRS["CarRentalSystem"] --> Branch["Branch (Fleet)"]
    Branch -->|"searches [start, end)"| Vehicle["Vehicle (ReentrantLock)"]
    Vehicle -->|"0..* active"| Res["Reservation (CONFIRMED -> ACTIVE -> COMPLETED)"]
    Res -->|"at pickup"| RA["RentalAgreement (Odometer + Damage)"]
    RA -->|"closes using"| Strat["PricingStrategy (Standard / Seasonal / Demand)"]
    RA -->|"produces"| Bill["Bill (Base + Late + Damage)"]
```

## 1. The Problem & Intuition

Interval scheduling per resource is the same core as parking and hotel booking; the car rental twist is that a reservation is a future date range, so the instantaneous `status` flag that works for a parking spot is the wrong model.

**Prompt:** Design a multi-branch car rental system where customers search available vehicles by branch, category, and date range, create reservations without double-booking, pick up vehicles into an active rental agreement, and return them with automated base, late, and damage billing.

### Clarifying Questions & Scope

- **Multi-branch:** *"Single location or multi-branch?"* Multi-branch (dozens of branches, each with its own fleet).
- **Walk-up vs. advance booking:** Model both uniformly as a date-range reservation—a walk-up rental simply sets `startDate = today`.
- **Categories:** `ECONOMY`, `SUV`, `LUXURY`, extensible to new tiers with category-specific daily rates.
- **Late returns & damage:** Charge a per-day late fee after `endDate` plus a flat/itemized damage fee if flagged at return inspection.
- **Cancellation & one-way:** Free cancellation before pickup (>24h full refund, <24h no refund); start with same-branch return and treat one-way rentals as an extension.
- **Concurrency:** Multiple customers can race to reserve the last SUV for overlapping dates simultaneously.

**In scope:** Date-range search, atomic check-and-reserve, pickup (`RentalAgreement`), return billing (base + late + damage), cancellation, pluggable `PricingStrategy`, per-vehicle concurrency control. **Out of scope:** Payment gateway settlement, driver's license verification, inter-branch truck redistribution logistics.

### The Core Naive Bug

Checking `vehicle.getStatus() == VehicleStatus.AVAILABLE` for availability fails immediately: a car parked on the lot *today* (`AVAILABLE`) may already have a `CONFIRMED` reservation starting tomorrow, and a car `RENTED` today is free next month. Availability is strictly an **interval-overlap predicate** over `[startDate, endDate)` guarded by a per-vehicle lock so two concurrent threads cannot both pass `hasConflict()` before either inserts.

## 2. First-Principles Mechanics

### Core Entities & Ownership

| Entity | Responsibility | Key Fields / Invariants |
|---|---|---|
| `Vehicle` | Physical car owning its own `reservations` list and `ReentrantLock` | `vehicleId`, `licensePlate`, `category`, `homeBranchId`, `status`; localizes conflict checks |
| `Branch` | Rental location owning a fleet of `Vehicle`s | `branchId`, `name`, `searchAvailable(category, start, end)` |
| `Reservation` | Advance or walk-up booking intent (`CONFIRMED`, `ACTIVE`, `COMPLETED`, `CANCELLED`) | `customer`, `vehicle`, half-open `[startDate, endDate)` |
| `Customer` | Renter identity | `customerId`, `name`, `licenseNumber` |
| `RentalAgreement` | Operational contract created at pickup; drives return billing | `pickupTime`, `returnTime`, `odometerStart`, `odometerEnd`, `damageReported`, `finalBill` |
| `PricingStrategy` | Swappable daily rate & optional one-way fee calculator | `StandardPricing`, `SeasonalPricing`, `DemandBasedPricing` |
| `CarRentalSystem` | Facade coordinating branches, reservations, agreements, and pricing | Validates `startDate < endDate` and drives lifecycle transitions |

### Patterns Justified vs. Rejected

- **Strategy (`PricingStrategy`) + Decorator (`SeasonalPricing`, `DemandBasedPricing`):** Justified because base category rates, peak-month surge multipliers, and branch-utilization pricing vary independently of `RentalAgreement.close()`.
- **Factory (Optional for `VehicleFactory`):** Justified if vehicle categories bundle complex default trims/rate metadata; simple construction works for pure value fields.
- **Singleton (Rejected for `Branch` / `CarRentalSystem`):** Multiple branches and test instances must coexist cleanly via dependency injection.

### Half-Open Interval Overlap Rule

Using half-open ranges `[startDate, endDate)` lets one customer return a car on `2024-07-04` and the next pick it up on `2024-07-04` without false conflict. Two non-cancelled intervals `[s1, e1)` and `[s2, e2)` overlap **if and only if**:

```text
s1 < e2  AND  e1 > s2
```

## 3. Worked Numerical / Trace Example

Branch `"SFO"` has 1 SUV (`V1`). `StandardPricing`: `ECONOMY = $40/day`, `SUV = $70/day`, `LUXURY = $150/day`; late fee = `$60/day`; damage fee = `$250`.

| Step | Action | Overlap / State Check | Result / Billing Math |
|---|---|---|---|
| 1 | `searchAvailableVehicles("SFO", SUV, 2024-07-01, 2024-07-04)` | `V1` has 0 active reservations | Returns `[V1]` |
| 2 | `createReservation(bob, "SFO", SUV, 2024-07-01, 2024-07-04)` | Acquires `V1.lock`, `hasConflict` is `false`, appends `R1` | `R1` (`CONFIRMED`) |
| 3 | `searchAvailableVehicles("SFO", SUV, 2024-07-02, 2024-07-03)` | `07-01 < 07-03` AND `07-04 > 07-02` $\rightarrow$ `true` | Returns `[]` (no double-book) |
| 4 | `pickupVehicle(R1, odometerStart=12000)` | `R1: CONFIRMED -> ACTIVE`, `V1: RENTED` | `RentalAgreement A1` created |
| 5 | `completeReturn(A1, 2024-07-06T10:00, 12450, false, null)` | Planned = 3 days (`3 * 70 = 210`); Late = 2 days (`2 * 60 = 120`); Damage = `0` | `Bill.total = \$330.00`; `V1` $\rightarrow$ `AVAILABLE` |

## 4. Minimal Code / Config / Execution Pattern

Self-contained Java implementation including `SeasonalPricing`, `DemandBasedPricing`, `oneWayFee` hook, scenario verification, and the 3-test concurrency harness:

```java
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.temporal.ChronoUnit;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.locks.ReentrantLock;

enum VehicleCategory { ECONOMY, SUV, LUXURY }
enum VehicleStatus { AVAILABLE, RESERVED, RENTED, MAINTENANCE }
enum ReservationStatus { CONFIRMED, ACTIVE, COMPLETED, CANCELLED }

class Customer {
    private final String customerId;
    private final String name;
    private final String licenseNumber;

    public Customer(String customerId, String name, String licenseNumber) {
        this.customerId = customerId;
        this.name = name;
        this.licenseNumber = licenseNumber;
    }

    public String getCustomerId() { return customerId; }
    public String getName() { return name; }
    public String getLicenseNumber() { return licenseNumber; }
}

class Reservation {
    private final String reservationId;
    private final Customer customer;
    private final Vehicle vehicle;
    private final LocalDate startDate;
    private final LocalDate endDate;
    private final String pickupBranchId;
    private final String returnBranchId;
    private ReservationStatus status;
    private final LocalDateTime createdAt;

    public Reservation(String reservationId, Customer customer, Vehicle vehicle,
                       LocalDate startDate, LocalDate endDate,
                       String pickupBranchId, String returnBranchId) {
        this.reservationId = reservationId;
        this.customer = customer;
        this.vehicle = vehicle;
        this.startDate = startDate;
        this.endDate = endDate;
        this.pickupBranchId = pickupBranchId;
        this.returnBranchId = returnBranchId;
        this.status = ReservationStatus.CONFIRMED;
        this.createdAt = LocalDateTime.now();
    }

    public void cancel() {
        if (status == ReservationStatus.ACTIVE || status == ReservationStatus.COMPLETED) {
            throw new IllegalStateException("Cannot cancel from status " + status);
        }
        status = ReservationStatus.CANCELLED;
    }

    public String getReservationId() { return reservationId; }
    public Customer getCustomer() { return customer; }
    public Vehicle getVehicle() { return vehicle; }
    public LocalDate getStartDate() { return startDate; }
    public LocalDate getEndDate() { return endDate; }
    public String getPickupBranchId() { return pickupBranchId; }
    public String getReturnBranchId() { return returnBranchId; }
    public ReservationStatus getStatus() { return status; }
    public void setStatus(ReservationStatus status) { this.status = status; }
    public LocalDateTime getCreatedAt() { return createdAt; }
}

class Vehicle {
    private final String vehicleId;
    private final String licensePlate;
    private final VehicleCategory category;
    private String homeBranchId;
    private VehicleStatus status;
    private final List<Reservation> reservations = new ArrayList<>();
    private final ReentrantLock lock = new ReentrantLock();

    public Vehicle(String vehicleId, String licensePlate, VehicleCategory category, String homeBranchId) {
        this.vehicleId = vehicleId;
        this.licensePlate = licensePlate;
        this.category = category;
        this.homeBranchId = homeBranchId;
        this.status = VehicleStatus.AVAILABLE;
    }

    public boolean hasConflict(LocalDate start, LocalDate end) {
        for (Reservation r : reservations) {
            if (r.getStatus() == ReservationStatus.CANCELLED || r.getStatus() == ReservationStatus.COMPLETED) {
                continue;
            }
            if (r.getStartDate().isBefore(end) && r.getEndDate().isAfter(start)) {
                return true;
            }
        }
        return false;
    }

    public ReentrantLock getLock() { return lock; }
    public void addReservation(Reservation r) { reservations.add(r); }
    public List<Reservation> getReservations() { return reservations; }
    public String getVehicleId() { return vehicleId; }
    public String getLicensePlate() { return licensePlate; }
    public VehicleCategory getCategory() { return category; }
    public String getHomeBranchId() { return homeBranchId; }
    public void setHomeBranchId(String branchId) { this.homeBranchId = branchId; }
    public VehicleStatus getStatus() { return status; }
    public void setStatus(VehicleStatus status) { this.status = status; }
}

class Branch {
    private final String branchId;
    private final String name;
    private final List<Vehicle> vehicles = Collections.synchronizedList(new ArrayList<>());

    public Branch(String branchId, String name) {
        this.branchId = branchId;
        this.name = name;
    }

    public void addVehicle(Vehicle vehicle) { vehicles.add(vehicle); }
    public void removeVehicle(Vehicle vehicle) { vehicles.remove(vehicle); }
    public List<Vehicle> getVehicles() { return vehicles; }
    public String getBranchId() { return branchId; }
    public String getName() { return name; }

    public List<Vehicle> searchAvailable(VehicleCategory category, LocalDate start, LocalDate end) {
        List<Vehicle> results = new ArrayList<>();
        List<Vehicle> snapshot;
        synchronized (vehicles) {
            snapshot = new ArrayList<>(vehicles);
        }
        for (Vehicle v : snapshot) {
            if (v.getStatus() == VehicleStatus.MAINTENANCE) continue;
            if (category != null && v.getCategory() != category) continue;
            v.getLock().lock();
            try {
                if (!v.hasConflict(start, end)) results.add(v);
            } finally {
                v.getLock().unlock();
            }
        }
        return results;
    }
}

interface PricingStrategy {
    double dailyRate(VehicleCategory category);
    default double oneWayFee(String pickupBranchId, String returnBranchId) {
        return pickupBranchId.equals(returnBranchId) ? 0.0 : 75.0;
    }
}

class StandardPricing implements PricingStrategy {
    private static final Map<VehicleCategory, Double> RATES = Map.of(
        VehicleCategory.ECONOMY, 40.0,
        VehicleCategory.SUV, 70.0,
        VehicleCategory.LUXURY, 150.0
    );

    @Override
    public double dailyRate(VehicleCategory category) { return RATES.get(category); }
}

class SeasonalPricing implements PricingStrategy {
    private final PricingStrategy base;
    private final Set<Integer> peakMonths;
    private final double surgeMultiplier;

    public SeasonalPricing(PricingStrategy base, Set<Integer> peakMonths, double surgeMultiplier) {
        this.base = base;
        this.peakMonths = peakMonths;
        this.surgeMultiplier = surgeMultiplier;
    }

    @Override
    public double dailyRate(VehicleCategory category) {
        int currentMonth = LocalDate.now().getMonthValue();
        double rate = base.dailyRate(category);
        return peakMonths.contains(currentMonth) ? rate * surgeMultiplier : rate;
    }
}

class DemandBasedPricing implements PricingStrategy {
    private final PricingStrategy base;
    private final Branch branch;
    private final double surgeThreshold;
    private final double maxMultiplier;

    public DemandBasedPricing(PricingStrategy base, Branch branch, double surgeThreshold, double maxMultiplier) {
        this.base = base;
        this.branch = branch;
        this.surgeThreshold = surgeThreshold;
        this.maxMultiplier = maxMultiplier;
    }

    @Override
    public double dailyRate(VehicleCategory category) {
        List<Vehicle> fleet = new ArrayList<>(branch.getVehicles());
        long total = fleet.stream().filter(v -> v.getCategory() == category).count();
        long rented = fleet.stream()
            .filter(v -> v.getCategory() == category && v.getStatus() == VehicleStatus.RENTED).count();
        double utilization = total == 0 ? 0.0 : (double) rented / total;
        double baseRate = base.dailyRate(category);
        if (utilization <= surgeThreshold) return baseRate;
        double surge = 1.0 + (utilization - surgeThreshold) / (1.0 - surgeThreshold);
        return baseRate * Math.min(surge, maxMultiplier);
    }
}

class Bill {
    private final String agreementId;
    private final double baseCost;
    private final double lateFee;
    private final double damageFee;
    private final double oneWayFee;
    private final double total;

    public Bill(String agreementId, double baseCost, double lateFee, double damageFee, double oneWayFee) {
        this.agreementId = agreementId;
        this.baseCost = baseCost;
        this.lateFee = lateFee;
        this.damageFee = damageFee;
        this.oneWayFee = oneWayFee;
        this.total = baseCost + lateFee + damageFee + oneWayFee;
    }

    public double getBaseCost() { return baseCost; }
    public double getLateFee() { return lateFee; }
    public double getDamageFee() { return damageFee; }
    public double getTotal() { return total; }
}

class RentalAgreement {
    private static final double LATE_FEE_PER_DAY = 60.0;
    private static final double FLAT_DAMAGE_FEE = 250.0;

    private final String agreementId;
    private final Reservation reservation;
    private final LocalDateTime pickupTime;
    private LocalDateTime returnTime;
    private final int odometerStart;
    private Integer odometerEnd;
    private boolean damageReported;
    private String damageNotes;
    private Bill finalBill;

    public RentalAgreement(String agreementId, Reservation reservation,
                           LocalDateTime pickupTime, int odometerStart) {
        this.agreementId = agreementId;
        this.reservation = reservation;
        this.pickupTime = pickupTime;
        this.odometerStart = odometerStart;
    }

    public Bill close(PricingStrategy pricingStrategy, String actualReturnBranchId,
                      LocalDateTime returnTime, int odometerEnd,
                      boolean damageReported, String damageNotes) {
        this.returnTime = returnTime;
        this.odometerEnd = odometerEnd;
        this.damageReported = damageReported;
        this.damageNotes = damageNotes;

        long plannedDays = Math.max(ChronoUnit.DAYS.between(reservation.getStartDate(), reservation.getEndDate()), 1);
        double baseCost = plannedDays * pricingStrategy.dailyRate(reservation.getVehicle().getCategory());
        long lateDays = ChronoUnit.DAYS.between(reservation.getEndDate(), returnTime.toLocalDate());
        double lateFee = lateDays > 0 ? lateDays * LATE_FEE_PER_DAY : 0.0;
        double damageFee = damageReported ? FLAT_DAMAGE_FEE : 0.0;
        double oneWayFee = pricingStrategy.oneWayFee(reservation.getPickupBranchId(), actualReturnBranchId);

        this.finalBill = new Bill(agreementId, baseCost, lateFee, damageFee, oneWayFee);
        return this.finalBill;
    }

    public String getAgreementId() { return agreementId; }
    public Reservation getReservation() { return reservation; }
}

class CarRentalSystem {
    private final Map<String, Branch> branches = new HashMap<>();
    private final Map<String, Reservation> reservations = new ConcurrentHashMap<>();
    private final Map<String, RentalAgreement> agreements = new ConcurrentHashMap<>();
    private final PricingStrategy pricingStrategy;

    public CarRentalSystem(PricingStrategy pricingStrategy) {
        this.pricingStrategy = pricingStrategy;
    }

    public void addBranch(Branch branch) { branches.put(branch.getBranchId(), branch); }

    public List<Vehicle> searchAvailableVehicles(String branchId, VehicleCategory category,
                                                  LocalDate start, LocalDate end) {
        if (!start.isBefore(end)) throw new IllegalArgumentException("start must be before end");
        Branch branch = branches.get(branchId);
        if (branch == null) throw new NoSuchElementException("Branch " + branchId + " not found");
        return branch.searchAvailable(category, start, end);
    }

    public Reservation createReservation(Customer customer, String branchId, VehicleCategory category,
                                         LocalDate start, LocalDate end) {
        return createReservation(customer, branchId, branchId, category, start, end);
    }

    public Reservation createReservation(Customer customer, String pickupBranchId, String returnBranchId,
                                         VehicleCategory category, LocalDate start, LocalDate end) {
        if (!start.isBefore(end)) throw new IllegalArgumentException("start must be before end");
        Branch branch = branches.get(pickupBranchId);
        if (branch == null) throw new NoSuchElementException("Branch " + pickupBranchId + " not found");

        List<Vehicle> snapshot;
        synchronized (branch.getVehicles()) {
            snapshot = new ArrayList<>(branch.getVehicles());
        }
        for (Vehicle vehicle : snapshot) {
            if (vehicle.getStatus() == VehicleStatus.MAINTENANCE) continue;
            if (category != null && vehicle.getCategory() != category) continue;
            vehicle.getLock().lock();
            try {
                if (!vehicle.hasConflict(start, end)) {
                    Reservation res = new Reservation(
                        UUID.randomUUID().toString(), customer, vehicle, start, end, pickupBranchId, returnBranchId);
                    vehicle.addReservation(res);
                    reservations.put(res.getReservationId(), res);
                    return res;
                }
            } finally {
                vehicle.getLock().unlock();
            }
        }
        throw new NoSuchElementException("No vehicle available for requested category/dates");
    }

    public RentalAgreement pickupVehicle(String reservationId, int odometerStart) {
        Reservation res = getReservation(reservationId);
        if (res.getStatus() != ReservationStatus.CONFIRMED) {
            throw new IllegalStateException("Cannot pick up from status " + res.getStatus());
        }
        res.setStatus(ReservationStatus.ACTIVE);
        res.getVehicle().setStatus(VehicleStatus.RENTED);
        RentalAgreement agreement = new RentalAgreement(
            UUID.randomUUID().toString(), res, LocalDateTime.now(), odometerStart);
        agreements.put(agreement.getAgreementId(), agreement);
        return agreement;
    }

    public Bill completeReturn(String agreementId, LocalDateTime returnTime, int odometerEnd,
                               boolean damageReported, String damageNotes) {
        RentalAgreement agreement = agreements.get(agreementId);
        if (agreement == null) throw new NoSuchElementException("Agreement " + agreementId + " not found");
        Reservation res = agreement.getReservation();
        return completeReturn(agreementId, res.getReturnBranchId(), returnTime, odometerEnd, damageReported, damageNotes);
    }

    public Bill completeReturn(String agreementId, String actualReturnBranchId, LocalDateTime returnTime,
                               int odometerEnd, boolean damageReported, String damageNotes) {
        RentalAgreement agreement = agreements.get(agreementId);
        if (agreement == null) throw new NoSuchElementException("Agreement " + agreementId + " not found");
        Reservation res = agreement.getReservation();
        Vehicle vehicle = res.getVehicle();

        Bill bill = agreement.close(pricingStrategy, actualReturnBranchId, returnTime, odometerEnd, damageReported, damageNotes);
        res.setStatus(ReservationStatus.COMPLETED);
        if (!actualReturnBranchId.equals(vehicle.getHomeBranchId())) {
            Branch oldBranch = branches.get(vehicle.getHomeBranchId());
            Branch newBranch = branches.get(actualReturnBranchId);
            if (oldBranch != null && newBranch != null) {
                oldBranch.removeVehicle(vehicle);
                newBranch.addVehicle(vehicle);
                vehicle.setHomeBranchId(actualReturnBranchId);
            }
        }
        vehicle.setStatus(VehicleStatus.AVAILABLE);
        return bill;
    }

    public void cancelReservation(String reservationId) {
        getReservation(reservationId).cancel();
    }

    private Reservation getReservation(String reservationId) {
        Reservation r = reservations.get(reservationId);
        if (r == null) throw new NoSuchElementException("Reservation " + reservationId + " not found");
        return r;
    }
}

public class CarRentalDemo {
    static CarRentalSystem makeSystem(int suvCount) {
        CarRentalSystem system = new CarRentalSystem(new StandardPricing());
        Branch branch = new Branch("SFO", "San Francisco");
        for (int i = 0; i < suvCount; i++) {
            branch.addVehicle(new Vehicle("V" + i, "PLATE-" + i, VehicleCategory.SUV, "SFO"));
        }
        system.addBranch(branch);
        return system;
    }

    static void testWorkedScenario() {
        CarRentalSystem sys = makeSystem(1);
        Customer bob = new Customer("c1", "Bob", "DL-1");
        LocalDate start = LocalDate.of(2024, 7, 1);
        LocalDate end = LocalDate.of(2024, 7, 4);
        if (sys.searchAvailableVehicles("SFO", VehicleCategory.SUV, start, end).size() != 1) {
            throw new AssertionError("Expected 1 SUV available");
        }
        Reservation r1 = sys.createReservation(bob, "SFO", VehicleCategory.SUV, start, end);
        if (!sys.searchAvailableVehicles("SFO", VehicleCategory.SUV, LocalDate.of(2024, 7, 2), LocalDate.of(2024, 7, 3)).isEmpty()) {
            throw new AssertionError("Overlapping search should be empty");
        }
        RentalAgreement a1 = sys.pickupVehicle(r1.getReservationId(), 12000);
        Bill bill = sys.completeReturn(a1.getAgreementId(), LocalDateTime.of(2024, 7, 6, 10, 0), 12450, false, null);
        if (Math.abs(bill.getTotal() - 330.0) > 0.001) {
            throw new AssertionError("Expected $330 total, got " + bill.getTotal());
        }
    }

    static void testOverlappingDatesExactlyOneWins() throws InterruptedException {
        CarRentalSystem system = makeSystem(1);
        LocalDate start = LocalDate.of(2024, 7, 1);
        LocalDate end = LocalDate.of(2024, 7, 4);
        List<Reservation> succeeded = Collections.synchronizedList(new ArrayList<>());
        List<Integer> failed = Collections.synchronizedList(new ArrayList<>());
        List<Thread> threads = new ArrayList<>();
        for (int i = 0; i < 20; i++) {
            final int idx = i;
            threads.add(new Thread(() -> {
                try {
                    succeeded.add(system.createReservation(
                        new Customer("c-" + idx, "Cust", "DL-" + idx), "SFO", VehicleCategory.SUV, start, end));
                } catch (NoSuchElementException e) {
                    failed.add(idx);
                }
            }));
        }
        for (Thread t : threads) t.start();
        for (Thread t : threads) t.join();
        if (succeeded.size() != 1 || failed.size() != 19) {
            throw new AssertionError("Expected 1 win and 19 failures");
        }
    }

    static void testNonOverlappingDatesBothSucceed() throws InterruptedException {
        CarRentalSystem system = makeSystem(1);
        List<Reservation> succeeded = Collections.synchronizedList(new ArrayList<>());
        Thread t1 = new Thread(() -> succeeded.add(system.createReservation(
            new Customer("a", "Alice", "DL-A"), "SFO", VehicleCategory.SUV,
            LocalDate.of(2024, 7, 1), LocalDate.of(2024, 7, 4))));
        Thread t2 = new Thread(() -> succeeded.add(system.createReservation(
            new Customer("b", "Bob", "DL-B"), "SFO", VehicleCategory.SUV,
            LocalDate.of(2024, 7, 10), LocalDate.of(2024, 7, 14))));
        t1.start(); t2.start();
        t1.join(); t2.join();
        if (succeeded.size() != 2) throw new AssertionError("Expected 2 non-overlapping reservations");
    }

    static void testFleetLevelNoDoubleBooking() throws InterruptedException {
        CarRentalSystem system = makeSystem(5);
        LocalDate start = LocalDate.of(2024, 8, 1);
        LocalDate end = LocalDate.of(2024, 8, 5);
        List<Reservation> succeeded = Collections.synchronizedList(new ArrayList<>());
        List<Integer> failed = Collections.synchronizedList(new ArrayList<>());
        List<Thread> threads = new ArrayList<>();
        for (int i = 0; i < 50; i++) {
            final int idx = i;
            threads.add(new Thread(() -> {
                try {
                    succeeded.add(system.createReservation(
                        new Customer("c-" + idx, "Cust", "DL-" + idx), "SFO", VehicleCategory.SUV, start, end));
                } catch (NoSuchElementException e) {
                    failed.add(idx);
                }
            }));
        }
        for (Thread t : threads) t.start();
        for (Thread t : threads) t.join();
        Set<String> used = new HashSet<>();
        for (Reservation r : succeeded) used.add(r.getVehicle().getVehicleId());
        if (succeeded.size() != 5 || failed.size() != 45 || used.size() != 5) {
            throw new AssertionError("Fleet-level double booking detected");
        }
    }

    public static void main(String[] args) throws InterruptedException {
        testWorkedScenario();
        testOverlappingDatesExactlyOneWins();
        testNonOverlappingDatesBothSucceed();
        testFleetLevelNoDoubleBooking();
        System.out.println("CarRentalDemo: all scenario & concurrency tests passed.");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Using `Vehicle.status` for search | Future reservations invisible; car double-booked | Checking instant physical state instead of date-range overlaps | Derive availability strictly from `hasConflict(start, end)` against non-cancelled reservations |
| Closed `[start, end]` intervals | Customer returning July 4 blocks pickup on July 4 | Using `<=` / `>=` in overlap formula | Use half-open `[start, end)` (`existing.start < reqEnd && existing.end > reqStart`) plus turnaround buffer if cleaning needed |
| Unsynchronized check-then-reserve | Two customers reserve the same SUV concurrently | Race between `hasConflict()` and `addReservation()` | Acquire per-`Vehicle` `ReentrantLock` in-memory; in distributed DB use `SELECT ... FOR UPDATE` or Postgres `EXCLUDE USING gist (vehicle_id WITH =, daterange(start_date, end_date) WITH &&)` |
| Global system lock | SFO bookings block NYC searches | Single lock across all branches/vehicles | Scope locks per `Vehicle` for parallelism proportional to fleet size |
| One-way fleet imbalance | All cars drift to airport/coastal drop-off hubs | One-way returns shift branch inventory asymmetrically | Charge `oneWayFee` via `PricingStrategy` and run fleet-rebalancing signals/transfers |
| Floating-point billing drift | `\$199.9999` on surge multipliers | `double` arithmetic for currency | Migrate production `Bill` totals to integer cents or `BigDecimal` |

**What breaks first in practice:** Multi-node reservation races and one-way fleet drift. In-memory `ReentrantLock` protects a single JVM, but behind a load balancer you must push the half-open interval invariant into the database (via Postgres `daterange` GiST exclusion constraints or `SERIALIZABLE` / row locks on the `vehicle_id`) and attach an `Idempotency-Key` on reservation requests so mobile retries never book two cars.

## 6. Interview Angles

**[Easy] Why separate `Reservation` from `RentalAgreement`, and why model walk-ups as reservations?**
`Reservation` represents future booking intent (dates, vehicle, cancellable before pickup), whereas `RentalAgreement` exists only once keys are handed over and captures operational settlement data (odometer, damage notes, late/damage bill). Treating a walk-up as a reservation with `startDate = today` keeps one unified overlap-checking and locking code path.
**Cross-questions to expect:** Why store `reservations` per `Vehicle` instead of one global list? (Locality: $O(\text{reservations per vehicle})$ checks and per-vehicle lock scoping.)
**Trap:** Checking `vehicle.getStatus() == AVAILABLE` instead of interval overlap—a parked car can still be reserved for tomorrow.

**[Medium] Explain the `[start, end)` overlap formula, per-vehicle locking, and adding dynamic pricing.**
Two non-cancelled ranges `[s1, e1)` and `[s2, e2)` overlap iff `s1 < e2 && e1 > s2` (the direct negation of disjointness `e1 <= s2 || s2 >= e1`), allowing same-day return and next pickup on boundary dates. Wrapping `hasConflict()` + `addReservation()` inside `vehicle.getLock()` serializes only competing requests on that single vehicle. Dynamic pricing (`SeasonalPricing`, `DemandBasedPricing`) wraps `PricingStrategy` as a decorator without touching `RentalAgreement`.
**Cross-questions to expect:** How do you support one-way rentals (`pickupBranchId != returnBranchId`)? What happens to a `CONFIRMED` reservation if the customer never shows up? (Separate no-show auto-expiry job.)
**Trap:** Using a single global lock across `CarRentalSystem`, turning concurrent bookings in different cities into a sequential bottleneck.

**[Hard] In a distributed deployment across multiple app servers, how do you prevent double-booking, handle overbooking/upgrades, and rebalance one-way fleets?**
Enforce atomicity at the database layer using a PostgreSQL `EXCLUDE USING gist (vehicle_id WITH =, daterange(start_date, end_date) WITH &&) WHERE (status IN ('CONFIRMED', 'ACTIVE'))` constraint (or `SELECT ... FOR UPDATE` on the `vehicles` row) paired with request `Idempotency-Key`s. For utilization vs. walk-cost trade-offs, allow bounded category overbooking driven by historical no-show curves: fulfill overflows via free upgrades to higher categories when available, pricing upgrades against the cost of walking a customer (competitor voucher + churn penalty). For one-way drift, monitor branch inventory-to-forecast ratios and feed surge/discount incentives into `PricingStrategy` (dynamic drop-off fee discounts toward deficit branches) before dispatching truck relocations.
**Cross-questions to expect:** How do you add a 2-hour cleaning turnaround buffer between bookings? (Compare `[start, end + buffer)`.)
**Trap:** Trying to solve distributed double-booking with Redis locks alone without a database constraint or fencing token.

## 7. Takeaways & Connections

- **Core abstraction:** Car rental is **half-open `[startDate, endDate)` interval scheduling** (`s1 < e2 && e1 > s2`) scoped per `Vehicle`.
- **Lifecycle separation:** `Reservation` (booking intent) $\rightarrow$ `RentalAgreement` (pickup/return settlement) $\rightarrow$ `Bill` (base + late + damage + one-way).
- **Concurrency & extensibility:** Guard check-and-hold with per-vehicle locks (or Postgres `daterange` GiST exclusion constraints in distributed systems) and isolate pricing variations behind `PricingStrategy` decorators.
- Patterns & concurrency: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Factory Pattern](../../03-design-patterns/01-creational/factory-pattern.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md).
- Companion lessons & problems: [Database Schema Design](../../05-architecture-and-data/03-database-schema-design.md), [Design Hotel Management](../02-frequent-problems/11-design-hotel-management.md), [Design a Parking Lot](../01-core-problems/01-design-parking-lot.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- HLD counterparts: [Hotel Booking](../../../05-hld-problems/03-hard/hotel-booking.md) and [Ticketmaster Seat Booking](../../../05-hld-problems/03-hard/ticketmaster-seat-booking.md) show the same no-double-booking invariant enforced at database level.
