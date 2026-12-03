---
module: "Trading / Candlesticks"
topic: "Two Candlestick Patterns"
subtopic: "Bullish and bearish engulfing, piercing line, dark cloud cover, tweezer tops and bottoms: body relationships, midpoint rule, entries, stops"
prerequisites: ["02-single-candlestick-patterns.md"]
difficulty: "intermediate"
tags: ["candlesticks", "engulfing", "piercing-line", "dark-cloud-cover", "tweezer", "reversal"]
status: "unread"
---

# Two Candlestick Patterns

```mermaid
flowchart LR
    A["Candle 1 sets the trend story"] --> B{"How does candle 2 respond?"}
    B -->|"Body covers candle 1 body"| E["Engulfing (strongest)"]
    B -->|"Gap, then closes past midpoint"| P["Piercing line or dark cloud cover"]
    B -->|"Stops at the same extreme"| T["Tweezer top or bottom"]
```

## 1. The Problem & Intuition

A single candle tells you who won one period. It cannot tell you whether the loser is giving up. Suppose a stock falls for three days and then prints a hammer. Was that a genuine turn, or a pause before the fourth red day? The single bar leaves open the question of what happens next. The second candle is the first piece of evidence about the answer: does the opposing side follow through, or does the original trend resume?

Two-candle patterns formalize that idea. Candle 1 establishes the prevailing story (sellers in control, say). Candle 2 is the response, and the way it relates to candle 1's body and extremes tells you how thoroughly the story was reversed. If candle 2 erases candle 1's body entirely, the reversal is decisive: that is an engulfing pattern. If candle 2 retraces more than half but not all of it, the reversal is real but incomplete: that is a piercing line or dark cloud cover. If candle 2 simply fails at the same price candle 1 reached, the market has tested and rejected the extreme twice: that is a tweezer.

The recurring caution from [Candle Psychology and Context](01-candle-psychology-and-context.md) still holds. A bullish engulfing in the middle of a downtrend with no level is a one-day rally. The same bar at a multi-touch support zone with high volume is a plausible turn.

## 2. First-Principles Mechanics

### Engulfing

For a **bullish engulfing** pair, candle 1 is bearish (close below open) and candle 2 is bullish with a body that completely contains candle 1's body. In terms of the bodies: open2 is at or below close1, and close2 is at or above open1. A stricter version requires the engulfing bar to open below candle 1's low and close above its high, or even to engulf the full range including wicks; that is stronger but much rarer. In markets with no overnight gap (24-hour FX and crypto), open2 is nearly equal to close1 by construction, so the body-engulf test is the practical one. The **bearish engulfing** is the mirror: candle 1 bullish, candle 2 bearish with open2 at or above close1 and close2 at or below open1.

Why it works: candle 2 not only reversed direction but erased the net result of candle 1 in a single period. Everyone who bought during candle 1 is underwater at the close, and they become potential sellers. Volume on candle 2 well above candle 1 strengthens the reading because it indicates a large imbalance, not a thin move.

**Entry and stop.** Bullish: buy above the engulfing candle's high; stop below the low of candle 1 or candle 2 (whichever is lower). Bearish: short below the engulfing candle's low; stop above the high of candle 2 (or the higher of the pair).

### Piercing line and dark cloud cover

For a **piercing line**, candle 1 is a bearish bar. Candle 2 opens below candle 1's close (a gap down in cash equity charts), then rallies and closes inside candle 1's body, above its midpoint but below its open. The midpoint is (open1 + close1) / 2. The **dark cloud cover** is the mirror: candle 2 opens above candle 1's close (gap up), then sells off and closes inside candle 1's body, below its midpoint but above its open.

It is a weaker cousin of engulfing: buyers (or sellers) recovered more than half of the prior bar's move, but did not erase it. Because the reversal is incomplete, confirmation matters more. Without a gap, as in continuous markets, accept an open near the prior close and focus on the midpoint rule.

**Entry and stop.** Piercing: long on a break above candle 2's high (or a confirming close), stop below candle 2's low. Dark cloud: short on a break below candle 2's low, stop above candle 2's high.

### Tweezers

A **tweezer top** has two adjacent candles with the same or nearly the same high; the second candle rejects that high (typically bearish). A **tweezer bottom** has two candles with the same or nearly the same low, and the second holds it (typically bullish). "Nearly the same" needs a tolerance; a common choice is within about 5 to 10 percent of the bar's range or within a few ticks.

The logic is purely about a level: the market probed a price twice within two periods and failed both times. That makes tweezers inherently level-dependent, and they are most useful at known resistance (top) or support (bottom), or at a lower high or higher low in market structure.

**Entry and stop.** Tweezer top: short on a break below candle 2's low; stop above the common high. Tweezer bottom: long above candle 2's high; stop below the common low.

### Comparison

