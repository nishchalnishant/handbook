---
module: "Trading / Options"
topic: "Calls and Puts"
subtopic: "Rights vs obligations, payoff at expiration, moneyness, intrinsic and extrinsic value, exercise style, contract specs"
prerequisites: []
difficulty: "beginner"
tags: ["options", "calls", "puts", "payoff", "moneyness", "intrinsic-value", "contract-specs"]
status: "unread"
---

# Calls and Puts

```mermaid
flowchart LR
    A["Option contract"] --> B["Call (right to buy at K)"]
    A --> C["Put (right to sell at K)"]
    B --> D["Long call: pay premium, bullish"]
    B --> E["Short call: collect premium, obligation to sell"]
    C --> F["Long put: pay premium, bearish or hedge"]
    C --> G["Short put: collect premium, obligation to buy"]
```

## 1. The Problem & Intuition

Suppose you believe a \$100 stock will rise, but you can only afford to lose \$300, and the stock could gap down 20% overnight. Buying 100 shares puts \$10,000 at risk. Shorting the same stock when you fear a drop exposes you to a loss that has no ceiling. What you actually want is a contract that lets you participate in the move you expect while capping the damage if you are wrong. That contract is an option.

An option is an agreement between a buyer and a seller. The buyer pays a **premium** up front and acquires a *right*. The seller pockets the premium and accepts an *obligation* that is triggered only if the buyer chooses to exercise. The asymmetry is the whole point: the buyer's loss is limited to the premium, while the seller is paid for standing ready to deliver on the other side. Everything else in this module, from Black-Scholes to iron condors, is a consequence of that one asymmetry.

There are two contract types. A **call** gives its holder the right to buy the underlying at the strike price K. A **put** gives its holder the right to sell the underlying at K. Each can be held long (you paid) or short (you were paid), giving four basic positions.

## 2. First-Principles Mechanics

### The four positions

| Position | Cash flow at entry | Right or obligation | Max loss | Max gain | Breakeven at expiry |
|---|---|---|---|---|---|
| Long call | Pay premium | Right to buy at K | Premium | Unlimited | K + premium |
| Short call (naked) | Receive premium | Obligation to sell at K | Unlimited | Premium | K + premium |
| Long put | Pay premium | Right to sell at K | Premium | K − premium (stock to zero) | K − premium |
| Short put | Receive premium | Obligation to buy at K | K − premium (stock to zero) | Premium | K − premium |

Long and short positions in the same contract are mirror images: every dollar the buyer makes at expiry is a dollar the seller loses. A long call's payoff is flat at zero below K and rises one-for-one above K; a long put's payoff rises one-for-one as the price falls below K. Subtract the premium paid and you get profit and loss. The seller's edge is the premium collected immediately, but that premium is small compared with the worst case, which is why sellers must think in terms of structure (spreads) and position size, not just win rate.

At expiration the value of a long option is its payoff:

- Call: max(S − K, 0)
- Put: max(K − S, 0)

### Moneyness

Moneyness compares the current price S with the strike K.

| Status | Call | Put | Intrinsic value |
|---|---|---|---|
| In the money (ITM) | S > K | S < K | Positive |
| At the money (ATM) | S ≈ K | S ≈ K | About zero |
| Out of the money (OTM) | S < K | S > K | Zero |

Deep ITM options behave almost like the stock (delta near 1). Deep OTM options behave like lottery tickets (delta near 0, cheap, need a large move). ATM options carry the most time value and the highest gamma, so they react most strongly to small moves in the underlying.

### Intrinsic plus extrinsic value

Every premium splits into two pieces:

Premium = Intrinsic value + Extrinsic (time) value

Intrinsic value is the immediate exercise value, max(S − K, 0) for calls and max(K − S, 0) for puts. Extrinsic value is whatever is left over. It is what the buyer pays for the *chance* that the option becomes more valuable, and it is driven by four things.

