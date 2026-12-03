---
module: "Trading / Candlesticks"
topic: "Single Candlestick Patterns"
subtopic: "Doji, hammer, hanging man, inverted hammer, shooting star and marubozu: shape rules, location-dependent meaning, entries and stops"
prerequisites: ["01-candle-psychology-and-context.md"]
difficulty: "beginner"
tags: ["candlesticks", "doji", "hammer", "shooting-star", "marubozu", "reversal"]
status: "unread"
---

# Single Candlestick Patterns

```mermaid
flowchart TD
    A["One closed candle"] --> B{"Body small vs range?"}
    B -->|"Tiny, wicks vary"| D["Doji (indecision)"]
    B -->|"Small body, one long wick"| C{"Which wick?"}
    B -->|"Body fills range"| M["Marubozu (conviction)"]
    C -->|"Long lower wick"| L{"Prior trend"}
    C -->|"Long upper wick"| U{"Prior trend"}
    L -->|"Down or at support"| H["Hammer (bullish)"]
    L -->|"Up or at resistance"| HM["Hanging man (bearish)"]
    U -->|"Down or at support"| IH["Inverted hammer (bullish)"]
    U -->|"Up or at resistance"| SS["Shooting star (bearish)"]
```

## 1. The Problem & Intuition

Six single-candle patterns look like a memorization task, and beginners treat them that way: hammer is bullish, shooting star is bearish, done. The first real chart destroys that simple rule. A hammer shape appears in an uptrend and the textbook calls it a hanging man and says it is bearish. The inverted hammer and the shooting star are the same drawing with different names. If a pattern's meaning flips depending on what came before it, then the shape alone cannot be the signal.

What is actually happening is that each of these candles encodes one specific story about a single period. A long lower wick says sellers drove price down and were overwhelmed. A long upper wick says buyers drove price up and were overwhelmed. A body that fills the whole range says one side controlled the period outright. A tiny body says nobody won. The story is constant; its **implication** depends on where in the larger structure it happens. A rejection of lower prices after a decline, at support, is a possible turn. The very same rejection after a long rally is a warning that the rally needed buyers to defend a dip, which is a sign of fatigue rather than strength.

So the intuition to carry is: first read the story the candle tells (indecision, rejection of lows, rejection of highs, domination), then place it in the trend and at a level, then wait for the market to agree.

## 2. First-Principles Mechanics

### Shape rules

Using the anatomy from [Candle Psychology and Context](01-candle-psychology-and-context.md), these are the working numerical definitions. The exact cutoffs vary across authors, so treat them as conventions you fix once and apply consistently.

| Pattern | Body / range | Wick structure | Location it matters | Bias |
|---|---|---|---|---|
| Doji | At most about 10 percent | Upper and/or lower wicks of any length | Support or resistance, or after a long trend | Neutral; reversal only if confirmed |
| Hammer | Small, in the top third of the range | Lower wick at least 2x body; little or no upper wick | After a decline, at support, at a higher low | Bullish |
| Hanging man | Same shape as hammer | Same | After an advance, at resistance | Bearish warning |
| Inverted hammer | Small, in the bottom third | Upper wick at least 2x body; little or no lower wick | After a decline, at support | Bullish (needs confirmation) |
| Shooting star | Same shape as inverted hammer | Same | After an advance, at resistance | Bearish |
| Marubozu | Close to 100 percent (wicks under about 5 percent each) | Almost none | Within a trend or at a breakout | Direction of the body |

Body color for hammer-family shapes is secondary. A green hammer (close above open) closed higher inside the period and is slightly stronger than a red one, but the lower wick is the signal.

### The meaning of each pattern

**Doji.** Open and close nearly equal means the period ended where it began. Wicks can vary: a long-legged doji had large excursions both ways and indecision at high volatility, a dragonfly (long lower wick, no upper) leans hammer-like, and a gravestone (long upper wick, no lower) leans shooting-star-like. In isolation a doji is nothing. After a strong run or at a level it can mark exhaustion, since a trend that was producing large one-sided bars suddenly cannot. Treat it as a request for the next candle's vote.

**Hammer and hanging man.** In both, sellers pushed price well below the open and buyers recovered most or all of it by the close. After a decline at support, that is absorption of supply: the downtrend's engine (aggressive sellers) just failed to move price lower. After an advance, the same shape reveals that a dip large enough to produce a long wick occurred at all, and buyers had to rescue it. The next sell-off can take out the low of that wick, and the hanging man is therefore a warning rather than a confirmed reversal.

**Inverted hammer and shooting star.** Buyers pushed price well above the open and sellers pushed it back to near the low of the body. After an advance at resistance, that is absorption of demand, and the shooting star is a bearish reversal candidate. After a decline, the same shape is the inverted hammer: buyers tested higher prices and were rejected, but their ability to lift price at all, and the fact that price closed near the open rather than at the low, means sellers did not win decisively. It is the weakest of the bullish single-candle signals and nearly always needs a bullish next close.

