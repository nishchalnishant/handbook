---
module: "Trading / Candlesticks"
topic: "Candle Psychology and Context"
subtopic: "OHLC anatomy, body and wick ratios, what each shape says about buyers and sellers, and why trend, level, volume and sequence decide whether a candle matters"
prerequisites: ["../02-price-action/05-market-structure-shift.md"]
difficulty: "beginner"
tags: ["candlesticks", "ohlc", "price-action", "context", "confirmation"]
status: "unread"
---

# Candle Psychology and Context

```mermaid
flowchart TD
    A["Candle closes"] --> B["Read anatomy (body, wicks, close location)"]
    B --> C{"At a level you marked in advance?"}
    C -->|"No"| X["Ignore: noise"]
    C -->|"Yes"| D{"Trend, volume and sequence agree?"}
    D -->|"No"| X
    D -->|"Yes"| E["Wait for confirmation candle"]
    E --> F["Enter with stop beyond the candle extreme"]
```

## 1. The Problem & Intuition

A new trader opens a chart, learns that a hammer is bullish, and then buys every hammer. Within a month the account is bleeding, because hammers appear dozens of times a week and most of them mean nothing. The failure is not in the pattern definition. It is that a candle is a compressed summary of a fight, and a summary only matters when it shows up at a place where the fight is already important.

A candlestick records four numbers for one period: open, high, low, close (OHLC). The open and close form the body. The distance from the body to the high and low forms the wicks (also called shadows). Those four numbers hide the real story, which is the path price took inside the period. A candle that opens at 100, falls to 94, and recovers to close at 106 tells you something very different from a candle that drifts from 100 to 106 in a straight line, even though open, close and net change are identical for the two moves. The first candle contains a failed attempt by sellers. The wick is the record of that failure.

The mental model for this whole module is simple: **the body shows who won the period, the wicks show who tried and was rejected, and context decides whether anyone should care.** A candle is evidence, never a command. Evidence is weighted by where it appears (a level), what came before it (trend and sequence), and how much participation it carried (volume).

## 2. First-Principles Mechanics

### Anatomy

For a bar with open O, high H, low L and close C:

| Quantity | Formula | Reads as |
|---|---|---|
| Range | H - L | Total distance traveled; the period's volatility |
| Body | abs(C - O) | Net winner's margin; conviction |
| Upper wick | H - max(O, C) | Rejection of higher prices (sellers capped the move) |
| Lower wick | min(O, C) - L | Rejection of lower prices (buyers absorbed the selling) |
| Close location | (C - L) / (H - L) | 1.0 means closed on the high, 0.0 means closed on the low |

Color convention: close above open is a bullish (green or white) candle, close below open is bearish (red or black). Platforms differ on hollow versus filled bodies, so always check the legend rather than assuming.

Two scale-free ratios make candles comparable across instruments and timeframes: body-to-range (body / range) and each wick-to-range. A body of 80 percent of range with a close location above 0.9 is a dominant bar. A body under roughly 10 percent of range is a doji-like bar. These cutoffs are conventions rather than laws, but fixing them in advance removes the temptation to eyeball each pattern differently on different days.

### What the shapes say

A large bullish body with a close near the high means buyers controlled the period from start to finish, with no meaningful pushback. A large bearish body closing near the low is the mirror image. A small body (open close to close) means neither side won, which is indecision. It carries information mainly when it follows a strong move, because then it can mark exhaustion: the aggressive side stopped being able to push. A long lower wick says sellers drove price down and buyers took it all back, which at a meaningful level looks like absorption of supply. A long upper wick says buyers pushed up and sellers sold into that strength, which at resistance looks like absorption of demand. See [Market Microstructure](../01-market-basics/06-market-microstructure.md) for why one side can absorb the other: resting limit orders on one side eat the aggressive market orders from the other.

### The four context filters

| Filter | Question | Strengthens the signal | Weakens the signal |
|---|---|---|---|
| Trend | Is the candle consistent with the larger structure? | Bullish reversal candle at a higher low in an uptrend | Bullish candle inside a steep downtrend with no base (dead-cat bounce) |
| Level | Is it at support, resistance or a structural swing? | Rejection wick exactly at a marked zone | Same candle in empty space mid-range |
| Volume | Did participation back the move? | Reversal candle on volume well above its recent average | Reversal candle on thin volume |
| Sequence | What did the preceding bars do? | A doji after three large down bars at support | A doji after one small down day |

