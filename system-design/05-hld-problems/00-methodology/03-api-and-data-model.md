---
module: "System Design / HLD Problems"
topic: "Step 3: API and Data Model"
subtopic: "Requirement-to-endpoint mapping, cursor pagination, async 202 responses, entity derivation, storage choice"
prerequisites: ["02-capacity-estimation.md"]
difficulty: "intermediate"
tags: ["hld", "methodology", "api-design", "data-model"]
status: "unread"
---

# Step 3: API and Data Model

```mermaid
flowchart LR
    R["Requirements (Step 1)"] --> A["Endpoints"]
    A --> E["Entities and fields"]
    E --> D{"Access pattern and volume (Step 2)"}
    D -->|"Relational, no heavy joins"| M["Metadata DB"]
    D -->|"Large blobs"| O["Object storage"]
```

## 1. The Problem & Intuition

You now have requirements and numbers, but boxes drawn before a contract exists tend to drift: endpoints nobody asked for, fields invented on the fly, and a schema that leaks storage details into the API. This step is intentionally mechanical. It translates the numbered list from [Step 1](01-requirements-and-scope.md) into endpoints, then translates the endpoint payloads into entities, then picks storage from the actual access pattern and the volumes computed in [Step 2](02-capacity-estimation.md). Treating it as translation, not creativity, keeps every field traceable to a requirement.

Two details separate a sketch from a usable contract. Retries are guaranteed on mobile networks, so `POST /articles` should accept an `Idempotency-Key` header (or dedupe on `(userId, normalizedUrl)`) so a double tap does not save twice. And errors need stable codes (`400` bad URL, `401` unauthenticated, `404` not yours, `429` rate limited, `410` content purged) because clients branch on them. Auth is a header or token on every call and never appears as a body field.

It also surfaces architecture early. Any requirement involving a processing delay (fetching, cleaning, transcoding) forces an asynchronous API response, which foreshadows a queue in Step 4. Seeing that here, rather than discovering it later, is a visible signal of rigor.

## 2. First-Principles Mechanics

### Requirement to endpoint

For each functional requirement ask: what is the minimal request and response that satisfies it? Present it as a table, not full OpenAPI; the interviewer wants the mapping, not swagger completeness. Prefer **cursor-based pagination** over offset for anything at scale: `OFFSET n` makes the database walk and discard n rows, so cost grows with page depth, and rows inserted between pages cause duplicates or skips; a cursor (the last seen sort key) is an index seek. Also note which endpoints are read-heavy versus write-heavy, since the two often become physically separate pipelines.

### Endpoint to data model

The fields already in the request/response bodies are your first-draft schema. Do not invent new ones. Then: (1) list entities implied by the API, (2) assign fields, (3) identify relationships and what must be stored separately (large content accessed differently from metadata), (4) only then choose storage:

| Access pattern / data | Storage choice | Why |
|---|---|---|
| Joins, transactions, relational integrity | SQL | Constraints and flexible queries |
| Key lookups at very high scale, evolving schema | NoSQL (Dynamo/Cassandra-style) | Horizontal partitioning, tolerates replication lag |
| Large binary or text blobs | Object storage, referenced by key | Relational stores are not built for blob volume |

The full trees are in [decision trees](../../08-reference/decision-trees.md); use them rather than re-deriving tradeoffs live. For API shape conventions see the [API design template](../../07-interview-templates/01-frameworks/03-api-design-template.md).

## 3. Worked Numerical / Trace Example

Deriving the read-it-later API from the seven requirements:

| Requirement | Endpoint | Notes |
|---|---|---|
| F1 save + fetch/clean | `POST /articles {url}` returns `202 {articleId, status: "processing"}` | Async: fetch and clean is slow and can fail |
| F2 paginated list | `GET /articles?cursor=&limit=20` | Seek on `(userId, savedAt, id)` |
| F3 mark read/unread | `PATCH /articles/{id} {readState}` | Eventual sync across devices |
| F4 offline view | `GET /articles/{id}/content` | Returns stored cleaned copy, never a redirect |

Trace of a save: the client posts a URL; the API validates it, inserts an `Article` row with `status = processing`, enqueues a job, and returns `202` in a few milliseconds. The worker later writes content to object storage and flips status to `ready`. The `202` is the first hint that Step 4 needs a queue and workers.

Entities (every field comes from the endpoint payloads above):
- `User { id, email, createdAt }`
- `Article { id, userId, url, title, savedAt, readState, status, contentRef }`, where `contentRef` points to object storage
- `ArticleContent`: an object keyed by `contentRef` (about 200 KB average, per Step 2)

Storage choice, using Step 2 numbers: content is 10 TB/day, so object storage is unambiguous. Metadata is about 25 GB/day (9.1 TB/year, 18B rows/year) with a single access pattern, "list one user's articles by time". There are no cross-user joins, and read-state sync tolerates seconds of lag. Either sharded Postgres or a Dynamo-style store defends; state the tradeoff rather than picking silently. Both partition by `userId`, which keeps the list query single-shard.