| Driver | Effect on extrinsic value |
|---|---|
| Time to expiration | More time means more extrinsic value; it decays to zero at expiry |
| Implied volatility | Higher IV means more extrinsic value because larger moves are expected |
| Interest rates | Slightly raise call values and lower put values (cost of carry) |
| Dividends | Upcoming dividends reduce call values and raise put values |

Extrinsic value is exactly what sellers sell and what buyers must overcome. At expiration it is zero: the option is worth its intrinsic value or nothing.

### Exercise style and contract specs

| Feature | American | European |
|---|---|---|
| When exercisable | Any time up to expiration | Only at expiration |
| Typical products | US single-stock and ETF options | Index options (SPX, XSP), NSE index options |
| Early assignment risk | Yes | No |
| Settlement | Usually physical shares | Usually cash |

American-style short options carry early assignment risk in two classic cases: a deep ITM short call just before an ex-dividend date (the holder exercises to capture the dividend), and a deep ITM short put whose time value has nearly vanished (the holder exercises to get cash earlier). Cash-settled European index options can never produce share delivery, which is why many premium sellers prefer them.

A standard US equity option controls 100 shares and is quoted per share, so a call quoted at \$2.50 costs \$250. Strikes are spaced \$0.50, \$1, \$2.50, \$5 or \$10 apart depending on the stock price. Monthly contracts expire on the third Friday of the month, with weekly expiries on other Fridays; non-US markets use their own lot sizes, so always compute the dollar cost per contract, not the per-share quote.

## 3. Worked Numerical / Trace Example

Take the base example used throughout this module: S = \$100, K = \$100 (ATM), 30 days to expiry, r = 5%, σ = 25%. Black-Scholes (derived in the next lesson) prices the call at \$3.06 and the put at \$2.65.

**Long call.** You pay 3.06 × 100 = \$306. Breakeven at expiry is 100 + 3.06 = \$103.06. Three expiry outcomes:

| Stock at expiry | Call payoff | P&L per share | P&L per contract |
|---|---|---|---|
| \$95 | 0 | −3.06 | −\$306 (max loss) |
| \$103.06 | 3.06 | 0 | \$0 |
| \$110 | 10.00 | +6.94 | +\$694 |

A 10% stock move produced a +227% return on the premium, while the stock owner made 10%. That leverage cuts both ways: at \$95 or anywhere below \$100 the buyer loses 100% of the premium.

**Short put (same strike).** You collect 2.65 × 100 = \$265. Breakeven is 100 − 2.65 = \$97.35. If the stock goes to zero, your loss is (100 − 2.65) × 100 = \$9,735. You earn \$265 at most, and you risk \$9,735 to do it, which is the shape of the sellers' risk.

**Intrinsic versus extrinsic.** With the stock at \$105, a \$100 call quoted at \$7 has intrinsic value 105 − 100 = \$5 and extrinsic value 7 − 5 = \$2. With the stock at \$95, a \$100 call quoted at \$2 has intrinsic value max(95 − 100, 0) = 0, so all \$2 is extrinsic.

## 4. Minimal Code / Config / Execution Pattern

```python
def option_pnl(kind, strike, premium, spot_at_expiry, qty=1, side="long", multiplier=100):
    """P&L at expiration for a single-leg option position."""
    if kind == "call":
        intrinsic = max(spot_at_expiry - strike, 0.0)
    elif kind == "put":
        intrinsic = max(strike - spot_at_expiry, 0.0)
    else:
        raise ValueError("kind must be 'call' or 'put'")
    per_share = intrinsic - premium
    if side == "short":
        per_share = -per_share
    return per_share * multiplier * qty


if __name__ == "__main__":
    for s in (90, 95, 103.06, 110):
        print(s, round(option_pnl("call", 100, 3.06, s), 2),
              round(option_pnl("put", 100, 2.65, s, side="short"), 2))
```

