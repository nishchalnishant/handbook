---
module: "Trading / Fundamental Analysis"
topic: "Sector Rotation"
subtopic: "Business cycle phases, cyclical versus defensive versus growth sectors, relative strength and credit signals, top-down process"
prerequisites: ["13-macro-drivers.md"]
difficulty: "intermediate"
tags: ["sector-rotation", "business-cycle", "relative-strength", "top-down", "defensive-sectors", "yield-curve"]
status: "unread"
---

# Sector Rotation

```mermaid
flowchart LR
    E["Early cycle (recovery, rate cuts)"] --> M["Mid cycle (expansion)"]
    M --> L["Late cycle (peak, rate hikes)"]
    L --> R["Recession (contraction)"]
    R --> E
```

## 1. The Problem & Intuition

An investor who selects excellent companies can still lag the index for years if those companies sit in the wrong sector for the macro regime. Sectors respond differently to the same shock: a rate cut lifts utilities and long-duration tech, a recession lifts staples and healthcare, an inflation spike lifts energy and materials. Sector rotation is the practice of tilting exposure toward sectors whose economic sensitivity matches the current and expected regime.

The idea is old and the evidence is only partial. The standard mapping of sectors to phases was popularized by Sam Stovall at Standard & Poor's, and it is a widely taught but imperfectly consistent empirical pattern, not a law. Regime changes take 6 to 18 months to materialize and are visible only in hindsight, so the practical use of rotation is to set tilts and risk limits, not to flip the portfolio between binary states.

## 2. First-Principles Mechanics

Three forces determine sector behavior: sensitivity of revenue to GDP (cyclical versus defensive), sensitivity of valuation to rates (equity duration, see the previous lesson), and commodity exposure. A sector's leadership phase is the point where those sensitivities line up with the macro regime.

**The business cycle phases.** Rankings follow the classic model; star counts indicate relative historical strength.

| Phase | Macro backdrop | Leaders (strongest first) | Typical curve and policy signal |
|---|---|---|---|
| Early cycle (recovery) | GDP bottoming, rate cuts, credit easing | Financials, Consumer Discretionary, then Technology, Industrials | Steep curve, easing policy |
| Mid cycle (expansion) | Steady growth, earnings expanding | Technology, then Materials, Energy, Industrials, with Consumer Discretionary weaker | Moderately steep curve |
| Late cycle (peak) | GDP peaking, inflation up, rate hikes | Energy, then Materials, Industrials, with Healthcare weaker | Flattening curve, tightening policy |
| Recession (contraction) | GDP falling, credit tightening | Staples, Healthcare, Utilities, then Telecom; Financials weakest | Inverted then re-steepening curve |

**Cyclical sectors.** Financials benefit early and mid cycle from loan demand, recovering credit quality and a widening net interest margin; in recession they suffer credit losses, weak loan growth and a flat or inverted curve. Key metrics are net interest margin, provisions and book value growth. Consumer Discretionary rises with confidence and employment; distinguish online retail (structural growth, less cyclical) from traditional retail, and luxury (resilient wealthy customer base) from value retail (squeezed). Watch same-store sales, confidence and card spending. Industrials peak mid to late cycle as corporate capex and infrastructure spending arrive; backlogs drain in recession and capex is cut aggressively. Defense is less cyclical, driven by geopolitical spending. Watch PMI, industrial production and durable goods orders. Materials peak late in expansions when demand is highest and supply is slow to respond, then fall sharply in recession; watch copper, iron ore, aluminum, inventories and the CRB index. Energy often peaks late in expansion with inflation, and companies cut capex rapidly in recession; watch crude and gas prices, E&P capex cycles and OPEC policy. Technology splits: capex-intensive hardware and semiconductors are early cycle because companies upgrade early in a recovery, while software with recurring subscription revenue is more defensive. Watch book-to-bill, PC and server shipments, cloud growth.

**Defensive sectors.** Demand is inelastic. Staples (food, beverages, tobacco, household products) hold revenue across cycles; watch organic volume, price versus volume mix and private label competition. Healthcare is non-discretionary, though sub-sectors differ: pharma carries patent cliff and blockbuster concentration risk, biotech carries binary trial risk, insurers face medical loss ratio regulation, hospitals face reimbursement pressure. Utilities are regulated monopolies with near-guaranteed demand and are the most bond-like equities; they are the most rate-sensitive sector because rising long rates make their dividend yields less attractive. Watch rate case outcomes and grid capex. Telecom has subscription revenue and high switching costs but heavy debt, which makes it rate-sensitive; watch ARPU, churn and capital intensity.

