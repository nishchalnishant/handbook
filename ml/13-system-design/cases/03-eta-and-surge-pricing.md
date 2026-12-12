---
module: "13 — ML System Design"
topic: "ETA & Surge Pricing"
subtopic: "Asymmetric Loss, Road-Graph Residual Modeling, H3 Supply/Demand & Hysteresis"
prerequisites: ["../01-ml-system-design-framework.md", "../02-ml-engineering-and-patterns.md"]
difficulty: "intermediate"
tags: ["system-design", "eta", "surge-pricing", "h3", "quantile-regression", "marketplace"]
status: "unread"
---
# Ride-Hailing ETA Prediction & Dynamic Surge Pricing

```mermaid
flowchart LR
    R["Rider Request<br/>(Origin, Dest)"] --> GW["API Gateway<br/>(p99 < 500 ms)"]
    D["Driver GPS Pings<br/>(Every 4s -> Map Match)"] --> FS["Real-Time Feature Store<br/>(Redis: Segment Speeds + H3 SDR)"]
    GW --> RT["OSRM / Routing Engine<br/>(Baseline Route ETA)"]
    RT --> ETA["ETA Model Server<br/>(LightGBM / DeepETA Residual)"]
    FS --> ETA
    ETA -->|"Timeout >400 ms"| FB["Fallback Hierarchy<br/>(Grid Cache -> Historical -> Free-Flow)"]
    FS -->|"30-60s Tick"| SURGE["Surge Pricing Engine<br/>(Smoothed H3 SDR + Elasticity)"]
    ETA --> MATCH["Dispatch & Price Quote"]
    SURGE --> MATCH
```

## 1. The Problem & Intuition

Ride-hailing marketplaces run two tightly coupled real-time ML systems on every trip request: **ETA prediction** (used for rider display, driver dispatch, and upfront pricing) and **dynamic surge pricing** (used to clear local supply/demand imbalances across `700+` cities at `5M+` trips/day and `<500 ms` P99 latency).

Two subtleties break naive implementations immediately:
1. **Symmetric error is wrong for ETA:** Underpredicting (`"3 min"` when pickup takes `7 min`) causes rider cancellations and driver ratings drops, whereas overpredicting (`"8 min"` when it takes `6 min`) merely feels fast. Training with standard MSE treats both directions equally—production ETA uses asymmetric or upper-quantile loss (`p50`/`p75` + `p10–p90` interval).
2. **Reactive surge oscillates:** Raising price immediately when `drivers / requests < 1` pulls drivers into the hex cell minutes later, flipping the cell into oversupply, dropping surge back to `1.0x`, driving drivers out again, and repeating. Surge pricing is a **delayed-feedback control loop**, requiring spatial smoothing, temporal hysteresis, and supply-response elasticity rather than raw threshold rules.

---

## 2. First-Principles Mechanics

### Latency Budget & Two-Path Separation

To stay safely inside a `<500 ms` P99 quote budget (`~310 ms` nominal budget leaving `190 ms` headroom):
- **Routing (`~80 ms`):** Deterministic shortest-path graph engine (OSRM/Valhalla) computes the baseline road sequence and free-flow/historical duration. ML does **not** replace Dijkstra/A* at `100K` QPS—ML predicts the **traffic residual** and confidence interval over precomputed route + H3 features.
- **Feature Assembly (`<50 ms`):** Single batched `Redis` fetch pulling live 1-minute segment speed ratios (from `4s` driver GPS pings map-matched via HMM/Viterbi), cyclical time encodings (`sin/cos` of hour & weekday), weather, and nearby venue events.
- **ETA Inference (`<20–100 ms`):** Per-city **LightGBM** (`~5 ms`, Huber or quantile loss) as primary tier; **DeepETA** (Transformer over deduplicated H3 route cell sequences) for mega-cities; **GNN** reserved for async upstream segment-speed forecasting. Precomputed OD-grid caching covers `~30%` of hot routes (airport <-> downtown) in `<5 ms`.

