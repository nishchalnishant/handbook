---
module: "System Design / Low-Level Design"
topic: "API Design for LLD"
subtopic: "REST contracts, HTTP idempotency keys, cursor pagination, and boundary DTOs"
prerequisites: ["01-clean-architecture.md"]
difficulty: "medium"
tags: ["06-lld", "api", "rest", "idempotency", "pagination"]
status: "unread"
---

# API Design for LLD

```mermaid
sequenceDiagram
    participant C as "Client (Mobile App)"
    participant A as "API Gateway / Controller"
    participant S as "Idempotency Store (Redis / DB)"
    participant P as "PaymentService (Core)"
    C->>A: "POST /payments (Idempotency-Key: abc-123)"
    A->>S: "Acquire key abc-123 + payload hash"
    S-->>A: "New key (IN_PROGRESS)"
    A->>P: "charge(order 9876, 150.00)"
    P-->>A: "PaymentSucceeded (201 Created)"
    A->>S: "Save response 201 for abc-123"
    A--xC: "Network timeout (response dropped!)"
    C->>A: "Retry POST /payments (Idempotency-Key: abc-123)"
    A->>S: "Lookup key abc-123 + verify hash"
    S-->>A: "Cached 201 Created"
    A-->>C: "Return cached 201 Created (No double charge!)"
```

## 1. The Problem & Intuition

The [Clean Architecture](01-clean-architecture.md) lesson put a controller on the outside of the core; this lesson designs what that controller exposes. The system-level view (gateways, versioning across teams, rate limits) is in [API Design and Contracts](../../02-building-blocks/05-composition/02-api-design-contracts.md). In senior LLD interviews, once your class diagram (`ParkingLot`, `Ticket`, `PaymentService`) is on the board, the interviewer shifts to the boundary: *"How does a client call this over HTTP?"* Naive designs run into four predictable failures:

1. **RPC-style URLs.** Endpoints like `POST /createBooking`, `GET /getUser?id=123`, or `POST /deleteTicket` treat HTTP as a tunnel for method names, losing uniform caching, status codes, and REST conventions.
2. **Over-nested hierarchies.** Paths like `GET /users/123/bookings/456/tickets/789` tie your public URL forever to your internal data model and become unreadable.
3. **Duplicate charges on retry.** A mobile client sends `POST /payments`, the server charges the card, and the HTTP response drops in a tunnel. The client retries `POST /payments`—charging the customer twice.
4. **Unbounded lists & offset collapse.** `GET /users/123/transactions` without pagination returns 500,000 rows and OOMs the server; naive `?offset=500000&limit=50` scans half a million rows and skips or duplicates items when new rows arrive.

The guiding principle is to design **resource-oriented, stateless HTTP contracts** backed by explicit **boundary DTOs** (never leaking internal entities), **idempotency keys** for non-idempotent mutations, and **cursor pagination** for growing collections.

## 2. First-Principles Mechanics

### Resource Naming, Nesting, and HTTP Methods

- **Nouns, plural, lowercase, kebab-case:** `POST /bookings`, `GET /users/123`, `GET /parking-lots/{lotId}/tickets`.
- **Max 2 levels of nesting:** show direct ownership (`/users/123/bookings`), then flatten deeper children to top-level resources (`/tickets/789`) when the child has a globally unique ID.
- **Custom action sub-resources:** when a business transition does not map cleanly to `PATCH` (e.g., computing fees, releasing a spot, and capturing payment atomically), use a clear action noun/verb endpoint such as `POST /parking-lots/{lotId}/tickets/{ticketId}/checkout`.

| HTTP Method | Safe (read-only)? | Idempotent (repeating N times = same state)? | Typical LLD usage & status code |
|---|---|---|---|
| `GET` | Yes | Yes | Fetch resource/list (`200 OK`, `404 Not Found`) |
| `POST` | No | **No** (unless `Idempotency-Key` used) | Create resource (`201 Created`) or trigger action (`200`/`202`) |
| `PUT` | No | Yes | Full replacement of a known resource ID (`200 OK` / `201`) |
| `PATCH` | No | Not strictly (depends on op, e.g., increment vs set) | Partial update (`200 OK`) |
| `DELETE` | No | Yes | Remove/cancel resource (`204 No Content` / `200 OK`) |

