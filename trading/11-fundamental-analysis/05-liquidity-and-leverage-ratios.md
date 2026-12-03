---
module: "Trading / Fundamental Analysis"
topic: "Liquidity and Leverage Ratios"
subtopic: "Current, quick and cash ratios, D/E, net debt/EBITDA, interest coverage, FCCR, maturity profile, Altman Z"
prerequisites: ["04-profitability-ratios.md"]
difficulty: "intermediate"
tags: ["fundamental-analysis", "liquidity", "leverage", "interest-coverage", "net-debt", "altman-z", "solvency"]
status: "unread"
---

# Liquidity and Leverage Ratios

```mermaid
flowchart LR
    S["Short term: can it pay bills this year?"] --> LQ["Current, quick, cash ratios"]
    D["Debt load: how much is owed?"] --> LV["D/E, Net debt / EBITDA"]
    C["Service: can earnings carry the debt?"] --> CV["Interest coverage, FCCR"]
    M["Timing: when does debt fall due?"] --> MT["Maturity ladder, fixed vs floating"]
    LQ --> Z["Altman Z (composite screen)"]
    LV --> Z
    CV --> Z
```

## 1. The Problem & Intuition

Profitable companies go bankrupt. They do it when a bank refuses to roll a loan, when a bond falls due in a frozen credit market, or when a recession cuts earnings below the interest bill. The [profitability ratios](04-profitability-ratios.md) say nothing about this: ROE and margins describe the good state of the world, while liquidity and leverage ratios describe how the firm behaves in the bad one.

Distress has two distinct causes, and the ratios split accordingly. Liquidity is a timing problem: do liquid assets cover the next 12 months of obligations? Solvency is a size problem: is total debt small enough relative to earnings and assets that the firm can service and eventually repay it? A firm can be solvent but illiquid (a good business without cash this quarter) or liquid but insolvent (cash from a loan that it can never repay). Reading both, along with maturity timing, is the only way to see distress coming before the price does.

## 2. First-Principles Mechanics

**Liquidity ratios** compare near-term resources with near-term obligations, all taken from the [balance sheet](02-balance-sheet.md).

| Ratio | Formula | Reading |
|---|---|---|
| Current ratio | Current assets / Current liabilities | Below 1.0 is potential trouble; 1.0 to 1.5 adequate but tight; 1.5 to 2.5 comfortable; above 3.0 can mean idle capital |
| Quick ratio | (Cash + short-term investments + receivables) / Current liabilities, or (Current assets - inventory - prepaids) / Current liabilities | Below 0.5 tight; 0.5 to 1.0 acceptable with predictable turns; above 1.0 comfortable without selling stock |
| Cash ratio | (Cash + equivalents + short-term investments) / Current liabilities | Above 0.2 is a sanity check; 1.0 would be excess cash. Most useful in distress |

The quick ratio strips inventory because it may take months to sell and may need markdowns, and prepaids because they cannot be converted to cash at all. Context matters: Walmart runs a current ratio below 1.0 because it collects from customers immediately and pays suppliers slowly, and subscription businesses show low ratios when deferred revenue inflates current liabilities.

**Leverage ratios** measure the debt load.

