---
module: "Trading / Technical Indicators"
topic: "Trend Indicators"
subtopic: "SMA, EMA (alpha = 2/(n+1)), session VWAP, Ichimoku Kinko Hyo, Parabolic SAR: formulas, lag, signals and failure in ranges"
prerequisites: ["../02-price-action/03-dynamic-support-resistance-and-trendlines.md"]
difficulty: "intermediate"
tags: ["indicators", "moving-average", "ema", "vwap", "ichimoku", "parabolic-sar"]
status: "unread"
---

# Trend Indicators

```mermaid
flowchart TD
    A["Raw price (noisy)"] --> B["Smooth it"]
    B --> C["SMA or EMA (direction, crossovers)"]
    B --> D["VWAP (volume-weighted fair price)"]
    B --> E["Ichimoku (five lines, cloud)"]
    B --> F["Parabolic SAR (trailing stop dots)"]
    C --> G{"Market trending?"}
    D --> G
    E --> G
    F --> G
    G -->|"Yes"| H["Use as filter, support or exit"]
    G -->|"No (range)"| I["Whipsaw: stand aside"]
```

## 1. The Problem & Intuition

Price bars are jagged. A stock that is "obviously" in an uptrend still has red days, long wicks and sudden gaps, and the eye will happily argue itself into a reversal on any single red bar. A trend indicator solves this by averaging away noise so that direction becomes a single line or a single side-of-line decision: price is above it or below it.

The price of that smoothness is **lag**. Anything computed from past prices can only confirm what has already happened. A 200-bar simple average reflects, on average, price from about 100 bars ago in a steady trend. So trend indicators are tools for answering "what is the prevailing direction, and where is a dynamic reference level?" and are weak at "where will price turn?" They shine in sustained trends, where being on the right side of a slow average keeps you out of countertrend trades, and they fail in sideways ranges, where price crosses the line again and again and every cross is a small loss. That whipsaw cost is the central tradeoff of the whole category, and it is why [Range vs Trend](../02-price-action/04-range-vs-trend.md) should be decided before any average is consulted.

## 2. First-Principles Mechanics

### Simple and exponential moving averages

The **simple moving average** over n bars is the arithmetic mean of the last n closes: SMA = (P1 + P2 + ... + Pn) / n. Every bar in the window has weight 1/n, and a bar that leaves the window disappears abruptly, which creates small jumps in the line when a large old bar drops out.

The **exponential moving average** applies a smoothing factor alpha = 2 / (n + 1) and updates recursively: EMA_today = alpha x Price_today + (1 - alpha) x EMA_yesterday. Weights decay geometrically into the past and never reach exactly zero. The usual seed is the SMA of the first n bars. For common periods: n = 9 gives alpha = 0.2; n = 20 gives 2/21 = 0.0952; n = 50 gives 2/51 = 0.0392; n = 200 gives 2/201 = 0.00995.

Both averages have the same average lag in a steady trend, (n - 1) / 2 bars; the difference is how they treat the past. The EMA puts a larger share of its weight on the most recent bars (for n = 20, alpha is 9.5 percent on the latest bar versus 5 percent for the SMA), so it turns sooner after a real change, and it is also noisier because it responds to one outlier bar more strongly. Typical use: EMA for 9, 20, 50 where responsiveness matters; SMA at 50 and 200 for widely watched institutional reference levels, since many participants watch exactly those lines, which makes them self-fulfilling support and resistance.

Signals: price above the average is a bullish bias, below is bearish. A **crossover** (fast average above slow average) marks a trend change, with the classic 50/200 pair called a golden cross when 50 rises above 200 and a death cross when it falls below. The average is also a **dynamic support or resistance** line in trends, and pullbacks to a rising 20 or 50 EMA are common continuation entries. For how this relates to drawn trendlines see [Dynamic Support, Resistance and Trendlines](../02-price-action/03-dynamic-support-resistance-and-trendlines.md).

### VWAP

