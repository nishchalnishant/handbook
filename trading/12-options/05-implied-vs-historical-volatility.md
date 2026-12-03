---
module: "Trading / Options"
topic: "Implied vs Historical Volatility"
subtopic: "Realised volatility, implied volatility, expected move S sigma sqrt(T), volatility risk premium, VIX regimes, IV Rank, mean reversion, IV crush"
prerequisites: ["04-theta-and-vega.md"]
difficulty: "intermediate"
tags: ["options", "implied-volatility", "historical-volatility", "expected-move", "vix", "iv-rank", "volatility-risk-premium"]
status: "unread"
---

# Implied vs Historical Volatility

```mermaid
flowchart LR
    A["Past prices"] --> B["Historical volatility (HV)"]
    C["Option prices"] --> D["Implied volatility (IV)"]
    B --> E["Compare IV with HV"]
    D --> E
    E -->|"IV above HV"| F["Options rich: lean toward selling"]
    E -->|"IV below HV"| G["Options cheap: lean toward buying"]
    D --> H["Expected move = S x IV x sqrt(T)"]
```

## 1. The Problem & Intuition

Two traders look at the same 30-day ATM straddle on a \$100 stock quoted at \$5.72. One calls it expensive, the other cheap. They are not arguing about direction; they are arguing about how much the stock will actually move compared with what the price implies. Without a way to put "how much" in numbers, an options trader cannot tell whether an option is a bargain or a tax.

Volatility is that number. **Historical volatility** (HV, also called realised volatility) measures how much the stock *did* move. **Implied volatility** (IV) is the volatility the options market is *charging* for, extracted by inverting Black-Scholes from an observed option price. Edge in options trading is mostly about the gap between the two, and about whether that gap is a persistent premium or a warning that something is about to happen.

## 2. First-Principles Mechanics

### Historical volatility

Compute daily log returns r_t = ln(P_t / P_{t−1}), take the standard deviation over the lookback, and annualise with √252:

HV = σ_daily × √252

A 1.2% daily standard deviation gives 1.2% × √252 = 19.05%. Lookback matters.

| Lookback | Sensitivity | Typical use |
|---|---|---|
| 10-day | Very reactive | Short-term realised-vs-implied checks |
| 20-day | Moderate | Compare to 30-DTE IV |
| 30-day | Standard | Compare to the VIX (30-day measure) |
| 60-day | Slower | Longer-term context |

Always match the HV lookback to the option's remaining life. HV is backward-looking: it says nothing about an earnings release next week.

### Implied volatility and the expected move

IV is quoted as an annualised percentage and is forward-looking. It varies by strike and expiration (see [Volatility Skew and Surface](06-volatility-skew-and-surface.md)); the reference figure is usually ATM IV for the expiry. The one-standard-deviation expected move over T years is

Expected move = S × σ × √T

The stock is expected to finish inside that range roughly 68% of the time under the model. Scaling to common horizons (IV = 40%, S = \$100):

| Horizon | Formula | Value |
|---|---|---|
| Annual | S × IV | \$40.00 |
| Monthly | S × IV / √12 | \$11.55 |
| Weekly | S × IV / √52 | \$5.55 |
| Daily | S × IV / √252 | \$2.52 |

A quick market-implied shortcut: the ATM straddle price is about 0.8 × S σ √T (because E|Z| = 0.8 for a standard normal), so the straddle roughly equals 80% of the one-standard-deviation expected move.

### The volatility risk premium

On average IV exceeds subsequently realised volatility. The difference is the **volatility risk premium**, the compensation option sellers earn for bearing tail risk and providing insurance; equity-index studies often cite 2–5 vol points. That is why sellers win more often than buyers, and why a high win-rate short-vol strategy can still end in ruin when the rare tail arrives.

| Condition | Meaning | Who benefits |
|---|---|---|
| IV above HV | Options price in more movement than recently occurred | Sellers |
| IV about equal to HV | Fair pricing | Neutral |
| IV below HV | Options price in less than recent movement | Buyers |

HV is backward-looking, so IV above HV is not automatically a sell signal. An upcoming event (earnings, product launch, ruling) can legitimately push implied above realised, and the realised move can exceed it.

### VIX and term structure

The VIX is the 30-day implied volatility of S&P 500 options, the market's fear gauge. Rough regimes:

