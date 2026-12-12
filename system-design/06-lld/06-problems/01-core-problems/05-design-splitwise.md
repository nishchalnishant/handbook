---
module: "System Design / Low-Level Design"
topic: "Design Splitwise"
subtopic: "Strategy pattern for Equal/Exact/Percent splits, integer-cent rounding, canonical BalanceSheet pairs, and O(N log N) greedy two-heap debt simplification"
prerequisites: ["../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../02-solid-principles/01-single-responsibility.md", "../../02-solid-principles/02-open-closed.md"]
difficulty: "intermediate"
tags: ["06-lld", "lld", "splitwise", "strategy", "graph", "min-cash-flow", "heap"]
status: "unread"
---

# Design Splitwise

```mermaid
classDiagram
    class Group {
        -group_id: str
        -name: str
        -members: dict~str, User~
        -expenses: list~Expense~
        -balance_sheet: BalanceSheet
        +add_expense(payer, amount_cents, split, participants, desc) Expense
        +simplify_debts() list~Settlement~
    }
    class User {
        -user_id: str
        -name: str
    }
    class Expense {
        -expense_id: str
        -payer_id: str
        -total_cents: int
        -shares_cents: dict~str, int~
    }
    class SplitStrategy {
        <<interface>>
        +calculate_cents(participants, total_cents) dict~str, int~
    }
    class BalanceSheet {
        -balances: dict~tuple, int~
        +update(debtor_id, creditor_id, cents) None
        +get_balances(user_id) dict~str, int~
    }
    class DebtSimplifier {
        +simplify(balance_sheet) list~Settlement~
    }
    Group "1" *-- "1" BalanceSheet
    Group "1" *-- "0..*" Expense
    Group "1" o-- "1..*" User
    Expense --> SplitStrategy
    SplitStrategy <|.. EqualSplit
    SplitStrategy <|.. ExactSplit
    SplitStrategy <|.. PercentSplit
    DebtSimplifier ..> BalanceSheet : reads
```

## 1. The Problem & Intuition

The Strategy lesson lets split rules vary independently of the ledger; Splitwise adds a money-correctness constraint, since splitting \$100 three ways must still sum to exactly \$100.

Asked at Amazon, Uber, and Flipkart. Design an expense-sharing system where users log shared bills using pluggable split rules (`Equal`, `Exact`, `Percentage`), query who owes whom in O(1)/O(peers) time, and simplify a group's tangle of IOUs into the minimum number of settlement transfers.

**Clarifying Q&A and scope:**

- *Split types?* Equal (with deterministic penny-remainder assignment), Exact amounts, and Percentage splits.
- *Groups vs direct?* Users can split within named groups or directly via a shared `BalanceSheet`.
- *History vs net balances?* Store **both** the immutable `Expense` history (auditability) and incremental `BalanceSheet` (fast reads).
- *Out of scope?* Payment rail execution, receipt OCR, and live FX conversion (single base currency in integer cents; multi-currency noted as an extension).

**Why naive designs break.** Using binary `float` dollars (`10.00 / 3 = 3.3333...`) leaks pennies so shares no longer sum to the bill total. Storing `A -> B` and `B -> A` as two separate map entries allows inconsistent un-netted balances (`A owes B $10` and `B owes A $10`). Storing *only* net balances destroys the audit trail when someone disputes an expense from last month, while scanning every past expense on every `get_balances()` call degrades to O(E) reads.

## 2. First-Principles Mechanics

### Core entities and canonical pair storage

