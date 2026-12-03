---
module: "Trading / Fundamental Analysis"
topic: "Balance Sheet"
subtopic: "Assets = liabilities + equity, working capital cycle, goodwill, debt, book value, off-balance-sheet risks"
prerequisites: ["01-income-statement.md"]
difficulty: "beginner"
tags: ["fundamental-analysis", "balance-sheet", "working-capital", "goodwill", "book-value", "net-debt"]
status: "unread"
---

# Balance Sheet

```mermaid
flowchart LR
    A["Assets (what the firm owns)"] --> E["Assets = Liabilities + Equity"]
    L["Liabilities (what it owes)"] --> E
    Q["Equity (what belongs to owners)"] --> E
    IS["Net income less dividends"] -->|"adds to retained earnings"| Q
```

## 1. The Problem & Intuition

The income statement says Acme Tools earned 135 last year. It does not say whether the company can survive a bad quarter, how much of the business is financed by creditors, or whether the profits are sitting in uncollected invoices and unsold inventory. Two companies with identical earnings can have opposite risk: one with cash and little debt, one with thin liquidity and a wall of maturities. The balance sheet answers those questions.

It is a snapshot of financial position at one date: what the company owns (assets), what it owes (liabilities), and what is left for shareholders (equity). The snapshot nature is both its strength and its trap. A single year-end figure can be window-dressed, so you read it as a pair (this year against last year) and alongside the flows that connect them.

## 2. First-Principles Mechanics

The governing identity never breaks: **Assets = Liabilities + Shareholders' Equity**. Every asset is financed either by creditors or by owners. Double-entry bookkeeping guarantees that every transaction moves both sides equally, so a balance sheet that fails to balance has an error, and an analyst who rebuilds it from the other two statements has a powerful consistency check.

**Current assets** convert to cash within 12 months: cash and equivalents (instruments under 90 days), short-term investments, accounts receivable (AR, net of an allowance for bad debts), inventory and prepaids. **Non-current assets** serve longer: net PP&E (gross PP&E minus accumulated depreciation), goodwill, intangibles, long-term investments and deferred tax assets.

**Current liabilities** fall due within 12 months: accounts payable (AP), accrued expenses, the current portion of debt and deferred revenue. **Long-term liabilities** include debt, deferred tax liabilities, pensions and lease obligations (on the balance sheet since ASC 842 and IFRS 16 in 2019). **Equity** is common stock plus additional paid-in capital (APIC), retained earnings (cumulative net income minus dividends), treasury stock (a negative entry for repurchased shares) and accumulated other comprehensive income (AOCI).

Three days-based metrics describe how efficiently the working-capital cycle runs:

| Metric | Formula | Rising value means |
|---|---|---|
| Days sales outstanding (DSO) | AR / (Revenue / 365) | Slower collection or aggressive recognition |
| Days inventory outstanding (DIO) | Inventory / (COGS / 365) | Weaker demand or overstocking |
| Days payable outstanding (DPO) | AP / (COGS / 365) | More supplier credit: bargaining power or stress |
| Cash conversion cycle | DSO + DIO - DPO | More cash tied up per unit of sales |

Four balance-sheet summary measures follow from the identity:

- **Working capital** = current assets - current liabilities. Negative is fine for subscription or fast-turn retail models and worrying for most others.
- **Book value** = total equity; book value per share = equity / diluted shares; P/B = price / book value per share.
- **Tangible book value (TBV)** = equity - goodwill - intangibles, the conservative floor for banks and distress cases.
- **Net debt** = total debt - cash and short-term investments, the figure that enters enterprise value. A company with 500 of debt and 600 of cash has net cash of 100.

**Goodwill** is the premium paid in an acquisition above the fair value of identifiable net assets; it never arises organically. It is not amortized but is tested for impairment annually, and an impairment hits the income statement. Self-built brands are not capitalized under US GAAP, so brand-heavy companies show smaller asset bases than acquisitive peers. **Inventory method** matters: FIFO produces lower COGS (higher profit) than LIFO in inflation; US GAAP allows both, IFRS only FIFO. **Long-term investments** are consolidated above 50% ownership and equity-accounted at 20% to 50%.