| VIX | Regime | Implication |
|---|---|---|
| Below 12 | Extreme complacency | Options very cheap; consider long vol |
| 12–16 | Low | Slightly favour buyers |
| 16–20 | Normal | Both sides viable |
| 20–25 | Elevated | Favour sellers |
| 25–35 | High | Strong seller edge, but gamma risk is high |
| Above 35 | Crisis | Selling tempting but dangerous; wait for stabilisation |

The VIX futures curve is normally in **contango** (near below far). **Backwardation** (near above far) signals acute stress and often coincides with the richest short-dated premium, but also the most dangerous.

### Mean reversion, IV Rank and IV Percentile

Volatility mean-reverts: high-vol regimes are followed by calmer ones and vice versa. High IV attracts sellers who supply options and push IV down; low IV deters sellers while hedging demand builds until a catalyst spikes it. So do not sell into the first sign of a spike (wait for it to peak) and do not buy volatility in a long low-IV regime, because cheap can stay cheap for months.

IV Rank places current IV in its 52-week range:

IVR = (IV − 52-week low) / (52-week high − 52-week low) × 100

For a 20%–60% range with IV at 45%, IVR = 25/40 = 62.5%, which is elevated. IV Percentile counts the share of days with lower IV and is not dominated by one spike.

| IVR | Strategy bias |
|---|---|
| Above 50% | Sell premium: credit spreads, iron condors, short strangles, covered calls |
| 30–50% | Neutral: debit spreads acceptable; avoid naked long or short vol |
| Below 30% | Buy premium: debit spreads, long straddles or strangles with a catalyst |

These are guidelines, not laws. Combine them with the catalyst calendar, term structure and stock-specific context.

### IV crush

Implied volatility rises into scheduled events and collapses when the uncertainty resolves. After the event the options market has no more uncertainty to price, so extrinsic value is repriced immediately (see [Theta and Vega](04-theta-and-vega.md)).

| Situation | Action |
|---|---|
| IV spikes well above HV, no event pending | Sell short-term options to capture mean reversion |
| IV below HV, event approaching | Avoid selling; realised may exceed implied |
| IV crush just occurred | Fresh premium selling is more reasonable; IV has reset |
| Long low-vol regime | Hedge with cheap puts; avoid selling premium at record-low prices |

## 3. Worked Numerical / Trace Example

Base case: S = 100, K = 100, T = 30/365 = 0.0822 years, r = 5%, IV = 25%.

**Expected move.** 100 × 0.25 × √0.0822 = 100 × 0.25 × 0.2867 = **\$7.17**. So the market implies a 68% range of roughly \$92.83 to \$107.17 at expiry. The ATM straddle is 3.06 + 2.65 = \$5.72, and 0.8 × 7.17 = \$5.73, confirming the shortcut.

**Variance premium trade.** You sell the 30-day ATM straddle at IV 25% for \$5.72 (\$572 per contract pair). Suppose realised volatility over the period is 18%. The straddle would have been worth about \$4.12 at 18% IV, so the expected edge is roughly 5.72 − 4.12 = \$1.60 per share, \$160 per straddle, before the noise from the path and hedging costs. If instead the stock realises 32% (\$7.31 of fair straddle value), you lose about \$1.59 per share. The payoff is asymmetric in the tail: the loss grows without bound as realised volatility explodes.

**IV versus HV reading.** Stock A: IV 28%, 30-day HV 18%, no event. Implied is 10 points above realised, so options look expensive; lean towards selling defined-risk premium. Stock B: IV 55%, HV 70%. The stock is moving more than the market prices, so options look cheap; if it has a catalyst, buying is reasonable.

**IV Rank.** 52-week IV range 20%–60%, current 45%. IVR = (45 − 20) / (60 − 20) = 62.5%. Elevated, so sell premium.

**IV crush.** A 7-day ATM option at 60% IV (\$3.36 call) reprices to \$1.70 after IV falls to 30% with the stock unchanged, a 49% loss. The straddle's market-implied move before the event is \$6.63; compare that to the historical earnings move for the stock.

## 4. Minimal Code / Config / Execution Pattern

