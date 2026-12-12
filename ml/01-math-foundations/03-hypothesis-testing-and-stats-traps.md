---
module: "01 — Math Foundations"
topic: "Hypothesis Testing and Statistical Traps"
subtopic: "p-Values, Power & MDE, Parametric/Non-Parametric Tests, FDR, Peeking & Paradoxes"
prerequisites: ["02-probability-and-distributions.md"]
difficulty: "intermediate"
tags: ["statistics", "hypothesis-testing", "ab-testing", "multiple-testing", "simpsons-paradox", "stats-traps"]
status: "unread"
---
# Hypothesis Testing and Statistical Traps

```mermaid
flowchart TD
    EXP["Experiment / Model Comparison"] -->|"1. Pre-register"| POW["Fix alpha, Power (1 - beta) & MDE -> Sample Size n"]
    POW -->|"2. Collect full n (no peeking)"| TEST{"Distributional Check"}
    TEST -->|"Proportions / Large n means"| ZT["Two-Sample Z-test / Welch t-test"]
    TEST -->|"Contingency counts"| CHI["Chi-Square Test"]
    TEST -->|"Skewed / Non-Normal / Custom Metric"| NP["Mann-Whitney U or Bootstrap CI"]
    ZT & CHI & NP -->|"Testing m metrics?"| CORR["Bonferroni (FWER) or Benjamini-Hochberg (FDR)"]
    CORR -->|"Always stratify & check DAG"| PAR{"Simpson's Paradox / Confounders / Selection Bias?"}
```

## 1. The Problem & Intuition

Offline validation accuracy improved from `82.3%` to `83.1%`, or a two-week A/B test on `20` dashboard metrics shows `p = 0.03` on secondary metric #14. Is that lift real signal worth shipping, or random sampling noise amplified by bad experimental hygiene?

