---
module: "System Design / Patterns"
topic: "The Strangler Fig Pattern"
subtopic: "Incremental monolith migration: facade routing, shadow mode, canary cutover, and the six-step database split"
prerequisites: ["../01-data-consistency/01-outbox-pattern.md", "02-anti-patterns.md"]
difficulty: "intermediate"
tags: ["strangler-fig", "migration", "monolith", "microservices", "dual-write", "canary"]
status: "unread"
---

# The Strangler Fig Pattern

```mermaid
flowchart LR
    R["Request"] --> GW["Facade (API Gateway / Router)"]
    GW -->|"/users/*"| U["User Service (new)"]
    GW -->|"/orders/*"| O["Orders Service (new)"]
    GW -->|"everything else"| M["Monolith (shrinking)"]
    O --> ODB["Orders DB (own)"]
    M --> MDB["Monolith DB"]
```

## 1. The Problem & Intuition

A ten-year-old monolith with 5 million lines of code handles profiles, orders, inventory and email in one deployable. On Black Friday, Checkout gets 100x its normal traffic, but you cannot scale Checkout alone: you must scale the whole application 100x. Deploys are slow and risky, and every team blocks on the same release train.

The tempting fix is the **big-bang rewrite**: spend 18 months building microservices in secret and flip the switch on launch day. It almost always fails, because the old code encodes ten years of edge cases nobody wrote down, and you cannot validate a huge new system without real traffic or risk real traffic on a huge untested system. Meanwhile the business wanted features, and the old system kept changing under your feet.

The strangler fig vine takes the opposite route. It germinates on a host tree's branches, grows roots down and leaves up, and over years engulfs the host until the old tree rots away inside it. In software, you put a **facade** in front of the monolith, extract one capability at a time into a new service, repoint the facade, and delete the old code once the new path has proven itself. Each step is small, reversible, and exercised by real customers.

## 2. First-Principles Mechanics

### 2.1 The four phases

1. **Intercept:** place an API gateway or reverse proxy in front of the monolith. Initially it forwards 100% of traffic unchanged, which proves the facade itself adds no regression and gives you a routing control point.
2. **Extract:** build one new service owning one bounded context, alongside the monolith. Pick a high-value, low-risk module first (user profile, not payments), with clear domain boundaries.
3. **Route:** shift the facade from monolith to new service for that feature, gradually.
4. **Delete:** when the new path carries 100% for a stabilization period, remove the dead code and tables from the monolith.

Repeat until the monolith is hollow or small enough to leave alone.

### 2.2 De-risking traffic shifts

- **Shadow mode:** the facade sends each request to the monolith (served to the user) and also to the new service (response discarded). Compare responses, latency and errors offline. Writes must be suppressed or directed to a sandbox in shadow mode.
- **Canary:** serve a small slice from the new service: 1%, 10%, 50%, 100%, with a rollback at any step by changing one routing rule.
- Feature flags and header- or user-cohort-based routing give finer control than percentages alone.

### 2.3 The hard part: data

Routing is easy; data is the real migration. If the new Orders service still reads the monolith's database, you have built a **distributed monolith** (see [anti-patterns](02-anti-patterns.md)): same coupling, now with network hops and shared fate. The service must own its data. The six-step split:

1. **Create** a new, empty database for the Orders service.
2. **Dual-write:** the monolith writes each order to both the old and new database.
3. **Backfill:** copy historical rows in the background and verify counts and checksums; let the new store accumulate fresh data.
4. **Read cutover:** the new service reads from its own database while the monolith still writes. Monitor for divergence; rollback is a flag flip.
5. **Write cutover:** the new service becomes the sole writer; the monolith stops writing order data.
6. **Delete** the old order tables from the monolith database.

