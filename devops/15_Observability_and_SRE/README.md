---
module: "DevOps"
topic: "Observability and SRE"
subtopic: "Module overview"
prerequisites: ["../14_DevSecOps/README.md"]
difficulty: "advanced"
tags: [observability, prometheus, grafana, tracing, incident-response, slo, chaos, opentelemetry]
status: "unread"
---

# Observability and SRE

Observability means diagnosing novel, never-before-seen failure modes directly from telemetry (`Metrics`, `Logs`, `Traces`) without deploying extra print statements mid-outage. Site Reliability Engineering (**SRE**) pairs that telemetry with quantitative reliability contracts (**SLIs**, **SLOs**, **Error Budgets**) and **multi-window burn-rate alerts** so teams eliminate midnight alert fatigue while reserving paging strictly for user-facing budget threats.

```mermaid
flowchart LR
    APP["Services (OTel SDK + traceparent)"] --> COL["OpenTelemetry Collector"]
    COL -->|"Counters & Histograms"| PROM["Prometheus + Exemplars"]
    COL -->|"Structured JSON + trace_id"| LOG["Loki / Elasticsearch"]
    COL -->|"Tail-Sampled Spans"| TRC["Tempo / Jaeger"]
    PROM -->|"Multi-Window Burn Rate"| AM["Alertmanager -> PagerDuty"]
    PROM --> GRAF["Grafana (RED / USE + Drilldown)"]
    TRC --> GRAF
    LOG --> GRAF
```

## 1. The Problem & Intuition

At 2:00 AM when checkout breaks, two failure patterns destroy MTTR:
1. **Broken alert hygiene:** Alerting raw symptoms like `"CPU > 80%"` or `"Error rate > 1% for 1m"` either wakes engineers at 3 AM for harmless 90-second restarts or misses slow `0.3%` burns that quietly breach monthly SLAs!
2. **Siloed telemetry without correlation:** Metrics tell you *which service* spiked, traces show *which downstream call* stalled on one slow request, and structured JSON logs carry *exact SQL/user errors*. Without **`trace_id` propagation** and **Prometheus Exemplars**, engineers waste the first hour SSH-grepping disparate timestamps across hosts.

## 2. First-Principles Mechanics

- **Three Pillars + Correlation (`traceparent` & `Exemplars`):**
  - **Metrics** (cheap numeric aggregations: **Counters**, **Gauges**, **Histograms** — compute fleet p99 properly via `histogram_quantile()` across servers, never average client summaries!): answer *"what is breaking and how fast?"*
  - **Traces** (`W3C traceparent` HTTP header across spans): trace one slow/failing request across 8 microservices cleanly.
  - **Logs** (`structured JSON` carrying `trace_id`, `service`, `error_code`): pinpoint exact failure context once narrowed down.
- **RED vs. USE Frameworks:** Monitor user-facing services via **RED** (**R**ate, **E**rrors, **D**uration latency percentiles), and underlying infrastructure (`CPU`, `disk`, `NIC`, `memory`) via **USE** (**U**tilization, **S**aturation queue length, **E**rrors).
- **SLIs, SLOs, SLAs & Multi-Window Burn Rates:** An **SLI** measures reliability (`successful / total HTTP requests < 500 ms`); the **SLO** sets internal engineering target (`99.9%` over 30 rolling days); the **Error Budget** (`1 - SLO = 0.1%`) defines permissible unreliability before freezing risky features (`SLA` is the stricter external legal contract). Rather than static threshold paging, **multi-window burn-rate alerting** catches both fast spikes (`14.4x` budget burn consuming 2% in 1h) and slow leaks cleanly using paired long + short windows so transient blips auto-clear silently!
- **Prometheus Cardinality Guard:** Prometheus creates a new TSDB time series for *every unique label permutation*. Inserting `user_id`, `request_id`, or unbounded raw URLs as metric labels explodes cardinality $\to$ OOMKills Prometheus cleanly! Keep labels strictly low-cardinality (`service`, `env`, `status_class`, `route_template`).

