---
module: "System Design / HLD Problems"
topic: "Step 6: Worked Example End to End"
subtopic: "Steps 1-5 run in sequence on the read-it-later prompt with consistent numbers"
prerequisites: ["05-identifying-the-bottleneck.md"]
difficulty: "intermediate"
tags: ["hld", "methodology", "worked-example", "read-it-later"]
status: "unread"
---

# Step 6: Worked Example, End to End

```mermaid
sequenceDiagram
    participant C as "Client"
    participant A as "API tier"
    participant D as "Metadata DB"
    participant Q as "Queue"
    participant W as "Worker"
    participant O as "Object Storage"
    C->>A: "POST /articles {url}"
    A->>D: "insert (status=processing)"
    A->>Q: "enqueue job"
    A-->>C: "202 {articleId}"
    W->>Q: "pull job"
    W->>O: "store cleaned copy"
    W->>D: "status=ready"
    C->>A: "GET /articles/{id}/content"
    A-->>C: "cleaned content (via CDN)"
```

## 1. The Problem & Intuition

Five separate lessons can each feel obvious and still fail together, because the skill is the chain: each step consuming the previous step's output. Candidates who have only seen finished designs reproduce a memorized shape; this lesson shows the chain on a prompt that has no separate solved write-up in this repo, so you can see that nothing came from recall. This page applies [Steps 1 to 5](01-requirements-and-scope.md) visibly, in order, on one prompt. Try Steps 2-5 yourself from the requirements in Step 1 below before reading on; that is where the learning is.

**Prompt:** "Design a Pocket/Instapaper-like service: users save article URLs to read later, with offline access."

## 2. First-Principles Mechanics

The whole method is a dependency chain, each arrow naming what is passed forward:

| Step | Consumes | Produces | Full lesson |
|---|---|---|---|
| 1 Requirements | The prompt | Numbered list with scale, non-goals, consistency | [01](01-requirements-and-scope.md) |
| 2 Capacity | Scale numbers | QPS, storage, bandwidth, cache size, tier | [02](02-capacity-estimation.md) |
| 3 API and data | Requirements, volumes | Endpoints, entities, storage choice | [03](03-api-and-data-model.md) |
| 4 Architecture | Symptoms from 1-3 | Justified diagram | [04](04-deriving-the-architecture.md) |
| 5 Bottleneck | Numbers and diagram | One deep dive | [05](05-identifying-the-bottleneck.md) |

The test of correctness is traceability: every box, field, and deep-dive sentence cites a line from Step 1 or a figure from Step 2.

## 3. Worked Numerical / Trace Example

Each step below states its inputs, so you can see the previous step's output being consumed. Requirement lines are labelled R1 to R7 and every later decision cites one of them or a figure from the numbers table.

**Step 1: requirements ([01](01-requirements-and-scope.md)).** R1 Save URL, fetch and store a cleaned copy. R2 List, paginated, newest first. R3 Mark read/unread, synced across devices in seconds (eventual). R4 View content offline from the stored copy. R5 10M users, about 50M saves/day, about 200 KB per article, reads about 3x writes. R6 Out of scope: sharing, comments, full-text search. R7 Single-region v1. All four categories are touched: functional (R1-R4), scale (R5), constraints and non-goals (R6, R7), consistency (R3).

**Step 2: capacity ([02](02-capacity-estimation.md)), using only R5.** This is the one numbers table every later step reuses:

| Quantity | Derivation | Value |
|---|---|---|
| Write QPS | 50M / 100,000 | 500 avg, 1,500 peak (3x) |
| Read QPS | 3 x 500 | 1,500 avg, 4,500 peak |
| Content | 50M x 200 KB | 10 TB/day, 3.65 PB/year |
| Metadata | 50M x 500 B | 25 GB/day, 9.1 TB/year, 18B rows/year |
| Ingest bandwidth | 500/s x 200 KB | 100 MB/s avg, 300 MB/s peak |
| Read bandwidth (upper bound) | 1,500/s x 200 KB | 300 MB/s avg |
| Metadata cache | 2 days x 25 GB | about 50 GB |

Tier reading: modest QPS, huge content volume. That means LB plus scaled app tier plus cache plus CDN plus object storage, and metadata that must be partitioned because of storage, not QPS.

**Step 3: API and data ([03](03-api-and-data-model.md)), using R1-R4 and the volumes.**

| Req | Endpoint |
|---|---|
| R1 | `POST /articles {url}` returns `202 {articleId, status: "processing"}` |
| R2 | `GET /articles?cursor=&limit=20` (seek on `(userId, savedAt, id)`) |
| R3 | `PATCH /articles/{id} {readState}` |
| R4 | `GET /articles/{id}/content` |

