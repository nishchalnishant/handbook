---
module: "07 — Domains"
topic: "Time Series: Anomaly Detection and Drift"
subtopic: "Shift-Safe Rolling Z-Score & MAD, STL S-H-ESD, Matrix Profile, PELT/CUSUM/ADWIN Changepoints, Multivariate Autoencoders, Alert Fatigue, and Backfill Traps"
prerequisites: ["04-time-series-classical-and-features.md", "../03-classical-ml/09-anomaly-detection.md"]
difficulty: "intermediate"
tags: ["anomaly-detection", "concept-drift", "z-score", "stl-esd", "matrix-profile", "pelt", "cusum", "adwin", "alert-fatigue"]
status: "unread"
---
# Time Series: Anomaly Detection and Drift

```mermaid
flowchart TB
    STREAM["Incoming Telemetry Stream y_t"] --> CLEAN{"Data Quality Gate"}
    CLEAN -->|"Late Arrival / Backfill"| WM["Watermark + Impute / Hold"]
    CLEAN -->|"Valid Observation"| DET{"Anomaly / Drift Axis"}
    DET -->|"Point Spike"| ZMAD["Shift(1) Rolling Z-Score / Robust MAD"]
    DET -->|"Seasonal Spike"| SHESD["STL Remainder + S-H-ESD"]
    DET -->|"Shape Discord"| MP["Matrix Profile (Subsequence Distance)"]
    DET -->|"Regime Mean Shift"| CP["CUSUM / ADWIN (Online) or PELT (Offline)"]
    ZMAD --> GATE["Alert Hygiene (Persistence k-of-m + Cooldown)"]
    SHESD --> GATE
    CP --> GATE
```

## 1. The Problem & Intuition

