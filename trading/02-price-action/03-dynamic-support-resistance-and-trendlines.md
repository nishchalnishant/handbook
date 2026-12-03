---
module: "Trading / Price Action"
topic: "Dynamic Support/Resistance and Trendlines"
subtopic: "Trendlines, channels, moving averages and VWAP as moving levels"
prerequisites: ["02-support-and-resistance.md"]
difficulty: "beginner"
tags: ["price-action", "trendline", "channel", "moving-average", "vwap", "dynamic-levels"]
status: "unread"
---

# Dynamic Support/Resistance and Trendlines

```mermaid
flowchart TD
    A["Trending market"] --> B["Trendline through swing lows"]
    A --> C["Parallel line through swing highs"]
    B --> D["Channel"]
    C --> D
    A --> E["EMA 20 / 50 / 200 and VWAP"]
    D --> F["Pullback entry at lower line"]
    E --> F
    F --> G["Trail stop under line or swing low"]
```

## 1. The Problem & Intuition

Horizontal support and resistance work well when price is oscillating. In a strong trend, though, price keeps making new highs and never returns to the old levels, so a horizontal line drawn at last month's low is irrelevant. The trader is left asking the same question as before (where do I buy a pullback, and where am I wrong?) with no static level to answer it.

**Dynamic** levels solve this by moving with time or with price. A rising trendline connects successive higher lows, so its price at any future bar is higher than today's. A moving average is the average of recent closes, so it follows the trend upward and acts as a floor when the trend is healthy. VWAP is the volume-weighted average price of the session and acts as a fair-value reference for intraday traders. The common idea is that in an orderly trend, pullbacks end at roughly the same *relationship* to the trend rather than at the same price, and buyers who know this place bids there.

The danger is the opposite of the horizontal case: because these lines can be drawn or tuned in many ways, it is easy to fit them to hindsight. A trendline that is redrawn after every wiggle predicts nothing.

## 2. First-Principles Mechanics

**Trendlines.** An **uptrend line** is drawn under successive higher lows; a **downtrend line** over successive lower highs. Two points define a line, but two points are only a hypothesis. A third touch that holds is the first real test, and more touches mean more participants recognize the line. A valid line is not over-curved and does not try to cut through every wick; draw it through swing points, use closes or bodies when wicks are erratic, and accept some noise. Entry logic is a pullback to the line with bullish confirmation. Exit logic is to trail a stop along the line (or under recent swing lows) and to reduce or exit on a close through it. A break of the line signals a *weakening* trend, not a reversal by itself; a reversal needs a structural change as described in [Market Structure Shift](05-market-structure-shift.md).

**Channels.** Draw a parallel line through the swing highs of an uptrend (or the swing lows of a downtrend) and you get a **channel**. Price tends to oscillate between the two lines. You can buy near the lower boundary, take profits near the upper one, or trade breakouts. A break above the upper line in an uptrend often means acceleration, while a break below the lower line suggests the trend is changing. The channel width is also a useful volatility measure for sizing targets.

**Moving averages and VWAP.** The 20, 50 and 200-period EMAs commonly serve as dynamic support in uptrends and resistance in downtrends; the faster the trend, the shorter the average that contains it. The EMA is a weighted smoothing of price, with weight α = 2/(N+1) on the latest close: EMA_t = α·P_t + (1 − α)·EMA_{t−1}. For N = 20, α = 2/21 ≈ 0.095. VWAP = Σ(price × volume) / Σ(volume) from the session open; price above VWAP implies buyers have paid up on average, so the intraday bias is bullish, and the reverse below. Moving averages are smoothed price, not magic: in a trending market they provide useful reference, in a choppy market they are crossed constantly and produce whipsaws. The detailed mathematics lives in [Trend Indicators](../05-indicators/01-trend-indicators.md).

| Tool | Construction | Best regime | Typical use | Weakness |
|---|---|---|---|---|
| Trendline | Line through 2+ swing lows (or highs) | Orderly trend | Pullback entry, trailing stop | Subjective, redrawn |
| Channel | Parallel to trendline through opposite swings | Trending with steady swings | Buy low, sell high within trend | Breaks when volatility changes |
| EMA 20 / 50 / 200 | Exponential smoothing | Trend | Dynamic support/resistance, bias | Lag, whipsaw in ranges |
| VWAP | Cumulative price × volume / volume | Intraday | Fair value, bias, mean reversion | Resets daily, thin early data |

## 3. Worked Numerical / Trace Example

An uptrend has two confirmed swing lows: 100 at bar 0 and 105 at bar 10. The slope is (105 − 100) / 10 = 0.50 per bar. The projected trendline value at bar 16 is 100 + 0.50 × 16 = 108.00. A third touch near that line would confirm it.

At bar 16 price dips to 108.20, the 20-EMA sits at 108.40 and a bullish candle closes at 108.60. The line and the EMA agree within a few ticks, which is a confluence zone.