The **volume-weighted average price** is VWAP = sum(Price x Volume) / sum(Volume), accumulated from the session open, where Price is typically the typical price (High + Low + Close) / 3 of each bar, or the trade price on tick data. It resets each session. It answers a different question than an average of closes: where did the volume, the actual money, change hands? Institutions benchmark execution against VWAP, so buying below it and selling above it is "good execution", and the line acts as an intraday fair-value magnet. Price above VWAP is a bullish intraday bias, below is bearish; pullbacks to VWAP in a trend are entry points, and stretched distance from VWAP in a range is a mean-reversion setup. It is meaningful mainly intraday in liquid instruments. The multi-day variant, anchored VWAP, is covered in [Volume Indicators](04-volume-indicators.md).

### Ichimoku Kinko Hyo

Ichimoku packs five lines into one system:

| Line | Formula | Role |
|---|---|---|
| Tenkan-sen (conversion) | (9-bar high + 9-bar low) / 2 | Fast equilibrium |
| Kijun-sen (base) | (26-bar high + 26-bar low) / 2 | Slow equilibrium; pullback level |
| Senkou Span A | (Tenkan + Kijun) / 2, plotted 26 bars forward | Cloud edge |
| Senkou Span B | (52-bar high + 52-bar low) / 2, plotted 26 bars forward | Cloud edge |
| Chikou Span | Close, plotted 26 bars back | Confirmation versus past price |

The area between Span A and Span B is the **cloud (kumo)**. Price above the cloud is bullish, below is bearish, inside is neutral or transitional, and the cloud acts as support or resistance with its thickness indicating strength. A trend entry is a pullback to the Kijun or the cloud edge in the trend's direction. The Chikou Span above the price from 26 bars ago is bullish confirmation. Ichimoku is a multi-factor trend system, best on medium and higher timeframes (originally daily charts), and its weakness is complexity and lag, since its shortest lookback is already 9 bars.

### Parabolic SAR

The **stop-and-reverse** indicator plots dots below price in an uptrend and above it in a downtrend. The dot trails price and is updated iteratively: SAR_next = SAR + AF x (EP - SAR), where EP is the extreme point (highest high in an uptrend, lowest low in a downtrend) and AF is the acceleration factor. AF starts at 0.02, increases by 0.02 each time a new EP is made, and is capped at 0.20. When price crosses the dot, the position flips: the SAR jumps to the prior EP and AF resets to 0.02. The effect is a trailing stop that tightens as a trend matures. It is excellent as an exit in strong, smooth trends and terrible in a choppy range, where it flips constantly.

### Comparison

| Indicator | Measures | Best conditions | Weakness |
|---|---|---|---|
| SMA | Equal-weight average price | Longer-term trend filter, widely watched levels | Slow; jumps when old bars drop out |
| EMA | Recency-weighted average | Faster trend and crossovers | Noisier, more false crosses |
| VWAP | Volume-weighted fair price | Intraday, liquid markets | Resets each session |
| Ichimoku | Trend, momentum, support and resistance | Trending, daily or higher | Complex, slow |
| Parabolic SAR | Trailing stop | Strong smooth trends | Constant flips in a range |

## 3. Worked Numerical / Trace Example

**EMA by hand.** Take n = 3, so alpha = 2 / 4 = 0.5. Closes: 10, 11, 12, 13, 12, 14.

1. Seed: SMA of the first three closes = (10 + 11 + 12) / 3 = 11.
2. Bar 4 (close 13): EMA = 0.5 x 13 + 0.5 x 11 = 12.
3. Bar 5 (close 12): EMA = 0.5 x 12 + 0.5 x 12 = 12.
4. Bar 6 (close 14): EMA = 0.5 x 14 + 0.5 x 12 = 13.

The EMA tracks price but sits below it in the rise, which is lag made visible. Note that the pull-down on bar 5 was damped: price dropped by 1 and the EMA did not move.

**VWAP.** Three bars with price and volume: (100, 1000), (101, 3000), (99, 2000).

- Sum of price x volume = 100 x 1000 + 101 x 3000 + 99 x 2000 = 100,000 + 303,000 + 198,000 = 601,000.
- Sum of volume = 6,000.
- VWAP = 601,000 / 6,000 = 100.17.

