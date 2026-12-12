---
module: "04 — Evaluation"
topic: "A/B Testing & Experimentation Infrastructure"
subtopic: "Power Analysis, Welch t-Test, SRM, CUPED, Interference, Sequential Testing & FDR"
prerequisites: ["01-classification-regression-ranking-metrics.md", "02-error-analysis-and-offline-online-gap.md"]
difficulty: "intermediate"
tags: ["ab-testing", "experimentation", "srm", "cuped", "sequential-testing", "switchback", "interleaving", "fdr"]
status: "unread"
---

# A/B Testing & Experimentation Infrastructure for ML Systems

```mermaid
flowchart TD
    A["Experiment Hypothesis + Primary & Guardrail Metrics"] --> B["Power Analysis & MDE Sample Sizing"]
    B --> C{"Interference / Network Effects?"}
    C -->|"High (Marketplace / Social)"| D["Cluster, Geo-Market, or Switchback + Washout"]
    C -->|"Low (Independent Users)"| E["Salted Hash User-Level Split"]
    D --> F["Run Experiment"]
    E --> F
    F --> G["Check Sample Ratio Mismatch (SRM chi-square)"]
    G -->|"SRM Detected (p < 0.01)"| STOP["STOP: Fix Assignment / Telemetry Bug"]
    G -->|"Clean Split"| H{"Sequential Peeking Enabled?"}
    H -->|"Yes"| SEQ["Alpha-Spending (O'Brien-Fleming) or mSPRT"]
    H -->|"No"| FIX["Fixed-Horizon Welch t-Test + CUPED"]
    SEQ --> DEC["Effect Size + CI + Guardrails + BH FDR -> Ship / Kill"]
    FIX --> DEC
```

## 1. The Problem & Intuition

Offline AUC gains frequently vanish or reverse online, and naive before/after rollouts conflate model impact with seasonality, marketing campaigns, and selection bias. Controlled online experimentation isolates the true causal effect of a model change by randomizing exposure—guaranteeing that, in expectation, treatment and control differ only by the model serving them.

