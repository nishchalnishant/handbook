---
module: "Trading / Fundamental Analysis"
topic: "Earnings Quality"
subtopic: "Accruals, cash conversion, revenue recognition and expense red flags, Beneish M-Score, normalized EPS"
prerequisites: ["14-sector-rotation.md"]
difficulty: "advanced"
tags: ["earnings-quality", "accruals", "cash-conversion", "beneish", "revenue-recognition", "forensic-accounting"]
status: "unread"
---

# Earnings Quality

```mermaid
flowchart TD
    N["Reported net income"] --> A{"Backed by operating cash flow?"}
    A -->|"Yes (CFO/NI near or above 1)"| H["High quality"]
    A -->|"No (accruals rising)"| R["Where do the accruals sit?"]
    R --> RR["Receivables and revenue recognition"]
    R --> EX["Capitalized or deferred expenses"]
    R --> RS["Reserve releases"]
    RR --> S["Score with Beneish M and accruals ratio"]
    EX --> S
    RS --> S
```

## 1. The Problem & Intuition

Net income is an opinion; cash is a fact. Accrual accounting records revenue when earned and expenses when incurred, which is correct in principle, but every accrual involves estimates (collectability, useful life, completion percentage, reserve adequacy), and estimates can be nudged. A company can report rising earnings for years while its cash generation lags, and the gap is financed by receivables, inventory, capitalized costs and reserve releases. Eventually the estimates reverse and the earnings collapse. Earnings quality is the discipline of measuring how much of reported profit is repeatable and cash-backed, and it is the first line of defense against valuation models built on numbers that will not survive.

High-quality earnings are repeatable, backed by cash flow and free from accounting distortion. Low-quality earnings require an increasing amount of accounting creativity to maintain their appearance. The cash flow statement usually shows the deterioration before the income statement does, which is why the tests below start from the gap between the two.

## 2. First-Principles Mechanics

**Accruals.** Accruals = Net Income - Operating Cash Flow (OCF). A large positive accrual means earnings are running ahead of cash. Richard Sloan (1996) documented that high-accrual firms systematically underperform and low-accrual firms outperform, because the market over-weights reported earnings and under-weights cash flow information.

**Accruals ratio** = (Net Income - OCF) / Average Total Assets. Above 5 to 10% is a red flag; near zero or negative is healthy.

**Cash conversion** = OCF / Net Income.

| Ratio | Reading |
|---|---|
| Above 1.2 | High quality; cash exceeds earnings (conservative accounting or non-cash charges) |
| 0.9 to 1.2 | Normal; D&A add-backs offset by working capital changes |
| 0.6 to 0.9 | Moderate concern; investigate why cash lags |
| Below 0.6 | Serious; persistent divergence |

One low year can be explained by a working capital build in a growth phase. Three or more consecutive years below 0.7 is a major warning, and a declining multi-year trend is more alarming than a single low year.

**Revenue recognition red flags.** Revenue is the most manipulated line because it inflates earnings directly.

| Technique | Mechanism | Detection |
|---|---|---|
| Channel stuffing | Shipping excess product to distributors before it is ordered; returns follow | Receivables growing faster than revenue, rising DSO, revenue inconsistent with distributor sell-through, later reversals or returns |
| Bill-and-hold | Revenue booked for goods invoiced but not shipped; allowed only if the buyer requested it, goods are separately identified and ready for delivery | Quarter-end revenue spike, footnote disclosure, receivables rising without inventory falling |
| Aggressive percentage-of-completion | Estimated completion percentage pushed up to pull revenue forward | Late cost overruns, large revisions to prior estimates, estimated versus actual margin on completed projects |
| Premature subscription recognition | Front-loading multi-year contracts, treating hardware as a separate obligation, quarter-end discounting | Deferred revenue falling, billings growing slower than recognized revenue, Rule of 40 (growth % + FCF margin %) below 40 despite strong reported revenue |

Under ASC 606, companies have discretion in allocating transaction price across performance obligations; aggressive firms allocate more to items recognized earlier.

**Expense manipulation.** Capitalizing operating expenses moves costs to the balance sheet and boosts current earnings at the expense of future depreciation. Legitimate capitalization includes software development costs after technological feasibility, PP&E and major facility improvements. Aggressive forms include capitalizing internal software costs that peers expense, capitalizing customer acquisition costs over assumed lifetimes, and reclassifying maintenance as improvements. Detect through capitalized software and intangibles growing faster than revenue, rising amortization, and capex persistently above industry norms relative to revenue.

Cookie jar reserves are excess warranty, bad debt, litigation or restructuring accruals built in good years and released in bad years to smooth earnings. Detect through a reserve reversal in a weak quarter that yields an in-line result, large gains from reversing prior accruals, and bad debts under-provided then written off in lumpy batches.

