---
module: "04 — Evaluation"
topic: "Causal Inference"
subtopic: "DAGs, Potential Outcomes, IPW/AIPW, DiD, Synthetic Control, RDD, IV & Uplift Modeling"
prerequisites: ["06-ab-testing-experimentation.md", "../01-math-foundations/03-hypothesis-testing-and-stats-traps.md"]
difficulty: "intermediate"
tags: ["causal-inference", "confounding", "propensity-score", "aipw", "did", "synthetic-control", "rdd", "instrumental-variables", "uplift"]
status: "unread"
---

# Causal Inference When You Can't Randomize

```mermaid
flowchart TD
    A["Causal Question: Did Treatment T Cause Outcome Y?"] --> B{"Can You Randomize Assignment?"}
    B -->|"Yes (Controlled Experiment)"| C["RCT / A/B Test (Gold Standard)"]
    B -->|"No (Observational Data)"| D{"Score Cutoff on Running Variable?"}
    D -->|"Yes (Sharp or Fuzzy Threshold)"| E["Regression Discontinuity (RDD)"]
    D -->|"No"| F{"Pre/Post Rollout + Untreated Control?"}
    F -->|"Many Treated & Control Units"| G["Difference-in-Differences (DiD)"]
    F -->|"Single Treated Unit + Donor Pool"| SC["Synthetic Control"]
    F -->|"No Clean Rollout Split"| H{"Valid Exogenous Instrument Z?"}
    H -->|"Yes (Relevance + Exclusion)"| I["Instrumental Variables (2SLS / LATE)"]
    H -->|"No (Measured Confounders Only)"| J["Adjust for X: IPW / AIPW / DML"]
    J --> K["Defend Ignorability + Overlap + Sensitivity Bounds"]
```

## 1. The Problem & Intuition

Randomized A/B tests answer *"did the model work?"* when you control traffic splitting. In production ML, you are frequently handed the harder problem: **"We shipped the feature to everyone, users opted in on their own, or ethics forbade withholding—did it actually cause a lift?"**

Common reasons randomization is unavailable:
- **Global or immediate launches:** A pricing rule or LLM safety filter shipped to $100\%$ of traffic at once.
- **Self-selection:** Power users adopt a new copilot or workflow voluntarily; naive comparisons confuse user intent with product impact.
- **Ethics, law, or enterprise contracts:** You cannot deny fraud protection, medical triage alerts, or contracted SLA upgrades to a random control slice.
- **Retrospective policy analysis:** Evaluating a historical ranking change or credit policy months after the fact.

Standard predictive ML fails here because supervised models estimate conditional expectations $\mathbb{E}[Y \mid T=t, X=x]$ from passive observation, whereas decisions require the **interventional** distribution $\mathbb{E}[Y \mid \text{do}(T=t), X=x]$. Whenever treatment assignment $T$ correlates with user attributes or concurrent time shocks, a naive treated-vs.-control or before-vs.-after comparison blends the causal effect with selection bias and secular trends. Causal inference is the discipline of recovering interventional effects from observational data—and explicitly stating the untestable assumption each identification strategy buys you.

## 2. First-Principles Mechanics

### Potential Outcomes & Target Estimands

Under the **Neyman–Rubin Potential Outcomes** framework, each unit $i$ has two potential outcomes: $Y_i(1)$ if treated and $Y_i(0)$ if untreated. Because we never observe both states for the same unit simultaneously (the **Fundamental Problem of Causal Inference**), we estimate population summaries:

- **ATE (Average Treatment Effect):** $\tau_{\text{ATE}} = \mathbb{E}[Y(1) - Y(0)]$. Answers: *"What happens if we deploy to everyone vs. no one?"*
- **ATT (Average Treatment Effect on the Treated):** $\tau_{\text{ATT}} = \mathbb{E}[Y(1) - Y(0) \mid T=1]$. Answers: *"What did the launch do for the units that actually adopted it?"*
- **CATE (Conditional Average Treatment Effect / Uplift):** $\tau(x) = \mathbb{E}[Y(1) - Y(0) \mid X=x]$. Drives personalized targeting when treatment effects vary across users.
- **LATE (Local Average Treatment Effect):** Effect for **compliers**—units whose treatment status actually changes in response to an encouragement or instrument.