| Entity | Classification | Responsibility |
|---|---|---|
| `User` | Entity | Immutable identity (`user_id`, `name`) |
| `SplitStrategy` | Interface | Validates inputs and returns exact integer-cent shares summing to `total_cents` |
| `EqualSplit` / `ExactSplit` / `PercentSplit` | Concrete Strategies | Divides evenly (`base + remainder`), checks explicit cents, or converts basis points |
| `Expense` | Immutable Record | Stores `expense_id`, `payer_id`, `total_cents`, `shares_cents`, `description`, `created_at` |
| `BalanceSheet` | Derived State | Maps canonical sorted pairs `(uid_a, uid_b)` (`uid_a < uid_b`) to signed net cents (`> 0` means `uid_a` owes `uid_b`) |
| `Group` | Aggregate | Owns members, append-only `expenses`, and `BalanceSheet`; delegates debt simplification |
| `DebtSimplifier` | Domain Service | Runs two-heap greedy min-cash-flow in O(N log N) returning `<= N - 1` `Settlement` transfers |

### GoF patterns applied and rejected

- **Strategy (`SplitStrategy`):** Isolates split validation and cent allocation (`EqualSplit`, `ExactSplit`, `PercentSplit`); adding `ShareSplit` (e.g., 2x weight for couples) requires one new class with zero edits to `Group` or `BalanceSheet`.
- **Rejected (`Observer` / `Singleton`):** Expense entry updates one derived `BalanceSheet` synchronously inside the same lock—no multi-subscriber fan-out is needed unless push notifications/analytics are added later.

### Exact integer-cent splits and `O(N log N)` debt simplification

Never represent money as floats. For `EqualSplit(total_cents, n)`, compute `base, rem = divmod(total_cents, n)` and assign `+1` cent to the first `rem` participants so `sum(shares) == total_cents` always holds (`$10.00` across 3 -> `334, 333, 333` cents). In `PercentSplit`, express weights in integer **basis points** (`100.00% = 10000 bps`) and distribute truncation remainders 1 cent at a time.

For **`DebtSimplifier`**, collapse all bilateral pairs into each user's net position (`net[u] = total_owed_to_u - total_u_owes`), push positive `creditors` and negative `debtors` into two max-heaps (`heapq` negated), and greedily settle `min(creditor, debtor)` until both heaps empty. Every step zeroes out at least one person, guaranteeing at most `N - 1` transfers for `N` non-zero users in **O(N log N)** time.

## 3. Worked Numerical / Trace Example

Group `[Alice, Bob, Charlie]` logs two expenses in integer cents:

1. **Expense 1:** Alice pays `3000` cents (`$30.00`), `EqualSplit([Alice, Bob, Charlie])` -> shares `{Alice: 1000, Bob: 1000, Charlie: 1000}`. Skip payer (`Alice`), update `BalanceSheet`:
   - `("Alice", "Bob")`: `Bob` owes `Alice` `1000` (`balances[("Alice","Bob")] = -1000`)
   - `("Alice", "Charlie")`: `Charlie` owes `Alice` `1000` (`balances[("Alice","Charlie")] = -1000`)
2. **Expense 2:** Bob pays `2000` cents (`$20.00`), `EqualSplit([Bob, Charlie])` -> shares `{Bob: 1000, Charlie: 1000}`. Update `BalanceSheet`:
   - `("Bob", "Charlie")`: `Charlie` owes `Bob` `1000` (`balances[("Bob","Charlie")] = -1000`)
3. **`simplify_debts()`:**
   - Compute net positions: `Alice = +2000`, `Bob = -1000 + 1000 = 0` (eliminated!), `Charlie = -1000 - 1000 = -2000`.
   - Creditor heap: `[(2000, "Alice")]`; Debtor heap: `[(2000, "Charlie")]`.
   - Pop both, settle `min(2000, 2000) = 2000`: **`Settlement(from="Charlie", to="Alice", amount_cents=2000)`** (`$20.00`). Three bilateral edges collapse into **1** transfer!

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import heapq
import threading
import uuid


@dataclass(frozen=True)
class User:
    user_id: str
    name: str


@dataclass(frozen=True)
class Expense:
    expense_id: str
    description: str
    payer_id: str
    total_cents: int
    shares_cents: dict[str, int]


@dataclass(frozen=True)
class Settlement:
    from_user_id: str
    to_user_id: str
    amount_cents: int


