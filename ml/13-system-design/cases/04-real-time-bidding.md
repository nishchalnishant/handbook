---
module: "13 — ML System Design"
topic: "Real-Time Bidding (RTB)"
subtopic: "10 ms OpenRTB Path, Bid Shading, Delayed Conversion Attribution & PID Budget Pacing"
prerequisites: ["../01-ml-system-design-framework.md", "01-ad-ctr-prediction.md"]
difficulty: "hard"
tags: ["system-design", "rtb", "bid-shading", "budget-pacing", "delayed-feedback", "adtech"]
status: "unread"
---
# Real-Time Bidding (RTB) / Programmatic Advertising System

```mermaid
flowchart LR
    SSP["SSP / Ad Exchange<br/>(500K-1.5M QPS)"] -->|"OpenRTB Request (<10 ms SLA)"| BID["Bid Server<br/>(C++/Go/Rust Edge PoP)"]
    BID --> ID["ID / Consent Gate<br/>(TCF 2.0 / Cookie / Topics)"]
    ID --> FS["Local Cache / Redis<br/>(<1.5 ms User + Campaign Feats)"]
    FS --> INF["ONNX / FTRL Scorer<br/>(pCTR + pCVR <3 ms)"]
    INF --> SHADE["Bid Valuation & Shading<br/>(Clearing-Price CDF + KKT Lambda)"]
    SHADE --> GUARD["Two-Level Budget Guard<br/>(Local Bucket + Redis INCRBY)"]
    GUARD -->|"Bid Response (<8 ms)"| SSP
    SSP -->|"Win + Click + 7-30d Conv"| ATTR["Kafka -> Flink Join<br/>(Delayed Feedback + Holdout)"]
    ATTR -->|"Online FTRL + Daily Retrain"| INF
```

## 1. The Problem & Intuition

A Demand-Side Platform (DSP) evaluates `500K–1.5M` OpenRTB bid requests per second across `100B+` daily auctions. Although the OpenRTB protocol specifies `100 ms` `tmax`, exchanges enforce **`10–50 ms` effective deadlines** (`~2–4 ms` network RTT leaves **`~6–8 ms`** inside the DSP PoP). Any sequential database query, Python GIL bottleneck, or uncached feature fetch turns into a missed bid and zero revenue.

Three structural problems separate RTB from standard supervised learning:
1. **First-price bid shading:** Since most exchanges shifted from second-price (Vickrey) to **first-price** auctions (`2019+`), bidding true expected value (`pCTR * pCVR * CPA_target`) guarantees zero buyer surplus. You must estimate the unobserved market clearing-price distribution from **right-censored** win/loss logs and shade bids below true value.
2. **Smooth 24-hour budget pacing:** Exhausting a `USD 10,000` daily budget by 10:00 AM misses cheaper, higher-converting evening traffic. A Lagrangian shadow price $\lambda$ updated by a feedback controller scales bids continuously—without exceeding contractual `+10%` over-delivery caps under concurrent PoP races.
3. **Delayed conversion feedback & privacy:** Clicks convert `7–30` days later, and third-party cookie deprecation requires graceful fallback to Privacy Sandbox (`Topics API` / `Protected Audience`) and contextual features.

---

## 2. First-Principles Mechanics

### The 10 ms Edge Execution Path

At `500K QPS` and `10 ms` residence time, Little's Law requires `5,000` concurrent in-flight requests per PoP. Production DSPs budget every millisecond:
- `0.5 ms` OpenRTB parsing + `TCF 2.0` consent verification + targeting eligibility filter.
- `1.5 ms` local in-memory / co-located Redis lookup (user 128d vector, 5-min recency, campaign stats, URL contextual topic).
- `3.0 ms` inference: **FTRL-Proximal** sparse logistic regression (microsecond dot products with `~16M` hashed features + online updates every 15 min) or quantized `INT8` ONNX/TensorRT `pCTR` + `pCVR` models.
- `1.0 ms` bid calculation, bid shading, and **two-level budget guard** (local token bucket backed by atomic Redis `INCRBY`).

### First-Price Valuation, Bid Shading & Budget Lagrangian

Expected impression value for a CPA campaign is:

$$v_i = \hat{p}_{\text{CTR}} \times \hat{p}_{\text{CVR}} \times \text{CPA}_{\text{target}}$$

Under a **first-price auction** with market clearing-price CDF $F(b) = P(\text{win} \mid \text{bid} = b)$ (fit via censored survival MLE on won prices and right-censored lost bids), the surplus-maximizing bid solves:

$$b^* = \arg\max_b \; (v_i - b) F(b) \implies b^* = v_i - \frac{F(b^*)}{f(b^*)}$$

To enforce a daily campaign budget $B$ across heterogeneous auctions, KKT optimality introduces a single budget shadow price $\lambda^* \ge 0$:

$$b_{\text{paced}}^* = \frac{b_{\text{shaded}}^*}{1 + \lambda^*}$$

A **PID controller** with **anti-windup clamping** adjusts $\lambda$ every 60s against a traffic-aware spend schedule (`remaining_budget / expected_remaining_impressions`).

### Delayed Conversion Feedback & Causal Incrementality

