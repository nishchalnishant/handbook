---
module: "11 — Production ML"
topic: "Model Registry and Versioning"
subtopic: "Self-Contained Artifact Bundles, Semantic Versioning, Stage Promotion Gates, Champion/Challenger, and Deterministic Rollback"
prerequisites: ["02-deployment-patterns.md", "03-model-governance.md"]
difficulty: "intermediate"
tags: ["model-registry", "mlflow", "versioning", "artifact-bundle", "champion-challenger", "rollback"]
status: "unread"
---
# Model Registry and Versioning

```mermaid
flowchart TD
    TRAIN["Training Run (Git SHA + Data Hash + Env Digest)"] --> BUNDLE["Self-Contained Bundle (Weights + Transforms + Schema + Ref PSI Profile)"]
    BUNDLE --> REG["Register Version (vMAJOR.MINOR.PATCH -> Stage: None)"]
    REG --> GATE{"Passes CI Validation Gate?"}
    GATE -->|"No"| REJECT["Reject & Preserve Run Lineage"]
    GATE -->|"Yes"| STG["Promote to Staging"]
    STG --> CAN["Canary / Champion-Challenger Rollout"]
    CAN -->|"Healthy"| PROD["Promote to Production (Archive Prior Champion)"]
    CAN -->|"SLO Breach"| RB["Deterministic Rollback to Archived Champion"]
```

## 1. The Problem & Intuition

Shipping raw `model.pkl` or `weights.pt` files by S3 path creates two classic disasters. First, when production accuracy drops at 2 AM, nobody knows which training dataset, Python library version, or preprocessing scaler produced `fraud_final_v3_fixed.pkl`, making deterministic rollback impossible. Second, even when weights are versioned, storing weights *separately* from feature transforms (`StandardScaler`, category vocabularies, input/output schema signatures) lets preprocessing drift silently ahead of the model artifact—producing subtle type/scale skew that throws zero HTTP errors.

**The core insight:** the registry unit is a **self-contained, immutable release bundle** (`weights + serialized feature transforms + input/output schema signature + training data hash + environment lock + reference PSI profile`), governed by semantic versioning (`MAJOR.MINOR.PATCH`) and atomic stage transitions (`Staging -> Production -> Archived`) where old champions are *archived*, never overwritten, enabling $<60\text{ s}$ deterministic rollback.

---

## 2. First-Principles Mechanics

### Anatomy of a Self-Contained Model Bundle

| Bundle Component | Why It Cannot Live Separately | Failure Prevented |
|---|---|---|
| **Model Weights + Graph** | Core inference state (`ONNX`, `safetensors`, `XGBoost JSON`) | Weight mismatch or arbitrary `pickle` code-execution risk |
| **Serialized Feature Transforms** | Encoders, imputers, scalers fit strictly on training split | Train-serve preprocessing skew across repos/containers |
| **Input/Output Signature** | Enforced column names, dtypes, nullability, output shape/range | Silent column-order swaps or float32/float64 coercion bugs |
| **Lineage & Data Hash** | Git SHA, DVC/Iceberg snapshot ID, hyperparameters, RNG seed | Unreproducible experiments and untraceable regressions |
| **Environment Digest** | Pinned Docker image SHA / `uv.lock` / CUDA & framework versions | Subtle numerical divergence after library upgrades |
| **Reference Drift Profile** | Training-data PSI bin edges + baseline calibration metrics | Gate 1/monitoring bin-drift bugs on evaluation batches |

### Semantic Versioning (`MAJOR.MINOR.PATCH`) & Stage State Machine

- **`MAJOR` (`1.x.x -> 2.0.0`):** Breaking contract change—new required input feature, dropped feature, output schema change, or prediction semantics flip (e.g., probability $\to$ class label or score range inversion). Requires coordinated caller rollout.
- **`MINOR` (`2.3.x -> 2.4.0`):** Backward-compatible retrain on newer data or improved architecture preserving exact input/output contract.
- **`PATCH` (`2.4.0 -> 2.4.1`):** Decision threshold calibration, metadata tag update, or serving runtime tuning with unchanged model contract.

**Stage Lifecycle:** `None (Registered) -> Staging -> Production -> Archived`.
When promoting version `v24` to `Production`, always set `archive_existing_versions=True` so `v23` moves cleanly to `Archived` (read-only, immediately loadable by explicit version URI `models:/fraud-detector/23`) rather than deleting it.

