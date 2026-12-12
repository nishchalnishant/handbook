---
module: "System Design / HLD Problems"
topic: "Chat System (Slack-style Team Chat)"
subtopic: "WebSocket gateways, channel fan-out, per-channel ordering, presence, authorization-aware search"
prerequisites: ["../../02-building-blocks/01-networking/06-websockets-sse.md", "../02-medium/whatsapp.md"]
difficulty: "advanced"
tags: ["hld", "chat", "websocket", "fan-out", "cassandra", "presence", "elasticsearch"]
status: "unread"
---

# Design a Chat System (Slack-style)

```mermaid
flowchart LR
    C["Client (WebSocket)"] --> G["WS Gateway (stateful)"]
    G --> M["Message Service"]
    M --> DB["Cassandra (messages)"]
    M --> K["Kafka: channel-messages (key: channel_id)"]
    K --> F["Fan-out workers"]
    F -->|"lookup user to gateway"| R["Redis: routing + membership"]
    F -->|"gRPC push"| G
    K --> ES["Elasticsearch indexer"]
```

## 1. The Problem & Intuition

[WhatsApp](../02-medium/whatsapp.md) solved the first half of messaging: getting one message to a connected socket reliably. Team chat reuses that machinery but differs where it hurts. Users belong to workspaces; channels can have up to 10,000 members; history is permanent and searchable; threads, reactions, files, and presence all exist. Requirements: DMs and channels, persistent history, search, files up to 1 GB, reactions/threads, presence. Scale: 10M DAU, 1B messages/day, delivery under 100 ms P99 for online users in region, 99.99% availability, and strict per-channel ordering.

The naive design is HTTP polling plus a single `messages` table. Polling at 10M users generates tens of millions of empty requests, delivery latency is the poll interval, and a message to a 10,000-member channel requires knowing which of 10,000 sockets, on which of N servers, to write to. That last problem, **routing a message to the right gateway for each member**, is the heart of the design. After it come three hard sub-problems: fan-out cost for large channels, ordering without synchronized clocks, and search that never leaks a private channel.

How this differs from [WhatsApp](../02-medium/whatsapp.md):

| Axis | WhatsApp (02-medium) | Chat system (this lesson) |
|---|---|---|
| Typical conversation | 1:1 or groups up to a few hundred | Channels up to 10K (100K+ on enterprise tiers) |
| Server visibility | End-to-end encrypted, server relays ciphertext | Server-readable (search, compliance, retention) |
| Storage | Store-and-forward, delete after delivery | Permanent, searchable history |
| Hard cost | Offline queues and key management | Fan-out amplification, search with ACLs, retention |
| Ordering unit | Per conversation | Per channel (the shard key everywhere) |

## 2. First-Principles Mechanics

### Data model and API

| Entity | Key fields |
|---|---|
| `Workspace` | workspace_id, name, plan |
| `Channel` | channel_id, workspace_id, type (public/private/dm) |
| `Membership` | user_id, channel_id, last_read_seq, joined_at |
| `Message` | channel_id, seq, sender_id, text, thread_id, created_at |
| `Reaction` | channel_id, seq, emoji, user_id |

Real-time traffic uses a WebSocket `wss://chat.example.com/ws?workspace_id=W123&token=...` with `{"type":"message","channel_id":"C456","text":"...","client_msg_id":"uuid"}` going up and the same shape plus `message_id`/`ts` coming down. REST handles history (`GET /channels/{id}/messages?oldest&latest&limit`), reactions, replies, and search (`GET /search?q=...&workspace_id=`). `client_msg_id` makes sends idempotent on retry: the Message Service keeps a short-lived `(channel_id, client_msg_id) -> seq` mapping, so a resend after a dropped ack returns the original sequence instead of creating a second message.

### Routing: gateways and the connection registry

Gateways hold the sockets and are stateful only in that sense. A Redis registry maps `user_id -> gateway_id`, one key per connection (`route:{user_id}`) with a TTL refreshed by heartbeat; per-field TTLs on a single hash are not available in older Redis versions, and a user with phone plus laptop has several entries. The pipeline is: sender -> gateway -> Message Service (validate, assign sequence, persist) -> Kafka `channel-messages` partitioned by `channel_id` -> fan-out workers -> internal gRPC push to each member's gateway -> WebSocket. See [WebSockets and SSE](../../02-building-blocks/01-networking/06-websockets-sse.md) and [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md).

### Fan-out for large channels

Cost is O(online members), not O(members). Selective fan-out pushes only to members with an active socket; offline members get an unread-counter increment in Redis and catch up over REST on reconnect (typically 20-30% of a large channel is online). Looking up 10,000 gateway assignments with single GETs is about 10,000 x 100 microseconds = 1 s; pipelined `MGET` in batches of 100 reduces that to roughly 50 ms (100 round trips of about 0.5 ms). Membership is cached in Redis (`channel_members:{channel_id}`, 5-minute TTL, invalidated on join/leave). Partitioning fan-out work by `channel_id` means one worker owns a channel, which preserves per-channel order; sharding by message would reorder. Enterprise-scale channels (hundreds of thousands of members) should switch from per-user push to a channel-subscription model with lazy loading, since pushing to everyone is wasteful.