Identification via covariate adjustment rests on three core assumptions:
1. **SUTVA (Consistency & No Interference):** $Y_i = Y_i(T_i)$, and unit $i$'s outcome does not depend on unit $j$'s treatment.
2. **Ignorability (Conditional Exchangeability / No Unmeasured Confounders):** $(Y(0), Y(1)) \perp T \mid X$.
3. **Positivity (Overlap):** $0 < P(T=1 \mid X=x) < 1$ for all $x$ in the target support.

### Causal DAGs: Confounders, Mediators, Colliders & Instruments

Drawing the **Directed Acyclic Graph (DAG)** prevents the classic regression mistake of *"throwing every available feature into $X$"*. Conditioning on the wrong node creates bias instead of removing it:

```mermaid
flowchart LR
    subgraph CON["1. Confounder (Condition on C)"]
        C1["Confounder C (Intent)"] -->|"Causes Adoption"| T1["Treatment T"]
        C1 -->|"Causes Spend"| Y1["Outcome Y"]
        T1 -->|"Causal Effect"| Y1
    end
    subgraph MED["2. Mediator (Do NOT Condition on M for Total Effect)"]
        T2["Treatment T"] -->|"Drives"| M2["Mediator M (Engagement)"]
        M2 -->|"Drives"| Y2["Outcome Y"]
    end
    subgraph COL["3. Collider (NEVER Condition on K)"]
        T3["Treatment T"] -->|"Causes"| K3["Collider K (Hospitalized / Selected)"]
        Y3["Outcome Y"] -->|"Causes"| K3
    end
    subgraph IVG["4. Instrumental Variable (Z Shifts T Only)"]
        Z4["Instrument Z (Email Nudge)"] -->|"First Stage"| T4["Treatment T"]
        U4["Unmeasured Confounder U"] -->|"Confounding"| T4
        U4 -->|"Confounding"| Y4["Outcome Y"]
        T4 -->|"LATE"| Y4
    end
```

