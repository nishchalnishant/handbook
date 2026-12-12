---
module: "07 — Domains"
topic: "Time Series: Classical Models and Feature Engineering"
subtopic: "ADF/KPSS Stationarity, STL Decomposition, ACF/PACF, ARIMA/SARIMA, Granger Causality, ETS/Prophet, Leakage-Free Shift(1) GBDT Features, and Multi-Horizon Strategies"
prerequisites: ["../01-math-foundations/03-hypothesis-testing-and-stats-traps.md", "../02-data/03-feature-engineering-and-leakage.md", "../04-evaluation/03-cross-validation.md"]
difficulty: "intermediate"
tags: ["time-series", "arima", "sarima", "stl", "adf", "kpss", "granger", "prophet", "gbdt", "mase"]
status: "unread"
---
# Time Series: Classical Models and Feature Engineering

```mermaid
flowchart TB
    RAW["Raw Time Series y_t"] --> SPLIT["Temporal Split / Walk-Forward CV (Gap >= Horizon)"]
    SPLIT --> CHECK{"Stationarity Tests (ADF + KPSS)"}
    CHECK -->|"Non-Stationary"| DIFF["Log / Box-Cox + Differencing (d, D)"]
    CHECK -->|"Stationary / Seasonal"| DEC["STL Decomposition (Trend + Seasonal + Remainder)"]
    DIFF --> MODEL{"Model Family"}
    DEC --> MODEL
    MODEL -->|"Univariate / Short History"| STAT["SARIMA / ETS / Prophet"]
    MODEL -->|"Many Series + Exogenous"| GBDT["GBDT + shift(1) Lags, Rolling, Fourier"]
    STAT --> EVAL["MASE / Coverage + Residual Ljung-Box"]
    GBDT --> EVAL
```

## 1. The Problem & Intuition

Shuffling rows in tabular ML is harmless; shuffling a time series destroys the entire problem. Observations follow a causal ordering $P(y_t \mid y_{<t}, x_{\le t})$, meaning standard i.i.d. assumptions—random k-fold splits, global mean/variance scaling, and unshifted rolling averages—silently leak the future into training and yield validation scores that collapse on day 1 of deployment.

Classical statistical models (ARIMA, ETS, Prophet) bake trend, autocorrelation, and seasonality directly into low-parameter state equations that extrapolate trends cleanly even on 100 observations. Yet once you manage $10{,}000$ retail SKUs driven by prices, promotions, holidays, and weather, fitting $10{,}000$ separate SARIMA models breaks down. Global **Gradient Boosted Decision Trees (LightGBM/XGBoost)** dominate large tabular-temporal workloads—provided you engineer strictly causal `.shift(1)` (or `.shift(h)`) features, respect temporal splits, and handle trees' inability to extrapolate past training-range trends.

---

## 2. First-Principles Mechanics

### Stationarity, ADF vs. KPSS, Box-Cox, and STL Decomposition

Weak (covariance) stationarity requires constant mean $\mathbb{E}[y_t] = \mu$, constant finite variance $\operatorname{Var}(y_t) = \sigma^2$, and autocovariance $\operatorname{Cov}(y_t, y_{t+k}) = \gamma(k)$ depending only on lag $k$. Never rely on a single test—pair **ADF** and **KPSS**:

| Test | Null Hypothesis ($H_0$) | $p < 0.05$ Means | Joint Interpretation |
|---|---|---|---|
| **ADF** (Augmented Dickey-Fuller) | Unit root exists (difference non-stationary) | Reject $H_0$ $\implies$ no unit root | Both reject: trend-stationary (detrend); ADF fails, KPSS rejects: unit root ($\Delta y_t$ needed) |
| **KPSS** | Series is trend/level stationary | Reject $H_0$ $\implies$ non-stationary | ADF rejects, KPSS passes: stationary! |

- **Variance stabilization:** When seasonal swings grow proportionally with level (multiplicative series), apply $\log(y_t)$ or **Box-Cox** $y_t^{(\lambda)} = \frac{y_t^\lambda - 1}{\lambda}$ ($\lambda=0 \implies \log$) *before* differencing.
- **Differencing:** First differencing $\Delta y_t = y_t - y_{t-1}$ removes stochastic linear trends (**difference-stationary / unit root**); subtracting a deterministic trend line removes **trend-stationarity**; seasonal differencing $\Delta_s y_t = y_t - y_{t-s}$ removes period-$s$ cycles.
- **STL Decomposition:** Uses LOESS smoothing to split $y_t = T_t + S_t + R_t$ (trend + seasonal + remainder) robustly even under outliers and slowly evolving seasonal amplitudes.

