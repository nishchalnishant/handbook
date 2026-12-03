---
module: "System Design / HLD Problems"
topic: "Step 8: Practice Drills"
subtopic: "Timed prompt-only drills in four tiers with self-check against solved problems"
prerequisites: ["07-interview-playbook.md"]
difficulty: "intermediate"
tags: ["hld", "methodology", "practice", "drills"]
status: "unread"
---

# Step 8: Practice Drills

```mermaid
flowchart LR
    T["Set timer"] --> P["Produce 5 artifacts"]
    P --> S["Stop timer"]
    S --> C["Compare to solved problem"]
    C --> R["Note where reasoning diverged"]
```

## 1. The Problem & Intuition

Reading the process is necessary but not sufficient. The skill is running it under time pressure with no worked example in front of you, and the usual failure is practicing by reading finished solutions, which trains recognition, not derivation. These drills are prompts only. Do not open the linked self-check until you have produced your own full output: a written requirements list, capacity numbers, an API table with a storage decision, a justified diagram, and one real deep dive.

## 2. First-Principles Mechanics

### How to run a drill

1. Set a timer for the tier.
2. Write the requirements list ([Step 1](01-requirements-and-scope.md)) from the prompt alone, inventing clarifying answers, or better, with a friend as interviewer.
3. Produce in order: capacity numbers ([2](02-capacity-estimation.md)), API and data model ([3](03-api-and-data-model.md)), diagram with every box justified ([4](04-deriving-the-architecture.md)), one deep dive ([5](05-identifying-the-bottleneck.md)).
4. Stop the timer; open the self-check; compare structurally. Did you land in a similar tier? Did you pick the same bottleneck, and if not, did your numbers stress yours more than theirs?

Different valid architectures exist at the same scale; the goal is not to match the diagram but to check that every box and deep-dive claim traces to a requirement or number.

### Tier 1: 25 minutes (fundamentals rep)

1. Design a URL shortener. Self-check: [url-shortener.md](../01-easy/url-shortener.md)
2. Design a Pastebin-like service. Self-check: [pastebin.md](../01-easy/pastebin.md)
3. Design a rate limiter as a hosted service (HLD: where it sits in the request path and how it scales, not the LLD library). Self-check: [rate-limiter.md](../01-easy/rate-limiter.md)
4. Design a unique ID generator for a distributed system at high throughput with no central bottleneck. Self-check: [unique-id-generator.md](../01-easy/unique-id-generator.md)

### Tier 2: 40 minutes (one dominant scaling theme)

5. Design a distributed key-value store. Self-check: [key-value-store.md](../01-easy/key-value-store.md)
6. Design a real-time leaderboard for millions of concurrent players. Self-check: [leaderboard.md](../01-easy/leaderboard.md)
7. Design a notification service (email, SMS, push) with delivery guarantees. Self-check: [notification-service.md](../02-medium/notification-service.md)
8. Design typeahead/autocomplete with sub-100 ms latency. Self-check: [typeahead-search.md](../02-medium/typeahead-search.md)

### Tier 3: 50-60 minutes (ambiguous, multi-component)

9. Design Twitter's news feed (fan-out on write vs read, celebrity skew). Self-check: [twitter-news-feed.md](../02-medium/twitter-news-feed.md)
10. Design a WhatsApp-like chat system with receipts and offline delivery. Self-check: [chat-system.md](../03-hard/chat-system.md)
11. Design a ride-sharing service matching riders to nearby drivers. Self-check: [ride-sharing.md](../03-hard/ride-sharing.md)
12. Design a distributed cache as shared infrastructure. Self-check: [distributed-cache.md](../03-hard/distributed-cache.md)
13. Design an ad click aggregator for near-real-time counts. Self-check: [ad-click-aggregator.md](../03-hard/ad-click-aggregator.md)

### Tier 4: no self-check (unseen prompts)