## 3. Worked Numerical / Trace Example

Acme's balance sheets (USD millions), continuing from the [income statement](01-income-statement.md):

| Item | FY2025 | FY2024 |
|---|---:|---:|
| Cash | 120 | 100 |
| Accounts receivable | 150 | 130 |
| Inventory | 170 | 150 |
| Prepaids | 20 | 20 |
| **Current assets** | **460** | **400** |
| Net PP&E | 530 | 500 |
| Goodwill and intangibles | 100 | 100 |
| **Total assets** | **1,090** | **1,000** |
| Accounts payable | 96 | 80 |
| Accrued expenses | 44 | 40 |
| Current portion of debt | 30 | 30 |
| **Current liabilities** | **170** | **150** |
| Long-term debt | 240 | 270 |
| **Total liabilities** | **410** | **420** |
| Common stock + APIC | 200 | 200 |
| Retained earnings | 480 | 380 |
| **Total equity** | **680** | **580** |
| **Liabilities + equity** | **1,090** | **1,000** |

Check the identity for FY2025: 410 + 680 = 1,090 = total assets. FY2024: 420 + 580 = 1,000.

Check the tie to the income statement. Retained earnings rose from 380 to 480, an increase of 100. Net income was 135 and dividends were 35, so 135 - 35 = 100. This is the link between the statements: earnings that are not paid out accumulate in equity.

Check the tie to PP&E: opening 500 + CapEx 80 - depreciation 50 = 530. (The 80 of CapEx and the 50 of D&A will reappear in the [cash flow statement](03-cash-flow-statement.md).)

Now the derived metrics for FY2025:

1. Working capital = 460 - 170 = 290 (FY2024: 250).
2. DSO = 150 / (1,000 / 365) = 54.8 days (FY2024: 130 / (900 / 365) = 52.7).
3. DIO = 170 / (600 / 365) = 103.4 days (FY2024: 150 / (549 / 365) = 99.7).
4. DPO = 96 / (600 / 365) = 58.4 days (FY2024: 80 / (549 / 365) = 53.2).
5. Cash conversion cycle = 54.8 + 103.4 - 58.4 = 99.8 days (FY2024: 99.3), essentially flat.
6. Book value per share = 680 / 100 = $6.80; TBV = 680 - 100 = 580, or $5.80 per share.
7. Total debt = 30 + 240 = 270; net debt = 270 - 120 = 150.
8. Goodwill and intangibles as a share of total assets = 100 / 1,090 = 9.2%, far below the 30% to 40% alarm level.

Interpretation: AR grew 15.4% against revenue growth of 11.1%, and inventory grew 13.3% against COGS growth of 9.3% (600 / 549). Both are mild flags: slower collection and slower inventory turn. The extra supplier credit (AP up 20%) hides it in the cash cycle. That is a "watch item," not a verdict, and it is exactly how an early warning looks before it becomes a problem.

## 4. Minimal Code / Config / Execution Pattern

