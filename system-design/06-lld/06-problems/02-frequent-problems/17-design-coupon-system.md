---
module: "System Design / Low-Level Design"
topic: "Design Coupon System"
subtopic: "Validation Chain of Responsibility, Discount Strategy, Composite stacking, and atomic usage caps"
prerequisites: ["../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../03-design-patterns/03-behavioral/chain-of-responsibility.md", "../../03-design-patterns/02-structural/composite-pattern.md"]
difficulty: "intermediate"
tags: ["06-lld", "lld", "coupon-system", "strategy", "chain-of-responsibility", "composite"]
status: "unread"
---

# Design Coupon System

```mermaid
flowchart LR
    CS["CouponService.apply_coupon()"] --> Chain["ValidationRule Chain"]
    subgraph Rules["Validation Chain (CoR)"]
        R1["ExpiryRule"] --> R2["MinOrderRule"]
        R2 --> R3["UserLimitRule"]
        R3 --> R4["ScopeRule"]
    end
    Chain --> R1
    R4 -->|"valid"| Stack["Stacking Policy (1 Product + 1 Shipping / Composite)"]
    Stack --> Strat["DiscountStrategy"]
    Strat --> P["PercentageDiscount"]
    Strat --> F["FixedDiscount"]
    Strat --> S["FreeShippingDiscount"]
    Strat --> B["BOGODiscount"]
```

## 1. The Problem & Intuition

**Prompt:** Design an e-commerce coupon and discount engine supporting percentage-off, fixed-amount, free-shipping, and BOGO coupons across order, category, and product scopes—with expiry, minimum order, per-user/global usage caps, and explicit stacking rules.

### Clarifying Questions & Scope

- **Discount types:** `PERCENTAGE`, `FIXED_AMOUNT`, `FREE_SHIPPING` (plus `BOGO` as an extension).
- **Stacking limit:** *"Can multiple coupons be stacked on one order?"* At most **one product coupon** and **one shipping coupon** per order (generalizable via `CompositeCoupon`).
- **Validation rules:** Expiry timestamp, minimum subtotal threshold, per-user usage limit, and global total usage limit.
- **Scopes:** `ORDER`-wide, `CATEGORY`-specific, or `PRODUCT`-specific.

**In scope:** Validation chain, scoped discount calculation, stacking policy, integer-cent rounding safety, atomic global usage caps, itemized `DiscountResult`. **Out of scope:** Automated bulk promo code generation, loyalty points ledger.

### The Core Naive Bug

Hardcoding promo logic (`if code == "SUMMER50"`) forces a deployment for every marketing campaign, while mixing validation (`if now > exp ...`) with math (`subtotal * 0.2`) in one function quickly introduces three financial bugs: (1) floating-point rounding drift (`19.99 * 0.15`), (2) negative order totals when a 50 USD coupon hits a 30 USD cart, and (3) race conditions allowing 50 concurrent users to redeem a 1-use-total promo code simultaneously.

## 2. First-Principles Mechanics

### Core Entities & Ownership

| Entity | Responsibility | Key Fields / Invariants |
|---|---|---|
| `Coupon` | Rule metadata configured by admin/DB | `code`, `discount_type`, `discount_value` (percent or cents), `scope`, `scope_id`, `min_order_cents`, `max_uses_per_user`, `total_usage_limit`, `expires_at` |
| `Order` & `OrderItem` | Cart/order items (`product_id`, `category_id`, `unit_price_cents`, `qty`) | Tracks `subtotal_cents`, `shipping_cents`, and applied product/shipping coupons |
| `ValidationRule` | Chain of Responsibility handler validating one constraint | `ExpiryRule -> MinOrderRule -> UserLimitRule -> ScopeRule` (extensible with `FirstOrderRule`, `PaymentDedupRule`) |
| `DiscountStrategy` | Computes discount in integer cents capped at applicable amount | `PercentageDiscount`, `FixedDiscount`, `FreeShippingDiscount`, `BOGODiscount` |
| `CompositeCoupon` | Structural Composite applying a sequence of non-conflicting coupons | Aggregates itemized breakdown while capping total discount $\le$ subtotal + shipping |
| `UsageRepository` | Tracks `(user_id, code)` and global `total_used` atomically | Thread-safe lock (or DB CAS `WHERE total_used < total_usage_limit`) |
| `CouponService` | Validates chain, checks stacking policy, calculates discount, records atomic usage | Returns itemized `DiscountResult` |