### Registry Platform Tradeoffs & Champion/Challenger Routing

| Platform | Lineage & Data Integration | Built-In Serving | Best Fit |
|---|---|---|---|
| **MLflow Registry** | Full (open-source, self-hosted/managed, `infer_signature`) | Yes (Docker/K8s/REST) | Cloud-agnostic teams wanting portability |
| **Databricks Unity Catalog** | Unified **data + feature + model** lineage in one ACL graph | Model Serving endpoints | Lakehouse/Databricks shops |
| **W&B Registry** | Strong DL charts, artifacts, sweeps | External serving needed | Deep learning research-to-prod teams |
| **SageMaker / Vertex AI MR** | Native S3/BigQuery pipeline lineage | Managed autoscaling endpoints | AWS- or GCP-committed stacks |

In **Champion/Challenger** verification, a router hashes `user_id` deterministically, scores Champion + Challenger (isolated async or split slice), logs both outputs alongside `model_version`, and gates progression (`1% -> 5% -> 20% -> 50% -> 100%`) before updating the `Production` pointer.

---

## 3. Worked Numerical / Trace Example

Trace a **semantic version + rollback state transition** across four releases of `fraud_scorer`:

| Event | Version | Stage Transition | Why This Version Bump & Rollback Target |
|---|---|---|---|
| Initial launch | `1.0.0` | `None -> Staging -> Production` | Baseline GBDT bundle (`24` features, output `P(fraud) in [0,1]`) |
| Weekly CT retrain | `1.1.0` | `None -> Staging -> Production` (`1.0.0 -> Archived`) | Same 24-feature schema, trained on +7 days of data (**MINOR**) |
| Threshold calibration | `1.1.1` | `None -> Staging -> Production` (`1.1.0 -> Archived`) | Identical weights; adjusted threshold `0.42 -> 0.48` (**PATCH**) |
| Buggy `1.2.0` canary | `1.2.0` | `Staging -> Production` (`1.1.1 -> Archived`), then **ROLLBACK** | At 20% traffic, `1.2.0` false-positive rate spikes $2.4\times$. Controller locates latest `Archived` (`1.1.1`), promotes `1.1.1 -> Production`, marks `1.2.0` tag `rollback_reason=fpr_spike` |
| New feature added | `2.0.0` | `Staging` (behind v2 endpoint) | Requires new mandatory `device_trust_score` input (**MAJOR**—cannot drop into v1 callers) |

Notice the recovery time: rolling back `1.2.0 -> 1.1.1` requires **zero retraining or Docker build**—it flips the registry pointer / K8s deployment tag to the immutable `1.1.1` bundle in $<60\text{ s}$.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class ModelSignature:
    required_features: tuple[str, ...]
    output_range: tuple[float, float] = (0.0, 1.0)

    def validate_payload(self, payload: Dict[str, Any]) -> None:
        missing = [f for f in self.required_features if f not in payload]
        if missing:
            raise ValueError(f"Schema signature mismatch; missing features: {missing}")


@dataclass
class ModelBundleVersion:
    name: str
    semver: str
    version_num: int
    git_commit: str
    data_snapshot_hash: str
    env_digest: str
    signature: ModelSignature
    stage: str = "None"  # None | Staging | Production | Archived
    tags: Dict[str, str] = field(default_factory=dict)


