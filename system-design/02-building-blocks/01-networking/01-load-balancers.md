---
module: "System Design / Building Blocks"
topic: "Load Balancers"
subtopic: "L4 vs L7, routing algorithms, health checks, session affinity, GSLB, LB high availability"
prerequisites: ["../../01-foundations/02-hardware-and-networking/02-networking.md"]
difficulty: "intermediate"
tags: ["load-balancer", "l4-l7", "consistent-hashing", "gslb", "high-availability", "networking"]
status: "unread"
---

# Load Balancers

```mermaid
flowchart LR
    U["Users"] -->|"DNS / Anycast"| G["GSLB"]
    G --> V["VIP (keepalived / VRRP)"]
    V --> LB1["LB Active (L7)"]
    V -.->|"failover ~1-2s"| LB2["LB Standby (L7)"]
    LB1 -->|"health-checked"| B1["Backend 1"]
    LB1 --> B2["Backend 2"]
    LB1 --> B3["Backend N"]
```

## 1. The Problem & Intuition

A single server has a hard ceiling on CPU, RAM and network bandwidth. When peak traffic exceeds that ceiling you add machines, but now clients need one address to call and something has to decide which machine gets each request. That something is the load balancer (LB). Three benefits follow from this one job:

- **Capacity:** no single backend is the bottleneck.
- **Availability:** a dead backend is routed around instead of causing an outage.
- **Operability:** you can take servers out of rotation one at a time for rolling deploys, and terminate TLS once at the edge so backends speak plain HTTP internally.

The naive plan, DNS round robin across backend IPs, fails quickly. DNS cannot see health, so clients keep resolving to dead servers until TTLs expire. It cannot weigh load, so one heavy request pins a server while others idle. It also cannot inspect URLs, so `/videos` and `/api` cannot go to different fleets. The LB is the component that adds health awareness, load awareness and content awareness, and it then raises the next question: if every request flows through it, what happens when the LB itself dies? Most of this lesson answers those two questions: how to choose a backend, and how to keep the chooser alive.

## 2. First-Principles Mechanics

### Layer 4 vs Layer 7

The layer determines what the LB can see when it routes.

An **L4 LB** routes on IP and TCP/UDP port only. It never parses the payload, so it behaves like a fast transparent TCP proxy. It cannot route by path, read cookies, or retry an HTTP request. It suits raw TCP throughput, database proxies (PgBouncer), UDP (DNS), and long-lived connections such as WebSockets.

An **L7 LB** parses HTTP, so it can route on URL path, Host header, query, cookies and body. It can terminate TLS, upgrade WebSockets, rewrite headers, and send 1% of `/checkout` traffic to v2 (canary). The cost is a terminated and re-originated connection, which is microseconds of extra latency per request. AWS ALB, Nginx, HAProxy and Envoy are L7.

| | L4 | L7 |
|---|---|---|
| Routing basis | IP + port | URL, headers, cookies, body |
| TLS termination | No (pass-through) | Yes |
| Content-based routing | No | Yes |
| Speed | Faster | Slightly slower |
| Typical use | TCP/UDP, DB proxies, WebSockets | HTTP microservices, APIs |

A common production stack is L4 in front and L7 behind: an NLB spreads connections across a fleet of Envoy or Nginx instances that do the smart routing. See [Reverse Proxy](02-reverse-proxy.md) for the L7 side.

### Routing algorithms

| Situation | Algorithm | Why |
|---|---|---|
| Homogeneous fleet, uniform short requests | Round robin | Simplest; uniform when requests cost the same |
| Mixed server capacities | Weighted round robin | Weight 3 gets 3x the traffic of weight 1 |
| Long-lived or variable-cost requests | Least connections | A server stuck on a 10 s upload stops receiving new work |
| Same, but with latency awareness | Least response time | Fewest connections and fastest responder |
| Affinity with an immutable fleet | IP hash: `hash(client_ip) % N` | Same client, same backend, no cookie |
| Elastic fleet or cache pool | Consistent hashing | Adding or removing a node moves only about 1/N of keys |

Round robin ignores request weight: a server grinding a 10 s upload gets the next request at the same moment as one that finished in 5 ms. Least connections fixes this at the price of tracking per-backend connection counts. IP hash looks tidy until N changes, because `% N` then remaps almost every client.

