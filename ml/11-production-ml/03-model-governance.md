---
module: "11 — Production ML"
topic: "Model Governance and Regulatory Validation"
subtopic: "EU AI Act Risk Tiers, SR 11-7 Validation, 4 Approval Gates, Immutable Audit Trails, and Reference-Locked PSI"
prerequisites: ["02-deployment-patterns.md", "../12-responsible-ai/03-governance-safety-and-llm-bridge.md"]
difficulty: "intermediate"
tags: ["governance", "eu-ai-act", "sr-11-7", "gdpr", "audit-trail", "approval-gates", "model-card", "psi"]
status: "unread"
---
# Model Governance and Regulatory Validation

```mermaid
flowchart TD
    DEV["Trained Candidate + Lineage Metadata"] --> G1["Gate 1: Automated CI (AUC / ECE / Ref-Locked PSI / Fairness)"]
    G1 -->|"Pass"| G2["Gate 2: Model Owner Attestation (Leakage & Slice Sign-Off)"]
    G2 --> G3["Gate 3: Risk & Compliance (SR 11-7 / EU AI Act / GDPR Art 22)"]
    G3 --> G4["Gate 4: Business Sign-Off (Pre-Agreed Rollback SLOs)"]
    G4 --> SH["Shadow Validation on Real Traffic"]
    SH --> PROD["Production + Immutable Audit Log (SHA-256 ID + Feature Snapshot)"]
```

## 1. The Problem & Intuition

Eighteen months after approving or rejecting a loan, an auditor or regulator asks: *"Which exact model version scored this applicant on March 14 at 14:47 UTC, what training dataset built it, which features drove the denial, and who approved releasing it?"* Without enforced governance, reconstructing that decision requires excavating Slack threads, overwritten database tables, and orphaned notebooks—an automatic audit failure under **SR 11-7** (US banking model risk management), **GDPR Article 22**, or the **EU AI Act**.

**The core insight:** compliance is a **runtime engineering capability**, not a slide deck written after launch. Every model needs four pre-production approval gates, an append-only inference audit store capturing pseudonymized entity IDs and exact feature snapshots, and automated validation gates free of subtle implementation bugs (such as computing PSI bins on *current* test data instead of locking reference training bin edges!).

---

## 2. First-Principles Mechanics

### Regulatory Frameworks: EU AI Act, SR 11-7 & GDPR

| Regulation / Standard | Core Scope | Mandatory Engineering Controls |
|---|---|---|
| **EU AI Act** | Risk-tiered: **Unacceptable** (banned), **High-Risk** (Annex III: credit, hiring, biometrics, medical), **Limited** (transparency), **Minimal** | Risk management system, data governance records, immutable activity logging, human oversight UI, pre-market conformity assessment |
| **SR 11-7 (Fed / OCC)** | US banking & financial Model Risk Management | **Independent validation** (reviewer separate from developer), conceptual soundness review, ongoing sensitivity & benchmark backtesting, model inventory |
| **GDPR Art. 17, 22 & 33** | Automated decisions (Art. 22), Right to Erasure (Art. 17), 72 h Breach Notice (Art. 33) | Reproducible per-decision explanations (TreeSHAP), influence/SISA erasure workflow, 72 h incident timer + pseudonymized audit retention |
| **ECOA / FCRA (US Credit)** | Fair lending & adverse action notices | Explicit exclusion & logging of prohibited proxies (ZIP/age), top-4 human-readable denial reasons, 7-year audit retention |

### The 4-Gate Promotion Lifecycle & Reference-Locked PSI

Models progress through `Draft -> In Review -> Approved -> Deployed -> Deprecated -> Retired -> Archived`. Never delete retired models—archiving preserves weight artifacts so any past decision can be re-executed during discovery.

1. **Gate 1 (Automated CI Validation):** Verifies champion vs. challenger AUC/PR-AUC delta, calibration (ECE), subgroup fairness disparity, and **input feature drift (PSI)**. *Critical invariant:* PSI must always bin the evaluation/live batch using **reference bin edges pre-computed on the training distribution**. Recomputing histogram bins on `current` data shifts bin boundaries whenever data drifts, artificially collapsing PSI toward zero or corrupting comparison!
2. **Gate 2 (Model Owner Attestation):** Non-delegatable engineer sign-off confirming no target leakage, feature exclusion rationale (`zip_code` excluded under ECOA), and known segment limitations.
3. **Gate 3 (Independent Risk & Compliance — SR 11-7 / EU AI Act):** Separate validator reviews proxy correlations, adverse-action reason mapping, GDPR/EU AI Act conformity package, and retention schedules.
4. **Gate 4 (Business Sign-Off):** Pre-commits numeric **rollback criteria** (AUC drop, p99 latency, error rate) and on-call runbook authority *before* incident pressure hits.

