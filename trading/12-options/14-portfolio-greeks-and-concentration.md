---
module: "Trading / Options"
topic: "Portfolio Greeks and Concentration"
subtopic: "Aggregate delta, theta and vega limits, vega-to-theta ratio, sector/expiry/single-name concentration, book-level rule table"
prerequisites: ["11-assignment-and-expiration.md", "../08-risk-management/01-position-sizing-and-risk-per-trade.md"]
difficulty: "intermediate"
tags: ["options", "greeks", "portfolio-risk", "concentration", "vega", "theta", "delta", "risk-management"]
status: "unread"
---

# Portfolio Greeks and Concentration

```mermaid
flowchart LR
    A["Positions (each sized by max loss)"] --> B["Sum Greeks (delta, theta, vega)"]
    B --> C{"Within book limits?"}
    C -->|"Yes"| D["Check concentration (sector, expiry, name)"]
    C -->|"No"| E["Hedge or trim (spreads, puts, partial close)"]
    E --> B
    D -->|"Clustered"| E
    D -->|"Spread out"| F["Hold and re-check daily"]
```

## 1. The Problem & Intuition

Every trade on your sheet passes the single-trade test: each one risks at most 1 percent of the account, as [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md) teaches. Then a single 3 percent index drop costs you 6 percent in one afternoon. Nothing broke at the trade level. The trades were all the same trade. Five short puts on five tech names are one bet on tech not falling, written five times.

Options make this worse than stock because the risk you hold is not just direction. A short-premium book can be flat on delta and still lose badly when implied volatility jumps, because every position shares the same negative vega. The fix is to treat the whole book as one position: add up its Greeks, put limits on the totals, and check that the positions do not all fail on the same day, in the same sector or for the same news.

## 2. First-Principles Mechanics

**Greeks add.** Position Greek = per-contract Greek x contracts x multiplier, with a sign flip for short positions. Portfolio Greek = sum of position Greeks. That linearity is what makes a book-level view cheap: one number per risk factor.

| Aggregate | What it measures | Typical limit (retail book) | Why that limit |
|---|---|---|---|
| Net delta | Share-equivalent directional exposure | +/-100 to 200 deltas, scaled to account size | A 1-point move in the underlying should cost no more than a small slice of daily theta |
| Net theta | Dollars earned (or paid) per day from decay | +0.1 to 0.2 percent of account per day for income books | Higher theta means more short gamma and vega hiding behind it |
| Net vega | Dollars gained or lost per 1 vol-point move in IV | Absolute negative vega no more than 2 to 3 x daily theta | One vol point of IV spike should cost at most 2 to 3 days of decay, recoverable within a week |
| Concentration | How many positions fail together | Sector no more than 25 percent of positions; one name no more than 10 to 15 percent of risk capital; 3 to 4 staggered expiries | Correlation turns many small risks into one large one |

**Why vega against theta.** A short-premium book is paid theta for carrying short vega and short gamma. Comparing the two tells you how many days of income one bad volatility day erases. Delta limits do not catch this, because an iron condor can sit at zero delta and still carry heavy negative vega.

**Concentration is correlation.** Diversification only helps if the positions do not move together. Same sector, same expiry date and same single name are three ways that positions which look independent move as one.

## 3. Worked Numerical / Trace Example

Account: \$50,000. Book:

| Position | Detail | Delta | Theta/day | Vega |
|---|---|---|---|---|
| A | Long 2 calls, delta 0.50 | 2 x 0.50 x 100 = +100 | -\$15 | +\$60 |
| B | Short 1 iron condor (10/25-delta wings) | about 0 | +\$40 | -\$180 |
| C | Short 1 put, delta 0.30 | -(-0.30) x 100 = +30 | +\$12 | -\$80 |
| **Book** | | **+130** | **+\$37** | **-\$200** |

**Delta check.** The limit is +/-100. The book is +130, the same as being long 130 shares. Trim it by closing one of the two long calls (-50 deltas, to +80), or by selling a call spread with about -40 deltas.

**Theta check.** +\$37/day is 0.074 percent of \$50,000, below the 0.1 to 0.2 percent income target. That is fine. It just means the book is not yet earning its target.

