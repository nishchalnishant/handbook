---
module: "Trading / Chart Patterns"
topic: "Reversal Chart Patterns"
subtopic: "Head and shoulders, double and triple tops and bottoms, rounded tops and bottoms, necklines and measured moves"
prerequisites: ["01-pattern-psychology-and-breakouts.md"]
difficulty: "intermediate"
tags: ["chart-patterns", "reversal", "head-and-shoulders", "double-top", "double-bottom", "neckline", "measured-move"]
status: "unread"
---

# Reversal Chart Patterns

```mermaid
flowchart TD
    A["Extended trend"] --> B["Failed attempt at new extreme"]
    B --> C["Neckline defined by swing between peaks or troughs"]
    C --> D{"Close through neckline?"}
    D -->|"Yes"| E["Pattern confirmed"]
    D -->|"No"| F["Pattern not yet valid"]
    E --> G["Entry on close or retest"]
    G --> H["Target: pattern height from neckline"]
    G --> I["Stop beyond right shoulder or tops"]
```

## 1. The Problem & Intuition

The hardest decision in a trend is when to stop trusting it. If you sell the first pullback you fight the trend repeatedly; if you wait for a trendline break and an indicator crossover you give back a third of the move. Reversal patterns are a compromise: a structured sequence of events that shows one side exhausting itself and the other taking over, with a clear line (the **neckline**) whose violation tells you the change is real.

They form after an **extended move**, which is the first requirement: a double top after a two-day bounce is a coincidence, not a pattern. The second is that they are best traded on the breakout through the neckline with confirmation, not in anticipation. Anticipating a head and shoulders at the right shoulder means betting on a pattern that is often just a pullback in a continuing uptrend. The patterns below cover the common cases and share a logic: price tests a level, fails, and the swing in between becomes a line that, once broken, flips the balance of power.

## 2. First-Principles Mechanics

**Head and shoulders (bearish).** Three peaks: Left Shoulder, Head (the highest) and Right Shoulder. The lows between them form the **neckline**, a support line that may be horizontal or sloped. The psychology is a gradual loss of demand: the first push (LS) is normal, the second (Head) is stronger and exhausts the late buyers, and the third (RS) fails to reach the head, which shows buyers can no longer carry price to new highs. Break of the neckline shows sellers in control. **Measured move:** the vertical distance from the head to the neckline, projected downward from the break. **Entry:** short on a close below the neckline or on a retest of the neckline from below (now resistance). **Stop:** above the right shoulder (tighter) or above the head (more conservative). **Volume:** ideally higher on the left shoulder, lower on the right and increasing on the breakdown.

**Inverse head and shoulders (bullish).** Three troughs with the head lowest; the neckline connects the highs between them. Selling exhausts at the head and buyers step in; a break above the neckline confirms. Measured move is head-to-neckline projected upward from the break, stop below the right shoulder or head, and volume is often highest on the breakout.

**Double top.** Two similar highs form resistance; price pulls back, then fails to break above again. The "neckline" is the swing low between the tops; a break below it confirms. Sellers defended the level twice, and a break of the intervening low means the dip is no longer being bought. Target is the distance from the tops to the neckline, projected down from the break; entry on a close below the neckline; stop above the tops.

**Double bottom.** The mirror image: two similar lows (support), rally, then a break above the swing high between them. Target is the lows-to-neckline distance projected up; stop below the lows.

**Triple top and triple bottom.** The same idea with three tests of the level, which can mean stronger conviction at the level (or more exhaustion). The neckline is the swing low (triple top) or swing high (triple bottom), a break with volume confirms, and the measured move and stop follow double-pattern logic.

**Rounded top (dome) and rounded bottom (saucer).** Slow reversals without a sharp V or double top. A rounded top is gradual distribution as buyers are slowly replaced by sellers; enter short on a break below the base of the dome, stop above the dome high. A rounded bottom is gradual accumulation; enter long on a break above the rim, stop below the saucer low. These patterns offer no precise measured move because they have no sharp neckline.