No solved problem exists for these. Self-check against the [signal table](04-deriving-the-architecture.md#the-signal-table) and the [staff signal convention](../../07-interview-templates/01-frameworks/05-staff-signal-convention.md): does every box trace to a requirement or number, and does the deep dive hit mechanism, failure mode, tradeoff, and rejected alternative?

14. Design a group expense-splitting service (Splitwise-like) at 50M users: settlement computation, notification fan-out on new expenses, consistency around balances.
15. Design a flight/train seat availability and booking system: high read concurrency on seat maps, strict consistency at booking to prevent double-booking, low write volume relative to reads.
16. Design a live-polling/audience Q&A system (Slido-like): thousands of concurrent participants per event, real-time result updates, short bursty load.

## 3. Worked Numerical / Trace Example

A model Step 2 for Drill 1 (URL shortener), to calibrate the level of detail expected in 5 minutes. Assume 100M new URLs/month, 100:1 read:write, 500 B per record, 5-year retention.

- Writes/day = 100M / 30, about 3.3M; write QPS = 3.3M / 100,000 = **33/s**; peak 3x = about 100/s.
- Read QPS = 33 x 100 = **3,300/s**; peak about 10,000/s.
- Records in 5 years = 100M x 12 x 5 = 6B; storage = 6B x 500 B = **3 TB**.
- Read bandwidth = 3,300 x 500 B = about 1.65 MB/s, trivial.
- Reading: a few thousand QPS and low TB means cache plus replicas, no heavy sharding by QPS; 6B keys is where partitioning and ID generation (7 base62 characters give 62^7 = 3.5 trillion) matter. Compare your derivation against [url-shortener.md](../01-easy/url-shortener.md).

Self-grade your own runs with the same rubric: numbers computed (yes/no), tier named, each box cited, deep dive target justified.

## 4. Minimal Code / Config / Execution Pattern

A tiny scorecard to log each drill and see which step slips:

```python
RUBRIC = ["requirements_4_categories", "numbers_computed", "tier_named",
          "api_maps_to_reqs", "every_box_cited", "target_justified",
          "four_ingredients", "finished_in_time"]


def score(done):
    missed = [r for r in RUBRIC if r not in done]
    return len(done), missed


print(score({"requirements_4_categories", "numbers_computed", "every_box_cited"}))
```

Repeat a drill until `missed` is empty twice running, then move up a tier.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Peeking at the solution | Output mirrors the answer exactly | Opened self-check early | Produce all artifacts first |
| Skipping Step 2 | Diagram with no numbers | Time pressure | Do the math; it is cheaper than follow-ups |
| Matching boxes only | Passes by diagram similarity | Wrong comparison criterion | Compare traceability and bottleneck choice |
| Favorite-topic deep dive | Same deep dive every drill | Comfort | Justify target from your numbers |
| No timer | Pacing never improves | Reading, not running | Use the [playbook](07-interview-playbook.md) timer |

What breaks first in practice is Step 2 and Step 5: under pressure candidates jump from requirements to boxes, then run out of time for depth.

## 6. Interview Angles

**[Easy] How should you use a solved problem as a self-check?**
Model answer: after producing your own artifacts, compare tier of architecture, chosen bottleneck, and whether each box traces to a requirement; note where reasoning diverged.
**Cross-questions to expect:** What if your design differs but is valid? (Check that it is justified by the numbers.)
**Trap:** Counting identical boxes as success.

**[Medium] After a drill you cannot justify two of your boxes. What does that tell you?**
Model answer: they came from recall, not derivation. Find the missing symptom in your requirements or numbers; if none exists, remove the box or state the condition that would add it.
**Cross-questions to expect:** How would you phrase that in an interview?
**Trap:** Keeping them "for completeness".

**[Hard] On an unseen prompt (Drill 15, seat booking) what is your bottleneck and why?**
Model answer: the booking write path: strict consistency to prevent double-booking plus bursty contention on hot seats or events, while seat-map reads are cacheable. Mechanism: per-seat atomic claim (conditional update or short-TTL hold) with a version column; tradeoff: held seats reduce availability and need expiry; rejected alternative: global locks. Flip condition: if contention is low, optimistic concurrency alone suffices.
**Cross-questions to expect:** What about payments failing after a hold? (See [saga pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md).) How do you cache seat maps without showing sold seats?
**Trap:** Choosing eventual consistency for the booking path.

## 7. Takeaways & Connections

- Produce all five artifacts before looking; compare traceability, not box counts.
- Log misses against a rubric and repeat until clean, then advance tiers.
- Previous: [07-interview-playbook.md](07-interview-playbook.md). Methodology map: [README](README.md). Solved material: [easy](../01-easy/README.md), [medium](../02-medium/README.md), [hard](../03-hard/README.md).