Statistical inference breaks in practice not because engineers forget formulas, but because **human intuition systematically abuses p-values and ignores selection effects**:
- Checking a dashboard daily and stopping the moment $p < 0.05$ inflates a $5\%$ false-positive budget into a $25\%\text{–}35\%$ false-positive rate.
- Testing 20 metrics without correction virtually guarantees at least one "statistically significant" winner under pure noise.
- Aggregating subgroups with unequal traffic allocation can reverse the direction of a genuine treatment effect (**Simpson's paradox**), tricking teams into shipping the inferior model.

## 2. First-Principles Mechanics

### p-Values, Error Tradeoffs, Power, and MDE

Hypothesis testing compares a null hypothesis $H_0$ (zero difference) against $H_1$. The **p-value** is $P(\text{statistic as extreme or more} \mid H_0\text{ is true})$. It is **not** $P(H_0 \text{ is true})$, **not** the probability the result is a fluke, and **not** a measure of practical effect size (at $n = 10^7$, a meaningless $+0.001\%$ lift yields $p < 0.001$).

| Decision Matrix | $H_0$ True (No Effect) | $H_1$ True (Real Effect) |
|---|---|---|
| **Reject $H_0$** | **Type I Error ($\alpha$)** — False positive | **Power ($1 - \beta$)** — True detection |
| **Fail to Reject $H_0$** | Correct negative ($1 - \alpha$) | **Type II Error ($\beta$)** — Missed effect |

At fixed sample size $n$, lowering $\alpha$ increases $\beta$. You break that tradeoff only by increasing $n$. Before launching an A/B test, fix $\alpha$ (typically $0.05$), target power $1 - \beta$ (typically $0.80$ or $0.90$), and the **Minimum Detectable Effect (MDE)** $\Delta p$—the smallest business-meaningful lift. For equal-arm proportions with baseline $p$:

$$n_{\text{per arm}} \approx \frac{2\,(z_{\alpha/2} + z_\beta)^2 \, p(1-p)}{(\Delta p)^2}$$

Notice the inverse-square law: halving MDE requires **$4\times$ the traffic**.

### Choosing the Right Test & Confidence Interval

| Scenario | Test / Estimator | Key Assumption & Caveat |
|---|---|---|
| **Conversion / CTR rates** | Two-proportion $Z$-test | Independent users; cluster SEs by `user_id` if users repeat |
| **Continuous means (revenue, latency)** | **Welch's $t$-test** (unequal variances) | Prefer over Student's $t$-test; handles unequal arm variances safely |
| **Categorical contingency table** | **Pearson $\chi^2$ test** | Expected count $\ge 5$ per cell; otherwise Fisher's exact test |
| **Heavily skewed / ordinal outcomes** | **Mann–Whitney $U$ test** | Rank-based (tests stochastic dominance, not raw mean equality) |
| **AUC, medians, ratios (no closed-form SE)** | **Percentile / Paired Bootstrap CI** | Resample clusters $B \ge 1{,}000$ times; unreliable for tiny $n < 30$ |
| **Small-proportion CI ($p \approx 0.1\%$)** | **Wilson Score Interval** | Avoids Wald CI's failure mode of extending outside $[0, 1]$ |

Remember the frequentist vs. Bayesian distinction: a **95% Confidence Interval** means that under repeated sampling, $95\%$ of constructed intervals cover the fixed true parameter (not that there is a $95\%$ probability the parameter lies inside this single realized interval, which is the **Bayesian credible interval** interpretation). Also never declare non-significance just because two individual CIs overlap—compute the CI of the difference directly.

### Multiple Testing: Bonferroni vs. Benjamini–Hochberg

Testing $m$ independent null hypotheses at level $\alpha$ gives Family-Wise Error Rate $\text{FWER} = 1 - (1 - \alpha)^m$ (at $m = 20, \alpha = 0.05$, $\text{FWER} \approx 64\%$).
- **Bonferroni (FWER control):** Reject if $p_i \le \alpha / m$. Guarantees $P(\ge 1\text{ false positive}) \le \alpha$, but slashes statistical power when $m$ is large or tests correlate. Use for confirmatory/clinical decisions.
- **Benjamini–Hochberg (FDR control):** Controls the expected fraction of false discoveries among rejections. Sort p-values $p_{(1)} \le \cdots \le p_{(m)}$, find the largest $k$ such that $p_{(k)} \le \frac{k}{m}\alpha$, and reject hypotheses $1 \dots k$. Use for multi-metric A/B dashboards and large feature screens.

### Four Classic Statistical Traps

1. **Sequential Peeking:** Testing daily until $p < 0.05$ violates fixed-horizon p-value guarantees. Fix: pre-commit to sample size $n$, or use **always-valid sequential tests** (mSPRT / alpha-spending).
2. **Simpson's Paradox:** A confounder correlated with both group assignment and outcome reverses subgroup trends when pooled. Always check stratified cohorts and verify sample-ratio mismatch (SRM).
3. **Regression to the Mean:** Selecting extreme outliers (top-performing campaigns or worst error buckets in week 1) guarantees they drift back toward average in week 2 purely from measurement noise, even with zero intervention. Always evaluate against an untreated control group.
4. **Collider & Survivorship Bias:** Training or evaluating only on "surviving" records (for example, modeling loan default solely on approved applicants, or cancer survival on confirmed hospital admissions) conditions on a collider and induces spurious negative correlations.

## 3. Worked Numerical / Trace Example

**Trace A — Power & Sample Size Sizing:**
Baseline checkout conversion is $p = 0.05$. Product wants to detect $\Delta p = 0.005$ ($+0.5\text{ pp}$ absolute, $+10\%$ relative) at $\alpha = 0.05$ ($z_{0.025} = 1.96$) and $80\%$ power ($z_{0.20} = 0.8416$):

$$n_{\text{per arm}} = \frac{2\,(1.96 + 0.8416)^2 \times 0.05(0.95)}{0.005^2} = \frac{2 \times 7.8490 \times 0.0475}{0.000025} = \frac{0.74565}{0.000025} \approx 29{,}826\text{ users/arm}$$

Total required sample $\approx 59{,}652$ users. At $6{,}000$ daily users, you must run the experiment for **10 full days** (or 14 days to capture two full weekly cycles) before declaring a winner.

**Trace B — Benjamini–Hochberg Step-by-Step ($m = 5, \alpha = 0.05$):**
Suppose you observe sorted p-values `[0.008, 0.015, 0.029, 0.041, 0.210]`:

| Rank $k$ | Observed $p_{(k)}$ | BH Threshold $\frac{k}{5}(0.05)$ | Decision Check |
|---|---|---|---|
| $1$ | $0.008$ | $0.010$ | $0.008 \le 0.010$ (passes) |
| $2$ | $0.015$ | $0.020$ | $0.015 \le 0.020$ (passes) |
| $3$ | $0.029$ | $0.030$ | $0.029 \le 0.030$ (**largest passing $k = 3$**) |
| $4$ | $0.041$ | $0.040$ | $0.041 > 0.040$ (fails!) |
| $5$ | $0.210$ | $0.050$ | $0.210 > 0.050$ (fails) |

- **Naive unadjusted ($\le 0.05$):** Rejects $4$ metrics ($k=1\dots 4$).
- **Bonferroni ($\le 0.010$):** Rejects only $1$ metric ($k=1$).
- **Benjamini–Hochberg:** Rejects $k = 1, 2, 3$—controlling FDR at $5\%$ without throwing away true discoveries at ranks 2 and 3.

**Trace C — Simpson's Paradox Numerical Reversal:**
Comparing Model A vs. Model B across $120$ requests each, routed unevenly across Easy (Desktop) and Hard (Mobile) traffic:

| Segment | Model A Success | Model B Success | Winner in Segment |
|---|---|---|---|
| **Desktop (Easy)** | $90 / 100 = 90.0\%$ | $38 / 40 = 95.0\%$ | **Model B** |
| **Mobile (Hard)** | $10 / 20 = 50.0\%$ | $44 / 80 = 55.0\%$ | **Model B** |
| **Pooled Aggregate** | $100 / 120 = 83.3\%$ | $82 / 120 = 68.3\%$ | **Model A** (Reversal!) |

Model B beats Model A in **both** segments by $+5.0\text{ pp}$, yet loses by $-15.0\text{ pp}$ in aggregate because Model A disproportionately received easy Desktop traffic—a textbook SRM/confounder trap.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math


def sample_size_two_proportions(p_baseline: float, mde: float, alpha: float = 0.05, power: float = 0.80) -> int:
    """Normal-approximation sample size per arm (defaults to z_{0.025}=1.96, z_{0.20}=0.8416)."""
    z_alpha = 1.959964 if math.isclose(alpha, 0.05) else 2.575829
    z_beta = 0.841621 if math.isclose(power, 0.80) else 1.281552
    numerator = 2.0 * ((z_alpha + z_beta) ** 2) * p_baseline * (1.0 - p_baseline)
    return math.ceil(numerator / (mde ** 2))


def benjamini_hochberg(p_values: list[float], alpha: float = 0.05) -> list[bool]:
    """Return boolean rejection mask controlling False Discovery Rate at alpha."""
    m = len(p_values)
    indexed = sorted(enumerate(p_values), key=lambda pair: pair[1])
    max_k = -1
    for rank, (_, p_val) in enumerate(indexed, start=1):
        if p_val <= (rank / m) * alpha:
            max_k = rank
    rejected = [False] * m
    if max_k > 0:
        for orig_idx, _ in indexed[:max_k]:
            rejected[orig_idx] = True
    return rejected


def two_proportion_z_test(conv_a: int, n_a: int, conv_b: int, n_b: int) -> tuple[float, float]:
    """Return (z_stat, two_sided_p_value) using standard normal erfc."""
    p_a, p_b = conv_a / n_a, conv_b / n_b
    p_pool = (conv_a + conv_b) / (n_a + n_b)
    se = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b))
    z = (p_b - p_a) / se
    p_val = math.erfc(abs(z) / math.sqrt(2.0))
    return z, p_val


