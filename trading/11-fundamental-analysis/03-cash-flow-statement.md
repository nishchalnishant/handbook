---
module: "Trading / Fundamental Analysis"
topic: "Cash Flow Statement"
subtopic: "Indirect-method OCF, working-capital effects, CapEx, FCF, FCFF vs FCFE, financing, red flags"
prerequisites: ["02-balance-sheet.md"]
difficulty: "intermediate"
tags: ["fundamental-analysis", "cash-flow", "free-cash-flow", "fcff", "fcfe", "working-capital", "capex"]
status: "unread"
---

# Cash Flow Statement

```mermaid
flowchart LR
    NI["Net income"] --> OCF["Operating cash flow"]
    DA["Add back D&A and SBC"] --> OCF
    WC["Working-capital changes"] --> OCF
    OCF --> FCF["Free cash flow (OCF - CapEx)"]
    CX["CapEx (investing)"] --> FCF
    FCF --> FIN["Dividends, buybacks, debt paydown (financing)"]
    FIN --> CASH["Change in cash"]
```

## 1. The Problem & Intuition

Revenue is vanity, profit is sanity, cash is reality. A company can report rising profit and still run out of money: it sells on credit that customers never repay, builds inventory nobody buys, or capitalizes costs so they bypass the income statement. Suppliers, lenders and employees are paid in cash, not accruals. The cash flow statement strips away the accrual layer and shows what actually entered and left the business.

It is also the hardest statement to manipulate. Accrual choices move profit between periods, but cash is cash. That is why the consistent gap between net income and operating cash flow is the single most informative divergence in financial analysis, and why free cash flow, not EPS, anchors valuation in a DCF.

## 2. First-Principles Mechanics

The statement has three sections that sum to the change in cash: `Net change in cash = CFO + CFI + CFF`, and `Ending cash = Beginning cash + Net change`. Ending cash must equal cash on the [balance sheet](02-balance-sheet.md).

**Operating activities (CFO).** The indirect method starts from net income and adjusts for non-cash items and working-capital changes. Add back D&A (a non-cash charge that reduced profit but not cash) and stock-based compensation (non-cash but a real dilution cost). Then adjust for working capital with one rule: an increase in an operating asset uses cash, an increase in an operating liability releases cash.

| Working-capital item | Increase | Decrease |
|---|---|---|
| Accounts receivable | Uses cash (CFO down) | Releases cash |
| Inventory | Uses cash (CFO down) | Releases cash |
| Accounts payable | Releases cash (CFO up) | Uses cash |
| Deferred revenue | Releases cash (CFO up) | Uses cash |

A fast-growing business therefore shows CFO lagging net income because receivables and inventory build; that is normal as long as it is tied to revenue growth.

**Investing activities (CFI).** CapEx is the main line. Maintenance CapEx sustains current capacity and is hard to isolate (rely on management commentary or the ratio of CapEx to D&A). Growth CapEx adds capacity and is value-creating only when returns exceed the cost of capital. Acquisitions appear as large one-time outflows, and divestiture proceeds are a source of cash that should not be mistaken for operating generation. Typical CapEx / revenue varies by industry:

| Industry | CapEx / revenue |
|---|---|
| Software, asset-light tech | 2 to 5% |
| Consumer staples | 3 to 6% |
| Healthcare, pharma | 5 to 10% |
| Manufacturing | 5 to 12% |
| Semiconductors | 10 to 20% |
| Telecom, cable | 15 to 25% |
| Airlines, rail | 15 to 25% |
| Oil and gas E&P | 20 to 40% |

**Free cash flow.** `FCF = CFO - CapEx` is cash left after sustaining and growing the asset base, the "owner earnings" that can fund dividends, buybacks, debt reduction or acquisitions. Derived measures: FCF margin = FCF / revenue; FCF yield = FCF / market cap; cash conversion = CFO / net income (above 1.0 signals quality); dividend coverage = FCF / dividends (above 1.5x is comfortable; below 1.0 means dividends are funded by borrowing or asset sales).

Two variants matter for valuation:

- `FCFF = EBIT x (1 - t) + D&A - change in NWC - CapEx`, cash to all capital providers before financing; discount it at WACC in a DCF.
- `FCFE = Net income + D&A - CapEx - change in NWC + net borrowing`, cash to equity holders after debt flows.