**Vega check.** Absolute vega 200 / theta 37 = 5.4x, well above the 3x ceiling. A 5-point IV spike costs 5 x \$200 = \$1,000, which is 27 days of theta. To get to 3x, absolute vega must be at most 3 x 37 = \$111. Close the short put (C) and the book's vega goes to -\$120 and theta to +\$25, a ratio of 4.8x, still too high. Buying a cheap long-dated put that adds +\$90 vega for -\$5 theta gives -\$110 / \$32 = 3.4x. Adding a little more long vega gets it under 3x.

**Concentration check.** If A, B and C are all on tech names expiring the same Friday, then one Nasdaq gap and one expiry day decide the whole book. Moving C to a staples name and B to the next monthly expiry removes both clusters without changing the Greeks much.

## 4. Minimal Code / Config / Execution Pattern

```python
from dataclasses import dataclass

MULT = 100

@dataclass
class Leg:
    name: str
    qty: int          # +long, -short contracts
    delta: float      # per share, from the model
    theta: float      # $ per share per day
    vega: float       # $ per share per 1 vol point
    sector: str
    expiry: str

def book_greeks(legs):
    agg = {"delta": 0.0, "theta": 0.0, "vega": 0.0}
    for leg in legs:
        for g in agg:
            agg[g] += getattr(leg, g) * leg.qty * MULT
    return agg

def check_limits(legs, account, max_delta=100, theta_band=(0.001, 0.002),
                 max_vega_theta=3.0, max_sector_share=0.25):
    g = book_greeks(legs)
    alerts = []
    if abs(g["delta"]) > max_delta:
        alerts.append(f"delta {g['delta']:+.0f} exceeds +/-{max_delta}")
    if g["theta"] > 0 and g["vega"] < 0 and abs(g["vega"]) > max_vega_theta * g["theta"]:
        alerts.append(f"|vega|/theta = {abs(g['vega']) / g['theta']:.1f}x > {max_vega_theta}x")
    if g["theta"] > theta_band[1] * account:
        alerts.append("theta above income band: check hidden short gamma")
    sectors = {}
    for leg in legs:
        sectors[leg.sector] = sectors.get(leg.sector, 0) + 1
    for s, n in sectors.items():
        if n / len(legs) > max_sector_share and len(legs) >= 4:
            alerts.append(f"sector {s} holds {n}/{len(legs)} legs")
    return g, alerts

if __name__ == "__main__":
    book = [
        Leg("A long call", 2, 0.50, -0.075, 0.30, "tech", "2026-01-16"),
        Leg("B condor (net)", 1, 0.00, 0.40, -1.80, "tech", "2026-01-16"),
        Leg("C short put", -1, -0.30, -0.12, 0.80, "tech", "2026-01-16"),
    ]
    greeks, alerts = check_limits(book, account=50_000)
    print(greeks)
    print(alerts)
```

The short put is entered as qty -1 with its per-share long-option Greeks (delta -0.30, theta -0.12, vega 0.80), so the sign flip happens in one place. The output reproduces the worked example: delta +130, theta +\$37, vega -\$200, with delta and vega/theta alerts.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Delta-neutral, vega-heavy book | Flat market, IV spikes, book down 4 percent | Delta limits checked, vega not | Cap absolute vega at 2 to 3 x daily theta |
| Illusory diversification | Five "independent" short puts all lose in one sector selloff | Same sector, high correlation | Sector cap of 25 percent of positions; spread across 3 to 4 low-correlation sectors |
| Expiry cluster | One Friday decides the month; pin and gamma risk all at once | All positions opened in the same monthly cycle | Stagger 3 to 4 expiries; roll the expiring slot into the next one |
| Single-name gap | Earnings or news gap of 20 to 50 percent hits max loss | Too much risk capital on one stock | No more than 10 to 15 percent of risk capital per name; defined risk on single stocks |
| Greeks drift | Book was inside limits at entry, outside after a 3 percent move | Gamma changes delta; Greeks are snapshots | Recompute daily and after any move bigger than 1 standard deviation |
| Theta chasing | Theta looks great, a small move wipes the month | High theta comes with high short gamma | Treat theta above the income band as a warning, not a win |

**What breaks first in practice:** vega. Retail books tend to watch delta because it moves with price, which they can see on the chart. The losses that end accounts come from correlated IV spikes, as in 2018, March 2020 and August 2024, when every short-premium position loses together and the delta hedges do nothing.

