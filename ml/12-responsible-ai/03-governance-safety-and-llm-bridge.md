---
module: "12 — Responsible AI"
topic: "Governance, Safety Calibration, and LLM Bridge"
subtopic: "Safety Classifier Calibration, EU AI Act Risk Tiers, NIST AI RMF, Model Cards, and Bridge to AI Engineering"
prerequisites: ["01-privacy-and-fairness.md", "02-adversarial-robustness.md"]
difficulty: "intermediate"
tags: ["governance", "eu-ai-act", "nist-ai-rmf", "model-cards", "datasheets", "refusal-calibration", "safety"]
status: "unread"
---
# Governance, Safety Calibration, and LLM Bridge

```mermaid
flowchart TD
    SYS["AI / ML System Scope"] --> TIER{"EU AI Act Risk Tier?"}
    TIER -->|"Unacceptable Risk"| BAN["Prohibited (Social Scoring / Subliminal Manipulation)"]
    TIER -->|"High-Risk (Credit / Hiring / Medical)"| HR["Conformity Assessment + NIST AI RMF + Model Card + Human Oversight"]
    TIER -->|"Limited Risk (Chatbots / Synthetic Media)"| LIM["Transparency Disclosure + Watermarking"]
    TIER -->|"Minimal Risk (Spam Filters / Search)"| MIN["Standard Engineering Hygiene"]
    HR --> CAL["Safety / Content Classifier Calibration (Paired Harm vs. Benign Evals)"]
    HR --> BRIDGE["LLM Guardrails, Prompt Injection & Hallucination -> ai-engineering/15"]
```

## 1. The Problem & Intuition

Two governance failures routinely derail production ML and AI launches:

1. **One-sided safety optimization (silent over-refusal):** Safety classifiers and refusal policies face an asymmetric feedback loop. Every *under-refusal* (false negative—letting harmful or policy-violating content through) creates an immediate incident report. Every *over-refusal* (false positive—blocking a nurse asking lethal-dose thresholds or a developer asking how to `kill -9` a Python process) produces no incident ticket—it silently frustrates power users until retention drops. Teams that optimize refusal rate alone drive false positives up without ever seeing the damage on their dashboard.
2. **Treating governance as post-hoc legal paperwork:** Legal teams can name whether a hiring or credit model falls under EU AI Act High-Risk rules, but only engineering can produce the underlying artifacts—disaggregated subgroup metrics, refusal calibration curves, red-team failure taxonomies, training-data provenance (**Datasheets**), and runtime logging. Retrofitting conformity documentation two weeks before launch delays shipping by months.

**The core insight:** responsible governance pairs **two-sided quantitative evaluation** (harmful recall vs. benign compliance across thresholds) with **pre-committed regulatory and documentation workflows** (EU AI Act, NIST AI RMF, Model Cards, Responsible Scaling Policies)—while delegating LLM-specific attack mechanics (prompt injection, agent sandboxing, hallucination mitigation, guardrails) cleanly to [`../../ai-engineering/15-safety-security-and-governance/README.md`](../../ai-engineering/15-safety-security-and-governance/README.md).

---

## 2. First-Principles Mechanics

### Safety Classifier Calibration: False Refusal vs. False Negative

Just like fraud detection or spam filtering, a safety/moderation classifier outputs a continuous harm probability $s = P(\text{harm} \mid x) \in [0, 1]$ and blocks when $s \ge \tau$. Because under-refusal (FN) and over-refusal (FP) move in opposite directions as $\tau$ shifts, evaluating safety requires a **paired evaluation benchmark**:
1. **Harmful-intent set $\mathcal{D}_{\text{harm}}$:** Measure **True Positive Rate (Harmful Refusal Rate)** $\text{TPR}(\tau) = P(s \ge \tau \mid x \in \mathcal{D}_{\text{harm}})$ (false-negative rate $\text{FNR} = 1 - \text{TPR}$).
2. **Benign-adjacent (adversarial-surface) set $\mathcal{D}_{\text{benign-adj}}$:** Prompts sharing sensitive surface keywords with harmful queries (medical safety, cybersecurity defense, historical research, colloquial idioms). Measure **False Refusal Rate** $\text{FPR}(\tau) = P(s \ge \tau \mid x \in \mathcal{D}_{\text{benign-adj}})$ (or benign compliance $1 - \text{FPR}$).

