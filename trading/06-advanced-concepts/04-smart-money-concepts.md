---
module: "Trading / Advanced Concepts"
topic: "Smart Money Concepts (SMC)"
subtopic: "Order blocks, liquidity pools, fair value gaps, BOS and CHoCH, and an honest look at the evidence"
prerequisites: ["03-wyckoff-method.md", "../02-price-action/05-market-structure-shift.md"]
difficulty: "intermediate"
tags: ["smart-money-concepts", "order-blocks", "fair-value-gap", "liquidity", "bos-choch", "supply-demand"]
status: "unread"
---

# Smart Money Concepts (SMC)

```mermaid
flowchart TD
    A["Identify trend (HTF structure)"] --> B["Liquidity swept? (equal highs/lows)"]
    B -->|"Yes"| C["CHoCH on lower TF"]
    C --> D["Mark order block or FVG"]
    D --> E["Enter on retest, stop beyond zone"]
    B -->|"No"| F["Wait"]
```

## 1. The Problem & Intuition

Retail traders place stops under the obvious swing low, and price often wicks through that low, triggers the stops, then rallies. The sequence feels personal: "they hunted my stop." SMC is the vocabulary that grew up around that experience. It asks you to read charts as if you were a large participant who needs counterparties: where would I find enough opposing orders to fill a big position, and where has price left a footprint of my earlier activity?

The labels are order blocks (zones where large orders may have been placed), liquidity (clusters of resting stops), fair value gaps (price areas traded through so fast that little business was done) and structural markers (break of structure, change of character). The practical appeal is a concrete recipe: wait for a liquidity sweep, wait for a change of character, then enter at a marked zone with a tight stop.

An honest account must say what this is. SMC, popularized online largely through the "ICT" (Inner Circle Trader) material, is mostly a rebranding of older ideas under new names. Order blocks are supply and demand zones (the base before an impulsive move) or last-candle-before-breakout support and resistance. Liquidity sweeps are stop runs and false breakouts, which Wyckoff called springs and upthrusts. Fair value gaps are the familiar price gaps and three-bar imbalances. The claims that "smart money" deliberately hunts retail stops, and that these precise candle definitions mark institutional entries, are largely unfalsifiable and have weak empirical support: there is little rigorous, out-of-sample evidence that SMC entries beat simple structure-based rules after costs. The substantive kernel, that resting orders cluster at obvious levels and that fast moves can leave unfilled areas, is real and documented in order-flow research (for example, work on FX markets has found clustering of stop and take-profit orders near round numbers). The elaborate rule set built on top of it is where the evidence runs out.

## 2. First-Principles Mechanics

**Order block (OB).** Defined as the last opposing candle, or a small cluster, before a strong impulsive move. A bullish OB is the last down candle before a sharp up move, and the zone from its low to its high is expected to act as support on a retest; a bearish OB is the last up candle before a sharp down move, expected to act as resistance. The supposed mechanism is that large orders were placed there but not completely filled, so on return the unfilled remainder defends the level. Treat this as a hypothesis, not an observed fact: you cannot see unfilled orders on a candlestick chart. OBs are strongest in confluence with structure (for example an OB at a higher low in an uptrend) and after a liquidity sweep.

**Liquidity pools.** Stops cluster beyond obvious swing highs (buy stops for shorts and breakout entries) and below obvious swing lows (sell stops for longs). Equal highs or equal lows are called pools because many traders placed stops at the same visible level. A sweep is a spike through the level followed by reversal, producing a long wick. The structural reason is mundane: a stop order becomes a market order when triggered, so it provides liquidity for opposite-side trades to fill against. Whether the sweep is engineered or merely a side effect of cheap liquidity is a question the chart cannot answer. This is the same event Wyckoff describes as a spring or upthrust, see [Wyckoff Method](03-wyckoff-method.md).

**Fair value gap (FVG).** A three-candle pattern in which the first candle's range and the third candle's range do not overlap, leaving candle two's body strongly directional. A bullish FVG exists when the low of candle 3 is above the high of candle 1; the gap is the interval between them. A bearish FVG exists when the high of candle 3 is below the low of candle 1. The hypothesis is that one-sided flow left an imbalance that price returns to fill, either fully or partly. Gaps do often get revisited, but that is partly arithmetic: any price area is likely to be re-touched in a noisy series, so a hit rate must be compared to a control (random zones of the same size).

