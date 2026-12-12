---
module: "System Design / HLD Problems"
topic: "Payment System"
subtopic: "End-to-end idempotency, double-entry ledger, transactional outbox, PCI scope reduction, and PSP reconciliation"
prerequisites: ["../../09-patterns/01-data-consistency/01-outbox-pattern.md", "../../09-patterns/01-data-consistency/03-saga-pattern.md", "../../01-foundations/04-security/01-security.md"]
difficulty: "advanced"
tags: ["hld", "payment-system", "idempotency", "double-entry-ledger", "reconciliation", "pci-dss", "outbox"]
status: "unread"
---

# Design a Payment System

```mermaid
flowchart LR
    C["Client / Checkout"] -->|"POST /payments (Idempotency-Key)"| API["Payment API (PCI-Isolated VPC)"]
    API <-->|"SETNX lock + cached result"| REDIS["Redis Cluster (Idempotency & Fraud Cache)"]
    API -->|"ACID write: payment + ledger + outbox"| PG[("PostgreSQL (Payments & Ledger)")]
    API -->|"Stripe-Idempotency-Key"| PSP["External PSP (Stripe / Adyen)"]
    PG -->|"CDC / Outbox Relay"| K["Kafka (payment-events, retry)"]
    K --> WH["Webhook Dispatcher"]
    K --> REC["Nightly Reconciliation Job"]
    PSP -->|"Settlement CSV + Webhooks"| REC
```

## 1. The Problem & Intuition

Asked at Stripe, PayPal, Square, Uber, and Amazon. The [Outbox Pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md) and [Saga Pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md) lessons gave you the building blocks for reliable multi-step workflows; payments adds the constraint that every step touches money, so each one must be idempotent and every outcome must be provable later. A payment system moves money from a customer's payment method through an external Payment Service Provider (PSP) to a merchant, records an auditable financial history, supports refunds and bank payouts, and notifies merchants asynchronously. Unlike a social feed where a dropped write is annoying, a payment failure or duplicate charge is a financial and legal incident.

**Functional requirements:** charge a customer's tokenized payment method and credit a merchant; support full or partial refunds; disburse accumulated merchant balances via bank payouts (ACH/wire); expose payment status queries; guarantee idempotency on retries; emit asynchronous webhooks for status transitions.

**Non-functional requirements:**

- Scale: 1M transactions/day (~11.6 TPS average), 100 TPS sustained, 10,000 TPS peak (flash sales / Black Friday).
- Latency: user-facing confirmation under 3 seconds at P95.
- Availability: 99.999% uptime (downtime directly destroys merchant revenue).
- Correctness: zero double-charges, zero silently lost payments, arithmetic conservation of money.
- Compliance and auditability: PCI DSS Level 1 (raw card data never stored or processed in plaintext); immutable 7-year audit log.

**Why the naive design breaks.** Storing a mutable `balance` column and calling `UPDATE accounts SET balance = balance + 9900` inside a database transaction loses history, hides concurrent lost-update bugs, and cannot prove *why* a balance changed during an audit. Retrying a timed-out `POST /charge` without end-to-end idempotency turns a dropped TCP ACK into a \$198 double-charge on a \$99 order. And collecting raw card numbers on your own API servers drags your entire infrastructure into full PCI DSS audit scope.

## 2. First-Principles Mechanics

### Core entities

| Entity | Key Fields |
|---|---|
| `Payment` | `payment_id`, `merchant_id`, `customer_id`, `amount_cents`, `currency`, `status`, `idempotency_key`, `created_at` |
| `PaymentMethod` | `pm_id`, `customer_id`, `psp_token` (no raw PAN), `brand`, `last4`, `exp_month`, `exp_year` |
| `Charge` | `charge_id`, `payment_id`, `psp_transaction_id`, `amount_cents`, `status`, `created_at` |
| `Refund` | `refund_id`, `charge_id`, `amount_cents`, `reason`, `status`, `created_at` |
| `LedgerEntry` | `entry_id`, `tx_group_id`, `account_id`, `delta_cents`, `entry_type` (`debit`/`credit`), `created_at` |

### End-to-end idempotency and two-phase capture

