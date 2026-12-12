---
module: "System Design / HLD Problems"
topic: "Design an E-Commerce Platform (Amazon)"
subtopic: "Catalog search, inventory reservation, flash sales, saga-based checkout"
prerequisites: ["../../09-patterns/01-data-consistency/03-saga-pattern.md", "../../02-building-blocks/02-performance/01-caching-layer.md"]
difficulty: "intermediate"
tags: ["hld", "e-commerce", "inventory", "saga", "flash-sale", "elasticsearch", "redis"]
status: "unread"
---

# Design an E-Commerce Platform (Amazon)

```mermaid
flowchart LR
    C["Client"] --> CDN["CDN (images, static)"]
    C --> GW["API Gateway"]
    GW --> P["Product Service"]
    GW --> CART["Cart Service"]
    GW --> O["Order Service (saga)"]
    P --> ES["Elasticsearch"]
    P --> PG1["PostgreSQL (catalog)"]
    CART --> R1["Redis (carts)"]
    O --> INV["Inventory Service"]
    O --> PAY["Payment Service"]
    INV --> R2["Redis (hot stock counters)"]
    INV --> PG2["PostgreSQL (stock)"]
    O -->|"order events"| K["Kafka"]
    K --> F["Fulfillment"]
    K --> N["Notifications"]
```

**Asked at:** Amazon, Flipkart, Shopify, eBay. Difficulty: Medium.

## 1. The Problem & Intuition

The saga and caching ideas from the prerequisites meet here in one workflow. We are designing a marketplace where users browse and search a catalog, keep a cart, place orders, and track delivery, while sellers manage listings and stock. Three things make it harder than a CRUD app: overselling must never happen, a payment must never be charged twice, and traffic during Prime Day or Black Friday is roughly 100x normal.

### Requirements

**Functional**
1. Browse and search products by keyword, category, and filters (price, rating).
2. Real-time stock levels with no overselling.
3. Cart that persists across sessions.
4. Orders with a lifecycle: `PENDING -> CONFIRMED -> PROCESSING -> SHIPPED -> DELIVERED`, plus `PAYMENT_FAILED`, `CANCELLED`, `RETURN_REQUESTED -> RETURNED`.
5. Seller portal for listings, inventory, and orders.
6. Recommendations ("customers also bought").

**Non-functional**
- Scale: 100M users, 10M orders/day, 1B product views/day.
- Availability: 99.99% for browsing, 99.9% for checkout.
- Consistency: order placement is all-or-nothing, with no oversell and no double charge.
- Latency: search under 100 ms, checkout under 2 s at P99.
- Peak: 100x spike during flash sales.

### Why the naive design breaks

A single Postgres with one `products` table and `UPDATE stock = stock - 1` at checkout fails in three ways. First, checkout-time decrement means a user can fill a cart, see "in stock," and fail at payment; but decrementing on add-to-cart without expiry lets abandoned carts strand inventory forever. Second, a flash sale concentrates thousands of writers on one hot row; row locks serialize them, so throughput on that SKU is capped by lock hold time rather than hardware. Third, an order touches inventory, payment, and order records in different services, and a crash between steps leaves money taken with no order (or the reverse). The rest of the design is the fix for each of these.

## 2. First-Principles Mechanics

### Service split and data ownership

Product, Inventory, Cart, Order, and Payment are separate services, each owning its store. Inventory and Orders need ACID (PostgreSQL). Cart prefers availability and cheap TTL expiry (Redis hash, 30-day TTL; the cart is a convenience record, so keeping it out of the order database avoids polluting transactional storage). Catalog search is served from Elasticsearch, with PostgreSQL as source of truth.

### Two-phase stock: reserve, then commit

Separate the soft hold from the commit. On add-to-cart (or checkout start) increment `reserved_quantity` with a 30-minute TTL; on payment success decrement `quantity` and release the hold; on abandonment the TTL restores it. The guard `WHERE quantity - reserved_quantity >= :qty` makes the check and the write one atomic statement, so 0 rows affected means out of stock.

### Flash sales: move the semaphore to Redis