### Asymmetric ETA Loss & Uncertainty Intervals

$$\mathcal{L}_{\text{asym}}(\hat{y}, y) = \begin{cases} \alpha (\hat{y} - y)^2, & \hat{y} > y \text{ (early)} \\ \beta (\hat{y} - y)^2, & \hat{y} < y \text{ (late)} \end{cases}, \quad \beta > \alpha$$

Or fit quantile models at `p10 / p50 / p90` (optionally wrapped with **conformal prediction**) to surface calibrated intervals (`"8–12 min"`) and widen dispatch buffers when route-deviation probability is high.

### H3 Hexagonal Cells, Elasticity & Surge Control

Discretize cities with **H3 hexagonal cells** (resolution `7` `~1.4 km^2`, resolution `9` `~0.1 km^2`) because all six neighbors are equidistant—avoiding the $\sqrt{2}$ diagonal anisotropy of square grids—and compute smoothed **Supply/Demand Ratio (SDR)**:

$$\text{SDR}_{\text{smooth}}(c, t) = 0.6 \cdot \text{SDR}(c, t) + 0.4 \cdot \frac{1}{|\mathcal{N}(c)|} \sum_{k \in \mathcal{N}(c)} \text{SDR}(k, t), \qquad \text{SDR}(c, t) = \frac{\text{drivers}(c, t)}{\text{requests}(c, t) + \epsilon}$$

Using historical price-variation log-log regressions ($\epsilon_d = \frac{\Delta Q / Q}{\Delta P / P} \approx -0.5 \text{ to } -1.5$ for riders, $+0.3 \text{ to } +0.8$ for driver supply), optimize multiplier $m_t$ for `completed_trips * fare - lambda * unfulfilled - mu * cancellations` subject to **non-negotiable guardrails**: per-city regulatory caps, maximum step delta per tick (e.g., $\pm 0.3\times$ per minute), and sustained-shortage hysteresis (`>3–5 min` before ramping).

---

## 3. Worked Numerical / Trace Example

### Part A: H3 Spatial Smoothing + Elasticity Clearing Multiplier

Suppose H3 cell $c$ (`Downtown Arena` at concert exit) has `18` open drivers and `40` rider requests in a 60-second window, while its 6 ring-1 neighbors average `24` drivers and `24` requests:
1. **Raw vs. Spatially Smoothed SDR:**
   $$\text{SDR}_{\text{raw}}(c) = \frac{18}{40} = 0.45, \qquad \text{SDR}_{\text{neighbors}} = \frac{24}{24} = 1.00$$
   $$\text{SDR}_{\text{smooth}}(c) = 0.6(0.45) + 0.4(1.00) = 0.27 + 0.40 = 0.67$$
   Spatial smoothing prevents a razor-sharp `2.5x` cliff right across the street from a `1.0x` neighbor cell.
2. **Elasticity Sizing to Clear the Market:**
   To lift `SDR` from `0.67` toward `1.0` (`1.0 / 0.67 = 1.49x` relative gap), suppose rider demand elasticity is $\epsilon_d = -0.8$ and driver supply elasticity is $\epsilon_s = +0.4$ (combined gap-closing elasticity $\epsilon_{\text{net}} = |\epsilon_d| + \epsilon_s = 1.2$). A price increase $\Delta P / P$ closes the log-ratio by $\approx \epsilon_{\text{net}} (\Delta P / P)$:
   $$\frac{\Delta P}{P} \approx \frac{1 - 0.67}{1.2} = \frac{0.33}{1.2} = 0.275 \implies m_{\text{target}} = 1.28\times$$
   Respecting a step-change clamp of `+0.25x` per 60s tick (from current `1.0x`), the engine posts `1.25x` now instead of jumping straight to `2.0x`.

### Part B: ETA Residual & Fallback Check

