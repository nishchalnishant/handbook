---
module: "Trading / Fundamental Analysis"
topic: "Income Statement"
subtopic: "Revenue recognition, margins, EBIT vs EBITDA, EPS, operating leverage, normalized earnings, red flags"
prerequisites: []
difficulty: "beginner"
tags: ["fundamental-analysis", "income-statement", "margins", "eps", "operating-leverage", "normalized-earnings"]
status: "unread"
---

# Income Statement

```mermaid
flowchart TD
    A["Revenue"] --> B["Gross Profit"]
    B --> C["EBIT (Operating Income)"]
    C --> D["EBT (Pre-tax Income)"]
    D --> E["Net Income"]
    E --> F["Diluted EPS"]
    A -->|"minus COGS"| B
    B -->|"minus SG&A, R&D"| C
    C -->|"minus interest"| D
    D -->|"minus tax"| E
    E -->|"divide by diluted shares"| F
```

This lesson introduces Acme Tools Ltd, the fictional company used across the whole fundamental-analysis module. Every statement, ratio and valuation that follows ties back to the numbers built here (all figures in USD millions unless stated).

## 1. The Problem & Intuition

A stock price is a claim on future profits, so the first question any investor asks is whether the business makes money and how much. The naive answer is "look at revenue." Revenue is the easiest number to grow and the least informative: a company can double sales by selling below cost, or by acquiring a competitor, and end up poorer. Between the top line and the bottom line sit a series of costs, and each subtotal answers a different question about where value is created or destroyed.

The income statement (the P&L) reports revenues, expenses and profit over a period, a quarter or a year. It is a flow statement, unlike the balance sheet, which is a snapshot. Its weakness is that it is built on accrual accounting: revenue is booked when earned and costs when incurred, not when cash moves. That makes it rich in information about economic performance and also the statement most open to judgement and manipulation. The working habit that keeps you safe is to read profit as a claim and then verify it against cash (see [Cash Flow Statement](03-cash-flow-statement.md)).

## 2. First-Principles Mechanics

The statement is a waterfall. Each line strips away one more layer of cost, and each subtotal is a margin you can compare across time and across peers.

```
Revenue (net sales)
- Cost of goods sold (COGS)            = Gross profit      -> gross margin
- Operating expenses (SG&A, R&D)       = EBIT              -> operating margin
+/- Non-operating items (interest etc) = EBT (pre-tax)
- Income taxes                         = Net income        -> net margin
/ Diluted shares                       = Diluted EPS
```

**Revenue** is recognized when control of the product or service transfers: at shipment or delivery for goods, as work is performed for services, and ratably over the contract for subscriptions regardless of when cash arrives. Always split growth into organic (volume plus price) and inorganic (acquired). Acquisitions inflate the top line without proving the underlying business is improving.

**COGS** holds the direct cost of producing what was sold: materials, direct labour, manufacturing overhead. Gross margin is a proxy for pricing power and production efficiency, and it caps every margin below it. A business with a 20% gross margin cannot sustainably earn a 15% net margin.

**Operating expenses** are costs not tied directly to production. SG&A covers salaries, marketing, rent and overhead. R&D is expensed immediately under GAAP rather than capitalized, which depresses current earnings for technology and pharma companies. Depreciation and amortization (D&A) is a non-cash charge for asset wear, and it sits inside COGS or operating expenses depending on which assets are being consumed.

**EBIT** (operating income) equals gross profit minus operating expenses. It measures what the business earns before capital structure and taxes distort the picture, which makes it the right yardstick for comparing companies with different debt loads. **EBITDA** adds D&A back to EBIT. It is a rough proxy for pre-reinvestment operating cash earnings, but it ignores the cost of replacing assets, so for capital-heavy firms it flatters.

**Non-operating items** include interest expense (more debt means lower net income at identical EBIT), interest income, equity-method income, gains and losses on asset sales, and foreign-exchange effects. The sum is taxed: `Net income = EBT x (1 - effective tax rate)`.

**EPS** is net income per share. Basic EPS uses shares outstanding; diluted EPS also counts options, warrants and convertibles that could dilute holders. Use diluted EPS for analysis, especially where stock-based compensation (SBC) is heavy.

| Metric | Formula | What it tells you |
|---|---|---|
| Gross margin | Gross profit / Revenue | Pricing power, production efficiency |
| Operating margin | EBIT / Revenue | Core business profitability |
| Net margin | Net income / Revenue | Economics after interest and tax |
| Revenue growth (YoY) | (Rev_t - Rev_t-1) / Rev_t-1 | Top-line momentum |
| EPS growth | (EPS_t - EPS_t-1) / EPS_t-1 | Per-share earnings momentum |
| Degree of operating leverage | % change EBIT / % change revenue | Earnings sensitivity to sales |

