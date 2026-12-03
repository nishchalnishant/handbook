---
module: "Trading / Advanced Concepts"
topic: "Wyckoff Method"
subtopic: "Accumulation and distribution phases, springs, upthrusts, volume confirmation, cause and effect targets"
prerequisites: ["../02-price-action/04-range-vs-trend.md", "../05-indicators/04-volume-indicators.md"]
difficulty: "intermediate"
tags: ["wyckoff", "accumulation", "distribution", "spring", "upthrust", "volume-analysis"]
status: "unread"
---

# Wyckoff Method

```mermaid
flowchart LR
    A["Downtrend"] --> B["Accumulation (range)"]
    B -->|"Spring, SOS, LPS"| C["Markup"]
    C --> D["Distribution (range)"]
    D -->|"Upthrust, SOW, LPSY"| E["Markdown"]
    E --> B
```

## 1. The Problem & Intuition

A stock falls for months, then goes quiet and drifts sideways for six weeks between 90 and 100. Retail traders see a dull chart and leave. Then it drops to 88, everyone's stops trigger, and by the close it is back at 91. A week later it is at 104 and does not look back. Why did a stock stop falling at all, and why did the last drop reverse so abruptly?

Richard Wyckoff, working in the early twentieth century, proposed that large operators cannot buy or sell a big position without moving the price. To accumulate a million shares without pushing the price up against themselves, they need a period in which supply is absorbed gradually, usually within a range, and they need sellers to give up their shares. To distribute, they need eager buyers. The sideways range is therefore not "nothing happening"; it is the transfer of inventory from weak hands to strong hands (or the reverse), and price and volume leave a footprint of it.

Wyckoff personified the large operator as the "Composite Man", a useful fiction rather than a claim about one actor: ask what a rational large participant would do given the price and volume you see. The method gives a vocabulary of named events so that an ambiguous range becomes a sequence you can check off, and it identifies the point at which the final shakeout leaves the path of least resistance open.

## 2. First-Principles Mechanics

**Three underlying laws.** Supply and demand: price rises when demand exceeds supply and falls in the opposite case. Cause and effect: the size of a subsequent trend is proportional to the width of the range that preceded it, because the range is where the "cause" (accumulated position) is built. Effort versus result: volume is effort and price change is result; if heavy volume produces little price progress, the opposing side is absorbing it, and a move on thin volume is unlikely to last.

**Accumulation sequence** (after a downtrend). The classic events, in the order they tend to appear:

| Event | What happens | What it tells you |
|---|---|---|
| Selling climax (SC) | Panic selling on very high volume, wide spread | Exhaustion; large buyers start absorbing |
| Automatic rally (AR) | Sharp bounce as selling dries up | Defines the top of the range |
| Secondary test (ST) | Return to SC area on lower volume; holds | Supply is diminishing |
| Spring | Break below range low, then quick reversal into the range | Last shakeout; stops are run, buyers step in |
| Sign of strength (SOS) | Strong advance on rising volume through the range top | Demand now controls |
| Last point of support (LPS) | Pullback on low volume to broken resistance, now support | Final low-risk entry before markup |

**Distribution sequence** (after an uptrend) is the mirror: buying climax (BC) on high volume, automatic reaction, secondary test of the highs that fails to make a much higher high, **upthrust** (a spike above the range high that closes back inside), sign of weakness (SOW) on expanding volume, and last point of supply (LPSY), a weak bounce to broken support that becomes resistance before markdown.

**Phases.** Wyckoff organizes a range into phases A to E: A stops the prior trend (SC/BC), B builds the cause with oscillations and tests, C is the test of the extremes (spring or upthrust), D is the break in the new direction with SOS/SOW and LPS/LPSY, and E is the trend itself leaving the range. The spring or upthrust sits in phase C, which is why it is the highest-value event: it is both the last trap and the point where the stop can be tightest.

**Springs and upthrusts in detail.** A spring pushes below support, triggers sell stops and breakout shorts, and then reverses back inside. It is bullish only in an accumulation context. Volume tells the story: a break below on low volume followed by a reversal on higher volume suggests no real supply remains; a break on heavy volume that continues is a genuine breakdown, not a spring. An upthrust is the mirror above resistance and is bearish only in a distribution context. Variants matter: a shallow spring that barely penetrates and recovers immediately reflects strong demand, while a deep one that lingers is weaker and often needs a retest.

