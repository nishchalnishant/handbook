---
module: "System Design / HLD Problems"
topic: "Design a Notification Service"
subtopic: "Multi-channel delivery, priority queues, at-least-once with idempotency, preferences and quiet hours"
prerequisites: ["../../02-building-blocks/04-coordination/01-message-brokers.md", "../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md"]
difficulty: "intermediate"
tags: ["hld", "notifications", "push", "email", "sms", "kafka", "idempotency", "priority-queue"]
status: "unread"
---

# Design a Notification Service

```mermaid
flowchart LR
    P["Producers (Order, Auth, Social, Marketing)"] -->|"POST /notifications"| API["Notification API"]
    API --> D["Dedup (Redis SETNX)"]
    D --> PR["Preferences + Quiet Hours"]
    PR -->|"critical"| KH["Kafka: notifications-high"]
    PR -->|"normal"| KN["Kafka: notifications-normal"]
    PR -->|"bulk"| KM["Kafka: notifications-marketing"]
    KH --> W1["Push Worker"]
    KN --> W1
    KN --> W2["Email Worker"]
    KM --> W2
    KH --> W3["SMS Worker"]
    W1 --> FCM["FCM / APNs"]
    W2 --> SES["SES / SendGrid"]
    W3 --> TW["Twilio / SNS"]
    W1 --> DB["Delivery DB (Cassandra)"]
```

**Asked at:** Amazon, Meta, Uber, LinkedIn. Difficulty: Medium.

## 1. The Problem & Intuition

Delivery here rests on the broker guarantees from the prerequisites: a queue gives durability and decoupling, and idempotency makes redelivery safe. Every product team eventually needs to tell users something: an order shipped, someone followed you, here is your OTP, here is a promo. If each team calls FCM or Twilio directly, you get duplicated retry logic, no shared opt-out handling, and a marketing blast that starves password-reset messages.

### Requirements

**Functional**
1. Any internal service can trigger a notification.
2. Multi-channel: push (FCM/APNs), email (SES/SendGrid), SMS (Twilio).
3. Per-user, per-type, per-channel preferences, including quiet hours.
4. Priority: critical alerts (password reset, payment failure) bypass rate limits and queues.
5. Deduplication so a retry does not produce a second message.
6. Delivery tracking: sent, delivered, opened, failed.

**Non-functional**
- Throughput: 10M notifications/day, peak 10,000/s (flash sale, breaking news).
- Latency: high priority under 1 s; low priority under 5 minutes.
- Reliability: at-least-once; never drop, tolerate rare duplicates absorbed by dedup.
- Availability: 99.99%, isolated from upstream failures.
- Scale: 1B users with registered devices.

### Why the naive design breaks

A synchronous "call the provider in the request thread" design fails when the provider is slow or down: the producer's request hangs or the notification is lost. A single FIFO queue lets 10K marketing emails delay an OTP by minutes. Fan-out without a preference and dedup layer spams users, who then disable notifications altogether, which destroys the channel for everyone. The design below decouples with queues, separates by priority and channel, and puts a policy layer in front of every send.

## 2. First-Principles Mechanics

### At-least-once transport plus idempotent consumer

Exactly-once delivery to a third party is impossible: the network can fail between "provider accepted it" and "we recorded it". So workers commit the Kafka offset only after the provider confirms (or the failure is recorded as permanent). A crash before commit causes redelivery, never loss. Duplicates are absorbed by an idempotency key `source:event_type:event_id` checked with Redis `SET key NX EX 86400`. At-least-once transport plus an idempotent consumer gives effectively-once outcomes. See [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md) and [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md).

Retries use exponential backoff: immediately, 30 s, 5 min, 30 min, then a Dead Letter Queue after 4 retries. The DLQ is monitored for patterns (bad tokens, invalid addresses) and replayed or discarded deliberately. Wrap provider calls in a [Circuit Breaker](../../02-building-blocks/02-performance/03-circuit-breaker.md) so an SES outage backs off instead of burning retries.

### Priority and channel isolation

Separate Kafka topics per tier: `notifications-high`, `notifications-normal`, `notifications-marketing`, each with its own consumer group; marketing is additionally rate-limited (for example 1,000/s). Separate workers per channel, because FCM, SMTP, and SMS gateways have different rate limits, retry semantics, and scaling needs; a shared pool would let 6,000 push calls/s crowd out 12 emails/s on one thread pool.

### Preferences, quiet hours, digests

Preferences live in Postgres, cached in Redis. Quiet hours turn delivery into a scheduling problem: do not drop or sleep. Park the notification in a Redis sorted set scored by delivery timestamp (`ZADD delayed <ts> <id>`) and a scheduler pulls due items with `ZRANGEBYSCORE`, costing O(due) per tick. Priority overrides the schedule: critical bypasses quiet hours, marketing defers. Digest mode batches low-value types per user and sends one summary (for example at 8 AM local).

### Device tokens