**Financing activities (CFF).** Debt issuance and repayment, dividends, buybacks and equity issuance. Separate refinancing (neutral) from net new borrowing (adds leverage). Judge buybacks by price paid against intrinsic value, and net them against SBC issuance: a company that repurchases 5,000 of stock while issuing 3,000 in SBC retires only 2,000 net. Assess dividends against FCF, not net income.

## 3. Worked Numerical / Trace Example

Acme's FY2025 cash flow statement (USD millions), built from the income statement and the two balance sheets:

| Section | Line | FY2025 |
|---|---|---:|
| Operating | Net income | 135 |
| | D&A | 50 |
| | Increase in AR | (20) |
| | Increase in inventory | (20) |
| | Increase in AP | 16 |
| | Increase in accrued expenses | 4 |
| | **Cash from operations** | **165** |
| Investing | CapEx | (80) |
| | **Cash from investing** | **(80)** |
| Financing | Debt repayment | (30) |
| | Dividends | (35) |
| | **Cash from financing** | **(65)** |
| | **Net change in cash** | **20** |
| | Beginning cash | 100 |
| | **Ending cash** | **120** |

Each line comes from a balance-sheet change: AR 130 to 150 is -20, inventory 150 to 170 is -20, AP 80 to 96 is +16, accrued 40 to 44 is +4, and prepaids were flat. Net working-capital drag is -20 - 20 + 16 + 4 = -20. CapEx of 80 explains PP&E: 500 + 80 - 50 = 530. Debt falls from 300 to 270, hence the 30 repayment; dividends of 35 match the retained-earnings roll-forward (380 + 135 - 35 = 480). Ending cash of 120 matches the balance sheet, so the three statements tie.

Analysis:

1. Cash conversion = 165 / 135 = 1.22, which looks healthy, but it is helped by 50 of D&A.
2. FCF = 165 - 80 = 85. FCF margin = 85 / 1,000 = 8.5%. FCF / net income = 63%.
3. Why does FCF trail earnings by 50? Net income 135 + D&A 50 - CapEx 80 - working capital 20 = 85. The gap splits into working capital (20) and growth CapEx above D&A (30). Both are consequences of 11% revenue growth, not signs of weakness.
4. FCF yield at the 2,160 market cap = 85 / 2,160 = 3.9%.
5. Dividend coverage = 85 / 35 = 2.4x. Dividends plus debt paydown (65) are well covered, leaving 20 added to cash.
6. FCFF = 200 x 0.75 + 50 - 20 - 80 = 100. FCFE = 135 + 50 - 80 - 20 + (-30) = 55, which equals CFO - CapEx + net borrowing = 165 - 80 - 30. The 45 gap between FCFF and FCFE is after-tax interest of 15 plus 30 of debt repayment.

If growth paused (CapEx falls to D&A of 50 and working capital stops absorbing cash), FCF would approach net income at about 135, a 6.25% yield. That is the owner-earnings power the growth is temporarily consuming.

## 4. Minimal Code / Config / Execution Pattern

