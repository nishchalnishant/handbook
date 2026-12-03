---
module: "Trading / Options"
topic: "Hedging Strategies"
subtopic: "Protective put, collar, beta-adjusted index put hedge, VIX calls, cost of hedging, rolling"
prerequisites: ["09-volatility-strategies.md"]
difficulty: "intermediate"
tags: ["options", "hedging", "protective-put", "collar", "portfolio-hedge", "vix", "beta"]
status: "unread"
---

# Hedging Strategies

```mermaid
flowchart TD
    A["What are you protecting?"] --> B{"One stock or whole book?"}
    B -->|"One stock"| C{"Willing to cap upside?"}
    C -->|"No"| D["Protective put"]
    C -->|"Yes"| E["Collar"]
    B -->|"Diversified book"| F["Beta-adjusted index puts"]
    F --> G["Tail only: VIX calls / far OTM puts"]
    D --> H["Roll at 21 to 30 DTE"]
    E --> H
    F --> H
```

## 1. The Problem & Intuition

You hold a position that has run well. A 25 percent drawdown would hurt more than the position's expected return is worth, you cannot or do not want to sell (taxes, lock-up, conviction, a catalyst you want to sit through), and a stop-loss does not help because stops fail exactly when you need them: gaps jump straight through the stop price and fill far below it. What you need is a floor that is guaranteed regardless of how the market opens.

An option provides that floor, but it is insurance and behaves like insurance. Most years you pay the premium and never collect, and the premium is a permanent drag on return. A hedge is therefore judged not by whether it makes money but by whether the protection it buys is worth its price. Everything in this lesson is a different way of choosing what to insure, how much deductible to accept, and who pays: your cash (protective put), your upside (collar), or your convexity (ratio structures).

## 2. First-Principles Mechanics

**Protective put.** Long 100 shares at `S0` plus one long put at strike `K` for premium `p`. Per-share P&L at expiry: `(S - S0) + max(K - S, 0) - p`.

- Max loss: `S0 - K + p` (any close at or below `K`).
- Max gain: unlimited, `S - S0 - p`.
- Breakeven: `S0 + p`. The source habit of quoting a breakeven below the purchase price is wrong: you paid for the insurance, so the stock must rise by the premium before you are even.

A protective put is a synthetic long call (put-call parity), which is why its payoff looks like a long call with a rising floor and why it is rarely free.

**Collar.** Long stock, long put at `Kp`, short call at `Kc`, net premium `n = p - c` (positive is a debit).

- Max loss: `S0 - Kp + n`.
- Max gain: `Kc - S0 - n`.
- Breakeven: `S0 + n`.

A zero-cost collar sets `p = c`. In practice a zero-cost collar is asymmetric because equity skew makes OTM puts richer than equidistant OTM calls (see [Volatility Skew and Surface](06-volatility-skew-and-surface.md)): a 90 put costs more than a 110 call, so the call must be closer to the money or the put farther OTM. Collars are most attractive when IV is high, because the sold call finances a larger share of the put.

**Beta-adjusted index hedge.** For a diversified portfolio, buy index puts sized by beta:

`contracts = (portfolio value x beta) / (index level x multiplier)`

For SPY the multiplier is 100 shares; for SPX it is 100 index points (so one SPX contract is far larger). Beta is not a constant: it is an estimate from past regression, and correlations rise toward 1 in a crash, so the hedge ratio is a best guess that tends to under-hedge exactly when it matters.

**VIX calls.** The VIX rises when equities fall hard, so VIX calls have convex crash payoffs. VIX options are European and settle against a special opening quotation, and they are priced off the VIX future for the same expiry, not spot VIX. A spot VIX of 15 with an expiry future at 17 means the 17 call is at the money. VIX calls are cheapest when VIX is below 20, but they bleed continuously and can lose even when equities fall slowly, because vol may not spike.

**Cost of hedging.** Under flat-vol Black-Scholes with 16 percent IV and a 1.3 percent dividend yield, a rolling monthly 5 percent OTM SPY put costs about 3.2 percent of notional per year; with realistic skew the cost is higher. The source figure of 1 to 2 percent per year is only achievable at much wider strikes or lower vol. Cost levers: go further OTM, shorten the hedge window to known events, sell a call (collar), sell a bear call spread against the put, or run a put ratio (long 1 put at A, short 2 puts at lower B), which is cheap but leaves you exposed below B.

