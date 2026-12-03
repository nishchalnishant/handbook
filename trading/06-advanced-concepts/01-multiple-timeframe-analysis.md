---
module: "Trading / Advanced Concepts"
topic: "Multiple Timeframe Analysis"
subtopic: "Timeframe ratios, higher-timeframe bias, lower-timeframe entry, trend alignment, four-stage cycle, anchored VWAP"
prerequisites: ["../05-indicators/01-trend-indicators.md"]
difficulty: "intermediate"
tags: ["multiple-timeframes", "trend-alignment", "stage-analysis", "anchored-vwap", "entries"]
status: "unread"
---

# Multiple Timeframe Analysis

```mermaid
flowchart TD
    A["Higher TF (weekly/daily): trend and stage"] -->|"Bias: long, short, or flat"| B["Intermediate TF (daily/1h): setup near support"]
    B -->|"Pullback holds"| C["Lower TF (15m/5m): trigger and stop"]
    C -->|"Stop under trigger low"| D["Size from stop distance"]
    A -->|"Trend down or Stage 3/4"| E["No longs, stand aside"]
```

## 1. The Problem & Intuition

A trader stares at a 5-minute chart and sees a clean breakout above resistance. They buy, and within an hour the stock is back down. On the daily chart, that "resistance" was the underside of a 50-day moving average that has been falling for four months, and the breakout was a routine bounce inside a downtrend. The 5-minute chart was accurate and also nearly useless, because it contained no information about the context that decided the trade.

The opposite failure is just as common. A trader who only looks at weekly charts correctly identifies an uptrend but enters mid-leg, places a stop 12% away, and either risks too much or gets shaken out by ordinary noise. The higher timeframe tells you which way to lean; it cannot tell you where to be wrong cheaply.

Multiple timeframe analysis (MTF) resolves both problems with a division of labor. A slow timeframe sets the direction and the stage of the trend. A faster timeframe supplies the timing and a tight, logical stop. Brian Shannon's *Technical Analysis Using Multiple Timeframes* is the book most associated with this approach, and its slogan "only price pays" captures the attitude: price, volume and the averages derived from them are the evidence, and each timeframe is a different magnification of the same evidence.

The mental model is a map and a street view. You do not navigate a city with only one of them. The map (weekly, daily) shows whether you are heading toward the right neighborhood; the street view (hourly, 5-minute) shows which door to walk through.

## 2. First-Principles Mechanics

**Timeframes are not independent.** A weekly candle is literally the aggregate of five daily candles, so the weekly trend is the slow component of the same price series that the daily chart shows in detail. A move that looks like a trend on the 5-minute chart is often a single wiggle on the daily. Nothing new is "discovered" by switching charts; you change the noise filter.

**The factor of 4 to 6 rule.** If the two timeframes you compare are too close (say 15-minute and 30-minute), they show nearly the same information and the analysis is redundant. If they are too far apart (weekly and 1-minute), the faster chart is dominated by noise unrelated to the slow trend and the link between them is weak. The working guideline is to space timeframes by a factor of roughly 4 to 6 so each chart adds distinct information while still being causally connected to the next.

| Role | Position trader | Swing trader | Day trader |
|---|---|---|---|
| Bias (trend, stage) | Monthly | Weekly | Daily |
| Setup (pattern, level) | Weekly | Daily | 60-minute |
| Trigger (entry, stop) | Daily | 60-minute | 5-minute |

Check the ratios: 5 trading days per week gives weekly to daily a factor of 5; a 6.5-hour US session gives daily to 60-minute about 6.5; 60 to 15 is 4 and 60 to 5 is 12 (a day trader often uses 15-minute in between). Three charts is the practical limit. A fourth chart mostly adds opportunities to find a contradicting signal and rationalize inaction or action.

**Higher timeframe sets bias, lower timeframe sets entry.** Concretely, the slow chart answers three questions: is price above a rising long moving average, where are the major support and resistance zones, and what stage is the instrument in. The fast chart answers: has the pullback stopped, where is the nearest swing low that invalidates the trade, and is volume confirming.

**The four stages.** Shannon, building on Stan Weinstein's stage analysis, describes a cycle that repeats on every timeframe. Stage 1 is basing after a decline, a sideways range where supply is exhausted. Stage 2 is markup, with higher highs and higher lows and price above rising averages, which is where most trend profit is made. Stage 3 is distribution, a sideways top where rallies fail. Stage 4 is markdown, with lower highs and lower lows. The structural logic is identical to the Wyckoff phases in [Wyckoff Method](03-wyckoff-method.md). The MTF insight is that stages differ across timeframes: a stock can be in Stage 2 on the weekly while the daily is in a Stage 3-like pause. That pause is the pullback you want to buy, not a reason to flip bearish.