```python
ni, da, tax = 135.0, 50.0, 0.25
ebit = 200.0
d_ar, d_inv, d_ap, d_accrued = 20.0, 20.0, 16.0, 4.0
capex, debt_repaid, dividends = 80.0, 30.0, 35.0
cash_open, price, shares = 100.0, 21.60, 100.0

d_nwc = d_ar + d_inv - d_ap - d_accrued          # net cash absorbed by working capital
cfo = ni + da - d_nwc
cfi = -capex
cff = -debt_repaid - dividends
cash_close = cash_open + cfo + cfi + cff

fcf = cfo - capex
fcff = ebit * (1 - tax) + da - d_nwc - capex
fcfe = ni + da - capex - d_nwc - debt_repaid
mcap = price * shares

print(f"CFO {cfo:.0f}, FCF {fcf:.0f}, FCFF {fcff:.0f}, FCFE {fcfe:.0f}, close {cash_close:.0f}")
print(f"conversion {cfo / ni:.2f}, FCF yield {fcf / mcap:.1%}, div cover {fcf / dividends:.1f}x")
assert cash_close == 120.0 and fcfe == cfo - capex - debt_repaid
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Earnings above cash | Net income above CFO for 3 to 5 years | Aggressive revenue recognition, channel stuffing | Track cash conversion and AR growth; see [Earnings Quality](15-earnings-quality.md) |
| Capitalized operating costs | Healthy CFO, high CapEx, flattering profit | Costs moved from the P&L to the balance sheet | Compare CapEx to D&A and to peers; use FCF, not CFO |
| Underinvestment | CapEx persistently below D&A without shrinkage | Deferred maintenance | Examine asset age (net / gross PP&E) and capacity data |
| One-off FCF from working capital | FCF jump from inventory cuts or delayed payables | Not repeatable | Look at multi-year FCF and DPO trend |
| Financing-funded operations | Negative CFO paid for by repeated debt or equity | Business burning cash | Check runway and credible path to profit |
| SBC hidden in CFO | OCF strong but share count rising | SBC added back as non-cash | Report FCF less SBC for capital-light tech |
| Growth trap | Heavy negative CFI with thin CFO | Investing at returns below cost of capital | Compare ROIC to WACC (see [Profitability Ratios](04-profitability-ratios.md)) |

**What breaks first in practice:** the working-capital line. Receivables and inventory absorb cash silently while earnings look fine, and one-off releases (cutting inventory, stretching suppliers) make a single year's FCF look better than the business really is.

## 6. Interview Angles

### [Easy] Why is D&A added back in operating cash flow, and does that make EBITDA cash flow?

D&A reduced net income but no cash left the company, so the indirect method adds it back. EBITDA is not cash flow, though: it ignores CapEx, working capital and taxes. For capital-intensive firms it overstates cash earnings because assets must be replaced.

**Cross-questions to expect:** Where do you see D&A on the three statements? What if CapEx is far below D&A?

**Trap:** Ignoring that D&A tracks real asset consumption in asset-heavy sectors.

### [Medium] A tech firm reports OCF of 1,000 and SBC of 400. Capex is 150. What is its owner free cash flow?

Reported FCF is 1,000 - 150 = 850, but 400 of the OCF is the non-cash SBC add-back that is paid in diluting shares. Adjusted FCF = 1,000 - 150 - 400 = 450. If the company also buys back stock to offset dilution, that outflow is the true cash cost; netting buybacks against SBC issuance shows how much shrinkage is real.

**Cross-questions to expect:** Should SBC always be deducted? How does this change the FCF yield?

**Trap:** Valuing on reported FCF and then being surprised by a rising share count.

### [Hard] Acme's FCF is 85 against net income of 135. Is the earnings quality poor?

No. Reconcile the gap: 135 + 50 - 80 - 20 = 85. Working capital absorbed 20 and CapEx exceeded D&A by 30 while revenue grew 11%. Cash conversion (CFO / NI) is 1.22, above 1.0. The red flag would be if the gap persisted with receivables growing faster than revenue; Acme's receivables grew 15.4% against 11.1% revenue, so keep monitoring DSO. If growth stopped, FCF would approach 135 (CapEx near D&A, no working capital build), a 6.25% FCF yield at the current price, compared with 3.9% today.

**Cross-questions to expect:** How do you separate maintenance from growth CapEx? What FCF would you capitalize in a DCF?

**Trap:** Penalizing growth CapEx as if it were poor earnings quality; growth spend must be judged against its return.

## 7. Takeaways & Connections

- Net change in cash = CFO + CFI + CFF; the ending balance must match the balance sheet.
- Increases in receivables and inventory consume cash; increases in payables and deferred revenue release it.
- FCF = CFO - CapEx is owner cash; FCFF feeds a DCF at WACC, FCFE belongs to equity holders.
- Judge dividends against FCF and buybacks against price paid and SBC offset.
- A persistent gap of net income above CFO is the most important warning in the statements.

**Connections:** FCFF is the input to the [DCF Valuation](07-dcf-valuation.md); FCF yield and P/FCF are in [Valuation Ratios](06-valuation-ratios.md); the earnings-versus-cash tests continue in [Earnings Quality](15-earnings-quality.md). For the preceding statements see the [Income Statement](01-income-statement.md) and [Balance Sheet](02-balance-sheet.md).
