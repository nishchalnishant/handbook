---
module: "System Design / Interview Templates"
topic: "45-Minute Interview Walkthrough"
subtopic: "Phase-by-phase pacing rubric with a minute-by-minute photo-app trace"
prerequisites: ["../01-frameworks/01-hld-template.md", "03-mock-interview-problems.md"]
difficulty: "advanced"
tags: ["interview", "pacing", "timing", "sde-3", "deep-dive"]
status: "unread"
---

# The 45-Minute Walkthrough

```mermaid
flowchart LR
    A["0-5 Scope"] --> B["5-10 Estimate"] --> C["10-20 HLD"] --> D["20-35 Deep dive"] --> E["35-45 Wrap"]
```

## 1. The Problem & Intuition

The [HLD template](../01-frameworks/01-hld-template.md) says what to cover; this lesson is about when. The most common senior-level failure is not a wrong answer; it is spending 20 minutes on requirements and 3 on the deep dive. Interviewers fail candidates on pacing and depth allocation far more often than on missing knowledge, because the senior signal lives in the deep dive and you never reach it. Depth allocation is a skill; rehearse the clock.

## 2. First-Principles Mechanics

| Time | Phase | You produce | You must not |
|---|---|---|---|
| 0-5 | Scope and requirements | Functional and non-functional requirements, one scope cut | Start drawing architecture |
| 5-10 | Estimation | 2-3 numbers, each tied to a decision | Estimate for its own sake |
| 10-20 | High-level design | End-to-end happy path, labeled boxes | Optimize prematurely |
| 20-35 | Deep dive | 1-2 components in real depth | Stay shallow across everything |
| 35-45 | Bottlenecks and wrap | SPOFs, trade-offs, "with more time" | Discover a fatal flaw with 1 minute left |

### 0-5: Scope and requirements

Agree on what before how, aloud.
- Functional: 3-5 core operations ("post a tweet, view a feed, follow a user"; park DMs, ads, search explicitly).
- Non-functional, only those that change the design: scale, latency, consistency, availability ("feed under 200 ms, eventual consistency OK, read-heavy 100:1").
- One scope cut: name what you exclude and why.
- Pacing trap: over-clarifying. Ask 3-4 sharp questions, state assumptions ("100M DAU, read-heavy; correct me if off").
- Transition: "That's my scope. Let me size it before I design."

### 5-10: Estimation

Numbers must drive a decision.
- Traffic: DAU to QPS (average, then 3-5x peak); read:write ratio.
- Storage: item size x volume x time x replication; land on per year.
- A bottleneck number if relevant (video egress).
- Every number ends in "therefore": "230 writes/s average but 1,150/s peak, therefore one primary is fine and I don't need sharding yet"; "36 PB/year, therefore cold data tiers to object storage."
- Pacing trap: six numbers. Two or three that each settle a choice.
- Transition: "So the design handles ~1k writes/s peak and tiers storage. Here's the architecture."

### 10-20: High-level design

Client, load balancer, services, data stores; then walk one request end to end.
- Start simple and correct; a working monolith-ish diagram beats a half-drawn microservices mesh.
- Label arrows with what flows and why (sync/async, protocol).
- Cover write and read paths; most designs live or die on the read path.
- Name each data store with a one-line reason.
- Pacing trap: adding Kafka, CDN, and 4 caches before the basic flow exists.
- Transition: "That's the flow. The interesting part is [X]; let me go deep there." Let the interviewer redirect.

### 20-35: The deep dive (decides your level)

Fifteen minutes, a third of the interview. Pick where the hard problem lives: the consistency hotspot (booking, payment, counter), the scale bottleneck (fan-out, hot key, celebrity), or the data model that makes or breaks the query. For the component, hit the SDE-3 checklist:
1. The specific mechanism ("cache-aside, 30 s TTL + jitter, single-flight on miss", not "use a cache").
2. The failure mode and how you detect and handle it.
3. The quantified trade-off ("one extra DB round trip per key per TTL; acceptable because...").
4. The rejected alternative ("write-through doubled write latency").

This is the line between mid-level and senior: breadth ("I'd also add monitoring, a CDN...") is hedging; depth on the one hard thing is the signal. If the interviewer is quiet: "There are two hard parts, [A] and [B]. Which would you like deeper?"

### 35-45: Bottlenecks, trade-offs, wrap