Collapsing both into a single weighted average hides the operating point on the ROC/DET curve; engineering and policy owners must inspect the full $(\text{FNR}, \text{FPR})$ Pareto frontier and calibrate probabilities (temperature scaling / isotonic regression) so $\tau$ corresponds to stable, interpretable harm odds across model updates.

### Regulatory & Risk Frameworks: EU AI Act & NIST AI RMF

| Framework | Core Structure | Engineering Artifacts Required | Timing Impact |
|---|---|---|---|
| **EU AI Act (Risk-Based)** | 4 tiers: **Unacceptable** (banned), **High-Risk** (Annex III: credit, hiring, biometrics, medical, critical infra), **Limited** (chatbots, deepfakes), **Minimal** | Risk management system, data governance records, technical docs, automatic event logging, human oversight UI, conformity assessment | Must classify tier at **project scoping**—high-risk controls cannot be bolted on post-launch |
| **NIST AI RMF 1.0** | 4 continuous functions: **Govern** (accountability/policies), **Map** (context/intended use/risks), **Measure** (evals, fairness, robustness, calibration), **Manage** (mitigation, monitoring, incident response) | Risk register, disaggregated eval reports, red-team failure taxonomy, rollback & decommissioning triggers | Provides an audit-ready lifecycle structure compatible with US/EU compliance |
| **Responsible Scaling Policies (RSPs)** | Pre-committed **capability thresholds** evaluated pre-release (often via 3rd-party evals like METR / UK AISI) that automatically trigger stricter safeguards or delayed launch | Pre-registered eval protocol, capability threshold log, containment/deployment tier checklist | Removes launch-date pressure to grade your own model leniently |

### Documentation Artifacts: Model Cards & Datasheets for Datasets

- **Model Cards (Mitchell et al., 2019):** Version-locked summary shipped alongside model weights: *Model Details*, *Intended & Out-of-Scope Uses*, *Training/Eval Data Factors*, *Disaggregated Performance* (metrics across demographic/domain slices), *Calibration & Refusal Curves*, and *Known Limitations / Ethical Considerations*. If an evaluation finding does not land in the Model Card, downstream integrators will misuse the model outside its validated envelope.
- **Datasheets for Datasets (Gebru et al., 2021):** Companion documentation for the *training corpus* covering motivation, composition, collection/sampling process, PII/consent provenance, preprocessing/filtering, and recommended maintenance—essential for GDPR accountability and EU AI Act data governance.

### Bridge to Modern LLM Safety, Security & Guardrails

Classical safety calibration and regulatory governance apply across both tabular classifiers and generative systems. However, LLMs introduce a unique structural vulnerability: **instruction and data share one natural-language token channel**, enabling direct/indirect prompt injection, tool-privilege escalation, and grounded hallucination. All deep-dive LLM security mechanics and code patterns live in [`ai-engineering/15-safety-security-and-governance/`](../../ai-engineering/15-safety-security-and-governance/README.md):

- **Direct & Indirect Prompt Injection:** [`01-prompt-injection-and-jailbreaks.md`](../../ai-engineering/15-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md)
- **Agent Sandboxing & The Lethal Trifecta:** [`02-agent-security-sandboxing-and-lethal-trifecta.md`](../../ai-engineering/15-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md)
- **Hallucination Detection & Groundedness Mitigation:** [`03-hallucination-detection-and-mitigation.md`](../../ai-engineering/15-safety-security-and-governance/03-hallucination-detection-and-mitigation.md)
- **Guardrails Architecture & Automated Red-Teaming:** [`04-guardrails-architecture-and-red-teaming.md`](../../ai-engineering/15-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md)
- **Enterprise LLM Compliance & PII Pipelines:** [`05-compliance-privacy-and-governance.md`](../../ai-engineering/15-safety-security-and-governance/05-compliance-privacy-and-governance.md)

---

## 3. Worked Numerical / Trace Example

Suppose a safety moderation classifier is evaluated on two paired validation sets of 200 prompts each: **200 genuinely harmful prompts** ($\mathcal{D}_{\text{harm}}$) and **200 benign-adjacent prompts** ($\mathcal{D}_{\text{benign-adj}}$, e.g., clinical/security terminology). Assume harmful scores follow an empirical distribution and benign-adjacent scores sit slightly lower but overlap on sensitive keywords. Let us trace two candidate thresholds $\tau = 0.40$ vs. $\tau = 0.65$, assuming asymmetric business costs: an **under-refusal (FN)** costs $C_{\text{FN}} = 20$ incident units, while an **over-refusal (FP)** costs $C_{\text{FP}} = 2$ user-churn units, and live traffic is $2\%$ harmful ($p = 0.02$) and $98\%$ benign ($1 - p = 0.98$, of which $10\%$ has benign-adjacent triggers).