The simple average of the three prices is 100.00, but heavier volume traded at 101, so VWAP is higher.

**Ichimoku.** 9-bar high 112, low 100: Tenkan = 106. 26-bar high 118, low 98: Kijun = 108. Span A = (106 + 108) / 2 = 107, plotted 26 bars ahead. Tenkan below Kijun means short-term momentum is weaker than the base.

**Parabolic SAR step.** In an uptrend with SAR = 95, EP = 100, AF = 0.02: next SAR = 95 + 0.02 x (100 - 95) = 95.10. If a new high of 102 is then made, AF becomes 0.04 and EP = 102, so the next SAR = 95.10 + 0.04 x (102 - 95.10) = 95.376.

**Whipsaw cost.** A 20/50 EMA crossover system in a 3 percent range gives, say, 8 crosses over 40 bars. If each cross loses 0.6 percent after costs, the loss is 4.8 percent with no trend to pay for it. In a clean 15 percent trend, a single cross entry may capture about 10 percent after lag. The arithmetic is the justification for a regime filter.

## 4. Minimal Code / Config / Execution Pattern

```python
import pandas as pd


def sma(close: pd.Series, n: int) -> pd.Series:
    return close.rolling(n).mean()


def ema(close: pd.Series, n: int) -> pd.Series:
    """alpha = 2/(n+1); seeded with the SMA of the first n closes."""
    alpha = 2.0 / (n + 1)
    out = pd.Series(index=close.index, dtype="float64")
    if len(close) < n:
        return out
    out.iloc[n - 1] = close.iloc[:n].mean()
    for i in range(n, len(close)):
        out.iloc[i] = alpha * close.iloc[i] + (1 - alpha) * out.iloc[i - 1]
    return out


def session_vwap(df: pd.DataFrame) -> pd.Series:
    """Cumulative VWAP from the first row (call per session). Needs high, low, close, volume."""
    tp = (df["high"] + df["low"] + df["close"]) / 3
    return (tp * df["volume"]).cumsum() / df["volume"].cumsum()


def ema_cross_positions(close: pd.Series, fast: int = 20, slow: int = 50) -> pd.Series:
    """Long when fast EMA > slow EMA, decided on the previous bar's close (no lookahead)."""
    signal = (ema(close, fast) > ema(close, slow)).astype(int)
    return signal.shift(1).fillna(0)


def ichimoku_lines(df: pd.DataFrame) -> pd.DataFrame:
    hi, lo = df["high"], df["low"]
    tenkan = (hi.rolling(9).max() + lo.rolling(9).min()) / 2
    kijun = (hi.rolling(26).max() + lo.rolling(26).min()) / 2
    span_a = ((tenkan + kijun) / 2).shift(26)
    span_b = ((hi.rolling(52).max() + lo.rolling(52).min()) / 2).shift(26)
    chikou = df["close"].shift(-26)  # display only; never use as a trading input
    return pd.DataFrame({"tenkan": tenkan, "kijun": kijun, "span_a": span_a, "span_b": span_b, "chikou": chikou})


def sar_step(sar: float, ep: float, af: float) -> float:
    return sar + af * (ep - sar)


print(round(sar_step(95.0, 100.0, 0.02), 2))
```

The crossover positions are shifted by one bar so the signal known at yesterday's close earns today's return. The Chikou shift looks forward by design, so it is for plotting only.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Whipsaw in ranges | Repeated small losses on crosses | Averages assume persistence | Add a regime filter (slope, ADX-style trend strength, structure) |
| Late entries | Cross occurs well after the move began | Lag of about (n - 1) / 2 bars | Accept it, or use pullbacks to the average rather than crosses |
| EMA over-reaction | False crosses on one outlier bar | High weight on recent data | Lengthen the period or require a close beyond the line |
| VWAP on daily bars | Meaningless line | VWAP resets and is an intraday construct | Use anchored VWAP for multi-day work |
| Ichimoku overload | Contradictory signals from five lines | Too many components used at once | Use cloud side and Kijun only, on daily or higher |
| SAR flips in chop | Many tiny reversals | Trailing stop too tight for a range | Use only when trend is established; otherwise ATR-based trailing stops |

