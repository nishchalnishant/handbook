---
module: "Trading / Candlesticks"
topic: "Three Candlestick Patterns"
subtopic: "Morning and evening star, three white soldiers, three black crows, inside bar and outside bar: sequence logic, entries, stops and range geometry"
prerequisites: ["03-two-candlestick-patterns.md"]
difficulty: "intermediate"
tags: ["candlesticks", "morning-star", "evening-star", "inside-bar", "outside-bar", "three-white-soldiers"]
status: "unread"
---

# Three Candlestick Patterns

```mermaid
flowchart TD
    A["Three-bar sequence"] --> B{"Middle bar role"}
    B -->|"Small bar between two large opposite bars"| S["Morning or evening star (reversal)"]
    B -->|"Three same-direction bars, progressive closes"| W["Soldiers or crows (momentum)"]
    B -->|"Range inside previous bar"| I["Inside bar (coil)"]
    B -->|"Range engulfs previous bar"| O["Outside bar (expansion)"]
```

## 1. The Problem & Intuition

Two-candle patterns can be fooled by a single violent bar. A bullish engulfing can be a one-day squeeze inside a larger decline, and a piercing line can fade the next morning. The natural improvement is to demand a **sequence**: show me the old trend, show me the moment it stalls, and show me the new side taking over. That is a three-candle story, and it is why stars have three bars rather than two.

Not all three-bar structures tell the same story. Some describe a **transition**: a big move, a pause where neither side commands the market, then a big move the other way (morning and evening stars). Some describe **sustained pressure**: three consecutive strong bars in one direction (three white soldiers and three black crows). And two of the patterns on this page, the inside bar and the outside bar, describe **range relationships** instead of body colors. They answer a different question: is volatility compressing (inside) or expanding (outside)? The value of the inside bar is not its color, it is that it tells you the market has stored energy and will pick a side.

The practical risk of waiting for three bars is lateness. By the time the third candle has closed, a good part of the move may be done and the stop sits beyond the first bar's extreme. The trade is therefore a tradeoff between higher reliability and worse reward-to-risk, and the analysis has to price that in.

## 2. First-Principles Mechanics

### Morning star and evening star

A **morning star** (bullish) has three parts. Candle 1 is a large bearish bar in an existing downtrend. Candle 2 has a small body (a doji, spinning top, or small bar of either color), often gapping down or opening near candle 1's close; it shows that sellers could no longer extend the move. Candle 3 is a large bullish bar that closes well into candle 1's body, ideally above its midpoint (open1 + close1) / 2. Meaning: selling, then indecision, then strong buying. The **evening star** is the mirror: a large bullish bar in an uptrend, a small bar (often gapping up), then a large bearish bar closing below candle 1's midpoint.

The middle bar is the crucial element. It is the market admitting that the old trend is no longer being driven. The third bar is the new side proving it can take control. If candle 3 closes only a third of the way into candle 1, the pattern is incomplete and should be demoted to a weak bounce.

**Entry and stop.** Morning star: long on a break above candle 3's high; stop below the lowest low of candle 2 or candle 3. Evening star: short on a break below candle 3's low; stop above the highest high of candle 2 or candle 3.

### Three white soldiers and three black crows

**Three white soldiers** are three consecutive bullish bars. Each opens inside the previous bar's body and closes higher, ideally at or near its high, so upper wicks are small. The message is persistent buying that is not being sold into. After a decline it can mark a reversal; after a pullback in an uptrend it marks continuation. A warning sign is when the third soldier has a long upper wick or a shrinking body, which suggests exhaustion. **Three black crows** is the mirror: three consecutive bearish bars, each opening inside the previous body and closing lower, near the low.

**Entry and stop.** Soldiers: buy a pullback into the pattern or a break above candle 3's high; stop below the low of the first soldier. Crows: short a bounce into the pattern or a break below candle 3's low; stop above the high of the first crow. The stop is far (three bars deep), so the pattern is often better used as a regime or momentum filter than as a precise entry, particularly when price has already moved a long way.

