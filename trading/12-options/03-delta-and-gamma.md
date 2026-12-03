---
module: "Trading / Options"
topic: "Delta and Gamma"
subtopic: "Delta as exposure, hedge ratio and probability proxy; gamma convexity, gamma scalping, short-gamma risk"
prerequisites: ["02-option-pricing.md"]
difficulty: "intermediate"
tags: ["options", "greeks", "delta", "gamma", "delta-hedging", "gamma-scalping"]
status: "unread"
---

# Delta and Gamma

```mermaid
flowchart LR
    A["Stock moves 1 dollar"] --> B["Option price changes by delta"]
    A --> C["Delta itself changes by gamma"]
    C --> D["Long gamma: exposure grows with the move"]
    C --> E["Short gamma: exposure grows against you"]
```

## 1. The Problem & Intuition

You own a 30-day call and the stock rises \$2. How much did you make? A stock position gives a clean answer: \$2 per share. An option does not, because its sensitivity to the stock is not constant. When the stock is far below the strike the option barely reacts; when it is far above, the option moves nearly one-for-one. If you manage options as if they were stock, you either under-hedge or discover a position twice the size you intended after a rally.

Delta answers "how much do I gain per dollar?" Gamma answers "how fast does that answer change?" Together they are the first and second terms of a Taylor expansion of the option price in the stock price, and they explain nearly all short-horizon option P&L that comes from direction.

## 2. First-Principles Mechanics

### Delta

Delta is the change in option price per \$1 change in the underlying. Under Black-Scholes, a call's delta is N(d1) and a put's delta is N(d1) − 1. Calls range from 0 to +1 and puts from −1 to 0, so call delta minus put delta is exactly 1 for the same strike and expiry.

| Position | Delta range | Behaviour |
|---|---|---|
| Long call | 0 to +1 | Gains as stock rises |
| Short call | −1 to 0 | Loses as stock rises |
| Long put | −1 to 0 | Gains as stock falls |
| Short put | 0 to +1 | Loses as stock falls |

Multiply by the 100-share multiplier to get **share-equivalent exposure**: a long call with delta 0.50 behaves like owning 50 shares, and a long put with delta −0.30 behaves like being short 30 shares. This makes delta a hedge ratio. To neutralise a short call with delta −0.50, buy 50 shares; small moves then leave P&L roughly unchanged until gamma changes the delta.

Delta is also a rough probability of finishing ITM. The exact risk-neutral probability is N(d2), not N(d1), and real returns have fat tails, so treat it as a heuristic.

| Delta | Approx. probability ITM |
|---|---|
| 0.70 | ~70% |
| 0.50 | ~50% (ATM) |
| 0.30 | ~30% |
| 0.16 | ~16% (about 1 SD OTM) |
| 0.05 | ~5% (deep OTM) |

Delta drifts as conditions change: it rises toward 1 as the stock rises, falls toward 0 as the stock falls, and as time passes ATM delta stays near 0.5 while OTM delta decays toward zero. Higher IV flattens delta toward 0.5 (fatter tails make OTM options more likely to finish ITM and ITM options less certain); lower IV does the reverse.

### Gamma

Gamma is the change in delta per \$1 move in the underlying:

Γ = φ(d1) / (S σ √T)

where φ is the standard normal density. Gamma is identical for calls and puts at the same strike and expiry. It is positive for long options and negative for short options, whichever type. A long call's delta accelerates from 0.5 toward 1 as the stock rises; a short call's exposure becomes more negative as the stock rallies.

| Condition | Gamma | Why |
|---|---|---|
| ATM | Highest | Small moves flip the option between ITM and OTM |
| Deep ITM or OTM | Low | Delta is already near 1 or 0 |
| Short-dated ATM (under 14 DTE) | Very high | A day or two decides the outcome |
| Long-dated (LEAPS) | Low | One move barely changes the probability |

The 1/√T in the formula is why gamma explodes into expiry for ATM options.

### Gamma scalping

A long straddle is long gamma and short theta. If you delta-hedge it, each swing in the stock forces you to sell strength and buy weakness, locking in profit on every oscillation. Net P&L is gamma profits minus theta paid. You win when realised volatility exceeds implied volatility and lose when it is lower; direction is irrelevant. For a delta-neutral position, daily gamma P&L is approximately ½ Γ (ΔS)² and the daily theta cost is the rent for that convexity.

### Short-gamma risk

Short gamma means your exposure grows in the wrong direction as the market moves. A short call that is −0.30 delta can become −0.80 delta after a 10% rally, dramatically increasing the dollar loss per point. Losses accelerate, which is why short options need stops, position limits, or spread structures. The worst mix is selling short-dated ATM options for little premium: gamma is maximal, and the premium collected is small compared with the risk.

## 3. Worked Numerical / Trace Example

Base case: S = 100, K = 100, 30 days, r = 5%, σ = 25%. From the previous lesson d1 = 0.0932, N(d1) = 0.5371, φ(d1) = 0.3972.

- **Delta:** call 0.5371, put −0.4629. One call is about 53.7 shares of exposure.
- **Gamma:** 0.3972 / (100 × 0.25 × 0.28669) = 0.3972 / 7.167 = **0.0554** per \$1. One contract adds 5.54 deltas per \$1.

**Stock rises to \$102.** Black-Scholes prices the call at \$4.245, up \$1.183 from \$3.063. Taylor estimate:

Δ · ΔS + ½ Γ (ΔS)² = 0.5371 × 2 + 0.5 × 0.0554 × 4 = 1.0742 + 0.1108 = 1.185.

The delta-only estimate (1.074) would have understated the gain by about 10%; the gamma term fixes it. New delta: 0.5371 + 0.0554 × 2 ≈ 0.648 (exact: 0.644).

