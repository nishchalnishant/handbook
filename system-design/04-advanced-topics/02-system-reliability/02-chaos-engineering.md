---
module: "System Design / Advanced Topics"
topic: "Chaos Engineering"
subtopic: "Steady-state hypotheses, failure taxonomy, blast-radius control, auto-abort, GameDays, continuous verification"
prerequisites: ["01-observability.md"]
difficulty: "intermediate"
tags: ["chaos-engineering", "fault-injection", "gameday", "resilience", "reliability"]
status: "unread"
---

# Chaos Engineering

```mermaid
flowchart LR
    S["Define steady state (SLI)"] --> H["Hypothesis: system stays within SLO"]
    H --> I["Inject fault (small blast radius)"]
    I --> O{"Steady state held?"}
    O -->|"Yes"| X["Expand blast radius"]
    O -->|"No: breach"| A["Auto-abort and fix the bug"]
    X --> I
    A --> S
```

## 1. The Problem & Intuition

A school installs a fire alarm and writes a 50-page evacuation manual. Five years later there is a real fire: the alarm is dead and nobody knows where the exits are. The remedy is the fire drill, run on purpose, while everyone is awake, until the response is boring.

Distributed systems have the same gap. You spent weeks building multi-region, auto-scaling, failover-capable infrastructure, and the code says "if server A dies, server B takes over". But untested failover is a belief, not a property. Failure handling is the least-exercised code in the system, so it is where bugs hide: a missing timeout, a retry storm, a fallback that was never wired up. When the real failure arrives at 3 AM, you discover the backup plan was fiction.

Netflix felt this in 2010 after moving to AWS, where instances crash routinely. Rather than wait for 3 AM Sunday pages, they built **Chaos Monkey**, which randomly terminates instances during business hours. Engineers are awake and watching, resilience is forced into the code because any instance can vanish tomorrow afternoon, and customers stop noticing instance loss at all. Chaos engineering is the discipline of experimenting on a system in production to build confidence that it withstands turbulent conditions.

## 2. First-Principles Mechanics

### The scientific method

1. **Define steady state** as a measurable SLI (error rate, p99 latency, orders per minute), not "it feels fine". See [Observability](01-observability.md).
2. **Hypothesize**: "If the payment service dies, the circuit breaker trips and users see 'try again later' while the success-rate SLI stays above 99.9%."
3. **Run with a minimal blast radius**: 10 users or one pod, not 10 million users.
4. **Observe.** Held: expand to 100 users, 1%, one AZ. Violated: stop immediately; you found a real bug. Fix and rerun.

A surprising result (the system did not degrade gracefully) is the point of the experiment, not a failure of it.

### Failure taxonomy: what you inject

"Kill a server" is one lever. Most real incidents are gray failures (latency, partial degradation, brownouts) rather than clean crashes, so inject across the whole surface.

| Class | Injection | Verifies |
|---|---|---|
| Instance | Kill a node or pod (Chaos Monkey) | Failover, self-healing, replica takeover |
| Network latency | Add 200 ms between services | Timeouts, retries, circuit breakers |
| Network partition | Blackhole traffic between AZs | Split-brain handling, quorum behavior |
| Dependency failure | Return errors or slow responses from a downstream | Graceful degradation, fallbacks, [bulkheads](../../09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md) |
| Resource | Exhaust CPU, disk, memory | Autoscaling, backpressure, load shedding |
| Region (Chaos Kong) | Fail an entire cloud region | Multi-region failover, see [Global Distribution](../../03-scaling/04-global-distribution.md) |
| Clock skew | Skew a node's clock | Time-dependent logic, cert and token expiry |

### Safety machinery

Prod chaos is responsible only with guardrails:

- **Automated abort ("big red button"):** the experiment watches the steady-state metric continuously and rolls back the instant it breaches a threshold, without waiting for a human. Non-negotiable.
- **Progressive blast radius:** 1 pod, 1% traffic, 1 AZ, region; each step gated on a green result.
- **Business hours and awareness:** on-call is watching, never blind at 3 AM.
- **Observability first:** if you cannot see steady state, you cannot tell success from a real outage you caused.

