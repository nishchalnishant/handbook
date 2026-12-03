---
module: "Trading / Options"
topic: "Theta and Vega"
subtopic: "Time decay, non-linear theta, vega, IV Rank, IV crush around events, theta-vega tradeoff"
prerequisites: ["03-delta-and-gamma.md"]
difficulty: "intermediate"
tags: ["options", "greeks", "theta", "vega", "iv-rank", "iv-crush", "time-decay"]
status: "unread"
---

# Theta and Vega

```mermaid
flowchart TD
    A["Long option"] --> B["Theta negative: loses value daily"]
    A --> C["Vega positive: gains when IV rises"]
    D["Short option"] --> E["Theta positive: earns decay"]
    D --> F["Vega negative: loses when IV rises"]
    C --> G["Event resolves: IV crush"]
    F --> H["Spike risk can erase many days of theta"]
```

## 1. The Problem & Intuition

You buy a call, the stock drifts sideways, and a week later the option is worth less even though nothing bad happened. Or you buy a call before earnings, the stock jumps 3% in your favour, and you still lose money. Both outcomes surprise beginners who think of options as leveraged stock. They are not: an option's price contains a perishable ingredient (time) and a sentiment ingredient (expected volatility). Theta measures the first; vega measures the second.

Think of the extrinsic value in a premium as an insurance premium. Insurance is worth more when the policy runs longer and when the risk is higher. It loses value every day that nothing happens, and it loses value abruptly when the feared event passes. Sellers of options are paid that premium; buyers pay it, and must overcome it.

## 2. First-Principles Mechanics

### Theta

Theta is the change in option price as one day passes, all else equal. Under Black-Scholes (per year, divide by 365 for per day):

- Call: Θ = −S φ(d1) σ / (2 √T) − r K e^(−rT) N(d2)
- Put: Θ = −S φ(d1) σ / (2 √T) + r K e^(−rT) N(−d2)

The first term is the pure time-decay of uncertainty and is identical for calls and puts. Theta is negative for long options and positive for short options.

| Position | Theta | Daily effect |
|---|---|---|
| Long call or put | Negative | Loses value each day |
| Short call or put | Positive | Gains value each day |

Extrinsic value compensates the seller for uncertainty about whether the option ends ITM. As days pass there is less time for the stock to move, so uncertainty shrinks and extrinsic value goes to zero at expiry. The process is irreversible regardless of price or volatility.

Decay is **non-linear**. ATM extrinsic value scales roughly with √T, so the first part of an option's life loses value slowly and the last weeks lose it quickly. Roughly equal amounts decay in the final 21 days and in the preceding 69 days of a 90-day option. That is why income sellers favour 30–45 DTE entries and closing near 21 DTE: they capture the steepest part of the curve without holding through the highest-gamma days of expiration week.

ATM options have the highest absolute theta. OTM options have lower absolute theta but can lose a large percentage of a small premium. ITM options are mostly intrinsic and therefore have small theta.

### Vega

Vega is the change in option price per 1 percentage point change in implied volatility:

ν = S φ(d1) √T (per 1.00 change in σ; divide by 100 for one vol point)

It is identical for calls and puts and positive for longs, negative for shorts. It peaks ATM and grows with √T, so a 1-2 year LEAPS has very large vega while a weekly option has little. Vega falls toward zero for deep ITM or OTM options with little extrinsic value.

| Position | Vega | IV rises | IV falls |
|---|---|---|---|
| Long call or put | Positive | Gains | Loses |
| Short call or put | Negative | Loses | Gains |

### IV Rank and IV Percentile

Raw IV means little without context: 30% is cheap for a stock that normally trades at 50% and expensive for one that normally trades at 20%.

IVR = (Current IV − 52-week low IV) / (52-week high IV − 52-week low IV) × 100

| IVR | Reading | Bias |
|---|---|---|
| Above 50% | IV elevated | Sell premium (credit spreads, strangles) |
| 30–50% | Neutral | Context-dependent |
| Below 30% | IV compressed | Buy premium (debit spreads, long options) |

