---
module: "Trading / Trading Strategies"
topic: "Scalping Strategies"
subtopic: "Level and momentum scalps, tick-based targets, cost-adjusted break-even win rate, slippage and daily loss caps"
prerequisites: ["../01-market-basics/05-bid-ask-spread-and-liquidity.md", "../01-market-basics/06-market-microstructure.md"]
difficulty: "advanced"
tags: ["scalping", "spread", "slippage", "vwap", "break-even-win-rate", "microstructure"]
status: "unread"
---

# Scalping Strategies

```mermaid
flowchart TD
    A["15m bias"] --> B["Liquid instrument, active session"]
    B --> C["Level (VWAP, prior high or low)"]
    C --> D{"Trigger"}
    D -->|"Level reaction"| E["Confirm with one or two candles"]
    D -->|"Momentum break"| E
    D -->|"Order flow"| E
    E --> F["Tight stop, 3 to 10 ticks"]
    F --> G["Small target, fixed"]
    G --> H{"Worked in 1 to 5 min?"}
    H -->|"No"| I["Exit"]
    H -->|"Yes"| J["Take profit"]
```

## 1. The Problem & Intuition

Every other style in this module earns by capturing large moves and tolerating noise. The scalper does the opposite: take a small, fast slice of price, again and again, with minimal exposure time and tiny risk per trade. The appeal is clear. Positions are open for seconds to minutes, there is no overnight risk, and the number of trades produces rapid feedback.

The cost is that the scalper's margin for error is thin. If the target is 4 ticks and the round trip costs 2 ticks in spread, commission and slippage, half the gross move is consumed before the first profit. Costs that are a rounding error to a position trader decide the entire outcome. A scalping edge exists only where trading costs are small compared to the average move, which restricts it to highly liquid instruments in the most active sessions, and to traders with fast execution and discipline.

For that reason a scalping lesson is mostly a lesson in cost arithmetic. The question to ask before any signal is: given my costs, what win rate do I need, and is it realistic?

## 2. First-Principles Mechanics

**Timeframe and bias.** Scalps use 1-minute, 5-minute, or tick charts, with a higher frame such as the 15-minute chart for bias, so you scalp long only when the 15-minute is bullish. Trade liquid instruments with a tight spread and deep volume so that your entry and exit do not move the price, and trade in high-volume sessions such as the London or New York open, when spreads are tight and moves are clean.

**Entries.** Three styles exist. A level-based scalp trades the first confirming candle at support or resistance, VWAP, a prior high or low, or a round number. A momentum scalp enters on a break of a short-term high (a 1-minute high with volume) or on the first pullback. An order-flow scalp, if the tape or delta is available, goes with aggressive buying or selling at a level. One or two confirming candles are enough; speed matters more than stacked confirmations. VWAP serves as a bias line intraday: above it is bullish, below is bearish, and pullbacks to VWAP in the direction of the trend are entries. Do not fight VWAP in the first hour without a clear reversal setup, and in equities the first 15 to 30 minutes after the open are noisy, so wait or use a wider stop.

**Exits.** Targets are small: 3 to 10 ticks, 0.05 to 0.1 percent in equities, or 1:0.5 to 1:1 R:R. Stops are tight, 3 to 10 ticks or just beyond the level or the entry candle's low (high for shorts); one or two candles against you is an exit. Add a time stop: if the trade has not worked in 1 to 5 minutes, leave, because hope has no edge at this horizon. Trailing is rare; classic scalping uses a fixed target and stop.

**Break-even win rate with costs.** Let target distance be T, stop distance S, and round-trip cost c, all in ticks. A win nets T - c and a loss nets S + c in absolute terms. Setting expectancy to zero, p (T - c) = (1 - p)(S + c), gives p* = (S + c) / (T + S). Costs raise the required win rate by c / (T + S).

| Target T | Stop S | Cost c | Break-even win rate |
|---|---|---|---|
| 4 ticks | 4 ticks | 0 | 50.0 percent |
| 4 ticks | 4 ticks | 0.5 | 56.3 percent |
| 4 ticks | 4 ticks | 2 | 75.0 percent |
| 8 ticks | 4 ticks | 2 | 50.0 percent |
| 3 ticks | 6 ticks | 1 | 77.8 percent |