```python
import math
import statistics


def historical_vol(closes, lookback=20, trading_days=252):
    """Annualised close-to-close volatility from the last `lookback` returns."""
    rets = [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes))]
    window = rets[-lookback:]
    return statistics.stdev(window) * math.sqrt(trading_days)


def expected_move(spot, iv, days, basis=365):
    """One standard deviation move over `days` calendar days."""
    return spot * iv * math.sqrt(days / basis)


def iv_rank(current, low, high):
    return (current - low) / (high - low) * 100.0


if __name__ == "__main__":
    closes = [100, 101, 99.5, 100.8, 102, 101.2, 100.1, 101.9, 103, 102.1,
              101.0, 102.5, 103.8, 102.9, 101.7, 102.2, 103.4, 104.0, 102.8, 103.5, 104.2]
    print(round(historical_vol(closes, 20), 4))
    print(round(expected_move(100, 0.25, 30), 2))  # 7.17
    print(iv_rank(45, 20, 60))                    # 62.5
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Selling because IV exceeds HV | Large loss through earnings | HV is backward-looking; the event was not in the window | Check the catalyst calendar; use defined risk |
| Buying volatility early | Months of decay in a low-IV regime | Cheap can stay cheap | Buy only with a catalyst or after IVR is very low |
| IVR misread | IVR looks low after a crash year | One extreme spike inflated the 52-week high | Cross-check IV Percentile |
| Wrong HV window | Apparent edge disappears | Lookback does not match the option's life | Use 20-day for 30-DTE comparisons |
| Mismatched day-count | Expected move differs by 5% | Mixing 252 and 365 | State the basis explicitly |
| Selling into backwardation | Short strangle hurt as stress persists | Near-term IV elevated for good reason | Wait for stabilisation or use spreads |

**What breaks first in practice:** the assumption that the premium is free money. The volatility risk premium is real on average, but it is earned through rare and violent losses. A strategy that sells every month at IVR above 50% will look excellent until a gap or regime shift takes back years of income.

## 6. Interview Angles

### [Easy] What is the expected move for a \$100 stock at 25% IV over 30 days?

S σ √T = 100 × 0.25 × √(30/365) = \$7.17, a one-standard-deviation range holding about 68% of the time. The ATM straddle is close to 80% of that figure.

**Cross-questions to expect:** Why 68%? (Normal distribution within one SD.) Why is the straddle 0.8 of it? (Mean absolute deviation of a normal is about 0.8 SD.)

**Trap:** Using √252 with calendar days or mixing bases.

### [Medium] IV is 28% and 30-day HV is 18%, but earnings are in 5 days. Do you sell the straddle?

Not blindly. The 30-day HV window excludes the event, so the 10-point gap partly reflects a legitimate earnings premium. Compare the straddle price with the stock's average historical earnings move. If the straddle exceeds that history, a defined-risk short (iron condor or iron butterfly) has positive expectancy. If it is below history, you would be selling cheap insurance.

**Cross-questions to expect:** How do you size it? (By max loss on the spread.) What if IV crush has not occurred but the stock moved? (You are subject to gamma and delta.)

**Trap:** Assuming IV above HV equals a free edge.

### [Hard] Why can a strategy that sells every month at IVR above 50% have a positive expectation and still ruin a trader?

The volatility risk premium means average IV exceeds average realised, so mean payoff is positive. But the distribution is negatively skewed: many small wins and rare large losses scaled by gamma and vega in a volatility spike. Position size set by premium collected rather than max loss turns a rare event into ruin. Control it with defined-risk structures, a vega cap and sizing to loss.

**Cross-questions to expect:** How would you measure the premium? (Compare ATM IV with subsequently realised vol.) What if IVR is high because the market has already crashed? (The regime may persist; skew and gamma risk are largest.)

**Trap:** Confusing high win rate with high expectancy.

## 7. Takeaways & Connections

- HV measures what happened; IV is what the market charges for what might happen.
- Expected move = S σ √T; the ATM straddle is about 0.8 of it.
- On average IV exceeds realised volatility (the volatility risk premium), but the premium is paid for tail risk.
- IVR above 50% leans toward selling and below 30% toward buying; always add the event calendar.
- IV crush after events can punish option buyers even when the direction is right.

**Connections:** [Theta and Vega](04-theta-and-vega.md); [Volatility Skew and Surface](06-volatility-skew-and-surface.md); [Volatility Strategies](09-volatility-strategies.md); [Options with Fundamental Analysis](13-options-with-fundamental-analysis.md) for earnings; [Volatility Indicators](../05-indicators/03-volatility-indicators.md); [Module README](README.md).
