---
module: "Interview Prep"
topic: "Interview Hub"
subtopic: "Classical ML, system design, coding drills, and role-specific interview tracks"
prerequisites: ["../03-classical-ml/README.md", "../04-evaluation/README.md", "../05-deep-learning-core/README.md", "../11-production-ml/README.md", "../13-system-design/README.md"]
difficulty: "intermediate"
tags: ["interview-prep", "ml", "interview-hub", "system-design", "coding"]
status: "unread"
---

# ML Interview Hub

Canonical entry point for classical ML, deep learning, production ML, and ML system design interview preparation. It is the **drill and rehearsal layer**, not the theory deep-dive layer: learn mechanisms in the numbered topic modules (`01`–`14`), then rehearse answers, tradeoffs, and timed drills here.

> **LLM, RAG, Agents & GenAI Infra Interviews:** Use [ai-engineering/18-interview-prep/README.md](../../ai-engineering/18-interview-prep/README.md) as the canonical GenAI interview hub (backed by [llm-interview-notes/README.md](llm-interview-notes/README.md) and [ai-engineering/17-ai-system-design-cases/README.md](../../ai-engineering/17-ai-system-design-cases/README.md)). See [02-ml-to-ai-engineering-roadmap.md](../00-overview/02-ml-to-ai-engineering-roadmap.md) for how `ml/` and `ai-engineering/` fit together.

---

## Playbooks, Tradeoffs & Question Banks

| File | Focus | When to use |
|---|---|---|
| [01-communication-framework.md](01-communication-framework.md) | Answer structure & executive framing | Before any live screen or design round |
| [02-playbook-90min.md](02-playbook-90min.md) | 90-minute interview pacing blueprint | Structuring full-loop rounds |
| [03-pre-interview-checklist.md](03-pre-interview-checklist.md) | 48h → 24h → morning-of + negotiation | Final countdown before the loop |
| [04-tradeoffs.md](04-tradeoffs.md) | ML, DL, and LLM tradeoff bank | Rapid 20-second "X vs Y + flip condition" drills |
| [05-round3-tradeoff-drills.md](05-round3-tradeoff-drills.md) | Ambiguous end-to-end production round | Clarify-first + live coding + justified tradeoffs |
| [06-meta-strategy.md](06-meta-strategy.md) | Level calibration, company loops, take-homes | Tailoring prep to L3/L4/L5+ and company style |
| [07-practical-ml-scenarios.md](07-practical-ml-scenarios.md) | Skew, class imbalance, RAG, RecSys, drift, gradients | Domain & modeling failure diagnostics |
| [08-scenario-based-questions.md](08-scenario-based-questions.md) | Incident triage, curves, latency vs accuracy, bias, fraud | Operational & stakeholder judgment scenarios |
| [09-behavioral.md](09-behavioral.md) | STAR stories & ML ownership framing | Behavioral and project deep-dive rounds |
| [10-coding.md](10-coding.md) | Worked ML coding with narration scripts | Live coding preparation |
| [11-ml-coding-patterns.md](11-ml-coding-patterns.md) | From-scratch implementations & stability bugs | Softmax, BCE, K-Means, attention, PyTorch bugs |
| [12-additional-production-topics.md](12-additional-production-topics.md) | Leakage, SMOTE, norms, GBT, calibration, ranking, PU learning | High-signal production depth topics |
| [_interview-questions.md](_interview-questions.md) | **Master question bank** (Easy / Medium / Hard) | Single final tiered recall pass |
| [_comparison.md](_comparison.md) | Side-by-side comparison cheat sheet | Quick "why X over Y" scan |
| [_revision-cheatsheet.md](_revision-cheatsheet.md) | Formulas, thresholds, and key numbers | Last-hour memory refresh |

---

## Study Plans, Timed Practice & Specialized Tracks

- **Structured schedules:** [study-plans/README.md](study-plans/README.md) — 1-Day Rapid Review, 1-Week Classical ML Loop, and 4-Week Full-Stack ML + AI Roadmap.
- **Timed active-recall drills:** [practice/README.md](practice/README.md) ([DAY-ONE.md](practice/DAY-ONE.md) diagnostic, [coding drills](practice/coding/README.md), [system design mocks](practice/system-design/README.md), and [Go inference gateway](practice/go-inference/README.md)).
- **Runnable coding templates:** [../practical/README.md](../practical/README.md) (`sklearn` and PyTorch workflows & cheat sheets) and [../14-projects/05-interview-template/README.md](../14-projects/05-interview-template/README.md).
- **AI infrastructure / serving data plane:** [inference-data-plane/README.md](inference-data-plane/README.md) — JD-mapped prep pointing to [ai-engineering/12-inference-serving-and-ai-infra/](../../ai-engineering/12-inference-serving-and-ai-infra/README.md).
- **EA SDE-2 / ML interview archive:** [ea/README.md](ea/README.md) — [practical ML/DL routing](ea/00-ml-deep-learning-interview.md) and [29 SDE-2 mock scenarios](ea/sde2-handbook/README.md) ([quick review](ea/sde2-handbook/QUICK-REVIEW.md)).
- **LLM interview hub:** [llm-interview-notes/README.md](llm-interview-notes/README.md) → [ai-engineering/18-interview-prep/README.md](../../ai-engineering/18-interview-prep/README.md).

---

## Recommended Shortest Path

1. Run the 90-minute cold diagnostic in [practice/DAY-ONE.md](practice/DAY-ONE.md) to locate actual gaps.
2. Lock structure with [01-communication-framework.md](01-communication-framework.md) → [02-playbook-90min.md](02-playbook-90min.md).
3. Drill tradeoffs and production debugging: [04-tradeoffs.md](04-tradeoffs.md), [05-round3-tradeoff-drills.md](05-round3-tradeoff-drills.md), [07-practical-ml-scenarios.md](07-practical-ml-scenarios.md), [08-scenario-based-questions.md](08-scenario-based-questions.md).
4. Write the core implementations cold using [11-ml-coding-patterns.md](11-ml-coding-patterns.md) and [practice/coding/01-ml-problems.md](practice/coding/01-ml-problems.md).
5. Finish with [_interview-questions.md](_interview-questions.md), [03-pre-interview-checklist.md](03-pre-interview-checklist.md), and [ai-engineering/18-interview-prep/README.md](../../ai-engineering/18-interview-prep/README.md) if the role has a GenAI component.

---

## Canonical Deep-Dive References

- [03-classical-ml/README.md](../03-classical-ml/README.md) · [04-evaluation/README.md](../04-evaluation/README.md) · [05-deep-learning-core/README.md](../05-deep-learning-core/README.md)
- [10-systems-and-scale/README.md](../10-systems-and-scale/README.md) · [11-production-ml/README.md](../11-production-ml/README.md) · [13-system-design/README.md](../13-system-design/README.md)
- [ai-engineering/README.md](../../ai-engineering/README.md)
