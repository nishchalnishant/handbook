---
module: "System Design / Low-Level Design"
topic: "Design an ATM System"
subtopic: "State machine lifecycle, Chain of Responsibility cash dispensing, and transactional rollback"
prerequisites: ["../../03-design-patterns/03-behavioral/state-pattern.md", "../../03-design-patterns/03-behavioral/chain-of-responsibility.md"]
difficulty: "medium"
tags: ["06-lld", "lld", "atm", "state-pattern", "chain-of-responsibility", "concurrency"]
status: "unread"
---

# Design an ATM System

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Authenticating : "insert_card"
    Authenticating --> Selecting : "valid PIN"
    Authenticating --> Idle : "3 wrong PINs (card retained)"
    Authenticating --> Idle : "eject_card"
    Selecting --> Dispensing : "withdraw / deposit"
    Dispensing --> Selecting : "complete or rollback"
    Selecting --> Idle : "eject_card"
```

```mermaid
flowchart LR
    Disp["DispensingState"] -->|"debit / credit"| Bank[("BankService")]
    Disp -->|"dispense(amount)"| H100["Handler (100)"]
    H100 --> H50["Handler (50)"]
    H50 --> H20["Handler (20)"]
    H20 --> H10["Handler (10)"]
```

## 1. The Problem & Intuition

The [State pattern](../../03-design-patterns/03-behavioral/state-pattern.md) replaces status-flag branching with one object per phase, and an ATM is the canonical interview use of it because the legal operations change completely between phases. The second half of the problem, dispensing cash, adds a chain of handlers and a money-safety requirement that the pure State examples never face.

**Prompt:** Design an ATM system where a user can insert a card, authenticate with a PIN, check their balance, withdraw cash (dispensed in bills), and deposit funds. The machine must enforce valid operation sequences and coordinate safely with a bank backend.

### Clarifying Questions & Scope

- **Bank integration:** *"Does the ATM talk to a real bank network?"* Simulate it with a `BankService` class; cover network/mid-dispense failures in deep dive.
- **Denominations:** *"Which bills does the ATM hold?"* 100, 50, 20, and 10 USD bills, each with finite physical stock.
- **PIN retries:** *"How many wrong PIN attempts are allowed?"* Up to 3 attempts, after which the ATM retains the card and resets.
- **Multi-transaction sessions:** *"Can a user withdraw and then check balance in one session?"* Yes; after each completed transaction, the ATM returns to transaction selection until the user ejects the card.
- **Daily limits & cash exhaustion:** Discuss daily withdrawal caps and mid-dispense failures as extensions / failure modes.

**In scope:** Card insertion, 3-attempt PIN authentication, balance inquiry, deposit, withdrawal with exact denomination breakdown, card ejection, and state enforcement. **Out of scope:** Physical card-reader drivers, real ISO-8583 bank networking, multi-currency conversion.

### The Core Naive Bug

Putting a `String status` field on `ATM` and branching inside every method (`if status == "IDLE" ... elif status == "AUTHENTICATING" ...`) duplicates state checks across 6 methods, violates Open/Closed whenever a new state (like `OutOfCashState`) is added, and often leads to two fatal financial bugs: using floating-point numbers for money, and debiting the bank *before* verifying the cash dispenser can make exact change (or failing to credit back if dispensing throws).

## 2. First-Principles Mechanics

### Core Entities & Ownership

| Entity | Responsibility | Owns / Collaborates With |
|---|---|---|
| `ATM` | Context for the State pattern; exposes user actions and holds session state | `ATMState`, `BankService`, `CashDispenser`, `current_card`, `pin_attempts` |
| `ATMState` | Abstract state contract defining `insert_card`, `enter_pin`, `withdraw`, `deposit`, `check_balance`, `eject_card` | Subclassed by `IdleState`, `AuthenticatingState`, `SelectingState`, `DispensingState` |
| `Card` | Immutable card token carrying `card_number` and `account_id` | Read by `ATM` and `BankService` |
| `Account` | Stores `account_id`, `balance_cents` (integer minor units), `pin_hash`, `daily_limit_cents` | Managed exclusively by `BankService` |
| `BankService` | Validates PINs, enforces daily limits, performs synchronized `debit`/`credit` | Owns `accounts: Dict[str, Account]` and per-account locks |
| `CashDispenser` / `DenominationHandler` | Validates exact change and dispenses bills via a Chain of Responsibility (`100 -> 50 -> 20 -> 10`) | Owns bill counts `{denom: count}` |

### Patterns Justified vs. Rejected

- **State Pattern (`ATMState`):** Justified because valid actions (`withdraw`, `enter_pin`, `eject_card`) depend completely on the current machine phase, and each state decides the next transition cleanly without `if/elif` trees.
- **Chain of Responsibility (`DenominationHandler`):** Justified for cash dispensing because each denomination handler (`100` $\rightarrow$ `50` $\rightarrow$ `20` $\rightarrow$ `10`) greedily takes as many bills as its stock and remainder allow and forwards the remaining amount down the chain, with atomic pre-check before mutating stock.
- **Facade (`BankService`, `CashDispenser`):** Justified to hide hardware/network complexity behind simple domain calls.
- **Template Method (Partial / Rejected for main dispatch):** Could structure a fixed `authenticate -> execute -> receipt` flow, but State is required to guard *which* operations are legal at any moment.
- **Singleton (Rejected for `ATM`):** A bank operates 20,000 ATMs, so `ATM` must be instantiable; inject `BankService` and `CashDispenser` into each `ATM`.

## 3. Worked Numerical / Trace Example

Initial state: Account `"ACC-1"` has `balance_cents = 50000` (500.00 USD), PIN `"1234"`. Dispenser holds `{100: 10, 50: 20, 20: 50, 10: 100}` (total 3,500 USD).

| Step | Action | Current State | Chain / Bank Operation | State After | Key Invariant |
|---|---|---|---|---|---|
| 1 | `insert_card(card)` | `IdleState` | Sets `current_card`, `pin_attempts=0` | `AuthenticatingState` | Card bound to session |
| 2 | `enter_pin("9999")` | `AuthenticatingState` | `validate_pin` $\rightarrow$ `False`; `pin_attempts=1` | `AuthenticatingState` | 2 attempts left |
| 3 | `enter_pin("1234")` | `AuthenticatingState` | `validate_pin` $\rightarrow$ `True` | `SelectingState` | Authenticated |
| 4 | `withdraw(150)` | `SelectingState` | Delegates to `DispensingState`: `can_dispense(150)` passes; `debit(15000)` $\rightarrow$ balance `35000`; Chain `100` takes `1` (rem `50`) $\rightarrow$ `50` takes `1` (rem `0`) | `SelectingState` | Bills `{100: 1, 50: 1}`, balance `35000` cents |
| 5 | `withdraw(35)` | `SelectingState` | Smallest bill is `10`: `can_dispense(35)` returns `False` **before** calling `BankService.debit` | `SelectingState` | Balance untouched (`35000` cents) |
| 6 | `eject_card()` | `SelectingState` | Clears `current_card` and `pin_attempts` | `IdleState` | Session wiped cleanly |

## 4. Minimal Code / Config / Execution Pattern

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
import hashlib
import threading
from typing import Dict, Optional


class Card:
    def __init__(self, card_number: str, account_id: str) -> None:
        self.card_number = card_number
        self.account_id = account_id


class Account:
    def __init__(
        self,
        account_id: str,
        balance_cents: int,
        pin: str,
        daily_limit_cents: int = 100_000,
    ) -> None:
        self.account_id = account_id
        self.balance_cents = balance_cents
        self.pin_hash = hashlib.sha256(pin.encode("utf-8")).hexdigest()
        self.daily_limit_cents = daily_limit_cents
        self.withdrawn_today_cents = 0
        self.last_reset = date.today()
        self.lock = threading.Lock()


class BankService:
    def __init__(self) -> None:
        self._accounts: Dict[str, Account] = {}

    def add_account(self, account: Account) -> None:
        self._accounts[account.account_id] = account

    def validate_pin(self, card: Card, pin: str) -> bool:
        acc = self._accounts.get(card.account_id)
        if acc is None:
            return False
        candidate = hashlib.sha256(pin.encode("utf-8")).hexdigest()
        return acc.pin_hash == candidate

    def get_balance_cents(self, account_id: str) -> int:
        acc = self._accounts[account_id]
        with acc.lock:
            return acc.balance_cents

    def debit(self, account_id: str, amount_cents: int) -> bool:
        if amount_cents <= 0:
            return False
        acc = self._accounts[account_id]
        with acc.lock:
            today = date.today()
            if acc.last_reset < today:
                acc.withdrawn_today_cents = 0
                acc.last_reset = today
            if acc.withdrawn_today_cents + amount_cents > acc.daily_limit_cents:
                return False
            if acc.balance_cents < amount_cents:
                return False
            acc.balance_cents -= amount_cents
            acc.withdrawn_today_cents += amount_cents
            return True

    def credit(self, account_id: str, amount_cents: int, is_rollback: bool = False) -> None:
        if amount_cents <= 0:
            return
        acc = self._accounts[account_id]
        with acc.lock:
            acc.balance_cents += amount_cents
            if is_rollback:
                acc.withdrawn_today_cents = max(0, acc.withdrawn_today_cents - amount_cents)


class DenominationHandler:
    """Chain of Responsibility handler for one bill denomination (in USD dollars)."""

    def __init__(self, denom: int, count: int, next_handler: Optional[DenominationHandler] = None) -> None:
        self.denom = denom
        self.count = count
        self.next_handler = next_handler

    def plan(self, remaining: int, planned: Dict[int, int]) -> bool:
        if remaining == 0:
            return True
        take = min(remaining // self.denom, self.count)
        if take > 0:
            planned[self.denom] = take
            remaining -= take * self.denom
        if remaining == 0:
            return True
        if self.next_handler is None:
            return False
        return self.next_handler.plan(remaining, planned)

    def commit(self, planned: Dict[int, int]) -> None:
        used = planned.get(self.denom, 0)
        if used > self.count:
            raise RuntimeError(f"Insufficient ${self.denom} bills during hardware dispense")
        self.count -= used
        if self.next_handler is not None:
            self.next_handler.commit(planned)


class CashDispenser:
    def __init__(self, initial_stock: Dict[int, int]) -> None:
        self._lock = threading.Lock()
        self._handlers: Dict[int, DenominationHandler] = {}
        head: Optional[DenominationHandler] = None
        for denom in sorted(initial_stock.keys()):  # build chain largest -> smallest
            handler = DenominationHandler(denom, initial_stock[denom], head)
            self._handlers[denom] = handler
            head = handler
        self._head = head

    def can_dispense(self, amount_dollars: int) -> bool:
        if amount_dollars <= 0 or self._head is None:
            return False
        with self._lock:
            return self._head.plan(amount_dollars, {})

    def dispense(self, amount_dollars: int) -> Dict[int, int]:
        if amount_dollars <= 0 or self._head is None:
            raise ValueError("Amount must be positive")
        with self._lock:
            planned: Dict[int, int] = {}
            if not self._head.plan(amount_dollars, planned):
                raise ValueError(f"Cannot dispense exact amount: {amount_dollars}")
            self._head.commit(planned)
            return planned

    def total_cash_dollars(self) -> int:
        with self._lock:
            return sum(d * h.count for d, h in self._handlers.items())


class ATMState(ABC):
    def insert_card(self, atm: ATM, card: Card) -> None:
        raise RuntimeError("Cannot insert card in current state")

    def enter_pin(self, atm: ATM, pin: str) -> None:
        raise RuntimeError("Cannot enter PIN in current state")

    def check_balance(self, atm: ATM) -> int:
        raise RuntimeError("Cannot check balance in current state")

    def withdraw(self, atm: ATM, amount_dollars: int) -> Dict[int, int]:
        raise RuntimeError("Cannot withdraw in current state")

    def deposit(self, atm: ATM, amount_dollars: int) -> None:
        raise RuntimeError("Cannot deposit in current state")

    def eject_card(self, atm: ATM) -> None:
        raise RuntimeError("Cannot eject card in current state")


class IdleState(ATMState):
    def insert_card(self, atm: ATM, card: Card) -> None:
        atm.current_card = card
        atm.pin_attempts = 0
        atm.state = AuthenticatingState()


class AuthenticatingState(ATMState):
    MAX_ATTEMPTS = 3

    def enter_pin(self, atm: ATM, pin: str) -> None:
        assert atm.current_card is not None
        if atm.bank.validate_pin(atm.current_card, pin):
            atm.state = SelectingState()
            return
        atm.pin_attempts += 1
        if atm.pin_attempts >= self.MAX_ATTEMPTS:
            atm.current_card = None  # Retain card
            atm.state = IdleState()
            raise PermissionError("Too many wrong PIN attempts; card retained")
        raise PermissionError("Incorrect PIN")

    def eject_card(self, atm: ATM) -> None:
        atm.current_card = None
        atm.state = IdleState()


class SelectingState(ATMState):
    def check_balance(self, atm: ATM) -> int:
        assert atm.current_card is not None
        return atm.bank.get_balance_cents(atm.current_card.account_id)

    def withdraw(self, atm: ATM, amount_dollars: int) -> Dict[int, int]:
        atm.state = DispensingState()
        return atm.state.withdraw(atm, amount_dollars)

    def deposit(self, atm: ATM, amount_dollars: int) -> None:
        atm.state = DispensingState()
        atm.state.deposit(atm, amount_dollars)

    def eject_card(self, atm: ATM) -> None:
        atm.current_card = None
        atm.state = IdleState()


class DispensingState(ATMState):
    def withdraw(self, atm: ATM, amount_dollars: int) -> Dict[int, int]:
        assert atm.current_card is not None
        account_id = atm.current_card.account_id
        amount_cents = amount_dollars * 100
        try:
            if not atm.dispenser.can_dispense(amount_dollars):
                raise ValueError("ATM cannot dispense requested amount")
            if not atm.bank.debit(account_id, amount_cents):
                raise ValueError("Insufficient funds or daily limit exceeded")
            try:
                return atm.dispenser.dispense(amount_dollars)
            except Exception:
                atm.bank.credit(account_id, amount_cents, is_rollback=True)
                raise
        finally:
            atm.state = SelectingState()

    def deposit(self, atm: ATM, amount_dollars: int) -> None:
        assert atm.current_card is not None
        if amount_dollars <= 0:
            atm.state = SelectingState()
            raise ValueError("Deposit must be positive")
        atm.bank.credit(atm.current_card.account_id, amount_dollars * 100)
        atm.state = SelectingState()


class ATM:
    def __init__(self, bank: BankService, dispenser: CashDispenser) -> None:
        self.bank = bank
        self.dispenser = dispenser
        self.current_card: Optional[Card] = None
        self.pin_attempts = 0
        self.state: ATMState = IdleState()

    def insert_card(self, card: Card) -> None:
        self.state.insert_card(self, card)

    def enter_pin(self, pin: str) -> None:
        self.state.enter_pin(self, pin)

    def check_balance_cents(self) -> int:
        return self.state.check_balance(self)

    def withdraw(self, amount_dollars: int) -> Dict[int, int]:
        return self.state.withdraw(self, amount_dollars)

    def deposit(self, amount_dollars: int) -> None:
        self.state.deposit(self, amount_dollars)

    def eject_card(self) -> None:
        self.state.eject_card(self)


if __name__ == "__main__":
    bank = BankService()
    bank.add_account(Account("ACC-1", balance_cents=50_000, pin="1234", daily_limit_cents=40_000))
    dispenser = CashDispenser({100: 10, 50: 20, 20: 50, 10: 100})
    atm = ATM(bank, dispenser)
    card = Card("4111-XXXX-1111", "ACC-1")

    atm.insert_card(card)
    try:
        atm.enter_pin("9999")
    except PermissionError:
        pass
    atm.enter_pin("1234")

    bills = atm.withdraw(150)
    assert bills == {100: 1, 50: 1}
    assert atm.check_balance_cents() == 35_000

    # Non-dispensable amount must leave bank balance untouched
    try:
        atm.withdraw(35)
        assert False, "Expected ValueError"
    except ValueError:
        assert atm.check_balance_cents() == 35_000

    atm.eject_card()
    assert isinstance(atm.state, IdleState)
    print("ATM smoke test passed:", bills)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| TOCTOU race across two ATMs | Account goes negative (`600 - 500 - 500 = -400`) | Reading `balance` then updating in separate queries | Use DB `SELECT ... FOR UPDATE` or optimistic CAS (`WHERE balance >= ? AND version = ?`) |
| Debit succeeds, dispenser fails | Customer debited but no cash ejected | Hardware jam or stock depleted mid-dispense without rollback | Dry-run `can_dispense()` first, wrap `dispense()` in try/rollback (`credit(..., is_rollback=True)`), and log Saga states (`PENDING -> DEBITED -> COMPLETE`) |
| Floating-point balance drift | Account balance shows `349.999999` | Using `float`/`double` for currency | Store balances and limits strictly as integer minor units (`balance_cents`) or `Decimal` |
| Non-canonical denomination trap | Greedy fails to dispense `60` from `{40, 30, 10}` when `10` is out (`30+30` works, greedy picks `40` and fails) | Greedy only optimal for canonical coin systems | Fall back to bounded DP coin-change solver when bill ratios are non-canonical |
| Plaintext PIN storage | Database dump leaks all customer PINs | Storing raw `"1234"` on `Account` | Store salted cryptographic hash (`PBKDF2`/`Argon2`) and rate-limit per card |

**What breaks first in practice:** Network partitions *after* the bank debits the account and *before* the ATM confirms cash ejection. In production, the ATM writes a local durable write-ahead log (`PENDING` $\rightarrow$ `DEBITED` $\rightarrow$ `COMPLETE`), replays unconfirmed transactions on reconnect, and ties every dispense sensor event to a 24-hour bank settlement reconciliation job.

## 6. Interview Angles

**[Easy] Why use the State pattern instead of `if/elif` status checks inside `ATM`?**
Every method on `ATM` (`insert_card`, `enter_pin`, `withdraw`, `eject_card`) behaves differently per phase. Putting `if status == ...` inside each method spreads state transitions everywhere and violates Open/Closed. With `ATMState` (and default error methods on the base class), each concrete state handles only its legal transitions.
**Cross-questions to expect:** How do states avoid duplicating invalid-action errors? (Default implementations on the `ATMState` base class.) Could `Template Method` replace `State`? (No—Template Method fixes one multi-step algorithm, whereas `State` governs which operations are valid at all.)
**Trap:** Storing mutable per-session data inside concrete `ATMState` objects if they are shared as singletons; keep session data (`current_card`, `pin_attempts`) on the `ATM` context.

**[Medium] How does the `CashDispenser` Chain of Responsibility handle exact change and rollbacks?**
Handlers link largest to smallest (`100 -> 50 -> 20 -> 10`). Instead of mutating bill counts on the way down (which would require manual undo if the `10` handler runs short), separate `plan()` (read-only dry run across the chain) from `commit()` (subtracting planned bills under a lock), and wrap `dispense()` in a compensating `bank.credit(..., is_rollback=True)` if hardware fails.
**Cross-questions to expect:** When does greedy bill selection fail? (Non-canonical denominations like `{1, 3, 4}` for `6`, where DP gives `3+3` vs greedy `4+1+1`.)
**Trap:** Mutating `handler.count` inside the greedy pass before knowing `remaining == 0` at the end of the chain.

**[Hard] Two ATMs hit the same account simultaneously, or the network dies right after debit before dispense. How do you guarantee zero lost money across 20,000 ATMs?**
Use database-level atomic updates (`UPDATE accounts SET balance_cents = balance_cents - :amt, version = version + 1 WHERE id = :id AND version = :v AND balance_cents >= :amt`) plus an idempotent transaction key (`atm_id + seq_no`) so retries never double-debit. For crash recovery, persist a Saga state machine (`PENDING -> DEBITED -> DISPENSING -> COMPLETE / ROLLED_BACK`) locally on the ATM; if cash hardware jams or times out, emit a compensating reversal, and run an end-of-day reconciliation batch comparing dispenser cassette counters against bank ledger settlements to flag discrepancies for automated refund or dispute escalation.
**Cross-questions to expect:** How do you prevent a malicious replay of the `eject` or `withdraw` command? How do daily withdrawal limits reset across timezones?
**Trap:** Relying on in-memory Python/Java locks inside `BankService` when multiple bank API servers serve 20,000 ATMs.

## 7. Takeaways & Connections

- **State + Chain of Responsibility:** `ATMState` isolates lifecycle transitions; `DenominationHandler` chains bills largest-to-smallest with two-phase `plan()` + `commit()`.
- **Financial invariants:** Store balances in integer minor units (`cents`), validate `can_dispense()` before `debit()`, and always roll back `debit()` if hardware dispensing fails.
- **Distributed reality:** Multi-ATM concurrency requires DB-level CAS or `SELECT FOR UPDATE`, idempotent transaction IDs, and Saga/WAL reconciliation.
- Patterns & principles: [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Chain of Responsibility](../../03-design-patterns/03-behavioral/chain-of-responsibility.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md).
- Extension follow-ups to be ready for: an `OutOfCashState` (a new State class, no edits to existing ones), receipts via Template Method, and a per-card PIN lockout that survives across ATMs.
- Companion lessons & problems: [API Design for LLD](../../05-architecture-and-data/02-api-design-for-lld.md), [Database Schema Design](../../05-architecture-and-data/03-database-schema-design.md), [Design Vending Machine](../01-core-problems/04-design-vending-machine.md), [Design Logger Library](../03-domain-specific/19-design-logger-library.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
