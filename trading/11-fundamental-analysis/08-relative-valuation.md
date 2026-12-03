---
module: "Trading / Fundamental Analysis"
topic: "Relative Valuation"
subtopic: "Trading comps, peer selection, quartile ranges, precedent transactions, control premium, football field, comps pitfalls"
prerequisites: ["07-dcf-valuation.md"]
difficulty: "intermediate"
tags: ["fundamental-analysis", "relative-valuation", "comps", "precedent-transactions", "control-premium", "football-field"]
status: "unread"
---

# Relative Valuation

```mermaid
flowchart TD
    A["Define peer group (4 to 8 tight peers)"] --> B["Spread multiples (LTM and NTM)"]
    B --> C["Median and quartiles"]
    C --> D["Apply range to subject metric"]
    D --> E["Implied EV, less net debt, per share"]
    P["Precedent deals (control premium)"] --> F["Football field"]
    E --> F
    DCF["DCF range"] --> F
```

## 1. The Problem & Intuition

A [DCF](07-dcf-valuation.md) requires a forecast, a discount rate and a terminal assumption, and the answer swings with each. Analysts, bankers and traders need a faster and more market-grounded anchor: what are similar businesses worth right now? Relative valuation answers by assuming that similar assets trade at similar prices, scaling a peer multiple onto the subject's own earnings, EBITDA or revenue.

Its strength is that it embeds current risk appetite, rates and sector sentiment. Its weakness is the mirror image: if the whole peer group is overpriced, the method simply inherits the mispricing. Comps tell you whether a stock is cheap relative to peers, not whether the sector is cheap. The practical skill is building a defensible peer set, reading the distribution rather than a single number, adjusting for real differences without adjusting them away, and showing the result next to intrinsic value and deal evidence so that disagreements become visible. This lesson continues with Acme Tools, using the multiples defined in [Valuation Ratios](06-valuation-ratios.md).

## 2. First-Principles Mechanics

**Trading comps (comparable company analysis).** Step one is the peer group. Start with the company's own stated competitors (annual report, investor presentations), then screen on industry and sub-industry (GICS or SIC), business model (a pure-play SaaS firm is not a diversified tech conglomerate), size (market cap roughly 0.3x to 3.0x of the subject), growth, profitability, capital intensity and geography. Prefer 4 to 8 tight peers over 15 to 20 loose ones; more comps does not mean better analysis.

| Criterion | Why it matters |
|---|---|
| Same end market | Comparable demand dynamics |
| Similar gross margin | Similar pricing power |
| Similar growth | The market capitalizes comparable forward earnings |
| Similar capital intensity | CapEx and balance sheet shape FCF multiples |
| Similar geography | Country risk, tax, regulation |

Step two is spreading multiples for each peer: EV/LTM revenue, EV/NTM revenue, EV/LTM EBITDA, EV/NTM EBITDA, P/E LTM and NTM, and P/FCF. Use NTM (forward) multiples for fast-growing firms and for companies at different stages, because LTM understates current scale; use LTM when guidance visibility is low or the businesses are stable and mature. Step three is statistics: minimum, 25th percentile, median, 75th percentile, maximum and mean. Prefer the median, which is robust to outliers.

Step four applies the range to the subject: `Implied EV = Subject metric x Multiple`; `Implied equity = EV - Net debt`; `Implied price = Equity / Diluted shares`. For equity multiples such as P/E, multiply by EPS directly. Step five reconciles the methods in a football field, a chart of the implied value range from each method, where the overlap forms the central estimate.

Adjust thinking for real differences rather than forcing identical multiples:

| Difference | How to treat it |
|---|---|
| Higher growth than peers | Justify a premium to the median |
| Lower margin than peers | Discount, or use mature-state margins |
| Higher leverage | EV multiples are unaffected; equity value is compressed and P/E compares poorly |
| One-time earnings items | Normalize before applying the multiple |
| Different geographic mix | Adjust for country risk premium |
| Goodwill-heavy acquirer | Be cautious with EV/EBITDA if acquired businesses underperform |