**Beneish M-Score.** An eight-factor model estimating the probability of earnings manipulation.

| Variable | Formula | Signal |
|---|---|---|
| DSRI | (AR/Rev)_t / (AR/Rev)_{t-1} | Above 1: receivables outgrowing revenue |
| GMI | GM_{t-1} / GM_t | Above 1: margins deteriorating |
| AQI | (1 - (CA + PPE)/TA)_t / same_{t-1} | Above 1: more capitalized intangibles |
| SGI | Rev_t / Rev_{t-1} | High growth raises manipulation pressure |
| DEPI | Depreciation rate_{t-1} / rate_t | Above 1: depreciation slowing |
| SGAI | (SGA/Rev)_t / (SGA/Rev)_{t-1} | Above 1: SG&A leverage worsening |
| LVGI | Leverage_t / Leverage_{t-1} | Above 1: leverage rising |
| TATA | (Net Income - OCF) / Total Assets | High positive: high accruals |

M = -4.84 + 0.92 DSRI + 0.528 GMI + 0.404 AQI + 0.892 SGI + 0.115 DEPI - 0.172 SGAI + 4.679 TATA - 0.327 LVGI.

| M-Score | Reading |
|---|---|
| Above -1.78 | High probability of manipulation |
| Between -2.22 and -1.78 | Gray zone; investigate |
| Below -2.22 | Low probability |

The thresholds follow the source calibration; published cutoffs vary with the sample and the cost assigned to false positives, so treat the model as a screen. It flagged Enron before its bankruptcy, but a high score does not prove manipulation. Pair it with the Altman Z-Score from [Liquidity and Leverage Ratios](05-liquidity-and-leverage-ratios.md): a deteriorating Z (distress zone below 1.81) alongside weak earnings quality suggests a firm sustaining the appearance of earnings while its financial position weakens.

**Normalized versus reported EPS.** Reported EPS includes everything. Adjusted EPS excludes non-recurring items: typically adding back restructuring, impairment, acquisition costs, legal settlements and severance, and removing one-time gains such as asset sales or unusual tax benefits. The test is whether the item is genuinely non-recurring. Restructuring charges five years in a row are recurring costs excluded from adjusted EPS. Stock-based compensation is a real cost to shareholders through dilution, and true normalized earnings include it as an expense.

## 3. Worked Numerical / Trace Example

**Accruals and conversion.** A company reports net income of \$120 million, OCF of \$60 million and average total assets of \$1,000 million.

1. Accruals = 120 - 60 = \$60 million.
2. Accruals ratio = 60 / 1,000 = 6.0%, inside the 5 to 10% red-flag band.
3. Cash conversion = 60 / 120 = 0.50, below 0.6 (serious). If this persists three years it is a major warning.

**M-Score on two profiles.** A neutral firm has all indices at 1.0 and TATA = 0:
M = -4.84 + 0.92 + 0.528 + 0.404 + 0.892 + 0.115 - 0.172 - 0.327 = -2.48, below -2.22 (low probability).

A stressed firm has DSRI 1.3, GMI 1.1, AQI 1.2, SGI 1.4, DEPI 1.0, SGAI 0.95, TATA 0.06, LVGI 1.1:

1. 0.92 x 1.3 = 1.1960; 0.528 x 1.1 = 0.5808; 0.404 x 1.2 = 0.4848; 0.892 x 1.4 = 1.2488
2. 0.115 x 1.0 = 0.1150; -0.172 x 0.95 = -0.1634; 4.679 x 0.06 = 0.2807; -0.327 x 1.1 = -0.3597
3. Sum = 3.3830. M = -4.84 + 3.3830 = -1.457, above -1.78 (high probability).

Most of the lift comes from receivables (DSRI), growth pressure (SGI) and margin erosion (GMI), consistent with channel stuffing or aggressive recognition.

**Normalization.** Reported net income is \$600 million. Adjusted net income is \$800 million after adding back \$80 million of restructuring (recorded in each of the last five years) and \$120 million of SBC. Treating both as recurring costs gives normalized income of \$600 million; adjusted earnings overstate it by 800 / 600 - 1 = 33.3%.

## 4. Minimal Code / Config / Execution Pattern