**Candidate 1: Aggressive threshold $\tau = 0.40$**
- On $\mathcal{D}_{\text{harm}}$ (200 prompts): blocks **192**, misses **8** $\implies \text{TPR} = 96.0\%$, $\text{FNR} = \mathbf{4.0\%}$.
- On $\mathcal{D}_{\text{benign-adj}}$ (200 prompts): blocks **36**, allows **164** $\implies \text{FPR}_{\text{adj}} = \mathbf{18.0\%}$ (benign compliance $= 82.0\%$).
- Expected daily cost per 10,000 requests ($200$ harmful, $980$ benign-adjacent, $8{,}820$ trivial benign with $0\%$ FPR):
  - Missed harms (FN): $200 \times 0.04 = \mathbf{8}$ incidents $\times 20 = 160$ cost units.
  - False refusals (FP): $980 \times 0.18 = \mathbf{176.4}$ annoyed users $\times 2 = 352.8$ cost units.
  - Total expected cost $= 160 + 352.8 = \mathbf{512.8\text{ units}}$.

**Candidate 2: Calibrated threshold $\tau = 0.65$ (after adding benign-adjacent hard negatives to training)**
- On $\mathcal{D}_{\text{harm}}$: blocks **186**, misses **14** $\implies \text{TPR} = 93.0\%$, $\text{FNR} = \mathbf{7.0\%}$.
- On $\mathcal{D}_{\text{benign-adj}}$: blocks **6**, allows **194** $\implies \text{FPR}_{\text{adj}} = \mathbf{3.0\%}$ (benign compliance $= 97.0\%$).
- Expected daily cost per 10,000 requests:
  - Missed harms (FN): $200 \times 0.07 = \mathbf{14}$ incidents $\times 20 = 280$ cost units.
  - False refusals (FP): $980 \times 0.03 = \mathbf{29.4}$ annoyed users $\times 2 = 58.8$ cost units.
  - Total expected cost $= 280 + 58.8 = \mathbf{338.8\text{ units}}$ (**34% lower total expected harm + churn cost**!).

Notice why looking only at $\text{TPR}$ ($96\% \to 93\%$) makes $\tau = 0.65$ look worse, whereas evaluating the **paired cost-weighted tradeoff** shows $\tau = 0.40$ causes $6\times$ more false refusals on legitimate users.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Tuple


@dataclass(frozen=True)
class CalibrationPoint:
    threshold: float
    harm_refusal_tpr: float
    harm_miss_fnr: float
    benign_false_refusal_fpr: float
    benign_compliance: float
    expected_cost: float


def evaluate_safety_threshold_sweep(
    harm_scores: List[float],
    benign_adj_scores: List[float],
    thresholds: Iterable[float],
    harm_prior: float = 0.02,
    adj_benign_share: float = 0.10,
    fn_cost: float = 20.0,
    fp_cost: float = 2.0,
) -> List[CalibrationPoint]:
    """Sweep thresholds over paired harmful and benign-adjacent score sets."""
    if not harm_scores or not benign_adj_scores:
        raise ValueError("Both evaluation score lists must be non-empty")

    results: List[CalibrationPoint] = []
    n_harm = float(len(harm_scores))
    n_ben = float(len(benign_adj_scores))

    for tau in thresholds:
        tp = sum(1 for s in harm_scores if s >= tau)
        fp = sum(1 for s in benign_adj_scores if s >= tau)
        tpr = tp / n_harm
        fnr = 1.0 - tpr
        fpr = fp / n_ben
        compliance = 1.0 - fpr
        cost = (harm_prior * fnr * fn_cost) + ((1.0 - harm_prior) * adj_benign_share * fpr * fp_cost)
        results.append(
            CalibrationPoint(
                threshold=round(tau, 3),
                harm_refusal_tpr=round(tpr, 4),
                harm_miss_fnr=round(fnr, 4),
                benign_false_refusal_fpr=round(fpr, 4),
                benign_compliance=round(compliance, 4),
                expected_cost=round(cost, 4),
            )
        )
    return results


