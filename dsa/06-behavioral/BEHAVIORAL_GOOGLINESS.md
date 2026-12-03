---
module: "06 — Behavioral & Leadership"
topic: "Behavioral, Googliness & Amazon Leadership Principles"
subtopic: "Google's 4 evaluation attributes, Amazon's 16 LPs, STAR+L storytelling, 8-story bank, depth calibration, and day-of checklists"
prerequisites: ["../00-start-here/01-roadmap.md", "../00-start-here/03-l4-sde2-delta.md"]
difficulty: "intermediate"
tags: ["behavioral", "googliness", "amazon-lp", "star-l", "leadership", "story-bank"]
status: "unread"
---
# Behavioral, Googliness & Amazon Leadership Principles

Technical interviews ask *"Can you solve this problem?"*; behavioral rounds ask **"Can we trust you with ambiguous ownership, real disagreement, and production consequences?"** Because strong candidates fail loops even after clean coding rounds when their behavioral answers stay vague or blame-shifting, behavioral preparation deserves the same structural rigor as graph algorithms.

You do not need twenty separate scripts for Google and Amazon. Instead, build **one 8-story bank** structured with **STAR+L** (*Situation, Task, Action, Result, Learning*) and map each story cleanly to both **Google's four attributes** and **Amazon's 16 Leadership Principles**.

```mermaid
flowchart TD
    STORY["8-Story Bank (Quantified, First-Person, Multi-Project)"] --> STARL["STAR+L Delivery (2–3 Min, 60% on Action + Result + Learning)"]
    STARL --> G["Google Loop (GCA, Emergent Leadership, RRK, Googliness)"]
    STARL --> A["Amazon Loop (16 LPs + 2-Layer 'Tell Me More' Probing)"]
```

---

## 1. Google's Four Evaluation Attributes

Google scores every candidate across four behavioral and engineering signals independently of raw coding speed:

### 1.1 General Cognitive Ability (GCA) — Structured Thinking Under Ambiguity

GCA is not trivia; it measures how you decompose open-ended problems, surface assumptions, weigh tradeoffs, and adapt when constraints change mid-stream.

- **Signals interviewers reward:** Framing options before acting, quantifying tradeoffs (*"Option A ships faster, Option B eliminates the race condition"*), and adapting cleanly when new data invalidates an assumption.
- **Anti-patterns:** Jumping into execution without clarifying requirements, freezing when priorities shift, or offering *"I don't know"* without reasoning from first principles.

### 1.2 Emergent Leadership — Ownership & Influence Without Authority

Google tests **emergent leadership**: stepping up to unblock an unowned problem, driving alignment across peers without managerial title, and knowing when to escalate versus resolve directly.

- **Signals interviewers reward:** Unblocking cross-team friction with prototypes or RFCs, mentoring teammates, and owning outcomes end-to-end.
- **Anti-patterns:** *"Lone hero"* stories lacking collaboration, deferring every conflict to a manager, or vague team claims (*"everyone felt better"*).

### 1.3 Role-Related Knowledge (RRK) — Engineering Depth & Tradeoffs

RRK probes whether you understand *why* you chose your tools, data structures, and architectures rather than blindly copying defaults.

- **Signals interviewers reward:** Articulating failure modes, p99 latency vs consistency tradeoffs, instrumentation used during debugging (*"profiling showed N+1 queries..."*), and what you would redesign at $10\times$ scale.
- **Anti-patterns:** Surface answers (*"we used Redis because it's fast"*), or inability to explain rejected alternatives.

### 1.4 Googliness — Humility, Integrity & Team Amplification

Googliness answers *"Does this engineer make everyone around them sharper and safer?"* across five facets: **scrappiness**, **intellectual humility**, **integrity** (admitting mistakes without spin), **team amplification** (docs, reviews, mentorship), and **bias for action**.

- **Anti-patterns:** Claiming sole credit for team wins, disguising non-failures (*"I worked too hard"*) as failures, or passive compliance (*"I just followed the spec"*).

---

## 2. Amazon Leadership Principles (16 LPs — SDE-2 / Senior Depth)

Amazon's behavioral rounds—and LP probes woven directly into coding and system design rounds—evaluate your stories against the **16 Leadership Principles**. At SDE-2+, expect **at least two follow-up layers** (*"Why did you reject alternative X?"*, *"What exact metric moved?"*, *"What would you do differently now?"*) on every story. Never fabricate or inflate; interviewers cross-examine timeline and detail consistency.

