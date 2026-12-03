---
module: "Trading / Fundamental Analysis"
topic: "Valuation Ratios"
subtopic: "P/E, P/B, P/S, P/FCF, EV bridge, EV/EBITDA, EV/EBIT, PEG, justified P/B, choosing the right multiple"
prerequisites: ["05-liquidity-and-leverage-ratios.md"]
difficulty: "intermediate"
tags: ["fundamental-analysis", "valuation", "pe-ratio", "ev-ebitda", "price-to-book", "peg", "fcf-yield"]
status: "unread"
---

# Valuation Ratios

```mermaid
flowchart LR
    P["Price x shares = market cap"] --> EQ["Equity multiples: P/E, P/B, P/S, P/FCF"]
    P --> EV["Enterprise value = market cap + debt - cash"]
    EV --> EM["EV multiples: EV/EBITDA, EV/EBIT, EV/Sales"]
    EQ --> G["PEG: adjust P/E for growth"]
```

## 1. The Problem & Intuition

A price of 21.60 means nothing alone. Is it cheap or expensive? The answer needs something to divide by: earnings, book value, cash flow, revenue. A valuation multiple is simply the price of a claim divided by what that claim produces. The reason there are many of them is that no single denominator suits every business. Earnings mislead for cyclicals at a peak; book value misleads for software firms whose assets are code and brands; revenue ignores profitability entirely.

A second problem is capital structure. A company financed with debt and an identical company financed with equity can show very different price-based multiples even though the businesses are identical, because equity holders sit below the lenders. Enterprise-value multiples fix this by pricing the whole business before the financing split. The work in this lesson is knowing which multiple to use, what is inside it, and when a "cheap" ratio is actually a trap. All Acme numbers continue from the [income statement](01-income-statement.md), [balance sheet](02-balance-sheet.md) and [cash flow statement](03-cash-flow-statement.md).

## 2. First-Principles Mechanics

**Equity multiples (price over a per-share or total measure).** The numerator is market capitalization = price x shares.

`P/E = Price / EPS = Market cap / Net income`. The trailing version uses the last 12 months of reported earnings (known, backward-looking); the forward version uses consensus estimates (forward-looking, dependent on estimate quality); the normalized version smooths earnings across a 5 to 7 year cycle or strips non-recurring items (the market-level equivalent is the Shiller CAPE). The earnings yield is the inverse, E/P. Rough bands: below 10x possibly cheap, or declining, risky or cyclical-peak; 10 to 15x typical for mature slow growers; 15 to 25x moderate growth or quality premium; 25 to 40x high growth is priced in; above 40x speculative. P/E fails for negative earnings, and for cyclicals it lies: a steel company at the top of the cycle reports peak profit and a deceptively low P/E of 5 to 8x. Use normalized through-cycle earnings there.

`P/B = Price / Book value per share = Market cap / Equity`. It suits banks and insurers, asset-heavy businesses and distressed situations, and is meaningless for capital-light firms whose brands and code are not capitalized. P/B below 1.0 prices the company under book value: a bargain or a value trap if the assets are impaired. P/B of 1 to 2x is typical for low-ROE capital-heavy firms and 3 to 10x or more for high-ROE capital-light ones (Visa, MSCI). The link to profitability is the justified P/B from the Gordon model:

`Justified P/B = (ROE - g) / (Cost of equity - g)`

It says a firm earning 20% on equity deserves a higher P/B than one earning 8%, and that P/B above 1 requires ROE above the cost of equity.

`P/S = Market cap / Revenue` serves pre-profit, high-growth and turnaround situations, but ignores margins: a 3% margin business should trade at a much lower P/S than a 30% one. Convert it into an implied maturity multiple: at 10x P/S, if mature peers earn 20% net margins the implied mature P/E is about 50x, which demands very fast growth to justify.

`P/FCF = Market cap / FCF`, with FCF = CFO - CapEx, is arguably the most honest equity multiple because it is not affected by depreciation policy or revenue recognition and it recognizes that CapEx exceeds D&A for growing firms. Roughly 15 to 20x is fair for a moderate-growth, capital-light business, below 15x potentially cheap, above 30x demanding. Its inverse is the FCF yield. Normalize growth CapEx before applying it.

**Enterprise-value multiples.** `EV = Market cap + Total debt - Cash` (plus preferred stock and minority interest where present, less non-operating investments). EV is the price to buy the entire operating business and repay its debt, so it is independent of financing and is preferred for comparing firms with different leverage, for acquisitions, and whenever leverage differs materially. Numerator must match denominator: EV measures all capital providers, so divide it by a pre-interest metric (EBITDA, EBIT, revenue), never by net income.

`EV/EBITDA` is the standard in banking and M&A and approximates operating cash flow before working capital. Typical sector bands are software 15 to 40x, consumer staples 12 to 18x, healthcare services 10 to 16x, industrials 8 to 12x, telecom 6 to 10x, materials 5 to 8x and energy 4 to 7x. Because EBITDA ignores CapEx it overstates cash yield in capital-intensive firms; use `EV/EBIT` (which charges depreciation as a real cost) or EV/FCF there. `EV/Revenue` is for pre-profit companies, and for high-growth SaaS the forward revenue multiple relative to peers is standard.

