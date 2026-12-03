---
module: "Trading / Fundamental Analysis"
topic: "Industry and Sector Analysis"
subtopic: "Porter five forces, industry life cycle, cyclical vs defensive sectors, unit economics (LTV, CAC, payback)"
prerequisites: ["10-economic-moat.md"]
difficulty: "intermediate"
tags: ["porter-five-forces", "industry-analysis", "life-cycle", "unit-economics", "ltv-cac"]
status: "unread"
---

# Industry and Sector Analysis

```mermaid
flowchart TD
    I["Industry profit pool"] --> E["Threat of new entrants"]
    I --> S["Supplier power"]
    I --> B["Buyer power"]
    I --> X["Substitutes"]
    I --> R["Rivalry"]
    E --> M["Average industry margin and ROIC"]
    S --> M
    B --> M
    X --> M
    R --> M
```

## 1. The Problem & Intuition

Two companies with the same management skill and the same product quality can produce very different returns because they sit in different industries. A competent airline earns thin margins in a good year; a mediocre payment network earns fat ones. Analyzing a company before its industry is like grading a runner without noticing one is on a track and the other is in sand. A mediocre company in an excellent industry can perform well; a great company in a structurally poor industry fights headwinds for as long as it exists.

Industry analysis therefore does two jobs. It sets the baseline for what returns are plausible for the average participant, which anchors the margin and ROIC assumptions in a valuation. It also flags where a company's moat must be strong to matter, because a moat inside a terrible industry is a small island. The tool for the first job is Porter's Five Forces (1979), which explains average industry profitability. The tool for the second is the industry life cycle, which explains what kind of investor should own what, and which stage invites value traps.

## 2. First-Principles Mechanics

**Porter's Five Forces.** Industry profit is the pool left after bargaining with five counterparties. Each force that is adverse transfers profit away from the industry.

| Force | High when | Low when | Investment implication |
|---|---|---|---|
| Threat of new entrants | Low capital needs, no scale advantage, no network or regulatory barrier | Capital-heavy (steel mills, fabs, airlines), regulated (banking, pharma, broadcast), network effects, IP, distribution access | Low entry barriers invite permanent price pressure |
| Supplier power | Few suppliers of a critical input (ASML for EUV), costly switching, concentrated suppliers, input is a large share of buyer cost | Many substitutable suppliers, buyer is a large share of supplier revenue, forward integration possible | Airlines lose margin when jet fuel spikes; software and brand companies are insulated |
| Buyer power | Large concentrated buyers, undifferentiated product, low switching costs, backward integration, price transparency | Fragmented buyers, high switching costs, differentiated or mission-critical product, small spend share | Commodity makers selling to Walmart are squeezed; SAP and Salesforce have pricing power |
| Threat of substitutes | Substitute meets the same need at comparable price/performance with falling cost curve | No credible alternative | Train vs plane, streaming vs cable, email vs mail, plant protein vs meat, solar vs gas; substitutes can come from other sectors |
| Rivalry | Many equal-sized players, slow growth, undifferentiated product, high fixed and exit costs, divergent strategies | One or two leaders (Visa/Mastercard), fast growth, strong differentiation, rational pricing norms | High rivalry means price wars and rising marketing spend |

Industries with all five forces favorable (difficult entry, fragmented buyers, no substitutes, rational rivalry) include payment networks, rating agencies and stock exchanges. Industries with all five adverse include airlines: capital-heavy, powerful suppliers (Boeing, oil), powerful buyers (corporate travel managers), video conferencing as a substitute, and brutal rivalry.

**Industry life cycle.**

