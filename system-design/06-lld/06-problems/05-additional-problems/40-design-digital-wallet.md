---
module: "System Design / Low-Level Design"
topic: "Design a Digital Wallet Service"
subtopic: "Double-entry immutable ledger, double-checked idempotency dedup, total walletId lock ordering, and BigDecimal conservation"
prerequisites: ["../../02-solid-principles/01-single-responsibility.md", "../../04-concurrency/concurrency-patterns.md", "../../03-design-patterns/03-behavioral/command-pattern.md"]
difficulty: "hard"
tags: ["lld", "digital-wallet", "ledger", "double-entry", "idempotency", "concurrency", "deadlock-avoidance"]
status: "unread"
---

# Design a Digital Wallet Service

```mermaid
classDiagram
    class WalletService {
        -Map~Long, Wallet~ wallets
        -List~Transaction~ ledger
        -Map~String, IdempotencyRecord~ idempotencyStore
        -BankGateway bankGateway
        +transfer(TransferRequest req) TransferResult
        +topUp(long walletId, BigDecimal amt, LinkedBankAccount acc) TransferResult
        +getTransactionHistory(long walletId) List~Transaction~
    }
    class Wallet {
        -long walletId
        -String userId
        -BigDecimal balance
        -ReentrantLock lock
        +debit(BigDecimal amount)
        +credit(BigDecimal amount)
    }
    class Transaction {
        -String transactionId
        -String transferId
        -long walletId
        -EntryType type
        -BigDecimal amount
        -BigDecimal balanceAfter
    }
    class TransferRequest {
        -String idempotencyKey
        -long fromWalletId
        -long toWalletId
        -BigDecimal amount
    }
    class IdempotencyRecord {
        -String idempotencyKey
        -RequestStatus status
        -TransferResult result
    }
    WalletService *-- Wallet : "locks min(id), max(id)"
    WalletService *-- Transaction : "appends DEBIT + CREDIT"
    WalletService *-- IdempotencyRecord : "dedupes retries"
    WalletService ..> TransferRequest : "executes"
```

## 1. The Problem & Intuition

The Command and SRP lessons treat an operation as one unit with one reason to change; a wallet transfer is exactly that unit, and the whole design is about making it atomic, idempotent and auditable.

**Prompt:** Design a digital wallet service (like PayPal, Venmo, or PhonePe) where users hold single-currency balances, transfer money atomically between wallets with idempotent retry guarantees, top up from linked bank accounts, and maintain a complete double-entry transaction ledger without ever deadlocking or creating/destroying money.

**Clarifying dialogue:**

- *Scope?* Peer-to-peer wallet transfers and bank top-ups (`BankGateway`); no card checkout or merchant payouts.
- *Currency?* Single currency (`USD`, `BigDecimal` cents-exact) for core design; multi-currency FX as extension.
- *Retries & overdraft?* Client supplies an `idempotencyKey` per transfer—retries never double-debit; balances can never go negative.
- *Ledger & transactions?* Immutable double-entry ledger (`DEBIT` + `CREDIT` rows sharing a `transferId`) is the audit source of truth; single-service ACID model (distributed cross-region saga/2PC discussed at Staff level).

**Scope:** **In scope:** wallet creation, deadlock-free P2P transfers, double-checked idempotency dedup, double-entry ledger (`DEBIT` + `CREDIT`), `topUp` isolating external gateway I/O outside locks, history queries, and conservation checks. **Out of scope:** AML/KYC, chargebacks, auth, card networks.

**Why the naive design breaks.** Simply decrementing `from.balance -= x` and incrementing `to.balance += x` leaves zero audit trail to reconcile bugs or prove conservation of money. Checking `idempotencyStore` once before locking lets two concurrent retries both pass the miss check and double-debit the sender. Worst of all, locking `from.lock` then `to.lock` triggers instant **circular-wait deadlocks** whenever Wallet 1 transfers to Wallet 2 at the same time Wallet 2 transfers to Wallet 1.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Responsibility & Ownership |
|---|---|
| `Wallet` | Comparable `walletId`, `BigDecimal` cached spendable balance (derived from ledger), and per-wallet `ReentrantLock` |
| `Transaction` | Immutable double-entry row (`transactionId`, `transferId`, `walletId`, `EntryType`: `DEBIT`/`CREDIT`, `amount`, `balanceAfter`, `TransactionSource`) |
| `TransferRequest` | Command payload carrying `idempotencyKey`, `fromWalletId`, `toWalletId`, and positive `BigDecimal amount` |
| `IdempotencyRecord` | Maps `idempotencyKey -> TransferResult` (`COMPLETED`/`FAILED`) for exactly-once replay |
| `LinkedBankAccount` & `BankGateway` | External funding rail invoked **before** acquiring wallet locks |
| `WalletService` | Enforces canonical lock ordering, double-checked idempotency, balance checks, and paired ledger writes |

