---
module: "Trading / Price Action"
topic: "Trend and Market Structure"
subtopic: "Swing points, HH/HL and LH/LL sequences, break of structure, structure-based stops"
prerequisites: ["../01-market-basics/06-market-microstructure.md"]
difficulty: "beginner"
tags: ["price-action", "trend", "market-structure", "swing-points", "break-of-structure"]
status: "unread"
---

# Trend and Market Structure

```mermaid
flowchart TD
    A["Price series"] --> B["Mark swing highs and lows"]
    B --> C{"Highs and lows rising?"}
    C -->|"Yes (HH and HL)"| D["Uptrend: buy pullbacks to last HL"]
    C -->|"No"| E{"Highs and lows falling?"}
    E -->|"Yes (LH and LL)"| F["Downtrend: sell rallies to last LH"]
    E -->|"No"| G["Range or transition: see Range vs Trend"]
    D --> H["Invalidation: close below last HL"]
    F --> I["Invalidation: close above last LH"]
```

## 1. The Problem & Intuition

Every beginner can point at a chart after the fact and say "that was an uptrend". The trouble is that in real time a price series looks like noise: it wiggles up and down on every bar, and any single move can be the start of something or a random burst. If you cannot say, in a repeatable way, which direction the market currently favors and what price would prove you wrong, you end up buying every green candle and selling every red one.

The naive fix is to eyeball a slope or lean on an indicator. Slopes depend on the zoom level, and indicators are derived from the same prices with a lag. Price action offers something more primitive and more honest: look at the turning points themselves. A market that is being bid up does not just go up; it goes up, pulls back, and then the pullback is bought *before* it reaches the previous low. A market under distribution does the opposite: rallies are sold before they reach the previous high. The sequence of turning points is a record of who is winning each skirmish between buyers and sellers.

That record is what we call **market structure**. A **trend** is simply the prevailing direction, and structure is the evidence for it. In an **uptrend** you see **Higher Highs (HH)** and **Higher Lows (HL)**; in a **downtrend** you see **Lower Highs (LH)** and **Lower Lows (LL)**. A **break of structure (BOS)** occurs when price pushes through the prior extreme in the direction of the trend, such as above the last HH or below the last LL. Structure also hands you a stop for free: the last HL in an uptrend (or the last LH in a downtrend) is the price at which the story you are trading stops being true.

## 2. First-Principles Mechanics

**Swing points.** A swing high is a bar whose high is greater than the highs of the *n* bars on each side; a swing low is the mirror image. With n = 2 you get a five-bar fractal, with larger n you get fewer, more significant pivots. Two consequences follow directly from the definition. First, a swing point cannot be known until *n* bars after it prints, so any rule built on pivots is always *n* bars late. Second, the choice of timeframe changes the structure completely: a daily chart has fewer, stronger swings than a 5-minute chart, and a 5-minute downtrend can sit inside a daily uptrend.

**Why the sequence matters.** Think of each swing low as the price at which buyers were willing to step in during a pullback. If the next swing low is higher than the last, buyers are paying more to get their fill, which means demand is urgent. If the next swing high exceeds the last, sellers at that level were absorbed. As long as both hold, the dominant side is still dominant. The first time one of them fails, the evidence changes, which is the subject of the [Market Structure Shift](05-market-structure-shift.md) lesson.

**Break of structure.** A bullish BOS is price trading above the previous HH; a bearish BOS is price trading below the previous LL. Inside an established trend a BOS is a continuation signal: after a pullback forms a HL, a break of the last HH confirms that the pullback is over, and many traders use that break as the entry trigger. Outside a trend (after a range or a decline) the same break can mark the *start* of a new trend. Context decides which reading applies. Confirmation should be a **close** beyond the level, because a wick alone is often a stop run rather than a genuine acceptance of new prices.

**Structure-based risk.** Because the last HL is the point where an uptrend is falsified, the stop belongs just below it (a few ticks or a fraction of ATR as buffer), and the position size follows from risk per trade: shares = (account × risk%) / (entry − stop). The stop is dictated by the chart, and the size adapts to it, never the other way round.

| Aspect | Uptrend | Downtrend |
|---|---|---|
| Swing sequence | HH and HL | LH and LL |
| Pullback entry | Buy near last HL, trendline or demand | Sell near last LH, trendline or supply |
| Continuation BOS | Close above last HH | Close below last LL |
| Invalidation (stop) | Below last HL | Above last LH |
| First warning | A lower low (see MSS) | A higher high (see MSS) |

## 3. Worked Numerical / Trace Example

Suppose a stock prints these confirmed swings on the daily chart, in order: low 100, high 110, low 105, high 115, low 108. Check the sequence. The lows are 100, 105, 108 (each higher, so HL, HL). The highs are 110, 115 (HH). Structure is an uptrend, and the most recent pivot is a HL at 108.

Price now pulls back to 109 and prints a bullish candle. You plan a long. The invalidation level is the HL at 108, and you add a 0.50 buffer, so the stop is 107.50.

1. Account 50,000, risk per trade 1%, so risk in money = 50,000 × 0.01 = 500.
2. Risk per share = entry − stop = 109 − 107.50 = 1.50.
3. Position size = 500 / 1.50 = 333.3, round down to 333 shares. Actual risk = 333 × 1.50 = 499.50.
4. Target: the prior HH at 115. Reward per share = 115 − 109 = 6.00, so R:R = 6.00 / 1.50 = 4.0, or 4R. Dollar reward if filled = 333 × 6 = 1,998.
5. If price instead closes below 107.50, the HL has failed. You lose about 1R (499.50), and importantly the failure is itself information: if price then makes a lower low below 105, the uptrend structure is broken.

