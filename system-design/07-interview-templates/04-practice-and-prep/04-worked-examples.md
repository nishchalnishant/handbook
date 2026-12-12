---
module: "System Design / Interview Templates"
topic: "Worked Examples"
subtopic: "Annotated interview dialogues for a notification system and a rate limiter, with the patterns a passing candidate repeats"
prerequisites: ["03-mock-interview-problems.md"]
difficulty: "intermediate"
tags: ["worked-examples", "interview-dialogue", "notification-system", "rate-limiter", "idempotency"]
status: "unread"
---

# Worked Examples

```mermaid
sequenceDiagram
    participant I as "Interviewer"
    participant C as "Candidate"
    I->>C: "Design X"
    C->>I: "Clarifying questions"
    I->>C: "Scale and constraints"
    C->>I: "Math aloud, then design"
    I->>C: "What if Y crashes?"
    C->>I: "Failure mode plus fix"
```

## 1. The Problem & Intuition

After the [mock problems](./03-mock-interview-problems.md) you know what to design; this file shows how it sounds. Reading a finished design is not the same as hearing a passing interview, because the interview is a conversation: the candidate clarifies, does the math aloud, designs, and takes pushback without getting defensive. Two short annotated dialogues show the rhythm. Full designs live in the HLD write-ups ([notification service](../../05-hld-problems/02-medium/notification-service.md), [rate limiter](../../05-hld-problems/01-easy/rate-limiter.md)); this file shows only the conversation and why each line scores.

## 2. First-Principles Mechanics

What the interviewer is scoring in each exchange:

| Candidate move | Rubric signal | Example |
|---|---|---|
| Clarify scale and opt-outs first | Requirements | "1,000 a day or 10 million? Can users opt out?" |
| Convert to QPS and find the real problem | Estimation tied to a decision | Average is small; the spike is the design driver |
| Name the failure mode when asked | Depth | Duplicate emails after a crash |
| Offer two options and choose by user impact | Judgement | Fail open versus fail closed |
| Surface hardest constraint upfront | Prioritization | Distributed state across 50 servers |

## 3. Worked Numerical / Trace Example

### Example 1: Design a Notification System

**Interviewer:** "Design a system that sends push notifications and emails to users."

**Candidate:** "Before drawing, I want the scale. 1,000 notifications a day or 10 million? And can users opt out of emails?"
> `[ANNOTATION: Clarifies instead of guessing; shows care for requirements.]`

**Interviewer:** "10 million a day. Yes, users can opt out."

**Candidate:** "10 million a day over 86,400 seconds is about 115 per second, not high for a modern system. But if a celebrity posts a viral video we might see 10,000 in one second, so I will design for the spike."
> `[ANNOTATION: Quick math aloud, and the real problem is the burst, not the average.]`

**Candidate:** "Flow: an event drops a message into a Kafka queue. A worker consumes it, checks a Redis store for the user's opt-out, and if allowed sends the email."

**Interviewer:** "What if the worker crashes right after sending the email but before it tells Kafka it finished?"

**Candidate:** "Kafka will treat the job as failed, because the offset was not committed, and hand it to another worker, so the user gets two emails. To fix that I use an idempotency key: before sending, the worker records the event ID in Redis, and the next worker sees the ID and skips it. I would still tell you it is not perfect: if the worker dies between recording the key and sending, that email is lost. Which failure is worse depends on the notification; a password reset I would rather duplicate than drop, so for those I set the key only after a successful send."
> `[ANNOTATION: Acknowledges the failure mode (duplicates) and gives a specific fix.]`

Arithmetic: 10,000,000 / 86,400 = 115.7 per second average; a 10,000-per-second spike is about 86x the average (10,000 / 115.7 = 86.4). If the spike lasts 30 seconds, the queue must hold 300,000 messages. With 200 workers each sending 50 per second (10,000/s drain capacity) the backlog never forms; with 20 workers (1,000/s) the queue grows by 9,000 per second and holds 270,000 messages when the spike ends, which then drain at the 885/s net rate (1,000 minus the 115/s baseline) in about 305 seconds. So size workers for the delay you can tolerate, and let the queue absorb the rest.

### Example 2: Design a Rate Limiter

**Interviewer:** "Stop a user from clicking a button more than 100 times a minute."