**Volume as the arbiter.** Climaxes (SC, BC) carry high volume; tests should show shrinking volume as supply or demand is exhausted; SOS and SOW should show expansion; LPS and LPSY pullbacks should be quiet. Volume that contradicts the price move is the warning.

**The Wyckoff approach versus naive range trading.**

| Approach | Entry | Stop | Weakness |
|---|---|---|---|
| Buy support naively | At the range low | Just below it | The spring takes the stop, then reverses |
| Wyckoff spring | After the break back inside | Under the spring low | Needs context, can misread a true breakdown |
| Breakout buy | On the break of range top | Inside the range | Upthrust in distribution traps it |
| Wyckoff LPS | Pullback after SOS | Below LPS | Smaller reward, higher confirmation |

## 3. Worked Numerical / Trace Example

Account \$50,000, risk per trade 1% = \$500.

1. **Phase A.** After a decline, a stock prints a selling climax low at 90 on 4 times average volume. The automatic rally tops at 100. The range is 90 to 100, width 10.
2. **Phase B.** Over five weeks price oscillates between about 91 and 99, with a secondary test at 91 on 40% of the climax volume. Supply is shrinking.
3. **Phase C.** A spring: price drops to 88 intraday (2 below the SC low), triggering stops, but closes at 91 with volume 1.5 times average. It reclaimed the range.
4. **Entry and stop.** Buy at 91.00 on the next session. Stop at 87.50, below the spring low with a 0.50 buffer. Risk per share = 91.00 - 87.50 = 3.50.
5. **Sizing.** 500 / 3.50 = 142.86, so 142 shares. Position = 142 x 91 = \$12,922.
6. **Target (cause and effect).** The range width is 10, and a simple projection from the range top gives 100 + 10 = 110. Reward per share = 110 - 91 = 19, so reward-to-risk = 19 / 3.50 = 5.4. A conservative first target is the range top at 100, giving 9 / 3.50 = 2.6.
7. **Invalidation.** If price breaks below 88 and holds for several sessions, the accumulation thesis is damaged and the position is exited. Max loss if stopped at 87.50 is 142 x 3.50 = \$497.

The trade works because the stop is only 3.5 below entry, whereas a trader who bought at the range low of 90 with a stop at 89 would have been stopped at the spring for a \$1 loss on every share and watched the stock leave without them.

## 4. Minimal Code / Config / Execution Pattern

A rule-based spring detector flags a bar whose low undercuts the prior range low but whose close recovers inside the range. The range low uses only prior bars (shifted), so there is no lookahead; the entry is the next bar.

