---
module: "System Design / Advanced Topics"
topic: "Microservices Architecture"
subtopic: "Monolith vs microservices, database-per-service, sync and async communication, service discovery, service mesh, circuit breaker, deployment patterns"
prerequisites: ["01-distributed-systems.md", "02-distributed-concepts.md"]
difficulty: "intermediate"
tags: ["microservices", "service-mesh", "circuit-breaker", "service-discovery", "saga", "deployment"]
status: "unread"
---

# Microservices Architecture

```mermaid
flowchart LR
    U["Client"] -->|"HTTPS (north-south)"| G["API Gateway"]
    G -->|"gRPC"| O["Order Service"]
    O -->|"mTLS via sidecar (east-west)"| P["Payment Service"]
    O -->|"event: order.placed"| K["Kafka"]
    K --> I["Inventory Service"]
    K --> E["Email Service"]
    O --> OD["orders DB"]
    P --> PD["payments DB"]
```

## 1. The Problem & Intuition

A monolith with 80 engineers means every release is a negotiation: one team's migration blocks another's deploy, one memory leak in the recommendation code takes down checkout, and Black Friday forces you to scale the whole binary because only checkout is hot. Microservices attack this by splitting the system into independently deployable services, each owning its data. They solve an **organizational** scaling problem, and they pay for it by turning in-process function calls into network calls, with all the failure modes in [Why Distribution Is Hard](01-distributed-systems.md): latency, partial failure, and no shared transaction.

So the real skill is not drawing boxes; it is knowing when to split and which of the new problems you must pay to solve. The rest of this lesson follows that bill: data ownership, communication style, discovery, cross-cutting network concerns (the mesh), cascading failure (the circuit breaker), and safe releases.

## 2. First-Principles Mechanics

### When to split, and when not to

| Favors microservices | Favors a (modular) monolith |
|---|---|
| 30-50+ engineers blocking each other on deploys and schemas | Early product, under ~10 engineers |
| Components with very different scaling shapes (checkout vs settings) | Domain boundaries still unclear |
| Polyglot needs (ML in Python, video in Go, core in Java) | Debuggability: one process, one stack trace |
| Fault isolation (recommendations must not kill checkout) | Simpler deployment and operations |

Rule: start with a modular monolith and extract services when team size, deploy frequency, or scaling needs demand it. To migrate incrementally, see [Strangler Fig](../../09-patterns/03-migration-and-pitfalls/01-strangler-fig.md); for the common ways it goes wrong, see [Anti-Patterns](../../09-patterns/03-migration-and-pitfalls/02-anti-patterns.md).

### Database per service

The invariant: each service owns its data exclusively; nobody else reads or writes its tables. If Payment queries the orders DB directly, any schema change in Orders breaks Payment, and you have built a **distributed monolith**: network latency without independent deployability. Cross-service reads go through APIs or events, and cross-service writes need a saga rather than a global transaction.

### Synchronous vs asynchronous communication

- **Synchronous (REST or gRPC):** caller needs the answer before proceeding. REST is simple and browser-friendly; gRPC (Protobuf over HTTP/2) gives compact binary payloads, streaming, and typed stubs for internal calls. Trade-offs are in [gRPC vs REST vs GraphQL](08-grpc-rest-graphql.md).
- **Asynchronous (events):** the producer publishes `order.placed` to a broker; Inventory, Email, and Analytics subscribe independently. Gains loose coupling, fan-out, and temporal decoupling (consumers can be down and catch up). Costs: no immediate response, harder tracing, eventual consistency. Use it when the caller does not need the result, there are multiple consumers, or the operation is retriable. Details in [Event-Driven Architecture](04-event-driven-architecture.md).

### Distributed transactions in one paragraph

There is no ACID transaction across service databases. A **saga** chains local transactions, each followed by an event or command, and runs compensating actions (release stock, refund payment) if a later step fails. Choreography sagas are decoupled but their flow is implicit; orchestration sagas keep an explicit state machine at the price of a coordinator. Every step must be idempotent. Design details that interviewers probe: order steps so the hardest-to-undo one (the **pivot**, usually the payment charge) comes after the steps that can be cheaply compensated, and put steps that cannot fail after it; use **semantic locks** (an order in `PENDING` state, a stock row marked `RESERVED`) so concurrent sagas do not trample each other, since sagas have no isolation; and persist the saga state so a crashed orchestrator resumes instead of leaving half-finished work. Canonical treatment: [Saga Pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md); the heavyweight alternative is [Two-Phase Commit](../../09-patterns/01-data-consistency/02-two-phase-commit.md); making the "update DB and publish event" step atomic is the [Outbox Pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md); read/write separation is in [CQRS and Event Sourcing](../../09-patterns/02-architecture-and-scaling/01-cqrs-event-sourcing.md).

