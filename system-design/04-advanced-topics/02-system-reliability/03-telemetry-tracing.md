---
module: "System Design / Advanced Topics"
topic: "Distributed Tracing & OpenTelemetry"
subtopic: "Traces and spans, W3C context propagation, head vs tail sampling, OTel SDK and Collector, correlating telemetry"
prerequisites: ["01-observability.md"]
difficulty: "intermediate"
tags: ["tracing", "opentelemetry", "jaeger", "tempo", "sampling", "context-propagation", "observability"]
status: "unread"
---

# Distributed Tracing & OpenTelemetry

```mermaid
flowchart TD
    S["Services (OTel SDK)"] -->|"OTLP"| C["OTel Collector (receive, process, batch, export)"]
    C --> T["Traces: Jaeger / Tempo"]
    C --> M["Metrics: Prometheus"]
    C --> L["Logs: Loki / Elasticsearch"]
    T --> G["Grafana (unified view)"]
    M --> G
    L --> G
    G --> P["Alerts to on-call"]
```

## 1. The Problem & Intuition

In a monolith you SSH in, open one log file, find the error. In a microservice system, a user reports that checkout takes 8 seconds. The request crossed **API Gateway, Auth, Order, Inventory, Payment, Notification**. The Order service log says "I waited"; it says nothing about what Payment did. Per-service metrics show everything is "a bit slow", and aggregated dashboards cannot attribute one slow request to one hop.

Distributed tracing solves this the way a parcel tracking number does: the request gets an identifier at the entry point, every service scans it as the request passes, and afterwards you have a complete timeline with durations per hop. That is what lets large organizations debug failures across hundreds of services. This lesson is the tracing half of observability; metrics, logs, RED/USE and SLOs are in [Observability](01-observability.md).

## 2. First-Principles Mechanics

### Traces, spans, and attributes

A **trace** is the end-to-end record of one request, identified by a globally unique `trace_id`. It is a tree of **spans**, each one unit of work (a service handler, a DB query, an outbound call) with a `span_id`, a `parent_span_id`, a start time and duration, a status (OK/error), and attributes (`user.id`, `http.status_code`, `db.statement`). The tree shape is reconstructed from parent IDs.

```text
TRACE trace_id = abc123
|- API Gateway            (0 -> 5 ms)
|  `- Auth Service        (1 -> 12 ms)
|     `- Redis lookup     (2 -> 3 ms)
|- Order Service          (12 -> 450 ms)
|  |- DB read product     (15 -> 25 ms)
|  `- Payment Service     (30 -> 440 ms)   <- bottleneck
|     |- Stripe API call  (35 -> 430 ms)   <- root cause
|     `- DB write payment (430 -> 438 ms)
`- Notification Service   (450 -> 460 ms)
```

### Context propagation

Spans emitted by different processes only assemble into a tree if each hop passes the context onward. The caller **injects** the context into outgoing request headers; the callee **extracts** it, creates a child span (same `trace_id`, new `span_id`, parent set to the caller's span) and injects again for its own downstream calls. The W3C Trace Context standard defines the header:

```text
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
             ver  trace_id (32 hex)               parent span (16 hex) flags (sampled)
