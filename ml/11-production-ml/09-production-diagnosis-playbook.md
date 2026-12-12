---
module: "11 — Production ML"
topic: "Production ML Diagnosis Playbook"
subtopic: "Silent 200 OK Degradation, Train-Serve Skew, Label Delay, Feature Null Spikes, and Tail Latency Triage"
prerequisites: ["01-mlops-lifecycle-and-monitoring.md", "02-deployment-patterns.md", "04-real-time-and-streaming-ml.md", "06-feature-store-architecture.md"]
difficulty: "intermediate"
tags: ["debugging", "incident-response", "triage", "train-serve-skew", "data-drift", "concept-drift", "latency"]
status: "unread"
---
# Production ML Diagnosis Playbook

```mermaid
flowchart TD
    INC["Incident: Quality Drop or KPI Regression (HTTP 200 OK)"] --> PACE{"Sudden (<1h) or Gradual (Days/Weeks)?"}
    PACE -->|"Sudden (<1h)"| DEPLOY{"Recent Model / Config / Schema Change?"}
    DEPLOY -->|"Yes"| RB["Immediate Rollback to Archived Champion + Diff Feature Snapshots"]
    DEPLOY -->|"No"| PIPE["Check Feature Null Spike, Redis Lag, Label Join Pipeline"]
    PACE -->|"Gradual (Days/Weeks)"| LABELS{"Ground-Truth Labels Available?"}
    LABELS -->|"No (Delayed)"| PROXY["Check Prediction Score PSI + Feature PSI + Proxy Metrics"]
    LABELS -->|"Yes"| DRIFT{"Input Feature PSI > 0.25?"}
    DRIFT -->|"Yes"| DATA["Data / Upstream Drift -> Inspect ETL Before Retraining"]
    DRIFT -->|"No"| CONCEPT["Concept Drift P(Y|X) -> Recent Window / Weighting + Retrain"]
```

## 1. The Problem & Intuition

Traditional software outages announce themselves loudly with `500` errors, stack traces, and crashing pods. ML production failures are overwhelmingly **silent `200 OK` degradations**: the serving endpoint responds in 18 ms with valid JSON while predicting garbage—because an upstream ETL job started emitting `null` for `user_7d_spend`, a feature store timed out and fell back to `0.0`, a label-join pipeline dropped 40% of positive conversions, or seasonal behavior shifted $P(Y \mid X)$.

When paged during an incident (or probed in a staff-level interview), jumping straight to *"let's retrain the model with more layers"* wastes hours or bakes corrupt data into production weights. **The core insight:** triage ML incidents strictly along two axes—**time profile (sudden vs. gradual)** and **observability boundary (infra/pipeline $\to$ features $\to$ predictions $\to$ labels)**—stabilizing user harm via rollback *before* diagnosing root cause.

---

## 2. First-Principles Mechanics

### The Five-Step Triage Sequence

Every production ML incident follows a deterministic checklist:
1. **Stabilize first:** If a recent deploy/config pushed KPIs down, **roll back immediately** to the archived champion before running forensic SQL.
2. **Classify the onset:** Sudden ($<1\text{ h}$) points to deployment bugs, schema breaks, Redis outages, or label-pipeline drops; gradual (days–weeks) points to data drift, concept drift, or feedback loops.
3. **Verify evaluation integrity before blaming the model:** Check whether the *label ingestion pipeline* broke (e.g., delayed chargebacks or broken attribution join making healthy predictions look inaccurate).
4. **Bisect features vs. weights:** Compare live logged feature vectors against the training baseline (reference-locked PSI, KS distance $D$, null rates) and feed an identical request batch into old vs. new containers.
5. **Isolate by segment:** Aggregate accuracy/AUC routinely hides catastrophic regressions confined to one slice (e.g., iOS v18 clients sending `"US"` vs `"usa"`, or one merchant category).

### Symptom-to-Root-Cause Diagnostic Matrix

