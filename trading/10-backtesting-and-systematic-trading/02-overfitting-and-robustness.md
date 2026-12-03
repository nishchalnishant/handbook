---
module: "Trading / Backtesting and Systematic Trading"
topic: "Overfitting and Robustness"
subtopic: "Curve-fitting, multiple testing, parameter plateaus, deflated Sharpe, Monte Carlo trade reshuffle"
prerequisites: ["01-backtesting-basics.md"]
difficulty: "intermediate"
tags: ["overfitting", "robustness", "multiple-testing", "deflated-sharpe", "monte-carlo", "parameter-stability"]
status: "unread"
---

# Overfitting and Robustness

```mermaid
flowchart TD
    A["Idea with economic logic"] --> B["Parameter sweep"]
    B --> C{"Neighborhood of optimum also profitable?"}
    C -->|"No: spike"| X["Fragile: reject"]
    C -->|"Yes: plateau"| D["Other instruments and periods"]
    D --> E["Monte Carlo trade reshuffle"]
    E --> F["Discount Sharpe for number of trials"]
    F --> G["Walk-forward and forward test"]
```

## 1. The Problem & Intuition

Give a computer enough knobs and enough tries and it will find a strategy that would have made a fortune on the past. This is not skill. Price history is one noisy realization, and any rule with free parameters can bend to fit its noise: a moving-average length of 17, an ATR multiple of 2.37, an RSI threshold of 67.3. The result is a beautiful equity curve that has memorized the sample rather than captured an edge. On new data the fitted noise is gone, and only whatever real signal existed remains, which is usually far less.

This is the same bias-variance story as in supervised learning (see [ML overview](../../ml/README.md)): a model with too much capacity for its data has low training error and high test error. A strategy with ten tunable parameters evaluated on 40 trades has far more capacity than data. The second, subtler cause is multiple testing: even if each strategy has few parameters, trying hundreds of ideas and reporting the best guarantees a lucky winner. Robustness is therefore the discipline of asking, after a good backtest, "how much of this would I expect from chance and noise alone?"

Typical warning signs: an unrealistically high win rate (above 75%) with a very smooth curve, performance that collapses when a parameter moves by 10%, results that exist on one symbol or one period only, and a strategy that fails the first out-of-sample window.

## 2. First-Principles Mechanics

**Capacity versus data.** Roughly, the number of independent decisions (parameters times the number of distinct values tried) should be small relative to the number of independent trades. Rules of thumb are weak, but the direction is firm: simple rules with one or two indicators and one or two levels generalize better.

**Multiple testing.** If you test $N$ strategies with true Sharpe zero, the best observed Sharpe grows with $N$. The standard error of an annualized Sharpe estimate over $T$ years is about $1/\sqrt{T}$. The expected maximum of $N$ standard normals is about 2.5 for $N=100$ and 2.75 for $N=200$ (it grows slowly, bounded above by $\sqrt{2\ln N}$), so the best of $N$ useless strategies shows an annualized Sharpe of roughly $E[\max_N]/\sqrt{T}$.

**Deflated Sharpe idea.** Bailey and Lopez de Prado formalized this: adjust the observed Sharpe for the number of trials, the variance of Sharpe across trials, and non-normal returns (skew and kurtosis), then ask for the probability that the true Sharpe exceeds zero. You do not need the full formula in an interview. You need the logic: a Sharpe of 1.1 is impressive from one pre-registered idea and unimpressive as the best of 100 variants. Record every variant you try.

**Parameter stability.** Plot performance across the parameter grid. A robust strategy shows a plateau: the optimum's neighbors (SMA 18, 20, 22) are also profitable. A fragile one shows a spike. Choose the center of a broad plateau rather than the peak, because the plateau is where live drift will land you.

**Out-of-sample discipline.** Never report performance on data used to choose parameters. Reserve the last 20 to 30% of history or use walk-forward (see [Walk-Forward and Forward Testing](03-walk-forward-and-forward-testing.md)). Each peek at the holdout and subsequent tweak turns it back into in-sample data.