**PEG** adjusts P/E for growth: `PEG = P/E / EPS growth rate (in percent)`. Peter Lynch's reading is that a P/E equal to the growth rate (PEG 1.0) is fair; below 1.0 possibly undervalued, above 1.5 to 2.0 expensive. It has limits: which growth rate (EPS, revenue, cash flow), whether short-term growth persists, and it ignores risk and starting margin quality.

| Multiple | Best for | Avoid when |
|---|---|---|
| P/E trailing | Stable, mature firms | Cyclical peaks, negative earnings |
| P/E forward | Growth with visible earnings | Guidance uncertainty |
| P/B | Banks, insurers, asset-heavy | Capital-light, IP-driven |
| P/S | Pre-profit growth, turnarounds | Commodities with swinging margins |
| P/FCF | Capital-light, cash-generative | Heavy growth-CapEx years |
| EV/EBITDA | M&A, cross-leverage comparisons | CapEx well above D&A |
| EV/EBIT | Capital-intensive firms | Pre-profit companies |
| EV/Revenue | Early-stage, high growth | Low-margin commodities |
| PEG | Growth screening | Mature or value firms |

Adjust for risk and growth before concluding. Apply a discount for high leverage, cyclical earnings, single-product dependence, customer concentration and regulatory risk; a premium for a durable moat, a capital-light model with high ROIC, long growth runway, recurring revenue and a strong capital-allocation record.

## 3. Worked Numerical / Trace Example

Acme (USD millions): price 21.60, 100M diluted shares, net income 135 (EPS 1.35; FY2024 1.17), forward consensus EPS 1.50, equity 680, revenue 1,000, EBITDA 250, EBIT 200, FCF 85, debt 270, cash 120.

Equity multiples:

1. Market cap = 21.60 x 100 = 2,160.
2. Trailing P/E = 21.60 / 1.35 = 16.0x (earnings yield 6.25%); forward P/E = 21.60 / 1.50 = 14.4x.
3. P/B = 2,160 / 680 = 3.18x. P/S = 2,160 / 1,000 = 2.16x.
4. P/FCF = 2,160 / 85 = 25.4x, an FCF yield of 3.9%. This is far above the P/E because growth CapEx and working capital absorb cash (see the [cash flow statement](03-cash-flow-statement.md)).

EV bridge: 2,160 market cap + 270 debt - 120 cash = 2,310. Then EV/EBITDA = 2,310 / 250 = 9.24x, EV/EBIT = 2,310 / 200 = 11.55x, EV/Revenue = 2.31x.

PEG: EPS growth = 1.35 / 1.17 - 1 = 15.4%, so PEG = 16.0 / 15.4 = 1.04, roughly "fair" by Lynch's rule.

Justified P/B: ROE (average equity) = 21.4%, cost of equity 10.5% (built in the [DCF](07-dcf-valuation.md) lesson), g = 4%. Justified P/B = (0.214 - 0.04) / (0.105 - 0.04) = 2.68x. The market pays 3.18x, so it is pricing either higher growth or persistently higher ROE. Solving for the implied growth: (0.214 - g) = 3.18 x (0.105 - g) gives g = 5.5%. That is a falsifiable statement about the price, which is more useful than "it looks expensive."

Capital-structure neutrality: take a competitor "Levered Co" with the same operations (EBITDA 250, EBIT 200) and the same EV of 2,310, but net debt of 900. Its equity is 1,410, interest at 7% is 63, EBT = 200 - 63 = 137, net income = 137 x 0.75 = 102.75, so P/E = 1,410 / 102.75 = 13.7x against Acme's 16.0x, while both trade at 9.24x EV/EBITDA. The lower P/E is not cheapness; it is higher equity risk from leverage. This is why EV multiples are the cleaner comparison and P/E needs leverage context.

## 4. Minimal Code / Config / Execution Pattern

