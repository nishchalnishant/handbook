---
module: "System Design / Interview Templates"
topic: "API Design Template (Interview Reference)"
subtopic: "Protocol choice, resource modelling, cursor pagination, idempotency keys, versioning, status codes"
prerequisites: ["01-hld-template.md"]
difficulty: "intermediate"
tags: ["system-design", "interview-templates", "api-design", "pagination", "idempotency"]
status: "unread"
---

# API Design Template (Interview Reference)

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    participant D as Idempotency store
    C->>S: "POST /v1/payments (Idempotency-Key: k1)"
    S->>D: "lookup k1"
    D-->>S: "miss"
    S->>S: "charge card"
    S->>D: "store k1 -> response"
    S--xC: "response lost (network drop)"
    C->>S: "retry POST (Idempotency-Key: k1)"
    S->>D: "lookup k1"
    D-->>S: "hit: stored response"
    S-->>C: "201 (no second charge)"
```

## 1. The Problem & Intuition

When an interviewer says "design the APIs," they do not want a list of URLs. They want to see what you do about two realities of every networked system: result sets that are too large to return at once, and requests that can fail in ambiguous ways. A user with 10,000 tweets cannot receive them in one response. A user who taps "Pay \$50" and loses signal after the server charged the card but before the reply arrived will tap again, and without protection they are charged \$100. Everything in this template (pagination, idempotency, versioning, status codes) is a guard against one of those two realities, or against the third one: you cannot break clients that have not upgraded yet.

Use the template whenever the interview reaches the API phase of the [HLD framework](01-hld-template.md). Say the protocol first, then resources, then the three guards.

## 2. First-Principles Mechanics

### Protocol selection

Choose the protocol by who is on the other end, and say why.

| Protocol | Use when | Why |
|---|---|---|
| REST (HTTP + JSON) | Public APIs, websites, anything humans or third parties read | Universal tooling, cacheable GETs, easy to debug |
| gRPC (HTTP/2 + Protobuf) | Internal service-to-service calls | Binary encoding is compact and fast; typed contracts; streaming |
| GraphQL | Mobile or varied clients | Client asks for exactly the fields it needs, saving bytes and battery; cost is harder caching and query-cost control |
| WebSockets | Chat, live scores, collaborative editing | Persistent connection lets the server push; see [WebSockets and SSE](../../02-building-blocks/01-networking/06-websockets-sse.md) |

### Resource modelling

Use nouns in paths, plural collections, and HTTP methods for the verb. Good: `GET /api/v1/users`, `POST /api/v1/users`, `GET /api/v1/users/123/orders`. Bad: `POST /api/v1/createUser`, `GET /api/v1/getUserOrders?id=123`.

| Method | Semantics | Safe | Idempotent |
|---|---|---|---|
| GET | Read | yes | yes |
| POST | Create / non-idempotent action | no | no (unless you add an idempotency key) |
| PUT | Replace entirely | no | yes |
| PATCH | Partial update | no | not guaranteed |
| DELETE | Delete | no | yes |

State for each endpoint what goes in (path, query, body, headers) and what comes out (body and status codes). Authentication goes in a header (`Authorization: Bearer ...`); see [OAuth and JWT](../../01-foundations/04-security/02-oauth-jwt.md).

### Pagination: offset versus cursor

Offset pagination, `GET /tweets?offset=10000&limit=20`, forces the database to walk and discard 10,000 rows before returning 20, so latency grows with the page number, and results shift (duplicates or gaps) when rows are inserted between requests. Cursor pagination, `GET /tweets?cursor=tweet_id_9999&limit=20`, translates to `WHERE id < 9999 ORDER BY id DESC LIMIT 20`, which seeks directly into an index and costs the same on page 1 and page 500. The cursor is opaque to the client (typically an encoded last-seen key) and the response returns `next_cursor`. Always say you will use cursor pagination for infinite-scroll feeds; offset is acceptable only for small, bounded, jump-to-page-N admin tables.

### Idempotency

The server stores the outcome of the first request under a client-generated `Idempotency-Key` (a UUID per logical operation). A retry with the same key returns the stored response without redoing the work. Rules that interviewers probe: the key is scoped per user; the same key with a different body is rejected (422 or 409), because it signals a client bug; concurrent duplicates must be serialized (set-if-absent on the key before doing the work); records expire after a window (24 hours is common). Always mention idempotency for payment and checkout. The reasoning, retries, and backoff live in [retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).

### Versioning

Put the version in the path (`/api/v1/users`, later `/api/v2/users`) so old clients keep working while new clients adopt the new shape. Within a version, only make additive, backward-compatible changes (new optional fields); a breaking change means a new version, plus a deprecation window.

### Status codes

| Code | Meaning | When |
|---|---|---|
| 200 OK | Success | Read or update succeeded |
| 201 Created | Success, resource created | Successful POST; include location or ID |
| 400 Bad Request | Malformed input | Invalid fields |
| 401 Unauthorized | Not authenticated | Missing or invalid credentials |
| 403 Forbidden | Authenticated but not allowed | Accessing another user's data |
| 404 Not Found | Resource does not exist | Unknown ID |
| 409 Conflict | State conflict | Duplicate, version mismatch |
| 429 Too Many Requests | Rate limited | Include `Retry-After`; see [rate limiting](../../02-building-blocks/02-performance/02-rate-limiting.md) |
| 500 Internal Server Error | Server fault | Never leak the stack trace; return a generic message and a request ID |

Also state defaults: a maximum `limit` (for example 100), a default timeout, and rate limits per API key.

## 3. Worked Numerical / Trace Example

**Cost of offset pagination.** A table of 10M tweets, page size 20. Deep page at offset 10,000: the database examines about 10,020 index entries to return 20 rows, roughly 500x the useful work. At offset 1,000,000 it is about 50,000x. With a cursor, every page examines about 20 entries (an index seek plus 20 reads) regardless of depth. If an index scan touches roughly 1M entries per second per core, offset 1,000,000 costs on the order of a second per request; the cursor costs on the order of 20 microseconds of scan work plus the seek.

**Idempotency trace for the \$50 payment.**

1. Client generates `Idempotency-Key: k1` and sends `POST /v1/payments {amount: 5000}`.
2. Server does an atomic set-if-absent on `k1` with status `in_progress`. It succeeds, so the server charges the card and stores `201 {payment_id: p9}` under `k1`.
3. The response is lost; the client times out and retries with the same `k1`.
4. Server finds `k1` complete and returns the stored `201 {payment_id: p9}`. Total charge: \$50, not \$100.
5. If the retry arrives while the first request is still running, the key is `in_progress`, so the server returns 409 (or waits) instead of charging twice.

**Mini-API for an orders service** (what you would write on the board):

```text
POST /v1/orders          {items, idempotency_key}  -> 201 {order_id}
GET  /v1/orders/{id}                                -> 200 {order}
GET  /v1/orders?cursor=&limit=20                    -> 200 {items, next_cursor}
```

## 4. Minimal Code / Config / Execution Pattern

OpenAPI-style contract for the paginated list and the idempotent create:

```yaml
paths:
  /v1/orders:
    get:
      parameters:
        - {name: cursor, in: query, schema: {type: string}}
        - {name: limit,  in: query, schema: {type: integer, maximum: 100, default: 20}}
      responses:
        "200": {description: page of orders, next_cursor in body}
        "429": {description: rate limited, Retry-After header}
    post:
      parameters:
        - {name: Idempotency-Key, in: header, required: true, schema: {type: string, format: uuid}}
      responses:
        "201": {description: created}
        "409": {description: duplicate request in progress}
        "422": {description: key reused with a different body}
