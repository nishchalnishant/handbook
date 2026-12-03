---
module: "Trading / Fundamental Analysis"
topic: "Macro Drivers"
subtopic: "Rates and equity duration, inflation and pricing power, the economic cycle, central bank and fiscal policy, FX, macro data calendar"
prerequisites: ["12-management-and-governance.md"]
difficulty: "intermediate"
tags: ["macro", "interest-rates", "duration", "inflation", "yield-curve", "monetary-policy", "fx"]
status: "unread"
---

# Macro Drivers

```mermaid
flowchart LR
    CB["Central bank policy"] --> R["Risk-free rate"]
    R --> W["Discount rate (WACC)"]
    W --> V["Equity value (1 / (r - g))"]
    CB --> C["Credit conditions"]
    C --> E["Earnings and defaults"]
    I["Inflation"] --> CB
    I --> M["Margins (pricing power)"]
    FX["Dollar strength"] --> E
    F["Fiscal policy"] --> E
```

## 1. The Problem & Intuition

Two companies with identical businesses can be repriced by 30% in a quarter without a single change in their operations. The cause is the environment: the rate at which cash flows are discounted, the cost of the inputs, the strength of the currency, and the availability of credit. Macro forces do not decide which company wins within a sector, but they set the tide that lifts or sinks valuation multiples and whole sectors at once. An analyst who studies only company filings is surprised by this; an analyst who tries to forecast macro precisely is surprised just as often. The workable position is between the two: identify the current regime, measure how each holding responds to a regime shift, and size positions accordingly.

The most important transmission channel is mechanical. Every valuation is a stream of future cash flows divided down by a discount rate, so the risk-free rate sits underneath every stock price. The size of the effect depends on how far into the future the cash flows sit, which is why the same rate move hits a 35x P/E growth stock far harder than a 12x P/E value stock.

## 2. First-Principles Mechanics

**Rates, WACC and equity duration.** The risk-free rate is the base of WACC. When it rises, WACC rises, present values fall, and multiples compress, all else equal. For a perpetuity growing at g, price = FCF1 / (r - g), so the proportional sensitivity to r is governed by 1 / (r - g), the equity duration in years. At r = 9% and g = 4%, duration is 1 / 0.05 = 20. At r = 9% and g = 6%, it is 1 / 0.03 = 33.3. The more value that sits in the distant future (high g relative to r), the longer the duration and the larger the loss per point of rate increase.

**Rates and business economics.**

| Channel | Effect on companies |
|---|---|
| Higher borrowing costs | Interest expense rises for leveraged firms; free cash flow falls |
| Consumer debt service | Mortgage, auto and card payments rise; discretionary spending falls |
| Dollar strength | Foreign revenue translates into fewer dollars for US multinationals |
| M&A hurdle rates | Deals harder to justify; deal multiples compress |
| Housing | Higher mortgage rates slow housing, then construction, home improvement and appliances |

**Rate-sensitive sectors.**

| Sector | Rates rising | Rates falling |
|---|---|---|
| Utilities | Negative (high debt, bond proxy) | Positive |
| REITs | Negative (debt-heavy, bond proxy) | Positive |
| Banks | Positive (net interest margin widens) | Negative |
| Insurance | Positive (investment income rises) | Negative |
| High-multiple tech | Negative (long duration) | Positive |
| Leveraged industrials | Negative | Positive |
| Consumer discretionary | Negative (debt-financed spending falls) | Positive |

**Reading the rate complex.** The federal funds rate is the overnight policy rate that anchors all others. The 10-year Treasury yield is the risk-free input in most DCFs; breakouts and trend changes in it matter. The 2-year/10-year spread is the yield curve: normally upward sloping, and when inverted (2-year above 10-year) it has historically preceded recessions by 6 to 18 months. The real rate (nominal minus inflation) measures actual restrictiveness: a high nominal rate with high inflation can be less restrictive than a moderate rate with low inflation. High-yield credit spreads over Treasuries measure credit stress; widening signals deteriorating conditions and rising distress risk.

**Inflation and pricing power.** Inflation is the stress test for a moat. Input costs (commodities, energy, labor) rising faster than output prices compress gross margins; wage inflation raises SG&A independent of revenue, hurting services such as restaurants and healthcare most. Nominal revenue is flattered (the same units at 5% higher prices is 5% growth), but only firms with pricing power sustain that without losing volume.

| Inflation regime | Equity implication |
|---|---|
| Low and stable (1-3%) | Supports high multiples |
| Moderate and rising (3-5%) | Mixed: pricing-power firms win, others lose |
| High (above 5%) | Rate-hike pressure, multiple compression, value over growth |
| Deflation (below 0%) | Real debt burden rises, revenues fall |

