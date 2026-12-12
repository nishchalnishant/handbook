---
module: "System Design / Building Blocks"
topic: "API Design Contracts"
subtopic: "Resource modeling, status and error contracts, cursor pagination, versioning, idempotency keys, ETag optimistic concurrency, webhooks"
prerequisites: ["01-architecture-composition.md", "../01-networking/03-api-gateway.md"]
difficulty: "intermediate"
tags: ["api-design", "rest", "pagination", "idempotency", "versioning", "etag", "webhooks", "error-contract"]
status: "unread"
---

# API Design Contracts

```mermaid
flowchart LR
    C["Client"] -->|"Idempotency-Key + If-Match"| GW["Gateway (auth, 429)"]
    GW --> S["Service"]
    S -->|"key row + write (one txn)"| DB[("Database")]
    S -->|"201 / 409 / 412 / 422"| C
    S -.->|"signed event + event id"| WH["Client webhook endpoint"]
```

## 1. The Problem & Intuition

An API is the one part of a system you cannot refactor freely, because clients you do not control have already compiled assumptions against it. Four failures show up repeatedly. A mobile client retries a timed-out `POST /payments` and the user is charged twice. A feed paginated with `OFFSET` shows the same post twice after a new one is inserted. A "small cleanup" that repurposes a field breaks a client version that will never update. Two admins edit the same record and the second silently overwrites the first.

None of these is a bug in business logic. Each is a gap in the contract: the API did not say what a retry means, what a page position means, what may change, or what a write is conditional on. This lesson treats the contract as the unit of design. Status codes and error bodies are the part clients act on automatically, so they are covered first as mechanics, not decoration. Protocol choice (REST vs gRPC vs GraphQL) lives in [gRPC vs REST vs GraphQL](../../04-advanced-topics/01-distributed-architecture/08-grpc-rest-graphql.md), and edge concerns (auth, rate limits, routing) in [API Gateways](../01-networking/03-api-gateway.md).

## 2. First-Principles Mechanics

### Resource modeling

REST models nouns, and the verb is the HTTP method. Use plural nouns and kebab-case (`/user-profiles`), nest only to express ownership (`/users/{id}/orders/{orderId}`) and stop at two or three levels. A state change that feels like a verb (`activate`) is usually a field update (`PATCH /users/{id}` with `{"status": "active"}`); when it genuinely is a command with side effects, a sub-resource noun (`POST /orders/{id}/cancellation`) is acceptable. Filtering and sorting go in the query string (`?role=admin&sort=name`).

| Method | Meaning | Safe | Idempotent by HTTP | Note |
|---|---|---|---|---|
| GET | Read | Yes | Yes | Cacheable, ETag-able |
| POST | Create / command | No | No | Needs an idempotency key for money or messages |
| PUT | Replace | No | Yes | Side effects (an email) still need a key |
| PATCH | Partial update | No | Not guaranteed | Depends on the patch semantics |
| DELETE | Remove | No | Yes | Second call returns 404 or 204 by convention |

`PATCH` needs a declared format, because "partial update" is ambiguous. JSON Merge Patch (RFC 7396, `application/merge-patch+json`) sends only the changed fields and uses `null` to delete, which is simple but cannot express array edits or set a field to `null`. JSON Patch (RFC 6902) sends an ordered list of `add`/`remove`/`replace` operations with paths, which is precise and verbose. Whichever you choose, document it, since a client that guesses wrong silently clears fields.

REST also demands statelessness (every request carries what the server needs), cacheability of GETs, and a uniform interface. Statelessness is what lets any replica behind the load balancer serve any request.

### Status codes are machine-actionable

Clients run retry logic, token refresh and backoff off the status code, so a correct body cannot rescue a wrong code.

