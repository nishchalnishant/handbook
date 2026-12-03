---
module: "Trading / Fundamental Analysis"
topic: "Profitability Ratios"
subtopic: "Gross, operating and net margin, ROE, ROA, ROIC vs WACC, three- and five-factor DuPont"
prerequisites: ["03-cash-flow-statement.md"]
difficulty: "intermediate"
tags: ["fundamental-analysis", "profitability", "roe", "roic", "dupont", "margins", "wacc"]
status: "unread"
---

# Profitability Ratios

```mermaid
flowchart TD
    ROE["ROE"] --> M["Net margin (profitability)"]
    ROE --> T["Asset turnover (efficiency)"]
    ROE --> L["Equity multiplier (leverage)"]
    M --> OM["Operating margin"]
    M --> IB["Interest burden"]
    M --> TB["Tax burden"]
```

## 1. The Problem & Intuition

Two companies both earn 135. One needed 580 of equity to do it, the other 5,000. A raw profit figure ignores the capital that produced it, so it cannot tell you which business is better, which one can grow without fresh funding, or whether growth is creating or destroying value. Profitability ratios fix this by scaling earnings against the thing that produced them: revenue (margins) or capital (returns).

The second problem is that a single headline ratio can be manufactured. ROE can be inflated by borrowing; net margin can be flattered by a low tax year. The skill is not computing the ratios but decomposing them so you can see which lever is doing the work, and then asking whether that lever is durable. This lesson uses Acme Tools' statements from the [income statement](01-income-statement.md), [balance sheet](02-balance-sheet.md) and [cash flow statement](03-cash-flow-statement.md).

## 2. First-Principles Mechanics

**Margins** strip costs off revenue one layer at a time. Gross margin = (Revenue - COGS) / Revenue measures pricing power and production efficiency and sets the ceiling for every later margin: a 20% gross margin business cannot sustain a 15% net margin because every operating expense must fit inside the gross spread. Operating (EBIT) margin = EBIT / Revenue shows core profitability before capital structure and tax, so it is the best margin for comparing firms with different leverage. Net margin = Net income / Revenue is the owner's slice, but it is distorted by interest and tax. Stable or expanding gross margin signals pricing power or scale; contraction signals input-cost inflation, price competition or worse mix.

| Industry | Typical net margin |
|---|---|
| Mature software | 15 to 35% |
| Pharmaceuticals | 15 to 25% |
| Consumer staples | 8 to 15% |
| Healthcare services | 5 to 12% |
| Industrials | 5 to 10% |
| Retail | 2 to 6% |
| Grocery, distribution | 1 to 3% |

Gross margin bands tell a similar story: above 60% is software, luxury or pharma; 40 to 60% branded consumer goods and devices; 20 to 40% manufacturing and specialty retail; below 20% distribution and grocery. Operating leverage links margins to cost structure: high fixed costs mean incremental revenue drops through at a high rate (and revenue declines hit hard).

**Returns** divide profit by capital.

- `ROE = Net income / Average equity` is the owner's return. Above 15% sustained marks a high-quality or asset-light business; 10 to 15% is decent; below 10% is weak or capital-intensive. It can be manufactured by leverage: 1 of equity and 9 of debt earning 0.15 gives a 15% ROE that is fragile, not impressive.
- `ROA = Net income / Average total assets` is less sensitive to leverage and suits comparing capital-intensive firms. Above 5% is good and above 10% exceptional; banks run 1 to 1.5% and use leverage to reach double-digit ROE.
- `ROIC = NOPAT / Invested capital`, with `NOPAT = EBIT x (1 - t)` and invested capital = equity + debt - cash (equivalently net PP&E + operating net working capital + goodwill and intangibles). It excludes excess cash and the debt tax shield, so it is the purest read on operating economics.

The value-creation test is ROIC against WACC. If ROIC exceeds WACC each reinvested dollar creates value and growth is worth paying for; if ROIC is below WACC growth destroys value. Economic profit (EVA) = (ROIC - WACC) x invested capital. Durability matters as much as level: ROIC above 15 to 20% for a decade is almost always the footprint of a moat (see [Economic Moat](10-economic-moat.md)).

**DuPont decomposition** splits ROE into drivers:

`ROE = Net margin x Asset turnover x Equity multiplier = (NI / Revenue) x (Revenue / Assets) x (Assets / Equity)`

