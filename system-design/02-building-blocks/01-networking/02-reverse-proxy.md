---
module: "System Design / Building Blocks"
topic: "Reverse Proxies"
subtopic: "Forward vs reverse proxy, TLS termination/bridging/passthrough, caching, compression, connection pooling, edge stack"
prerequisites: ["01-load-balancers.md"]
difficulty: "beginner"
tags: ["reverse-proxy", "nginx", "tls-termination", "caching", "networking"]
status: "unread"
---

# Reverse Proxies

```mermaid
flowchart LR
    C["Client"] --> CDN["CDN"]
    CDN --> L4["L4 LB (NLB)"]
    L4 --> RP["Reverse Proxy (L7: Nginx / Envoy)"]
    RP -->|"keep-alive pool"| S1["App Server 1"]
    RP --> S2["App Server 2"]
```

## 1. The Problem & Intuition

A [load balancer](01-load-balancers.md) decides which backend gets a request, but it says nothing about what should happen to the request on the way. If you put an application server directly on the public internet, every client holds a connection to it. Slow clients on bad mobile networks pin worker threads, an attacker learns its real IP, every instance has to carry its own TLS certificate and CPU cost, and the same `logo.png` is read from disk ten thousand times. A reverse proxy is a front desk that sits between clients and servers. Clients talk only to the proxy, and the proxy talks to backends over a private network. It can absorb slow clients, hide topology, decrypt TLS once, cache and compress, and reuse a small pool of warm connections to backends.