class InMemoryModelRegistry:
    """Deterministic registry enforcing signatures, immutable lineage, and safe rollback."""

    def __init__(self) -> None:
        self._versions: Dict[str, List[ModelBundleVersion]] = {}

    def register(self, bundle: ModelBundleVersion) -> ModelBundleVersion:
        if not (bundle.git_commit and bundle.data_snapshot_hash and bundle.env_digest):
            raise ValueError("Lineage incomplete: git_commit, data_snapshot_hash, and env_digest required")
        versions = self._versions.setdefault(bundle.name, [])
        if any(v.version_num == bundle.version_num for v in versions):
            raise ValueError(f"Duplicate version {bundle.version_num} for {bundle.name}")
        versions.append(bundle)
        return bundle

    def promote_to_production(self, name: str, version_num: int) -> None:
        versions = self._versions.get(name, [])
        target = next((v for v in versions if v.version_num == version_num), None)
        if target is None:
            raise KeyError(f"{name} v{version_num} not found")
        if target.stage != "Staging":
            raise RuntimeError(f"Must pass Staging gate before Production (current stage={target.stage})")
        for v in versions:
            if v.stage == "Production":
                v.stage = "Archived"  # Preserve prior champion for instant rollback
        target.stage = "Production"

    def transition_to_staging(self, name: str, version_num: int, validation_passed: bool) -> None:
        if not validation_passed:
            raise RuntimeError("Cannot enter Staging without passing automated validation gate")
        target = next(v for v in self._versions[name] if v.version_num == version_num)
        target.stage = "Staging"

    def rollback_to_last_archived(self, name: str, reason: str) -> ModelBundleVersion:
        versions = self._versions.get(name, [])
        archived = [v for v in versions if v.stage == "Archived"]
        if not archived:
            raise RuntimeError(f"No Archived champion available to roll back {name}")
        prev_champion = max(archived, key=lambda v: v.version_num)
        for v in versions:
            if v.stage == "Production":
                v.stage = "Archived"
                v.tags["rollback_reason"] = reason
        prev_champion.stage = "Production"
        prev_champion.tags["restored_from_archive"] = "true"
        return prev_champion

    def get_production(self, name: str) -> Optional[ModelBundleVersion]:
        return next((v for v in self._versions.get(name, []) if v.stage == "Production"), None)


if __name__ == "__main__":
    reg = InMemoryModelRegistry()
    sig = ModelSignature(required_features=("dti", "txn_5m"))
    v1 = ModelBundleVersion("fraud", "1.0.0", 1, "a1b2c3d", "dvc:88f1", "sha256:env1", sig)
    v2 = ModelBundleVersion("fraud", "1.1.0", 2, "e4f5a6b", "dvc:99a2", "sha256:env1", sig)
    reg.register(v1)
    reg.transition_to_staging("fraud", 1, validation_passed=True)
    reg.promote_to_production("fraud", 1)

    reg.register(v2)
    reg.transition_to_staging("fraud", 2, validation_passed=True)
    reg.promote_to_production("fraud", 2)
    print("Active before rollback:", reg.get_production("fraud").semver)

    restored = reg.rollback_to_last_archived("fraud", reason="canary_fpr_spike")
    print("Active after rollback:", restored.semver, "| v2 tag:", v2.tags)
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Weights-only registration** | Serving returns silent wrong scores despite identical model weights | Feature scaler/encoder was not bundled with weights inside registry artifact | Package preprocessing + weights + signature into one `Pipeline`/ONNX bundle |
| **Missing input signature** | Shuffled dictionary keys or missing column coerced to positional NaN | Serving endpoint passes positional array without schema name/type checks | Enforce MLflow/Pydantic `ModelSignature` validation at inference boundary |
| **Overwriting `Production` without archiving** | Rollback fails during incident because old weights were deleted/overwritten | Registry promoted new version without `archive_existing_versions=True` | Enforce immutable version numbers; never mutate or delete deployed artifacts |
| **Missing data snapshot lineage** | Identical Git commit reproduces a different AUC 3 months later | Registry logged code SHA & hyperparameters, omitted training data hash | Require `data_snapshot_hash` (DVC/Iceberg snapshot) before registration succeeds |
| **Alias-vs-version confusion** | Half of Kubernetes pods serve `v22` while half serve `v23` | Pods resolve mutable `Production` tag at different restart times | Bake immutable `model_version` into release manifest; roll back via explicit version |

**What breaks first in practice:** **mutable "latest" aliases and pickle deserialization coupling.** Loading `models:/fraud/Production` dynamically on pod startup causes split-brain versions during autoscaling, and saving raw `pickle`/`joblib` models without pinning `scikit-learn`/`numpy` minor versions causes unpickling crashes or silent numerical drift during rollback months later (prefer ONNX / `safetensors` / XGBoost JSON + locked container digests).

---

## 6. Interview Angles

### [Easy] What belongs inside a production model registry bundle besides the trained weights, and why?
A model artifact cannot run safely from weights alone. Every registered bundle must package: (1) **serialized preprocessing/feature transforms** (fit exclusively on the training fold), (2) an explicit **input/output schema signature** (feature names, dtypes, output bounds), (3) **full lineage** (Git commit, immutable training data hash/Iceberg snapshot, hyperparameters, RNG seed), (4) **environment lock** (container digest / library versions), and (5) **reference drift/calibration baselines**. Without transforms and environment locks, you cannot guarantee serving parity or reliable rollback months later.

