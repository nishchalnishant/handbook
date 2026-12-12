---
module: "System Design / Foundations"
topic: "Networking for System Design"
subtopic: "OSI layers, TCP vs UDP, handshake and slow-start cost, HTTP/1.1 to HTTP/3, REST/GraphQL/gRPC, real-time push, DNS"
prerequisites: ["../01-system-design-basics/01-fundamentals.md", "01-storage-fundamentals.md"]
difficulty: "beginner"
tags: ["system-design", "networking", "tcp", "udp", "http3", "quic", "dns", "websockets", "grpc"]
status: "unread"
---

# Networking for System Design

```mermaid
sequenceDiagram
    participant C as "Client"
    participant S as "Server"
    C->>S: "SYN"
    S->>C: "SYN-ACK"
    C->>S: "ACK + TLS ClientHello"
    S->>C: "ServerHello, cert, Finished"
    C->>S: "Finished + HTTP request"
    S->>C: "HTTP response"
```

## 1. The Problem & Intuition

An engineer builds a fast API: the handler takes 5 ms. Users in Europe calling a US region still wait over half a second. The server is not slow; the request spends its time in transit. On a request path, the number of network round trips usually determines latency far more than bandwidth does, because each round trip costs a full RTT (about 0.5 ms inside a datacenter, about 150 ms across continents) and no engineering removes the speed of light.

Networking therefore reduces to three questions a designer must answer. How is the data delivered (reliable and ordered, or fast and lossy)? How many round trips does it take to get the first byte? And how does the client discover where to go? The sections below cover each, plus the API styles and real-time patterns built on top.

When something breaks, the OSI model gives a debugging map: work down the layers from application to wire.

| Layer | Examples | Role | Mail analogy |
|---|---|---|---|
| 7 Application | HTTP, DNS | Your API requests | Writing the letter |
| 6 Presentation | TLS | Encryption, encoding | Translating it |
| 5 Session | Sockets | Opening and managing a connection | Opening a courier account |
| 4 Transport | TCP, UDP | How data is delivered | Certified vs plain delivery |
| 3 Network | IP, BGP | Routing across networks | Planning the flight route |
| 2 Data link | MAC, Ethernet | Hop between adjacent machines | Local truck |
| 1 Physical | Fiber, WiFi, copper | Bits on the wire | The road |

## 2. First-Principles Mechanics

### TCP vs UDP

**TCP** provides a reliable, ordered byte stream. It needs a handshake before data flows, retransmits lost packets, and delivers bytes strictly in order, so one lost packet stalls everything behind it. Use it when loss is unacceptable: web pages, email, database traffic. **UDP** just sends datagrams: no handshake, no retransmission, no ordering. Use it when a late packet is worse than a missing one: live video, voice, multiplayer games. (A skipped frame is better than a frozen call.)

### Connection setup cost: count round trips

- **TCP handshake:** 1 RTT (SYN, SYN-ACK, ACK; data can ride the third packet).
- **TLS 1.2:** 2 further RTTs, so a new HTTPS connection costs 3 RTTs before your request is even sent.
- **TLS 1.3:** 1 RTT, with 0-RTT resumption for repeat connections (at the cost of replay risk for non-idempotent requests).
- **QUIC (HTTP/3):** 1 RTT for a new connection, 0-RTT on resumption, because transport and crypto handshakes are merged.

This is why **connection pooling and keep-alive** exist: pay the handshake once and amortize it. It is also why a design with four serial cross-region calls costs 600 ms before any compute.

### TCP behaviors that bite

- **Slow start:** TCP begins with a small congestion window (`initcwnd`, about 10 segments) and roughly doubles it each RTT. Short connections end before reaching full speed, another reason to keep connections warm. Modern stacks use BBR (models bandwidth and RTT) rather than loss-based CUBIC.
- **Nagle plus delayed ACK:** small writes are batched, and the interaction can add about 40 ms. Latency-sensitive services set `TCP_NODELAY`.
- **Head-of-line (HOL) blocking:** TCP delivers in order, so one lost packet blocks every byte behind it.