**Monte Carlo trade reshuffle.** The backtest's trade order is one permutation. Resample or shuffle the trade results (in R multiples) thousands of times and recompute max drawdown and ending equity. This gives distributions instead of a single path and tells you the drawdown you should size for. A related permutation test shuffles returns or signals to build a null distribution: if random signals often match your performance, there is no edge.

| Technique | Detects | Does not detect |
|---|---|---|
| Parameter plateau | Knife-edge optimization | A flawed core idea |
| Multi-instrument test | Single-market fit | Regime-wide failure |
| Deflated Sharpe / trial count | Selection luck | Lookahead bugs |
| Monte Carlo reshuffle | Path luck, true drawdown range | Edge that is not there |
| Out-of-sample / walk-forward | Time-specific fit | Execution problems |

## 3. Worked Numerical / Trace Example

**Selection luck.** You test 100 parameter combinations on 5 years of data. Assume none has any edge (true Sharpe 0). Standard error of the Sharpe is $1/\sqrt5=0.447$. Expected maximum of 100 standard normals is about 2.5, so the best combination shows a Sharpe near $2.5\times0.447=1.12$. A reported "Sharpe 1.1" is exactly what pure noise produces after 100 tries. With only one pre-specified test, 1.1 would be $1.1/0.447=2.5$ standard errors, convincing. The same number means opposite things depending on trial count.

**Parameter plateau.** SMA-length sweep results (annual return): 10 gives 2%, 14 gives 3%, 18 gives 9%, 20 gives 11%, 22 gives 10%, 26 gives 8%, 30 gives 3%. The peak at 20 has neighbors at 9 to 10, so there is a plateau across 18 to 26. Contrast: 18 gives -4%, 20 gives 11%, 22 gives -3% would be a spike you reject.

**Monte Carlo reshuffle.** A system has 40 trades per year, win rate 45%, winners +2R, losers -1R. Expectancy is $0.45\times2-0.55\times1=0.35$R per trade, so about 14R per year. Chance of 8 losses in a row starting at a given trade is $0.55^8$: $0.55^2=0.3025$, $0.3025^2=0.0915$, $0.0915^2=0.00837$, about 0.84%. A streak can begin on the first trade (probability 0.0084) or after a win at any of the other 32 start positions (each $0.45\times0.0084$), so the chance of at least one 8-loss run in 40 trades is roughly $0.0084\times(1+32\times0.45)\approx13\%$. An 8R drawdown from streaks alone is therefore plausible about one year in eight, even though the historical backtest may have shown only 5R. Risking 1% per R, expect 8% drawdowns without any edge decay.

## 4. Minimal Code / Config / Execution Pattern

```python
from statistics import NormalDist

import numpy as np

def monte_carlo_drawdown(trade_r, risk_pct=0.01, n_sims=5000, seed=7):
    """Reshuffle trade results (in R) and return the drawdown distribution."""
    rng = np.random.default_rng(seed)
    r = np.asarray(trade_r, dtype=float)
    max_dds, finals = [], []
    for _ in range(n_sims):
        perm = rng.permutation(r)                       # same trades, new order
        equity = np.cumprod(1 + perm * risk_pct)
        peak = np.maximum.accumulate(equity)
        max_dds.append(float((1 - equity / peak).max()))
        finals.append(float(equity[-1]))
    return {
        "dd_median": float(np.median(max_dds)),
        "dd_95": float(np.percentile(max_dds, 95)),
        "final_5th": float(np.percentile(finals, 5)),
    }

def expected_max_sharpe_noise(n_trials, years):
    """Approx best annualized Sharpe of n_trials zero-edge strategies."""
    z = NormalDist().inv_cdf((n_trials - 0.375) / (n_trials + 0.25))  # Blom
    return z / np.sqrt(years)

if __name__ == "__main__":
    trades = [2.0] * 18 + [-1.0] * 22                   # 40 trades, 45% win
    print(monte_carlo_drawdown(trades))
    print(round(expected_max_sharpe_noise(100, 5), 2))
```