A network timeout is **ambiguous**, not a failure: the PSP may have already charged the card before the response packet dropped. Preventing double-charges requires idempotency across *two* boundaries, keyed by caller intent (`Idempotency-Key` UUID) rather than per-attempt headers:

1. **Ingress deduplication (Redis + PostgreSQL):** Before touching the PSP, execute `SET idempotency:{merchant_id}:{key} "IN_FLIGHT" NX EX 30` in Redis (backed by a `UNIQUE(merchant_id, idempotency_key)` constraint in PostgreSQL as the durable source of truth if Redis evicts). Concurrent duplicate requests receive `409 Conflict` and poll; completed requests cache the final JSON payload for 24 hours so retries replay the exact original response without hitting the PSP.
2. **Downstream PSP idempotency:** Your own dedup layer is useless if your API server crashes right after Stripe charges the card and before Redis caches the response. Thread your deterministic `payment_id` into the PSP's own `Idempotency-Key` header on every outbound call so the PSP deduplicates retries on its side.
Two details trip people up. First, store a fingerprint (hash of method, path, and body) next to the key: the same key with a different body is a client bug and returns `422`, not a replay of the old result, which is how Stripe behaves. Second, the in-flight marker needs a TTL longer than your slowest PSP call but short enough that a crashed worker does not block the customer, and the recovery path must always consult the PSP before issuing a new charge.
3. **Authorize-then-capture (for multi-step orders):** Reserve funds with `capture=false`, fulfill inventory via a Saga, and only then issue `capture`. If the server crashes between authorization and fulfillment, the uncaptured hold expires automatically in ~7 days—failing safe into "not charged" rather than "charged for an unfulfilled order."

### Double-entry immutable ledger and transactional outbox

Money state must be an **append-only double-entry ledger**, never a mutable balance row. Every money movement inserts balanced rows sharing a `tx_group_id` whose signed `delta_cents` sum to exactly zero (`customer` debited `-9900`, `merchant` credited `+9900`; PSP fee debits `merchant` `-316`, credits `psp_fees` `+316`). Because rows are never updated or deleted, an account balance is `SUM(delta_cents)`, corruption is arithmetically detectable (`SUM(delta_cents) != 0`), and mistakes are fixed solely via new offsetting adjustment entries.

To publish `payment-events` to Kafka without dual-write drift, insert the `Payment`, `LedgerEntry` rows, and an `outbox_events` row inside the **same PostgreSQL ACID transaction**, then stream committed rows via [Change Data Capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md) or an [Outbox Pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md) relay to Kafka. Downstream consumers (webhook dispatcher, fraud analytics, merchant payout aggregator) process events idempotently using `event_id`.

Hot accounts are the scaling edge of a ledger. Every payment credits the same merchant and `psp_fees` accounts, so a naive `SELECT ... FOR UPDATE` on a balance row serializes a large merchant at its own lock rate. Because the ledger is append-only, inserts do not contend, and balances are computed from `SUM` or from a periodically snapshotted running total (balance as of entry N plus the tail), with the authoritative check done off the write path. If a hard "do not overdraw" rule is needed (payouts), enforce it on a separate balance row with a conditional update, sharded by sub-account for very hot merchants.

### PCI DSS scope reduction

PCI compliance is fundamentally a **scope-reduction** problem, not an encryption problem. Use a PSP-hosted iframe or SDK (such as Stripe Elements) so the browser sends the Primary Account Number (PAN) and CVV straight to the PSP and returns only an opaque `pm_card_...` token. Your servers never possess raw cardholder data—shrinking PCI audit scope dramatically. Defense-in-depth still applies around the payment tier: isolated VPC subnets with strict egress allowlists (PSP endpoints only), TLS 1.3 in transit, KMS/Vault-managed field encryption with 90-day rotation for PII, and 7-year Write-Once-Read-Many (WORM) audit logs.

### Nightly reconciliation, payouts, and chargebacks