### Inside bar

An **inside bar** has a high below the previous bar's high and a low above the previous bar's low. The previous bar is called the mother bar. The market's range for the period was completely contained within the mother bar: neither side could extend. This is compression, and compression tends to resolve with a directional move. The signal is the **breakout direction**: long above the mother bar's high, short below the mother bar's low. The stop is classically at the opposite side of the mother bar, or at the inside bar's far side for a tighter, riskier stop.

An inside bar is a setup, not a prediction. A common way to give it directional meaning is the location of the mother bar: an inside bar after a strong trend bar near support or in a pullback of an uptrend leans toward continuation, while one at the end of an extended move leans toward reversal.

### Outside bar

An **outside bar** (engulfing bar in the range sense) has a high above the prior high and a low below the prior low. It expands range in both directions, which means both buyers and sellers were active and one of them ended up winning decisively. The direction of the close carries the information: a close in the top portion of the range (close location above roughly 0.7) is bullish, in the bottom portion (below roughly 0.3) bearish, and a mid-range close is a failed expansion that is best ignored. The stop sits at the opposite extreme of the outside bar.

### Comparison

| Pattern | Bars | What it measures | Bias | Timing cost |
|---|---|---|---|---|
| Morning star | Large bearish, small, large bullish | Transition from sellers to buyers | Bullish | Entry after the third bar |
| Evening star | Large bullish, small, large bearish | Transition from buyers to sellers | Bearish | Entry after the third bar |
| Three white soldiers | Three bullish, higher closes | Sustained buying | Bullish | Often late; wide stop |
| Three black crows | Three bearish, lower closes | Sustained selling | Bearish | Often late; wide stop |
| Inside bar | Bar inside mother bar | Volatility compression | Breakout direction | Setup bar is cheap, signal waits |
| Outside bar | Bar covers prior range | Volatility expansion | Direction of close | Wide stop; chasing risk |

## 3. Worked Numerical / Trace Example

**Morning star.** A stock has fallen for several days into support near 108. Three daily bars:

- Candle 1: O = 120, H = 120.5, L = 109.5, C = 110. Large bearish; body 10. Midpoint = (120 + 110) / 2 = 115.
- Candle 2: O = 109, H = 110.2, L = 108, C = 109.5. Body 0.5, range 2.2, so body / range = 0.23: a small bar after a gap down from 110 to 109.
- Candle 3: O = 110, H = 117.5, L = 109.5, C = 117. Bullish body 7, closes at 117, above the 115 midpoint.

Candle 3 closes above the midpoint, so the pattern is valid. Now the trade. Account \$50,000, risk 1 percent = \$500.