### ACF / PACF, ARIMA / SARIMA, and Granger Causality

- **ACF** ($\rho_k$) measures total correlation between $y_t$ and $y_{t-k}$ (including indirect paths via $y_{t-1}\dots y_{t-k+1}$). **PACF** removes intermediate lags $1 \dots k-1$ to isolate direct lag-$k$ influence:
  - **ACF tails off exponentially, PACF cuts off after lag $p$** $\implies$ $\text{AR}(p)$: $y_t = c + \sum_{i=1}^p \phi_i y_{t-i} + \epsilon_t$.
  - **ACF cuts off after lag $q$, PACF tails off** $\implies$ $\text{MA}(q)$: $y_t = \mu + \epsilon_t + \sum_{j=1}^q \theta_j \epsilon_{t-j}$.
  - **Both tail off** $\implies$ $\text{ARMA}(p, q)$; **ACF decays very slowly** $\implies$ non-stationary, difference first ($d=1$).
- **SARIMA$(p,d,q)(P,D,Q)_s$** adds seasonal AR/I/MA polynomials at lag $s$ (e.g., $s=12$ monthly). Select orders via **AIC** ($2k - 2\ln\hat{L}$) or **BIC** ($k\ln n - 2\ln\hat{L}$, stronger parsimony penalty) plus walk-forward CV, and run the **Ljung-Box test** on residuals to confirm no remaining autocorrelation.
- **Granger Causality (Predictive Precedence, NOT True Causation):** Series $X$ *Granger-causes* $Y$ if adding lagged values $X_{t-1}\dots X_{t-p}$ significantly reduces $Y_t$'s forecast error compared to regressing $Y_t$ on its own lags $Y_{t-1}\dots Y_{t-p}$ alone (tested via an $F$-test on the restricted vs. unrestricted VAR equations). **Critical traps:** (1) Granger causality only tests *temporal precedence*—an unobserved confounder $Z$ hitting $X$ at $t-1$ and $Y$ at $t$ produces fake Granger causality; (2) running Granger tests on **non-stationary** series produces spurious $p < 0.01$ hits—always difference to stationarity first.

### Exponential Smoothing (ETS) and Prophet

- **ETS** weights past observations exponentially: Simple Exponential Smoothing ($\hat{y}_{t+1} = \alpha y_t + (1-\alpha)\hat{y}_t$); **Holt's Linear** adds trend $b_t$; **Holt-Winters** adds seasonal index $s_t$ (additive or multiplicative).
- **Prophet** fits an interpretable GAM curve $y(t) = g(t) + s(t) + h(t) + \epsilon_t$ with piecewise linear/logistic trend changepoints, Fourier seasonalities ($\sum_n [a_n\cos(2\pi n t/P) + b_n\sin(2\pi n t/P)]$), and holiday indicators—tolerant of missing timestamps and multiple seasonalities, though weak at modeling residual autocorrelation.

### Leakage-Free GBDT Features, Multi-Horizon Strategies, and Walk-Forward Metrics

To feed temporal history into LightGBM/XGBoost without leaking target $y_t$:
1. **Strict `.shift(1)` (or `.shift(h)` for direct horizon $h$):** Rolling means/stds, expanding means, and lag features *must* shift past $y_t$ (`df["y"].shift(1).rolling(7).mean()`). Unshifted `.rolling(7).mean()` includes $y_t$ in its own predictor vector!
2. **Cyclical & Fourier encodings:** Encode periodic time (`hour=23` adjacent to `hour=0`) via $\sin(2\pi t / P), \cos(2\pi t / P)$ rather than raw integers.
3. **Tree extrapolation ceiling:** Decision trees output averages of training leaves—handing raw trending sales levels to LightGBM caps forecasts flat once test demand rises above the historical max. Model $\Delta y_t$, residual over a linear trend, or use `linear_tree=True` / target detrending.
4. **Recursive vs. Direct multi-horizon ($h=1\dots H$):** **Recursive** trains one 1-step model and feeds predictions back (compact, but suffers compounding rollout error and restricts lags to $\ge 1$); **Direct** trains $H$ separate models (or a single model conditioned on horizon $h$) using only features available at forecast origin $t_0$ (`shift(h)`+), avoiding rollout drift at $H\times$ model count.
5. **Walk-Forward CV & MASE:** Use expanding or sliding `TimeSeriesSplit(gap=horizon)`. Compare across series with **MASE** ($\text{MAE} / \text{MAE}_{\text{seasonal\_naive}}$; $<1$ beats seasonal naive and stays well-defined at $y_t = 0$, unlike MAPE).