Assume your internal ledger and the PSP's records *will* drift due to dropped webhooks, asynchronous disputes, or fee adjustments. A nightly reconciliation job ingests the PSP's settlement CSV and performs a full outer join against `charges` and `ledger_entries`, classifying discrepancies into `missing_in_our_db`, `missing_in_psp`, or `amount_mismatch` for automated replay or human-reviewed adjustment entries. Merchant **payouts** aggregate settled ledger balances (minus a rolling reserve window for refunds/chargebacks) into idempotent ACH batches. When a **chargeback** arrives, a reversal ledger entry moves funds from `merchant` to a `disputed_holds` account while emitting an evidence-collection workflow.

## 3. Worked Numerical / Trace Example

```text
Traffic:            1M txns/day = ~11.6 avg TPS; 100 sustained TPS; 10,000 peak TPS (Black Friday)
Peak DB write rate: 10,000 TPS x ~500 B/txn = 5 MB/s (well within single-primary PostgreSQL + partitioning)
Idempotency cache:  1M daily txns x 250 B (36 B key + 214 B response) = ~250 MB per 24 h window;
                    worst case, a full day at 10,000 TPS = 864M x 250 B = ~216 GB, so size for bursts, not averages, or evict by TTL
Latency budget:     100 ms (edge + fraud check) + 500-1,500 ms (PSP card network auth) + 50 ms (PG ACID commit) = ~1.7s P50, ~2.7s P95 (< 3s SLA)
7-year storage:     365M txns/yr x 500 B = ~183 GB/yr -> ~1.3 TB (7 yrs); + 5 audit events/txn x 300 B = ~550 GB/yr (~3.85 TB 7 yrs)
Fraud scoring:      100M users x 500 B feature vector = 50 GB Redis; 10,000 TPS x 10 ms inference = 100 CPU cores
```

**Trace of a \$99.00 payment under a mid-flight network timeout:**

1. Checkout sends `POST /api/v1/payments` with `Idempotency-Key: k-771`, `amount_cents: 9900`, `payment_method_id: pm_visa_1`.
2. Payment API runs Redis `SET idempotency:m123:k-771 "IN_FLIGHT" NX EX 30` -> acquires lock. Inserts `payments` row (`pay_xyz`, `status='pending'`) in PostgreSQL.
3. Payment API calls Stripe with `Stripe-Idempotency-Key: pay_xyz`. Stripe authorizes and captures \$99.00 (fee \$3.16 = 2.9% + \$0.30), but the HTTP response drops on a gateway timeout after 2.5 seconds.
4. Checkout retries the exact same request with `Idempotency-Key: k-771` after 500 ms.
5. If the first worker already wrote the result, Redis returns the cached `201` response immediately. If the first worker crashed before caching, the retry sees `payments.status = 'pending'` for `(m123, k-771)`, queries Stripe with `pay_xyz` (or re-sends `Stripe-Idempotency-Key: pay_xyz`), receives Stripe's cached `succeeded` charge `ch_901`, atomically commits `status='succeeded'`, writes four balanced `ledger_entries` (`customer:-9900`, `merchant:+9900`, `merchant:-316`, `psp_fees:+316`), and inserts the `outbox_events` row. Total charged to customer: **\$99.00** (zero double-charge; ledger net sum = `0`).

## 4. Minimal Code / Schema / Execution Pattern

```http
POST /api/v1/payments
Headers: Idempotency-Key: 550e8400-e29b-41d4-a716-446655440000
Body: { "merchant_id": "m123", "customer_id": "c456", "payment_method_id": "pm_visa_1", "amount_cents": 9900, "currency": "USD" }
Response 201: { "payment_id": "pay_xyz", "status": "succeeded", "amount_cents": 9900 }
Response 409: { "error": "request_in_flight", "retry_after_ms": 500 }

POST /api/v1/payments/{payment_id}/refund
Body: { "amount_cents": 9900, "reason": "customer_request" }
Response 202: { "refund_id": "re_123", "status": "pending" }
```

