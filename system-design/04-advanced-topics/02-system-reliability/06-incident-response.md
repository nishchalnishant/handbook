---
module: "System Design / Advanced Topics"
topic: "Incident Response and Postmortems"
subtopic: "MTTD/MTTR, incident roles, mitigate-before-diagnose, severity levels, blameless postmortems, Five Whys, action items"
prerequisites: ["01-observability.md", "04-deployment-safety.md"]
difficulty: "intermediate"
tags: ["incident-response", "postmortem", "mttr", "on-call", "sre", "reliability"]
status: "unread"
---

# Incident Response and Postmortems

```mermaid
flowchart TD
    A["Alert fires"] --> B["Assess user impact, declare severity"]
    B --> C{"What changed recently?"}
    C -->|"A deploy"| RB["Roll back"]
    C -->|"A config or flag"| FF["Flip the kill switch"]
    C -->|"A traffic spike"| SHED["Shed load, rate limit, scale out"]
    C -->|"Nothing obvious"| FO["Fail over: region, cell, dependency"]
    RB --> V{"User pain over?"}
    FF --> V
    SHED --> V
    FO --> V
    V -->|"Yes"| D["Now diagnose, pressure off"]
    V -->|"No"| C
```

## 1. The Problem & Intuition

Senior and staff interviews often end with "it is 3 AM and this system is down; what do you do?" They are testing whether you have operated a system or only drawn one. The answer is not a debugging trick, it is a process, because the failure mode of an unstructured incident is predictable: eight engineers all debugging, nobody talking to stakeholders, and two people changing production at the same time, making things worse while no one knows who did what.

The governing metrics are **MTBF** (mean time between failures), **MTTD** (mean time to detect) and **MTTR** (mean time to recover). At scale you cannot drive MTBF to infinity: dependencies fail, hardware fails, humans push bad config. So mature organizations optimize MTTD + MTTR, which is why [observability](01-observability.md), automated rollback ([Deployment Safety](04-deployment-safety.md)) and cell isolation ([Blast Radius Isolation](05-blast-radius-isolation.md)) all pay off here. Availability is roughly MTBF / (MTBF + MTTR), so shaving MTTR is often cheaper than extending MTBF.

## 2. First-Principles Mechanics

### Incident roles

| Role | Owns | Explicitly does NOT |
|---|---|---|
| **Incident Commander (IC)** | Coordination, decisions, delegation | Debug; hands stay off the keyboard |
| **Ops / Tech Lead** | Investigating and applying mitigations | Talk to stakeholders |
| **Comms Lead** | Status page, stakeholder and customer updates | Make technical decisions |
| **Scribe** | Timestamped timeline of what was observed and done | Anything else |

The IC is the role people get wrong. The most senior engineer's instinct is to dive into debugging, and then nobody coordinates, decides, or tracks. The IC is the single decision-maker and single source of truth, which requires not being deep in a stack trace. Two rules prevent most compounded incidents: **one person changes production at a time**, announced in the incident channel first; and **every change is announced and logged**, so a mitigation that made things worse can be identified and reversed.

### Mitigate first, diagnose second

The strongest instinct to suppress is the urge to understand. "What changed recently?" resolves the large majority of incidents because most incidents are caused by a change. Roll back first and investigate the artifact afterwards, offline, with users unaffected. A rollback takes minutes; root-causing a novel bug takes hours, and users do not care which one you did. The exception is when rollback is itself unsafe (a schema migration already applied), which is why expand-contract matters. Mitigation levers: roll back, kill switch, shed load or rate limit, scale out, fail over to another region/cell/dependency.

### Severity levels

Define severity by **user impact**, not by how alarming a graph looks, and publish the table in advance so nobody argues about seriousness when everyone is least able to.

| Sev | Definition | Response |
|---|---|---|
| **SEV1** | Major functionality broken for many users; data loss or security breach | Page immediately, all hands, exec comms, public status page |
| **SEV2** | Significant degradation, or total failure of a non-critical feature | Page on-call, IC assigned, internal comms |
| **SEV3** | Minor or cosmetic; workaround exists | Ticket, business hours |

### Blameless postmortems

Every SEV1 and SEV2 gets a written postmortem within a few days, while memory is fresh. Blameless is a practical requirement: if naming what you did leads to punishment, people stop naming it, you lose the timeline (the raw data), and you get vague, late, useless postmortems followed by the same incident. If one person's mistake could take down production, **the system failed, not the person**. The question is not "why did they run that command" but "why could it run against production with no confirmation, no canary, and no automatic rollback".

### Root cause: Five Whys

Keep asking why until you reach something you can change.

> Checkout returned 500s. Why? A null pointer in the order parser. Why? A field assumed always present was missing. Why? An upstream service made it optional in its latest release. Why? There is no schema-compatibility check between the services. Why? Contract testing covers only the mobile client, not service-to-service.