**Recognition rule.** H&S has three peaks with the middle highest; a double has two roughly equal extremes; the neckline always connects the swing points between peaks or troughs. Reversal patterns belong at the *end* of a move, continuation patterns in the middle.

| Pattern | Break level | Bias | Measured move | Stop |
|---|---|---|---|---|
| Head and Shoulders | Below neckline | Bearish | Head to neckline, projected down | Above RS or head |
| Inverse H&S | Above neckline | Bullish | Head to neckline, projected up | Below RS or head |
| Double Top | Below swing low between tops | Bearish | Top to neckline, projected down | Above tops |
| Double Bottom | Above swing high between bottoms | Bullish | Bottom to neckline, projected up | Below bottoms |
| Triple Top / Bottom | Beyond neckline | Reversal | Same as double | Beyond pattern |
| Rounded Top | Below base of dome | Bearish | None precise | Above dome |
| Rounded Bottom | Above rim of saucer | Bullish | None precise | Below saucer |

## 3. Worked Numerical / Trace Example

**Head and shoulders.** After a long rally: Left Shoulder 52, pullback to 48, Head 56, pullback to 48, Right Shoulder 53. Neckline = 48 (horizontal). Price closes at 47.80 below the neckline.

1. Height = head − neckline = 56 − 48 = 8.00.
2. Measured target = 48 − 8 = 40.00.
3. Breakdown entry at 47.80, stop above the right shoulder with buffer at 53.40. Risk = 5.60 per share; 500 / 5.60 = 89 shares (89.3). Reward = 47.80 − 40 = 7.80, R:R = 1.39.
4. Retest entry: price pulls back to 48.30 and rejects; short 48.30, same stop. Risk = 5.10; size = 500 / 5.10 = 98 shares. Reward = 8.30, R:R = 1.63. The retest gives a better ratio and more shares per dollar risked, at the cost of possibly missing the trade.
5. Conservative stop above the head at 56.40 on the retest: risk 8.10, size 61 shares (61.7), R:R 1.02: the trade is barely worth taking, which shows why many traders use the RS stop and accept the higher failure rate or skip the trade.

**Double bottom.** Lows at 20.00 and 20.20; swing high between them at 24.00 (neckline). Height from lows to neckline: 24.00 − 20.00 = 4.00 (using the lower low), target 28.00. Break entry at a close of 24.30, stop below the lows at 19.80: risk 4.50, size = 500 / 4.50 = 111 shares, reward 3.70, R:R = 0.82. This is poor: the stop is far because the pattern base is deep. A trader would either wait for a retest of 24.00 and enter near 24.10 with a stop at 22.90 (risk 1.20, reward 3.90, R:R 3.25, though the tighter stop is a judgment call that fails more often) or pass.

The numbers show an important reality: the geometry of the stop, not the target, often decides whether a pattern trade has positive expectancy.

## 4. Minimal Code / Config / Execution Pattern

