---
module: "System Design / Building Blocks"
topic: "Service Discovery"
subtopic: "Service registry, client vs server-side discovery, heartbeats, CP vs AP registries, readiness vs liveness, service mesh"
prerequisites: ["01-load-balancers.md"]
difficulty: "intermediate"
tags: ["service-discovery", "consul", "kubernetes", "service-mesh", "health-checks", "networking"]
status: "unread"
---

# Service Discovery

```mermaid
flowchart LR
    P["Payment Instance (registers + heartbeats)"] -->|"register / renew"| R["Service Registry (Consul / etcd / Eureka)"]
    C["Cart Service"] -->|"1. lookup (client-side)"| R
    C -->|"2. direct call"| P
    C2["Cart Service"] -->|"server-side"| LB["LB / Gateway"]
    LB -->|"watch"| R
    LB --> P
```

## 1. The Problem & Intuition

A [load balancer](01-load-balancers.md) is only as good as its list of backends, and that list has to come from somewhere. On a physical server in a closet, an IP like `10.0.0.5` lasted ten years and you could hardcode it. In the cloud, instances are ephemeral: autoscaling may create 50 Payment servers at 2 pm and destroy 40 at 3 pm, each with a new unpredictable IP. A hardcoded address is stale within hours, and a config file updated by hand cannot keep up. Service discovery automates tracking which instances are alive and where, so the Cart Service can find "a healthy Payment server" without anyone editing a file.

Solving lookup creates the next problem: the registry is now a critical distributed system, and its answers are always slightly stale. Most of the senior content is about living with that staleness.

## 2. First-Principles Mechanics

### Service registry