| Choice | Protection | Cost | Use when |
|---|---|---|---|
| ATM put | Full from today | Highest | Event risk, tight tolerance |
| 5 to 10 percent OTM put | Moderate to severe drops | Moderate | Standard hedge |
| 15 to 20 percent OTM put | Crash only | Low | Always-on tail hedge, 90 to 180 DTE |
| 25 to 30 percent OTM LEAPS | Catastrophe only | Very low | Low IV, lottery-ticket protection |
| Collar | Floor with capped upside | Near zero | Large unrealized gain, high IV |
| VIX call | Vol spike | Low if VIX < 20 | Convex tail hedge |

## 3. Worked Numerical / Trace Example

**Protective put.** Own 100 shares at \$100. Buy the 90 put for \$2.00 (\$200 per contract). Per-share expiry P&L:

| Stock at expiry | Stock P&L | Put payoff | Net after \$2.00 | Unhedged |
|---|---|---|---|---|
| \$75 | -25 | +15 | -12 | -25 |
| \$85 | -15 | +5 | -12 | -15 |
| \$90 | -10 | 0 | -12 | -10 |
| \$100 | 0 | 0 | -2 | 0 |
| \$102 | +2 | 0 | 0 | +2 |
| \$115 | +15 | 0 | +13 | +15 |

Max loss \$12 per share (\$1,200), breakeven \$102 (the \$88 in the source is wrong), and the hedge costs \$2 (\$200, 2 percent of position value) of upside in every scenario above \$90.

**Zero-cost collar.** Same shares at \$100. Buy the 90 put at \$2.50 and sell the 110 call at \$2.50. Net premium \$0. Max loss \$10 (\$1,000), max gain \$10 (\$1,000), breakeven \$100. The protected range is 90 to 110: below 90 the put pays, above 110 shares are called away.

**Portfolio hedge.** Portfolio \$500,000, beta 1.2, SPY at \$450. Beta-adjusted exposure \$600,000. One SPY contract controls \$45,000. Contracts = 600,000 / 45,000 = 13.33, so buy 13 (notional \$585,000, 97.5 percent of exposure). Choose the 427.5 strike (5 percent OTM), 45 DTE; at 16 percent IV this is worth about \$2.16, so cost is 13 x 100 x 2.16 = \$2,803, about 0.56 percent of the portfolio.

Scenario: SPY falls 10 percent to \$405 at expiry. Portfolio loss by beta: 1.2 x 10 percent x \$500,000 = \$60,000. Put payoff: 13 x 100 x (427.5 - 405) = \$29,250. Net: -60,000 + 29,250 - 2,803 = -\$33,553, so the hedge absorbs 44 percent of the loss. The first 5 percent is the deductible, which is why hedges at 5 percent OTM look disappointing in modest selloffs and why people pay for ATM puts instead.

**Rolling.** At 30 DTE the 427.5 put has lost most of its time value. If SPY has fallen to \$420 the put is ITM, worth about \$7.50 plus time value; closing it and buying the next-month 5 percent OTM put at \$399 locks in the gain but resets the deductible. If SPY is flat, roll for a debit near the original cost and check IV first: if the event you hedged has just spiked IV, the replacement is expensive and a wider strike or a short wait is cheaper.

## 4. Minimal Code / Config / Execution Pattern

```python
import math
import numpy as np

def protective_put(S, s0, k, premium):
    """Per-share P&L at expiry: long stock + long put."""
    S = np.asarray(S, dtype=float)
    return (S - s0) + np.maximum(k - S, 0.0) - premium

def collar(S, s0, kp, kc, put_prem, call_prem):
    S = np.asarray(S, dtype=float)
    return (S - s0) + np.maximum(kp - S, 0.0) - np.maximum(S - kc, 0.0) - put_prem + call_prem

def hedge_contracts(portfolio, beta, index_level, multiplier=100):
    return portfolio * beta / (index_level * multiplier)

S = np.array([75.0, 85.0, 90.0, 100.0, 102.0, 115.0])
print(protective_put(S, 100, 90, 2.00))        # [-12. -12. -12.  -2.   0.  13.]
print(collar(np.array([80.0, 100.0, 120.0]), 100, 90, 110, 2.5, 2.5))  # [-10.   0.  10.]

n = hedge_contracts(500_000, 1.2, 450)
print(round(n, 2), int(n))                      # 13.33 13

contracts, strike, spy_end, cost_per = 13, 427.5, 405.0, 2.16
hedge_gain = contracts * 100 * max(strike - spy_end, 0.0)
portfolio_loss = 1.2 * 0.10 * 500_000
net = -portfolio_loss + hedge_gain - contracts * 100 * cost_per
print(hedge_gain, portfolio_loss, round(net))   # 29250.0 60000.0 -33558
```