```

Cursor query and an idempotency key table:

```sql
-- keyset pagination: cost is independent of page depth
SELECT id, body FROM tweets
WHERE user_id = :uid AND id < :cursor
ORDER BY id DESC
LIMIT 20;

CREATE TABLE idempotency_keys (
    user_id     BIGINT       NOT NULL,
    idem_key    VARCHAR(64)  NOT NULL,
    request_sha CHAR(64)     NOT NULL,
    status      VARCHAR(16)  NOT NULL,       -- in_progress | done
    response    JSONB,
    created_at  TIMESTAMP    NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, idem_key)
);
```

Server-side handler sketch:

```python
import hashlib
import json

def handle_create(store, user_id, idem_key, body, do_work):
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    existing = store.get((user_id, idem_key))
    if existing is not None:
        if existing["sha"] != digest:
            return 422, {"error": "key reused with different body"}
        if existing["status"] == "in_progress":
            return 409, {"error": "request in progress"}
        return 201, existing["response"]
    if not store.set_if_absent((user_id, idem_key), {"sha": digest, "status": "in_progress"}):
        return 409, {"error": "request in progress"}
    result = do_work(body)
    store.put((user_id, idem_key), {"sha": digest, "status": "done", "response": result})
    return 201, result
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Offset pagination at scale | Latency grows with page number; duplicate or missing items while scrolling | Database scans and discards skipped rows; inserts shift offsets | Cursor (keyset) pagination on an indexed, unique, ordered key |
| Missing idempotency | Double charges or duplicate orders on retry | Retry after lost response re-executes the write | `Idempotency-Key` stored with the response; set-if-absent |
| Key reused with different payload | Wrong response returned for a different request | Key only, no payload check | Store request hash; reject mismatch with 422 |
| Concurrent duplicate | Two workers both charge | Check-then-act on the key | Atomic set-if-absent before doing work |
| Breaking change in place | Old mobile apps crash | No versioning | Version in path; additive changes only; deprecation window |
| Verb-in-URL sprawl | Inconsistent `/getX`, `/doY` endpoints | Not modelling resources | Nouns plus HTTP methods |
| Wrong error codes | Clients retry 4xx or ignore 5xx | 200 for everything or 500 for validation | Use 400/401/403/404/409/429 accurately |
| Leaky 500s | Stack traces exposed | Default error handler | Generic message plus request ID; log details server side |