The null check fixes the bug; contract testing fixes the class of bug. Rules: "human error" is never a root cause (ask why the system permitted it); look for several causes, since incidents are chains (a bug *and* a missing alert *and* a slow rollback), and the detection and mitigation links often matter more than the bug.

### Action items that land

Classify each as **Prevent / Detect / Mitigate** (a postmortem with only Prevent items bets on never having this bug again). Every item has one named owner, a ticket, and a due date; "the team will improve monitoring" is not an action item. Cap the count (three done beat twenty filed), and review completion or the ritual decays into paperwork.

## 3. Worked Numerical / Trace Example

**Timeline** (UTC) of a SEV2 deploy incident:

| Time | Event |
|---|---|
| 14:02 | Deploy of v2.3.1 begins |
| 14:07 | Error rate rises to 3%; no alert fires |
| 14:19 | Customer report arrives via support |
| 14:24 | On-call paged; SEV2 declared; IC assigned |
| 14:31 | Rollback initiated |
| 14:36 | Error rate normal; user impact ends |
| 15:10 | Root cause identified (after users were fine) |

- **MTTD** = 14:19 - 14:07 = 12 min, and it came from a customer, which is itself a finding.
- User-impact duration = 14:36 - 14:07 = 29 min; time to mitigate after declaration = 14:36 - 14:24 = 12 min.
- Error budget (99.9%, 43.2 min/month): 29 min x 3% error = 0.87 full-outage-equivalent minutes = 2.0% of the monthly budget.
- The error rate was 3% / 0.1% = 30x burn. A standard 14.4x / 1 h / 5 min page rule (see [Observability](01-observability.md)) needs the 1-hour window to average 1.44%, which takes 3% x t / 60 > 1.44%, so about 29 minutes: slower than the customer report. Budget alerts are tuned for budget-significant events; a fast pair (30x over 5 min and 1 min) would page in about 5 minutes at the cost of more noise. The real fix is automated rollback on canary error rate against a control, which would have cut impact to a few minutes ([Deployment Safety](04-deployment-safety.md)).

**Availability from MTTR.** MTBF 720 h (one failure per 30 days): MTTR 1 h gives 720/721 = 99.861%; MTTR 10 min gives 720/720.167 = 99.977%. A 6x faster recovery buys nearly the same as a 6x rarer failure.

## 4. Minimal Code / Config / Execution Pattern

Computing detection and recovery metrics from the incident timeline:

```python
from datetime import datetime

def minutes(a: str, b: str) -> float:
    fmt = "%H:%M"
    return (datetime.strptime(b, fmt) - datetime.strptime(a, fmt)).total_seconds() / 60

onset, detected, paged, mitigated = "14:07", "14:19", "14:24", "14:36"
print("MTTD:", minutes(onset, detected))           # 12.0
print("Time to page:", minutes(onset, paged))      # 17.0
print("User impact:", minutes(onset, mitigated))   # 29.0
print("Budget used %:", 29 * 0.03 / 43.2 * 100)    # about 2.0
```

Postmortem template:

```markdown
# Postmortem: [Short description] - YYYY-MM-DD

## Summary
2-3 sentences: what broke, who was affected, for how long.

## Impact
- Duration: HH:MM UTC to HH:MM UTC (X minutes)
- Users affected: N (X% of traffic)
- Business impact: failed orders / revenue / SLO budget consumed

## Timeline (all times UTC)
14:02  Deploy of v2.3.1 begins
14:07  Error rate rises to 3%; no alert fires (see action item 1)
14:19  Customer report arrives via support
14:24  On-call paged; SEV2 declared; IC assigned
14:31  Rollback initiated
14:36  Error rate normal. User impact ends.

## Root cause
The specific technical chain of causation, not "a bug".

## Detection
How did we find out, how long did it take, should an alert have caught it?

## What went well / What went poorly / Where we got lucky
Near-misses count: if this had hit at peak, impact would have been 10x.

## Action items
| # | Action | Type | Owner | Due | Ticket |
|---|--------|------|-------|-----|--------|
| 1 | Alert on error rate > 1% over 2 min | Detect | @x | date | LINK |
| 2 | Automated rollback on canary error budget | Mitigate | @y | date | LINK |
| 3 | Add null check in OrderParser | Prevent | @z | date | LINK |
```

For on-call tooling, runbooks, and Kubernetes triage commands see [DevOps Observability & SRE](../../../devops/15_Observability_and_SRE/README.md) and [DevOps Kubernetes](../../../devops/05_Kubernetes/README.md).

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Too many cooks | Conflicting production changes | No IC, no change announcements | IC role; one change at a time, logged |
| IC debugging | Nobody deciding or communicating | Senior engineer dives in | IC hands off keyboard; delegate |
| Diagnose before mitigate | Hour-long outage for a revertible deploy | Urge to understand | Roll back first; investigate offline |
| Customer-detected outage | Support tickets first | No symptom-based alert | SLO burn-rate alerts; synthetic probes |
| Blame culture | Vague postmortems, hidden facts | Punishment for naming actions | Blameless format; fix the system |
| Prevent-only action items | Same incident class recurs | No detect/mitigate items | Classify and require all three types |
| Unowned action items | Postmortems filed and forgotten | No owner, due date, review | Named owner, ticket, completion review |
| Rollback unsafe | Cannot revert | Irreversible migration applied | Expand-contract; separate schema deploys |

