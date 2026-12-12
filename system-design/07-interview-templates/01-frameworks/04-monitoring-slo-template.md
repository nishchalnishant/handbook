---
module: "System Design / Interview Templates"
topic: "Monitoring & SLO Template"
subtopic: "SLI/SLO/SLA, error budgets, golden signals, symptom-based burn-rate alerting, distributed tracing"
prerequisites: ["01-hld-template.md"]
difficulty: "intermediate"
tags: ["system-design", "interview-templates", "slo", "monitoring", "observability", "error-budget"]
status: "unread"
---

# Monitoring & SLO Template

```mermaid
flowchart LR
    A["SLI (measurement)"] --> B["SLO (internal target)"]
    B --> C["Error budget"]
    C --> D["Burn-rate alerts"]
    D --> E["Page on symptoms"]
    B -.->|"stricter than"| F["SLA (contract)"]
```

## 1. The Problem & Intuition

Every HLD interview ends with some version of "How do you monitor this?" or "What happens when this service degrades?" Candidates answer with "Prometheus and Grafana, alert when CPU is high." That answer describes tools, not a reliability strategy, and it creates the exact outcome senior engineers dread: pages at 3 AM for a CPU spike nobody noticed, while a checkout bug that silently drops 2% of payments never fires anything.

The fix is to define reliability in terms users feel (a request is fast and succeeds), set a target, convert the target into a budget you can spend, and alert only when the budget is burning at a rate that matters. Mentioning SLOs and error budgets signals real production experience: junior engineers build things, senior engineers build things and know how to fix them at 3 AM.

## 2. First-Principles Mechanics

### SLI, SLO, SLA

| Term | What it is | Example |
|---|---|---|
| SLI (indicator) | A measurement | "99.2% of page loads finished in under 200 ms today" |
| SLO (objective) | The internal target | "99.9% of page loads under 200 ms over 30 days" |
| SLA (agreement) | The contractual promise, with penalties | "Below 99.5% uptime we refund \$10,000" |

The SLO must be stricter than the SLA (99.9% against 99.5%), giving you a buffer before money changes hands. An SLI is usually a ratio of good events to total events, measured at the user-facing edge.

### Error budgets

The budget is what the SLO allows you to fail. An SLO of 99.9% leaves 0.1% of the window as budget. For a 30-day month that is 0.001 x 43,200 minutes = 43.2 minutes (43.8 minutes if you use an average month of 30.4 days). Budget policy turns it into a decision rule: with budget remaining, ship features and run experiments; with budget exhausted, freeze feature releases and spend the rest of the window on stability.

### The four golden signals

Google's four signals summarize the health of any service edge: latency (how long requests take, tracked separately for successes and failures), traffic (demand, such as requests per second), errors (rate of failing requests, including wrong-content responses), and saturation (how full the service is, such as CPU, memory, connection pool, or queue depth). RED (Rate, Errors, Duration) is the request-oriented subset suited to services; USE (Utilization, Saturation, Errors) fits resources. Latency should be recorded as histograms and read as percentiles (p50, p95, p99), never averages.

### Alerting: symptoms, not causes

Alert on symptoms users feel ("checkout error rate above 1%"), not on causes ("CPU is 80%"). Causes belong on dashboards for diagnosis. Symptom alerts are what make a page worth waking someone.

Burn rate is the speed at which the budget is consumed relative to the even pace that would exhaust it exactly at window end. Burn rate 1 spends exactly the full budget by the end of the month. Burn rate 14.4 spends 2% of a 30-day budget in one hour (1 / 720 hours x 14.4 = 2%), and the whole budget in about 50 hours. Multi-window rules combine a long and a short window so alerts are both significant and still happening.

### Distributed tracing

A request crossing web, auth, inventory, and payment services makes "it took 10 seconds" unanswerable from per-service logs. Tracing propagates a trace ID through every call (OpenTelemetry context headers); each service records spans with start time and duration; a backend such as Jaeger, Grafana Tempo, or Datadog renders a waterfall that shows the slow span (the inventory service took 9.5 s). For depth see [observability](../../04-advanced-topics/02-system-reliability/01-observability.md) and [telemetry and tracing](../../04-advanced-topics/02-system-reliability/03-telemetry-tracing.md).