Because conversions arrive `7–30` days post-click, treating recent un-converted clicks as negatives biases `pCVR` sharply downward. **Chapelle's Delayed Feedback Model (DFM)** weights recent non-converted clicks by the inverse probability that a conversion has not yet elapsed ($1 / \exp(-\lambda t)$), or pairs a short-window proxy model with matured-label calibration. Because observational attribution (`last-click` vs `DDA`) only assigns credit rather than proving lift, DSPs verify incrementality via **Ghost Bidding (PSA holdouts)** or geo-holdouts.

---

## 3. Worked Numerical / Trace Example

Suppose a performance advertiser targets `CPA_target = USD 50.00` with a daily budget of `USD 1,000` (`40%` through the day, `USD 520` remaining, pacing slightly ahead so PID sets $\lambda = 0.25$):

1. **Impression Valuation:**
   - Calibrated `pCTR = 0.012` (`1.2%`), calibrated `pCVR = 0.05` (`5%` post-click conversion).
   - True expected value per impression (CPI) and CPM equivalent:
     $$v_i = 0.012 \times 0.05 \times 50.00 = \text{USD } 0.0300\text{ per impression } (\text{USD } 30.00\text{ CPM})$$
2. **First-Price Bid Shading:**
   - Bid landscape model estimates clearing prices in this inventory tier are concentrated around `USD 21.00 CPM` (`USD 0.021` per imp). Shading factor balances win probability vs. surplus (`0.85 * true_val + 0.15 * E[clearing | clearing < true_val]` or optimal hazard step): suppose optimal unpaced shaded bid is `USD 24.00 CPM` (`USD 0.024` per imp), leaving `USD 6.00 CPM` surplus if won.
3. **Budget Pacing Dampener:**
   - Apply KKT shadow price $\lambda = 0.25$:
     $$b_{\text{final}} = \frac{24.00}{1 + 0.25} = \frac{24.00}{1.25} = \text{USD } 19.20\text{ CPM}$$
   - Check exchange `bidfloor = USD 5.00 CPM`: `19.20 >= 5.00`, and local token bucket confirms remaining budget -> emit bid response `USD 19.20 CPM` at `T + 7.5 ms`.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class PacingPIDController:
    """PID controller with anti-windup clamp updating KKT budget multiplier lambda."""

    kp: float = 0.05
    ki: float = 0.01
    kd: float = 0.02
    max_lambda: float = 10.0
    lambda_val: float = 0.0
    integral: float = 0.0
    prev_error: float = 0.0

    def step(self, actual_spend_rate: float, target_spend_rate: float, dt_min: float = 1.0) -> float:
        error = (actual_spend_rate - target_spend_rate) / max(target_spend_rate, 1e-6)
        candidate_integral = self.integral + error * dt_min
        derivative = (error - self.prev_error) / max(dt_min, 1e-6)
        raw_lambda = self.lambda_val + self.kp * error + self.ki * candidate_integral + self.kd * derivative

        # Anti-windup: only accumulate integral when output is not saturated
        if 0.0 <= raw_lambda <= self.max_lambda:
            self.integral = candidate_integral
        self.lambda_val = min(max(raw_lambda, 0.0), self.max_lambda)
        self.prev_error = error
        return self.lambda_val


def compute_paced_first_price_bid_cpm(
    pctr: float,
    pcvr: float,
    target_cpa_usd: float,
    expected_clearing_cpm: float,
    kkt_lambda: float,
    bid_floor_cpm: float,
    shade_alpha: float = 0.75,
) -> float:
    """Value -> first-price shading -> KKT budget pacing -> floor check."""
    true_value_cpm = 1000.0 * pctr * pcvr * target_cpa_usd
    if true_value_cpm < bid_floor_cpm:
        return 0.0  # unprofitable even without shading
    shaded_cpm = shade_alpha * true_value_cpm + (1.0 - shade_alpha) * min(expected_clearing_cpm, true_value_cpm)
    paced_cpm = shaded_cpm / (1.0 + max(kkt_lambda, 0.0))
    return round(paced_cpm, 4) if paced_cpm >= bid_floor_cpm else 0.0


def chapelle_dfm_weight(elapsed_seconds: float, converted: bool, mean_delay_days: float = 3.0) -> float:
    """Importance weight correcting truncated recent non-conversions."""
    if converted:
        return 1.0
    lam = 1.0 / (mean_delay_days * 86_400.0)
    p_unobserved = math.exp(-lam * max(elapsed_seconds, 0.0))
    return 1.0 / max(p_unobserved, 0.05)


