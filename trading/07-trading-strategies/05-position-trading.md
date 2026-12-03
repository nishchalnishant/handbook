---
module: "Trading / Trading Strategies"
topic: "Position Trading"
subtopic: "Weekly trend alignment, wide structural stops with small size, trailing exits, macro and correlation overlap"
prerequisites: ["04-swing-trading.md", "../08-risk-management/01-position-sizing-and-risk-per-trade.md"]
difficulty: "intermediate"
tags: ["position-trading", "weekly-chart", "trend", "wide-stops", "correlation", "macro"]
status: "unread"
---

# Position Trading

```mermaid
flowchart TD
    A["Macro and sector backdrop"] --> B["Weekly trend (HH/HL)"]
    B --> C["Major level (50 or 200 EMA, weekly HL)"]
    C --> D["Weekly or daily confirmation"]
    D --> E["Wide structural stop, small size"]
    E --> F["Add on pullbacks to levels"]
    F --> G{"Trend breaks?"}
    G -->|"No"| H["Trail under weekly lows"]
    G -->|"Yes"| I["Exit: thesis invalid"]
```

## 1. The Problem & Intuition

Short-term trading is a battle against noise and costs. On a one-minute or even daily chart, much of the movement is random, spreads and commissions consume a visible share of the edge, and the trader must be present to act. The largest, most dependable moves in markets are the multi-month trends driven by earnings cycles, interest-rate regimes, sector rotations and secular themes. Position trading tries to hold exactly those, for weeks to months, and ignore the daily noise on the way.

Two problems follow. First, to survive months of normal fluctuation you need a wide stop, a few percent or more, placed under major structure instead of a nearby candle. Second, a wide stop means the risk per share is large, and with a fixed risk budget the position is therefore small relative to what the account could hold. Position trading is thus a game of few trades, each with a wide stop, a modest position and a large payoff on the winners. Turnover is low (often 5 to 20 trades a year), costs are negligible against the move, and the average R on winners is high.

The mistake to avoid is adopting the long horizon but not the risk discipline. Holding a loser for months because "it is a long-term position" is not position trading; it is a stop you did not set.

## 2. First-Principles Mechanics

**Timeframes.** The weekly and daily charts decide trend and structure; entries can be refined on the daily or 4H, for example a pullback into weekly support. Alignment with macro conditions (rates, growth) or sector strength is optional but useful, since slow forces are what these trades ride.

**Trend and levels.** Take longs only when the weekly or daily shows higher highs and higher lows, and shorts only in lower highs and lower lows. Counter-trend position trades require a clear reversal thesis, such as a completed Wyckoff distribution. Major levels are weekly swing points, round numbers, and key moving averages such as the 50 and 200 EMA. Position traders often add to a winner on pullbacks to these levels, not on extension, with a maximum size defined in advance.

**Entry.** There are two main forms. In a pullback entry, price retraces to weekly support (a prior HL, the 50 EMA or the 200 EMA) in an uptrend and prints a confirmation: a bullish weekly or daily candle (hammer, engulfing) or a break of structure back up; enter on the break of the confirmation high or on the next open. In a breakout entry, price breaks a major multi-month range or pattern with volume, entered on a close beyond the level or on a retest, favoring breaks in the direction of the higher-timeframe trend.

**Stop and size.** The stop goes below major structure, such as the weekly HL that defined the pullback or the breakout level, and not at a random percentage. Expect 2 to 5 percent or more of distance on daily and weekly charts. Size = (Account x Risk%) / (Entry - Stop). Because the denominator is large, size is small. With a 2 percent stop and 1 percent account risk, the notional position is 50 percent of the account, which may be impossible with leverage or concentration limits and shows why a 5 percent stop (20 percent notional) is easier to manage.

**Exit.** Targets are the next major weekly or monthly resistance, a trailing stop under weekly swing lows (exit on a close below the trail), or a trend break such as a lower low in an uptrend. There is no clock; the exit is when the thesis fails: trend break, target hit, or a fundamental change. Target R:R is 1:2 to 1:5 or more, aiming for 2 to 5 percent or more per 1 percent risked.