**Hedge ratio.** Short 1 ATM call: delta −53.7, so buy about 54 shares. After the stock rallies to \$102 the call delta is 0.644, so you must now own about 64 shares to stay neutral. You are buying at higher prices, which is the cost of short gamma.

**Gamma by time to expiry (ATM, same inputs):**

| DTE | Call price | Gamma |
|---|---|---|
| 90 | 5.56 | 0.0317 |
| 45 | 3.81 | 0.0452 |
| 30 | 3.06 | 0.0554 |
| 21 | 2.54 | 0.0663 |
| 7 | 1.43 | 0.1151 |
| 1 | 0.53 | 0.3048 |

**Scalping breakeven.** An ATM straddle has gamma 2 × 0.0554 = 0.1108 and theta about −0.0951 per day (call −0.0544, put −0.0407). The daily move m at which ½ × 0.1108 × m² equals 0.0951 is m = √(2 × 0.0951 / 0.1108) = \$1.31. The implied 1-day move is 100 × 0.25 / √365 = \$1.31. The match is no accident: breakeven realised volatility is implied volatility.

## 4. Minimal Code / Config / Execution Pattern

```python
import math


def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def norm_pdf(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def delta_gamma(S, K, T, r, sigma):
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    call_delta = norm_cdf(d1)
    put_delta = call_delta - 1.0
    gamma = norm_pdf(d1) / (S * sigma * math.sqrt(T))
    return call_delta, put_delta, gamma


def hedge_shares(option_delta, contracts, multiplier=100):
    """Shares to trade to neutralise a position; positive means buy."""
    return -option_delta * contracts * multiplier


if __name__ == "__main__":
    cd, pd, g = delta_gamma(100, 100, 30 / 365, 0.05, 0.25)
    print(round(cd, 4), round(pd, 4), round(g, 4))
    print(round(hedge_shares(-cd, 1), 1))  # short 1 call -> buy ~54 shares
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Delta creep on a winner | OTM call bought at 0.25 delta behaves like 70 shares after a rally | Positive gamma raised the exposure | Take partial profits or roll to a higher strike |
| Short-gamma blow-up | Loss per dollar accelerates on a gap | Selling short-dated ATM options for small premium | Use spreads, stops, and low-gamma strikes (30 delta, longer DTE) |
| Stale hedge | Neutral position becomes directional | Gamma changes delta between rebalances | Rehedge daily or at a delta threshold |
| Delta read as certainty | Loss on a "70% probability" short put | Delta approximates N(d2) in a model with thin tails | Treat as a heuristic; size to max loss |
| Scalping that bleeds | Hedge profits below theta | Realised vol lower than implied | Only scalp when you expect realised above implied |

**What breaks first in practice:** hedging discipline. A delta-neutral book looks safe until gamma moves delta faster than you rehedge, and gaps skip the hedge points entirely. Short-dated ATM sellers feel this first, usually in the final week.

## 6. Interview Angles

### [Easy] A call has delta 0.50. What does that mean for one contract?

A \$1 rise in the stock raises the call by about \$0.50 per share, or \$50 per contract. It is equivalent to holding about 50 shares for small moves.

**Cross-questions to expect:** What is a put's delta at the same strike? (About −0.50.) How does the hedge change after a rally? (Delta rises, so buy more stock to hedge a short call.)

**Trap:** Forgetting the 100 multiplier or that delta changes as price moves.

### [Medium] You are short 10 ATM calls (base case). How many shares hedge you, and what happens after a \$2 rally?

Delta per call is 0.5371, so position delta is −10 × 100 × 0.5371 = −537 and you buy about 537 shares. After the rally delta is about 0.644, so the position delta is −644 and you must buy about 107 more shares at higher prices. Gamma loss on the \$2 move is about ½ × 0.0554 × 4 × 1,000 = \$111 before theta.

**Cross-questions to expect:** What do you earn for this risk? (Theta of about \$54 per day on the ten calls.) What if the move is \$5? (Gamma loss scales with the square of the move.)

**Trap:** Believing a hedge removes risk rather than converting it into rehedging cost.

### [Hard] Why is breakeven for a delta-hedged long straddle equal to the implied volatility?

The option premium is priced so that expected gamma P&L equals theta when realised volatility equals implied volatility. Daily gamma P&L is ½ Γ S² (σ_realised² dt) and theta is about ½ Γ S² σ_implied² dt (ignoring rates). If realised is above implied, gamma profits exceed theta; below, the position bleeds. In the base case, a daily move of \$1.31 balances them.

**Cross-questions to expect:** What changes with rates? (A small carry term enters theta.) What about vega? (A long straddle is also long vega, so IV changes add P&L.)

**Trap:** Claiming gamma scalping is risk-free; it is a bet on realised against implied volatility.

## 7. Takeaways & Connections

- Delta is share-equivalent exposure (N(d1) for calls, N(d1) − 1 for puts) and the hedge ratio.
- Gamma Γ = φ(d1) / (S σ √T) is the same for calls and puts, positive for longs, negative for shorts, and peaks ATM near expiry.
- Delta-only P&L understates moves; the gamma term ½ Γ (ΔS)² corrects it.
- Gamma scalping is a bet that realised volatility exceeds implied; its breakeven daily move is the implied daily move.
- Short gamma loses faster as the market moves against you, so cap it with spreads and size.

**Connections:** [Option Pricing](02-option-pricing.md); [Theta and Vega](04-theta-and-vega.md) covers the time and volatility costs that pay for gamma; [Hedging Strategies](10-hedging-strategies.md); [Assignment and Expiration](11-assignment-and-expiration.md) for expiry-week gamma; [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md).
