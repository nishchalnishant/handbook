---
module: "Trading / Price Action"
topic: "Support and Resistance"
subtopic: "Price memory, unfilled orders, touches, role reversal, level-based entries and stops"
prerequisites: ["01-trend-and-market-structure.md"]
difficulty: "beginner"
tags: ["price-action", "support", "resistance", "levels", "role-reversal", "risk"]
status: "unread"
---

# Support and Resistance

```mermaid
flowchart LR
    A["Price approaches level"] --> B{"Reaction?"}
    B -->|"Rejection candle"| C["Fade: trade the bounce"]
    B -->|"Close beyond level"| D["Breakout: enter or wait for retest"]
    D --> E["Old level flips role"]
    C --> F["Stop beyond the level"]
    D --> F
```

## 1. The Problem & Intuition

A price chart is a continuous auction, and yet it does not move uniformly. Price glides through some zones and stalls, reverses or explodes at others. A trader who treats every price as equal has no way to choose where to enter, where to place a stop or where to take profit; every decision becomes arbitrary, and arbitrary stops are what get clipped.

Levels solve this by pointing at the places where the order book is likely to be *different*. **Support** is a price region where buying interest has historically appeared, so price tends to bounce or stall there. **Resistance** is a region where selling interest has appeared, so price tends to reject or stall. They often sit at prior swing lows and highs, round numbers and high-volume nodes.

Why would a past price matter to a future one? Three mechanisms. First, **memory**: participants remember where price reversed and place orders there again. Second, **unfilled orders**: limit orders left at an earlier high or low are still resting, and they get filled when price returns. Third, **psychology and attention**: round numbers such as 100 or 50.00 and obvious swing points attract orders simply because everyone is looking at them. The same obviousness that makes a level useful also makes it a magnet for stops, which we revisit in the [Market Structure Shift](05-market-structure-shift.md) lesson.

## 2. First-Principles Mechanics

Think of a level as a zone with finite liquidity, not a line. At support there is a pool of resting buy orders. Each time price returns, some of that pool is consumed: sellers hit the bids, buyers get filled, and price bounces. If the pool is refilled by new participants who also remember the level, the level holds. If it is exhausted, the next sell order finds no bids and price falls through. This is why **more touches make a level more recognized but not safer**: every test uses up some of the resting liquidity, so a level tested four times is more likely to break on the fifth than one tested twice.

**Strength.** A level that produced a sharp, high-volume reversal is generally more significant than one that caused a tiny pause, because it shows a large imbalance of orders was waiting there. Age matters less than the quality of the reaction, but levels on higher timeframes carry more orders than levels on lower ones.

**Role reversal.** When resistance is broken decisively, traders who were short are underwater and buyers who missed the move have a reference. Both groups have reasons to buy a pullback to the old level, so former resistance often becomes support (and vice versa). The retest of a broken level is therefore a frequent, lower-risk entry for the breakout.

**Three ways to trade a level.** Fade it (buy support, sell resistance) with a stop beyond the level; trade the breakout on a close beyond it; or trade the retest after the break. In every case the stop goes *beyond* the level so that a clean break invalidates the trade, and the size is set from risk per trade: size = (account × risk%) / |entry − stop|.

| Approach | Entry | Stop | Target | Main risk |
|---|---|---|---|---|
| Long at support | Bullish candle or break of its high | Below the level | Next resistance or 1:2 R:R | Level finally breaks |
| Short at resistance | Rejection candle | Above the level | Next support | Level finally breaks |
| Breakout | Close beyond the level | Other side of the level | Measured move or next level | Fakeout |
| Retest | Pullback to the broken level holds | Beyond the retest low or high | Measured move | Retest never comes, or fails |

## 3. Worked Numerical / Trace Example

Price has touched 98.50 three times and held each time. On the fourth touch it prints a hammer with high 98.90 and a volume increase. Account 50,000, risk 1% = 500.

1. Entry: buy stop on a break of the hammer high, 98.90.
2. Stop: below the level at 98.20 (30 cents under 98.50 so a brief probe does not end the trade).
3. Risk per share = 98.90 − 98.20 = 0.70.
4. Size = 500 / 0.70 = 714.3, round down to 714 shares. Actual risk = 714 × 0.70 = 499.80.
5. Target at 1:2 R:R: 98.90 + 2 × 0.70 = 100.30, which should line up with the prior swing high. If the prior swing high is only at 99.60, reward is 0.70, or 1R, and the trade is not worth taking.
6. Outcome if target hit: 714 × 1.40 = 999.60, or +2R. If stopped: about −500, or −1R.

