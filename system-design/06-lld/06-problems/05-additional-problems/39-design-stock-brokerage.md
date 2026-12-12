---
module: "System Design / Low-Level Design"
topic: "Design a Stock Brokerage System"
subtopic: "BigDecimal atomic buying-power reservation, Strategy order execution, Observer quote triggers, and CAS order claiming"
prerequisites: ["../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../03-design-patterns/03-behavioral/observer-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "hard"
tags: ["lld", "stock-brokerage", "strategy", "observer", "command", "concurrency", "bigdecimal"]
status: "unread"
---

# Design a Stock Brokerage System

```mermaid
classDiagram
    class ExecutionEngine {
        -Map~String, Quote~ quotes
        -Map~String, List~LimitOrder~~ pendingLimitOrders
        +placeOrder(Order order) Order
        +cancelOrder(String orderId) bool
        +onPriceUpdate(String symbol, BigDecimal price)
    }
    class Account {
        -String accountId
        -BigDecimal cashBalance
        -BigDecimal lockedFunds
        -Portfolio portfolio
        -ReentrantLock lock
        +lockFunds(BigDecimal amount) bool
        +settleBuy(BigDecimal locked, BigDecimal notional)
        +releaseFunds(BigDecimal amount)
    }
    class Portfolio {
        -Map~String, Holding~ holdings
        +hasSufficientQuantity(String sym, int qty) bool
        +applyExecution(String sym, OrderSide side, int qty, BigDecimal price)
    }
    class Order {
        <<abstract>>
        #String orderId
        #OrderSide side
        #int quantity
        #OrderStatus status
        +getExecutionStrategy()* OrderExecutionStrategy
    }
    class MarketOrder
    class LimitOrder {
        -BigDecimal limitPrice
        +tryClaim() bool
        +releaseClaim()
    }
    class OrderExecutionStrategy {
        <<interface>>
        +resolvePrice(Order o, Quote q) BigDecimal
    }
    ExecutionEngine --> Account : "locks & settles"
    Account *-- Portfolio : "owns"
    ExecutionEngine o-- Order : "tracks"
    Order <|-- MarketOrder
    Order <|-- LimitOrder
    Order ..> OrderExecutionStrategy : "provides"
```

## 1. The Problem & Intuition

Strategy and Observer give the shape of an order engine (execution rules plus price-triggered callbacks), but money makes the concurrency unforgiving: any check-then-act gap becomes an overdrawn account or a double fill.

**Prompt:** Design an online stock brokerage system (like Robinhood) where users hold cash accounts and stock portfolios, place Market and Limit buy/sell orders against a live quote feed, cancel pending orders, and never overspend buying power or double-execute triggered orders under concurrency.

**Clarifying dialogue:**

- *Order types?* Market orders (fill immediately at live quote) and Limit orders (wait `PENDING` until quote crosses limit price); stop-loss and partial fills as extensions.
- *Exchange order book?* Out of scope—simulate execution against a live external `Quote` feed rather than matching buyers against sellers.
- *Buying power & fund locking?* Verify available `cashBalance - lockedFunds` and reserve funds atomically on placement; settle actual notional on fill (refunding any favorable delta) and release on cancel.
- *Portfolio tracking & concurrency?* Track share quantity and weighted average cost basis per symbol; thread safety across concurrent orders and price updates is mandatory.

**Scope:** **In scope:** cash + `lockedFunds` `Account`, `Portfolio`/`Holding` average-cost accounting, `MarketOrder`/`LimitOrder` via Strategy, price-triggered `Observer` execution with atomic `tryClaim()`, and safe cancellation. **Out of scope:** margin/shorting/options, exchange matching engine, FIFO/LIFO tax lots.

**Why the naive design breaks.** Checking `available >= cost` and then locking funds in two separate steps lets two concurrent orders both see `$10,000` free and reserve `$16,000` total, overdrawing the account. Similarly, iterating `pendingLimitOrders` when two price ticks arrive concurrently executes the same limit order twice—or executes an order concurrently with a user cancellation, both debiting cash and releasing locked funds. Finally, using binary `double` arithmetic for money accumulates rounding errors; use `BigDecimal` (exact decimal/cents precision).

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Responsibility & Ownership |
|---|---|
| `Account` | Owns `cashBalance`, `lockedFunds` (`BigDecimal`), `Portfolio`, and per-account `ReentrantLock` for atomic check-and-lock |
| `Portfolio` & `Holding` | Tracks `quantity` and weighted `averageCost` per symbol under portfolio lock; validates share availability for `SELL` |
| `Order` (abstract) | `orderId`, `account`, `symbol`, `side` (`BUY`/`SELL`), `quantity`, `lockedAmount`, `OrderStatus` |
| `MarketOrder` / `LimitOrder` | Concrete orders; `LimitOrder` owns `tryClaim()` (`PENDING -> EXECUTING`) CAS gate |
| `OrderExecutionStrategy` | Strategy interface (`MarketOrderExecution`, `LimitOrderExecution`, extensible to `StopLossExecution`) |
| `Quote` & `ExecutionEngine` | `Quote` is the Observable feed; `ExecutionEngine` observes price ticks, settles orders, and tracks pending triggers |

### Patterns applied and rejected

- **Strategy (`OrderExecutionStrategy`):** Polymorphically determines fill eligibility and price (`MarketOrderExecution`, `LimitOrderExecution`, `StopLossExecution`) so `ExecutionEngine` needs zero `if/else` order-type branches.
- **Observer (`Quote -> ExecutionEngine`):** Decouples market-data feeds from execution, alerts, and analytics consumers.
- **State / Atomic Claim (`PENDING -> EXECUTING -> EXECUTED / CANCELLED`):** `tryClaim()` serializes concurrent price updates and `cancelOrder()` so at most one thread ever transitions a `LimitOrder` out of `PENDING`.
- **Per-account `ReentrantLock` (vs global engine lock):** Account A's trades never block Account B.

## 3. Worked Numerical / Trace Example

Scenario: Account `ACC-1` has `cashBalance = $5,000.00`, `lockedFunds = $0.00`. `AAPL` quote is `$180.00`.

| Step | Operation | Cash Balance | Locked Funds | Portfolio `AAPL` | Order Status |
|---|---|---|---|---|---|
| 1 | `placeOrder(MarketOrder BUY 10 AAPL)` | `$5,000.00` | `+$1,800.00` | `0` | `PENDING` |
| 2 | `executeMarketOrder` fills @ `$180.00` | `$3,200.00` | `$0.00` | `10 @ $180.00` | `EXECUTED` |
| 3 | `placeOrder(LimitOrder SELL 10 AAPL @ $190.00)` | `$3,200.00` | `$0.00` (checks shares) | `10 @ $180.00` | `PENDING` |
| 4 | `onPriceUpdate("AAPL", $191.00)` -> `tryClaim()` wins | `+$1,910.00 -> $5,110.00` | `$0.00` | `0` | `EXECUTED` |

Total equity check after Step 2: `$3,200.00 + 10 * $180.00 = $5,000.00` (exact conservation). Note how favorable slippage works on a `BUY` limit order at `$190.00` filling at `$185.00`: `settleBuy` releases `$1,900.00` from `lockedFunds` while debiting `$1,850.00` from `cashBalance`, automatically leaving the `$50.00` savings in available buying power.

## 4. Minimal Code / Schema / Execution Pattern

Self-contained Java implementation using exact `BigDecimal` arithmetic, `OrderExecutionStrategy`, `StopLossExecution` extensibility, `Portfolio` average-cost updates, and the multi-threaded concurrency test harness:

```java
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.locks.ReentrantLock;

enum OrderSide { BUY, SELL }
enum OrderStatus { PENDING, EXECUTING, EXECUTED, CANCELLED, REJECTED }

class InsufficientFundsException extends RuntimeException {
    public InsufficientFundsException(String msg) { super(msg); }
}

class InsufficientHoldingsException extends RuntimeException {
    public InsufficientHoldingsException(String msg) { super(msg); }
}

class Holding {
    private final String symbol;
    private int quantity = 0;
    private BigDecimal averageCost = BigDecimal.ZERO.setScale(2, RoundingMode.HALF_EVEN);

    public Holding(String symbol) { this.symbol = symbol; }

    public void applyBuy(int qty, BigDecimal fillPrice) {
        BigDecimal oldCost = averageCost.multiply(BigDecimal.valueOf(quantity));
        BigDecimal newCost = fillPrice.multiply(BigDecimal.valueOf(qty));
        quantity += qty;
        averageCost = oldCost.add(newCost).divide(BigDecimal.valueOf(quantity), 4, RoundingMode.HALF_EVEN);
    }

    public void applySell(int qty) {
        if (qty > quantity) throw new InsufficientHoldingsException("Insufficient shares of " + symbol);
        quantity -= qty;
    }

    public int getQuantity() { return quantity; }
    public BigDecimal getAverageCost() { return averageCost; }
}

class Portfolio {
    private final Map<String, Holding> holdings = new HashMap<>();
    private final ReentrantLock lock = new ReentrantLock();

    public boolean hasSufficientQuantity(String symbol, int qty) {
        lock.lock();
        try {
            Holding h = holdings.get(symbol);
            return h != null && h.getQuantity() >= qty;
        } finally {
            lock.unlock();
        }
    }

    public void applyExecution(String symbol, OrderSide side, int qty, BigDecimal fillPrice) {
        lock.lock();
        try {
            Holding h = holdings.computeIfAbsent(symbol, Holding::new);
            if (side == OrderSide.BUY) h.applyBuy(qty, fillPrice);
            else h.applySell(qty);
        } finally {
            lock.unlock();
        }
    }

    public int getQuantity(String symbol) {
        lock.lock();
        try {
            Holding h = holdings.get(symbol);
            return h == null ? 0 : h.getQuantity();
        } finally {
            lock.unlock();
        }
    }
}

class Account {
    private final String accountId;
    private BigDecimal cashBalance;
    private BigDecimal lockedFunds = BigDecimal.ZERO.setScale(2, RoundingMode.HALF_EVEN);
    private final Portfolio portfolio = new Portfolio();
    private final ReentrantLock lock = new ReentrantLock();

    public Account(String accountId, BigDecimal cashBalance) {
        this.accountId = accountId;
        this.cashBalance = cashBalance.setScale(2, RoundingMode.HALF_EVEN);
    }

    public boolean lockFunds(BigDecimal amount) {
        lock.lock();
        try {
            BigDecimal available = cashBalance.subtract(lockedFunds);
            if (available.compareTo(amount) < 0) return false;
            lockedFunds = lockedFunds.add(amount);
            return true;
        } finally {
            lock.unlock();
        }
    }

    public void releaseFunds(BigDecimal amount) {
        lock.lock();
        try {
            lockedFunds = lockedFunds.subtract(amount).max(BigDecimal.ZERO);
        } finally {
            lock.unlock();
        }
    }

    public void settleBuy(BigDecimal lockedAmount, BigDecimal actualNotional) {
        lock.lock();
        try {
            lockedFunds = lockedFunds.subtract(lockedAmount);
            cashBalance = cashBalance.subtract(actualNotional);
        } finally {
            lock.unlock();
        }
    }

    public void credit(BigDecimal amount) {
        lock.lock();
        try {
            cashBalance = cashBalance.add(amount);
        } finally {
            lock.unlock();
        }
    }

    public String getAccountId() { return accountId; }
    public Portfolio getPortfolio() { return portfolio; }
    public BigDecimal getCashBalance() { lock.lock(); try { return cashBalance; } finally { lock.unlock(); } }
    public BigDecimal getLockedFunds() { lock.lock(); try { return lockedFunds; } finally { lock.unlock(); } }
}

interface PriceObserver {
    void onPriceUpdate(String symbol, BigDecimal newPrice);
}

class Quote {
    private final String symbol;
    private volatile BigDecimal price;
    private final List<PriceObserver> observers = new CopyOnWriteArrayList<>();

    public Quote(String symbol, BigDecimal price) {
        this.symbol = symbol;
        this.price = price;
    }

    public void subscribe(PriceObserver obs) { observers.add(obs); }

    public void updatePrice(BigDecimal newPrice) {
        this.price = newPrice;
        for (PriceObserver obs : observers) obs.onPriceUpdate(symbol, newPrice);
    }

    public String getSymbol() { return symbol; }
    public BigDecimal getPrice() { return price; }
}

interface OrderExecutionStrategy {
    BigDecimal resolvePrice(Order order, Quote quote);
}

abstract class Order {
    private final String orderId;
    private final Account account;
    private final String symbol;
    private final OrderSide side;
    private final int quantity;
    private volatile BigDecimal lockedAmount = BigDecimal.ZERO;
    private volatile BigDecimal fillPrice;
    private volatile OrderStatus status = OrderStatus.PENDING;
    private final ReentrantLock claimLock = new ReentrantLock();

    protected Order(String orderId, Account account, String symbol, OrderSide side, int quantity) {
        this.orderId = orderId;
        this.account = account;
        this.symbol = symbol;
        this.side = side;
        this.quantity = quantity;
    }

    public abstract OrderExecutionStrategy getExecutionStrategy();

    public boolean tryClaim() {
        claimLock.lock();
        try {
            if (status != OrderStatus.PENDING) return false;
            status = OrderStatus.EXECUTING;
            return true;
        } finally {
            claimLock.unlock();
        }
    }

    public void releaseClaim() {
        claimLock.lock();
        try {
            if (status == OrderStatus.EXECUTING) status = OrderStatus.PENDING;
        } finally {
            claimLock.unlock();
        }
    }

    public String getOrderId() { return orderId; }
    public Account getAccount() { return account; }
    public String getSymbol() { return symbol; }
    public OrderSide getSide() { return side; }
    public int getQuantity() { return quantity; }
    public BigDecimal getLockedAmount() { return lockedAmount; }
    public void setLockedAmount(BigDecimal lockedAmount) { this.lockedAmount = lockedAmount; }
    public OrderStatus getStatus() { return status; }
    public void setStatus(OrderStatus status) { this.status = status; }
    public void setFillPrice(BigDecimal fillPrice) { this.fillPrice = fillPrice; }
    public BigDecimal getFillPrice() { return fillPrice; }
}

class MarketOrderExecution implements OrderExecutionStrategy {
    @Override
    public BigDecimal resolvePrice(Order order, Quote quote) { return quote.getPrice(); }
}

class LimitOrderExecution implements OrderExecutionStrategy {
    @Override
    public BigDecimal resolvePrice(Order order, Quote quote) {
        LimitOrder lo = (LimitOrder) order;
        BigDecimal price = quote.getPrice();
        if (lo.getSide() == OrderSide.BUY && price.compareTo(lo.getLimitPrice()) <= 0) return price;
        if (lo.getSide() == OrderSide.SELL && price.compareTo(lo.getLimitPrice()) >= 0) return price;
        return null;
    }
}

class StopLossExecution implements OrderExecutionStrategy {
    @Override
    public BigDecimal resolvePrice(Order order, Quote quote) {
        StopLossOrder so = (StopLossOrder) order;
        return quote.getPrice().compareTo(so.getStopPrice()) <= 0 ? quote.getPrice() : null;
    }
}

class MarketOrder extends Order {
    public MarketOrder(String id, Account acc, String sym, OrderSide side, int qty) {
        super(id, acc, sym, side, qty);
    }
    @Override public OrderExecutionStrategy getExecutionStrategy() { return new MarketOrderExecution(); }
}

class LimitOrder extends Order {
    private final BigDecimal limitPrice;
    public LimitOrder(String id, Account acc, String sym, OrderSide side, int qty, BigDecimal limitPrice) {
        super(id, acc, sym, side, qty);
        this.limitPrice = limitPrice;
    }
    public BigDecimal getLimitPrice() { return limitPrice; }
    @Override public OrderExecutionStrategy getExecutionStrategy() { return new LimitOrderExecution(); }
}

class StopLossOrder extends Order {
    private final BigDecimal stopPrice;
    public StopLossOrder(String id, Account acc, String sym, int qty, BigDecimal stopPrice) {
        super(id, acc, sym, OrderSide.SELL, qty);
        this.stopPrice = stopPrice;
    }
    public BigDecimal getStopPrice() { return stopPrice; }
    @Override public OrderExecutionStrategy getExecutionStrategy() { return new StopLossExecution(); }
}

class ExecutionEngine implements PriceObserver {
    private final Map<String, Quote> quotes = new ConcurrentHashMap<>();
    private final Map<String, List<Order>> pendingTriggerOrders = new ConcurrentHashMap<>();
    private final Map<String, Order> allOrders = new ConcurrentHashMap<>();
    private final AtomicInteger fillCount = new AtomicInteger(0);

    public void registerQuote(Quote quote) {
        quotes.put(quote.getSymbol(), quote);
        quote.subscribe(this);
    }

    public Order placeOrder(Order order) {
        Account account = order.getAccount();
        if (order.getSide() == OrderSide.BUY) {
            BigDecimal reserve = estimateReserveAmount(order);
            if (!account.lockFunds(reserve)) {
                order.setStatus(OrderStatus.REJECTED);
                throw new InsufficientFundsException("Insufficient buying power for " + order.getOrderId());
            }
            order.setLockedAmount(reserve);
        } else if (!account.getPortfolio().hasSufficientQuantity(order.getSymbol(), order.getQuantity())) {
            order.setStatus(OrderStatus.REJECTED);
            throw new InsufficientHoldingsException("Insufficient shares for " + order.getOrderId());
        }

        allOrders.put(order.getOrderId(), order);
        if (order instanceof MarketOrder) {
            Quote q = quotes.get(order.getSymbol());
            fillOrder(order, order.getExecutionStrategy().resolvePrice(order, q));
        } else {
            pendingTriggerOrders.computeIfAbsent(order.getSymbol(), k -> new CopyOnWriteArrayList<>()).add(order);
        }
        return order;
    }

    private BigDecimal estimateReserveAmount(Order order) {
        Quote q = quotes.get(order.getSymbol());
        if (q == null) throw new NoSuchElementException("No quote for " + order.getSymbol());
        BigDecimal ref = (order instanceof LimitOrder lo) ? lo.getLimitPrice() : q.getPrice();
        return ref.multiply(BigDecimal.valueOf(order.getQuantity()));
    }

    private void fillOrder(Order order, BigDecimal fillPrice) {
        BigDecimal notional = fillPrice.multiply(BigDecimal.valueOf(order.getQuantity()));
        if (order.getSide() == OrderSide.BUY) {
            order.getAccount().settleBuy(order.getLockedAmount(), notional);
        } else {
            order.getAccount().credit(notional);
        }
        order.getAccount().getPortfolio().applyExecution(order.getSymbol(), order.getSide(), order.getQuantity(), fillPrice);
        order.setFillPrice(fillPrice);
        order.setStatus(OrderStatus.EXECUTED);
        fillCount.incrementAndGet();
    }

    @Override
    public void onPriceUpdate(String symbol, BigDecimal newPrice) {
        List<Order> candidates = pendingTriggerOrders.get(symbol);
        Quote q = quotes.get(symbol);
        if (candidates == null || q == null) return;

        for (Order order : candidates) {
            if (!order.tryClaim()) continue;
            BigDecimal fillPrice = order.getExecutionStrategy().resolvePrice(order, q);
            if (fillPrice == null) {
                order.releaseClaim();
                continue;
            }
            fillOrder(order, fillPrice);
            candidates.remove(order);
        }
    }

    public boolean cancelOrder(String orderId) {
        Order order = allOrders.get(orderId);
        if (order == null || order instanceof MarketOrder) return false;
        if (!order.tryClaim()) return false;
        order.setStatus(OrderStatus.CANCELLED);
        if (order.getSide() == OrderSide.BUY) {
            order.getAccount().releaseFunds(order.getLockedAmount());
        }
        List<Order> list = pendingTriggerOrders.get(order.getSymbol());
        if (list != null) list.remove(order);
        return true;
    }

    public int getFillCount() { return fillCount.get(); }
}

public class StockBrokerageConcurrencyTest {
    public static void main(String[] args) throws InterruptedException {
        // Test 1: 100 threads racing $200 buys against $10,000 -> exactly 50 lock
        Account acc1 = new Account("ACC-1", new BigDecimal("10000.00"));
        ExecutionEngine eng1 = new ExecutionEngine();
        eng1.registerQuote(new Quote("XYZ", new BigDecimal("200.00")));
        AtomicInteger ok = new AtomicInteger(0), rej = new AtomicInteger(0);
        List<Thread> ts = new ArrayList<>();
        for (int i = 0; i < 100; i++) {
            final int id = i;
            ts.add(new Thread(() -> {
                try {
                    eng1.placeOrder(new LimitOrder("O-" + id, acc1, "XYZ", OrderSide.BUY, 1, new BigDecimal("200.00")));
                    ok.incrementAndGet();
                } catch (InsufficientFundsException e) { rej.incrementAndGet(); }
            }));
        }
        for (Thread t : ts) t.start();
        for (Thread t : ts) t.join();
        if (ok.get() != 50 || rej.get() != 50 || acc1.getLockedFunds().compareTo(new BigDecimal("10000.00")) != 0) {
            throw new AssertionError("Overspend guard failed");
        }

        // Test 2: 20 concurrent price updates trigger limit order exactly once
        Account acc2 = new Account("ACC-2", new BigDecimal("5000.00"));
        ExecutionEngine eng2 = new ExecutionEngine();
        Quote aapl = new Quote("AAPL", new BigDecimal("200.00"));
        eng2.registerQuote(aapl);
        Order lo = eng2.placeOrder(new LimitOrder("L-1", acc2, "AAPL", OrderSide.BUY, 10, new BigDecimal("190.00")));

        CountDownLatch gate = new CountDownLatch(1);
        List<Thread> priceThreads = new ArrayList<>();
        for (int i = 0; i < 20; i++) {
            priceThreads.add(new Thread(() -> {
                try { gate.await(); } catch (InterruptedException ignored) {}
                aapl.updatePrice(new BigDecimal("185.00"));
            }));
        }
        for (Thread t : priceThreads) t.start();
        gate.countDown();
        for (Thread t : priceThreads) t.join();
        if (eng2.getFillCount() != 1 || acc2.getCashBalance().compareTo(new BigDecimal("3150.00")) != 0
                || acc2.getLockedFunds().compareTo(BigDecimal.ZERO) != 0 || lo.getStatus() != OrderStatus.EXECUTED) {
            throw new AssertionError("Concurrent trigger fill failed");
        }

        // Test 3: Cancel racing with triggering price update -> mutually exclusive
        Account acc3 = new Account("ACC-3", new BigDecimal("2000.00"));
        ExecutionEngine eng3 = new ExecutionEngine();
        Quote msft = new Quote("MSFT", new BigDecimal("100.00"));
        eng3.registerQuote(msft);
        Order raceOrder = eng3.placeOrder(new LimitOrder("R-1", acc3, "MSFT", OrderSide.BUY, 5, new BigDecimal("90.00")));
        Thread cThread = new Thread(() -> eng3.cancelOrder("R-1"));
        Thread pThread = new Thread(() -> msft.updatePrice(new BigDecimal("85.00")));
        cThread.start(); pThread.start();
        cThread.join(); pThread.join();
        if ((raceOrder.getStatus() == OrderStatus.EXECUTED) == (raceOrder.getStatus() == OrderStatus.CANCELLED)
                || acc3.getLockedFunds().compareTo(BigDecimal.ZERO) != 0) {
            throw new AssertionError("Cancel-vs-fill race failed");
        }
        System.out.println("PASS: StockBrokerageConcurrencyTest");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Double-spent buying power | Two orders lock `$8,000` each on a `$10,000` account | Checking `available >= cost` outside `Account.lock` | Atomic check-and-lock inside per-account `ReentrantLock` |
| Double-triggered limit order | Quote tick storms fill the same `LimitOrder` twice | Iterating pending list without claiming `OrderStatus` atomically | `tryClaim()` CAS (`PENDING -> EXECUTING`) per order |
| Cancel + fill both succeed | Cash debited AND locked funds released | Cancel and price callback lack shared claim lock | Route both `cancelOrder` and `onPriceUpdate` through `tryClaim()` |
| Floating-point penny drift | Ledger off by `$0.01` across thousands of fills | Using `double` instead of `BigDecimal` / integer minor units | Use `BigDecimal` (`RoundingMode.HALF_EVEN`) or integer cents |
| Partial fill or halted symbol | Order stays `EXECUTING` forever, funds stay locked | Execution assumes all-or-nothing fill at one quote | Add `PARTIALLY_FILLED` state with remaining-quantity tracking; release the unfilled reserve on cancel or expiry |
| Sell-side overselling shares | Concurrent sell orders short-sell unowned shares | Checking `hasSufficientQuantity` without reserving share count | Add `lockedQuantity` reservation on `Holding` alongside cash locking |

**What breaks first in practice:** **buying-power / share-reservation races** at order entry and **quote-tick fan-out saturation** at market open—not single-order arithmetic.

## 6. Interview Angles

**[Easy] Why lock funds at order placement rather than execution time, and how do Market vs Limit orders differ?**
Without locking funds at placement, a user could place five overlapping `$5,000` limit buy orders against a single `$5,000` balance, and all five could trigger simultaneously later. A `MarketOrder` fills immediately against the current quote; a `LimitOrder` stays `PENDING` until a quote crosses `limitPrice` (`<=` for `BUY`, `>=` for `SELL`).
**Cross-questions to expect:** Why does a `SELL` order validate share holdings instead of locking cash? How is `averageCost` updated on buys vs sells?
**Trap:** Checking `cashBalance >= cost` without subtracting `lockedFunds`, allowing open limit orders' cash to be spent twice.

**[Medium] Explain Strategy + Observer wiring, `tryClaim()` concurrency, and extending for StopLossOrder or partial fills.**
`Order.getExecutionStrategy()` lets `ExecutionEngine.onPriceUpdate()` dispatch `MarketOrder`, `LimitOrder`, and `StopLossOrder` (`quote <= stopPrice`) polymorphically with zero `if/else` edits to the engine. `tryClaim()` atomically moves `PENDING -> EXECUTING` under `order.claimLock` so concurrent quote threads and `cancelOrder()` cannot both win. For partial fills, track `filledQuantity` + `PARTIALLY_FILLED` status, settle incremental notional, recalculate weighted-average cost per fill, and release proportional `lockedAmount` only on cancel.
**Cross-questions to expect:** Why is `Quote` the Subject and `ExecutionEngine` the Observer rather than vice versa?
**Trap:** Updating `LimitOrder` status without `releaseClaim()` when the quote didn't actually cross the limit, leaving the order stuck in `EXECUTING` forever.

**[Hard] Staff: Regulatory immutable audit log under concurrent entry, plus handling a 50x market-open burst.**
For SEC/FINRA best-execution compliance, every order state transition (`NEW`, `LOCKED`, `ROUTED`, `PARTIAL_FILL`, `EXECUTED`, `CANCELLED`) appends an immutable, monotonically sequenced event (carrying `quote_timestamp`, `quote_price`, `order_id`, `account_id`) into an append-only ledger/Kafka topic *per account/symbol partition* so causal order is provable. During a 50x market-open burst in 30 seconds, `CopyOnWriteArrayList` in `pendingTriggerOrders` and synchronous observer callbacks on the quote-feed thread saturate first. Replace `CopyOnWriteArrayList` with price-bucketed skip-lists/trees (`TreeMap<BigDecimal, Set<Order>>` per symbol so ticks only inspect crossed buckets, not all pending orders!), decouple market-data ticks via a ring buffer/conflation queue, and **shed stale intermediate market-data ticks** while **preserving order-acknowledgment and fill durability paths**—because dropping an intermediate price display frame is recoverable on the next tick, whereas dropping or delaying an order execution ack causes duplicate client retries and regulatory violations.
**Cross-questions to expect:** Why does price-bucketing beat linear scanning `pendingTriggerOrders` on every quote tick?
**Trap:** Shedding order placement/acknowledgment requests while forwarding every millisecond quote tick under 50x burst load.

## 7. Takeaways & Connections

- Make check-and-lock atomic on `Account` (`BigDecimal` precision) and share-reservation atomic on `Portfolio`.
- Gate `LimitOrder` triggers and cancellations through the same `tryClaim()` CAS so no order ever fills twice or cancels after execution.
- Use **Strategy** for order-type execution rules and **Observer** for quote-driven triggers so adding `StopLossOrder` edits zero engine code.
- Related patterns: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md).
- SOLID & method: [Open/Closed](../../02-solid-principles/02-open-closed.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Practice next: [Design Digital Wallet](40-design-digital-wallet.md), [Design Rate Limiter](../01-core-problems/02-design-rate-limiter.md).
- HLD counterpart: [Stock Exchange](../../../05-hld-problems/03-hard/stock-exchange.md) covers the matching engine this design deliberately leaves out (order book, price-time priority, sequencer).
