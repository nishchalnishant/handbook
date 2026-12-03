---
module: "Trading / Technical Indicators"
topic: "Momentum Indicators"
subtopic: "Wilder RSI, MACD 12/26/9, Stochastic %K/%D, CCI, rate of change; overbought and oversold, divergence, regime dependence"
prerequisites: ["01-trend-indicators.md"]
difficulty: "intermediate"
tags: ["indicators", "rsi", "macd", "stochastic", "cci", "divergence", "momentum"]
status: "unread"
---

# Momentum Indicators

```mermaid
flowchart TD
    A["Price series"] --> B["Measure speed of change"]
    B --> C["RSI (0 to 100)"]
    B --> D["MACD (EMA12 - EMA26, signal 9)"]
    B --> E["Stochastic (position in n-bar range)"]
    B --> F["CCI (unbounded deviation)"]
    B --> G["Momentum / ROC"]
    C --> H{"Regime"}
    E --> H
    H -->|"Range"| I["Fade extremes"]
    H -->|"Trend"| J["Buy dips, watch divergence"]
```

## 1. The Problem & Intuition

Price direction tells you where the market is going. It does not tell you how hard it is going there. A stock that has risen eight days in a row, each day by a smaller amount, is still rising, but the rate of change is fading, and that is often visible before the direction changes. Momentum indicators quantify **speed**: how much of recent movement was up versus down, where the close sits within the recent range, and how far price is from its own average.

Two uses follow. First, in a **range**, extremes of speed mean price has stretched and is likely to snap back, which gives overbought and oversold signals. Second, in a **trend**, the same indicator can sit at an "extreme" for weeks because strong trends are exactly that: persistent one-sided pressure. Selling an RSI of 75 in a strong uptrend is the classic mistake. The correct reading changes with the regime, and so the indicator is useful mainly for pullback timing in trends and for divergence warnings, where price makes a new extreme but speed does not.

The central discipline: an oscillator output is context-free until you know whether the market is ranging or trending, which is why [Range vs Trend](../02-price-action/04-range-vs-trend.md) comes first.

## 2. First-Principles Mechanics

### RSI (Wilder)

Over n periods (n = 14), separate each bar's change in close into a gain (if positive) or a loss (absolute value if negative). Wilder's smoothing is applied to each:

- First average gain = simple mean of the first n gains; first average loss likewise.
- Thereafter: AvgGain_t = (AvgGain_{t-1} x (n - 1) + Gain_t) / n, and the same for AvgLoss.
- RS = AvgGain / AvgLoss.
- RSI = 100 - 100 / (1 + RS), which is algebraically 100 x AvgGain / (AvgGain + AvgLoss).

Wilder's smoothing is an EMA with alpha = 1 / n (not 2 / (n + 1)), so n = 14 corresponds to an alpha of 1/14 = 0.0714, equivalent to a standard EMA of length 27. RSI is bounded 0 to 100. Conventional zones: above 70 overbought, below 30 oversold. In an uptrend RSI tends to oscillate between about 40 and 80, so 40 to 50 marks a healthy pullback and 70 is not a sell signal; in a downtrend the band shifts to roughly 20 to 60.

**Divergence:** price makes a higher high while RSI makes a lower high (bearish), or price makes a lower low while RSI makes a higher low (bullish). It signals that the new extreme was achieved with less force. It is a warning, not a trigger, and often needs structure confirmation such as a break of a swing level, see [Market Structure Shift](../02-price-action/05-market-structure-shift.md).

### MACD

- MACD line = EMA(12) - EMA(26) of close (alphas 2/13 and 2/27).
- Signal line = EMA(9) of the MACD line (alpha 0.2).
- Histogram = MACD - Signal.

