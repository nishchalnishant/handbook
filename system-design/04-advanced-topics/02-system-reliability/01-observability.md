---
module: "System Design / Advanced Topics"
topic: "Observability: Metrics, Logs, SLOs and Alerting"
subtopic: "RED and USE methods, metric types and cardinality, structured logs, SLI/SLO/SLA, error budgets, burn-rate alerts"
prerequisites: ["../01-distributed-architecture/03-microservices.md"]
difficulty: "intermediate"
tags: ["observability", "metrics", "logging", "slo", "error-budget", "alerting", "reliability"]
status: "unread"
---

# Observability: Metrics, Logs, SLOs and Alerting

```mermaid
flowchart LR
    A["Alert (SLO burn rate)"] --> B["Metrics (RED / USE): which service?"]
    B --> C["Traces: which hop?"]
    C --> D["Logs (by trace_id): which error?"]
    D --> E["Mitigate, then fix"]
```

## 1. The Problem & Intuition

At 3 AM a pager fires and the only fact you have is "users see errors". A distributed system answers three different questions with three different tools. Metrics tell you **what** is broken and how badly, because they are cheap aggregated numbers you can graph and alert on. Traces tell you **where** in the call chain the time or the error lives. Logs tell you **why**, because they hold the specific event with its payload and stack trace. A team that has only one of the three debugs by guesswork: metrics alone say "payments is slow" with no hint why, and grepping logs across 100 services without a correlation key is a needle hunt.

The second half of the problem is deciding *when to wake a human*. Alerting on "CPU > 80%" pages people for things users never notice, and alerting on "error rate > 1%" fires either after the damage is done or on every blip. The fix is to define reliability as a number users care about (the SLO), treat the allowed failure as a budget, and alert on how fast that budget burns. This lesson covers metrics, logs, SLO math and alerting. Distributed tracing and OpenTelemetry have their own lesson: [Distributed Tracing & Telemetry](03-telemetry-tracing.md).

Observability is a design constraint, not an add-on: every RPC emits a span, every background job emits a metric, every error emits a structured log carrying a correlation ID, and SLOs are set before launch.

## 2. First-Principles Mechanics

### Metrics: RED for services, USE for resources

A metric is one number sampled over time, for example `http_requests_total{service="payments", status="500"}` reading 42 at 14:02 and 87 at 14:03. Two checklists tell you what to instrument.

| Method | Applies to | Signals |
|---|---|---|
| **RED** | Every request-serving service | **R**ate (req/s), **E**rrors (5xx / total), **D**uration (latency distribution: p50/p99/p999) |
| **USE** | Every resource (CPU, disk, NIC, thread pool, connection pool) | **U**tilization (% time busy), **S**aturation (work queued), **E**rrors (failed operations) |

Use percentiles, not the mean. If 99% of requests take 10 ms and 1% take 10 s, the mean is 0.99 x 10 + 0.01 x 10,000 = 109.9 ms, which looks healthy, yet at 10K req/s that is 100 users every second with a broken experience. Saturation is the leading indicator of an outage (a run queue greater than zero means latency is about to climb); utilization lags. A resource at 100% utilization is by definition saturated.

| Metric type | Behavior | Example |
|---|---|---|
| Counter | Only increases (rate it with `rate()`) | `requests_total` |
| Gauge | Goes up and down | `active_connections`, `memory_used_bytes` |
| Histogram | Counts observations per bucket | `request_duration_seconds_bucket` |
| Summary | Client-side pre-computed quantiles | `request_duration_p99` |

Prefer histograms: bucket counts can be summed across instances and then turned into a quantile with `histogram_quantile(0.99, sum by (le) (rate(..._bucket[5m])))`, whereas pre-computed summary quantiles cannot be aggregated (the average of p99s is not the p99). The price is resolution: the quantile is interpolated inside a bucket, so put bucket boundaries around your SLO threshold (a 300 ms SLO needs a bucket edge at 0.3). Attach **exemplars** (a sampled `trace_id` stored next to a bucket count) so a spike on a latency graph links to one representative trace, see [Distributed Tracing](03-telemetry-tracing.md).

**Cardinality trap.** Each unique label combination is a separate time series held in memory by Prometheus, and the series count is the *product* of label cardinalities. A histogram with 9 buckets plus `_sum` and `_count` is 11 series per label set, so 20 services x 10 methods x 8 status codes x 11 = 17,600 series is fine, but adding `user_id` with 1M values turns it into 17.6 billion. At roughly 3 KB of head memory per active series that is the difference between 53 MB and tens of terabytes. Hosted vendors bill by series, so the same mistake shows up as an invoice instead of an OOM. Putting `user_id` or `order_id` in labels creates millions of series and OOMs the server. Keep labels low-cardinality (service, method, status code, region) and send high-cardinality identifiers to logs and traces, which are built for them.