### Ordering without global clocks

Only a total order **per channel** is needed; no user reads two channels as one stream. Wall clocks across data centers disagree, so the Message Service assigns a per-channel monotonic sequence with a Redis atomic counter (`INCR msg_seq:{channel_id}`) and uses it as the Cassandra clustering key; `ts` for display is derived separately. The counter is a serialization point per channel, which is acceptable because the channel is already the shard key. On Redis loss, re-seed the counter from `max(seq)` in Cassandra. See [Consistency & Conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md).

### Presence

Clients heartbeat every 30 s; Redis stores `presence:{user_id}` with a TTL slightly over 2 intervals. State changes (online/away/DND/offline) are broadcast only to users who currently care (same workspace, viewing that user), not to everyone, since presence churn times workspace size is a fan-out storm.

### Search

Cassandra is source of truth; Elasticsearch is a derived, eventually-consistent view fed through Kafka (about 2 s lag; search is not read-your-writes). Index sharded by `workspace_id` so a query hits one shard. Authorization is pushed into the query, not post-filtered: `filter: terms channel_id in [user's channels]` (list cached in Redis), because post-filtering leaks counts and breaks pagination. Files are OCR/parsed asynchronously (S3 -> worker -> ES update). See [Elasticsearch Internals](../../04-advanced-topics/03-internals/09-elasticsearch-internals.md).

| Concern | Choice | Why |
|---|---|---|
| Messages | Cassandra, partition `channel_id`, cluster `seq DESC` | Append-only, time-range page = one partition read |
| Channels/members | PostgreSQL | Relational, transactional |
| Routing/presence/unread | Redis | Fast, TTL-based |
| Search | Elasticsearch by workspace | Full-text with ACL filter |
| Files | S3 | Blob storage |

## 3. Worked Numerical / Trace Example

(The old text here used 100B messages/day WhatsApp-scale numbers, inconsistent with this spec; below uses the stated 10M DAU and 1B messages/day.)

**Message rate.** 1B / 86,400 = 11,574, about 11.6K messages/s average. Peak at 5x = about 58K messages/s.

**Storage.** 500 B x 1B = 500 GB/day; x 365 = 182.5 TB/yr raw. With replication factor 3: about 548 TB/yr. Text compresses roughly 3-4x, so about 140-180 TB/yr physical with RF3. Hot 7 days (3.5 TB raw) on SSD, older on cheaper tiers.

**Fan-out.** Assume average channel size 100. Delivery events if all members got a push: 11.6K x 100 = 1.16M/s. With 25% online: about 290K pushes/s average, 1.45M/s at 5x peak. A single 10,000-member channel message: 10,000 members x 25% online = 2,500 pushes; the gateway lookups are 100 pipelined MGETs of 100 keys.

**Connections.** 10M DAU, say 30% concurrent at peak = 3M sockets. At about 50 KB each = 150 GB RAM. With 64 GB hosts and headroom (use about 50 GB for sockets), 150/50 = 3 hosts minimum by memory, but CPU/fd limits and failure blast radius push you to about 100K connections per host = 30 gateways plus N+1 spares. Per gateway push rate: 1.45M / 30 = about 48K pushes/s at peak.

**Trace.** Alice posts "Hello" in C456 (4,000 members). Gateway G3 forwards over WS; Message Service does `INCR msg_seq:C456` -> 91,237, writes the row to Cassandra, produces to Kafka key `C456`. The fan-out worker owning C456 reads membership from Redis, MGETs routing for 4,000 users, finds 1,100 online across 12 gateways, groups them per gateway and sends 12 gRPC batch pushes, and `INCR unread:{user}:C456` for the other 2,900. Elapsed target: under 100 ms P99. The ES indexer picks up the same Kafka event and the message is searchable about 2 s later.

## 4. Minimal Code / Config / Execution Pattern

```sql
-- Cassandra (CQL)
CREATE TABLE messages (
  channel_id text,
  seq        bigint,
  sender_id  text,
  body       text,
  thread_id  bigint,
  created_at timestamp,
  PRIMARY KEY (channel_id, seq)
) WITH CLUSTERING ORDER BY (seq DESC);
```

For very active channels, bucket the partition (`PRIMARY KEY ((channel_id, bucket), seq)` with `bucket = seq / 100000`) so a single partition cannot grow without bound.

```sql
-- PostgreSQL
CREATE TABLE membership (
  user_id      BIGINT NOT NULL,
  channel_id   BIGINT NOT NULL,
  last_read_seq BIGINT NOT NULL DEFAULT 0,
  joined_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (channel_id, user_id)
);
CREATE INDEX idx_membership_user ON membership (user_id);
```