MACD is positive when the fast average is above the slow one, so its sign mirrors a moving-average crossover, and the histogram is a derivative-like measure of whether the gap is widening or shrinking. Signals: MACD crossing above the signal line is bullish, below is bearish; the zero-line cross is a trend-direction change; histogram shrinking toward zero warns that the trend's acceleration is fading before the cross; divergence between price and MACD works as for RSI. It is a trend-and-momentum hybrid: good in trends on higher timeframes and prone to repeated false crossovers in a range. MACD is not bounded, so absolute values are not comparable across instruments; compare to its own history.

### Stochastic oscillator

%K = 100 x (Close - LowestLow_n) / (HighestHigh_n - LowestLow_n), with n = 14, and %D = 3-bar SMA of %K. It measures where the close sits within the recent range, so it hits 100 when the close equals the n-bar high and 0 at the n-bar low. Above 80 is overbought, below 20 oversold; a %K cross over %D, particularly in the extreme zone, is the signal. It is the most sensitive of the group: good for short-term reversals in ranges, noisy and prone to sticking at extremes in strong trends, where it can be useful instead for pullback entries (a cross up from below 20 in an uptrend).

### CCI

CCI = (TP - SMA(TP)) / (0.015 x MeanDeviation), where TP is the typical price (High + Low + Close) / 3 (many references say "price"; typical price is standard), SMA and mean absolute deviation are over n bars (n = 20). The constant 0.015 scales readings so that most values fall between -100 and +100. It is unbounded. Readings above +100 are overbought, below -100 oversold, with +/-200 for strong moves; some use CCI above 0 as a trend filter. It shares the strengths and pitfalls of RSI and stochastic.

### Momentum and rate of change

Momentum = Close_t - Close_{t-n}, or the ratio form (Close_t / Close_{t-n}) x 100 (ROC is the percentage version). A zero cross signals a change in direction of n-bar change, and divergence applies. It has no natural overbought level unless normalized by its own history, and it is simple, lagging, and best as trend confirmation.

### Comparison

| Indicator | Range | Main signal | Best regime | Weakness |
|---|---|---|---|---|
| RSI(14) | 0 to 100 | 70 and 30 in ranges; 40 to 50 dips in uptrends; divergence | Range for fades, trend for dips | Misleading extremes in trends |
| MACD (12, 26, 9) | Unbounded | Signal cross, zero line, histogram, divergence | Trending | Whipsaw in ranges |
| Stochastic (14, 3) | 0 to 100 | 80 and 20 with %K/%D cross | Range | Noisy; sticks in trends |
| CCI(20) | Unbounded | +/-100 or +/-200, divergence | Range | Same as above |
| Momentum / ROC | Unbounded | Zero cross, divergence | Trend confirmation | Lag; no fixed levels |

## 3. Worked Numerical / Trace Example

**Wilder RSI update.** Suppose after the initial seed the average gain is 0.60 and the average loss is 0.40 (n = 14).

- RS = 0.60 / 0.40 = 1.5; RSI = 100 - 100 / 2.5 = 60.
- Next bar closes up 1.00, so gain = 1.00 and loss = 0.
- AvgGain = (0.60 x 13 + 1.00) / 14 = 8.80 / 14 = 0.62857.
- AvgLoss = (0.40 x 13 + 0) / 14 = 5.20 / 14 = 0.37143.
- RS = 0.62857 / 0.37143 = 1.6923; RSI = 100 - 100 / 2.6923 = 62.86.

Check by the second form: 100 x 0.62857 / (0.62857 + 0.37143) = 62.86. Note how a full-size gain moved RSI by only about 2.9 points: Wilder smoothing is slow, which is the price of stability.

**MACD update.** Suppose EMA(12) = 102.4 and EMA(26) = 101.1, so MACD = 1.3, and the signal line = 1.0 (histogram +0.3). Next bar MACD falls to 1.1. Signal = 0.2 x 1.1 + 0.8 x 1.0 = 1.02. Histogram = 1.1 - 1.02 = +0.08. MACD is still above the signal, but the histogram shrank from 0.30 to 0.08, so momentum is fading even though no cross has happened.