Application-level dual-write is fragile: two writes without a shared transaction can diverge when one fails. Prefer a [change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md) stream or the [outbox pattern](../01-data-consistency/01-outbox-pattern.md) to replicate old to new reliably, and reconcile continuously. Operations that used to be one local transaction may become a [saga](../01-data-consistency/03-saga-pattern.md) once data is split.

### 2.4 When to use it, and when not

Use when a module needs independent scaling (one module has 10x the load), teams want to ship without the monolith's release cycle, and each step must be reversible. Skip when the monolith is small (under about 50K lines) and maintainable, or its modules are so intertwined that no clear domain boundary exists; first modularize inside the monolith, then extract. Costs: long-lived dual systems, dual-write complexity, and an extra routing hop plus operational burden.

Real-world: Shopify extracted storefront rendering from its Rails monolith behind routing; Amazon evolved from a monolith into hundreds of services over years; Netflix moved from the DVD-rental monolith to streaming microservices incrementally.

## 3. Worked Numerical / Trace Example

Extract Orders. Monolith peaks at 2,000 orders/s; Orders DB currently holds 500 M rows.

**Canary schedule** with each stage held long enough to cover a daily peak:

| Day | Traffic to new service | Orders/s on new | Orders/s on monolith | Gate to proceed |
|---|---|---|---|---|
| 1 | Shadow only | 0 served (2,000 mirrored) | 2,000 | Response diff under 0.1% |
| 3 | 1% | 20 | 1,980 | Error rate no worse than baseline |
| 5 | 10% | 200 | 1,800 | p99 latency within 10% |
| 8 | 50% | 1,000 | 1,000 | Reconciliation shows zero drift |
| 12 | 100% | 2,000 | 0 | Hold 2 weeks before delete |

**Backfill:** copying 500 M rows at 20,000 rows/s takes 500,000,000 / 20,000 = 25,000 s, about 6.9 hours, throttled further to protect the production database (at 5,000 rows/s: 100,000 s, about 27.8 hours). Verification: compare per-day row counts and checksums between old and new; mismatches trigger re-copy of that day.

**Failure injected during replication (step 2).** The outbox relay that copies new orders to the Orders DB stalls for 10 minutes at 2,000 orders/s. That leaves 2,000 x 600 = 1.2 M orders missing from the new store. The monolith is still the writer of record, so customers see nothing wrong, but the reconciliation job reports per-day count drift and the read cutover is blocked. When the relay restarts it drains the backlog at its maximum rate; if that is 5,000 events/s against a steady inflow of 2,000, the net drain is 3,000/s and the 1.2 M backlog clears in 400 s (about 6.7 minutes). The cutover gate is "zero drift for 48 hours", so the stall costs two days of schedule, not data.

**Rollback at step 4 (read cutover):** the divergence monitor shows 3 orders in 1 M with stale status. Flip the read flag back; because the monolith is still the writer of record, nothing is lost. Fix the replication lag bug and retry.

## 4. Minimal Code / Config / Execution Pattern

Facade routing with weighted canary (NGINX):

```text
split_clients "${remote_addr}${uri}" $orders_backend {
    10%     orders_new;
    *       monolith;
}

upstream orders_new { server orders-svc:8080; }
upstream monolith   { server legacy-app:8080; }

server {
    listen 80;
    location /orders/ { proxy_pass http://$orders_backend; }
    location /        { proxy_pass http://monolith; }
}
```

Dual-write during migration (Python sketch; the new-store write is best effort, with a reconciler as the safety net):

