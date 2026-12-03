---
module: "Trading / Technical Indicators"
topic: "Volume Indicators"
subtopic: "Volume confirmation, OBV, accumulation/distribution line, anchored VWAP, volume profile (POC, value area, HVN/LVN)"
prerequisites: ["03-volatility-indicators.md"]
difficulty: "intermediate"
tags: ["indicators", "volume", "obv", "vwap", "volume-profile", "accumulation-distribution"]
status: "unread"
---

# Volume Indicators

```mermaid
flowchart TD
    A["Price move"] --> B{"Volume vs average"}
    B -->|"High"| C["Participation: move is trusted"]
    B -->|"Low"| D["Thin: move may fail"]
    C --> E["OBV / A-D line: does flow confirm?"]
    E --> F["Anchored VWAP: who is in profit?"]
    F --> G["Volume profile: where did trade occur?"]
```

## 1. The Problem & Intuition

Price tells you where trades happened; it does not tell you how many people stood behind them. A breakout on a fraction of the usual volume is a few participants moving a thin market, and it often reverses. The same breakout on three times average volume means many participants committed capital at the new price. Volume is the only widely available measure of conviction, which is why every other signal in this module becomes more trustworthy when volume agrees and less trustworthy when it does not.

Raw volume bars are noisy, so indicators compress them. OBV and the accumulation/distribution line turn volume into a running tally of buying versus selling pressure. VWAP and anchored VWAP convert price and volume into an average cost, which marks where participants are in profit or loss. The volume profile goes further and asks at which prices trading concentrated, producing levels that behave as support and resistance. A caution that applies throughout: these are inferences. Volume says how much traded, not who initiated it, and every trade has both a buyer and a seller. The sign assigned to volume is a heuristic.

## 2. First-Principles Mechanics

### Volume as confirmation

Compare volume with its own average (for example 20 bars). A breakout should come with volume well above average, commonly 1.5x or more. A pullback in an uptrend should come with shrinking volume. Rising price on falling volume suggests fading participation; a high-volume bar with a small range (effort without result) suggests absorption by the other side.

### On-Balance Volume

OBV is a cumulative sum. If the close is above the previous close, add the bar's volume; if below, subtract it; if equal, add nothing:

OBV_t = OBV_{t-1} + V_t if C_t > C_{t-1}; OBV_{t-1} - V_t if C_t < C_{t-1}; OBV_{t-1} otherwise.

Its absolute level is meaningless because it depends on the start point. Only the slope and its agreement with price matter. OBV making a higher high with price confirms a breakout; price making a new high while OBV fails to is a bearish divergence. Because the full bar volume is assigned to the direction of the close regardless of how small the move was, OBV is crude.

### Accumulation/Distribution line

The A/D line weights volume by where the bar closed within its range, using the close location value:

CLV = ((C - L) - (H - C)) / (H - L), ranging from -1 (close at low) to +1 (close at high);
A/D_t = A/D_{t-1} + CLV x V.

A close at the midpoint adds nothing, even on heavy volume, and a zero-range bar (H = L) is skipped to avoid dividing by zero. A/D is smoother and more informative than OBV on bars with long wicks, but it ignores gaps because it uses only the current bar.

### VWAP and anchored VWAP

VWAP = sum(typical price x volume) / sum(volume), with typical price (H + L + C) / 3. Session VWAP resets each day and is the benchmark institutions are measured against; price above it implies the average buyer today is in profit. **Anchored VWAP** starts the same calculation at a chosen event, such as an earnings gap, a major swing low, or the start of a quarter, and shows the average cost of everyone who bought since that moment. When price returns to an anchored VWAP after a rally, it often attracts reaction because that average cost is the break-even for the group.

### Volume profile

A volume profile bins volume by price instead of by time. The **point of control (POC)** is the price bin with the most volume. The **value area** is the range around the POC holding about 70 percent of volume (roughly one standard deviation of a normal distribution): VAH is its top, VAL its bottom. **High-volume nodes (HVN)** are accepted prices where the market spent time and tends to rotate or stall; **low-volume nodes (LVN)** are rejected prices where price moves fast. Acceptance above the value area suggests continuation; failure to hold above and re-entry into the value area suggests a return toward the POC.

| Tool | Uses | Output | Strength | Weakness |
|---|---|---|---|---|
| Volume vs average | Volume only | Ratio | Confirms breakouts | Needs a baseline |
| OBV | Close direction, volume | Cumulative line | Divergence spotting | Crude sign rule |
| A/D line | Close location, volume | Cumulative line | Wick-aware | Ignores gaps |
| VWAP / anchored VWAP | Price and volume | Average cost level | Intraday benchmark, event cost basis | Anchor choice is subjective |
| Volume profile | Volume by price | POC, VAH, VAL, HVN/LVN | Structural levels | Depends on lookback and bin size |