**Precedent transactions (deal comps).** These value a company from what acquirers paid for similar businesses. Acquirers pay a control premium: the extra over the unaffected market price needed to obtain control and execute a deal, historically 20 to 40%. Use them to estimate acquisition value, to anchor the bull case, and to set targets where M&A is a plausible catalyst. Build them by screening for the same industry, comparable size, recency (3 to 5 years; rates and sentiment change) and sufficient disclosure (press releases, 8-K filings, databases). Then compute `Transaction EV = Deal equity value + assumed debt - assumed cash` (based on the negotiated price, not the market price), the EV/LTM revenue and EV/LTM EBITDA multiples, P/E, and the premium to the unaffected price `(Deal price - Unaffected price) / Unaffected price`. Transaction multiples typically run 15 to 40% above trading comps because of control premium, synergies and competitive bidding. A company trading well below deal multiples may be a takeover candidate.

**Which multiple for which business.** EV/EBITDA suits capital-intensive and leveraged companies and M&A, but avoid it for high-CapEx firms (a cable company with 80% EBITDA margins still has massive CapEx). P/E fits profitable stable businesses and consumer comparisons but not negative earnings, heavy leverage or cyclical peaks. EV/Revenue suits pre-profit, SaaS and turnaround situations but not margin-diverse sets. P/B suits banks, insurers, asset managers and real estate; P/FCF suits capital-light cash generators and cross-capital-structure cash-yield comparisons, not firms with lumpy CapEx or heavy growth reinvestment.

## 3. Worked Numerical / Trace Example

Acme (EBITDA 250, EPS 1.35, revenue 1,000, net debt 150, 100M shares, price 21.60) against five fictional peers:

| Peer | EPS growth | EV/EBITDA LTM | P/E LTM | EV/Revenue |
|---|---:|---:|---:|---:|
| Bolt Industrial | 6% | 8.5x | 14.0x | 1.6x |
| Cobalt Machinery | 8% | 9.0x | 16.0x | 1.9x |
| Delta Fasteners | 10% | 10.0x | 17.0x | 2.2x |
| Everest Hardware | 12% | 11.0x | 19.0x | 2.5x |
| Forge Systems | 14% | 12.5x | 22.0x | 3.0x |
| **Median** | | **10.0x** | **17.0x** | **2.2x** |
| 25th to 75th percentile | | 9.0x to 11.0x | 16.0x to 19.0x | 1.9x to 2.5x |
| **Acme** | 15.4% | 9.24x | 16.0x | 2.31x |

The mean EV/EBITDA is 10.2x against a median of 10.0x. If Forge were an outlier at 20x, the mean would jump to 11.7x while the median stays 10.0x, which is why the median is preferred.

Implied Acme value per share:

1. EV/EBITDA, 9.0x to 11.0x: EV 2,250 to 2,750; less net debt 150 gives equity 2,100 to 2,600, or 21.00 to 26.00. At the median 10.0x: EV 2,500, equity 2,350, 23.50.
2. P/E, 16.0x to 19.0x: 1.35 x 16.0 = 21.60 to 1.35 x 19.0 = 25.65. Median 17.0x gives 22.95.
3. EV/Revenue, 1.9x to 2.5x: EV 1,900 to 2,500, equity 1,750 to 2,350, or 17.50 to 23.50. This is the least reliable because it ignores that Acme's 20% EBIT margin may differ from peers'.

Acme trades below the peer median on every multiple, yet it has higher growth (15.4% against a peer median of 10%). Regressing peer EV/EBITDA on growth gives a slope of about 0.5x per growth point, an intercept of 5.2x and R-squared of 0.97, which at 15.4% growth predicts 12.9x and 30.75 per share. That is a warning rather than a target: Acme's growth is outside the peer range of 6% to 14%, five points is a tiny sample, and part of Acme's growth reflects working-capital-driven expansion (see the [cash flow statement](03-cash-flow-statement.md)). Treat it as evidence for a premium, not for 30.75.

