---
module: "System Design / Interview Templates"
topic: "Interview Anti-Patterns"
subtopic: "Six communication and design failures that get strong engineers rejected, and the scripted fix for each"
prerequisites: ["../01-frameworks/01-hld-template.md"]
difficulty: "intermediate"
tags: ["interview", "anti-patterns", "communication", "n-plus-one", "spof"]
status: "unread"
---

# Interview Anti-Patterns: How to Fail

```mermaid
flowchart LR
    A["Prompt: Design X"] --> B{"Asked questions first?"}
    B -->|"No"| F1["Eager Beaver"]
    B -->|"Yes"| C{"Complexity justified by math?"}
    C -->|"No"| F2["Buzzword Bingo"]
    C -->|"Yes"| D{"Thinking out loud?"}
    D -->|"No"| F3["Silent Monk"]
    D -->|"Yes"| E{"Every arrow has a failure story?"}
    E -->|"No"| F4["Magician / N+1 / SPOF"]
    E -->|"Yes"| P["Pass signal"]
```

## 1. The Problem & Intuition

Most rejected candidates do not lack knowledge. They fail on behaviours the interviewer can observe in the first ten minutes: they start drawing before they know the scale, they name five technologies they cannot justify, they go quiet, or they draw arrows that hide the hard part. An interviewer has 45 minutes and no access to your head, so anything you do not say aloud is scored as absent. This file owns the "how you fail" list; the time budget and self-grading rubric live in the [prep toolkit](../04-practice-and-prep/01-prep-toolkit.md), and the full flow is in the [HLD template](../01-frameworks/01-hld-template.md).

The six anti-patterns below are the recurring ones. Each has the same shape: a tempting shortcut, the signal it sends, and a one-sentence script that replaces it.

## 2. First-Principles Mechanics

Interviewers score against a rubric that, in most loops, has four axes: requirements and scoping, design soundness, depth and trade-offs, and communication. Each anti-pattern maps to one axis.

| Anti-pattern | Rubric axis it damages | What the interviewer concludes | Replacement behaviour |
|---|---|---|---|
| Eager Beaver | Requirements | Designs blind; 100 users and 100M users get the same answer | Spend about 5 minutes on scale, scope, and latency questions |
| Buzzword Bingo | Design soundness | Resume-driven; cannot reason about cost | Start with one server plus one SQL database; add parts only when a number demands it |
| Silent Monk | Communication | Stuck; no visible thought process | Narrate trade-offs: "User-ID key makes lookups easy but a celebrity makes a hot shard, so Post-ID" |
| Magician | Depth | Arrows hide the hard part | For every arrow, state what happens when it breaks |
| N+1 Nightmare | Depth (data access) | Will ship the classic production bug | Batch: collect IDs, fetch in one query |
| Single Point of Failure | Reliability | Not thinking about outages | Primary plus replicas, redundant load balancers, tested failover |

### Eager Beaver

The prompt is "Design Twitter" and the candidate immediately draws a database. Twitter for 100 people and for 100 million people are different systems, and the "Like" button and the search bar are different projects. Ask: "How many users? News feed or DMs? Is a 2-second delay before a tweet appears acceptable?"

### Buzzword Bingo

"I will use Kafka, Kubernetes, Elasticsearch, and Cassandra" is a red flag when a single PostgreSQL instance would do. Start deliberately simple, then add complexity only at a bottleneck: "10 million users? One SQL database will not hold the write load, so now we shard."

### Silent Monk

Three minutes of silence while you do math in your head reads as having no idea. Think aloud: "I'm choosing between caching by user ID or post ID. User ID makes it easy to find all of a user's posts, but a celebrity would turn that into a hot key. So I'll key by post ID."

### Magician

A box called "Notification Service" with an arrow to "Users" explains nothing. What if the phone is off? Is the message dropped, held, retried? For every arrow state the failure behaviour: "If the user is offline the service parks the message in a queue and retries every 5 minutes until the device connects."

### N+1 Nightmare

A feed loads 50 posts and then issues one query per post for the author's avatar. That is 1 query for the posts plus 50 for authors, hence "N+1". It is one of the most common causes of production slowdowns. Fix by batching: fetch 50 posts, collect the 50 distinct author IDs, fetch all profiles in one `IN (...)` query.

### Single Point of Failure

Ten million users behind one load balancer and one database means one unplugged machine ends the business. Use a primary for writes with read replicas, and promote a replica automatically if the primary dies. Redundancy only counts if failover has been tested.

## 3. Worked Numerical / Trace Example

Cost of the N+1 pattern in a feed service, assuming 0.5 ms per intra-datacenter database round trip (an assumption; see [numbers to know](../../08-reference/numbers-to-know.md) for real ranges).