Suppose OSRM reports a baseline route time of `14.0 min` (`840 s`), and the live traffic ratio on segments is `0.80` (20% slower than free-flow), so LightGBM predicts residual `+3.2 min` (`17.2 min` median, `p10 = 15.0 min`, `p90 = 20.5 min`). If Redis times out past `400 ms`, the serving tier drops seamlessly to the cached 5-minute OD grid (`16.5 min`) or free-flow prior rather than failing the booking flow.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
from dataclasses import dataclass


def cyclical_time_features(hour: int, day_of_week: int) -> tuple[float, float, float, float]:
    """Encode cyclic time without 23->0 boundary discontinuities."""
    h_rad = 2.0 * math.pi * (hour % 24) / 24.0
    d_rad = 2.0 * math.pi * (day_of_week % 7) / 7.0
    return math.sin(h_rad), math.cos(h_rad), math.sin(d_rad), math.cos(d_rad)


@dataclass
class SurgeController:
    max_cap: float = 3.0
    max_step_delta: float = 0.25
    demand_elasticity: float = -0.8
    supply_elasticity: float = 0.4

    def next_multiplier(
        self,
        own_drivers: int,
        own_requests: int,
        neighbor_sdrs: list[float],
        prev_multiplier: float = 1.0,
    ) -> float:
        own_sdr = own_drivers / max(own_requests, 1)
        nbr_avg = sum(neighbor_sdrs) / len(neighbor_sdrs) if neighbor_sdrs else own_sdr
        smooth_sdr = 0.6 * own_sdr + 0.4 * nbr_avg

        if smooth_sdr >= 1.0:
            raw_target = 1.0
        else:
            net_elasticity = abs(self.demand_elasticity) + self.supply_elasticity
            pct_lift = (1.0 - smooth_sdr) / net_elasticity
            raw_target = 1.0 + pct_lift

        bounded_target = min(max(raw_target, 1.0), self.max_cap)
        delta = bounded_target - prev_multiplier
        clamped_delta = max(-self.max_step_delta, min(self.max_step_delta, delta))
        return round(prev_multiplier + clamped_delta, 2)


def eta_with_fallback(
    ml_predict_fn,
    cached_grid_min: float | None,
    historical_od_min: float | None,
    free_flow_min: float,
) -> tuple[float, str]:
    """Graceful degradation hierarchy guaranteeing <500 ms ETA availability."""
    try:
        return float(ml_predict_fn()), "ml_model"
    except TimeoutError:
        if cached_grid_min is not None:
            return cached_grid_min, "precomputed_grid"
        if historical_od_min is not None:
            return historical_od_min, "historical_od"
        return free_flow_min, "free_flow_fallback"


if __name__ == "__main__":
    ctrl = SurgeController()
    m1 = ctrl.next_multiplier(own_drivers=18, own_requests=40, neighbor_sdrs=[1.0] * 6, prev_multiplier=1.0)
    assert abs(m1 - 1.25) < 1e-6, m1

    def slow_model() -> float:
        raise TimeoutError("Redis timed out")

    eta, src = eta_with_fallback(slow_model, cached_grid_min=16.5, historical_od_min=15.0, free_flow_min=12.0)
    assert eta == 16.5 and src == "precomputed_grid"
    print(f"Smoothed surge step: {m1}x | Fallback ETA: {eta} min ({src})")
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Surge Oscillation** | Cell flips `1.0x -> 2.0x -> 1.0x` every 5 min | Delayed driver travel response meets purely reactive SDR rule | Temporal hysteresis (`>5 min` sustained shortage), step-delta clamps, supply-lag forecasting |
| **New Road / Map Drift** | Segment residuals jump suddenly in one corridor | Construction or turn-restriction changes outdate road graph | Subscribe to map-change feeds, invalidate OD caches, alert on per-segment error residuals |
| **Driver Supply Gaming** | Artificial spikes when drivers go offline together | Coordinated sign-off triggers surge before drivers log back on | Require sustained shortage + exclude recently-offline drivers from local bonus |
| **Black-Swan Weather / NYE** | 10x traffic + snow collapses both ETA accuracy and Redis | Out-of-distribution speeds + speculative browsing load | Pre-provision event capacity, shed non-booking ETA calls, live residual ratio override |
| **Marketplace A/B Interference** | Rider-level test overstates surge lift | Treatment & control riders compete for the exact same driver pool | Use **switchback** (time-window) or **region/city-level** randomization |