Entities: `User`, `Article {id, userId, url, title, savedAt, readState, status, contentRef}`, and `ArticleContent` in object storage. Storage choice: content at 10 TB/day goes to object storage; metadata has one access pattern (a user's articles by time) and tolerates lag (R3), so a store partitioned by `userId` fits. The `202` is the first signal that fetch-and-clean is async.

**Step 4: architecture ([04](04-deriving-the-architecture.md)), reading symptoms from Steps 1-3.**

| Symptom | Source | Component |
|---|---|---|
| 4,500 peak read QPS | Step 2 | Load balancer + scaled app tier |
| Reads exceed writes; content immutable | R5, Step 2 | Metadata cache (about 50 GB); CDN for content |
| 10 TB/day | Step 2 | Object storage; row keeps `contentRef` |
| Slow, unreliable fetch, `202` | R1, Step 3 | Queue + worker pool |
| Seconds of lag tolerated | R3 | Async replication only; no consensus |
| 9.1 TB/year metadata | Step 2 | Partition by `userId` (explicit decision) |
| No search, no multi-region | R6, R7 | No search index, no second region |

The last row matters: the non-goals removed boxes, which is what keeps the diagram at eight components instead of fifteen.

**Step 5: deep dive ([05](05-identifying-the-bottleneck.md)), selected from the numbers.** The load balancer, cache and object store are well-trodden; the worker pool calls origins we do not control at 500 jobs/s average and 1,500/s peak, so it is the target. Little's law: 500 x 2 s = about 1,000 in flight; hung origins at a 10 s timeout could pin 1,500 x 10 = 15,000 at peak. Mechanism: per-fetch timeout, backoff capped at 3 attempts, dead-letter queue, per-domain concurrency cap. Tradeoff: a burst to one domain queues, raising latency for that domain, acceptable because R4 only needs eventual availability. Rejected alternative: global dedupe-then-fetch, which becomes the flip if popular links dominate.

## 4. Minimal Code / Config / Execution Pattern

A one-screen checklist you can reproduce on a whiteboard for any prompt:

```text
1. Requirements : 4 categories -> numbered list (5-8 functional, non-goals, consistency)
2. Capacity     : QPS avg/peak -> storage/yr -> bandwidth -> cache -> tier
3. API + data   : requirement -> endpoint -> entity -> storage (access pattern first)
4. Architecture : symptom -> component, request path left to right, async last
5. Deep dive    : pick by numbers -> mechanism, failure, tradeoff, rejected alternative
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Skipping a step | Diagram with no numbers behind it | Time pressure | Cut scope earlier, never skip Step 2 |
| Broken chain | Component unrelated to any requirement | Recall of a similar problem | Cite a Step 1/2 line for every box |
| Inconsistent numbers | Step 4 contradicts Step 2 | Re-guessing instead of reusing | Carry one numbers table forward |
| Uniform depth | No clear bottleneck | No Step 5 selection | Choose one target from the numbers |

What breaks first in practice is consistency across steps: a number changes between Step 2 and Step 4, and the justification quietly stops holding. Keep one visible numbers table.

## 6. Interview Angles

**[Easy] Why does this process transfer to an unseen prompt?**
Model answer: nothing in it depends on having seen the problem; each step consumes the previous output through a fixed checklist.
**Cross-questions to expect:** Which step do you shorten if time is tight? (Requirements and API detail, never the deep dive.)
**Trap:** Answering "I have seen this before".

**[Medium] Where did the worker pool and the metadata partitioning come from?**
Model answer: the pool from the `202` plus a slow, unreliable fetch; the partitioning from 9.1 TB/year of metadata in Step 2, not from QPS.
**Cross-questions to expect:** What would remove the queue? What would remove partitioning?
**Trap:** Citing "scale" without a number.

**[Hard] The interviewer adds "and full-text search across saved articles." What changes?**
Model answer: it was a stated non-goal, so first acknowledge it expands scope. Then re-derive: a search index fed from the worker (index on clean), partitioned by `userId`; storage of an inverted index roughly proportional to cleaned text; and eventual indexing lag is acceptable per consistency.
**Cross-questions to expect:** How do you keep the index consistent with deletes? Per-user or global index?
**Trap:** Bolting Elasticsearch on without recomputing storage.

## 7. Takeaways & Connections

- The chain, not any single step, is the skill; every output is the next input.
- Traceability to Step 1 and Step 2 is the quality bar.
- Previous: [05-identifying-the-bottleneck.md](05-identifying-the-bottleneck.md). Next: [07-interview-playbook.md](07-interview-playbook.md).
- The chain is timed in [07-interview-playbook.md](07-interview-playbook.md) and drilled in [08-practice-drills.md](08-practice-drills.md); solved variants of the same chain are in [01-easy](../01-easy/README.md).
- LLD counterpart: [LLD worked example](../../06-lld/00-methodology/06-worked-example-end-to-end.md).
