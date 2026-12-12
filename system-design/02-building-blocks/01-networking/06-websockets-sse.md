---
module: "System Design / Building Blocks"
topic: "WebSockets, SSE & Long Polling"
subtopic: "Server-push protocols, handshake, tradeoffs, fan-out scaling with pub/sub, reconnection"
prerequisites: ["01-load-balancers.md"]
difficulty: "intermediate"
tags: ["websocket", "sse", "long-polling", "real-time", "pub-sub", "networking"]
status: "unread"
---

# WebSockets, SSE & Long Polling

```mermaid
flowchart LR
    A["User A (WS)"] --> G1["WS Gateway 1 (50K conns)"]
    B["User B (WS)"] --> G2["WS Gateway 2 (50K conns)"]
    G1 -->|"publish"| K["Pub/Sub Broker (Redis / Kafka)"]
    K -->|"subscribe: fan-out"| G1
    K -->|"subscribe: fan-out"| G2
    G2 --> B
```

## 1. The Problem & Intuition

A [load balancer](01-load-balancers.md) assumes requests are short and independent, so any backend can take the next one. HTTP is a pull protocol: the client asks, the server answers, the connection closes. For WhatsApp, a friend's message would only appear if they refreshed. Real-time apps need the server to push data to the client the moment it exists. Three techniques do this, ordered from oldest and simplest to most powerful: long polling, Server-Sent Events (SSE) and WebSockets. Picking the wrong one is a classic interview red flag, and each has a different scaling cost, because holding a connection open per user turns a stateless fleet into a stateful one.

## 2. First-Principles Mechanics

### Long polling

The client sends a normal request and the server deliberately does not answer until data arrives (or a timeout around 30 s). It then responds, and the client immediately reconnects.

```text
Client --GET /messages--> Server (holds...)
Client <-200 {new msgs}-- Server
Client --GET /messages--> Server (immediately reconnects)
```

It works with any HTTP stack and any firewall, and is bidirectional (the client uses ordinary requests to send). Latency is about 100 to 500 ms (a full round trip per message, plus reconnect), and scaling is poor because each waiting client occupies a thread or connection plus repeated headers. Use it where WebSockets are blocked or updates are rare (waiting for a background job). GitHub's notifications historically used it.

### Server-Sent Events (SSE)

SSE is a one-way, persistent HTTP response of type `text/event-stream`. The server pushes events; the client sends data through separate ordinary requests.

```text
data: {"score": 48}\n\n
```

The browser `EventSource` API reconnects automatically and can resume with `Last-Event-ID`. Latency is about 10 to 50 ms. It works through standard load balancers and proxies, and over HTTP/2 many streams multiplex on one connection (over HTTP/1.1 browsers cap about 6 connections per origin). It is a fit for notifications, live dashboards and scores, CI log streaming, and LLM token streaming (ChatGPT-style responses; see [LLM Chat System](../../05-hld-problems/03-hard/llm-chat-system.md)).

### WebSockets

A WebSocket upgrades an HTTP connection into a persistent, full-duplex TCP channel.

```text
Client --GET /chat, Upgrade: websocket, Sec-WebSocket-Key--> Server
Client <-101 Switching Protocols, Sec-WebSocket-Accept------ Server
===== bidirectional frames, ping/pong keepalive =====
```

Latency is about 1 to 10 ms and either side can send at any time. The cost is statefulness: each connection is a file descriptor plus TCP and application state pinned to one server. It needs WebSocket-aware proxies (Upgrade and Connection headers, long idle timeouts). Reconnect is manual. Some corporate firewalls interfere. Fits chat (WhatsApp, Slack, Discord), multiplayer games, collaborative editing and trading feeds.

### Comparison

| Feature | Long Polling | SSE | WebSockets |
|---|---|---|---|
| Direction | Bidirectional (via separate requests) | Server to client only | Full duplex |
| Latency | ~100-500 ms | ~10-50 ms | ~1-10 ms |
| Protocol | HTTP | HTTP | WebSocket over TCP |
| Load balancer | Standard | Standard (disable buffering, long timeout) | Upgrade-aware; L4 or L7 with long idle timeout |
| Firewall friendly | Yes | Yes | Sometimes not |
| Auto-reconnect | Manual | Built in | Manual |
| Server load | High (repeated requests) | Medium | Medium to high (stateful) |
| Best for | Legacy, rare updates | Notifications, streams, LLM tokens | Chat, gaming, trading |

### Decision framework

```text
Bidirectional? yes -> WebSockets
no (server push only) -> SSE
   WebSocket/SSE blocked by the network? -> Long polling
```

### Scaling fan-out

