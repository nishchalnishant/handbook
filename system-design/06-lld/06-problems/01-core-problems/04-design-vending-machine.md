---
module: "System Design / Low-Level Design"
topic: "Design a Vending Machine"
subtopic: "Polymorphic State pattern, non-mutating bounded-DP CoinChanger, PaymentMethod Strategy, integer-cent accounting, and RLock transaction serialization"
prerequisites: ["../../03-design-patterns/03-behavioral/state-pattern.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "intermediate"
tags: ["06-lld", "lld", "vending-machine", "state-pattern", "strategy", "concurrency", "coin-changer"]
status: "unread"
---

# Design a Vending Machine

```mermaid
classDiagram
    class VendingMachine {
        -inventory: Inventory
        -coin_changer: CoinChanger
        -state: VendingMachineState
        -selected_item: Item
        -inserted_cents: int
        -revenue_cents: int
        +select_item(code) Item
        +insert_coin(denom_cents) int
        +complete_purchase() tuple
        +cancel() dict
    }
    class VendingMachineState {
        <<interface>>
        +select_item(code) Item
        +insert_coin(denom_cents) int
        +complete_purchase() tuple
        +cancel() dict
    }
    class Inventory {
        -items: dict
        -quantities: dict
        +is_available(code) bool
        +decrement(code) None
        +restock(code, qty) None
    }
    class Item {
        -code: str
        -name: str
        -price_cents: int
    }
    class CoinChanger {
        -available_coins: dict
        +can_make_change(amount_cents) bool
        +make_change(amount_cents) dict
    }
    class PaymentMethod {
        <<interface>>
        +authorize(amount_cents) bool
    }
    VendingMachine *-- Inventory
    VendingMachine *-- CoinChanger
    VendingMachine --> VendingMachineState
    VendingMachine --> PaymentMethod
    Inventory o-- Item
    VendingMachineState <|.. IdleState
    VendingMachineState <|.. ItemSelectedState
    VendingMachineState <|.. PaymentState
    VendingMachineState <|.. DispensingState
    PaymentMethod <|.. CoinPayment
    PaymentMethod <|.. CardPayment
```

## 1. The Problem & Intuition

The State pattern lesson models an object whose legal operations change with its mode, and a vending machine is the textbook case, with the extra twist that money and stock must never be left half-mutated.

Asked at Amazon, Google, and Microsoft. Design a vending machine controller that accepts item selection and payments, validates stock and exact-change availability, dispenses products with change, handles cancellations, and serializes concurrent physical interactions safely.

**Clarifying Q&A and scope:**

- *Payment types?* Coins in cents (`100, 50, 25, 10, 5, 1`) first, with a pluggable `PaymentMethod` strategy for credit/NFC cards.
- *Insufficient change?* If the drawer cannot return exact change, abort the purchase, refund the exact inserted coins, and keep inventory untouched.
- *Quantity & restocking?* One item per transaction; admin restocking/revenue collection is allowed only when idle.

**Why naive designs break.** Scattering `if state == "IDLE": ... elif state == "PAYMENT": ...` across every method creates brittle branching that breaks Open/Closed whenever a `MaintenanceState` is added. Using floating-point dollars (`0.10 + 0.20 != 0.30`) introduces penny rounding bugs during change calculation. Deducting coins from `CoinChanger` *before* checking whether exact change exists corrupts drawer counts on failure. And lacking a transaction lock lets Thread B's purchase steal Thread A's inserted coins.

## 2. First-Principles Mechanics

### Core entities and state lifecycle

| Entity | Classification | Responsibility |
|---|---|---|
| `VendingMachine` | Context | Holds `Inventory`, `CoinChanger`, `selected_item`, `inserted_coins`, `revenue_cents`, `RLock`, and active `state` |
| `VendingMachineState` | State Interface | Declares `select_item`, `insert_coin`, `complete_purchase`, `cancel`, `dispense` |
| `IdleState` | Concrete State | Accepts valid in-stock `select_item()`; rejects coin/dispense operations |
| `ItemSelectedState` | Concrete State | Accepts first `insert_coin()` (transitions to `PaymentState`) or `cancel()` |
| `PaymentState` | Concrete State | Accumulates coins, triggers purchase on sufficient funds, refunds exact coins on `cancel()` |
| `DispensingState` | Concrete State | Decrements stock, commits coins to drawer, returns change, resets to `IdleState` |
| `Inventory` & `Item` | Store & Value | Maps `code -> Item(code, name, price_cents)` and stock counts |
| `CoinChanger` | Domain Service | Plans exact change with a bounded memoized search (`can_make_change`) without mutating state before committing `make_change` |
| `PaymentMethod` | Strategy Interface | Abstracts cash/coin pooling vs card gateway authorization (`CoinPayment`, `CardPayment`) |

### GoF patterns applied and rejected

- **State (`VendingMachineState`):** Eliminates cross-method `if/elif` trees; each state class encapsulates only its valid transitions and can be unit-tested in isolation.
- **Strategy (`PaymentMethod`):** Separates *how funds are settled* (`CoinPayment` vs `CardPayment`) from the machine's inventory/dispense lifecycle.
- **Thread safety (`threading.RLock`):** A physical vending machine handles one user session at a time, and states call transitions re-entrantly (`insert_coin` -> `complete_purchase` -> `dispense`), making `RLock` the exact lock primitive to serialize sessions without self-deadlock.
- **Rejected (`Singleton`):** A fleet operator manages 10,000 machines; forcing a global Singleton prevents running multiple `VendingMachine` instances in one process or test suite.

### Exact-change safety invariant

Track `inserted_coins: dict[int, int]` separately from the permanent `CoinChanger` drawer until `DispensingState` commits! If `can_make_change(change_cents)` fails—simulated on a temporary combined copy of `drawer + inserted_coins`—refund `inserted_coins` verbatim without ever mutating drawer state.

## 3. Worked Numerical / Trace Example

Machine starts in `IdleState` with `"COLA"` (`150` cents, qty `5`) and drawer `{25: 2, 10: 5}` (`$1.00` in change):

| Step | State Before | Action | Validation / Math | State After |
|---|---|---|---|---|
| 1 | `IdleState` | `select_item("COLA")` | Exists, `qty=5 > 0` -> `selected_item=COLA` | `ItemSelectedState` |
| 2 | `ItemSelectedState` | `insert_coin(100)` | `inserted_coins={100: 1}`, `inserted=100 < 150` | `PaymentState` |
| 3 | `PaymentState` | `insert_coin(100)` | `inserted=200 >= 150` -> `change = 200 - 150 = 50` cents. Dry-run `can_make_change(50)` with `{25:2}` -> `True` | `DispensingState` |
| 4 | `DispensingState` | `dispense()` | `qty: 5 -> 4`; drawer merges `{100:2}`; `make_change(50)` -> returns `{25: 2}`; `revenue += 150`; clears session | `IdleState` |

If the drawer held `{100: 5}` only (zero quarters/dimes), step 3's dry-run `can_make_change(50)` returns `False`, refunds `{100: 2}`, resets to `IdleState`, keeps `qty = 5`, and raises `InsufficientChangeError`.

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import threading
from typing import Optional


class VendingError(RuntimeError):
    pass


class InvalidOperationError(VendingError):
    pass


class OutOfStockError(VendingError):
    pass


class InsufficientChangeError(VendingError):
    pass


@dataclass(frozen=True)
class Item:
    code: str
    name: str
    price_cents: int


class Inventory:
    def __init__(self) -> None:
        self._items: dict[str, Item] = {}
        self._quantities: dict[str, int] = {}

    def add_item(self, item: Item, qty: int) -> None:
        if qty < 0:
            raise ValueError("Quantity cannot be negative")
        self._items[item.code] = item
        self._quantities[item.code] = qty

    def get_item(self, code: str) -> Item:
        if code not in self._items:
            raise VendingError(f"Unknown item code: {code}")
        return self._items[code]

    def is_available(self, code: str) -> bool:
        return self._quantities.get(code, 0) > 0

    def decrement(self, code: str) -> None:
        if not self.is_available(code):
            raise OutOfStockError(f"Out of stock: {code}")
        self._quantities[code] -= 1

    def restock(self, code: str, qty: int) -> None:
        if code not in self._items or qty < 0:
            raise ValueError("Invalid restock parameters")
        self._quantities[code] += qty

    def quantity(self, code: str) -> int:
        return self._quantities.get(code, 0)


class CoinChanger:
    DENOMS = (100, 50, 25, 10, 5, 1)

    def __init__(self, initial_coins: Optional[dict[int, int]] = None) -> None:
        self.available: dict[int, int] = {d: 0 for d in self.DENOMS}
        if initial_coins:
            self.add_coins(initial_coins)

    def add_coins(self, coins: dict[int, int]) -> None:
        for denom, cnt in coins.items():
            if denom not in self.available or cnt < 0:
                raise ValueError(f"Unsupported coin or negative count: {denom}")
            self.available[denom] += cnt

    def _plan(self, pool: dict[int, int], amount: int) -> Optional[dict[int, int]]:
        """Bounded coin change: exact coins from pool summing to amount, or None."""
        denoms = self.DENOMS
        memo: dict[tuple[int, int], Optional[dict[int, int]]] = {}

        def go(i: int, rem: int) -> Optional[dict[int, int]]:
            if rem == 0:
                return {}
            if i == len(denoms):
                return None
            key = (i, rem)
            if key in memo:
                return memo[key]
            d = denoms[i]
            res: Optional[dict[int, int]] = None
            for take in range(min(rem // d, pool.get(d, 0)), -1, -1):
                sub = go(i + 1, rem - take * d)
                if sub is not None:
                    res = dict(sub)
                    if take:
                        res[d] = take
                    break
            memo[key] = res
            return res

        return go(0, amount)

    def can_make_change(
        self, amount_cents: int, pending_coins: Optional[dict[int, int]] = None
    ) -> bool:
        pool = dict(self.available)
        for d, c in (pending_coins or {}).items():
            pool[d] = pool.get(d, 0) + c
        return self._plan(pool, amount_cents) is not None

    def make_change(self, amount_cents: int) -> dict[int, int]:
        if amount_cents == 0:
            return {}
        plan = self._plan(self.available, amount_cents)
        if plan is None:
            raise InsufficientChangeError(f"Cannot make change for {amount_cents} cents")
        for d, n in plan.items():
            self.available[d] -= n
        return plan


class PaymentMethod(ABC):
    @abstractmethod
    def authorize(self, amount_cents: int) -> bool:
        raise NotImplementedError


class CoinPayment(PaymentMethod):
    def authorize(self, amount_cents: int) -> bool:
        return amount_cents >= 0


class CardPayment(PaymentMethod):
    def authorize(self, amount_cents: int) -> bool:
        return amount_cents > 0


class VendingMachineState(ABC):
    def __init__(self, machine: VendingMachine) -> None:
        self.machine = machine

    def select_item(self, code: str) -> Item:
        raise InvalidOperationError(f"Cannot select item in {type(self).__name__}")

    def insert_coin(self, denom_cents: int) -> int:
        raise InvalidOperationError(f"Cannot insert coin in {type(self).__name__}")

    def complete_purchase(self) -> tuple[Item, dict[int, int]]:
        raise InvalidOperationError(f"Cannot complete purchase in {type(self).__name__}")

    def cancel(self) -> dict[int, int]:
        raise InvalidOperationError(f"Cannot cancel in {type(self).__name__}")

    def dispense(self) -> tuple[Item, dict[int, int]]:
        raise InvalidOperationError(f"Cannot dispense in {type(self).__name__}")


class IdleState(VendingMachineState):
    def select_item(self, code: str) -> Item:
        item = self.machine.inventory.get_item(code)
        if not self.machine.inventory.is_available(code):
            raise OutOfStockError(f"{item.name} is out of stock")
        self.machine.selected_item = item
        self.machine.set_state(ItemSelectedState(self.machine))
        return item

    def cancel(self) -> dict[int, int]:
        return {}


class ItemSelectedState(VendingMachineState):
    def insert_coin(self, denom_cents: int) -> int:
        self.machine.set_state(PaymentState(self.machine))
        return self.machine.state.insert_coin(denom_cents)

    def cancel(self) -> dict[int, int]:
        self.machine.reset_session()
        return {}


class PaymentState(VendingMachineState):
    def insert_coin(self, denom_cents: int) -> int:
        if denom_cents not in CoinChanger.DENOMS:
            raise ValueError(f"Unsupported coin denomination: {denom_cents}")
        self.machine.inserted_coins[denom_cents] = (
            self.machine.inserted_coins.get(denom_cents, 0) + 1
        )
        self.machine.inserted_cents += denom_cents
        return self.machine.inserted_cents

    def complete_purchase(self) -> tuple[Item, dict[int, int]]:
        item = self.machine.selected_item
        assert item is not None
        if self.machine.inserted_cents < item.price_cents:
            raise VendingError(
                f"Insufficient funds: need {item.price_cents}, have {self.machine.inserted_cents}"
            )
        change_cents = self.machine.inserted_cents - item.price_cents
        if change_cents > 0 and not self.machine.coin_changer.can_make_change(
            change_cents, self.machine.inserted_coins
        ):
            self.machine.reset_session()
            raise InsufficientChangeError("Cannot make exact change; coins returned")
        self.machine.set_state(DispensingState(self.machine))
        return self.machine.state.dispense()

    def cancel(self) -> dict[int, int]:
        refund = dict(self.machine.inserted_coins)
        self.machine.reset_session()
        return refund


class DispensingState(VendingMachineState):
    def dispense(self) -> tuple[Item, dict[int, int]]:
        item = self.machine.selected_item
        assert item is not None
        change_cents = self.machine.inserted_cents - item.price_cents
        self.machine.inventory.decrement(item.code)
        self.machine.coin_changer.add_coins(self.machine.inserted_coins)
        change = self.machine.coin_changer.make_change(change_cents)
        self.machine.revenue_cents += item.price_cents
        self.machine.reset_session()
        return item, change


class VendingMachine:
    def __init__(
        self,
        inventory: Optional[Inventory] = None,
        coin_changer: Optional[CoinChanger] = None,
    ) -> None:
        self.inventory = inventory or Inventory()
        self.coin_changer = coin_changer or CoinChanger()
        self.state: VendingMachineState = IdleState(self)
        self.selected_item: Optional[Item] = None
        self.inserted_cents: int = 0
        self.inserted_coins: dict[int, int] = {}
        self.revenue_cents: int = 0
        self._lock = threading.RLock()

    def set_state(self, new_state: VendingMachineState) -> None:
        self.state = new_state

    def reset_session(self) -> None:
        self.selected_item = None
        self.inserted_cents = 0
        self.inserted_coins = {}
        self.state = IdleState(self)

    def select_item(self, code: str) -> Item:
        with self._lock:
            return self.state.select_item(code)

    def insert_coin(self, denom_cents: int) -> int:
        with self._lock:
            return self.state.insert_coin(denom_cents)

    def complete_purchase(self) -> tuple[Item, dict[int, int]]:
        with self._lock:
            return self.state.complete_purchase()

    def cancel(self) -> dict[int, int]:
        with self._lock:
            return self.state.cancel()


class AdminPanel:
    def __init__(self, machine: VendingMachine) -> None:
        self.machine = machine

    def restock(self, code: str, qty: int) -> None:
        with self.machine._lock:
            if not isinstance(self.machine.state, IdleState):
                raise InvalidOperationError("Cannot restock mid-transaction")
            self.machine.inventory.restock(code, qty)


if __name__ == "__main__":
    inv = Inventory()
    inv.add_item(Item("A1", "Cola", 150), 10)
    changer = CoinChanger({25: 10, 10: 10})
    vm = VendingMachine(inv, changer)

    # 1. Exact flow trace
    vm.select_item("A1")
    vm.insert_coin(100)
    vm.insert_coin(100)
    dispensed, change = vm.complete_purchase()
    assert dispensed.code == "A1" and change == {25: 2}
    assert vm.inventory.quantity("A1") == 9 and vm.revenue_cents == 150

    # 2. Insufficient change rollback leaves inventory untouched
    poor_vm = VendingMachine(Inventory(), CoinChanger({100: 1}))
    poor_vm.inventory.add_item(Item("B1", "Tea", 150), 2)
    poor_vm.select_item("B1")
    poor_vm.insert_coin(100)
    poor_vm.insert_coin(100)
    try:
        poor_vm.complete_purchase()
        raise AssertionError("Expected InsufficientChangeError")
    except InsufficientChangeError:
        assert poor_vm.inventory.quantity("B1") == 2
        assert isinstance(poor_vm.state, IdleState)

    # 3. Concurrency safety: 100 threads compete for 9 remaining Colas
    successes: list[int] = []
    ok_lock = threading.Lock()

    def buy_one() -> None:
        with vm._lock:  # serialized full user session
            try:
                vm.select_item("A1")
                vm.insert_coin(100)
                vm.insert_coin(50)
                vm.complete_purchase()
                with ok_lock:
                    successes.append(1)
            except VendingError:
                vm.cancel()

    threads = [threading.Thread(target=buy_one) for _ in range(100)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    assert len(successes) == 9 and vm.inventory.quantity("A1") == 0
    assert vm.revenue_cents == 10 * 150
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Drawer corrupted on failed change | Customer loses coins or drawer counts drift negative | Added inserted coins or deducted change before verifying exact change | Simulate `can_make_change()` on a temporary copy before mutating drawer |
| Floating-point penny bug | `$1.50 - $1.40 != $0.10` fails change check | Representing prices and coins as `float` dollars | Store all prices, coins, and revenue strictly as integer cents |
| Greedy change fails on a limited drawer | Machine refuses a sale although exact change exists (30c due, drawer holds one quarter and three dimes: greedy takes the quarter, strands 5c, but 10+10+10 works) | Greedy assumes unlimited coins of each denomination | Bounded memoized search over (denomination index, remainder), at most 6 x amount states, as in `CoinChanger._plan` |
| Interleaved concurrent sessions | Thread B buys an item using Thread A's coins | Locking individual methods without session serialization or cancel cleanup | `RLock` around operations + session isolation + `cancel()` cleanup |
| Restock mid-purchase race | Restocker updates inventory/drawer during active dispense | Admin endpoints bypass machine state/lock | Gate `AdminPanel` behind `_lock` and `isinstance(state, IdleState)` |

**What breaks first in practice:** **non-atomic change verification** (mutating coin counts before validating change) and **power/network loss mid-dispense** in physical machines (requiring non-volatile transaction logs and at-least-once idempotent cloud ledger sync).

## 6. Interview Angles

**[Easy] Why use the State pattern instead of `if/elif` chains, and why represent money in integer cents?**
With 4 states and 5 operations, `if/elif` spreads 20 branches across every method; adding a `MaintenanceState` forces edits everywhere. State classes isolate each state's valid transitions and fail cleanly on illegal operations. Integer cents eliminate IEEE-754 floating-point drift when comparing prices and computing coin change.
**Cross-questions to expect:** Why does `ItemSelectedState` exist separately from `PaymentState`? How do you unit-test `DispensingState` alone?
**Trap:** Leaving `if/elif` state checks inside `VendingMachine` after creating State classes.

**[Medium] How do you handle insufficient change safely, and how do you plug in credit/NFC payments?**
Keep `inserted_coins` separate from the permanent `CoinChanger` drawer until dispense commits; simulate `can_make_change(change, pending=inserted_coins)` on a copy, and if it fails, refund `inserted_coins` verbatim and reset to `IdleState`. Wrap payment authorization behind a `PaymentMethod` Strategy (`CoinPayment` vs `CardPayment`) so state transitions stay identical regardless of tender type.
**Cross-questions to expect:** When does greedy coin-change fail? (When coin supply is bounded: one quarter and three dimes cannot greedily make 30c, but 10+10+10 can.) How do you prevent admin restocks from racing with an active buyer? Now add a `MaintenanceState`: which operations does it reject, and does any existing state class change?
**Trap:** Merging inserted coins into `CoinChanger` before checking change, then failing to return the exact coins if the drawer cannot break a dollar.

**[Hard] Manage a fleet of 10,000 intermittently connected machines whose revenue ledgers must reconcile to the penny.**
Treat each machine's local non-volatile storage (SQLite/EEPROM WAL) as the edge source of truth for physical dispenses, writing a monotonic `(machine_id, tx_seq)` event before energizing the motor. Sync buffered transaction events asynchronously at-least-once over MQTT/HTTP to a central payment/inventory service that enforces `UNIQUE(machine_id, tx_seq)` idempotency and posts double-entry ledger entries. Reconcile physical coin-box counts during technician cash pickups against expected `starting_float + cash_sales - change_dispensed` to detect jammed sensors or unrecorded dispenses.
**Cross-questions to expect:** What happens if a machine crashes right after dispensing a soda but before syncing? Why prefer at-least-once + idempotency over distributed 2PC from the vending machine?
**Trap:** Requiring synchronous online confirmation before dispensing cash purchases, turning cellular dead zones into broken vending machines.

## 7. Takeaways & Connections

- **State pattern** replaces sprawling `if/elif` state machines with cohesive, independently testable state classes.
- **Simulate before mutating:** keep `inserted_coins` staged and run `can_make_change()` on a copy before touching inventory or drawer counts.
- **Integer cents + `RLock`** prevent penny rounding bugs and re-entrant session races.

Related: [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Command Pattern](../../03-design-patterns/03-behavioral/command-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Design an ATM](../02-frequent-problems/12-design-atm.md), [Design Parking Lot](01-design-parking-lot.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