```python
from collections import defaultdict


def fan_out(redis, channel_id: int, seq: int, payload: dict, send_to_gateway):
    members = [int(m) for m in redis.smembers(f"channel_members:{channel_id}")]
    online_by_gateway = defaultdict(list)
    for start in range(0, len(members), 100):
        batch = members[start:start + 100]
        gateways = redis.mget([f"route:{uid}" for uid in batch])   # one round trip per 100
        for uid, gw in zip(batch, gateways):
            if gw is None:
                redis.incr(f"unread:{uid}:{channel_id}")  # offline: catch up via REST
            else:
                online_by_gateway[gw].append(uid)
    for gw, uids in online_by_gateway.items():
        send_to_gateway(gw, uids, channel_id, seq, payload)  # one batched gRPC per gateway
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Gateway crash | 100K users disconnect, thundering reconnect | Stateful sockets | Client jittered backoff, server-side admission control on new connections, resync from `last_read_seq` via REST |
| Stale routing entry | Pushes to dead gateway, lost real-time delivery | TTL not yet expired | Delivery is best-effort; clients reconcile by seq gap detection |
| Out-of-order messages | Replies appear before questions | Ordering by wall clock or multi-worker fan-out | Per-channel sequence and per-channel worker |
| Hot channel | One fan-out worker pegged | 100K-member channel | Batch per gateway, subscription model, split workers by member range |
| Search leaks | User sees private-channel hit | Post-filtering ACL | Channel filter inside query |
| Presence storm | Redis and gateways saturated | Broadcasting every heartbeat | Broadcast only changes, only to watchers, debounce |
| Redis counter loss | Sequence regresses | Redis failover lost increments | Re-seed from Cassandra max seq, fence with epoch |
| Wide Cassandra partition | Slow reads, compaction pain | Unbounded partition per channel | Time/seq bucketing in partition key |

**What breaks first in practice:** fan-out for a few huge channels and the reconnect storm after a gateway or regional blip. Steady-state traffic is easy; the tails are the design.

## 6. Interview Angles

**[Easy] Why WebSockets instead of polling, and what happens to offline users?**
A persistent socket gives server push at sub-100 ms and avoids millions of empty polls. Offline members get an unread counter increment and push notification; on reconnect they fetch history by `last_read_seq` via REST.
**Cross-questions to expect:** WebSocket vs SSE vs long polling? How does the client detect missed messages?
**Trap:** Storing messages only on the gateway.

**[Medium] How do you guarantee the same order for all viewers of a channel?**
Order is needed per channel only. A per-channel atomic sequence from the Message Service is the clustering key; Kafka partitioning by `channel_id` and one fan-out worker per channel preserve order in delivery. Clients sort by `seq` and detect gaps.
**Cross-questions to expect:** What if the Redis counter is lost? How do multiple regions order a channel? Why not Snowflake IDs?
**Trap:** Ordering by server timestamp.

**[Hard] Deliver to a 10,000-member channel within 100 ms, and then scale to 500,000 members (Enterprise Grid).**
Cost is O(online). Use cached membership, pipelined MGET routing, per-gateway batched gRPC (one call per gateway, not per user), and offline counters. At 500K members, per-user push is wasteful; use channel subscriptions (only clients that have the channel open subscribe to live events), push a lightweight "new activity" signal for the rest, and shard fan-out by member range.
**Cross-questions to expect:** How do you bound the fan-out worker's memory? How do you prioritize mentions over normal messages? What happens when the routing table is stale?
**Trap:** Saying "just add more Kafka partitions"; the channel is the ordering unit, so one channel cannot be spread across consumers without a design change.

**[Hard] How do you implement a 90-day retention policy across petabytes in Cassandra, and secure search?**
Use Cassandra TTL at write time (`USING TTL`) or time-bucketed partitions with TWCS compaction so expired buckets drop as whole SSTables without tombstone storms; delete from ES by workspace index lifecycle. For search, ACL is a query-time channel filter backed by cached membership; revocations must invalidate the cache.
**Cross-questions to expect:** Legal hold per workspace? Per-channel retention overrides? GDPR delete?
**Trap:** Row-by-row `DELETE` creating tombstones.

## 7. Takeaways & Connections

- The user -> gateway registry plus per-channel ordered fan-out is the core; everything else is storage.
- Fan-out cost scales with online members; batch per gateway and pipeline lookups.
- Scope ordering to the channel and reuse `channel_id` as the shard key for Kafka, fan-out, and Cassandra.
- Search is a derived, eventually-consistent index with ACL inside the query.

Related: [WhatsApp](../02-medium/whatsapp.md) (1:1 and E2E subset) · [Overload Control](../../03-scaling/06-overload-control-and-timeouts.md) · [Message Queue design](distributed-message-queue.md) · [Notification Service](../02-medium/notification-service.md) · [WebSockets and SSE](../../02-building-blocks/01-networking/06-websockets-sse.md) · [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md) · [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md) · [Consistency & Conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md) · [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md) · [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md)
