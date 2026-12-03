---
module: "Trading / Options"
topic: "Volatility Skew and Surface"
subtopic: "Put skew, smile, 25-delta skew, term structure contango and backwardation, VIX curve, risk reversals, skew effects on spreads"
prerequisites: ["05-implied-vs-historical-volatility.md"]
difficulty: "advanced"
tags: ["options", "volatility-skew", "volatility-surface", "term-structure", "risk-reversal", "vix-futures"]
status: "unread"
---

# Volatility Skew and Surface

```mermaid
flowchart TD
    A["Volatility surface"] --> B["Strike dimension: skew or smile"]
    A --> C["Time dimension: term structure"]
    B --> D["Equities: puts above calls (put skew)"]
    B --> E["Commodities, biotech: calls above puts (call skew)"]
    C --> F["Contango: near IV below far IV"]
    C --> G["Backwardation: near IV above far IV (stress)"]
```

## 1. The Problem & Intuition

Black-Scholes assumes one volatility for every strike and expiry. If that were true, the implied volatility you back out of a 90-strike put, a 100-strike call and a 110-strike call on the same date would be identical. Pull up any equity option chain and you will find they are not: the 90-strike put might imply 31% while the 110-strike call implies 22%. The model is not broken at the quoting level, because IV is just a unit of price. What the pattern shows is that the market does not believe returns are log-normal.

Plot IV against strike and you get a **smile** or **skew**. Add the expiration dimension and you get the **volatility surface**. Reading it matters because it changes what a trade actually costs: the same bull put spread, risk reversal or iron condor is priced differently depending on where on the surface its legs sit, and ignoring that makes a strategy look better or worse than it is.

## 2. First-Principles Mechanics

### Why equity puts trade at higher IV

The skew is not an arbitrage. It reflects four rational forces:

1. **Hedging demand.** Pension funds and mutual funds constantly buy puts to protect long equity portfolios, bidding put premium and IV up.
2. **Supply asymmetry.** Few participants systematically sell puts to absorb that demand, whereas covered-call writers systematically supply calls against long stock.
3. **Crash risk.** The empirical left tail is heavier than a normal distribution implies, and the market charges for it.
4. **Leverage and liquidity.** In a crash, leverage unwinds and liquidity vanishes, so the realised tail is worse than the model suggests.

### Skew shapes

| Shape | Description | Where seen |
|---|---|---|
| Put skew (negative skew) | OTM puts have higher IV than OTM calls | Equity indices and large-cap stocks, nearly always |
| Call skew (positive skew) | OTM calls have higher IV than OTM puts | Commodities (supply shocks), biotech binary events, crypto |
| Smile | Both wings above ATM | FX; individual stocks with binary events |

### Measuring skew

The standard measure is the 25-delta skew:

25Δ skew = IV(25Δ put) − IV(25Δ call)

A positive value is normal equity skew, a larger value means more crash fear or more hedging demand, and a negative value means call skew. The **risk reversal** (a short 25Δ put and long 25Δ call, or the reverse) trades this spread directly, and its premium reflects it.

### The surface and term structure

The surface has two axes. The strike axis gives the smile. The time axis gives the **term structure**: IV across expiries at a fixed strike, usually ATM.

| Term structure | Shape | Meaning | Strategy implication |
|---|---|---|---|
| Contango (normal) | Near IV below far IV | Calm now, uncertainty expected to persist | Calendar spreads attractive; selling front month is favoured |
| Flat | Roughly equal | Mild uncertainty | No structural edge |
| Backwardation | Near IV above far IV | Acute stress or an imminent event | Avoid selling near-term naked premium; wait for stabilisation |

A near-dated event (earnings in three weeks) can create a local bump in the surface at that expiry, so term structure also tells you where the market has placed event risk. The March 2020 sell-off is the textbook backwardation: near-term IV spiked far above longer-dated IV.

### VIX futures

VIX futures have their own term structure. In contango with an elevated spot VIX, futures roll down toward spot; products such as UVXY and SVXY are built around this roll. They rebalance daily and decay in both directions, so they are trading tools, not long-term holds.