### Consistent hashing

Place both servers and keys on a ring from 0 to 2^32 - 1. A key is served by the first server clockwise from its hash. Adding server D between B and C migrates only the keys between B and D from C to D, and every other key stays put. To avoid hot spots when servers hash unevenly or differ in capacity, each physical server owns many virtual nodes, so a 2x-capacity server gets 2x virtual nodes and about 2x the keys. Cassandra's token ring, DynamoDB partitioning, Memcached client libraries and CDN edge selection all use this. The full treatment is in [Consistent Hashing](../03-data-partitioning/03-consistent-hashing.md).

### Health checks

The LB must know who is alive before routing.

- **Active checks:** the LB probes every backend on a schedule, either an L4 TCP connect or an L7 `GET /health` expecting 200. Typical thresholds are `interval=5s, timeout=3s, unhealthy_threshold=3, healthy_threshold=2`. Three consecutive failures mark a backend unhealthy, and two consecutive successes restore it.
- **Passive checks:** the LB watches real traffic and ejects a backend when its 5xx rate or latency exceeds a threshold. This costs no probe traffic and catches problems a shallow `/health` misses.

Use both. Active checks find dead servers with no traffic, and passive checks find sick servers under real load.

### Session affinity

Stateful apps that keep sessions in local memory break when the next request lands elsewhere. Cookie affinity (the LB sets `AWSALB` or `SERVERID`) pins a client to one backend, but it couples client state to a physical server and loses the session when that server dies. The preferred fix is to externalize session state in Redis so any backend can serve any request and the LB stays stateless. Sticky sessions are a band-aid for stateful servers.

### Global server load balancing (GSLB)

GSLB spreads traffic across data centers in different regions.

- **DNS-based:** latency-based or geolocation DNS (Route 53, Cloudflare, Akamai) returns the IP of the nearest or healthiest DC. Failover is bounded by the DNS TTL (usually 30 to 300 s), so it is not instant.
- **Anycast:** several DCs announce the same IP prefix via BGP and the network routes each client to the topologically nearest one. A failed DC withdraws its route, and BGP re-converges in tens of seconds with no TTL problem. Cloudflare, Google (8.8.8.8) and Fastly use it.

In both cases GSLB health-checks each DC continuously and stops returning (DNS) or announcing (BGP) an unhealthy one.

### LB high availability

- **Active-passive:** two LBs share a virtual IP (VIP). The active owns it, the passive watches heartbeats, and on failure the passive claims the VIP via VRRP/keepalived within about 1 to 2 s.
- **Active-active:** both LBs serve behind anycast or DNS round robin. This gives higher throughput, but connection tables and rate-limit counters need shared state (for example Redis) or the L7 LBs must be stateless.
- **Cloud managed LBs:** ALB, GCP Load Balancing and Azure LB are distributed across AZs by the provider. No VRRP is needed, and certificates and scaling are handled for you.

Per-user or per-key throttling at this tier is covered in [Rate Limiting](../02-performance/02-rate-limiting.md).

## 3. Worked Numerical / Trace Example

**Sizing a backend fleet.** Peak traffic is 50,000 RPS, and one backend sustains 2,000 RPS at saturation. Run at 70% utilization to leave headroom:

```text
usable per backend = 2000 * 0.70 = 1400 RPS
backends = ceil(50000 / 1400) = ceil(35.7) = 36
add N+1 spare for a failure/deploy: 37
```

**Why modulo hashing is a trap for a cache pool.** Say the 36 backends become 37 because autoscaling adds one. With `hash(key) % N`, a key stays only if `h mod 36 == h mod 37`. Over one period of 36 * 37 values that holds for exactly 36 of 1,332 values, which is 1/37. So 36/37 = 97.3% of keys remap, and your cache hit rate collapses to about 3% while the pool refills. With consistent hashing the new node takes only its arc of the ring, which is about 1/37 = 2.7% of the keys. The other 97.3% still hit their warm node.

**Health-check trace** (interval 5 s, unhealthy threshold 3):