### Immutable Audit Trails & Shadow Validation

Every high-stakes prediction writes an append-only record (S3 Object Lock or WORM audit DB with zero `DELETE`/`UPDATE` privileges for serving apps):
- `event_id` (UUID), `model_name`, `model_version`, `timestamp_utc`
- `entity_token` (keyed HMAC/SHA-256 pseudonym—avoid unsalted hashes of low-entropy IDs), `feature_hash` (tamper check), encrypted `feature_snapshot`
- `prediction`, `confidence`, and top-$k$ `TreeSHAP` factor directions

Before serving high-stakes decisions live, run **isolated Shadow mode** (minimum 2 weeks or 10,000+ requests), auditing agreement rate ($>95\%$), rank correlation (Spearman $r > 0.90$), and borderline disagreement cases specifically across protected proxy slices.

---

## 3. Worked Numerical / Trace Example

Let us verify why **recomputing bin edges on current data breaks PSI** inside an automated Gate 1 check. Suppose reference training scores/features follow $X_{\text{ref}} = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]$ (uniform over $[1, 10]$), and shifted live data is $X_{\text{cur}} = [101, 102, 103, 104, 105, 106, 107, 108, 109, 110]$ (a massive $+100$ shift!).

- **Buggy PSI (histogram `bins=2` computed independently on `X_cur`):**
  `np.histogram(X_ref, bins=2)` splits at $5.5 \implies [5, 5] \to E = [0.5, 0.5]$.
  `np.histogram(X_cur, bins=2)` splits `X_cur` at $105.5 \implies [5, 5] \to A = [0.5, 0.5]$!
  $$\text{PSI}_{\text{buggy}} = (0.5 - 0.5)\ln(1) + (0.5 - 0.5)\ln(1) = \mathbf{0.0000}$$
  A $+100$ catastrophic distribution shift outputs **PSI = 0.0** and passes Gate 1 silently!

- **Fixed Reference-Locked PSI (edges `[ -inf, 5.5, +inf ]` computed from `X_ref` and reused on `X_cur`):**
  - `X_ref` counts: $[5, 5] \implies E = [0.5, 0.5]$.
  - `X_cur` counts against **reference edges**: $[0, 10] \implies$ smoothed with $\varepsilon = 10^{-4}$: $A = [0.0001, 0.9999]$.
  - $\text{PSI}_{\text{fixed}} = (0.0001 - 0.5)\ln(0.0001 / 0.5) + (0.9999 - 0.5)\ln(0.9999 / 0.5) = (-0.4999)(-8.517) + (0.4999)(0.693) = 4.258 + 0.346 = \mathbf{4.604} \gg 0.25$!
  Gate 1 blocks deployment immediately.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import hashlib
import hmac
import json
import time
import uuid
from dataclasses import asdict, dataclass
from typing import Any, Dict, Tuple
import numpy as np


@dataclass(frozen=True)
class ReferenceProfile:
    """Immutable training distribution profile stored alongside the registered model."""
    bin_edges: np.ndarray
    expected_probs: np.ndarray


def fit_reference_psi_profile(reference_values: np.ndarray, n_bins: int = 10, eps: float = 1e-6) -> ReferenceProfile:
    """Fit quantile bin edges and expected bucket proportions strictly on reference training data."""
    ref = reference_values[~np.isnan(reference_values)]
    edges = np.unique(np.quantile(ref, np.linspace(0.0, 1.0, n_bins + 1))).astype(np.float64)
    if edges.size < 2:
        edges = np.array([-np.inf, np.inf], dtype=np.float64)
    else:
        edges[0] = -np.inf
        edges[-1] = np.inf
    counts, _ = np.histogram(ref, bins=edges)
    probs = np.clip(counts / float(ref.size), eps, None)
    return ReferenceProfile(bin_edges=edges, expected_probs=probs)


def score_psi_against_reference(profile: ReferenceProfile, current_values: np.ndarray, eps: float = 1e-6) -> float:
    """Score current batch against LOCKED reference bin edges (never recompute bins on current)."""
    cur = current_values[~np.isnan(current_values)]
    if cur.size == 0:
        raise ValueError("current_values contains no valid observations")
    counts, _ = np.histogram(cur, bins=profile.bin_edges)
    actual_probs = np.clip(counts / float(cur.size), eps, None)
    return float(np.sum((actual_probs - profile.expected_probs) * np.log(actual_probs / profile.expected_probs)))


