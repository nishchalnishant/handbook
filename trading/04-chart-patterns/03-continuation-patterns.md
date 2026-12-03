---
module: "Trading / Chart Patterns"
topic: "Continuation Chart Patterns"
subtopic: "Flags, pennants, triangles, rectangles, cup and handle, flagpole and height-based targets"
prerequisites: ["02-reversal-patterns.md"]
difficulty: "intermediate"
tags: ["chart-patterns", "continuation", "flag", "pennant", "triangle", "rectangle", "cup-and-handle"]
status: "unread"
---

# Continuation Chart Patterns

```mermaid
flowchart LR
    A["Sharp move (flagpole)"] --> B["Consolidation"]
    B --> C["Flag or pennant"]
    B --> D["Triangle or rectangle"]
    B --> E["Cup and handle"]
    C --> F["Breakout in trend direction"]
    D --> F
    E --> F
    F --> G["Target: pole, height or depth projected"]
```

## 1. The Problem & Intuition

A trend does not move in a straight line. After a sharp advance, early buyers want to bank profits, late buyers hesitate, and price pauses. The trader's problem is that this pause looks identical, in real time, to the start of a reversal. Selling the pause too early forfeits the next leg; buying it blindly risks catching a top.

**Continuation patterns** describe the specific shapes of a *healthy* pause: shallow, orderly, declining or contracting in volume, and holding structure. They are usually shorter in time than reversal patterns, because a trend that is digesting gains does not need long to recover. The expectation, which is a probability and not a guarantee, is that price resumes in the direction of the prior trend after the pattern completes. The edge comes from entering at the breakout with a stop just beyond the pattern, where the risk is well-defined and small compared with the projected move.

## 2. First-Principles Mechanics

**Bull flag.** A strong up move (the **flagpole**) followed by a downward-sloping consolidation (a channel or rectangle) that stays above the midpoint of the flagpole. The flag drifts lower but holds structure, which signals profit-taking rather than distribution. Enter long on a break above the flag's upper boundary, with the stop below the flag low (or, more conservatively, below the flagpole start). Target is the **flagpole length** projected up from the breakout.

**Bear flag.** The mirror image: a strong down move, then an upward-sloping consolidation; the break below the flag's lower boundary confirms. Enter short on the break, stop above the flag high, target the flagpole length projected down.

**Pennant.** Like a flag, but the consolidation is a small **symmetrical triangle** with converging trendlines. It represents brief coiling after a sharp move; the breakout is typically in the direction of the flagpole. Enter on the breakout, place the stop on the opposite side of the pennant, and target the flagpole length.

**Ascending triangle.** A **flat resistance** (horizontal top) and **rising support** (higher lows). Buyers are more aggressive at each dip while sellers defend one price. It is a bullish continuation, or a reversal if it appears after a decline. Enter long on a break above the flat top, stop below the triangle (for example the latest low), target the triangle height projected up.

**Descending triangle.** A **flat support** and **descending resistance** (lower highs). Sellers are more aggressive. Bearish continuation (or reversal after a rally). Enter short on a break below the flat bottom, stop above the triangle, target the height projected down.

**Symmetrical triangle.** Both boundaries converge and neither side dominates; the direction of the **breakout** is the signal. It often resolves with the prior trend, but not always. Enter on the break either way, stop on the opposite side, and use the height at the widest point as the target, projected in the breakout direction.

**Rectangle (trading range).** Price oscillates between horizontal support and resistance, showing balance. The close beyond either side shows which side won. Stop is inside the rectangle (the other side) and the target is the rectangle height projected from the breakout. The boundary logic is the same as in [Range vs Trend](../02-price-action/04-range-vs-trend.md).

**Cup and handle.** The **cup** is a rounded U-shaped bottom after a decline, showing accumulation; the **handle** is a small pullback (often a short flag or shallow dip) after price returns to the rim, ideally staying in the upper half of the cup. The handle is the last shakeout before the breakout. Enter long on a break above the handle's resistance (the rim), stop below the handle low, and target the cup depth projected up.

**Recognition rules.** Flag = a pole plus a parallel or sloping channel. Triangle = converging lines. Cup = U-shape with a small pullback near the top. Volume should be high on the pole, low inside the pattern and high again on the breakout, as described in [Pattern Psychology and Breakouts](01-pattern-psychology-and-breakouts.md).

| Pattern | Prior trend | Break | Bias | Stop | Target |
|---|---|---|---|---|---|
| Bull Flag | Up | Above flag upper line | Bullish | Below flag low | Pole length up |
| Bear Flag | Down | Below flag lower line | Bearish | Above flag high | Pole length down |
| Pennant | Any (sharp) | Out of triangle | Direction of pole | Opposite side | Pole length |
| Ascending Triangle | Often up | Above flat top | Bullish | Below triangle | Height up |
| Descending Triangle | Often down | Below flat bottom | Bearish | Above triangle | Height down |
| Symmetrical Triangle | Any | Either direction | Breakout direction | Opposite side | Height, in break direction |
| Rectangle | Any | Above or below range | Breakout direction | Inside rectangle | Height, in break direction |
| Cup and Handle | After decline | Above handle (rim) | Bullish | Below handle | Cup depth up |

## 3. Worked Numerical / Trace Example

**Bull flag.** A stock rises from 40 to 50 in six sessions (pole length 10.00, midpoint 45). It consolidates down to 47.50 in a sloping channel with falling volume; the flag low stays above 45, so the pattern is valid. Resistance of the flag is 49.00. Price breaks out at 49.10 on rising volume.