| Metric / Signal | Correct Pattern | Cardinality / Math Trap | Production Standard |
|---|---|---|---|
| **Percentiles (p99)** | PromQL **`histogram_quantile(0.99, sum by (le) (rate(...[5m])))`** | Averaging Summary `p99` across 20 pods is mathematically wrong | Histograms aggregated server-side + native sparse histograms |
| **Labels** | `route="/api/v1/orders/:id"`, `status="5xx"` | Putting `user_id` or raw `/orders/91823` in label | Strictly bounded enums `< 100` cardinality per label |
| **Paging Trigger** | Paired short + long window **Burn Rate** (`1h` + `5m`) | Raw `"error > 1% for 2m"` pages constantly on noise | Page only when burn threatens monthly **Error Budget** |
| **Trace Sampling** | Always-on head/tail sampling keeping `100%` of errors & high-latency | Storing 100% of `200 OK` health checks bankrupts tracing DB | Head sample `1–5%` baseline + **tail sample 100% of 5xx & >500ms** |

## 3. Worked Numerical / Trace Example

Compute exact **30-day SLO Error Budget & Multi-Window Burn-Rate Paging Thresholds**:
Suppose `checkout-api` handles **10,000 req/min (`432,000,000 req / 30d`)** with an availability **SLO of `99.9%` (`0.999`)**:
1. **30-day Error Budget:**
   - Time equivalent: $0.001 \times 30 \times 24 \times 60 = \mathbf{43.2\text{ minutes}}$ of total outage (or `432,000` failed requests over 30 days).
2. **Multi-Window Critical Page (`burn rate = 14.4x`, exhausting 2% of the entire monthly budget within 1 hour):**
   - Sustainable failure baseline: $1 - 0.999 = 0.001$ (`0.1%`).
   - Critical burn error threshold: $14.4 \times 0.001 = \mathbf{0.0144\ (1.44\%)}$ error rate sustained across **both `1h` AND `5m`** sliding windows!
   - Why require *both* windows? If `error_rate(1h) > 1.44%` drops back to `0%` after outage mitigation at minute 10, the `5m` window recovers to `0%` immediately, **auto-resolving the PagerDuty incident in 5 minutes** instead of re-alerting for the next 50 minutes!

## 4. Minimal Configuration Pattern

Prometheus recording rules + Google SRE multi-window burn-rate alerts:

```yaml
groups:
  - name: checkout_slo_rules
    rules:
      - record: checkout:http_error_ratio:rate5m
        expr: |
          sum(rate(http_requests_total{service="checkout",status=~"5.."}[5m]))
          /
          sum(rate(http_requests_total{service="checkout"}[5m]))

      - record: checkout:http_error_ratio:rate1h
        expr: |
          sum(rate(http_requests_total{service="checkout",status=~"5.."}[1h]))
          /
          sum(rate(http_requests_total{service="checkout"}[1h]))

      # Page: burning 14.4x monthly 99.9% budget (~2% consumed within 1 hour)
      - alert: CheckoutErrorBudgetBurnCritical
        expr: |
          checkout:http_error_ratio:rate1h > (14.4 * 0.001)
          and
          checkout:http_error_ratio:rate5m > (14.4 * 0.001)
        for: 2m
        labels:
          severity: page
        annotations:
          summary: "Checkout burning error budget at 14.4x rate (SLO 99.9%)"
```

Structured OTel-correlated logging pattern (`ast.parse`-clean):

```python
import json
import logging

def emit_structured_log(logger: logging.Logger, event: str, trace_id: str, **fields: object) -> None:
    payload = {"event": event, "trace_id": trace_id, **fields}
    logger.info(json.dumps(payload))
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Prometheus OOMKills / TSDB stalls** | Grafana queries time out; Prometheus restarts repeatedly | High-cardinality labels (`user_id`, request IP, UUID path) exploded active series | Drop unbounded labels via `metric_relabel_configs`; enforce template routes (`/users/:id`) |
| **Broken distributed trace spans** | Jaeger/Tempo splits one user request into 5 disconnected root traces | Upstream HTTP/Kafka wrapper stripped `traceparent` / `tracestate` context headers | Standardize W3C `traceparent` injection across all HTTP clients and Kafka headers |
| **"Green metrics, dead endpoint" (`0` traffic)** | Rate division yields `NaN`, alerts stay silent during full DNS outage | Upstream gateway dropped traffic before reaching Prometheus-scraped pods | Pair SLO burn alerts with external **Blackbox / synthetic probes** watching from outside VPC |
| **Alert fatigue / Pager burnout** | Engineers auto-archive 200 `#alerts` Slack messages daily | Cause-based paging (`disk 75%`, `CPU 85%`) instead of user-impact SLOs | Delete non-actionable pages; route causes to tickets (`warning`), page strictly on SLO impact |
| **Misleading averaged latency** | Team celebrates `avg(latency) = 45 ms` while users hit `8s` stalls | Averaging client summaries or `avg()` blurs bimodal tail behavior | Track **p95/p99** via PromQL `histogram_quantile()` + attach Exemplars |