if __name__ == "__main__":
    print("Required n/arm:", sample_size_two_proportions(0.05, 0.005))
    print("BH rejections:", benjamini_hochberg([0.008, 0.015, 0.029, 0.041, 0.210], alpha=0.05))
    z_val, p_val = two_proportion_z_test(1500, 30000, 1650, 30000)
    print(f"Z={z_val:.3f}, p={p_val:.5f}")
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Peeking / Optional Stopping** | Winning A/B lifts vanish completely post-launch | Repeatedly checking daily p-values and stopping as soon as $p < 0.05$ | Pre-register $n$ from MDE; use always-valid sequential tests (mSPRT) for continuous monitoring |
| **Sample Ratio Mismatch (SRM)** | 50/50 experiment shows 52/48 split and puzzling metric shifts | Client logging dropout, bot filtering, or broken randomization hash | Run $\chi^2$ SRM check ($p < 0.001$ blocks readout) before inspecting any KPI |
| **User-Level vs. Event-Level Unit** | Massive p-value significance on tiny shifts | Treating correlated clicks per user as i.i.d. observations ($n$ inflated) | Randomize and aggregate at `user_id` level, or use delta-method / cluster bootstrap |
| **Novelty / Primacy Effect** | Week-1 CTR jumps $+8\%$ then decays to $0\%$ in Week 3 | Users click new UI out of curiosity (or reject unfamiliar layout initially) | Run tests $\ge 2$ weekly cycles; compare new vs. returning user cohorts |
| **Survivorship / Label Selection** | Credit model looks great on funded loans, blows up on open traffic | Model trained/evaluated only on outcomes observed under old approval policy | Run randomized exploration slice or inverse propensity weighting (IPW) |

