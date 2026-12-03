---
module: "Trading / Risk Management"
topic: "Drawdown and Portfolio Risk"
subtopic: "Max drawdown, recovery asymmetry, losing-streak statistics, drawdown rules, correlation and portfolio heat, concentration, compounding"
prerequisites: ["02-risk-reward-expectancy-and-kelly.md"]
difficulty: "intermediate"
tags: ["drawdown", "portfolio-risk", "correlation", "portfolio-heat", "recovery", "compounding"]
status: "unread"
---

# Drawdown and Portfolio Risk

```mermaid
flowchart TD
    A["Equity peak"] --> B["Losing streak"]
    B --> C{"Drawdown level"}
    C -->|"Under 5%"| D["Normal risk"]
    C -->|"5-10%"| E["Review: halve risk until new high"]
    C -->|"Over 15%"| F["Pause: audit plan and process"]
    E --> G["New equity high: restore risk"]
```

## 1. The Problem & Intuition

Losing money is not what ends most trading careers. Losing money in a way that the trader's mind or the account cannot absorb is. A strategy with positive expectancy still produces long runs of losses, and the account balance travels from peak to trough before it makes a new high. That peak-to-trough fall is a **drawdown**, and the largest one in a period is the **maximum drawdown (MDD)**. Drawdown matters for two separate reasons: it is arithmetically hard to climb out of, and it is emotionally corrosive. A trader down 15% starts to revenge trade, skip valid signals or abandon the system just before it recovers.

The first reason is the cruel asymmetry of percentage returns. Losses are measured against the current, smaller balance, so getting back requires a larger percentage than was lost. Lose 20% (a \$10,000 account falls to \$8,000) and you need +25% (\$8,000 x 1.25 = \$10,000) just to break even. This is why professionals obsess over avoiding large drawdowns rather than chasing the last few points of return.

The second problem is that the risk you think you have is not the risk you hold. Five positions at 1% each look like 5% exposure, but if they are five long tech stocks, one bad morning stops them all out together. Portfolio risk is about how positions behave jointly, not how each looks alone.

## 2. First-Principles Mechanics

**Recovery asymmetry.** A drawdown of d (as a fraction) requires a gain of d / (1 - d) to return to the prior peak, because (1 - d)(1 + g) = 1.

| Drawdown | Gain needed to recover |
|---|---|
| -5% | +5.3% |
| -10% | +11.1% |
| -20% | +25.0% |
| -30% | +42.9% |
| -40% | +66.7% |
| -50% | +100.0% |
| -75% | +300% |
| -90% | +900% |

The curve is gentle to about 20% and explodes past 40%, which is why 1% to 2% risk per trade and daily loss limits exist: they keep you on the flat part of the curve.

**Losing streaks are normal.** Even at a 50% win rate, runs of losses are expected. In a simulated 200 trades, the chance of seeing at least five consecutive losses is about 97%, at least seven about 54%, at least ten about 9%. At 1% risk per trade, 5, 7 and 10 consecutive full losses cost 4.9%, 6.8% and 9.6% (compounded: 0.99^n). At 2% risk the ten-loss streak costs 18.3%, at 5% it costs 40%. There is no closed-form MDD from win rate and risk alone, so estimate it by Monte Carlo resampling of your R-multiples or by historical backtest, and size so that the realistic worst case sits inside your tolerance. A rough guide is 10% to 20% annual drawdown for a 1% risk, 50% win rate system.

**Drawdown rules.** Three common mechanisms respond to a drawdown before it becomes terminal. *Risk reduction:* halve risk per trade after a 10% drawdown until equity makes a new high, which shortens the time spent deep underwater. *Pause rules:* stop trading after three to five consecutive losses or after a daily loss limit, then resume only after reviewing whether the setups were valid. *Never double up:* raising size to win back a loss increases ruin probability precisely when your judgment is worst (see [Revenge Trading and Overtrading](../09-psychology-and-discipline/03-revenge-trading-and-overtrading.md)).

**Correlation and portfolio heat.** Portfolio heat is total open risk: the sum of dollar risk to stops across positions. It is the ceiling on a "everything stops out" day. For two positions with risks r1 and r2 and return correlation rho, the standard deviation of the combined P&L is sqrt(r1^2 + r2^2 + 2 rho r1 r2). With r1 = r2 = 1%: rho = 0 gives 1.41%, rho = 0.5 gives 1.73%, rho = 1 gives 2.0%. Diversification only helps when correlation is genuinely low, and correlation tends to rise toward 1 in market stress, which is exactly when you need it. Long SPY plus long QQQ is close to one position counted twice. Practical limits are an overall heat cap (commonly 4% to 6%), a per-sector or per-theme cap, and a rule to treat correlated names as one combined exposure.