One server cannot hold millions of connections (each costs a file descriptor, kernel buffers and app memory). Shard connections across gateways (for example 50K each) and connect the gateways with a pub/sub broker (Redis Pub/Sub, Kafka; see [Message Brokers](../04-coordination/01-message-brokers.md)). A message is published once, and every gateway pushes to its own subscribed local clients. A presence or routing table (user to gateway) enables targeted delivery instead of global broadcast. Discord and Slack scale this way. L4 balancing with sticky routing keeps a connection on one gateway for its lifetime (see [Load Balancers](01-load-balancers.md)).

### Sticky sessions and routing a message to the right socket

A WebSocket is sticky by nature: once the handshake lands on a gateway, the TCP connection stays there until it closes, so no cookie affinity is needed for the connection itself. Stickiness matters at two other points. First, the handshake and any pre-upgrade requests (a token exchange, a long-poll fallback using Socket.IO-style transports) must reach the same gateway, which needs cookie or IP-hash affinity at the L7 LB, or an L4 LB that hashes the connection. Second, application state kept in gateway memory (subscriptions, per-user cursors) dies with the connection, so keep it in Redis and treat the gateway as a disposable pipe that rebuilds state on reconnect. To deliver to one user, look up `user_id -> gateway_id` in a Redis hash written at connect (with a TTL refreshed by heartbeats so crashed gateways age out), then publish to that gateway's channel. To deliver to a group, publish once to a room topic that each gateway subscribes to only if it holds at least one member, which keeps a gateway from receiving traffic for rooms it has no sockets in.

Fan-out has two shapes with different costs. **Fan-out on write** pushes a copy to each recipient's connection or inbox at send time: reads are trivial and latency is low, but a 1M-member room means 1M deliveries per message. **Fan-out on read** stores the message once and clients pull or are notified with a lightweight pointer: sends are cheap and large rooms survive, but each reader does work. Production chat systems mix them by room size, pushing for small groups and notifying plus pulling for huge ones.

## 3. Worked Numerical / Trace Example

**Connection capacity.** 5 million concurrent users, 50,000 connections per gateway:

```text
gateways = 5,000,000 / 50,000 = 100 (plan 130 for ~75% utilization and failover headroom)
memory per connection ~ 20 KB (buffers + state) -> 50,000 * 20 KB = 1 GB per gateway
```

**Celebrity fan-out.** A room has 1,000,000 members, spread over 100 gateways (10,000 members each). One message of 500 bytes:

```text
Broker publishes: 1 message -> 100 subscriber deliveries (not 1,000,000)
Each gateway pushes to 10,000 sockets: 10,000 * 500 B = 5 MB per gateway
Total egress: 1,000,000 * 500 B = 500 MB
```

At 10 messages/s that is about 5 GB/s of aggregate egress across 100 gateways, around 400 Mbps each, which is why very large rooms fall back to batching or lazy pull.

**Reconnect storm.** When a gateway with 50,000 clients dies, they all reconnect. With exponential backoff base 1 s, factor 2, cap 30 s, plus full jitter, the arrivals spread across the window instead of hitting at t=0, so the surviving gateways do not see 50,000 simultaneous TLS handshakes.

## 4. Minimal Code / Config / Execution Pattern

**SSE endpoint (Python asyncio, aiohttp):**

```python
import asyncio
import json

from aiohttp import web


async def events(request):
    resp = web.StreamResponse(headers={
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",
    })
    await resp.prepare(request)
    last_id = int(request.headers.get("Last-Event-ID", 0))
    try:
        while True:
            last_id += 1
            payload = json.dumps({"score": last_id})
            await resp.write(f"id: {last_id}\ndata: {payload}\n\n".encode())
            await asyncio.sleep(1)
    except (asyncio.CancelledError, ConnectionResetError):
        pass
    return resp


app = web.Application()
app.add_routes([web.get("/events", events)])
```

**WebSocket broadcast with local fan-out (aiohttp):**

```python
import aiohttp
from aiohttp import web

CLIENTS = set()


async def ws_handler(request):
    ws = web.WebSocketResponse(heartbeat=20)
    await ws.prepare(request)
    CLIENTS.add(ws)
    try:
        async for msg in ws:
            if msg.type == aiohttp.WSMsgType.TEXT:
                for c in list(CLIENTS):
                    if not c.closed:
                        await c.send_str(msg.data)
    finally:
        CLIENTS.discard(ws)
    return ws


app = web.Application()
app.add_routes([web.get("/ws", ws_handler)])
```

In production, replace the local loop with publish to Redis/Kafka and have each gateway subscribe and push to its own `CLIENTS`.

**Browser clients:**

```javascript
const es = new EventSource("/api/notifications");
es.onmessage = (e) => console.log(JSON.parse(e.data));

const ws = new WebSocket("wss://chat.example.com/ws");
ws.onopen = () => ws.send(JSON.stringify({ type: "join", room: "general" }));
ws.onmessage = (e) => appendMessage(JSON.parse(e.data));
```

**Nginx proxying WebSockets and SSE:**