**Rules at a glance (book level):**

| Rule | Threshold |
|---|---|
| Max loss per trade | 1 to 2 percent of account |
| Defined risk | Always on single stocks; strongly preferred on indices |
| Minimum credit on a spread | 30 percent of spread width |
| Profit target (short premium) | 50 percent of max credit |
| Loss limit (short premium) | 2 x credit received |
| Manage at | 21 DTE: close or roll |
| Portfolio delta | +/-100 to 200 deltas, scaled to account |
| Absolute negative vega | No more than 2 to 3 x daily theta |
| Sector concentration | No more than 25 percent of positions |
| Single-name concentration | No more than 10 to 15 percent of risk capital |

## 6. Interview Angles

### [Easy] How do you compute the net delta of a book with long calls and short puts?

**Model answer:** Multiply each option's delta by contracts and the 100 multiplier, flip the sign for short positions, and add. Two long 0.50-delta calls are +100. One short put with delta -0.30 is +30, because shorting a negative-delta position gives positive delta. Total +130 means the book behaves like 130 long shares.

**Cross-questions to expect:**
- Why does a short put have positive delta?
- How does net delta change after a 2 percent rally? (Through gamma: the long calls gain delta, the short put loses some.)

**Trap:** forgetting the sign flip on short positions and reporting +70.

### [Medium] Your iron condor book is delta-neutral. Why can it still lose 5 percent in a week?

**Model answer:** Delta-neutral only removes first-order price risk. The book is short gamma, so a fast move in either direction loses, and short vega, so an IV spike reprices every short option higher at once, even if the index barely moves. A volatility shock hits all the condors together because IV across names is highly correlated in a selloff.

**Cross-questions to expect:**
- Which Greek do you limit to catch this, and against what? (Vega against theta.)
- What hedge adds long vega cheaply? (Long-dated OTM puts or a small VIX call position.)

**Trap:** saying "it is hedged" because delta is zero.

### [Hard] A \$50,000 book has +\$37/day theta and -\$200 vega. Is that acceptable, and how would you fix it with minimal theta loss?

**Model answer:** The ratio is 200 / 37 = 5.4x, above the 3x ceiling, so a 5-point IV spike costs \$1,000, or 27 days of income. Target absolute vega is 3 x 37 = \$111. Options: close the most vega-heavy short (often the furthest-dated condor, since vega grows with time to expiry), or buy long vega in back-month options, where vega is high and theta is low per dollar. A back-month put adding +\$90 vega for -\$5 theta brings the ratio to 110 / 32 = 3.4x in one trade. Then re-check delta, because the put also adds negative delta.

**Cross-questions to expect:**
- Why buy vega in the back month rather than the front? (More vega per unit of theta paid.)
- How does the ratio behave as expiry approaches? (Theta rises and vega falls, so the ratio improves on its own. That is why rolling out resets the problem.)

**Trap:** fixing vega with a front-month long straddle, which buys gamma and theta bleed instead of cheap vega.

## 7. Takeaways & Connections

- Greeks add. Manage the book as one position with limits on net delta, theta and vega, not only on per-trade max loss.
- The vega-to-theta ratio tells a short-premium book how many days of income one IV spike erases. Keep it at 3x or below.
- Concentration in sector, expiry or single name is hidden correlation. Stagger expiries and cap sector and name exposure.
- Recompute daily: gamma moves delta, and time moves theta and vega.

**Related lessons:**
- [Delta and Gamma](03-delta-and-gamma.md) and [Theta and Vega](04-theta-and-vega.md): the per-position Greeks being summed here.
- [Income and Neutral Strategies](08-income-and-neutral-strategies.md): the condors and short puts whose book-level risk this lesson controls.
- [Hedging Strategies](10-hedging-strategies.md): beta-adjusted index hedges for the delta side.
- [Assignment and Expiration](11-assignment-and-expiration.md): the 21-DTE management rule and pin risk behind staggered expiries.
- [Drawdown and Portfolio Risk](../08-risk-management/03-drawdown-and-portfolio-risk.md): the same correlation logic for non-option books.
- Book notes: [Trading Options Greeks](../14-book-notes/options/trading-options-greeks.md) and [Option Volatility and Pricing](../14-book-notes/options/option-volatility-and-pricing.md).