In time series operations, "abnormal" is meaningless without a baseline—$10{,}000$ requests per second is a catastrophic DDoS spike at 3:00 AM and completely normal at 2:00 PM. Even worse, two distinct temporal failures look superficially similar yet demand opposite responses: **point/collective anomalies** (a brief spike or corrupted subsequence you want to isolate or page on) versus **changepoints / concept drift** (a permanent regime shift where yesterday's baseline is now obsolete and models must retrain).

Most naive monitoring pipelines fail silently from a subtle coding bug: computing a rolling mean and standard deviation *including* the current observation $y_t$ (`series.rolling(w).mean()`). A massive spike at $t$ pulls its own rolling mean upward and inflates its own rolling standard deviation—suppressing its own Z-score right when an alert should fire! Beyond baseline contamination, real production telemetry routinely pages on-call engineers into **alert fatigue** from uncalibrated seasonal thresholds, late-arriving backfill batches, and sensor dropouts disguised as zeros.

---

## 2. First-Principles Mechanics

### Shift-Safe Rolling Z-Score, Robust MAD, and Seasonal Hybrid ESD

To score observation $y_t$ without self-contamination, compute baseline statistics strictly over past observations $y_{t-w} \dots y_{t-1}$ via `.shift(1)`:

$$\mu_t = \frac{1}{w}\sum_{i=1}^{w} y_{t-i}, \qquad \sigma_t = \sqrt{\frac{1}{w-1}\sum_{i=1}^{w} (y_{t-i} - \mu_t)^2}, \qquad z_t = \frac{y_t - \mu_t}{\max(\sigma_t, \epsilon)}$$

- **Why sample std still breaks after an anomaly passes:** Once a single $50\times$ spike enters the shifted rolling window $[t-w, t-1]$, it inflates $\sigma_t$ for the next $w$ steps (**masking effect**), blinding the detector to subsequent anomalies! Replacing mean/std with **median and Median Absolute Deviation (MAD)** ($\hat{\sigma}_{\text{MAD}} = 1.4826 \cdot \operatorname{median}(|y - \tilde{y}|)$) tolerates up to $50\%$ contaminated points without distorting the baseline.
- **STL + Seasonal Hybrid ESD (S-H-ESD):** When strong daily/weekly seasonality dominates, decompose $y_t = T_t + S_t + R_t$ with robust STL first, then apply generalized Extreme Studentized Deviate (ESD) using median/MAD on the remainder $R_t$ to cap false positives to $\le k_{\max}$ anomalies.

### Shape Anomalies: Matrix Profile

Rolling Z-scores catch amplitude spikes, not **shape anomalies** (e.g., an ECG beat whose amplitude stays within $[0, 1]$ but misses a QRS wave, or a motor vibration cycle with a subtle phase glitch). **Matrix Profile** (Yeh et al., 2016) computes the z-normalized Euclidean distance from every subsequence of length $m$ to its nearest non-trivial match elsewhere in the series in $O(n)$–$O(n \log n)$ via FFT (**STOMP/SCRIMP**):
- **Low Matrix Profile value:** recurring **motif** (normal repeating cycle).
- **High Matrix Profile value:** **discord** (unique anomalous shape never seen elsewhere in the series), requiring only one parameter: subsequence length $m$.

### Changepoint and Drift Detection: PELT, CUSUM, and ADWIN

- **Offline Retrospective Changepoints — PELT (Pruned Exact Linear Time):** Finds optimal segment boundaries $0 = \tau_0 < \tau_1 < \dots < \tau_k < \tau_{k+1} = n$ minimizing total segment cost plus a penalty $\beta k$ (e.g., BIC $\beta = p\ln n$) in **$O(n)$** expected time by pruning candidate splits whose penalized cost can never become optimal.
- **Online Shift Detection — CUSUM & Page-Hinkley:** Standard Shewhart ($3\sigma$) charts miss small persistent shifts (say, latency creeping $+0.5\sigma$ upward for hours). **Two-sided CUSUM** accumulates deviations past slack $k$:
  $$S_t^+ = \max(0,\; S_{t-1}^+ + (y_t - \mu_0 - k)), \qquad S_t^- = \max(0,\; S_{t-1}^- + (\mu_0 - k - y_t))$$
  triggering an alarm when $S_t^+ > h$ or $S_t^- > h$. **ADWIN** maintains a dynamic variable-length sliding window and splits whenever two sub-windows differ significantly by Hoeffding bounds—auto-adapting without tuning fixed window sizes.

### Multivariate Detectors & Operational Hygiene

- **Isolation Forest + Temporal Context:** Isolates rare combinations (`CPU=90% & Traffic=5%`) via shorter random tree paths, **provided** you concatenate cyclical time-of-day/day-of-week features so 2 PM load isn't compared against 3 AM baselines.
- **LSTM Autoencoder / VAE:** Trains on clean normal windows to reconstruct trajectories; high reconstruction error (or VAE ELBO surprise) flags structural multivariate anomalies, though unlabeled anomalies inside training windows silently get memorized unless filtered.
- **Alert Fatigue & Backfill Traps:**
  1. **Multiple-testing explosion:** Evaluating $1{,}000$ metrics every minute at $p = 0.0027$ ($3\sigma$) guarantees **$2.7$ false alarms every minute**! Fix with **persistence ($k$-of-$m$ consecutive breaches)**, **hysteresis** (open at $3.5\sigma$, clear at $1.5\sigma$), **cooldowns**, and FDR control.
  2. **Backfill & late-arriving data:** Streaming counters drop to `0` at $t_{\text{now}}$ simply because mobile events arrive 15 minutes late, triggering fake "traffic outage" pages at 12:01 that vanish once data backfills by 12:20! Enforce **event-time watermarks**, separate `NULL` (missing heartbeat) from `0.0`, and never train anomaly baselines on unfinalized trailing windows.

---

## 3. Worked Numerical / Trace Example

### Part A: Why Unshifted Rolling Z-Score Fails on a Spike

Consider a baseline stream with tiny noise followed by a $5\times$ spike at $t = 6$:

$$y = [10.0,\; 11.0,\; 9.0,\; 10.0,\; 10.0,\; 50.0], \qquad w = 5, \quad \text{threshold} = 3.0$$

1. **BUGGY (Unshifted `rolling(5)` includes $y_6 = 50.0$ in its own window $[11, 9, 10, 10, 50]$):**
   - Mean: $\mu_{\text{leaky}} = \frac{11 + 9 + 10 + 10 + 50}{5} = 18.0$.
   - Sample variance: $s_{\text{leaky}}^2 = \frac{(11-18)^2 + (9-18)^2 + (10-18)^2 + (10-18)^2 + (50-18)^2}{4} = \frac{49 + 81 + 64 + 64 + 1024}{4} = 320.5$.
   - Sample std: $s_{\text{leaky}} = \sqrt{320.5} \approx 17.90$.
   - Z-score: $z_{\text{leaky}} = \frac{50.0 - 18.0}{17.90} = \mathbf{1.79} < 3.0 \implies$ **MISSED!** The $5\times$ spike contaminated its own baseline so severely it cannot even hit $2\sigma$ (in fact, for any window $w=5$, a single extreme outlier is mathematically bounded below $\frac{w-1}{\sqrt{w}} \approx 1.789$!).
2. **FIXED (Causal `.shift(1).rolling(5)` uses strictly $[10, 11, 9, 10, 10]$):**
   - Mean: $\mu_6 = \frac{10 + 11 + 9 + 10 + 10}{5} = 10.0$.
   - Sample variance: $s_6^2 = \frac{0 + 1 + 1 + 0 + 0}{4} = 0.50 \implies s_6 = \sqrt{0.50} \approx 0.7071$.
   - Z-score: $z_6 = \frac{50.0 - 10.0}{0.7071} = \mathbf{56.57} \gg 3.0 \implies$ **DETECTED IMMEDIATELY.**

### Part B: Online CUSUM Trace on a Persistent $+2.0$ Mean Shift

Suppose target mean $\mu_0 = 10.0$, slack $k = 0.5$, alarm threshold $h = 5.0$, and observations shift permanently from $10$ to $12$: $y = [10.0, 12.0, 12.0, 12.0, 12.0]$:
- $t=1$ ($y_1=10.0$): $S_1^+ = \max(0,\; 0 + (10.0 - 10.0 - 0.5)) = 0.0$.
- $t=2$ ($y_2=12.0$): $S_2^+ = \max(0,\; 0 + (12.0 - 10.5)) = 1.5$.
- $t=3$ ($y_3=12.0$): $S_3^+ = \max(0,\; 1.5 + 1.5) = 3.0$.
- $t=4$ ($y_4=12.0$): $S_4^+ = \max(0,\; 3.0 + 1.5) = 4.5$.
- $t=5$ ($y_5=12.0$): $S_5^+ = \max(0,\; 4.5 + 1.5) = \mathbf{6.0} > 5.0 \implies$ **SHIFT DETECTED** in 4 steps even if single-point noise had $\sigma = 1.5$ (where every step was only $1.33\sigma$ and invisible to a $3\sigma$ rule!).

---

## 4. Minimal Production / Reference Pattern

Fixes the `.shift(1)` self-contamination bug in `zscore_anomalies`, guards zero-variance flatlines, adds a robust rolling MAD alternative, and provides an online CUSUM drift detector.

```python
from __future__ import annotations

import numpy as np
import pandas as pd


def zscore_anomalies(
    series: pd.Series,
    window: int = 30,
    threshold: float = 3.0,
    min_std: float = 1e-6,
) -> pd.Series:
    """Shift-safe rolling Z-score anomaly detector (past window only, never includes y_t)."""
    past = series.shift(1)
    rolling_mean = past.rolling(window=window, min_periods=max(2, window // 2)).mean()
    rolling_std = past.rolling(window=window, min_periods=max(2, window // 2)).std().clip(lower=min_std)
    z_scores = (series - rolling_mean) / rolling_std
    return (z_scores.abs() > threshold).fillna(False)


def mad_anomalies(
    series: pd.Series,
    window: int = 30,
    threshold: float = 3.5,
    min_mad: float = 1e-6,
) -> pd.Series:
    """Shift-safe rolling robust MAD Z-score immune to recent spikes masking new anomalies."""
    past = series.shift(1)
    med = past.rolling(window=window, min_periods=max(3, window // 2)).median()

    def _mad(vals: np.ndarray) -> float:
        m = np.median(vals)
        return float(np.median(np.abs(vals - m)))

    mad = past.rolling(window=window, min_periods=max(3, window // 2)).apply(_mad, raw=True)
    robust_sigma = (1.4826 * mad).clip(lower=min_mad)
    robust_z = (series - med).abs() / robust_sigma
    return (robust_z > threshold).fillna(False)


def cusum_changepoints(
    values: np.ndarray,
    baseline_mean: float,
    slack: float,
    threshold: float,
) -> list[int]:
    """Two-sided online CUSUM detector returning indices where mean shifts exceed threshold."""
    s_pos, s_neg = 0.0, 0.0
    triggers: list[int] = []
    for idx, x in enumerate(values):
        s_pos = max(0.0, s_pos + (float(x) - baseline_mean - slack))
        s_neg = max(0.0, s_neg + (baseline_mean - slack - float(x)))
        if s_pos > threshold or s_neg > threshold:
            triggers.append(idx)
            s_pos, s_neg = 0.0, 0.0
    return triggers
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Unshifted `rolling()` self-contamination** | Huge single-point spikes produce $z < 2$ and never trigger alerts | `y_t` included inside its own `rolling(w).mean()` / `.std()` | Always compute baselines on `series.shift(1)` |
| **Post-spike variance masking** | Second anomaly 5 minutes after an outage goes completely undetected | Single spike enters shifted window and inflates `std` for the next $w$ steps | Use **rolling MAD** (`1.4826 * median(|x - med|)`) or trim outliers from baseline |
| **Late-arrival / backfill false dips** | Page fires at 00:02 claiming traffic dropped 80%, auto-resolves by 00:15 | Streaming window closes before delayed events arrive, reading partial counts as drops | Gate alerting behind event-time **watermarks**; keep trailing buffer un-alerted |
| **Alert fatigue across $N$ metrics** | On-call ignores monitoring channel (>50% false positive alerts) | Independent $3\sigma$ tests across $1{,}000$ series + diurnal seasonality | Decompose seasonality (**STL/S-H-ESD**), require $k$-of-$m$ persistence & hysteresis |
| **Concept drift disguised as stability** | Feature PSI stays flat while forecast MAE triples | Input distribution $p(x)$ stayed constant while $p(y\mid x)$ shifted | Monitor **both** input PSI/KL *and* delayed residual metrics (CUSUM/ADWIN on MAE) |

**What breaks first in practice:** Two operational realities hit almost every monitoring system before algorithm choice matters. First, **event-time lag and missing heartbeats**: treating missing sensor packets (`NaN`) via `.fillna(0)` turns a benign network drop into a massive downward anomaly, while alerting on incomplete trailing 5-minute buckets triggers constant fake drop pages. Second, **seasonal variance heteroskedasticity**: checkout traffic at 2 PM has $10\times$ higher standard deviation than 3 AM—so a static global threshold misses 3 AM outages and floods 2 PM with false positives unless you standardize residuals per hour-of-week or run S-H-ESD.

---

## 6. Interview Angles

### [Easy] Why must a rolling Z-score anomaly detector apply `.shift(1)` to its rolling mean and standard deviation, and why does `std` still struggle right after a spike?

Without `.shift(1)`, observation $y_t$ sits inside its own baseline window $[t-w+1, t]$, pulling the rolling mean toward $y_t$ and inflating the rolling variance by $(y_t - \mu)^2 / (w-1)$. In fact, for a window of length $w$, an unshifted sample Z-score is mathematically capped below $\frac{w-1}{\sqrt{w}}$ (e.g., $\le 1.79$ for $w=5$), guaranteeing that even an infinite spike fails a $3\sigma$ threshold! Shifting by 1 isolates past observations $[t-w, t-1]$. However, once a real spike passes into the shifted window, standard `mean`/`std` remain inflated for the next $w$ steps (**masking** subsequent anomalies)—replacing `std` with **Median Absolute Deviation (MAD)** prevents one outlier from blinding the next $w$ points.

**Cross-questions to expect:**
- *What happens on a flat constant segment (`[10, 10, 10, 10]`) followed by `10.1`?* -> Rolling `std` is `0`, dividing by zero (`inf`); always clamp `std` with a domain-meaningful `min_std` floor or minimum absolute delta.
- *How do you handle daily/weekly seasonality before Z-scoring?* -> Subtract STL seasonal component (S-H-ESD) or compute baselines grouped by `(day_of_week, hour)`.

**Trap:** Thinking `.shift(1)` solves masking after the spike. `.shift(1)` stops $y_t$ from masking *itself*, while MAD stops $y_t$ from masking $y_{t+1} \dots y_{t+w}$.

### [Medium] Contrast CUSUM, ADWIN, and PELT, and explain when you would pick Matrix Profile over all three.

**CUSUM** (online) accumulates small persistent deviations past a slack $k$, catching subtle $+0.5\sigma$ mean drifts within a few steps where single-point $3\sigma$ thresholds remain silent. **ADWIN** (online) maintains a variable sliding window and automatically shrinks it whenever two sub-windows fail a Hoeffding mean-equality bound—requiring no fixed window tuning. **PELT** (offline retrospective) partitions a complete historical series into segments minimizing penalized cost in $O(n)$ exact time—ideal for labeling historical regime shifts before retraining, not real-time streaming. **Matrix Profile** solves a different problem: instead of tracking shifts in mean/variance, it finds **shape discords** (anomalous temporal motifs like an irregular heartbeat or broken machine cycle) via all-pairs z-normalized subsequence distance.

**Cross-questions to expect:**
- *Can you detect concept drift using feature PSI before ground-truth labels arrive?* -> Yes for **covariate shift** ($p(x)$), no for pure **concept drift** ($p(y\mid x)$ changing with stable $x$); you need both feature PSI and online residual monitoring (ADWIN/CUSUM on realized error) once labels arrive.
- *What breaks Matrix Profile if a fault happens twice identically?* -> Standard 1-NN Matrix Profile compares each subsequence to its single closest match, so two identical anomalous glitches look like a recurring motif ("twin freak"); use $k$-th nearest neighbor Matrix Profile.

**Trap:** Using offline PELT inside a real-time alerting loop without accounting for boundary lag, or expecting Matrix Profile to catch slow global mean drift (z-normalization removes DC offset!).

### [Hard] You own anomaly alerting for 5,000 microservice latency and order-volume time series. On-call gets 120 pages/week, mostly noise, yet missed a 3-hour payment outage last month. Redesign the detection and alerting system.

The dual failure—high false positives on noisy metrics plus a missed silent drop—points to three defects: uncalibrated global thresholds across multiple tests, lack of seasonality/missing-data awareness, and missing persistence/drift checks. Redesign in four layers:
1. **Watermark & data-hygiene gate:** Separate `NULL` (agent dead) from `0` (zero orders), and exclude unfinalized trailing event-time buckets from drop alerts so backfill lag never mimics an outage.
2. **Seasonal baseline + robust scoring:** Run **STL / hour-of-week residualization** paired with **rolling shift-safe MAD** for spikes and **CUSUM** for slow degradations (catching a $-15\%$ gradual conversion drop that never crosses $3\sigma$ instantaneously).
3. **Alert-fatigue hygiene:** Require **$k$-of-$m$ persistence** (e.g., 3 consecutive 1-minute breaches), **hysteresis** (trigger at $3.5\sigma$, resolve at $1.5\sigma$), and **dependency grouping** (suppress downstream latency pages when upstream DB saturation already paged).
4. **Offline label validation:** Build a golden replay set of past real incidents + synthetic injected outages and tune thresholds for **alert precision & time-to-detect** rather than point-level F1.

**Cross-questions to expect:**
- *Why measure event-level / range-based F1 and Time-to-Detect instead of pointwise F1?* -> Pointwise F1 rewards catching 100 points inside a single long outage equally to catching 10 separate outages, hiding missed short incidents.
- *How do you handle an LSTM Autoencoder trained on production logs that silently contain old outages?* -> Pre-filter training windows with robust MAD/STL trimming or train with Huber/robust losses so anomalies aren't reconstructed cleanly.

**Trap:** Tuning `threshold` from `3.0` to `4.0` alone—raising the threshold cuts noise slightly but makes silent slow outages (like the 3-hour payment degradation) even easier to miss.

---

## 7. Takeaways & Connections

- **Never contaminate a point's baseline with itself:** always `.shift(1)` rolling windows, and prefer **MAD** when post-spike masking matters.
- **Match detector to anomaly geometry:** S-H-ESD for seasonal amplitude spikes, **Matrix Profile** for anomalous shapes/discords, **CUSUM/ADWIN** for online regime shifts, **PELT** for offline changepoints, and **Isolation Forest / LSTM-AE** for multivariate couplings.
- **Production reliability is half statistics, half ops hygiene:** enforce watermarks against backfill drops, persistence + hysteresis against alert fatigue, and monitor both feature PSI and delayed error CUSUM.
- **Previous in this module:** [04 — Time Series: Classical & Features](04-time-series-classical-and-features.md) and [05 — Time Series: Deep & Foundation Models](05-time-series-deep-and-foundation.md).
- **Cross-links:** [09 — Anomaly Detection (Tabular)](../03-classical-ml/09-anomaly-detection.md) and [05 — Streaming ML Pipeline](../11-production-ml/04-real-time-and-streaming-ml.md).