### Patterns Justified vs. Rejected

- **Chain of Responsibility (`ValidationRule`):** Justified—each eligibility check (`Expiry`, `MinOrder`, `UserLimit`, `FirstOrder`, `TimeWindow`) is isolated, unit-testable, and reorderable without editing `CouponService`.
- **Strategy (`DiscountStrategy`):** Justified—adding `BOGODiscount` adds one class mapped by `DiscountType` without touching existing pricing code.
- **Composite (`CompositeCoupon`):** Justified when combining a product coupon + shipping coupon (or multi-promo stacks) under one uniform calculation contract.
- **Interpreter (Optional / Deferred):** Useful if marketing writes arbitrary boolean DSL expressions (`CART_TOTAL > 500 AND FIRST_ORDER`), unnecessary for structured rule columns.

## 3. Worked Numerical / Trace Example

Order: `2 x Shoes` (`category="footwear"`, `7500` cents each $\rightarrow$ subtotal `15000` cents = 150.00 USD), shipping `1000` cents (10.00 USD), gross total `16000` cents. User `"alice"` has used `"SAVE20"` 0 times.

| Step | Coupon / Action | Validation Chain & Policy | Discount Math (Cents) | Running Total (Cents) |
|---|---|---|---|---|
| 1 | `apply_coupon("SAVE20", order, "alice")` (`PERCENTAGE=20`, `min=10000`, `scope=ORDER`) | `Expiry` OK $\rightarrow$ `MinOrder` (`15000 >= 10000`) OK $\rightarrow$ `UserLimit` (`0 < 1`) OK $\rightarrow$ `Scope` OK; no product coupon yet | `15000 * 20 // 100 = 3000` (30.00 USD) | `16000 - 3000 = 13000` |
| 2 | `apply_coupon("FLAT10", order, "alice")` (`FIXED=1000`) | Passes validation chain, **blocked by stacking policy** (product coupon already applied) | `0` (rejected) | `13000` |
| 3 | `apply_coupon("FREESHIP", order, "alice")` (`FREE_SHIPPING`) | Passes validation chain; no shipping coupon yet $\rightarrow$ allowed! | `1000` (10.00 USD off shipping) | `13000 - 1000 = 12000` |

## 4. Minimal Code / Config / Execution Pattern

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
import threading
from typing import Callable, Dict, List, Optional


class DiscountType(Enum):
    PERCENTAGE = "PERCENTAGE"
    FIXED_AMOUNT = "FIXED_AMOUNT"
    FREE_SHIPPING = "FREE_SHIPPING"
    BOGO = "BOGO"


class CouponScope(Enum):
    ORDER = "ORDER"
    CATEGORY = "CATEGORY"
    PRODUCT = "PRODUCT"


@dataclass(frozen=True)
class OrderItem:
    product_id: str
    category_id: str
    unit_price_cents: int
    quantity: int

    @property
    def line_total_cents(self) -> int:
        return self.unit_price_cents * self.quantity


@dataclass
class Order:
    order_id: str
    items: List[OrderItem]
    shipping_cents: int
    applied_product_coupon: Optional[str] = None
    applied_shipping_coupon: Optional[str] = None
    discount_cents: int = 0

    @property
    def subtotal_cents(self) -> int:
        return sum(item.line_total_cents for item in self.items)

    @property
    def final_total_cents(self) -> int:
        return max(0, self.subtotal_cents + self.shipping_cents - self.discount_cents)