```

The older Zipkin B3 headers (`X-B3-TraceId`, `X-B3-SpanId`, `X-B3-ParentSpanId`) carry the same idea; OpenTelemetry with W3C `traceparent` is now the default. Propagation breaks wherever context is not forwarded: message queues (put the context in message headers), thread pools and async callbacks (carry the context object), and third-party proxies that strip unknown headers.

### Sampling

Tracing everything is expensive in storage and processing, so you sample.

| Strategy | Decided | Pros | Cons |
|---|---|---|---|
| **Head-based** | At the first service; the decision propagates in the `sampled` flag | Cheap, simple, low overhead | Blind to which requests will turn out slow or failing |
| **Tail-based** | After all spans arrive (Collector/Honeycomb/Jaeger) | Always keep errors and slow traces | Must buffer all spans of a trace; more memory and complexity |

Head sampling must be *consistent*: if every service flipped its own coin, a 1% rate over 5 hops would keep complete traces only 1e-10 of the time. OTel's `ParentBased(TraceIdRatioBased(0.01))` sampler decides once at the root from the trace ID and every downstream service honors the parent's `sampled` flag. Baggage (key/value pairs in the `baggage` header, such as `tenant=acme`) travels the same path and lets downstream services tag their spans, but it is copied into every outgoing request, so keep it small and never put secrets in it.

A common policy: keep roughly 1% of ordinary traffic and 100% of errors and requests above p99 latency (tail sampling), so rare failures are never sampled away.

### OpenTelemetry (OTel)

Every vendor once had its own SDK (Zipkin, Jaeger, Datadog, New Relic), so switching backend meant rewriting instrumentation. OpenTelemetry, a CNCF project, is a vendor-neutral standard and SDK for traces, metrics, and logs: instrument once with the SDK, ship over OTLP to the **OTel Collector** (receive, process, batch, export), and fan out to any backend. Auto-instrumentation libraries create spans for common frameworks, HTTP clients, and DB drivers, so most child spans appear without code.

| Tool | Role |
|---|---|
| Jaeger, Grafana Tempo, Zipkin | Open-source trace backends (Tempo integrates with Grafana; Zipkin is older and simpler) |
| Prometheus | De facto metrics backend |
| Loki, Elasticsearch | Log stores |
| Grafana | Dashboards across metrics, traces, logs |
| Datadog APM, AWS X-Ray, Cloud Trace, New Relic | Managed/commercial |

### Correlating the three signals

The value is the hop between signals: a metric alert gives the time window, a trace filtered by latency in that window gives the slow span, and a log query on that `trace_id` gives the error text. Put `trace_id` and `span_id` into every structured log line, and (where supported) attach exemplars to latency histograms so a metric bucket links straight to a representative trace.

## 3. Worked Numerical / Trace Example

**Reading the trace above.** Payment Service ran 30 to 440 ms (410 ms). Its child Stripe call ran 35 to 430 ms, so Stripe = 395 ms, 96% of Payment's time (395/410) and 90% of the Order Service span (12 to 450 ms = 438 ms; 395/438). The DB write of 8 ms and the Redis lookup of 1 ms are noise. The fix target is the Stripe call, not the database.

**Debugging narrative at 02:34.**
1. Alert: Order service p99 > 500 ms for 5 min pages on-call.
2. Grafana: latency and error rate rose together at 02:34.
3. Tempo: filter traces > 500 ms in that window; trace `abc123` took 2,400 ms with the Payment span at 2,100 ms.
4. Loki: `trace_id="abc123" AND service="payment-service"` returns "Stripe webhook timeout after 2000ms. Retry 3/3."
5. Root cause in about 3 minutes: Stripe partial outage plus retries added about 2 s per request. Fix: cut timeout from 2,000 ms to 500 ms and add a circuit breaker.

**Sampling cost.** 10,000 req/s, 20 spans per trace at about 500 B per span = 10 KB per trace. 100% tracing: 10,000 x 10 KB = 100 MB/s = 8.64 TB/day. 1% head sampling: 1 MB/s = 86.4 GB/day. A 1-in-1,000 failure produces 10 failing requests/s, but head sampling keeps only 0.1 of them per second, so any specific failure may be missing; tail sampling keeps all 10/s of them.

## 4. Minimal Code / Config / Execution Pattern

Instrumenting a service with the OTel Python SDK (manual spans around business logic; HTTP clients are auto-instrumented separately):

```python
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.trace import StatusCode

provider = TracerProvider(resource=Resource.create({"service.name": "order-service"}))
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint="otel-collector:4317")))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("order-service")


def process_order(order_id: str, user_id: int):
    with tracer.start_as_current_span("process_order") as span:
        span.set_attribute("order.id", order_id)
        span.set_attribute("user.id", user_id)
        try:
            product = fetch_product(order_id)
            charge_payment(user_id, product)
            return {"status": "confirmed"}
        except Exception as exc:
            span.record_exception(exc)
            span.set_status(StatusCode.ERROR, str(exc))
            raise
```

Consistent head sampling in the SDK (decision made once at the root, honored downstream):

```python
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.sampling import ParentBased, TraceIdRatioBased

provider = TracerProvider(sampler=ParentBased(root=TraceIdRatioBased(0.01)))
```

Manual propagation across a queue (where auto-instrumentation does not reach):

```python
from opentelemetry.propagate import inject, extract

def publish(queue, payload):
    headers = {}
    inject(headers)                 # writes traceparent
    queue.send(payload, headers=headers)

def consume(message):
    ctx = extract(message.headers)  # restores parent context
    with tracer.start_as_current_span("handle_message", context=ctx):
        ...
```

Collector config with tail sampling that keeps errors, slow traces, and 1% of the rest:

```yaml
receivers:
  otlp:
    protocols:
      grpc: {}
