---
module: "Trading / Backtesting and Systematic Trading"
topic: "Backtesting Basics"
subtopic: "Bar-by-bar simulation, lookahead and survivorship bias, costs and slippage, Sharpe, CAGR and max drawdown"
prerequisites: ["../08-risk-management/03-drawdown-and-portfolio-risk.md"]
difficulty: "intermediate"
tags: ["backtesting", "lookahead-bias", "survivorship-bias", "slippage", "sharpe-ratio", "cagr", "max-drawdown"]
status: "unread"
---

# Backtesting Basics

```mermaid
flowchart LR
    A["Precise rules"] --> B["Clean point-in-time data"]
    B --> C["Signal at bar t close"]
    C --> D["Fill at bar t+1 open plus costs"]
    D --> E["Trade log"]
    E --> F["Metrics: expectancy, CAGR, Sharpe, max DD"]
    F -->|"Fails: drop idea"| A
    F -->|"Passes"| G["Robustness and walk-forward"]
```

## 1. The Problem & Intuition

Every trading idea sounds convincing in a chart review. "Buy when price closes above the 20-bar average and RSI turns up from 30" feels like it must work because you can point to five clean examples. The problem is that you picked those five after seeing what happened. A backtest replaces the hand-picked examples with a mechanical question: if these exact rules had been run on every bar of history, with the costs and uncertainty of real execution, what would the trade list look like?

A backtest runs your rules over historical price and volume data and records hypothetical trades: entry, exit, size, profit and loss. The trade list yields the statistics that matter: win rate, average R, expectancy, profit factor, drawdown and trade count. Its honest purpose is filtering, not prediction. A strategy with negative expectancy after costs is dead and you save the capital you would have lost finding out live. A strategy with positive expectancy has only earned the right to the next, harder tests (see [Overfitting and Robustness](02-overfitting-and-robustness.md) and [Walk-Forward and Forward Testing](03-walk-forward-and-forward-testing.md)).

The danger is that a backtest is a simulator you wrote, and simulators are easy to make flattering. Three errors account for most fantasy results: using information the trader could not have had (lookahead), testing only on assets that survived (survivorship), and assuming frictionless fills (costs). A good backtester is built to be pessimistic about all three.

## 2. First-Principles Mechanics

**The simulation loop.** Define rules unambiguously: entry trigger, stop, target or trailing exit, position size, and which price is used to fill. Load adequate history, roughly 5 to 10 years for daily strategies and 1 to 2 years for intraday ones, adjusted for splits and dividends where returns are computed (see [Market Data and Broker APIs](05-market-data-and-broker-apis.md)). Then walk forward one bar at a time. At bar $t$ the strategy may see only bars up to and including $t$. A signal computed from bar $t$'s close can at best be filled at bar $t+1$'s open. Filling at the close that generated the signal is the single most common lookahead bug.

**Lookahead bias.** Any use of information not available at decision time. Variants include trading on today's close to decide today's entry, using a daily high or low to place an intrabar entry before you knew the high had occurred, computing an indicator on a whole series with centered windows or normalizing by the full-sample mean, and using restated fundamentals instead of as-reported ones. In pandas the defense is mechanical: compute the signal from the series, then `.shift(1)` before multiplying by returns.

**Survivorship bias.** A universe built from today's index members excludes every company that was delisted, merged or went bankrupt on the way. Those are exactly the losers a stock-selection strategy would have held. Backtesting "buy cheap S&P 500 stocks" on today's constituents overstates returns because every member already proved it survived and grew into the index. The fix is point-in-time constituent lists and databases that include delisted names (for US equities, CRSP-style data).

**Costs and slippage.** Each round trip pays commission, half the bid-ask spread on each side when crossing, and slippage beyond the quoted spread when market orders hit thin depth in fast markets. A conservative baseline is 1 to 2 ticks per side for liquid futures and at least half the average spread per side for equities, with market impact added for large size. Costs scale with trade count, so high-turnover strategies are the most fragile.

**Metrics.** With per-period returns $r_t$:

$$\text{CAGR} = \left(\frac{E_{\text{end}}}{E_{\text{start}}}\right)^{1/Y} - 1 \qquad \text{Sharpe} = \frac{\bar r - r_f}{\sigma_r}\sqrt{k}$$