```sql
CREATE TABLE payments (
    payment_id       TEXT PRIMARY KEY,
    merchant_id      TEXT NOT NULL,
    customer_id      TEXT NOT NULL,
    amount_cents     BIGINT NOT NULL CHECK (amount_cents > 0),
    currency         CHAR(3) NOT NULL,
    status           TEXT NOT NULL CHECK (status IN ('pending', 'authorized', 'succeeded', 'failed')),
    idempotency_key  TEXT NOT NULL,
    psp_charge_id    TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (merchant_id, idempotency_key)
);

CREATE TABLE ledger_entries (
    entry_id         BIGSERIAL PRIMARY KEY,
    tx_group_id      TEXT NOT NULL,
    account_id       TEXT NOT NULL,
    delta_cents      BIGINT NOT NULL CHECK (delta_cents <> 0),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE outbox_events (
    event_id         TEXT PRIMARY KEY,
    aggregate_id     TEXT NOT NULL,
    topic            TEXT NOT NULL,
    payload_json     JSONB NOT NULL,
    published_at     TIMESTAMPTZ
);
```

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class LedgerEntry:
    tx_group_id: str
    account_id: str
    delta_cents: int


class DoubleEntryLedger:
    """Append-only double-entry ledger enforcing zero-sum invariants."""

    def __init__(self) -> None:
        self.entries: list[LedgerEntry] = []

    def post_transfer(self, tx_group_id: str, legs: list[tuple[str, int]]) -> None:
        if not legs or sum(delta for _, delta in legs) != 0:
            raise ValueError(f"Unbalanced transaction {tx_group_id}: sum must equal 0")
        for account_id, delta in legs:
            if delta == 0:
                raise ValueError("Zero-value ledger leg is invalid")
            self.entries.append(LedgerEntry(tx_group_id, account_id, delta))

    def balance(self, account_id: str) -> int:
        return sum(e.delta_cents for e in self.entries if e.account_id == account_id)


def reconcile_settlements(
    psp_rows: dict[str, int],
    internal_rows: dict[str, int],
) -> list[tuple[str, str, Optional[int], Optional[int]]]:
    """Compare PSP settlement amounts against internal captured charges."""
    discrepancies: list[tuple[str, str, Optional[int], Optional[int]]] = []
    for psp_id in sorted(set(psp_rows) | set(internal_rows)):
        psp_amt = psp_rows.get(psp_id)
        our_amt = internal_rows.get(psp_id)
        if our_amt is None:
            discrepancies.append(("missing_in_our_db", psp_id, psp_amt, None))
        elif psp_amt is None:
            discrepancies.append(("missing_in_psp", psp_id, None, our_amt))
        elif psp_amt != our_amt:
            discrepancies.append(("amount_mismatch", psp_id, psp_amt, our_amt))
    return discrepancies


if __name__ == "__main__":
    ledger = DoubleEntryLedger()
    ledger.post_transfer("pay_xyz", [("customer:c456", -9900), ("merchant:m123", 9900)])
    ledger.post_transfer("fee_xyz", [("merchant:m123", -316), ("psp_fees", 316)])
    assert ledger.balance("merchant:m123") == 9584
    diffs = reconcile_settlements({"ch_1": 9900, "ch_2": 5000}, {"ch_1": 9900, "ch_2": 4900})
    assert diffs == [("amount_mismatch", "ch_2", 5000, 4900)]
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Double-charge on retry | Customer billed twice for one order | Retry after timeout lacked PSP-level idempotency key | Thread deterministic `payment_id` as `Stripe-Idempotency-Key`; query PSP status on ambiguous timeout |
| Concurrent duplicate submit | Race creates two `payments` rows | Check-then-insert without atomic lock | Redis `SET NX` in-flight guard + DB `UNIQUE(merchant_id, idempotency_key)` |
| Lost-update balance drift | Merchant balance mismatches sum of orders | Mutable `UPDATE balance = balance + X` row | Append-only double-entry ledger (`SUM(delta_cents)`) with zero-sum check |
| Orphaned DB state vs Kafka | Payment succeeded, webhook never fired | Dual write between PostgreSQL and Kafka failed mid-way | Transactional outbox table + CDC relay |
| PSP `503` outage | Checkout fails during PSP brownout | Synchronous blocking retry exhausts API threads | Short bounded retry (200 ms), then enqueue to `payment-retry` Kafka topic and return `pending` |
| Webhook delivery failure | Merchant misses asynchronous confirmation | Merchant endpoint down or slow | Exponential backoff retries with HMAC signature + polling fallback |
| Ledger vs PSP divergence | Daily settlement doesn't match internal totals | Dropped webhook, chargeback, or fee schedule change | Nightly automated CSV reconciliation + offsetting adjustment entries |

