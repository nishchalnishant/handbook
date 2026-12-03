---
module: "DevOps"
topic: "Kong API Gateway"
subtopic: "Module overview"
prerequisites: ["../18_Helm/README.md"]
difficulty: "advanced"
tags: [kong, api-gateway, plugins, rate-limiting, authentication, kubernetes, ingress, konnect]
status: "unread"
---

# Kong API Gateway

Kong sits at the edge between clients and backend microservices as a high-throughput OpenResty/Nginx reverse proxy executing declarative **Services**, **Routes**, **Upstreams**, and priority-ordered **Plugins** (`JWT auth`, `rate limiting`, `mTLS`, `Prometheus metrics`, `header transforms`). Centralizing cross-cutting policies cleanly at the gateway keeps dozens of domain services thin, consistent, and secure.

```mermaid
flowchart LR
    EXT["External Client"] -->|"HTTPS / TLS"| PROXY["Kong Proxy Data Plane"]
    PROXY -->|"Priority 1005: JWT Auth"| AUTH["Validate Signature & Consumer"]
    AUTH -->|"Priority 910: Redis Rate Limit"| RL["Enforce Quota (1000 req/min)"]
    RL -->|"Priority 500: Prometheus"| PROM["Record Metrics & Trace"]
    PROM -->|"Route -> Service -> Upstream"| SVC["Payment Microservice Pod"]
    SVC -->|"Response"| PROXY
    PROXY -->|"Response Transform Headers"| EXT
```

## 1. The Problem & Intuition

Without an API gateway, fifty backend services inevitably drift: five forget strict JWT audience validation, three expose different error JSON payloads, rate limiting requires hacking custom Redis middleware into four languages (`Go`, `Python`, `Java`, `Node`), and internal health ports get leaked externally. Pushing security, routing, rate limits, and observability into Kong moves cross-cutting enforcement cleanly out of business apps — while Kubernetes (**Kong Ingress Controller / Gateway API**) lets platform engineers manage Kong plugins declaratively through GitOps.

## 2. First-Principles Mechanics

- **Control Plane vs. Data Plane Topologies:**
  - **Traditional DB mode (Postgres):** Flexible UI/Admin API writes config dynamically, creating database SPOF/latency dependencies on the data plane unless cached cleanly in memory.
  - **DB-less Declarative YAML (`_format_version: "3.0"`):** Entire config loaded in RAM (`0` DB dependency!) — ideal for GitOps Kubernetes clusters where Kong Ingress Controller (**KIC**) watches CRDs (`Ingress` / `HTTPRoute` + `KongPlugin`).
  - **Hybrid CP / DP & Konnect:** Control Plane pushes config snapshots over mTLS to horizontally scaled stateless **Data Plane** proxy pods — DP nodes keep serving traffic cleanly even if CP restarts!
- **Routing Hierarchy (`Service` $\to$ `Route` $\to$ `Upstream/Target`):** **Services** map to upstream endpoints or Kubernetes Services; **Routes** match client traffic via host, path prefix/regex, headers, and HTTP methods (`priority` tie-breaks overlapping regex matches); **Upstreams** manage active/passive health checks, ring-balancer consistent hashing, and circuit-breaking targets.
- **Deterministic Plugin Priority & Scoping:** Plugins attach **Globally** < per-**Service** < per-**Route** < per-**Consumer**. Kong executes phases (`certificate`, `rewrite`, `access`, `header_filter`, `body_filter`, `log`) sorted strictly by hardcoded integer **Priority** — so Authentication (`jwt ~1450`, `key-auth ~1250`) **always runs before** Rate Limiting (`~910`) **before** Request Transformer (`~801`) **before** Logging/Prometheus (`~13`), regardless of attachment order!

| Topology / Feature | Trade-Off Profile | Best Production Fit | Key Gotcha |
|---|---|---|---|
| **DB-less / KIC CRDs** | Zero Postgres SPOF, native GitOps PR reviews | Kubernetes clusters (**EKS/AKS/GKE**) | Admin API reads only; never expose Admin port publicly |
| **Hybrid Control / Data Plane** | Isolates control writes from high-RPS edge proxies | Multi-region / large enterprise fleets | Monitor `DP <-> CP` config sync TLS & version skew |
| **Rate Limit `local` vs `redis`** | `local` is RAM-fast yet inaccurate across replicas; `redis` syncs cluster-wide | Always **`redis`** (or `redis-cluster`) in multi-pod prod | Set Redis short timeout + fault-tolerant fail-open/closed policy |
| **Ingress / Gateway API + `KongPlugin`** | Standard routing + CRD extensions | Declarative multi-team microservices | Watch `strip-path` rewrites vs backend Swagger/app paths |

