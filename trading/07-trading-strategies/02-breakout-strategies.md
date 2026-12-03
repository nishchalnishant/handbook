---
module: "Trading / Trading Strategies"
topic: "Breakout Strategies"
subtopic: "Range and pattern breakouts, close and volume confirmation, retests, measured moves, false-breakout handling"
prerequisites: ["../04-chart-patterns/01-pattern-psychology-and-breakouts.md", "01-trend-following.md"]
difficulty: "intermediate"
tags: ["breakout", "donchian", "measured-move", "retest", "false-breakout", "volatility-expansion"]
status: "unread"
---

# Breakout Strategies

```mermaid
flowchart TD
    A["Defined range or pattern"] --> B["Volatility contracts"]
    B --> C{"Close beyond level?"}
    C -->|"No (wick only)"| D["No trade"]
    C -->|"Yes"| E{"Volume above average?"}
    E -->|"No"| D
    E -->|"Yes"| F["Enter on close or on retest"]
    F --> G{"Closes back inside?"}
    G -->|"Yes"| H["Failed breakout: exit"]
    G -->|"No"| I["Target measured move, trail rest"]
```

## 1. The Problem & Intuition

Markets alternate between contraction and expansion. While price is pinned between a support and a resistance, buyers and sellers are in rough balance, orders pile up on both sides of the range, and volatility falls. When one side finally exhausts the other, the resting orders on the losing side become fuel: shorts buying to cover, stop orders triggering above resistance, and late participants chasing. The result is a burst of directional movement. A breakout strategy tries to capture that burst.

The difficulty is that most apparent breakouts are not real. Price pokes above a high by a few ticks, trips every buy-stop, then reverses and closes back inside the range. Entering on the first tick means you are often the liquidity that the other side is selling into. The problem is therefore not "where is the level" but "how do I distinguish a genuine expansion from a stop run." The tools are closing beyond the level rather than touching it, volume confirmation, a retest, and above all a rule that says what to do when the breakout fails.

Breakouts can be continuation (a flag or triangle inside an uptrend resolving up) or reversal-from-range (a range with no trend resolving either way). Continuation breakouts have better odds because trend and breakout point the same direction, which is why the strategy pairs well with the higher-timeframe view from the trend-following lesson.

## 2. First-Principles Mechanics

**Setup.** You need a clear range (horizontal support and resistance) or a pattern (ascending triangle, flag, rectangle) with an unambiguous breakout level, containing price for a number of bars, with volatility declining: a Bollinger squeeze or a narrow-range sequence. The decline matters, because a breakout out of already-wide ranges has little stored energy. If you trade with the trend, prefer breakouts in the trend's direction; in a pure range, the direction of the break is the signal.

**Entry.** Define the level (the range high for longs). Three confirmations reduce false signals: (1) a candle close beyond the level, not just a wick; (2) volume above average on the breakout bar, since low-volume breakouts fail more often; (3) an optional retest, waiting for price to pull back to the broken level, now acting as support (or resistance for shorts), and hold before entering. A rule-based version is "close above the 20-bar high." Avoid chasing far above the level, and avoid entering on the first tick.

| Entry style | How | Advantage | Cost |
|---|---|---|---|
| Aggressive (on break) | Buy-stop just above level | Catches every run | Many fakeouts, wide risk |
| Close confirmation | Enter after a close beyond level | Filters wick pokes | Worse price, still wide stop |
| Retest | Enter when broken level holds | Tight stop, best R | Misses strong runs that never retrace |

**Stop.** Logically the stop belongs on the far side of the range or pattern so that a return inside invalidates the trade: below range low (or below the retest low) for longs, above range high for shorts. A tighter practical rule is "exit if the price closes back inside the range," with a slight buffer for wicks. The stop choice trades off against risk: a stop across the full range is robust but wide.

**Targets.** The measured move projects the height of the range or pattern from the breakout level: if the range height is H, target = breakout level plus H for longs (minus H for shorts). Treat the measured move as a target zone rather than an exact number, and consider taking partial profit around 0.8 times the move. Alternatives are a fixed 1:2 R:R, or the next structure level, with partial at the first target and a trail on the rest.