Notice that no single filter is decisive. The rule of thumb is that a candle needs at least two of the four to be worth acting on, and level is almost always one of them. Levels come from [Support and Resistance](../02-price-action/02-support-and-resistance.md) and structure from [Trend and Market Structure](../02-price-action/01-trend-and-market-structure.md); candles are the trigger layered on top of that map, not a substitute for it.

### Confirmation

A single candle can be a false start because the period it describes may not be over in terms of market intent. The standard remedy is to wait for the next candle to close in the signal's direction, for example a bullish close above the hammer's high. Confirmation costs you a worse entry price, so your stop becomes wider relative to the entry. It buys a lower false-positive rate. Whether that trade is worth it depends on the instrument and strategy, which is exactly why you decide the rule before the trade rather than during it.

## 3. Worked Numerical / Trace Example

**Anatomy of one bar.** A daily candle prints O = 100, H = 108, L = 94, C = 106.

1. Range = 108 - 94 = 14.
2. Body = abs(106 - 100) = 6, so body / range = 6 / 14 = 0.429.
3. Upper wick = 108 - 106 = 2 (0.143 of range). Lower wick = 100 - 94 = 6 (0.429 of range).
4. Close location = (106 - 94) / 14 = 0.857.

Reading: bullish bar, closed in the top 15 percent of its range, with a meaningful lower wick. Sellers pushed 6 points below the open and lost. That is useful, but not yet a trade.

**Turning it into a trade.** Now take a tighter, hammer-like bar (high 102, low 96) that formed at a support zone around 96 that has held three times.