- **Confounder ($T \leftarrow C \to Y$):** Opens a non-causal **back-door path**. You **must condition** on $C$ (or block every back-door path) to isolate $T \to Y$.
- **Mediator ($T \to M \to Y$):** Lies *on* the causal mechanism. Conditioning on $M$ blocks part of the true effect (leaving only the direct effect, often biased if $M$ and $Y$ share confounders).
- **Collider ($T \to K \leftarrow Y$):** Naturally blocks flow between $T$ and $Y$. Conditioning on $K$ (e.g., analyzing only paying subscribers, or only hospitalized patients—**Berkson's paradox**) *opens* a spurious correlation between $T$ and $Y$.
- **Instrument ($Z \to T \to Y$):** Used when unmeasured $U$ confounds $T$ and $Y$, so back-door adjustment fails.

### Propensity Scores, IPW & Doubly Robust Estimation (AIPW)

When confounders $X$ are high-dimensional, matching directly on $X$ suffers from the curse of dimensionality. By the **Rosenbaum–Rubin theorem**, if ignorability holds given $X$, it also holds given the scalar **propensity score** $e(x) = P(T=1 \mid X=x)$.

- **Propensity Score Matching (PSM):** Pairs treated and control units with similar $e(x)$. Transparent, but discards unmatched data and varies with caliper choices.
- **Inverse Propensity Weighting (IPW):** Reweights units to create a pseudo-population where $T$ is independent of $X$:
  $$\widehat{\text{ATE}}_{\text{IPW}} = \frac{1}{n}\sum_{i=1}^n \left[\frac{T_i Y_i}{\hat{e}(x_i)} - \frac{(1-T_i) Y_i}{1-\hat{e}(x_i)}\right]$$
  In practice, **Hájek (stabilized) IPW** normalizes each arm by the sum of its weights to cut variance, and extreme propensities are clipped (e.g., $[0.02, 0.98]$) because $e(x) \to 0$ or $1$ explodes weights.
- **Augmented IPW (AIPW / Doubly Robust):** Combines an outcome regression model $\hat{\mu}_t(x) \approx \mathbb{E}[Y \mid T=t, X=x]$ with IPW residual correction:
  $$\widehat{\text{ATE}}_{\text{AIPW}} = \frac{1}{n}\sum_{i=1}^n \left[\hat{\mu}_1(x_i) - \hat{\mu}_0(x_i) + \frac{T_i\big(Y_i - \hat{\mu}_1(x_i)\big)}{\hat{e}(x_i)} - \frac{(1-T_i)\big(Y_i - \hat{\mu}_0(x_i)\big)}{1-\hat{e}(x_i)}\right]$$
  **Why AIPW is the modern default:** It is **consistent if *either* $\hat{e}(x)$ *or* $(\hat{\mu}_0, \hat{\mu}_1)$ is correctly specified**. Moreover, when both nuisance models are flexible ML estimators (GBDTs, neural nets) fit via **cross-fitting** (predicting out-of-fold so overfitting cannot bias the plug-in), AIPW satisfies **Neyman orthogonality**—the basis of **Double/Debiased ML (DML)**.

### Quasi-Experimental Designs: DiD, Synthetic Control, RDD & IV

| Method | Required Structure | Eliminates | Core Assumption You Must Defend | Estimand |
|---|---|---|---|---|
| **RDD** | Deterministic threshold $T = \mathbf{1}[R \ge c]$ | Selection bias near cutoff $c$ | No precise manipulation of running variable $R$ (check McCrary density) | Local ATE at $R=c$ |
| **DiD** | Pre/post periods $\times$ treated/control groups | Time-invariant group gaps + common time shocks | **Parallel trends** absent treatment (check pre-trends & placebo dates) | ATT |
| **Synthetic Control** | $1$ treated unit + donor pool over many pre-periods | Time-invariant & linear factor confounders | Donor convex hull reproduces treated pre-trajectory without spillovers | Treated unit ATT |
| **IV (2SLS)** | Exogenous shifter $Z$ | **Unmeasured** confounding $U$ | **Exclusion** ($Z \to Y$ only via $T$) & **Independence** ($Z \perp U$) | LATE (compliers) |
| **IPW / AIPW** | Measured covariates $X$ | **Measured** confounding only | **Ignorability** (no hidden $U$) & **Positivity** ($0 < e(x) < 1$) | ATE or ATT |

Key operational nuances across these four designs:
- **Difference-in-Differences (DiD):** $\widehat{\text{ATT}} = (\bar{Y}_{\text{treat,post}} - \bar{Y}_{\text{treat,pre}}) - (\bar{Y}_{\text{ctrl,post}} - \bar{Y}_{\text{ctrl,pre}})$. When multiple cohorts adopt at **staggered times**, classic Two-Way Fixed Effects (TWFE) regression creates "forbidden comparisons" using already-treated units as controls—severely biasing estimates if effects evolve over time. Use cohort-specific estimators (**Callaway–Sant'Anna** or **Sun–Abraham**).
- **Synthetic Control:** When you launch in only *one* city/market, no single control city matches its pre-period trajectory. Construct a synthetic twin using non-negative simplex weights $w_j \ge 0, \sum_j w_j = 1$ minimizing pre-treatment MSE $\|Y_{\text{treat,pre}} - Y_{\text{ctrl,pre}} w\|_2^2$. Validate significance via **in-space placebo tests** (pretend each donor was treated and rank the true unit's post/pre RMSPE ratio).
- **Regression Discontinuity (RDD):** Fit local linear regressions on each side of cutoff $c$ within an optimal bandwidth $h$; the intercept jump at $c$ estimates the causal lift. **Fuzzy RDD** (where crossing $c$ raises treatment probability without forcing $0 \to 1$) uses $\mathbf{1}[R \ge c]$ as an instrument for $T$ near $c$.
- **Instrumental Variables (2SLS):** Stage 1 regresses $T$ on $Z$ and covariates ($F$-statistic $> 10$ guards against **weak instruments**, which bias 2SLS toward OLS); Stage 2 regresses $Y$ on $\hat{T}$. In the simple binary-instrument Wald case, $\hat{\tau}_{\text{LATE}} = \frac{\text{Cov}(Z, Y)}{\text{Cov}(Z, T)}$.

### Heterogeneous Treatment Effects & Uplift Modeling (`S / T / X / R-Learner`)

Business targeting rarely wants ATE alone: sending a USD 20 retention coupon to a customer who would stay anyway (**Sure Thing**) wastes margin, and sending it to someone annoyed by marketing (**Sleeping Dog**, $\tau(x) < 0$) destroys value. You want to rank users by predicted uplift $\hat{\tau}(x)$:

- **S-Learner:** Fit one model $\hat{\mu}(x, t)$ with $T$ as a feature; $\hat{\tau}(x) = \hat{\mu}(x, 1) - \hat{\mu}(x, 0)$. Simple, but tree splits may ignore $T$ if $T$ is weak compared to $X$ (shrinking $\hat{\tau}(x)$ toward zero).
- **T-Learner:** Fit separate models $\hat{\mu}_1(x)$ on treated and $\hat{\mu}_0(x)$ on control; $\hat{\tau}(x) = \hat{\mu}_1(x) - \hat{\mu}_0(x)$. Captures full heterogeneity, but doubles estimation variance when one arm is small and cannot share baseline structure.
- **X-Learner:** Uses T-learner cross-residuals imputed for the missing counterfactual, weighted by $e(x)$ and $1-e(x)$—strong when treatment/control sizes are highly imbalanced.
- **R-Learner (Robinson Orthogonalization):** Cross-fit nuisance models $\hat{m}(x) \approx \mathbb{E}[Y \mid X=x]$ and $\hat{e}(x) \approx P(T=1 \mid X=x)$, then minimize the squared residual loss:
  $$\hat{\tau} = \arg\min_\tau \sum_{i=1}^n \Big[\big(Y_i - \hat{m}(x_i)\big) - \tau(x_i)\big(T_i - \hat{e}(x_i)\big)\Big]^2$$
  Isolating $\tau(x)$ from baseline outcome complexity makes the R-learner robust to strong confounding. Evaluate uplift rankers using **Qini curves / AUUC** (cumulative incremental outcome vs. random targeting) rather than ROC-AUC on raw outcomes.

## 3. Worked Numerical / Trace Example

### Part A: Simpson's Paradox via Confounding

Suppose we launch an AI checkout assistant ($T=1$) without randomization across $N = 1{,}000$ users split evenly between **Power** ($500$) and **Casual** ($500$) segments. Power users already have one-click checkout so only $20\%$ try the assistant, while $80\%$ of Casual users try it. True spend lifts are **$+\text{USD } 10.00$** in *both* segments:

| Segment | Treated ($T=1$) $n$, Mean Spend | Control ($T=0$) $n$, Mean Spend | Segment Lift |
|---|---|---|---|
| **Power** ($500$, $e=0.20$) | $100$, $\text{USD } 90.00$ | $400$, $\text{USD } 80.00$ | **$+\text{USD } 10.00$** |
| **Casual** ($500$, $e=0.80$) | $400$, $\text{USD } 50.00$ | $100$, $\text{USD } 40.00$ | **$+\text{USD } 10.00$** |

1. **Naive pooled comparison (biased by Confounder = Segment):**
   - Treated mean $= \frac{100(90) + 400(50)}{500} = \frac{29{,}000}{500} = \text{USD } 58.00$
   - Control mean $= \frac{400(80) + 100(40)}{500} = \frac{36{,}000}{500} = \text{USD } 72.00$
   - Naive difference $= 58.00 - 72.00 = \mathbf{-\text{USD } 14.00}$! **Simpson's Paradox** makes a universally helpful feature look severely harmful because treated users are $80\%$ Casual while control users are $80\%$ Power.
2. **Back-door standardization (g-formula):**
   $$\widehat{\text{ATE}} = 0.50\,(90 - 80) + 0.50\,(50 - 40) = 0.50(10) + 0.50(10) = \mathbf{+\text{USD } 10.00}$$

### Part B: IPW vs. AIPW Double Robustness on the Same Data

Now verify IPW and AIPW algebraically on those $1{,}000$ observations:

1. **Exact IPW with true propensities ($e_{\text{Power}} = 0.20,\; e_{\text{Casual}} = 0.80$):**
   - Power treated sum: $100 \times \frac{90}{0.20} = +45{,}000$; Power control sum: $-400 \times \frac{80}{0.80} = -40{,}000 \implies \text{net } +5{,}000$.
   - Casual treated sum: $400 \times \frac{50}{0.80} = +25{,}000$; Casual control sum: $-100 \times \frac{40}{0.20} = -20{,}000 \implies \text{net } +5{,}000$.
   - $\widehat{\text{ATE}}_{\text{IPW}} = \frac{5{,}000 + 5{,}000}{1{,}000} = \mathbf{+\text{USD } 10.00}$.
2. **AIPW when the outcome model is wrong ($\hat{\mu}_1 = \hat{\mu}_0 = 75$ Power, $60$ Casual $\implies$ predicts $0$ lift) but $\hat{e}(x)$ is right:**
   - Power score sum: $500(0) + 100\cdot\frac{90 - 75}{0.20} - 400\cdot\frac{80 - 75}{0.80} = 7{,}500 - 2{,}500 = +5{,}000$.
   - Casual score sum: $500(0) + 400\cdot\frac{50 - 60}{0.80} - 100\cdot\frac{40 - 60}{0.20} = -5{,}000 - (-10{,}000) = +5{,}000$.
   - $\widehat{\text{ATE}}_{\text{AIPW}} = \frac{5{,}000 + 5{,}000}{1{,}000} = \mathbf{+\text{USD } 10.00}$. The propensity-weighted residual rescues the broken outcome model.
3. **AIPW when propensity is wrong ($\hat{e} = 0.50$ constant, where IPW collapses to $-14.00$) but $\hat{\mu}_t(x)$ is right:**
   - Every residual $Y_i - \hat{\mu}_{T_i}(x_i) = 0$, so AIPW reduces cleanly to $\frac{1}{1{,}000}\sum_i (\hat{\mu}_1(x_i) - \hat{\mu}_0(x_i)) = \mathbf{+\text{USD } 10.00}$.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import KFold


def cross_fitted_aipw(
    X: np.ndarray,
    t: np.ndarray,
    y: np.ndarray,
    n_splits: int = 2,
    clip_eps: float = 0.02,
    random_state: int = 42,
) -> dict[str, float]:
    """Cross-fitted Doubly Robust (AIPW) ATE estimator with overlap diagnostics."""
    X = np.asarray(X, dtype=float)
    t = np.asarray(t, dtype=int)
    y = np.asarray(y, dtype=float)
    n = len(y)

    e_hat = np.empty(n, dtype=float)
    mu0_hat = np.empty(n, dtype=float)
    mu1_hat = np.empty(n, dtype=float)

    kf = KFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    for tr_idx, va_idx in kf.split(X):
        prop_model = LogisticRegression(max_iter=1000)
        prop_model.fit(X[tr_idx], t[tr_idx])
        e_hat[va_idx] = np.clip(
            prop_model.predict_proba(X[va_idx])[:, 1], clip_eps, 1.0 - clip_eps
        )

        m0 = Ridge(alpha=1.0).fit(X[tr_idx][t[tr_idx] == 0], y[tr_idx][t[tr_idx] == 0])
        m1 = Ridge(alpha=1.0).fit(X[tr_idx][t[tr_idx] == 1], y[tr_idx][t[tr_idx] == 1])
        mu0_hat[va_idx] = m0.predict(X[va_idx])
        mu1_hat[va_idx] = m1.predict(X[va_idx])

    psi = (
        (mu1_hat - mu0_hat)
        + t * (y - mu1_hat) / e_hat
        - (1 - t) * (y - mu0_hat) / (1.0 - e_hat)
    )
    ate = float(np.mean(psi))
    se = float(np.std(psi, ddof=1) / np.sqrt(n))

    # Kish effective sample size flags extreme IPW weight concentration
    w1 = t / e_hat
    w0 = (1 - t) / (1.0 - e_hat)
    ess_treated = float((w1.sum() ** 2) / np.sum(w1 ** 2))
    ess_control = float((w0.sum() ** 2) / np.sum(w0 ** 2))

    return {"ate": ate, "se": se, "ess_treated": ess_treated, "ess_control": ess_control}


def difference_in_differences(
    y_treat_pre: np.ndarray,
    y_treat_post: np.ndarray,
    y_ctrl_pre: np.ndarray,
    y_ctrl_post: np.ndarray,
) -> float:
    """2x2 Difference-in-Differences ATT estimator."""
    treat_diff = float(np.mean(y_treat_post) - np.mean(y_treat_pre))
    ctrl_diff = float(np.mean(y_ctrl_post) - np.mean(y_ctrl_pre))
    return treat_diff - ctrl_diff


def synthetic_control_weights(
    y_ctrl_pre: np.ndarray,
    y_treat_pre: np.ndarray,
) -> np.ndarray:
    """Solve non-negative simplex weights w >= 0, sum(w) = 1 matching pre-period trajectory."""
    j_donors = y_ctrl_pre.shape[1]
    w0 = np.full(j_donors, 1.0 / j_donors)
    res = minimize(
        lambda w: float(np.sum((y_ctrl_pre @ w - y_treat_pre) ** 2)),
        w0,
        bounds=[(0.0, 1.0)] * j_donors,
        constraints={"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
    )
    if not res.success:
        raise RuntimeError(f"Synthetic control optimization failed: {res.message}")
    return res.x


def r_learner_cate(
    X: np.ndarray,
    t: np.ndarray,
    y: np.ndarray,
    n_splits: int = 2,
    random_state: int = 42,
) -> np.ndarray:
    """Estimate heterogeneous CATE tau(x) via cross-fitted Robinson orthogonalization."""
    X = np.asarray(X, dtype=float)
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    n = len(y)

    m_hat = np.empty(n, dtype=float)
    e_hat = np.empty(n, dtype=float)
    kf = KFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    for tr_idx, va_idx in kf.split(X):
        m_model = RandomForestRegressor(n_estimators=50, max_depth=4, random_state=random_state)
        e_model = LogisticRegression(max_iter=1000)
        m_model.fit(X[tr_idx], y[tr_idx])
        e_model.fit(X[tr_idx], t[tr_idx].astype(int))
        m_hat[va_idx] = m_model.predict(X[va_idx])
        e_hat[va_idx] = np.clip(e_model.predict_proba(X[va_idx])[:, 1], 0.05, 0.95)

    y_res = y - m_hat
    t_res = t - e_hat
    pseudo_outcome = y_res / np.where(np.abs(t_res) > 1e-6, t_res, 1e-6)
    weights = t_res ** 2
    cate_model = Ridge(alpha=1.0).fit(X, pseudo_outcome, sample_weight=weights)
    return cate_model.predict(X)


if __name__ == "__main__":
    rng = np.random.default_rng(7)
    X_sim = rng.normal(size=(600, 2))
    logits = 0.8 * X_sim[:, 0] - 0.5 * X_sim[:, 1]
    t_sim = rng.binomial(1, 1.0 / (1.0 + np.exp(-logits)))
    true_tau = 2.0 + 1.5 * X_sim[:, 0]
    y_sim = 10.0 + 3.0 * X_sim[:, 0] + true_tau * t_sim + rng.normal(scale=0.5, size=600)

    aipw_res = cross_fitted_aipw(X_sim, t_sim, y_sim, n_splits=3)
    assert abs(aipw_res["ate"] - 2.0) < 0.25
    assert abs(difference_in_differences(np.array([40.0]), np.array([52.0]), np.array([38.0]), np.array([44.0])) - 6.0) < 1e-9

    donors = np.array([[10.0, 20.0], [12.0, 24.0], [14.0, 28.0]])
    w = synthetic_control_weights(donors, 0.7 * donors[:, 0] + 0.3 * donors[:, 1])
    assert np.allclose(w, [0.7, 0.3], atol=1e-4)

    tau_hat = r_learner_cate(X_sim, t_sim, y_sim, n_splits=3)
    assert float(np.corrcoef(tau_hat, true_tau)[0, 1]) > 0.90
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Unmeasured confounding** | Tight SEs on a plausible effect that fails in a later RCT | Missing latent driver (intent, wealth, offline ads) violates ignorability | Switch to **RDD/DiD/IV** if design permits; report **E-value / Rosenbaum sensitivity bounds** |
| **Positivity / overlap violation** | Massive AIPW standard errors; single unit carries $>20\%$ of weight | Subgroups have $\hat{e}(x) \approx 0$ or $1$ (deterministic assignment) | Plot $\hat{e}(x)$ overlap histograms, check Kish **ESS**, trim non-overlap region (estimate ATO/ATM) |
| **Collider / post-treatment bias** | Controlling for "more features" flips sign or shrinks real effect | Included mediator ($T \to M \to Y$) or collider ($T \to K \leftarrow Y$) in $X$ | Lock covariates strictly to **pre-treatment** features validated against a DAG |
| **Parallel trends / TWFE failure** | DiD gives wrong sign across staggered regional launches | Pre-trends diverge, or TWFE compares late adopters to already-treated units | Plot event-study pre-trends, run placebo launch dates, use **Callaway–Sant'Anna** or **Synthetic Control** |
| **Weak instrument / exclusion leak** | Huge 2SLS confidence intervals or absurdly large LATE | First-stage $F < 10$, or instrument $Z$ touches $Y$ directly | Verify first-stage $F \gg 10$; defend exclusion qualitatively or run sensitivity checks |
| **Running-variable manipulation** | Sharp spike in observations just above an RDD cutoff | Users or loan officers game scores to clear threshold $c$ | Run **McCrary density test** around $c$; fall back to **donut-hole RDD** only with domain justification |

**What breaks first in practice:** Conditioning on post-treatment variables and ignoring overlap. In feature-rich ML warehouses, engineers routinely dump every user engagement table into a propensity or uplift model—accidentally including metrics recorded *after* exposure (colliders/mediators) or deterministic eligibility flags ($\hat{e}(x) = 1.0$). If your propensity classifier achieves AUC $> 0.95$, stop immediately: either you leaked a post-treatment variable or you have near-zero overlap and are extrapolating rather than matching.

## 6. Interview Angles

- **Q1 [Easy]: Why can't you just throw every available feature into a regression and read off the treatment coefficient?**
  - **Answer:** Regression adjustment only recovers an unbiased effect if all confounders are measured, the functional form is correct, overlap holds, and **no post-treatment mediators or colliders** are included. Controlling for a mediator ($T \to M \to Y$) strips away part of the true causal effect; controlling for a collider ($T \to K \leftarrow Y$) *injects* spurious bias that did not exist in raw data. Moreover, OLS silently extrapolates into covariate regions with zero control units instead of surfacing overlap failures like propensity diagnostics do.
  - **Cross-questions to expect:** *How do you decide which covariates belong in $X$?* (Only pre-treatment covariates selected using a causal DAG to block back-door paths without opening collider paths.)
  - **Trap:** Assuming "more control variables always reduce bias."

- **Q2 [Medium]: DiD assumes parallel trends. How do you defend it, and when does standard Two-Way Fixed Effects (TWFE) fail?**
  - **Answer:** You cannot prove parallel trends directly because it concerns an unobserved counterfactual, so you defend it via **event-study pre-trend plots** (showing zero differential slope across multiple pre-launch periods) and **in-time placebo tests** (running DiD on fake pre-launch dates should yield $\approx 0$). Classic TWFE regression ($Y_{it} = \alpha_i + \gamma_t + \tau D_{it} + \varepsilon_{it}$) breaks under **staggered adoption with heterogeneous/dynamic treatment effects**, because it uses earlier-treated units as controls for later-treated units, potentially weighting true positive effects negatively. Fix this with **Callaway–Sant'Anna** cohort estimators or **Synthetic Control** when only one unit is treated.
  - **Cross-questions to expect:** *What if you only launched in one region (e.g., California) and no single state parallels it?* (Use **Synthetic Control** over a weighted convex combination of donor states and validate with in-space placebo permutations.)
  - **Trap:** Claiming "pre-trends look flat, therefore parallel trends is proven" (underpowered pre-trend tests often miss real divergence).

- **Q3 [Hard]: We shipped a feature to 100% of users simultaneously with no control group. How do you tell if it worked?**
  - **Answer:** First state clearly that a naive before/after comparison conflates the launch with seasonality, marketing, and secular drift. Then walk down the **identification ladder**: (1) Check if any untouched comparison group exists (another platform, tier, or geography) $\implies$ **DiD** or **Synthetic Control**; (2) Check if eligibility used a numeric threshold (score, spend, tenure) $\implies$ **RDD** near the cutoff; (3) Check if an exogenous nudge/rollout timing shifted adoption $\implies$ **IV** (LATE); (4) If adoption was voluntary with rich pre-treatment logs, use **cross-fitted AIPW** while explicitly warning that ignorability cannot be verified and backing it with **E-value sensitivity analysis**. (5) If none of those hold, state honestly that causal attribution is unidentifiable post-hoc and propose a **holdback / switchback** for v2.
  - **Cross-questions to expect:** *If you run AIPW anyway, what diagnostics must accompany the number?* (Propensity overlap plots, standardized mean differences $< 0.1$ post-weighting, Kish ESS, and sensitivity bounds.)
  - **Trap:** Comparing self-selected adopters directly against non-adopters without surfacing selection bias.

- **Q4 [Hard]: Why use an R-learner / uplift model instead of targeting users with the highest predicted churn probability?**
  - **Answer:** Churn models predict baseline risk $\mathbb{E}[Y \mid X]$, not treatment sensitivity $\tau(x) = \mathbb{E}[Y(1) - Y(0) \mid X=x]$. High-risk users are often **Lost Causes** ($\tau \approx 0$: they churn regardless), while medium-risk users may be **Persuadables** ($\tau \ll 0$ churn reduction) and some satisfied users are **Sleeping Dogs** whose churn *increases* when contacted. **R-learner** orthogonalizes both $Y$ and $T$ using cross-fitted nuisance models $\hat{m}(x), \hat{e}(x)$ before regressing residual-on-residual, isolating true CATE $\tau(x)$ from baseline confounding.
  - **Cross-questions to expect:** *Why not just use an S-learner with XGBoost?* (Because strong baseline predictors dominate tree splits, causing the S-learner to skip splits on $T$ and underestimate heterogeneity.)
  - **Trap:** Evaluating an uplift model by AUC on raw churn outcomes instead of **Qini / AUUC** uplift curves.

## 7. Takeaways & Connections

- **Design beats clever estimators:** An RDD cutoff, clean DiD comparison, or small holdback RCT beats heroic propensity modeling on confounded observational logs.
- **Draw the DAG before fitting:** Adjust for pre-treatment confounders; never condition on post-treatment mediators or colliders; always verify propensity overlap and effective sample size.
- **Target lift, not risk:** Use AIPW/DML for average treatment effects and R-/X-learners evaluated by Qini/AUUC for personalized interventions.

**Next & Related:**
- [A/B Testing & Experimentation Infrastructure](06-ab-testing-experimentation.md) — randomized splits, SRM checks, CUPED, switchbacks, and sequential testing.
- [Error Analysis & The Offline–Online Gap](02-error-analysis-and-offline-online-gap.md) — shadow mode, counterfactual logging, and metric alignment.
- [Hypothesis Testing & Statistical Traps](../01-math-foundations/03-hypothesis-testing-and-stats-traps.md) — Simpson's paradox, p-value traps, and multiple-testing control.
- [Bandits & Exploration](../09-reinforcement-learning/02-bandits-and-exploration.md) — inverse propensity scoring (IPS) and doubly robust policy evaluation in contextual bandits.
- [Online Evaluation & Experimentation (LLMs)](../../ai-engineering/14-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md) — production telemetry and experimentation loops for generative AI systems.