Precedent transactions (fictional): three deals at 11.5x, 12.0x and 13.5x EV/EBITDA with premiums of 28%, 32% and 35%. Median multiple 12.0x is 20% above the 10.0x trading median, consistent with the 15 to 40% range. Implied Acme value at 11.5x to 13.5x: EV 2,875 to 3,375, equity 2,725 to 3,225, or 27.25 to 32.25. A 30% premium to the 21.60 price would be 28.08, which implies EV of 2,958, or 11.8x EBITDA.

Football field (value per share):

| Method | Low | High |
|---|---:|---:|
| EV/Revenue trading comps | 17.50 | 23.50 |
| DCF (WACC 8.95% to 9.95%, g 2.5% to 3.5%) | 17.2 | 23.5 |
| P/E trading comps | 21.60 | 25.65 |
| EV/EBITDA trading comps | 21.00 | 26.00 |
| Precedent transactions | 27.25 | 32.25 |

The DCF and the trading comps overlap between about 21.0 and 23.5, bracketing the 21.60 market price from above: the stock is not obviously mispriced. Deal evidence points higher only in a takeover. The disagreement between comps (cheap versus peers) and DCF (slightly rich in the base case) is informative: comps assume Acme keeps a 9 to 11x multiple, while the DCF fades growth until the implied exit multiple is 6.9x.

## 4. Minimal Code / Config / Execution Pattern

