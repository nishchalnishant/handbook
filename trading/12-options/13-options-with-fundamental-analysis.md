---
module: "Trading / Options"
topic: "Options with Fundamental Analysis"
subtopic: "Choosing underlyings, cash-secured puts at a margin of safety, LEAPS, covered-call yield, earnings positioning, fundamental hedges"
prerequisites: ["12-options-with-technical-analysis.md"]
difficulty: "intermediate"
tags: ["options", "fundamental-analysis", "leaps", "covered-call", "cash-secured-put", "earnings", "hedging"]
status: "unread"
---

# Options with Fundamental Analysis

```mermaid
flowchart TD
    A["Quality screen: balance sheet, FCF, moat"] --> B["Estimate fair value"]
    B --> C{"Own it or want it?"}
    C -->|"Want it"| D["Cash-secured put at margin-of-safety price"]
    C -->|"Own it"| E["Covered call 20 to 30 delta"]
    C -->|"High conviction, slow thesis"| F["LEAPS 12 to 24 months"]
    B --> G{"Earnings ahead?"}
    G -->|"Edge on size or direction"| H["Debit spread or straddle"]
    G -->|"No edge"| I["Flat, or defined-risk condor at half size"]
```

## 1. The Problem & Intuition

Options amplify whatever you apply them to. A leveraged long call on a business with weak cash flow, a short put on a company with a hidden balance-sheet problem, a covered call on a stock you secretly want to sell: each combines a leveraged instrument with an unexamined underlying, and the instrument gets blamed when the real failure was in choosing the stock.

Fundamental analysis answers the first question of any options trade: would I be happy to own this stock at the strike? That question settles which stocks may carry short puts or covered calls, which strike a cash-secured put should use (a price at a margin of safety to fair value, not a delta picked off a screen), when a long-dated call is a legitimate substitute for the shares, and which events (earnings) should be traded only with a stated edge. It also protects against the option seller's real nightmare, which is not a slow decline but a business that falls 60 percent overnight.

## 2. First-Principles Mechanics

**Quality screen for short premium and long-dated calls.** An option seller is paid for taking small, frequent losses and rare, large ones, so the underlying must make the rare large loss as improbable as possible.

| Criterion | Why it matters for options |
|---|---|
| Strong balance sheet (low debt/equity, positive free cash flow) | Reduces the chance of a collapse far below the short put strike |
| Consistent earnings growth | Fewer large negative surprises |
| Wide economic moat | Limits downside in prolonged downturns |
| Reasonable valuation | Frothy names suffer multiple compression; avoid selling puts on them |
| Liquid options (tight bid-ask, high open interest) | Lower execution cost on entry, roll and exit |
| Predictable business | Fewer binary events, which short-premium strategies handle badly |

Avoid short premium on companies with debt/equity above 3 (a recession or rate shock creates outsized equity moves), clinical-stage biotech (an FDA decision can gap the stock 50 to 80 percent), commodity-driven single names (volatility driven by unmodelable external factors), and stocks above 50 times earnings with no margin of safety. See [Margin of Safety](../11-fundamental-analysis/09-margin-of-safety.md), [Economic Moat](../11-fundamental-analysis/10-economic-moat.md) and [Liquidity and Leverage Ratios](../11-fundamental-analysis/05-liquidity-and-leverage-ratios.md).

**Cash-secured put as a limit order that pays you.** If your valuation says fair value is \$120 and you want a 20 percent margin of safety, you are a buyer at \$96. Selling the 95 put and collecting premium turns that limit order into income: if the stock stays above 95, you keep the premium; if assigned, your cost basis is the strike minus the premium.

**LEAPS.** Options with 1 to 3 years to expiry. A deep or at-the-money LEAPS call gives long exposure with defined risk (the premium) while a fundamental thesis plays out. Costs: no dividends, the premium's interest component, and a breakeven above the stock price. Because theta per day scales with `1 / sqrt(T)`, a LEAPS decays slowly early and faster in its last 6 to 9 months, so roll before then.

**Covered calls.** Selling a 20 to 30 delta call against shares monetizes the part of the return distribution you are least likely to receive. The income is higher when IV is higher, but so is the chance the stock moves toward your strike.

**Earnings.** Earnings are a known date with an unknown size. The ATM straddle expiring just after the report approximates the expected absolute move; pre-earnings IV is elevated and collapses afterward (IV crush; see [Volatility Strategies](09-volatility-strategies.md)). A buyer needs the move to exceed the straddle price; a seller needs it to be less.

**Fundamental hedges.** Puts struck where the market would be wrongly pricing a good business (below fair value, not at it), and long-dated index puts when market valuation is stretched, express a fundamental view on mispricing rather than on short-term direction.

| Tool | Fundamental use | Capital | Main risk |
|---|---|---|---|
| Cash-secured put | Buy at margin of safety, get paid to wait | Strike x 100 | Assigned on a falling stock; thesis wrong |
| Covered call (20 to 30 delta) | Yield on a long-term holding | Own shares | Capped upside, called away |
| LEAPS call (0.60 to 0.70 delta) | Leveraged, defined-risk thesis exposure | Premium | Time decay; stock stays flat |
| Earnings straddle/spread | Trade surprise magnitude or direction | Premium | IV crush |
| Collar / protective put | Protect an unrealized gain | Net premium | Capped upside; premium drag |