**Candidate:** "I assume this must work across many servers: a click on server A must be visible to server B?"
> `[ANNOTATION: Establishes the hardest constraint, distributed state, upfront.]`

**Interviewer:** "Yes, we have 50 servers."

**Candidate:** "Then counts cannot live in each server's memory. I'll use Redis, which is in-memory and fast enough for 50 servers querying it concurrently."

**Interviewer:** "What if Redis crashes?"

**Candidate:** "The servers cannot check counts. Two choices: fail closed, where nobody can click, or fail open, where everyone can click without limit. I choose fail open: a few minutes of spam is better than breaking the site for everyone."
> `[ANNOTATION: Embraces failure, names two options, picks the best user experience.]`

## 4. Minimal Code / Config / Execution Pattern

Idempotent notification worker:

```python
def handle(event, redis, send_email):
    key = f"sent:{event['id']}"
    # SET NX returns truthy only for the first writer
    if not redis.set(key, "1", nx=True, ex=86400):
        return "duplicate-skipped"
    try:
        if redis.get(f"optout:{event['user_id']}"):
            return "opted-out"
        send_email(event)
        return "sent"
    except Exception:
        redis.delete(key)  # let a retry attempt the send
        raise
```

Fail-open limiter wrapper:

```python
def allow(redis, user_id, limit=100, window=60):
    try:
        key = f"rl:{user_id}"
        n = redis.incr(key)
        if n == 1:
            redis.expire(key, window)
        return n <= limit
    except Exception:
        return True  # fail open: availability over strict limiting
```

Note the simple counter is a fixed window; for boundary-burst protection use the sliding window in [mock problems](./03-mock-interview-problems.md).

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Duplicate notifications | User gets two emails | At-least-once redelivery after crash | Idempotency key checked before send |
| Dedup key written then send fails | Notification lost | Key set before side effect | Delete key on failure, or use outbox with status |
| Opt-out ignored | Emails to opted-out users | Preference not checked at send time | Check preference in worker, not only at enqueue |
| Redis down | Limiter unavailable | Single shared dependency | Fail open (or closed for security-critical limits), replicate Redis |
| Spike overwhelms workers | Queue lag grows | Sized for average | Queue as buffer, autoscale consumers up to partition count |

What breaks first in practice: the dedup window. A TTL shorter than the retry horizon lets late redeliveries through. Fail open is right for a click limiter but wrong for login brute-force protection; say which.

## 6. Interview Angles

**[Easy] Why is the average QPS not the design number?**
Because spikes, not averages, break systems; size for peak and let queues absorb bursts.
**Cross-questions to expect:** What peak multiplier do you assume? What does the queue do during the burst?
**Trap:** Stopping at "115 per second, easy".

**[Medium] Worker crashed after sending. What now?**
Redelivery causes a duplicate; make the send idempotent with an event-ID key, or write via the [outbox pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md). See [retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).
**Cross-questions to expect:** Exactly-once? What TTL for the key?
**Trap:** Claiming Kafka gives exactly-once to an external email provider.

**[Hard] Fail open or fail closed when the limiter store dies?**
Depends on the cost of abuse versus outage. Button clicks: fail open. Login or payment limits: fail closed or use a local conservative fallback limit per node.
**Cross-questions to expect:** How do you fall back to a local limit? How do you avoid thundering herd on Redis recovery?
**Trap:** One universal answer for all limiters.

Four patterns to copy: ask before you draw; think out loud (say "10 million a day divided by 86,400 seconds"); welcome failure questions instead of getting defensive; when forced to choose between two bad options, pick the one that costs the user least and say what you gave up.

## 7. Takeaways & Connections

- Two dialogues, four reusable behaviours: ask, speak math, welcome failure questions, choose by user impact.
- The average is a distraction; the spike and the retry are the design.
- A scoring habit: after any mock, mark which of the five rubric moves in section 2 you actually made.
- Next: [Mock Interview Problems](./03-mock-interview-problems.md), [Interview Question Bank](./02-interview-question-bank.md), [45-Minute Walkthrough](./06-45-minute-walkthrough.md), [Failure Recovery Playbook](../03-pitfalls-and-recovery/02-failure-recovery-playbook.md), [Interview anti-patterns](../03-pitfalls-and-recovery/01-interview-anti-patterns.md).
