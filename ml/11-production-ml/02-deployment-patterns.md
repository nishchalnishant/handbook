---
module: "11 — Production ML"
topic: "Deployment Patterns and Rollout Safety"
subtopic: "Shadow, Canary, Blue-Green, A/B Testing, Debounced Rollback SLOs, and Zero-Inflated PSI Monitoring"
prerequisites: ["01-mlops-lifecycle-and-monitoring.md", "../04-evaluation/06-ab-testing-experimentation.md"]
difficulty: "intermediate"
tags: ["deployment", "canary", "blue-green", "shadow", "ab-testing", "rollback", "psi", "zero-inflated"]
status: "unread"
---
# Deployment Patterns and Rollout Safety

```mermaid
flowchart TD
    CAND["Validated Model in Staging"] --> RISK{"Blast Radius & Regulatory Risk?"}
    RISK -->|"High-Stakes (Credit / Fraud / Medical)"| SH["1. Shadow Mode (0% User Impact, Isolated Compute)"]
    SH -->|"Agreement & Latency OK"| CAN["2. Canary Ramp (1% -> 5% -> 25% -> 100%)"]
    RISK -->|"Low-Stakes / Atomic Schema Switch"| BG["Blue-Green (Instant LB Swap, 2x Infra)"]
    CAN -->|"Guardrail Breach (Sustained)"| RB["Debounced Auto-Rollback -> Freeze Auto-Promote"]
    CAN -->|"Causal Business Lift Needed"| AB["3. User-Hashed A/B Test (Power + SRM Check)"]
```

## 1. The Problem & Intuition

An offline evaluation AUC gain of $+0.02$ never guarantees production safety. Real traffic brings malformed inputs, latency bottlenecks under concurrency, mobile-vs-web segment skew, and feedback effects that offline holdouts miss. Shipping a model straight to 100% of users (big-bang deploy) turns every subtle schema mismatch or latency regression into a full product outage. Conversely, leaving two environments running forever or copying 100% of traffic into shadow mode doubles your GPU bill.

**The core insight:** every rollout pattern trades **exposure risk**, **compute cost**, **time-to-confidence**, and **rollback speed**. Pairing staged rollouts (Shadow $\to$ Canary $\to$ A/B) with deterministic user hashing, debounced automated rollback SLOs, and numerically safe distribution checks (handling real-world edge cases like **zero-inflated features** where naive quantile binning crashes!) prevents both silent degradations and rollback thrashing.

---

## 2. First-Principles Mechanics

### Rollout Patterns Compared

| Pattern | Traffic Exposure | Compute Cost | Rollback Speed | Causal Business Signal? | Best Used When |
|---|---|---|---|---|---|
| **Shadow (Dark Launch)** | $0\%$ served to users (async copy logged) | $2\times$ inference compute | Instant (stop async tee) | **No** (users never see outputs) | High-stakes/new architectures validating latency & agreement |
| **Blue-Green** | Atomic $0\% \to 100\%$ switch | $2\times$ standing infra during cutover | **Seconds** (flip LB back) | No | Low-risk internal models or atomic schema switches |
| **Canary** | Progressive $1\% \to 5\% \to 25\% \to 50\% \to 100\%$ | $\sim 1.05\times$ initially | Fast (dial weight to $0\%$) | Partial (health + early guardrails) | Standard production deploys limiting blast radius |
| **A/B Test** | Fixed deterministic split (e.g., 50/50 or 90/10) | $1\times$ | Fast (end experiment) | **Yes** (power-sized causal lift) | Proving business KPI lift (CTR, conversion, margin) |

### Deterministic Hashing, Statistical Power & Novelty Traps

- **Consistent user bucketing:** Route by `hash(user_id + experiment_salt) % 10000` rather than `random.random()` per request so the same user never flips back and forth between Champion and Challenger predictions across page refreshes.
- **Power sizing & SRM:** For baseline conversion $p_1$ and minimum detectable effect $\Delta = p_2 - p_1$, two-proportion sample size per arm is:
  $$n \approx \frac{(z_{1-\alpha/2} + z_{\text{power}})^2 \left[p_1(1-p_1) + p_2(1-p_2)\right]}{(p_1 - p_2)^2}$$
  Always run a $\chi^2$ **Sample Ratio Mismatch (SRM)** test on observed vs. expected arm counts—if a 50/50 split lands at 48.8/51.2 ($p < 0.001$), treatment is crashing or dropping logs for a slice, invalidating the experiment.