## 3. Worked Numerical / Trace Example

**Cash-secured put at a margin of safety.** Stock \$100, DCF fair value \$120, required 20 percent margin of safety gives a buy price of \$96. Sell the 45-day 95 put for \$1.80 (\$180). Secured cash is \$9,500. Effective cost basis if assigned: 95 - 1.80 = \$93.20, which is 22.3 percent below fair value. If unassigned, the return is 1.80 / 95 = 1.89 percent in 45 days, 15.4 percent annualized (simple). Breakeven \$93.20, max gain \$180, max loss \$9,320 (stock to zero). If the stock falls to \$85, you own shares at \$93.20 with an unrealized loss of \$8.20 per share (\$820), which is when the quality screen matters more than the option.

**LEAPS versus stock.** Stock \$100, 18 months. At 25 percent IV and 4 percent rates the 100-strike call costs about \$14.95 with delta 0.64 and daily theta about \$0.016, not the \$0.03 quoted in the source.

| Feature | 100 shares | One 100-strike LEAPS call |
|---|---|---|
| Capital | \$10,000 | \$1,495 |
| Max loss | \$10,000 | \$1,495 |
| Breakeven | \$100 | \$114.95 (+15 percent) |
| Stock at 130 at expiry | +\$3,000 (+30 percent) | +\$1,505 (+101 percent on premium) |
| Stock at 70 at expiry | -\$3,000 (-30 percent) | -\$1,495 (-100 percent of premium) |
| Dividends | Yes | No |
| Leverage on capital | 1x | 6.7x |

The remaining \$8,505 earns about \$510 in T-bills over 18 months at 4 percent, which is \$5.10 per share and lowers the LEAPS' effective breakeven to about \$109.85. The LEAPS wins only if the stock moves above about \$115 in time; in a flat market the stock holder earns the dividend and the LEAPS holder loses everything.

**Rolling the LEAPS.** At 9 months left the same call is worth about \$10.05 with theta \$0.021 per day; at 6 months theta is \$0.024 per day. Roll when 6 to 9 months remain by selling the old call and buying one with 12 to 18 months.

**Covered-call yield.** For a 20-delta, 30-day call on a \$100 stock (flat vol, r = 4 percent):

| IV | Strike | Premium | Monthly | Annualized (x12) |
|---|---|---|---|---|
| 20 percent | \$105.46 | \$0.62 | 0.62 percent | 7.5 percent |
| 30 percent | \$108.26 | \$0.92 | 0.92 percent | 11.1 percent |
| 40 percent | \$111.22 | \$1.21 | 1.21 percent | 14.6 percent |

These are slightly above the source's annualized ranges of 5 to 7, 8 to 12 and 12 to 18 percent; real call prices are a little lower because call-side IV is below ATM in equity skew. The yield is paid in addition to appreciation up to the strike: at IV 20 the strike is 5.46 percent above spot, so a full month's return up to 6.1 percent (5.46 plus 0.62) is kept before the cap binds.

**Earnings structure.** Stock \$100, ATM call \$4.50 and put \$4.20: expected move \$8.70 (8.7 percent), one sigma about 10.9 percent. Directional-edge case: buy a bull call spread. No-edge, rich-IV case: sell a defined-risk condor beyond the move. Sell the 110/115 call spread and 90/85 put spread for \$1.60: max gain \$1.60 (\$160), max loss 5 - 1.60 = \$3.40 (\$340), breakevens \$88.40 and \$111.60. A gap to \$120 costs the full \$340. Sized at 50 percent of normal because defined risk still loses its maximum on a big gap.

**Collar on a fundamental winner.** Bought at \$60, now \$100, fair value estimate \$95 (slightly rich). Sell the 110 call and buy the 90 put for zero net cost: gain locked between \$30 (to 90) and \$50 (to 110) per share. It defers the sale and its tax; consult constructive-sale rules before using deep or tightly spaced collars.

**Index hedge cost.** With flat 20 percent IV and a 1.3 percent dividend yield, a 1-year put 12 percent OTM costs about 2.3 percent of notional, 15 percent OTM about 1.6 percent, and a 6-month 12 percent OTM put rolled twice about 2.2 percent per year. The source's 1 to 1.5 percent per year is therefore reachable only at 15 to 20 percent OTM or in low-vol regimes.

## 4. Minimal Code / Config / Execution Pattern