### Structured logs

Logs are immutable event records. Free text like `Payment failed for user 42` forces regexes; JSON makes each field queryable and joinable. Always include `trace_id` (the key linking a log line to its trace), `service` and `version`, `level`, and a UTC ISO-8601 timestamp. Levels in production: ERROR (broken, needs attention), WARN (degraded, may become an error), INFO (significant business events such as order placed), DEBUG (off in production). The aggregation pipeline is typically `service -> shipper (Fluentd/Filebeat) -> Kafka -> stream processing (Flink/Spark) -> Elasticsearch/Loki plus S3 -> Kibana/Grafana`; the ELK stack (Elasticsearch to store and search, Logstash to parse, Kibana to explore) is the most common bundle. Kafka in the middle buffers bursts so a log spike does not overwhelm storage or drop lines. The design decisions are collection (agent such as Fluentd or Filebeat versus direct SDK), retention tiers (hot about 7 days on SSD, warm about 30 days, cold in S3 for years), and sampling (keep all ERROR lines, sample high-volume INFO). Kinds of logs differ in retention needs: application, access, error, and audit logs (audit often has legal retention).

### SLI, SLO, SLA and the error budget

| Term | Meaning | Example |
|---|---|---|
| **SLI** | A measured indicator of user-visible behavior | Fraction of requests with latency < 300 ms |
| **SLO** | Internal target for the SLI | SLI >= 99.9% over 30 days |
| **SLA** | Contract with penalties, set looser than the SLO so there is a buffer | 99.5% uptime or a credit |
| **Error budget** | 1 - SLO: failure you may spend | 0.1% of 43,200 min = 43.2 min/month |

Good SLIs: availability (`successful / total`), latency (`under_threshold / total`), and correctness (`valid_responses / total`, for data pipelines). Pick thresholds from measured behavior, not aspiration; a 99.99% SLO on a service that runs at 99.5% is fiction. The budget turns "be reliable" into a ship-or-fix rule: healthy budget means ship aggressively, nearly exhausted budget means freeze launches and do reliability work (and pause [chaos experiments](02-chaos-engineering.md), which spend the same budget).

### Burn-rate alerting

A static threshold either fires after the budget is gone or fires on noise. Burn rate is the speed of consumption relative to the allowed rate: burn rate = observed error rate / (1 - SLO). At 1x you exactly exhaust the budget at the end of the window. Page when a *long* window proves the burn is sustained **and** a *short* window (conventionally 1/12 of the long one) proves it is still happening, which stops the alert from firing for an hour after the problem is fixed. The thresholds below come from the Google SRE Workbook: pick the budget fraction you are willing to lose before a human is told (2% in an hour, 5% in six hours, 10% in three days) and the burn rate follows as fraction x window of the SLO period / window, e.g. 0.02 x 720 h / 1 h = 14.4.

| Burn rate | Budget used | Time to exhaust 30-day budget | Action |
|---|---|---|---|
| 14.4x | 2% in 1 h (14.4 x 1 / 720) | 30 d / 14.4 = ~50 h | Page now (1 h long window, 5 min short window) |
| 6x | 5% in 6 h (6 x 6 / 720) | 5 days | Page (6 h long, 30 min short) |
| 1x | 10% in 3 d (1 x 72 / 720) | 30 days | Ticket (3 d long, 6 h short) |

Google's **four golden signals** are the same idea in a single list: latency (track P50, P95, P99, and separate successful from failed requests), traffic (requests per second), errors (5xx rate), and saturation (how full CPU, memory, disk, or a queue is). RED covers the first three for a service; USE supplies saturation for resources. A traced request makes the "where" concrete, for example gateway 5 ms, auth 10 ms, payment 50 ms, DB 20 ms for 85 ms total, so the payment hop is the thing to look at.

### What makes a good alert

Actionable (if nothing can be done at 3 AM, do not page), symptomatic (alert on users seeing errors, not on "CPU is high"), and quiet (alert fatigue means on-call ignores the pager and your observability is broken). Give every page a severity (critical pages, warning tickets, info dashboards only) and a linked runbook that says what to check and how to mitigate. Anti-patterns: utilization-threshold paging, alerting on every handled exception, and one threshold for both peak and trough traffic.

## 3. Worked Numerical / Trace Example