*What breaks first in practice:* **Metric label cardinality explosion** (one engineer adds `user_id` or unbounded `path` label to `http_requests_total`, spawning 10 million series overnight and crashing the cluster Prometheus TSDB).

## 6. Interview Angles

- **[Easy]** Contrast Monitoring vs Observability, and RED vs USE metrics cleanly.
  - *Answer:* **Monitoring** evaluates pre-defined known health dashboards/thresholds (`"is CPU > 90%?"`); **Observability** instruments rich correlated telemetry (`metrics`, `logs`, `traces`, `high-dim events`) so you can debug *unanticipated failure combinations* live without shipping debug builds. Use **RED** (`Rate, Errors, Duration`) for request-handling microservices and **USE** (`Utilization, Saturation, Errors`) for kernel/node resources.
- **[Medium]** Explain why multi-window, multi-burn-rate SLO alerting dominates static thresholds (`error_rate > 1%`).
  - *Answer:* Static error-rate alerts miss slow silent outages (`0.4%` error rate all week wipes out a `99.9%` monthly budget without firing) yet spam pages on harmless 60-second restarts. **Multi-window burn rates** check normalized error-budget consumption velocity across paired short+long windows (`5m` + `1h` for pages, `30m` + `6h` for tickets) — achieving **100% precision on real budget loss** and fast auto-resolution the moment a bad deploy rolls back.
- **[Hard]** Prometheus memory surged `4x` overnight and queries are timing out across dashboards, while traffic stayed normal. Walk through your exact investigation and containment.
  - *Answer:* Sudden memory spikes under flat QPS indicate a **metric cardinality explosion**. Inspect Prometheus TSDB Status (`/api/v1/status/tsdb` $\to$ `seriesCountByMetricName` and `labelValueCountByLabelName`) to pinpoint which newly deployed metric or label exploded (e.g., raw path `/orders/abc-123` instead of normalized `/orders/:id`). Contain immediately via `metric_relabel_configs` (`action: labeldrop` or drop rule on offending exporter) and reload Prometheus (`/-/reload`), restoring query headroom before patching the upstream SDK instrumentation.
- **Cross-questions to expect:** Why can't you average `p99` Summary metrics across 10 replicas? How does **Error Budget policy** turn reliability disagreements between PM and SRE into objective engineering decisions?
- **Trap:** Assuming `rate(http_requests_total{status=~"5.."}[5m]) / rate(...[5m])` alerts when traffic hits **`0 RPS`** during a complete DNS outage (`0 / 0 = NaN`, so `> 0.014` evaluates false!) — always back up internal ratios with external **synthetic uptime probes** and `up == 0` checks.

## 7. Takeaways & Connections

- Instrument once via **OpenTelemetry** propagating `traceparent` everywhere, correlate **Logs + Traces + Metrics (`Exemplars`)**, and guard Prometheus TSDB fiercely against high-cardinality labels.
- Alert on **user-impact SLO Burn Rates** (`multi-window`) backed by external synthetic blackbox checks so `0 RPS` blackouts cannot hide behind `0/0 = NaN`.
- **Deepen:** [Prometheus & Alerting](notes/prometheus-and-alerting.md) · [Distributed tracing & OTel](notes/distributed-tracing.md) · [Chaos engineering](notes/chaos-engineering.md) · [Incident management](notes/incident-management.md) · [Troubleshooting guide](notes/troubleshooting_guide.md) · [Interview Q&A](interview.md)
- **Next module:** [16 — Platform Engineering and FinOps](../16_Platform_Engineering_and_FinOps/README.md)