**Operating leverage** is the amplifier inside the statement. When fixed costs are a large share of total costs, an extra dollar of revenue drops through to EBIT at a high rate, and a fall in revenue hits EBIT just as hard. Software has extreme operating leverage; grocery retail has little.

## 3. Worked Numerical / Trace Example

Acme Tools Ltd makes industrial hand and power tools. Its FY2025 and FY2024 income statements (USD millions, except per-share data):

| Line | FY2025 | FY2024 |
|---|---:|---:|
| Revenue | 1,000 | 900 |
| COGS | (600) | (549) |
| **Gross profit** | **400** | **351** |
| SG&A | (170) | (150) |
| R&D | (30) | (24) |
| **EBIT** | **200** | **177** |
| Interest expense | (20) | (21) |
| **EBT** | **180** | **156** |
| Tax at 25% | (45) | (39) |
| **Net income** | **135** | **117** |
| Diluted shares (M) | 100 | 100 |
| **Diluted EPS ($)** | **1.35** | **1.17** |

Of FY2025's 50 of D&A, 35 sits in COGS and 15 in SG&A, so EBITDA = 200 + 50 = 250.

Step by step for FY2025:

1. Gross margin = 400 / 1,000 = 40.0% (FY2024: 351 / 900 = 39.0%, so pricing or cost efficiency improved by one point).
2. Operating margin = 200 / 1,000 = 20.0% (FY2024: 177 / 900 = 19.7%).
3. EBITDA margin = 250 / 1,000 = 25.0%.
4. EBT = 200 - 20 = 180; tax = 25% x 180 = 45; net income = 135; net margin = 13.5%.
5. Revenue growth = 1,000 / 900 - 1 = 11.1%. EBIT growth = 200 / 177 - 1 = 13.0%. EPS growth = 1.35 / 1.17 - 1 = 15.4%.
6. Degree of operating leverage = 13.0% / 11.1% = 1.17. A 10% revenue slip would cut EBIT by roughly 11.7%, other things equal.

Read the growth ladder: revenue 11.1% < EBIT 13.0% < EPS 15.4%. With a constant share count of 100 million, the EPS gain beyond EBIT comes from lower interest (21 to 20) and a flat tax rate. That is healthy, because margin expansion is doing the work and no buyback is flattering the denominator.

Now normalize. Suppose FY2025 SG&A includes a one-time 10 restructuring charge. Adjusted EBIT is 210 and, after 25% tax, adjusted net income is 135 + 10 x 0.75 = 142.5, so adjusted EPS is 1.425. Whether to accept that adjustment depends on whether Acme "restructures" every year. If it did, 10 per year is a recurring cost and the right run-rate EPS is the unadjusted 1.35.

Stock-based compensation deserves the same suspicion. If Acme paid 30 in SBC (3% of revenue), an "adjusted" EBITDA that adds it back overstates what shareholders keep, because the shares issued dilute them. For tech names paying 5% to 15% of revenue in SBC, ignoring it is a valuation error.

## 4. Minimal Code / Config / Execution Pattern

