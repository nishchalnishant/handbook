---
module: "System Design / Advanced Topics"
topic: "Deployment Safety and Progressive Delivery"
subtopic: "Deploy vs release, canary, blue-green, expand-contract migrations, feature flags, shadow traffic, automated rollback"
prerequisites: ["01-observability.md"]
difficulty: "advanced"
tags: ["deployment", "canary", "blue-green", "feature-flags", "shadow-traffic", "migrations", "rollback", "reliability"]
status: "unread"
---

# Deployment Safety and Progressive Delivery

```mermaid
flowchart LR
    D["Deploy (code on prod infra)"] --> R["Release (serving traffic)"]
    R --> M["Measure vs control group"]
    M -->|"Healthy"| P["Promote"]
    M -->|"Regression"| B["Auto rollback"]
```

## 1. The Problem & Intuition

Most outages are caused by a change. Traditional deployment fuses two events: the moment the new binary starts is the moment it serves every user. A bad build, a bad config, or a bad migration then hits 100% of traffic at once, and the redundancy you paid for makes it worse, because every identical replica receives the same bug. Rollback by a human who must first notice a dashboard turns minutes of damage into tens of minutes.

The most useful distinction in this topic: **deploy** means new code runs on production infrastructure; **release** means that code serves user traffic. Every technique below pulls them apart so the blast radius of a bad change is a choice, not an accident. Every deploy is a hypothesis; these techniques make it cheap to test and cheap to abandon. A staff engineer is judged less on the mechanism than on naming the *signal* that triggers rollback and the *time budget* to act on it.

## 2. First-Principles Mechanics

### Canary releases

Route a small fraction of traffic to the new version, compare against the old, and promote or abort.

```mermaid
flowchart LR
    LB["Load Balancer"] -->|"95%"| V1["v1 stable (19 instances)"]
    LB -->|"5%"| V2["v2 canary (1 instance)"]
    V1 --> M[("Metrics")]
    V2 --> M
    M --> D{"Error rate, p99 latency, business KPI"}
    D -->|"Within budget"| PROMOTE["Shift 5% to 25% to 50% to 100%"]
    D -->|"Regression"| ABORT["Route 100% back to v1"]
```

| Stage | Traffic | Soak | Catches |
|---|---|---|---|
| 1 | 1% | 15 min | Crash loops, startup failures, obvious 5xx |
| 2 | 5% | 30 min | Error-rate and latency regressions |
| 3 | 25% | 1 h | Resource leaks, GC pressure, connection-pool exhaustion |
| 4 | 50% | 2 h | Capacity and downstream saturation |
| 5 | 100% | -- | -- |

**Compare against a concurrent control group** of old-version instances receiving traffic at the same moment, never against historical baselines, because traffic shifts by hour and day; otherwise the analysis pages you every Monday morning. A canary is a *statistical test*: 1% traffic catches a bug affecting 100% of requests almost instantly but lacks power for one affecting 0.1%. Decide up front which class of bug you are hunting; for rare-but-severe bugs use shadow traffic.

### Blue-green deployment

Two complete production environments: blue serves, green is idle and receives the new version. Smoke-test green, flip the router (DNS, LB target group) to release, flip back to roll back.

```mermaid
flowchart TD
    U["Users"] --> R{"Router / DNS / LB target group"}
    R -->|"active"| B["BLUE v1 (full capacity)"]
    R -.->|"idle"| G["GREEN v2 (full capacity)"]
    G --> S["Smoke tests before the flip"]
    B --> DB[("Shared Database")]
    G --> DB
```

| | Blue-green | Canary |
|---|---|---|
| Rollback speed | Instant (flip router) | Fast (shift traffic) |
| Cost | 2x infrastructure | about 1.05x |
| Blast radius at release | 100% at once | Gradual |
| Catches gradual regressions | No | Yes |
| Good for | Stateless apps, fast rollback | Risky changes, large fleets |

The trap: blue and green **share a database**. Instant rollback of the application does not roll back a schema migration or rows green already wrote.

### Database migrations: rollback is not symmetric

Code rolls back in seconds; data does not. The **expand-contract (parallel change)** pattern makes each step independently deployable and reversible.

```mermaid
flowchart LR
    E["1. EXPAND: add new nullable column, deploy"] --> W["2. DUAL WRITE: write old and new, backfill history"]
    W --> R["3. MIGRATE READS: read new column, verify parity"]
    R --> C["4. CONTRACT: stop writing old, drop it days later"]
```

Rules: never ship a schema change and the code that depends on it in the same release; additive changes only until old code is fully gone (adding a nullable column is safe, renaming or dropping is not); the gap between expand and contract is **days**, long enough to be sure no old code runs; backfills run in rate-limited batches because one `UPDATE` over 200M rows takes a lock and takes the site down. The migration is reversible only in the window between expand and contract, which is a deliberate design choice.

### Feature flags

A runtime switch that controls whether a code path runs, the cleanest way to separate deploy from release.