processors:
  batch: {}
  tail_sampling:
    decision_wait: 10s
    policies:
      - {name: errors, type: status_code, status_code: {status_codes: [ERROR]}}
      - {name: slow, type: latency, latency: {threshold_ms: 500}}
      - {name: baseline, type: probabilistic, probabilistic: {sampling_percentage: 1}}
exporters:
  otlp/tempo:
    endpoint: tempo:4317
    tls: {insecure: true}
service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [tail_sampling, batch]
      exporters: [otlp/tempo]
```

Tail sampling needs every span of a trace on one Collector. The usual topology is a first tier of Collectors with the `loadbalancing` exporter keyed on `traceID`, routing to a second tier that runs `tail_sampling`; otherwise round-robin splits a trace across instances and each sees only a fragment.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Broken trace (orphan spans) | Trace stops at a queue or async hop | Context not injected/extracted there | Propagate via message headers and context objects |
| Rare errors missing | The one failing request has no trace | Head sampling discarded it | Tail sampling for errors and slow requests |
| Tracing overhead | Added latency, CPU, huge bills | Sampling 100%, synchronous export | Batch export, sampling, drop low-value spans |
| Unattributed latency | Gaps between child spans | Uninstrumented queueing, GC, locks | Add spans around waits; record queue time |
| Collector overload | Dropped spans under load | Single Collector, tail-sampler buffering | Scale Collectors; trace-ID-aware load balancing so a trace lands on one instance |
| Sensitive data in attributes | PII in traces | Raw payloads set as attributes | Allow-list attributes; scrub in Collector |
| Vendor lock-in | Painful backend migration | Proprietary SDK | OTel SDK and OTLP |

**What breaks first in practice:** propagation, not backends. Teams deploy Jaeger or Tempo in a day, then spend weeks hunting hops (queues, cron jobs, a legacy service) that drop the header, leaving traces that start in the middle. Tail sampling's buffering is the next surprise: all spans of one trace must reach the same Collector instance, so naive round-robin load balancing silently fragments traces.

## 6. Interview Angles

**[Easy] What is a `trace_id` and why does it matter?**
A globally unique ID assigned at the entry point and propagated through every hop. Stamped on every span and log line, it lets you pull all spans and logs for one request across any number of services.
**Cross-questions to expect:** Span vs trace? Who generates the ID? What changes per hop?
**Trap:** Saying span_id and trace_id are the same; the trace_id is constant, span_id is new per unit of work.

**[Medium] How would you debug a slow API in a microservice architecture?**
Metrics first: find the window and which service's latency or errors rose. Then traces in that window filtered by high latency; the span breakdown names the slow service and operation. Finally logs for that `trace_id` for the specific error. Mitigate before root-causing if a deploy correlates.
**Cross-questions to expect:** What if the trace is incomplete? How do you handle a slow span with no children? Where does sampling hurt?
**Trap:** Starting with logs across all services.

**[Medium] Head-based vs tail-based sampling?**
Head decides at the first service and is cheap but blind to outcome; tail buffers whole traces and keeps errors and slow ones, at the cost of memory and routing complexity. Use tail sampling when rare failures matter, plus a small baseline for normal traffic.
**Cross-questions to expect:** How do you scale a tail sampler? What is the decision wait?
**Trap:** Claiming 1% head sampling will still catch every error.

**[Hard] How does context propagate through Kafka and async workers, and what breaks?**
The producer injects `traceparent` into message headers; the consumer extracts it and starts a span as a child (or uses span links for fan-in/batch consumers, since one batch has many parents). In-process async needs the context object carried explicitly across threads. Breaks happen at proxies stripping headers and at consumers that start a fresh trace.
**Cross-questions to expect:** Child vs link? How do retries appear in a trace? How do you keep trace-ID-aware routing in the Collector tier?
**Trap:** Assuming auto-instrumentation covers queues in every language.

## 7. Takeaways & Connections

- Traces answer "where"; propagation is the hard part, backends are the easy part.
- Instrument once with OpenTelemetry, send OTLP to a Collector, choose backends later.
- Sample: head for cheap baseline, tail for errors and slow requests; budget storage (1% of 10K req/s at 10 KB/trace is about 86 GB/day).
- Link signals by `trace_id` in logs and exemplars on metrics.
- Related: [Observability](01-observability.md), [Chaos Engineering](02-chaos-engineering.md), [Incident Response](06-incident-response.md), [Microservices](../01-distributed-architecture/03-microservices.md), [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).
- Applied in: [Design a Metrics Monitoring System](../../05-hld-problems/03-hard/metrics-monitoring-system.md). Ops depth: [DevOps Observability & SRE](../../../devops/15_Observability_and_SRE/README.md).