## 4. Minimal Code / Config / Execution Pattern

```yaml
openapi: "3.0.3"
info: {title: read-it-later, version: "1"}
paths:
  /articles:
    post:
      summary: Save a URL (async)
      requestBody:
        content:
          application/json:
            schema:
              type: object
              required: [url]
              properties: {url: {type: string, format: uri}}
      responses:
        "202":
          description: Accepted for processing
    get:
      summary: List saved articles (cursor paginated)
      parameters:
        - {name: cursor, in: query, schema: {type: string}}
        - {name: limit, in: query, schema: {type: integer, default: 20, maximum: 100}}
      responses:
        "200": {description: OK}
  /articles/{id}:
    patch:
      summary: Mark read or unread
      parameters:
        - {name: id, in: path, required: true, schema: {type: string}}
      responses:
        "200": {description: OK}
  /articles/{id}/content:
    get:
      summary: Cleaned stored copy
      parameters:
        - {name: id, in: path, required: true, schema: {type: string}}
      responses:
        "200": {description: OK}
```

```sql
CREATE TABLE article (
  user_id     BIGINT      NOT NULL,
  saved_at    TIMESTAMPTZ NOT NULL,
  id          BIGINT      NOT NULL,
  url         TEXT        NOT NULL,
  title       TEXT,
  read_state  SMALLINT    NOT NULL DEFAULT 0,
  status      SMALLINT    NOT NULL DEFAULT 0,  -- 0 processing, 1 ready, 2 failed
  content_ref TEXT,
  PRIMARY KEY (user_id, saved_at DESC, id)
);

-- Cursor page: seek, do not OFFSET
SELECT id, title, url, saved_at, read_state
FROM article
WHERE user_id = $1 AND (saved_at, id) < ($2, $3)
ORDER BY saved_at DESC, id DESC
LIMIT 20;
```

The composite primary key makes the list query an index range scan, and `user_id` leading is the shard key.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Schema before API | Internal fields (blob keys) exposed in responses | Storage leaking into contract | Write the API first; expose `contentRef` abstractly |
| Endpoint with no requirement | "We will probably want search" | Scope creep | Park it as future scope or go back to Step 1 |
| Database named first | "Cassandra" before entities exist | Memorized answer | Define entities and access patterns, then choose |
| Missed async signal | Synchronous save times out on slow origins | Ignoring processing delay | Return `202` and a status field |
| Offset pagination | Slow deep pages, duplicates | `OFFSET` scans and shifts | Cursor on `(saved_at, id)` |

What breaks first in practice is pagination and the blob-in-row temptation: at scale a deep `OFFSET` query becomes the slowest endpoint, and storing 200 KB bodies inline bloats the table and its backups.

## 6. Interview Angles

**[Easy] Why cursor pagination instead of offset?**
Model answer: offset cost grows with depth and is unstable under concurrent inserts; a cursor is an index seek on the sort key and stays stable.
**Cross-questions to expect:** What goes in the cursor? How do you page by a non-unique column? (Add the id as tiebreaker.)
**Trap:** Forgetting the tiebreaker so rows with equal timestamps vanish between pages.

**[Medium] Why does `POST /articles` return 202?**
Model answer: fetching and cleaning a third-party page is slow and unreliable, so the API records intent, returns an id and status, and a worker finishes later. It decouples latency from the origin site and signals a queue in the architecture.
**Cross-questions to expect:** How does the client learn completion? (Poll or push.) What if the same URL is saved twice? (Idempotency key, see [retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).)
**Trap:** Designing the call synchronous and "fixing" it later.

**[Hard] SQL or NoSQL for the metadata?**
Model answer: argue from the access pattern: one query shape (a user's articles by time), no cross-user joins, 9 TB/year, eventual sync acceptable. Both sharded Postgres (shard by `userId`) and a Dynamo-style store fit; choose based on team operations and need for secondary queries like filter by `readState`. Content always goes to object storage.
**Cross-questions to expect:** What if search is added later? What if a user has millions of articles?
**Trap:** Saying "NoSQL scales better" with no reference to the access pattern.

## 7. Takeaways & Connections

- Every endpoint maps to a numbered requirement; every field comes from a payload.
- Cursor pagination, async `202` for delayed work, blobs by reference.
- Choose storage last, from access pattern plus Step 2 volume.
- Previous: [02-capacity-estimation.md](02-capacity-estimation.md). Next: [04-deriving-the-architecture.md](04-deriving-the-architecture.md), which reads the `202`, the object-store reference and the `userId` shard key off this page and turns each into a component.
- Partitioning detail: [data partitioning](../../02-building-blocks/03-data-partitioning/README.md).
- References: [decision trees](../../08-reference/decision-trees.md), [API design template](../../07-interview-templates/01-frameworks/03-api-design-template.md), [database selection tree](../../07-interview-templates/02-cheat-sheets/03-database-selection-tree.md).