- **Novelty & network interference:** Run user-facing A/B tests at least 1–2 full weekly cycles for novelty effects to decay; when users compete for shared inventory (rideshare, marketplace, social feeds), switch from user-level randomization to **cluster, geo, or switchback randomization**.

### Safe Rollback SLOs & The Zero-Inflated Quantile Binning Trap

Automated rollback monitors three signals simultaneously: **technical SLOs** (p99 latency, 5xx rate), **leading quality proxies** (prediction score drift, feature PSI, fallback rate), and **business guardrails** (conversion, false-positive dispute rate). Two engineering safeguards keep automation safe:
1. **Debounce & circuit-break rollbacks:** Require a sustained breach over a window (e.g., 3 consecutive 1-minute buckets above threshold) before rolling back, and lock automated promotion after 2 rollbacks so a flaky external metric never causes a deploy/rollback oscillation loop.
2. **Zero-inflated quantile PSI safety:** Production ML features are frequently sparse or zero-inflated (e.g., `refund_count_30d == 0` for 85% of users). Calling `np.percentile(x, np.linspace(0, 100, 11))` produces repeated bin edges `[0, 0, ..., 0, 1, 5]`, causing `np.histogram` or `np.digitize` to fail (`bins must be monotonically increasing` or zero-width buckets dividing by zero). Deduplicating with `np.unique` and anchoring outer bounds at `[-inf, +inf]` guarantees crash-free PSI computation on any sparse distribution.

---

## 3. Worked Numerical / Trace Example

### Part A: Canary Sizing & Rollback Budget

Suppose an e-commerce search ranker serves **2,000 QPS** ($\approx 172.8\text{M}$ requests/day) with baseline add-to-cart rate $p_1 = 0.040$ ($4.0\%$). You want to detect a relative $-5\%$ regression ($\Delta = -0.002$, i.e., $p_2 = 0.038$) at $\alpha = 0.05$ ($z_{0.975} = 1.96$) and $80\%$ power ($z_{0.80} = 0.84$):

$$n \approx \frac{(1.96 + 0.84)^2 \left[0.04(0.96) + 0.038(0.962)\right]}{(-0.002)^2} = \frac{7.84 \times (0.0384 + 0.03656)}{0.000004} = \frac{0.5877}{0.000004} \approx \mathbf{146{,}925\text{ requests per arm}}$$

At **5% canary** ($100\text{ QPS}$), collecting $147{,}000$ canary requests takes only $147{,}000 / 100 = 1{,}470\text{ s} \approx \mathbf{24.5\text{ minutes}}$—meaning you can catch a $5\%$ business regression before touching 95% of traffic, while still holding longer (e.g., 24 h–7 d) for smaller lifts and weekday/weekend seasonality.

### Part B: Zero-Inflated Quantile Binning Trace

Suppose reference training data for `chargeback_count_30d` has 10 values: `[0, 0, 0, 0, 0, 0, 0, 0, 1, 3]` (80% zeros).
- **Naive 4-bin quantiles (`[0, 25, 50, 75, 100]`):** returns `[0.0, 0.0, 0.0, 0.0, 3.0]`. Bin 0 `[0.0, 0.0)` and Bin 1 `[0.0, 0.0)` collapse to empty width! In `pd.qcut(..., duplicates='raise')` this throws `ValueError: Bin edges must be unique`; in `np.digitize` repeated `0.0` edges map all zeros into the last duplicate index, leaving earlier bins at count `0` and blowing up unsmoothed PSI.
- **Deduplicated `np.unique` edges + open tails:** `np.unique([0, 0, 0, 0, 3])` $\to$ `[0.0, 3.0]`, expanded to `[-inf, 0.0, +inf]` (or for discrete zero-heavy features, separating `== 0` vs. positive quantiles `[0.0, 1.0, 3.0]`). Every bin now has positive reference mass (`[0.8, 0.2]`) and zero crashes.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Sequence
import numpy as np


def deterministic_canary_bucket(entity_id: str, salt: str, canary_fraction: float) -> str:
    """Hash entity deterministically into [0, 10000) so user assignment never flickers."""
    if not 0.0 <= canary_fraction <= 1.0:
        raise ValueError("canary_fraction must be in [0, 1]")
    digest = hashlib.sha256(f"{salt}:{entity_id}".encode("utf-8")).hexdigest()
    bucket = int(digest[:8], 16) % 10_000
    return "canary" if bucket < int(canary_fraction * 10_000) else "champion"