The five-factor form splits net margin further: `ROE = (NI / EBT) x (EBT / EBIT) x (EBIT / Revenue) x (Revenue / Assets) x (Assets / Equity)`, that is tax burden x interest burden x operating margin x turnover x leverage.

| Driver | Company A (software) | Company B (retailer) |
|---|---:|---:|
| Net margin | 25% | 3% |
| Asset turnover | 0.8x | 3.0x |
| Equity multiplier | 1.0x | 2.2x |
| **ROE** | **20.0%** | **19.8%** |

Both land near 20%, but A earns it through margin with no debt (durable, low risk) while B needs turnover and leverage, so a small margin squeeze or sales drop hits B hard. Interpret every ratio against peers and history: 5% net margin is excellent for a grocer and poor for a software firm; a rising margin trend can be operating leverage, a falling one competition or cost inflation.

## 3. Worked Numerical / Trace Example

Acme FY2025 inputs (USD millions): revenue 1,000, gross profit 400, EBIT 200, EBT 180, net income 135, total assets 1,090 (FY2024: 1,000), equity 680 (FY2024: 580), debt 270 (FY2024: 300), cash 120 (FY2024: 100).

Margins: gross 400 / 1,000 = 40%; operating 200 / 1,000 = 20%; net 135 / 1,000 = 13.5%. FY2024: gross 351 / 900 = 39.0%, operating 177 / 900 = 19.7%, net 117 / 900 = 13.0%. Margins are stable to slightly better, consistent with modest operating leverage.

Returns on averages: average equity = (680 + 580) / 2 = 630, so ROE = 135 / 630 = 21.4%. Average assets = (1,090 + 1,000) / 2 = 1,045, so ROA = 135 / 1,045 = 12.9%.

DuPont on year-end balances (so the product reproduces the ratio exactly):

1. Net margin = 13.5%.
2. Asset turnover = 1,000 / 1,090 = 0.917x.
3. Equity multiplier = 1,090 / 680 = 1.603x.
4. ROE = 0.135 x 0.917 x 1.603 = 19.85% (the same as 135 / 680).

Five-factor: tax burden 135 / 180 = 0.75; interest burden 180 / 200 = 0.90; operating margin 0.20; turnover 0.917; leverage 1.603. Product = 0.75 x 0.90 x 0.20 x 0.917 x 1.603 = 19.85%. Diagnosis: with no leverage (multiplier 1.0) ROE would be 0.135 x 0.917 = 12.4%, so about 7.5 points of ROE come from financing; leverage is moderate, not the main driver.

ROIC: NOPAT = 200 x 0.75 = 150. Invested capital = 680 + 270 - 120 = 830, which cross-checks as 530 net PP&E + 100 goodwill + 200 operating working capital (150 + 170 + 20 - 96 - 44). FY2024 capital = 580 + 300 - 100 = 780. Average = 805, so ROIC = 150 / 805 = 18.6% (year-end basis 18.1%). Against a WACC of 9.45% (derived in [DCF Valuation](07-dcf-valuation.md)) the spread is about 8.6 points on year-end capital. Economic profit = 150 - 0.0945 x 830 = 71.6, meaning Acme earns roughly 72 per year above the full cost of its capital. Growth at this ROIC is value-creating, which is the premise behind paying a premium multiple for a compounder.

## 4. Minimal Code / Config / Execution Pattern