**Leverage.** Leverage multiplies both returns and drawdowns without changing edge; moderate leverage (about 1x to 2x notional for beginners) leaves room for a losing streak. The detailed mechanics are in [Leverage, Margin and Risk of Ruin](04-leverage-margin-and-risk-of-ruin.md).

**Compounding choices.** Fixed-fractional risk (same percentage of current equity) compounds growth but makes dollar drawdowns larger as equity grows. Fixed-dollar risk (always \$500) keeps dollar drawdowns stable and grows linearly, which may be easier psychologically. If you withdraw profits, size from current equity, never from the peak.

**Options-book concentration.** For options portfolios, aggregate Greeks add a layer: net delta, net theta and net vega across positions. As rules of thumb, keep total delta inside a limit you can hedge (say plus or minus 100 to 200 deltas for a \$50,000 account), keep negative vega no larger than two to three days of theta, spread positions across at least three or four uncorrelated sectors with no more than about 25% of positions in one, stagger expirations across three or four months, and cap any single name at roughly 10% to 15% of risk capital because single stocks can gap 20% to 50% on earnings or fraud.

| Control | Typical setting | What it protects against |
|---|---|---|
| Risk per trade | 0.5% to 2% | Single-trade ruin |
| Daily loss limit | 2% to 3% | Intraday emotional cascade |
| Portfolio heat cap | 4% to 6% | Simultaneous stop-outs |
| Drawdown de-risk | Halve at -10% | Extended drawdown, second leg down |
| Sector / theme cap | About 25% of positions | Hidden correlation |
| Leverage | 1x to 2x notional (beginner) | Forced liquidation |

## 3. Worked Numerical / Trace Example

**Streak arithmetic.** Account \$50,000, risk 1% of current equity. Ten straight losses: 50,000 x 0.99^10 = 50,000 x 0.9044 = \$45,219, a 9.56% drawdown. Recovery needed: 0.0956 / 0.9044 = 10.6% gain. The same streak at 5% risk: 50,000 x 0.95^10 = \$29,937, a 40.1% drawdown requiring a 67% gain, a very different problem.

**Recovery table in dollars.** A \$100,000 account falls 20% to \$80,000. A 20% rebound gives only \$96,000. You need +25% to reach \$100,000. At a historic 0.5R expectancy and 1% risk (0.5% per trade on average), +25% takes about 50 trades.

**De-risking.** Same account at \$100,000 hits \$90,000 (-10%). Rule: halve risk to 0.5%. A further five losses cost 0.995^5 = 97.5%, so \$87,772 instead of \$85,589 at full risk, a saving of about \$2,200. Recovery to the \$100,000 peak then needs 13.9% rather than 16.8%. The cost is slower recovery when the strategy does turn, which is the tradeoff you accept for a shallower hole.

**Heat.** Positions: long AAPL (1%), long MSFT (1%), long NVDA (1%), short crude oil futures (1%). Raw heat is 4%. The three tech longs are highly correlated (assume rho = 0.8), so treat them as one 3% theme; oil is mostly independent. Effective concentration: one 3% bet plus one 1% bet. If your sector cap is 2% per theme, you must cut the tech trio to about 0.67% each.

## 4. Minimal Code / Config / Execution Pattern

```python
import numpy as np
import pandas as pd


def drawdown_stats(equity):
    equity = pd.Series(equity, dtype=float)
    peak = equity.cummax()
    dd = equity / peak - 1.0
    return dd, dd.min()


def recovery_needed(dd):
    return dd / (1.0 - dd)


def simulate_max_drawdown(r_multiples, risk_pct, n_trades, n_sims=2000, seed=0):
    rng = np.random.default_rng(seed)
    r = np.asarray(r_multiples, dtype=float)
    worst = []
    for _ in range(n_sims):
        draws = rng.choice(r, size=n_trades, replace=True)
        equity = np.cumprod(1.0 + risk_pct * draws)
        peak = np.maximum.accumulate(equity)
        worst.append((equity / peak - 1.0).min())
    return np.percentile(worst, [50, 95, 99])


def combined_risk(r1, r2, rho):
    return float(np.sqrt(r1 ** 2 + r2 ** 2 + 2 * rho * r1 * r2))


trades = [2.0] * 5 + [-1.0] * 5            # 50% win rate, 1:2 R:R sample
print(recovery_needed(0.20))               # 0.25
print(simulate_max_drawdown(trades, 0.01, 250))
print(combined_risk(0.01, 0.01, 0.8))
```

