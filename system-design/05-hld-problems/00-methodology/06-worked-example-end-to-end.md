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

Five separate lessons can each feel obvious and still fail together, because the skill is the chain: each step consuming the previous step's output. Candidates who have only seen finished designs reproduce a memorized shape; this lesson shows the chain on a prompt solved nowhere else in this repo, so you can see that nothing came from recall. Try Steps 2-5 yourself from the requirements below before reading on; that is where the learning is.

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

**Step 1: requirements.** (1) Save URL, fetch and store cleaned copy. (2) List, paginated, newest first. (3) Mark read/unread, synced across devices in seconds (eventual). (4) View content offline from the stored copy. (5) 10M users, about 50M saves/day, about 200 KB per article. (6) Out of scope: sharing, comments, full-text search. (7) Single-region v1.

**Step 2: capacity.**
- Write QPS 50M / 100,000 = 500 avg, 1,500 peak; read QPS 1,500 avg, 4,500 peak (3x writes).
- Content 50M x 200 KB = 10 TB/day (3.65 PB/year); metadata 50M x 500 B = 25 GB/day (9.1 TB/year).
- Bandwidth 100 MB/s ingest average (300 MB/s peak); read upper bound 300 MB/s average.
- Cache: 2 days of metadata, about 50 GB.
- Tier: LB + scaled app tier + cache + CDN + object storage; metadata partitioned by storage volume, not QPS.

**Step 3: API and data.**

| Req | Endpoint |
|---|---|
| 1 | `POST /articles {url}` returns `202 {articleId, status: "processing"}` |
| 2 | `GET /articles?cursor=&limit=20` |
| 3 | `PATCH /articles/{id} {readState}` |
| 4 | `GET /articles/{id}/content` |

Entities: `User`, `Article {id, userId, url, title, savedAt, readState, status, contentRef}`, `ArticleContent` in object storage. The `202` is the first signal that fetch-and-clean is async.

**Step 4: architecture.**

| Symptom | Component |
|---|---|
| 4,500 peak QPS | Load balancer + scaled app tier |
| Reads exceed writes; content immutable | Metadata cache; CDN for content |
| 10 TB/day | Object storage |
| Slow, unreliable fetch | Queue + worker pool |
| Seconds of lag tolerated | Async replication only |
| 9.1 TB/year metadata | Partition by `userId` (explicit decision) |

**Step 5: deep dive.** The fetch-and-clean worker pool. At 500 jobs/s and 2 s per fetch, about 1,000 are in flight; hung origins at a 10 s timeout could pin up to 15,000 at peak. Mechanism: per-fetch timeout, backoff capped at 3 attempts, dead-letter queue, per-domain concurrency cap. Tradeoff: bursts to one domain queue, raising latency for that domain, acceptable because Step 1 needs only eventual availability. Detail in [05](05-identifying-the-bottleneck.md).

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
- LLD counterpart: [LLD worked example](../../06-lld/00-methodology/06-worked-example-end-to-end.md).
