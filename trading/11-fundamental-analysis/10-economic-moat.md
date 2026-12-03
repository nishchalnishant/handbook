---
module: "Trading / Fundamental Analysis"
topic: "Economic Moat"
subtopic: "Five moat sources, ROIC minus WACC spread, competitive advantage period and fade rates, wide vs narrow moat tests"
prerequisites: ["09-margin-of-safety.md"]
difficulty: "intermediate"
tags: ["economic-moat", "roic", "wacc", "competitive-advantage", "network-effects", "switching-costs"]
status: "unread"
---

# Economic Moat

```mermaid
flowchart LR
    A["Moat source (brand, cost, network, switching, scale/license)"] --> B["Pricing power or cost edge"]
    B --> C["ROIC above WACC"]
    C --> D["Economic profit (spread x capital)"]
    D --> E["Competitors attack"]
    E -->|"Moat holds"| C
    E -->|"Moat erodes"| F["ROIC fades to WACC"]
```

## 1. The Problem & Intuition

High returns attract competitors. If a business earns 20% on capital when investors demand 9%, rivals build capacity, cut prices, or copy the product until returns drop toward the cost of capital. Most businesses live out this cycle within a few years. A small number do not, and those are the ones where a DCF is allowed to assume high margins and ROIC for decades. The protective structure that stops competition from eroding returns is the economic moat. Buffett: "The most important thing to me is figuring out how big a moat there is around the business."

The analytical problem is that a moat is claimed far more often than it exists. A well-known brand that does not command a premium, or a market leader that is simply having a good cycle, will pass a casual inspection. The test must be financial and falsifiable: sustained ROIC above WACC (15% or more over ten-plus years, not just peak years), stable or expanding gross margins while peers face pricing pressure, price increases without volume loss, and customers repeatedly choosing the product over cheaper alternatives. Everything qualitative in this lesson is a hypothesis about why those numbers persist.

This is also where moat analysis connects to valuation. The moat decides how long excess returns last, and the length of that period decides how much of a company's value comes from its competitive advantage rather than from the capital it holds.

## 2. First-Principles Mechanics

**The financial definition.** Economic profit for a year is (ROIC - WACC) x Invested Capital. Value of a firm with no growth is Invested Capital plus the present value of future economic profit. A company earning exactly WACC creates no value beyond its capital base; a moat is the thing that keeps the spread positive. The key valuation variable is therefore the **competitive advantage period** (CAP), and the **fade rate** describes how the spread shrinks toward zero over it. Wide moat means the spread is expected to persist 20+ years; narrow means a real advantage that may erode within 10-20 years from technology change, competitive response, or shifting markets; no moat means returns compete down to the cost of capital within a few years.

**The five sources of moat.**

| Source | Mechanism | Evidence in the numbers | Examples | Main risk |
|---|---|---|---|---|
| Brand / intangibles | Customers pay a premium because the brand signals quality or status | Premium pricing for decades, gross margin above peers, low price elasticity | LVMH, Ferrari, Apple, Coca-Cola | Social backlash, quality failure, younger-demographic entrants |
| Cost advantage | Structurally lower unit cost: scale, process, logistics, cheaper inputs | Cost per unit below peers, top-of-range gross margin, can undercut and still profit | Costco, Amazon logistics, Copart, Nucor mini-mills | Scale advantages erode if a rival reaches similar scale; process/model advantages last longer |
| Network effects | Value rises with each user; direct, two-sided, or data feedback | Accelerating users without marketing spend, falling churn, competitors fail despite capital | Visa, Mastercard, Airbnb, LinkedIn, Booking.com | Multi-homing, regulation |
| Switching costs | Friction in money, time, risk or data to leave | Retention above 90% (B2B SaaS), net revenue retention above 100%, 5+ year relationships, multi-year contracts | Salesforce, ServiceNow, Veeva, Bloomberg, Rockwell | Migration tools, new platform shifts |
| Efficient scale / licenses / patents | Market supports only one or few players; or legal barrier | Local dominance with high margins, heavy entry capex, long regulatory approvals | Airports, pipelines, S&P Global, MSCI, patented drugs | Regulatory change, patent expiry |