1. Entry 49.10. Stop below the flag low with a buffer: 47.40. Risk = 1.70 per share.
2. Account 50,000, risk 1% = 500, size = 500 / 1.70 = 294 shares (294.1). Actual risk 499.80.
3. Target = breakout level + pole = 49.00 + 10.00 = 59.00. Reward from entry = 9.90. R:R = 9.90 / 1.70 = 5.82.
4. A realistic plan takes half off at 54 (pole midpoint projected, reward 4.90, 2.9R) and trails the rest.

Compare with the more conservative stop below the pole start at 40: risk 9.10, size 54 shares (54.9), R:R 1.09. The tight stop is what makes the flag attractive.

**Ascending triangle.** Flat top at 75, higher lows at 70, 72, 73.5. Height at the widest point is 75 − 70 = 5.00. Breakout close 75.40, stop below the latest low at 73.00. Risk 2.40, size = 500 / 2.40 = 208 shares (208.3), target = 75 + 5 = 80.00, reward 4.60, R:R = 1.92.

**Cup and handle.** Rim 80, cup low 68 (depth 12.00), handle low 77.50, which is in the upper half of the cup (midpoint 74). Break entry 80.20, stop 77.30, risk 2.90, size = 500 / 2.90 = 172 shares (172.4). Target = 80 + 12 = 92.00, reward 11.80, R:R = 4.07.

## 4. Minimal Code / Config / Execution Pattern

```python
def flag_valid(pole_start: float, pole_end: float, flag_low: float, bullish: bool = True) -> bool:
    """Flag must retrace less than half of the flagpole."""
    pole = abs(pole_end - pole_start)
    if bullish:
        return flag_low > pole_end - 0.5 * pole
    return flag_low < pole_end + 0.5 * pole  # for a bear flag pass the flag high


def continuation_trade(level, entry, stop, height, bullish, risk_dollars):
    risk = abs(entry - stop)
    target = level + height if bullish else level - height
    return {
        "size": int(risk_dollars // risk),
        "target": target,
        "rr": round(abs(target - entry) / risk, 2),
    }


if __name__ == "__main__":
    print(flag_valid(40, 50, 47.5))                      # True
    print(continuation_trade(49.0, 49.1, 47.4, 10, True, 500))
    # {'size': 294, 'target': 59.0, 'rr': 5.82}
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Deep pullback called a flag | Flag retraces past the pole midpoint then reverses | Distribution disguised as a pause | Require a shallow, orderly pullback on falling volume |
| Breakout in the wrong direction | Symmetrical triangle breaks against the prior trend | Pattern is directionally neutral | Wait for the break; do not pre-position |
| Late pattern | Triangle already tight and apex reached | Breakouts near the apex lose force | Prefer breaks in the first two thirds |
| Fakeout out of the pattern | Break reverses back into the pattern | Liquidity run, thin volume | Close and volume filter, close-back-inside exit |
| Wide stop kills R:R | Valid flag but stop below the pole start | Conservative stop | Use flag low and smaller size |
| Handle too deep | Cup and handle fails | Handle exceeds the upper half | Skip handles in the lower half of the cup |

**What breaks first in practice:** the assumption that the pause is a pause. Because continuation patterns are only a probability, the pattern that looks cleanest on a trending day often fails when the broader market turns. Check the higher-timeframe trend, and size so that a failed flag is a 1R loss and not a surprise.

## 6. Interview Angles

### [Easy] What distinguishes a flag from a reversal?

A flag is a shallow, orderly consolidation after a sharp move, usually holding above the midpoint of the pole with falling volume. A reversal needs an extended move and a break of structure or neckline. The flag keeps structure; the reversal breaks it.

**Cross-questions to expect:** How deep can a flag retrace? How long should it last?

**Trap:** Labeling any pullback a flag in hindsight.

### [Medium] A symmetrical triangle forms in an uptrend. Do you buy it?

Not in advance. The pattern is directionally neutral, although it often resolves with the trend. I would place breakout orders in both directions, size small and take the side that closes beyond the boundary on volume, with the stop on the opposite side of the triangle.

**Cross-questions to expect:** Where is the apex? How do you handle a break near the apex?

**Trap:** Assuming the prior trend dictates the break.

### [Hard] Cup and handle: rim 80, cup low 68, handle low 77.50, break at 80.20, stop 77.30. Compute size and R:R, and say what hit rate you need to break even.

Risk 2.90, size 172 shares for 500 risk, target 92.00, reward 11.80, R:R 4.07. Break-even hit rate is 1 / (1 + 4.07) = 19.7%. In practice you would take partial profit early (say half at 86, reward 5.80, 2.0R) and trail the rest, since a full cup-depth target is not always reached. Also check that the handle held above the cup midpoint (74), which it did.

**Cross-questions to expect:** What if volume is low on the break? What if the market is falling?

**Trap:** Using the cup depth as a guaranteed target.

## 7. Takeaways & Connections

- Continuation patterns are orderly pauses within a trend; they hold structure and contract in volume.
- Flags and pennants project the flagpole length; triangles and rectangles project their height; cup and handle projects cup depth.
- Direction-neutral patterns (symmetrical triangle, rectangle) need the break to decide.
- The tight stop (flag low, triangle low, handle low) is what makes the R:R attractive; keep size consistent with it.
- Confirm breaks with close and volume, and check the higher-timeframe trend.

**Connections:** [Reversal Patterns](02-reversal-patterns.md) | [Pattern Psychology and Breakouts](01-pattern-psychology-and-breakouts.md) | [Range vs Trend](../02-price-action/04-range-vs-trend.md) | [Trend Following](../07-trading-strategies/01-trend-following.md) | [Breakout Strategies](../07-trading-strategies/02-breakout-strategies.md)