| Stage | Characteristics | Who invests | Watch metrics | Examples |
|---|---|---|---|---|
| Emergence | Unproven technology, few customers, losses, competing standards | Venture capital; public investors only after a winner emerges | Survival, cash runway | Early internet (1990s), early EVs (2010-2015) |
| Growth | Revenue growing 20-50%+, margins building, shakeout starting | Growth investors | Revenue growth, gross margin trend, share gains, CAC versus LTV | Cloud (2012-2020), cybersecurity (2015-2023), GLP-1 drugs (2023 onward) |
| Maturity | Growth near GDP, dominant leaders, leaders profitable, laggards weak | Value and quality investors, income | Moat sustainability, returns of capital | Consumer staples, payment networks, healthcare equipment |
| Decline | Structural shrinkage, capacity exits, shrinking pie | Special-situation or cash-harvest plays | Debt, cash returned | Newspapers, coal, landline telecom |

Value traps cluster in the decline stage; avoid heavy debt there.

**Sector sensitivity.** Cyclical sectors (materials, energy, industrials, consumer discretionary, hardware technology) follow GDP and credit. Defensive sectors (staples, healthcare, utilities, telecom) have inelastic demand. Rate-sensitive sectors: utilities, REITs, and bond-proxy dividend stocks fall when rates rise; banks tend to gain from wider net interest margins; high-multiple growth stocks are long-duration equity. See [Sector Rotation](14-sector-rotation.md) and [Macro Drivers](13-macro-drivers.md).

**Unit economics.** Industry quality becomes concrete at the level of one customer. Customer lifetime = 1 / monthly churn. LTV = monthly revenue per account x gross margin x lifetime. CAC payback (months) = CAC / (monthly revenue per account x gross margin). LTV/CAC above about 3 and payback under about 18 months are common healthy benchmarks for subscription businesses, but the thresholds are rules of thumb, not law.

## 3. Worked Numerical / Trace Example

A subscription software company spends \$12,000 to acquire a customer (CAC). Each customer pays \$1,000 per month at an 80% gross margin and churns at 2% per month.

1. Lifetime = 1 / 0.02 = 50 months.
2. Monthly gross profit = 1,000 x 0.80 = 800.
3. LTV = 800 x 50 = \$40,000.
4. LTV/CAC = 40,000 / 12,000 = 3.33.
5. Payback = 12,000 / 800 = 15 months.

Now apply a force. If rivalry and substitutes push monthly churn from 2% to 4%, lifetime halves to 25 months, LTV falls to 800 x 25 = \$20,000 and LTV/CAC falls to 20,000 / 12,000 = 1.67. If competitors also push CAC up 25%, to \$15,000, the ratio is 20,000 / 15,000 = 1.33, and payback stretches to 15,000 / 800 = 18.75 months, longer than the 15 months of the first case and past the 18-month comfort level. The industry has lost its economics without any visible revenue decline, because the damage hides in churn and acquisition cost. This is exactly the profit-transfer mechanism that Five Forces predicts.

Scoring example: rate each force 1 (favorable) to 5 (adverse). A payments network might score entrants 1, suppliers 2, buyers 2, substitutes 2, rivalry 2, total 9 of 25. An airline might score 4, 5, 4, 3, 5, total 21 of 25. The totals are subjective, but writing them forces the reasoning into the open.

## 4. Minimal Code / Config / Execution Pattern