**Cross-questions to expect:**
- *Why prefer ONNX or native XGBoost JSON over Python `pickle` for long-lived registry artifacts?* — `pickle` breaks across Python/sklearn minor upgrades and poses arbitrary-code-execution security risks; ONNX/native formats stay portable and deterministic.
- *What happens if you track hyperparameters and Git SHA in MLflow, but skip the dataset hash?* — You still cannot reproduce the run or diagnose whether a regression came from code or an upstream data change.

**Trap:** Thinking a model registry is just an S3 bucket of `.pt` or `.pkl` files.

### [Medium] Explain semantic versioning (`MAJOR.MINOR.PATCH`) for ML models and how `Staging -> Production -> Archived` enables $<60\text{ s}$ rollback.
Use `MAJOR` when breaking caller contracts (new required input feature, renamed output field, score semantics change), `MINOR` for backward-compatible retrains on fresh data with the same schema, and `PATCH` for threshold calibration or config tweaks. Keep artifacts immutable and transition stages atomically (`None -> Staging -> Production -> Archived`), always setting `archive_existing_versions=True` so the displaced champion remains immediately loadable. Deterministic rollback then reduces to re-promoting the latest `Archived` version and pointing traffic/K8s rollout tags to its pre-built image—zero retraining required.

**Cross-questions to expect:**
- *Why shouldn't inference pods pull `models:/name/Production` dynamically at pod boot time?* — If a horizontal autoscaler launches new pods mid-canary or mid-rollback, pods resolve different versions dynamically, creating an untraceable split fleet. Always pin explicit immutable version numbers (`v23`) in deployment manifests.
- *When must a `MINOR` retrain still go through full shadow/canary validation?* — Always; backward-compatible schemas can still shift score calibration or subgroup error rates on live traffic.

**Trap:** Deleting old `Production` versions on promotion or letting engineers promote directly from `None` to `Production` without automated `Staging` gates.

### [Hard] Your automated registry promoted `v24` to `Production`, rolled back to `v23` 15 minutes later due to an error spike, and then the nightly CT job trained and promoted `v25` over the same broken pipeline. How do you design promotion gates and rollback so this cannot happen?
Break the oscillation loop with three structural controls:
1. **Pre-training data contract gate:** Never start `train()` or register `v25` if upstream schema/null/row-count checks fail—stop bad data before it produces a bad artifact.
2. **Rollback circuit breaker & stage lock:** When `rollback_to_last_archived` fires, tag the failed version (`rollback_reason`), **lock auto-promotion** on that model family in the registry (`auto_promote_locked=true`), and require explicit post-mortem acknowledgment before `Staging -> Production` automation resumes.
3. **Version-pinned immutable serving images + debounce:** Build one immutable serving container per `model_version` (`fraud:v23`, `fraud:v24`), require sustained 3-window breaches before rollback, and check whether *both* `v23` and `v24` fail (indicating macro world drift rather than a bad deploy).

**Cross-questions to expect:**
- *How do you handle a `MAJOR` version bump (`v1 -> v2`) when downstream consumers cannot all upgrade simultaneously?* — Serve `v1` and `v2` side-by-side behind versioned endpoints (`/v1/score`, `/v2/score`) with a deprecation sunset window rather than flipping the registry stage in place.
- *How do Unity Catalog or LakeFS improve over standalone MLflow for lineage?* — They unify table/data snapshots and model artifacts inside one transactional governance and ACL graph, preventing the data pointer from drifting away from the model registry.

**Trap:** Relying on manual Slack announcements ("don't deploy tonight") instead of programmatic auto-promotion locks after a rollback.

---

## 7. Takeaways & Connections

- **Bundle everything required to execute identically:** Weights + preprocessing transforms + schema signature + data snapshot hash + environment digest + reference PSI profile.
- **Keep versions immutable and archive prior champions:** Pin explicit version numbers in deployment manifests and lock auto-promotion after any automated rollback.
- **Connections:** See [03 — Model Governance](03-model-governance.md) for the 4-gate compliance workflow and [09 — Production Diagnosis Playbook](09-production-diagnosis-playbook.md) for step-by-step incident triage when a newly promoted model misbehaves.