- Volunteer the SPOF ("the coordinator is my single point of failure; HA with tested failover").
- Name the bottleneck at 10x scale and how you would address it.
- State one conscious trade-off and the condition to flip it ("eventual consistency; for financial data I'd use quorum reads and eat the latency").
- "With more time I'd..." 2-3 items.
- Pacing trap: a fatal flaw at minute 44. Do a "does the happy path work end to end?" pass near minute 33.

### Tier-specific timing

- **Easy** (URL shortener, rate limiter): little architecture to draw, so spend more of the deep-dive budget on scale and edge cases.
- **Medium** (Instagram, WhatsApp): the fan-out, feed, or delivery mechanism is the deep dive.
- **Hard** (payments, stock exchange, Ticketmaster): you may not finish the HLD, which is expected; go deep on the consistency-critical path early.

## 3. Worked Numerical / Trace Example

Minute-by-minute for "Design a photo-sharing app" (the full design is in [instagram](../../05-hld-problems/02-medium/instagram.md); the feed mechanism is in [twitter-news-feed](../../05-hld-problems/02-medium/twitter-news-feed.md)). Each row says what you say and what appears on the board.

| Minute | You say | On the board |
|---|---|---|
| 0:00-0:30 | "So: upload a photo, follow people, see a feed. I'll park DMs, stories and ads." | Three bullets under FUNCTIONAL, one line CUT |
| 0:30-4:00 | Three questions: scale? ("100M DAU"), read or write heavy? ("read-heavy"), freshness? ("feed under 200 ms, a few seconds stale is fine") | NF line: 100M DAU, feed < 200 ms, eventual OK |
| 4:00-5:00 | "That's my scope; let me size it." | Horizontal rule |
| 5:00-8:30 | "100M DAU x 0.2 photos a day is 20M a day. Divide by 86,400: about 231 writes a second, 1,157 at a 5x peak. Therefore one primary handles metadata writes; sharding is not needed yet." | `20M/day -> 231/s -> 1.2k/s peak` |
| 8:30-9:15 | "At 50 reads per write that is 11.6k reads a second average and about 58k at peak. Therefore reads need a cache." | `reads 11.6k avg, 58k peak` |
| 9:15-10:00 | "20M x 1.5 MB is 30 TB a day raw. With thumbnails and 3 replicas call it 100 TB a day, 36.5 PB a year. Therefore photos go to object storage and cold ones tier down." | `30 TB/day -> ~100 TB/day -> 36.5 PB/yr` |
| 10:00-18:00 | "Upload: client asks the upload service for a presigned URL and sends bytes straight to object storage, so app servers never carry 1.5 MB bodies. Read: client, CDN for images, feed service, feed cache, metadata DB." | Boxes: Client, CDN, LB, Upload svc, Object store, Metadata DB, Feed svc, Redis; two coloured arrows, one per path |
| 18:00-20:00 | "The hard part is the feed: some accounts have 100M followers. I'll go deep there unless you prefer something else." | Circle the Feed svc box |
| 20:00-26:00 | Mechanism: "Push for normal accounts: a fan-out worker does ZADD of the post ID into each follower's Redis sorted set. At 1,157 posts/s peak and 200 followers on average that is 231k feed writes a second, which a sharded Redis handles." | `ZADD feed:{u} ts post_id`; arithmetic: 1,157 x 200 = 231,400 |
| 26:00-30:00 | Rejected alternative and failure: "Pure push breaks for a 100M-follower account: one post is 100M writes. So celebrities are pulled at read time and merged. If the fan-out queue lags, feeds go stale but stay available; I alert on queue age." | Second path from celebrity posts into the read merge; `queue age` alert |
| 30:00-33:00 | Quantified trade-off: "Hybrid adds a merge on the read path: one extra query for the celebrities a user follows. I accept that for bounded write amplification." | Note beside merge box |
| 33:00-35:00 | Self-check: "Upload, then object store, then metadata row, then fan-out, then feed read. A photo whose metadata write failed would be orphaned in storage, so I'd GC unreferenced objects." | Trace the arrows with a finger, add GC job box |
| 35:00-43:00 | "SPOF: the feed cache cluster. It has replicas, and on a total loss we rebuild feeds from the metadata DB, slowly. At 10x I shard metadata by user ID. If the product needed read-your-writes I'd route a user's own reads to the primary." | Mark SPOF, `10x: shard by user_id` |
| 43:00-45:00 | "With more time: SLOs and monitoring, regional DR, and the stories feature I cut." | Three-item list |