## 3. Worked Numerical / Trace Example

**Budget for a 99.9% SLO over 30 days.** Total minutes = 30 x 24 x 60 = 43,200. Budget = 0.1% x 43,200 = 43.2 minutes.

**Budget in requests.** At 5,000 requests per second, the month has 5,000 x 2,592,000 s = 12.96 billion requests. A 99.9% success SLO allows 12.96 million failures.

**Burn-rate paging thresholds (30-day window).**

| Burn rate | Budget consumed | Meaning | Action |
|---|---|---|---|
| 1 | 100% in 30 days | Normal pace | None |
| 6 | 5% in 6 hours (6 / 720 x 6 = 5%) | Slow leak | Ticket, review soon |
| 14.4 | 2% in 1 hour | Fast burn | Page now |
| 1,000 | Budget gone in 43.2 min (720 h / 1,000 = 0.72 h) | Total outage | Page, incident |

At burn rate 14, the error rate must be 14 x 0.1% = 1.4%. The classic page rule: error rate above 14.4 x 0.1% = 1.44% over both 1 hour and 5 minutes (the short window confirms it is ongoing).

**Trace example.** Trace `Trace_ID_123`: web 40 ms, auth 20 ms, inventory 9,500 ms, payment 300 ms. The waterfall shows the 10-second total is 95% inventory, so you investigate inventory (a missing index, a lock, a slow dependency) instead of all four services.

**Symptom versus cause.** CPU hits 85% for ten minutes while p99 stays at 120 ms and errors stay at 0.01%: no page (a dashboard annotation at most). Checkout errors reach 3% with CPU at 30% (a bad deploy): page immediately.

## 4. Minimal Code / Config / Execution Pattern

Prometheus alerting rules for a 99.9% SLO (14.4x fast burn with a short confirming window, 6x slow burn):

```yaml
groups:
  - name: checkout-slo
    rules:
      - record: job:http_errors:ratio_rate5m
        expr: sum(rate(http_requests_total{job="checkout",code=~"5.."}[5m])) / sum(rate(http_requests_total{job="checkout"}[5m]))
      - record: job:http_errors:ratio_rate1h
        expr: sum(rate(http_requests_total{job="checkout",code=~"5.."}[1h])) / sum(rate(http_requests_total{job="checkout"}[1h]))
      - record: job:http_errors:ratio_rate6h
        expr: sum(rate(http_requests_total{job="checkout",code=~"5.."}[6h])) / sum(rate(http_requests_total{job="checkout"}[6h]))
      - alert: CheckoutFastBurn
        expr: job:http_errors:ratio_rate1h > (14.4 * 0.001) and job:http_errors:ratio_rate5m > (14.4 * 0.001)
        for: 2m
        labels: {severity: page}
        annotations: {summary: "Checkout burning 2% of monthly budget per hour"}
      - alert: CheckoutSlowBurn
        expr: job:http_errors:ratio_rate6h > (6 * 0.001)
        for: 15m
        labels: {severity: ticket}
```

Budget arithmetic as a check:

```python
slo = 0.999
window_minutes = 30 * 24 * 60
budget_minutes = (1 - slo) * window_minutes          # 43.2
fast_burn_threshold = 14.4 * (1 - slo)               # 0.0144 error ratio
hours_to_exhaust_at_14_4 = 30 * 24 / 14.4            # 50 hours
print(budget_minutes, fast_burn_threshold, hours_to_exhaust_at_14_4)
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Cause-based paging | Pager fatigue; ignored alerts | Alerts on CPU, memory, or raw error counts | Page on user symptoms and budget burn; keep causes on dashboards |
| Average latency | Dashboards look healthy while users complain | Mean hides the tail | Histograms; alert on p99 |
| No budget policy | SLO exists but nothing changes when it is missed | No agreed consequence | Freeze releases when budget is exhausted |
| SLO equals SLA | Penalties paid before engineering reacts | No buffer | SLO stricter than SLA |
| Unmeasured user path | SLI says healthy, users are failing | Measured at the server, not the edge or synthetic probe | Measure at load balancer or client; add synthetic checks |
| Missing traces | "It was slow" with no culprit | No propagated trace ID | OpenTelemetry context propagation, sampled tail-based traces |
| Alert without runbook | Slow incident response | No documented first steps | Attach runbook and dashboard link to every page |
| Metric cardinality blowup | Monitoring system falls over | User ID or URL as a label | Bound label values; use traces or logs for high cardinality |

**What breaks first in practice:** alert quality, not instrumentation. Teams collect thousands of series but page on thresholds that do not correlate with user pain, so engineers learn to ignore the pager and the real incident is acknowledged late. Burn-rate alerts on a few user-facing SLIs fix this.

## 6. Interview Angles

**[Easy] What are SLI, SLO, and SLA, and how do they relate?**
SLI is the measurement, SLO the internal target for it, SLA the contractual promise with penalties. The SLO must be stricter than the SLA so you notice and fix problems before owing money.
**Cross-questions to expect:** "Give an SLI for a search service." "Who sets the SLO?"
**Trap:** Using SLO and SLA interchangeably.

**[Medium] Define an error budget and explain how it changes team behavior.**
A 99.9% monthly SLO allows 43.2 minutes of failure. With budget left, the team ships and experiments; when exhausted, features freeze until reliability work restores margin. It converts the dev-versus-ops argument into a shared number.
**Cross-questions to expect:** "What if the budget is never used?" (the SLO may be too tight; take more risk) "Do planned maintenance windows count?"
**Trap:** Treating the budget as a target to hit rather than a limit to stay within.

**[Hard] Design alerting for a payments API with a 99.9% SLO that avoids pager fatigue yet catches fast outages.**
Define the SLI as the ratio of non-5xx, under-latency-threshold responses at the load balancer. Use multi-window burn-rate alerts: page at 14.4x over 1 hour confirmed by 5 minutes (2% of budget per hour), open a ticket at 6x over 6 hours (5% of budget; Google's workbook pages here too, so choose one policy and apply it consistently), ticket at 1x over 3 days. Cause metrics (CPU, queue depth, connection pool) are dashboard-only, used for diagnosis. Add tracing to find the slow span and a runbook per alert.
**Cross-questions to expect:** "Why two windows?" (long window for significance, short for recovery detection) "How do you alert at low traffic?" (burn-rate alerts misfire with few requests; add synthetic probes or a minimum-request guard) "How do you set the threshold?"
**Trap:** Alerting on raw error count, which pages on traffic growth and misses slow burns.

**[Medium] A user says a purchase took 10 seconds across four services. How do you find the cause?**
Look up the trace by ID, read the waterfall, find the span that dominates (for example inventory at 9.5 s), then drill into that service's metrics and logs.
**Cross-questions to expect:** "Sampling strategy?" "How do you propagate context across a queue?"
**Trap:** Checking each service's average latency in isolation.

## 7. Takeaways & Connections

- Define reliability as an SLI users feel, set an SLO tighter than the SLA, and manage an error budget with a release-freeze policy.
- Watch the four golden signals (latency, traffic, errors, saturation); read latency as percentiles.
- Page on symptoms and budget burn; keep causes on dashboards.
- Use traces to localize latency across services.
- Closing line: "We use the four golden signals, an internal 99.9% SLO giving a 43-minute monthly budget, and PagerDuty alerts on symptoms such as user error rates rather than causes such as CPU, to avoid alert fatigue."
- Related: [HLD framework](01-hld-template.md), [API design template](03-api-design-template.md), [staff signal convention](05-staff-signal-convention.md), [observability](../../04-advanced-topics/02-system-reliability/01-observability.md), [incident response](../../04-advanced-topics/02-system-reliability/06-incident-response.md), [deployment safety](../../04-advanced-topics/02-system-reliability/04-deployment-safety.md), [circuit breaker](../../02-building-blocks/02-performance/03-circuit-breaker.md).
