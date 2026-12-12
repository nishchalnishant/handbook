---
module: "System Design / Interview Templates"
topic: "Interviewer Follow-Up Question Bank"
subtopic: "Fourteen interruption questions across databases, caching, queues, architecture, and behavioral, with 60-second answers"
prerequisites: ["01-prep-toolkit.md"]
difficulty: "beginner"
tags: ["interview", "follow-up", "question-bank", "foundations"]
status: "unread"
---

# The "Gotcha" Question Bank

```mermaid
flowchart LR
    Q["Interviewer interrupts"] --> C["Claim"]
    C --> M["Mechanism"]
    M --> N["Number or example"]
    N --> F["Failure mode / when it flips"]
```

## 1. The Problem & Intuition

You will be interrupted mid-diagram. The questions are short ("what if the cache is full?") and test whether you understand the boxes you drew. Freezing is the failure mode; the cure is having rehearsed a confident 60-second answer. This bank holds exactly 14 questions in five groups: 3 database, 3 caching, 3 message queue, 3 architecture, 2 behavioral. It is the foundation layer; the quantified staff-level deck is the [SDE-3 rapid-recall bank](./05-sde3-rapid-recall-bank.md).

## 2. First-Principles Mechanics

A good answer has four beats: claim, mechanism, concrete example or number, and the condition under which it flips. Interviewers score the last beat highest because it shows you know the limits of your own answer.

| Group | What the interviewer is testing | Beat most often missed |
|---|---|---|
| Database | Scale thresholds, consistency, hot spots | The condition that makes SQL stop working |
| Caching | Hit-rate judgement, eviction, stampede | Workload-dependent definition of "good" |
| Queues | Decoupling, at-least-once, poison messages | What happens on worker crash |
| Architecture | CAP, service boundaries, deploys | Ownership of data, rollout safety |
| Behavioral | Judgement and trade-off communication | Data-backed disagreement |

## 3. Worked Numerical / Trace Example

Q4 below says 60% hit rate may be good or bad. Show the arithmetic at 10,000 read requests/s.

- 60% hit: 40% miss = 4,000 DB reads/s.
- 99% hit: 1% miss = 100 DB reads/s.
- Moving from 60% to 99% cuts DB load 40x. If one database node sustains about 5,000 reads/s, 60% fits barely on one node while 99% leaves 50x headroom. For a per-user feed, where every user's content differs, 60% is respectable; for a shared leaderboard, 60% means the cache key design or TTL is wrong.

## 4. Minimal Code / Config / Execution Pattern

60-second answer template:

```text
Claim:      "Use X."
Mechanism:  "Because it does Y."
Number:     "At about N req/s / T seconds of staleness."
Flip:       "If Z holds, I would switch to W."
```

LRU eviction sketch (Q5):