A single row can only be updated by one transaction at a time. If each holds the lock about 5 ms, that SKU tops out near 200 successful updates/s no matter how many app servers you add. A flash sale offers 11,500 attempts/s, so the lock queue grows without bound and P99 blows through the 2 s SLA. Redis executes commands serially in memory (about 0.1 ms each), so a Lua check-and-decrement acts as a distributed semaphore: only requests that win a unit proceed toward payment, and Postgres is updated asynchronously on confirmed purchase. During the window Redis is authoritative; afterwards a reconciliation job compares it with Postgres. This is acceptable because oversell-by-one is recoverable (cancel and refund) while a stalled checkout is not. If one Redis key is still too hot (a single key lives on one shard and tops out around 100K ops/s in practice), split the stock into N sub-counters (for 10,000 units and N=10, each holds 1,000 and a request hashes to one, trying a second on a miss); the cost is that the last few units can strand in the wrong bucket, so a sweeper rebalances once buckets run low. A Kafka queue in front of checkout smooths the thundering herd: users see "your order is queued" instead of a 503.

### Search and catalog sync

Elasticsearch holds one document per product (boosted multi-match on title, filters on category/price/availability, aggregations for facets, edge n-grams for typeahead). Postgres changes flow through CDC (Debezium reading the WAL into Kafka into an indexer), with a lag under 5 s; see [Change Data Capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md). Staleness cost differs per field: a stale description is invisible, a stale price is a trust and legal problem, so price updates take a direct Elasticsearch partial update around the pipeline. Images live in S3 behind a CDN, resized to thumbnail/detail/zoom on upload.

### Checkout as a saga

Two-phase commit would hold locks across a 300 ms+ payment call and make the payment processor a participant in your transaction. A saga instead commits each step locally and runs compensations on failure; see [Saga Pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md) and [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).

```text
Step 1  Reserve inventory      (compensation: release reservation)
Step 2  Charge payment         (compensation: refund)
Step 3  Create order           (compensation: cancel order, refund, release)
Step 4  Confirm reservation    (commit stock decrement)
```

Every step is idempotent. The payment service takes an idempotency key (`order_attempt_id`) with a `UNIQUE` constraint, so a double-click or retry returns the same charge. To publish events reliably with the state change, use the [Outbox Pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md).

| Concern | Choice | Why | Cost |
|---|---|---|---|
| Stock accounting | Reserve then commit | Abandoned carts self-heal via TTL | Extra column and expiry job |
| Flash-sale stock | Redis atomic counter | No row-lock contention | Redis is temporarily authoritative; needs reconcile |
| Cross-service order | Saga with compensations | No distributed locks | Eventual consistency, idempotency required |
| Search | Elasticsearch + CDC | Full-text and facets | Seconds of lag; price takes a fast lane |
| Cart | Redis hash with TTL | Cheap, available | Not durable like the order DB |

## 3. Worked Numerical / Trace Example

**Average load**
- Orders: 10M / 86,400 = about 115 orders/s. Each order does 3 DB writes (order row, inventory decrement, payment record), so about 345 writes/s: trivial for Postgres.
- Product views: 1B / 86,400 = about 11,574 reads/s.

**Flash-sale peak (100x)**
- Orders: 115 x 100 = 11,500/s, or 34,500 DB writes/s if all hit Postgres.
- Product page reads: 11,574 x 100 = about 1.16M/s. A page is about 2 KB metadata + 50 B stock + 1 KB review summary. Metadata changes less than hourly, so CDN absorbs about 99%; the origin sees about 11.6K/s. Stock counts cannot be cached at the CDN, so those 1.16M/s stock reads must be served from Redis, not Postgres.