def safe_quantile_psi(
    expected: np.ndarray,
    actual: np.ndarray,
    buckets: int = 10,
    eps: float = 1e-6,
) -> float:
    """Zero-inflation-safe PSI: deduplicates repeated quantile edges before histogramming."""
    exp = expected[~np.isnan(expected)]
    act = actual[~np.isnan(actual)]
    if exp.size == 0 or act.size == 0:
        raise ValueError("expected and actual must contain non-NaN values")

    raw_edges = np.quantile(exp, np.linspace(0.0, 1.0, buckets + 1))
    edges = np.unique(raw_edges)
    if edges.size < 2:
        # Degenerate constant reference: measure fraction differing from constant
        mismatch = float(np.mean(act != edges[0]))
        exp_pct = np.array([1.0 - eps, eps])
        act_pct = np.clip(np.array([1.0 - mismatch, mismatch]), eps, None)
        return float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))

    edges = edges.astype(np.float64)
    edges[0] = -np.inf
    edges[-1] = np.inf

    exp_counts, _ = np.histogram(exp, bins=edges)
    act_counts, _ = np.histogram(act, bins=edges)
    exp_pct = np.clip(exp_counts / float(exp.size), eps, None)
    act_pct = np.clip(act_counts / float(act.size), eps, None)
    return float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))


@dataclass
class DebouncedRollbackGuard:
    """Requires sustained consecutive window breaches before triggering rollback."""
    max_p99_ms: float = 150.0
    max_error_rate: float = 0.01
    max_psi: float = 0.25
    required_breaches: int = 3
    _consecutive_breaches: int = 0

    def evaluate_window(self, p99_ms: float, error_rate: float, psi: float) -> bool:
        breached = (
            p99_ms > self.max_p99_ms
            or error_rate > self.max_error_rate
            or psi > self.max_psi
        )
        self._consecutive_breaches = (self._consecutive_breaches + 1) if breached else 0
        return self._consecutive_breaches >= self.required_breaches


if __name__ == "__main__":
    # Zero-inflated feature (85% zeros) that crashes naive quantile-bin PSI
    rng = np.random.default_rng(7)
    exp_sparse = np.concatenate([np.zeros(850), rng.exponential(2.0, 150)])
    act_sparse = np.concatenate([np.zeros(700), rng.exponential(3.5, 300)])
    print("Zero-inflated safe PSI:", round(safe_quantile_psi(exp_sparse, act_sparse, buckets=10), 4))

    guard = DebouncedRollbackGuard()
    windows: Sequence[tuple[float, float, float]] = [(160, 0.002, 0.05), (165, 0.002, 0.06), (170, 0.003, 0.06)]
    print("Rollback trajectory:", [guard.evaluate_window(*w) for w in windows])
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Zero-inflated PSI crash** | Monitoring job raises `Bin edges must be unique` or returns `NaN`/`inf` | Repeated quantile breakpoints on sparse/zero-heavy features | Deduplicate breakpoints with `np.unique`, set `[-inf, +inf]` tails, smooth counts |
| **Shadow resource starvation** | Champion p99 latency spikes as soon as shadow mode starts | Shadow inference shares the same GPU/CPU pool or feature-store connection limit | Isolate shadow workers on separate compute and fire async with strict backpressure drop |
| **Non-random canary slice** | 5% canary looks great; 100% rollout tanks conversion | Canary routed only internal employees, desktop users, or one low-risk geo | Hash uniformly by `user_id` and validate slice parity (SRM check) before ramping |
| **Rollback oscillation loop** | System deploys $\to$ rolls back $\to$ redeploys every 10 minutes | Single-window spike triggers rollback, CT auto-retriggers immediately | Add **debounced breach window** ($N \ge 3$) and require human unlock after 2 rollbacks |
| **Static batching tail spike** | Throughput improves while p99 doubles at low QPS | Dynamic batcher `max_wait_ms` adds fixed delay when queue rarely fills | Tune `max_wait_ms` strictly against p99 SLO and bypass waiting when queue is idle |

**What breaks first in practice:** **graduating a canary on system health alone.** A bugged ranker or miscalibrated fraud classifier returns HTTP `200 OK` in 15 ms while silently harming conversion or blocking good users; canary promotion gates must include prediction-distribution checks and business guardrails, not just CPU/error-rate probes.

---

## 6. Interview Angles