### Real incidents worth knowing

| Incident | What happened | Lesson |
|---|---|---|
| Cloudflare, 2 Jul 2019 | A new WAF managed rule containing a regular expression with catastrophic backtracking was deployed to the whole fleet at once; CPU hit 100% on edge machines worldwide and traffic returned 502s for about 27 minutes (13:42 to 14:09 UTC) until a global WAF kill switch was used | A global push with no staged rollout, no CPU guard on the regex engine, and an initial suspicion of a DDoS attack that delayed use of the kill switch. Rules are code and need canaries |
| AWS us-east-1, 7 Dec 2021 | Automated scaling of an internal service triggered unexpected behavior from clients on the internal network, congesting the link between the internal and main networks. Monitoring and operator tooling ran on the congested path, so engineers were partly blind, and API errors and console failures lasted for hours | Observability and incident tooling that share fate with the system under failure; control-plane dependence ([Blast Radius Isolation](05-blast-radius-isolation.md)) |
| AWS S3, 28 Feb 2017 | An operator running a runbook command to take a few servers out of the billing subsystem entered a value that removed a much larger set, including index and placement subsystems, and restarts of those subsystems were slow because they had not been restarted at that scale for years | Tools must bound how much they can remove per invocation, and recovery paths must be rehearsed ([Chaos Engineering](02-chaos-engineering.md)). The fix was a tool change, not a reprimand |
| Meta (Facebook), 4 Oct 2021 | A backbone maintenance command withdrew the BGP routes to Facebook's DNS servers, and an audit tool that should have blocked the command had a bug. Internal tools and badge access depended on the same network, so recovery needed people physically on site, roughly six hours | Out-of-band access that does not depend on the thing being repaired |

Each one maps to the Five Whys structure above: the trigger was a single change, and the multi-hour duration came from detection, tooling, or recovery links that nobody had exercised.

**What breaks first in practice:** communication, not debugging. Teams have strong engineers and weak process: unclear who decides, stakeholders pinging engineers directly, and undocumented changes. The second failure is the follow-through: postmortems get written and action items die.

## 6. Interview Angles

**[Easy] Why do MTTD and MTTR matter more than MTBF?**
You cannot prevent every failure at scale, so the differentiator is how quickly you detect, mitigate, and learn. Availability is roughly MTBF / (MTBF + MTTR), and cutting recovery time is usually cheaper than extending time between failures.
**Cross-questions to expect:** How do you measure MTTD? What reduces each?
**Trap:** Claiming the goal is zero incidents.

**[Medium] What is the Incident Commander's job, and why shouldn't they debug?**
Coordination: single decision-maker, delegator, and source of truth. If the IC dives into a stack trace, nobody tracks the response or talks to stakeholders. Other roles: ops lead, comms lead, scribe; one person changes production at a time and announces it.
**Cross-questions to expect:** What if you are the only engineer? How do you hand off IC? When do you escalate?
**Trap:** Making the most senior engineer the debugger by default.

**[Medium] The site is down after a deploy. What do you do first?**
Assess impact and declare severity; ask what changed; if a deploy correlates, roll it back before understanding it, because rollback is minutes and root cause is hours. Diagnose after users are okay. Exception: rollback is unsafe due to an applied migration.
**Cross-questions to expect:** What if rollback fails? What if nothing changed? How do you communicate?
**Trap:** Saying "I'd check the logs first".

**[Hard] How do you run a postmortem that actually changes the system?**
Blameless timeline of facts; Five Whys down to a changeable systemic cause; multiple contributing causes; action items classified Prevent/Detect/Mitigate with one owner, a ticket and a due date; capped in number; completion reviewed. Treat "found out from a customer after 12 minutes" as a bigger finding than the null pointer.
**Cross-questions to expect:** What if the root cause is human error? How do you handle repeat incidents? How do you measure postmortem effectiveness?
**Trap:** Listing twenty vague action items or stopping at the first "why".

## 7. Takeaways & Connections

- Optimize MTTD + MTTR; availability moves faster with recovery speed than with rarer failures.
- IC coordinates, one person changes prod at a time, every change is logged.
- Mitigate first (rollback, kill switch, shed load, fail over), diagnose second.
- Blameless postmortems with Prevent/Detect/Mitigate items, named owners, and follow-through.
- Related: [Observability](01-observability.md) (detection), [Deployment Safety](04-deployment-safety.md) (automated rollback), [Blast Radius Isolation](05-blast-radius-isolation.md) (SEV1 becomes SEV2), [Chaos Engineering](02-chaos-engineering.md) (rehearsal), [Distributed Tracing](03-telemetry-tracing.md).