```python
from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return None
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value):
        self.data[key] = value
        self.data.move_to_end(key)
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Freezing on an interrupt | Long silence | No rehearsed answers | Drill aloud, 60 seconds each |
| Slogan answers ("NoSQL scales better") | Follow-up exposes nothing behind it | No threshold or mechanism | Add the condition and a number |
| Answering the wrong question | Interviewer repeats it | Pattern-matched keywords | Restate the question in one sentence first |
| Over-long answers | Time lost | No stop rule | Four beats, then stop |

What breaks first in practice: the "flip condition" beat. Candidates state what they would do but not when they would not.

## 6. Interview Angles

### Database questions

**[Easy] Q1: Why not use standard SQL for everything?**
"SQL is the default for anything with transactions. It stops being enough when write volume passes what one primary sustains, roughly 5,000 to 10,000 simple writes/s, and you do not need cross-row joins. At 1M writes/s I would use an LSM-based store like Cassandra, which spreads data across hundreds of machines, and keep the money path in SQL." (Store-by-store reasoning: [database selection](../02-cheat-sheets/03-database-selection-tree.md).)

**[Medium] Q2: The read replica is 5 seconds behind the primary. What happens?**
"Users may see stale data: like a post, refresh, and the like is gone for 5 seconds. Fine for a social network; unacceptable for a bank balance, where we could not read from replicas this way."

**[Medium] Q3: How do you handle a hot key such as a celebrity tweet?**
"Millions reading one tweet would crush the shard holding it. Put it in a Redis cache so the database never sees that traffic. If the key is hot enough to saturate one Redis node (around 100,000 ops/s), keep a short-TTL copy in each app server's local memory or replicate the key under several suffixed names and pick one at random."

**Cross-questions to expect:** What about writes to a hot key? How do you do read-your-own-writes under lag?
**Trap:** Saying "add replicas" for a hot key; one key still maps to one shard.

### Caching questions

**[Easy] Q4: Cache hit rate is 60%. Good or bad?**
"It depends. For a social feed where every user sees different content, 60% is pretty good. For a top-10 game leaderboard it should be 99%, and 60% means the cache is broken." (Arithmetic in section 3.)

**[Easy] Q5: What happens when the cache is full?**
"An eviction policy, typically LRU: delete the item not accessed for the longest time. Redis defaults to `noeviction` and returns write errors when full, so you set `maxmemory-policy allkeys-lru` (or `allkeys-lfu` for stable popularity) deliberately."

**[Medium] Q6: What is a cache stampede (thundering herd)?**
"A popular key expires and 10,000 users hit the database at the same millisecond. Make 9,999 wait while one fetches and refills." See [failure recovery](../03-pitfalls-and-recovery/02-failure-recovery-playbook.md).

**Cross-questions to expect:** LRU versus LFU? How do you add TTL jitter?
**Trap:** Defining hit rate as good or bad in the abstract.

### Message queue questions

**[Easy] Q7: Why Kafka instead of a direct API call?**
"Video processing takes 5 minutes. A direct call leaves the user at a loading screen. With a queue, we accept the job, say 'we are working on it', and process in the background."

**[Medium] Q8: A worker crashes halfway through a video?**
"The message is not acknowledged, so after a timeout it goes to another healthy worker. Processing must be idempotent because the work may run twice."

**[Medium] Q9: What is a Dead Letter Queue?**
"A corrupted message makes workers crash repeatedly. After 5 failed attempts it moves to a DLQ for a human to inspect, and workers continue with healthy messages."

**Cross-questions to expect:** What delivery guarantee do you get? How do you size partitions?
**Trap:** Forgetting that retries imply duplicates.

### Architecture and failure questions

**[Medium] Q10: CAP theorem in simple terms?**
"If the link between two databases is cut, choose: keep accepting data though they cannot sync (availability), or stop to prevent mismatches (consistency)."

**[Medium] Q11: Two microservices need each other's databases. OK?**
"No. Services talk through APIs, never into another service's database; shared databases create hidden coupling where one team breaks another's code."

**[Easy] Q12: Deploy without downtime?**
"Rolling deployment: with 100 servers, update one at a time while the other 99 serve traffic."

**Cross-questions to expect:** What does PACELC add? How do you do schema changes during a rolling deploy?
**Trap:** Describing CAP as "pick any two" in normal operation; the choice only bites during a partition.

### Behavioral questions

**[Medium] Q13: A junior wants five microservices for a simple blog.**
"Ask them to explain the operational cost: who maintains five databases, what happens when one fails. They usually see it is too complex, and I steer toward a simple monolith (Amazon's Invent and Simplify)."

**[Hard] Q14: You disagree with your manager's technical decision.**
"State the case with data ('this costs \$50,000 more per month'). If the decision stands, Disagree and Commit and implement it as well as I can."

**Cross-questions to expect:** What data would change your mind? When do you escalate?
**Trap:** Giving a personality answer without any data.

## 7. Takeaways & Connections

- Exactly 14 questions in five groups; answer in four beats: claim, mechanism, number, flip condition.
- Every answer should be quantified where possible; slogans are the SDE-2 tell.
- Interview phrase for durability: put the payment event in a queue first for at-least-once delivery and retry until the database is back, with an idempotency key so the retry cannot double-charge.
- Deeper: [caching layer](../../02-building-blocks/02-performance/01-caching-layer.md), [message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [replication](../../02-building-blocks/03-data-partitioning/02-replication.md), [consistency and conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md), [failure recovery playbook](../03-pitfalls-and-recovery/02-failure-recovery-playbook.md).
- Next: [SDE-3 Rapid-Recall Bank](./05-sde3-rapid-recall-bank.md), [Mock Interview Problems](./03-mock-interview-problems.md), [trade-offs cheat sheet](../02-cheat-sheets/01-trade-offs-cheat-sheet.md), [numbers to know](../../08-reference/numbers-to-know.md).
