---
module: "System Design / HLD Problems"
topic: "Step 5: Identifying the Bottleneck"
subtopic: "Choosing one deep-dive target from your own numbers; mechanism, failure mode, quantified tradeoff, rejected alternative"
prerequisites: ["04-deriving-the-architecture.md"]
difficulty: "advanced"
tags: ["hld", "methodology", "deep-dive", "bottleneck", "staff-signal"]
status: "unread"
---

# Step 5: Identifying the Bottleneck, Go Deep

```mermaid
flowchart TD
    D["Justified diagram (Step 4)"] --> P{"Which box is under most stress?"}
    P --> H["Highest QPS"]
    P --> G["Fastest storage growth"]
    P --> X["Hard consistency plus high writes"]
    P --> U["Least sure it survives its numbers"]
    H --> DD["Deep dive: mechanism, failure, tradeoff, rejected alternative"]
    G --> DD
    X --> DD
    U --> DD
```

## 1. The Problem & Intuition

You now have a diagram where every box is justified. Most candidates then narrate each box at the same shallow depth, and that is why a technically correct design still reads as mid-level: nothing in it shows judgment under pressure. You do not have time to go deep everywhere, so the skill is selecting the single component your own numbers stress most, and spending the remaining time on it in real depth. Picking the "impressive" topic (say, consistent hashing) because it makes a good story is the favorite-topic trap; interviewers notice when depth does not correlate with your stated bottleneck.

## 2. First-Principles Mechanics

### Picking the target

Look back at [Step 2](02-capacity-estimation.md). The target is usually one of: the component with highest QPS on a single logical unit; the fastest-growing storage (soonest to need repartitioning); the component with a hard consistency requirement and high write volume (where real systems break); or the one you drew but are least sure survives its own numbers. If the interviewer names the target, drop yours and apply the same depth to theirs.

### What "deep" means

Not re-explaining the component. In order:

1. **What breaks, mechanically, under this system's load** (not a generic failure).
2. **The named mechanism** that bounds it ("single-flight", "consistent hashing with virtual nodes", "optimistic concurrency with a version column"), not the category.
3. **The quantified tradeoff**: a cost the mechanism introduces, with a number or concrete consequence.
4. **The rejected alternative and the condition that would flip your choice.**

The queueing arithmetic behind the sizing below is covered in [queueing and tail latency](../../03-scaling/05-queueing-and-tail-latency.md), and the protective timeouts and load shedding in [overload control and timeouts](../../03-scaling/06-overload-control-and-timeouts.md). This is the shape defined in the [staff signal convention](../../07-interview-templates/01-frameworks/05-staff-signal-convention.md). A deep dive also ties its tradeoff back to a Step 1 requirement, which turns it from a guess into a judgment call.

## 3. Worked Numerical / Trace Example

**Candidates in the read-it-later diagram:** load balancer, cache, sharded metadata DB, object storage, queue plus workers. The load balancer, cache, and object store are well-trodden. The worker pool calls arbitrary external URLs (slow, sometimes down, sometimes hostile) at about 500 jobs/s average and 1,500/s peak. That is the least obviously safe piece, so it is the target.

**Sizing with Little's law (in-flight = arrival rate x time in system):** if a typical fetch takes 2 s, in-flight jobs are 500 x 2 = about 1,000 at average and 3,000 at peak. If every fetch hung to a 10 s timeout, peak in-flight would be 1,500 x 10 = 15,000. That is the mechanical danger: without a timeout, a few thousand slow origins can occupy every worker slot.

**Shallow answer:** "Workers pull jobs, fetch the URL, clean the HTML, store it."

**Deep answer:** "The risk is not throughput, it is that a slow or hanging origin ties up a worker indefinitely; with no timeout, a few thousand saves pointing at slow sites starve the pool. So: a hard per-fetch timeout of 10 s, retry with exponential backoff capped at 3 attempts, then a dead-letter queue instead of retrying forever. I also cap concurrent fetches per origin domain, not only globally: one viral link saved by thousands of users at once would otherwise be a self-inflicted DoS on that site, and could get our fetcher IPs banned, which is worse than a slow job. The tradeoff is that per-domain caps make a burst for one site queue instead of running in parallel, so latency-to-available for that domain rises. That is acceptable because Step 1 only requires eventual availability offline, not instant; I would revisit it if saves had to be real-time. The alternative I rejected is dedup-then-fetch only (fetch each URL once globally); I would add it as a cache keyed by URL hash if popular links dominate, since it cuts fetch volume but needs per-user content handling."