**Three categories.**

| Category | Economic sensitivity | Rate sensitivity | Best environment |
|---|---|---|---|
| Defensive | Low | Moderate (dividends compete with bonds) | Recessions, slowdowns |
| Cyclical | High | Moderate | Early to mid expansion |
| Growth | Low to medium (secular, not cyclical) | High (long duration) | Low-rate, high-growth macro |

Growth sectors are driven by secular trends but their multiples rest on distant cash flows: in a falling-rate regime they rally strongly, in a rising-rate regime they compress even with strong fundamentals.

**Rotation signals.** Relative strength is the ratio of a sector ETF to the broad index (for example XLK/SPY); a rising ratio is outperformance, and sustained divergence signals rotation. Sectors that have led for 3 to 6 months tend to keep leading until a clear regime change; chasing the latest one-month winner is noisier. ETF flows add confirmation: sustained inflows to defensives (XLP, XLV, XLU) with cyclical outflows price in recession, while the reverse is risk-on. Credit leads equity: high-yield spreads widen before equities sell off; a moderate widening of investment-grade spreads signals slowdown concern, while a spike in high-yield spreads signals credit-crunch risk. Curve shape: steep (long rates well above short) is stimulative and favors banks in early and mid cycle; flat is late cycle with margins compressing; inverted has preceded recessions by 6 to 18 months and argues for rotating toward defensives.

**Top-down process.** Assess the regime (cycle position, Fed direction, inflation trend using CPI, PMI, curve and spreads); identify favored sectors; drill into industries with the best competitive structure using the five forces; select stocks with the best moats, management and valuation; then monitor for regime change with alerts on the curve, PMI inflections, Fed language and spread widening.

## 3. Worked Numerical / Trace Example

**Relative strength.** A technology ETF rises from \$200 to \$230 while the index rises from 500 to 525 over the same window.

1. Sector return: 230 / 200 - 1 = 15.0%. Index return: 525 / 500 - 1 = 5.0%.
2. Ratio: 200 / 500 = 0.4000 at the start, 230 / 525 = 0.4381 at the end. Change: 0.4381 / 0.4000 - 1 = 9.52%.
3. The same figure from returns: 1.15 / 1.05 - 1 = 9.52%. The ratio line is rising, so the sector is outperforming. Note it is a ratio of growth factors, not the 10-point difference in raw returns.

**Sizing a tilt.** Benchmark weight 10%, overweight 3 points to 13%. If the sector outperforms by 9.52%, the active contribution is 0.03 x 9.52% = 0.29 percentage points of portfolio return. If the call is wrong and the sector lags by the same amount, the cost is 0.29 points. This is why tilts of a few points are consistent with the evidence quality: a single correct call is worth a fraction of a point, while a binary switch of 30 points risks nearly three points per 9.5% miss.

**Phase check.** Observations: curve inverted for 4 months, high-yield spreads stable, PMI at 52, inflation at 3.4% and falling. This reads as late cycle with no credit stress yet: modest underweight in cyclical consumer and high-multiple growth, no panic rotation into utilities.

## 4. Minimal Code / Config / Execution Pattern

```python
PHASE_LEADERS = {
    "early": ["Financials", "Consumer Discretionary", "Technology", "Industrials"],
    "mid": ["Technology", "Materials", "Energy", "Industrials"],
    "late": ["Energy", "Materials", "Industrials", "Healthcare"],
    "recession": ["Consumer Staples", "Healthcare", "Utilities", "Telecom"],
}


def relative_strength(sector_prices: list, index_prices: list) -> list:
    return [s / i for s, i in zip(sector_prices, index_prices)]


def rs_momentum(rs: list, lookback: int) -> float:
    """Change in the ratio over lookback bars, using data up to and including the last bar."""
    return rs[-1] / rs[-1 - lookback] - 1


def rank_sectors(prices: dict, index: list, lookback: int) -> list:
    scores = {k: rs_momentum(relative_strength(v, index), lookback) for k, v in prices.items()}
    return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)


def tilt_contribution(active_weight: float, relative_return: float) -> float:
    return active_weight * relative_return


if __name__ == "__main__":
    print(rank_sectors({"tech": [200, 215, 230], "util": [100, 99, 98]}, [500, 510, 525], 2))
    print(tilt_contribution(0.03, 0.0952))
```