**What breaks first in practice:** **Stale live traffic state and feedback-loop dispatch bias**. On peak nights (New Year's Eve, sudden storms), the system stays up with 99.99% availability while quoting confidently wrong ETAs trained on normal weeks—making a live rolling residual multiplier (e.g., multiplying base predictions by recent city error ratio) and priority load-shedding on map-browsing calls indispensable.

---

## 6. Interview Angles

### [Easy] Why use H3 hexagonal cells instead of square grids for surge pricing?
Square grids have unequal distances to axial vs. diagonal neighbors ($\sqrt{2}\times$ farther), introducing anisotropic smoothing bias at corners. Hexagons are equidistant to all six neighbors and offer clean global IDs for Redis keys and fast k-ring smoothing, though parent-child hex containment is approximate rather than exact like quadtrees (`S2` is still preferred for exact range/radius nearest-driver queries).

**Cross-questions to expect:**
- *How do you pick H3 resolution?* -> By event density, not geometry: dense urban cores support resolution 8–9 while sparse suburbs need resolution 6–7 so SDR doesn't divide tiny noisy counts.

**Trap:** Over-arguing geometric elegance while ignoring sample-size stability per cell.

### [Medium] Road networks are graphs—why not run a GNN on every live ETA request?
The routing engine (OSRM/Valhalla) already solves shortest-path graph traversal deterministically. Running multi-hop graph convolutions on `100K` QPS blows a `<20 ms` ML latency budget. Instead, use GNNs **offline/streaming** to update per-segment speed priors every 1–5 minutes, and let a fast `<10 ms` LightGBM/MLP predict the trip-level residual on top of the router's baseline ETA.

**Cross-questions to expect:**
- *What happens if Redis times out while fetching live segment speeds?* -> Fall back cleanly to precomputed OD grids -> historical hour-of-week averages -> free-flow distance speed, guaranteeing a fast quote on the booking path.

**Trap:** Proposing live SQL joins or heavy GNN inference inside the synchronous request path.

### [Hard] Surge pricing raises revenue by 6% but drops trip completion rate by 2%. Should you roll back?
Not automatically. In a supply-constrained market, the no-surge baseline's completion metric is distorted by unfulfilled low-willingness-to-pay requests that congest dispatch; shedding marginal demand can raise driver utilization, lower pickup wait times, and increase net marketplace value (`fulfilled trips * fare`). However, you **must segment shed demand** by geography and equity—and measure causally via **switchback or region holdouts** (never per-rider randomization, which violates SUTVA over shared drivers).

**Cross-questions to expect:**
- *How do you stop surge from oscillating when drivers chase high cells?* -> Combine `3–5 min` temporal hysteresis, per-tick step caps (`+/- 0.25x`), and driver supply-response delay modeling.

**Trap:** Defending surge purely via microeconomic efficiency without checking regulatory caps, equity slices, and driver-supply lag.

---

## 7. Takeaways & Connections

- Separate **deterministic routing** (OSRM/Valhalla) from **ML residual & uncertainty prediction** (`LightGBM`/`DeepETA` + quantiles) behind a multi-tier latency fallback.
- Treat surge pricing as a **control system with delayed feedback**: smooth over H3 k-rings, estimate elasticity, enforce hysteresis + step caps, and test via switchbacks.
- **Previous case:** [Customer LTV Prediction](02-customer-ltv-prediction.md) | **Next case:** [Real-Time Bidding](04-real-time-bidding.md).
- **Related foundations:** [ML System Design Framework](../01-ml-system-design-framework.md), [A/B Testing & Experimentation](../../04-evaluation/06-ab-testing-experimentation.md), and [Real-Time and Streaming ML](../../11-production-ml/04-real-time-and-streaming-ml.md).