Bootstrapping from your real journal R-multiples gives a defensible median, 95th and 99th percentile drawdown; size so the 95th percentile is within what you can actually sit through.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Doubling up to recover | Larger and larger losses after a drawdown | Treating the peak as a target rather than a consequence | Fixed or reduced risk until a new equity high |
| Illusory diversification | All positions stop out the same day | High correlation among "different" tickers | Cap heat per theme; use correlation matrices |
| Drawdown tolerance guessed | Abandoning the system at -12% when plan assumed -20% | Tolerance never tested against simulated MDD | Bootstrap MDD; size to the 95th percentile |
| No pause rule | One bad week erases months of gains | Trading through emotional states | Hard daily and streak limits |
| Compounding overconfidence | Dollar losses feel enormous after a strong run | Same percent risk on a much larger account | Fixed-dollar tier or percent step-downs |
| Correlation spike in stress | Hedged book loses on both sides | Correlations rise toward 1 in crashes | Stress-test with rho = 1 |

**What breaks first in practice:** the trader, not the math. The strategy is statistically fine at -15%, but the person abandons it at -12% or increases size to recover. Rules written in advance (halve risk at -10%, stop after a 3% day) are valuable precisely because they remove judgment at the moment judgment is weakest.

## 6. Interview Angles

### [Easy] After a 20% drawdown, what return do you need to get back to even?

+25%, because 0.80 x 1.25 = 1.00. The general formula is d / (1 - d). That convexity is why avoiding large drawdowns matters more than squeezing extra upside.

**Cross-questions to expect:** What about a 50% drawdown? How long would it take at your expectancy?

**Trap:** Answering +20%.

### [Medium] Your book has four positions risking 1% each. What is the risk and how do you reduce it without closing positions?

Heat is 4% if all stop out. If three are correlated tech longs, the practical exposure is closer to a 3% theme plus 1%. Without closing, I can tighten stops where structure supports it, hedge the theme (index put or short against it), or reduce size on the least conviction names. I also check that the daily loss limit (2% to 3%) is not smaller than the heat, otherwise a gap-down stop-out could exceed my limit before I can act.

**Cross-questions to expect:** How do you measure correlation and over what window? What happens in a crash? Is a hedge free of basis risk?

**Trap:** Summing risks without considering correlation, or assuming hedged means riskless.

### [Hard] You run 1% risk, 50% win rate, 1:2 R:R. Estimate your expected worst drawdown over 250 trades and how you would validate it.

There is no exact formula, so I bootstrap trade R-multiples to simulate many 250-trade paths and read the median and 95th percentile of the maximum drawdown. Analytically, a ten-loss streak costs about 9.6% and such a streak has roughly a 9% chance of occurring within 200 trades, so the 95th percentile drawdown is typically in the 10% to 15% range. I would then compare that to my tolerance and, if needed, cut risk to 0.5%. I would also stress it with serial correlation in outcomes, since regimes cluster losses.

**Cross-questions to expect:** Why is bootstrap with independent draws optimistic? How do fees alter it? What block length would you use?

**Trap:** Quoting average drawdown instead of a tail percentile, or ignoring clustering of losses.

## 7. Takeaways & Connections

- Required recovery is d / (1 - d): +11.1% at -10%, +25% at -20%, +100% at -50%.
- Streaks of 5 to 10 losses are routine for a profitable strategy; size so the realistic worst streak is survivable.
- Estimate MDD by simulation, not by formula, and size to the tail.
- De-risk by rule at a preset drawdown; never double up.
- Portfolio heat and correlation matter more than per-position risk; correlations rise in stress.
- Size from current equity; choose fixed-fractional or fixed-dollar deliberately.

**Connections:** [Position Sizing](01-position-sizing-and-risk-per-trade.md) | [Risk, Reward, Expectancy and Kelly](02-risk-reward-expectancy-and-kelly.md) | [Leverage, Margin and Risk of Ruin](04-leverage-margin-and-risk-of-ruin.md) | [Emotional Discipline](../09-psychology-and-discipline/01-emotional-discipline-fear-and-greed.md) | [Revenge Trading and Overtrading](../09-psychology-and-discipline/03-revenge-trading-and-overtrading.md) | [Hedging Strategies](../12-options/10-hedging-strategies.md) | [Overfitting and Robustness](../10-backtesting-and-systematic-trading/02-overfitting-and-robustness.md)