APNs tokens rotate on reinstall (`410 Gone` for dead ones); FCM returns `NOT_REGISTERED`. Treat those errors as a token-hygiene feedback loop: mark the token invalid immediately, stop sending, and sweep tokens not refreshed in 90 days. The app upserts its token on every launch. A user may have several devices; send one request per token (FCM batch allows up to 500 tokens per request).

### Templates, frequency caps, and delivery receipts

Producers send a `template_id` plus data, never rendered text, so copy and localization change without redeploying producers and one template can render per channel (short for push, HTML for email). A per-user, per-type frequency cap (for example at most 3 marketing pushes per 24 hours) is a token bucket in Redis, the same mechanism as in [Rate Limiting](../../02-building-blocks/02-performance/02-rate-limiting.md) and the [rate limiter lab](../../labs/02_rate_limiters.py); critical types skip it. Delivery state comes back asynchronously: SES/SendGrid webhooks and FCM/APNs responses write `delivered`, `bounced`, or `failed` rows to the delivery store keyed by `notification_id`, and hard bounces and spam complaints feed an email suppression list so the sender reputation survives bulk sends.

| Decision | Choice | Why | Cost |
|---|---|---|---|
| Queue | Kafka topic per priority | No head-of-line blocking | More topics and consumer groups |
| Delivery semantics | At-least-once plus dedup key | Never lose, absorb dupes | Redis memory for dedup window |
| Deferral | Redis ZSET scheduler | O(due) polling | Needs HA scheduler |
| Workers | One pool per channel | Independent scaling and limits | More deployables |
| Tokens | Invalidate on provider error | Real delivery rate | Must handle token races |

## 3. Worked Numerical / Trace Example

**Throughput**
- Average: 10M / 86,400 = about 115/s. Peak 10,000/s.
- Payload about 500 B, so peak into Kafka is 10,000 x 500 B = 5 MB/s, trivial.

**Per channel at peak** (assumptions: 60% of traffic is push-eligible, email and SMS are smaller slices)
- Push: 10,000 x 60% = 6,000 FCM/APNs calls/s.
- Email: assume 1M/day average = about 11.6/s, peak about 3,000/s (newsletter send).
- SMS: peak about 1,000/s during alerts.

**Latency budget for high priority (under 1 s).** Producer to Kafka to push worker to FCM/APNs to device is about 800 ms, of which provider processing and device wake-up is about 500 ms, leaving about 200 ms for internal queue wait. That is why the high-priority topic has dedicated, over-provisioned consumers.

**Preference lookups**
- 10,000 lookups/s. From Postgres at 5-10 ms each that is 50-100 core-seconds of DB time per second; from Redis (about 0.1 ms) it is trivial.
- Storage: 1B users x 1 KB = 1 TB in the DB; hot set for 100M DAU x 1 KB = 100 GB in Redis.

**Dedup window**
- Sustained worst case: 10,000/s x 86,400 x 50 B = about 43 GB for 24 h; at the true average of 115/s it is only about 0.5 GB. Size for the peak-heavy case (about 43 GB) and it still fits a single large Redis node.

**Bulk send: 10M marketing emails in 30 min.** 10,000,000 / 1,800 s = about 5,556 emails/s. Shard across email workers and respect the provider's per-second quota with a token bucket; if the provider allows 3,000/s, the same send takes 10M / 3,000 = about 55 minutes, so negotiate a higher quota or spread across providers.

**Trace: crash after send.** Worker pulls offset 100, sends push to FCM (accepted), crashes before commit. Kafka reassigns the partition; another worker reads offset 100 again, runs `SET idem:order-123-shipped NX` and finds the key already set, so it skips the send and commits. User gets one push.

## 4. Minimal Code / Config / Execution Pattern

### API

```http
POST /api/v1/notifications
{ "user_id": "u123", "type": "order_shipped", "priority": "high",
  "channels": ["push", "email"], "idempotency_key": "order-123-shipped",
  "data": { "order_id": "ord456" }, "template_id": "order-shipped-v2" }
  202 { "notification_id": "n789", "status": "queued" }

POST /api/v1/notifications/bulk
{ "user_ids": ["u1", "u2"], "type": "promo", "template_id": "..." }
  202 { "batch_id": "b123", "count": 5000000 }

GET  /api/v1/notifications/{notification_id}/status
  200 { "status": "delivered", "channel": "push", "delivered_at": "..." }

PUT  /api/v1/users/{user_id}/preferences
{ "order_shipped": { "push": true, "email": true, "sms": false } }
```

### Schema

```sql
CREATE TABLE user_preferences (
  user_id            BIGINT NOT NULL,
  notification_type  TEXT   NOT NULL,
  channel            TEXT   NOT NULL,
  enabled            BOOLEAN NOT NULL DEFAULT TRUE,
  quiet_start        TIME,
  quiet_end          TIME,
  tz                 TEXT,
  PRIMARY KEY (user_id, notification_type, channel)
);

CREATE TABLE device_tokens (
  user_id    BIGINT NOT NULL,
  device_id  TEXT   NOT NULL,
  platform   TEXT   NOT NULL,
  token      TEXT   NOT NULL,
  is_valid   BOOLEAN NOT NULL DEFAULT TRUE,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, device_id)
);
CREATE INDEX idx_tokens_stale ON device_tokens (updated_at);
```