```python
revenue, ebit, ebt, ni = 1000.0, 200.0, 180.0, 135.0
assets, equity, debt, cash = 1090.0, 680.0, 270.0, 120.0
assets0, equity0, debt0, cash0 = 1000.0, 580.0, 300.0, 100.0
tax, wacc = 0.25, 0.0945

net_margin = ni / revenue
turnover = revenue / assets
leverage = assets / equity
roe_dupont = net_margin * turnover * leverage

five = (ni / ebt) * (ebt / ebit) * (ebit / revenue) * turnover * leverage
assert abs(roe_dupont - ni / equity) < 1e-12 and abs(five - roe_dupont) < 1e-12

nopat = ebit * (1 - tax)
ic, ic0 = equity + debt - cash, equity0 + debt0 - cash0
roic = nopat / ((ic + ic0) / 2)
eva = nopat - wacc * ic
print(f"ROE {ni / ((equity + equity0) / 2):.1%}, ROA {ni / ((assets + assets0) / 2):.1%}")
print(f"DuPont ROE {roe_dupont:.2%}, ROIC {roic:.1%}, EVA {eva:.1f}")
assert ic == 830 and ic0 == 780
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Leverage-driven ROE | ROE above 20% with thin margins and a high equity multiplier | Debt or buybacks shrinking equity | Run DuPont; compare ROE with ROA and ROIC |
| Buyback-inflated ROE | ROE rises while net income is flat | Repurchases cut the equity denominator, sometimes to negative | Use ROIC and look at net income growth |
| Margin from one-offs | Net margin jump with no operating change | Tax credits, gains, reserve releases | Use operating margin and normalized tax |
| Cross-industry comparison | "Cheap" low-margin company that is just a grocer | Ignoring structural margins | Compare within sector and to own history |
| ROIC measured at peak | High ROIC from a cyclical top | Single-year, mid-cycle ignored | Average over a full cycle; check durability |
| Ignoring capital base | Strong ROIC but old, fully depreciated assets | Low book capital understates replacement cost | Compare CapEx to D&A; use gross PP&E |
| Growth below the cost of capital | Revenue grows, economic profit shrinks | ROIC below WACC on new projects | Evaluate incremental ROIC, not the average |

**What breaks first in practice:** comparability. ROE and margins are not measured the same way across firms with different leverage, lease accounting, goodwill history and buyback habits, so the headline ratio misleads before anything else does. ROIC computed consistently (operating capital, after tax) is the one that tends to survive scrutiny.

## 6. Interview Angles

### [Easy] Why is ROE alone not enough to judge a company?

ROE mixes operating quality with financing. Debt or buybacks shrink the equity base and lift ROE with no improvement in the business. DuPont separates margin, turnover and leverage so you can tell whether a high ROE reflects pricing power or just borrowing.

**Cross-questions to expect:** When can ROE be negative or undefined? Which ratio would you use for a bank?

**Trap:** Treating a high ROE on negative or tiny book equity (after buybacks) as quality.

### [Medium] Two retailers show ROE of 20%. How do you decide which is better?

Decompose. If one has 3% net margin, 3.0x turnover and 2.2x leverage and the other has 8% margin, 1.2x turnover and 2.1x leverage, the first is a volume and leverage story vulnerable to a margin squeeze, the second leans on margin and is more resilient. Then check ROIC against WACC and the stability of each driver over a cycle.

**Cross-questions to expect:** Which driver is easiest for competitors to copy? How does lease accounting alter turnover and leverage?

**Trap:** Assuming equal ROE implies equal risk.

### [Hard] Acme earns NOPAT of 150 on invested capital of 830 with a 9.45% WACC. A project returns 12% and costs 100. Does it create value, and what is Acme's economic profit?

Economic profit = 150 - 0.0945 x 830 = 71.6, or (18.1% - 9.45%) x 830. The project's 12% return beats WACC by 2.55 points, adding 2.55 per year (12 - 9.45), so it creates value even though 12% is below Acme's average ROIC of about 18%. Value creation depends on the incremental return against the cost of capital, not against the average. Rejecting it for diluting average ROIC would be a mistake, while an 8% project should be rejected even though it looks attractive against a 6% borrowing cost.

**Cross-questions to expect:** How would a higher WACC from rising rates change the result? Which measure do you give management as an incentive?

**Trap:** Using average ROIC as the hurdle rate for new investment.

## 7. Takeaways & Connections

- Margins show where in the income statement profit is made or lost; gross margin caps every other margin.
- ROE is a leverage-sensitive owner return; ROA and ROIC are cleaner measures of operating efficiency.
- ROIC against WACC is the value-creation test; economic profit = (ROIC - WACC) x invested capital.
- DuPont turns one ratio into margin, turnover and leverage so you can judge durability.
- Compare within an industry and over a full cycle, never in isolation.

**Connections:** Leverage risk is covered in [Liquidity and Leverage Ratios](05-liquidity-and-leverage-ratios.md); ROIC persistence is the signature of an [Economic Moat](10-economic-moat.md); WACC comes from the [DCF Valuation](07-dcf-valuation.md); and ROE drives the justified P/B in [Valuation Ratios](06-valuation-ratios.md).