| Pattern | Candle 1 | Candle 2 | Strength | Typical stop |
|---|---|---|---|---|
| Bullish engulfing | Bearish | Bullish body contains candle 1 body | Strong | Below lowest low of the pair |
| Bearish engulfing | Bullish | Bearish body contains candle 1 body | Strong | Above highest high of the pair |
| Piercing line | Bearish | Opens lower, closes above midpoint of candle 1, below its open | Moderate | Below candle 2 low |
| Dark cloud cover | Bullish | Opens higher, closes below midpoint of candle 1, above its open | Moderate | Above candle 2 high |
| Tweezer top | Any | Same high, rejects it | Level-dependent | Above the common high |
| Tweezer bottom | Any | Same low, holds it | Level-dependent | Below the common low |

## 3. Worked Numerical / Trace Example

**Bullish engulfing.** After a pullback to support at 101, two daily bars print:

- Candle 1 (bearish): O = 105, H = 105.5, L = 101.5, C = 102.
- Candle 2 (bullish): O = 101.5, H = 106.4, L = 101.2, C = 106.

Engulfing test: open2 = 101.5 is at or below close1 = 102 (pass), and close2 = 106 is at or above open1 = 105 (pass). The body of candle 2 spans 101.5 to 106 and covers candle 1's body of 102 to 105. Candle 2's body is 4.5 versus candle 1's 3.0, so it is 1.5x as large.

**Trade.** Account \$40,000, risk 1 percent = \$400.

- Entry: buy stop at 106.50 (above the engulfing high of 106.4 by 0.10).
- Stop: 101.10 (below the lowest low of the pair, 101.2, by 0.10).
- Risk per share = 106.50 - 101.10 = 5.40.
- Shares = 400 / 5.40 = 74.07, so 74 shares. Dollar risk = 74 x 5.40 = \$399.60.
- Target at 2R: 106.50 + 10.80 = 117.30. Reward at target = 74 x 10.80 = \$799.20.

Notice how wide the stop is. The pair's combined low-to-high span is 105.5 - 101.2 = 4.3 plus buffers, and the entry is near the top of that span. If the nearest realistic resistance is only at 112, a 2R target at 117.30 is unlikely, and a 1.5R target at 114.60 might be the honest plan. That mismatch between pattern geometry and available room is the most common reason an apparently good engulfing is a poor trade.

**Piercing line midpoint check.** Candle 1: O = 110, C = 100 (bearish), midpoint = (110 + 100) / 2 = 105. Candle 2 opens at 98 (gap below close 100), closes at 106. Is 106 above the midpoint 105 and below the open 110? Yes, so it qualifies as a piercing line. If candle 2 had closed at 104, it would fail the midpoint rule and be a weak bounce. If it had closed at 111, it would be a bullish engulfing instead (close above open1 of 110).

**Tweezer top.** Candle 1: H = 52.40 (bullish). Candle 2: H = 52.38, bearish, L = 51.60. With a candle range of about 0.80 and tolerance of 10 percent = 0.08, the highs differ by 0.02, so it qualifies. Short on break below 51.60, stop above 52.40 plus buffer, for example 52.45.

## 4. Minimal Code / Config / Execution Pattern

```python
import pandas as pd


def two_candle_patterns(df: pd.DataFrame, tweezer_tol: float = 0.10) -> pd.DataFrame:
    """Flag two-candle patterns on a closed bar using only that bar and the previous one."""
    o, h, l, c = df["open"], df["high"], df["low"], df["close"]
    po, ph, pl, pc = o.shift(1), h.shift(1), l.shift(1), c.shift(1)
    prev_bear, prev_bull = pc < po, pc > po
    cur_bull, cur_bear = c > o, c < o
    mid = (po + pc) / 2
    rng = (h - l).replace(0, float("nan"))

    out = pd.DataFrame(index=df.index)
    out["bull_engulf"] = prev_bear & cur_bull & (o <= pc) & (c >= po)
    out["bear_engulf"] = prev_bull & cur_bear & (o >= pc) & (c <= po)
    out["piercing"] = prev_bear & cur_bull & (o < pc) & (c > mid) & (c < po)
    out["dark_cloud"] = prev_bull & cur_bear & (o > pc) & (c < mid) & (c > po)
    out["tweezer_top"] = ((h - ph).abs() <= tweezer_tol * rng) & cur_bear
    out["tweezer_bottom"] = ((l - pl).abs() <= tweezer_tol * rng) & cur_bull
    return out


def engulf_long_levels(prev_low: float, cur_low: float, cur_high: float, buffer: float = 0.10):
    """Entry and stop for a bullish engulfing: stop below the lowest low of the pair."""
    return cur_high + buffer, min(prev_low, cur_low) - buffer


entry, stop = engulf_long_levels(101.5, 101.2, 106.4)
risk = entry - stop
shares = int(400 / risk)
print(round(entry, 2), round(stop, 2), round(risk, 2), shares)
```