where $Y$ is years, and $k$ is periods per year (252 for daily). Max drawdown is the largest peak-to-trough decline of the equity curve, $\text{MDD} = \max_t \left(1 - E_t / \max_{s\le t} E_s\right)$. Expectancy is $p\,\bar W - (1-p)\,\bar L$ per trade, and profit factor is gross profit divided by gross loss. Always report trade count and years covered, since a 70% win rate over 12 trades means nothing.

| Metric | Answers | Blind spot |
|---|---|---|
| Expectancy (R per trade) | Does each trade have an edge? | Ignores trade frequency and clustering |
| CAGR | How fast did capital compound? | Says nothing about the pain endured |
| Sharpe | Return per unit of volatility | Penalizes upside vol; hides fat tails and smoothed returns |
| Max drawdown | Worst historical peak-to-trough loss | One path; future worst is usually deeper |
| Profit factor | Gross win per unit of gross loss | Sensitive to a single outlier winner |

## 3. Worked Numerical / Trace Example

**Costs eating an edge.** A daily mean-reversion strategy trades 250 round trips per year. Gross average return per trade is 0.20% of notional. Costs per side are 0.02% commission plus 0.04% slippage, so a round trip costs $2\times(0.02+0.04)=0.12\%$. Net per trade is $0.20-0.12=0.08\%$. Annual gross is about $250\times0.20=50\%$ (simple sum), net is about $250\times0.08=20\%$. Costs destroyed 60% of the edge, and if slippage were 0.07% per side, the round trip would cost 0.18% and the net per trade would be only 0.02%.

**CAGR.** Equity grows from \$100,000 to \$130,000 over 3 years. $1.30^{1/3}$: $\ln 1.30 = 0.2624$, divided by 3 is 0.08745, and $e^{0.08745}=1.0914$. CAGR is 9.14%.

**Max drawdown.** Equity checkpoints: \$100k, \$120k, \$96k, \$110k, \$130k. The running peak reaches \$120k, then equity falls to \$96k. MDD is $1-96/120 = 20\%$. Recovery to a new high needed $120/96-1=25\%$ gain, which is why drawdowns hurt asymmetrically.

**Sharpe.** Daily mean return 0.05%, daily standard deviation 1.00%, risk-free approximated as zero. Daily Sharpe is 0.05; annualized is $0.05\times\sqrt{252}=0.05\times15.87=0.79$. A strategy with this Sharpe has a hard time distinguishing itself from luck over a few years (see [Overfitting and Robustness](02-overfitting-and-robustness.md)).

**Lookahead trace.** A close-above-SMA signal on Tuesday's bar, filled at Tuesday's close, assumes you saw the close and traded at it simultaneously. Correct: the signal prints Tuesday after the close, the order fills at Wednesday's open, which may gap 0.6% away. That gap alone can flip a marginal strategy.

## 4. Minimal Code / Config / Execution Pattern

```python
import numpy as np
import pandas as pd

def backtest_sma(close: pd.Series, fast: int = 20, slow: int = 50,
                 cost_per_side: float = 0.0006) -> pd.DataFrame:
    """Long-only SMA crossover. Signal uses bar t, position applied from t+1."""
    ret = close.pct_change().fillna(0.0)
    signal = (close.rolling(fast).mean() > close.rolling(slow).mean()).astype(float)
    position = signal.shift(1).fillna(0.0)          # no lookahead
    trades = position.diff().abs().fillna(0.0)       # 1 on each entry or exit
    strat = position * ret - trades * cost_per_side
    return pd.DataFrame({"ret": strat, "equity": (1 + strat).cumprod()})

def summarize(df: pd.DataFrame, periods_per_year: int = 252) -> dict:
    eq, r = df["equity"], df["ret"]
    years = len(r) / periods_per_year
    cagr = eq.iloc[-1] ** (1 / years) - 1
    sharpe = r.mean() / r.std(ddof=1) * np.sqrt(periods_per_year) if r.std() > 0 else 0.0
    mdd = (1 - eq / eq.cummax()).max()
    return {"cagr": cagr, "sharpe": sharpe, "max_dd": mdd}

if __name__ == "__main__":
    rng = np.random.default_rng(0)
    px = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, 1500))))
    print(summarize(backtest_sma(px)))
```