## 3. Worked Numerical / Trace Example

**OBV.** Closes 50, 51, 50.5, 50.5, 52 with volumes 1,000, 1,200, 800, 900, 1,500, starting at 0 on the first bar.

1. Bar 2: close up, OBV = 0 + 1,200 = 1,200.
2. Bar 3: close down, OBV = 1,200 - 800 = 400.
3. Bar 4: close unchanged, OBV = 400.
4. Bar 5: close up, OBV = 400 + 1,500 = 1,900.

**A/D.** Bar A: H = 52, L = 48, C = 51, V = 2,000. CLV = ((51 - 48) - (52 - 51)) / 4 = (3 - 1) / 4 = 0.5, so A/D changes by +1,000. Bar B: H = 10, L = 9, C = 9.2, V = 500. CLV = (0.2 - 0.8) / 1 = -0.6, so A/D changes by -300. Heavy volume on a bar that closed mid-range moves A/D by zero, which is the point of the weighting.

**Anchored VWAP.** Three bars after an event with typical prices and volumes (100, 1,000), (101, 2,000), (99, 1,000). Sum of price x volume = 100,000 + 202,000 + 99,000 = 401,000; volume = 4,000; VWAP = 100.25. If price now trades at 102, buyers since the event are in profit by 1.75 on average, and a pullback to 100.25 is where that group breaks even.

**Volume profile.** Price bins and volumes: 99 = 1,000; 100 = 3,000; 101 = 5,000; 102 = 2,500; 103 = 1,500. Total = 13,000, so POC = 101 and 70 percent = 9,100. Grow the value area from the POC, each time adding the larger adjacent bin: start 5,000; add 100 (3,000 beats 2,500) to get 8,000; add 102 (2,500 beats 1,000) to get 10,500, which exceeds 9,100. Value area is 100 to 102, holding 10,500 / 13,000 = 80.8 percent (bin granularity prevents exactly 70 percent). Some platforms add two bins at a time; state which method you use.

**Trade.** Price closes at 102.20 above the VAH of 102 on twice average volume. Entry 102.20, stop 100.80 (back inside the value area near the lower half), risk per share 1.40. Account \$50,000, risk 1 percent = \$500, shares = 500 / 1.40 = 357. Target the next HVN above, say 105.00: reward 2.80, reward-to-risk = 2.0.

## 4. Minimal Code / Config / Execution Pattern

```python
import numpy as np
import pandas as pd


def obv(df: pd.DataFrame) -> pd.Series:
    direction = np.sign(df["close"].diff()).fillna(0.0)
    return (direction * df["volume"]).cumsum()


def ad_line(df: pd.DataFrame) -> pd.Series:
    rng = (df["high"] - df["low"]).replace(0, np.nan)
    clv = (((df["close"] - df["low"]) - (df["high"] - df["close"])) / rng).fillna(0.0)
    return (clv * df["volume"]).cumsum()


def anchored_vwap(df: pd.DataFrame, anchor_pos: int) -> pd.Series:
    sub = df.iloc[anchor_pos:]
    typical = (sub["high"] + sub["low"] + sub["close"]) / 3
    return (typical * sub["volume"]).cumsum() / sub["volume"].cumsum()


def volume_profile(df: pd.DataFrame, bin_size: float, value_area: float = 0.70) -> dict:
    typical = (df["high"] + df["low"] + df["close"]) / 3
    bins = (typical / bin_size).round() * bin_size
    prof = df["volume"].groupby(bins).sum().sort_index()
    poc = prof.idxmax()
    target = value_area * prof.sum()
    levels = list(prof.index)
    lo = hi = levels.index(poc)
    acc = prof.iloc[lo]
    while acc < target and (lo > 0 or hi < len(levels) - 1):
        below = prof.iloc[lo - 1] if lo > 0 else -1
        above = prof.iloc[hi + 1] if hi < len(levels) - 1 else -1
        if above >= below:
            hi += 1
            acc += prof.iloc[hi]
        else:
            lo -= 1
            acc += prof.iloc[lo]
    return {"poc": poc, "val": levels[lo], "vah": levels[hi]}


def volume_breakout_long(df: pd.DataFrame, n: int = 20, mult: float = 1.5) -> pd.Series:
    """Signal at close of bar t using only information through t-1 (no lookahead)."""
    prior_high = df["high"].rolling(n).max().shift(1)
    avg_vol = df["volume"].rolling(n).mean().shift(1)
    raw = (df["close"] > prior_high) & (df["volume"] > mult * avg_vol)
    return raw.shift(1).fillna(False)  # act on the next bar
```