```python
import pandas as pd

def detect_spring(df: pd.DataFrame, window: int = 30, vol_mult: float = 1.2) -> pd.DataFrame:
    """df: columns open, high, low, close, volume, indexed by date."""
    range_low = df["low"].rolling(window).min().shift(1)    # prior bars only
    range_high = df["high"].rolling(window).max().shift(1)
    avg_vol = df["volume"].rolling(window).mean().shift(1)

    undercut = df["low"] < range_low
    recovered = df["close"] > range_low
    volume_ok = df["volume"] > vol_mult * avg_vol

    out = df.copy()
    out["spring"] = undercut & recovered & volume_ok
    out["upthrust"] = (df["high"] > range_high) & (df["close"] < range_high) & volume_ok
    out["stop"] = df["low"].where(out["spring"])             # stop beyond spring low
    out["enter_next_bar"] = out["spring"].shift(1).fillna(False)
    out["range_height"] = range_high - range_low
    return out

if __name__ == "__main__":
    idx = pd.bdate_range("2024-01-01", periods=60)
    close = pd.Series([95 + (i % 5) for i in range(60)], index=idx, dtype=float)
    df = pd.DataFrame({"open": close, "high": close + 1, "low": close - 1,
                       "close": close, "volume": 1000.0}, index=idx)
    df.loc[df.index[50], ["low", "volume"]] = [80.0, 3000.0]
    print(detect_spring(df)["spring"].sum())
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Calling a breakdown a spring | Long into a real markdown, stop hit | Heavy-volume break that never reclaims the range | Require reclaim of the range and volume evidence; exit if the spring low fails |
| Hindsight labeling | Every chart looks like a clean Wyckoff pattern | Events are assigned after the fact; early on, counts are ambiguous | Pre-define rules; journal labels in real time |
| Reversing the context | Buying a spring inside a distribution | Ignoring the prior trend and where the range sits | Confirm prior trend, range location and volume footprint |
| Waiting forever | Missed moves, impatience, forced entries | Phases can last weeks or months | Trade the LPS or SOS if the spring is missed; accept fewer trades |
| Target overreach | Reward projections never reached | Cause-and-effect counts are approximate | Take partial profit at range top, trail the rest |

**What breaks first in practice:** objectivity. The framework has many named events and few strict definitions, so two experienced readers often label the same chart differently. This flexibility makes it easy to fit a story to price after the fact. Treat Wyckoff as a disciplined checklist for context and risk placement rather than a forecasting oracle, and measure results with a fixed rule set (as in the code above), not discretionary impressions.

## 6. Interview Angles

### [Easy] What is a spring and why is it considered a high-quality long entry?

A spring is a false breakdown below the lower boundary of an accumulation range that quickly reverses back inside. It runs the stops sitting below support, exhausting remaining sellers, and the quick recovery shows demand absorbing the supply. It offers a tight, logical stop (just below the spring low), so reward-to-risk is high compared with buying inside the range.

**Cross-questions to expect:** What volume pattern would you want on the break and on the reversal? What if price closes below the spring low?

**Trap:** Treating any break of support that bounces as a spring; context (prior downtrend, shrinking tests) is required.

### [Medium] How do you distinguish a spring from a genuine breakdown in real time?

Look at the reclaim and volume. A genuine breakdown tends to close below the range, show expanding volume on the way down and fail to recover within a few bars; the next rally into the broken support is rejected. A spring recovers back inside the range quickly, often with lower volume on the break and higher volume on the recovery. Because you cannot be certain, structure the trade so the answer is cheap: enter after the reclaim, stop just under the extreme, and exit if price returns below it and holds.

**Cross-questions to expect:** How long can you wait for a reclaim? Would you scale into the position?

**Trap:** Claiming volume alone is decisive; it is supporting evidence, not proof.

### [Hard] Size the spring trade from the example and evaluate the target.

With \$500 risk, entry 91 and stop 87.50, risk per share is 3.50, giving 142 shares (500 / 3.5 = 142.86, rounded down) and a maximum loss of 142 x 3.50 = \$497. The projected target from range width is 100 + 10 = 110, so reward-to-risk is 19 / 3.5 = 5.4. If the hit rate on such trades were only 30%, expectancy would be 0.30 x 5.4 - 0.70 = 0.92R per trade, still positive; at a 15% hit rate it would be 0.15 x 5.4 - 0.85 = -0.04R. Break-even win probability is 1 / (R + 1) = 1 / 6.4 = 15.6%. The estimate is only as good as the hit rate, which requires a rule-based sample, and the 110 projection is approximate, so partial profits at 100 are prudent.

**Cross-questions to expect:** How would you adjust if the spring undercut was 4 instead of 2? What if gap risk exists on a stop?

**Trap:** Quoting a high reward-to-risk figure without stating the win rate that supports it.

## 7. Takeaways & Connections

- Ranges are inventory transfers; price and volume reveal who is absorbing whom.
- Accumulation runs SC, AR, ST, spring, SOS, LPS; distribution mirrors it with BC, UT, SOW, LPSY.
- The spring or upthrust (phase C) offers the tightest stop; entry after the reclaim, stop beyond the extreme, target from range width or the next level.
- Volume must confirm: climaxes high, tests low, breaks on expansion.
- The method is interpretive and prone to hindsight; codify rules and test them.

**Connections:** [Range vs Trend](../02-price-action/04-range-vs-trend.md) | [Volume Indicators](../05-indicators/04-volume-indicators.md) | [Multiple Timeframe Analysis](01-multiple-timeframe-analysis.md) | [Smart Money Concepts](04-smart-money-concepts.md) | [Manipulation and Institutional Behavior](05-manipulation-and-institutional-behavior.md) | [Reversal Patterns](../04-chart-patterns/02-reversal-patterns.md)