| VIX futures curve | Signal |
|---|---|
| Contango | Calm; short-VIX positions earn a positive roll |
| Flat | Mild uncertainty |
| Backwardation | Stress; spot VIX elevated, near-term fear high |

### Trading skew with risk reversals

A risk reversal combines two sides of the skew. Selling a put and buying a call (same DTE) is synthetic long stock that sells the expensive put volatility and buys the cheaper call volatility. Buying a put and selling a call is synthetic short stock, often used as a collar to fund a hedge. The risk is that skew can stay rich for long periods, especially in bear markets when institutional put demand is relentless.

### Skew and spread pricing

Skew creates systematic asymmetries.

| Structure | Effect of normal put skew |
|---|---|
| Bull put spread (sell higher put, buy lower put) | The put sold at a higher strike carries lower IV than the put bought at the lower strike, but the credit is still richer than flat-vol pricing; skew helps credit collection |
| Bear put spread (buy higher put, sell lower put) | You pay up for the put you buy relative to the one you sell; skew works against you |
| Iron condor | Put side collects more than call side at equal distance from ATM; place the put spread further OTM to balance |

| Skew condition | Strategy impact |
|---|---|
| High put skew | Credit put spreads pay more; bear call spreads cheaper to enter |
| Call skew | Unusual; speculative demand for upside makes calls rich |
| Steep contango | Calendar spreads work: sell front, own back |
| Backwardation | Avoid short near-term strangles; IV reflects fear, not edge |

## 3. Worked Numerical / Trace Example

Base inputs: S = 100, T = 30/365, r = 5%. Assume an illustrative skew: ATM (100) IV 25%, 95-strike put 29%, 90-strike put 31%, 105-strike call 23%.