```python
import math
import numpy as np

def csp_basis(strike, premium):
    return strike - premium

def csp_annualized(strike, premium, days):
    return premium / strike * 365 / days

def leaps_vs_stock(S0, leaps_cost, strike, S_end):
    stock_pl = (S_end - S0) * 100
    leaps_pl = (max(S_end - strike, 0.0) - leaps_cost) * 100
    return stock_pl, leaps_pl

def iron_condor_pl(S, put_long, put_short, call_short, call_long, credit):
    S = np.asarray(S, dtype=float)
    put_leg = np.maximum(put_short - S, 0) - np.maximum(put_long - S, 0)
    call_leg = np.maximum(S - call_short, 0) - np.maximum(S - call_long, 0)
    return credit - put_leg - call_leg

print(csp_basis(95, 1.80))                                  # 93.2
print(round(csp_annualized(95, 1.80, 45) * 100, 1))         # 15.4
print(leaps_vs_stock(100, 14.95, 100, 130))                 # (3000, 1505.0)
print(leaps_vs_stock(100, 14.95, 100, 70))                  # (-3000, -1495.0)

S = np.array([85.0, 88.4, 95.0, 111.6, 120.0])
print(np.round(iron_condor_pl(S, 85, 90, 110, 115, 1.60) * 100, 0))
# [-340.    0.  160.    0. -340.]

def covered_call_cap(spot, strike, premium):
    return (strike - spot + premium) / spot

print(round(covered_call_cap(100, 105.46, 0.62), 4))         # 0.0608
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Short put on a weak balance sheet | Assigned on a stock that keeps falling | Premium chosen over quality | Apply the screen first; strike at margin of safety |
| LEAPS bought in high IV | Right on direction, still loses | Overpaid vol that mean-reverted | Buy when IV rank < 30 percent; consider spreads |
| Covered call on a stock you want to keep | Shares called away on a rally | Strike too near the money | Use 20 to 30 delta strikes you would happily sell at |
| Earnings straddle held after the report | Gains erased | IV crush plus theta | Exit the day after; compare move to straddle price |
| Naked short over earnings | One gap erases months of premium | Gap risk in single names | Use defined risk, half size, or stay flat |
| Hedge in the wrong regime | Constant premium drag | Buying protection when IV is high | Hedge at low IV or stretched valuations; use collars |

**What breaks first in practice:** the quality screen is skipped when premium looks attractive. High IV is the market telling you something is wrong with the stock, and high premium on a short put usually reflects exactly the risk the screen is supposed to exclude.

## 6. Interview Angles

### [Easy] Why should you only sell cash-secured puts on stocks you would own?
Because assignment is a possible outcome, not an accident. If assigned at the strike, you own the stock at an effective basis of strike minus premium. If the business is weak, a low basis is not a margin of safety, and the loss on a falling stock far exceeds the premium collected.

**Cross-questions to expect:** How do you pick the strike? What is max loss? What if IV is very high on a good name?

**Trap:** Choosing the strike by delta or yield without reference to value.

### [Medium] A fund wants to replace 100 shares at \$100 with an 18-month 100-strike LEAPS at \$14.95. Describe the tradeoffs.
It cuts capital at risk from \$10,000 to \$1,495 and puts the remaining \$8,505 in T-bills, but raises breakeven to \$114.95, forgoes dividends, and loses everything if the stock sits at or below 100 at expiry. At 130 it earns +\$1,505 vs +\$3,000 for the stock but on one-seventh of the capital. It should be used when IV is low and the thesis has a catalyst before the LEAPS enters its fast-decay phase.

**Cross-questions to expect:** When do you roll? Why 0.60 to 0.70 delta? What if IV rises?

**Trap:** Quoting 100 percent return and ignoring the breakeven.

### [Hard] Quantitative: stock \$100, ATM straddle \$8.70 before earnings, you sell the 110/115 call and 90/85 put spreads for \$1.60. Give max gain, max loss and breakevens, and say whether you would hold it through earnings.
Max gain \$1.60 (\$160), max loss 5 - 1.60 = \$3.40 (\$340), breakevens \$88.40 and \$111.60. The short strikes sit 10 points out, 1.15 times the expected move 8.7, so the structure profits unless the realized move is larger than the market priced. Hold it only at reduced size (about half), because the maximum loss occurs on any gap past 115 or below 85, and earnings gaps of 15 to 20 percent happen regularly in single names.

**Cross-questions to expect:** What is the probability of max loss? What if IV is not elevated? How does skew change the put side?

**Trap:** Treating the expected move as a bound instead of an average.

## 7. Takeaways & Connections

- Pick the stock first (quality, valuation, liquidity), then the structure.
- Strike a cash-secured put at your margin-of-safety price; effective basis is strike minus premium.
- LEAPS trade capital efficiency for a higher breakeven, no dividends, and total loss in a flat market; buy at low IV and roll at 6 to 9 months.
- Covered calls at 20 to 30 delta yield roughly 7 to 15 percent annualized at 20 to 40 percent IV, but cap upside.
- Trade earnings only with a view on size or direction; use defined risk at half size, and exit long vol right after the report.

**Connections:** [Income and Neutral Strategies](08-income-and-neutral-strategies.md), [Volatility Strategies](09-volatility-strategies.md), [Hedging Strategies](10-hedging-strategies.md), [Options with Technical Analysis](12-options-with-technical-analysis.md), [Margin of Safety](../11-fundamental-analysis/09-margin-of-safety.md), [Earnings Season Playbook](../11-fundamental-analysis/16-earnings-season-playbook.md), [Module README](README.md).