### HTTP evolution

| Version | Transport | Key idea | Remaining problem |
|---|---|---|---|
| HTTP/1.0 | TCP | One request per TCP connection | Handshake cost on every request |
| HTTP/1.1 | TCP | Keep-alive; pipelining (responses must still return in order); browsers open about 6 connections per host | Application-level HOL blocking: a slow response blocks the ones behind it |
| HTTP/2 | One TCP connection | Binary framing, multiplexed streams, HPACK header compression (server push exists but is rarely used) | TCP-level HOL: one lost packet stalls all streams |
| HTTP/3 | QUIC over UDP | Independent streams, 0/1-RTT handshake, built-in TLS 1.3, connection migration across networks | Less mature middlebox/UDP support, more CPU |

### API styles

| Style | Strength | Weakness | Use for |
|---|---|---|---|
| REST over HTTP | Ubiquitous, cache-friendly, human-debuggable | Over-fetching and under-fetching (multiple round trips) | Public APIs, browsers |
| GraphQL | Client picks fields; one round trip for nested data | Harder to cache; N+1 resolver problem; query-cost control needed | Mobile clients, nested resources |
| gRPC (HTTP/2, Protobuf) | Binary, roughly 3-10x smaller than JSON, streaming, generated contracts | Not natively browser-friendly | Internal service-to-service traffic |

### Real-time push

Plain request/response cannot push. The options, in increasing capability: **short polling** (ask every N seconds; wasteful), **long polling** (server holds the request until data exists), **SSE** (one-way server-to-client stream over HTTP with automatic reconnect: scores, tickers, notifications), and **WebSocket** (full-duplex: chat, games, collaboration). WebSockets are stateful, long-lived connections, so you cannot balance them per request. You need sticky routing, a pub/sub backplane (for example Redis) so a message reaches a user connected to another server, and a plan for reconnection storms during deploys. Prefer SSE if you only need server-to-client. See [WebSockets and SSE](../../02-building-blocks/01-networking/06-websockets-sse.md) and [Load balancers](../../02-building-blocks/01-networking/01-load-balancers.md).

### DNS

