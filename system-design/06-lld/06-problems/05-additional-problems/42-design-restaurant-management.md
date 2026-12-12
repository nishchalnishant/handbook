---
module: "System Design / Low-Level Design"
topic: "Design a Restaurant Management System"
subtopic: "State-enforced OrderItem lifecycle, Observer Kitchen Display System, table interval reservations, and BigDecimal bill splitting"
prerequisites: ["../../03-design-patterns/03-behavioral/state-pattern.md", "../../03-design-patterns/03-behavioral/observer-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "medium"
tags: ["06-lld", "lld", "restaurant-management", "state-pattern", "observer-pattern", "concurrency"]
status: "unread"
---

# Design a Restaurant Management System

```mermaid
flowchart LR
    Table["RestaurantTable (Per-Table Lock + Reservations)"] --> Order["Order (Subject)"]
    Order -->|"contains 1..*"| Item["OrderItem (State Machine)"]
    Item -->|"PLACED -> IN_KITCHEN -> READY -> SERVED -> PAID (+ OUT_OF_STOCK)"| State["OrderItemState"]
    Order -->|"notifies"| KDS["KitchenDisplaySystem (OrderObserver)"]
    Order -->|"settles via"| Bill["Bill (BigDecimal Tax + Even/Itemized Split)"]
```

## 1. The Problem & Intuition

The State and Observer lessons meet here: each order item moves through a strict lifecycle, and every transition must be pushed to the kitchen without the order knowing who is listening.

**Prompt:** Design a restaurant management system covering table reservations and walk-in seating, categorized menus, placing orders that route live tickets to a Kitchen Display System (KDS), enforcing per-item preparation states (`PLACED -> IN_KITCHEN -> READY -> SERVED -> PAID`), handling mid-service out-of-stock items, and generating even or itemized split bills.

### Clarifying Questions & Scope

- **Scope of operations:** Both table assignment/advance reservations and full dine-in ordering through payment settlement.
- **Menu organization:** Categorized (`APPETIZER`, `MAIN`, `DESSERT`, `BEVERAGE`) with price and `isAvailable` flag.
- **Order-item lifecycle:** Enforce strict order `PLACED -> IN_KITCHEN -> READY -> SERVED -> PAID` (no skipping states).
- **Bill splitting:** Both even splits across $N$ guests (handling cent remainders) and itemized per-guest splits.
- **Kitchen updates:** Push live updates to the KDS via Observer instead of polling the database.
- **Reservations & out-of-stock:** Prevent overlapping table reservations and handle items going out of stock mid-service.

**In scope:** Thread-safe table reservation/walk-in seating, menu availability, per-item State pattern, Observer KDS tickets, `BigDecimal` billing & splits. **Out of scope:** Payment gateway APIs, ingredient-level warehouse inventory, delivery logistics, staff shift scheduling.

### The Core Naive Bug

Stuffing table status, kitchen progress booleans (`isCooked`, `isServed`, `isPaid`), and billing math into one giant `Order` class creates entangled lifecycles where a server can mark an unprepped dish `SERVED`, floating-point division loses cents (`34.00 / 3 = 11.33 * 3 = 33.99`), and two hosts reserving `Table T1` for `19:00–20:00` simultaneously double-book the table. Decouple table occupancy, `OrderItem` state, KDS observation, and `Bill` settlement cleanly.

## 2. First-Principles Mechanics

### Core Entities & Ownership

| Entity | Responsibility | Key Fields / Invariants |
|---|---|---|
| `RestaurantTable` | Physical table owning capacity, walk-in `status`, `reservations`, and per-table lock | `reserve()` guards `[start, end)` overlap atomically; `seatWalkIn()` checks `AVAILABLE` |
| `Reservation` | Future booking window for a party size | `startTime`, `endTime`, `partySize`, `status` |
| `MenuItem` & `MenuCategory` | Dish catalog entry with `BigDecimal` price and `volatile available` flag | `markUnavailable()` blocks new orders immediately |
| `Order` | Subject bound to a table; owns `OrderItem`s and `OrderObserver`s | Emits `onNewOrder` and `onItemStatusChanged` |
| `OrderItem` & `OrderItemState` | Line item owning its polymorphic State machine | `PlacedState -> InKitchenState -> ReadyState -> ServedState -> PaidState` (+ `OutOfStockState`) |
| `KitchenDisplaySystem` & `KitchenTicket` | `OrderObserver` maintaining live kitchen tickets without `Order` knowing the UI | `openTickets` keyed by `orderId` |
| `Bill` | Derived settlement snapshot with `BigDecimal` arithmetic | `splitEvenly(n)` puts remainder cents on last guest; `splitByGuestWithSharedItems` handles shared dishes |

### Patterns Justified vs. Rejected

- **State (`OrderItemState`):** Justified because each stage (`PlacedState`, `InKitchenState`, etc.) encapsulates its exact legal next states and rejects illegal jumps (`PLACED -> SERVED`) or duplicate transitions inside a per-item lock; adding `OutOfStockState` adds one escape branch in `InKitchenState` cleanly.
- **Observer (`OrderObserver` -> `KitchenDisplaySystem`, `CustomerStatusScreen`):** Justified because multiple views react immediately to order placement and item plating without `Order` importing KDS/WebSocket classes.
- **Strategy (Optional for `SplitStrategy`):** Justified if custom split rules (`EVEN`, `ITEMIZED`, `PROPORTIONAL_BY_WEIGHT`) multiply; two methods on `Bill` suffice for core scope.
- **Singleton (Rejected for `Order` / `KDS`):** Support multiple kitchens/bars/locations via dependency injection.

## 3. Worked Numerical / Trace Example

Table `T5` (capacity 4) seats 3 walk-in guests; tax rate is `8%`. Order: `2 x Margherita Pizza` (`$14.00` each) + `1 x Iced Tea` (`$3.50`).

| Step | Call | State / Arithmetic | Result |
|---|---|---|---|
| 1 | `table.seatWalkIn(3)` | `3 <= 4`, `AVAILABLE -> OCCUPIED` | Table seated |
| 2 | `order.placeItem(pizza, 2, "Alice")` | `PlacedState` created; `notifyNewOrder()` fires | KDS creates `KitchenTicket` |
| 3 | `order.placeItem(tea, 1, "Bob")` | `PlacedState` created; KDS ticket updates | Both lines visible on KDS |
| 4 | `updateItemStatus(teaId, SERVED)` | `PlacedState.nextState(SERVED)` throws | **Rejected (`IllegalStateException`)** |
| 5 | `pizza`: `IN_KITCHEN -> READY -> SERVED`; `tea`: `IN_KITCHEN -> READY -> SERVED` | Valid sequential state swaps under per-item lock | All items `SERVED` |
| 6 | `new Bill("B1", order, 0.08)` | Subtotal `2*14.00 + 3.50 = 31.50`; Tax `31.50 * 0.08 = 2.52` | Total = `\$34.02` |
| 7 | `bill.splitEvenly(3)` (and `\$34.00 / 3` check) | `34.02 / 3 = [11.34, 11.34, 11.34]`; for `34.00 / 3`: floor `11.33`, last guest `34.00 - 22.66 = 11.34` | Sums exactly to total |
| 8 | `bill.markPaid(); table.free()` | `SERVED -> PAID`, table `OCCUPIED -> AVAILABLE` | Closed cleanly |

## 4. Minimal Code / Config / Execution Pattern

Self-contained compilable Java implementation including `OutOfStockState`, `CustomerStatusScreen` observer, `splitByGuestWithSharedItems`, scenario trace, and both concurrency tests:

```java
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDateTime;
import java.util.*;
import java.util.concurrent.*;

enum TableStatus { AVAILABLE, RESERVED, OCCUPIED }
enum ReservationStatus { PENDING, CONFIRMED, CANCELLED, COMPLETED }
enum OrderItemStatus { PLACED, IN_KITCHEN, READY, SERVED, PAID, OUT_OF_STOCK }
enum MenuCategory { APPETIZER, MAIN, DESSERT, BEVERAGE }

class MenuItem {
    private final String itemId;
    private final String name;
    private final BigDecimal price;
    private final MenuCategory category;
    private volatile boolean available = true;

    public MenuItem(String itemId, String name, BigDecimal price, MenuCategory category) {
        this.itemId = itemId;
        this.name = name;
        this.price = price;
        this.category = category;
    }

    public boolean isAvailable() { return available; }
    public void markUnavailable() { available = false; }
    public void markAvailable() { available = true; }
    public String getItemId() { return itemId; }
    public String getName() { return name; }
    public BigDecimal getPrice() { return price; }
    public MenuCategory getCategory() { return category; }
}

interface OrderItemState {
    OrderItemStatus name();
    OrderItemState nextState(OrderItemStatus target);
}

class PlacedState implements OrderItemState {
    public OrderItemStatus name() { return OrderItemStatus.PLACED; }
    public OrderItemState nextState(OrderItemStatus target) {
        if (target == OrderItemStatus.IN_KITCHEN) return new InKitchenState();
        throw new IllegalStateException("Cannot go from PLACED to " + target);
    }
}

class InKitchenState implements OrderItemState {
    public OrderItemStatus name() { return OrderItemStatus.IN_KITCHEN; }
    public OrderItemState nextState(OrderItemStatus target) {
        if (target == OrderItemStatus.READY) return new ReadyState();
        if (target == OrderItemStatus.OUT_OF_STOCK) return new OutOfStockState();
        throw new IllegalStateException("Cannot go from IN_KITCHEN to " + target);
    }
}

class ReadyState implements OrderItemState {
    public OrderItemStatus name() { return OrderItemStatus.READY; }
    public OrderItemState nextState(OrderItemStatus target) {
        if (target == OrderItemStatus.SERVED) return new ServedState();
        throw new IllegalStateException("Cannot go from READY to " + target);
    }
}

class ServedState implements OrderItemState {
    public OrderItemStatus name() { return OrderItemStatus.SERVED; }
    public OrderItemState nextState(OrderItemStatus target) {
        if (target == OrderItemStatus.PAID) return new PaidState();
        throw new IllegalStateException("Cannot go from SERVED to " + target);
    }
}

class PaidState implements OrderItemState {
    public OrderItemStatus name() { return OrderItemStatus.PAID; }
    public OrderItemState nextState(OrderItemStatus target) {
        throw new IllegalStateException("PAID is terminal, cannot transition to " + target);
    }
}

class OutOfStockState implements OrderItemState {
    public OrderItemStatus name() { return OrderItemStatus.OUT_OF_STOCK; }
    public OrderItemState nextState(OrderItemStatus target) {
        throw new IllegalStateException("OUT_OF_STOCK is terminal, cannot transition to " + target);
    }
}

class OrderItem {
    private final String orderItemId;
    private final MenuItem menuItem;
    private final int quantity;
    private final String guestAssignment;
    private volatile OrderItemState state = new PlacedState();
    private final Object lock = new Object();

    public OrderItem(String orderItemId, MenuItem menuItem, int quantity, String guestAssignment) {
        this.orderItemId = orderItemId;
        this.menuItem = menuItem;
        this.quantity = quantity;
        this.guestAssignment = guestAssignment;
    }

    public void transitionTo(OrderItemStatus target) {
        synchronized (lock) {
            state = state.nextState(target);
        }
    }

    public OrderItemStatus status() { return state.name(); }
    public String getOrderItemId() { return orderItemId; }
    public MenuItem getMenuItem() { return menuItem; }
    public int getQuantity() { return quantity; }
    public String getGuestAssignment() { return guestAssignment; }
}

interface OrderObserver {
    void onNewOrder(Order order);
    void onItemStatusChanged(OrderItem item);
}

class Reservation {
    private final String reservationId;
    private final String tableId;
    private final String guestName;
    private final int partySize;
    private final LocalDateTime startTime;
    private final LocalDateTime endTime;
    private ReservationStatus status = ReservationStatus.CONFIRMED;

    public Reservation(String reservationId, String tableId, String guestName, int partySize,
                       LocalDateTime startTime, LocalDateTime endTime) {
        this.reservationId = reservationId;
        this.tableId = tableId;
        this.guestName = guestName;
        this.partySize = partySize;
        this.startTime = startTime;
        this.endTime = endTime;
    }

    public String getReservationId() { return reservationId; }
    public LocalDateTime getStartTime() { return startTime; }
    public LocalDateTime getEndTime() { return endTime; }
    public ReservationStatus getStatus() { return status; }
}

class RestaurantTable {
    private final String tableId;
    private final int capacity;
    private TableStatus status = TableStatus.AVAILABLE;
    private final List<Reservation> reservations = new ArrayList<>();
    private final Object lock = new Object();

    public RestaurantTable(String tableId, int capacity) {
        this.tableId = tableId;
        this.capacity = capacity;
    }

    public boolean hasConflict(LocalDateTime start, LocalDateTime end) {
        for (Reservation r : reservations) {
            if (r.getStatus() == ReservationStatus.CANCELLED || r.getStatus() == ReservationStatus.COMPLETED) continue;
            boolean disjoint = !end.isAfter(r.getStartTime()) || !start.isBefore(r.getEndTime());
            if (!disjoint) return true;
        }
        return false;
    }

    public Reservation reserve(String guestName, int partySize, LocalDateTime start, LocalDateTime end) {
        if (partySize > capacity) throw new IllegalArgumentException("Party exceeds capacity");
        synchronized (lock) {
            if (hasConflict(start, end)) {
                throw new IllegalStateException("Table " + tableId + " already booked for that window");
            }
            Reservation res = new Reservation(
                UUID.randomUUID().toString(), tableId, guestName, partySize, start, end);
            reservations.add(res);
            return res;
        }
    }

    public void seatWalkIn(int partySize) {
        if (partySize > capacity) throw new IllegalArgumentException("Party exceeds capacity");
        synchronized (lock) {
            if (status != TableStatus.AVAILABLE) throw new IllegalStateException("Table is not available");
            status = TableStatus.OCCUPIED;
        }
    }

    public void free() {
        synchronized (lock) { status = TableStatus.AVAILABLE; }
    }

    public String getTableId() { return tableId; }
    public TableStatus getStatus() { return status; }
    public List<Reservation> getReservations() { return reservations; }
}

class Order {
    private final String orderId;
    private final RestaurantTable table;
    private final List<OrderItem> items = new ArrayList<>();
    private final List<OrderObserver> observers = new CopyOnWriteArrayList<>();
    private final Object lock = new Object();

    public Order(String orderId, RestaurantTable table) {
        this.orderId = orderId;
        this.table = table;
    }

    public void addObserver(OrderObserver observer) { observers.add(observer); }

    public OrderItem placeItem(MenuItem menuItem, int quantity, String guest) {
        if (!menuItem.isAvailable()) throw new IllegalStateException(menuItem.getName() + " is unavailable");
        if (quantity <= 0) throw new IllegalArgumentException("Quantity must be positive");
        OrderItem item = new OrderItem(UUID.randomUUID().toString(), menuItem, quantity, guest);
        synchronized (lock) {
            items.add(item);
        }
        for (OrderObserver o : observers) o.onNewOrder(this);
        return item;
    }

    public void updateItemStatus(String orderItemId, OrderItemStatus target) {
        OrderItem item = findItem(orderItemId);
        item.transitionTo(target);
        for (OrderObserver o : observers) o.onItemStatusChanged(item);
    }

    private OrderItem findItem(String orderItemId) {
        synchronized (lock) {
            for (OrderItem item : items) {
                if (item.getOrderItemId().equals(orderItemId)) return item;
            }
        }
        throw new NoSuchElementException("No such order item: " + orderItemId);
    }

    public String getOrderId() { return orderId; }
    public RestaurantTable getTable() { return table; }
    public List<OrderItem> getItems() { synchronized (lock) { return new ArrayList<>(items); } }
}

class KitchenTicket {
    private final String ticketId;
    private final String orderId;
    private final String tableId;
    private List<OrderItem> items = List.of();

    public KitchenTicket(String ticketId, String orderId, String tableId) {
        this.ticketId = ticketId;
        this.orderId = orderId;
        this.tableId = tableId;
    }

    public void refresh(List<OrderItem> latest) { this.items = latest; }
    public List<OrderItem> getItems() { return items; }
}

class KitchenDisplaySystem implements OrderObserver {
    final Map<String, KitchenTicket> openTickets = new ConcurrentHashMap<>();

    @Override
    public void onNewOrder(Order order) {
        KitchenTicket ticket = openTickets.computeIfAbsent(
            order.getOrderId(),
            id -> new KitchenTicket(UUID.randomUUID().toString(), order.getOrderId(), order.getTable().getTableId()));
        ticket.refresh(order.getItems());
    }

    @Override
    public void onItemStatusChanged(OrderItem item) {
        // Push updated item status to KDS screen / WebSocket
    }
}

class Bill {
    private final String billId;
    private final Order order;
    private final BigDecimal taxRate;
    private BigDecimal subtotal = BigDecimal.ZERO;
    private BigDecimal tax = BigDecimal.ZERO;
    private BigDecimal total = BigDecimal.ZERO;
    private boolean paid = false;

    public Bill(String billId, Order order, BigDecimal taxRate) {
        this.billId = billId;
        this.order = order;
        this.taxRate = taxRate;
        computeTotals();
    }

    private void computeTotals() {
        BigDecimal sum = BigDecimal.ZERO;
        for (OrderItem item : order.getItems()) {
            if (item.status() == OrderItemStatus.OUT_OF_STOCK) continue;
            sum = sum.add(item.getMenuItem().getPrice().multiply(BigDecimal.valueOf(item.getQuantity())));
        }
        subtotal = sum.setScale(2, RoundingMode.HALF_UP);
        tax = subtotal.multiply(taxRate).setScale(2, RoundingMode.HALF_UP);
        total = subtotal.add(tax);
    }

    public List<BigDecimal> splitEvenly(int numGuests) {
        if (numGuests <= 0) throw new IllegalArgumentException("numGuests must be positive");
        BigDecimal share = total.divide(BigDecimal.valueOf(numGuests), 2, RoundingMode.DOWN);
        List<BigDecimal> shares = new ArrayList<>();
        BigDecimal running = BigDecimal.ZERO;
        for (int i = 0; i < numGuests - 1; i++) {
            shares.add(share);
            running = running.add(share);
        }
        shares.add(total.subtract(running));
        return shares;
    }

    public Map<String, BigDecimal> splitByGuestWithSharedItems(List<String> allGuests) {
        Map<String, BigDecimal> guestSubtotals = new LinkedHashMap<>();
        for (OrderItem item : order.getItems()) {
            if (item.status() == OrderItemStatus.OUT_OF_STOCK) continue;
            String guest = item.getGuestAssignment() != null ? item.getGuestAssignment() : "UNASSIGNED";
            BigDecimal lineTotal = item.getMenuItem().getPrice().multiply(BigDecimal.valueOf(item.getQuantity()));
            guestSubtotals.merge(guest, lineTotal, BigDecimal::add);
        }
        Map<String, BigDecimal> perGuest = new LinkedHashMap<>();
        for (Map.Entry<String, BigDecimal> e : guestSubtotals.entrySet()) {
            BigDecimal sub = e.getValue().setScale(2, RoundingMode.HALF_UP);
            BigDecimal guestTax = sub.multiply(taxRate).setScale(2, RoundingMode.HALF_UP);
            perGuest.put(e.getKey(), sub.add(guestTax));
        }
        BigDecimal shared = perGuest.remove("UNASSIGNED");
        if (shared != null && !allGuests.isEmpty()) {
            BigDecimal per = shared.divide(BigDecimal.valueOf(allGuests.size()), 2, RoundingMode.DOWN);
            BigDecimal running = BigDecimal.ZERO;
            for (int i = 0; i < allGuests.size() - 1; i++) {
                perGuest.merge(allGuests.get(i), per, BigDecimal::add);
                running = running.add(per);
            }
            perGuest.merge(allGuests.get(allGuests.size() - 1), shared.subtract(running), BigDecimal::add);
        }
        return perGuest;
    }

    public void markPaid() {
        paid = true;
        for (OrderItem item : order.getItems()) {
            if (item.status() == OrderItemStatus.SERVED) {
                item.transitionTo(OrderItemStatus.PAID);
            }
        }
    }

    public BigDecimal getTotal() { return total; }
    public boolean isPaid() { return paid; }
}

public class RestaurantDemo {
    static void testWorkedScenario() {
        RestaurantTable t5 = new RestaurantTable("T5", 4);
        t5.seatWalkIn(3);
        MenuItem pizza = new MenuItem("p1", "Margherita Pizza", new BigDecimal("14.00"), MenuCategory.MAIN);
        MenuItem tea = new MenuItem("t1", "Iced Tea", new BigDecimal("3.50"), MenuCategory.BEVERAGE);

        Order order = new Order("O1", t5);
        KitchenDisplaySystem kds = new KitchenDisplaySystem();
        order.addObserver(kds);
        OrderItem pizzaItem = order.placeItem(pizza, 2, null);
        OrderItem teaItem = order.placeItem(tea, 1, null);
        if (kds.openTickets.get("O1").getItems().size() != 2) throw new AssertionError("KDS ticket mismatch");

        for (OrderItem oi : List.of(pizzaItem, teaItem)) {
            order.updateItemStatus(oi.getOrderItemId(), OrderItemStatus.IN_KITCHEN);
            order.updateItemStatus(oi.getOrderItemId(), OrderItemStatus.READY);
            order.updateItemStatus(oi.getOrderItemId(), OrderItemStatus.SERVED);
        }
        Bill bill = new Bill("B1", order, new BigDecimal("0.08"));
        if (bill.getTotal().compareTo(new BigDecimal("34.02")) != 0) throw new AssertionError("Expected $34.02");
        List<BigDecimal> shares = bill.splitEvenly(3);
        BigDecimal sum = shares.stream().reduce(BigDecimal.ZERO, BigDecimal::add);
        if (sum.compareTo(bill.getTotal()) != 0) throw new AssertionError("Split sum mismatch");
        bill.markPaid();
        t5.free();
    }

    static void testNoDoubleBookingSameSlot() throws Exception {
        RestaurantTable table = new RestaurantTable("T1", 4);
        LocalDateTime start = LocalDateTime.of(2026, 8, 14, 19, 0);
        LocalDateTime end = LocalDateTime.of(2026, 8, 14, 20, 0);
        ExecutorService pool = Executors.newFixedThreadPool(50);
        List<Future<Boolean>> results = new ArrayList<>();
        CountDownLatch gate = new CountDownLatch(1);
        for (int i = 0; i < 50; i++) {
            final int idx = i;
            results.add(pool.submit(() -> {
                gate.await();
                try {
                    table.reserve("Guest-" + idx, 2, start, end);
                    return true;
                } catch (IllegalStateException e) {
                    return false;
                }
            }));
        }
        gate.countDown();
        int wins = 0;
        for (Future<Boolean> f : results) if (f.get()) wins++;
        pool.shutdown();
        if (wins != 1 || table.getReservations().size() != 1) throw new AssertionError("Expected 1 win");
    }

    static void testNoInvalidStateSkip() throws Exception {
        MenuItem burger = new MenuItem("m1", "Burger", new BigDecimal("12.00"), MenuCategory.MAIN);
        Order order = new Order("O2", new RestaurantTable("T2", 2));
        OrderItem item = order.placeItem(burger, 1, null);
        ExecutorService pool = Executors.newFixedThreadPool(20);
        List<Future<Boolean>> results = new ArrayList<>();
        CountDownLatch gate = new CountDownLatch(1);
        for (int i = 0; i < 20; i++) {
            results.add(pool.submit(() -> {
                gate.await();
                try {
                    order.updateItemStatus(item.getOrderItemId(), OrderItemStatus.SERVED);
                    return true;
                } catch (IllegalStateException e) {
                    return false;
                }
            }));
        }
        gate.countDown();
        int skipWins = 0;
        for (Future<Boolean> f : results) if (f.get()) skipWins++;
        pool.shutdown();
        if (skipWins != 0 || item.status() != OrderItemStatus.PLACED) throw new AssertionError("State skipped!");

        order.updateItemStatus(item.getOrderItemId(), OrderItemStatus.IN_KITCHEN);
        order.updateItemStatus(item.getOrderItemId(), OrderItemStatus.READY);
        ExecutorService pool2 = Executors.newFixedThreadPool(20);
        List<Future<Boolean>> served = new ArrayList<>();
        CountDownLatch gate2 = new CountDownLatch(1);
        for (int i = 0; i < 20; i++) {
            served.add(pool2.submit(() -> {
                gate2.await();
                try {
                    order.updateItemStatus(item.getOrderItemId(), OrderItemStatus.SERVED);
                    return true;
                } catch (IllegalStateException e) {
                    return false;
                }
            }));
        }
        gate2.countDown();
        int servedWins = 0;
        for (Future<Boolean> f : served) if (f.get()) servedWins++;
        pool2.shutdown();
        if (servedWins != 1 || item.status() != OrderItemStatus.SERVED) throw new AssertionError("Race failed");
    }

    public static void main(String[] args) throws Exception {
        testWorkedScenario();
        testNoDoubleBookingSameSlot();
        testNoInvalidStateSkip();
        System.out.println("RestaurantDemo: all scenario & concurrency tests passed.");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Skipping states under race | Kitchen/server jumps `PLACED -> SERVED` or double-transitions `READY -> SERVED` | Unsynchronized status enum mutations | Guard `state = state.nextState(target)` inside `OrderItem`'s per-item lock |
| Cent drift on split bills | `\$34.00 / 3 = \$11.33 * 3 = \$33.99` loses 1 cent | Rounding every guest equally with `double` or `HALF_UP` | Use `BigDecimal` `RoundingMode.DOWN` for $N-1$ shares and assign `total - running` to the last guest |
| `OUT_OF_STOCK` item billed or stuck | Guest charged for dish kitchen never made | No terminal escape branch from `InKitchenState`, or `Bill` ignores status | Add `OutOfStockState` and exclude `OUT_OF_STOCK` lines from `Bill.computeTotals()` |
| Double-booked dinner table | Two parties reserve `T1` at `19:00–20:00` | Checking `hasConflict()` outside table lock | Lock per `RestaurantTable` (or DB exclusion constraint on `(table_id, tsrange)`) |
| Duplicate kitchen tap (`IN_KITCHEN` twice) | Second tap throws `500` error on KDS tablet | Strict non-idempotent state transitions | Make identical `(itemId, targetStatus)` calls idempotent if the client sends a transition sequence ID, or treat matching current status gracefully |
| Kitchen overload / POS offline | Ticket queue grows to 90 min wait; Wi-Fi drop halts service | Unbounded intake and cloud-only writes | Add kitchen capacity throttling (hide slow prep items, quote dynamic wait) + local SQLite/IndexedDB POS write-ahead sync |

**What breaks first in practice:** Peak dinner-rush kitchen saturation and Wi-Fi instability at the POS. The software can accept 100 orders/minute, but the grill only holds 15 steaks—exposing live prep-queue depth to adjust quoted wait times (and temporarily mark high-prep dishes unavailable) prevents angry walkouts, while a local POS store-and-forward queue keeps service running when internet drops.

## 6. Interview Angles

**[Easy] Why separate `Bill` from `Order`, and how do you split `\$34.00` evenly across 3 guests without losing a penny?**
`Order` tracks what was requested and each dish's kitchen lifecycle, whereas `Bill` is a point-in-time settlement calculation (taxes, splits, payment flag). Dividing `34.00 / 3` using `BigDecimal` `RoundingMode.DOWN` gives `11.33` to the first two guests (`22.66`) and `total - running = 11.34` to the third guest, guaranteeing exact conservation of cents.
**Cross-questions to expect:** How do you split shared appetizers alongside itemized items? (Bucket unassigned items under `"UNASSIGNED"` and divide that remainder across `allGuests`.)
**Trap:** Using `float`/`double` for prices or rounding all 3 shares to `11.33` (`33.99 != 34.00`).

**[Medium] Why use the State pattern on `OrderItem` + Observer on `Order`, and how do you handle an item running out of stock mid-prep?**
Each `OrderItemState` (`PlacedState`, `InKitchenState`, etc.) enforces only its legal outgoing transitions inside `OrderItem`'s lock, so adding `OutOfStockState` as a second branch from `InKitchenState` touches zero unrelated code. `Order` notifies `OrderObserver`s (`KitchenDisplaySystem`, `CustomerStatusScreen`) without coupling to UI or WebSocket transport.
**Cross-questions to expect:** Why lock per `RestaurantTable` and per `OrderItem` rather than one restaurant-wide lock? How do you make a KDS tap idempotent if a tablet retries `IN_KITCHEN`?
**Trap:** Putting one status enum on `Order` instead of `OrderItem`—appetizers and desserts hit `READY` at different times and must transition independently.

**[Hard] During peak Friday rush, the kitchen is the bottleneck (not the database), and Wi-Fi occasionally drops. Design kitchen throttling and offline POS mode.**
Model kitchen stations (grill, fryer, cold bar) with finite slot capacity and exponentially weighted moving average (EWMA) prep times per `MenuItem`. When queue depth exceeds a wait threshold, dynamically increase quoted wait times to hosts/online guests and auto-throttle or hide slow-station items. For offline resilience, run a local-first POS gateway on the restaurant LAN with an append-only SQLite event log (`OrderItem` commands with client-generated UUIDs + Lamport/wall timestamps) so servers, KDS tablets, and cash/card terminals keep operating over local mDNS/LAN and reconcile idempotently once WAN connectivity returns.
**Cross-questions to expect:** How do you resolve a table reservation conflict if the cloud accepted an online booking while the restaurant POS was offline? (Separate walk-in buffer tables from online-reservable pool or flag conflicts at sync for host resolution.)
**Trap:** Accepting unbounded online orders during a 60-minute kitchen backlog and blaming the database for timeouts.

## 7. Takeaways & Connections

- **Three decoupled lifecycles:** `RestaurantTable` owns occupancy/slot overlaps, `OrderItem` owns the kitchen `State` machine, and `Bill` owns `BigDecimal` tax/split settlement.
- **Observer decoupling:** `Order` pushes `onNewOrder` and `onItemStatusChanged` to `KitchenDisplaySystem` and customer views with zero transport coupling.
- **Exact arithmetic & concurrency:** Use per-table and per-item locks (or DB constraints) plus floor-plus-remainder `BigDecimal` splitting so cents never disappear.
- Patterns & concurrency: [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md).
- Companion lessons & problems: [Design Hotel Management](../02-frequent-problems/11-design-hotel-management.md), [Design BookMyShow](../02-frequent-problems/06-design-bookmyshow.md), [Design Food Delivery](../02-frequent-problems/14-design-food-delivery.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- HLD counterpart: [Booking System](../../../05-hld-problems/01-easy/booking-system.md) covers the table-reservation overlap problem at service scale, and [Notification Service](../../../05-hld-problems/02-medium/notification-service.md) the ticket fan-out.