| Code | Meaning | Client reaction |
|---|---|---|
| 200 / 201 / 204 | OK / created / no content | Proceed |
| 202 | Accepted, work not done | Poll a status URL or await a webhook |
| 400 | Unparseable request | Fix the serializer; do not retry |
| 422 | Parsed, semantically invalid (end before start) | Show the user a validation message |
| 401 | Identity unknown or token expired | Refresh token, retry once |
| 403 | Identity known, action denied | Do not retry |
| 404 | Missing (or hidden on purpose to avoid leaking existence) | Do not retry |
| 409 | Conflicts with current state (duplicate, version clash) | Re-read, then decide |
| 412 | `If-Match` precondition failed | Re-fetch, merge, retry |
| 429 | Rate limited, with `Retry-After` | Back off with jitter |
| 500 | Server bug | Retry sparingly, low cap |
| 502 / 503 / 504 | Transient upstream or overload | Retry with backoff |

Two pairs matter most. 401 vs 403: returning 403 for an expired token traps clients in a state where they never refresh. 500 vs 503: reporting overload as 500 suppresses retries that would have succeeded. Rate-limit state belongs in the response too: `RateLimit-Limit`, `RateLimit-Remaining` and `RateLimit-Reset` (an IETF draft, widely used under `X-RateLimit-*` names) let well-behaved clients pace themselves before they hit 429. A bare 429 makes clients retry immediately, so the limiter causes the storm it exists to stop; `Retry-After` plus client-side exponential backoff with jitter turns it into an instruction. `200` with `{"error": ...}` blinds proxies, monitors and retry logic, a known cost of GraphQL.

### Error contract

Return one error envelope everywhere so clients can branch on a stable `code`, not on message text:

```json
{ "error": { "code": "VALIDATION_ERROR", "message": "Invalid email format",
             "details": [{ "field": "email", "message": "Must be a valid email" }],
             "request_id": "req_abc123" } }
```

The standardized form is RFC 9457 `application/problem+json` (successor to RFC 7807) with `type`, `title`, `status`, `detail` and `instance` plus your own extension members; adopting it saves inventing an envelope and lets generic client libraries parse errors. Errors split cleanly into those the client can fix (4xx, with field-level `details`) and those it cannot (5xx, with only a `request_id`), and the message must never leak stack traces or SQL. `request_id` ties the client report to a trace. The same decision exists one layer down in LLD: 409 corresponds to a `DuplicateOrderException`, 404 to `Optional.empty()` or `UserNotFound`, and 402 to `InsufficientBalanceException`. Collapsing failure into `null` hides whether something is absent or broken, so a clean mapping from domain exception to status code at the service boundary is the point where the HLD and LLD answers agree.

### Cursor pagination

`OFFSET 100000 LIMIT 20` does not seek: the database produces 100,020 rows and discards 100,000, so page cost grows linearly. Worse, offsets are positions in a result set that is still changing; an insert at the head between page 1 and 2 shifts everything down one (a duplicate), and a delete causes a skipped item.

A cursor names a row, not a position: `WHERE (created_at, id) < (?, ?) ORDER BY created_at DESC, id DESC LIMIT 20`. That is an index seek, so page 5,000 costs what page 1 costs, and inserts elsewhere cannot move it. Include a unique tiebreaker (`id`) or rows sharing a timestamp are skipped at page boundaries. Base64-encode the key so clients treat it as opaque and you can change its shape later.

| | Offset | Cursor / keyset |
|---|---|---|
| Deep-page cost | O(offset) | O(1) seek |
| Stable under writes | No | Yes |
| Jump to page N | Yes | No, sequential only |
| Total count | Easy | Separate or approximate |

Sorting by a non-unique column (score, price) works the same way with a composite key `(score, id)`, and the index must match the sort order exactly (`CREATE INDEX ON posts (created_at DESC, id DESC)`), otherwise the database sorts instead of seeking. A cursor should carry the sort and filter it was issued under, so a client cannot replay it against a different query, and deleted rows are harmless because the cursor is a boundary value, not a row reference. Sign or encrypt the cursor if tampering could expose rows the caller may not see. Responses return `{"items": [...], "next_cursor": "...", "has_more": true}`, and a missing `next_cursor` means the end. Fetch `limit + 1` rows to compute `has_more` without a count query.