```text
t=0s   probe OK
t=5s   probe fails (1/3)   -> still in rotation
t=10s  probe fails (2/3)   -> still in rotation
t=15s  probe fails (3/3)   -> marked unhealthy, removed
Worst-case detection window ~ 3 * 5s = 15s (+ up to 3s probe timeout)
```

During those up-to-15 s some requests hit the dead node, so L7 LBs also retry idempotent requests on another backend (see [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md)).

## 4. Minimal Code / Config / Execution Pattern

**Nginx (L7, least connections, passive and TLS):**

```nginx
upstream api_backend {
    least_conn;
    server 10.0.1.11:8080 weight=3 max_fails=3 fail_timeout=15s;
    server 10.0.1.12:8080 weight=1 max_fails=3 fail_timeout=15s;
    server 10.0.1.13:8080 backup;
    keepalive 64;
}

server {
    listen 443 ssl http2;
    server_name api.example.com;
    ssl_certificate     /etc/ssl/api.crt;
    ssl_certificate_key /etc/ssl/api.key;

    location /videos/ { proxy_pass http://video_backend; }
    location /        {
        proxy_pass http://api_backend;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_next_upstream error timeout http_502 http_503;
    }
}
```

**HAProxy (active health checks and HA pair with keepalived):**

```text
frontend https_in
    bind *:443 ssl crt /etc/ssl/api.pem
    default_backend api

backend api
    balance leastconn
    option httpchk GET /health
    http-check expect status 200
    default-server inter 5s fall 3 rise 2 maxconn 500
    server a 10.0.1.11:8080 check
    server b 10.0.1.12:8080 check
```

```text
vrrp_instance VI_1 {
    state MASTER            # BACKUP on the standby
    interface eth0
    virtual_router_id 51
    priority 100            # 90 on the standby
    virtual_ipaddress { 10.0.0.1 }
}
```

**Envoy cluster (outlier detection is the passive check):**

```yaml
clusters:
- name: api
  type: STRICT_DNS
  lb_policy: LEAST_REQUEST
  health_checks:
  - timeout: 3s
    interval: 5s
    unhealthy_threshold: 3
    healthy_threshold: 2
    http_health_check: { path: /health }
  outlier_detection:
    consecutive_5xx: 5
    base_ejection_time: 30s
```

**Consistent hash ring with virtual nodes (Python):**

```python
import bisect
import hashlib


class ConsistentHashRing:
    def __init__(self, nodes, vnodes_per_node=150):
        self.ring = {}
        for node in nodes:
            for i in range(vnodes_per_node):
                self.ring[self._hash(f"{node}:{i}")] = node
        self.sorted_keys = sorted(self.ring)

    @staticmethod
    def _hash(key):
        return int(hashlib.md5(key.encode()).hexdigest(), 16)

    def get_node(self, key):
        h = self._hash(key)
        idx = bisect.bisect_left(self.sorted_keys, h)
        if idx == len(self.sorted_keys):
            idx = 0  # wrap around the ring
        return self.ring[self.sorted_keys[idx]]
```

The binary search makes lookup O(log V) instead of a linear scan over virtual nodes.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| LB is a SPOF | Total outage when one LB box dies | Single instance | VRRP active-passive, or managed multi-AZ LB, or anycast fleet |
| Slow but "healthy" backend | p99 spikes, no errors | Health check only sees 200/dead | Request timeouts plus retry, least-connections, passive outlier ejection |
| Cache miss storm on scale event | Hit rate collapses, DB spikes | `hash % N` remaps about all keys | Consistent hashing with virtual nodes |
| Sticky-session loss | Users logged out after a deploy or crash | Session in local memory, cookie affinity | Externalize sessions to Redis |
| Hot backend with IP hash | One server pegged | Many clients behind one NAT IP | Cookie or least-connections instead |
| Slow GSLB failover | Region down for minutes | DNS TTL caching at resolvers | Lower TTL, or anycast for fast failover |
| Flapping health | Backend oscillates in/out | Thresholds too tight, `/health` too shallow or too deep | Raise thresholds, separate liveness from readiness |
| Retry storm | Healthy nodes overload after one dies | Unbounded retries | Retry budget with backoff, circuit breaker |

**What breaks first in practice:** not the algorithm, but the health check. A `/health` that always returns 200 keeps a hung server in rotation, and one that probes the database turns a DB blip into a fleet-wide eviction. The next failure is the retry amplification when a node drops, so pair the LB with a [circuit breaker](../02-performance/03-circuit-breaker.md).

