---
module: "System Design / HLD Problems"
topic: "WhatsApp (Real-Time Messaging)"
subtopic: "Pinned WebSockets, persist-then-route over Redis pub/sub, Cassandra ordering, and Signal Protocol E2EE"
prerequisites: ["../../02-building-blocks/01-networking/06-websockets-sse.md", "../../04-advanced-topics/03-internals/05-cassandra-internals.md"]
difficulty: "medium"
tags: ["hld", "whatsapp", "messaging", "websocket", "cassandra", "signal-protocol", "e2ee"]
status: "unread"
---

# Design WhatsApp (Real-Time Messaging)

```mermaid
flowchart LR
    CA["Client A"] <-->|"WebSocket"| CSA["Chat Server A"]
    CSA -->|"1. Persist first"| CASS[("Cassandra (conversation_id, message_id)")]
    CSA -->|"2. Publish to inbox"| PUB["Redis Pub/Sub + Routing Registry"]
    PUB -->|"online: push"| CSB["Chat Server B"]
    CSB <-->|"WebSocket"| CB["Client B"]
    PUB -.->|"offline: no sub"| PUSH["Notification Service (FCM / APNs)"]
    CA -.->|"encrypted media blob"| S3[("S3 + CDN (Media Storage)")]
```

## 1. The Problem & Intuition

Asked at Meta, Telegram, Slack, and Discord. The WebSocket lesson explains why a persistent connection beats polling; here the consequence is that connections are stateful and pinned to a server, which drives the whole design. A real-time messaging platform must deliver 1-on-1 and group chats in under 100 ms with ordered delivery, sent/delivered/read receipts, offline buffering, and strict end-to-end encryption (E2EE) so the server itself never sees plaintext.

**Clarifying scope and functional requirements:** 1-on-1 messaging, group messaging up to 256 members (or 1,024 with capped fan-out), Sent (`✓`) -> Delivered (`✓✓`) -> Read (`blue ✓✓`) receipts, media sharing up to 100 MB, persistent searchable chat history on device, and online/last-seen presence.

**Non-functional requirements:**

- Scale: 2B registered users, 500M–600M concurrent connections, 100B messages/day (~1.16M messages/s).
- Latency: P99 message delivery under 100 ms for online recipients.
- Ordering: messages render in causal/send order within each conversation.
- Reliability: at-least-once delivery; offline messages retained durably on the server (30-day TTL) until acknowledged.
- Privacy: end-to-end encryption where servers route only ciphertext blobs.

**Why the naive design breaks.** HTTP short polling drains mobile batteries and multiplies QPS into tens of millions of empty requests. Routing directly server-to-server before persisting loses messages whenever a recipient's mobile socket drops mid-flight. Writing 350 MB/s of messages into a single relational database saturates random B-tree I/O, while trying to enforce strict global total order across 10,000 stateful chat servers introduces head-of-line blocking.

## 2. First-Principles Mechanics

### Stateful WebSockets and persist-then-route

Because WebSocket connections are long-lived and stateful, User B's active socket is pinned to one specific server among ~10,000 chat servers (holding ~50K–100K connections each via Go goroutines or epoll event loops). The architecture cleanly separates a **durable log** from a **volatile routing accelerator**:

1. **Connection registry (Redis):** Stores `user:{user_id}:server = "chat-server-7"` and `user:{user_id}:online = 1` with a 30-second TTL refreshed by client heartbeats (so abrupt mobile disconnects expire naturally without relying on TCP FIN packets).
2. **Persist-then-route:** Chat Server A writes the ciphertext to Cassandra *before* publishing to Redis pub/sub channel `user:{B}:inbox`. Pub/sub is merely a best-effort real-time accelerator; if User B is offline (no subscriber) or Chat Server B crashes mid-push, the message is already durable. The Notification Service sends a lightweight FCM/APNs push carrying only `message_id`, and User B pulls unread rows from Cassandra upon reconnecting.

### Why Cassandra over PostgreSQL for chat storage

| Dimension | Cassandra | PostgreSQL |
|---|---|---|
| Write path | Append-only LSM memtable + SSTables (no random B-tree updates) | B-tree page updates + WAL + vacuum overhead |
| Partitioning | Native consistent hashing on `conversation_id` | Manual sharding + cross-shard tooling |
| Clustering sort | Rows stored sorted on disk by `(conversation_id, message_id)` | Separate index scan required |
| 30-day offline TTL | Native per-row TTL compaction | Costly `DELETE` jobs causing bloat |