The registry (Consul, ZooKeeper, etcd, Eureka, or Kubernetes' API) is a live directory. When a Payment server boots with IP `10.0.5.20`, it registers itself (name, IP, port, health endpoint). When it is destroyed it is removed.

### Client-side vs server-side discovery

| | Client-side | Server-side |
|---|---|---|
| Who queries the registry | The calling service | An LB, gateway or sidecar |
| Pros | No middleman hop; client can use smart balancing | Simple clients; no discovery code in apps |
| Cons | Discovery and LB logic in every client and language | Extra hop; LB is a dependency |
| Examples | Eureka + Ribbon, gRPC client LB | AWS ELB, Kubernetes Service, Envoy |

In client-side discovery the Cart asks the registry for healthy Payment IPs, then picks one itself. In server-side discovery the Cart sends to a stable name, and an LB resolves and forwards. Server-side is generally preferred because it keeps complexity out of application code.

### Heartbeats and TTL

Instances that crash cannot deregister. So each instance sends a heartbeat every few seconds, or the registry actively probes it. If no heartbeat arrives within a timeout (for example 30 s), the registry removes it. This is the diver tugging the rope: silence means trouble.

### The registry as a distributed system: CP vs AP

A registry cannot be a single box, so it is replicated and CAP forces a choice.

| Registry | Model | During a partition |
|---|---|---|
| ZooKeeper / etcd / Consul | CP (consensus-backed) | Minority side cannot register or read; correctness over availability |
| Eureka | AP | Every node serves its possibly stale view; availability over accuracy |

For discovery, AP is often the right default. A list with one dead instance is survivable because clients retry and fail over, while a registry that refuses to answer takes down healthy traffic. Choose CP when membership drives leader election or config (see [Consensus Algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md)).

### Tolerating staleness

Staleness is designed in, not a bug. Clients should retry a different instance on connection failure (with a budget and backoff), use circuit breakers ([Circuit Breaker](../02-performance/03-circuit-breaker.md)), do client-side balancing among healthy-looking instances (round robin, least connections, power of two choices), and accept that deregistration lags (heartbeat timeout plus propagation).

### DNS-based discovery and its traps

Plain DNS is the cheapest registry and is what Kubernetes, Consul and cloud service names expose. Its traps are all about caching. Resolvers and client runtimes cache answers past the TTL (the JVM historically cached successful lookups forever under a security manager, and many HTTP clients resolve once per connection pool), so a failed-over IP keeps being used. A DNS answer with many A records is returned in shuffled order but clients often pick the first, which skews load. A Kubernetes `ClusterIP` Service hides pod churn behind one stable virtual IP, which is great for HTTP/1.1 but defeats gRPC: one long-lived HTTP/2 connection pins to one pod, so all calls hit it. The fix is a headless Service (`clusterIP: None`, DNS returns pod IPs) with client-side balancing, or an L7 proxy or mesh that balances per request.

### Graceful deregistration

A planned shutdown must reverse the startup order: stop being ready, wait for the registry and balancers to notice (a `preStop` sleep of a few seconds in Kubernetes, because endpoint removal propagates asynchronously to kube-proxy and ingress), drain in-flight requests, then exit on `SIGTERM`. Skipping the wait is the usual cause of the error blip on every rolling deploy.

### Liveness vs readiness

Liveness asks whether the process is up, and failing it restarts the pod. Readiness asks whether it can serve traffic now (warmed cache, DB connected, not overloaded), and failing it removes the instance from the registry or LB without killing it. Conflating them produces a crash loop: an overloaded service fails the check, is killed, comes back cold, fails again. Readiness gates traffic and liveness gates restarts.

### The modern answer: sidecar mesh

A sidecar proxy (Envoy) per pod handles discovery, load balancing, retries, mTLS and observability outside the app. The app calls `localhost`, and a control plane (Istio, Linkerd, Consul Connect) programs the sidecars from the registry. This is server-side discovery pushed to a per-instance proxy: no central LB bottleneck, plus mTLS by default.

## 3. Worked Numerical / Trace Example

**Staleness window.** Heartbeat every 10 s, deregister after 3 missed beats (30 s), and consumers refresh their cache every 5 s.

```text
t=0s    instance last heartbeat
t=3s    instance crashes
t=30s   registry removes it (worst case 30s after last beat; here at t=30)
t<=35s  clients refresh and stop seeing it
Worst-case window the dead IP can be returned: ~35s from last heartbeat
```

During that window, with 20 instances and 1 dead, round robin sends 1/20 = 5% of calls to it. At 2,000 RPS that is 100 failing RPS, which the retry-on-another-instance path absorbs, at the cost of about 5% extra requests. Shorter timeouts shrink the window but raise registry load and false evictions: 1,000 instances beating every 10 s is 100 writes per second to the registry, and at every 2 s it is 500.

**Kubernetes trace:**

```text
Cart calls http://payment.default.svc.cluster.local:8080
CoreDNS -> ClusterIP 10.96.12.4 (stable)
kube-proxy/iptables -> one of the Ready endpoints (pod IPs)
Pod fails readiness -> removed from Endpoints -> no more traffic, pod not killed
```

## 4. Minimal Code / Config / Execution Pattern

**Kubernetes Service with probes:**

```yaml
apiVersion: v1
kind: Service
metadata:
  name: payment
spec:
  selector: { app: payment }
  ports:
  - port: 8080
    targetPort: 8080
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: payment
spec:
  replicas: 3
  selector: { matchLabels: { app: payment } }
  template:
    metadata:
      labels: { app: payment }
    spec:
      containers:
      - name: payment
        image: example/payment:1.0
        readinessProbe:
          httpGet: { path: /ready, port: 8080 }
          periodSeconds: 5
          failureThreshold: 3
        livenessProbe:
          httpGet: { path: /live, port: 8080 }
          initialDelaySeconds: 20
          periodSeconds: 10
```

**Consul service registration with a health check:**

```json
{
  "service": {
    "name": "payment",
    "port": 8080,
    "check": {
      "http": "http://localhost:8080/health",
      "interval": "10s",
      "timeout": "2s",
      "deregister_critical_service_after": "30s"
    }
  }
}
```

Resolve via DNS (`payment.service.consul`) or HTTP (`/v1/health/service/payment?passing`).

**Client-side pick with retry (Python sketch):**

```python
import random


def call_with_failover(instances, request, send, attempts=3):
    candidates = random.sample(instances, k=min(attempts, len(instances)))
    last_err = None
    for inst in candidates:
        try:
            return send(inst, request)
        except ConnectionError as err:
            last_err = err  # stale registry entry; try another instance
    raise last_err
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Stale entry | Connection errors to dead IP | Heartbeat timeout plus propagation lag | Retry on another instance, circuit breaker |
| Registry unavailable | New lookups fail | CP registry lost quorum or SPOF | Client-side cache of last-known list, AP registry, replication |
| Crash loop | Pods restart repeatedly under load | Liveness check tied to load | Separate liveness (hung) from readiness (busy) |
| Thundering re-registration | Registry overloaded after restart | All instances re-register or beat at once | Jitter, backoff, batching |
| Flapping membership | Instances in and out of rotation | Aggressive TTL, noisy health | Hysteresis (fall/rise thresholds) |
| Split view | Different clients see different lists | Eventual consistency | Accept, rely on retries; use CP only where required |

**What breaks first in practice:** health-check semantics. Teams wire `/health` to the database and a DB blip evicts the whole fleet, or wire liveness to load and trigger crash loops.

## 6. Interview Angles

**[Easy] Why can't we hardcode IPs in a microservice architecture?**
Because instances are ephemeral: autoscaling, deploys and failures constantly create and destroy them with new IPs. A registry-based lookup tracks the current healthy set.

**Cross-questions to expect:** What about DNS alone? (TTL caching makes it stale.) What does Kubernetes use?

**Trap:** Answering "use DNS" without addressing health and TTL.

**[Medium] Client-side vs server-side discovery?**
Client-side: the service queries the registry and calls the target directly, which is fast but puts discovery logic in every client. Server-side: the service calls an LB or gateway that queries the registry and forwards, which is simpler for apps but adds a hop. Server-side is generally preferred, and a sidecar mesh gives server-side simplicity without a central bottleneck.

**Cross-questions to expect:** Which languages are affected by client-side libraries? How does Kubernetes do it?

**Trap:** Declaring one strictly better. Latency-sensitive gRPC fleets often use client-side balancing.

**[Hard] Should the registry be CP or AP, and what happens when an instance died 2 seconds ago but is still listed?**
Usually AP for pure discovery: a stale but available list is survivable because clients retry and circuit-break, while an unavailable registry stops healthy traffic. Use CP (etcd, ZooKeeper) when membership feeds leader election or config. A just-died instance in the list is expected, since deregistration inherently lags. Clients must retry another instance with a budget.

**Cross-questions to expect:** How does Consul behave in a partition? What is the retry budget? How does a mesh change this?

**Trap:** Treating a stale entry as a bug rather than designing for it.

**[Medium] Liveness vs readiness?**
Readiness gates traffic (warming, overloaded) and liveness gates restarts (hung process). Using liveness to signal load makes overloaded services crash-loop.

**Cross-questions to expect:** What is a startup probe? How do you drain gracefully?

**Trap:** One shared `/health` for both.

## 7. Takeaways & Connections

- Discovery replaces hardcoded IPs with a live registry fed by registration and heartbeats.
- Prefer server-side or sidecar discovery. Use client-side for latency-critical fleets.
- The registry is a distributed system: AP for discovery, CP for coordination.
- Staleness is expected, so retries and circuit breakers are part of discovery.
- Separate liveness from readiness.

Related: [Load Balancers](01-load-balancers.md), [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [Distributed Locks](../04-coordination/02-distributed-locks.md), [API Gateway](03-api-gateway.md), [Circuit Breaker](../02-performance/03-circuit-breaker.md), [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [Consensus Algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md).

Applied in: [E-Commerce Platform](../../05-hld-problems/02-medium/e-commerce-platform.md), [Ride Sharing](../../05-hld-problems/03-hard/ride-sharing.md), [Payment System](../../05-hld-problems/03-hard/payment-system.md).
