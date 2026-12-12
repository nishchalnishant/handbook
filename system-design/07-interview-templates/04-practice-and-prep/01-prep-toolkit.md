---
module: "System Design / Interview Templates"
topic: "Prep Toolkit"
subtopic: "Four-week study plan, self-grading rubric, company emphasis, and security cheat sheet"
prerequisites: ["../03-pitfalls-and-recovery/01-interview-anti-patterns.md"]
difficulty: "beginner"
tags: ["interview-prep", "study-plan", "self-assessment", "security"]
status: "unread"
---

# The Prep Toolkit

```mermaid
flowchart LR
    W1["Week 1: Basics"] --> W2["Week 2: Scaling and async"]
    W2 --> W3["Week 3: Deep dives"]
    W3 --> W4["Week 4: Timed mocks"]
    W4 --> G["Self-grade each run"]
    G -->|"gap found"| W2
```

## 1. The Problem & Intuition

Cramming system design in one weekend fails because the material is a web of trade-offs, not a list of facts; the connections need time to settle. Memorizing diagrams fails differently: the first "why" from the interviewer exposes it. The [45-minute walkthrough](./06-45-minute-walkthrough.md) owns a minute-by-minute script; this toolkit gives a schedule that builds understanding in layers, a rubric that grades the behaviours interviewers score, and a few company-specific emphases.

## 2. First-Principles Mechanics

### The four-week plan

| Week | Study | Goal |
|---|---|---|
| 1. Basics | Load balancers, caching (Redis), CDNs, sharding, SQL vs NoSQL | Design a simple app (basic Twitter clone) for 100,000 users |
| 2. Scaling and async | Message queues (Kafka), microservices, API gateways, replication | Explain how to fix the app when it crashes or gets too busy |
| 3. Deep dives | How Redis works internally, Cassandra vs PostgreSQL, multi-region scaling | Survive "what if we have 1 billion users?" |
| 4. Practice | Nothing new | Explain aloud for 45 minutes; design Uber, Ticketmaster, YouTube against a timer |

### What to study and in what order

The topic checklist behind weeks 1 to 3: load balancing, caching (strategies and invalidation), databases (SQL vs NoSQL, indexing, replication, sharding), message queues, CDNs, object storage, API design (REST, GraphQL, pagination, rate limiting), consistent hashing, CAP, and microservice boundaries. Advanced extras once those are solid: Raft and Paxos, Bloom filters, Merkle trees, leader election, distributed locks, event sourcing and CQRS, service meshes. Practice problems climb a ladder so each one reuses earlier blocks:

| Tier | Problems | Concepts they exercise |
|---|---|---|
| Easy | URL shortener, Pastebin, rate limiter | Base62 IDs, read-heavy caching, object storage and TTL, token bucket and sliding window |
| Medium | News feed, Instagram, chat, notifications, autocomplete | Fan-out, media and CDN, WebSocket ordering and delivery guarantees, priorities, tries |
| Hard | YouTube/Netflix, Maps, distributed file system, search engine, payments | Transcoding and adaptive streaming, graph routing and tiles, chunking and metadata service, inverted index, idempotency and exactly-once |

### The five-step flow and its time budget

A 45 to 60 minute interview follows five steps, and the budget is what keeps you from spending 30 minutes on one database schema. **Requirements (3-5 min):** functional scope, non-functional targets (scale, latency, consistency vs availability), constraints, and what is out of scope. **Estimation (2-3 min):** DAU/MAU, read/write ratio, QPS, storage, bandwidth; the full numbers and method are in [capacity estimation](../02-cheat-sheets/02-capacity-estimation.md); the short list is that 1 day is about $10^5$ seconds, a text message about 100 B, a compressed image about 200 KB, a minute of video about 50 MB, a metadata row about 1 KB ([numbers-to-know](../../08-reference/numbers-to-know.md)). **High-level design (10-15 min):** clients, load balancer, gateway, services, cache, database, object store, queue, CDN, and the data flow between them. **Deep dive (15-20 min):** follow the interviewer's lead into schema, caching, partitioning, queues, API design, or the scaling bottleneck, stating the trade-off at each choice. **Wrap-up (3-5 min):** name bottlenecks and single points of failure, monitoring and alerting, and what changes at 10x growth.

Communication matters as much as content: think aloud, draw, offer "we could do X, but the trade-off is Y", ask clarifying questions, prioritize the important components, say "I'm not sure, but I would research Z" rather than bluff, and drive the conversation instead of waiting to be asked. Study real architectures through engineering blogs (Meta, Netflix, Uber, Stripe) so your building blocks have concrete numbers behind them.

### The self-grading rubric

Score each practice run 1 to 4 on three rules. 1 is a clear fail and 4 is a clear pass; 2 and 3 are partial.

| Rule | Score 1 | Score 4 |
|---|---|---|
| Asked questions first | Started drawing immediately | Asked 3 smart scale questions before drawing |
| Explained choices | "I will use Kafka." | "A queue like Kafka, because video processing is slow and the user should not wait on a loading screen." |
| Discussed failure | "The app works perfectly." | "If the database crashes, the load balancer switches to the standby." |

If you cannot explain why you chose a database, fail that run on rule 2.