1. Naive: 1 query for posts + 50 author queries = **51 round trips** x 0.5 ms = **25.5 ms** of pure database latency per feed load, serial.
2. Batched: 1 query for posts + 1 `IN` query for authors = **2 round trips** x 0.5 ms = **1 ms**.
3. At a peak of 20,000 feed loads/s: naive = 20,000 x 51 = **1,020,000 queries/s**; batched = 20,000 x 2 = **40,000 queries/s**. That is a 25.5x reduction in database load from one design decision.
4. At roughly 10,000 simple reads/s per primary, 1,020,000 queries/s needs about 100 shards, while 40,000 queries/s needs 4 (or one replica set with a cache). The naive query pattern is what pushes a candidate into drawing a hundred-shard cluster, so one anti-pattern manufactures the next (Buzzword Bingo).

## 4. Minimal Code / Config / Execution Pattern

Batching fix, in Python with a generic DB interface:

```python
def load_feed(db, user_id, limit=50):
    posts = db.query(
        "SELECT id, author_id, body FROM posts "
        "WHERE author_id IN (SELECT followee_id FROM follows WHERE follower_id = %s) "
        "ORDER BY created_at DESC LIMIT %s",
        (user_id, limit),
    )
    author_ids = sorted({p["author_id"] for p in posts})
    authors = db.query(
        "SELECT id, name, avatar_url FROM users WHERE id = ANY(%s)",
        (author_ids,),
    )
    by_id = {a["id"]: a for a in authors}
    return [{**p, "author": by_id[p["author_id"]]} for p in posts]
```

Opening script that avoids Eager Beaver and Buzzword Bingo at once:

```text
"Instead of jumping straight into microservices, I'd like to start with a simple
monolith and a SQL database to establish the core data flow. Then we can calculate
our expected scale and introduce complexity, like caching or sharding, only where
the math proves we have a bottleneck."
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Still clarifying at minute 12 | No design on the board | Over-asking, fear of assumptions | Cap at 3-4 sharp questions, state assumptions, move on |
| Technology listing | Interviewer asks "why Kafka?" and you stall | Names chosen before requirements | Attach a one-line reason to every component as you place it |
| Mid-design silence | Interviewer starts hinting | Solving internally | Say the options and the trade-off even if unresolved |
| Arrows without failure paths | "What if that breaks?" ends the answer | Happy-path thinking | Annotate each arrow with timeout, retry, and fallback |
| Per-row lookups in a loop | Latency scales with list length | Object-at-a-time thinking | Batch IDs; use joins or `IN` queries |
| One of everything | Whole product down on one failure | Drew boxes, not redundancy | Replicas, standby, load balancer pair, practiced failover |

What breaks first in practice: communication, not content. A candidate who knows the right answer but narrates nothing is indistinguishable from one who does not, and the interviewer's notes will say "unclear thought process." The cheapest fix is to rehearse out loud against a timer; see the [45-minute walkthrough](../04-practice-and-prep/06-45-minute-walkthrough.md).

## 6. Interview Angles

**[Easy] Why not start by drawing the database?**
Because the right database depends on scale, read/write ratio, and consistency needs, none of which you know yet. Asking first shows you design for requirements, not habit.
**Cross-questions to expect:** Which two questions would you ask first? How do you decide when to stop clarifying?
**Trap:** Asking ten questions. Over-clarifying burns the deep-dive time; ask 3-4 and state assumptions.

**[Medium] You proposed Kafka. Why not a simple job table?**
Justify with a number or a failure: if throughput, replay, or fan-out to several consumers is required, Kafka earns its place; if a few hundred jobs per second with one consumer, a table and a worker is cheaper to operate.
**Cross-questions to expect:** What is the operational cost of Kafka? At what QPS does the job table fail?
**Trap:** Defending the tool by reputation instead of by the requirement it satisfies.

**[Hard] Walk me through what happens on every arrow in your diagram when the downstream is slow, not down.**
Slow is worse than down: threads pile up waiting. Each arrow needs a timeout, a bounded queue or bulkhead, a retry policy with jitter and idempotency, and a fallback. Slow is worse than down because a dead host fails fast with a connection error, while a slow one holds a thread for the full timeout: at 1,000 requests/s and a 30 s timeout that is 30,000 threads in flight (Little's law), far more than any pool. See [failure recovery](./02-failure-recovery-playbook.md) and the [bulkhead](../../09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md) and [retry](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md) patterns, and [overload control](../../03-scaling/06-overload-control-and-timeouts.md).
**Cross-questions to expect:** How do you size the timeout? What is your retry budget?
**Trap:** Describing only the "down" case; a hung dependency is the more common cascade.

## 7. Takeaways & Connections

- Most rejections are communication failures: ask first, justify every component, narrate, and annotate failures.
- Start simple, scale on evidence; the number should justify the box.
- Batch data access; N+1 turned 40k QPS into 1M QPS in the trace above.
- Eliminate single points of failure, then test the failover.
- Next: [Failure Recovery Playbook](./02-failure-recovery-playbook.md), [HLD template](../01-frameworks/01-hld-template.md), [pattern-level anti-patterns](../../09-patterns/03-migration-and-pitfalls/02-anti-patterns.md), [staff-signal convention](../01-frameworks/05-staff-signal-convention.md), [Prep Toolkit](../04-practice-and-prep/01-prep-toolkit.md).