The last line prints -33,558 because the cost uses the rounded \$2.16 per contract (13 x 100 x 2.16 = \$2,808); the unrounded model price gives \$2,803 and -\$33,553.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Premium drag | Hedged book lags unhedged for years | Puts bought continuously, most expire worthless | Hedge around events, use collars or wider strikes |
| Basis / beta error | Index puts gain less than the book loses | Portfolio not index-like, beta unstable, correlation spikes in crashes | Hedge with sector or factor proxies, size above the historical beta |
| Hedge on at the wrong IV | Puts bought after a spike are expensive and then lose to IV decline | Buying protection after the scare | Hedge when IV rank is low, or use spreads and collars |
| Collar capped upside | Stock rallies 40 percent and you earn 10 | Short call gives away the right tail | Choose call strike by what you would happily sell at |
| Lapse during a roll | Gap occurs the day after the hedge expires | Roll left to expiration week | Roll at 21 to 30 DTE and overlap coverage |
| VIX hedge decays | VIX calls expire worthless in a grinding bear market | Vol never spikes, futures roll-up in contango | Treat as convex tail only, size small |

**What breaks first in practice:** discipline. A hedge is cheap to abandon after it bleeds for a year, and the year it is dropped is the year it was needed. The second most common failure is a hedge ratio that was correct in calm markets and 20 percent too small in the crash.

## 6. Interview Angles

### [Easy] You own 100 shares at \$100 and buy a 90 put for \$2. What are your max loss and breakeven?
Max loss is (100 - 90) + 2 = \$12 per share, \$1,200 per contract, at any price at or below 90. Breakeven is 102 because the put premium must be recovered first. Upside is unlimited minus \$2.

**Cross-questions to expect:** What happens at \$95? What if you had bought the 100 put at \$5? How does this relate to a long call?

**Trap:** Quoting breakeven as 98 or 88; the premium raises, not lowers, your breakeven.

### [Medium] A client wants downside protection on a concentrated stock position at no out-of-pocket cost. What do you build and what do you warn them about?
A zero-cost collar: buy an OTM put and sell an OTM call so premiums offset. Warn about the capped upside (shares called away above the short strike), assignment risk near ex-dividend, and that skew forces the call strike closer to spot than the put. Tax rules on constructive sales may apply for deep structures, so the legal and tax side needs review.

**Cross-questions to expect:** How do you choose strikes? What happens if the stock gaps down then recovers? Why not just sell a covered call?

**Trap:** Calling it free; you are paying with right-tail upside.

### [Hard] Quantitative: \$500,000 portfolio, beta 1.2, SPY at \$450. How many puts and what happens in a 10 percent drop with 5 percent OTM protection?
Beta-adjusted exposure is \$600,000, contracts = 600,000 / 45,000 = 13.33, so 13. At a 427.5 strike costing about \$2,803, a 10 percent drop (SPY 405) pays \$29,250. The portfolio loses \$60,000, so net is -\$33,553. The hedge offset about 44 percent of the loss because the first 5 percent is the deductible.

**Cross-questions to expect:** How would the answer change with an ATM put? What if the portfolio fell 15 percent because beta rose to 1.5? How would you hedge a tech-heavy book?

**Trap:** Ignoring beta (hedging only \$500,000 / \$45,000 = 11 contracts) and forgetting the deductible.

## 7. Takeaways & Connections

- A hedge is insurance with a premium, a deductible and a term; judge it by price versus protection.
- Protective put: max loss is distance to strike plus premium; breakeven is purchase price plus premium.
- Collars finance the put by selling right-tail upside and are cheapest to build when IV is high; skew makes them asymmetric.
- Size index hedges by beta-adjusted notional, then expect to under-hedge in a crash.
- Roll before the last month, and check IV before paying up for a replacement.
- VIX calls are a small, convex tail position, not a replacement for index puts.

**Connections:** [Calls and Puts](01-calls-and-puts.md), [Option Pricing](02-option-pricing.md), [Volatility Skew and Surface](06-volatility-skew-and-surface.md), [Income and Neutral Strategies](08-income-and-neutral-strategies.md), [Assignment and Expiration](11-assignment-and-expiration.md), [Drawdown and Portfolio Risk](../08-risk-management/03-drawdown-and-portfolio-risk.md), [Module README](README.md).