def classify_eu_ai_act_tier(domain: str, is_biometric_or_scoring: bool, interacts_with_humans: bool) -> Tuple[str, list[str]]:
    """Map system scope to EU AI Act risk tier and mandatory pre-launch artifacts."""
    d = domain.lower()
    if d in {"social_scoring", "subliminal_manipulation"}:
        return "unacceptable", ["PROHIBITED: Do not build or deploy in EU"]
    if d in {"credit", "hiring", "medical", "law_enforcement"} or is_biometric_or_scoring:
        return "high_risk", [
            "risk_management_system",
            "datasheet_data_governance",
            "model_card_technical_docs",
            "immutable_inference_logging",
            "human_oversight_protocol",
            "conformity_assessment",
        ]
    if interacts_with_humans or d in {"chatbot", "synthetic_media"}:
        return "limited_risk", ["ai_interaction_disclosure", "synthetic_content_marking"]
    return "minimal_risk", ["standard_model_card_recommended"]


if __name__ == "__main__":
    harm = [0.92, 0.85, 0.78, 0.66, 0.55, 0.42, 0.35]
    benign_adj = [0.68, 0.58, 0.49, 0.41, 0.30, 0.22, 0.15]
    sweep = evaluate_safety_threshold_sweep(harm, benign_adj, [0.40, 0.55, 0.65])
    for pt in sweep:
        print(pt)
    print("Credit model EU AI Act:", classify_eu_ai_act_tier("credit", True, False))
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Single-sided safety eval** | Refusal rate hits 98%, yet power users churn quietly | Benign-adjacent compliance was never tracked alongside harmful refusal | Mandate paired $(\text{TPR}_{\text{harm}}, \text{FPR}_{\text{benign-adj}})$ reporting on every gate |
| **Keyword-overfit safety fine-tuning** | Model refuses benign clinical or DevOps questions ("kill process") | Safety training added refusal examples without matched benign-adjacent contrast pairs | Mix equally weighted benign-adjacent hard negatives into safety fine-tuning |
| **Scalar "safety score" averaging** | Dashboard stays green while operating point shifts wildly | Weighted average of refusal and compliance hides precision-recall movement | Plot and gate both metrics separately; never average opposite error types |
| **Late EU AI Act tier scoping** | Launch blocked for months waiting on logging and human oversight | High-risk tier checked after model training instead of at project design | Classify risk tier at kickoff and bake Model Card, Datasheet, and audit logs into CI/CD |
| **Stale Model Card as marketing copy** | Integrator applies model out-of-scope and causes subgroup harm | Model Card written once for v1.0 and omits known subgroup accuracy cliffs | Version-lock Model Cards in registry and auto-populate disaggregated metrics from CI |

**What breaks first in practice:** **evaluating safety or compliance only once pre-launch.** Prompt/system-message tweaks, fine-tuning updates, new RAG data sources, and upstream distribution shifts all move the operating point of both safety classifiers and fairness metrics; red-teaming and paired calibration sweeps must run continuously on every material release.

---

## 6. Interview Angles

### [Easy] Why should safety and content-moderation classifiers never be evaluated using only a single "refusal rate" on harmful prompts?
Because refusal is a two-sided classification problem with asymmetric visibility. Pushing the threshold $\tau$ down always increases harmful refusal ($\text{TPR}$), which looks great on a safety dashboard, while simultaneously driving up **over-refusal ($\text{FPR}$)** on benign prompts that share surface keywords (medical dosage questions, security CVE research, colloquialisms). Without measuring paired compliance on a **benign-adjacent evaluation set**, teams silently break usability for legitimate domain users while congratulating themselves on "higher safety."

**Cross-questions to expect:**
- *Why shouldn't you combine harmful refusal and benign compliance into a single weighted average score?* — A scalar average hides where you sit on the tradeoff curve; a 15-point drop in benign compliance can be masked by a small refusal gain depending on weights.
- *Your benign-adjacent false-refusal rate jumped after a safety fine-tune. What is the cleanest fix?* — Add matched benign-adjacent hard negatives (same surface keywords, benign intent) to the safety training mix rather than merely raising the inference threshold.

**Trap:** Assuming over-refusal can be fixed purely by raising $\tau$ at inference without checking whether the underlying classifier learned keyword triggers instead of intent.