**Correlation.** If you hold several instruments, correlated positions share risk. Long SPY and long QQQ are close to the same bet, so combined risk must be counted as one position.

| Dimension | Swing | Position |
|---|---|---|
| Holding period | Days to weeks | Weeks to months |
| Stop width | 1 to 3 percent, swing low | 2 to 5 percent or more, weekly structure |
| Trades per year | 20 to 100 | 5 to 20 |
| Cost impact | Moderate | Small |
| Dominant risk | Gap, dead capital | Wide drawdown, correlation, event |

## 3. Worked Numerical / Trace Example

Account \$100,000, risk 1 percent = \$1,000 per trade. A stock in a weekly uptrend pulls back to its 50-week EMA and prints a bullish weekly engulfing candle.

1. Entry at 200.00 on the break of the candle high.
2. Stop below the weekly HL at 192.00. Risk = 8.00 per share, which is 4 percent.
3. Size = 1,000 / 8.00 = 125 shares. Notional = 125 x 200 = \$25,000, or 25 percent of the account.
4. Target: the next major weekly resistance at 240, which is 5R (40 / 8).
5. Trail: the stop follows each new weekly higher low. If the weekly HLs rise to 205 then 218, the stop trails to just under them; suppose the trade exits on a weekly close below 218 at 216.

P&L at exit 216: 125 x 16 = \$2,000, which is 2R. If it had held to 240: 125 x 40 = \$5,000, or 5R. If stopped at 192: -\$1,000.

Narrow-stop comparison: with a 2 percent stop (entry 200, stop 196, risk 4), size = 1,000 / 4 = 250 shares, notional \$50,000, half the account. That needs more capital than the 4 percent version for the same risk, and a 2 percent stop sits inside normal weekly noise, so the stop-out rate would be higher.

Consider portfolio risk. If you hold four correlated positions each risking 1 percent, and all hit their stops together, the loss is 4 percent, not 1 percent. A rule might cap correlated cluster risk at 2 percent. A realistic yearly profile: 12 trades, 4 winners averaging 3R (12R) and 8 losers at 1R (8R), net +4R and an expectancy of 0.33R per trade, so \$4,000 on \$100,000 from a 33 percent win rate. The system survives because the 3R winners fund the stop-outs.

## 4. Minimal Code / Config / Execution Pattern

A weekly trend filter: hold the instrument when the weekly close is above its 40-week SMA, computed on weekly-resampled closes and lagged by one weekly bar, then forward-filled onto daily data. Cost is charged per position change, and is a small drag at this turnover.

```python
import numpy as np
import pandas as pd

def position_backtest(close: pd.Series, ma_weeks=40, cost_bps=10):
    wk = close.resample("W-FRI").last().dropna()
    wk_sig = (wk > wk.rolling(ma_weeks).mean()).astype(float)
    wk_pos = wk_sig.shift(1)                       # use last completed week only
    pos = wk_pos.reindex(close.index, method="ffill").fillna(0.0)
    ret = close.pct_change().fillna(0.0)
    cost = pos.diff().abs().fillna(0.0) * cost_bps / 1e4
    return pos * ret - cost, pos

rng = np.random.default_rng(21)
idx = pd.bdate_range("2005-01-01", periods=4000)
close = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.011, len(idx)))), index=idx)
strat, pos = position_backtest(close)
flips = int((pos.diff().abs() > 0).sum())
print("equity:", round((1 + strat).prod(), 3), "position changes:", flips,
      "years:", round(len(idx) / 252, 1))
```