### Where it fits

- **Error budget:** chaos is discretionary spend against your reliability target. Pause it when you are already burning budget.
- **GameDay:** a scheduled, human-in-the-loop disaster rehearsal ("we fail over the primary region at 2 PM"). It validates runbooks and human response, not just code, and is the manual, higher-stakes cousin of automated continuous chaos.
- **Continuous verification:** experiments run in CI/CD as a resilience regression suite so a newly introduced missing timeout or retry storm is caught before customers see it (see [Deployment Safety](04-deployment-safety.md)).

Chaos also tests the tooling you will use during an incident. The 2021 AWS us-east-1 event slowed response because operator and monitoring tools shared the congested network (see [Incident Response](06-incident-response.md)), so a useful GameDay scenario is "dashboards and the deploy pipeline are unreachable; can on-call still roll back?". Netflix extended the idea beyond Chaos Monkey into a family (Latency Monkey, Chaos Kong for region evacuation) and later tools such as ChAP that run an experiment group against a control group at a controlled percentage, which is the same comparison discipline as a [canary](04-deployment-safety.md).

Why production and not only staging? Staging lacks production's traffic mix, data volume, and topology, so it cannot reproduce the failure modes that actually page you. Run staging first to catch gross errors, then production with a small blast radius.

## 3. Worked Numerical / Trace Example

**Capacity under instance loss.** A service runs 20 instances at 60% CPU. Kill one (Chaos Monkey): 19 remain, per-instance load rises by 20/19 = 1.0526, so 60% x 1.0526 = 63.2%. Healthy.

**Capacity under AZ loss.** Three AZs with equal instances. Losing one means the survivors carry 3/2 = 1.5x load. To stay below 90% CPU after an AZ failure, steady-state utilization must be at most 90% / 1.5 = 60%. Chaos experiment: drain one AZ at 60% and observe; at 70% the same experiment predicts 105% and fails, exposing under-provisioning before an outage does.

**Progressive experiment trace.** Hypothesis: with 200 ms injected latency to the recommendations service, checkout p99 stays under 800 ms (SLO). Steady state: p99 = 420 ms, error rate 0.05%.

| Step | Scope | Observed p99 | Error rate | Decision |
|---|---|---|---|---|
| 1 | 1 pod | 430 ms | 0.05% | Continue |
| 2 | 1% traffic | 450 ms | 0.06% | Continue |
| 3 | 10% traffic | 2,900 ms | 4% | Abort: breach |

The 10% step revealed a missing timeout, so threads block on the slow dependency, the pool saturates and checkout stalls (the shared-pool failure that [bulkheads](../../09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md) prevent). The abort fired within seconds; fix the timeout, add a bulkhead, rerun.

## 4. Minimal Code / Config / Execution Pattern

Kubernetes fault injection with Chaos Mesh, scoped to 10% of pods for 5 minutes:

```yaml
apiVersion: chaos-mesh.org/v1alpha1
kind: NetworkChaos
metadata:
  name: recs-latency
  namespace: chaos-testing
spec:
  action: delay
  mode: fixed-percent
  value: "10"
  selector:
    namespaces: ["prod"]
    labelSelectors:
      app: recommendations
  delay:
    latency: "200ms"
    jitter: "20ms"
  duration: "5m"
```

An experiment runner with automatic abort on steady-state breach:

```python
import time
from typing import Callable

def run_experiment(
    inject: Callable[[], None],
    rollback: Callable[[], None],
    read_error_rate: Callable[[], float],
    threshold: float = 0.01,
    duration_s: int = 300,
    poll_s: int = 5,
) -> bool:
    baseline = read_error_rate()
    inject()
    try:
        deadline = time.time() + duration_s
        while time.time() < deadline:
            if read_error_rate() > max(threshold, baseline * 3):
                return False  # steady state violated: abort
            time.sleep(poll_s)
        return True
    finally:
        rollback()  # always restore, even on abort or exception
```