Monitor core CPI (excluding food and energy, more stable and closely watched), PPI (leads CPI by months; PPI rising faster than CPI signals margin squeeze), PCE (the Fed's preferred gauge, usually slightly below CPI), and TIPS breakeven inflation (the forward-looking market expectation).

**The economic cycle.** Expansion: GDP growing, unemployment falling, credit cheap (financials, discretionary, industrials, technology lead). Peak: growth maximal but decelerating, inflation rising, central bank tightening, multiples compress (energy and materials lead; rotation to defensives begins). Contraction: GDP falling (two consecutive quarters is a technical recession), credit tightening, defaults rising (staples, healthcare, utilities lead). Trough: GDP lowest, central bank easing, earnings at their low so valuations look expensive on trailing earnings and cheap on recovery earnings.

**Monetary policy.** The policy rate is the main lever. Quantitative easing (central bank bond purchases) injects liquidity and lowers long-term rates once the policy rate is near zero; quantitative tightening (letting bonds mature without reinvestment, or selling) drains it. Forward guidance moves markets even without a rate change, because prices embed the expected path (the dot plot). Transmission runs through four channels: the interest rate channel (cheaper borrowing), the asset price channel (higher prices, wealth effect), the credit channel (banks lend more), and the exchange rate channel (weaker dollar, more competitive exports). The CME FedWatch tool shows the market-implied probability of changes at upcoming FOMC meetings; a shift from 20% to 70% probability of a cut moves prices before the decision.

**Fiscal policy.** Expansionary policy (spending up or taxes down) supports demand; contractionary policy removes it. Stimulus boosts government-exposed sectors (infrastructure, defense, healthcare), and the Infrastructure Investment Act and Inflation Reduction Act are examples of programs that created sector tailwinds in construction, materials, clean energy and EVs. Tax changes act mechanically on earnings: moving the corporate rate from 21% to 25% cuts net income by 1 - 0.75/0.79, about 5.1%, with no change in pre-tax profit.

**Macro calendar.**

| Report | Frequency | What to watch |
|---|---|---|
| CPI / core CPI | Monthly | Year-over-year level and month-over-month acceleration |
| PPI | Monthly | Leading indicator of consumer inflation |
| Nonfarm payrolls | Monthly | Job creation versus expectations, unemployment trend |
| PMI | Monthly | Above 50 is expansion, below 50 is contraction; split manufacturing and services |
| ISM Manufacturing | Monthly | New orders, the forward-looking component |
| GDP | Quarterly | Real versus nominal, revisions |
| PCE deflator | Monthly | Fed's preferred inflation gauge |
| Consumer confidence | Monthly | Leading indicator for spending |
| 2/10 yield curve | Daily | Inversion signals recession risk |
| High-yield spreads | Daily | Credit stress |
| Dollar index (DXY) | Daily | Strong dollar hurts multinational earnings |

## 3. Worked Numerical / Trace Example

**Rate shock on two stocks.** Both have next-year free cash flow of \$5 per share. Stock A (value) has r = 9% and g = 3%; Stock B (growth) has r = 9% and g = 6%. Rates rise 200 bps so r becomes 11%.

1. Stock A before: 5 / (0.09 - 0.03) = \$83.33. After: 5 / (0.11 - 0.03) = \$62.50. Change: -25.0%.
2. Stock B before: 5 / (0.09 - 0.06) = \$166.67. After: 5 / (0.11 - 0.06) = \$100.00. Change: -40.0%.
3. Same cash flow, same rate move, 15 points of difference in loss, entirely from duration (16.7 versus 33.3 years).

**Currency translation.** A US company has revenue of \$100, operating costs of \$80 (all in dollars), operating profit of \$20, and 40% of revenue in foreign currencies. The dollar strengthens 10% against those currencies.

1. Foreign revenue falls 10% of \$40 = \$4, so revenue becomes \$96.
2. Costs remain \$80, so operating profit is \$16.
3. A 4% revenue decline became a 20% profit decline, because costs did not translate down with revenue. If half the costs were also foreign, the hit would be roughly halved.

**Real rate.** Policy rate 4.5% and core inflation 3.0% give an approximate real rate of 1.5%. If inflation drops to 2.0% with the policy rate unchanged, policy has tightened by one point without any action by the central bank.

## 4. Minimal Code / Config / Execution Pattern

```python
def perpetuity_price(fcf: float, r: float, g: float) -> float:
    if r <= g:
        raise ValueError("r must exceed g")
    return fcf / (r - g)


def rate_shock(fcf: float, g: float, r0: float, shock: float) -> dict:
    p0 = perpetuity_price(fcf, r0, g)
    p1 = perpetuity_price(fcf, r0 + shock, g)
    return {"duration": 1 / (r0 - g), "before": p0, "after": p1, "change": p1 / p0 - 1}


def fx_profit_hit(revenue: float, costs: float, foreign_share: float, usd_gain: float,
                  foreign_cost_share: float = 0.0) -> float:
    rev = revenue * (1 - foreign_share * usd_gain)
    cst = costs * (1 - foreign_cost_share * usd_gain)
    return (rev - cst) / (revenue - costs) - 1


def after_tax_change(old_rate: float, new_rate: float) -> float:
    return (1 - new_rate) / (1 - old_rate) - 1


if __name__ == "__main__":
    print(rate_shock(5, 0.03, 0.09, 0.02))
    print(rate_shock(5, 0.06, 0.09, 0.02))
    print(fx_profit_hit(100, 80, 0.4, 0.10))
    print(after_tax_change(0.21, 0.25))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Ignoring duration | Growth holdings fall far more than value in a rate rise | Cash flows concentrated in distant years | Compute 1 / (r - g) per holding; stress by +200 bps |
| Nominal-rate fixation | Misjudging policy stance when inflation moves | Using nominal instead of real rates | Track the real rate and TIPS breakevens |
| Curve-timing error | Rotating to defensives on inversion and underperforming for a year | Inversion leads recessions by 6-18 months, not days | Treat inversion as a tilt trigger, not an exit |
| Macro prediction trap | Large positions on a single forecast | Forecasts are unreliable and priced | Position for regimes and scenarios, not point forecasts |
| Currency blind spot | Profit misses with flat local sales | Translation and cost mismatch | Read segment revenue and hedging disclosures |
| Sector-proxy confusion | Utilities and REITs sold with rates despite stable earnings | Bond-proxy behavior | Separate discount-rate moves from fundamentals |

**What breaks first in practice:** the assumption that rates and discount rates move in isolation. In a regime change, rates, credit spreads, the dollar and sector leadership all reprice together, and the loss concentrates in long-duration assets and leveraged balance sheets, the same holdings that looked most attractive in the preceding low-rate regime.

## 6. Interview Angles

### [Easy] Why do rising rates hurt growth stocks more than value stocks?

Valuation is future cash flow divided by r - g. Growth stocks have high g relative to r, so more of their value sits in distant years and their equity duration is longer. A given rise in r cuts their present value proportionally more. A 35x P/E company falls more than a 12x P/E company on a 200 bps rise, even with identical fundamentals.

**Cross-questions to expect:** Which sectors benefit from rising rates? Why do banks gain until the curve inverts?

**Trap:** Saying growth falls because growth companies are riskier; the mechanism is duration, not business risk.

### [Medium] Compute the effect of a 200 bps rate increase on a stock with \$5 FCF, g = 6% and r = 9%.

Price moves from 5 / 0.03 = \$166.67 to 5 / 0.05 = \$100.00, a 40% decline; equity duration is 33.3 years versus 20 at g = 4%. A value stock with g = 3% falls 25%. I would present the result as a sensitivity range and note that real terminal growth and r are rarely independent: rates rising because of higher inflation can also lift nominal g, offsetting part of the loss.

**Cross-questions to expect:** How would inflation pass-through change g? What does this say about TV share of DCF value?

**Trap:** Holding g fixed when the rate move is driven by inflation.

### [Hard] The 2s10s curve inverts, credit spreads are stable, and PMI is above 50. How do you position?

Inversion has historically led recessions by 6 to 18 months, so it argues for a tilt rather than an exit. Stable spreads and PMI above 50 say the credit and activity channels have not yet turned. I would trim the most leveraged and long-duration holdings, keep quality cyclicals with strong balance sheets, add defensive exposure gradually, and set triggers: high-yield spreads widening sharply, PMI crossing below 50, or a shift in Fed language. Rotating fully now risks a year of underperformance.

**Cross-questions to expect:** Which indicator do you trust most if signals conflict? What would make you add risk back?

**Trap:** Treating inversion as an immediate sell signal.

## 7. Takeaways & Connections

- Every equity is a duration instrument: sensitivity to rates scales with 1 / (r - g), so growth stocks lose more per point.
- Use real rates, the 2s10s curve and high-yield spreads together; each alone misleads.
- Inflation tests moats: pricing power preserves margins, its absence compresses them.
- Currency and tax changes act mechanically on earnings and can be estimated directly (4% revenue decline became a 20% profit decline in the example).
- Use macro to set tilts and stress tests, not binary calls; regime changes take 6 to 18 months to play out.

**Connections:** [DCF Valuation](07-dcf-valuation.md), [Valuation Ratios](06-valuation-ratios.md), [Economic Moat](10-economic-moat.md), [Sector Rotation](14-sector-rotation.md), [Intermarket Analysis](../06-advanced-concepts/02-intermarket-analysis.md), [Drawdown and Portfolio Risk](../08-risk-management/03-drawdown-and-portfolio-risk.md).