### Service discovery

Instances start and stop constantly, so static IPs fail.

- **Client-side:** the caller asks a registry (Consul, etcd, ZooKeeper) for healthy instances and load-balances itself.
- **Server-side:** the caller uses a stable name (`payment-service.internal`) and the platform resolves it (Kubernetes Service, ALB, Envoy). This is the Kubernetes model: each Service gets a DNS record `<service>.<namespace>.svc.cluster.local`, and kube-proxy spreads traffic across healthy pods. See [Service Discovery](../../02-building-blocks/01-networking/04-service-discovery.md).

### Service mesh

With 5-10 services, per-service retry and timeout code is tolerable. At 100+ services, every one needs retries, timeouts, mTLS, tracing, and circuit breaking, and re-implementing them per language is expensive and inconsistent. A **service mesh** moves this into a sidecar proxy (Envoy) beside each instance; the app talks to localhost and the sidecar handles the network. Istio is the control plane; Envoy is the data plane. The sidecar provides mTLS identity and encryption with zero app changes, per-route retries and timeouts, circuit breaking, trace-header propagation, and traffic shaping (canary splits).

| Concern | API Gateway | Service Mesh |
|---|---|---|
| Traffic | External clients to services (north-south) | Service to service (east-west) |
| Auth | JWT/OAuth validation | mTLS identity, fine-grained policy |
| Rate limiting | Yes (per IP or API key) | Rarely |
| Routing | URL to service | Canary, retries, traffic shaping |
| TLS | Termination at the edge | mTLS pod to pod |
| Tracing | Edge span | Full propagation |

They are complementary: gateway at the edge ([API Gateway](../../02-building-blocks/01-networking/03-api-gateway.md)), mesh inside.

### Circuit breaker

Without one, a slow Payment service makes every Order call block until timeout. Threads pile up, Order itself becomes slow, and the failure cascades up the call chain. A circuit breaker watches the failure rate; past a threshold it **opens**, and calls fail immediately. After a reset window it goes **half-open** and lets a probe through; success closes it, failure re-opens it.

```text
CLOSED (normal) -> OPEN (fail fast) -> HALF-OPEN (probe) -> CLOSED
```

Fallbacks when open: cached or default response, queue for later, or graceful degradation ("payment unavailable, try again shortly"). Pair it with [Bulkheads](../../09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md) so one dependency cannot consume all threads, and with [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).

### Supporting patterns

- **Ambassador (out-of-process proxy):** a helper proxy beside the service that owns retries, circuit breaking, logging, and metrics for outbound calls, so every language does not reimplement them. Envoy and service-mesh sidecars are the common form.
- **Leader election:** when exactly one node must coordinate (a database primary, a scheduler), nodes elect a leader through a consensus system (Raft, Paxos, ZooKeeper) and followers take over on failure. See [Distributed Systems](01-distributed-systems.md).
- **Event sourcing:** persist the sequence of state changes (`UserCreated`, `NameChanged`, `EmailVerified`) and derive current state by replay. You gain an audit trail, time travel, and replay for rebuilding read models. You pay in event-schema evolution and eventual consistency. It pairs naturally with CQRS (separate write and read models synced by events).

### Deployment patterns

- **Blue-green:** two full environments; flip traffic atomically, roll back by flipping back. Zero downtime, instant rollback, double the cost.
- **Canary:** send 1-5% of traffic to the new version, watch error rate and latency, widen gradually, roll back automatically on SLO breach.
- **Feature flags:** ship code dark and enable per user, region, or percentage without redeploying.

More in [Deployment Safety](../02-system-reliability/04-deployment-safety.md).

## 3. Worked Numerical / Trace Example

### Why one slow dependency kills the caller (Little's law)

Order Service has a pool of 200 worker threads and receives 100 req/s, each needing one Payment call.