Partitioning by `conversation_id` and clustering by `message_id` means fetching unread messages since `last_read_message_id` is a single sequential disk range scan on one replica set.

### Ordering, idempotency, and watermark receipts

True "exactly-once" delivery across unreliable mobile networks does not exist; instead, split the contract across two distinct identifiers:

- **Idempotency (`client_msg_id`):** The sender generates a local UUID. On retry, Chat Server A checks Redis `SETNX dedup:{client_msg_id} 1 EX 86400` and returns the existing `message_id` instead of storing a duplicate.
- **Total order within a conversation (`message_id` + `client_timestamp`):** The server assigns a time-ordered Snowflake `message_id` as the Cassandra clustering key. Clients buffer out-of-order network arrivals briefly and render them in sequence order.
- **Watermark read receipts:** Rather than updating 500 individual rows when a user opens a chat, store a single monotonic `last_read_message_id` watermark per `(conversation_id, user_id)`. One `O(1)` update marks every earlier message read.

### Group messaging and media separation

For groups up to 256 (or 1,024) members, the server looks up the member list and fans out the message reference to each member's inbox channel (bounded fan-out-on-write). Media files (images/videos up to 100 MB) never flow through the messaging database: the client encrypts the file with a fresh symmetric AES key, uploads the blob directly to S3 via presigned URL, and sends only the CDN URL plus decryption key inside the E2EE text message.

### Signal Protocol E2EE and architectural inversion

E2EE does not bolt onto the side—it *inverts* what the backend can do:

1. **X3DH key exchange:** Clients upload public identity and one-time pre-keys (`PUT /api/v1/keys/public`). User A fetches B's bundle and derives a shared secret via Elliptic Curve Diffie-Hellman without transmitting the secret.
2. **Double Ratchet:** Each message advances the ratchet to derive a unique AES-256 key, giving **forward secrecy** (stealing today's key cannot decrypt yesterday's messages).
3. **Server inversion:** Because servers hold only ciphertext, full-text chat search moves client-side (local SQLite FTS), spam/abuse moderation loses message text and relies on metadata/graph velocity signals, and **multi-device sync** requires User A's client to encrypt *N* separate ciphertexts (one per linked device key for User B and User A's own companion devices). Out-of-band **Security Code** key fingerprints let users detect key-substitution MITM attacks.

## 3. Worked Numerical / Trace Example

```text
Message rate:      100B messages/day / 86,400 s   = ~1.16M messages/s
Avg payload size:  ~200 B text + E2EE overhead    = ~300 bytes/msg
Write bandwidth:   1.16M msg/s * 300 B            = ~350 MB/s -> 10-20 Cassandra nodes (30-50K/s each)
30-day offline:    30 * 100B * 300 B              = 900 TB raw -> 2.7 PB (RF=3) -> ~600-900 TB Snappy
Concurrent WS:     500M online / 50K conns/server = 10,000 chat servers (~10 KB + 1 FD/conn)
Status transitions:3 events (sent/deliv/read) * 1.16M = ~3.5M status writes/s (Redis + Cassandra)
Media storage:     5% * 100B = 5B media/day * 2 MB blended = ~10 PB/day in S3
```

**Delivery trace (User A on Chat Server 1 -> User B on Chat Server 7):**

1. Client A encrypts `"Hey"` using its Double Ratchet session key for B's device and sends `{client_msg_id: "uuid-91", encrypted_payload: "..."}` over its pinned WebSocket.
2. Chat Server 1 runs `SETNX dedup:uuid-91 1 EX 86400` (succeeds), generates Snowflake `message_id = m123`, writes `(conv456, m123, payload)` to Cassandra, and sends `ack` back to A (Client A displays single tick `✓`).
3. Chat Server 1 publishes to Redis channel `user:B:inbox`. Chat Server 7 (subscribed for B) receives the event and pushes `m123` down B's WebSocket (< 100 ms total).
4. Client B decrypts, sends `delivered` ack -> Chat Server 7 notifies A (double tick `✓✓`). When B opens `conv456`, B sends `{last_read_message_id: "m123"}`, updating the watermark and turning A's ticks blue (`blue ✓✓`). If B had been offline, step 3 has no Redis subscriber, FCM/APNs wakes B's phone, and B fetches `message_id > last_read` from Cassandra on reconnect.