The thing to keep straight is who is hidden. A **forward proxy** sits in front of clients and hides the user from the internet (a VPN, a corporate egress filter or Squid: the destination sees the proxy's IP, and uses include anonymity, content filtering, caching and bypassing geo-restrictions; the client knows it is using one). A **reverse proxy** sits in front of servers and hides the servers from the internet (the client thinks it is talking to `google.com`, but a proxy such as NGINX, HAProxy, Envoy or Traefik fetches from a hidden internal server, and the client never knows it exists).

Everything below follows from one fact: because the reverse proxy sees every request, it is the cheapest place to do cross-cutting work. That also makes it a critical-path component that has to be redundant.

## 2. First-Principles Mechanics

### What the proxy does

- **TLS termination:** public-key handshakes and bulk encryption cost CPU. The proxy decrypts once and forwards plain HTTP over the private network, freeing backend CPU for business logic and centralizing certificate renewal.
- **Static caching:** the proxy stores a copy of a response so the next 9,999 requests for the same file never reach the backend.
- **Compression:** gzip or brotli at the proxy shrinks HTML/JSON for slow mobile links.
- **Connection pooling and keep-alive:** thousands of short client connections are multiplexed onto a small pool of long-lived backend connections, which avoids connection-setup storms against the backend. This alone justifies a proxy even with one backend.
- **Request buffering:** the proxy absorbs a slow client's upload or download so the backend thread is released quickly.
- **Request collapsing:** on a cache miss for a hot object, `proxy_cache_lock on` lets one request fetch from the backend while concurrent identical requests wait, so a cold or expired object costs one backend hit instead of thousands. `proxy_cache_use_stale updating` serves the old copy during the refresh, and `proxy_cache_background_update on` refreshes it asynchronously.
- **Health checks and outlier ejection:** the proxy probes backends and ejects ones that return 5xx or time out, which is where reverse proxy and load balancer responsibilities merge.

### The edge stack: who does what

| Layer | Job | Example |
|---|---|---|
| CDN | Cache static assets near users, absorb DDoS at the edge | CloudFront, Cloudflare |
| L4 load balancer | Distribute TCP/UDP connections; no HTTP awareness; fastest | AWS NLB, IPVS |
| L7 reverse proxy / LB | Route by URL, header or cookie; terminate TLS; retry; per-route limits | Nginx, Envoy, ALB |
| API gateway | L7 proxy plus auth, quotas, transformation, per-API routing | Kong, AWS API Gateway |

The three boxes differ in how much they do beyond forwarding:

| Capability | Reverse proxy | Load balancer | API gateway |
|---|---|---|---|
| Primary job | Forward and protect | Distribute traffic | Manage APIs |
| TLS termination | Yes | Yes | Yes |
| Caching | Yes | No | Yes |
| Rate limiting and auth | Basic | No | Yes |
| Request transformation, API versioning | Basic / no | No | Yes |
| Monitoring | Basic | Health checks | Full analytics |

NGINX can play all three, with the gateway role limited to basic features unless you add modules, while a gateway adds business logic (auth, quotas, analytics) on top. A reverse proxy is the L7 box. Load balancer and reverse proxy overlap because one process (Nginx, Envoy) plays both roles. The distinction is the job, not the binary: a reverse proxy hides and protects servers, a load balancer spreads traffic across several.

### L4 vs L7 tradeoff

L4 forwards packets by IP:port, so it cannot do path routing or HTTP retries, but it is cheap, low-latency and handles millions of connections. L7 parses HTTP, enabling path/host routing, cookie stickiness, header rewriting, caching, WAF and per-route limits, at the cost of terminating and re-originating the connection. The common pattern is L4 in front and L7 behind.

### TLS modes

| Mode | What happens | When |
|---|---|---|
| Termination | Decrypt at proxy, plaintext to backend | Trusted internal network; simplest, offloads CPU |
| Re-encryption (bridging) | Decrypt at proxy, re-encrypt to backend | PCI, zero-trust; internal hop must be encrypted |
| Passthrough | Proxy forwards encrypted bytes (L4) | Proxy must not see plaintext; loses L7 features |

## 3. Worked Numerical / Trace Example

**Connection pooling math.** An edge proxy receives 20,000 RPS from clients over short-lived connections, with an average backend response time of 50 ms. Without pooling, each request opens a backend TCP connection, which costs a handshake (about 1 RTT, 0.5 ms inside a VPC) plus a new TLS handshake if re-encrypted. By Little's law the number of in-flight requests is 20,000 * 0.050 = 1,000. With keep-alive, the proxy needs about 1,000 busy backend connections, so a pool of about 1,200 with headroom handles it. Without pooling the backend has to accept and tear down 20,000 connections per second, and under TIME_WAIT accumulation that exhausts ephemeral ports.

**Cache effect.** Suppose 10,000 users fetch `/static/logo.png` (40 KB) in a minute. At a 99.99% hit rate the origin serves 1 request and the proxy serves 9,999. Origin egress drops from 10,000 * 40 KB = 400 MB to 40 KB.

**Request trace** (TLS termination, cache miss):

```text
Client --TLS handshake--> Proxy (cert, SNI api.example.com)
Client --GET /logo.png--> Proxy: cache MISS
Proxy  --GET /logo.png (keep-alive conn #17)--> App
App    --200, Cache-Control: max-age=3600--> Proxy (stores, gzips)
Proxy  --200 (gzip)--> Client
Next client: Proxy cache HIT, App never sees it
```

## 4. Minimal Code / Config / Execution Pattern

```nginx
proxy_cache_path /var/cache/nginx levels=1:2 keys_zone=static:50m max_size=2g inactive=60m;

upstream app {
    server 10.0.1.11:8080;
    server 10.0.1.12:8080;
    keepalive 128;                       # pooled backend connections
}

server {
    listen 443 ssl http2;
    server_name www.example.com;
    ssl_certificate     /etc/ssl/www.crt;
    ssl_certificate_key /etc/ssl/www.key;

    gzip on;
    gzip_types text/css application/javascript application/json;

    location /static/ {
        proxy_cache static;
        proxy_cache_valid 200 1h;
        proxy_cache_use_stale error timeout updating;
        proxy_cache_lock on;                 # collapse concurrent misses into one backend fetch
        proxy_cache_background_update on;
        proxy_pass http://app;
    }

    location / {
        proxy_pass http://app;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 2s;
        proxy_read_timeout 30s;
    }
}
```

For TLS passthrough (L4) use the `stream` module and `ssl_preread on`. For re-encryption, `proxy_pass https://app;` with `proxy_ssl_verify on;`.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Proxy is a SPOF | Whole site down | Single proxy on the critical path | Fleet behind L4 LB or anycast VIP, auto-replace |
| Backend sees proxy IP | Wrong rate limits and logs | Client IP lost | `X-Forwarded-For` or PROXY protocol, trust only from the proxy |
| Caching personalized data | One user sees another's page | Missing `Vary` or `Cache-Control: private` | Cache only public responses; key on the right headers |
| Port exhaustion | `connect()` errors under load | No keep-alive, TIME_WAIT pileup | `keepalive` pool, HTTP/1.1 upstream |
| Plaintext internal hop | Compliance or breach finding | TLS termination on an untrusted network | Re-encrypt or mTLS |
| Slow-client attacks | Worker exhaustion | Slowloris on unbuffered path | Request buffering, header/body timeouts |

**What breaks first in practice:** the proxy's own capacity (worker connections and file descriptors) and its health checking. Adding a proxy tier without making it a stateless, horizontally scaled fleet simply moves the single point of failure.

## 6. Interview Angles

**[Easy] What is the difference between a forward proxy and a reverse proxy?**
A forward proxy sits in front of clients and hides the client from the server (VPN, egress filter). A reverse proxy sits in front of servers and hides the servers from clients, providing TLS termination, caching, compression and protection.

**Cross-questions to expect:** Which is a CDN edge? (A reverse proxy.) Where does the client IP go? (`X-Forwarded-For`.)

**Trap:** Saying a reverse proxy and a load balancer are identical. They overlap in tooling, not in purpose.

**[Medium] Where do you terminate TLS, and why?**
At the L7 edge, for CPU offload and so the proxy can inspect and route. If the internal network is not trusted (PCI, zero-trust), re-encrypt to the backend or use mTLS. Passthrough only when the proxy must never see plaintext, and you then lose L7 features.

**Cross-questions to expect:** What does SNI do? How do you rotate certificates? What is the cost of re-encryption?

**Trap:** Assuming "internal network means safe."

**[Hard] Your reverse proxy is on every request path. How do you remove it as a single point of failure?**
Run a horizontally scaled fleet of stateless proxies behind an L4 LB or anycast VIP, with health checks and auto-replacement. Externalize shared state (sessions, rate-limit counters) so any proxy can serve any request. Pool connections to backends and set timeouts and outlier ejection so a sick backend does not cascade.

**Cross-questions to expect:** How does the L4 tier itself stay redundant? What about config rollout, and canarying a bad proxy config?

**Trap:** Forgetting that a bad proxy config push is itself a global outage vector.

## 7. Takeaways & Connections

- A reverse proxy hides and protects servers and centralizes TLS, caching, compression and connection pooling.
- It is the L7 role in the edge stack: CDN, then L4 LB, then L7 proxy or gateway, then services.
- Pick the TLS mode from your trust model: terminate, bridge or pass through.
- Reverse proxy, load balancer and API gateway are one binary doing different jobs: hide and protect, distribute, and manage APIs respectively.
- It is on the critical path, so run it as a stateless fleet.

Related: [Load Balancers](01-load-balancers.md), [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [API Gateway](03-api-gateway.md), [CDN](05-cdn.md), [Caching Layer](../02-performance/01-caching-layer.md), [Security foundations](../../01-foundations/04-security/01-security.md).

Applied in: [CDN design](../../05-hld-problems/03-hard/cdn-design.md), [YouTube](../../05-hld-problems/02-medium/youtube.md), [URL Shortener](../../05-hld-problems/01-easy/url-shortener.md).