Keep offset for bounded admin tables with numbered pages; use cursors for feeds and timelines.

### Versioning

Mobile clients never fully migrate, so `/v2/` is a permanent commitment to run two code paths. Put the version in the path (`/v1/`: it routes at the gateway and appears in every log line), then work to never need `/v2/` by evolving additively: add fields freely; never remove one (someone reads it); never repurpose one (it fails silently, because old clients still parse successfully and get the wrong meaning); never tighten validation; never change a default. Header versioning (`Accept: application/vnd.api.v1+json`) is purer but easy to omit, and a query parameter tangles with caching. Backward compatibility is a rule for both directions. Servers must be conservative in what they send and clients must tolerate what they do not recognize (the tolerant reader): ignore unknown fields, and treat unknown enum values as a default case, because adding `status: "refunded"` to an enum crashes any client with a closed switch statement. State that rule in the contract on day one, since you cannot add it later. In Protobuf or gRPC the equivalents are never reusing a field number, never changing a field's type, and reserving removed numbers. Consumer-driven contract tests (Pact) catch the breaking changes that review misses.

| Change | Safe? | Why |
|---|---|---|
| Add an optional response field | Yes | Tolerant readers ignore it |
| Add an optional request parameter | Yes | Default preserves old behavior |
| Add a required request field | No | Old clients omit it and get 4xx |
| Add a value to a response enum | Risky | Closed-switch clients break; document the tolerance rule first |
| Remove or rename a field | No | Someone reads it |
| Change a field's type or unit (seconds to milliseconds) | No | Parses fine, wrong meaning |
| Tighten validation or lower a limit | No | Previously valid calls start failing |
| Change a default value | No | Silent behavior change |

When deprecation is unavoidable, instrument per-version traffic, contact remaining callers, and announce with `Deprecation` and `Sunset` headers (announce, sunset, remove). GraphQL deprecates fields with `@deprecated` instead of versioning an endpoint.

### Idempotency keys

A lost response is indistinguishable from a lost request, so the client retries and a non-idempotent `POST` duplicates its effect. No server-side care fixes this because the ambiguity is in the client's view. The client generates a key once, before the first attempt, reuses it on every retry of that logical operation, and the server stores key to result with a TTL near 24 hours and replays the stored response.

The subtle part is concurrency. If the key is recorded after the work completes, two simultaneous retries both execute. The key row must be inserted atomically first (unique constraint), in the same transaction as the business write. The loser waits and returns the stored result, or returns 409. The same key with a different body is a client bug and returns 422. Store the final response whether it was a success or a deterministic client error (replaying a 422 is correct), but do not pin a transient 5xx to the key, or the client can never succeed with it; release the key row so a retry can re-execute. Scope keys per user or API credential so tenants cannot collide, and expire them (Stripe documents 24 hours). When the work includes a call to an external system, pass a derived key downstream, since your transaction cannot roll back the other party's side effect. Content hashing is not a substitute: two genuinely identical payments minutes apart are legitimate. Retry policy and budgets are in [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).

### Optimistic concurrency with ETag

Two admins read version 7 of a record and both write; the second overwrites the first. The HTTP-level fix is the same idea as a compare-and-swap loop. `GET` returns `ETag: "7"`; the update sends `If-Match: "7"`; the server applies it only if the stored version is still 7 (`UPDATE ... WHERE id=? AND version=7`), otherwise returns `412 Precondition Failed` (or 409). Note that a thread-safe map does not make a read-check-write sequence atomic, and the same distinction applies here: the check and the write must be one atomic step. A `428 Precondition Required` can force clients to send `If-Match` at all. ETags also give cheap GET revalidation (`If-None-Match` returns `304`).

### Webhooks and long-running work