| Leadership Principle | Common SDE-2 / Senior Prompt | Primary Signal Needed |
|---|---|---|
| **Customer Obsession** | *"Tell me about a time you went beyond the ask for a customer/user."* | Started from user pain/telemetry, not internal convenience |
| **Ownership** | *"A time you fixed a problem outside your direct scope."* | Long-term system health; zero *"not my team's job"* framing |
| **Invent and Simplify** | *"A time you simplified a complex process or built something novel."* | Removed accidental complexity or manual toil measurably |
| **Are Right, A Lot** | *"A decision made with incomplete or conflicting data."* | Clear framework, validated assumptions, updated fast when wrong |
| **Learn and Be Curious** | *"A new domain or stack you mastered rapidly under pressure."* | Deliberate learning loop applied to ship production impact |
| **Hire and Develop the Best** | *"A time you mentored someone or raised the engineering bar."* | Specific coaching, code-review standards, or onboarding impact |
| **Insist on the Highest Standards** | *"A time you refused to ship sub-par quality and caught an issue."* | Automated gates, tests, or latency standards that stuck |
| **Think Big** | *"A proposal or architecture that created outsized multi-team impact."* | Bold framing backed by phased, realistic execution |
| **Bias for Action** | *"A time you moved fast on a reversible decision without full info."* | Distinguished two-way vs one-way doors; managed risk cleanly |
| **Frugality** | *"Accomplishing more with tight compute, headcount, or time limits."* | Resourceful engineering without degrading reliability |
| **Earn Trust** | *"A time you owned a mistake publicly or resolved tough peer tension."* | Candor, data-backed empathy, zero blame-shifting |
| **Dive Deep** | *"Tracing a subtle bug or metric anomaly to its true root cause."* | Logs, profiling, metrics, and hypothesis testing down to code/infra |
| **Have Backbone; Disagree and Commit** | *"Pushing back on a senior/manager decision—and the outcome."* | Data-backed dissent first, full execution commitment once decided |
| **Deliver Results** | *"Your highest-impact launch despite major blockers."* | Unblocked dependencies, hit deadline/KPIs, owned post-launch |
| **Strive to be Earth's Best Employer** | *"Supporting a teammate's growth, safety, or sustainable pace."* | Inclusive collaboration and constructive feedback |
| **Success & Scale Bring Broad Responsibility** | *"Balancing security, privacy, fairness, or long-term blast radius."* | Proactive guardrails beyond immediate feature velocity |

---

## 3. STAR+L Storytelling Framework

Every behavioral answer should run **2 to 3 minutes** (roughly 350–450 spoken words) and spend at least **60% of the clock on Action, Result, and Learning**:

- **S — Situation (15–20 sec):** Team, system, scale, and why the stakes mattered. Two sentences max.
- **T — Task (10–15 sec):** Your *specific* responsibility or constraint.
- **A — Action (60–75 sec):** First-person (**"I"**, never *"we"* for your decisions)—what alternatives you evaluated, why you chose this path, and how you aligned stakeholders.
- **R — Result (20–30 sec):** Quantified before/after metrics (latency, cost, reliability, user impact, hours saved). If exact figures are unavailable, give a well-reasoned estimate explicitly (*"cut build time by roughly 40%"*).
- **L — Learning / Reflection (15–20 sec):** What changed in your engineering habits afterward—this is what elevates a safe answer into an L4/Senior signal.

### Story Depth Calibration: Weak vs. Strong

| Dimension | Weak (Low Signal) | Strong (Hire Signal) |
|---|---|---|
| **Specificity** | *"We sped up the API."* | *"I cut p99 latency from 800 ms to 120 ms by batching N+1 Postgres queries and adding a composite index."* |
| **Individual Ownership** | *"We decided to migrate."* | *"I wrote the RFC comparing Kafka vs SQS, built a 2-day prototype to settle throughput doubts, and led the rollout."* |
| **Tradeoffs** | None mentioned | *"We skipped multi-region active-active initially because strong consistency added 3x write latency at our traffic tier."* |
| **Measured Result** | *"Users liked it."* | *"Shipped in 3 weeks with zero P1 incidents and a 40% drop in weekly on-call tickets."* |
| **Learning (+L)** | *"I learned to communicate better."* | *"Since then, I prototype contentious architecture changes in 48 hours before scheduling design debates."* |

---

## 4. The 8-Story Bank (Flexes Across All Prompts)

Never draw every story from a single project. Prepare **8 distinct stories** covering these archetypes; each story easily serves 3–4 Google attributes or Amazon LPs:

1. **High-Impact Delivery (`RRK` + `Deliver Results`):** Shipped or scaled a critical system with clear before/after metrics.
2. **Technical Disagreement (`Leadership` + `Disagree & Commit` + `Earn Trust`):** Data-backed pushback with a peer, tech lead, or PM.
3. **Production Failure / Mistake (`Googliness` + `Ownership` + `Dive Deep`):** Genuine mistake or outage, root cause, mitigation, and lasting guardrail.
4. **High Ambiguity (`GCA` + `Are Right, A Lot` + `Bias for Action`):** Undefined requirements where you framed assumptions and validated fast.
5. **Influence Without Authority (`Leadership` + `Ownership`):** Aligned another team or senior engineer without reporting power.
6. **Rapid Learning (`GCA` + `Learn and Be Curious`):** Picked up an unfamiliar stack, codebase, or ML pipeline under deadline.
7. **Mentoring & Bar Raising (`Googliness` + `Hire & Develop` + `Highest Standards`):** Unblocked a teammate, improved tests/CI, or wrote lasting docs.
8. **User / Customer Reliability (`Customer Obsession` + `Invent & Simplify`):** Diagnosed silent customer pain and eliminated toil or latency.