**What breaks first in practice:** external PSP latency tails and ambiguous network timeouts (not PostgreSQL throughput, since 10,000 TPS is well below PostgreSQL's ceiling). Without fast `SET NX` idempotency guards, a 2-second PSP slowdown triggers client retries that pile up threads and cause cascading double-charges.

## 6. Interview Angles

**[Easy] What is an idempotency key, why is double-entry accounting required, and how does tokenization protect card data?**
An idempotency key is a client-generated UUID tied to a single payment *intent* so retries return the original outcome instead of charging twice. Double-entry accounting records balanced debit and credit rows in an append-only ledger so balances are auditable and arithmetic errors cannot hide. Tokenization submits card numbers directly from the browser iframe to the PSP, leaving your backend with only an opaque token so raw PANs never enter your database.
**Cross-questions to expect:** What HTTP status code do you return when two identical requests arrive concurrently? Why can't you simply `UPDATE` a `balance` column?
**Trap:** Generating a fresh idempotency key inside the retry loop on the server instead of accepting one stable key from the client.

**[Medium] Walk through preventing double-charges end-to-end when the PSP times out, and how you avoid dual-write bugs with Kafka.**
Check Redis `SET idempotency:{key} "IN_FLIGHT" NX EX 30` (backed by DB `UNIQUE(merchant_id, idempotency_key)`), persist `payments` as `pending`, and pass `payment_id` as the PSP's `Idempotency-Key`. On timeout, never blindly create a new charge—query the PSP or retry with the *same* PSP key. Once confirmed, commit the payment status, balanced `ledger_entries`, and an `outbox_events` row in one PostgreSQL transaction so CDC publishes to Kafka reliably.
**Cross-questions to expect:** Why does Redis `SET NX` alone fail as a complete durability guarantee? When do you use auth-then-capture instead of single-step charge?
**Trap:** Assuming your ingress Redis dedup protects against crashes *between* the PSP call and your DB commit without threading the key downstream to the PSP.

**[Hard] Design multi-PSP failover, ACH merchant payouts with chargebacks, and automated reconciliation at 10,000 TPS.**
Front the payment core with a PSP router (circuit-breaking on `5xx`/latency per card network/region) while keeping the internal `payment_id` and ledger schema PSP-agnostic; fall back to `payment-retry` async queues for transient `503`s. Model payouts via a clearing/settlement window (holding a rolling reserve against settled balances) and execute bank transfers via idempotent ACH batch files; handle chargebacks as immutable debit-to-hold ledger transfers triggered by PSP dispute webhooks. Run a nightly reconciliation pipeline comparing internal charges, ledger fees, and PSP settlement reports, flagging mismatches and auto-replaying missing webhooks.
**Cross-questions to expect:** How do you reconcile transactions that cross midnight UTC between your DB and the PSP settlement cutoff? How do you prevent a payout worker crash from double-wiring money?
**Trap:** Treating PCI compliance as "encrypting the card column in Postgres" rather than eliminating PAN possession via hosted tokenization and isolated VPCs.

## 7. Takeaways & Connections

- Idempotency must be **end-to-end**: ingress `SET NX` + DB unique constraint + downstream PSP `Idempotency-Key`, keyed by caller intent.
- Money lives in an **append-only double-entry ledger** where every transaction sums to zero and corrections are offsetting entries.
- PCI compliance is **scope reduction**: hosted tokenization keeps raw PANs off your servers entirely.
- Never trust a single source of truth: commit events via the transactional outbox and reconcile nightly against PSP settlement reports.

Related: [Outbox Pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md), [Change Data Capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md), [Saga Pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md), [Two-Phase Commit](../../09-patterns/01-data-consistency/02-two-phase-commit.md), [Distributed Locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), [Security](../../01-foundations/04-security/01-security.md), [E-Commerce Platform](../02-medium/e-commerce-platform.md), [Fraud Detection (ML system)](../04-ml-systems/05-fraud-detection.md), [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [Circuit Breaker](../../02-building-blocks/02-performance/03-circuit-breaker.md), [Hotel Booking](hotel-booking.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