### Company emphasis

- **Amazon:** Leadership Principles, customer obsession. Stress reliability and alarms: "I will add an alarm that pages an engineer if latency gets too high."
- **Meta:** speed and massive scale (billions of users). Reach for caching, CDNs, and sharding early.
- **Google:** deep computer science. Expect "how does the database actually store data on disk?"; know B-trees and consistent hashing.
- **Apple:** privacy and hardware. Mention end-to-end encryption and on-device computation rather than shipping private data to servers.

### Security cheat sheet

If asked "How is this secure?":
1. **HTTPS/TLS** encrypts data in transit, so network eavesdroppers cannot read passwords.
2. **OAuth and short-lived tokens (JWTs)** that expire, for example every 15 minutes, so you never store raw passwords.
3. **Encryption at rest** (keys in a KMS), so a stolen disk is unreadable.

## 3. Worked Numerical / Trace Example

Scoring one practice run of "Design a URL shortener" (a 45-minute mock).

| Rule | What happened | Score |
|---|---|---|
| Questions first | Asked DAU and read/write ratio, but not latency target | 3 |
| Explained choices | Said "DynamoDB" without a reason for the first 10 minutes, then justified it by key-value access | 2 |
| Failure discussion | Covered cache miss and replica failure; did not discuss ID-generator outage | 3 |

Total 8 of 12. The lowest-scoring rule becomes next session's focus (rule 2: attach a reason to every component the moment you place it). Track totals across runs: 8, 9, 10, 11 shows a trend; a stuck 8 means the rehearsal is not targeting the weakness.

## 4. Minimal Code / Config / Execution Pattern

Practice log template:

```text
Date:            ____    Problem: ________    Timer: 45:00
Phase times:     scope __/5  estimate __/3  HLD __/12  deep dive __/17  wrap __/5
Rule 1 (asked first):   _/4   evidence: ________
Rule 2 (explained why): _/4   evidence: ________
Rule 3 (failure):       _/4   evidence: ________
Total: __/12   Weakest rule: ____   Next drill: ____
Opening script:
"Before drawing, three questions: daily active users? latency requirement?
 read-heavy or write-heavy?"
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Cramming | Blank under follow-ups | No spaced repetition | Follow the four-week schedule, short daily sessions |
| Memorized diagrams | "Why" questions stall you | Studied outputs, not trade-offs | Grade yourself on rule 2 |
| Reading only | Fluent on paper, silent on whiteboard | No spoken practice | Week 4 aloud against a timer |
| Over-tuning to one company | Weak outside that style | Treating hints as a script | Use emphasis as seasoning on a solid base |
| Red-flag habits | Interviewer disengages | The six behaviours catalogued in [interview anti-patterns](../03-pitfalls-and-recovery/01-interview-anti-patterns.md) | Run the five-step flow; state one trade-off per component; name failure of each box |
| Skipping security | Fumble "how is it secure" | Treated as an afterthought | Memorize the three-point answer |

What breaks first in practice: week 4 gets squeezed and spoken practice is skipped, which is the one activity that most correlates with interview performance.

## 6. Interview Angles

**[Easy] What three clarifying questions open a design?**
Expected DAU, latency requirement, and read-heavy versus write-heavy.
**Cross-questions to expect:** What changes if it is write-heavy? How do you turn DAU into QPS?
**Trap:** Asking questions that do not change the design.

**[Medium] "How is this secure?"**
TLS in transit, short-lived tokens via OAuth rather than stored passwords, encryption at rest with a KMS.
**Cross-questions to expect:** How do you revoke a JWT? Where are keys stored and rotated?
**Trap:** Saying "we use HTTPS" and stopping.

**[Medium] You have 45 minutes. How do you split the time and what do you cut if you run late?**
Roughly 5 minutes of requirements, 3 of estimation, 12 of high-level design, 17 of deep dive, and 5 of wrap-up. If running late, cut estimation precision (round numbers) and breadth in the deep dive, never the requirements or the failure discussion.
**Cross-questions to expect:** What if the interviewer redirects mid-design? (Follow the hint and note where you will return.) Which numbers do you memorize?
**Trap:** Spending the first 20 minutes on one component and never presenting an end-to-end design.

**[Hard] How would you tailor the same design for Google versus Amazon?**
Same core; for Google go one level deeper into storage internals and algorithms (B-tree vs LSM, consistent hashing), for Amazon emphasize operational ownership: alarms, SLOs, rollback, customer impact.
**Cross-questions to expect:** What SLO would you set? Which metric pages someone?
**Trap:** Changing the architecture rather than the emphasis.

## 7. Takeaways & Connections

- Layer the learning over four weeks; spend the last week speaking, not reading.
- Grade behaviours (ask, justify, fail-test), not diagram beauty.
- Company emphasis adjusts depth, not fundamentals.
- Next: [Interview question bank](./02-interview-question-bank.md), [Mock Interview Problems](./03-mock-interview-problems.md), [45-Minute Walkthrough](./06-45-minute-walkthrough.md), [HLD template](../01-frameworks/01-hld-template.md), [capacity estimation](../02-cheat-sheets/02-capacity-estimation.md).