IV Percentile is the percentage of days in the past year with IV below today's. It is more robust than IVR, which one spike can distort for months.

### IV crush around events

IV expands before known events (earnings, FDA decisions, FOMC) because the outcome is uncertain, and collapses once it resolves. Long options can lose value even when the stock moves the right way, because falling vega costs more than rising delta earns. Sellers can harvest elevated IV, but only with defined risk, because a naked option can lose multiples of the premium on a gap. Compare the straddle price (the market's priced-in move) with your own expectation before buying single-leg options into events.

### Managing vega

| Method | Effect |
|---|---|
| Spreads | Long and short legs offset net vega |
| Mix long and short vol | Balances exposure to a market-wide IV move |
| Match DTE to environment | High IV: sell longer-dated (more vega collected); low IV: keep shorter |
| Close before events | Avoid short vega through a spike |
| Calendar spreads | Short front month, long back month: net long vega |

### The theta-vega tradeoff

Short options earn theta and carry negative vega. Each quiet day pays you, but one IV spike can erase many days of theta. The ratio is not constant: in the base 30-day ATM example one vol point (about \$0.114) equals roughly two days of theta (\$0.054 per day).

## 3. Worked Numerical / Trace Example

Base case: S = 100, K = 100, T = 30 days, r = 5%, σ = 25%; call = \$3.063.

**Theta.** The call's theta is −0.0544 per share per day (−\$5.44 per contract). The exact one-day change in price is 3.0626 − 3.0078 = about 0.0548, consistent. The put's theta is −0.0407.

**How theta accelerates (ATM call, 25% IV):**

| DTE | Price | Theta per day | Vega per vol point |
|---|---|---|---|
| 90 | 5.56 | −0.034 | 0.196 |
| 45 | 3.81 | −0.046 | 0.139 |
| 30 | 3.06 | −0.054 | 0.114 |
| 21 | 2.54 | −0.064 | 0.095 |
| 7 | 1.43 | −0.106 | 0.055 |
| 1 | 0.53 | −0.268 | 0.021 |

Theta rises eightfold from 90 to 1 DTE while vega falls ninefold, which is why short-dated options are about time and gamma, not volatility.

**A caution about extrapolating.** A \$3.00 call with theta of −\$0.06 per day does not simply lose \$2.70 over 45 days; theta grows as expiry nears, so the true path is steeper later. But it is correct that the stock must move enough to overcome rising daily rent.

**Vega.** Raising IV from 25% to 26% lifts the call from 3.0626 to 3.1765, a gain of \$0.114 per share (\$11.39 per contract), matching the formula S φ(d1) √T / 100.

**IV crush.** A stock at \$100 reports earnings in 7 days. The 7-day ATM call at 60% IV is worth \$3.36 and the ATM straddle \$6.63, against a 1-SD move of 100 × 0.60 × √(7/365) = \$8.31. After earnings IV falls to 30%. Repricing the same call at 30% IV:

| Stock after event | Call at 30% IV | Return vs \$3.36 |
|---|---|---|
| \$100 | \$1.70 | −49% |
| \$103 | \$3.66 | +9% |
| \$105 | \$5.34 | +59% |

A 3% favourable move earned only 9%, because the crush removed about \$1.66 of extrinsic value (the call at the unchanged \$100 loses 49%). Breakeven after the crush is a stock price of about \$102.60, a 2.6% rally; a 5% rally yields +59%.

## 4. Minimal Code / Config / Execution Pattern

```python
import math


def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def norm_pdf(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def theta_vega(S, K, T, r, sigma):
    """Per-day theta (call, put) and vega per one vol point."""
    sq = math.sqrt(T)
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * sq)
    d2 = d1 - sigma * sq
    decay = -S * norm_pdf(d1) * sigma / (2.0 * sq)
    carry = r * K * math.exp(-r * T)
    theta_call = (decay - carry * norm_cdf(d2)) / 365.0
    theta_put = (decay + carry * norm_cdf(-d2)) / 365.0
    vega = S * norm_pdf(d1) * sq / 100.0
    return theta_call, theta_put, vega


def iv_rank(current, low_52w, high_52w):
    return (current - low_52w) / (high_52w - low_52w) * 100.0


if __name__ == "__main__":
    tc, tp, v = theta_vega(100, 100, 30 / 365, 0.05, 0.25)
    print(round(tc, 4), round(tp, 4), round(v, 4))
    print(iv_rank(45, 20, 60))  # 62.5
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Buying options into earnings | Stock moves as predicted, option loses | IV crush exceeds directional gain | Buy only if expected move exceeds the priced-in straddle; or use spreads |
| Fighting theta | Slow bleed on a sideways stock | Long option with no catalyst | Buy only with a near-term catalyst or low IVR |
| Selling vol into a spike | Losses as IV keeps rising | Mean reversion has not started | Wait for the spike to peak; use defined risk |
| IVR distorted | IVR reads low for months | One extreme spike set the 52-week high | Cross-check with IV Percentile |
| Ignoring portfolio vega | Many "diversified" positions lose together | All are long (or short) vega | Net portfolio vega and cap it |

**What breaks first in practice:** short-vega books. A seller collecting theta looks profitable for weeks, then a volatility regime change loses it all in a day. Position size relative to vega, not just delta, is the discipline that matters.

## 6. Interview Angles

### [Easy] Why does a long call lose money when the stock goes nowhere?

Theta: extrinsic value decays to zero at expiry. In the base case the 30-day ATM call loses about \$0.054 per share per day (\$5.44 per contract), and more each day as expiry nears.

**Cross-questions to expect:** Who earns that decay? (The short side, with short gamma and short vega.) When is theta largest? (ATM, short DTE.)

**Trap:** Saying theta is linear.

### [Medium] A stock is at \$100 with earnings in 7 days and the ATM straddle is \$6.63. Should you buy it?

The straddle prices a move of about \$6.63, roughly 0.8 of the 1-SD move (\$8.31). To profit you need the stock to finish beyond 100 ± 6.63 and IV crush will remove extrinsic value immediately after the event. Buy only if you expect a larger move than the market implies; otherwise sell the event with defined risk (an iron condor or spread).

**Cross-questions to expect:** What if you expect a 10% move? (It might be worth it; confirm with history of past moves.) What is the break-even IV drop?

**Trap:** Counting only direction and ignoring that vega falls after the event.

### [Hard] You are short 20 ATM 30-day calls and puts (straddles) and IV jumps 10 points overnight. Approximate the loss and relate it to theta.

Straddle vega is about 2 × 0.1139 = 0.228 per vol point per share. For 20 straddles (2,000 shares) that is \$456 per vol point, so 10 points costs about \$4,560. Daily theta on the position is 0.0544 + 0.0407 = 0.0951 per share, or \$190 per day for 2,000 shares. The jump erases about 24 days of theta in one session. Gamma and further IV moves add to it.

**Cross-questions to expect:** How would you hedge vega? (Buy longer-dated options or a wider wing.) Why does the ratio change with DTE? (Vega scales with √T while theta grows as expiry nears.)

**Trap:** Quoting "1 vol point equals 1 day of theta" as a rule; it varies with DTE and moneyness.

## 7. Takeaways & Connections

- Theta is the time rent: negative for longs, positive for shorts, largest ATM and accelerating into expiry.
- Vega Sφ(d1)√T is the sensitivity to IV; it peaks ATM and grows with time to expiry.
- IV Rank and Percentile give context to IV; sell premium when high, buy when low, but combine with events.
- IV crush can make a correct directional trade lose money; compare the straddle with your expected move.
- Short theta is paid for with short gamma and short vega; size to the tail, not the daily income.

**Connections:** [Delta and Gamma](03-delta-and-gamma.md); [Implied vs Historical Volatility](05-implied-vs-historical-volatility.md); [Volatility Strategies](09-volatility-strategies.md); [Income and Neutral Strategies](08-income-and-neutral-strategies.md); [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md); [Module README](README.md).