```python
import logging

def save_order(order, old_db, new_db, outbox):
    with old_db.transaction() as tx:
        tx.insert("orders", order)               # source of truth until write cutover
        outbox.add(tx, topic="orders.replicate", payload=order)   # relay writes new_db

def reconcile(old_db, new_db, day):
    old = old_db.count_and_checksum("orders", day)
    new = new_db.count_and_checksum("orders", day)
    if old != new:
        logging.warning("drift on %s: %s vs %s", day, old, new)
        new_db.recopy("orders", day, source=old_db)
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Distributed monolith | New service dies when monolith DB dies | Service still reads monolith tables | Own database per service; finish the data split |
| Dual-write divergence | Old and new stores disagree | Two writes without shared transaction | Outbox/CDC replication plus reconciliation job |
| Shadow mode writes | Duplicate emails, charges | Side effects executed twice | Suppress or sandbox side effects in shadow |
| Facade as bottleneck | Added latency, single point of failure | One proxy in the path | Redundant gateways, health checks, minimal logic in facade |
| Unclear boundaries | Extracted service calls the monolith constantly | Cut across tightly coupled modules | Modularize inside the monolith first; extract along domain seams |
| Stalled migration | Two systems for years | No deletion discipline | Delete code at each step; track remaining traffic and LOC |
| Lost transactions | Cross-module invariants break | One ACID transaction became two stores | Introduce sagas or keep the pair together |

**What breaks first in practice:** the data split and the migration's tail. Routing is done in weeks; the last 20% of tightly coupled tables and the discipline to actually delete old code take years, and the organization lives with two systems in the meantime.

## 6. Interview Angles

**[Easy] We have a slow monolith. How would you migrate to microservices?**
Avoid a big-bang rewrite, which usually fails. Use the strangler fig: put an API gateway in front, pick one low-risk, high-value module (such as user profile), build it as a service beside the monolith, route only that traffic to it, and repeat. Real traffic validates each step and rollback is one routing change.

**Cross-questions to expect:** Which module first? How do you test before routing? What if the facade fails?
**Trap:** Proposing to freeze features for a year while rebuilding.

**[Medium] After extracting Orders, how do you migrate its data without downtime?**
Give Orders its own database or you have a distributed monolith. Create it, dual-write from the monolith (ideally via outbox or CDC rather than naive double writes), backfill history and verify, cut reads over, then cut writes over, and finally delete the old tables. Each step is reversible until the write cutover.

**Cross-questions to expect:** How do you detect drift? What happens to cross-table transactions? Why not a shared database permanently?
**Trap:** Dual-writing from application code with no reconciliation and calling it safe.

**[Hard] The monolith's modules are deeply intertwined and a team wants to start extracting immediately. Advise them.**
Extraction along unclear seams yields chatty services and a distributed monolith. First refactor into a modular monolith with enforced boundaries (separate packages, no cross-module table access, internal APIs), measure which module actually needs independent scaling or deployment, and extract that one. Use shadow mode to compare behavior, canary to shift traffic, and sagas for former transactions. If the monolith is under about 50K lines and healthy, do not extract at all.

**Cross-questions to expect:** How do you decide the first service? How do you handle shared reference data? How do you measure migration progress?
**Trap:** Equating microservices with success; the goal is independent deploy and scale, not service count.

## 7. Takeaways & Connections

- Never big-bang: facade first, extract one bounded context, shift traffic by shadow then canary, then delete.
- The database split is the real work: own the data, dual-write via [outbox](../01-data-consistency/01-outbox-pattern.md) or [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md), backfill, reconcile, cut reads then writes.
- Split transactions become [sagas](../01-data-consistency/03-saga-pattern.md); make steps idempotent ([retry and idempotency](../02-architecture-and-scaling/03-retry-and-idempotency.md)).
- Avoid the traps catalogued in [anti-patterns](02-anti-patterns.md), especially the distributed monolith and shared database.
- Related: [API gateway](../../02-building-blocks/01-networking/03-api-gateway.md) as the facade, [Payment System](../../05-hld-problems/03-hard/payment-system.md) and [E-Commerce Platform](../../05-hld-problems/02-medium/e-commerce-platform.md) for the target architectures these migrations end in.
- Related: [CQRS + event sourcing](../02-architecture-and-scaling/01-cqrs-event-sourcing.md), [Architecture by scale](../../07-interview-templates/02-cheat-sheets/04-architecture-by-scale.md).