Pod-kill drill: `kubectl delete pod -l app=checkout --field-selector=status.phase=Running --wait=false` against one pod, then watch the RED dashboard. For Kubernetes operations see [DevOps Kubernetes](../../../devops/05_Kubernetes/README.md) and [Observability & SRE](../../../devops/15_Observability_and_SRE/README.md).

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Chaos with no monitoring | Cannot tell injected failure from real outage | No steady-state SLI | Define and dashboard the SLI first |
| No automated rollback | Experiment becomes an outage generator | Human in the abort loop | Auto-abort on threshold; always-run rollback |
| Instance-kill only | Passes drills, fails in gray incidents | Narrow taxonomy | Inject latency, errors, partitions, resource exhaustion |
| Staging only | Prod still surprises you | Staging differs in traffic, data, topology | Production with small blast radius |
| Chaos during budget burn | Compounds an existing reliability problem | No link to error budget | Gate experiments on remaining budget |
| Blast radius too big too early | Real customer impact | Skipped progressive steps | 1 pod, then 1%, then AZ, then region |
| Findings not fixed | Same experiment fails repeatedly | No ownership of results | Ticket every failed hypothesis with an owner |

**What breaks first in practice:** the discovery is almost always a missing or too-long timeout, an unbounded retry loop, or a fallback path never executed, and the experiment on a dependency's latency finds it before instance kills do. Organizationally, programs die from fear (no leadership buy-in to run in prod) or from toil (experiments run once, never automated).

## 6. Interview Angles

**[Easy] What is chaos engineering, and why run it in production?**
It is the discipline of running controlled experiments on a system to build confidence it withstands turbulent conditions, like a fire drill for infrastructure. Production matters because staging does not reproduce prod traffic, data volume, and topology.
**Cross-questions to expect:** Chaos Monkey vs GameDay? What is steady state? What would you run first?
**Trap:** Describing it as randomly breaking things; it is hypothesis-driven and bounded.

**[Medium] How do you run chaos in production without causing an outage?**
Define a steady-state SLI, predict the outcome, start with a tiny blast radius (one pod, 1% traffic), watch the SLI continuously with an automatic abort on breach, run during business hours with on-call watching, and expand only after each green result.
**Cross-questions to expect:** What is your abort threshold? What if the abort mechanism itself fails? How does this interact with the error budget?
**Trap:** Relying on a human to notice and stop it.

**[Medium] What failures beyond killing a server would you inject?**
Latency, packet loss, network partitions, dependency errors and brownouts, CPU/disk/memory exhaustion, clock skew, and whole-region loss. Most incidents are gray failures, not clean crashes.
**Cross-questions to expect:** How do you inject latency only for one dependency? What does a partition test verify in a quorum system?
**Trap:** Listing only crash scenarios.

**[Hard] Design a chaos program for a 50-service platform.**
Start with observability and SLOs. Build a catalog of experiments by failure class mapped to hypotheses per service tier. Run in staging, then prod with progressive blast radius and auto-abort. Schedule quarterly GameDays for runbooks and human response, and move stable experiments into CI/CD as continuous verification. Gate all prod chaos on remaining error budget and feed failed hypotheses into the postmortem process ([Incident Response](06-incident-response.md)).
**Cross-questions to expect:** How do you prioritize which services? How do you get buy-in? How do you test multi-region failover safely?
**Trap:** Proposing tooling (Chaos Monkey) without hypotheses, guardrails, or ownership.

## 7. Takeaways & Connections

- Untested failover is a belief; chaos turns it into evidence.
- Steady-state hypothesis, minimal blast radius, automatic abort: the three non-negotiables.
- Inject gray failures, not only crashes; capacity headroom (N+1 AZ) is itself testable arithmetic.
- Chaos spends error budget; GameDays test humans and runbooks, continuous chaos tests code.
- Related: [Observability](01-observability.md), [Deployment Safety](04-deployment-safety.md), [Blast Radius Isolation](05-blast-radius-isolation.md), [Incident Response](06-incident-response.md), [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [Microservices](../01-distributed-architecture/03-microservices.md).