### Decision and dedup logic

```python
import time

def is_quiet(prefs, now_local_hour):
    start, end = prefs.get("quiet_start"), prefs.get("quiet_end")
    if start is None:
        return False
    if start <= end:
        return start <= now_local_hour < end
    return now_local_hour >= start or now_local_hour < end

def route(redis, prefs, notif, now_local_hour):
    key = "idem:" + notif["idempotency_key"]
    if not redis.set(key, "1", nx=True, ex=86400):
        return "duplicate"
    channels = []
    for ch in notif["channels"]:
        if not prefs.get(ch, {}).get("enabled", True):
            continue
        if notif["priority"] != "critical" and ch != "push" and is_quiet(prefs, now_local_hour):
            redis.zadd("delayed", {notif["id"] + ":" + ch: time.time() + 3600})
            continue
        channels.append(ch)
    return channels
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Duplicate sends | User gets same push twice | Crash after send, before offset commit | Idempotency key with `SET NX EX`; commit after send |
| Lost notifications | Event produced, never delivered | Commit before send, or no DLQ | Commit after success; DLQ with alerts |
| Head-of-line blocking | OTP arrives minutes late | Shared queue with bulk traffic | Topic and consumer group per priority |
| Provider outage | Retry storms, backlog | No breaker, tight retries | Circuit breaker, backoff, failover provider |
| Stale tokens | Low real delivery rate | Tokens never invalidated | Invalidate on `410`/`NOT_REGISTERED`; 90-day sweep |
| Notification fatigue | Opt-outs and uninstalls rise | No frequency caps or digests | Per-user, per-type caps; digest mode |
| Preference service down | Sends blocked or unwanted sends | Hard dependency on one lookup | Cached prefs with fail-closed for marketing, fail-open for critical |

**What breaks first in practice:** a bulk campaign. It saturates the provider quota or the shared worker pool and delays transactional messages, which is why isolation by priority and per-provider rate limiting come first. Close behind is the policy layer: stale preference caches that send to opted-out users create compliance problems (unsubscribe must propagate quickly).

## 6. Interview Angles

**[Easy] What is a Dead Letter Queue and when does a notification land in it?**
A DLQ holds messages that exhausted retries (here after 4 attempts with backoff). It prevents a poison message from blocking the partition and gives ops a place to inspect, fix (bad token, invalid email), and replay or discard.
**Cross-questions to expect:** Who monitors it? When do you replay?
**Trap:** Treating DLQ as a graveyard with no alerting.

**[Medium] How do you guarantee at-least-once delivery without duplicates?**
Commit offsets after provider confirmation (no loss), and make the consumer idempotent with a Redis `SET NX` key derived from source, event type, and event ID (duplicates harmless). Say plainly that exactly-once to an external provider is impossible.
**Cross-questions to expect:** What if Redis loses the key? What TTL, and why 24 h?
**Trap:** Claiming Kafka exactly-once covers the FCM call.

**[Hard] Send 10M marketing emails in 30 minutes without overwhelming the provider.**
Required rate is about 5,556/s. Put the batch on the marketing topic, shard across email workers, throttle with a token bucket to the provider's quota (and spread across SES plus a second provider if quota is lower), warm IPs gradually, honor opt-outs and quiet hours by local timezone, and keep it on its own queue so transactional mail is unaffected. Track bounces and complaints to protect sender reputation.
**Cross-questions to expect:** What if the quota is 3,000/s? How do you resume after a crash (batch cursor)? Timezone-aware scheduling?
**Trap:** Fanning out 10M enqueues synchronously from one API call.

**[Hard] The preference service is down. Send or drop?**
Policy by class: critical (OTP, security) fail-open using cached or default-allow; marketing fail-closed (defer), because an unwanted send is worse than a delayed one. Serve from the Redis copy during outages.
**Cross-questions to expect:** How stale can the cache be for unsubscribes? Legal implications?
**Trap:** One global fail-open or fail-closed setting.

## 7. Takeaways & Connections

- Engineer at-least-once and make duplicates harmless; exactly-once is a consumer-side property.
- Isolate by priority (topics) and by channel (workers) to prevent head-of-line blocking.
- Quiet hours are a time-ordered queue with per-class override, not a sleep or a drop.
- Provider error responses are a feedback loop for token hygiene.
- Size from rates: 5,556/s for the bulk send decides quota and shard counts.

Related: [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [Rate Limiting](../../02-building-blocks/02-performance/02-rate-limiting.md), [Circuit Breaker](../../02-building-blocks/02-performance/03-circuit-breaker.md), [Event-Driven Architecture](../../04-advanced-topics/01-distributed-architecture/04-event-driven-architecture.md), [Outbox Pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md), [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [WhatsApp](whatsapp.md), [Rate Limiter](../01-easy/rate-limiter.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