```python
def accruals_ratio(net_income: float, ocf: float, avg_assets: float) -> float:
    return (net_income - ocf) / avg_assets


def cash_conversion(ocf: float, net_income: float) -> float:
    return ocf / net_income


def beneish_m(dsri, gmi, aqi, sgi, depi, sgai, tata, lvgi) -> float:
    return (-4.84 + 0.92 * dsri + 0.528 * gmi + 0.404 * aqi + 0.892 * sgi
            + 0.115 * depi - 0.172 * sgai + 4.679 * tata - 0.327 * lvgi)


def m_zone(m: float) -> str:
    if m > -1.78:
        return "high"
    if m > -2.22:
        return "gray"
    return "low"


def quality_flags(ni_series: list, ocf_series: list) -> dict:
    conv = [o / n for n, o in zip(ni_series, ocf_series)]
    run = 0
    for c in reversed(conv):
        if c < 0.7:
            run += 1
        else:
            break
    return {"conversion": conv, "years_below_0.7": run, "persistent": run >= 3}


if __name__ == "__main__":
    print(accruals_ratio(120, 60, 1000), cash_conversion(60, 120))
    m = beneish_m(1.3, 1.1, 1.2, 1.4, 1.0, 0.95, 0.06, 1.1)
    print(round(m, 3), m_zone(m))
    print(quality_flags([100, 110, 120], [65, 70, 60]))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Single-year overreaction | Flagging a firm for one low conversion year | Working capital build in growth | Require 3+ years or a declining trend |
| Model worship | Treating M above -1.78 as proof | Screening tools produce false positives | Use as a trigger for footnote and cash flow review |
| Trusting adjusted EPS | Valuing on a figure that excludes real costs | Recurring items labeled non-recurring, SBC excluded | Rebuild normalized earnings including SBC |
| Ignoring industry norms | False flags on long-contract or subscription firms | Different recognition conventions | Compare to peers' policies and margins |
| Missing reserve games | In-line results from a reserve release | Cookie jar accruals | Read reserve rollforwards and tax/other income lines |
| Governance blind spot | Auditor or CFO exit overlooked | Accounting dispute undisclosed | Track auditor and CFO changes alongside the numbers |

**What breaks first in practice:** the receivables line. Revenue pulled forward has to be collected eventually, so DSO rises and receivables outpace sales well before cash conversion collapses, which makes DSRI and the receivables-to-revenue trend the earliest numerical warning.

## 6. Interview Angles

### [Easy] What is the accruals ratio and what does a high value imply?

It is (Net Income - OCF) divided by average total assets. A value above 5 to 10% means earnings are running ahead of cash, which Sloan showed predicts underperformance because markets over-weight reported earnings. Near zero or negative is healthy.

**Cross-questions to expect:** How does it differ from cash conversion? When is a high ratio benign?

**Trap:** Ignoring that fast-growing firms naturally build working capital.

### [Medium] A firm reports net income of \$120 million, OCF of \$60 million, average assets of \$1,000 million. What do you do?

Accruals ratio is 6.0% and cash conversion is 0.50, both in warning territory. I would check three years of history, then DSO, DIO and receivables versus revenue, capitalized costs, reserve movements, and revenue policy footnotes. If conversion has been below 0.7 for three years, I treat reported earnings as unreliable and value on OCF-based free cash flow.

**Cross-questions to expect:** What if inventory is the driver? How does SBC affect OCF?

**Trap:** Declaring fraud from one ratio.

### [Hard] Interpret an M-Score of -1.46 for a company whose receivables-to-sales ratio rose 30% year over year (DSRI 1.3).

Above -1.78, so it falls in the high-probability zone, driven by DSRI 1.3, SGI 1.4 and GMI 1.1. It does not prove manipulation; it indicates the profile of firms that did. I would test channel stuffing (distributor sell-through, subsequent returns), bill-and-hold footnotes, and a quarter-end revenue spike, then compare billings to revenue. If confirmed I would cut my earnings estimates, haircut the multiple, and size the position for a downgrade or restatement.

**Cross-questions to expect:** How would you short this? What would change your mind?

**Trap:** Citing the Enron flag as evidence the model is reliable; screens carry false positives.

## 7. Takeaways & Connections

- Earnings are an estimate, cash is a fact; start with accruals ratio and OCF/NI over several years.
- Revenue recognition and capitalized costs are the two main levers; receivables outgrowing revenue is the earliest warning.
- Beneish M above -1.78 is a screen for further work, not a verdict; thresholds vary by calibration.
- Recurring "non-recurring" charges and SBC belong in normalized earnings.
- Pair earnings-quality signals with Altman Z, auditor and CFO changes, and management behavior.

**Connections:** [Income Statement](01-income-statement.md), [Cash Flow Statement](03-cash-flow-statement.md), [Liquidity and Leverage Ratios](05-liquidity-and-leverage-ratios.md), [Management and Governance](12-management-and-governance.md), [Earnings Season Playbook](16-earnings-season-playbook.md), [Margin of Safety](09-margin-of-safety.md).