Note the reshuffle keeps the same trades, so final equity is identical in every shuffle; it varies only the path. Use bootstrap resampling with replacement (`rng.choice`) if you also want ending-equity uncertainty. The noise function returns about 1.12 for 100 trials over 5 years, matching the worked example.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Curve-fitting | Perfect curve, 80% win rate | Too many parameters for the trade count | Fewer parameters; economic rationale for each rule |
| Parameter spike | Result collapses at +/-10% | Optimizing on peak, not plateau | Pick plateau center; require neighbor profitability |
| Data snooping | Best-of-many looks great | Unrecorded trials; reusing holdout | Log all trials; deflate Sharpe; fresh holdout |
| Single-market fit | Works on one symbol only | Fit to that instrument's history | Test other markets and start dates |
| Regime dependence | Profitable only in trends or ranges | Edge tied to one volatility or trend regime | Regime filter; size down; accept lower Sharpe |
| Path luck | Drawdown deeper live than test | One ordering of trades examined | Monte Carlo; size for 95th percentile drawdown |

**What breaks first in practice:** the holdout. People peek, tweak and re-peek until the out-of-sample set is just more in-sample data, and nobody records how many variants were tried, so the multiple-testing penalty is never applied.

## 6. Interview Angles

### [Easy] What is overfitting in a trading strategy and how do you spot it?

It is fitting rules to the noise of one historical sample so the backtest looks great and live results do not. Spot it by too many parameters, an implausibly smooth curve or high win rate, performance that collapses with small parameter changes, and failure on other instruments, periods or out-of-sample data.

**Cross-questions to expect:** Does a simple strategy guarantee no overfit? How does this relate to bias-variance?

**Trap:** Saying a high win rate proves robustness. It often signals small wins with rare large losses, or fitting.

### [Medium] A researcher reports Sharpe 1.3 after tuning 200 variants on 4 years. Assess it.

Standard error of Sharpe over 4 years is $1/\sqrt4=0.5$. For 200 trials the expected maximum of pure noise is about 2.75 standard errors, giving $2.75\times0.5\approx1.4$. A reported 1.3 is at or below what pure luck is expected to produce, so there is no evidence of edge. Ask for the trial log, a fresh holdout, and economic logic.

**Cross-questions to expect:** How does non-normal return skew change this? What if the 200 variants are highly correlated?

**Trap:** Evaluating 1.3 in isolation as 2.6 standard errors.

### [Hard] How would you use Monte Carlo to set position size for a system whose backtest max drawdown was 12%?

Take the trade list in R multiples and reshuffle (or bootstrap) 5,000 times at a given risk per trade, recording max drawdown. The backtest's 12% is one draw. Suppose the 95th percentile is 21% and your tolerance is 15%. Drawdown scales roughly linearly with risk fraction for small risk, so scale risk by $15/21=0.71$, e.g. from 1.0% to 0.7% per trade. Also remember trades are not exchangeable if volatility regimes cluster losses, so block-bootstrap to preserve streaks.

**Cross-questions to expect:** Why block bootstrap? What is the difference between shuffling and resampling with replacement?

**Trap:** Sizing off the historical max drawdown as if it were a bound.

## 7. Takeaways & Connections

- Overfitting is excess capacity versus data; multiple testing is excess trials versus honesty.
- The same Sharpe means different things depending on how many variants produced it; keep a trial log.
- Choose parameter plateaus, not peaks; reject knife-edge optima.
- A real edge survives other instruments, other periods and slightly worse costs.
- Monte Carlo converts one backtest path into a drawdown distribution for sizing.
- Prefer a boring robust strategy to a beautiful fragile one.

**Connections:** [Backtesting Basics](01-backtesting-basics.md), [Walk-Forward and Forward Testing](03-walk-forward-and-forward-testing.md), [Drawdown and Portfolio Risk](../08-risk-management/03-drawdown-and-portfolio-risk.md), [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md), [ML overview](../../ml/README.md).