A trader who only wins 30% of such setups still has positive expectancy at 4R: 0.30 × 4 − 0.70 × 1 = 0.50R per trade. That arithmetic is why structure-based stops, which are often tight relative to the target, are attractive. The catch is that the assumed 30% hit rate has to be measured, not hoped for.

## 4. Minimal Code / Config / Execution Pattern

The snippet detects fractal swing points and labels the current structure. The pivots are shifted by *n* bars so that a pivot is only visible once it is actually confirmed, which avoids lookahead.

```python
import numpy as np
import pandas as pd


def swing_points(df: pd.DataFrame, n: int = 2) -> pd.DataFrame:
    window = 2 * n + 1
    hi = df["high"].rolling(window, center=True).max()
    lo = df["low"].rolling(window, center=True).min()
    out = pd.DataFrame(index=df.index)
    out["swing_high"] = df["high"].where(df["high"] == hi)
    out["swing_low"] = df["low"].where(df["low"] == lo)
    # a pivot is only known n bars after it prints: shift to avoid lookahead
    return out.shift(n)


def classify_structure(sw: pd.DataFrame) -> pd.Series:
    highs = sw["swing_high"].dropna()
    lows = sw["swing_low"].dropna()
    state = pd.Series("range", index=sw.index)
    if len(highs) < 2 or len(lows) < 2:
        return state
    up = highs.iloc[-1] > highs.iloc[-2] and lows.iloc[-1] > lows.iloc[-2]
    down = highs.iloc[-1] < highs.iloc[-2] and lows.iloc[-1] < lows.iloc[-2]
    state[:] = "uptrend" if up else "downtrend" if down else "range"
    return state


def position_size(account: float, risk_pct: float, entry: float, stop: float) -> int:
    return int(np.floor(account * risk_pct / abs(entry - stop)))


if __name__ == "__main__":
    print(position_size(50_000, 0.01, 109.0, 107.5))  # 333
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Hindsight labeling | Trend looks obvious on screen but you never find it live | Pivots confirm only n bars late | Trade the last confirmed pivot and a defined invalidation, not a prediction |
| Inconsistent swing definition | Different swings every time you redraw | No rule for pivot size | Fix n or an ATR-based minimum swing and keep it |
| Wick-based BOS | Entries on breaks that immediately reverse | Stop runs mistaken for acceptance | Require a close beyond the level |
| Stop too tight | Stopped out by normal pullbacks then price continues | Stop placed inside the pullback range | Place it beyond the HL or LH plus buffer, then reduce size |
| Timeframe mismatch | Long on 5m while the daily is making LL | Structure read on one frame only | Take bias from the higher timeframe |

**What breaks first in practice:** discipline about definitions. Traders redraw swings after the fact so that the structure always fits the position they already hold. Write the swing rule down before you trade, and a BOS then becomes a fact instead of an opinion. The second failure is expecting every BOS to run; many stall, which is why targets and stops are set before entry.

## 6. Interview Angles

### [Easy] How do you define an uptrend, and what invalidates it?

An uptrend is a sequence of higher highs and higher lows on the chosen timeframe. It is invalidated when a closing price breaks below the most recent higher low, because that low is where buyers last defended. I would then reclassify the market as a possible transition rather than jump straight to calling a downtrend.

**Cross-questions to expect:** What if only a wick breaks the HL? How many swings do you need to call a trend? Does a lower timeframe change your answer?

**Trap:** Saying "price above the 200-day average" is the definition. That is an indicator proxy, not structure.

### [Medium] Your signal is a bullish BOS after a pullback. Where is the stop, and why not tighter?

The stop goes below the last HL, with a small buffer, since that is the level whose violation proves the pullback thesis wrong. Tighter than that means you sit inside normal pullback noise and get stopped out by the very behavior you are trying to buy. If the structural stop makes the risk too large, the right response is a smaller position, not a tighter stop.

**Cross-questions to expect:** How do you size it? What about gaps through the stop? Do you enter on the break or the retest?

**Trap:** Moving the stop closer to improve the reward-to-risk ratio on paper.

### [Hard] You enter long at 109 with a stop at 107.50 and a target of 115 on a 50,000 account risking 1%. What hit rate do you need to break even, and what happens if slippage adds 0.30 to the entry?

Position is 333 shares and R:R is 4. Break-even hit rate is 1 / (1 + R) = 1/5 = 20%. With 0.30 slippage the entry is effectively 109.30, so risk per share is 1.80 and reward is 5.70, giving R:R of 3.17 and a break-even hit rate of 1 / 4.17 = 24%. If you still size by the intended 1.50 risk you take 333 × 1.80 = 599.40 of actual risk, about 1.2%, so size from the fill-adjusted risk.

**Cross-questions to expect:** How do commissions change the number? How would you estimate your real hit rate? What if the gap opens through the stop?

**Trap:** Quoting R:R without stating the hit rate it requires.

## 7. Takeaways & Connections

- Trend is read from the sequence of swing points, not from a slope or an indicator.
- Swing points are confirmed late by construction; define them mechanically and use closes for confirmation.
- A BOS is continuation inside a trend and a possible start outside one; context decides.
- The last HL (or LH) is both the invalidation point and the stop anchor, and position size flexes to fit it.
- Structure on a higher timeframe outranks structure on a lower one.

**Connections:** [Support and Resistance](02-support-and-resistance.md) | [Market Structure Shift](05-market-structure-shift.md) | [Range vs Trend](04-range-vs-trend.md) | [Multiple Timeframe Analysis](../06-advanced-concepts/01-multiple-timeframe-analysis.md) | [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md) | [Trend Following](../07-trading-strategies/01-trend-following.md)
