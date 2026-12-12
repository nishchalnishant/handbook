---
module: "13 — ML System Design"
topic: "Clinical ML System"
subtopic: "FDA SaMD Governance, MNAR EHR Data, Net Benefit Calibration & Tiered Alert Fatigue"
prerequisites: ["../01-ml-system-design-framework.md", "../../12-responsible-ai/01-privacy-and-fairness.md"]
difficulty: "hard"
tags: ["system-design", "healthcare-ml", "fda-samd", "hipaa", "calibration", "hitl", "fairness"]
status: "unread"
---
# Clinical ML System Design (Sepsis Early Warning & Triage)

```mermaid
flowchart LR
    EHR["EHR Systems<br/>(Epic / Cerner HL7 & FHIR R4)"] --> ING["HIPAA Ingestion<br/>(Tokenization + OMOP CDM)"]
    ING --> FS["Feature Store<br/>(Redis Real-Time + Missingness)"]
    FS --> MOD["Clinical Risk Ensemble<br/>(Transformer + XGBoost)"]
    MOD -->|"Disagreement > 0.4"| REV["Escalate to Clinician Review"]
    MOD -->|"Tiered Score + SHAP"| CDS["CDS Hooks Alert UI<br/>(<2 Actionable Alerts / 12h Shift)"]
    FS -->|"Pipeline / Timeout Failure"| FB["Deterministic Rule Fallback<br/>(qSOFA / SIRS + Model Unavailable)"]
    CDS --> LOG["Immutable Audit Log<br/>(7+ Year Retention + Shadow Drift)"]
```

## 1. The Problem & Intuition

Clinical ML (sepsis early warning, radiology triage, 30-day readmission, adverse drug alerts) operates under tighter constraints than any consumer ML system: **`<60 s` real-time alerting** at `99.9%` availability inside hospitals running Epic/Cerner EHRs, regulated under **FDA Software as a Medical Device (SaMD)** (`510(k)` / `De Novo` / `PMA`) and **HIPAA**.