On real data use weekly bars with many years of history, ideally ten or more, to cross different macro regimes. Define "uptrend" as price above the 200 EMA with HH/HL, entry as a pullback to the 50 EMA with a bullish weekly candle, stop below the pullback low, and target the next weekly resistance or 2R. Report win rate, average R, maximum drawdown and trades per year, and treat overlapping positions across correlated markets as one risk bucket.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Oversized position | Single stop-out hurts the account | Risk set by conviction rather than stop distance | Size = risk / stop distance |
| Holding a loser | Drawdown grows for months | No hard structural stop | Stop below weekly structure, always |
| Correlated book | Several positions lose together | Overlapping factor exposure | Cap cluster risk, count SPY and QQQ as one |
| Counter-trend position | Repeated stop-outs | No reversal thesis | Trade only with weekly trend |
| Small sample | Cannot validate the edge | 5 to 20 trades per year | Use many instruments and long history |
| Event or gap | Fill beyond stop | Earnings, macro shock | Reduce size; accept gap in sizing |

**What breaks first in practice:** patience and sample size. With only 5 to 20 trades a year you wait years to learn whether the edge is real, and a long losing period tests conviction without giving statistical feedback. The second failure is drawdown tolerance: wide stops mean each loss is 1R, but sequences of them across correlated positions create a drawdown that feels far worse than the per-trade risk implies.

## 6. Interview Angles

### [Easy] Why is position size smaller for position trades than for scalps with the same risk percentage?

Because size is risk divided by stop distance. A position trade has a stop several percent away, so the risk per share is large and the share count is small. A scalp with a 0.1 percent stop allows a much larger notional for the same dollar risk.

**Cross-questions to expect:** What notional results from a 2 percent stop at 1 percent risk (50 percent of account)? How does leverage affect it? What if the broker caps position size?

**Trap:** Thinking a wide stop means more risk; with fixed risk it means fewer shares.

### [Medium] You hold long positions in SPY, QQQ, IWM and a tech stock, each risking 1 percent. What is your real risk?

Treat them as one correlated cluster; if the market sells off, all can stop out together, for a combined loss near 4 percent, not 1 percent. Reduce each position or cap the cluster at, say, 2 percent total. Check pairwise correlations or a common factor exposure, and consider that correlations rise in stress.

**Cross-questions to expect:** How would you measure correlation? Would you hedge? What changes in a crisis?

**Trap:** Counting each ticker as an independent bet.

### [Hard] A 12-trade year yields 4 winners at 3R and 8 losers at 1R. Is that a good system, and how long until you can trust it?

Net = 4 x 3 - 8 x 1 = +4R, expectancy 0.33R per trade. Per-trade outcomes are +3R with probability 1/3 and -1R with probability 2/3, so the mean is 0.333R, E[R^2] = 0.333 x 9 + 0.667 x 1 = 3.667, the variance is 3.667 - 0.111 = 3.556, and the standard deviation is 1.89R. The standard error after n trades is 1.89 / sqrt(n); for 12 trades it is 0.54R, larger than the mean, so one year cannot confirm an edge. To reach a standard error of 0.15R you need n = (1.89 / 0.15)^2, about 159 trades, which is many years at 12 per year, so pool instruments and history.

**Cross-questions to expect:** How many instruments do you need? What is the minimum t-statistic? How does fat-tailed R change this?

**Trap:** Declaring success from one year of a dozen trades.

## 7. Takeaways & Connections

- Position trading holds weeks to months to capture major trends and ignores noise.
- Stops sit under weekly structure, 2 to 5 percent or more, so size is small.
- Trail under weekly lows and exit on trend break or thesis failure.
- Correlated positions count as one risk bucket.
- Few trades mean slow validation, so rely on long history and many markets.
- Costs matter little, but drawdown and patience matter a lot.

**Connections:** [Swing Trading](04-swing-trading.md), [Trend Following](01-trend-following.md), [Multiple Timeframe Analysis](../06-advanced-concepts/01-multiple-timeframe-analysis.md), [Wyckoff Method](../06-advanced-concepts/03-wyckoff-method.md), [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md), [Drawdown and Portfolio Risk](../08-risk-management/03-drawdown-and-portfolio-risk.md), [Macro Drivers](../11-fundamental-analysis/13-macro-drivers.md).