| Observed Symptom | Most Likely Root Cause | Decisive Diagnostic Check | Immediate Mitigation & Fix |
|---|---|---|---|
| **Sudden KPI drop post-deploy (<1 h)** | Buggy model bundle, threshold flip, or container mismatch | Compare Champion vs. Challenger scores on identical shadow batch | Roll back to archived version; pin transforms inside single container |
| **Silent `200 OK` decay, feature null spike** | Upstream ETL failure, schema rename, or Redis TTL expiry | Check `feature_null_rate` & `feature_age_seconds` per feature | Restore upstream feed / fallback cache; enforce pre-write data contract |
| **Offline AUC 0.86, live A/B CTR flat** | **Train-serve skew**, temporal leakage, or candidate-pool mismatch | KS/PSI comparing logged live features vs. offline training features | Fix aggregation window/null defaults; validate temporal split & candidate pool |
| **Accuracy drops over weeks, feature PSI $< 0.1$** | **Concept drift** ($P(Y \mid X)$ shifted; fraudsters adapted / macro shift) | Slice residuals over time & check calibration curves on fresh labels | Retrain on shorter/recency-weighted window; update threshold or features |
| **Apparent precision collapse, predictions normal** | **Label delay / broken label join** (evaluation artifact) | Check label volume, join match rate, and embargo window completeness | Exclude immature label window; fix join pipeline (do *not* retrain!) |
| **p99 latency spikes 80 ms $\to$ 350 ms, p50 flat** | Tail cause: GC pauses, Redis hot-key pressure, batch queue wait | Distributed span trace across feature fetch, ANN, and model server | Add 10% Redis timeout + circuit breaker, local hot-key cache, cap batch wait |

### Why Component p99s & Raw KS p-Values Mislead Under Scale

Two analytical traps frequently derail triage:
1. **KS p-value alert fatigue:** At $N = 10^6$ rows, `ks_2samp` yields $p < 10^{-10}$ for an irrelevant $0.002$ mean shift. Always threshold on **effect size** (KS distance $D > 0.15$ or reference-locked $\text{PSI} > 0.25$), never raw $p$-values.
2. **Un-composable p99s:** A request can hit normal per-stage p99s individually yet suffer 350 ms end-to-end due to **inter-stage queueing**, **connection-pool exhaustion**, or **correlated GC pauses**—trace full request spans and inspect queue/wait times between stages.

---

## 3. Worked Numerical / Trace Example

Suppose an e-commerce ranking service has a normal **100 ms SLA** (p50 $= 38\text{ ms}$, p99 $= 82\text{ ms}$) and suddenly alerts on **p99 $= 350\text{ ms}$** while **p50 stays at $39\text{ ms}$**, and simultaneously conversion on mobile drops **$-12\%$**. Let us trace the numbers cleanly:

1. **Median unchanged ($38 \to 39\text{ ms}$), p99 jumped $4.3\times$ ($82 \to 350\text{ ms}$):**
   - Rules out global model slowdown (which would lift p50 too). Points directly to a **tail path** affecting $\sim 1\text{–}5\%$ of requests.
2. **Span breakdown on slow $>300\text{ ms}$ traces:**
   - Redis feature fetch: p50 $= 4\text{ ms}$, **p99 $= 260\text{ ms}$** (previously $9\text{ ms}$).
   - Model inference: p50 $= 20\text{ ms}$, p99 $= 35\text{ ms}$.
   - Diagnosis: **Redis hot-key / connection-pool saturation** (or eviction pause) on a subset of requests, amplified because timeout was misconfigured to `300 ms` instead of `10 ms`!
3. **Why did mobile conversion drop $-12\%$ despite HTTP `200 OK`?**
   - Inspecting feature-null telemetry sliced by `platform`: desktop `session_clicks_5m` null rate $= 0.4\%$; **mobile `session_clicks_5m` null rate $= 62\%$** (after an app release changed `device_id` casing to uppercase, missing Redis keys!).
   - With `62%` null features filled with `0.0` (and un-capped `300 ms` Redis retries on missing keys), the ranker served irrelevant cold defaults to mobile users with `200 OK`.
   - **Resolution:** (1) Cap Redis timeout at `10 ms` behind a circuit breaker to restore p99 $< 85\text{ ms}$ immediately; (2) canonicalize `device_id.lower()` at ingestion and serving; (3) add a per-segment `null_rate` alert (`> 2%`) so client schema changes page engineering within 5 minutes.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List
import numpy as np


@dataclass(frozen=True)
class FeatureTelemetry:
    null_rate: float
    psi_vs_train: float
    ks_distance: float