```python
bs = {
    2025: dict(cash=120, ar=150, inv=170, prepaid=20, ppe=530, gw=100,
               ap=96, accrued=44, std=30, ltd=240, apic=200, re=480),
    2024: dict(cash=100, ar=130, inv=150, prepaid=20, ppe=500, gw=100,
               ap=80, accrued=40, std=30, ltd=270, apic=200, re=380),
}
revenue = {2025: 1000, 2024: 900}
cogs = {2025: 600, 2024: 549}


def summarize(y):
    b = bs[y]
    ca = b["cash"] + b["ar"] + b["inv"] + b["prepaid"]
    assets = ca + b["ppe"] + b["gw"]
    cl = b["ap"] + b["accrued"] + b["std"]
    liab = cl + b["ltd"]
    equity = b["apic"] + b["re"]
    assert assets == liab + equity, "balance sheet does not balance"
    dso = b["ar"] / (revenue[y] / 365)
    dio = b["inv"] / (cogs[y] / 365)
    dpo = b["ap"] / (cogs[y] / 365)
    net_debt = b["std"] + b["ltd"] - b["cash"]
    return dict(assets=assets, wc=ca - cl, equity=equity, dso=round(dso, 1),
                dio=round(dio, 1), dpo=round(dpo, 1), ccc=round(dso + dio - dpo, 1),
                tbv=equity - b["gw"], net_debt=net_debt)


print(summarize(2025))
print(summarize(2024))
# retained earnings roll-forward: NI 135 - dividends 35
assert bs[2025]["re"] == bs[2024]["re"] + 135 - 35
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Goodwill-heavy balance sheet | Goodwill above 30% to 40% of assets | Serial, expensive acquisitions | Use TBV; check history of impairments |
| Receivables outrunning revenue | DSO rising for several periods | Loose credit or early recognition | Trend DSO; read bad-debt allowance and revenue policy |
| Inventory outrunning COGS | DIO rising, later write-downs | Weakening demand, obsolete stock | Compare DIO to peers; read inventory footnote |
| Hidden obligations | Commitments only in footnotes | Contingencies, securitized receivables, VIEs | Read commitments and contingencies notes |
| Buyback-driven negative equity | Book equity negative, D/E meaningless | Repurchases above intrinsic value | Use net debt / EBITDA and tangible measures |
| Deferred tax asset build-up | Large DTA at a struggling company | Past losses with no path to taxable income | Check valuation allowance risk |
| Maturity wall | Large debt due in 1 to 3 years | Short-dated funding in a high-rate market | Read the debt maturity schedule and revolver capacity |

**What breaks first in practice:** liquidity at the refinancing date. A stretched working-capital cycle combined with concentrated maturities forces a company to roll debt at the worst possible time, and the equity absorbs the repricing before any earnings miss shows up.

## 6. Interview Angles

### [Easy] Why must the balance sheet balance, and what feeds retained earnings?

Every asset is financed by creditors or owners, and double-entry bookkeeping moves both sides equally. Retained earnings roll forward as opening balance plus net income minus dividends; for Acme, 380 + 135 - 35 = 480.

**Cross-questions to expect:** What changes if the company buys back stock? Where do dividends appear on the balance sheet?

**Trap:** Saying equity equals market cap. Book equity is historical accounting value, not what the market pays.

### [Medium] Receivables grew 15% on 11% revenue growth. What do you do?

Compute DSO across at least 8 quarters and compare with peers, then check the allowance for doubtful accounts, customer concentration, any change in credit terms, and whether operating cash flow lags net income. A single quarter is noise; a persistent drift is a signal. Acme's DSO moved from 52.7 to 54.8 days, which is a watch item.

**Cross-questions to expect:** How does channel stuffing show up? Could faster growth in a new, slower-paying segment explain it?

**Trap:** Treating higher AR as automatically manipulative. Growth into larger enterprise customers legitimately lengthens payment terms.

### [Hard] Management announces a 150 buyback funded by debt. What happens to Acme's balance sheet and risk?

New debt brings in 150 of cash and the repurchase sends it straight out, so total assets stay at 1,090 while liabilities rise to 560 and treasury stock cuts equity from 680 to 530. Debt rises to 420, D/E goes from 0.40 to 0.79 (420 / 530), and net debt / EBITDA from 0.6x to 1.2x (300 / 250). That is still moderate, but ROE rises mechanically because the denominator shrinks, which is leverage, not improved operations.

**Cross-questions to expect:** At what price is the buyback value-creating? How does interest cost change EPS accretion?

**Trap:** Declaring higher ROE as better business quality when it comes from a shrinking equity base.

## 7. Takeaways & Connections

- Assets = Liabilities + Equity; retained earnings link the income statement to the balance sheet.
- The working-capital cycle (DSO, DIO, DPO) shows how much cash growth consumes.
- Goodwill, off-balance-sheet items and the debt maturity schedule decide how fragile book value is.
- Net debt, not gross debt, feeds enterprise value; tangible book value is the conservative anchor.
- Read two periods side by side and always reconcile to the other two statements.

**Connections:** The cash movements that explain this year's changes are in the [Cash Flow Statement](03-cash-flow-statement.md). The ratios that use these figures are in [Liquidity and Leverage Ratios](05-liquidity-and-leverage-ratios.md), and P/B is covered in [Valuation Ratios](06-valuation-ratios.md).
