---
module: "Trading / Overview"
topic: "Trading as a Probabilistic Business"
subtopic: "Edge, expectancy, sizing, discipline, law of large numbers, and the map of TA, FA, options, risk, psychology and systematic trading"
prerequisites: []
difficulty: "beginner"
tags: ["expectancy", "edge", "risk-of-ruin", "law-of-large-numbers", "handbook-map"]
status: "unread"
---

# Trading as a Probabilistic Business

```mermaid
flowchart LR
    A["Edge (positive expectancy)"] --> D["Long-run profit"]
    B["Sizing (risk per trade)"] --> D
    C["Discipline (repeatable execution)"] --> D
    D --> E["Survive variance"]
    E --> A
```

## 1. The Problem & Intuition

Most beginners treat trading as a prediction contest: find the correct call, be right, get paid. That framing fails for a structural reason. Even a genuinely profitable method loses on a large fraction of its trades, so any single outcome says almost nothing about whether the method works. A trader who judges herself trade by trade will abandon good systems after a normal losing streak and cling to bad ones after a lucky streak.

The professional framing is that trading is a business with a cost structure and a revenue distribution, much like a casino or an insurer. A casino does not need to win every hand. It needs a small positive expectation per hand, bets small enough that variance cannot bankrupt it, and the discipline to deal the same game ten thousand times. A trader needs the same three ingredients: an **edge** (a setup whose average outcome is positive after costs), **sizing** (a bet small enough to survive the inevitable losing runs), and **discipline** (executing the rules identically whether the last trade won or lost). Remove any one and the business fails: edge without sizing blows up, sizing without edge bleeds slowly, and both without discipline never get applied.

There is an old debate about how to find an edge. Fundamental analysts believe that studying strategy, management, products and financial statements identifies securities that will outperform, and that past prices are close to worthless. Technical analysts believe that price, volume, momentum and mathematical indicators contain the information that matters, and that fundamentals are already priced in. The evidence humbles both camps: roughly 75% of equity mutual funds underperform their benchmarks, which is a reminder that an edge is hard to find, easy to imagine, and must be measured rather than assumed. This handbook treats technical analysis, fundamental analysis and options as three toolkits for constructing and expressing an edge, and treats risk, psychology and systematic testing as the machinery that decides whether the edge ever reaches your account.

## 2. First-Principles Mechanics

**Expectancy** is the average result per trade, measured in units of the amount risked (R). If a fraction $p$ of trades win an average of $W$ R and the remaining $1-p$ lose an average of $L$ R, then

$$E = pW - (1-p)L.$$

A system is only worth trading if $E>0$ after commissions, spread and slippage. Win rate alone is meaningless: a 35% win rate with 3R winners and 1R losers has $E = 0.35\times3 - 0.65\times1 = +0.40$R, while a 75% win rate with 0.3R winners and 1R losers has $E = 0.75\times0.3-0.25\times1 = -0.025$R. The second feels better and loses money.

**Variance** explains why a positive $E$ is not a guarantee. With $n$ independent trades, the total expected result is $nE$ and the standard deviation is $\sigma\sqrt n$, where $\sigma$ is the standard deviation of one trade. Expected profit grows linearly in $n$ while noise grows only with $\sqrt n$, so the ratio $E\sqrt n/\sigma$ rises as you take more trades. That is the **law of large numbers** applied to a trading business: the edge only reveals itself over a sample, and short samples are dominated by luck. The practical corollary is that the unit of evaluation is the batch of at least a few dozen trades executed under one rule set, never the single trade.

**Sizing** converts the edge into survivable equity. If each trade risks a fraction $f$ of the account, a losing streak of $k$ trades leaves roughly $(1-f)^k$ of the capital. At $f=1\%$, ten consecutive losses cost about 9.6%; at $f=10\%$ they cost about 65%, and the recovery required (a gain of about 187%) is rarely achieved. Drawdown recovery is asymmetric: losing 50% requires a 100% gain to get back. So sizing, not the entry signal, decides whether you are still trading when the edge finally pays.

**Discipline** is the assumption hiding inside every formula above: that $p$, $W$ and $L$ are the same on trade 80 as on trade 1. Skipping a valid signal after two losses, widening a stop, or doubling size to recover changes the distribution you are sampling from, so the measured edge no longer describes what you are actually doing.