---

## 3. Worked Numerical / Trace Example

### Part A: Rolling Feature Leakage vs. Causal `.shift(1)`

Suppose hourly demand is $y = [100, 102, 98, 104, 150]$ at $t = 1 \dots 5$, predicting $y_5 = 150$ using a 3-step rolling mean:
- **Leaky (no shift):** `rolling(3).mean()` at $t=5$ averages $[98, 104, 150] = 117.33$. Notice that $y_5 = 150$ directly pulled its own feature up by $+15.3$! In offline CV, the tree learns to trust this leaked correlation; at serving time when $y_5$ is unknown, the pipeline crashes or receives stale `NaN`/zeros.
- **Causal (`.shift(1)`):** `shift(1).rolling(3).mean()` at $t=5$ averages $[100, 102, 98] = 100.0$? Wait: shifted by 1 aligns $[y_2, y_3, y_4] = [102, 98, 104] = 101.33$. Zero future information crosses the $t=5$ boundary.

### Part B: Holt's Linear Smoothing + MASE Calculation

Given smoothing weights $\alpha = 0.4, \beta = 0.2$, initial level $l_0 = 50.0$, initial trend $b_0 = 2.0$, and actuals $y_1 = 55.0, y_2 = 58.0$:
- **Step $t = 1$:**
  - Prior prediction: $\hat{y}_1 = l_0 + b_0 = 52.0$.
  - Level update: $l_1 = 0.4(55.0) + 0.6(50.0 + 2.0) = 22.0 + 31.2 = 53.20$.
  - Trend update: $b_1 = 0.2(53.20 - 50.0) + 0.8(2.0) = 0.64 + 1.60 = 2.24$.
- **Step $t = 2$:**
  - Prior prediction: $\hat{y}_2 = 53.20 + 2.24 = 55.44$.
  - Level update: $l_2 = 0.4(58.0) + 0.6(55.44) = 23.20 + 33.264 = 56.464$.
  - Trend update: $b_2 = 0.2(56.464 - 53.20) + 0.8(2.24) = 0.653 + 1.792 = 2.445$.
- **Multi-step forecast ($h=1, 2$ from $t=2$):** $\hat{y}_{2+1} = 56.464 + 2.445 = 58.91$, $\hat{y}_{2+2} = 56.464 + 2(2.445) = 61.35$.
- **MASE check:** On these two steps, Holt's MAE $= \frac{|55 - 52| + |58 - 55.44|}{2} = \frac{3.0 + 2.56}{2} = 2.78$. Suppose 1-step naive forecast ($y_{t-1}$) had historical training $\text{MAE}_{\text{naive}} = 4.0$: $\text{MASE} = 2.78 / 4.0 = 0.695 < 1.0$, beating naive persistence by $30.5\%$.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.model_selection import TimeSeriesSplit
from statsmodels.tsa.stattools import adfuller, kpss


def diagnose_stationarity(series: pd.Series) -> dict[str, float | str]:
    """Runs complementary ADF (H0: unit root) and KPSS (H0: stationary) checks."""
    clean = series.dropna().astype(float)
    adf_stat, adf_p, *_ = adfuller(clean, autolag="AIC")
    kpss_stat, kpss_p, *_ = kpss(clean, regression="ct", nlags="auto")
    if adf_p < 0.05 and kpss_p >= 0.05:
        verdict = "stationary"
    elif adf_p >= 0.05 and kpss_p < 0.05:
        verdict = "unit_root_difference_needed"
    else:
        verdict = "ambiguous_inspect_trend_and_acf"
    return {"adf_p": float(adf_p), "kpss_p": float(kpss_p), "verdict": verdict}