Now the breakout alternative. If price instead closes at 98.00 (below 98.50), the long idea is dead and the level is now potential resistance. A short on the retest to 98.50 with stop at 98.80 risks 0.50 per share, so 1,000 shares for 500 risk, with a target at the next support.

## 4. Minimal Code / Config / Execution Pattern

A simple way to find candidate levels is to cluster swing prices that fall within a tolerance and count touches. The tolerance is expressed as a fraction of price so it scales across instruments.

```python
import numpy as np


def cluster_levels(pivots, tol=0.003):
    """Group pivot prices within tol (fraction of price); return (level, touches)."""
    levels = []
    for p in sorted(pivots):
        if levels and abs(p - levels[-1]["mean"]) / levels[-1]["mean"] <= tol:
            levels[-1]["prices"].append(p)
            levels[-1]["mean"] = float(np.mean(levels[-1]["prices"]))
        else:
            levels.append({"prices": [p], "mean": p})
    return [(round(l["mean"], 2), len(l["prices"])) for l in levels]


def long_at_support(level, buffer, entry, account, risk_pct):
    stop = level - buffer
    size = int(account * risk_pct // (entry - stop))
    return {"stop": stop, "size": size, "target_2r": entry + 2 * (entry - stop)}


if __name__ == "__main__":
    print(cluster_levels([98.48, 98.52, 98.50, 101.2, 101.25, 104.9]))
    print(long_at_support(98.50, 0.30, 98.90, 50_000, 0.01))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Blind faith in a touch | Repeated stop-outs at "strong" levels | Treating levels as walls | Require confirmation (candle, volume) and always use a stop |
| Fakeout entries | Breakout reverses back inside the zone | Stops cluster beyond the level and get run | Wait for a close beyond, or add on a retest |
| Stop exactly on the level | Stopped by a one-tick probe | Everyone else's stop is there too | Place the stop beyond with a buffer |
| Over-drawn levels | Chart full of lines, every trade has an excuse | No ranking of levels | Keep higher-timeframe and high-reaction levels only |
| Late entry on exhausted level | Bounce fails after 4th or 5th test | Resting liquidity consumed | Reduce size on repeated tests, expect a break |

**What breaks first in practice:** the level itself, after repeated tests. The more obvious the level, the more traders have orders and stops around it, and the more likely a sweep through it precedes the real move. Treat levels as zones, size for the possibility of a break, and let a close beyond the zone decide.

## 6. Interview Angles

### [Easy] Why do support and resistance levels exist at all?

Because orders are not spread evenly across price. Participants remember reversal points, resting limit orders sit at prior highs and lows, and round numbers draw attention. When price returns, that concentration of orders creates a reaction. It is a statement about order flow and behavior, not a law.

**Cross-questions to expect:** Why do old resistances become support? Why do high-volume nodes matter? Are levels self-fulfilling?

**Trap:** Claiming levels are exact lines; they are zones with width.

### [Medium] A support level has been tested four times. Do you buy the fifth test?

Not automatically. Each test consumes resting buy orders, so repeated tests raise the chance of a break even though the level looks more valid. I would size down or wait for strong confirmation, and I would define in advance what a close beneath the zone means (exit, and possibly flip to the short side on a retest).

**Cross-questions to expect:** How do you tell absorption from exhaustion? What does volume at the touch tell you?

**Trap:** Equating the number of touches with strength.

### [Hard] You buy at 98.90 with a stop at 98.20 and want 1:2. The nearest resistance is 99.60. Take the trade?

Risk is 0.70, so 1:2 needs a target at 100.30, but resistance at 99.60 caps the expected reward at 0.70, only 1R. With a plausible hit rate near 50% the expectancy is roughly 0.5 × 1 − 0.5 × 1 = 0, and costs make it negative. I would pass, or wait for a deeper pullback that improves the risk, or require a close above 99.60 first.

**Cross-questions to expect:** What if you scale half off at 99.60 and trail the rest? How do you estimate hit rate?

**Trap:** Ignoring the next obstacle and calculating the target from an arbitrary multiple.

## 7. Takeaways & Connections

- Levels mark where orders cluster: memory, unfilled limit orders and attention.
- Treat levels as zones; touches show recognition, not safety, and each test uses up liquidity.
- Former resistance tends to become support after a decisive break.
- Place stops beyond the level and size from the stop distance.
- Check the next obstacle before accepting a target.

**Connections:** [Trend and Market Structure](01-trend-and-market-structure.md) | [Dynamic S/R and Trendlines](03-dynamic-support-resistance-and-trendlines.md) | [Range vs Trend](04-range-vs-trend.md) | [Pattern Psychology and Breakouts](../04-chart-patterns/01-pattern-psychology-and-breakouts.md) | [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md)