This is a vectorized simulator that is correct for single-asset, fixed-size, next-bar logic. It charges costs on position changes and shifts the signal one bar.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Lookahead bias | Smooth equity curve, 80%+ win rate, collapses live | Signal and fill share the same bar; full-sample normalization | `.shift(1)`, next-bar-open fills, expanding-window statistics |
| Survivorship bias | Stock-picking returns too good | Universe is today's index members | Point-in-time constituents including delisted names |
| Cost underestimation | Profitable gross, flat or negative live | Zero commission, no spread, no impact | Per-side cost model scaled to liquidity; stress at 2x costs |
| Overfitting | Tiny parameter change wrecks results | Optimized until curve looked perfect | Few parameters, out-of-sample, multiple instruments |
| Too few trades | Metrics swing wildly with one trade | Short history or rare signals | Longer history, more instruments, report trade count |
| Optimistic fills | Limit orders always fill at touch | Ignoring queue position and partial fills | Require price to trade through the limit by a tick |

**What breaks first in practice:** costs and fills. Teams rarely get lookahead past code review, but nearly everyone models slippage as a constant when real slippage grows with volatility and size. The backtest's best days (fast trending moves) are exactly the days when fills are worst.

## 6. Interview Angles

### [Easy] What is lookahead bias and how do you prevent it?

It is using information in a decision that was not available at that time, for example generating a signal from today's close and filling at today's close. Prevent it by lagging signals one bar (`.shift(1)`), filling at the next open, avoiding full-sample normalization, and using point-in-time data for fundamentals and index membership.

**Cross-questions to expect:** How would you detect lookahead in someone else's code? (Shuffle future data; the signal at $t$ should not change.) Does intrabar stop modeling introduce it?

**Trap:** Saying "I use close prices so there is no lookahead." The close is known only at the close; acting on it at the close is the bug.

### [Medium] A strategy shows \$50 per trade gross on 1,000 trades with 1 tick (\$12.50) slippage and \$4 commission per side on a futures contract. Is it tradable?

Round-trip cost is $2\times(12.50+4)=\$33$. Net is $50-33=\$17$ per trade, or \$17,000 over 1,000 trades. It survives, but only 34% of the gross edge remains. At 2 ticks of slippage per side the cost is $2\times(25+4)=\$58$, exceeding the \$50 gross, and the strategy loses \$8 per trade. The edge is therefore highly sensitive to slippage, which argues for passive entries or lower turnover.

**Cross-questions to expect:** How do you estimate real slippage? What about the opportunity cost of unfilled limits?

**Trap:** Quoting the net \$17 without testing the cost assumption.

### [Hard] Equity goes \$100k to \$150k to \$105k to \$180k over 4 years. Compute CAGR and max drawdown, and say what Sharpe adds.

CAGR is $1.8^{1/4}-1$. $\ln1.8=0.5878$, divided by 4 is 0.14695, exponentiated is 1.1583, so 15.8%. Max drawdown is peak \$150k to trough \$105k, $1-105/150=30\%$. Sharpe requires the return series: two strategies with the same CAGR and drawdown can have different volatilities, and Sharpe also hides that equity-curve smoothing from illiquid marks inflates it.

**Cross-questions to expect:** Why is Calmar (CAGR over MDD, here 0.53) useful? How does the observed max drawdown relate to the expected one on a longer sample?

**Trap:** Treating historical max drawdown as the worst case. It is one realization; plan for roughly 1.5 to 2x.

## 7. Takeaways & Connections

- A backtest is a filter for killing bad ideas, not a forecast of returns.
- Signal at bar $t$, fill at $t+1$; lag everything and test that shifting future data changes nothing.
- Universe selection and data adjustment are as important as the rules.
- Costs scale with turnover; stress test at double your assumption.
- Report trade count, years, CAGR, Sharpe, max drawdown and expectancy together, never one alone.
- A passing backtest earns robustness testing, not capital.

**Connections:** [Overfitting and Robustness](02-overfitting-and-robustness.md), [Walk-Forward and Forward Testing](03-walk-forward-and-forward-testing.md), [Backtesting Tools and Frameworks](04-backtesting-tools-and-frameworks.md), [Drawdown and Portfolio Risk](../08-risk-management/03-drawdown-and-portfolio-risk.md), [Risk, Reward, Expectancy and Kelly](../08-risk-management/02-risk-reward-expectancy-and-kelly.md).