Two reality gaps sink textbook clinical ML prototypes immediately:
1. **AUROC ignores prevalence and alert fatigue:** In inpatient wards, sepsis prevalence is `~2%–4%`. Even an `0.85` AUROC model tuned for high sensitivity (`85%`) at `30%` false-positive rate floods ICU nurses with false alarms (the **Epic Sepsis Model** achieved `0.76` AUROC retrospectively, yet prospectively had `33%` sensitivity and only `18%` alert acceptance—nurses simply muted it).
2. **EHR data is built for billing, not ML:** Labs are **Missing Not At Random (MNAR)** (`lactate` isn't ordered when a patient looks stable; mean imputation falsely pulls sick-but-untested patients toward normal), and early clinical interventions change future labels (`model alerts -> early antibiotics -> patient recovers -> labeled negative`), eroding retraining labels over `12–18` months.

---

## 2. First-Principles Mechanics

### Regulatory Lock-In, Validation & Net Benefit

| Dimension | Standard Consumer ML | Clinical SaMD ML |
|---|---|---|
| **Model updates** | Continuous weekly/hourly push | **Locked artifact** unless covered by FDA **Predetermined Change Control Plan (PCCP)** |
| **Experimentation** | Online A/B testing | **30–90 day Shadow Mode** -> IRB-approved **cluster-randomized** unit trial |
| **Evaluation bar** | AUC / RMSE | **Temporal + external multi-site validation**, subgroup calibration (`slope in [0.8, 1.2]`), **Net Benefit** |
| **Degradation fallback** | Default `0` or popular prior | Explicit `"model unavailable"` + deterministic `qSOFA` / `SIRS` rules (never silently serve `0` risk!) |

Vickers & Elkin **Net Benefit** explicitly incorporates clinical prevalence and false-positive harm trade-offs at probability threshold $p_t$:

$$NB(p_t) = \frac{TP}{n} - \frac{FP}{n} \cdot \frac{p_t}{1 - p_t}$$

where $\frac{p_t}{1 - p_t}$ represents the clinical exchange rate (how many false-positive workups a hospital accepts to catch one true sepsis case).

### Harmonization, Irregular Time Series & Tiered HITL

- **OMOP CDM Harmonization:** Map heterogeneous local codes into `SNOMED CT` (diagnoses), `RxNorm` (meds), `LOINC` (labs), and `~286` CCS diagnosis groups; train on **composite timely endpoints** (`ICU transfer OR vasopressor OR death within 24h`) to avoid delayed retrospective ICD coding and **immortal time bias** (never overlap feature windows with the prediction horizon).
- **Model Pair:** Combine a **Clinical Transformer** (`time-delta` positional encoding + explicit missingness embeddings for irregular `q15m–q4h` vitals) with **XGBoost** (native `NaN` handling + `TreeSHAP` translated into plain clinical phrasing like `"Lactate 4.2 mmol/L (+0.15 risk)"`). Large disagreement (`|p_tf - p_xgb| > 0.40`) triggers non-interruptive review rather than automated escalation.
- **Tiered Alerting:** `<0.30` silent log -> `0.30–0.50` passive dashboard -> `0.50–0.70` sidebar note -> `0.70–0.85` interruptive pop-up with SHAP -> `>0.85` critical page + pre-populated order set (budgeted to `<2` actionable alerts per nurse per 12h shift).

---

## 3. Worked Numerical / Trace Example

Consider a hospital ward evaluating `10,000` inpatient encounters where true sepsis prevalence is `3%` (`300` positives, `9,700` negatives). Suppose the clinical committee accepts up to `9` unnecessary sepsis workups (`USD 500` each) to catch `1` true sepsis case (`C_FN / C_FP = 9:1`, implying threshold $p_t = 0.10$, exchange weight $\frac{p_t}{1 - p_t} = \frac{0.10}{0.90} = \frac{1}{9}$):

1. **Candidate Model at $p_t = 0.10$ (`Sensitivity = 80%`, `Specificity = 85%`):**
   - True Positives: `0.80 * 300 = 240`
   - False Positives: `(1 - 0.85) * 9,700 = 1,455`
   - **Positive Predictive Value (PPV):** `240 / (240 + 1,455) = 14.2%` (`~6.1` false alarms per true case).
   - **Net Benefit:**
     $$NB(0.10) = \frac{240}{10{,}000} - \frac{1{,}455}{10{,}000} \cdot \frac{0.10}{0.90} = 0.0240 - 0.1455 \times 0.1111 = 0.0240 - 0.0162 = +0.0078$$
2. **Compare Against "Treat-All" (`TP = 300`, `FP = 9,700`):**
   $$NB_{\text{all}}(0.10) = 0.0300 - 0.9700 \times \frac{1}{9} = 0.0300 - 0.1078 = -0.0778$$
   And "Treat-None" has $NB_{\text{none}} = 0$. Because $+0.0078 > 0 > -0.0778$, the model yields net clinical benefit—equivalent to catching `78` extra true sepsis cases per `10,000` patients with zero net extra workups compared to treating nobody!
3. **Why `FPR = 70%` Collapses Trust:** If poorly calibrated specificity drops to `30%` (`70%` FPR -> `6,790` false alarms even at `90%` sensitivity), $NB = 0.0270 - 0.6790 \times 0.1111 = -0.0484 < 0$—worse than alerting nobody, explaining alert fatigue despite decent AUROC!

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

from dataclasses import dataclass


def clinical_net_benefit(tp: int, fp: int, n_total: int, threshold_prob: float) -> float:
    """Vickers & Elkin net benefit at clinical operating threshold p_t."""
    if n_total <= 0 or not (0.0 < threshold_prob < 1.0):
        raise ValueError("n_total must be > 0 and threshold_prob in (0, 1).")
    odds = threshold_prob / (1.0 - threshold_prob)
    return (tp / n_total) - (fp / n_total) * odds


@dataclass(frozen=True)
class ClinicalAlertCard:
    tier: str
    interruptive: bool
    message: str
    fallback_used: bool = False


def route_clinical_alert(
    risk_tf: float | None,
    risk_xgb: float | None,
    qsofa_score: int,
    top_reasons: list[str],
) -> ClinicalAlertCard:
    """Safe CDS Hooks router: never default missing pipeline inputs to 0 risk."""
    if risk_tf is None or risk_xgb is None:
        urgent = qsofa_score >= 2
        return ClinicalAlertCard(
            tier="CRITICAL_RULE_FALLBACK" if urgent else "UNAVAILABLE",
            interruptive=urgent,
            message=f"ML unavailable; qSOFA={qsofa_score}",
            fallback_used=True,
        )

    blended = 0.5 * (risk_tf + risk_xgb)
    disagreement = abs(risk_tf - risk_xgb)
    reason_str = "; ".join(top_reasons[:3]) if top_reasons else "see vitals trend"

    if disagreement > 0.40 and blended < 0.85:
        return ClinicalAlertCard("SIDEBAR_REVIEW", False, f"Model split ({risk_tf:.2f} vs {risk_xgb:.2f}): {reason_str}")
    if blended >= 0.85:
        return ClinicalAlertCard("CRITICAL_PAGE", True, f"High sepsis risk {blended:.0%}: {reason_str}")
    if blended >= 0.70:
        return ClinicalAlertCard("POPUP_SHAP", True, f"Elevated risk {blended:.0%}: {reason_str}")
    if blended >= 0.50:
        return ClinicalAlertCard("SIDEBAR_NOTE", False, f"Watch risk {blended:.0%}: {reason_str}")
    if blended >= 0.30:
        return ClinicalAlertCard("PASSIVE_DASHBOARD", False, f"Low-moderate {blended:.0%}")
    return ClinicalAlertCard("SILENT_LOG", False, "Below threshold")


if __name__ == "__main__":
    nb = clinical_net_benefit(tp=240, fp=1455, n_total=10_000, threshold_prob=0.10)
    assert abs(nb - 0.0078333) < 1e-4, nb

    fb = route_clinical_alert(None, 0.20, qsofa_score=2, top_reasons=[])
    assert fb.fallback_used and fb.interruptive

    card = route_clinical_alert(0.76, 0.72, qsofa_score=1, top_reasons=["Lactate 4.2 (+0.15)", "HR 122 (+0.10)"])
    assert card.tier == "POPUP_SHAP" and card.interruptive
    print(f"Net Benefit @ 0.10: {nb:.4f} | Card: {card}")
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **MNAR Missingness Inversion** | Model misses severe patients at a new hospital | Site A draws lactate only when worried; Site B orders it routinely | Do not rely solely on missingness flags across sites; **site-recalibrate** with `500–1,000` local cases |
| **Pulse Oximetry / Subgroup Bias** | Lower sensitivity for Black/darker-skinned patients | `SpO2` hardware overestimation (`3–4 pts`), SES/ZIP proxy features | Mandatory subgroup calibration (`slope in [0.8, 1.2]`), sensitivity parity audits (`<5 pp` gap) |
| **Intervention Feedback Loop** | Alert volume slowly drops to zero over 12–18 months | Early treatment prevents sepsis -> labeled negative -> retraining raises bar | IRB-approved `5%–10%` silent holdout + counterfactual score logging + **PCCP** governance |
| **Silent Pipeline Failure** | Zero alerts during an EHR HL7 upgrade | Missing labs coerced to `0` or normal mean instead of explicit error state | Fail loudly (`"model unavailable"` + `qSOFA` fallback); monitor PSI + KS drift daily |
| **HIPAA Safe-Harbor Leakage** | Sending raw MRNs or exact admission dates to external APIs | Naive `"drop name"` de-identification breaks Safe Harbor `18`-identifier rule | De-identify via Expert Determination / token vault inside PHI boundary; sign BAAs |

**What breaks first in practice:** **EHR integration heterogeneity and alert fatigue**, not model architecture. A model with `0.85` AUROC dies on arrival if missing labs default to zero during an interface outage, or if nurses override `82%` of alerts because the hospital threshold ignored prevalence and local clinical workflow.

---

## 6. Interview Angles

### [Easy] Your sepsis model achieves 0.85 validation AUROC. Is it ready to deploy?
No. AUROC is threshold-free and prevalence-free: at `3%` sepsis prevalence, an `0.85`-AUROC model can still suffer `85%+` false-alarm rates at a naive threshold, causing severe **alert fatigue**. Deployment requires (1) strict **temporal and external multi-site validation**, (2) **subgroup calibration and sensitivity parity** checks across race/sex/age, (3) **Net Benefit** analysis at the clinical action threshold, and (4) `30–90` days of **shadow-mode** validation measuring real-world PPV and alert burden.

**Cross-questions to expect:**
- *Why can't you mean-impute missing labs before scoring?* -> Clinical labs are **MNAR**; skipping a lab often means the patient looked healthy, so mean-imputing biases sick-but-untested patients toward normal.

**Trap:** Citing AUROC as deployment readiness without checking PPV, calibration, and clinician alert burden.

### [Medium] Clinicians demand to know why the model flagged 85% sepsis risk. How do you explain predictions safely?
Pair `XGBoost`/`TreeSHAP` (or clinical surrogate explainers for sequence transformers) with human-readable clinical translation (`"Lactate 4.2 mmol/L (+0.15)"`) and **calibrated confidence intervals** (`"78% [65–88%]"`), plus Grad-CAM heatmaps in radiology to verify the model looks at lung fields rather than portable X-ray watermarks. Critically, educate users that **SHAP is associative, not causal**: if SHAP highlights `"blood culture ordered"`, skipping the order does not lower patient risk!

**Cross-questions to expect:**
- *How do you test clinically when standard A/B randomization risks patient harm?* -> Start with non-interventional **shadow mode** (no IRB care change), then run an IRB-approved **cluster-randomized trial** across hospital units (`ICU A` vs `ICU B`) to prevent clinician cross-arm contamination.

**Trap:** Claiming SHAP proves clinical causality or replacing prospective validation with explainability plots.

### [Hard] Six months post-launch, the sepsis model almost never fires anymore. Diagnose the cause.
Separate **plumbing failure**, **domain/protocol drift**, and **intervention feedback**: (1) if score distributions are flat while alert counts crashed, check EHR threshold configs, suppression overrides, or silent notification drops; (2) if score distributions shifted (`PSI > 0.2`), check EHR HL7 upgrades, new ICD codes, or changed lab-ordering protocols (e.g., routine lactate panels); (3) if the model actually worked—clinicians intervened early, preventing sepsis—retraining on those `"negative"` outcomes silently teaches the model that high-risk vitals are safe!

**Cross-questions to expect:**
- *Why can't you simply retrain weekly like an ad-CTR model?* -> FDA SaMD validation **locks** model weights; updates require re-submission unless pre-authorized under a **Predetermined Change Control Plan (PCCP)** specifying bounded recalibration protocols.

**Trap:** Interpreting silence as `"patients got healthier"` when a broken ETL pipe is feeding nulls or `0`s.

---

## 7. Takeaways & Connections

- Validate clinical ML on **Net Benefit**, **temporal + external splits**, **subgroup calibration**, and **shadow-mode alert burden**—never AUROC alone.
- Preserve **MNAR missingness**, **fail-loud deterministic fallbacks** (`qSOFA`), **HIPAA PHI boundaries**, and **FDA PCCP** versioning across every update.
- **Previous case:** [Fraud Detection](05-fraud-detection.md) | **Next case:** [Content Moderation](07-content-moderation.md).
- **Related foundations:** [Privacy & Fairness](../../12-responsible-ai/01-privacy-and-fairness.md), [Model Governance](../../11-production-ml/03-model-governance.md), and [Calibration & Uncertainty](../../04-evaluation/04-calibration-and-uncertainty.md).