| Pillar | Question it answers | Failure when missing | Where covered |
|---|---|---|---|
| Edge | Is the average trade positive after costs? | Slow, certain bleed | TA, FA, options modules |
| Sizing | How much can I lose before I stop trading? | Ruin during a normal streak | Risk management |
| Discipline | Do I execute the rules every time? | Backtest and live results diverge | Psychology |
| Validation | Is the edge real or a data-mined artefact? | Overfit strategy fails live | Backtesting and systematic |

**The map of this handbook.** The modules follow the order in which a trade is built. Market basics explain the arena and the cost of entering it. Price action, candlesticks, chart patterns, indicators and advanced concepts are the technical toolkit for locating and timing trades, and the strategies module assembles them into rule sets. Fundamental analysis (statements, ratios, valuation, moat, macro) chooses what is worth owning, and a common workflow is fundamentals to pick the asset, technicals to time it, and options to shape the exposure or hedge it. Risk management and psychology sit across everything, because they govern sizing and execution, and backtesting and systematic trading provide the evidence that an edge exists before real money is committed.

## 3. Worked Numerical / Trace Example

Take a \$50,000 account that risks 1% (\$500, i.e. 1R) per trade, using a setup that wins 45% of the time with an average winner of 2R and an average loser of 1R.

1. Expectancy: $E = 0.45\times2 - 0.55\times1 = 0.90-0.55 = +0.35$R, which is \$175 per trade.
2. Single-trade spread: the outcomes are +2R (probability 0.45) and -1R (probability 0.55). $E[X^2]=0.45\times4+0.55\times1=2.35$, so $\sigma^2 = 2.35 - 0.35^2 = 2.2275$ and $\sigma\approx1.49$R.
3. After 20 trades: expected +7R, standard deviation $1.49\sqrt{20}\approx6.7$R. Zero is about $7/6.7\approx1.05$ standard deviations below the mean, so the chance of being down is roughly 15%. One in seven traders running this good system is underwater after a month.
4. After 100 trades: expected +35R (\$17,500), standard deviation $1.49\sqrt{100}\approx14.9$R. Zero is $35/14.9\approx2.35$ standard deviations below the mean, so the chance of a net loss falls to about 1%.
5. Longest-run intuition: with a 55% loss probability, a streak of 6 losses in a row has probability $0.55^6\approx2.8\%$ per starting point, so across 100 trades you should expect to see one. At 1% risk it costs about 5.9% of the account, which is painful but routine. At 10% risk the same streak costs about 47%.

The same edge produces a comfortable result or a blown account depending only on sizing and on whether the trader keeps taking the signals through the streak.

## 4. Minimal Code / Config / Execution Pattern

```python
import random
import statistics

def expectancy(p_win, avg_win_r, avg_loss_r):
    return p_win * avg_win_r - (1 - p_win) * avg_loss_r

def simulate(p_win=0.45, win_r=2.0, loss_r=1.0, risk_frac=0.01,
             n_trades=100, start=50_000.0, seed=None):
    rng = random.Random(seed)
    equity = start
    peak = start
    max_dd = 0.0
    for _ in range(n_trades):
        risk = equity * risk_frac
        equity += risk * win_r if rng.random() < p_win else -risk * loss_r
        peak = max(peak, equity)
        max_dd = max(max_dd, (peak - equity) / peak)
    return equity, max_dd

if __name__ == "__main__":
    print("E (R):", expectancy(0.45, 2.0, 1.0))
    finals = [simulate(seed=i)[0] for i in range(2000)]
    losers = sum(f < 50_000 for f in finals) / len(finals)
    print("median final:", statistics.median(finals))
    print("share of 100-trade runs below start:", losers)
```