**Marubozu.** No wicks means price opened at one extreme and closed at the other: open equals low and close equals high for a bullish marubozu, the reverse for a bearish one. Nobody on the other side managed to push price off the extreme. Inside a trend that is continuation evidence. At a breakout through a level it is conviction evidence. Its danger is exhaustion: a marubozu after a long extended run can be a blow-off, so the same location logic applies.

### Entries and stops

The pattern is a trigger for a level you already identified, so the stop is placed beyond the pattern's extreme (the thing that, if breached, proves the story wrong).

| Pattern | Entry | Stop |
|---|---|---|
| Hammer | Buy on break above the hammer high, or on the next bullish close | Below the hammer low |
| Hanging man | Short on break below its low, or next bearish candle | Above its high |
| Inverted hammer | Buy on break above its high with a bullish confirmation | Below its low |
| Shooting star | Short on break below its low, or next bearish candle | Above its high |
| Marubozu | Enter with the body's direction at structure or on breakout | Beyond the pattern (commonly the marubozu midpoint or far extreme) |
| Doji | No standalone trade; trade the confirming candle | Beyond the doji extreme |

## 3. Worked Numerical / Trace Example

A stock is in an uptrend, pulls back to a support zone near 49 that held twice, and prints a daily bar: O = 50.20, H = 50.30, L = 48.90, C = 50.25.

1. Range = 50.30 - 48.90 = 1.40.
2. Body = 50.25 - 50.20 = 0.05, so body / range = 0.036 (3.6 percent).
3. Lower wick = min(50.20, 50.25) - 48.90 = 1.30, which is 26x the body and 0.929 of the range.
4. Upper wick = 50.30 - 50.25 = 0.05 (3.6 percent of range).
5. Body position: its bottom sits (50.20 - 48.90) / 1.40 = 0.929 of the way up the range, so it is deep in the top third.

The shape passes the hammer rules, and the location (pullback to support in an uptrend) makes it a hammer rather than a hanging man. Because it is at a held level with a very long wick, it is an acceptable bullish setup.

**The trade.** Account \$25,000, risk 1 percent = \$250.

- Entry: buy stop at 50.31, one cent above the hammer high (the confirmation).
- Stop: 48.89, one cent below the hammer low.
- Risk per share = 50.31 - 48.89 = 1.42.
- Shares = 250 / 1.42 = 176.06, so 176 shares. Actual risk = 176 x 1.42 = \$249.92.
- Target at 2R: 50.31 + 2 x 1.42 = 53.15. Reward = 2 x 1.42 x 176 = \$499.84.

**What the confirmation buys.** If the next day opens at 50.10 and trades up to only 50.25, the buy stop never triggers and you correctly stayed out of a failure. If it breaks 50.31 and runs to 52, the trade is working with the stop at 48.89 still sitting below the real support. The cost: if you had bought the close at 50.25 instead, your risk per share would be 50.25 - 48.89 = 1.36 and you could buy 183 shares. The six cents and seven shares are the price of insurance against hammers that never follow through.

**A doji for contrast.** On a different day the same stock prints O = 51.00, H = 51.60, L = 50.40, C = 51.02 at resistance 51.60 after a five-day run. Body = 0.02 of a 1.20 range (1.7 percent), so it is a doji with wicks both ways. There is no trade. The plan is only: if the next bar closes below 50.40 (the doji low), a short setup exists with a stop above 51.60.

## 4. Minimal Code / Config / Execution Pattern

```python
import pandas as pd


def classify_single(df: pd.DataFrame, doji=0.10, wick_mult=2.0, maru=0.05) -> pd.Series:
    """Label each bar's raw shape; trend/level context is applied separately."""
    top = df[["open", "close"]].max(axis=1)
    bot = df[["open", "close"]].min(axis=1)
    rng = (df["high"] - df["low"]).replace(0, float("nan"))
    body = top - bot
    upper = df["high"] - top
    lower = bot - df["low"]

    label = pd.Series("none", index=df.index)
    label[(body / rng <= doji)] = "doji"
    long_lower = (lower >= wick_mult * body) & (upper <= 0.25 * lower) & (body / rng > 0)
    long_upper = (upper >= wick_mult * body) & (lower <= 0.25 * upper) & (body / rng > 0)
    label[long_lower & (body / rng > doji)] = "hammer_shape"
    label[long_upper & (body / rng > doji)] = "star_shape"
    full = (upper / rng <= maru) & (lower / rng <= maru) & (body / rng > 0.5)
    label[full & (df["close"] > df["open"])] = "bull_marubozu"
    label[full & (df["close"] < df["open"])] = "bear_marubozu"
    return label


def name_with_trend(shape: pd.Series, close: pd.Series, n: int = 10) -> pd.Series:
    """Rename shapes by prior trend: close n bars ago vs the previous close (no lookahead)."""
    prior_up = close.shift(1) > close.shift(n + 1)
    out = shape.copy()
    out[(shape == "hammer_shape") & prior_up] = "hanging_man"
    out[(shape == "hammer_shape") & ~prior_up] = "hammer"
    out[(shape == "star_shape") & prior_up] = "shooting_star"
    out[(shape == "star_shape") & ~prior_up] = "inverted_hammer"
    return out
```