**Daily risk.** Even small per-trade risk compounds across many trades, so cap daily activity: a maximum of 5 to 10 scalps, or a maximum daily loss, after which you stop. Pause 15 to 30 minutes after a loss to avoid revenge trading.

## 3. Worked Numerical / Trace Example

Instrument: an index future with tick value \$12.50, assumed round-trip cost of 1 tick (\$12.50 including commission and one-sided spread). Account \$50,000, risk 0.25 percent per scalp = \$125.

1. Level: price tests VWAP from above at 5,000.00 and the 1-minute candle closes bullish. Entry long at 5,000.50.
2. Stop: 5,000.50 minus 4 ticks (a tick of 0.25 means 1.00 point) = 4,999.50. Risk = 4 ticks = \$50 per contract plus \$12.50 cost = \$62.50.
3. Size: \$125 / \$62.50 = 2 contracts.
4. Target: +5 ticks at 5,001.75. A win nets 5 - 1 = 4 ticks = \$50 per contract, \$100 on 2. A loss costs 4 + 1 = 5 ticks = \$62.50 per contract, \$125 on 2.
5. Break-even win rate: p* = (S + c) / (T + S) = (4 + 1) / (5 + 4) = 5/9 = 55.6 percent.

Now compute the daily outcome with 10 trades at a 60 percent win rate: 6 wins x \$100 = \$600 and 4 losses x \$125 = \$500, net +\$100, which is +0.2 percent of the account for the day. Expectancy per trade = 0.6 x 100 - 0.4 x 125 = 60 - 50 = +\$10, only 0.08 of the risk. If slippage adds one more tick per trade (cost 2 ticks): win = 3 ticks = \$37.50 per contract, \$75 on 2; loss = 6 ticks = \$75 per contract, \$150 on 2. Expectancy = 0.6 x 75 - 0.4 x 150 = 45 - 60 = -\$15 per trade. One extra tick of slippage moved a small positive edge to negative. This is the central fact of scalping.

## 4. Minimal Code / Config / Execution Pattern

A one-minute momentum scalp: go long on a close above the prior 5-bar high when price is above session VWAP, hold three bars, and subtract spread and slippage in basis points per side. Signals use `shift(1)` so a level never includes the bar being tested, and positions begin the bar after the signal.

```python
import numpy as np
import pandas as pd

def scalp_backtest(df: pd.DataFrame, lookback=5, hold=3, cost_bps=1.5):
    day = df.index.normalize()
    pv = (df["close"] * df["volume"]).groupby(day).cumsum()
    vv = df["volume"].groupby(day).cumsum()
    vwap = pv / vv
    prior_high = df["high"].rolling(lookback).max().shift(1)
    signal = (df["close"] > prior_high) & (df["close"] > vwap)
    in_trade = signal.astype(float).rolling(hold).max()   # time stop after N bars
    pos = in_trade.shift(1).fillna(0.0)                   # enter next bar
    ret = df["close"].pct_change().fillna(0.0)
    cost = pos.diff().abs().fillna(0.0) * cost_bps / 1e4  # spread + slippage per side
    return pos * ret - cost

rng = np.random.default_rng(1)
idx = pd.date_range("2024-01-02 09:30", periods=3 * 390, freq="min")
c = pd.Series(5000 * np.exp(np.cumsum(rng.normal(0, 0.0004, len(idx)))), index=idx)
df = pd.DataFrame({"close": c, "high": c * 1.0002,
                   "volume": rng.integers(100, 1000, len(idx)).astype(float)}, index=idx)
gross = scalp_backtest(df, cost_bps=0.0)
net = scalp_backtest(df, cost_bps=1.5)
print("gross:", round((1 + gross).prod() - 1, 4), "net:", round((1 + net).prod() - 1, 4))
```