## 4. Minimal Code / Schema / Execution Pattern

```http
WebSocket: wss://msg.whatsapp.com/connect?user_id=u123&token=<auth>

WS client -> server:
{ "type": "message", "conversation_id": "conv456", "recipient_id": "u789",
  "encrypted_payload": "<base64>", "client_msg_id": "uuid-91", "client_timestamp": 1735689600000 }

WS server -> client:
{ "type": "ack", "client_msg_id": "uuid-91", "server_message_id": "m123" }
{ "type": "status", "message_id": "m123", "status": "delivered", "user_id": "u789" }

REST:
GET /api/v1/conversations/{conv_id}/messages?before=<msg_id>&limit=50
PUT /api/v1/conversations/{conv_id}/read?last_message_id=m123
PUT /api/v1/keys/public
```

```sql
-- Cassandra schema: clustered by time-ordered Snowflake message_id
CREATE TABLE messages (
    conversation_id UUID,
    message_id      BIGINT,
    sender_id       UUID,
    encrypted_body  BLOB,
    client_ts       BIGINT,
    PRIMARY KEY ((conversation_id), message_id)
) WITH CLUSTERING ORDER BY (message_id ASC)
  AND default_time_to_live = 2592000;

CREATE TABLE conversation_watermarks (
    conversation_id UUID,
    user_id         UUID,
    last_delivered  BIGINT,
    last_read       BIGINT,
    PRIMARY KEY ((conversation_id), user_id)
);
```