### Idempotency Keys for `POST` Mutations

Because `POST` is not idempotent by HTTP specification, payment, ATM, and booking endpoints require the client to send a unique `Idempotency-Key` header (usually a UUIDv4 generated once per user checkout attempt). On receipt, the server:
1. Hashes the request body + path (`payload_hash`).
2. Attempts an atomic insert/lock on `(client_id, idempotency_key)` with status `IN_PROGRESS`.
3. If the key already exists:
   - If `payload_hash` differs $\rightarrow$ return `422 Unprocessable Entity` / `409 Conflict` (prevents accidental reuse of a key for a different order).
   - If status is `IN_PROGRESS` $\rightarrow$ return `409 Conflict` (concurrent retry while first call is still running).
   - If status is `COMPLETED` $\rightarrow$ return the stored status code and JSON body without re-executing domain logic.

### Pagination: Offset/Limit vs. Cursor (Keyset)

| Dimension | Offset / Limit (`?offset=100&limit=50`) | Cursor / Keyset (`?after=cur123&limit=50`) |
|---|---|---|
| Query mechanism | Scans and discards `offset` rows before returning `limit` | Indexed B-tree seek (`WHERE (ts, id) < (?, ?) LIMIT 50`) |
| Deep-page latency | $O(\text{offset} + \text{limit})$ — degrades linearly | **$O(\log N + \text{limit})$ — constant across pages** |
| Live inserts/deletes | **Drift** (items shift across pages, causing duplicates/skips) | **Stable** (anchored to last seen item's key) |
| Arbitrary page jump ("Page 47") | Supported | Not supported (sequential `next_cursor` only) |
| Best used for | Small, mostly static admin tables | Infinite scroll, transaction ledgers, activity feeds |

### Errors, versioning and conditional updates

Clients write code against your error shape, so fix it once: a stable envelope such as `{"error": {"code": "SEAT_UNAVAILABLE", "message": "...", "details": [...]}}` with a machine-readable `code`, and a status that matches the class of failure (`400` malformed, `401/403` auth, `404` missing, `409` state conflict, `422` semantically invalid, `429` rate limited with `Retry-After`, `5xx` yours). Business failures that the client can fix should never be `500`.

Version in the URL prefix (`/v1/...`) for public APIs because it is visible in logs and trivial to route at the gateway. Within a version, only make additive changes (new optional fields, new endpoints); renaming or removing a field is a `v2`. Clients must ignore unknown fields.

`PUT`/`PATCH` on a resource edited by several users loses updates unless the API carries a precondition. Return an `ETag` (a hash or the row `version`) on `GET`, require `If-Match: <etag>` on writes, and answer `412 Precondition Failed` on mismatch. This is the HTTP face of the optimistic locking described in [Database Schema Design for LLD](03-database-schema-design.md). For work longer than a request timeout (report generation, bulk import), return `202 Accepted` with a `Location` header pointing to a status resource, instead of holding the connection open.

### REST vs. GraphQL in LLD

Default to **REST + JSON** in LLD interviews: HTTP status codes, caching, rate limiting, and OpenAPI contracts are straightforward. Mention **GraphQL** only when a single screen aggregates deeply nested heterogeneous entities across multiple mobile clients with strict bandwidth limits (avoiding under-fetching/over-fetching), while noting that GraphQL loses standard HTTP URL caching and requires query-depth limiting.

## 3. Worked Numerical / Trace Example

### Trace 1: `Idempotency-Key` across 3 requests

Suppose a user checks out order `9876` for `150.00`:

| Attempt | Request | Store state before | Action taken | Response | Charges incurred |
|---|---|---|---|---|---|
| 1 ($t=0\text{ s}$) | `POST /payments`, `Key: abc-123-xyz`, `amount: 150.00` | Key absent | Inserts `(abc-123-xyz, hash1, IN_PROGRESS)`, charges card, stores `201` | `201 Created` (dropped on network) | **1** |
| 2 ($t=2\text{ s}$) | Retry: `Key: abc-123-xyz`, `amount: 150.00` | `(hash1, COMPLETED, 201)` | `hash1 == hash1` $\rightarrow$ returns cached `201` | `201 Created` (cached) | **0** (total still 1) |
| 3 ($t=5\text{ s}$) | Buggy client reuses `Key: abc-123-xyz`, `amount: 200.00` | `(hash1, COMPLETED, 201)` | `hash2 != hash1` $\rightarrow$ rejects mismatch | `422 Unprocessable Entity` | **0** |

### Trace 2: Offset vs. Cursor cost at 10,000,000 rows (`limit=50`)

- **Offset (`?offset=5000000&limit=50`):** Database reads and discards **5,000,050** index entries before returning 50 rows (~500–2,000 ms depending on buffer cache), and a single new transaction inserted at the top shifts every offset by 1, duplicating the 50th row on the next page.
- **Cursor (`?after=eyJ0cyI6...&limit=50`):** Base64-decoded cursor `(created_at='2026-06-01T10:00:00Z', id=4999999)` seeks directly in the `(created_at DESC, id DESC)` composite index, touching only **50 rows** (~1–2 ms) with zero drift.

## 4. Minimal Code / Config / Execution Pattern

### HTTP Contract: Parking Lot API

```http
### 1. Park Vehicle (Entry)
POST /parking-lots/LOT-1/tickets
Idempotency-Key: 9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d
Content-Type: application/json

{
    "licensePlate": "XYZ123",
    "vehicleType": "CAR"
}

### Response: 201 Created
{
    "ticketId": "T-999",
    "spotId": "A1",
    "entryTime": "2026-06-01T09:30:00Z"
}

### 2. Unpark & Pay (Exit / Checkout Action)
POST /parking-lots/LOT-1/tickets/T-999/checkout
Idempotency-Key: 4f2e1a90-8c3b-4d11-a001-9e1234567890
Content-Type: application/json

{
    "paymentMethod": "CARD"
}

### Response: 200 OK
{
    "ticketId": "T-999",
    "fee": 15.00,
    "currency": "USD",
    "status": "PAID",
    "exitTime": "2026-06-01T12:30:00Z"
}
```

### SQL: the atomic idempotency record

The in-memory dict below is only a model. In production the atomicity comes from a unique constraint, so two retries 10 ms apart cannot both pass:

```sql
CREATE TABLE idempotency_keys (
    client_id       VARCHAR(64)  NOT NULL,
    idem_key        VARCHAR(128) NOT NULL,
    request_hash    CHAR(64)     NOT NULL,
    status          VARCHAR(16)  NOT NULL,        -- IN_PROGRESS | COMPLETED
    response_code   INT,
    response_body   JSONB,
    created_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (client_id, idem_key)
);

-- Winner gets 1 row; losers get 0 rows and read the existing record
INSERT INTO idempotency_keys (client_id, idem_key, request_hash, status)
VALUES ('mobile-app', 'abc-123-xyz', :hash, 'IN_PROGRESS')
ON CONFLICT (client_id, idem_key) DO NOTHING;

-- Janitor: keys older than the retry window are safe to drop
DELETE FROM idempotency_keys WHERE created_at < NOW() - INTERVAL '24 hours';
```

### Java: boundary DTOs mapped in the inbound adapter

```java
import java.time.Instant;

// Wire contract: versioned, no internal fields
record TicketResponse(String ticketId, String spotId, Instant entryTime) {}
record ParkRequest(String licensePlate, String vehicleType) {}

// Domain object stays free of JSON annotations
class Ticket {
    final String id; final String spotId; final Instant entry; final String internalAuditNote;
    Ticket(String id, String spotId, Instant entry, String note) {
        this.id = id; this.spotId = spotId; this.entry = entry; this.internalAuditNote = note;
    }
}

final class TicketMapper {
    static TicketResponse toResponse(Ticket t) {
        return new TicketResponse(t.id, t.spotId, t.entry);   // internalAuditNote never leaves
    }
}
```

### Python 3.9: Idempotent Payment Handler + Cursor Pagination

```python
import base64
import hashlib
import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class HttpResponse:
    status: int
    body: Dict[str, Any]


class IdempotencyConflict(Exception):
    pass


class PaymentApiHandler:
    def __init__(self) -> None:
        # Maps key -> (state, payload_hash, cached_response)
        self._idempotency: Dict[str, Tuple[str, str, Optional[HttpResponse]]] = {}
        self.charge_count = 0

    def post_payment(self, key: str, payload: Dict[str, Any]) -> HttpResponse:
        if not key:
            return HttpResponse(400, {"error": "Idempotency-Key header is required"})

        canonical = json.dumps(payload, sort_keys=True).encode("utf-8")
        req_hash = hashlib.sha256(canonical).hexdigest()

        existing = self._idempotency.get(key)
        if existing is not None:
            state, saved_hash, cached = existing
            if saved_hash != req_hash:
                return HttpResponse(422, {"error": "Idempotency-Key reused with different payload"})
            if state == "IN_PROGRESS":
                return HttpResponse(409, {"error": "Request with this key is still in progress"})
            assert cached is not None
            return cached

        self._idempotency[key] = ("IN_PROGRESS", req_hash, None)
        # Execute core domain payment once
        self.charge_count += 1
        resp = HttpResponse(
            201,
            {"paymentId": f"PAY-{self.charge_count}", "orderId": payload["orderId"], "amount": payload["amount"]},
        )
        self._idempotency[key] = ("COMPLETED", req_hash, resp)
        return resp


def paginate_cursor(rows: List[Tuple[str, int, str]], after: Optional[str], limit: int) -> Dict[str, Any]:
    """rows sorted descending by (created_at, id)."""
    start_idx = 0
    if after is not None:
        raw = base64.urlsafe_b64decode(after.encode("ascii")).decode("utf-8")
        last_ts, last_id_str = raw.split("|", 1)
        last_key = (last_ts, int(last_id_str))
        while start_idx < len(rows) and (rows[start_idx][0], rows[start_idx][1]) >= last_key:
            start_idx += 1

    page = rows[start_idx : start_idx + limit]
    next_cursor: Optional[str] = None
    if start_idx + limit < len(rows) and page:
        tail = page[-1]
        next_cursor = base64.urlsafe_b64encode(f"{tail[0]}|{tail[1]}".encode("utf-8")).decode("ascii")

    return {
        "items": [{"created_at": r[0], "id": r[1], "amount": r[2]} for r in page],
        "next_cursor": next_cursor,
    }


api = PaymentApiHandler()
r1 = api.post_payment("abc-123-xyz", {"orderId": "9876", "amount": 150.00})
r2 = api.post_payment("abc-123-xyz", {"orderId": "9876", "amount": 150.00})
assert r1 == r2 and api.charge_count == 1
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Missing `Idempotency-Key` on `POST` | Customer charged twice on mobile retry | Network drop triggers automatic client retry on non-idempotent `POST` | Require `Idempotency-Key` header, store `(key, hash, response)` atomically with TTL (e.g., 24 h) |
| Key reuse without payload hash check | Wrong order returns cached receipt of an earlier payment | Idempotency store keys only on header string | Hash request method + path + canonical body; return `422` on mismatch |
| Concurrent retry race | Two retries arrive 10 ms apart; both see key missing | Checking idempotency table without row lock / `INSERT ... ON CONFLICT` | Insert `IN_PROGRESS` atomically with unique constraint; return `409` while active |
| Deep `OFFSET` pagination | DB CPU hits 100% when scrapers or users jump to page 10,000 | Linear index scan discarding `offset` rows | Use keyset/cursor pagination on an indexed unique `(created_at, id)` tuple |
| Unbounded list endpoints | `GET /transactions` returns 200 MB JSON and triggers OOM | No default/max `limit` enforced | Enforce default `limit=20`, hard cap `max_limit=100`, always return pagination envelope |
| Lost update on concurrent `PUT` | Second editor silently overwrites the first | No precondition on writes | `ETag` on `GET`, `If-Match` on write, `412` on mismatch |
| Domain entities exposed as API JSON | Internal fields (`passwordHash`, `internalVersion`) leak or break clients on refactor | Returning ORM/Domain objects directly from controllers | Map explicitly to versioned Boundary DTOs (`/v1/...`) inside the Inbound Adapter |

**What breaks first in practice:** Unbounded list endpoints and non-atomic idempotency checks. Under normal traffic everything looks fine; the first time a client loops without a `limit` cap or double-taps "Pay" inside 30 ms, unbounded queries saturate worker threads or two concurrent threads both miss the non-atomic idempotency lookup and charge the card twice.

## 6. Interview Angles

**[Easy] Why use `POST /bookings` instead of `POST /createBooking`, and why is `POST /tickets/{id}/checkout` okay?**
REST treats URLs as **resources** (nouns) and HTTP methods as **actions** (`POST` creates, `GET` reads, `DELETE` removes), so `/createBooking` duplicates the verb already expressed by `POST`. When a domain operation is a multi-step state transition or workflow (like unparking, calculating fees, freeing a spot, and settling payment), a sub-resource action path like `POST /parking-lots/{lotId}/tickets/{ticketId}/checkout` clearly models the business process without forcing awkward `PATCH` semantics.

**Cross-questions:** What is the difference between `PUT` and `PATCH`? When do you return `201 Created` vs `200 OK` vs `202 Accepted`?
**Trap:** Over-nesting URLs 4 levels deep (`/lots/1/floors/2/spots/3/tickets/4`)—if `ticketId` is unique, address it cleanly at `/parking-lots/{lotId}/tickets/{ticketId}` or `/tickets/{ticketId}`.

**[Medium] Walk through how you make `POST /payments` safe against network retries and concurrent double-clicks.**
Require an `Idempotency-Key` UUID header from the client. On the server, atomically `INSERT` `(idempotency_key, request_hash, status='IN_PROGRESS')` inside the DB or Redis (`SET NX`). If the insert succeeds, execute the payment, save the HTTP status + JSON response, and mark `COMPLETED` with a 24-hour TTL. If the key already exists with a different `request_hash`, return `422`; if `IN_PROGRESS`, return `409`; if `COMPLETED`, replay the saved response immediately without hitting the payment gateway.

**Cross-questions:** What happens if the server crashes *after* calling Stripe but *before* marking `COMPLETED` in the idempotency store? (Forward the idempotency key to Stripe as well!)
**Trap:** Storing idempotency keys in a local `HashMap` on one app instance—load-balanced retries land on another server and still double-charge.

**[Hard] Design cursor pagination for a live activity feed or ledger where multiple items can share the exact same `created_at` timestamp.**
If you paginate using `WHERE created_at < last_ts LIMIT 50` alone, rows sharing `last_ts` across a page boundary will be silently skipped. Use a **strictly total-ordered composite cursor** `(created_at, id)` backed by a composite index `(user_id, created_at DESC, id DESC)`: `WHERE (created_at, id) < (:last_ts, :last_id) ORDER BY created_at DESC, id DESC LIMIT 50`. Encode `(last_ts, last_id)` as an opaque Base64 cursor so clients cannot couple to internal sort columns.

**Cross-questions:** How do you know whether `has_more` is `true` without running an expensive `SELECT COUNT(*)`? (Fetch `limit + 1` rows, return `limit`, and set `has_more = len(rows) > limit`.)
**Trap:** Running `COUNT(*)` on every paginated response—on 50M rows, `COUNT(*)` dominates latency even when the page query itself takes 1 ms.

## 7. Takeaways & Connections

- Model APIs as **plural nouns** (`<= 2` nesting levels), use standard HTTP methods/status codes, and wrap complex state transitions in explicit action sub-resources (`/checkout`).
- Protect every non-idempotent financial or booking `POST` with an **`Idempotency-Key` + payload hash + atomic `IN_PROGRESS` lock**.
- Enforce hard page limits and use **composite cursor pagination `(created_at, id)`** for growing or live-updating datasets.
- Map transport payloads to **Boundary DTOs** in the Inbound Adapter so internal domain refactors never break public API clients.
- System-level companions: [API Design and Contracts](../../02-building-blocks/05-composition/02-api-design-contracts.md), [API Gateway](../../02-building-blocks/01-networking/03-api-gateway.md), [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [Rate Limiting](../../02-building-blocks/02-performance/02-rate-limiting.md).
- Related architecture & templates: [Clean Architecture in LLD](01-clean-architecture.md), [Database Schema Design for LLD](03-database-schema-design.md), [Architecture & Data Overview](README.md), [API Design Template](../../07-interview-templates/01-frameworks/03-api-design-template.md).
- Applied in: [Design a Parking Lot](../06-problems/01-core-problems/01-design-parking-lot.md), [Design an ATM](../06-problems/02-frequent-problems/12-design-atm.md), [Design BookMyShow](../06-problems/02-frequent-problems/06-design-bookmyshow.md).