Network effects come in three forms. Direct effects raise value with the user count itself (a phone network). Indirect or two-sided effects have two groups reinforcing each other (more cardholders attract more merchants; app store users attract developers). Data effects improve the product through usage. The incumbent is hard to dislodge because an entrant must attract both sides simultaneously, a cold-start problem that worsens as the incumbent grows.

Switching costs come in several kinds: financial (termination fees, integration sunk costs), learning and training (ERP workflows), data and compatibility (CRM migration), process integration (industrial automation), and social or standard-setting (the Bloomberg terminal). Customers rationally accept higher prices because the cost of staying is lower than the cost of leaving.

Patents give high margins during exclusivity (20 years from filing, but typically about 10-12 effective market years) after which generic competition commonly drives prices down 80-90%. Licenses (broadcast, banking charters, exchanges, spectrum) create scarcity but carry regulatory risk.

**Assessing moat strength.** Quantitative: ROIC persistently 15-30%+, gross margin stability when peers cut prices, revenue resilience in recessions, and retention rates. Qualitative: state in one sentence why customers pay a premium (if you cannot, the moat may not exist), estimate what it would cost a competitor to replicate it, check how it held up in past attacks, and decide whether it is widening or narrowing. The summary test: if a well-capitalized competitor spent \$5 billion to take share, would it (a) struggle and probably fail (wide), (b) take some share while the leader stays ahead (narrow), or (c) disrupt the business significantly (none)?

## 3. Worked Numerical / Trace Example

A business has invested capital of 1,000, ROIC of 20% (NOPAT 200), and WACC of 9%. The spread is 11 points, so year-one economic profit is 1,000 x 0.11 = 110. Hold capital constant and assume no growth, to isolate the moat effect.

**No fade (perpetual moat).** Value = NOPAT / WACC = 200 / 0.09 = 2,222. Equivalently, 1,000 capital + 110 / 0.09 = 1,000 + 1,222.

**Linear fade over N years.** Let the spread fall in a straight line to zero: spread in year t = 11% x (1 - t/N). For N = 10, economic profit runs 99, 88, 77, 66, 55, 44, 33, 22, 11, 0 (the sum is 11 x 45 = 495 undiscounted). Discounting each at 9% gives a present value of 367. Value = 1,000 + 367 = 1,367. For the other fade horizons:

| Competitive advantage period (linear fade) | PV of economic profit | Firm value | Premium to invested capital |
|---|---|---|---|
| 3 years (no moat) | 98 | 1,098 | 9.8% |
| 10 years (narrow) | 367 | 1,367 | 36.7% |
| 20 years (wide) | 614 | 1,614 | 61.4% |
| Perpetual | 1,222 | 2,222 | 122.2% |

Moving from a 3-year to a 20-year advantage period raises value by 47%, 1,614 / 1,098 - 1, with no change in today's ROIC. The valuation difference between a 15x and a 25x multiple on the same earnings is a statement about fade, not about this year's margin. Perpetual fade is never conservative: a single-year ROIC of 20% justifies only about 1,100 if competition arrives in three years.

## 4. Minimal Code / Config / Execution Pattern