**What breaks first in practice:** the regime assumption. Every trend indicator silently assumes the market will keep trending. Backtests of single crossover rules usually look best on a handful of big trends and bleed in the long sideways stretches between them, so results are dominated by a few trades. Check that the edge does not depend on one or two outlier moves.

## 6. Interview Angles

### [Easy] Why does an EMA react faster than an SMA of the same length?

The EMA multiplies the newest price by alpha = 2 / (n + 1) and decays older weights geometrically, so recent bars carry more weight than in an SMA, where each bar has weight 1/n. For n = 20 the latest bar has a 9.5 percent weight in the EMA and 5 percent in the SMA. The EMA turns earlier after a change, but is also more affected by outliers.

**Cross-questions to expect:** Do they have different average lag? (In a steady trend both have average lag (n - 1) / 2 bars; the practical difference is in how the past is weighted.) Why use the SMA at all? (Widely watched levels and smoother behavior.)

**Trap:** Saying the EMA has no lag, or that it "predicts" price.

### [Medium] A momentum strategy uses a 50/200 SMA crossover and loses money for two years. What do you check?

First whether the market was ranging, where crossovers whipsaw; count the number of crosses and the average gain per cross. Second whether costs and slippage per round trip exceed the average trending gain. Third whether the result depends on the signal being applied without a one-bar shift. Then I would test a regime filter (trade only when the 200 SMA slope is positive and price is outside a band around it), a longer or more selective entry rule such as pullbacks, and a different asset set, because 50/200 on a single index produces very few independent trades. Finally I would evaluate on out-of-sample periods, in line with [Overfitting and Robustness](../10-backtesting-and-systematic-trading/02-overfitting-and-robustness.md).

**Cross-questions to expect:** Why is the number of trades relevant? (Statistical power.) Would you shorten the periods? (More signals but more whipsaw; test, don't assume.)

**Trap:** Optimizing the two lengths to fit the loss period, which just overfits.

### [Hard] A day trader buys at a VWAP pullback. Over the first three 5-minute bars, (price, volume) are (50.00, 20,000), (50.40, 50,000), (50.20, 30,000). A fourth bar trades at 50.10 on 10,000 shares. Where is VWAP after bar three, and is bar four a pullback to it?

After bar three, sum of price x volume = 50.00 x 20,000 + 50.40 x 50,000 + 50.20 x 30,000 = 1,000,000 + 2,520,000 + 1,506,000 = 5,026,000. Volume = 100,000. VWAP = 50.26. Including bar four: add 50.10 x 10,000 = 501,000, total 5,527,000 over 110,000 shares = 50.245. Price at 50.10 is below VWAP by about 0.145, so it is a pullback through VWAP, not to it. In a bullish setup the idea is to buy at or just above VWAP with a stop below, so this bar signals weakness rather than a clean entry unless it reclaims VWAP.

**Cross-questions to expect:** Why does VWAP move less late in the day? (Cumulative volume dilutes new bars.) What stop? (Below the swing low or about 1 ATR below VWAP.)

**Trap:** Using a simple average of bar prices instead of volume weights.

## 7. Takeaways & Connections

- Trend indicators smooth noise and trade lag for clarity; they confirm direction rather than predict turns.
- EMA alpha is 2 / (n + 1); SMA and EMA share the same average lag in a steady trend, the EMA just weights recent data more.
- VWAP is a volume-weighted, session-reset benchmark; anchored VWAP extends the idea to multi-day swings.
- Ichimoku and Parabolic SAR are systems built on the same persistence assumption and fail in ranges.
- Decide trend versus range first, keep signals one bar behind in tests, and use one or two indicators per category.

**Connections:** [Momentum Indicators](02-momentum-indicators.md) | [Volume Indicators](04-volume-indicators.md) | [Trend Following](../07-trading-strategies/01-trend-following.md) | [Range vs Trend](../02-price-action/04-range-vs-trend.md) | [Module README](README.md)