**Stochastic.** 14-bar high 120, low 100, close 115: %K = 100 x (115 - 100) / (120 - 100) = 75. With %K values 75, 60, 90 over the last three bars, %D = (75 + 60 + 90) / 3 = 75.

**CCI.** TP = 105, SMA(TP) = 100, mean deviation = 2.5. CCI = (105 - 100) / (0.015 x 2.5) = 5 / 0.0375 = 133.3, which is above +100.

**Divergence example.** A stock makes a high of 150 with RSI 78, pulls back, then makes a higher high at 155 with RSI 69. Price is up 3.3 percent from 150 to 155 (5 / 150), yet RSI is 9 points lower: the new high came on weaker buying. Reaction: tighten stops or reduce size, then wait for a close below the intervening swing low to act on it.

## 4. Minimal Code / Config / Execution Pattern

```python
import pandas as pd


def rsi_wilder(close: pd.Series, n: int = 14) -> pd.Series:
    """Wilder RSI: SMA seed over the first n changes, then alpha = 1/n smoothing."""
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = pd.Series(index=close.index, dtype="float64")
    avg_loss = pd.Series(index=close.index, dtype="float64")
    avg_gain.iloc[n] = gain.iloc[1:n + 1].mean()
    avg_loss.iloc[n] = loss.iloc[1:n + 1].mean()
    for i in range(n + 1, len(close)):
        avg_gain.iloc[i] = (avg_gain.iloc[i - 1] * (n - 1) + gain.iloc[i]) / n
        avg_loss.iloc[i] = (avg_loss.iloc[i - 1] * (n - 1) + loss.iloc[i]) / n
    return 100 * avg_gain / (avg_gain + avg_loss)


def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    ema_f = close.ewm(span=fast, adjust=False).mean()  # alpha = 2/(fast+1)
    ema_s = close.ewm(span=slow, adjust=False).mean()
    line = ema_f - ema_s
    sig = line.ewm(span=signal, adjust=False).mean()
    return pd.DataFrame({"macd": line, "signal": sig, "hist": line - sig})


def stochastic(df: pd.DataFrame, n: int = 14, d: int = 3) -> pd.DataFrame:
    ll = df["low"].rolling(n).min()
    hh = df["high"].rolling(n).max()
    k = 100 * (df["close"] - ll) / (hh - ll)
    return pd.DataFrame({"k": k, "d": k.rolling(d).mean()})


def cci(df: pd.DataFrame, n: int = 20) -> pd.Series:
    tp = (df["high"] + df["low"] + df["close"]) / 3
    ma = tp.rolling(n).mean()
    md = tp.rolling(n).apply(lambda x: (x - x.mean()).abs().mean(), raw=False)
    return (tp - ma) / (0.015 * md)


def roc(close: pd.Series, n: int = 10) -> pd.Series:
    return 100 * (close / close.shift(n) - 1)


def rsi_dip_long(close: pd.Series) -> pd.Series:
    """Buy RSI < 40 pullbacks only while price is above its 200 SMA; decided on yesterday's data."""
    cond = (rsi_wilder(close) < 40) & (close > close.rolling(200).mean())
    return cond.astype(int).shift(1).fillna(0)
```

`ewm(span=n, adjust=False)` uses alpha = 2/(n+1) but seeds from the first observation rather than an SMA, so the first few dozen values differ slightly from platforms that seed with an SMA; they converge after roughly three times the period.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Selling "overbought" in a trend | Repeated shorts stopped out as price grinds up | RSI above 70 is normal in strong uptrends | Use RSI for dips (40 to 50) and divergence only in trends |
| Divergence acted on alone | Trend continues for weeks after the signal | Divergence is a warning, not a timing tool | Require a structure break or a confirming candle |
| MACD crossover whipsaw | Many tiny losing crosses | Fast and slow EMAs converge in ranges | Filter by trend or use the zero line on higher timeframes |
| Stochastic stuck at 100 | Early shorts in a breakout | Close stays at the top of the range in a strong move | Use only after trend regime check |
| Different RSI numbers across platforms | Reading of 68 vs 71 | Seed method and smoothing (Wilder vs simple) differ | Fix one implementation and state it |
| Redundant stacking | Three oscillators say the same thing | They are all functions of recent closes | Pick one momentum indicator plus one trend filter |

