---
module: "Trading / Price Action"
topic: "Range vs Trend"
subtopic: "Consolidation and expansion regimes, regime identification, strategy matching, range breakouts"
prerequisites: ["03-dynamic-support-resistance-and-trendlines.md"]
difficulty: "beginner"
tags: ["price-action", "range", "trend", "regime", "consolidation", "expansion", "breakout"]
status: "unread"
---

# Range vs Trend: Consolidation and Expansion

```mermaid
flowchart TD
    A["Identify regime on your timeframe"] --> B{"Clear HH/HL or LH/LL?"}
    B -->|"Yes"| C["Trend: follow, buy dips or sell rallies"]
    B -->|"No: bounded by S/R"| D["Range: fade edges or wait for breakout"]
    D --> E["Close beyond boundary"]
    E --> F["Retest of broken level"]
    F -->|"Holds"| G["Expansion: trade the new trend"]
    F -->|"Fails"| H["False breakout: back inside range"]
```

## 1. The Problem & Intuition

A strategy is never good or bad in the abstract; it is good or bad *in a regime*. Buying dips makes money in a trend and loses money in a range that quietly turns into a downtrend. Fading the edges of a box makes money in a range and gets run over the day the box breaks. Most traders who "stop working" did not lose their edge; the market changed from one behavior to the other and their strategy did not.

Markets alternate between **expansion** (directional, trending moves) and **contraction** (a range or consolidation). Contraction is the market catching its breath: buyers and sellers are in rough balance, volatility falls, and volume often thins. Expansion happens when one side overwhelms the other. The two phases feed each other, because a tight range stores up orders (stops and breakout entries on both sides) that fuel the next move. The first job before any trade is therefore classification: is this market trending or ranging on the timeframe I trade, and what does the higher timeframe say?

## 2. First-Principles Mechanics

**Range.** Price bounces between roughly horizontal support and resistance with no consistent sequence of HH/HL or LH/LL. Because neither side controls, moves from one edge tend to revert toward the middle. Oscillators such as RSI or Stochastic have value here because overbought and oversold readings occur repeatedly. Two trading styles exist: fade the extremes (buy near support, sell near resistance) with tight stops placed just beyond the range, or wait for a breakout and trade the expansion. Edge trades get whipsawed near the boundaries because stops cluster there.

**Trend.** Price makes a clear sequence of HH/HL (up) or LH/LL (down), often with higher volume in the direction of the trend and shallower pullbacks that hold structure. One side has control and participants add on pullbacks. The strategy is to trade with the trend using pullbacks to structure or breaks of structure, and to avoid counter-trend trades unless a clear reversal setup (a market structure shift, exhaustion or a key level) exists. Stops belong beyond structure (below the HL in an uptrend), not so tight that normal pullbacks hit them.

**Transition: the breakout.** The first move out of a range is frequently tested: price returns to the broken boundary (the retest) and either holds, confirming expansion, or falls back inside, revealing a false breakout. Many breakouts fail, so confirmation matters: a close beyond the boundary, expanded volume, or a successful retest. A practical yardstick for the move to expect is the range height projected from the breakout point.

**Measuring the regime.** Simple, mechanical proxies include net displacement versus total path (efficiency ratio), ATR relative to its long-run average, and the slope and ordering of moving averages. The efficiency ratio ER = |P_t − P_{t−n}| / Σ|P_i − P_{i−1}| is near 1 in a clean trend and near 0 in a choppy range.

| | Range (Consolidation) | Trend (Expansion) |
|---|---|---|
| Structure | No clear HH/HL or LH/LL | Clear HH/HL or LH/LL |
| Strategy | Fade extremes or wait for breakout | Follow trend, buy dips or sell rallies |
| Indicators | Oscillators (RSI, Stochastic) | Moving averages, trendlines, structure |
| Main risk | Breakout stops out the fades | False breakouts, late entries |
| Stop placement | Beyond the range boundary | Beyond structure (last HL or LH) |

## 3. Worked Numerical / Trace Example

A stock has oscillated between support 50.00 and resistance 55.00 for 20 sessions. Range height = 55 − 50 = 5.00. Account 50,000, risk 1% = 500.

**Fade at support.** Buy at 50.40 after a bullish candle, stop 49.60 (0.40 below support). Risk per share 0.80, size = 500 / 0.80 = 625 shares. Target the middle at 52.50 (reward 2.10, R:R = 2.625) or the top at 54.60 (reward 4.20, R:R = 5.25).

**Breakout.** Price closes at 55.60 on 1.8x average volume. Breakout entry on a close above 55 at 55.60, stop back inside the range at 54.40 (below the retest zone). Risk 1.20, size = 500 / 1.20 = 416 shares (416.7 rounded down). Projected target = 55.00 + 5.00 = 60.00, reward 4.40, R:R = 3.67.