Computers route by IP (`93.184.216.34`); people use names. DNS resolves names to addresses through a hierarchy with caching at every level. A lookup for `google.com` checks the browser cache, then the OS cache and hosts file, then the recursive resolver (usually the ISP's). Only on a miss does the resolver ask a root server (which answers "try the `.com` TLD servers"), then the TLD server (which answers "try Google's authoritative server"), and finally the authoritative server returns the IP. Every hop caches the answer. A cold lookup costs roughly 100-200 ms, so DNS is part of time-to-first-byte (the `time_namelookup` field in the `curl` command below). Because the hierarchy is distributed, there is no single point of failure.

| Record | Purpose | Example |
|---|---|---|
| A / AAAA | Name to IPv4 / IPv6 address | `google.com -> 142.250.80.46` |
| CNAME | Alias to another name (not allowed at the zone apex) | `www.google.com -> google.com` |
| MX | Mail server for the domain | `google.com -> smtp.google.com` |
| NS | Authoritative name server for the zone | `google.com -> ns1.google.com` |
| TXT | Free text: SPF, DKIM, domain-ownership checks | verification tokens |
| SRV | Host and port of a service (used for service discovery) | `_sip._tcp.example.com` |

Each record carries a **TTL** (typically 300 s to 86,400 s); resolvers may keep the answer that long. Low TTL means faster propagation but more queries; high TTL means fewer queries but slower change. That is why DNS changes "take a while": a 24-hour TTL means some resolvers keep the old IP for up to 24 hours. Before migrating a service, lower the TTL (for example to 60 s) a few days ahead.

DNS also acts as infrastructure: weighted or round-robin records for global load balancing (GSLB; simple and needs no extra hardware, but it has no health checking and TTL caching skews the distribution); GeoDNS or latency routing (Route 53, Cloudflare) that returns a different IP per client location to reach the nearest healthy region; health-checked records that drop unhealthy servers automatically; **anycast** (same IP announced from many places via BGP, how CDNs and 8.8.8.8 work). But because of TTL caching (and resolvers that ignore low TTLs), DNS is a slow failover mechanism. For fast failover use a load balancer with a stable virtual IP. See also [CDN](../../02-building-blocks/01-networking/05-cdn.md) and [Service discovery](../../02-building-blocks/01-networking/04-service-discovery.md).

### CDN basics

A CDN is a distributed set of edge servers (points of presence) that cache content near users. A request goes to the nearest edge; on a hit the edge answers immediately, and on a miss it fetches from the origin, stores the response, and returns it. Static assets (images, CSS, JS, fonts, video segments) are the natural fit, while API responses with short TTLs and personalized content via edge compute are possible. Beyond latency, edges absorb DDoS spikes, terminate TLS close to the user (the 40 ms handshake case in Section 3A), resize and compress images, and balance across origins. CloudFront, Cloud CDN, Azure CDN, Cloudflare, Akamai, and Fastly are the common options.

### How a request crosses the internet

Typing a URL triggers, in order: DNS resolution, a TCP handshake, a TLS handshake, the HTTP request, server processing, the response, and rendering. Underneath, your ISP hands traffic to other networks at Internet Exchange Points (IXPs), BGP decides routes between autonomous systems, and submarine cables carry about 99% of international traffic. This is why cross-continent RTT has a physical floor.

### SSH in one paragraph

SSH opens TCP on port 22, uses a Diffie-Hellman key exchange to agree on a shared secret, has the client verify the server's host key (the first-connect fingerprint prompt), authenticates the user, and then encrypts the whole session with the shared key. Key-based login is stronger than passwords: `ssh-keygen` creates a pair, the public key goes into the server's `~/.ssh/authorized_keys`, and the client proves possession of the private key through challenge-response without ever sending it.

### Status codes worth knowing

| Code | Meaning | Typical use |
|---|---|---|
| 200 / 201 / 204 | OK / Created / No Content | Successful GET / POST / DELETE |
| 301 / 304 | Moved Permanently / Not Modified | Permanent redirect / use cached copy (conditional GET) |
| 400 / 401 / 403 / 404 | Bad request / unauthenticated / forbidden / missing | Client errors |
| 429 | Too Many Requests | Rate limited; send `Retry-After` |
| 500 / 502 / 503 | Server error / bad upstream / overloaded | Alert on 5xx rate; 502 usually means the proxy's upstream died |

## 3. Worked Numerical / Trace Example

### A. Time to first byte, by protocol

Client to server RTT = 150 ms (cross-continent). Time to first response byte = handshake RTTs + 1 RTT for request/response (server compute ignored).

| Scenario | Handshake RTTs | Total RTTs | Time to first byte |
|---|---|---|---|
| New TCP + TLS 1.2 | 1 + 2 = 3 | 4 | 600 ms |
| New TCP + TLS 1.3 | 1 + 1 = 2 | 3 | 450 ms |
| New QUIC (HTTP/3) | 1 | 2 | 300 ms |
| QUIC 0-RTT resumption | 0 | 1 | 150 ms |
| Reused keep-alive connection | 0 | 1 | 150 ms |

A per-request fresh TLS 1.2 connection is four times slower than a pooled one. Terminating TLS at an edge PoP 10 ms away cuts the client leg to `4 x 10 ms = 40 ms` for TLS 1.2, `3 x 10 ms = 30 ms` for TLS 1.3 and `2 x 10 ms = 20 ms` for QUIC, with the edge keeping a warm connection to the origin.

**Bandwidth-delay product.** Round trips are not the only ceiling. A TCP connection can have at most one window of unacknowledged data in flight, so throughput is bounded by `window / RTT`. A 1 Gbps link with 100 ms RTT holds `10^9 / 8 x 0.1 = 12.5 MB` in flight, far above a default 64 KB window (about 5 Mbps). That is why cross-region bulk transfers need window scaling, larger buffers, or many parallel streams, and why moving data closer to the reader beats tuning a long-haul connection.

### B. Slow start on a 1 MB response

With `initcwnd = 10` segments of 1,460 bytes, and the window doubling each RTT:

```text
1 MB / 1,460 B ~ 718 segments
RTT 1 : cwnd 10  -> cumulative 10
RTT 2 : cwnd 20  -> 30
RTT 3 : cwnd 40  -> 70
RTT 4 : cwnd 80  -> 150
RTT 5 : cwnd 160 -> 310
RTT 6 : cwnd 320 -> 630
RTT 7 : cwnd 640 -> 1,270 >= 718   done
```

About 7 RTTs to deliver 1 MB, i.e. 7 x 150 ms ~ 1.05 s on a cold cross-continent connection even on a gigabit link. On a warm connection whose window has already grown, it can finish in 1-2 RTTs. Bandwidth was never the limit.

### C. HTTP/2 vs HTTP/3 under loss

100 multiplexed streams share one HTTP/2 TCP connection. A single lost packet with 150 ms RTT stalls all 100 streams until retransmission completes (at least one more RTT). Under HTTP/3 only the stream owning the lost packet waits.

### D. Polling cost

10 million clients short-polling every 5 s generate `10,000,000 / 5 = 2,000,000` requests per second, nearly all returning "no news". An SSE or WebSocket connection per client replaces that with 10 million idle sockets, but only real events cost work.

## 4. Minimal Code / Config / Execution Pattern

A reusable pooled HTTP client plus `TCP_NODELAY` on a raw socket:

```python
import socket

import requests


def make_session() -> requests.Session:
    s = requests.Session()  # keep-alive: reuses TCP+TLS connections
    adapter = requests.adapters.HTTPAdapter(pool_connections=20, pool_maxsize=100)
    s.mount("https://", adapter)
    return s


def low_latency_socket(host: str, port: int) -> socket.socket:
    sock = socket.create_connection((host, port), timeout=3)
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)  # disable Nagle
    return sock


def rtt_budget(rtt_ms: float, serial_calls: int, handshake_rtts: int = 0) -> float:
    return (handshake_rtts + serial_calls) * rtt_ms


if __name__ == "__main__":
    print(rtt_budget(150, 4))          # 600 ms of pure network for 4 serial calls
    print(rtt_budget(150, 1, 3))       # fresh TCP+TLS 1.2 request: 600 ms
```

A minimal SSE endpoint and DNS inspection:

```text
GET /events HTTP/1.1
Accept: text/event-stream

HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-cache

data: {"score":"2-1"}

data: {"score":"3-1"}
```

```bash
dig +noall +answer example.com          # see TTL on the A record
dig +trace example.com                  # follow root -> TLD -> authoritative
curl -w "dns=%{time_namelookup} tcp=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer}\n" -o /dev/null -s https://example.com
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Connection per request | High latency, many sockets in TIME_WAIT | 3-4 RTTs of handshake plus slow start each time | Keep-alive, pooling, HTTP/2, edge TLS termination |
| HTTP/2 HOL on lossy links | All streams stall on one drop | TCP in-order delivery | HTTP/3/QUIC, fewer large connections |
| Nagle/delayed-ACK stall | Consistent ~40 ms added latency on small writes | Interaction of two batching algorithms | `TCP_NODELAY` |
| Stale DNS after failover | Traffic still hits dead IP for minutes | TTL caching, resolvers ignoring low TTL | Stable VIP behind a load balancer; low TTL before migrations |
| WebSocket redeploy storm | Millions of reconnects at once | Stateful long-lived connections | Jittered backoff, connection draining, backplane |
| GraphQL N+1 / expensive queries | DB overload from one query | Per-field resolvers; unbounded depth | Batching (dataloader), depth/cost limits, persisted queries |

**What breaks first in practice:** chatty serial calls across regions and lack of connection reuse. Latency budgets are consumed by round trips long before bandwidth saturates. When "the API is slow cross-region", count RTTs before touching code.

## 6. Interview Angles

**[Easy] When would you pick UDP over TCP?**
When freshness beats completeness: live video, voice, gaming, telemetry. TCP would retransmit and stall newer data behind a lost packet. Note that reliability can be rebuilt selectively on top of UDP (QUIC does exactly this).
**Cross-questions to expect:** Why do DNS queries use UDP? How does QUIC add reliability?
**Trap:** Saying UDP is "unreliable so never use it". Many modern protocols run on it.

**[Medium] WebSockets vs SSE vs long polling?**
SSE is one-way server push over plain HTTP with built-in reconnect, ideal for feeds and notifications. WebSocket is full duplex for chat, games and collaboration, but stateful, so it needs sticky routing and a pub/sub backplane. Long polling is the fallback when neither is available.
**Cross-questions to expect:** How do you scale 1M WebSocket connections? How do you deliver to a user connected on a different node?
**Trap:** Choosing WebSocket by default when only server-to-client is needed.

**[Medium] Why use gRPC instead of REST internally, and when not?**
Binary Protobuf is smaller and faster to parse, HTTP/2 gives multiplexing and streaming, and generated stubs enforce contracts. Avoid it for public browser-facing APIs where caching, debuggability and native browser support matter.
**Cross-questions to expect:** How does gRPC load balancing differ? (long-lived HTTP/2 connections need L7 or client-side balancing.)
**Trap:** Forgetting that one HTTP/2 connection pins all calls to one backend behind an L4 balancer.

**[Hard] Your API is slow cross-region. How do you cut latency without moving servers?**
Cut round trips: TLS 1.3 with 0-RTT resumption, keep-alive and pooling, batching or GraphQL-style aggregation, HTTP/3, and a CDN/PoP terminating TLS near users so the long hop rides a warm connection. Cache what is cacheable at the edge.
**Cross-questions to expect:** Risk of 0-RTT? (replay of non-idempotent requests.) Why is bandwidth not the issue? (slow start and RTT dominate small transfers.)
**Trap:** Optimizing server code or compression when the budget is round trips.

**[Hard] HTTP/2 multiplexes already. Why does HTTP/3 exist?**
HTTP/2 still runs on one TCP connection, so a lost packet blocks all streams. QUIC makes streams independent, merges transport and TLS handshakes (0/1 RTT), and supports connection migration across networks.
**Cross-questions to expect:** Downsides of QUIC? (UDP blocking, userspace CPU cost.)
**Trap:** Claiming HTTP/3 removes loss; it only isolates its effect.

## 7. Takeaways & Connections

- Latency on the request path is dominated by round trips times distance; count RTTs, pool connections, batch calls, and terminate TLS near users.
- TCP for correctness, UDP (or QUIC) for freshness; HTTP/3 fixes TCP-level HOL blocking.
- REST for public, gRPC for internal, GraphQL for client-shaped nested reads; SSE before WebSocket.
- DNS is a cache with TTLs: fine for routing, slow for failover.
- Next: [Databases](../03-database-foundations/01-databases.md), [Load balancers](../../02-building-blocks/01-networking/01-load-balancers.md), [CDN](../../02-building-blocks/01-networking/05-cdn.md), [API gateway](../../02-building-blocks/01-networking/03-api-gateway.md), [Scaling fundamentals](../../03-scaling/01-scaling-fundamentals.md), [Global distribution](../../03-scaling/04-global-distribution.md), [Numbers to know](../../08-reference/numbers-to-know.md).
- Security of the transport (TLS, OAuth): [Security](../04-security/01-security.md).