Running this should show a median near \$68,000 to \$71,000 (compounding a +0.35R edge at 1% risk), and only a percent or two of runs ending below the starting balance, matching the hand calculation.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Judging by single trades | Abandoning a good system after 3 losses | Ignoring variance and sample size | Evaluate in batches of 30 to 100 trades against expectancy |
| Win-rate fixation | High hit rate but shrinking equity | Small winners, large losers | Track expectancy in R, cap loss size |
| Oversizing | One streak removes a third of capital | Risk per trade above 2% | Fixed fractional risk of 0.5 to 2% |
| Cost blindness | Backtest profit, live loss | Spread, slippage and commission omitted | Subtract realistic costs before computing $E$ |
| Rule drift | Live results diverge from the tested system | Overriding signals, moving stops | Written plan and a journal audit |
| Imagined edge | Strategy works on history only | Overfitting or lookahead | Out-of-sample and forward testing |

**What breaks first in practice:** discipline, not analysis. Traders rarely lack a setup that is roughly positive; they lack the temperament to take the fourth consecutive signal after three stop-outs, and they enlarge size right when variance is most likely to hurt. A modest edge executed identically is worth more than a brilliant edge executed erratically.

## 6. Interview Angles

### [Easy] A trader says "I win 70% of my trades, so I am profitable." Is that conclusion valid?

No. Win rate says nothing without payoff size. Expectancy is $pW-(1-p)L$. At 70% wins of 0.3R and 30% losses of 1R, $E=0.21-0.30=-0.09$R per trade, a losing system. I would ask for average win, average loss, costs and the number of trades before judging.

**Cross-questions to expect:** What win rate does a 1:2 reward-to-risk system need to break even (one third)? How do costs shift that? What is a good sample size?

**Trap:** Quoting win rate as a measure of skill, and forgetting that break-even win rate is set by the payoff ratio.

### [Medium] Your strategy has +0.2R expectancy and lost money over its first 25 trades. Do you stop trading it?

Not on that evidence alone. With $\sigma$ near 1.5R, 25 trades have a standard deviation of about 7.5R against an expected gain of 5R, so a loss is roughly a 25% outcome for a system that works. I would check that execution matched the rules, that costs match the backtest, and that market conditions have not changed structurally, then continue at unchanged size while predefining a drawdown or sample threshold at which I review.

**Cross-questions to expect:** What drawdown limit would you set in advance? How would you tell regime change from bad luck? Would you cut size during the review?

**Trap:** Either dropping the system after a normal streak or ignoring a genuine breakdown. Both come from having no pre-committed review criterion.

### [Hard] Compute the probability of a net loss after 50 trades for a 45% win rate, 2R / 1R system, and say what risk per trade keeps a 10-loss streak under 10% drawdown.

Per trade $E=0.35$R and $\sigma\approx1.49$R. Over 50 trades the mean is 17.5R and the standard deviation is $1.49\sqrt{50}\approx10.5$R, so $z\approx-1.66$ and the loss probability is about 5%. For a 10-loss streak at risk fraction $f$, drawdown is $1-(1-f)^{10}$. Setting that to 10% gives $f\approx1.05\%$, so I would risk about 1% or slightly less.

**Cross-questions to expect:** How likely is a 10-loss streak at a 55% loss rate over 100 trades? Does fat-tailed return distribution break the normal approximation? How does correlation across positions change it?

**Trap:** Treating the normal approximation as exact for small samples, and forgetting that compounding makes drawdown geometric rather than linear.

## 7. Takeaways & Connections

- Trading profit is edge times sizing times discipline; any zero term gives zero or ruin.
- Expectancy in R-multiples, net of costs, is the only honest scoreboard, and win rate is not.
- Edge pays out through the law of large numbers: evaluate batches, not trades.
- Sizing, set before entry, determines whether you survive variance long enough to collect.
- Technical analysis times entries, fundamental analysis selects assets, and options reshape exposure, as three tools in one risk-controlled process.

**Connections:** [Market Basics](../01-market-basics/README.md), [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md), [Risk-Reward, Expectancy and Kelly](../08-risk-management/02-risk-reward-expectancy-and-kelly.md), [Leverage, Margin and Risk of Ruin](../08-risk-management/04-leverage-margin-and-risk-of-ruin.md), [Trading Plan and Cognitive Biases](../09-psychology-and-discipline/02-trading-plan-and-cognitive-biases.md), [Backtesting Basics](../10-backtesting-and-systematic-trading/01-backtesting-basics.md), [Calls and Puts](../12-options/01-calls-and-puts.md), [Income Statement](../11-fundamental-analysis/01-income-statement.md), [ML handbook](../../ml/README.md).
