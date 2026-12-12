---
module: "12 — Responsible AI"
topic: "Overview"
subtopic: "Fairness, Differential Privacy, Adversarial Robustness, Safety Calibration, and Governance"
prerequisites: ["../04-evaluation/04-calibration-and-uncertainty.md", "../04-evaluation/05-model-interpretation.md"]
difficulty: "intermediate"
tags: ["responsible-ai", "fairness", "privacy", "adversarial-robustness", "governance", "index"]
status: "unread"
---
# 12 — Responsible AI

Mathematical, model-agnostic foundations for fairness, formal privacy, worst-case robustness, and regulatory governance—paired with explicit bridges to operational MLOps governance and LLM security.

## Lessons in This Module

| # | Lesson | Core Mechanics Covered |
|---|---|---|
| 01 | [Privacy and Fairness](01-privacy-and-fairness.md) | Demographic Parity vs. Equalized Odds vs. Calibration; Kleinberg/Chouldechova impossibility trace; Laplace DP & DP-SGD; SISA unlearning; Federated Learning + SecAgg |
| 02 | [Adversarial Robustness](02-adversarial-robustness.md) | $\ell_\infty$/$\ell_2$/$\ell_0$/semantic threat models; FGSM/PGD perturbation trace; min-max adversarial training; backdoors/poisoning; randomized smoothing; gradient masking |
| 03 | [Governance, Safety Calibration & LLM Bridge](03-governance-safety-and-llm-bridge.md) | Safety classifier threshold calibration (under-refusal vs. over-refusal); EU AI Act risk tiers; NIST AI RMF; Model Cards & Datasheets; RSPs |

## Companion Cross-Links

- **Interpretability & Feature Attribution (SHAP, LIME, PDP/ALE):** [`../04-evaluation/05-model-interpretation.md`](../04-evaluation/05-model-interpretation.md)
- **Operational Governance, Approval Gates, Audit Trails & GDPR Workflows:** [`../11-production-ml/03-model-governance.md`](../11-production-ml/03-model-governance.md)
- **LLM Safety, Prompt Injection, Agent Sandboxing, Hallucination & Guardrails:** [`../../ai-engineering/15-safety-security-and-governance/README.md`](../../ai-engineering/15-safety-security-and-governance/README.md) (`01`..`05`)