For work that outlives a request, return `202 Accepted` with a task URL (`GET /tasks/t123` returning `processing`, `progress`, `result_url`), or let clients register a callback (`POST /webhooks` with `url` and `events`). Webhooks push over HTTP per event, unlike polling (repeated requests), SSE (one-way persistent) and WebSocket (bidirectional; see [WebSockets and SSE](../01-networking/06-websockets-sse.md)). Delivery is at-least-once, so the receiver must verify an HMAC signature over the raw body (HTTPS only, optionally an IP allowlist), deduplicate on a unique event id, store the raw payload, return 200 fast and process asynchronously, and route failures to a dead-letter queue. The sender retries with exponential backoff, typically 3 to 5 times.

Bulk endpoints (`POST /users/bulk`) cut round trips but must return per-item status, because partial success is the normal case.

## 3. Worked Numerical / Trace Example

**Offset vs cursor.** A feed has 1,000,000 posts, newest first, 20 per page. Client fetches page 1 (posts 1000000..999981). Before it asks for page 2, 3 new posts are inserted.

- Offset: `page=2` means `OFFSET 20`, which now starts at what used to be rank 18. The client sees 3 posts it already rendered. Cost at `OFFSET 100000` is 100,020 rows scanned for 20 returned, about 5,001 times the useful work.
- Cursor: page 1 returned `next_cursor` = encoding of `(t=…, id=999981)`. Page 2 is `WHERE (created_at,id) < (…, 999981) LIMIT 20`: no duplicates, 20 rows touched, same cost as any other page.

**Idempotent retry trace.** Payment of 500 INR with `Idempotency-Key: K1`.

| Step | Event | Server state | Result |
|---|---|---|---|
| 1 | POST (K1) arrives | Insert `K1 IN_PROGRESS` succeeds, charge executes | Response lost |
| 2 | Client times out at 5s, retries (K1) | Insert fails on unique key, status is COMPLETED | Replay stored `201`, no second charge |
| 3 | Retry (K1) lands while step 1 still running | Insert fails, status IN_PROGRESS | 409 or wait, no second charge |
| 4 | POST (K1) with amount 900 | Key exists, body hash differs | 422 |

Net effect across 3 attempts with K1: exactly one 500 INR charge. Without the key, the two retries would produce 1,500 INR.

**ETag trace.** Record at version 7. Admin A and B both `GET` (`ETag: "7"`). A sends `PUT` with `If-Match: "7"`: row updated to version 8, response `200` with `ETag: "8"`. B sends `If-Match: "7"`: zero rows match, response `412`; B re-fetches version 8, merges, retries.

## 4. Minimal Code / Config / Execution Pattern

```python
import base64
import json
import sqlite3


def encode_cursor(created_at: str, row_id: int) -> str:
    raw = json.dumps({"t": created_at, "id": row_id}).encode()
    return base64.urlsafe_b64encode(raw).decode()


def decode_cursor(cursor: str) -> tuple:
    d = json.loads(base64.urlsafe_b64decode(cursor.encode()))
    return d["t"], d["id"]


def setup() -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE idem (key TEXT PRIMARY KEY, body_hash TEXT, status TEXT, response TEXT)")
    db.execute("CREATE TABLE account (id INTEGER PRIMARY KEY, balance INTEGER, version INTEGER)")
    db.execute("INSERT INTO account VALUES (1, 1000, 7)")
    return db


def charge(db, key: str, body_hash: str, amount: int):
    """Idempotent charge: key insert and business write share one transaction."""
    try:
        with db:  # commit or roll back atomically
            db.execute("INSERT INTO idem VALUES (?, ?, 'IN_PROGRESS', NULL)", (key, body_hash))
            db.execute("UPDATE account SET balance = balance - ?, version = version + 1 WHERE id = 1", (amount,))
            resp = json.dumps({"charged": amount})
            db.execute("UPDATE idem SET status='COMPLETED', response=? WHERE key=?", (resp, key))
            return 201, resp
    except sqlite3.IntegrityError:
        stored_hash, status, resp = db.execute(
            "SELECT body_hash, status, response FROM idem WHERE key=?", (key,)).fetchone()
        if stored_hash != body_hash:
            return 422, "key reused with different body"
        return (201, resp) if status == "COMPLETED" else (409, "in progress")


def update_with_etag(db, if_match: int, new_balance: int):
    with db:
        cur = db.execute(
            "UPDATE account SET balance=?, version=version+1 WHERE id=1 AND version=?",
            (new_balance, if_match))
    return 200 if cur.rowcount == 1 else 412


if __name__ == "__main__":
    db = setup()
    print(charge(db, "K1", "h500", 500))
    print(charge(db, "K1", "h500", 500))
    print(charge(db, "K1", "h900", 900))
    print(update_with_etag(db, 8, 10), update_with_etag(db, 8, 20))
```