@dataclass
class Coupon:
    code: str
    discount_type: DiscountType
    discount_value: int  # Percentage (0..100) for PERCENTAGE, cents for FIXED_AMOUNT
    scope: CouponScope = CouponScope.ORDER
    scope_id: Optional[str] = None
    min_order_cents: int = 0
    max_uses_per_user: int = 1
    total_usage_limit: Optional[int] = None
    total_used: int = 0
    expires_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc) + timedelta(days=30))
    is_active: bool = True


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    reason: str = ""

    @staticmethod
    def ok() -> ValidationResult:
        return ValidationResult(True)

    @staticmethod
    def fail(reason: str) -> ValidationResult:
        return ValidationResult(False, reason)


class UsageRepository:
    def __init__(self) -> None:
        self._per_user: Dict[str, Dict[str, int]] = {}
        self._lock = threading.Lock()

    def get_user_usage(self, user_id: str, code: str) -> int:
        with self._lock:
            return self._per_user.get(user_id, {}).get(code, 0)

    def try_consume(self, coupon: Coupon, user_id: str) -> bool:
        """Atomic reservation preventing total_usage_limit & per-user races."""
        with self._lock:
            used_by_user = self._per_user.get(user_id, {}).get(coupon.code, 0)
            if used_by_user >= coupon.max_uses_per_user:
                return False
            if coupon.total_usage_limit is not None and coupon.total_used >= coupon.total_usage_limit:
                return False
            coupon.total_used += 1
            self._per_user.setdefault(user_id, {})[coupon.code] = used_by_user + 1
            return True


class ValidationRule(ABC):
    def __init__(self) -> None:
        self._next: Optional[ValidationRule] = None

    def set_next(self, rule: ValidationRule) -> ValidationRule:
        self._next = rule
        return rule

    def validate(self, coupon: Coupon, order: Order, user_id: str) -> ValidationResult:
        if self._next is not None:
            return self._next.validate(coupon, order, user_id)
        return ValidationResult.ok()


class ExpiryRule(ValidationRule):
    def __init__(self, clock: Callable[[], datetime]) -> None:
        super().__init__()
        self._clock = clock

    def validate(self, coupon: Coupon, order: Order, user_id: str) -> ValidationResult:
        if not coupon.is_active or self._clock() > coupon.expires_at:
            return ValidationResult.fail("Coupon is inactive or expired")
        return super().validate(coupon, order, user_id)


class MinOrderRule(ValidationRule):
    def validate(self, coupon: Coupon, order: Order, user_id: str) -> ValidationResult:
        if order.subtotal_cents < coupon.min_order_cents:
            return ValidationResult.fail("Order subtotal below coupon minimum")
        return super().validate(coupon, order, user_id)


class UserLimitRule(ValidationRule):
    def __init__(self, usage_repo: UsageRepository) -> None:
        super().__init__()
        self._usage_repo = usage_repo

    def validate(self, coupon: Coupon, order: Order, user_id: str) -> ValidationResult:
        if self._usage_repo.get_user_usage(user_id, coupon.code) >= coupon.max_uses_per_user:
            return ValidationResult.fail("User usage limit reached")
        return super().validate(coupon, order, user_id)


class ScopeRule(ValidationRule):
    def validate(self, coupon: Coupon, order: Order, user_id: str) -> ValidationResult:
        if coupon.scope == CouponScope.ORDER:
            return super().validate(coupon, order, user_id)
        matched = any(
            (coupon.scope == CouponScope.CATEGORY and item.category_id == coupon.scope_id)
            or (coupon.scope == CouponScope.PRODUCT and item.product_id == coupon.scope_id)
            for item in order.items
        )
        if not matched:
            return ValidationResult.fail("No items in order match coupon scope")
        return super().validate(coupon, order, user_id)


def _applicable_cents(coupon: Coupon, order: Order) -> int:
    if coupon.scope == CouponScope.ORDER:
        return order.subtotal_cents
    return sum(
        item.line_total_cents
        for item in order.items
        if (coupon.scope == CouponScope.CATEGORY and item.category_id == coupon.scope_id)
        or (coupon.scope == CouponScope.PRODUCT and item.product_id == coupon.scope_id)
    )