- Entry: buy stop at 117.60, above candle 3's high of 117.50.
- Stop: 107.90, below the lowest low of the three bars that matter (candle 2's low of 108 minus 0.10).
- Risk per share = 117.60 - 107.90 = 9.70.
- Shares = 500 / 9.70 = 51.5, so 51 shares. Dollar risk = 51 x 9.70 = \$494.70.

Now the reality check. The next obvious resistance is the start of the decline at about 120.5 (candle 1's high), only 2.90 above the entry. Reward-to-risk to that level is 2.90 / 9.70 = 0.30R, which is a bad trade. If a prior swing high sits at 128, the reward is 128 - 117.60 = 10.40, or 1.07R, which is barely adequate. The pattern is real, but the third bar already consumed most of the available move. A better plan might be to enter on a pullback toward 113 to 114 with a tighter stop, accepting that the entry may never fill.

**Inside bar.** Mother bar: H = 200, L = 190. Next bar: H = 197, L = 192. It is inside. Buy stop at 200.10, with two stop choices:

- Opposite side of mother: stop 189.90, risk 10.20.
- Inside bar low: stop 191.90, risk 8.20.

At 1 percent of \$20,000 = \$200: shares = 200 / 10.20 = 19.6, so 19 shares; versus 200 / 8.20 = 24.4, so 24 shares. The tighter stop gives 5 more shares but a higher chance of being stopped out by ordinary noise inside the mother bar.

**Outside bar.** Prior bar: H = 50, L = 48. Current bar: H = 52, L = 47, C = 51.5. It is outside (52 > 50 and 47 < 48). Close location = (51.5 - 47) / (52 - 47) = 0.90, so bullish. Stop at 47 minus buffer; the 5-point range is itself the minimum risk.

## 4. Minimal Code / Config / Execution Pattern

```python
import pandas as pd


def three_bar_patterns(df: pd.DataFrame, small_body: float = 0.3, big_body: float = 0.6) -> pd.DataFrame:
    """Flag three-bar and range patterns on closed bars, using only bars t, t-1, t-2."""
    o, h, l, c = df["open"], df["high"], df["low"], df["close"]
    rng = (h - l).replace(0, float("nan"))
    body = (c - o).abs()
    big = body / rng >= big_body
    small = body / rng <= small_body
    o1, c1 = o.shift(2), c.shift(2)
    mid1 = (o1 + c1) / 2

    out = pd.DataFrame(index=df.index)
    out["morning_star"] = (
        big.shift(2) & (c1 < o1) & small.shift(1) & big & (c > o) & (c > mid1)
    )
    out["evening_star"] = (
        big.shift(2) & (c1 > o1) & small.shift(1) & big & (c < o) & (c < mid1)
    )
    bull = c > o
    bear = c < o
    out["three_soldiers"] = (
        bull & bull.shift(1) & bull.shift(2) & (c > c.shift(1)) & (c.shift(1) > c.shift(2))
        & (o > o.shift(1)) & (o < c.shift(1)) & (o.shift(1) > o.shift(2)) & (o.shift(1) < c.shift(2))
    )
    out["three_crows"] = (
        bear & bear.shift(1) & bear.shift(2) & (c < c.shift(1)) & (c.shift(1) < c.shift(2))
        & (o < o.shift(1)) & (o > c.shift(1)) & (o.shift(1) < o.shift(2)) & (o.shift(1) > c.shift(2))
    )
    out["inside_bar"] = (h < h.shift(1)) & (l > l.shift(1))
    outside = (h > h.shift(1)) & (l < l.shift(1))
    loc = (c - l) / rng
    out["outside_bull"] = outside & (loc >= 0.7)
    out["outside_bear"] = outside & (loc <= 0.3)
    return out


def inside_bar_levels(mother_high: float, mother_low: float, tick: float = 0.10):
    """Breakout entries and classic opposite-side stops around an inside bar."""
    return {"long": (mother_high + tick, mother_low - tick), "short": (mother_low - tick, mother_high + tick)}


print(inside_bar_levels(200.0, 190.0))
```

Signals are computed from closed bars only. A breakout order on the following bar uses the mother bar's levels, which are known at the inside bar's close, so there is no lookahead.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Star with weak third bar | Candle 3 closes below the midpoint; price rolls over | Incomplete reversal accepted as valid | Enforce the midpoint close rule |
| Late entry after the star | Poor reward-to-risk; hits the first resistance quickly | Third bar already used the move | Compare target to nearest level; use pullback entries |
| Soldiers or crows at an extended move | Reversal right after the third bar | Exhaustion mistaken for strength | Check distance from the average and wick growth on bar 3 |
| Inside bars everywhere | Constant false breakouts | No location filter; tiny mother bars | Require a meaningful mother bar relative to ATR and a level |
| Wrong-way inside-bar breakout | Break one side, then reverse through the other | Compression resolves after a fakeout | Use a close beyond the level or a retest instead of a touch |
| Outside bar with mid-range close | No follow-through | Expansion without a decisive winner | Require close location above 0.7 or below 0.3 |

**What breaks first in practice:** timing. The patterns are described as entries, but each requires the entire third bar to finish, and by then the safe reward is often gone. The inside bar is the exception because the setup bar is quiet, but it trades the problem for false breakouts. Practitioners resolve this by treating three-bar formations as context (a regime shift worth watching) and sourcing the actual entry from a lower timeframe or a pullback.

## 6. Interview Angles

### [Easy] What are the three components of a morning star, and what makes it valid?

A large bearish candle in a downtrend, a small-bodied candle that shows indecision (often gapping down), and a large bullish candle that closes well into the first candle's body, ideally above its midpoint. Validity depends on that third-candle close and on location at support after a sustained decline. Without the midpoint close, it is just a bounce.

**Cross-questions to expect:** Does the middle candle need a gap? (Not in continuous markets.) What if the middle bar is a doji? (Still valid; it is often called a morning doji star and is usually stronger.)

**Trap:** Calling any red, small, green sequence a morning star regardless of the third bar's close or the location.

### [Medium] How do you trade an inside bar, and when do you choose the tighter stop?

Mark the mother bar's high and low. Place a buy stop above the high and a sell stop below the low, canceling one when the other triggers. The conventional stop is the opposite side of the mother bar, which gives a safer margin against noise. The inside bar's own extreme is a tighter, riskier stop that increases share count but also the stop-out rate. I choose the tighter stop only when the mother bar is large relative to ATR, where the conventional stop would make risk per share unreasonable, and I accept a lower win rate in exchange. I also prefer inside bars that sit at a level or in a pullback of an established trend, and I skip those where the mother bar is tiny.

**Cross-questions to expect:** What about multiple inside bars in a row? (A tighter coil; the same mother bar levels apply.) How do you avoid fakeouts? (Wait for a close beyond the level, or a retest.)

**Trap:** Assuming inside bars have an inherent direction. They are neutral until price picks a side.

### [Hard] You see a morning star with entry 117.60 and stop 107.90, nearest resistance at 128. Risk budget is \$500. Should you take it, and how would you improve the trade?

Risk per share is 9.70, so 500 / 9.70 = 51.5, or 51 shares. Reward to 128 is 10.40, giving 1.07R. Break-even win rate at 1.07R is 1 / (1 + 1.07) = 48.3 percent, so I would need meaningful evidence the pattern wins more than that at such levels. The structure is poor because the entry above the third bar leaves little room. Improvements: wait for a pullback toward the third bar's midpoint (around 113.5), set the stop below candle 2's low (about 107.9), and target 128; that gives risk about 5.6 and reward about 14.5, or 2.6R, if the fill occurs. The tradeoff is that the pullback may never come and the trade is missed.

**Cross-questions to expect:** What if the pullback fills and then fails? (Stop below candle 2 limits loss to 1R.) How would you validate this? (Backtest breakout entry versus pullback entry, including unfilled orders.)

**Trap:** Ignoring that the entry is at the end of the pattern's move, and focusing only on the pattern's reliability.

## 7. Takeaways & Connections

- Three-bar patterns encode a sequence: old trend, stall, new side in control. The stall bar and the third bar's close are the key validations.
- Soldiers and crows describe momentum and are often late; use them as a regime read more than a precise entry.
- Inside and outside bars measure compression and expansion of range, not color; the inside bar's value is the breakout direction, the outside bar's is the close location.
- Waiting for the third bar raises reliability and lowers reward-to-risk, so measure the distance to the next obstacle before entering.
- Chart patterns are the larger-scale version of the same logic; see how sequences generalize there.

**Connections:** [Two Candlestick Patterns](03-two-candlestick-patterns.md) | [Candle Psychology and Context](01-candle-psychology-and-context.md) | [Reversal Patterns](../04-chart-patterns/02-reversal-patterns.md) | [Breakout Strategies](../07-trading-strategies/02-breakout-strategies.md) | [Volatility Indicators](../05-indicators/03-volatility-indicators.md) | [Module README](README.md)