```python
price, shares = 21.60, 100.0
ni, eps_prev, eps_fwd = 135.0, 1.17, 1.50
equity, revenue, ebitda, ebit, fcf = 680.0, 1000.0, 250.0, 200.0, 85.0
debt, cash = 270.0, 120.0
roe, ke, g = 0.214, 0.105, 0.04

mcap = price * shares
ev = mcap + debt - cash
eps = ni / shares
growth = (eps / eps_prev - 1) * 100

multiples = {
    "P/E trailing": price / eps,
    "P/E forward": price / eps_fwd,
    "P/B": mcap / equity,
    "P/S": mcap / revenue,
    "P/FCF": mcap / fcf,
    "EV/EBITDA": ev / ebitda,
    "EV/EBIT": ev / ebit,
    "EV/Sales": ev / revenue,
    "PEG": (price / eps) / growth,
}
justified_pb = (roe - g) / (ke - g)
implied_g = (roe - (mcap / equity) * ke) / (1 - mcap / equity)

for name, value in multiples.items():
    print(f"{name:>13}: {value:6.2f}")
print(f"justified P/B {justified_pb:.2f}, market-implied g {implied_g:.1%}, EV {ev:.0f}")
assert ev == 2310.0 and round(multiples["EV/EBITDA"], 2) == 9.24
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Cyclical-peak P/E | Single-digit P/E on a commodity firm just before earnings fall | Peak earnings capitalized as if permanent | Normalize across the cycle; use EV/EBITDA on mid-cycle margins |
| Buying "cheap" P/B | P/B below 1 yet price keeps falling | Impaired or overstated assets | Check tangible book, asset quality and ROE vs cost of equity |
| EV mismatch | EV divided by net income, or P/E compared with EV/EBITDA | Numerator and denominator on different claims | Pair equity price with equity metrics; EV with pre-interest metrics |
| Stale net debt | EV off by a large amount after an acquisition or buyback | Using last year's balance sheet | Use latest quarter; include leases, preferred and minorities |
| Growth CapEx distorts FCF | P/FCF looks very high for a growing firm | Investment spending expensed through cash | Split maintenance and growth CapEx; compare with P/E |
| PEG over-trusted | PEG under 1 for a firm with unreliable growth | Single noisy growth estimate | Cross-check with revenue growth, ROIC and forward estimates |
| Multiple compression ignored | Earnings grow 15%, stock falls | Multiple de-rates faster than earnings rise | Decompose return into earnings growth, multiple change, yield |

**What breaks first in practice:** the denominator. Earnings are restated, normalized or guided away from reality, while the price-based part is observable. A multiple that looks stable can hide a falling denominator, so always look at the trend of the underlying metric alongside the ratio.

## 6. Interview Angles

### [Easy] Why is EV/EBITDA preferred over P/E when comparing two companies with different debt?

EV prices the whole operating business before the split between lenders and shareholders, and EBITDA is before interest, so both sides of the ratio ignore capital structure. P/E is after interest, so the same operations show a lower P/E for the levered firm because its equity is riskier.

**Cross-questions to expect:** When does EV/EBITDA mislead? How do you handle leases and minorities in EV?

**Trap:** Forgetting that EBITDA ignores CapEx, so asset-heavy firms look cheaper than they are.

### [Medium] A steelmaker trades at 6x P/E at record profits. Is it cheap?

Probably not. Profits at the cycle peak are unsustainable, so 6x on peak earnings may equal 15x or more on normalized earnings. Average margins over 5 to 7 years, or use EV/EBITDA at mid-cycle margins, and check the position in the commodity cycle. Low P/E at a peak and high P/E at a trough is the typical cyclical pattern: the market looks through the cycle while the trailing ratio does not.

**Cross-questions to expect:** What would you look at to date the cycle? Why does the P/E look high at the trough?

**Trap:** Buying cyclicals on low trailing P/E and holding into the downturn.

### [Hard] Acme trades at 3.18x book with a 21.4% ROE and a 10.5% cost of equity. What growth is the market implying, and what does PEG say?

Set justified P/B equal to market: (0.214 - g) / (0.105 - g) = 3.18, so g = 5.5% perpetual growth in the Gordon framework. That is above typical nominal GDP-like growth of 4%, which gives a justified 2.68x, so a buyer needs either persistently higher ROE or growth above 4% to earn the cost of equity. PEG of 1.04 (16.0x P/E over 15.4% growth) looks fair, but it uses a trailing growth rate that includes working-capital-driven expansion and is unlikely to persist indefinitely. If EPS growth normalizes to 8%, PEG becomes 2.0, which looks expensive. The two methods agree on this: the price assumes the current growth lasts.

**Cross-questions to expect:** How sensitive is justified P/B to a 1-point change in g? How would a 1-point rise in cost of equity change the answer?

**Trap:** Treating PEG of about 1 as proof of fair value without questioning how long the growth lasts.

## 7. Takeaways & Connections

- A multiple is price over what the claim produces; choose the denominator to match the business and the claim.
- EV = market cap + debt - cash; pair EV with pre-interest metrics and equity price with equity metrics.
- Justified P/B = (ROE - g) / (cost of equity - g) ties valuation directly to profitability.
- P/FCF and FCF yield are the least manipulable equity multiples; EV/EBIT beats EV/EBITDA for heavy-CapEx firms.
- Cyclicals need normalized earnings; PEG needs a credible growth rate and a view on its duration.
- Invert the multiple: ask what growth or return the current price implies.

**Connections:** Return and leverage inputs come from [Profitability Ratios](04-profitability-ratios.md) and [Liquidity and Leverage Ratios](05-liquidity-and-leverage-ratios.md). To value from cash flows instead of multiples, continue to the [DCF Valuation](07-dcf-valuation.md); to anchor on peers see [Relative Valuation](08-relative-valuation.md); and to demand a discount to value see [Margin of Safety](09-margin-of-safety.md).