**Budget arithmetic.** A 99.9% availability SLO over 30 days (43,200 min) gives 0.001 x 43,200 = 43.2 min. Tightening it shrinks the budget fast:

| SLO | Budget / 30 days | Budget / year |
|---|---|---|
| 99% | 432 min (7.2 h) | 3.65 days |
| 99.9% | 43.2 min | 8.76 h |
| 99.95% | 21.6 min | 4.38 h |
| 99.99% | 4.32 min | 52.6 min |

**Spending it.** Day 10 incident: 15 min down, remaining 43.2 - 15 = 28.2 min. Day 15 incident: 30 min, remaining 28.2 - 30 = -1.8 min, so the budget is exhausted and launches freeze until the window recovers.

**SLI calculation.** Of 1,000,000 requests, 999,100 succeed: SLI = 999,100 / 1,000,000 = 99.91%, which meets the 99.9% SLO (error rate 0.09% against 0.1% allowed, a burn rate of 0.9x).

**Burn-rate trace.** At 99.9%, allowed error rate is 0.1%. A bad deploy raises errors to 3% for 12 minutes. Burn rate = 3% / 0.1% = 30x. The incident consumes 12 min x 3% = 0.36 full-outage-equivalent minutes, 0.36 / 43.2 = 0.83% of the monthly budget. Now apply the two-window rule (14.4x means a 1.44% error rate):

- The 5-minute window crosses 1.44% within about a minute, so the short condition is true.
- The 1-hour window averages 3% x 12 / 60 = 0.6% at minute 12, which is below 1.44%, so the long condition is false and nothing pages. The long window crosses 1.44% only after 3% x t / 60 > 1.44%, i.e. t > 28.8 minutes of sustained burn.
- The slower rule (6x = 0.6%, 6 h long window) would need 72 minutes.

This is the intended behavior: a 12-minute blip costing 0.83% of the budget should not wake anyone, while the same 3% sustained for 29 minutes (about 2% of budget, the number the rule was derived from) pages. If a 3% regression must be caught in under 10 minutes, that is the job of canary analysis against a control ([Deployment Safety](04-deployment-safety.md)), not of the budget alert.

## 4. Minimal Code / Config / Execution Pattern

Instrument RED with a Prometheus client (histogram, low-cardinality labels):

```python
import time
from prometheus_client import Counter, Histogram, start_http_server

REQUESTS = Counter("http_requests_total", "Requests", ["service", "method", "status"])
LATENCY = Histogram(
    "http_request_duration_seconds",
    "Request latency",
    ["service", "method"],
    buckets=(0.01, 0.05, 0.1, 0.3, 0.5, 1, 2.5, 5, 10),
)

def handle(method: str, fn):
    start = time.perf_counter()
    status = "200"
    try:
        return fn()
    except Exception:
        status = "500"
        raise
    finally:
        LATENCY.labels("payments", method).observe(time.perf_counter() - start)
        REQUESTS.labels("payments", method, status).inc()

if __name__ == "__main__":
    start_http_server(9100)  # exposes /metrics
```

Structured log with the correlation key:

```python
import json, logging, sys

logger = logging.getLogger("payments")
logger.addHandler(logging.StreamHandler(sys.stdout))

def log_event(level: int, event: str, trace_id: str, **fields):
    logger.log(level, json.dumps({"event": event, "trace_id": trace_id,
                                  "service": "payments", "version": "2.3.1", **fields}))

log_event(logging.ERROR, "payment_failed", "abc123", error_code="TIMEOUT", duration_ms=5000)
```

Multi-window, multi-burn-rate alert for a 99.9% SLO (Prometheus rules):