**What breaks first in practice:** regime recognition. Almost every oscillator losing streak is the same story: a mean-reversion rule was applied during a trend, or a trend rule during a range. The indicator itself rarely fails; the user's assumption about the market's mode does. Several oscillators agreeing is not independent confirmation, because all are transformations of the same price series.

## 6. Interview Angles

### [Easy] What does RSI measure, and why is "RSI above 70 means sell" wrong?

RSI compares smoothed average gains with smoothed average losses over n bars, scaled to 0 to 100, so it measures the share of recent movement that was upward. Above 70 only means recent gains dominated. In a strong trend, that dominance persists for a long time, so shorting it fights the trend. It is better used for pullback timing (RSI back to 40 to 50 in an uptrend) and for divergence.

**Cross-questions to expect:** What smoothing does Wilder use? (alpha = 1/n.) How does the range change in a downtrend? (Roughly 20 to 60.)

**Trap:** Quoting the formula without the smoothing step, or treating 70 and 30 as hard rules.

### [Medium] How does the MACD histogram help before a crossover happens?

The histogram is MACD minus its signal line, so it measures whether the gap between them is growing or shrinking. When MACD is above signal and the histogram is declining, momentum is fading even though no cross has printed. For instance, MACD 1.3 and signal 1.0 gives a histogram of 0.30; a drop in MACD to 1.1 gives a signal of 1.02 and a histogram of 0.08. That is an early warning to tighten stops or reduce size, not a short signal by itself, because the trend can reaccelerate.

**Cross-questions to expect:** Why is the signal line slower than MACD? (It is an EMA of MACD.) What timeframe is best? (Higher timeframes, with fewer false crosses.)

**Trap:** Treating a histogram turning down as a sell signal in an intact trend.

### [Hard] You see a bearish RSI divergence on the daily chart of a stock in a strong uptrend. Price: 150 with RSI 78, then 155 with RSI 69. Design the risk response and say what evidence would invalidate it.

Divergence says the second high had weaker buying but the structure is still up, so I would not short. I would (a) take partial profits on longs or raise the trailing stop to the last higher low, (b) define the trigger for a bearish view as a daily close below the swing low between the two highs, and (c) invalidate the warning if price closes above 155 with RSI above 69 and expanding volume, since a new momentum high resets the story. Expectancy-wise, divergence is a low-hit-rate signal on its own; many instances precede only a pullback, not a reversal. Test it: count how often a break of the intervening low followed within 10 bars, and compare to the base rate of such breaks without divergence.

**Cross-questions to expect:** What timeframe? (Higher is more reliable.) Hidden divergence? (Price higher low, indicator lower low, which signals trend continuation.)

**Trap:** Shorting at the divergence with a stop above the high and no structure break.

## 7. Takeaways & Connections

- Momentum indicators measure speed, not direction; their meaning depends on regime.
- Wilder RSI uses alpha = 1/n; MACD is EMA(12) - EMA(26) with an EMA(9) signal; stochastic locates the close within the n-bar range; CCI divides deviation by 0.015 x mean deviation.
- In ranges, fade extremes; in trends, buy dips and treat divergence as a warning that needs structure confirmation.
- Oscillators stacked together are the same signal repeated; pick one momentum indicator and one trend filter.
- Always fix the implementation (seed, smoothing) so numbers are reproducible.

**Connections:** [Trend Indicators](01-trend-indicators.md) | [Volatility Indicators](03-volatility-indicators.md) | [Mean Reversion](../07-trading-strategies/03-mean-reversion.md) | [Market Structure Shift](../02-price-action/05-market-structure-shift.md) | [Module README](README.md)