**What breaks first in practice:** **Randomization and logging integrity (SRM) plus sequential peeking.** Before arguing over Welch's $t$-test vs. Mann–Whitney $U$, verify that your 50/50 split actually delivered 50.0% vs. 50.0% users and that nobody stopped the test early because Tuesday looked promising.

## 6. Interview Angles

### [Easy] Explain a p-value to a product manager who asks: "Does $p = 0.03$ mean there is a 97% chance our new model is better?"

No—$p = 0.03$ does **not** give a 97% probability that the model works. It assumes the new model has **zero real effect** ($H_0$) and says: if we repeated this experiment under pure chance, only 3% of runs would look this extreme or more. To decide whether to ship, inspect the **effect size and 95% confidence interval** against engineering and risk costs.

**Cross-questions to expect:** What additional assumption would you need to compute $P(H_1 \mid \text{data})$? (A Bayesian prior over effect size.)

**Trap:** Conflating $P(\text{data} \mid H_0)$ with $P(H_0 \mid \text{data})$ (the prosecutor's fallacy).

### [Medium] You ran an A/B test on 40 metrics and metric #27 moved with $p = 0.02$. Should you ship?

Do not ship on that metric alone. At $\alpha = 0.05$ across $40$ tests, you expect $40 \times 0.05 = 2$ false positives purely by chance. Pre-register **one primary decision metric** (and explicit guardrail metrics) before launch; apply **Benjamini–Hochberg** FDR control to exploratory metrics and treat any surprising secondary hit as a hypothesis for a dedicated follow-up experiment.

**Cross-questions to expect:** When would you choose Bonferroni over Benjamini–Hochberg?

**Trap:** Filtering to the one metric with $p < 0.05$ post-hoc (p-hacking / HARKing).

### [Hard] An observational analysis shows users who received a retention model's discount churned *more* than un-targeted users, even after matching on tenure. Diagnose why.

Two likely mechanisms: (1) **Unobserved confounding / selection bias**—the model targeted high-risk users using intent signals not captured by tenure alone, creating residual bias; (2) **Simpson's paradox / collider bias**—if you conditioned on post-treatment engagement or imbalanced channel splits, aggregate trends can flip. You cannot resolve unobserved confounding with observational matching alone; validate with a randomized holdout (RCT), Difference-in-Differences (DiD), or an Instrumental Variable (see [04 — Evaluation](../04-evaluation/README.md)).

**Cross-questions to expect:** What assumption does Difference-in-Differences require? (Parallel trends absent treatment.) What makes a valid instrument?

**Trap:** Proposing more observational regression controls when treatment assignment depends on unmeasured customer intent.

## 7. Takeaways & Connections

- **Size experiments before running them:** Fix $\alpha$, power ($1-\beta$), and business MDE upfront; halving MDE requires $4\times$ sample size.
- **Guard against false discoveries & peeking:** Never stop early on raw p-values; separate one primary KPI from Benjamini–Hochberg-adjusted exploratory metrics.
- **Stratify before claiming causality:** Check SRM, subgroup slices (Simpson's paradox), regression to the mean, and selection/collider bias.
- **Next Lesson:** [04 — Optimization and Loss Landscapes](04-optimization-and-loss-landscapes.md) shifts from statistical evaluation to how optimizers navigate convex and non-convex training surfaces.
- **Related Modules:** [04 — Evaluation](../04-evaluation/README.md) (A/B experimentation infra & causal inference) · [Online Evals & SRM](../../ai-engineering/14-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md).