```yaml
groups:
  - name: slo-burn
    rules:
      - alert: HighErrorBudgetBurn
        expr: |
          (sum(rate(http_requests_total{status=~"5.."}[1h])) / sum(rate(http_requests_total[1h])) > 14.4 * 0.001)
          and
          (sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m])) > 14.4 * 0.001)
        for: 2m
        labels: {severity: page}
        annotations: {summary: "Burning 2% of the monthly budget per hour"}
      - alert: SlowErrorBudgetBurn
        expr: |
          (sum(rate(http_requests_total{status=~"5.."}[6h])) / sum(rate(http_requests_total[6h])) > 6 * 0.001)
          and
          (sum(rate(http_requests_total{status=~"5.."}[30m])) / sum(rate(http_requests_total[30m])) > 6 * 0.001)
        for: 5m
        labels: {severity: page}
        annotations: {summary: "Burning 5% of the monthly budget per 6 hours"}
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Cardinality explosion | Prometheus OOM, slow queries | `user_id`/`order_id` in metric labels | Move IDs to logs/traces; allow-list label keys |
| Mean-latency blindness | Dashboards green, users complain | Averages hide the tail | Alert on p99/p999 from histograms |
| Alert fatigue | On-call ignores pages | Cause-based or static-threshold alerts | Symptom-based SLO burn-rate alerts; delete non-actionable alerts |
| Uncorrelated logs | Cannot follow one request across services | No `trace_id` in log lines | Inject trace context into the logger |
| Unaggregatable quantiles | Fleet p99 is wrong | Using client-side summaries | Use histograms and compute quantiles server-side |
| Low-traffic false positives | One failed request pages (1 of 20 = 5% error) | Burn rate on tiny denominators | Minimum request count in the rule, or synthetic probes to raise volume |
| Fiction SLO | Budget always blown or never used | Target set aspirationally | Set from measured p50-p75 behavior, review quarterly |
| Monitor shares fate with system | Dashboards die during the outage | Observability stack on same infra | Isolate the monitoring plane; see [Blast Radius Isolation](05-blast-radius-isolation.md) |

**What breaks first in practice:** not the tooling but the signal quality. Teams ship dashboards before SLOs, accumulate hundreds of cause-based alerts, and then discover during the first real incident that nobody trusts the pager and logs lack a correlation ID. Prometheus cardinality is the second casualty: one well-meaning `user_id` label takes the monitoring system down at exactly the moment you need it. Cost is the third: 100% trace and DEBUG-log retention is unaffordable, so sampling and retention tiers must be designed up front.

## 6. Interview Angles

**[Easy] What is the difference between an SLO and an SLA?**
An SLO is an internal engineering target for an SLI (99.9% availability). An SLA is a customer-facing contract with penalties, deliberately set looser (say 99.5%) so the team has a buffer before owing credits. SLOs drive team behavior; SLAs drive money.
**Cross-questions to expect:** What is an SLI for a batch pipeline? How do you pick the threshold? What is the error budget?
**Trap:** Treating them as synonyms, or setting the SLA tighter than the SLO.

**[Medium] Walk me through debugging a sudden spike in 500 errors.**
Start from RED metrics: which service has the raised error rate and since when. Check what changed (deploy, config, flag). Open a trace of a failing request to find the hop returning the error, then pull structured logs for that `trace_id` for the message and stack trace. If a deploy correlates, roll back first and diagnose afterwards (see [Incident Response](06-incident-response.md)).
**Cross-questions to expect:** What if there is no trace? What if the error rate is 1% but latency is fine? How would you have detected it sooner?
**Trap:** Diving into logs before bounding the blast radius with metrics.

**[Medium] Why not put `user_id` as a Prometheus label?**
Each label value creates a new time series stored in memory; millions of users mean millions of series and an OOM. High-cardinality data belongs in logs and traces; metric labels stay at service, method, status, region.
**Cross-questions to expect:** How do you find the top offending user then? What are exemplars? What is the cost model of each pillar?
**Trap:** Saying "add more RAM".

**[Hard] Your team ships a feature and burns 20% of the monthly error budget in one day. What now?**
Halt launches, identify whether it was rollout, config, or capacity, and roll back or fix the cause. Compute burn rate to see how long the remaining 80% lasts at the current rate. If the budget drops below the policy threshold (say 50%), shift priorities to reliability until it recovers. Add a detection or auto-rollback item so the next regression is caught at 1-2% burn.
**Cross-questions to expect:** Who decides to freeze? How do you handle SLOs for a dependency you do not own? Why two windows in the alert?
**Trap:** Blaming the feature owner instead of fixing the missing canary or alert.

## 7. Takeaways & Connections

- Metrics say what, traces say where, logs say why; the `trace_id` ties them together.
- RED for services, USE for resources; percentiles over means; histograms over summaries; never high-cardinality labels.
- SLO defines the target, the error budget makes it a ship-or-fix decision, burn-rate alerts with two windows make it pageable.
- Alert on symptoms users feel, never on causes alone.
- Next: [Chaos Engineering](02-chaos-engineering.md), [Distributed Tracing & Telemetry](03-telemetry-tracing.md), [Deployment Safety](04-deployment-safety.md), [Incident Response](06-incident-response.md).
- Applied in: [Design a Metrics Monitoring System](../../05-hld-problems/03-hard/metrics-monitoring-system.md). Operational depth: [DevOps Observability & SRE](../../../devops/15_Observability_and_SRE/README.md). Numbers: [numbers-to-know](../../08-reference/numbers-to-know.md).