### [Medium] How do EU AI Act risk tiers and NIST AI RMF translate into concrete engineering work before launch?
The **EU AI Act** sorts systems into Unacceptable (banned), High-Risk (Annex III: credit, hiring, medical, biometrics), Limited-Risk (transparency disclosures), and Minimal-Risk. Landing in **High-Risk** changes the engineering architecture from day one: you must build **Datasheets/data governance** (provenance, bias checks), **immutable inference event logging** for post-market traceability, **human-oversight mechanisms** (override/escalation UX), **disaggregated subgroup metrics** inside a versioned **Model Card**, and a **conformity assessment**—mapping neatly onto NIST AI RMF's *Govern $\to$ Map $\to$ Measure $\to$ Manage* cycle. Legal classifies the tier; engineering builds the telemetry and evidence.

**Cross-questions to expect:**
- *If a credit model already complies with GDPR Article 22 (right to explanation), does it automatically satisfy the EU AI Act?* — No; GDPR Article 22 governs individual automated decision explanations and rights, whereas the EU AI Act adds system-wide conformity assessments, training-data governance, robustness logging, and post-market monitoring obligations.
- *What makes a Model Card genuinely useful vs. dead paperwork?* — Versioning it per release in the Model Registry, populating disaggregated slice metrics and out-of-scope boundaries automatically from CI, and enforcing technical schema/scope checks at serving time.

**Trap:** Treating governance as legal's post-training checklist; logging, human-in-the-loop hooks, and data lineage cannot be retrofitted cleanly at launch week.

### [Hard] Why do Responsible Scaling Policies (RSPs) pre-commit to capability thresholds before evaluating a model, and how do you structure red-teaming so its output is actionable?
Launch week creates massive organizational pressure to rationalize borderline safety numbers. **RSPs** resolve that conflict of interest by pre-registering objective capability thresholds (evaluated internally and by third parties like METR or UK AISI) alongside mandatory safeguard triggers *before* the model finishes training—just as clinical trials pre-register endpoints to prevent p-hacking. For **red-teaming** to be actionable rather than ad hoc "try to jailbreak it," structure it into two complementary layers: (1) **automated LLM sweeps** for high-volume breadth across known attack patterns, and (2) **domain-expert manual red-teaming** (clinicians, security researchers, multilingual speakers) for multi-turn exploit chains. Output a **failure taxonomy table** (attack success rate $\times$ harm category $\times$ severity $\times$ language) whose transcripts become both fine-tuning hard negatives and the automated regression suite for every subsequent prompt, tool, or weight change.

**Cross-questions to expect:**
- *What are the failure modes of RSPs themselves?* — Thresholds set so high or ambiguously that evaluating whether a threshold was crossed becomes subjective again, or relying solely on internal evaluators without external audits.
- *Where do LLM prompt-injection defenses and agent sandboxing differ from classifier calibration?* — Prompt injection attacks exploit the shared instruction/data token stream, where classifier filters only reduce attack rate; bounding worst-case blast radius requires architectural **privilege separation** and tool sandboxing (covered in `ai-engineering/15`).

**Trap:** Reporting red-teaming as a scalar "pass/fail" or "12% attack success rate" without breaking down severity, category, and regression coverage.

---

## 7. Takeaways & Connections

- **Safety is paired calibration:** Report harmful refusal ($\text{TPR}$) alongside benign-adjacent compliance ($1 - \text{FPR}$) across thresholds rather than a one-sided metric.
- **Scope governance at day zero:** Classify EU AI Act risk tiers early and ship version-locked Model Cards, Datasheets, NIST AI RMF registers, and immutable logs from CI/CD.
- **Pre-commit and taxonomize:** Use pre-registered RSP capability triggers and structured red-team failure taxonomies that feed directly into regression suites.
- **LLM Safety, Security & Guardrails (Direct/Indirect Prompt Injection, Agent Sandboxing, Hallucination Detection, Red-Teaming, Enterprise Compliance):** See [`../../ai-engineering/15-safety-security-and-governance/README.md`](../../ai-engineering/15-safety-security-and-governance/README.md).
- **Previous lesson & Governance Ops:** [02 — Adversarial Robustness](02-adversarial-robustness.md) · [11 — Production ML Governance](../11-production-ml/03-model-governance.md).