```python
def measured_target(neckline: float, extreme: float, bullish: bool) -> float:
    """Project the pattern height from the neckline (extreme = head or tops/bottoms)."""
    height = abs(extreme - neckline)
    return neckline + height if bullish else neckline - height


def pattern_trade(entry, stop, neckline, extreme, bullish, risk_dollars):
    risk = abs(entry - stop)
    target = measured_target(neckline, extreme, bullish)
    reward = abs(target - entry)
    return {
        "size": int(risk_dollars // risk),
        "target": target,
        "rr": round(reward / risk, 2),
    }


def is_double_top(h1: float, h2: float, neckline: float, close: float, tol: float = 0.01) -> bool:
    """Two highs within tol of each other and a close below the neckline."""
    similar = abs(h1 - h2) / max(h1, h2) <= tol
    return similar and close < neckline


if __name__ == "__main__":
    print(pattern_trade(47.80, 53.40, 48, 56, False, 500))
    # {'size': 89, 'target': 40.0, 'rr': 1.39}
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Trading the right shoulder | Short a "H&S" that becomes a higher high | Anticipating the neckline break | Wait for a close below the neckline |
| No prior trend | "Double top" in a sideways market | Pattern needs a move to reverse | Require an extended move into the pattern |
| Sloped neckline ignored | Entry level wrong, target skewed | Drawing the neckline horizontally by habit | Draw through the actual swing points |
| Bad R:R from a far stop | Valid pattern, poor expectancy | Stop beyond head or far lows | Prefer retest entry, smaller stop, or skip |
| Fakeout through neckline | Break reverses back inside | Stop run, thin volume | Close and volume filter, retest, close-back-inside exit |
| Overfitting rounded patterns | See domes everywhere | Subjective boundaries | Use only with a defined base and volume story |

**What breaks first in practice:** the premise that the pattern is "complete". Many head and shoulders tops fail into continuation, and many double tops are just ranges. The neckline break is the only objective event; everything before it is a hypothesis. Expect a meaningful fraction of confirmed breaks to retrace back to the neckline, which is why the retest entry exists.

## 6. Interview Angles

### [Easy] What confirms a head and shoulders top?

A close below the neckline, ideally with volume expansion, after a prior uptrend and a lower right shoulder. Before the close the pattern is only a potential.

**Cross-questions to expect:** What if the neckline slopes? What role does volume play? Do you short the right shoulder?

**Trap:** Calling the pattern complete at the right shoulder.

### [Medium] A double top has tops at 100 and 100.50 with a neckline at 94. It breaks to 93.60. Where do you set target and stop?

Height from tops to neckline is about 6.00 (100 − 94), so the target is 94 − 6 = 88. The stop goes above the tops with a buffer, say 101.00. Entry at 93.60 risks 7.40 for a reward of 5.60, R:R 0.76, which is unattractive; the retest of 94 improves the ratio. I would wait for the retest or pass.

**Cross-questions to expect:** Why use the lower or higher top? How does trend length change your view?

**Trap:** Believing the measured move automatically justifies the trade.

### [Hard] Head 56, neckline 48, breakdown at 47.80, risk budget 500. Compare RS stop 53.40 against head stop 56.40 on a retest entry at 48.30.

With the RS stop: risk 5.10, size 98 shares, reward to 40 is 8.30, R:R 1.63; break-even hit rate = 1/(1+1.63) = 38%. With the head stop: risk 8.10, size 61 shares, R:R = 8.30 / 8.10 = 1.02, break-even hit rate 49.4%. The tighter stop needs a lower win rate but fails more often because a rally to the right shoulder high invalidates it sooner; the wider stop fails less often but needs far more of the pattern to work. The choice depends on measured failure rates of each in your data.

**Cross-questions to expect:** How would you test that? What is the cost of commissions on 98 shares?

**Trap:** Choosing the stop purely for R:R without knowing the failure rate.

## 7. Takeaways & Connections

- Reversal patterns need an extended prior move and a neckline break to be actionable.
- H&S, double and triple tops and bottoms share one logic: failed extreme, then a swing line that breaks.
- Measured move equals pattern height projected from the neckline; rounded patterns lack a precise one.
- Stop geometry often decides expectancy; retest entries improve R:R but may not occur.
- Volume should rise on the breakout, and a failed break back inside is a signal to exit.

**Connections:** [Pattern Psychology and Breakouts](01-pattern-psychology-and-breakouts.md) | [Continuation Patterns](03-continuation-patterns.md) | [Market Structure Shift](../02-price-action/05-market-structure-shift.md) | [Support and Resistance](../02-price-action/02-support-and-resistance.md) | [Risk, Reward and Expectancy](../08-risk-management/02-risk-reward-expectancy-and-kelly.md)