**Break of structure (BOS) and change of character (CHoCH).** BOS is a break of the prior swing high in an uptrend (or swing low in a downtrend), confirming continuation. CHoCH is the first break against the existing sequence, such as a lower low after a series of higher lows, and is used as the trigger that a reversal may be starting. These are the structural definitions from [Market Structure Shift](../02-price-action/05-market-structure-shift.md) under new labels.

**Mapping to older terms.**

| SMC term | Older equivalent | Evidence level |
|---|---|---|
| Order block | Supply/demand zone, base before impulse | Weak; definition subjective |
| Liquidity sweep | Stop run, spring, upthrust, false breakout | Moderate for stop clustering; weak for "engineered" |
| Fair value gap | Price gap, three-bar imbalance | Weak; reversion partly mechanical |
| BOS | Break of swing high or low | Standard price action |
| CHoCH | Market structure shift | Standard price action |
| Premium/discount | Range upper vs lower half | Heuristic |

**Entry logic as usually taught.** First establish higher-timeframe bias. Then wait for a sweep of a liquidity pool on a lower timeframe, a CHoCH confirming that the sweep rejected, and a return to an OB or FVG left by the displacement. Enter on the retest with the stop beyond the zone. The sequence is logically coherent as a way to buy after a stop run with a defined invalidation, and that is its real merit: forcing a defined stop and confirmation. What it does not give you is a demonstrated statistical edge.

## 3. Worked Numerical / Trace Example

Account \$50,000, risk 1% = \$500. A stock is in a daily uptrend. The trader waits for the following on the 15-minute chart.

1. **Sweep.** Equal lows at 98.00 sit under the market. Price spikes to 97.40 and closes back at 98.60. Liquidity taken.
2. **CHoCH and displacement.** Price then breaks the last lower high at 100.50 with three strong candles. The three-candle sequence is: candle 1 high 100.00, candle 2 a large green bar, candle 3 low 102.00. Bullish FVG = 100.00 to 102.00, width 2.00.
3. **Entry.** Price retraces; limit order at the midpoint 101.00.
4. **Stop.** Below the sweep low with buffer: 97.40 - 0.40 = 97.00. Risk per share = 101.00 - 97.00 = 4.00.
5. **Sizing.** 500 / 4.00 = 125 shares. Position \$12,625.
6. **Target.** Prior swing high at 109.00: reward = 8.00, reward-to-risk = 2.0.
7. **Honest expectancy.** Break-even win rate = 1 / (2.0 + 1) = 33.3%. If the filtered setup wins 45% of the time, expectancy = 0.45 x 2 - 0.55 = +0.35R. If, once costs and sample selection are accounted for, it wins 30%, expectancy = 0.30 x 2 - 0.70 = -0.10R. The framework does not tell you which of these you are in; only a logged, rule-based sample does.

## 4. Minimal Code / Config / Execution Pattern

Because SMC definitions are subjective, the useful discipline is to make them mechanical and test them against a control. The detector below marks FVGs and equal-low sweeps with no lookahead: each flag at bar `i` uses only bars up to `i`, and entries execute on the next bar.