Yet ML experimentation breaks textbook web A/B assumptions in four recurring ways: (1) **Skewed, high-variance user metrics** (e.g., revenue per user where most spend USD 0 and whales spend USD 500) inflate required sample sizes to millions unless reduced via pre-experiment covariates (**CUPED**); (2) **Assignment or logging bugs** silently drop rows in one arm (**Sample Ratio Mismatch**), invalidating every downstream p-value; (3) **Marketplace and social interference** violates SUTVA when treated riders or sellers change inventory available to control users; and (4) **Continuous peeking and multi-metric dashboards** inflate false positives far beyond $5\%$ unless governed by sequential alpha-spending and False Discovery Rate control. For the observational case when you *cannot* randomize, see [Causal Inference When You Can't Randomize](07-causal-inference.md).

## 2. First-Principles Mechanics

### Power Analysis, Sample Size & Unbiased Variance (`ddof=1` vs. Welch's t-Test)

Before launching, fix one **Primary Metric** (ship/no-ship criterion), **Guardrail Metrics** (p99 latency, crash rate, unsubscribe rate—any breach triggers rollback), the **Minimum Detectable Effect (MDE)** $\delta$, significance level $\alpha$ (typically $0.05$), and power $1 - \beta$ (typically $0.80$).

For a two-arm equal-split continuous metric with per-user variance $\sigma^2$, the per-arm sample size is:

$$n \approx \frac{2\,(z_{1-\alpha/2} + z_{1-\beta})^2\,\sigma^2}{\delta^2}$$

For binary conversion rates $p_1$ and $p_2 = p_1(1 + \text{MDE}_{\text{rel}})$, $\sigma^2_{\text{pooled}}$ uses $\bar{p}(1-\bar{p})$ under $H_0$ and $p_1(1-p_1) + p_2(1-p_2)$ under $H_1$.

**Implementation hygiene in inference:**
- Always compute sample variances with Bessel's correction (`ddof=1`), $s^2 = \frac{1}{n-1}\sum (x_i - \bar{x})^2$, rather than population variance (`ddof=0`).
- Use **Welch's t-test** (`equal_var=False`) rather than Student's t-test (`equal_var=True`), because ML treatments often shift metric *variance* as well as mean (e.g., ranking tail changes).
- Match your confidence interval to the test: compute the **Welch-Satterthwaite degrees of freedom** $\nu$ and exact $t_{1-\alpha/2, \nu}$ critical quantile (rather than mixing a $t$-test p-value with a hardcoded `1.96` normal quantile, which mismatches on smaller cluster/geo experiments!).

### Deterministic Splitting & Sample Ratio Mismatch (SRM)

Assign users via a deterministic cryptographic hash salted by `experiment_id`: `hash(f"{experiment_id}:{user_id}") % 10000`. Salting prevents the same cohort of users from landing in treatment across every experiment (carryover bias).

Whenever you expect a $50/50$ split and observe $48.2\% / 51.8\%$, run a **chi-square goodness-of-fit test** against the intended allocation ratios (typically at $\alpha_{\text{SRM}} = 0.01$ or $0.001$):

$$\chi^2_{\text{SRM}} = \sum_{k} \frac{(O_k - E_k)^2}{E_k}, \qquad df = K - 1$$

If $p_{\text{SRM}} < \alpha_{\text{SRM}}$, **STOP and discard the experiment readout**. SRM proves the arms are no longer comparable (common causes: treatment timeouts dropping telemetry beacons, bot filters hitting one arm unevenly, redirect race conditions, or triggering logs before vs. after eligibility filters).

### Variance Reduction: CUPED

Even with 100k users, high metric variance $\sigma^2$ slows detection. **CUPED** (Controlled-experiment Using Pre-Experiment Data) subtracts out variation predictable from a pre-experiment covariate $X_i$ (typically the same user's metric during the 14 days *prior* to launch):

$$Y_i^{\text{CUPED}} = Y_i - \theta\,(X_i - \bar{X})$$

Because randomization guarantees $\mathbb{E}[X_T] = \mathbb{E}[X_C]$, subtracting $\theta(X_i - \bar{X})$ leaves $\mathbb{E}[Y_T^{\text{CUPED}} - Y_C^{\text{CUPED}}] = \mathbb{E}[Y_T - Y_C]$ **strictly unbiased**. Setting $\theta$ to the OLS slope $\theta^* = \frac{\text{Cov}(Y, X)}{\text{Var}(X)}$ (estimated on pooled data) minimizes variance to:

$$\text{Var}(Y^{\text{CUPED}}) = \text{Var}(Y)\,(1 - \rho_{X, Y}^2)$$

Where $\rho_{X, Y}$ is the pre/post correlation. A correlation of $\rho = 0.70$ eliminates $49\%$ of variance, cutting required sample size and runtime in half! When users have no pre-experiment history (new signups), impute $X_i = \bar{X}$ or use ML covariates (CUPAC / in-experiment pre-trigger features) fit strictly on out-of-fold / pre-treatment data.

### Interference: Cluster Randomization, Switchbacks & Interleaving

User-level randomization assumes **SUTVA** (no spillover across units). In ridesharing, two-sided marketplaces, or social feeds, treated users consume shared supply or alter control users' feeds—biasing estimates toward zero or double-counting cannibalization.

| Design | Randomization Unit | When to Use | Key Tradeoff |
|---|---|---|---|
| **User A/B Split** | `user_id` | Independent web/app recommendations | Invalid under shared-supply interference |
| **Cluster / Geo Split** | Social cluster or city/market | Marketplaces, delivery, social graphs | Effective $N$ drops from millions of users to dozens of markets |
| **Time Switchback** | `(region, time_window)` | Ride-sharing dispatch, surge pricing | Needs **washout buffer** at window boundaries to block carryover |
| **Team-Draft Interleaving** | Item slots inside one query | Search / feed ranker comparisons | $10\text{--}100\times$ faster signal; measures relative CTR only, not retention/revenue |

### Sequential Testing vs. Peeking, Novelty Effects & Benjamini-Hochberg FDR

Checking a dashboard daily and stopping the moment $p < 0.05$ (**peeking**) inflates the overall false-positive rate to $20\text{--}30\%+$. Two principled alternatives allow early stopping safely:
1. **Group Sequential Testing (Alpha-Spending):** Pre-specify $K$ interim checkpoints and an alpha-spending curve. **O'Brien-Fleming** spends almost zero $\alpha$ early (requiring e.g. $p < 0.0005$ at 25% progress) and saves nearly the full $0.05$ for the planned end—preserving fixed-horizon power while letting massive regressions/wins stop early.
2. **Always-Valid Inference (mSPRT):** Mixture Sequential Probability Ratio Tests construct **anytime-valid p-values** and confidence sequences that maintain $\alpha$ across arbitrary continuous monitoring, trading slightly wider intervals for zero peeking penalty.

**Novelty / Primacy Effects & Multiple Comparisons:** Run experiments for at least **two full weekly cycles** ($14$ days) to smooth day-of-week seasonality and separate initial novelty clicks from steady-state behavior (plot treatment effect by cohort days-since-first-exposure). When evaluating $m$ secondary metrics or slices simultaneously, naive $p < 0.05$ expects $0.05m$ false discoveries. Rather than overly conservative Bonferroni ($\alpha / m$, which crushes power), control the **False Discovery Rate (FDR)** via **Benjamini-Hochberg**: sort p-values $p_{(1)} \le \dots \le p_{(m)}$, find the largest $k$ such that $p_{(k)} \le \frac{k}{m}q$, and reject hypotheses $1 \dots k$.

*When immediate-reward regret matters (e.g., short-lived headline/creative selection without delayed retention goals), **Multi-Armed Bandits** (Thompson Sampling) trade uniform statistical power for adaptive traffic allocation—see [Bandits & Exploration](../09-reinforcement-learning/02-bandits-and-exploration.md).*

## 3. Worked Numerical / Trace Example

### Part A: Power Sizing & CUPED Acceleration

Suppose baseline 7-day revenue per user has $\mu = \text{USD } 10.00$ and standard deviation $\sigma = \text{USD } 5.00$ ($\sigma^2 = 25.0$). You want $80\%$ power ($z_{0.80} = 0.8416$) at $\alpha = 0.05$ ($z_{0.975} = 1.960$) to detect $\delta = \text{USD } 0.25$ ($2.5\%$ relative lift).

1. **Standard unadjusted sample size per arm:**
   $$n_{\text{std}} = \frac{2\,(1.960 + 0.8416)^2 \cdot 25.0}{0.25^2} = \frac{2\,(7.8490) \cdot 25.0}{0.0625} = \frac{392.45}{0.0625} = \mathbf{6{,}279\text{ users/arm}}$$
   ($12{,}558$ total users).
2. **With CUPED ($\rho_{X,Y} = 0.70$ against prior 14-day spend):**
   $$\sigma^2_{\text{CUPED}} = 25.0 \times (1 - 0.70^2) = 25.0 \times 0.51 = 12.75$$
   $$n_{\text{CUPED}} = 6{,}279 \times 0.51 = \mathbf{3{,}203\text{ users/arm}}$$
   CUPED saves $6{,}152$ users—nearly halving experiment duration!

### Part B: SRM Check & Benjamini-Hochberg FDR

1. **SRM Check:** Intended $50/50$ split yields $O_C = 48{,}200$ and $O_T = 51{,}800$ ($N = 100{,}000$, $E_C = E_T = 50{,}000$).
   $$\chi^2_{\text{SRM}} = \frac{(48{,}200 - 50{,}000)^2}{50{,}000} + \frac{(51{,}800 - 50{,}000)^2}{50{,}000} = \frac{2 \times 1{,}800^2}{50{,}000} = \mathbf{129.6}$$
   With $df = 1$, critical $\chi^2_{1, 0.999} = 10.83 \ll 129.6$ ($p \approx 5 \times 10^{-30}$). **Hard STOP**—do not analyze lifts until the assignment/logging leak is fixed.
2. **Benjamini-Hochberg FDR ($q = 0.05$ across $m = 5$ metrics):**
   Sorted p-values: $p_{(1)}=0.008,\; p_{(2)}=0.019,\; p_{(3)}=0.032,\; p_{(4)}=0.140,\; p_{(5)}=0.410$.
   - $k=1$: $0.008 \le \frac{1}{5}(0.05) = 0.010$ (pass)
   - $k=2$: $0.019 \le \frac{2}{5}(0.05) = 0.020$ (pass)
   - $k=3$: $0.032 > \frac{3}{5}(0.05) = 0.030$ (fail)
   Largest passing rank is $k = 2$, so reject metrics $(1)$ and $(2)$ (whereas Bonferroni $\alpha/5 = 0.010$ would reject only metric $(1)$).

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
import numpy as np
from scipy import stats


def detect_srm(
    observed_counts: dict[str, int],
    expected_ratios: dict[str, float],
    alpha: float = 0.01,
) -> dict[str, object]:
    """Chi-square goodness-of-fit test for Sample Ratio Mismatch."""
    total = sum(observed_counts.values())
    if total <= 0:
        raise ValueError("Total observations must be positive")
    variants = list(expected_ratios.keys())
    obs = np.array([observed_counts[v] for v in variants], dtype=float)
    exp = np.array([expected_ratios[v] * total for v in variants], dtype=float)
    chi2_stat, p_value = stats.chisquare(f_obs=obs, f_exp=exp)
    return {
        "srm_detected": bool(p_value < alpha),
        "chi2_stat": float(chi2_stat),
        "p_value": float(p_value),
    }


def analyze_experiment(
    control: np.ndarray,
    treatment: np.ndarray,
    alpha: float = 0.05,
) -> dict[str, object]:
    """Welch's two-sample t-test with ddof=1 variance and matched Welch-Satterthwaite CI."""
    c = np.asarray(control, dtype=float)
    t = np.asarray(treatment, dtype=float)
    nc, nt = len(c), len(t)
    if nc < 2 or nt < 2:
        raise ValueError("Each arm requires at least 2 observations")

    t_stat, p_value = stats.ttest_ind(t, c, equal_var=False)
    diff = float(t.mean() - c.mean())
    var_c = float(np.var(c, ddof=1))
    var_t = float(np.var(t, ddof=1))
    se_sq = var_t / nt + var_c / nc
    se = math.sqrt(se_sq)

    # Exact Welch-Satterthwaite degrees of freedom matching ttest_ind(equal_var=False)
    df_num = se_sq ** 2
    df_den = ((var_t / nt) ** 2) / (nt - 1) + ((var_c / nc) ** 2) / (nc - 1)
    df = df_num / df_den if df_den > 0 else float(nc + nt - 2)
    t_crit = float(stats.t.ppf(1.0 - alpha / 2.0, df))

    return {
        "diff": diff,
        "rel_lift": diff / float(c.mean()) if c.mean() != 0 else 0.0,
        "t_stat": float(t_stat),
        "df": float(df),
        "p_value": float(p_value),
        "ci": (diff - t_crit * se, diff + t_crit * se),
        "significant": bool(p_value < alpha),
    }


def cuped_analysis(
    control_y: np.ndarray,
    treatment_y: np.ndarray,
    control_x_pre: np.ndarray,
    treatment_x_pre: np.ndarray,
    alpha: float = 0.05,
) -> dict[str, object]:
    """CUPED variance reduction using pre-experiment covariate X."""
    cy, ty = np.asarray(control_y, dtype=float), np.asarray(treatment_y, dtype=float)
    cx, tx = np.asarray(control_x_pre, dtype=float), np.asarray(treatment_x_pre, dtype=float)

    all_y = np.concatenate([cy, ty])
    all_x = np.concatenate([cx, tx])
    var_x = float(np.var(all_x, ddof=1))
    theta = float(np.cov(all_y, all_x, ddof=1)[0, 1] / var_x) if var_x > 0 else 0.0
    x_mean = float(all_x.mean())

    c_adj = cy - theta * (cx - x_mean)
    t_adj = ty - theta * (tx - x_mean)
    var_red = 1.0 - (float(np.var(c_adj, ddof=1)) / float(np.var(cy, ddof=1)))

    res = analyze_experiment(c_adj, t_adj, alpha=alpha)
    res["theta"] = theta
    res["variance_reduction_pct"] = var_red * 100.0
    return res


def benjamini_hochberg(p_values: list[float], q: float = 0.05) -> list[bool]:
    """Return boolean rejection mask controlling False Discovery Rate at level q."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    max_k = -1
    for rank, (_, p) in enumerate(indexed, start=1):
        if p <= (rank / m) * q:
            max_k = rank
    rejected = [False] * m
    if max_k > 0:
        for orig_idx, _ in indexed[:max_k]:
            rejected[orig_idx] = True
    return rejected


if __name__ == "__main__":
    assert detect_srm({"c": 48_200, "t": 51_800}, {"c": 0.5, "t": 0.5})["srm_detected"] is True
    assert benjamini_hochberg([0.008, 0.019, 0.032, 0.140, 0.410], q=0.05) == [
        True, True, False, False, False
    ]
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Ignoring SRM** | Huge fake lift on 48/52 traffic split | Treatment timeouts or trigger mismatch drop rows selectively | Run `detect_srm` automatically; block readouts when $p < 0.01$ |
| **Naive peeking** | False ship decisions spike 4–6$\times$ | Stopping daily whenever $p < 0.05$ | Pre-commit horizon or use **O'Brien-Fleming / mSPRT** |
| **SUTVA / network leakage** | Treatment wins offline, flat/negative in full rollout | Treated & control users share drivers, inventory, or feeds | Switch to **cluster**, **geo-market**, or **switchback + washout** |
| **Day-3 novelty spike** | CTR jumps $+8\%$ in week 1, returns to $0\%$ in week 3 | Users click shiny new UI temporarily | Run $\ge 14$ days and slice effect by user exposure age |
| **Multiple-testing fishing** | 1 of 20 dashboard metrics shows $p = 0.03$ | Uncorrected Type I error ($1 - 0.95^{20} = 64\%$) | Pre-register 1 primary metric; adjust secondaries via **Benjamini-Hochberg** |
| **P-value without effect size** | $p < 0.0001$ on a $+0.02\%$ lift | $N = 10\text{M}$ makes trivial noise significant | Require CI lower bound $>$ MDE and positive net ROI |

**What breaks first in practice:** Trigger dilution and late SRM bugs. If your hash splitter assigns 50/50 at page load, yet only users who scroll to the ML widget log an exposure event—and the treatment model takes $300\text{ ms}$ longer to render—users bounce before exposure logs fire, creating an invisible SRM or survivorship bias among logged users. Always log assignment *at decision time* before rendering, and evaluate Intent-to-Treat (all assigned users) alongside triggered slices.

## 6. Interview Angles

- **Q1 [Easy]: Your 50/50 experiment shows 48,500 control vs. 51,500 treatment users, and treatment has +4% revenue ($p = 0.002$). Do you ship?**
  - **Answer:** **No—stop immediately.** A $48.5\% / 51.5\%$ split over $100{,}000$ users yields $\chi^2 = 90.0$ ($p < 10^{-20}$), an extreme **Sample Ratio Mismatch (SRM)**. Randomization or telemetry is broken (e.g., crash/timeout dropping lower-value control events or assignment skew), which confounds the $+4\%$ lift. Fix the bug and re-run from scratch.
  - **Cross-questions to expect:** *What are the top three engineering bugs that cause SRM?* (Asymmetric latency/crashes before logging, bot-filter asymmetry, and caching/CDN serving stale variant assignments.)
  - **Trap:** Offering to "re-weight or propensity-match" around an SRM instead of halting the test.

- **Q2 [Medium]: Explain CUPED mathematically and describe when it provides almost zero speedup.**
  - **Answer:** CUPED forms $Y_{\text{CUPED}} = Y - \theta(X - \bar{X})$ using pre-experiment covariate $X$ and optimal $\theta = \text{Cov}(Y, X)/\text{Var}(X)$, shrinking variance by factor $(1 - \rho_{X,Y}^2)$ without biasing the ATE because $\mathbb{E}[X_T] = \mathbb{E}[X_C]$ under randomization. CUPED yields near-zero reduction when $\rho_{X,Y} \approx 0$—for example, new/cold-start users with no pre-period data, rare one-off purchase products, or metrics dominated by brand-new session shocks unrelated to past behavior.
  - **Cross-questions to expect:** *Is it valid to fit $\theta$ using post-treatment features collected after exposure?* (**No**—adjusting for post-treatment variables affected by treatment introduces collider/mediator bias; covariates must be strictly pre-experiment!)
  - **Trap:** Computing separate $\theta_T$ and $\theta_C$ per arm on small samples (which can introduce subtle bias) instead of estimating one pooled $\theta$.

- **Q3 [Medium]: Why does continuous peeking break A/B tests, and how do O'Brien-Fleming and mSPRT differ?**
  - **Answer:** Checking $p < 0.05$ every day runs multiple correlated hypothesis tests, inflating Type I error above $20\%$. **O'Brien-Fleming** (group sequential) pre-commits $K$ interim looks and spends almost no $\alpha$ early (stringent early cutoff) so the final boundary stays close to $0.05$, maintaining high power if run to completion. **mSPRT** (always-valid inference) integrates likelihood ratios over a mixing prior, yielding valid p-values at *any* stopping time without pre-specifying checkpoints, at the cost of wider confidence sequences.
  - **Cross-questions to expect:** *If O'Brien-Fleming lets you stop early, why not run 100 interim checks?* (Group sequential bounds weaken slightly as $K$ grows; if truly continuous peeking is required by stakeholders, switch to mSPRT.)
  - **Trap:** Stopping an unadjusted fixed-horizon test early just because "the p-value hit 0.01 on day 4."

- **Q4 [Hard]: How do you run an A/B test on a two-sided ride-sharing or delivery pricing model where user-level splits fail?**
  - **Answer:** User-level randomization violates **SUTVA**: if treated riders get lower surge prices and book all nearby drivers, control riders face longer ETAs and lower conversion (cannibalization exaggerates treatment lift). Use either **Geo/Market Cluster Randomization** (randomize whole cities, analyze at city-cluster level—accepting fewer effective $N$ and using synthetic control / pre-period matching) or **Time Switchback Design** (alternate entire cities between Control and Treatment every 30–60 minutes, discarding a **washout buffer** at window transitions so carryover trips from the prior regime don't leak across windows, and computing cluster-robust SEs by window).
  - **Cross-questions to expect:** *How do you choose the switchback window length?* (Longer than typical trip/fulfillment cycle so carryover decays, yet short enough to accumulate many independent time blocks across peak/off-peak hours.)
  - **Trap:** Running `stats.ttest_ind` at the *trip* level inside a switchback or geo-cluster test—that pretends trips within a city-hour are independent and massively underestimates standard errors.

## 7. Takeaways & Connections

- **Trust the split before the lift:** Check SRM at $p < 0.01$ before reading a single metric; never ship through an SRM.
- **Accelerate honestly:** Use CUPED on pre-period covariates (or Team-Draft Interleaving for rankers) instead of peeking.
- **Respect interference and multiplicity:** Use cluster/switchback designs for marketplaces, exact Welch CIs (`ddof=1`), and Benjamini-Hochberg FDR across metric suites.

**Next & Related:**
- [Causal Inference When You Can't Randomize](07-causal-inference.md) — DiD, RDD, Synthetic Control, IPW/AIPW, and IV when online A/B isn't possible.
- [Error Analysis & The Offline–Online Gap](02-error-analysis-and-offline-online-gap.md) — shadow mode, canary guardrails, and bridging offline evals to online tests.
- [Hypothesis Testing & Statistical Traps](../01-math-foundations/03-hypothesis-testing-and-stats-traps.md) — power, p-value traps, FDR, and experimental design foundations.
- [Bandits & Exploration](../09-reinforcement-learning/02-bandits-and-exploration.md) — Thompson Sampling and UCB when minimizing regret beats fixed splits.
- [Online Evaluation & Experimentation (LLMs)](../../ai-engineering/14-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md) — interleaving, implicit user signals, and guardrail telemetry in AI products.