The function makes the mirror-image property explicit: the short side is simply the negative of the long side.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Right direction, still lost | Stock rose but the call finished at a loss | Move was smaller than premium paid (breakeven is K + premium) | Compute breakeven before entry; require expected move to exceed it |
| Confusing per-share and per-contract | Position 100x larger than intended | Quotes are per share; multiplier is 100 | Always convert premium to dollars first |
| Unexpected assignment | Woke up long or short 100 shares | American-style short option exercised early | Close or roll deep ITM shorts before ex-dividend; use cash-settled index options |
| Selling naked options for "income" | One gap erased many small wins | Premium is tiny relative to max loss | Use spreads or size to max loss, not premium |
| Buying cheap OTM options | Frequent total losses | Low probability of reaching strike; time decay each day | Treat as a defined-cost lottery ticket and size accordingly |

**What breaks first in practice:** the quoting convention. Beginners think in per-share prices and discover the 100x multiplier only when the margin or loss arrives. The second failure is selling premium without a defined maximum loss: a short put that looks like a 90% win-rate trade is one earnings gap away from losing many months of premium.

## 6. Interview Angles

### [Easy] A call is quoted at 2.50. What does it cost and what is your max loss?

It costs 2.50 × 100 = \$250 per contract, and \$250 is also the maximum loss, realised if the stock finishes at or below the strike. Breakeven is strike plus 2.50. Upside is theoretically unlimited.

**Cross-questions to expect:** What changes for a put buyer's max gain? (Strike minus premium, since the stock cannot go below zero.) What if the quote is a bid-ask range? (You pay the ask, so breakeven is worse than the mid-price suggests.)

**Trap:** Quoting max loss as the per-share premium without applying the multiplier.

### [Medium] A trader sells a naked put on a stock at strike 100 for 2.65 and says the risk is limited because the stock "will not go to zero." Respond.

Risk is bounded at (K − premium) × 100 = \$9,735 per contract, which is large against a \$265 reward. More realistically, the stock does not need to go to zero: a 20% gap to \$80 costs (97.35 − 80) × 100 ≈ \$1,735, over six times the premium. A bull put spread or a cash-secured structure with a size cap defines the loss.

**Cross-questions to expect:** How would you cap the loss? (Buy a lower-strike put.) How does margin interact? (Naked shorts need far more margin than spreads.)

**Trap:** Treating a high probability of profit as low risk; expected value depends on the size of the tail loss.

### [Hard] Why does extrinsic value peak at the money and shrink on both wings?

Extrinsic value is the residual after intrinsic value, and it is largest at the money because uncertainty over whether the option finishes ITM or OTM is greatest there. A deep ITM option is mostly intrinsic and will almost certainly exercise, so there is little uncertainty to price; a deep OTM option is unlikely to matter, so its optionality is cheap. Quantitatively, in the base example the 100-strike 30-day call is \$3.06, all extrinsic, while the 90-strike call is \$10.56 with only about \$0.56 of extrinsic value over the \$10 intrinsic.

**Cross-questions to expect:** Where is the early exercise decision relevant? (When extrinsic value is below the carry benefit, e.g. dividends.) Why do deep ITM calls have low gamma?

**Trap:** Saying OTM options have "the most time value" because they are cheap; cheap is not the same as high extrinsic per dollar of risk.

## 7. Takeaways & Connections

- A call is the right to buy and a put the right to sell at the strike; buyers risk only the premium, sellers are paid to carry the tail.
- Long-option breakevens are strike plus premium (calls) and strike minus premium (puts); the move you need is larger than the strike distance.
- Premium equals intrinsic value plus extrinsic value, and extrinsic value is time, volatility, rates and dividends, decaying to zero at expiry.
- American options can be assigned early; European cash-settled index options cannot.
- Always convert premium into dollars per contract using the multiplier before sizing.

**Connections:** [Option Pricing](02-option-pricing.md) derives the premium from first principles; [Delta and Gamma](03-delta-and-gamma.md) quantifies how the premium reacts to the stock; [Assignment and Expiration](11-assignment-and-expiration.md) covers what happens at the end; [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md) shows how to size by max loss; [Module README](README.md).