**Retest alternative.** Wait for a pullback to 55.10, entry on a bullish candle at 55.40, stop 54.60. Risk 0.80, size 625 shares, reward to 60.00 is 4.60, so R:R = 5.75. You gave up part of the move and risk missing the trade if no retest comes, but each share risks less and the stop is better supported.

**False breakout.** If the close at 55.60 reverses and price closes back at 54.20, the breakout failed. The breakout trade loses about 1R. The fade trader who sold the "failure" at 54.20 with a stop at 55.80 risks 1.60 for a target of 50.00, a reward of 4.20 (R:R = 2.6). A failed breakout is itself a signal, which is why traders watch closes back inside.

## 4. Minimal Code / Config / Execution Pattern

```python
import numpy as np
import pandas as pd


def efficiency_ratio(close: pd.Series, n: int = 20) -> pd.Series:
    net = (close - close.shift(n)).abs()
    path = close.diff().abs().rolling(n).sum()
    return net / path


def regime(close: pd.Series, n: int = 20, thresh: float = 0.35) -> pd.Series:
    er = efficiency_ratio(close, n)
    # use only information available at the prior bar
    return pd.Series(np.where(er.shift(1) >= thresh, "trend", "range"), index=close.index)


def range_breakout_levels(df: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["upper"] = df["high"].rolling(n).max().shift(1)
    out["lower"] = df["low"].rolling(n).min().shift(1)
    out["height"] = out["upper"] - out["lower"]
    out["long_trigger"] = df["close"] > out["upper"]
    out["short_trigger"] = df["close"] < out["lower"]
    return out
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Trend strategy in a range | Dip buys keep failing, tiny gains and large losses | Regime misread | Classify first; use efficiency ratio or structure as filter |
| Range fade into breakout | One large loss wipes out many small wins | Fade stop too tight or absent | Stop beyond boundary; exit on close beyond |
| Chasing the breakout | Entry far from level, stop far away | FOMO on the first candle | Wait for close or retest; reduce size on first entry |
| Stops too tight in trend | Normal pullbacks hit the stop | Stop inside noise | Stop beyond structure; size down instead |
| Timeframe confusion | Range on 5m inside a daily trend | Single-frame reading | Use higher timeframe for bias, lower for entry |

**What breaks first in practice:** regime recognition lags. By the time a range is obviously a range, it is often about to break, and by the time a trend is obvious, a pullback is due. Expect to be wrong on the transitions and size accordingly, because those are exactly the moments where fades and trend entries get hurt together.

## 6. Interview Angles

### [Easy] How do you tell a range from a trend?

A trend has a consistent HH/HL or LH/LL sequence with shallow pullbacks that hold structure; a range has price bouncing between bounded support and resistance with no sequence. I confirm with a mechanical measure such as the efficiency ratio or ATR relative to its average.

**Cross-questions to expect:** What timeframe? What if the higher timeframe disagrees? How long must a range last to count?

**Trap:** Deciding by the last few candles only.

### [Medium] A mean-reversion book has been profitable for months and then loses 8% in two weeks. What happened?

A likely explanation is a regime change: a range broke into a trend and fades kept buying or selling into the move. I would check whether the losses came from a small number of trades against a clear structure break, whether the stop was beyond the boundary and whether position size was increased as the position averaged against the move. The fix is a regime filter and a hard stop on closes beyond the boundary.

**Cross-questions to expect:** How do you decide it is a regime shift versus bad luck? Would you stop trading the book?

**Trap:** Averaging down into the move.

### [Hard] Range 50 to 55, you trade the retest breakout at 55.40 with stop 54.60, target 60. Sizing 500 risk. What hit rate breaks even, and what if 40% of such breakouts fail outright?

Risk 0.80, reward 4.60, R = 5.75. Break-even hit rate = 1 / (1 + 5.75) = 14.8%. If 40% fail outright at −1R and 60% succeed (even partially), the expectancy is strongly positive if winners reach target, but realistically many partial exits occur around 2R: 0.6 × 2 − 0.4 × 1 = +0.8R. Position size is 500 / 0.80 = 625 shares. The main caution is that the assumed distribution must be measured on your own sample.

**Cross-questions to expect:** How would you test that? What if the retest never comes?

**Trap:** Assuming every winner reaches the full measured move.

## 7. Takeaways & Connections

- Strategies are regime-dependent; classify before trading.
- Ranges favor fades and oscillators; trends favor pullback entries and structure stops.
- A range stores orders that fuel the breakout; many breakouts fail, so require a close or retest.
- A failed breakout (close back inside) is a signal in its own right.
- Use the higher timeframe for bias and the lower for entry.

**Connections:** [Support and Resistance](02-support-and-resistance.md) | [Trend and Market Structure](01-trend-and-market-structure.md) | [Market Structure Shift](05-market-structure-shift.md) | [Pattern Psychology and Breakouts](../04-chart-patterns/01-pattern-psychology-and-breakouts.md) | [Mean Reversion](../07-trading-strategies/03-mean-reversion.md) | [Breakout Strategies](../07-trading-strategies/02-breakout-strategies.md)