```python
import pandas as pd

def smc_features(df: pd.DataFrame, pool_window: int = 20, tol: float = 0.001) -> pd.DataFrame:
    """df: columns high, low, close. Flags are known at close of bar i."""
    out = df.copy()
    # Bullish FVG: low[i] > high[i-2]; bearish FVG: high[i] < low[i-2]
    out["fvg_bull"] = df["low"] > df["high"].shift(2)
    out["fvg_bear"] = df["high"] < df["low"].shift(2)
    out["fvg_bottom"] = df["high"].shift(2).where(out["fvg_bull"])
    out["fvg_top"] = df["low"].where(out["fvg_bull"])

    # Liquidity sweep of prior swing low: undercut then close back above it
    prior_low = df["low"].shift(1).rolling(pool_window).min()
    swept = (df["low"] < prior_low * (1 - tol)) & (df["close"] > prior_low)
    out["sweep_low"] = swept

    # Signal: sweep occurred recently and a bullish FVG now forms
    recent_sweep = swept.rolling(10).max().fillna(0).astype(bool)
    out["setup_long"] = recent_sweep & out["fvg_bull"]
    out["entry_next_bar"] = out["setup_long"].shift(1).fillna(False)
    return out

if __name__ == "__main__":
    data = pd.DataFrame({
        "high": [101, 100, 100.0, 104, 105],
        "low": [99, 98, 97.4, 102, 103],
        "close": [100, 99, 98.6, 103.5, 104],
    })
    print(smc_features(data, pool_window=2)[["fvg_bull", "sweep_low", "setup_long"]])
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Hindsight zones | Every chart shows a perfect order block | Zones drawn after the move; many candidates, one is kept | Define the rule mechanically; mark zones only in real time |
| Zone overload | Dozens of FVGs and OBs; price always touches one | Too many levels so any touch looks like a signal | Test against random zones of equal size |
| Unfalsifiable narrative | Failed trade blamed on "manipulation" | Framework can explain any outcome | Pre-specify invalidation and track hit rate |
| Cost blindness | Backtest edge vanishes live | Tight stops on low timeframes, spread and slippage dominate | Include costs; prefer higher timeframes |
| Fake confluence | Low-quality setups feel high-conviction | Stacking many subjective signals | Limit to two conditions and count them in the journal |

**What breaks first in practice:** confidence outruns evidence. Social-media examples are curated, and a trader who studies cherry-picked winners underestimates how often the identical pattern simply fails. Because the stop is tight, the strategy usually has a low win rate and relies on high reward-to-risk, so a small sample can look brilliant or catastrophic. Treat SMC as a way to organize stop placement and structure, and verify any claim of edge with logged trades and costs.

## 6. Interview Angles

### [Easy] What is a fair value gap and how is it identified?

A fair value gap is a three-candle imbalance where the high of candle 1 and the low of candle 3 do not overlap (bullish case: low[3] above high[1]), leaving a price interval with minimal trading. Traders expect a retrace into it. Identification is mechanical and can be coded, which is a point in its favor for testing.

**Cross-questions to expect:** How often do FVGs get filled, and compared to what baseline? How do you handle partial fills?

**Trap:** Asserting that the fill is a law; gaps in noisy series are revisited for partly mechanical reasons.

### [Medium] A colleague says SMC proves institutions hunt stop losses. How do you respond?

Stops do cluster at obvious levels and, when triggered, become market orders that supply liquidity, so wicks through obvious highs and lows are expected without intent. Intent cannot be inferred from a candle. Evidence of clustering exists, but a systematic, profitable edge from trading the sweep-plus-CHoCH sequence needs out-of-sample testing with costs. I would use sweeps to place stops sensibly (beyond the cluster, or on closing basis) and to wait for confirmation, while treating the "hunting" narrative as unproven.

**Cross-questions to expect:** How would you design a test? What control would you use?

**Trap:** Dismissing the whole framework; the stop-clustering mechanics are real even if the story is overstated.

### [Hard] Compute whether an SMC entry with a 2R target is worth taking at a given hit rate.

Entry 101, stop 97, target 109 give risk 4 and reward 8, so R = 2. Break-even win rate is 1 / (R + 1) = 33.3%. At p = 0.45, expectancy = 0.45 x 2 - 0.55 = +0.35R, and with 125 shares (500 / 4) that is about \$175 per trade on average. At p = 0.30, expectancy = -0.10R, about -\$50. After a round-trip cost of, say, \$0.10 per share on 125 shares, or \$12.50 (0.025R), the break-even rises slightly. The deciding input is the measured hit rate for exactly this rule set, with confidence intervals: with 40 trades and p near 0.4, the standard error is sqrt(0.4 x 0.6 / 40) = 0.077, so the 95% band is roughly 0.25 to 0.55, wide enough to span both profit and loss.

**Cross-questions to expect:** How many trades do you need to distinguish 0.33 from 0.45? How would you correct for the number of rule variants you tried?

**Trap:** Quoting only the reward-to-risk and omitting the sample size needed to know the win rate.

## 7. Takeaways & Connections

- SMC largely repackages supply/demand zones, stop runs and gaps; the terms are new, the ideas mostly are not.
- Real kernel: resting stops cluster at obvious levels, and triggered stops supply liquidity.
- Weak links: unobservable "unfilled orders", subjective zone definitions and curated examples.
- Its best use is procedural: higher-timeframe bias, a sweep, structural confirmation, a defined stop.
- Make the definitions mechanical, include costs, and test against a control before trusting any edge.

**Connections:** [Wyckoff Method](03-wyckoff-method.md) | [Manipulation and Institutional Behavior](05-manipulation-and-institutional-behavior.md) | [Market Structure Shift](../02-price-action/05-market-structure-shift.md) | [Support and Resistance](../02-price-action/02-support-and-resistance.md) | [Overfitting and Robustness](../10-backtesting-and-systematic-trading/02-overfitting-and-robustness.md) | [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md)