```sql
-- Keyset page two of a feed: index on (created_at DESC, id DESC) makes this a seek.
-- Fetch limit+1 rows; the extra row only tells you has_more.
SELECT id, created_at, body
FROM posts
WHERE (created_at, id) < ('2026-12-01T10:00:00Z', 999981)
ORDER BY created_at DESC, id DESC
LIMIT 21;
```

```json
{ "items": [ { "id": 999961, "body": "..." } ],
  "next_cursor": "eyJ0IjoiMjAyNi0xMi0wMVQwOTo1OTowMFoiLCJpZCI6OTk5OTYxfQ==",
  "has_more": true }
```

```bash
# Client contract in curl: key generated once, reused on retry; conditional update
curl -X POST https://api.example.com/v1/payments \
  -H "Idempotency-Key: 7c9e6679-7425-40de-944b-e07fc1f90ae7" \
  -d '{"amount": 500}'
curl -X PUT https://api.example.com/v1/accounts/1 -H 'If-Match: "7"' -d '{"balance": 10}'
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Double charge on retry | Duplicate payments after timeouts | No idempotency key, or key generated per attempt | Client-generated key reused across retries; server dedupes |
| Concurrent retries both execute | Duplicate despite keys | Key stored after completion | Atomic unique insert up front, same transaction as the write |
| Duplicate or skipped feed items | Repeated post, missing post | Offset over changing data | Cursor on `(created_at, id)` |
| Slow deep pages | Latency grows with page number | Scan and discard of skipped rows | Keyset seek on an index |
| Silent client breakage | Wrong values, no errors | Field repurposed or default changed | Additive-only evolution; new field instead |
| Lost update | Second writer overwrites first | No version check | ETag with `If-Match`, 412 on mismatch |
| Retry storm after throttling | Load spikes after 429 | No `Retry-After`, no jitter | Send `Retry-After`; client backoff with jitter |
| Clients never refresh token | Repeated failures | 403 returned for expiry | 401 for unknown or expired identity |
| Webhook replay or forgery | Duplicate processing, fake events | No signature check or event-id dedupe | HMAC verification, event-id store, DLQ |
| Parseable cursor leaks internals | Clients depend on cursor format | Cursor not opaque | Base64 or signed opaque token |

**What breaks first in practice:** the idempotency window and versioning discipline. Teams add the key header but record it after the write, so concurrent retries still double-execute; and a well-meaning field repurpose ships to a client population that will run the old version for years.

## 6. Interview Angles

**[Easy] Why cursor pagination instead of offset for a feed?**
Offset makes the database scan and discard every skipped row, so deep pages degrade linearly, and inserts during paging shift the window, producing duplicates or gaps. A cursor encodes the last row's sort key and becomes an index seek: flat cost and stable under concurrent writes. The price is no jump to page N.

**Cross-questions to expect:** What goes in the cursor? (Sort key plus a unique tiebreaker.) Why base64 it? (Opaqueness keeps internals out of the contract.) How do you show a total? (Approximate count or "load more".)

**Trap:** Using `created_at` alone as the cursor, which skips rows with identical timestamps at page boundaries.

**[Medium] Design a payment endpoint so a client retry never double-charges.**
Require an `Idempotency-Key` on `POST`. The client creates it once before the first attempt and reuses it. The server inserts the key atomically (unique constraint) in the same transaction as the charge, stores the response with a roughly 24-hour TTL, replays it on duplicates, returns 409 or waits when the original is in flight, and returns 422 if the body differs. Anything beyond the DB (the card network) gets its own downstream idempotency key.

**Cross-questions to expect:** Why not hash the body? (Legitimate identical payments.) Why a TTL? (Bounded storage, exceeds any sane retry window.) What if the process crashes between charge and key update? (Same transaction, or an in-progress key plus reconciliation with the downstream.)

**Trap:** Saying `PUT` and `DELETE` are idempotent so only `POST` needs care, ignoring `PUT` with side effects like sending an email.

**[Hard] You must remove a field that mobile clients read. How?**
Do not remove it in place. Add the replacement field, keep writing both, instrument per-version and per-field usage, announce with `Deprecation` and `Sunset` headers, contact remaining callers, and remove only when traffic is negligible or a forced-upgrade policy exists. If a breaking change is truly unavoidable, run `/v2/` side by side, route at the gateway, and accept maintaining both. Repurposing is worse than removing because removal fails loudly, while repurposing succeeds with silent wrong data.

**Cross-questions to expect:** Do internal services need versioning? (Less, but rolling deploys run old and new together, so each change must be compatible across one hop.) How does GraphQL differ? (`@deprecated` plus field-level usage metrics.) Where do you route versions? (Path, at the gateway.)

**Trap:** Proposing header or query versioning to "avoid /v2/" without noticing the cost is running two behaviors regardless of where the version lives.

**[Medium] Two users edit the same document. How does the API prevent a lost update?**
Optimistic concurrency: GET returns an `ETag` (a version), updates send `If-Match`, and the server applies the write with `WHERE version = ?`, returning 412 on mismatch so the client re-fetches and merges. Make the check and write one atomic statement, since a separate read then write races. Use pessimistic locks only for high-contention single rows.

**Cross-questions to expect:** 409 or 412? (412 for failed preconditions, 409 for state conflicts generally.) How do you force clients to send it? (428.) Cost under high contention? (Retries spin; reduce contention on the hot row.)

**Trap:** Believing a thread-safe collection or a prior GET check makes the sequence atomic.

**[Medium] Model an e-commerce order API: resources, methods, and how cancellation works.**
Resources are `/orders`, `/orders/{id}`, and `/orders/{id}/items`, with `POST /orders` (idempotency key required), `GET /orders?status=open&cursor=...`, and `PATCH /orders/{id}` for address changes while the state allows. Cancellation has side effects (refund, stock release), so I model it as `POST /orders/{id}/cancellation` returning 202 if the refund is asynchronous, and make a second cancel return the existing resource. State transitions the client may not skip are enforced server-side with 409.
**Cross-questions to expect:** Why not `DELETE`? (The order must remain for audit.) How does the client learn the refund finished? (Poll the task URL or webhook.) How do you stop two admins editing the address? (ETag.)
**Trap:** Verb endpoints like `/cancelOrder` and `/getOrders`, which signal that you are modeling RPC and not resources.

## 7. Takeaways & Connections

- The contract answers four questions explicitly: what a retry means (idempotency keys), what a page position means (cursors), what may change (additive versioning), and what a write is conditional on (ETag).
- Status codes drive client automation: 401 refresh, 403 stop, 429 with `Retry-After` backoff, 503 retry, 500 cap.
- Insert the idempotency key atomically up front in the same transaction as the write.
- Webhooks are at-least-once: verify signatures, dedupe on event id, ack fast, DLQ failures.
- Idempotency keys and ETags are HTTP-level fencing: the same idea as the token check in [distributed locks](../04-coordination/02-distributed-locks.md).
- Related: [API Gateways](../01-networking/03-api-gateway.md), [gRPC vs REST vs GraphQL](../../04-advanced-topics/01-distributed-architecture/08-grpc-rest-graphql.md), [Rate Limiting](../02-performance/02-rate-limiting.md), [WebSockets and SSE](../01-networking/06-websockets-sse.md), [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [API Design Template](../../07-interview-templates/01-frameworks/03-api-design-template.md), [Architecture Composition](01-architecture-composition.md).