def triage_incident(
    recent_deploy_minutes_ago: int | None,
    p50_ms: float,
    p99_ms: float,
    baseline_p99_ms: float,
    label_join_rate: float,
    feature_telemetry: Dict[str, FeatureTelemetry],
    score_psi: float,
    delayed_label_auc_drop: float,
) -> List[str]:
    """Deterministic production ML incident triage decision tree."""
    actions: List[str] = []

    # 1. Sudden deployment check
    if recent_deploy_minutes_ago is not None and recent_deploy_minutes_ago <= 120 and score_psi > 0.20:
        actions.append("IMMEDIATE_ROLLBACK: Recent deploy shifted score distribution (score PSI > 0.20).")

    # 2. Tail latency vs global latency check
    if p99_ms > baseline_p99_ms * 2.0:
        if p50_ms < baseline_p99_ms * 0.6:
            actions.append("TAIL_LATENCY_INVESTIGATION: p99 spiked while p50 stayed flat -> check Redis timeouts, GC, or hot keys.")
        else:
            actions.append("SYSTEMIC_LATENCY_SPIKE: Both p50 and p99 degraded -> check GPU/CPU saturation or batching config.")

    # 3. Label pipeline sanity before trusting offline/online accuracy drop
    if label_join_rate < 0.90:
        actions.append("DO_NOT_RETRAIN: Label join rate dropped below 90%; fix evaluation/label pipeline first.")

    # 4. Feature pipeline null spike & drift checks
    for feat, tel in feature_telemetry.items():
        if tel.null_rate > 0.05:
            actions.append(f"PIPELINE_BUG [{feat}]: Null rate={tel.null_rate:.1%} -> inspect upstream ETL / client schema.")
        elif tel.psi_vs_train > 0.25 or tel.ks_distance > 0.15:
            actions.append(f"DATA_DRIFT [{feat}]: PSI={tel.psi_vs_train:.2f}, KS={tel.ks_distance:.2f} -> verify units before retrain.")

    # 5. Concept drift check (features stable, true label performance dropped)
    max_feat_psi = max((t.psi_vs_train for t in feature_telemetry.values()), default=0.0)
    if delayed_label_auc_drop > 0.03 and max_feat_psi < 0.15 and label_join_rate >= 0.90:
        actions.append("CONCEPT_DRIFT: Inputs stable but label AUC dropped -> schedule recency-weighted retrain.")

    if not actions:
        actions.append("CHECK_SEGMENTS_AND_POWER: Aggregate healthy; slice telemetry by platform/geo and check A/B power.")
    return actions


if __name__ == "__main__":
    scenario = triage_incident(
        recent_deploy_minutes_ago=None,
        p50_ms=39.0,
        p99_ms=350.0,
        baseline_p99_ms=82.0,
        label_join_rate=0.98,
        feature_telemetry={
            "session_clicks_5m": FeatureTelemetry(null_rate=0.62, psi_vs_train=0.41, ks_distance=0.58),
            "account_age_days": FeatureTelemetry(null_rate=0.001, psi_vs_train=0.03, ks_distance=0.02),
        },
        score_psi=0.28,
        delayed_label_auc_drop=0.0,
    )
    for step in scenario:
        print("-", step)
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Retraining during a pipeline outage** | Freshly retrained model performs terribly once upstream feed recovers | Null spike or unit bug triggered CT without checking data contracts | Check `null_rate`, schema, and `label_join_rate` *before* ever triggering retrain |
| **Ignoring slice-level regressions** | Overall CTR/AUC looks flat while mobile iOS or high-value slice collapses | Dominant majority traffic masks a 15% regression in a 5% segment | Slice every monitoring dashboard by platform, geo, and entity tier |
| **Chasing mean GPU utilization on p99 bugs** | Mean GPU util is 45% while p99 latency breaches 400 ms | Tail requests queue behind hot partitions, cold starts, or Redis GC pauses | Profile tail spans ($>p95$), cap dependency timeouts, and track queue wait time |
| **Conflating data drift with concept drift** | Team retrains weekly, yet fraud recall keeps sliding | $P(X)$ is unchanged while $P(Y \mid X)$ shifted; model needs fresh features/window | Audit false-negative error slices and shorten training window / weight recent labels |
| **Debugging live before rolling back** | Users absorb 3 hours of bad recommendations during SQL triage | Engineers prioritize finding root cause over stopping user harm | Roll back to archived champion first; debug offline on shadow/logged snapshots |

**What breaks first in practice:** **missing request-time feature logging.** When production KPIs diverge from offline validation, teams without logged served feature vectors spend days guessing whether the defect came from Redis staleness, JSON-to-float coercion, or user behavior shift—whereas comparing logged serving snapshots against offline feature tables bisects train-serve skew in 10 minutes.

---

## 6. Interview Angles

### [Easy] Your dashboard shows model precision dropped sharply since yesterday. What is the first distinction you check before touching model weights?
First check **onset speed and evaluation integrity**: was there a recent deployment/config change in the last hour (roll back immediately if yes), and did the **label pipeline** break (label join drop, delayed attribution, or schema change)? A broken label join makes a completely healthy model look broken. Next, inspect **input feature null rates and reference-locked PSI**; an upstream pipeline dropping features or changing units is far more common overnight than genuine real-world concept drift.