class SplitStrategy(ABC):
    @abstractmethod
    def calculate_cents(self, participants: list[str], total_cents: int) -> dict[str, int]:
        raise NotImplementedError


class EqualSplit(SplitStrategy):
    def calculate_cents(self, participants: list[str], total_cents: int) -> dict[str, int]:
        if not participants or total_cents <= 0:
            raise ValueError("Need at least one participant and positive amount")
        n = len(participants)
        base, rem = divmod(total_cents, n)
        return {
            uid: base + (1 if idx < rem else 0)
            for idx, uid in enumerate(participants)
        }


class ExactSplit(SplitStrategy):
    def __init__(self, exact_cents: dict[str, int]) -> None:
        self.exact_cents = dict(exact_cents)

    def calculate_cents(self, participants: list[str], total_cents: int) -> dict[str, int]:
        if set(self.exact_cents.keys()) != set(participants):
            raise ValueError("Exact split keys must match participants")
        if any(v < 0 for v in self.exact_cents.values()):
            raise ValueError("Exact split amounts cannot be negative")
        if sum(self.exact_cents.values()) != total_cents:
            raise ValueError("Exact split amounts must sum to total_cents")
        return dict(self.exact_cents)


class PercentSplit(SplitStrategy):
    def __init__(self, basis_points: dict[str, int]) -> None:
        self.basis_points = dict(basis_points)  # 100.00% == 10000 bps

    def calculate_cents(self, participants: list[str], total_cents: int) -> dict[str, int]:
        if set(self.basis_points.keys()) != set(participants):
            raise ValueError("Percent split keys must match participants")
        if sum(self.basis_points.values()) != 10_000:
            raise ValueError("Basis points must sum to 10000 (100%)")
        shares = {uid: (total_cents * self.basis_points[uid]) // 10_000 for uid in participants}
        rem = total_cents - sum(shares.values())
        for uid in participants[:rem]:
            shares[uid] += 1
        return shares


class BalanceSheet:
    """Thread-safe canonical pair net balance store in integer cents."""

    def __init__(self) -> None:
        # Key (uid_a, uid_b) with uid_a < uid_b; positive => uid_a owes uid_b
        self._balances: dict[tuple[str, str], int] = {}
        self._lock = threading.Lock()

    def update(self, debtor_id: str, creditor_id: str, cents: int) -> None:
        if debtor_id == creditor_id or cents == 0:
            return
        if debtor_id < creditor_id:
            key, delta = (debtor_id, creditor_id), cents
        else:
            key, delta = (creditor_id, debtor_id), -cents
        with self._lock:
            new_val = self._balances.get(key, 0) + delta
            if new_val == 0:
                self._balances.pop(key, None)
            else:
                self._balances[key] = new_val

    def snapshot_pairs(self) -> dict[tuple[str, str], int]:
        with self._lock:
            return dict(self._balances)

    def get_user_balances(self, user_id: str) -> dict[str, int]:
        """Returns peer_id -> net cents (>0 means peer owes user_id; <0 means user_id owes peer)."""
        result: dict[str, int] = {}
        for (a, b), amt in self.snapshot_pairs().items():
            if a == user_id:
                result[b] = -amt
            elif b == user_id:
                result[a] = amt
        return result


class DebtSimplifier:
    """Two-heap O(N log N) greedy cash-flow minimizer yielding <= N-1 transfers."""

    @staticmethod
    def simplify(balance_sheet: BalanceSheet) -> list[Settlement]:
        net: dict[str, int] = {}
        for (a, b), amt in balance_sheet.snapshot_pairs().items():
            # amt > 0 => a owes b
            net[a] = net.get(a, 0) - amt
            net[b] = net.get(b, 0) + amt

        creditors: list[tuple[int, str]] = []
        debtors: list[tuple[int, str]] = []
        for uid, bal in net.items():
            if bal > 0:
                heapq.heappush(creditors, (-bal, uid))
            elif bal < 0:
                heapq.heappush(debtors, (bal, uid))  # bal is negative, so smallest = largest debt

        settlements: list[Settlement] = []
        while creditors and debtors:
            neg_cred, cred_id = heapq.heappop(creditors)
            neg_debt, debt_id = heapq.heappop(debtors)
            cred_amt, debt_amt = -neg_cred, -neg_debt
            settled = min(cred_amt, debt_amt)
            settlements.append(Settlement(debt_id, cred_id, settled))
            if cred_amt > settled:
                heapq.heappush(creditors, (-(cred_amt - settled), cred_id))
            if debt_amt > settled:
                heapq.heappush(debtors, (-(debt_amt - settled), debt_id))
        return settlements


class Group:
    def __init__(self, group_id: str, name: str, members: list[User]) -> None:
        self.group_id = group_id
        self.name = name
        self.members: dict[str, User] = {u.user_id: u for u in members}
        self.expenses: list[Expense] = []
        self.balance_sheet = BalanceSheet()
        self._lock = threading.Lock()

    def add_expense(
        self,
        payer_id: str,
        total_cents: int,
        split: SplitStrategy,
        participants: list[str],
        description: str = "",
    ) -> Expense:
        if payer_id not in self.members or any(p not in self.members for p in participants):
            raise ValueError("All participants and payer must be group members")
        shares = split.calculate_cents(participants, total_cents)
        exp = Expense(str(uuid.uuid4()), description, payer_id, total_cents, shares)
        with self._lock:
            for uid, share in shares.items():
                if uid != payer_id and share > 0:
                    self.balance_sheet.update(uid, payer_id, share)
            self.expenses.append(exp)
        return exp

    def simplify_debts(self) -> list[Settlement]:
        return DebtSimplifier.simplify(self.balance_sheet)


if __name__ == "__main__":
    users = [User("A", "Alice"), User("B", "Bob"), User("C", "Charlie")]
    grp = Group("g1", "Dinner", users)

    # 1. Worked example: $30 paid by A (3-way), $20 paid by B (B & C)
    grp.add_expense("A", 3000, EqualSplit(), ["A", "B", "C"], "Dinner")
    grp.add_expense("B", 2000, EqualSplit(), ["B", "C"], "Dessert")
    assert grp.balance_sheet.get_user_balances("A") == {"B": 1000, "C": 1000}
    assert grp.simplify_debts() == [Settlement("C", "A", 2000)]

    # 2. Exact penny conservation on odd split ($10.00 / 3 = 334 + 333 + 333)
    odd_shares = EqualSplit().calculate_cents(["A", "B", "C"], 1000)
    assert sum(odd_shares.values()) == 1000 and odd_shares == {"A": 334, "B": 333, "C": 333}

    # 3. Percent split (50%, 30%, 20% of $25.00)
    pct_shares = PercentSplit({"A": 5000, "B": 3000, "C": 2000}).calculate_cents(["A", "B", "C"], 2500)
    assert pct_shares == {"A": 1250, "B": 750, "C": 500}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Floating-point penny drift | Total debts fail to sum to `0` (`$0.01` stuck) | Using `float` dollars and `< 0.01` epsilon hacks | Integer cents (`int`) everywhere + deterministic remainder distribution |
| Un-netted duplicate pairs | App shows "A owes B \$10" and "B owes A \$10" | Storing directed `(debtor, creditor)` keys instead of canonical pair | Always order key `(min(a, b), max(a, b))` and flip sign |
| Lost audit trail | Cannot explain or reverse a 6-month-old deleted expense | Storing only mutable `BalanceSheet` without `Expense` log | Persist append-only `Expense` log; `BalanceSheet` is a derived view |
| Payer self-debt bug | Alice owes Alice `$10` in her own balances | Updating `BalanceSheet` for all participants including `payer_id` | Skip `uid == payer_id` when posting debt updates |
| Sub-optimal subset edge count | Greedy min-cash-flow emits `N - 1` transfers when disjoint zero-sum subgroups exist | Finding minimum *exact* edge count with zero-sum subsets is NP-hard | Greedy O(N log N) is the industry standard (`<= N - 1`); optionally group-partition small components first |

**What breaks first in practice:** **floating-point rounding drift** and **mutable balance-only storage**—as soon as a user edits or deletes a past expense, systems lacking an immutable expense log cannot safely reverse the historical split without risking corrupted balances.

## 6. Interview Angles

**[Easy] Explain `EqualSplit` rounding, canonical `BalanceSheet` keys, and why the payer is skipped.**
Compute integer cents `divmod(total_cents, n)` and assign `+1` cent to the first `rem` users so shares always sum to `total_cents`. Key `BalanceSheet` by `(min(u1, u2), max(u1, u2))` with a signed net integer so mutual debts automatically cancel into one lookup. Skip `uid == payer_id` because the payer already fronted their own share at checkout.
**Cross-questions to expect:** How do you add a weighted `ShareSplit` (e.g., 2 shares vs 1 share)? What happens when two offsetting debts cancel to zero?
**Trap:** Storing `(A, B)` and `(B, A)` as separate entries, or dividing floats without conserving remainders.

**[Medium] Walk through `DebtSimplifier` complexity and why you must store both `Expense` history and `BalanceSheet`.**
First aggregate every pair into per-user net balances (`O(E_pairs)`), then push positive creditors and negative debtors into two max-heaps and greedily settle `min(creditor, debtor)` (`O(N log N)`). Because each match zeroes out at least one user, total settlements never exceed `N - 1`. Storing only `BalanceSheet` loses itemized history and breaks dispute auditing; storing both gives `O(1)` balance lookups while keeping an immutable log to replay or reverse edits.
**Cross-questions to expect:** Does greedy min-cash-flow always find the absolute mathematical minimum number of transactions? (No—partitioning into maximum disjoint zero-sum subsets is NP-complete, though greedy guarantees `<= N - 1` and runs in `O(N log N)`.)
**Trap:** Claiming greedy two-heap matching solves the NP-hard minimum-edge subset-sum problem globally rather than guaranteeing the `N - 1` upper bound.

**[Hard] Scale to 50M users, 200-person group trips, multi-currency FX, and reversing a 6-month-old deleted expense.**
Keep `DebtSimplifier` scoped per group (never run cross-user graph simplification across all 50M users; cap simplification to active group members `< ~500`, where `O(N log N)` takes microseconds). For multi-currency, store `(original_currency, original_cents, fx_rate_at_creation, base_usd_cents)` on each `Expense` so balances stay stable despite daily FX shifts. To delete/edit a 6-month-old expense without recomputing millions of events, record an immutable **compensating reversal entry** (`-original_shares`) in the expense ledger and apply the incremental delta to `BalanceSheet`, backed by periodic balance snapshots for fast replay.
**Cross-questions to expect:** Why snapshot FX at expense creation rather than settlement time? How do you prevent two concurrent edits to the same group from racing `BalanceSheet`?
**Trap:** Re-scanning all historical expenses on every group read or mutating historical `Expense` rows in place instead of appending compensating reversals.

## 7. Takeaways & Connections

- **Integer cents (`int`) + remainder distribution** guarantee exact money conservation with zero floating-point drift.
- **Canonical sorted pair keys `(min, max)`** eliminate duplicate reverse debts in `BalanceSheet`.
- **Two-heap `DebtSimplifier`** runs in `O(N log N)` and bounds settlements to `<= N - 1` transactions.
- **Store both** the append-only `Expense` log (auditability/reversals) and the derived `BalanceSheet` (fast reads).

Related: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [Design Order Management](../03-domain-specific/21-design-order-management.md), [Design Inventory Management](../03-domain-specific/24-design-inventory-management.md), [HLD Payment System](../../../05-hld-problems/03-hard/payment-system.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
