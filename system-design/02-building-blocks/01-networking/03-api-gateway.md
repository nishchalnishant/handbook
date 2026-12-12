---
module: "System Design / Building Blocks"
topic: "API Gateways"
subtopic: "Routing, auth, rate limiting, TLS termination, transformation, API composition, BFF, gateway vs service mesh"
prerequisites: ["02-reverse-proxy.md"]
difficulty: "intermediate"
tags: ["api-gateway", "bff", "api-composition", "service-mesh", "authentication", "networking"]
status: "unread"
---

# API Gateways

```mermaid
flowchart LR
    M["Mobile App"] --> GW["API Gateway (north-south)"]
    W["Web Client"] --> GW
    P["3rd Party API"] --> GW
    GW -->|"/users"| U["User Service"]
    GW -->|"/orders"| O["Order Service"]
    GW -->|"/payments"| PAY["Payment Service"]
    U <-->|"mTLS (east-west)"| O
```

## 1. The Problem & Intuition

A reverse proxy ([Reverse Proxy](02-reverse-proxy.md)) forwards traffic and offloads TLS, but it knows nothing about who the caller is or what they may do. A monolith has one URL and routes internally. Decompose it into 50 services and the client either has to know 50 addresses or something has to stand in front. Without that front door, each service reimplements JWT validation, rate limiting and TLS. The internal topology leaks to the internet, and a mobile app makes 6 round trips to render one screen. An API gateway is the single entry point for external clients: it handles shared concerns once and centrally, and the services behind it stay small and focused.

The gateway is a specialized L7 reverse proxy (see [Reverse Proxy](02-reverse-proxy.md)) with application awareness. The tension is that everything you centralize in it also becomes a bottleneck and a coupling point, so most of the design is deciding what belongs there.

## 2. First-Principles Mechanics

### Core functions

1. **Routing:** map path, Host or header to an upstream (`/users/123` to User Service, `/orders/456` to Order Service). The table is static config or pulled from a registry (see [Service Discovery](04-service-discovery.md)). Path rewriting (`/api/v1/users` to `/users`) is common.
2. **AuthN/AuthZ:** validate the JWT signature with the auth server's public key, check expiry, issuer and audience, then inject trusted claims (`X-User-Id`, `X-User-Role`) and reject bad tokens with 401 before they reach a service. Backends trust those headers because only the gateway can reach them, which should be enforced with network policy or mTLS. See [OAuth and JWT](../../01-foundations/04-security/02-oauth-jwt.md).
3. **Rate limiting:** per IP (DDoS), per API key (SLA tiers) or per user per endpoint (expensive queries). On breach return `429` with `Retry-After`. Algorithms and distributed counters are in [Rate Limiting](../02-performance/02-rate-limiting.md); the gateway is where the policy is enforced.
4. **TLS termination:** one place for certificates; backends need no TLS config (or the mesh re-encrypts with mTLS).
5. **Request/response transformation:** inject auth headers, strip internal headers, add CORS, rewrite paths, rename or filter response fields.
6. **Observability:** stamp a request ID and log path, method, status, latency, upstream and identity, giving a security audit trail and one place to measure end-to-end latency.

### Contract enforcement at the edge

Because the gateway sees every request, it is the natural place to enforce parts of the API contract. Version prefixes (`/v1/`, `/v2/`) route to different upstream pools without parsing headers, and per-version traffic counters give the data behind any deprecation decision; the gateway can also attach `Deprecation` and `Sunset` headers to old versions. API keys map to SLA tiers, and rate-limit responses should carry `Retry-After` (plus `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`) so throttled clients back off instead of retrying instantly. Keep the gateway out of business semantics: it can pass an `Idempotency-Key` through and log it, but deduplication belongs in the service that owns the write, in the same transaction (see [API Design Contracts](../05-composition/02-api-design-contracts.md)). Inbound webhooks from third parties can terminate here for TLS and IP allowlisting, but signature verification and event-id deduplication stay with the receiving service.

### API composition

When one screen needs data from three services, the client can make three calls, or the gateway can fan out and merge. Composition cuts mobile round trips (battery and latency) and keeps services single-concern. The pitfalls are real: the response is as slow as the slowest upstream, partial failure forces a policy choice (fail all, or return partial data with explicit nulls), and complex logic turns the gateway into a bottleneck. Mitigate with per-upstream timeouts, partial responses and circuit breaking ([Circuit Breaker](../02-performance/03-circuit-breaker.md)).

### BFF: Backend for Frontend