The doji check runs first and the long-wick rules require a body above the doji threshold, so a tiny-bodied bar with a long wick is kept as a doji (dragonfly or gravestone) rather than relabeled. The trend test uses only information available at the prior close.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Hammer in a falling market with no base | Bounce of a few bars then new lows | Rejection happened mid-trend, not at a level | Require a marked support zone or higher low |
| Hanging man shorted without confirmation | Squeezed as the uptrend continues | Treating a warning as a reversal | Short only after a bearish close below the low |
| Doji traded alone | Coin-flip results, many whipsaws | Doji means indecision, not direction | Trade only the confirming bar |
| Marubozu chased at the end of a run | Buying the top of an extended move | Exhaustion bar mistaken for fresh strength | Check extension from the average and nearby resistance |
| Stop placed at the body | Frequently clipped by the wick range | Ignoring that the extreme is the invalidation point | Place stop beyond the wick extreme plus spread buffer |
| Same shape, different name | Confusion about direction | Name depends on trend context | Decide bias from location, then name the pattern |

**What breaks first in practice:** the stop distance. The textbook entry above the hammer high and stop below the low is precise, but a long-wick candle has by definition a large range, so the stop is wide and the position small. Traders respond by placing the stop at the body or at a round number, which is exactly where the retest wicks reach. The honest answer is to accept the smaller size or skip the bar when its range exceeds a typical ATR multiple.

## 6. Interview Angles

### [Easy] What is the difference between a hammer and a hanging man?

They share the same shape: a small body near the high with a lower wick at least twice the body. The difference is location. A hammer appears after a decline or at support and signals absorbed selling. A hanging man appears after an advance or at resistance and warns that sellers pushed price down hard enough to produce a long wick, which often precedes a lower low. Both need confirmation, and the hanging man is the weaker, more conditional signal.

**Cross-questions to expect:** Does body color matter? (Slightly; green hammers are marginally stronger.) What confirms a hanging man? (A bearish close below its low.)

**Trap:** Saying the hanging man is "bearish" by itself. It is a warning, and shorting it without a confirmation is a frequent loser.

### [Medium] A shooting star prints at resistance on volume 2x average, but the next day gaps up above its high. What do you do with your short plan?

The plan is invalidated. The shooting star's story was rejection of higher prices; a gap above its high means buyers now accept those prices, and the stop at the pattern high would be hit. The correct move is to stand aside and potentially reassess for a long on the breakout, or treat the failed star as a trap. Note that volume on the star was a plus, but invalidation is defined by price, not by the initial impression.

**Cross-questions to expect:** Where was your stop? (Above the star's high, which the gap exceeds.) Could the failure itself be a signal? (Yes, a failed reversal pattern often accelerates in the original direction.)

**Trap:** Moving the stop up to hold the short because "volume confirmed it".

### [Hard] You trade hammers at support with entry above the hammer high and stop below the low. Historical win rate is 40 percent with average win 1.8R and average loss 1R after costs. Is it worth trading, and what is the break-even win rate?

Expectancy per trade in R = 0.40 x 1.8 - 0.60 x 1.0 = 0.72 - 0.60 = +0.12R. Break-even win rate at a 1.8R payoff is 1 / (1 + 1.8) = 35.7 percent, so 40 percent is above it. That is a thin edge: with 1 percent risk, each trade averages 0.12 percent of the account before slippage in the live fills. On a small sample, a 40 percent win rate has wide error bars (with 100 trades the standard error is about 4.9 points), so the true win rate could be near break-even. I would want several hundred trades, out-of-sample validation, and a check that the edge survives realistic slippage on the break-of-high entry. See [Risk, Reward, Expectancy and Kelly](../08-risk-management/02-risk-reward-expectancy-and-kelly.md).

**Cross-questions to expect:** How does a wider stop change win rate and payoff? (Higher win rate, lower R multiple.) How do you test it without lookahead? (Use shifted signals and next-bar fills.)

**Trap:** Quoting win rate without payoff, or trusting a 40 percent figure from 30 trades.

## 7. Takeaways & Connections

- Each pattern tells one story: indecision (doji), rejection of lows (hammer family), rejection of highs (star family), or domination (marubozu). Location tells you what the story implies.
- Hammer equals hanging man and inverted hammer equals shooting star in shape; the trend or level you read them in names them.
- Place stops beyond the pattern's extreme; the distance sets the share count, not the other way round.
- Wait for the next candle or a break of the pattern extreme; confirmation trades a worse entry for fewer false signals.
- Judge any pattern by expectancy after costs, not by how convincing it looks on a chart.

**Connections:** [Candle Psychology and Context](01-candle-psychology-and-context.md) | [Two Candlestick Patterns](03-two-candlestick-patterns.md) | [Support and Resistance](../02-price-action/02-support-and-resistance.md) | [Risk, Reward, Expectancy and Kelly](../08-risk-management/02-risk-reward-expectancy-and-kelly.md) | [Module README](README.md)