Notice the four ingredients: mechanism (timeout, backoff, DLQ, per-domain cap), failure mode (hung worker, self-DoS), quantified tradeoff (queuing delay for one domain), and a tie to a Step 1 requirement.

## 4. Minimal Code / Config / Execution Pattern

```python
import time
from collections import defaultdict

MAX_ATTEMPTS = 3
FETCH_TIMEOUT_S = 10
PER_DOMAIN_CAP = 5


class Limiter:
    def __init__(self):
        self.inflight = defaultdict(int)

    def try_acquire(self, domain):
        if self.inflight[domain] >= PER_DOMAIN_CAP:
            return False
        self.inflight[domain] += 1
        return True

    def release(self, domain):
        self.inflight[domain] -= 1


def handle(job, fetch, store, queue, dlq, limiter):
    domain = job["domain"]
    if not limiter.try_acquire(domain):
        queue.requeue(job, delay_s=5)  # queue rather than burst one origin
        return
    try:
        html = fetch(job["url"], timeout=FETCH_TIMEOUT_S)
        store(job["id"], html)
    except Exception:
        job["attempts"] = job.get("attempts", 0) + 1
        if job["attempts"] >= MAX_ATTEMPTS:
            dlq.put(job)
        else:
            queue.requeue(job, delay_s=2 ** job["attempts"])
    finally:
        limiter.release(domain)
```

In production the per-domain counter lives in Redis (or the queue is partitioned by domain), since workers are many processes.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Favorite-topic depth | Deep on a component the numbers never stressed | Choosing by comfort | Justify the pick from Step 2 aloud |
| Uniform shallowness | Five boxes at the same surface level | Spreading time evenly | Name four quickly, dive one |
| Mechanism without tradeoff | "Use consistent hashing" and stop | No cost stated | Name the cost (rebalancing, tuning) |
| Tradeoff unanchored | Cost stated but not defended | No tie to Step 1 | "Acceptable because requirement X says Y" |
| Retry storm | DLQ empty, origin banned | Unbounded retries, no per-domain cap | Cap attempts, DLQ, per-domain limit |

What breaks first in practice is not the cache or the load balancer but the integration point with something you do not control: external origins, third-party APIs, slow consumers. That is why such a component is usually the right deep-dive target.

## 6. Interview Angles

**[Easy] How do you choose what to deep dive?**
Model answer: pick the component your own numbers stress most or the one you are least sure survives them, and say that reasoning aloud.
**Cross-questions to expect:** What if the interviewer picks a different one? What if two are tied?
**Trap:** Picking what you know best.

**[Medium] What is wrong with "workers pull from the queue"?**
Model answer: it states no failure mode. Add timeout, bounded retries with backoff, dead-letter queue, and a per-domain concurrency cap, and size in-flight work with Little's law.
**Cross-questions to expect:** How do you make workers idempotent? What do you do with DLQ contents? See [retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md) and [bulkhead pattern](../../09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md).
**Trap:** Infinite retries.

**[Hard] Your per-domain cap delays a viral link. Defend or change it.**
Model answer: the cost is queuing delay for that domain only, bounded by cap and fetch time; Step 1 requires eventual availability, so it is acceptable. The flip condition is a real-time requirement, in which case dedupe by URL hash so thousands of saves trigger one fetch, then fan out the stored copy.
**Cross-questions to expect:** Where does the dedupe table live? How do you handle personalized or paywalled pages?
**Trap:** Removing the cap to cut latency and DoSing the origin.

## 7. Takeaways & Connections

- One deep dive beats five shallow ones; protect its time.
- Four ingredients: mechanism, failure mode, quantified tradeoff, rejected alternative, tied to a requirement.
- State your selection reasoning and volunteer the weakness before being asked.
- Previous: [04-deriving-the-architecture.md](04-deriving-the-architecture.md) (the queue and worker pool drawn there are the target). Next: [06-worked-example-end-to-end.md](06-worked-example-end-to-end.md), which replays Steps 1-5 as one chain.
- Background: [queueing and tail latency](../../03-scaling/05-queueing-and-tail-latency.md), [overload control and timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [bulkhead pattern](../../09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md).
- Convention: [staff signal](../../07-interview-templates/01-frameworks/05-staff-signal-convention.md).