```text
Healthy: Payment latency 50 ms
  concurrency = rate * latency = 100 * 0.05 = 5 threads busy (2.5% of pool)

Payment hangs, client timeout 30 s
  concurrency = 100 * 30 = 3000 threads wanted > 200 available
  pool saturates after 200 / 100 = 2 seconds
  from then on EVERY endpoint on Order Service is blocked, not just checkout

With circuit breaker (opens after 5 consecutive failures) and 500 ms timeout
  worst-case concurrency = 100 * 0.5 = 50 threads, then breaker opens
  open circuit: calls return in ~0 ms, concurrency ~0
```

### Canary rollout numbers

100 pods, canary weight 5%: 5 pods' worth of traffic hits v2. If 2% of v2 requests fail versus 0.1% for v1, the blended error rate is `0.95*0.1% + 0.05*2% = 0.195%`, which is easy to miss on a fleet dashboard but obvious when compared per version. This is why canary analysis must segment metrics by version.

## 4. Minimal Code / Config / Execution Pattern

Protobuf contract for an internal service call:

```protobuf
// payment.proto
service PaymentService {
  rpc Charge(ChargeRequest) returns (ChargeResponse);
  rpc StreamEvents(Empty) returns (stream PaymentEvent);  // server streaming
}

message ChargeRequest {
  string order_id = 1;
  int64 amount_cents = 2;
  string currency = 3;
}
```

Circuit breaker around an HTTP call (pybreaker):

```python
import pybreaker
import requests

payment_breaker = pybreaker.CircuitBreaker(
    fail_max=5,        # trip after 5 consecutive failures
    reset_timeout=30,  # half-open probe after 30 s
)


@payment_breaker
def call_payment_service(order_id):
    return requests.post(
        "http://payment-service/charge",
        json={"order_id": order_id},
        timeout=0.5,   # always bound the wait
    )
```

Orchestrated saga skeleton (compensate on failure):

```python
class OrderSagaOrchestrator:
    def execute(self, order_id):
        inventory_txn = None
        try:
            inventory_txn = self.inventory.reserve(order_id)
            self.payment.charge(order_id)
            self.order.confirm(order_id)
        except PaymentError:
            if inventory_txn is not None:
                self.inventory.release(inventory_txn)   # compensating transaction
            self.order.cancel(order_id)
            raise
```

Istio canary: 5% to v2:

```yaml
apiVersion: networking.istio.io/v1alpha3
kind: VirtualService
metadata:
  name: payment-service
spec:
  hosts:
  - payment-service
  http:
  - route:
    - destination:
        host: payment-service
        subset: v1
      weight: 95
    - destination:
        host: payment-service
        subset: v2
      weight: 5
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Distributed monolith | Releases must be coordinated across teams | Shared database or chatty synchronous chains | Database per service, async events, coarser service boundaries |
| Cascading failure | One slow service freezes upstream callers | Unbounded timeouts, thread pool exhaustion | Timeouts, circuit breakers, bulkheads |
| Retry storm | Load multiplies during an outage | Every layer retries without budgets | Retry budgets, jittered backoff, retry only at one layer |
| Inconsistent data | Order confirmed, no stock reserved | No cross-service transaction | Saga with compensations, outbox for atomic publish |
| Untraceable requests | Cannot find where a request failed | No correlation IDs across hops | Distributed tracing, trace-header propagation (mesh or SDK) |
| Mesh overhead | Added latency and operational load | Sidecar per pod, control-plane complexity | Adopt only at scale (20+ services); measure added p99 |
| Premature split | Slow delivery, constant cross-team calls | Boundaries drawn before the domain is understood | Modular monolith first; extract along proven seams |

### Real-world architectures

- **Amazon Prime Video (serverless back to monolith):** video-quality monitoring built on Step Functions and Lambda hit too many state transitions and per-transition cost, plus orchestration latency. Rewriting it as a single-process service on ECS cut cost by about 90% because in-process calls replaced network hops. Lesson: distributed overhead can outweigh its benefits for a tightly coupled, high-volume pipeline.
- **Stack Overflow (monolith at scale):** about 9 web servers, one primary SQL Server with replicas, Redis (about 256 GB across two servers), Elasticsearch, and HAProxy serve roughly 6,000 requests per second. Aggressive caching, hand-tuned SQL, and a fast .NET monolith carry it. Lesson: optimization takes a monolith very far.
- **Discord (message storage):** MongoDB, then Cassandra for distributed write throughput, then ScyllaDB, because Cassandra's JVM garbage-collection pauses caused tail-latency spikes while ScyllaDB (C++, shard-per-core) keeps the same data model with predictable latency. Messages are partitioned by `(channel_id, bucket)` where the bucket is a time window, which stops partitions from growing without bound; reads hit the newest bucket first.
- **Netflix (API evolution):** a single monolithic API, then a Backend-for-Frontend layer per client type, then federated GraphQL where each team owns its domain schema behind an edge gateway (Zuul). Eureka handles discovery, Hystrix (now largely Resilience4j) circuit breaking, and Ribbon client-side load balancing.
- **Disney Hotstar (emoji streams):** with 25+ million concurrent viewers, emoji events flow through Kafka into Spark Streaming and are aggregated in short windows (for example 5 seconds) and pushed over WebSocket. Individual events are never stored, clients batch before sending, and approximate counts are acceptable.
- **Google (web-scale storage):** GFS/Colossus for distributed files, Bigtable for the web index, MapReduce and Spanner for processing and global transactions, and Protocol Buffers for compact serialization.

**What breaks first in practice:** not the mesh or the saga but the boundaries. Teams split by technical layer or by guess, and then every feature touches five services and a shared schema. The first operational pain after that is cascading latency through synchronous call chains, which multiplies availability losses (five 99.9% services in series are about 99.5%).

## 6. Interview Angles

**[Easy] When would you choose microservices over a monolith?**
When team size (roughly 30+) causes constant deploy and schema conflicts, or components have very different scaling and isolation needs. Early on, a modular monolith is faster to build and debug. Microservices solve an organizational problem and introduce distributed-systems problems in return.

**Cross-questions to expect:** What is a distributed monolith? How would you decompose gradually? (Strangler fig.)

**Trap:** Presenting microservices as inherently better or more performant.

**[Medium] A slow downstream service is causing cascading failures. Fix it.**
Bound every call with a timeout, add a circuit breaker that opens at a failure threshold (say 5 failures in 10 s) so calls fail fast with a fallback, then half-open to probe recovery. Add bulkheads so the dependency has its own thread pool. This prevents caller thread exhaustion, which Little's law shows is `rate * latency`.

**Cross-questions to expect:** What fallback would you return for payments? How do you avoid retries amplifying the load? Where does the breaker live, in code or in the mesh?

**Trap:** Adding retries without a circuit breaker or budget, which worsens the outage.

**[Hard] Design checkout across inventory, payment, and order services with no global transaction.**
Use a saga: reserve inventory, charge payment, confirm order, each a local transaction with an idempotent compensation (release stock, refund). Orchestrate if you need an auditable state machine; choreograph for simple 2-3 step flows. Publish events via the transactional outbox so state change and event are atomic, and make consumers idempotent because delivery is at-least-once. Accept that intermediate states ("pending") are visible, since sagas lack isolation.

**Cross-questions to expect:** What if a compensation fails? (Retry until success; it must be idempotent and eventually succeed or page a human.) Why not 2PC? (Blocking coordinator, locks held across services, poor availability.)

**Trap:** Promising atomic rollback; sagas only offer eventual consistency with compensation.

## 7. Takeaways & Connections

- Microservices trade in-process simplicity for team autonomy; pay that price only when the organization needs it.
- Database-per-service is non-negotiable; shared databases create a distributed monolith.
- Synchronous for answers, asynchronous for fan-out; use the mesh for uniform network policy and the gateway for the edge.
- Circuit breakers, timeouts, and bulkheads are what keep one slow service from becoming an outage.
- Cross-service consistency comes from sagas plus outbox plus idempotent consumers.
- Back to theory: [Why Distribution Is Hard](01-distributed-systems.md), [Distributed Toolkit](02-distributed-concepts.md).
- Next: [Event-Driven Architecture](04-event-driven-architecture.md), [gRPC vs REST vs GraphQL](08-grpc-rest-graphql.md), [Kubernetes and Containers](06-kubernetes-containers.md), [Observability](../02-system-reliability/01-observability.md), [Tracing](../02-system-reliability/03-telemetry-tracing.md).