def build_causal_features(
    df: pd.DataFrame,
    target_col: str,
    horizon: int = 1,
    lags: tuple[int, ...] = (1, 7, 14),
    windows: tuple[int, ...] = (7, 28),
) -> pd.DataFrame:
    """Builds leakage-free lag, rolling, and cyclical features for direct h-step forecasting."""
    out = df.copy()
    # Shift by at least `horizon` so predictors at forecast origin never peek into [t0+1..t0+h]
    for lag in lags:
        eff_lag = horizon + lag - 1
        out[f"{target_col}_lag_{eff_lag}"] = out[target_col].shift(eff_lag)

    shifted = out[target_col].shift(horizon)
    for w in windows:
        out[f"{target_col}_roll_mean_{w}"] = shifted.rolling(w).mean()
        out[f"{target_col}_roll_std_{w}"] = shifted.rolling(w).std()

    dt = pd.to_datetime(out["timestamp"])
    dow = dt.dt.dayofweek.to_numpy()
    out["dow_sin"] = np.sin(2.0 * np.pi * dow / 7.0)
    out["dow_cos"] = np.cos(2.0 * np.pi * dow / 7.0)
    return out.dropna().reset_index(drop=True)


def walk_forward_mase(
    y: np.ndarray,
    X: np.ndarray,
    fit_predict_fn,
    seasonality: int = 7,
    n_splits: int = 4,
    gap: int = 1,
) -> list[float]:
    """Expanding-window TimeSeriesSplit evaluation using scale-free MASE."""
    tscv = TimeSeriesSplit(n_splits=n_splits, gap=gap)
    scores: list[float] = []
    for train_idx, val_idx in tscv.split(X):
        preds = fit_predict_fn(X[train_idx], y[train_idx], X[val_idx])
        mae = float(np.mean(np.abs(y[val_idx] - preds)))
        naive_mae = float(np.mean(np.abs(y[train_idx][seasonality:] - y[train_idx][:-seasonality])))
        scores.append(mae / max(naive_mae, 1e-9))
    return scores
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Unshifted rolling/scaler leakage** | Near-zero CV error that explodes on live day 1 | Computed `rolling().mean()` or `StandardScaler` on full DataFrame before split | Always `.shift(horizon)` before rolling; fit scalers inside each CV fold |
| **Tree flat-lining on trends** | LightGBM forecast plateaus horizontally as soon as demand hits an all-time high | Decision trees cannot extrapolate beyond training leaf min/max values | Predict differences $\Delta y_t$, detrend linearly first, or use ETS/N-BEATS |
| **MAPE blowing up near zero** | Retail/intermittent SKU errors jump to $10{,}000\%$ or `inf` | Zero or near-zero denominators in $|y - \hat{y}| / |y|$ | Evaluate **MASE** or **WAPE** ($\sum |y-\hat{y}| / \sum |y|$) |
| **Spurious Granger causality** | Lagged metric $X$ flags $p < 0.001$ on $Y$ with zero causal link | Tested raw non-stationary trending series or ignored shared calendar confounder | Difference to stationarity first; treat Granger strictly as predictive lead, not intervention proof |
| **Oracle exogenous leakage** | Offline model using "weather" or "site traffic" outperforms production by 25% | Fed realized future covariates during CV instead of forecasted covariates available at $t_0$ | Train and evaluate using **historical forecasted covariates** (or known-only flags like holidays) |

**What breaks first in practice:** Almost every first-time forecasting pipeline leaks **future covariates** or **unshifted targets**: e.g., plugging *actual* temperature or *actual* day-of promotion spend into validation rows instead of the weather forecast that existed at prediction time $t_0$, or letting `target.rolling(7).mean()` include $y_t$. Close behind is **tree trend clipping** on growing SaaS/revenue series—one quarter of 15% growth silently pushes every LightGBM prediction against its historical ceiling.

---

## 6. Interview Angles

### [Easy] Why does k-fold cross-validation fail on time series, and how do you fix both splitting and feature engineering?

Random k-fold shuffles rows across time, letting a model train on 2025 observations to predict 2024 (**future leakage**) and splitting adjacent autocorrelated points across train and test folds. Fix splitting with expanding or sliding **walk-forward validation** (`TimeSeriesSplit` with `gap >= horizon` so lag boundaries stay isolated). Even with a valid temporal split, feature engineering still leaks if global normalization, target encoding, or unshifted `rolling()` windows touch post-cutoff values—every statistic must be fit inside the fold and every rolling window shifted by at least the forecast horizon.

**Cross-questions to expect:**
- *Why use `gap > 0` in `TimeSeriesSplit`?* -> If features use lags or multi-step targets spanning $h$ steps, observations immediately after the cutoff correlate with targets just before the cutoff.
- *Why prefer MASE over MAPE for retail SKU forecasting?* -> MAPE divides by $|y_t|$ (exploding on zero-sale days) and penalizes over-forecasting less than under-forecasting; MASE scales symmetrically by seasonal naive error.