Arithmetic check: 20M / 86,400 = 231.5; 231.5 x 5 = 1,157; 231.5 x 50 = 11,574; 1,157 x 50 = 57,870; 100 TB x 365 = 36,500 TB = 36.5 PB; 1,157 x 200 = 231,400.

## 4. Minimal Code / Config / Execution Pattern

Reusable timing template (copy to the top of your whiteboard):

```text
 0-5   SCOPE      F: ____ ____ ____   NF: scale ____ latency ____ consistency ____
                  CUT: ________   "That's my scope. Let me size it."
 5-10  ESTIMATE   DAU ___ -> avg QPS ___ -> peak ___ ; storage/yr ___
                  each number ends "therefore ____"
10-20  HLD        Client > LB > services > stores ; write path ; read path
                  "Interesting part is ____; going deep."
20-35  DEEP DIVE  mechanism / failure mode / quantified trade-off / rejected alt
35-45  WRAP       SPOF ____  10x bottleneck ____  flip condition ____  more time: ____
```

A self-timing script for practice: log the minute at which you finish each phase and compare against the budget.

```python
BUDGET = {"scope": 5, "estimate": 10, "hld": 20, "deep_dive": 35, "wrap": 45}

def pacing_report(actual: dict) -> list[str]:
    """actual: phase -> minute at which you moved on. Returns overruns."""
    return [
        f"{phase}: {actual[phase] - limit:+d} min vs budget"
        for phase, limit in BUDGET.items()
        if phase in actual and actual[phase] > limit
    ]

print(pacing_report({"scope": 9, "estimate": 14, "hld": 24, "deep_dive": 36, "wrap": 45}))
# ['scope: +4 min vs budget', 'estimate: +4 min vs budget', 'hld: +4 min vs budget', 'deep_dive: +1 min vs budget']
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Still clarifying at minute 12 | Scored as unable to prioritize | Over-asking | Cap at 5 minutes, state assumptions |
| 10 minutes of estimation, no decisions | Ritualistic, not analytical | Numbers without conclusions | Every number ends in "therefore" |
| 20 minutes drawing, no deep dive | Breadth only | No hard stop | Hard-stop HLD at minute 20 |
| Shallow across 6 components | Reads as hedging | Fear of picking | Go deep on 1-2; "the rest is standard" |
| No failure modes mentioned | Happy-path thinker | Did not self-critique | Volunteer one SPOF and one bottleneck |
| Flaw found at minute 44 | No time to fix | No mid-point check | Self-check around minute 33 |

What breaks first in practice: the transition at minute 10 and minute 20. Candidates keep refining the current phase because it feels safe. Put a visible clock mark and move on even if the phase feels unfinished.

## 6. Interview Angles

**[Easy] How should you split 45 minutes?**
5 scope, 5 estimation, 10 HLD, 15 deep dive, 10 bottlenecks and wrap.
**Cross-questions to expect:** What do you cut if you are behind? When do you skip estimation?
**Trap:** Giving equal time to every phase.

**[Medium] The interviewer is silent after your HLD. What do you do?**
Do not fill time with breadth. Say "there are two hard parts, A and B; which would you like deeper?" or pick the one with the consistency or scale hotspot.
**Cross-questions to expect:** How do you choose between them? What if they pick your weaker area?
**Trap:** Adding more boxes.

**[Hard] It is a hard-tier problem (payments, stock exchange) and you are at minute 25 with the HLD half done. What now?**
Stop broadening; commit to the consistency-critical path (idempotency, ordering, atomic state transitions), say what you are deferring, and cover it as "with more time". See [payment system](../../05-hld-problems/03-hard/payment-system.md) and [stock exchange](../../05-hld-problems/03-hard/stock-exchange.md).
**Cross-questions to expect:** What invariant must never break? How do you prove it?
**Trap:** Trying to finish the diagram.

## 7. Takeaways & Connections

- Five phases: 0-5, 5-10, 10-20, 20-35, 35-45; protect the 15-minute deep dive.
- Numbers must produce decisions; depth on one hard thing beats breadth.
- Volunteer SPOFs and flip conditions before being asked.
- Related: [HLD template](../01-frameworks/01-hld-template.md), [Mock Interview Problems](./03-mock-interview-problems.md), [SDE-3 Rapid-Recall Bank](./05-sde3-rapid-recall-bank.md), [capacity estimation](../02-cheat-sheets/02-capacity-estimation.md), [HLD methodology playbook](../../05-hld-problems/00-methodology/07-interview-playbook.md).