| Kind | Purpose | Lifespan | Owner |
|---|---|---|---|
| Release toggle | Ship dark, enable later | Days to weeks; delete after | Engineering |
| Experiment flag | A/B test, percentage rollout | Duration of experiment | Product / DS |
| Ops toggle / kill switch | Disable an expensive feature under load | Permanent | On-call |
| Permission flag | Entitlements, plan tiers | Permanent | Product |

Costs nobody budgets: combinatorial explosion (ten independent flags is 2^10 = 1,024 configurations and you test maybe three), flag debt (give every release toggle an expiry and fail the build when it passes), evaluation must be fast and fail-safe (cache locally, refresh asynchronously, define a default per flag so a flag-service outage cannot become a site outage), and consistency (bucket by a stable hash of user ID so a user's value does not flip mid-session). Flags are branches in production that no compiler checks.

### Shadow traffic (mirroring)

Duplicate real requests to the new version, serve the user from the old, discard the shadow response, and compare offline.

```mermaid
flowchart LR
    U["User Request"] --> P["Proxy / Envoy"]
    P -->|"serve"| V1["v1 (response returned to user)"]
    P -.->|"mirror, async"| V2["v2 (response discarded)"]
    V1 --> C["Comparator"]
    V2 --> C
    C --> R["Diff report: correctness, latency, resource usage"]
```

You get 100% of production traffic (real payloads, real edge cases) with zero user risk; a 1% canary might take a week to see the pathological request that crashes you, shadow sees it in an hour. The shadow path must have no side effects: writes go to a separate database or are no-ops, payments, emails and push notifications are stubbed (a mirrored charge is a real charge), downstream services see 2x load, and non-idempotent downstream calls are the classic footgun (see [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md)). Best for rewrites, major dependency or runtime upgrades, and performance validation.

### Automated rollback: name the signal

If a human must notice a dashboard, the outage is minutes long before anyone acts. Define the trigger in advance.

| Signal | Example threshold | Catches |
|---|---|---|
| Error rate | 5xx > 0.5% over 2 min, vs control | Crashes, unhandled paths |
| Latency | p99 > 1.5x control for 5 min | Leaks, lock contention, N+1 queries |
| Business KPI | Checkout rate drops > 2% | Correct-looking code with wrong behavior |
| Saturation | CPU/memory/connections > 85% | Changes that will not survive peak |

The business KPI row matters most and is most often forgotten: a deploy can be healthy on every technical metric (page renders, returns 200) while nobody can complete a purchase.

## 3. Worked Numerical / Trace Example

**Canary power.** Total traffic 1,000 req/s, canary at 1% = 10 req/s. A bug failing 1 in 1,000 requests yields 0.01 failures/s on the canary. To observe about 10 failures you need 10,000 canary requests = 1,000 s, roughly 17 min. A bug failing 1 in 10,000 needs 100,000 requests, about 2.8 h. Compare: at 25% traffic (250 req/s) the 1-in-1,000 bug yields 10 failures in 40 s. This is why the schedule widens stage by stage, and why rare bugs push you to shadow traffic (100% of 1,000 req/s sees 10 failures in 10 s).

**Cost.** 20-instance fleet. Blue-green: 40 instances during rollout (2x). Canary of 1 extra instance: 21 (1.05x).

**Backfill sizing.** 200M rows in batches of 10,000 = 20,000 batches. With 100 ms pause per batch plus about 200 ms of work, that is 20,000 x 0.3 s = 6,000 s, about 100 min, with short locks instead of one multi-minute table lock.

**Rollout trace with auto-rollback.** 14:00 canary at 1%, control error rate 0.04%, canary 0.05%: pass. 14:15 to 5%: canary p99 410 ms vs control 400 ms: pass. 14:45 to 25%: canary checkout conversion 2.9% vs control 3.1%, a 6.5% relative drop (above the 2% threshold): automatic rollback to 0% at 14:47. The code was healthy technically, yet the KPI signal caught the regression within 2 minutes of the stage being evaluated.

## 4. Minimal Code / Config / Execution Pattern

Argo Rollouts canary with a pause schedule and analysis against a control (see [DevOps GitOps](../../../devops/09_ArgoCD_and_GitOps/README.md) for operating it):

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Rollout
metadata:
  name: checkout
spec:
  replicas: 20
  selector:
    matchLabels: {app: checkout}
  strategy:
    canary:
      steps:
        - setWeight: 1
        - pause: {duration: 15m}
        - setWeight: 5
        - pause: {duration: 30m}
        - setWeight: 25
        - pause: {duration: 1h}
        - setWeight: 50
        - pause: {duration: 2h}
      analysis:
        templates:
          - templateName: error-rate-vs-control
  template:
    metadata:
      labels: {app: checkout}
    spec:
      containers:
        - name: app
          image: registry.example.com/checkout:2.3.1
```

Expand-contract migration steps:

```sql
-- 1. EXPAND (deploy alone; old code ignores it)
ALTER TABLE orders ADD COLUMN currency_code VARCHAR(3) NULL;

-- 2. BACKFILL in rate-limited batches (repeat until 0 rows updated)
UPDATE orders SET currency_code = currency
WHERE id IN (SELECT id FROM orders WHERE currency_code IS NULL LIMIT 10000);

-- 4. CONTRACT (days later, after reads migrated and old code is gone)
ALTER TABLE orders DROP COLUMN currency;
```

Fail-safe flag evaluation (Java, kept as the usage pattern; local evaluation with a per-flag default):

```java
if (flags.isEnabled("new-ranking-algorithm", userId)) {
    return newRanker.rank(candidates);
}
return legacyRanker.rank(candidates);
```

Deterministic bucketing so a user's flag value is stable:

```python
import hashlib

def in_rollout(flag: str, user_id: str, percent: int) -> bool:
    digest = hashlib.sha256(f"{flag}:{user_id}".encode()).hexdigest()
    return int(digest[:8], 16) % 100 < percent
```

### Choosing a strategy

```mermaid
flowchart TD
    A["Change to ship"] --> B{"Changes data format or schema?"}
    B -->|"Yes"| EC["Expand-contract first (schema deploy is not code deploy)"]
    B -->|"No"| C{"Rewrite or risky perf change?"}
    C -->|"Yes"| SH["Shadow traffic, then canary"]
    C -->|"No"| D{"Tolerate 2x infra cost?"}
    D -->|"Yes, need instant rollback"| BG["Blue-green"]
    D -->|"No"| CAN["Canary with automated rollback on error rate, latency and one business KPI"]
    CAN --> F["Wrap behavior change in a kill switch regardless"]
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Underpowered canary | Rare bug reaches 100% | Too little traffic/soak for the bug rate | Size soak from required detection; shadow traffic |
| Historical-baseline comparison | False alarms every Monday | Traffic varies by time | Compare to a concurrent control group |
| Cannot roll back | App rolled back but errors continue | Schema or data already changed | Expand-contract; separate schema deploy |
| Single-step blue-green flip | 100% impact at release | No gradual exposure | Weighted flip or canary first |
| Flag debt | Dead branches, untested combos | Release toggles never removed | Expiry date enforced in CI |
| Flag service outage | Site down with flag backend | Remote evaluation per request | Local cache, async refresh, per-flag default |
| Shadow side effects | Duplicate charges or emails | Mirrored writes not stubbed | Separate DB, stub payments and notifications |
| Technical-only rollback criteria | Healthy metrics, no sales | No business KPI | Include a business metric in the gate |

**What breaks first in practice:** the data layer. Teams have good canary automation for stateless code and then ship a column rename in the same release as the code, discovering that neither rolling back nor rolling forward is clean. The next failure is flags: nobody deletes release toggles, so production accumulates untested configurations.

## 6. Interview Angles

**[Easy] Canary vs blue-green?**
Canary shifts traffic gradually and catches gradual regressions at about 1.05x cost; blue-green runs two full environments and flips, giving instant rollback at 2x cost but 100% exposure at release.
**Cross-questions to expect:** Which for a stateful service? How do you size the canary? What is the shared-database problem?
**Trap:** Saying blue-green is always safer; the flip exposes everyone at once.

**[Medium] How do you ship a schema change safely?**
Expand-contract: add nullable column and deploy; dual-write and backfill in batches; migrate reads and verify parity; stop writing the old column and drop it days later. Never ship schema and dependent code together. The rollback window is the days between expand and contract.
**Cross-questions to expect:** How do you backfill 200M rows? What if the new column needs NOT NULL? How does this work with CDC consumers?
**Trap:** Offering "we'd roll back" without addressing data.

**[Medium] Design the automated rollback for a canary.**
Compare canary to a concurrent control on error rate, p99 latency, saturation, and at least one business KPI, with thresholds and time windows set in advance; on breach, route to 0% without a human.
**Cross-questions to expect:** How do you avoid flapping? What sample size? What if the control group is also degraded?
**Trap:** Only technical metrics.

**[Hard] When would you prefer shadow traffic, and what are the dangers?**
For rewrites and runtime upgrades where you need output parity and performance under real traffic shape with zero user risk, and when the bug is too rare for a canary. Dangers: side effects (writes, payments, notifications), doubled downstream load, non-idempotent calls, and PII handling in comparison logs.
**Cross-questions to expect:** How do you diff nondeterministic responses? How do you mirror writes safely? How long to run?
**Trap:** Forgetting that a mirrored charge is a real charge.

## 7. Takeaways & Connections

- Separate deploy from release; every technique is a way to choose the blast radius.
- A canary is a statistical test: compare to a concurrent control, size soak to the bug rate, gate on a business KPI.
- Data rolls back on a different timescale than code: expand-contract, schema as its own deploy.
- Flags are production branches: expiry dates, local fail-safe evaluation, stable bucketing, permanent kill switches only.
- Shadow traffic for rare or rewrite risk, with side effects stubbed.
- Related: [Observability](01-observability.md), [Chaos Engineering](02-chaos-engineering.md), [Blast Radius Isolation](05-blast-radius-isolation.md), [Incident Response](06-incident-response.md), [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md).