Signals computed through bar t should be traded at bar t+1 when testing; the function above deliberately reads only past and current data.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Over-precise timing | Months of underperformance after rotating early, or missed move after rotating late | Regime changes take 6-18 months | Scale tilts in stages; use multiple signals |
| Macro over quality | Owning weak cyclicals because the cycle is "early" | Ignoring company-level quality | Keep moat, balance sheet and valuation screens inside each sector |
| Churning | Costs and taxes erode alpha | Binary switches on noisy signals | Set tilts of a few points with rebalancing bands |
| Secular versus cyclical confusion | Rotating a whole sector at once | Hardware is cyclical, cloud software is secular | Split sub-industries |
| Treating the model as law | Surprise when leaders differ from the table | Historical mapping is imperfectly consistent | Use as a prior, confirm with relative strength and credit |
| Chasing one-month winners | Buying after a spike, reversal | Short-window noise | Use 3-6 month relative strength |

**What breaks first in practice:** the rotation timetable. The cycle table assumes an orderly sequence, but supply shocks, policy interventions and synchronized global events skip or compress phases, so a sector's textbook phase arrives early, late, or not at all, and the portfolio is left with a tilt calibrated to the wrong regime.

## 6. Interview Angles

### [Easy] Which sectors typically lead in a recession and why?

Consumer staples, healthcare and utilities, because demand is inelastic and revenue is recurring. People still buy food and treatments regardless of GDP. Utilities also gain when rates fall in recession. Financials and other cyclicals lag due to credit losses and weak demand.

**Cross-questions to expect:** Why can utilities fall even in a recession? Where does telecom fit?

**Trap:** Forgetting that utilities are rate-sensitive; a recession with rising long rates can still hurt them.

### [Medium] The curve has been inverted for four months, HY spreads are stable, PMI is 52. Do you rotate to defensives?

Inversion leads recessions by 6 to 18 months, and the credit and activity channels have not turned. I would tilt gradually: trim leveraged and long-duration holdings, keep high-quality cyclicals, add defensive weight in stages, and set triggers (HY spread spike, PMI below 50, Fed language shift). A single signal is not enough to justify a binary switch.

**Cross-questions to expect:** What is the cost if you are early by a year? Which signal leads credit or the curve?

**Trap:** Treating inversion as a timing signal for an immediate exit.

### [Hard] Your technology ETF is up 15% while the index is up 5%. You hold a 3-point overweight on a 10% benchmark weight. What is the contribution, and how do you judge whether to add?

Relative performance is 1.15 / 1.05 - 1 = 9.52%, so the active contribution is 0.03 x 9.52% = 0.29 points. Adding depends on why it is outperforming: sustained 3 to 6 month relative strength with rate cuts supports the move; a one-month spike driven by a single event does not. I would check the hardware versus software split, the sector's equity duration against my rate view, and ETF flows, and I would cap the overweight so a reversal costs a fraction of a point.

**Cross-questions to expect:** How does equity duration change your view? How big should a tilt be given the evidence?

**Trap:** Computing relative performance as 15% - 5% = 10% and ignoring compounding.

## 7. Takeaways & Connections

- Sector leadership follows the phase of the cycle, rate regime and commodity cycle, but the mapping is an imperfect prior, not a law.
- Defensive sectors have inelastic demand; cyclicals follow GDP and credit; growth is secular but long-duration and rate-sensitive.
- Confirm with relative strength over 3 to 6 months, ETF flows, curve shape and high-yield spreads.
- Run the process top-down (regime, sector, industry, stock) and never trade macro themes at the expense of company quality.
- Size tilts in points, not switches; timing errors are the dominant risk.

**Connections:** [Macro Drivers](13-macro-drivers.md), [Industry and Sector Analysis](11-industry-and-sector-analysis.md), [Economic Moat](10-economic-moat.md), [Intermarket Analysis](../06-advanced-concepts/02-intermarket-analysis.md), [Multiple Timeframe Analysis](../06-advanced-concepts/01-multiple-timeframe-analysis.md), [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md).