**Moving averages and VWAP as dynamic levels.** Shannon uses simple moving averages of 10, 20, 50 and 200 periods. The slope matters more than the crossover: a rising 50-day with price above it describes demand that keeps stepping up. Support and resistance also reverse roles; a broken resistance becomes support on the retest, and the reverse. His signature tool is the **anchored VWAP (AVWAP)**, which resets the volume-weighted average price calculation at a chosen event such as an earnings gap, a major swing low or an IPO. It is computed as the cumulative sum of price times volume divided by cumulative volume from the anchor onward, so it shows the average cost basis of everyone who bought since that event. Price holding above AVWAP anchored at a breakout means recent buyers are in profit and tend to defend their entry.

**Alignment.** The highest-probability trade is one where all three charts agree: weekly up, daily pulling back into a rising 20/50-day average or AVWAP, and the hourly turning up from that zone. Conflict does not always mean "no trade", but it should change size or target.

| Combination | Interpretation | Action |
|---|---|---|
| Weekly up, daily pullback, hourly turning up | Aligned, buy the dip | Full planned size |
| Weekly up, daily down, hourly down | Trend may be changing | Wait, reduce size |
| Weekly down, daily bounce, hourly up | Counter-trend bounce | Avoid longs, or small and quick |
| Weekly sideways, daily at range edge | Range trade only | Fade edges, short targets |

## 3. Worked Numerical / Trace Example

Account \$50,000, risk per trade 1% = \$500. A swing trader reviews a stock on Friday.

1. **Weekly (bias).** Price 104, above a rising 40-week average at 92 and making higher weekly lows. Stage 2. Bias: long only.
2. **Daily (setup).** After a run to 112 the stock pulled back to 100, where the rising 20-day average and an AVWAP anchored at the prior earnings gap both sit. Support zone: 99 to 101.
3. **Hourly (trigger).** On Monday the hourly chart forms a higher low at 99.50, then closes above the prior hourly swing high at 100.80 on rising volume. Entry 101.00, stop just under the hourly swing low at 99.50, so stop 99.00 to leave a buffer.
4. **Sizing.** Risk per share = 101.00 - 99.00 = 2.00. Shares = \$500 / 2.00 = 250. Position value = 250 x 101 = \$25,250, which is 50.5% of the account, acceptable without leverage.
5. **Target.** The prior high is 112. Reward per share = 112 - 101 = 11, so reward-to-risk = 11 / 2 = 5.5. Shannon's guideline of at least 3:1 is met; a 3:1 minimum target would be 101 + 6 = 107.

Compare with entering blindly on the daily chart at 101 with a stop under the daily support zone at 96: risk per share is 5, shares = 500 / 5 = 100, and reward-to-risk to 112 is 11 / 5 = 2.2. The identical idea, expressed through the lower timeframe stop, gives 2.5 times the shares for the same dollar risk and a better ratio. That is the entire payoff of MTF: the same thesis, a cheaper place to be wrong.

If instead the weekly closed below the 40-week average at 92 with a lower low, the stage would shift toward 3 or 4, the bias would flip to flat or short, and the hourly trigger would not be taken at all.

## 4. Minimal Code / Config / Execution Pattern

The classic coding error in MTF is lookahead: a weekly bar labeled with Friday's date contains the whole week, so joining it to Monday's daily bar leaks future data. The pattern below resamples to weekly, then shifts so a daily row only sees weekly information that has already closed.