### [Easy] Compare Shadow, Canary, and Blue-Green deployments for ML models. When do you pick each?
**Shadow** runs the challenger asynchronously on 100% of live traffic without serving its outputs—zero user risk, ideal for high-stakes credit/medical models or stress-testing a heavy new architecture, at $2\times$ compute cost and no user behavioral feedback. **Canary** shifts a small traffic slice ($1\%\to 5\%\to 25\%\to 100\%$) deterministically by user hash, capturing live user/business guardrails at low extra cost. **Blue-Green** keeps two identical environments for instant load-balancer rollback, useful for atomic schema transitions or low-risk internal tools, though exposing 100% of users on cutover makes it dangerous for unvalidated consumer rankers.

**Cross-questions to expect:**
- *Why not leave Shadow Mode running indefinitely if it has zero user risk?* — It doubles inference compute and logging cost with zero user value, and shadow can never measure how users react to different recommendations.
- *Why hash on `user_id` instead of `request_id` for a recommendation canary?* — Hashing by `request_id` gives the same user wildly inconsistent recommendations across page loads; hashing by `user_id` preserves session consistency.

**Trap:** Recommending Blue-Green for a consumer-facing feed ranker without a prior Shadow/Canary step.

### [Medium] You deploy a new model via 5% canary and business conversion drops 10% immediately. Walk through your immediate triage vs. long-term fix.
**First, roll back canary traffic to 0% immediately**—stop user harm before investigating. Second, verify whether the drop is a **serving/pipeline bug** (wrong container tag, missing feature, NaN embeddings, schema mismatch) vs. **offline-online gap** (temporal leakage in offline eval, candidate pool mismatch, wrong business proxy). Compare logged serving feature vectors against training distributions using zero-inflation-safe PSI/KS, and diff Champion vs. Challenger predictions on the exact same shadow/canary inputs.

**Cross-questions to expect:**
- *What if you run a canary for 2 hours, metrics look flat, and your PM asks to ramp to 100%?* — Push back with power analysis and seasonality: 2 hours misses diurnal and weekend behavioral shifts, and low canary volume may lack statistical power to detect a $-2\%$ regression.
- *Why did your PSI monitor crash on `days_since_last_order` right after launch?* — Sparse or zero-inflated distributions produce duplicate quantile breakpoints; `np.unique` edge deduplication fixes it.

**Trap:** Running SQL debugging queries for two hours while leaving 5% (or 100%) of users on a broken model.

### [Hard] Design an automated canary promotion & rollback controller that resists both false-positive flapping and silent drift regressions.
Combine three layers:
1. **Deterministic traffic splitting + SRM check:** Hash `user_id` into buckets and verify expected vs. observed sample counts via $\chi^2$ SRM check before evaluating KPIs.
2. **Multi-horizon guardrails:** Gate step ramps ($1\% \to 5\% \to 25\% \to 100\%$) on fast technical SLOs (p99 latency, 5xx error rate), intermediate ML health (prediction score PSI, fallback rate, calibration), and slower business guardrails sized by power analysis.
3. **Debounced rollback + state lock:** Trigger rollback only on sustained breaches (e.g., 3 consecutive 1-minute windows or lower confidence bound breach), distinguish **deploy bugs** (rollback to Champion) from **macro world shift** (when *both* Champion and Challenger fail on shifted traffic, do not roll back blindly—trigger emergency retrain/recalibration), and freeze auto-promotion after 2 rollbacks pending post-mortem.

**Cross-questions to expect:**
- *When is rolling back to the previous Champion actually the wrong move?* — During sudden external distribution shift (e.g., holiday surge or novel fraud attack) where the older Champion was trained on even staler data and performs worse than the Challenger.
- *How do you serve ML over REST vs. gRPC inside this architecture?* — Use REST+JSON for external browser/partner APIs; use gRPC+Protobuf for internal microservice hops (feature fetch, model server) to cut serialization overhead $3\text{–}7\times$.

**Trap:** Setting non-debounced instantaneous rollback triggers that oscillate endlessly on transient 30-second network blips.

---

## 7. Takeaways & Connections

- **Layer rollouts by risk:** Shadow validates latency and score parity safely; Canary validates live user guardrails cheaply; Blue-Green gives instant atomic cutover; A/B proves causal lift.
- **Make drift metrics numerically bullet-proof:** Deduplicate quantile bin edges with `np.unique` before computing PSI on zero-inflated production features.
- **Automate rollback with hysteresis:** Debounce transient spikes, lock auto-redeploy after repeated rollbacks, and verify Champion isn't equally stale under macro shift.
- **Next lesson:** [03 — Model Governance](03-model-governance.md) covers EU AI Act risk tiers, SR 11-7 validation, approval gates, immutable audit logs, and reference-locked PSI validation.