class GovernanceValidationGate:
    """Automated Gate 1 enforcing performance, calibration, fairness, and reference-locked PSI."""

    def __init__(
        self,
        reference_profiles: Dict[str, ReferenceProfile],
        max_auc_drop: float = 0.01,
        max_ece: float = 0.03,
        max_psi: float = 0.20,
        max_dpd: float = 0.05,
    ) -> None:
        self.reference_profiles = reference_profiles
        self.max_auc_drop = max_auc_drop
        self.max_ece = max_ece
        self.max_psi = max_psi
        self.max_dpd = max_dpd

    def evaluate(
        self,
        champion_auc: float,
        challenger_auc: float,
        challenger_ece: float,
        demographic_parity_diff: float,
        eval_features: Dict[str, np.ndarray],
    ) -> Tuple[bool, Dict[str, Any]]:
        max_feature_psi = max(
            score_psi_against_reference(prof, eval_features[col])
            for col, prof in self.reference_profiles.items()
        )
        failures = {
            "performance_regression": (champion_auc - challenger_auc) > self.max_auc_drop,
            "calibration_failed": challenger_ece > self.max_ece,
            "input_drift": max_feature_psi > self.max_psi,
            "fairness_violation": demographic_parity_diff > self.max_dpd,
        }
        return (not any(failures.values())), {"max_psi": round(max_feature_psi, 4), "failures": failures}


def build_audit_record(
    model_name: str,
    model_version: str,
    entity_id: str,
    hmac_secret: bytes,
    features: Dict[str, float],
    prediction: float,
) -> Dict[str, Any]:
    """Create immutable pseudonymized audit event for GDPR/FCRA/EU AI Act traceability."""
    entity_token = hmac.new(hmac_secret, entity_id.encode("utf-8"), hashlib.sha256).hexdigest()
    feature_payload = json.dumps(features, sort_keys=True)
    feature_hash = hashlib.sha256(feature_payload.encode("utf-8")).hexdigest()
    return {
        "event_id": str(uuid.uuid4()),
        "model_name": model_name,
        "model_version": model_version,
        "timestamp_utc": time.time(),
        "entity_token": entity_token,
        "feature_hash": feature_hash,
        "prediction": prediction,
    }


if __name__ == "__main__":
    ref_x = np.arange(1.0, 11.0)
    cur_shifted = np.arange(101.0, 111.0)
    profile = fit_reference_psi_profile(ref_x, n_bins=2)
    gate = GovernanceValidationGate({"income": profile})
    passed, details = gate.evaluate(0.84, 0.85, 0.015, 0.02, {"income": cur_shifted})
    print("Gate passed:", passed, "| Details:", details)
    print("Audit sample:", build_audit_record("credit_risk", "2.4.1", "cust_991", b"key-v1", {"dti": 0.32}, 0.14))
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Unpinned PSI histogram bins** | Catastrophic mean shift yields $\text{PSI} \approx 0.0$ | `np.histogram(current, bins=10)` builds fresh edges on shifted `current` data | Fit quantile bin edges once on **training reference** and store them in model metadata |
| **Unsalted entity-ID hashing** | Audit logs fail DPA pseudonymization review | Plain SHA-256 of numeric customer/SSN IDs is trivially brute-forceable | Use **keyed HMAC-SHA256** with secrets rotated/managed in Vault/KMS |
| **Bypassed SR 11-7 independence** | Subtle leakage or proxy bias ships unchallenged | Same engineer who trained the model signs off on Gate 3 compliance | Enforce distinct validator identity (independent MRM/compliance role) in registry |
| **TreeSHAP mismatch on neural/linear nets** | Explainer crashes or emits misattributed adverse-action notices | Calling `TreeExplainer` on non-tree models or missing feature snapshot | Match explainer to model class (`TreeExplainer`, `LinearExplainer`, `KernelExplainer`) over stored snapshot |
| **Deleted retired artifacts** | Cannot reproduce a 2-year-old credit denial during litigation | Registry purged old model weights to save S3 space | Transition old versions to `Archived` (read-only object lock), never `DELETE` |

**What breaks first in practice:** **missing feature snapshots and non-enforceable registries.** Teams log `prediction = 0.72` and `model_version = 2.4.1`, but overwrite the user's `debt_to_income` row in Postgres the next day—making it impossible to reproduce why the decision occurred or prove compliance during a customer appeal.

---

## 6. Interview Angles

### [Easy] Why must retired model versions be archived rather than deleted, and what must an inference audit log store to reproduce a past decision?
Regulated domains (FCRA 7 years, Solvency II 10 years, HIPAA 6 years) require reconstructing exact past decisions. Deleting a retired model artifact makes bit-exact replay impossible. To reproduce a decision 18 months later, you do not need to keep the old model serving live—you need (1) the immutable **archived model weights + preprocessing pipeline** in the registry, (2) the **pseudonymized audit event** tagged with exact `model_version`, and (3) the **encrypted feature snapshot** (plus SHA-256 integrity hash) observed at that exact request timestamp, since mutable live feature tables change over time.