Mobile wants minimal pre-aggregated payloads, web wants rich fields, partners want a stable versioned schema. A single gateway ends up returning too much to mobile or too little to web. A BFF gives each client type its own gateway with its own team, composition logic and routes, while internal services stay generic. Use it when needs genuinely differ or clients have separate owners. Avoid it when clients need essentially the same data, since a single gateway with query parameters avoids duplicating routing, auth and rate-limit logic.

### Gateway vs load balancer vs service mesh

| | API Gateway | Load Balancer | Service Mesh |
|---|---|---|---|
| Traffic | External to internal (north-south) | External to internal | Internal to internal (east-west) |
| Layer | L7 | L4 or L7 | L7 sidecar |
| Concerns | Auth, rate limit, routing, composition | Distribute load | mTLS, retries, circuit break, tracing |
| Where it runs | Dedicated gateway fleet | Before any backend | Sidecar per pod |
| Example | Kong, AWS API GW, Nginx | AWS NLB, HAProxy | Istio + Envoy |

Typical Kubernetes path: Internet, then NLB (TCP spread across gateway pods), then gateway/ingress (authN, limits, routing), then mesh sidecars (mTLS, retries, tracing), then the service. They are complementary. At fewer than about 10 services a gateway alone often suffices.

### Resilience and rollout at the gateway