The final signal is shifted so a position is taken only after the confirming bar has closed. Volume profile uses typical price as a proxy; with tick or one-minute data, bin the traded prices directly for accuracy.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Volume not normalized | "High volume" signals only near the open or close | Intraday volume has a U-shaped profile | Compare to same time-of-day average |
| OBV divergence traded alone | Early exits from healthy trends | Crude sign rule, long divergences | Require price structure break too |
| Wrong anchor | Anchored VWAP never respected | Anchor not tied to a real event | Anchor to earnings gaps, major swing points |
| Profile on thin data | POC jumps day to day | Too little volume or poor bin size | Use a meaningful lookback and a bin of about 0.1 to 0.25 ATR |
| Mistaking volume for direction | Treating big volume as bullish | Every trade has a buyer and a seller | Read volume with price location and close |
| Volume from the wrong venue | Volume looks unreliable | Spot FX and some crypto lack consolidated volume | Use futures or the venue's own volume |

**What breaks first in practice:** comparison baselines. A breakout at 10:00 compared with a full-day average looks weak, and the same bar at 15:55 compared with the same average looks strong. Traders then "learn" a volume rule that is really a clock effect. Normalizing by time of day removes most of this error.

## 6. Interview Angles

### [Easy] A stock breaks out above resistance. What does volume tell you?

The breakout is more credible if volume is clearly above its average, say 1.5x or more, because many participants committed at the new price. A breakout on below-average volume is more likely a thin-market push that fails and returns inside the range. I would also look at where the bar closed and whether the following pullback occurs on shrinking volume.

**Cross-questions to expect:** What baseline? (20-bar average, adjusted for time of day.) Can a good breakout have low volume? (Yes, but the odds are worse.)

**Trap:** Treating volume as directional; high volume means participation, not necessarily buying.

### [Medium] Compare OBV and the A/D line. When do they disagree?

OBV assigns the full bar volume by the sign of the close versus the prior close. The A/D line scales volume by where the bar closed within its own range. They disagree on bars with big moves but weak closes: a bar that rises 2 percent but closes at its low adds a full positive volume to OBV but a negative amount to A/D. They also differ on gaps, which OBV captures through the prior close and A/D ignores. I use disagreement as a flag to look at the bars, not as a signal in itself.

**Cross-questions to expect:** Can OBV be compared across stocks? (No, only slope and divergence.) Which is better for intraday? (A/D, as it reflects the close within the bar.)

**Trap:** Quoting the OBV level as if it meant something.

### [Hard] Price breaks above the value area high (102) and closes at 102.20 on 2x volume. Account \$50,000, 1 percent risk, stop at 100.80. Size the trade and say what invalidates the idea.

Risk per share is 102.20 - 100.80 = 1.40. Risk budget is \$500, so 500 / 1.40 = 357 shares, about \$36,500 notional, which is 73 percent of the account, so I would check buying power and the position limit before assuming the full size. The thesis is acceptance above the value area: price should hold above VAH, ideally retesting 102 as support on lower volume. Invalidation is a close back inside the value area, which signals a failed breakout and a likely rotation toward the POC at 101, so I would exit rather than wait for the stop if that happens on high volume. The next HVN gives the target; with a target of 105 the reward-to-risk is 2.0.

**Cross-questions to expect:** What if volume was high but the bar closed mid-range? (Lower conviction; wait for the retest.) How is the stop chosen? (Back inside the value area, beyond the retest low.)

**Trap:** Ignoring notional exposure and sizing only from risk per share.

## 7. Takeaways & Connections

- Volume measures participation, not direction; compare it with a baseline normalized by time of day.
- OBV adds or subtracts whole-bar volume by the sign of the close change; the A/D line scales volume by the close location (CLV, from -1 to +1).
- VWAP is sum(typical price x volume) / sum(volume); anchored VWAP gives the average cost since an event.
- Volume profile marks POC, the roughly 70 percent value area (VAH/VAL), and HVN/LVN levels that act as structure.
- Use volume to confirm price structure and breakouts, never as a standalone entry.

**Connections:** [Trend Indicators](01-trend-indicators.md) | [Volatility Indicators](03-volatility-indicators.md) | [Breakout Strategies](../07-trading-strategies/02-breakout-strategies.md) | [Position Sizing and Risk per Trade](../08-risk-management/01-position-sizing-and-risk-per-trade.md) | [Market Microstructure](../01-market-basics/06-market-microstructure.md) | [Module README](README.md)