```python
FORCES = ["entrants", "suppliers", "buyers", "substitutes", "rivalry"]


def force_score(scores: dict[str, int]) -> int:
    """Each force 1 (favorable) to 5 (adverse); lower total = better industry."""
    assert set(scores) == set(FORCES)
    return sum(scores.values())


def unit_economics(cac: float, monthly_rev: float, gross_margin: float, monthly_churn: float) -> dict:
    lifetime = 1 / monthly_churn
    gp = monthly_rev * gross_margin
    ltv = gp * lifetime
    return {"lifetime_months": lifetime, "ltv": ltv,
            "ltv_cac": ltv / cac, "payback_months": cac / gp}


if __name__ == "__main__":
    print(force_score({"entrants": 4, "suppliers": 5, "buyers": 4, "substitutes": 3, "rivalry": 5}))
    print(unit_economics(12000, 1000, 0.80, 0.02))
    print(unit_economics(15000, 1000, 0.80, 0.04))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Fixating on company before industry | Great company, mediocre returns | Industry profit pool is small | Estimate typical ROIC of leaders versus cost of capital first |
| Static Five Forces | Analysis ignores new substitute | Forces evolve (technology cost curves) | Re-score annually; look for substitutes in other sectors |
| Growth stage mistaken for maturity | Overpaying for fading growth or underpaying for runway | Wrong life-cycle stage | Match valuation lens to stage |
| Buying a declining industry on multiple | Low P/E, shrinking revenue, debt | Value trap in decline stage | Require cash harvest discipline and low debt |
| Customer concentration ignored | One buyer cuts price or leaves | High buyer power | Check top-customer share of revenue |
| Unit economics averaged | Blended LTV hides weak cohorts | Cohort churn differs by acquisition channel | Compute by cohort and channel |

**What breaks first in practice:** the claim that a sector is "good" at all stages. A sector can be attractive only at the current macro moment (commodity or rate cycles), so ask whether the industry is good in all phases or only now. In subscription and platform businesses, what breaks first is usually churn or acquisition cost, long before reported revenue does.

## 6. Interview Angles

### [Easy] Name the five forces and one industry where all are adverse.

New entrants, supplier power, buyer power, substitutes, and rivalry. Airlines are the classic all-adverse case: high capital but no enduring barrier, powerful suppliers (aircraft makers, fuel), concentrated corporate buyers, substitutes such as video conferencing, and intense rivalry driven by high fixed and exit costs.

**Cross-questions to expect:** Which force is most important for a software company? How does an economic moat relate to the forces?

**Trap:** Describing the forces as a company framework; they describe industry average profitability.

### [Medium] A SaaS business shows stable revenue but your analyst notes LTV/CAC fell from 3.3 to 1.3. What do you conclude?

The industry economics are deteriorating even though reported revenue is stable. With 80% gross margin, \$1,000 monthly revenue, churn up from 2% to 4% and CAC up from \$12,000 to \$15,000, LTV drops from \$40,000 to \$20,000 and payback goes from 15 to 18.75 months. It is a rivalry and substitutes signal: customers leave faster and new ones cost more. I would stress-test the DCF with lower retention and treat growth spend as less productive.

**Cross-questions to expect:** How would you separate cohort churn from mix? What is a sustainable payback?

**Trap:** Looking at revenue growth alone; the deterioration is in the denominator of acquisition cost.

### [Hard] You are asked whether to overweight a sector at the late stage of its life cycle with a low P/E and an 8% dividend yield. How do you approach it?

I would first classify the stage. If revenue has declined for several years and a substitute is improving, this is the decline stage where value traps cluster, so low P/E reflects expected decay. I would value a cash harvest scenario (declining perpetuity) rather than a normal multiple, require low debt and a payout covered by free cash flow, and check that no cheap substitute has a falling cost curve. Only if the harvest value clears a large margin of safety, as in the previous lesson, would I own it, and size small.

**Cross-questions to expect:** How would rate increases change the dividend thesis? What would make you wrong?

**Trap:** Anchoring on yield; an 8% yield funded by debt in a shrinking industry is a warning.

## 7. Takeaways & Connections

- Industry structure sets the baseline for returns; company moat determines the deviation from it.
- Five forces move profit between the industry and its suppliers, buyers, and substitutes; score them and revisit.
- Life-cycle stage tells you which valuation lens and which risks apply; decline stage is where value traps live.
- Unit economics (LTV, CAC, payback) show the industry forces in one customer's cash flows.
- Sector sensitivity to cycles and rates links this lesson to macro and rotation.

**Connections:** [Economic Moat](10-economic-moat.md), [Management and Governance](12-management-and-governance.md), [Macro Drivers](13-macro-drivers.md), [Sector Rotation](14-sector-rotation.md), [Margin of Safety](09-margin-of-safety.md).