---

## 5. Question Types, Follow-Ups & ML/AI Prompts

### What Common Prompts Actually Probe

- **"Tell me about yourself" (2–3 min):** Current role & scope $\to$ 2 quantified wins $\to$ why this role/company. Never recite your resume chronologically.
- **"Why Google / Why Amazon?"** Anchor to a concrete engineering problem space, scale challenge, or principle (*"Operating low-latency ML serving where Dive Deep and Ownership are non-negotiable"* beats *"great culture"*).
- **"A time you disagreed":** Show evidence over ego, respectful listening, and either updating your view on new data or committing fully after the decision.
- **"A time you failed":** Take 100% ownership with zero blame-shifting, name the root cause, and explain the permanent engineering or behavioral guardrail you added.
- **"A time you received tough feedback":** Show non-defensive reception, immediate action, and observable change.

### Common Two-Layer Follow-Ups (Prepare Beforehand)

| Follow-Up Probe | What It Tests |
|---|---|
| *"What would you do differently today?"* | Self-awareness—never answer *"nothing."* |
| *"Why did you reject alternative X?"* | Technical depth (`RRK` / `Dive Deep`) and tradeoff awareness. |
| *"How did your teammate / stakeholder react?"* | Empathy and cross-team alignment (`Earn Trust` / `Googliness`). |
| *"How did you measure success after launch?"* | Metric rigor (`Deliver Results`). |
| *"Did that solution scale 6 months later?"* | Systems thinking and long-term ownership. |

### ML / AI Behavioral Prompts

If interviewing on an AI/ML engineering loop, keep these five STAR+L prompts ready:
- End-to-end ML project ownership (data curation $\to$ offline eval $\to$ serving latency $\to$ business metric).
- Debugging a model that degraded or hallucinated in production (data drift, retrieval mismatch, or prompt/eval gap).
- Measuring online success vs offline metrics when labels were delayed or noisy.
- Making a concrete latency/cost vs model quality tradeoff (quantization, routing, caching, or smaller distilled model).
- Deciding when *not* to use ML/LLMs in favor of deterministic heuristics or simpler baselines.

---

## 6. 10-Question Self-Assessment & Red Flags

Rate your readiness 1–5 on each prompt; anything below 4 needs a written STAR+L outline before your loop:

1. A genuine failure and the permanent process/code change you made afterward.
2. A project where you owned end-to-end architecture and tradeoffs.
3. A technical disagreement with a senior engineer or manager.
4. Influencing a partner team without authority.
5. Structuring an ambiguous project with missing specs.
6. Mastering an unfamiliar domain rapidly under deadline.
7. Stepping outside your role boundary to fix a systemic issue.
8. Making a hard speed-vs-quality or latency-vs-accuracy tradeoff.
9. Mentoring a colleague or raising team engineering standards.
10. Deeply debugging a non-obvious production bottleneck.

| Red Flag | Why Interviewers Downgrade Immediately |
|---|---|
| Zero quantified metrics | Cannot calibrate blast radius or impact |
| Constant *"we"* instead of *"I"* | Cannot isolate your individual engineering judgment |
| Fake failure (*"I'm a perfectionist"*) | Signals low self-awareness or dishonesty |
| Lone-hero framing or blaming teammates | Signals collaboration and trust risk |
| Rehearsed, rigid monologue | Collapses under Layer-2 *"tell me more"* probing |

---

## 7. Interview-Day & 30-Minute Review Checklist

Thirty minutes before your behavioral or LP rounds, do **not** memorize paragraphs verbatim:

1. Skim only your **8 story titles**, the **one headline metric**, and the **one-sentence Learning (`+L`)** for each.
2. Verify each story maps cleanly to both Google attributes and Amazon LPs.
3. Run a quick mental check on pacing (2–3 minutes spoken), *"I"* for personal decisions, *"we"* for shared credit, and prepare 2–3 sharp questions for the interviewer about architecture, on-call health, and roadmap ownership.

**Connections:** [Behavioral Index](README.md) · [Google L4 & Amazon SDE-2 Delta](../00-start-here/03-l4-sde2-delta.md) · [SDE-3 / Senior Delta](../00-start-here/04-senior-delta.md) · [Amazon SDE-2 Revision Guide](../amazon-sde2-revision/README.md)