- `D/E = Total debt / Equity`. Bands: 0 to 0.3x conservative, 0.3 to 1.0x moderate, 1.0 to 3.0x high (capital-intensive), above 3.0x acceptable only with stable cash flows (utilities, REITs). Banks and insurers have high D/E by design. After large buybacks equity can be negative (McDonald's), making D/E meaningless, so switch to net debt / EBITDA.
- `Net debt / EBITDA = (Debt - cash) / EBITDA`, years of pre-interest, pre-depreciation earnings needed to repay net debt; the standard credit and M&A metric. Net cash below 0x; 0 to 1.5x conservative; 1.5 to 3.0x moderate and investment-grade; 3.0 to 5.0x typical for leveraged buyouts; above 5.0x acceptable only with very stable cash flows and near distress for cyclicals. Maintenance covenants on LBO and high-yield debt commonly cap it at 5.0 to 6.0x, and a breach can accelerate the loan. Because EBITDA ignores CapEx, capital-intensive firms should also be judged on net debt / FCF or net debt / (EBITDA - CapEx).
- `Debt-to-capital = Debt / (Debt + Equity)`; healthy firms often sit at 20 to 50%.
- `Total liabilities / Total assets` sidesteps the book-equity distortion; a value near 1.0 means near-insolvency on a book basis.

**Debt service coverage** asks whether earnings carry the interest bill. `Interest coverage = EBIT / Interest` (credit analysts often use EBITDA / Interest). Below 1.5x is the danger zone, 1.5 to 3.0x tight, 3 to 5x adequate, 5 to 10x comfortable and above 10x very conservative. The fixed charge coverage ratio is stricter because it includes leases and mandatory principal: `FCCR = (EBIT + Lease payments) / (Interest + Lease payments + Principal / (1 - tax rate))`, where principal is grossed up because it is paid from after-tax cash.

**Maturity and structure** are invisible in a single ratio. Check when debt falls due (near-term maturities in a tight market are the classic trigger), whether it is fixed or floating (floating-rate interest rises with policy rates), the size of undrawn revolvers disclosed in the notes (backup liquidity), and the credit rating. Falling from BBB- toward BB+ crosses the investment-grade boundary and forces selling by institutions with rating mandates.

**Altman Z-Score** is a composite screen: `Z = 1.2 x X1 + 1.4 x X2 + 3.3 x X3 + 0.6 x X4 + 1.0 x X5`, with X1 = working capital / assets, X2 = retained earnings / assets, X3 = EBIT / assets, X4 = market value of equity / total liabilities, X5 = revenue / assets. Above 2.99 is the safe zone, 1.81 to 2.99 grey, below 1.81 distress. It was fitted on manufacturers; use modified versions for private or non-manufacturing firms, and treat it as a screen, not a verdict.

## 3. Worked Numerical / Trace Example

Acme FY2025 (USD millions): current assets 460 (cash 120, AR 150, inventory 170, prepaids 20), current liabilities 170, total debt 270 (30 current, 240 long-term), equity 680, total liabilities 410, total assets 1,090, EBIT 200, D&A 50, interest 20, CFO 165, CapEx 80, market cap 2,160.

Liquidity:

1. Current ratio = 460 / 170 = 2.71.
2. Quick ratio = (120 + 150) / 170 = 1.59.
3. Cash ratio = 120 / 170 = 0.71.

Acme is comfortably liquid. The gap between 2.71 and 1.59 is inventory (170) and prepaids (20); even without selling a unit, cash and receivables cover current liabilities 1.6 times.

Leverage:

1. D/E = 270 / 680 = 0.40x; net D/E = 150 / 680 = 0.22x.
2. EBITDA = 200 + 50 = 250; net debt / EBITDA = (270 - 120) / 250 = 0.60x.
3. Debt-to-capital = 270 / (270 + 680) = 28.4%. Liabilities / assets = 410 / 1,090 = 37.6%.
4. Net debt / FCF = 150 / 85 = 1.8 years of free cash flow.

Debt service:

1. Interest coverage = 200 / 20 = 10.0x on EBIT, 250 / 20 = 12.5x on EBITDA.
2. Cash debt service = interest 20 + scheduled principal 30 = 50. CFO is after interest, so cash available before debt service is 165 + 20 = 185, a coverage of 185 / 50 = 3.7x.

Stress test: suppose a recession cuts EBIT by 40% to 120 with the same debt. Interest coverage falls to 120 / 20 = 6.0x, EBITDA is 170 and net debt / EBITDA becomes 150 / 170 = 0.88x. The company stays well inside covenants; leverage is not the binding risk, which is why this balance sheet can support buybacks or acquisitions if returns clear WACC.

Altman Z (market equity 2,160): X1 = 290 / 1,090 = 0.266, X2 = 480 / 1,090 = 0.440, X3 = 200 / 1,090 = 0.183, X4 = 2,160 / 410 = 5.268, X5 = 1,000 / 1,090 = 0.917. Z = 0.319 + 0.617 + 0.606 + 3.161 + 0.917 = 5.62, far above 2.99. Note that X4 contributes 3.16 of the 5.62; a market crash that halves the equity value would still leave Z about 4.0. Using book equity instead (680 / 410 = 1.66, giving 0.995) yields Z of 3.45, still safe, which is a more conservative cross-check.

## 4. Minimal Code / Config / Execution Pattern

```python
ca, cl, cash, ar = 460.0, 170.0, 120.0, 150.0
debt, equity, tl, ta = 270.0, 680.0, 410.0, 1090.0
ebit, da, interest, cfo, capex = 200.0, 50.0, 20.0, 165.0, 80.0
re, wc, revenue, mcap = 480.0, 290.0, 1000.0, 2160.0

ebitda = ebit + da
ratios = {
    "current": ca / cl,
    "quick": (cash + ar) / cl,
    "cash": cash / cl,
    "d_e": debt / equity,
    "nd_ebitda": (debt - cash) / ebitda,
    "icr": ebit / interest,
    "debt_service_cover": (cfo + interest) / (interest + 30.0),
}

def altman_z(mv_equity):
    return (1.2 * wc / ta + 1.4 * re / ta + 3.3 * ebit / ta
            + 0.6 * mv_equity / tl + revenue / ta)

def zone(z):
    return "safe" if z > 2.99 else "grey" if z >= 1.81 else "distress"

for k, v in ratios.items():
    print(f"{k:>18}: {v:.2f}")
z = altman_z(mcap)
print(f"Altman Z {z:.2f} ({zone(z)}), book-equity Z {altman_z(equity):.2f}")
assert round(ratios["current"], 2) == 2.71 and round(z, 2) == 5.62
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Window-dressed current ratio | Strong ratio at year-end, weak mid-year | Delayed payables, borrowed cash parked on the balance sheet | Compare quarterly balance sheets; check revolver usage |
| Illiquid inventory | Good current ratio, poor quick ratio | Slow or obsolete stock | Use quick ratio; check DIO and write-down history |
| EBITDA flattery | Low net debt / EBITDA but heavy CapEx | EBITDA ignores reinvestment | Use net debt / FCF or EBITDA - CapEx |
| Debt maturity cliff | Healthy ratios, then a refinancing crisis | Large bullet maturity in a tight market | Build the maturity ladder; compare with cash and facilities |
| Floating-rate shock | Coverage collapses after rate hikes | Variable-rate debt, no hedges | Check fixed/floating mix and hedges |
| Off-balance-sheet obligations | Low reported leverage | Leases, guarantees, pensions, factoring | Add lease and pension liabilities; read the notes |
| Z-score misapplied | Alarming or comforting Z for a bank or software firm | Model fitted on manufacturers | Use industry-appropriate variants |

**What breaks first in practice:** refinancing. Ratios usually look acceptable until a large maturity coincides with a credit-market closure; the company then fails on timing even though solvency looked fine a quarter earlier. Coverage that looks comfortable on trailing EBIT can also vanish when earnings fall and floating rates rise together.

## 6. Interview Angles

### [Easy] Why does the quick ratio exclude inventory?

Inventory may take months to sell and may need markdowns, so counting it at book overstates near-term cash. Quick ratio shows whether cash and receivables alone can cover current liabilities. It matters most for retailers and manufacturers; for a software firm with no inventory the two ratios are nearly equal.

**Cross-questions to expect:** Why can Walmart run a current ratio below 1.0? What would you check if the current ratio is high but quick ratio is poor?

**Trap:** Calling a low current ratio automatically unsafe regardless of business model.

### [Medium] A credit desk asks you to compare two borrowers with the same debt. How do you decide?

Compare net debt / EBITDA, interest coverage, and net debt / FCF, then the maturity ladder, the fixed-floating mix, covenant headroom and undrawn facilities. Same debt with stable, contracted cash flows (a utility) is safer than the same debt on a cyclical firm. Check capital intensity: a firm with heavy CapEx has less cash available for repayment than EBITDA implies. Ratings and secured versus unsecured ranking complete the picture.

**Cross-questions to expect:** Which ratio is covenant-relevant? How do leases change the comparison under IFRS 16 and ASC 842?

**Trap:** Comparing leverage across industries without adjusting for cash-flow stability.

### [Hard] Acme wants to fund a 300 acquisition entirely with new debt at 7%. EBITDA is 250 and the target adds 40 of EBITDA. Is it financeable, and what happens to coverage?

Pro forma net debt = 150 + 300 = 450 and EBITDA = 250 + 40 = 290, so net debt / EBITDA rises from 0.60x to 1.55x, which is still in the conservative to moderate band. New interest = 300 x 7% = 21, so total interest becomes 41. Pro forma EBIT depends on the target's D&A; assuming it adds 40 of EBIT-equivalent less 10 of D&A, EBIT is about 230 and coverage is 230 / 41 = 5.6x, down from 10.0x but comfortable. Pay-back is 300 / 40 = 7.5 years of EBITDA, and the deal must also clear the return test: incremental NOPAT is 30 x 0.75 = 22.5, a 7.5% return on 300, below the 9.45% WACC (a hurdle of 28.4), so it is financeable but destroys value unless synergies lift EBIT by about 8. A 20% EBIT haircut in a downturn takes coverage to roughly 4.5x, still above the tight zone.

**Cross-questions to expect:** How would covenant limits of 3.0x change your answer? Would you fund half with equity?

**Trap:** Declaring the deal fine because leverage is acceptable, without testing whether the return exceeds the cost of capital.

## 7. Takeaways & Connections

- Liquidity is about timing over 12 months; solvency is about size and service over the life of the debt. Read both.
- Quick and cash ratios give a stress-tested view of liquidity; context (business model, working-capital terms) decides what is normal.
- Net debt / EBITDA and interest coverage are the credit workhorses; adjust EBITDA for CapEx in heavy industries.
- Maturity profile, fixed versus floating exposure and undrawn facilities explain more distress than headline ratios.
- Altman Z is a screen fitted to manufacturers; confirm with market and book-equity versions.

**Connections:** The inputs come from the [Balance Sheet](02-balance-sheet.md) and [Cash Flow Statement](03-cash-flow-statement.md); net debt enters enterprise value in [Valuation Ratios](06-valuation-ratios.md); the cost of debt drives WACC in the [DCF Valuation](07-dcf-valuation.md); leverage and ruin risk for trading accounts are treated in [Leverage, Margin and Risk of Ruin](../08-risk-management/04-leverage-margin-and-risk-of-ruin.md).