1. Entry 108.60. Stop below the line, with a buffer: 107.60 (line at 108.00 minus a 0.40 buffer).
2. Risk per share = 108.60 − 107.60 = 1.00. With a 50,000 account risking 1% (500), size = 500 shares.
3. Channel: the parallel line through the swing high at 112 at bar 8 (line value at bar 8 is 104.00, offset 8.00) puts the upper line at 108.00 + 8.00 = 116.00 at bar 16. Channel target = 116.00, reward 7.40 per share, which is 7.4R.
4. Trail: each bar move the stop to the trendline minus 0.40. At bar 20 the line is 110.00, so the stop is 109.60, locking in 1.00 per share above entry.
5. Exit rule: a close below the trendline on a high-volume bar triggers exit, regardless of stop.

Two things to note. First, the confluence of line and EMA is not extra certainty; it simply makes more traders watch the same level. Second, the stop trails in the direction of the trade only, never against it.

## 4. Minimal Code / Config / Execution Pattern

```python
import pandas as pd


def trendline_value(x0, y0, x1, y1, x):
    slope = (y1 - y0) / (x1 - x0)
    return y0 + slope * (x - x0)


def ema_pullback_signal(df: pd.DataFrame, span: int = 20) -> pd.Series:
    """Long signal when previous bar touched the EMA and closed above it.
    All inputs shifted by one bar so the signal uses only past data."""
    ema = df["close"].ewm(span=span, adjust=False).mean()
    touched = (df["low"] <= ema) & (df["close"] > ema)
    return touched.shift(1).fillna(False)


def vwap(df: pd.DataFrame) -> pd.Series:
    pv = (df["close"] * df["volume"]).cumsum()
    return pv / df["volume"].cumsum()


if __name__ == "__main__":
    print(trendline_value(0, 100, 10, 105, 16))  # 108.0
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Constant redrawing | Line always fits the latest wiggle | Fitting to hindsight | Anchor to clear swing points and keep the line until it breaks on a close |
| MA whipsaw | Repeated small losses at the EMA | Using MAs in a range | Check regime first (see Range vs Trend) |
| Steep line breaks | Parabolic trendline gives false reversal calls | Unsustainable slope | Redraw at a flatter angle only after a new swing, not before |
| Stop at the line | Stopped by a probe then trend resumes | Everyone's stop is at the line | Buffer below the line or use a close-based exit |
| Wrong VWAP use | Fading VWAP in a trend day | Treating VWAP as only mean reversion | Trade with VWAP when price holds above or below it with volume |

**What breaks first in practice:** the line is drawn to justify a position already held. Draw it before the entry, from confirmed swings, and write down what a break means. Dynamic levels hold repeatedly in strong trends and break in weak ones, so the stop is always required.

## 6. Interview Angles

### [Easy] How many touches make a valid trendline, and what does a break mean?

Two points draw it and a third that holds validates it. More touches mean more participants watch it. A close through the line signals a weakening trend, which calls for reducing or tightening, not automatically reversing.

**Cross-questions to expect:** Wicks or bodies? What if the line is very steep? What distinguishes a break from a probe?

**Trap:** Calling a line break a trend reversal without a structure change.

### [Medium] You are long a strong trend and price pulls back to the 20-EMA. Another trader says the EMA is magic. How do you respond?

The EMA is smoothed price. It acts as support in a strong trend because pullbacks there coincide with lower-risk entries and because many traders watch it, but in a range it is crossed back and forth. I would confirm the regime (rising structure, shallow pullbacks), require a bullish close at the average, and stop below the swing low rather than just under the EMA.

**Cross-questions to expect:** Why 20 and not 21? What changes on a weekly chart?

**Trap:** Treating a moving average as a causal force.

### [Hard] A trend line has slope 0.50 per bar from 100 at bar 0. You are long 500 shares from 108.60 with a trailing stop 0.40 below the line. What is the stop at bar 24, and what is open profit if price is 114.00?

Line at bar 24 = 100 + 0.50 × 24 = 112.00, so the stop is 111.60. Open profit at 114.00 is (114.00 − 108.60) × 500 = 2,700. If stopped at 111.60, locked profit is (111.60 − 108.60) × 500 = 1,500, which is 3R against an initial risk of 500.

**Cross-questions to expect:** What if volatility doubles and the buffer is too small? How do you choose between trailing the line and trailing swing lows?

**Trap:** Forgetting that the line keeps rising, so a static stop gives back profit.

## 7. Takeaways & Connections

- Dynamic levels give trending markets a reference that horizontal levels cannot.
- Draw trendlines through confirmed swings; the third touch validates, and a break signals weakening only.
- Channels add a profit target and a volatility measure.
- EMAs and VWAP are smoothed or volume-weighted price: informative in trends, noisy in ranges.
- Always stop beyond the line with a buffer and trail in the direction of the trade.

**Connections:** [Support and Resistance](02-support-and-resistance.md) | [Trend and Market Structure](01-trend-and-market-structure.md) | [Trend Indicators](../05-indicators/01-trend-indicators.md) | [Volume Indicators](../05-indicators/04-volume-indicators.md) | [Trend Following](../07-trading-strategies/01-trend-following.md)