Every flag at bar t uses only bars t and t-1, and any trade driven by these flags must enter on bar t+1 or later, never on the signal bar's own close price.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Engulfing mid-trend | One-day bounce then new low | No level; candle reversed only a minor swing | Require support or resistance and a visible prior leg |
| Engulfing on low volume | Reversal fades next day | Thin move, no imbalance | Demand volume above the 20-bar average |
| Stop too wide for the target | 2R target beyond the next obstacle | Pair's range plus buffers is large | Skip or reduce target; compare to nearest level |
| Piercing without confirmation | Candle 3 retraces the entire recovery | Reversal was incomplete by construction | Wait for a break of candle 2's high |
| Tweezer with loose tolerance | Pattern everywhere | Equal highs defined too generously | Fix tolerance as a fraction of range or ticks |
| Gap definition ignored in 24h markets | Pattern never triggers in FX or crypto | Equity gap rule applied to a continuous market | Use body-engulf and midpoint rules without gap requirement |

**What breaks first in practice:** reward-to-risk. The engulfing bar, by being large, creates a wide stop, and the advertised pattern entry is at the top of the bar. By the time the entry triggers, much of the near-term move has already occurred. Many traders respond by entering earlier inside the bar's body on a pullback, which improves risk but sacrifices the confirmation that made the pattern worth trading.

## 6. Interview Angles

### [Easy] What qualifies as a bullish engulfing, and what raises its quality?

Candle 1 is bearish and candle 2 is bullish with a body that covers candle 1's body: open2 at or below close1, close2 at or above open1. Quality rises when it appears at a pre-marked support, after a clear prior down leg, with candle 2 volume well above average and closing near its high. Quality falls when it occurs mid-range, on thin volume, or when candle 2 closes only just above candle 1's open.

**Cross-questions to expect:** Must it engulf the wicks? (Not by the common definition; stricter versions do.) What about a doji as candle 1? (Some definitions allow it; the engulf logic still applies.)

**Trap:** Describing it as simply "a big green candle after a red one" without the body-containment rule or any context.

### [Medium] A piercing line closes at 104 where candle 1 opened at 110 and closed at 100. Is it valid, and how would you trade it?

The midpoint is 105, and the close at 104 is below it, so it fails the piercing line rule. It is a partial recovery and just a bounce candle. If it were valid, I would still require confirmation, because an incomplete reversal can be followed by a retest of the low. Entry would be above candle 2's high, stop below candle 2's low, and position size from that distance.

**Cross-questions to expect:** What if it closed at 105.5? (Valid but marginal; weight the context heavily.) What differentiates it from engulfing? (Engulfing erases the body, piercing recovers more than half but less than all.)

**Trap:** Bending the midpoint rule because the chart "looks" like a reversal.

### [Hard] Your bearish engulfing signal has entry 80.00, stop 83.20, and nearest support at 76.00. At 1 percent risk on \$60,000, what is the position size, and is the trade worthwhile?

Risk budget = \$600. Risk per share = 83.20 - 80.00 = 3.20. Shares = 600 / 3.20 = 187.5, so 187 shares. Reward to the nearest support = 80.00 - 76.00 = 4.00, so reward-to-risk is 4.00 / 3.20 = 1.25R. Whether that is worth taking depends on the historical win rate: break-even win rate for 1.25R payoff is 1 / (1 + 1.25) = 44.4 percent. If the pattern at such levels wins about 50 percent after costs, expectancy = 0.5 x 1.25 - 0.5 x 1 = +0.125R, which is marginal. I would look for a better location or accept a partial exit at 76 with the stop trailed, but I would not size up just because the pattern is attractive.

**Cross-questions to expect:** What if support breaks? (Then the next level becomes the target; trail the stop.) How would costs change it? (Round-trip costs of 0.10 per share turn 3.20 of risk into effectively 3.30 and 4.00 of reward into 3.90.)

**Trap:** Ignoring the nearest obstacle and quoting a 2R target the market structure does not allow.

## 7. Takeaways & Connections

- Two-candle patterns read candle 2 as a response to candle 1: complete reversal (engulfing), partial reversal (piercing and dark cloud), or failure at the same extreme (tweezer).
- Engulfing is defined on bodies; piercing and dark cloud use the midpoint of candle 1's body; tweezers need an explicit tolerance.
- Location and volume still decide quality; a pattern without a level is noise.
- Wide stops are the typical cost: always check the target against the next structural obstacle before entering.
- Test any pattern rule with signals computed on closed bars and fills on the next bar.

**Connections:** [Single Candlestick Patterns](02-single-candlestick-patterns.md) | [Three Candlestick Patterns](04-three-candlestick-patterns.md) | [Support and Resistance](../02-price-action/02-support-and-resistance.md) | [Reversal Patterns](../04-chart-patterns/02-reversal-patterns.md) | [Position Sizing and Risk per Trade](../08-risk-management/01-position-sizing-and-risk-per-trade.md) | [Module README](README.md)