```nginx
location /ws {
    proxy_pass http://ws_backend;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_read_timeout 3600s;
}
location /events {
    proxy_pass http://sse_backend;
    proxy_http_version 1.1;
    proxy_set_header Connection "";
    proxy_buffering off;
    proxy_read_timeout 3600s;
}
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Gateway crash | All its clients disconnect at once | Connections pinned to one server | Client reconnect with exponential backoff plus jitter; rehydrate state; resume via last-event or sequence ID |
| Reconnect storm | Surviving gateways overload | Synchronized retries | Jitter, connection rate limits, capacity headroom |
| Idle connections dropped | Silent disconnects every 60 s | LB or NAT idle timeout | Ping/pong heartbeats, raise idle timeouts |
| SSE appears frozen | Events arrive in bursts | Proxy buffering | `proxy_buffering off`, `X-Accel-Buffering: no` |
| Fan-out overload | Slow rooms, broker lag | Per-message push to millions | Shard by room, pub/sub tiering, batching or lazy pull |
| Missed messages | Gaps after reconnect | No resume cursor | Per-stream sequence IDs, `Last-Event-ID`, catch-up fetch |
| Slow consumer | Server memory growth | Unbounded send buffer | Backpressure, bounded queues, drop or disconnect |
| Sticky state lost on failover | Subscriptions or cursors vanish when a gateway dies | State held in gateway memory | Keep state in Redis; rebuild on reconnect |
| Auth on long-lived connection | Revoked token still works | Auth only at handshake | Periodic re-auth, short-lived tokens |

**What breaks first in practice:** reconnect behavior and idle timeouts, not steady-state throughput. A rolling deploy or one gateway failure triggers a thundering herd of reconnects, and an intermediary silently kills idle sockets.

## 6. Interview Angles

**[Easy] When do you use SSE versus WebSockets?**
SSE for server-to-client streams (notifications, live scores, LLM token streaming): it is plain HTTP, works with standard LBs, and reconnects automatically. WebSockets for bidirectional low-latency traffic (chat, games, collaboration, trading).

**Cross-questions to expect:** How does the client send data with SSE? Why does ChatGPT use SSE? What is the HTTP/1.1 6-connection limit?

**Trap:** Choosing WebSockets by default for one-way updates.

**[Medium] How do you scale WebSockets to millions of connections?**
Shard connections across gateways of about 50K each, and use a pub/sub broker so a message is published once and each gateway pushes to its local clients. Keep a user-to-gateway presence map for targeted delivery. Use L4 or sticky routing so each connection stays on one gateway, and add per-connection backpressure.

**Cross-questions to expect:** How do you deliver to a user on another gateway? How do you handle a million-member room? How do you size the fleet? (See the capacity trace above.)

**Trap:** Broadcasting from one server to all sockets, which cannot hold the connections.

**[Hard] A WebSocket gateway with 50,000 clients crashes during a deploy. What happens and how do you make it safe?**
All 50,000 clients drop and reconnect, possibly together. Use exponential backoff with full jitter on the client, connection admission control and headroom on the gateway fleet, drain connections gradually during deploys (stop accepting, send a reconnect hint, close in batches), and give every message a sequence ID so clients resume from the last seen ID without loss or duplicates.

**Cross-questions to expect:** How do you guarantee ordering and exactly-once display? (Sequence IDs plus idempotent client handling; see [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).) Where do messages queue while the client is offline?

**Trap:** Assuming the connection is the source of truth. State must live behind it.

**[Medium] Why not just use long polling everywhere?**
Each message costs a full request cycle with headers, reconnects add latency, and every waiting client holds a thread or connection. It is a fallback for blocked environments or rare updates.

**Cross-questions to expect:** How does HTTP/2 change the cost?

**Trap:** Calling it obsolete. It is the universal fallback.

## 7. Takeaways & Connections

- Pick by direction and frequency: WebSockets for duplex, SSE for server push, long polling as a fallback.
- Persistent connections make servers stateful, so scale with sharded gateways plus pub/sub fan-out.
- Plan for reconnection: backoff with jitter, resume IDs, heartbeats and drained deploys.
- Check every intermediary (LB, proxy, NAT) for idle timeouts and buffering.

Related: [Load Balancers](01-load-balancers.md), [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [Queueing and Tail Latency](../../03-scaling/05-queueing-and-tail-latency.md), [Reverse Proxy](02-reverse-proxy.md), [API Gateway](03-api-gateway.md), [Message Brokers](../04-coordination/01-message-brokers.md), [Rate Limiting](../02-performance/02-rate-limiting.md).

Applied in: [WhatsApp](../../05-hld-problems/02-medium/whatsapp.md), [Chat System](../../05-hld-problems/03-hard/chat-system.md), [LLM Chat System](../../05-hld-problems/03-hard/llm-chat-system.md), [Ride Sharing](../../05-hld-problems/03-hard/ride-sharing.md).