### Deadlock-free total lock ordering

Every bidirectional transfer (`1 -> 2` vs `2 -> 1`) acquires locks in ascending `walletId` order (`first = min(from, to)`, `second = max(from, to)`), releasing in reverse order inside `finally`. Because both directions request Wallet `1` before Wallet `2`, circular wait is structurally impossible.

### Double-checked idempotency & external I/O isolation

1. **Fast-path dedup:** check `idempotencyStore` before locking to short-circuit already-finished retries cheaply.
2. **In-lock second check:** re-check `idempotencyStore` *after* acquiring `(first, second)` wallet locks—closing the race window where two parallel retries both saw `null` in step 1. (In distributed PostgreSQL, replace with `UNIQUE(idempotency_key)` + `INSERT ... ON CONFLICT DO NOTHING` inside the same ACID transaction as the ledger rows.)
3. **Gateway outside lock:** in `topUp()`, call `bankGateway.pullFunds()` *before* locking the wallet so slow network I/O never blocks concurrent wallet operations.

## 3. Worked Numerical / Trace Example

Scenario: Wallet `1` (`$100.00`) transfers `$30.00` to Wallet `2` (`$50.00`) with `idempotencyKey = "key-1"`, then client retries `"key-1"` after a network timeout.

| Step | Thread / Call | Lock Order | Wallet 1 | Wallet 2 | Ledger / Idempotency Store |
|---|---|---|---|---|---|
| 1 | `transfer("key-1", 1 -> 2, $30)` | Lock `1`, then `2` | `$100.00` | `$50.00` | Miss before lock & miss inside lock |
| 2 | Re-check balance `100 >= 30` | Holding `1, 2` | `$70.00` | `$80.00` | Appends `DEBIT(1, 30, bal=70)` + `CREDIT(2, 30, bal=80)` under `T1` |
| 3 | Record result & unlock `2`, `1` | Released | `$70.00` | `$80.00` | `idempotency["key-1"] = COMPLETED(T1)` |
| 4 | Retry `transfer("key-1", 1 -> 2, $30)` | None (fast hit) | `$70.00` | `$80.00` | Returns cached `T1` immediately |

System total before (`$100 + $50 = $150.00`) equals system total after (`$70 + $80 = $150.00`), and the global sum of all `CREDIT` minus `DEBIT` transfer legs equals `0`.

## 4. Minimal Code / Schema / Execution Pattern

Self-contained Java implementation using `BigDecimal`, canonical `(min, max)` lock ordering, double-checked idempotency, `BankGateway` top-up, multi-currency FX pattern sketch, and the 200-thread bidirectional deadlock + retry concurrency test harness:

```java
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.Instant;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.ReentrantLock;

enum EntryType { DEBIT, CREDIT }
enum TransactionSource { P2P_TRANSFER, EXTERNAL_TOPUP }
enum RequestStatus { COMPLETED, FAILED }

class InsufficientFundsException extends RuntimeException {
    public InsufficientFundsException(String msg) { super(msg); }
}

class Wallet {
    private final long walletId;
    private final String userId;
    private BigDecimal balance;
    private final ReentrantLock lock = new ReentrantLock();

    public Wallet(long walletId, String userId, BigDecimal balance) {
        this.walletId = walletId;
        this.userId = userId;
        this.balance = balance.setScale(2, RoundingMode.HALF_EVEN);
    }

    public void debit(BigDecimal amount) { this.balance = this.balance.subtract(amount); }
    public void credit(BigDecimal amount) { this.balance = this.balance.add(amount); }
    public long getWalletId() { return walletId; }
    public String getUserId() { return userId; }
    public BigDecimal getBalance() { return balance; }
    public ReentrantLock getLock() { return lock; }
}

class Transaction {
    private final String transactionId;
    private final String transferId;
    private final long walletId;
    private final EntryType type;
    private final BigDecimal amount;
    private final BigDecimal balanceAfter;
    private final TransactionSource source;
    private final Instant timestamp;

    public Transaction(String transactionId, String transferId, long walletId, EntryType type,
                       BigDecimal amount, BigDecimal balanceAfter, TransactionSource source, Instant timestamp) {
        this.transactionId = transactionId;
        this.transferId = transferId;
        this.walletId = walletId;
        this.type = type;
        this.amount = amount;
        this.balanceAfter = balanceAfter;
        this.source = source;
        this.timestamp = timestamp;
    }

    public String getTransactionId() { return transactionId; }
    public String getTransferId() { return transferId; }
    public long getWalletId() { return walletId; }
    public EntryType getType() { return type; }
    public BigDecimal getAmount() { return amount; }
    public BigDecimal getBalanceAfter() { return balanceAfter; }
    public TransactionSource getSource() { return source; }
    public Instant getTimestamp() { return timestamp; }
}

class TransferRequest {
    private final String idempotencyKey;
    private final long fromWalletId;
    private final long toWalletId;
    private final BigDecimal amount;

    public TransferRequest(String idempotencyKey, long fromWalletId, long toWalletId, BigDecimal amount) {
        this.idempotencyKey = idempotencyKey;
        this.fromWalletId = fromWalletId;
        this.toWalletId = toWalletId;
        this.amount = amount;
    }

    public String getIdempotencyKey() { return idempotencyKey; }
    public long getFromWalletId() { return fromWalletId; }
    public long getToWalletId() { return toWalletId; }
    public BigDecimal getAmount() { return amount; }
}

class TransferResult {
    private final boolean success;
    private final String idempotencyKey;
    private final String transferId;
    private final BigDecimal fromBalance;
    private final BigDecimal toBalance;
    private final String failureReason;

    private TransferResult(boolean success, String key, String transferId,
                           BigDecimal fromBal, BigDecimal toBal, String reason) {
        this.success = success;
        this.idempotencyKey = key;
        this.transferId = transferId;
        this.fromBalance = fromBal;
        this.toBalance = toBal;
        this.failureReason = reason;
    }

    public static TransferResult success(String key, String transferId, BigDecimal fromBal, BigDecimal toBal) {
        return new TransferResult(true, key, transferId, fromBal, toBal, null);
    }

    public static TransferResult failed(String key, String reason) {
        return new TransferResult(false, key, null, null, null, reason);
    }

    public boolean isSuccess() { return success; }
    public String getTransferId() { return transferId; }
    public String getFailureReason() { return failureReason; }
}

class IdempotencyRecord {
    private final String idempotencyKey;
    private final String transferId;
    private final RequestStatus status;
    private final TransferResult result;
    private final Instant createdAt;

    public IdempotencyRecord(String key, String transferId, RequestStatus status, TransferResult result, Instant ts) {
        this.idempotencyKey = key;
        this.transferId = transferId;
        this.status = status;
        this.result = result;
        this.createdAt = ts;
    }
    public TransferResult getResult() { return result; }
}

record LinkedBankAccount(String accountId, String userId, String externalRef) {}
record GatewayResult(boolean isSuccess, String reason) {}

interface BankGateway {
    GatewayResult pullFunds(LinkedBankAccount account, BigDecimal amount);
}

class WalletService {
    final Map<Long, Wallet> wallets;
    final List<Transaction> ledger = Collections.synchronizedList(new ArrayList<>());
    private final Map<String, IdempotencyRecord> idempotencyStore = new ConcurrentHashMap<>();
    private final Object idempotencyLock = new Object();
    private final BankGateway bankGateway;

    public WalletService(Map<Long, Wallet> wallets, BankGateway bankGateway) {
        this.wallets = wallets;
        this.bankGateway = bankGateway;
    }

    public TransferResult transfer(TransferRequest req) {
        if (req.getAmount() == null || req.getAmount().compareTo(BigDecimal.ZERO) <= 0) {
            throw new IllegalArgumentException("Transfer amount must be positive");
        }
        synchronized (idempotencyLock) {
            IdempotencyRecord existing = idempotencyStore.get(req.getIdempotencyKey());
            if (existing != null) return existing.getResult();
        }
        if (req.getFromWalletId() == req.getToWalletId()) {
            throw new IllegalArgumentException("Cannot transfer to the same wallet");
        }

        Wallet from = wallets.get(req.getFromWalletId());
        Wallet to = wallets.get(req.getToWalletId());
        if (from == null || to == null) throw new NoSuchElementException("Unknown wallet");

        Wallet first = from.getWalletId() < to.getWalletId() ? from : to;
        Wallet second = from.getWalletId() < to.getWalletId() ? to : from;

        first.getLock().lock();
        try {
            second.getLock().lock();
            try {
                synchronized (idempotencyLock) {
                    IdempotencyRecord existing = idempotencyStore.get(req.getIdempotencyKey());
                    if (existing != null) return existing.getResult();
                }
                if (from.getBalance().compareTo(req.getAmount()) < 0) {
                    TransferResult failed = TransferResult.failed(req.getIdempotencyKey(), "Insufficient funds");
                    recordIdempotency(req.getIdempotencyKey(), null, failed);
                    return failed;
                }

                String transferId = UUID.randomUUID().toString();
                Instant now = Instant.now();

                from.debit(req.getAmount());
                Transaction debitLeg = new Transaction(UUID.randomUUID().toString(), transferId,
                    from.getWalletId(), EntryType.DEBIT, req.getAmount(), from.getBalance(),
                    TransactionSource.P2P_TRANSFER, now);

                to.credit(req.getAmount());
                Transaction creditLeg = new Transaction(UUID.randomUUID().toString(), transferId,
                    to.getWalletId(), EntryType.CREDIT, req.getAmount(), to.getBalance(),
                    TransactionSource.P2P_TRANSFER, now);

                synchronized (ledger) {
                    ledger.add(debitLeg);
                    ledger.add(creditLeg);
                }

                TransferResult res = TransferResult.success(req.getIdempotencyKey(), transferId,
                    from.getBalance(), to.getBalance());
                recordIdempotency(req.getIdempotencyKey(), transferId, res);
                return res;
            } finally {
                second.getLock().unlock();
            }
        } finally {
            first.getLock().unlock();
        }
    }

    public TransferResult topUp(long walletId, BigDecimal amount, LinkedBankAccount account) {
        if (amount == null || amount.compareTo(BigDecimal.ZERO) <= 0) {
            throw new IllegalArgumentException("Top-up amount must be positive");
        }
        // External I/O happens BEFORE acquiring wallet lock
        GatewayResult gw = bankGateway.pullFunds(account, amount);
        if (!gw.isSuccess()) return TransferResult.failed(null, "Gateway declined: " + gw.reason());

        Wallet wallet = wallets.get(walletId);
        if (wallet == null) throw new NoSuchElementException("Unknown wallet: " + walletId);

        wallet.getLock().lock();
        try {
            wallet.credit(amount);
            String transferId = UUID.randomUUID().toString();
            Transaction leg = new Transaction(UUID.randomUUID().toString(), transferId, walletId,
                EntryType.CREDIT, amount, wallet.getBalance(), TransactionSource.EXTERNAL_TOPUP, Instant.now());
            synchronized (ledger) { ledger.add(leg); }
            return TransferResult.success(null, transferId, null, wallet.getBalance());
        } finally {
            wallet.getLock().unlock();
        }
    }

    public List<Transaction> getTransactionHistory(long walletId) {
        List<Transaction> out = new ArrayList<>();
        synchronized (ledger) {
            for (Transaction t : ledger) {
                if (t.getWalletId() == walletId) out.add(t);
            }
        }
        out.sort(Comparator.comparing(Transaction::getTimestamp));
        return out;
    }

    private void recordIdempotency(String key, String transferId, TransferResult res) {
        synchronized (idempotencyLock) {
            idempotencyStore.put(key, new IdempotencyRecord(
                key, transferId, res.isSuccess() ? RequestStatus.COMPLETED : RequestStatus.FAILED, res, Instant.now()));
        }
    }
}

public class WalletConcurrencyTest {
    public static void main(String[] args) throws InterruptedException {
        Map<Long, Wallet> wallets = new HashMap<>();
        wallets.put(1L, new Wallet(1L, "u1", new BigDecimal("1000.00")));
        wallets.put(2L, new Wallet(2L, "u2", new BigDecimal("1000.00")));
        WalletService svc = new WalletService(wallets, (acc, amt) -> new GatewayResult(true, null));

        // Test 1: 200 bidirectional transfers (1->2 and 2->1) never deadlock & conserve $2000.00
        ExecutorService pool = Executors.newFixedThreadPool(32);
        CountDownLatch latch = new CountDownLatch(200);
        for (int i = 0; i < 200; i++) {
            final int idx = i;
            pool.submit(() -> {
                try {
                    long f = (idx % 2 == 0) ? 1L : 2L;
                    long t = (idx % 2 == 0) ? 2L : 1L;
                    svc.transfer(new TransferRequest("bi-" + idx, f, t, new BigDecimal("1.00")));
                } finally {
                    latch.countDown();
                }
            });
        }
        if (!latch.await(15, TimeUnit.SECONDS)) throw new AssertionError("Deadlock detected!");

        BigDecimal total = wallets.get(1L).getBalance().add(wallets.get(2L).getBalance());
        if (total.compareTo(new BigDecimal("2000.00")) != 0
                || wallets.get(1L).getBalance().compareTo(new BigDecimal("1000.00")) != 0) {
            throw new AssertionError("Conservation/balance drift: total=" + total);
        }

        // Test 2: 50 concurrent retries with same idempotency key -> exactly 1 debit
        CountDownLatch retryLatch = new CountDownLatch(50);
        List<TransferResult> results = Collections.synchronizedList(new ArrayList<>());
        for (int i = 0; i < 50; i++) {
            pool.submit(() -> {
                try {
                    results.add(svc.transfer(new TransferRequest("retry-key", 1L, 2L, new BigDecimal("30.00"))));
                } finally {
                    retryLatch.countDown();
                }
            });
        }
        retryLatch.await(10, TimeUnit.SECONDS);
        pool.shutdown();

        Set<String> txIds = new HashSet<>();
        for (TransferResult r : results) txIds.add(r.getTransferId());
        if (txIds.size() != 1 || wallets.get(1L).getBalance().compareTo(new BigDecimal("970.00")) != 0) {
            throw new AssertionError("Idempotent retry double-debited!");
        }
        System.out.println("PASS: WalletConcurrencyTest");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Opposite-transfer deadlock | Threads hang when `1 -> 2` and `2 -> 1` overlap | Locking `from` before `to` creates circular wait | Acquire locks in ascending `walletId` order (`min`, then `max`) |
| Concurrent retry double-debit | Timeout retry debits sender twice | Single idempotency check before acquiring locks | Re-check `idempotencyStore` inside wallet locks (or DB `UNIQUE(idempotency_key)`) |
| Wallet stall during bank outage | All transfers involving User A hang for 30s | Holding `wallet.lock` during slow `BankGateway` RPC | Call `BankGateway` *before* acquiring `wallet.lock` |
| Silent balance corruption | Balance diverges from sum of transactions | Updating mutable balance without double-entry ledger or DB tx | Wrap `debit`, `credit`, both ledger rows, and dedup insert in one ACID DB tx |
| Lost update on balance | Two credits to one wallet leave only one applied | Read-modify-write on `balance` outside the wallet lock (or no `version` check in SQL) | Mutate under the wallet lock, or `UPDATE ... SET balance = balance + ?` with a `CHECK (balance >= 0)` constraint |
| Retry parameter mismatch | Client sends same `idempotencyKey` with different amount | Reusing UUID across distinct transfers | Store request hash alongside `idempotencyKey` and return `409` on mismatch |

**What breaks first in practice:** **hot-wallet lock contention** (a popular merchant/payout wallet receiving 1,000 credits/s serializing on one `walletId` row lock, solved via sub-account sharding or batched settlement) and **external gateway timeouts** during `topUp` (requiring async webhook reconciliation when the bank charges the user after your HTTP client timed out).

## 6. Interview Angles

**[Easy] Why double-entry ledger rows instead of just updating `from.balance` and `to.balance`, and why cache `Wallet.balance`?**
Double-entry (`DEBIT` + `CREDIT` sharing a `transferId`) provides a full audit trail and enables continuous conservation proofs (`sum(credits) - sum(debits) == 0`), so bugs never hide behind silent overwrites. Caching `balance` on `Wallet` keeps balance reads and overdraft checks `O(1)` inside the same transaction instead of scanning millions of historical ledger rows.
**Cross-questions to expect:** How do you model an external `topUp` in a double-entry system? (Offset against an external clearing/settlement system account or tag `source = EXTERNAL_TOPUP`.)
**Trap:** Updating `Wallet.balance` in one operation and appending ledger rows asynchronously, creating temporary or crash-induced ledger drift.

**[Medium] Explain canonical lock ordering, double-checked idempotency, and why `BankGateway` runs outside the lock.**
Locking `min(fromId, toId)` before `max(fromId, toId)` guarantees a strict total order on locks, eliminating circular wait when `1->2` and `2->1` run simultaneously. Checking `idempotencyStore` once before locking avoids contention on replays, and checking *again* inside the locks prevents two simultaneous retries from racing past the miss check. Calling `bankGateway.pullFunds()` outside the wallet lock prevents 5-second external network I/O from blocking P2P transfers on that wallet.
**Cross-questions to expect:** What is the alternative to lock ordering (`tryLock` with timeout + jittered backoff) and its downside (retry storms under high contention)?
**Trap:** Checking `idempotencyStore` only before acquiring wallet locks.

**[Hard] Multi-currency FX transfers, plus Staff distributed multi-region residency (2PC vs Saga) and continuous reconciliation.**
For multi-currency, keep each `Wallet` in its native currency (or `Map<Currency, BigDecimal>`), fetch a timestamped short-lived FX quote token from `ExchangeRateProvider`, and record both `fromAmount/fromCurrency`, `toAmount/toCurrency`, and `fxRate` across an FX clearing account so per-currency ledgers still sum cleanly. Across regions with strict data residency (Region A cannot store Region B's PII/balances in one DB), avoid distributed 2PC across WAN links (coordinator stalls lock wallets globally during cross-region partitions). Use an **orchestrated Saga with idempotent reservation + outbox**: (1) Region A atomically moves funds into a `PENDING_OUTBOUND` hold (`HOLD` ledger leg) and writes an outbox event, (2) Region B atomically applies `CREDIT` (idempotent on `transferId`), and (3) Region A settles `HOLD -> DEBIT` (or runs compensating `HOLD -> RELEASE` only on terminal decline, never blind-cancelling ambiguous timeouts without status inquiry). Continuously run an out-of-band **reconciliation job** verifying `wallet.balance == sum(credits) - sum(debits)` and `sum(internal_credits) == sum(internal_debits)`: on any discrepancy, **freeze affected settlement/payout paths, page on-call immediately, and replay immutable ledger snapshots** rather than auto-patching balances.
**Cross-questions to expect:** Why must an ambiguous timeout in step 2 query Region B's status before triggering a Saga compensation refund?
**Trap:** Issuing an automatic compensating refund on a network timeout while Region B actually credited the recipient—creating free money out of thin air.

## 7. Takeaways & Connections

- Treat every transfer as an immutable **double-entry pair (`DEBIT` + `CREDIT`)** backed by `BigDecimal` precision inside one atomic boundary.
- Prevent opposite-direction deadlocks with **ascending `walletId` lock ordering**, and prevent duplicate retries with **double-checked idempotency** (or DB `UNIQUE(idempotency_key)`).
- Keep slow external `BankGateway` calls **outside** wallet locks, and verify conservation (`balances == ledger sum`) via continuous reconciliation.
- Related patterns: [Command Pattern](../../03-design-patterns/03-behavioral/command-pattern.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md).
- SOLID & method: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Practice next: [Design Stock Brokerage](39-design-stock-brokerage.md), [Design Order Management](../03-domain-specific/21-design-order-management.md).
- HLD counterpart: [Payment System](../../../05-hld-problems/03-hard/payment-system.md) extends this to multiple services, where the in-process lock becomes a database transaction, idempotency keys and a saga or reconciliation job.