**Skew premium on single options (Black-Scholes at each strike's own IV):**

| Option | Flat 25% IV | Skewed IV | Price at skewed IV |
|---|---|---|---|
| 95 put | \$0.878 | 29% | \$1.222 |
| 105 call | \$1.189 | 23% | \$1.000 |

The put is 39% dearer than the flat-vol price and the call 16% cheaper. A 25-delta-style skew reading: IV(put) − IV(call) = 29% − 23% = 6 vol points.

**Risk reversal.** Sell the 95 put at \$1.222 and buy the 105 call at \$1.000: net credit \$0.222 (\$22 per pair). At flat 25% vol the same trade costs 1.189 − 0.878 = a \$0.311 debit. Skew turned a debit into a credit; you are being paid to take the downside tail.

**Bull put spread, 95/90.** Sell the 95 put at 29% (\$1.222) and buy the 90 put at 31% (\$0.442): credit \$0.780. At flat 25% the credit would be 0.878 − 0.187 = \$0.692. Skew added \$0.09 (13%) of credit. Max loss = 5.00 − 0.78 = \$4.22 per share, so max loss is \$422 per spread against \$78 of credit, and the breakeven is 95 − 0.78 = \$94.22.

**Term structure.** Suppose ATM IVs of 22% (1 week), 25% (1 month), 27% (3 months). That is contango; a calendar spread (sell front, buy back) is long vega on the cheaper-per-day back month. Now suppose 45% (1 week), 38% (1 month), 30% (3 months). That is backwardation, a stressed market where selling a front-month strangle is collecting fear premium that can still grow.

## 4. Minimal Code / Config / Execution Pattern

```python
import math


def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs(S, K, T, r, sigma, kind):
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    disc = K * math.exp(-r * T)
    if kind == "call":
        return S * norm_cdf(d1) - disc * norm_cdf(d2)
    return disc * norm_cdf(-d2) - S * norm_cdf(-d1)


SKEW = {90: 0.31, 95: 0.29, 100: 0.25, 105: 0.23}  # strike -> IV (illustrative)


def priced(S, K, T, r, kind, skew=SKEW, flat=0.25):
    return bs(S, K, T, r, skew.get(K, flat), kind), bs(S, K, T, r, flat, kind)


if __name__ == "__main__":
    S, T, r = 100.0, 30 / 365, 0.05
    put95, put95_flat = priced(S, 95, T, r, "put")
    call105, call105_flat = priced(S, 105, T, r, "call")
    print("risk reversal credit", round(put95 - call105, 3), "flat", round(put95_flat - call105_flat, 3))
    p90, p90_flat = priced(S, 90, T, r, "put")
    print("bull put spread credit", round(put95 - p90, 3), "flat", round(put95_flat - p90_flat, 3))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Pricing OTM puts with ATM IV | Put hedges seem cheap in a model but cost more live | Ignoring skew | Use each strike's own IV |
| Selling skew that keeps steepening | Short risk-reversal puts lose in a selloff | Skew can stay rich or widen in bear markets | Define risk; cap size; avoid naked put legs |
| Calendar spread in backwardation | Front leg gains little while the back leg loses | Term structure inverted by stress | Trade calendars in contango; check event bumps |
| Reading a smile as an edge | Expecting mean reversion that never comes | Skew has structural demand behind it | Treat skew as a price, not an anomaly |
| Holding VIX products long term | Steady erosion despite a correct view | Daily rebalance and roll cost | Use as short-horizon tools |

**What breaks first in practice:** the assumption that skew will normalise. Skew is a persistent price of hedging demand, and it widens exactly when you most want protection or least want to be short puts. Sellers of the "expensive" put wing discover this in the first real drawdown.

## 6. Interview Angles

### [Easy] Why do equity index puts trade at higher IV than equidistant calls?

Structural hedging demand for downside protection, limited supply of put sellers, and fat left-tail crash risk. It is not an arbitrage; the pattern persists because the demand does.

**Cross-questions to expect:** When do you see call skew? (Commodities with supply shocks, biotech, crypto.) What does a smile imply? (Both wings are bid, typical of FX or binary events.)

**Trap:** Calling skew a mispricing.

### [Medium] Skew makes the 95/90 bull put spread pay \$0.78 rather than \$0.69 at flat vol. Is that free money?

No. The extra \$0.09 is compensation for tail risk in the lower strike you must also buy at a higher IV. It improves credit slightly, but max loss is still \$4.22 per share against \$0.78 of credit. Breakeven is 94.22, so the stock needs only to stay above that. The edge depends on whether skew is richer than realised downside, not on the arithmetic of the credit.

**Cross-questions to expect:** How would you measure whether skew is rich? (Compare 25Δ skew with its history and with realised downside moves.) How does it affect iron condors? (Put side pays more.)

**Trap:** Mistaking higher credit for higher edge.

### [Hard] Near-term IV is 45%, one-month 38%, three-month 30%. A colleague proposes selling the front-week strangle for the high premium. Comment.

That is backwardation, a stress signal. Near-term IV is high because of realised fear or an imminent event, and gamma is highest in the front week, so adverse moves grow fastest. Selling naked there collects premium that may be earned legitimately because realised volatility is also high. A defined-risk structure, or waiting for the curve to normalise and then selling, is more defensible. Alternatively, a calendar that is long the back month and short the front month can express the view that the spike will fade, but it loses if stress persists.

**Cross-questions to expect:** What would flip your view? (Curve returning to contango, falling realised vol.) What is the roll behaviour of VIX futures here? (Roll down toward spot.)

**Trap:** Equating high IV with positive expectancy.

## 7. Takeaways & Connections

- IV varies by strike (skew or smile) and expiry (term structure); together they form the surface.
- Equity put skew reflects hedging demand and crash risk; it is a price, not a mistake.
- 25Δ skew = IV(25Δ put) − IV(25Δ call); a risk reversal trades it directly.
- Contango favours calendars and front-month selling; backwardation signals stress and warns against naked short premium.
- Skew changes the real credit and cost of spreads and condors, so price each leg at its own IV.

**Connections:** [Option Pricing](02-option-pricing.md); [Implied vs Historical Volatility](05-implied-vs-historical-volatility.md); [Income and Neutral Strategies](08-income-and-neutral-strategies.md); [Volatility Strategies](09-volatility-strategies.md); [Hedging Strategies](10-hedging-strategies.md); [Module README](README.md).