**Trap:** Thinking a temporal train/test split alone guarantees zero leakage. Precomputing global scalers or unshifted rolling features before the split still leaks future distribution info across the boundary.

### [Medium] Explain how ADF and KPSS work together, how you read ACF/PACF for ARIMA$(p,d,q)$, and what Granger causality actually proves.

ADF tests the null hypothesis $H_0$: unit root (difference non-stationary), while KPSS tests $H_0$: trend/level stationarity. Running both disambiguates unit roots (ADF fails to reject, KPSS rejects $\implies$ difference $d=1$) from deterministic trends (both reject $\implies$ detrend) and true stationarity (ADF rejects, KPSS fails to reject). Once stationary, PACF cutting off at lag $p$ indicates $\text{AR}(p)$, ACF cutting off at lag $q$ indicates $\text{MA}(q)$, and both tailing off indicates $\text{ARMA}(p,q)$. **Granger causality** runs an $F$-test checking whether lagged $X$ improves $Y$'s prediction beyond lagged $Y$ alone—it proves *predictive temporal precedence*, never structural causality (shared confounders or non-stationary trends produce false positives).

**Cross-questions to expect:**
- *What happens if you over-difference ($d=2$ when $d=1$ suffices)?* -> You inject artificial negative lag-1 autocorrelation ($-0.5$), inflating variance and forcing unnecessary MA terms.
- *Why does SARIMA fail on hourly electricity demand?* -> Hourly series have nested daily ($s=24$) and weekly ($s=168$) seasonalities; SARIMA supports only one seasonal period, requiring Fourier regressors or TBATS/Prophet/GBDT.

**Trap:** Saying "Granger causality proves $X$ causes $Y$." Without randomization or structural identification, Granger causality only measures incremental linear forecasting power.

### [Hard] Compare LightGBM with lag features, SARIMA, and Prophet for forecasting 15,000 retail SKUs across a 28-day horizon with price promotions.

Fitting $15{,}000$ local SARIMA or Prophet models ignores cross-SKU promotional patterns, breaks on cold-start items with short histories, and struggles with exogenous price/promo interactions. A **global LightGBM** model trained across all $15{,}000$ SKUs learns shared price elasticity, holiday lifts, and cannibalization using `.shift(h)` lags, rolling stats, SKU metadata, and cyclical/Fourier calendar terms. To overcome trees' inability to extrapolate strong upward SKU trends, either detrend/normalize by recent rolling baselines or forecast ratios/residuals over an ETS baseline. Choose **direct** (or horizon-indexed) multi-horizon training over recursive 28-step rollouts so day-1 stockout noise doesn't compound across weeks 2–4.

**Cross-questions to expect:**
- *What breaks if you train LightGBM recursively 1-step-ahead for a 28-day rollout?* -> Prediction errors compound exponentially (exposure bias), and promotional/calendar covariates can still only use lag-1 recursively rather than direct origin alignment.
- *When would you keep ETS/SARIMA instead of LightGBM?* -> For 10–50 strategic macro series with strong trends, limited exogenous drivers, and strict statistical interval requirements.

**Trap:** Feeding raw growing sales volume directly into LightGBM without detrending or scaling—guaranteed to cap forecasts below new peaks.

---

## 7. Takeaways & Connections

- **Temporal order is non-negotiable:** validate with walk-forward `TimeSeriesSplit(gap=horizon)`, evaluate cross-series with **MASE**, and shift every lag/rolling feature past the forecast horizon.
- **Pair ADF + KPSS** before choosing differencing $d$; read **PACF for AR($p$)** and **ACF for MA($q$)**; treat **Granger causality** strictly as stationary predictive precedence.
- **Match model to scale:** SARIMA/ETS for univariate/trending small-$N$; Prophet for business holiday curves; **global GBDTs** for thousands of SKUs with rich exogenous regressors (after solving trend extrapolation).
- **Next in this module:** [05 — Time Series: Deep & Foundation Models](05-time-series-deep-and-foundation.md) covers TCNs, N-BEATS/N-HiTS, Temporal Fusion Transformer, PatchTST, Chronos/TimesFM, MinT reconciliation, and conformal intervals, while [06 — Time Series: Anomaly Detection & Drift](06-time-series-anomaly-and-drift.md) covers shift-safe rolling Z-scores, PELT/CUSUM, and production alerting.
- **Cross-links:** [03 — Feature Engineering & Leakage](../02-data/03-feature-engineering-and-leakage.md) and [03 — Cross-Validation](../04-evaluation/03-cross-validation.md).