**Cross-questions to expect:**
- *Why store a keyed HMAC of `entity_id` instead of plain SHA-256?* — Plain SHA-256 over predictable IDs (account numbers, SSNs) is vulnerable to dictionary/brute-force reversal; HMAC with a KMS-held secret resists offline re-identification.
- *What triggers a `MAJOR` semantic version bump for a governed model?* — Any caller-breaking shift: output schema change, score range/semantics flip, new required feature, or framework numerical change altering threshold meaning.

**Trap:** Logging raw PII inside the general application log instead of an append-only encrypted audit store, multiplying GDPR breach surface.

### [Medium] How do EU AI Act high-risk obligations and SR 11-7 validation change how you design a credit-scoring ML pipeline?
Creditworthiness assessment is explicitly **High-Risk under EU AI Act Annex III** and falls under **SR 11-7** model risk management in banking. Architecturally, this mandates: (1) **Independent validation** (someone outside the authoring team verifies conceptual soundness, out-of-time backtesting, and sensitivity tests), (2) **Explicit proxy & fairness auditing** (documenting excluded protected/proxy features like ZIP code and testing disaggregated subgroup FPR/TPR), (3) **Explainability & human oversight** (TreeSHAP-backed adverse action reasons + appeal override workflow), and (4) **Versioned Model Cards + immutable logging** embedded directly in CI/CD promotion gates.

**Cross-questions to expect:**
- *Can automated CI gates replace Gate 2 (owner sign-off) and Gate 3 (compliance)?* — No; automated gates verify quantitative thresholds (`AUC`, `ECE`, `PSI`), whereas human gates catch semantic framing defects (target leakage, biased labels, regulatory proxy risk).
- *What should happen if feature PSI exceeds 0.20 on a deployed regulated model?* — Trigger a governance re-evaluation gate: verify whether the model is operating outside its validated domain and refresh conformity/calibration sign-off rather than assuming prior approval still holds.

**Trap:** Treating EU AI Act compliance as a post-launch documentation task; immutable logging and human-oversight controls must be scoped at system design time.

### [Hard] A customer submits a GDPR Article 17 erasure request for data used to train a regulated credit model. Walk through the technical and legal conflict.
Execute a four-step response: (1) **Delete mutable personal data** from raw lakes, feature stores, and future training snapshots (propagating through backups per schedule). (2) **Trace affected models** via dataset lineage hashes in the Model Registry. (3) **Assess weight influence & unlearn:** Estimate whether that subject materially influenced weights (or use **SISA sharded retraining** if pre-architected); if negligible in a multi-million-row ensemble, document the assessment and exclude the subject from the next scheduled retrain; if material, schedule targeted retraining. (4) **Handle the GDPR Art. 17 vs. FCRA/Financial Retention conflict:** You cannot erase immutable inference audit logs required for 7-year financial compliance. Because audit rows store HMAC-pseudonymized `entity_token`s and separated encrypted snapshots under strict access control, document the statutory retention exemption transparently.

**Cross-questions to expect:**
- *Is "training influence is negligible" a settled legal proof that the weights contain no personal data?* — No; membership-inference research shows weights can still leak outlier records, so it is a documented risk-management stance rather than a mathematical zero-information proof unless DP-SGD or SISA retraining was used.
- *What subtle bug in automated Gate 1 PSI validation could let an out-of-distribution model pass governance?* — Recomputing histogram bin edges on the new evaluation batch instead of locking reference training bin edges hides pure location shifts completely.

**Trap:** Claiming "we deleted the row from Postgres, so we are GDPR-compliant" while leaving the customer's records in DVC snapshots, feature-store caches, and un-retrained high-influence weights.

---

## 7. Takeaways & Connections

- **Lock PSI reference bin edges:** Always fit histogram bin edges on the training baseline and store them in the registry; never recompute bins on live batches.
- **Separate the 4 gates:** Combine automated CI metrics with non-delegatable owner attestation, independent SR 11-7/compliance review, and pre-agreed business rollback thresholds.
- **Make auditability structural:** Immutable WORM logs with HMAC-pseudonymized IDs, encrypted feature snapshots, archived weights, and versioned Model Cards resolve regulatory discovery cleanly.
- **Connections:** See [`08-model-registry-and-versioning.md`](08-model-registry-and-versioning.md) for registry promotion/rollback mechanics and [`../12-responsible-ai/03-governance-safety-and-llm-bridge.md`](../12-responsible-ai/03-governance-safety-and-llm-bridge.md) for EU AI Act tiers, NIST AI RMF, and LLM safety governance.