```python
import numpy as np
import pandas as pd

def mtf_signal(daily: pd.DataFrame, weekly_ma: int = 10, daily_ma: int = 20) -> pd.DataFrame:
    """daily has a DatetimeIndex and a 'close' column."""
    weekly_close = daily["close"].resample("W-FRI").last()
    weekly_trend = (weekly_close > weekly_close.rolling(weekly_ma).mean()).astype(float)
    # Align weekly info to daily rows, then shift so only closed weeks are visible.
    bias = weekly_trend.reindex(daily.index, method="ffill").shift(1)

    ma = daily["close"].rolling(daily_ma).mean()
    pullback = (daily["close"] < ma) & (daily["close"].shift(1) < ma.shift(1))
    trigger = (daily["close"] > daily["close"].shift(1)) & pullback.shift(1).fillna(False)

    out = daily.copy()
    out["bias_long"] = bias == 1.0
    out["signal"] = out["bias_long"] & trigger
    out["position"] = out["signal"].astype(int).shift(1).fillna(0)  # act next bar
    return out

if __name__ == "__main__":
    idx = pd.bdate_range("2023-01-02", periods=400)
    px = 100 + np.cumsum(np.random.default_rng(0).normal(0.05, 1.0, len(idx)))
    df = pd.DataFrame({"close": px}, index=idx)
    print(mtf_signal(df)["signal"].sum())
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Analysis paralysis | Five charts, no trade, or a trade justified by whichever chart agrees | Too many timeframes, each offering a contradicting cue | Cap at three, spaced 4 to 6 apart, write the bias rule beforehand |
| Trading the wrong timeframe's stop | Stopped out by normal noise, or risking far more than planned | Stop taken from the chart that is too slow or too fast for the position size | Stop from the trigger chart, size from stop distance |
| Counter-trend entries | Frequent small wins, one large loss | Treating a lower-timeframe bounce as a reversal while the higher trend is intact | Trade only in direction of higher-timeframe bias, or label the trade as a scalp |
| Lookahead in backtests | Excellent backtest, poor live | Joining weekly bars to daily rows without shifting | Shift the higher-timeframe series so only closed bars are used |
| Late higher-timeframe flip | Held longs after the weekly turned | Weekly bar still forming, bias "updated" mid-week | Define bias on closed bars; use a rule for partial bars |

**What breaks first in practice:** discipline about the hierarchy. Under pressure, traders drop to a smaller chart to find a reason to act, then demote the higher timeframe to a footnote. The chart that is losing you money is almost always the fast one overruling the slow one. Also remember that MTF adds context, not edge by itself: the evidence for any specific MA length or stage rule is modest, and a trend filter mainly reduces the number of low-quality trades rather than creating a profitable system on its own.

## 6. Interview Angles

### [Easy] What is the factor of 4 to 6 rule, and why does it exist?

Consecutive timeframes should differ by roughly a factor of 4 to 6, for example weekly to daily (5), daily to 60-minute (about 6.5), 60-minute to 15-minute (4). Closer than that and the charts show almost the same information, so alignment is trivially satisfied and tells you nothing. Much farther apart and the fast chart is mostly noise unrelated to the slow trend, so the two charts cannot be reasoned about together.

**Cross-questions to expect:** Why not just use one chart with several indicators? What ratios apply to crypto, which trades 24/7?

**Trap:** Claiming the ratio is a law. It is a heuristic; it is justified by redundancy and noise, not by a proof.

### [Medium] The weekly is in an uptrend, the 5-minute shows a clean breakdown. You are long. What do you do?

Identify which chart your position was sized and planned on. If it is a swing position with a daily or hourly stop, a 5-minute breakdown is noise unless it also breaks the trigger-chart structure; moving to the 5-minute chart to exit now converts a plan into a reaction. If the position is an intraday trade whose stop was on the 5-minute chart, the breakdown is the invalidation and you exit. The decisive point is that the exit rule is defined by the timeframe the trade was built on, written before entry.

**Cross-questions to expect:** What if the 5-minute breakdown is on heavy volume? How would you scale out rather than all-or-nothing?

**Trap:** Saying "the higher timeframe always wins". A violated trigger-chart stop still means you are wrong on your thesis.

### [Hard] Quantify the benefit of taking the stop from the lower timeframe.

Take a \$50,000 account risking 1% = \$500 with entry 101 and target 112. Using a daily-chart stop at 96, risk per share is 5, so 100 shares, and reward-to-risk is 11 / 5 = 2.2. Using an hourly-chart stop at 99, risk per share is 2, so 250 shares and reward-to-risk is 5.5. Same dollar risk, 2.5 times the position, and a ratio above the 3:1 threshold. The catch is the hit rate: a tighter stop sits inside more noise, so the win probability falls. Expectancy per unit of risk is E = pR - (1 - p). With the wide stop (R = 2.2) and p = 45%, E = 0.45 x 2.2 - 0.55 = 0.44R. The tight stop (R = 5.5) matches that when 5.5p - (1 - p) = 0.44, so 6.5p = 1.44 and p = 0.22. The tight stop therefore stays better unless its win rate drops below roughly 22%, a fall of more than half from 45%.

**Cross-questions to expect:** How does slippage hurt the tight-stop version? What does the stop-out frequency look like in a backtest?

**Trap:** Comparing reward-to-risk ratios without adjusting win rate; the tight stop is only better if the win probability does not collapse.

## 7. Takeaways & Connections

- Higher timeframe decides whether you trade and in which direction; lower timeframe decides where you enter and where you are wrong.
- Space timeframes by about 4 to 6 and use at most three.
- Stage analysis (basing, markup, distribution, markdown) repeats on every timeframe; a Stage 3-like daily inside a Stage 2 weekly is a pullback, not a top.
- Anchored VWAP gives the average cost basis since a chosen event and often acts as dynamic support.
- Size from the trigger-chart stop distance, aim for at least 3:1, and avoid lookahead when coding the higher-timeframe join.

**Connections:** [Trend Indicators](../05-indicators/01-trend-indicators.md) | [Trend and Market Structure](../02-price-action/01-trend-and-market-structure.md) | [Wyckoff Method](03-wyckoff-method.md) | [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md) | [Trend Following](../07-trading-strategies/01-trend-following.md) | [Swing Trading](../07-trading-strategies/04-swing-trading.md)