if __name__ == "__main__":
    pacer = PacingPIDController(lambda_val=0.25)
    lam = pacer.step(actual_spend_rate=12.0, target_spend_rate=10.0)
    bid = compute_paced_first_price_bid_cpm(
        pctr=0.012,
        pcvr=0.05,
        target_cpa_usd=50.0,
        expected_clearing_cpm=16.0,
        kkt_lambda=0.25,
        bid_floor_cpm=5.0,
    )
    w = chapelle_dfm_weight(elapsed_seconds=86_400.0, converted=False)
    assert bid > 5.0 and lam > 0.25 and w > 1.0
    print(f"Updated lambda: {lam:.4f} | Bid CPM: USD {bid:.2f} | 1d DFM weight: {w:.3f}")
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **PID Integral Windup** | Spend oscillates between `0` and huge `15-min` bursts | Integral accumulates while traffic is near zero (`midnight`) or $\lambda$ saturates | Traffic-aware target schedule + anti-windup clamp + reset at daily boundary |
| **Redis Timeout Cascade** | Win rate collapses to `0%` within seconds | Feature fetch crosses `10 ms` wall; exchange drops slow DSPs | `2 ms` strict client timeout -> contextual/default feature fallback + circuit breaker |
| **Budget Over-Delivery Race** | Campaign spends `120%` of budget (`>110%` SLA breach) | Concurrent PoP servers read/check stale counters without atomicity | Two-level guard: fast local token bucket + atomic Redis `INCRBY` global check |
| **Bot / IVT Bid Flooding** | Win rate spikes, clicks surge, conversions flatline | Datacenter bots / fake seller inventory drain budgets | `ads.txt`/`seller.json` validation, datacenter IP & UA mismatch pre-bid filters |
| **Cookieless ID Collapse** | Retargeting win/ROAS drops on Safari/iOS/Firefox | Reliance on cross-site third-party cookies | Fallback chain: `UID2` -> `Topics API` -> page contextual embeddings |

**What breaks first in practice:** **Latency tail and stale delayed-feedback priors**. A `3 ms` Redis GC pause turns into a `100%` timeout rate on the exchange, and an un-updated conversion-delay distribution after a merchant checkout redesign breaks `pCVR` calibration weeks before monthly retraining catches it.

---

## 6. Interview Angles

### [Easy] Explain bid shading and when it is—or isn't—necessary.
In a **second-price** auction, bidding true expected value (`v`) is dominant because the winner pays only the second-highest bid; shading below `v` simply forfeits profitable auctions. Since exchanges moved to **first-price** auctions (`2019+`), the winner pays their exact bid, giving zero surplus if they bid `v`. Optimal bidding shades toward the expected clearing price estimated via censored survival modeling on won (`price <= bid`) and lost (`price > bid`) auctions.

**Cross-questions to expect:**
- *If everyone shades, doesn't first-price collapse back to second-price?* -> In theory equilibrium converges, but in practice the DSP with the sharper clearing-price survival model captures asymmetric surplus.

**Trap:** Shading bids in a second-price auction.

### [Medium] How do you handle the 10 ms hard latency limit when serving ML models at 500K+ QPS?
Co-locate edge PoPs in the same cloud region/AZ as exchanges (`2–4 ms` RTT), eliminate all synchronous DB calls from the hot path (only local DRAM or rack-local Redis with `2 ms` timeout + default fallback), serve `INT8`-quantized `ONNX`/`TensorRT` or sparse `FTRL` dot products (`<3 ms`), and use a circuit breaker to return a fast contextual/cached bid before hitting `8 ms`.

**Cross-questions to expect:**
- *Why log serving features at bid time if storage costs 1 GB/s at 1M QPS?* -> Time-window velocity features cannot be reconstructed identically offline; sample `100%` of won impressions and `0.1%–1%` of lost requests with compact binary logging.

**Trap:** Prioritizing `0.80` vs `0.78` AUC over tail latency—a `15 ms` model earns `USD 0` because every timed-out bid is discarded.

### [Hard] Your campaign has a 5% win rate and is underspending. Should you raise the bid multiplier?
Not blindly. First plot empirical win rate vs. bid price across inventory slices: a `5%` average often mixes `95%` win rate on cheap remnant slots and `0%` on premium slots. Low win rate can stem from overly narrow targeting, strict frequency caps, creative rejections, or an aggressive pacing $\lambda$—three of which get worse (winner's curse!) if you simply raise bids on marginal losing impressions.

**Cross-questions to expect:**
- *What happens if you switch `pCVR` to Chapelle's DFM and the merchant's checkout delay suddenly doubles?* -> Your historical delay $\lambda$ under-corrects recent non-conversions; re-estimate delay distributions on a rolling window and monitor delay drift explicitly.

**Trap:** Treating low win rate as a single scalar problem ("bid higher") instead of diagnosing price vs. eligibility vs. pacing.

---

## 7. Takeaways & Connections

- RTB is an exercise in **microsecond-disciplined valuation**: calibrated `pCTR * pCVR`, censored clearing-price shading, KKT PID pacing with anti-windup, and two-level atomic budget guards.
- Never treat recent un-converted clicks as negatives (`Chapelle DFM`) and always maintain a cookieless contextual fallback (`Topics API` + page embeddings).
- **Previous case:** [ETA & Surge Pricing](03-eta-and-surge-pricing.md) | **Next case:** [Fraud Detection](05-fraud-detection.md).
- **Related foundations:** [Ad CTR Prediction](01-ad-ctr-prediction.md), [Real-Time and Streaming ML](../../11-production-ml/04-real-time-and-streaming-ml.md), and [Calibration & Uncertainty](../../04-evaluation/04-calibration-and-uncertainty.md).