## 6. Interview Angles

**[Easy] What is the difference between L4 and L7 load balancers, and when would you use each?**
L4 routes on IP and port with no payload inspection, so it is the fastest option and suits raw TCP, DB proxies and long-lived connections. L7 routes on URL, headers and cookies, which enables path-based routing, TLS termination and canary releases. Use L7 for web traffic and L4 for non-HTTP traffic or when you want minimal overhead.

**Cross-questions to expect:** Can an L4 LB do sticky sessions? (Only by source-IP hash.) Where does TLS terminate in each? How do you combine them?

**Trap:** Saying L7 is "much slower." The difference is microseconds. The real tradeoff is CPU and connection state.

**[Medium] Why is consistent hashing better than modulo hashing for a cache pool?**
With `hash % N`, changing N from 36 to 37 remaps about 97% of keys, so cache hit rate falls to near zero until it refills and the database takes the load. Consistent hashing moves only about 1/N of keys, to the new node. Virtual nodes smooth the distribution and let you weight by capacity.

**Cross-questions to expect:** How many virtual nodes? What if one key is extremely hot? What happens to the replica set? (See [Consistent Hashing](../03-data-partitioning/03-consistent-hashing.md).)

**Trap:** Claiming consistent hashing balances load by itself. Without virtual nodes it can be badly skewed, and a hot key stays hot.

**[Hard] How do you build a load balancer tier with no single point of failure, including across regions?**
Within a region, run an active-passive pair on a VIP (keepalived/VRRP, 1 to 2 s failover) or use a managed multi-AZ LB. For more throughput, run an active-active L4 tier of anycast or DNS entries over a fleet of stateless L7 proxies. Across regions, use GSLB: DNS-based for fine steering and anycast for fast failover, with per-DC health checks that withdraw an unhealthy region. Keep the proxies stateless so any one can serve any request, and externalize session and rate-limit state.

**Cross-questions to expect:** What is the failover time of each layer? How do you prevent a split-brain VIP? What does a regional failover do to capacity in the surviving regions?

**Trap:** Designing a redundant LB tier but a single GSLB or DNS provider, which just moves the SPOF.

**[Medium] A backend responds slowly but never errors. What does the LB do?**
By default nothing, because a 200 keeps it in rotation. Add request timeouts and retry on another backend, use least-connections so a slow node naturally accumulates connections and receives less, and add passive checks that eject or down-weight a node whose latency or error rate crosses a threshold.

**Cross-questions to expect:** How do you avoid retrying non-idempotent POSTs? What is the retry budget?

**Trap:** Proposing more frequent active health checks, which do not detect slowness.

## 7. Takeaways & Connections

- An LB adds health, load and content awareness to what DNS cannot see, and it then needs its own HA.
- Choose L7 for HTTP and L4 for raw TCP and persistent connections. Stack them when scale demands.
- Least connections for variable work, consistent hashing for elastic or cache fleets, and avoid plain modulo hashing.
- Combine active and passive health checks, and keep sessions in Redis instead of the LB.
- GSLB: DNS for steering and anycast for fast failover.

Related: [Reverse Proxy](02-reverse-proxy.md), [API Gateway](03-api-gateway.md), [Service Discovery](04-service-discovery.md), [CDN](05-cdn.md), [WebSockets & SSE](06-websockets-sse.md), [Rate Limiting](../02-performance/02-rate-limiting.md), [Circuit Breaker](../02-performance/03-circuit-breaker.md), [Consistent Hashing](../03-data-partitioning/03-consistent-hashing.md), [Numbers to Know](../../08-reference/numbers-to-know.md).

Applied in: [Stock Exchange](../../05-hld-problems/03-hard/stock-exchange.md) (least-outstanding-requests to shed slow replicas), [Chat System](../../05-hld-problems/03-hard/chat-system.md) (L4 for sticky WebSockets, L7 for HTTP), [Ride Sharing](../../05-hld-problems/03-hard/ride-sharing.md) (GSLB to the nearest region), [URL Shortener](../../05-hld-problems/01-easy/url-shortener.md) (active-active LB HA).