class DiscountStrategy(ABC):
    @abstractmethod
    def calculate_cents(self, coupon: Coupon, order: Order) -> int:
        pass


class PercentageDiscount(DiscountStrategy):
    def calculate_cents(self, coupon: Coupon, order: Order) -> int:
        base = _applicable_cents(coupon, order)
        return min(base, (base * coupon.discount_value) // 100)


class FixedDiscount(DiscountStrategy):
    def calculate_cents(self, coupon: Coupon, order: Order) -> int:
        base = _applicable_cents(coupon, order)
        return min(base, coupon.discount_value)


class FreeShippingDiscount(DiscountStrategy):
    def calculate_cents(self, coupon: Coupon, order: Order) -> int:
        return order.shipping_cents


class BOGODiscount(DiscountStrategy):
    def calculate_cents(self, coupon: Coupon, order: Order) -> int:
        unit_prices: List[int] = []
        for item in order.items:
            matches = (
                coupon.scope == CouponScope.ORDER
                or (coupon.scope == CouponScope.CATEGORY and item.category_id == coupon.scope_id)
                or (coupon.scope == CouponScope.PRODUCT and item.product_id == coupon.scope_id)
            )
            if matches:
                unit_prices.extend([item.unit_price_cents] * item.quantity)
        unit_prices.sort(reverse=True)
        return sum(unit_prices[i] for i in range(1, len(unit_prices), 2))


class CompositeDiscount:
    """Applies a list of validated coupons and caps total discount at order gross."""

    def __init__(self, strategies: Dict[DiscountType, DiscountStrategy]) -> None:
        self._strategies = strategies

    def total_discount_cents(self, coupons: List[Coupon], order: Order) -> int:
        total = sum(self._strategies[c.discount_type].calculate_cents(c, order) for c in coupons)
        return min(total, order.subtotal_cents + order.shipping_cents)


@dataclass(frozen=True)
class DiscountResult:
    success: bool
    code: str
    discount_cents: int
    final_total_cents: int
    message: str = "Applied"


class CouponService:
    def __init__(
        self,
        coupons: Dict[str, Coupon],
        usage_repo: UsageRepository,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._coupons = coupons
        self._usage_repo = usage_repo
        self._strategies: Dict[DiscountType, DiscountStrategy] = {
            DiscountType.PERCENTAGE: PercentageDiscount(),
            DiscountType.FIXED_AMOUNT: FixedDiscount(),
            DiscountType.FREE_SHIPPING: FreeShippingDiscount(),
            DiscountType.BOGO: BOGODiscount(),
        }
        expiry = ExpiryRule(clock)
        min_order = MinOrderRule()
        user_limit = UserLimitRule(usage_repo)
        scope = ScopeRule()
        expiry.set_next(min_order).set_next(user_limit).set_next(scope)
        self._validator_chain = expiry

    def apply_coupon(self, code: str, order: Order, user_id: str) -> DiscountResult:
        coupon = self._coupons.get(code)
        if coupon is None:
            return DiscountResult(False, code, 0, order.final_total_cents, "Coupon not found")
        vr = self._validator_chain.validate(coupon, order, user_id)
        if not vr.valid:
            return DiscountResult(False, code, 0, order.final_total_cents, vr.reason)

        is_shipping = coupon.discount_type == DiscountType.FREE_SHIPPING
        if is_shipping and order.applied_shipping_coupon is not None:
            return DiscountResult(False, code, 0, order.final_total_cents, "Shipping coupon already applied")
        if not is_shipping and order.applied_product_coupon is not None:
            return DiscountResult(False, code, 0, order.final_total_cents, "Product coupon already applied")

        if not self._usage_repo.try_consume(coupon, user_id):
            return DiscountResult(False, code, 0, order.final_total_cents, "Coupon usage limit exhausted")

        raw_discount = self._strategies[coupon.discount_type].calculate_cents(coupon, order)
        remaining_payable = order.subtotal_cents + order.shipping_cents - order.discount_cents
        applied = min(raw_discount, remaining_payable)
        order.discount_cents += applied
        if is_shipping:
            order.applied_shipping_coupon = code
        else:
            order.applied_product_coupon = code
        return DiscountResult(True, code, applied, order.final_total_cents)


if __name__ == "__main__":
    coupons = {
        "SAVE20": Coupon("SAVE20", DiscountType.PERCENTAGE, 20, min_order_cents=10_000, total_usage_limit=100),
        "FLAT10": Coupon("FLAT10", DiscountType.FIXED_AMOUNT, 1_000),
        "FREESHIP": Coupon("FREESHIP", DiscountType.FREE_SHIPPING, 0),
        "LIMITED1": Coupon("LIMITED1", DiscountType.FIXED_AMOUNT, 500, total_usage_limit=1),
    }
    usage = UsageRepository()
    svc = CouponService(coupons, usage)
    order = Order("O1", [OrderItem("p1", "footwear", 7_500, 2)], shipping_cents=1_000)

    r1 = svc.apply_coupon("SAVE20", order, "alice")
    assert r1.success and r1.discount_cents == 3_000 and r1.final_total_cents == 13_000
    r2 = svc.apply_coupon("FLAT10", order, "alice")
    assert not r2.success  # Stacking guard blocks second product coupon
    r3 = svc.apply_coupon("FREESHIP", order, "alice")
    assert r3.success and r3.discount_cents == 1_000 and r3.final_total_cents == 12_000

    # Concurrency test on total_usage_limit=1 across 20 users
    winners: List[bool] = []
    lock = threading.Lock()

    def redeem(uid: str) -> None:
        o = Order(f"O-{uid}", [OrderItem("p2", "books", 2_000, 1)], shipping_cents=0)
        res = svc.apply_coupon("LIMITED1", o, uid)
        with lock:
            if res.success:
                winners.append(True)

    threads = [threading.Thread(target=redeem, args=(f"u{i}",)) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(winners) == 1
    print("Coupon system smoke & concurrency tests passed.")
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Floating-point rounding drift | `150.00 * 0.2` renders `29.999999` or loses cents | Binary `float` arithmetic on currency | Store prices/discounts in integer minor units (`cents`) with explicit integer/banker's rounding |
| Negative order total | Customer owed negative money on `50` off `30` cart | Discount not capped at applicable subtotal | Always clamp `discount = min(calculated, remaining_payable)` |
| Total usage limit race | 1-use flash promo redeemed by 12 users simultaneously | Read `total_used < limit` then increment non-atomically | Use DB CAS `UPDATE coupons SET total_used = total_used + 1 WHERE code=? AND total_used < total_usage_limit` or Redis `INCR` |
| Multi-account abuse | Users spin up throwaway emails for `FIRST_ORDER` promo | Tracking usage solely by `user_id` | Add `PaymentDedupRule` (card fingerprint) and device-ID limits to the validation chain |
| Unintended coupon stacking | Combinatorial promo leak costs millions in margin | Stacking logic buried in ad-hoc `if` checks | Separate a declarative **Stacking Policy** matrix + run pre-launch simulations against historical orders |

**What breaks first in practice:** Promo stacking leaks and flash-sale race conditions. When Marketing launches overlapping promos (`SAVE20` + `CATEGORY_SALE` + `VIP_STACK`), ad-hoc `if` flags silently allow double-discounting, and non-atomic usage counters get blown past `total_usage_limit` within seconds of a push notification. Keep stacking in a declarative policy matrix with pre-launch historical order replay and real-time discount-rate anomaly alerts.

## 6. Interview Angles

**[Easy] Why use Chain of Responsibility for coupon validation instead of a single `if` block?**
Each rule (`ExpiryRule`, `MinOrderRule`, `UserLimitRule`, `ScopeRule`) has one clear reason to fail, can be unit-tested in isolation, and lets you insert new rules like `FirstOrderRule` or `TimeWindowRule` (flash sale 1–3 PM) into the chain without modifying existing validator classes (Open/Closed Principle).
**Cross-questions to expect:** How do you prevent a fixed discount from making the order total negative? (Clamp `min(discount, applicable_subtotal)`.)
**Trap:** Mixing discount calculation math inside the validation chain instead of separating validation (CoR) from pricing (Strategy).

**[Medium] How do you implement BOGO or category-scoped discounts cleanly, and prevent races on `total_usage_limit=1`?**
Add `BOGODiscount` implementing `DiscountStrategy` (filter items matching `scope`, expand quantities into unit prices sorted descending, sum every odd index `1, 3, 5...`) and register it under `DiscountType.BOGO` with zero edits to `CouponService`. For `total_usage_limit`, perform an atomic compare-and-swap in the database (`UPDATE coupons SET total_used = total_used + 1 WHERE code = ? AND total_used < total_usage_limit`) or atomic Redis `DECR` quota check—if `rows_affected == 0`, fail with `CouponExhausted`.
**Cross-questions to expect:** How do you prevent multi-account promo abuse? (Add `PaymentDedupRule` or device fingerprint checks to the validation chain.)
**Trap:** Checking `coupon.total_used < coupon.total_usage_limit` in application memory and incrementing in a separate SQL `UPDATE`.

**[Hard] A stacking bug let users combine two incompatible promos, costing 2M USD over a month. How do you redesign the policy layer and safeguards so it cannot ship silently again?**
Move stacking compatibility out of imperative `if` statements in `apply_coupon()` into a declarative **Policy Matrix / Exclusion Group** model (e.g., each coupon belongs to a `stacking_group` with explicit `mutually_exclusive_groups`, maximum total discount cap `%`, and order-of-application rules evaluated by a `CompositeDiscount` engine). Add two operational guardrails: (1) a **pre-launch policy simulation replay** that replays every newly configured campaign against a sample of 100k historical orders and blocks activation if effective discount exceeds threshold; and (2) a **real-time anomaly detector** alerting and auto-pausing any coupon whose rolling 5-minute effective discount rate spikes beyond forecast.
**Cross-questions to expect:** How does the order of applying `Percentage` before vs after `FixedAmount` affect the final price? (Always enforce canonical evaluation order inside the policy engine, e.g., item-level fixed $\rightarrow$ percentage $\rightarrow$ shipping.)
**Trap:** Trying to patch the 2M USD leak by adding 5 more hardcoded `if (code.equals(...))` exclusions inside `CouponService`.

## 7. Takeaways & Connections

- **Three cooperating patterns:** **Chain of Responsibility** validates eligibility rules (`Expiry -> MinOrder -> UserLimit -> Scope`), **Strategy** computes each `DiscountType` (`Percentage`, `Fixed`, `FreeShipping`, `BOGO`), and **Composite** evaluates stacked coupons under explicit caps.
- **Financial correctness:** Compute everything in integer cents, clamp discounts at remaining payable amount, and enforce `total_usage_limit` atomically at the DB/Redis layer.
- **Operational safety:** Isolate stacking rules in a declarative policy layer backed by historical-order simulation and real-time discount-rate anomaly alerts.
- Patterns & principles: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Chain of Responsibility](../../03-design-patterns/03-behavioral/chain-of-responsibility.md), [Composite Pattern](../../03-design-patterns/02-structural/composite-pattern.md), [Interpreter Pattern](../../03-design-patterns/03-behavioral/interpreter-pattern.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [Liskov Substitution](../../02-solid-principles/03-liskov-substitution.md).
- Companion lessons & problems: [Database Schema Design](../../05-architecture-and-data/03-database-schema-design.md), [Design Inventory Management](../03-domain-specific/24-design-inventory-management.md), [Design Splitwise](../01-core-problems/05-design-splitwise.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