```python
def value_with_fade(invested_capital: float, roic: float, wacc: float,
                    fade_years: int | None) -> float:
    """No-growth firm value: capital + PV(economic profit). fade_years=None means perpetual."""
    spread = roic - wacc
    if fade_years is None:
        return invested_capital + invested_capital * spread / wacc
    pv = 0.0
    for t in range(1, fade_years + 1):
        s = spread * (1 - t / fade_years)
        pv += invested_capital * s / (1 + wacc) ** t
    return invested_capital + pv


def moat_screen(roic_history: list[float], wacc: float, gross_margins: list[float]) -> dict:
    above = sum(r > wacc for r in roic_history) / len(roic_history)
    margin_trend = gross_margins[-1] - gross_margins[0]
    return {"years_above_wacc": above, "avg_roic": sum(roic_history) / len(roic_history),
            "margin_change": margin_trend}


if __name__ == "__main__":
    for n in (3, 10, 20, None):
        print(n, round(value_with_fade(1000, 0.20, 0.09, n), 1))
    print(moat_screen([0.22, 0.19, 0.21, 0.18, 0.20, 0.23, 0.17, 0.19, 0.21, 0.20], 0.09,
                      [0.55, 0.56, 0.56, 0.57, 0.58]))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Mistaking a cycle peak for a moat | ROIC high for 2-3 years then collapses | Cyclical profits or temporary supply shortage | Require 10+ years of ROIC above WACC through a downturn |
| Brand without pricing power | Well-known name but no premium, private labels compete | Awareness is not differentiation | Test gross margin versus peers and price elasticity |
| Scale confused with structural cost edge | Edge disappears when rival scales | Advantage depends only on size | Prefer process, model, or location advantages |
| Network that multi-homes | Users and merchants on several platforms | Low switching cost for participants | Check exclusivity, churn, and take-rate stability |
| Patent cliff | Revenue falls 80-90% post exclusivity | Moat was temporary by design | Model the CAP explicitly to patent expiry |
| Moat narrowing unnoticed | Margins slip a point each year | Competitive response or technology shift | Track the trend of the spread, not the level |

**What breaks first in practice:** the assumed fade period. Most DCFs implicitly give every company a perpetual moat through a terminal growth rate and terminal margin, so the error is concentrated in the terminal value. A moat that is real today can still be narrowing, which is why direction of the spread matters more than its level, and why a wide moat that is eroding is not the same asset as a stable wide moat.

## 6. Interview Angles

### [Easy] How do you tell a moat from a good quarter?

By persistence and comparison. I look for ROIC above WACC for ten or more years, including a recession, stable gross margins while peers face price pressure, and evidence of pricing power such as raising prices without volume loss. I also ask for a one-sentence explanation of why customers pay a premium; no clear sentence means no moat.

**Cross-questions to expect:** Which metric first? What if ROIC is high only because leverage is high? How do you adjust for goodwill?

**Trap:** Citing market share or brand recognition as the moat without financial evidence.

### [Medium] Rank network effects, switching costs and a patent as moats for a 20-year hold.

Network effects and switching costs are usually more durable because they strengthen with scale or embed in the customer's operations; a payments network or an ERP vendor compounds its advantage. A patent is a fixed-life asset: roughly 10-12 effective market years, then 80-90% price erosion from generics. For a 20-year hold the patent business needs a pipeline that replaces the cliff, so its CAP is a pipeline assumption, not a structural moat.

**Cross-questions to expect:** How does a data network effect differ from a scale advantage? Can a regulatory moat be removed?

**Trap:** Treating all moats as equally durable; durability is the variable that drives value.

### [Hard] Capital 1,000, ROIC 20%, WACC 9%. How much of the value comes from the moat, and how does a 10-year fade compare to a 20-year fade?

Value = capital plus PV of economic profit. The first-year economic profit is 110. With a 10-year linear fade to zero the PV is 367 and value is 1,367; with a 20-year fade the PV is 614 and value is 1,614; a perpetual spread gives 1,222 of PV and value 2,222. So the moat accounts for 27% of value at 10 years (367/1,367), 38% at 20 years (614/1,614), and 55% if perpetual. I would pay for the moat only up to the duration I can defend, and haircut a terminal margin that assumes perpetual returns.

**Cross-questions to expect:** What changes if the company can reinvest at the same ROIC? What if the fade is convex rather than linear?

**Trap:** Assuming growth is valuable without checking that incremental ROIC exceeds WACC; growth at ROIC equal to WACC adds nothing.

## 7. Takeaways & Connections

- A moat is financial: ROIC minus WACC, sustained for many years; value comes from spread times capital times duration.
- The five sources are brand, cost advantage, network effects, switching costs, and efficient scale or legal barriers; network effects and switching costs are usually the most durable.
- Wide, narrow and none translate to fade horizons of 20+, 10-20 and a few years, which change value more than today's margin.
- Direction matters: a widening or stable spread is a different asset from an eroding one.
- Inflation is the stress test for pricing power; see macro drivers.

**Connections:** [Margin of Safety](09-margin-of-safety.md), [Industry and Sector Analysis](11-industry-and-sector-analysis.md), [Management and Governance](12-management-and-governance.md), [DCF Valuation](07-dcf-valuation.md), [Profitability Ratios](04-profitability-ratios.md), [Macro Drivers](13-macro-drivers.md).