**R:R reality.** If the stop is on the opposite side of the range, the stop distance is about H plus the buffer, while the measured target is only about H away, so R:R is a bit under 1:1. The fix is a retest entry, a mid-range stop, or taking the first target at 1:1.5 to 1:2 and trailing. The minimum acceptable plan is 1:1.5, and 1:2 is common because false breakouts are frequent and winners must compensate.

## 3. Worked Numerical / Trace Example

A stock consolidates for 25 days between 100 (support) and 110 (resistance), so H = 10. Account \$50,000, risk 1 percent = \$500.

**Plan A, full-range stop on the break.** Entry 110.50 (close above 110). Stop below range low at 99.50. Risk per share = 11.00. Measured target = 110 + 10 = 120, reward = 9.50. R:R = 9.50 / 11.00 = 0.86. This fails the 1:1.5 minimum, so skip it or restructure.

**Plan B, retest entry.** Price breaks, runs to 113, and retraces to 110.20 where the old resistance holds, printing a bullish candle with low 109.30. Enter at 110.50 on the candle high. Stop 108.90 (below the retest low with a 0.40 buffer). Risk = 1.60. Size = 500 / 1.60 = 312.5, so 312 shares. Notional = 312 x 110.50 = \$34,476, about 69 percent of the account, so check any leverage or concentration cap and cut size if needed. Target 120: reward 9.50, R:R = 9.50 / 1.60 = 5.9R.

**Why the retest matters in expectancy.** Suppose only 55 percent of breakouts hold above the level, and of those half retest. Skipping trades that never retest sacrifices some winners but moves the stop from 11.00 to 1.60 away. Even if the win rate on retest entries is 45 percent with a net 3R winner and 1R loser: expectancy = 0.45 x 3 - 0.55 x 1 = 1.35 - 0.55 = +0.80R. For the plan with a 1:1.5 target and a 40 percent win rate: 0.4 x 1.5 - 0.6 = 0.0R, which is a coin-flip-with-costs system. The asymmetry from a tight stop is the whole edge. Note the cost sensitivity: if round-trip cost is 0.10R, the second plan is losing.

## 4. Minimal Code / Config / Execution Pattern

A Donchian breakout with a volume filter and an exit on a close back inside the channel. The channel boundaries use `shift(1)` so today's high or close never defines today's own breakout level. Position is held by forward-filling between entries and exits, then lagged one more bar before earning returns.

```python
import numpy as np
import pandas as pd

def breakout_backtest(df: pd.DataFrame, n=20, exit_n=10, vol_mult=1.2, cost_bps=5):
    hi = df["high"].rolling(n).max().shift(1)          # prior n-bar high
    lo_exit = df["low"].rolling(exit_n).min().shift(1)  # trailing exit channel
    vol_ok = df["volume"] > vol_mult * df["volume"].rolling(n).mean().shift(1)
    enter = (df["close"] > hi) & vol_ok
    leave = df["close"] < lo_exit
    state = pd.Series(np.nan, index=df.index)
    state[enter] = 1.0
    state[leave & ~enter] = 0.0
    state = state.ffill().fillna(0.0)
    pos = state.shift(1).fillna(0.0)                    # act on next bar
    ret = df["close"].pct_change().fillna(0.0)
    cost = pos.diff().abs().fillna(0.0) * cost_bps / 1e4
    return pos * ret - cost

rng = np.random.default_rng(3)
idx = pd.bdate_range("2018-01-01", periods=1500)
c = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.012, len(idx)))), index=idx)
df = pd.DataFrame({"close": c, "high": c * 1.005, "low": c * 0.995,
                   "volume": rng.integers(8e5, 1.2e6, len(idx)).astype(float)}, index=idx)
strat = breakout_backtest(df)
print("final equity:", round((1 + strat).prod(), 3), "days in market:", int((strat != 0).sum()))
```