```python
import statistics as st

ebitda, eps, revenue = 250.0, 1.35, 1000.0
net_debt, shares, price = 150.0, 100.0, 21.60
peers = {
    "Bolt": (8.5, 14.0, 1.6),
    "Cobalt": (9.0, 16.0, 1.9),
    "Delta": (10.0, 17.0, 2.2),
    "Everest": (11.0, 19.0, 2.5),
    "Forge": (12.5, 22.0, 3.0),
}


def quartiles(values):
    q1, med, q3 = st.quantiles(values, n=4, method="inclusive")
    return q1, med, q3


def per_share_from_ev(multiple, metric):
    return (multiple * metric - net_debt) / shares


ev_ebitda = [v[0] for v in peers.values()]
pe = [v[1] for v in peers.values()]
ev_rev = [v[2] for v in peers.values()]

q1, med, q3 = quartiles(ev_ebitda)
print(f"EV/EBITDA {q1}-{q3}x -> {per_share_from_ev(q1, ebitda):.2f} to {per_share_from_ev(q3, ebitda):.2f}")
p1, pmed, p3 = quartiles(pe)
print(f"P/E {p1}-{p3}x -> {eps * p1:.2f} to {eps * p3:.2f}")
r1, rmed, r3 = quartiles(ev_rev)
print(f"EV/Rev {r1}-{r3}x -> {per_share_from_ev(r1, revenue):.2f} to {per_share_from_ev(r3, revenue):.2f}")

deal_ev = price * 1.30 * shares + net_debt
print(f"30% premium: {price * 1.30:.2f}/share, {deal_ev / ebitda:.1f}x EBITDA")
assert med == 10.0 and round(per_share_from_ev(med, ebitda), 2) == 23.50
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Apples to oranges | Peer multiples wildly dispersed | Different business models grouped by label | Screen on model, margin, growth and end market |
| Circular reasoning | Comps say fair while the whole sector is stretched | Peers priced by the same market | Cross-check with DCF and historical sector multiples |
| Outlier distortion | Mean far above median | One peer on a takeover bid or distressed | Use median and quartiles; drop true outliers with reasons |
| Survivorship in deal comps | Deal multiples look generous | Failed deals are not in the data | Note the bias; use ranges rather than a single deal |
| Stale comparables | Deals from a different rate regime | Multiples from low-rate peaks | Prefer deals within 3 to 5 years; adjust for rates |
| Over-adjustment | Adjusted numbers match a premium peer exactly | Adding back real structural weakness | Adjust only for non-recurring or accounting items |
| Ignoring capital allocation | Same multiple, different value creation | Comps do not see ROIC against WACC | Layer ROIC and reinvestment analysis on top |
| Overfitting growth regression | Precise "justified" multiple from 5 points | Tiny sample, extrapolation beyond range | Use as direction only; show the range |

**What breaks first in practice:** the peer set. A weak definition (labels instead of economics) produces a wide multiple range that can justify any price, and analysts then choose the end of the range that matches their view. Fix the screen criteria before looking at the multiples.

## 6. Interview Angles

### [Easy] Why prefer the median to the mean in a comps table?

A single outlier (a peer on a takeover bid, a distressed name) can drag the mean, while the median is unaffected. With multiples of 8.5, 9, 10, 11 and 12.5 the mean is 10.2 and median 10.0; replace 12.5 with 20 and the mean moves to 11.7 while the median is still 10.0.

**Cross-questions to expect:** How many peers is enough? When would you exclude one?

**Trap:** Using the mean because it uses all the data, and then valuing the target off an outlier.

### [Medium] Acme trades at 9.24x EV/EBITDA against a peer median of 10.0x. Is it cheap?

It is cheaper than peers on multiples, but compare quality too: Acme grows EPS 15.4% against a peer median of 10%, with ROIC well above WACC, so a discount is more surprising than a premium would be. Then ask whether the peers are fairly priced; if the whole group is rich, discount to peers is not the same as cheap in absolute terms. Cross-check with the DCF, which gives 19.87 in the base case against a 21.60 price, a different answer from the 23.50 median-multiple value. The disagreement is about whether Acme's multiple should fade as growth slows.

**Cross-questions to expect:** What would justify a discount? How would you adjust for leverage?

**Trap:** Concluding "cheap" from a discount to a median without checking growth, quality and sector valuation.

### [Hard] A takeover bid is rumored at a 30% premium. What is the implied multiple, and what does it say about the standalone value?

30% above 21.60 is 28.08; equity is 2,808, EV is 2,808 + 150 = 2,958, so EV/EBITDA is 11.8x and EV/Revenue is 2.96x, between precedent multiples of 11.5x and 12.0x and above trading comps at 10.0x median. Compare with value: standalone value from comps of 21.00 to 26.00 and DCF of 17.2 to 23.5. The bid pays above all of that, so it only makes sense if synergies exist. If the acquirer expects 40 of annual pre-tax cost synergies (30 after a 25% tax rate), capitalizing 30 at the 9.45% WACC gives about 317, or roughly 3.17 per share, which caps the premium it can pay above standalone value before the buyer's shareholders lose. A 6.48 premium (28.08 less 21.60) would need about twice those synergies.

**Cross-questions to expect:** Who captures the synergies, buyer or seller? How would you test if the bid is credible?

**Trap:** Treating the premium as the new fair value instead of the share of synergies the target extracted.

## 7. Takeaways & Connections

- Comps value by similarity: build a tight peer set first, then read the distribution of multiples.
- Use medians and quartiles, forward multiples for growth, and EV multiples for capital-structure neutrality.
- Precedent transactions include a control premium (20 to 40%) and run 15 to 40% above trading comps.
- A football field shows where comps, DCF and deal evidence overlap; the overlap is the usable range.
- Relative value is not absolute value: a discount to peers means little if the sector is mispriced.

**Connections:** Multiples are defined in [Valuation Ratios](06-valuation-ratios.md); the absolute anchor is the [DCF Valuation](07-dcf-valuation.md); how to demand a buffer is in [Margin of Safety](09-margin-of-safety.md); quality differences that justify premiums are in [Economic Moat](10-economic-moat.md); and how sector peers re-rate with the cycle is in [Sector Rotation](14-sector-rotation.md).