```python
import json


def persist_and_route(redis_client, cassandra, id_gen, push_svc, msg: dict) -> int:
    dedup_key = f"dedup:{msg['client_msg_id']}"
    existing_id = redis_client.get(dedup_key)
    if existing_id is not None:
        return int(existing_id)

    message_id = id_gen.next_id()
    if not redis_client.set(dedup_key, str(message_id), nx=True, ex=86400):
        cached = redis_client.get(dedup_key)
        if cached is not None:
            return int(cached)

    # 1. Persist durably BEFORE real-time routing
    cassandra.insert_message(
        conversation_id=msg["conversation_id"],
        message_id=message_id,
        sender_id=msg["sender_id"],
        encrypted_body=msg["encrypted_payload"],
        client_ts=msg["client_timestamp"],
    )

    # 2. Best-effort real-time push via Redis pub/sub; fallback to push notification
    inbox_channel = f"user:{msg['recipient_id']}:inbox"
    receivers = redis_client.publish(inbox_channel, json.dumps({"message_id": message_id, **msg}))
    if receivers == 0:
        push_svc.notify_new_message(msg["recipient_id"], msg["conversation_id"], message_id)
    return message_id
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Message loss on socket drop | Sender sees sent `✓`, recipient never gets message | Routing to pub/sub *before* durable persistence | Always persist to Cassandra first; replay since watermark on reconnect |
| Reconnect thundering herd | Chat tier & Cassandra spike after PoP outage | Millions of mobile clients reconnect & sync at once | Jittered exponential backoff on client + connection admission rate limits |
| Duplicate messages on 3G | Recipient sees identical message twice | Mobile retries before receiving server `ack` | Idempotent `SETNX dedup:{client_msg_id}` returning original `message_id` |
| Presence broadcast storm | Presence updates dwarf actual message traffic | Pushing online/offline changes to all 500 contacts | Lazy presence fetch on chat open + debounce + 30 s heartbeat TTL |
| Hot group partition | One active 1,000-user group lags a Cassandra node | All rows share one `conversation_id` partition key | Bucket partition key `(conversation_id, time_bucket)` or cap group size |
| Multi-device fan-out bloat | Group message multiplies into thousands of blobs | Per-device E2EE ciphertexts x 256 members x 4 devices | Cap linked devices (e.g., 4) and use Sender Keys for group E2EE |
| Group message ordering across shards | Two members see different interleavings | Different servers stamp Snowflake IDs with slightly skewed clocks | Order by the single partition's `message_id` as stored; clients re-sort on arrival, and causal gaps are tolerated |
| Key substitution MITM | Compromised server swaps B's public key | Clients blindly trust key server responses | Expose out-of-band Security Code fingerprints + key transparency logs |

**What breaks first in practice:** thundering-herd WebSocket reconnect storms (when a regional gateway restarts and millions of phones immediately re-authenticate and query Cassandra history) and presence fan-out amplification—not raw Cassandra text ingestion.

## 6. Interview Angles

**[Easy] Why WebSockets over HTTP polling, how do ✓ / ✓✓ / blue ✓✓ work, and what happens offline?**
WebSockets hold a persistent full-duplex TCP connection so the server pushes messages in < 100 ms without polling overhead or battery drain. Single `✓` = server persisted to Cassandra; double `✓✓` = recipient's device acknowledged delivery over WebSocket; blue `✓✓` = recipient updated their `last_read_message_id` watermark. If offline, the message stays in Cassandra (30-day TTL), FCM/APNs wakes the device with just the `message_id`, and the client syncs unread messages on reconnect.
**Cross-questions to expect:** Why shouldn't the FCM/APNs payload carry the message body? What if the user deletes the app?
**Trap:** Putting plaintext or large payloads inside Apple/Google push notifications, leaking metadata or violating E2EE.

**[Medium] How does routing work across 10,000 chat servers, how do you guarantee ordering, and why Cassandra?**
Redis tracks which chat server holds each user's live WebSocket (`user:{id}:server`) and each server subscribes to its connected users' pub/sub channels. Chat Server A persists to Cassandra *first*, then publishes to `user:{B}:inbox`. Ordering splits into `client_msg_id` (UUID for `SETNX` idempotency) and server Snowflake `message_id` (Cassandra clustering key); the client buffers brief out-of-order arrivals. Cassandra wins over PostgreSQL at 350 MB/s because append-only LSM writes avoid random B-tree page updates and scale horizontally across partitions.
**Cross-questions to expect:** What happens if Chat Server B dies between Redis publish and WebSocket write? How do read receipts avoid O(N) database writes?
**Trap:** Conflating `client_msg_id` and `message_id`, or routing before persisting.

**[Hard] Multi-device sync under Signal E2EE, group fan-out at 256 members, and encrypted search.**
Signal Protocol uses X3DH to derive a shared secret from public pre-keys and Double Ratchet to rotate per-message AES-256 keys (forward secrecy). Because servers never see plaintext, multi-device requires encrypting a separate ciphertext per recipient and sender companion device (or Sender Keys in groups so one sender uploads one ciphertext per group epoch instead of `N` copies). Group fan-out pushes lightweight references to 256 member inboxes while media lives once as an encrypted blob in S3/CDN. Full-text search must run locally on the client's encrypted device database (SQLite FTS), because server-side plaintext indexing violates E2EE.
**Cross-questions to expect:** What happens to server-side spam/abuse detection under E2EE? How do you detect if a compromised server swaps a public key?
**Trap:** Proposing server-side Elasticsearch indexing of message bodies while claiming the system is end-to-end encrypted.

## 7. Takeaways & Connections

- Separate **durable storage** (Cassandra, written *first*) from **volatile real-time routing** (Redis pub/sub across pinned WebSocket servers).
- Split delivery correctness into two IDs: `client_msg_id` (`SETNX` idempotency) + Snowflake `message_id` (storage order) + `last_read_message_id` (O(1) receipt watermark).
- End-to-end encryption inverts the architecture: search moves to the device, media goes to S3 as encrypted blobs, and multi-device sync multiplies client-side encryption.
- Model presence with TTL heartbeats and pull-on-open rather than eager broadcast to every contact.

Related: [WebSockets & SSE](../../02-building-blocks/01-networking/06-websockets-sse.md), [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Consistency & Conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md), [Cassandra Internals](../../04-advanced-topics/03-internals/05-cassandra-internals.md), [Chat System](../03-hard/chat-system.md), [Notification Service](notification-service.md), [ID generation lab](../../labs/09_id_generation.py), [Overload Control](../../03-scaling/06-overload-control-and-timeouts.md) (admission control for reconnect storms). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