Note that the synthetic series has no edge, so net is below gross by the cost drag alone. On real data, use tick or 1-minute data, model spread and commission on every trade, assume 1 to 2 ticks of slippage on market orders, test across many days and instruments, and report win rate, average R, profit factor and trades per day. Make sure the strategy is tradeable: not so many signals that execution fails.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Cost drag | Profitable gross, flat or negative net | Round-trip cost near target size | Limit orders, low-cost venues, larger targets |
| Slippage on market orders | Fills worse than backtest | Fast markets, thin book | Model 1 to 2 ticks; use limits where possible |
| Overtrading | Many small losses late in the day | No daily cap, boredom, revenge | Max 5 to 10 trades, max daily loss |
| Hanging in hope | Scalp turns into a swing loss | No time stop | Exit after 1 to 5 minutes |
| Illiquid instrument | Wide spreads, partial fills | Poor instrument or off-peak session | Trade liquid names in active hours |
| Overfit tick data | Strong in-sample, nothing live | Parameters tuned to noise | Out-of-sample and forward test |

**What breaks first in practice:** the cost assumption. The backtest uses mid prices and perfect fills, and live trading adds spread crossing, partial fills and latency, so a 56 percent break-even becomes 70 percent without anyone changing the strategy. The second failure is self-control: scalping delivers fast feedback, and a string of small losses encourages larger, less selective trades.

## 6. Interview Angles

### [Easy] Why does a scalper care so much about spread and commission?

Because the target is small, so a fixed cost is a large fraction of it. With a 4-tick target and a 2-tick round-trip cost, half the move is paid to costs, and the break-even win rate rises from 50 to 75 percent at a 4-tick stop. Lower costs by using liquid instruments and limit orders.

**Cross-questions to expect:** What is the break-even win rate formula? How does a limit order change the cost? Why is the open noisy?

**Trap:** Quoting win rate without costs.

### [Medium] Your scalp has T = 5 ticks, S = 4 ticks, cost = 1 tick, and a live win rate of 56 percent. Are you profitable?

Break-even is (4 + 1) / (5 + 4) = 55.6 percent, so 56 percent is a hair above it. Expectancy per trade in ticks = 0.56 x 4 - 0.44 x 5 = 2.24 - 2.20 = +0.04 ticks, effectively zero. Any extra slippage makes it negative, so you need a more robust edge or lower cost.

**Cross-questions to expect:** How would you widen the edge? What if slippage is 0.5 tick? How many trades to confirm a 56 percent hit rate?

**Trap:** Seeing 56 above 50 and calling it an edge.

### [Hard] Evaluate a scalper who makes 40 trades a day, each risking \$100 with a net expectancy of 0.05R, and loses 15 of the last 20. How do you decide whether the edge is gone?

Daily expected profit is 40 x 0.05 x \$100 = \$200 with a per-trade standard deviation of about 1R = \$100, so daily standard deviation is 100 x sqrt(40) = \$632. A bad day of -\$1,000 is about -1.9 standard deviations from the mean. Fifteen losses in 20 at a 50 percent hit rate has probability around 2 percent, suggestive but not conclusive given many strategies and days. Compare fill quality (slippage versus the backtest), spread, regime (volatility, session), and check whether the cost rose. If the slippage moved up by 0.05R the edge is gone. Cut size, add a daily loss limit, and review data from a larger sample before changing rules.

**Cross-questions to expect:** How many days to see significance? How would you separate regime change from variance? What daily limit would you choose?

**Trap:** Reacting to a short streak by changing the strategy.

## 7. Takeaways & Connections

- Scalping earns small gains at high frequency, so costs decide whether an edge exists.
- Compute the break-even win rate, p* = (S + c) / (T + S), before trading a setup.
- Use liquid instruments, active sessions, tight stops, small fixed targets and a time stop.
- Model spread, commission and 1 to 2 ticks of slippage in every backtest.
- Cap trades and daily loss to prevent overtrading and revenge trading.
- A thin edge is fragile: one tick of extra slippage can erase it.

**Connections:** [Bid-Ask Spread and Liquidity](../01-market-basics/05-bid-ask-spread-and-liquidity.md), [Market Microstructure](../01-market-basics/06-market-microstructure.md), [Order Types](../01-market-basics/04-order-types.md), [Volume Indicators](../05-indicators/04-volume-indicators.md), [Revenge Trading and Overtrading](../09-psychology-and-discipline/03-revenge-trading-and-overtrading.md), [Backtesting Basics](../10-backtesting-and-systematic-trading/01-backtesting-basics.md), [Module README](README.md).