**Why the single-row UPDATE fails.** Lock hold 5 ms means at most 1 / 0.005 = 200 commits/s on one SKU. Against 11,500 attempts/s, only 1.7% could ever succeed per second and the rest queue (Little's law: 11,500 x 0.005 = 57.5 transactions in flight even before queue growth), pushing latency to seconds. Redis `DECR` at about 1M ops/s would use only 11,500 / 1,000,000 = 1.15% of one instance.

**Storage**
- Stock in Redis: 10M SKUs x 3 warehouses x 50 B = 1.5 GB, fits one instance (replicated for failover).
- Orders: 10M/day x 365 x 500 B = 1.825 TB/yr (about 1.8 TB), partition by month or hash of `user_id`.
- Catalog: 10M SKUs x 5 KB = 50 GB in Postgres; search index at about 2 KB/doc = 20 GB, so a small Elasticsearch cluster with replicas.

**Trace: last unit, 1,000 buyers.** Redis counter = 1. Lua script runs serially: buyer 1 sees `1 >= 1`, decrements to 0, returns 1; buyers 2-1000 see 0 and return 0 immediately (sub-millisecond rejection). Buyer 1 proceeds to payment. If payment fails, the compensation does `INCRBY` to return the unit, and the next waiting buyer can win it.

## 4. Minimal Code / Config / Execution Pattern

### API

```http
GET  /api/v1/products?q=laptop&category=electronics&min_price=500&sort=rating&page=1
  200 { "products": [...], "total": 4820, "page": 1, "facets": { "brands": [...] } }

GET  /api/v1/products/{product_id}
  200 { "product_id": "p1", "title": "...", "price": 999, "in_stock": true }

POST /api/v1/cart/{user_id}/items        { "product_id": "p123", "quantity": 2 }
POST /api/v1/orders                      Idempotency-Key: <order_attempt_id>
  { "cart_id": "c789", "payment_token": "tok_abc", "shipping_address": {...} }
  201 { "order_id": "ord123", "status": "CONFIRMED", "estimated_delivery": "2026-07-03" }
GET  /api/v1/orders/{order_id}
  200 { "order_id": "ord123", "status": "SHIPPED", "tracking_number": "UPS1234" }
```

### Schema and atomic reservation

```sql
CREATE TABLE inventory (
  product_id        BIGINT NOT NULL,
  warehouse_id      INT    NOT NULL,
  quantity          INT    NOT NULL CHECK (quantity >= 0),
  reserved_quantity INT    NOT NULL DEFAULT 0 CHECK (reserved_quantity >= 0),
  PRIMARY KEY (product_id, warehouse_id)
);

CREATE TABLE orders (
  order_id        BIGINT PRIMARY KEY,
  user_id         BIGINT NOT NULL,
  status          TEXT   NOT NULL,
  total_cents     BIGINT NOT NULL,
  payment_id      TEXT,
  idempotency_key TEXT   NOT NULL UNIQUE,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_orders_user_time ON orders (user_id, created_at DESC);

-- Reserve: 0 rows updated means out of stock
UPDATE inventory
SET reserved_quantity = reserved_quantity + :qty
WHERE product_id = :pid AND warehouse_id = :wid
  AND quantity - reserved_quantity >= :qty;

-- Commit on payment success
UPDATE inventory
SET quantity = quantity - :qty, reserved_quantity = reserved_quantity - :qty
WHERE product_id = :pid AND warehouse_id = :wid;
```

### Redis flash-sale semaphore

```lua
-- KEYS[1] = stock:{sku}, ARGV[1] = qty
local count = tonumber(redis.call('GET', KEYS[1]))
if count and count >= tonumber(ARGV[1]) then
  redis.call('DECRBY', KEYS[1], ARGV[1])
  return 1
end
return 0
```

### Saga orchestrator sketch

```python
def place_order(order, inventory, payments, orders):
    if not inventory.reserve(order.items, ttl_s=1800):
        return "OUT_OF_STOCK"
    try:
        charge = payments.charge(order.token, order.total, idempotency_key=order.attempt_id)
    except Exception:
        inventory.release(order.items)
        return "PAYMENT_FAILED"
    try:
        orders.create(order, charge.id)
    except Exception:
        payments.refund(charge.id)
        inventory.release(order.items)
        return "FAILED"
    inventory.commit(order.items)
    return "CONFIRMED"
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Oversell | More orders than units | Check-then-write race, or Redis/DB drift | Atomic guarded UPDATE or Lua; reconcile Redis to DB; cancel and refund overflow |
| Stranded stock | Items show out of stock but warehouse is full | Reservations never released | TTL on holds plus a sweeper job |
| Double charge | Duplicate payment on retry or double-click | No idempotency | `UNIQUE(idempotency_key)`, pass key to the PSP |
| Paid but no order | Money taken, order missing | Crash between saga steps | Persisted saga state, outbox events, refund compensation |
| Hot-row stall | Checkout P99 in seconds on one SKU | Row-lock serialization | Redis counter in front, queue checkout via Kafka |
| Stale price | Customer charged a different price than shown | CDC lag on price field | Direct ES update for price; re-validate price at checkout |
| Redis loss during sale | Counter resets or vanishes | Failover with async replication | Rebuild from Postgres plus outstanding reservations; replicas |

**What breaks first in practice:** the hot SKU, not total throughput. Aggregate load is fine, but one flash-sale row (or one Redis key, which lives on one shard) concentrates everything. The second break is the seams between services: payment succeeded, order write failed. Expect to spend most of your engineering on compensations, idempotency, and reconciliation rather than on the happy path.

## 6. Interview Angles

**[Easy] How do you store a user's cart and why not in the order database?**
Redis hash keyed by user with a TTL (days to weeks). Carts are high-churn, low-value, and tolerate eventual consistency; keeping them out of the ACID order DB avoids write amplification there. Persist a price snapshot but re-check price at checkout.
**Cross-questions to expect:** What about guest carts merged on login? What if Redis is lost?
**Trap:** Saying the cart must be ACID. It needs availability and speed; the order is what must be consistent.

**[Medium] Two users try to buy the last item at the same moment. What happens?**
A guarded atomic statement (`WHERE quantity - reserved_quantity >= :qty`) lets only one succeed; the other sees 0 rows affected. Reserve on checkout start with a TTL, commit after payment, and release on failure or expiry.
**Cross-questions to expect:** Optimistic (version CAS) vs pessimistic (`SELECT FOR UPDATE`)? How long should the hold be?
**Trap:** Read-then-write in application code, which is a race.

**[Hard] Design the Prime Day flash sale: 1M concurrent users, 10K SKUs, stock gone in seconds.**
Serve static page data from CDN, stock counts from Redis. Use a Lua atomic decrement as the semaphore so losers are rejected in under 1 ms, and put winners through a Kafka-buffered checkout consumer paced to payment capacity. Postgres is updated asynchronously and reconciled after the window. Shard hot SKUs into N sub-counters (stock/N each) if one Redis key becomes the bottleneck.
**Cross-questions to expect:** What if Redis fails mid-sale? How do you handle winners who never pay (hold TTL, then return the unit)? Fairness and bot control (waiting room, rate limits)?
**Trap:** Scaling the Postgres row with bigger hardware. The limit is serialization on one row, not CPU.

**[Hard] Payment succeeded but order creation failed. What now?**
The saga's compensation refunds using the same idempotency key lineage and releases stock; better, persist saga state first and retry order creation, since the payment already succeeded. Use the outbox pattern so the state change and event publish are atomic, and a reconciler that scans payments without orders.
**Cross-questions to expect:** Why not 2PC? Orchestration vs choreography?
**Trap:** Retrying the charge instead of the order write.

## 7. Takeaways & Connections

- Separate reservation from commit; TTL holds make abandonment self-healing.
- Flash sales relocate the consistency boundary: Redis is the semaphore, Postgres is reconciled.
- Checkout is a saga with idempotent steps; idempotency keys are the price of admission.
- Tier propagation latency by the business cost of staleness per field (price vs description).
- Size from numbers: one-row lock time caps per-SKU throughput regardless of fleet size.

Related lessons: [Capacity estimator lab](../../labs/07_capacity_estimator.py), [Cache policies and stampede lab](../../labs/03_cache_policies_and_stampede.py), [Saga Pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md), [Outbox Pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md), [CQRS and Event Sourcing](../../09-patterns/02-architecture-and-scaling/01-cqrs-event-sourcing.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Circuit Breaker](../../02-building-blocks/02-performance/03-circuit-breaker.md), [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Payment System](../03-hard/payment-system.md), [Hotel Booking](../03-hard/hotel-booking.md), [Ticketmaster Seat Booking](../03-hard/ticketmaster-seat-booking.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