```python
from dataclasses import dataclass


@dataclass
class IncomeStatement:
    revenue: float
    cogs: float
    sga: float
    rnd: float
    interest: float
    tax_rate: float
    da: float
    shares: float

    @property
    def gross_profit(self): return self.revenue - self.cogs
    @property
    def ebit(self): return self.gross_profit - self.sga - self.rnd
    @property
    def ebitda(self): return self.ebit + self.da
    @property
    def ebt(self): return self.ebit - self.interest
    @property
    def net_income(self): return self.ebt * (1 - self.tax_rate)
    @property
    def eps(self): return self.net_income / self.shares


fy25 = IncomeStatement(1000, 600, 170, 30, 20, 0.25, 50, 100)
fy24 = IncomeStatement(900, 549, 150, 24, 21, 0.25, 46, 100)

rev_g = fy25.revenue / fy24.revenue - 1
ebit_g = fy25.ebit / fy24.ebit - 1
print(f"gross margin {fy25.gross_profit / fy25.revenue:.1%}")
print(f"EBIT {fy25.ebit:.0f}, EBITDA {fy25.ebitda:.0f}, NI {fy25.net_income:.0f}, EPS {fy25.eps:.2f}")
print(f"revenue growth {rev_g:.1%}, EBIT growth {ebit_g:.1%}, DOL {ebit_g / rev_g:.2f}")
assert abs(fy25.net_income - 135) < 1e-9 and abs(fy24.net_income - 117) < 1e-9
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Aggressive revenue recognition | Receivables grow faster than revenue | Booking sales early or on weak contracts | Compare AR growth and DSO to revenue growth; read the revenue policy footnote |
| Channel stuffing | Lumpy gross margin; next-quarter returns and margin squeeze | Shipping unordered inventory to distributors to hit targets | Track inventory at distributors, returns reserves, sequential margins |
| Earnings without cash | Net income rises while operating cash flow is flat | Accruals, capitalized costs | Reconcile to CFO every period (see [Earnings Quality](15-earnings-quality.md)) |
| "Recurring" one-time charges | Restructuring or impairments in most years | Management reclassifies real costs as exceptional | Average the charges across 3 to 5 years and treat as a running cost |
| Non-operating props | EPS growth from asset-sale or investment gains | Operating income flat or falling | Rank by EBIT, strip gains and losses out |
| Tax-rate flattery | EPS jumps with no operating change | One-off credits, deferred tax asset releases | Recompute net income at a normalized tax rate |
| Customer concentration | Single customer above 10% of sales (footnote only) | Dependence invisible on the face of the statement | Read segment and risk-factor notes |

**What breaks first in practice:** the divergence between profit and cash. Revenue manipulation, capitalization of costs and aggressive adjusted metrics all leave the earnings line looking fine while operating cash flow drifts below it. Analysts who stop at EPS find out at the restatement or the guidance cut.

## 6. Interview Angles

### [Easy] Walk me through the income statement from revenue to EPS.

Revenue less COGS is gross profit; less operating expenses (SG&A, R&D, with D&A inside whichever line the asset belongs to) is EBIT; less interest and other non-operating items is EBT; less tax is net income; divided by diluted shares is diluted EPS. Each subtotal has a margin that answers a distinct question: pricing power, core operating profitability, and shareholder economics.

**Cross-questions to expect:** Where does D&A sit? Why diluted rather than basic EPS? Why is EBIT preferred to net income for comparing leveraged firms?

**Trap:** Saying EBITDA is "cash flow." It ignores CapEx, working capital and tax, so it is only a proxy.

### [Medium] A company's EPS grew 15% while revenue grew 5%. What do you check?

EPS can outgrow revenue through margin expansion (good), share buybacks shrinking the denominator (neutral to good), falling interest, a lower tax rate, or rising leverage (risky). Decompose it: compare EBIT growth to revenue growth for margin effects, compare share counts year over year, compare interest expense and effective tax rate, then cross-check operating cash flow.

**Cross-questions to expect:** How would you tell a buyback-driven EPS gain from a real one? What if SBC offsets the buyback?

**Trap:** Crediting management for EPS growth that came entirely from a one-year tax benefit.

### [Hard] Acme's revenue falls 10% next year. Estimate EBIT and EPS.

The observed 1.17 is a poor guide, because last year's EBIT growth was partly price and mix. Build the structural figure from the cost base. Assume 60% of COGS (360) is variable and the rest of COGS, SG&A and R&D are fixed. Contribution margin is 1,000 - 360 = 640, so structural DOL = 640 / 200 = 3.2. A 10% revenue fall (100 of lost sales) removes 100 of revenue and saves 36 of variable cost, so EBIT drops by 64 to 136, a 32% fall. Net income is (136 - 20) x 0.75 = 87, and EPS is 0.87, down 36% from 1.35. Interest is fixed too, which is why EPS falls even faster than EBIT.

**Cross-questions to expect:** How does higher debt change the sensitivity? What happens to DOL when sales grow? Does DOL stay constant?

**Trap:** Applying a backward-looking DOL as a constant. It depends on the fixed-versus-variable cost mix and moves as the business scales.

## 7. Takeaways & Connections

- The income statement is a waterfall of margins; each subtotal isolates a different economic question.
- Compare growth rates down the ladder (revenue, EBIT, EPS) to see whether margins, leverage, tax or buybacks drive earnings.
- EBIT compares businesses across leverage; EBITDA flatters capital-heavy firms; always use diluted EPS.
- Normalize one-time items, but treat "recurring one-time" charges and SBC as real costs.
- Profit is an accrual claim; verify it against cash flow every period.

**Connections:** Next, see how the same year's cash is held in the [Balance Sheet](02-balance-sheet.md) and proven in the [Cash Flow Statement](03-cash-flow-statement.md). Ratios built from these lines live in [Profitability Ratios](04-profitability-ratios.md), and the quality checks in [Earnings Quality](15-earnings-quality.md).