Because every request crosses the gateway, it is also where traffic shaping for releases lives: weighted routing sends 1% of `/orders` to a canary pool, and header-based routing sends internal testers to a new version. Pair that with per-route timeouts (a gateway timeout must be shorter than the client's, or the client gives up while the gateway keeps working), a bounded retry budget for idempotent calls only, and a concurrency cap per upstream so one slow service cannot consume every gateway worker. When the gateway is overloaded it should shed low-priority routes first and return `503` with `Retry-After` rather than queue indefinitely (see [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md)). JWT revocation is the awkward case: local signature checks cannot see a revoked token, so keep access tokens short (5 to 15 minutes) and consult a small revocation set only for sensitive routes.

### Discovery integration

Static routing (paths mapped to fixed upstream URLs) is simple but needs a deploy to change. Dynamic routing queries Consul or Kubernetes DNS, for example `http://order-service.default.svc.cluster.local:8080`, so instances can come and go without a config push.

## 3. Worked Numerical / Trace Example

**Composition latency.** A dashboard needs User (40 ms), Orders (80 ms) and Recommendations (120 ms).

```text
Client-side, sequential, mobile RTT 100 ms:  3 * 100 + (40+80+120) = 540 ms
Client-side, parallel:                       100 + 120 (slowest)    = 220 ms + 3 TLS/conn overheads
Gateway composition (parallel fan-out):
   1 client RTT 100 ms + max(40, 80, 120) + ~5 ms merge = ~225 ms, one request
With a 150 ms per-upstream timeout and Recommendations at 400 ms:
   returns at ~100 + 150 = 250 ms with recommendations: null (partial)
```

**Gateway capacity.** At 100,000 RPS and a gateway node handling 10,000 RPS with auth and limiting, you need 10 nodes at 100% load, so plan 15 (about 67% utilization). JWT validation is local crypto (no network hop), so it scales linearly. The rate-limit counter check against Redis is the one shared hot path: 100,000 counter ops per second is well inside one Redis node (see [Numbers to Know](../../08-reference/numbers-to-know.md)).

**JWT trace:**

```text
Request: Authorization: Bearer <JWT>
1. verify signature (cached JWKS public key)   -> invalid: 401
2. check exp / iss / aud                       -> bad: 401
3. rate-limit check (Redis)                    -> over: 429 + Retry-After
4. inject X-User-Id: 12345, X-User-Role: buyer; strip inbound X-User-* from client
5. route by path to upstream; propagate X-Request-Id
```

Step 4's "strip inbound" matters: otherwise a client could forge `X-User-Id`.

## 4. Minimal Code / Config / Execution Pattern

**Declarative gateway routes (Kong-style):**

```yaml
_format_version: "3.0"
services:
- name: orders
  url: http://order-service.default.svc.cluster.local:8080
  routes:
  - name: orders-route
    paths: ["/orders"]
    strip_path: false
  plugins:
  - name: jwt
  - name: rate-limiting
    config: { minute: 1000, policy: redis, redis_host: redis }
  - name: correlation-id
    config: { header_name: X-Request-Id }
- name: users
  url: http://user-service.default.svc.cluster.local:8080
  routes:
  - name: users-route
    paths: ["/users"]
```

**Kubernetes Ingress (NGINX) with path routing:**

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: api
  annotations:
    nginx.ingress.kubernetes.io/limit-rps: "50"
spec:
  rules:
  - host: api.example.com
    http:
      paths:
      - path: /orders
        pathType: Prefix
        backend: { service: { name: order-service, port: { number: 8080 } } }
      - path: /users
        pathType: Prefix
        backend: { service: { name: user-service, port: { number: 8080 } } }
```

**Composition with per-upstream timeout and partial results (asyncio):**

```python
import asyncio


async def fetch(name, coro_fn, timeout):
    try:
        return name, await asyncio.wait_for(coro_fn(), timeout)
    except Exception:
        return name, None  # explicit null for failed upstream


async def dashboard(user_id, get_user, get_orders, get_recs):
    results = await asyncio.gather(
        fetch("user", lambda: get_user(user_id), 0.15),
        fetch("orders", lambda: get_orders(user_id), 0.15),
        fetch("recommendations", lambda: get_recs(user_id), 0.15),
    )
    return dict(results)
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Gateway SPOF | Everything down at once | Single instance or shared bad config | Stateless fleet behind an L4 LB, staged config rollout |
| Header forgery | Privilege escalation | Client-sent `X-User-Id` trusted | Strip inbound identity headers, enforce mTLS or network policy |
| Slowest-upstream latency | Dashboard p99 tracks worst service | Composition with no timeouts | Per-upstream timeouts, partial results, circuit breakers |
| Gateway as a monolith | Business logic accumulates, slow deploys | Too much composition in one place | Push logic to services or BFFs, keep gateway thin |
| Redis limiter outage | Either all blocked or all allowed | Shared counter dependency | Fail-open or local fallback with a deliberate choice |
| Added hop latency | +1 to 5 ms per request | Extra proxy layer | Keep-alive, co-locate, skip for internal calls |

**What breaks first in practice:** the gateway turns into the organization's bottleneck, since every team needs a change there, and its config push is a global blast radius. Keep it thin and push dependency-specific logic outward.

## 6. Interview Angles

**[Easy] What does an API gateway do that a plain load balancer does not?**
It adds application-level concerns: authentication, per-client rate limiting, request/response transformation, path routing and composition, centralized in one entry point. A load balancer only distributes traffic.

**Cross-questions to expect:** Can one product do both? (Nginx, Envoy.) Where does TLS terminate?

**Trap:** Treating the gateway as the place for business logic.

**[Medium] What is the difference between an API gateway and a service mesh, and do you need both?**
The gateway handles north-south traffic (clients to services): auth, limits, routing. The mesh handles east-west traffic (service to service): mTLS, retries, circuit breaking, tracing. They are complementary and a mature microservice platform uses both. At small scale the gateway alone is enough.

**Cross-questions to expect:** How do services know only the gateway can call them? How does the mesh get discovery data?

**Trap:** Saying the mesh replaces the gateway. It does not authenticate external clients or enforce SLA tiers.

**[Hard] The gateway composes three upstreams for a dashboard and one is slow. Design the failure behavior.**
Fan out in parallel with a per-upstream timeout below the overall SLA. Return partial data with explicit nulls for failed or timed-out upstreams, and mark which fields are degraded. Add circuit breakers so a failing upstream is skipped fast, and cache last-known-good values where staleness is acceptable. Do not let the composed latency equal the sum of upstreams.

**Cross-questions to expect:** What if the failed upstream is the critical one (payments)? How do you size timeouts from p99s? How do retries interact with the SLA?

**Trap:** Retrying inside the gateway without a budget, which multiplies load during an incident.

**[Medium] When do you use BFF and when do you avoid it?**
Use it when mobile, web and partner clients need genuinely different shapes or are owned by different teams. Avoid it when they need the same data, because one gateway with query parameters avoids tripling routing, auth and limiting code.

**Cross-questions to expect:** Who owns each BFF? How do you share auth logic? GraphQL as an alternative?

**Trap:** Creating a BFF per screen.

## 7. Takeaways & Connections

- The gateway is the north-south boundary and the mesh is east-west. They coexist.
- Centralize auth, limits, TLS and observability, but keep business logic out.
- Compose with parallel fan-out, per-upstream timeouts and explicit partial results.
- Strip then re-inject identity headers, and restrict who can reach services.

Related: [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [API Design Contracts](../05-composition/02-api-design-contracts.md), [Reverse Proxy](02-reverse-proxy.md), [Load Balancers](01-load-balancers.md), [Service Discovery](04-service-discovery.md), [Rate Limiting](../02-performance/02-rate-limiting.md), [Circuit Breaker](../02-performance/03-circuit-breaker.md), [API Design Template](../../07-interview-templates/01-frameworks/03-api-design-template.md).

Applied in: [E-Commerce Platform](../../05-hld-problems/02-medium/e-commerce-platform.md), [Payment System](../../05-hld-problems/03-hard/payment-system.md), [Notification Service](../../05-hld-problems/02-medium/notification-service.md).