**What breaks first in practice:** unbounded list endpoints and unprotected writes. An endpoint with no maximum `limit` or an offset parameter is a denial-of-service lever and a slow-query factory at 100x growth; an unprotected payment POST is a double-charge incident the first time a mobile network blips. Both are invisible in demos and obvious in production.

## 6. Interview Angles

**[Easy] Why use cursor pagination instead of offset?**
Offset makes the database skip N rows, so cost grows with depth, and inserts shift results. A cursor seeks to an indexed position, so each page costs the same and the order is stable.
**Cross-questions to expect:** "How is the cursor encoded?" "How do you page results sorted by a non-unique column?" (add the unique ID as a tiebreaker) "How do you support jump-to-page-N?"
**Trap:** Offering offset for a feed because it is simpler.

**[Medium] Design the API for checkout so a retry never double-charges.**
The client generates an idempotency key per logical purchase and sends it as a header. The server atomically records the key as in-progress, performs the charge, stores the response under the key, and returns it. Retries with the same key return the stored response; a different body under the same key gets 422; a concurrent duplicate gets 409. Keys are scoped per user and expire after a window.
**Cross-questions to expect:** "What if the server crashes after charging but before storing?" (use the payment provider's own idempotency key, or write the key and charge in one transaction or via the [outbox pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md)) "How long do you keep keys?"
**Trap:** Generating the key on the server, which defeats the purpose because the retry has no stable identity.

**[Hard] You must make a breaking change to an API with millions of installed mobile clients. How?**
Introduce `/v2` alongside `/v1`, translate at the gateway or share the service layer, add telemetry per version, announce deprecation with a date and `Sunset`/`Deprecation` headers, and force-upgrade only after traffic on v1 drops below a threshold. Prefer additive changes (optional fields, new endpoints) so many changes never need a version bump. For internal gRPC, use Protobuf field numbering rules (never reuse tags).
**Cross-questions to expect:** "How do you test v1 and v2 together?" "What do you do about the long tail of unupgraded clients?" "REST versus GraphQL for evolution?"
**Trap:** Changing a field's meaning in place, which breaks old clients silently.

**[Medium] 401 versus 403?**
401 means the caller is not authenticated; 403 means they are authenticated but not permitted. Returning 404 instead of 403 for another user's private resource avoids leaking its existence.
**Cross-questions to expect:** "When 409 versus 422?" "What does 429 need to include?"
**Trap:** Using 200 with an error body.

## 7. Takeaways & Connections

- State protocol by audience: REST public, gRPC internal, GraphQL varied clients, WebSockets for push.
- Nouns in paths, methods as verbs, versioned prefix, accurate status codes.
- Cursor pagination always for feeds; offset costs grow with depth.
- Idempotency keys on every unsafe write that can be retried, especially payments.
- Rate-limit and bound `limit` on every list endpoint.
- Related: [HLD framework](01-hld-template.md), [monitoring and SLO template](04-monitoring-slo-template.md), [API gateway](../../02-building-blocks/01-networking/03-api-gateway.md), [rate limiting](../../02-building-blocks/02-performance/02-rate-limiting.md), [retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [LLD API design](../../06-lld/05-architecture-and-data/02-api-design-for-lld.md).