**Cross-questions to expect:**
- *If input PSI on a key feature spiked to 0.45 overnight, do you immediately retrain?* — No! Overnight spikes usually signal an ETL unit change (`cents -> dollars`), timezone bug, or client formatting bug. Retraining bakes the bug into production weights.
- *What if you have no ground-truth labels for 30 days?* — Monitor feature null rates, feature PSI, prediction score histogram drift, and fast behavioral proxy metrics (e.g., manual review overrides or bounce rate).

**Trap:** Jumping straight to retraining or adding model complexity before validating upstream features and label joins.

### [Medium] Offline validation AUC is 0.85 (temporal split), feature parity looks clean, yet live A/B test CTR is flat. What could be happening?
Four production mechanisms explain flat live lift despite strong offline AUC:
1. **Candidate pool mismatch:** Offline AUC ranked logged historical candidates, whereas in production Stage 1 retrieval surfaces a tighter/different candidate slate where ranking headroom is minimal.
2. **Substitution / session ceiling effect:** Users have a fixed click budget per session; better ranking shifts *which* item is clicked without raising aggregate CTR (check revenue, watch-time, or NDCG@1 instead of raw CTR).
3. **Calibration & downstream threshold mismatch:** AUC measures pure ordering, not probability calibration—if downstream blending multiplies `pCTR * bid` or `pCTR * margin`, miscalibration degrades final slate decisions.
4. **Statistical underpowering or SRM:** Check the A/B confidence interval and $\chi^2$ SRM before concluding "zero effect."

**Cross-questions to expect:**
- *How do you check whether Stage 1 retrieval vs. Stage 2 ranking caused the gap?* — Run an interleaved ranking test or log the live candidate set scored by both Champion and Challenger in shadow mode.
- *Why did you verify a temporal split first?* — A random `train_test_split` leaks future temporal trends into offline AUC, creating a fake 0.85 offline benchmark.

**Trap:** Assuming "flat A/B CTR" automatically means a train-serve skew bug.

### [Hard] Walk through diagnosing a p99 latency jump from 80 ms to 350 ms in a recommendation API when p50 stayed flat at 40 ms and every individual microservice's reported p99 looks normal.
When **p50 stays flat and p99 jumps $4\times$**, look strictly at **tail causes and inter-span gaps** (never global model complexity or average CPU):
1. **Why individual stage p99s look fine while end-to-end blows up:** Per-stage p99s do not capture requests hitting unlucky *combinations* across stages, nor time spent *between* instrumented spans—thread-pool queueing, DNS lookups, connection-pool waits, or Python/JVM GC pauses before the handler enters timed code.
2. **Bisect the tail fraction:** Filter distributed traces strictly for requests $>250\text{ ms}$ and inspect total wall-clock gaps between gateway $\to$ feature fetch $\to$ ANN $\to$ ranker $\to$ response.
3. **Common culprits & fixes:** Hot Redis key / cache stampede (mitigate with staggered TTLs, local 2 s in-process hot-key cache, and 10 ms timeout + circuit breaker); dynamic batcher waiting under burst queue buildup (cap `max_wait_ms` and shed excess queue); or cold-start pods receiving traffic before weights finish warming (enforce inference-verified `/ready` probes).

**Cross-questions to expect:**
- *Why does adding synchronous retries to a timed-out Redis call make a p99 spike worse?* — Under Redis saturation, 3 retries multiply QPS on the struggling cluster $3\times$ (retry storm) and blow the 100 ms SLA budget deterministically.
- *How do you prevent cache stampedes (thundering herd) on popular item embeddings?* — Stagger TTL jitter across keys and use probabilistic early refresh / single-flight request coalescing.

**Trap:** Looking at mean CPU/GPU utilization (`45%`) and declaring the cluster unburdened while tail queues saturate a single connection pool or hot shard.

---

## 7. Takeaways & Connections

- **Stabilize before forensics:** Roll back suspicious recent deploys first, then inspect onset speed (sudden vs. gradual), label join health, and feature null rates.
- **Guard against analytical traps:** Threshold drift alerts on effect size (PSI / KS distance $D$), never big-data KS p-values; slice every metric by platform/cohort; trace tail requests including inter-span queueing.
- **Log what you serve:** Request-time feature snapshots turn multi-day train-serve skew hunts into a 10-minute distribution diff.
- **Module review & study aids:** Return to [README.md](README.md), [`_comparison.md`](_comparison.md), [`_interview-questions.md`](_interview-questions.md), and [`_revision.md`](_revision.md); for whiteboarding end-to-end case studies, see [`../13-system-design/README.md`](../13-system-design/README.md).