When you test on real data, count how often price breaks the level and then closes back inside within a few bars. That false-breakout rate drives everything, and you should compare variants: close only, close plus volume, and retest. Report win rate and average R separately for winning and losing trades, along with the sensitivity to the range length (10 versus 20 bars).

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| False breakout | Break, then close back inside | Stop run, low participation | Require close and volume; exit on close back inside |
| Chasing | Entry far above level, large stop | Entering after the move starts | Wait for retest; use limit at the level |
| R:R below 1 | Target distance smaller than risk | Full-range stop against measured move | Retest entry or mid-range stop; require at least 1:1.5 |
| Low-volume break | Quick reversal after entry | No real demand behind the move | Volume filter above average |
| Over-optimized range length | Great backtest, poor forward | Parameter fitting to one sample | Test 10, 20, 50 bars; walk-forward |
| Event gap | Fill far from stop | Breakout bar coincides with news | Reduce size around events; model gaps |

**What breaks first in practice:** the stop distance. Because the natural invalidation is across the range, traders either size too large for a wide stop or accept a sub-1 R:R. The retest solves it, but at the price of missing the strongest breakouts, so you must decide in advance which trade you prefer. The second early failure is a regime shift: a market that has been rewarding breakouts becomes mean-reverting, and the false breakout rate jumps with no change to your rules.

## 6. Interview Angles

### [Easy] What is a false breakout and how do you reduce them?

A false breakout is a move beyond a level that fails and returns inside the range, usually after triggering stop orders. You reduce them by requiring a candle close beyond the level, volume above average, and optionally a retest of the broken level. You also define the exit in advance: a close back inside the range means the trade is wrong.

**Cross-questions to expect:** Do retests always happen? How would you measure the false-breakout rate? What is the cost of waiting for the retest?

**Trap:** Treating a wick through the level as a confirmed breakout.

### [Medium] A range is 100 to 110. You enter at 110.50 with a stop at 99.50 and a target at 120. Is it a good trade?

Risk is 11.00 and reward is 9.50, so R:R is about 0.86, below the usual minimum of 1:1.5. To make it viable, enter on a retest closer to the level with a tighter stop, or use a smaller stop at the retest low, which can raise R:R above 5. The measured move is only a target zone, so you could also lower the target to take partial profit near 0.8 times the move and trail the rest.

**Cross-questions to expect:** Where else could the stop go? What win rate would justify R:R of 0.86 (about 54 percent before costs)? How do you size when the stop is wide?

**Trap:** Accepting the technically correct stop without checking that the reward exceeds the risk.

### [Hard] Your breakout system has a 45 percent win rate, 2.5R winners, 1R losers, and costs of 0.15R per trade. Is it viable, and what is your max expected losing streak?

Gross expectancy is 0.45 x 2.5 - 0.55 x 1 = 1.125 - 0.55 = 0.575R. Net of 0.15R cost it is 0.425R. It is viable. The probability of a losing streak of length k is about 0.55^k per start; for k = 8 that is 0.55^8 = 0.0084, and over 200 trades the expected number of 8-loss runs is about 1.7, so plan for roughly 8R of drawdown with a margin for worse. Size per trade so that a 10R sequence is survivable, for example 1 percent per trade gives about a 10 percent drawdown.

**Cross-questions to expect:** How sensitive is it to cost doubling (0.30R cost leaves 0.275R)? How would a regime change show up? Is the 45 percent estimate stable?

**Trap:** Using gross expectancy without costs, or ignoring that streaks are normal at a 45 percent win rate.

## 7. Takeaways & Connections

- A breakout is a bet that contraction resolves into expansion; the level must be unambiguous.
- Require a close beyond the level, above-average volume, and ideally a retest.
- The stop sits across the range, so check that R:R is at least 1:1.5 before entering.
- Use the measured move as a target zone, take partial profit, and trail the rest.
- A close back inside the range is the failure signal: exit.
- Measure false-breakout rate and cost sensitivity in the backtest, and use `shift(1)` on the channel.

**Connections:** [Pattern Psychology and Breakouts](../04-chart-patterns/01-pattern-psychology-and-breakouts.md), [Continuation Patterns](../04-chart-patterns/03-continuation-patterns.md), [Range vs Trend](../02-price-action/04-range-vs-trend.md), [Volatility Indicators](../05-indicators/03-volatility-indicators.md), [Volume Indicators](../05-indicators/04-volume-indicators.md), [Trend Following](01-trend-following.md), [Backtesting Basics](../10-backtesting-and-systematic-trading/01-backtesting-basics.md).