- Account: \$30,000. Risk per trade 1 percent = \$300.
- Entry: buy stop at 102 (a break above the hammer's high, which is the confirmation).
- Stop: 96 (below the hammer's low; in practice you would add a small buffer for spread).
- Risk per share = 102 - 96 = 6.
- Shares = 300 / 6 = 50.
- Target at 1:2 reward-to-risk = 102 + 12 = 114. Reward = 12 x 50 = \$600 if hit.

Now the context test. The hammer sits at a zone that held three times (level: yes), it formed after a pullback within an uptrend (trend: yes), and volume was 1.6 times its 20-bar average (volume: yes). Three of four filters pass, so the setup is acceptable. The identical hammer printed mid-range on low volume after a single small down day would pass zero filters, and the correct action is to do nothing. The position-sizing logic used here is developed in [Position Sizing and Risk per Trade](../08-risk-management/01-position-sizing-and-risk-per-trade.md).

## 4. Minimal Code / Config / Execution Pattern

```python
import pandas as pd


def candle_anatomy(df: pd.DataFrame) -> pd.DataFrame:
    """Add scale-free anatomy columns to an OHLC frame (columns: open, high, low, close)."""
    out = df.copy()
    rng = (out["high"] - out["low"]).replace(0, float("nan"))
    top = out[["open", "close"]].max(axis=1)
    bot = out[["open", "close"]].min(axis=1)
    out["range"] = out["high"] - out["low"]
    out["body_pct"] = (top - bot) / rng
    out["upper_pct"] = (out["high"] - top) / rng
    out["lower_pct"] = (bot - out["low"]) / rng
    out["close_loc"] = (out["close"] - out["low"]) / rng
    return out


def context_score(df: pd.DataFrame, level: float, tol: float = 0.01, vol_n: int = 20) -> pd.Series:
    """Count how many of level/volume filters pass for each bar (trend filter left to the caller)."""
    near_level = ((df["low"] - level).abs() / level <= tol).astype(int)
    rel_vol = df["volume"] / df["volume"].rolling(vol_n).mean().shift(1)
    return near_level + (rel_vol >= 1.5).astype(int)


bar = pd.DataFrame({"open": [100.0], "high": [108.0], "low": [94.0], "close": [106.0], "volume": [1000]})
print(candle_anatomy(bar).round(3).T)
```

The volume average is shifted by one bar so that the current bar's own volume does not contaminate its baseline, which is the same no-lookahead discipline every backtest in this handbook uses.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Trading every candle shape | Many small losses, high commission drag | Pattern taken without level, trend or volume filter | Require a pre-marked level plus one more filter |
| Anticipating the close | Entry on a forming candle that reverses before close | Reading an incomplete bar; wick not yet final | Act only on closed candles |
| No confirmation | Frequent immediate stop-outs after reversal bars | Single bar ambiguity | Enter on break of the signal bar's extreme or next close |
| Stop inside the wick | Stopped out then price goes your way | Stop placed at the body rather than beyond the extreme | Place stop beyond the pattern's extreme plus a spread buffer |
| Ignoring timeframe | Signal on a 5-minute bar fights the daily trend | Candle read in isolation from higher timeframe | Check higher-timeframe structure first |
| Wide-range signal bars | Risk per share huge, position tiny | Stop distance equals a very large bar | Skip when range exceeds a multiple of ATR (see [Volatility Indicators](../05-indicators/03-volatility-indicators.md)) |

**What breaks first in practice:** discipline about context. The pattern definitions are easy to memorize; what erodes is the willingness to skip a textbook-looking candle because it lacks a level. In live trading, boredom and fear of missing a move convert "wait for level" into "this one looks fine", and that is where the edge leaks. Pre-committing the filter rules in writing (see [Trading Plan and Cognitive Biases](../09-psychology-and-discipline/02-trading-plan-and-cognitive-biases.md)) is the practical defense.

## 6. Interview Angles

### [Easy] What does a long lower wick tell you, and when should you ignore it?

A long lower wick means price traded well below the open or close during the period and was bought back, so sellers were rejected at those lower prices. It is meaningful when it appears at a marked support zone or structural low, ideally with elevated volume, because that suggests resting buy orders absorbed selling. It should be ignored in the middle of a range or inside an accelerating downtrend without a level, where it is just volatility.

**Cross-questions to expect:** How long must the wick be relative to the body? (Common convention: at least twice the body, and a large fraction of the range.) Does it matter if the body is green or red? (Marginally; the close location matters more than color.)

**Trap:** Saying a long wick is "bullish" unconditionally. It is a rejection of lower prices, and whether that becomes a reversal depends on the level and the follow-through.

### [Medium] Two traders see the same hammer at the same price. One buys immediately at the close, the other waits for a break of the hammer high. Compare them.

The immediate buyer gets a better entry and a tighter stop only in the sense of price, but takes every hammer including those that never follow through, so the false-positive rate is higher. The confirming trader pays a worse entry (the stop is farther from entry by the wick-to-high distance) but filters out hammers that fail to produce any upside follow-through. Neither is universally better; the right choice is the one whose expectancy, measured over many instances on that instrument, is higher after costs. Because confirmation raises risk per share, it also reduces share count at fixed percent risk.

**Cross-questions to expect:** How would you measure which is better? (Backtest both rules with shifted signals, compare expectancy and drawdown.) What changes in a fast market? (Slippage on the break entry grows.)

**Trap:** Assuming confirmation always improves results. It improves win rate but can reduce reward-to-risk enough to lower expectancy.

### [Hard] A bar has range 14, body 6 and the stop is at the bar's low. At 1 percent risk on a \$30,000 account, how many shares can you buy, and why might you still skip the trade?

Risk budget is 1 percent of \$30,000 = \$300. If the entry is the bar's high and the stop the bar's low, risk per share equals the range, 14. Shares = 300 / 14 = 21.4, so 21 shares. You might still skip because a 14-point range can be much larger than normal volatility; if ATR(14) is 6, this bar is over 2 ATR and your stop is wider than a typical swing, so the position is small and the target needed for 1:2 reward-to-risk (28 points) is unrealistically far. A better response is to use a tighter structural stop or pass.

**Cross-questions to expect:** How do you decide the range is too large? (Compare to ATR.) What if you enter on a retracement into the bar's body instead? (Entry improves, risk shrinks, but fill is not guaranteed.)

**Trap:** Computing shares from the account value instead of the risk budget.

## 7. Takeaways & Connections

- A candle compresses OHLC into body (who won) and wicks (who was rejected); the path inside the bar is the real information.
- Express anatomy as scale-free ratios so the same rules apply on any instrument and timeframe.
- Context filters (trend, level, volume, sequence) decide significance; require at least two, and level should almost always be one.
- Confirmation trades a worse entry for fewer false signals; choose the rule in advance and measure it.
- Stops belong beyond the pattern's extreme, and position size follows from that distance, not from conviction.

**Connections:** [Single Candlestick Patterns](02-single-candlestick-patterns.md) | [Support and Resistance](../02-price-action/02-support-and-resistance.md) | [Trend and Market Structure](../02-price-action/01-trend-and-market-structure.md) | [Position Sizing and Risk per Trade](../08-risk-management/01-position-sizing-and-risk-per-trade.md) | [Module README](README.md)