## 3. Worked Numerical / Trace Example

Trace **Cluster-Wide Rate Limiting (`local` vs `redis`) + `priority` Plugin Execution** across **5 Kong Data Plane pods**:
Suppose API limit policy enforces **`1,000 req/min`** per API partner consumer (`partner-app`):
1. **Misconfigured `policy: local` (`5` DP pods behind NLB round-robin):** Each pod enforces `1,000 req/min` strictly inside its private Nginx shared dictionary (`lua_shared_dict`). A bursty partner sends `5,000 req/min`, distributed `1,000` per pod — **5x the intended quota (`5,000` vs `1,000`) slips cleanly into your backend database before anyone gets a single `429 Too Many Requests`!**
2. **Switched to `policy: redis` (`shared central counter`) + Priority Trace:**
   - Incoming request arrives on `/payments/v1/charge` matching `payment-api` Route.
   - **Step 1 (`jwt`, priority `1450`):** Extracts `kid` from JWT header, verifies `RS256` signature & `exp`, identifies `KongConsumer = partner-app` (rejects forged tokens with `401` *before* touching Redis rate limits!).
   - **Step 2 (`rate-limiting`, priority `910`):** Atomically increments `ratelimit:partner-app:<minute>` in Redis (`max 1,000`). Request #`1,001` returns **`429`** immediately across all 5 pods with zero upstream hit!
   - **Step 3 (`prometheus`, priority `13`):** Emits latency histogram + `429`/`200` counter at log phase.

## 4. Minimal Configuration Pattern

Kong Kubernetes Ingress Controller (`KongPlugin` + `Ingress` + `KongConsumer`):

```yaml
apiVersion: configuration.konghq.com/v1
kind: KongPlugin
metadata:
  name: jwt-auth
  namespace: production
plugin: jwt
config:
  key_claim_name: kid
  claims_to_verify: [exp]
---
apiVersion: configuration.konghq.com/v1
kind: KongPlugin
metadata:
  name: rate-limit-redis
  namespace: production
plugin: rate-limiting
config:
  minute: 1000
  policy: redis
  redis_host: redis.production.svc.cluster.local
  redis_port: 6379
  fault_tolerant: true
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: payment-api
  namespace: production
  annotations:
    konghq.com/plugins: "jwt-auth,rate-limit-redis"
    konghq.com/strip-path: "true"
spec:
  ingressClassName: kong
  rules:
    - host: api.company.com
      http:
        paths:
          - path: /payment
            pathType: Prefix
            backend:
              service:
                name: payment-svc
                port:
                  number: 8080
```

Gateway diagnostic commands:

```bash
kubectl get kongplugin,kongconsumer -n production
kubectl logs -n kong -l app.kubernetes.io/component=app --tail=100
curl -s http://localhost:8001/status | jq .   # Query internal Admin API cleanly via port-forward only
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Admin API accidentally public (`:8001`)** | Anyone creates routes or extracts API keys (`critical RCE/auth bypass`) | Proxy Service exposed `:8001` externally or lacked RBAC auth | Bind Admin API strictly to `127.0.0.1`/internal mTLS or run **Hybrid/DB-less KIC** |
| **Rate limit exceeded by N replicas** | `1,000 req/min` rule lets `5,000 req/min` pass smoothly | `policy: local` counts per-pod rather than shared Redis state | Switch to **`policy: redis`** (with Redis HA/Sentinel + short connect timeout) |
| **Redis latency stalls entire edge proxy** | All API calls jump `+200ms` or fail `500` when Redis hiccups | `fault_tolerant: false` or high default `redis_timeout` blocking request path | Set **`fault_tolerant: true`** (fail-open under brief Redis blips) & `redis_timeout: 500ms` |
| **Wrong upstream route steals traffic** | `/payment-v2/health` hits legacy `/payment` service | Overlapping regex/prefix priorities or missing `regex_priority` | Inspect Kong Route priorities, prefer exact path or Gateway API explicit `PathPrefix` |
| **Config update blocked in KIC** | Single malformed CRD typo freezes *all* routes across cluster | Kong translates entire cluster CRD graph into one atomic declarative push | Validate CRDs in CI + enable Kong Ingress Controller admission validation webhook |

*What breaks first in practice:* **One team pushing an invalid `KongPlugin` config schema across shared cluster CRDs** (freezing KIC full config reload for neighboring routes unless isolated behind Admission Webhooks!) and **exposing `:8001` Admin API** beyond internal loopback/control networks.

## 6. Interview Angles

- **[Easy]** Contrast Kong **Services**, **Routes**, **Consumers**, and **Plugins**, and explain why the **Admin API** must never face the public internet.
  - *Answer:* A **Service** defines an upstream microservice endpoint; a **Route** matches incoming requests (`host`, `path`, `method`, `headers`) onto a Service; a **Consumer** identifies an authenticated API client holding credentials; **Plugins** inject cross-cutting policies (`auth`, `rate-limiting`, `logging`) scoped globally or to any Service/Route/Consumer. Because Admin API (`:8001`) holds unrestricted authority to rewrite routes, disable auth plugins, and dump consumer credentials, exposing it externally gives attackers instant control over all backend traffic.
- **[Medium]** Explain Hybrid Control/Data Plane architecture and how **Plugin Priority ordering** resolves multi-plugin conflicts.
  - *Answer:* Hybrid mode splits Kong into **Control Plane** (manages Admin API, validates schemas, pushes compiled JSON config snapshots over mTLS) and stateless **Data Plane** proxies (handle client traffic straight out of in-memory snapshot with zero Postgres queries — keeping traffic running even if CP drops offline). When multiple plugins attach to a single route, Kong enforces deterministic execution order strictly by internal priority integers (`Auth ~1450 -> Security -> Traffic/RateLimit ~910 -> Transform -> Logging ~13`) so unauthenticated floods fail `401` before consuming rate-limit quotas or transformations.
- **[Hard]** You operate Kong Ingress Controller across 40 multi-tenant teams at `30,000 RPS` edge load. Last week an engineer pushed an invalid plugin config that blocked updates across *all* teams, and a Redis hiccup spiked edge `502`s globally. Redesign this cleanly.
  - *Answer:* (1) **Config isolation:** Enable Kong's **ValidatingAdmissionWebhook** in Kubernetes plus CI `deck file validate` checks so malformed `KongPlugin` schemas fail synchronously on PR/`kubectl apply` rather than breaking cluster-wide KIC sync; assign separate `IngressClass` controllers or namespace-isolated Gateway instances for strict Tier-1 isolation (`blast radius containment`). (2) **Redis resilience:** Configure **Redis Cluster / Sentinel**, shorten `redis_timeout` cleanly (`200–500ms`), and set **`fault_tolerant: true`** so brief cache blips degrade cleanly to pass-through rather than blackholing 30k RPS globally (backed by local per-pod safety circuit breakers). (3) **Edge observability:** Emit Kong Prometheus histograms (`kong_latency_ms` split cleanly into **`kong` proxy overhead vs `upstream` latency**) so teams isolate gateway slowdown vs app backend delay in 10 seconds.
- **Cross-questions to expect:** When does **API Gateway (`Kong`)** belong cleanly in front of **Service Mesh (`Istio`/`Cilium`)** (`North-South` vs `East-West`)? Compare Kong Gateway API (`HTTPRoute`) adoption vs legacy `Ingress` annotations.
- **Trap:** Leaving **`policy: local`** on Kong's rate-limiting plugin in autoscaled multi-pod Kubernetes clusters (`minReplicas: 10`), inadvertently multiplying partner rate quotas by the replica count!

## 7. Takeaways & Connections

- Prefer **DB-less / GitOps KIC or Hybrid CP/DP** topologies, guard **`:8001` Admin API** strictly internally, and validate `KongPlugin` manifests on admission (`webhook + deck validate`).
- Remember **Plugin Priority order (`Auth > Rate Limit > Transform > Logs`)**, enforce **`policy: redis` + `fault_tolerant: true`** for cluster-wide rate limits, and separate **North-South (`Kong`)** from **East-West (`Service Mesh`)** concerns cleanly.
- **Deepen:** [Kong architecture & plugins](notes/kong-architecture-and-plugins.md) · [Scenarios & troubleshooting](scenarios.md) · [Cheatsheet](cheatsheet.md) · [Interview Q&A](interview.md)
- **Complete Review:** Return to [DevOps Handbook Home](../README.md) · [Cross-Module Cheatsheet](../CHEATSHEET.md) · [Active-Recall Flashcards](../FLASHCARDS.md)
