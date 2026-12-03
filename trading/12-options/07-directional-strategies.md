---
module: "Trading / Options"
topic: "Directional Options Strategies"
subtopic: "Long call, long put, vertical debit spreads, vertical credit spreads, strike and expiry selection"
prerequisites: ["06-volatility-skew-and-surface.md"]
difficulty: "intermediate"
tags: ["options", "long-call", "long-put", "vertical-spreads", "bull-call-spread", "bear-put-spread", "credit-spreads", "payoff"]
status: "unread"
---

# Directional Options Strategies

```mermaid
flowchart TD
    A["Directional view"] --> B{"Expect a large, fast move?"}
    B -->|"Yes (low IV)"| C["Long call or long put"]
    B -->|"Moderate move"| D{"IV rank"}
    D -->|"Low (< 30%)"| E["Debit spread (bull call / bear put)"]
    D -->|"High (> 50%)"| F["Credit spread (bull put / bear call)"]
    C --> G["Pick strike by delta, expiry by thesis time x 1.5"]
    E --> G
    F --> G
```

## 1. The Problem & Intuition

You are bullish on a \$100 stock ahead of a product launch. Buying 100 shares ties up \$10,000 and loses \$10,000 if the thesis fails completely. Buying a call limits the loss to the premium, but now you have introduced two new ways to be wrong: the stock can go up and still lose you money (because it did not go up far enough or fast enough), and you can be right on direction while implied volatility collapses. A directional options trade is therefore a bet on three things at once: direction, magnitude, and timing.

Single long options are the purest expression of that bet, and also the most expensive one. Every day you hold them theta bleeds you, and you pay for volatility you may not need. The vertical spread is the practical response: sell a further-out option against the one you buy, so that the sold leg finances part of the purchase. You give up the tail (the unlimited or very large payoff you rarely collect) and in return you cut the cost, shrink vega and theta exposure, and lower the move required to break even. Credit spreads flip the same structure around: instead of paying for the move, you are paid to be right that a level will hold.

The mental model for the whole lesson is a four-cell grid. You can be bullish or bearish, and you can be a net buyer (debit) or a net seller (credit) of premium. Long call and bull call spread are bullish debits, bull put spread is a bullish credit, and the bearish versions mirror them. Each of the structures has a defined maximum gain, a defined maximum loss, and a breakeven that you can compute on the back of an envelope before you trade.

## 2. First-Principles Mechanics

Every payoff at expiry is a sum of intrinsic values minus premiums paid (plus premiums received). For one share:

- Long call: `max(S - K, 0) - premium`. Breakeven `K + premium`. Max loss is the premium; max gain is unbounded.
- Long put: `max(K - S, 0) - premium`. Breakeven `K - premium`. Max loss is the premium; max gain is `K - premium`, reached when `S = 0`.
- Bull call spread (long `K1` call, short `K2` call, `K1 < K2`): debit `d = c(K1) - c(K2)`. Max loss `d`, max gain `(K2 - K1) - d`, breakeven `K1 + d`.
- Bear put spread (long `K2` put, short `K1` put): debit `d = p(K2) - p(K1)`. Max loss `d`, max gain `(K2 - K1) - d`, breakeven `K2 - d`.
- Bull put spread (short `K2` put, long `K1` put): credit `cr = p(K2) - p(K1)`. Max gain `cr`, max loss `(K2 - K1) - cr`, breakeven `K2 - cr`.
- Bear call spread (short `K1` call, long `K2` call): credit `cr = c(K1) - c(K2)`. Max gain `cr`, max loss `(K2 - K1) - cr`, breakeven `K1 + cr`.

Two identities do most of the work. First, for any vertical, `max gain + max loss = spread width`, whether it is a debit or a credit. A 10-wide spread bought for 2.50 can make 7.50 and lose 2.50. Second, a bull call spread and a bull put spread on the same strikes have the same expiry payoff shape (put-call parity ties them together); they differ only in when cash changes hands and in early-assignment and margin treatment. Choosing between them is a question of which legs are more liquid and where you want the capital tied up.

The Greeks follow from the structure. A long option has positive vega and negative theta, so it wants a fast move and rising IV. A vertical debit spread has the two legs partially cancel: net vega is small and net theta is near zero at the start, which is why spreads suffer less from IV crush and from a slow grind. Credit spreads are short vega and short theta-positive: they profit from time passing and from IV falling, but carry negative gamma, so the loss accelerates as the short strike is breached.

| Structure | Cash flow | Max gain | Max loss | Breakeven | Vega / theta | Best IV |
|---|---|---|---|---|---|---|
| Long call | Debit | Unlimited | Premium | `K + premium` | +vega / -theta | Low |
| Long put | Debit | `K - premium` | Premium | `K - premium` | +vega / -theta | Low |
| Bull call spread | Debit | Width - debit | Debit | `K1 + debit` | Small +vega | Low to moderate |
| Bear put spread | Debit | Width - debit | Debit | `K2 - debit` | Small +vega | Low to moderate |
| Bull put spread | Credit | Credit | Width - credit | `K2 - credit` | -vega / +theta | High |
| Bear call spread | Credit | Credit | Width - credit | `K1 + credit` | -vega / +theta | High |

**Strike and expiry selection.** Delta is the practical dial. A 30-delta call is cheap and levered but needs a large move; a 70-delta call is mostly intrinsic and behaves like a discounted share. Roughly: 25 to 35 delta for aggressive leverage, 35 to 45 delta as a balance, 60 to 75 delta for stock replacement with limited theta. For a debit spread, the aggressive version buys the 50-delta and sells the 30-delta; the conservative version buys 40-delta and sells 20-delta, accepting a smaller maximum payoff for a higher chance of a partial win. A reasonable spread pays about 30 to 40 percent of its width as debit; paying 60 percent of width leaves a reward-to-risk below 1:1.5 and means the market already prices a high chance of the move.

For expiry, buy more time than the thesis needs. A one to two week catalyst warrants 2 to 4 weeks of expiry; a one-month view, 45 to 60 DTE; a two to three month view, 60 to 90 DTE; a six-month view, 90 to 180 DTE or LEAPS. The rule of thumb is 1.5 times the expected time to the move, because the options market charges linearly for extra time while a delayed catalyst costs you everything.

## 3. Worked Numerical / Trace Example

Stock at \$100, 30 DTE. Compare a long 100 call at \$4.00 with a 100/110 bull call spread (buy the 100 call at \$4.00, sell the 110 call at \$1.50).

The spread debit is 4.00 - 1.50 = \$2.50, or \$250 per contract (multiplier 100). Maximum loss is therefore \$250. Maximum gain is (110 - 100) - 2.50 = \$7.50, or \$750 per contract, reached at any expiry price of \$110 or higher. Breakeven is 100 + 2.50 = \$102.50. The long call alone has breakeven 100 + 4.00 = \$104.00, a maximum loss of \$400 per contract, and no cap.

| Expiry price | Long 100 call | Bull call spread | Better |
|---|---|---|---|
| 90 | -4.00 (-\$400) | -2.50 (-\$250) | Spread |
| 100 | -4.00 (-\$400) | -2.50 (-\$250) | Spread |
| 102.50 | -1.50 | 0.00 | Spread |
| 108 | +4.00 (+\$400) | +5.50 (+\$550) | Spread |
| 110 | +6.00 (+\$600) | +7.50 (+\$750) | Spread |
| 111.50 | +7.50 | +7.50 | Tie |
| 115 | +11.00 (+\$1,100) | +7.50 (+\$750) | Long call |

The crossover is where the call's uncapped profit catches the spread's cap: S - 104 = 7.50, so S = \$111.50. If you believe the stock will rarely exceed that level by expiry, the spread dominates everywhere below it while risking \$150 less. If you think a gap to \$120 is plausible, the spread has given away the very scenario you wanted.

Now the single-option examples at the same scale. Buy the 105 call at \$2.00 (30 DTE): breakeven \$107.00, max loss \$2.00 or \$200 per contract. At \$110 the profit is (110 - 105) - 2.00 = \$3.00 or \$300; at \$104 the call expires worthless and you lose the \$200. Buy the 95 put at \$2.00: breakeven \$93.00, max loss \$200; at \$88 the profit is (95 - 88) - 2.00 = \$5.00 or \$500; at \$97 the put expires worthless. The theoretical best case for the put is the stock going to zero: 95 - 2.00 = \$93.00, or \$9,300 per contract.

Credit spreads on the same stock. Bull put spread: sell the 95 put at \$2.50 and buy the 90 put at \$0.80 for a credit of \$1.70 (\$170). Maximum gain is \$170; maximum loss is (95 - 90) - 1.70 = \$3.30 (\$330); breakeven is 95 - 1.70 = \$93.30. Return on risk is 1.70 / 3.30 = 51.5 percent. Bear call spread: sell the 105 call at \$2.00, buy the 110 call at \$0.60 for \$1.40 (\$140). Max gain \$140; max loss (110 - 105) - 1.40 = \$3.60 (\$360); breakeven 105 + 1.40 = \$106.40. Bear put spread: buy the 100 put at \$4.00, sell the 90 put at \$1.50 for a \$2.50 debit; max gain \$7.50 (\$750), max loss \$250, breakeven \$97.50.

Long stock versus long call, for sizing context: 100 shares cost \$10,000 and lose up to \$10,000; the 100 call costs \$400 and loses at most \$400, with roughly 5 to 20 times the leverage depending on strike, but pays no dividends and decays daily.

## 4. Minimal Code / Config / Execution Pattern

```python
import numpy as np

MULT = 100  # shares per contract

def payoff(S, legs):
    """Per-share P&L at expiry. legs: (kind, strike, premium, qty);
    kind 'C' or 'P' or 'S' (stock, strike = entry price); qty +1 long, -1 short."""
    S = np.asarray(S, dtype=float)
    total = np.zeros_like(S)
    for kind, k, prem, qty in legs:
        if kind == "C":
            val = np.maximum(S - k, 0.0) - prem
        elif kind == "P":
            val = np.maximum(k - S, 0.0) - prem
        else:
            val = S - k
        total += qty * val
    return total

def summarize(legs, lo=0.0, hi=300.0, step=0.01):
    """Max gain, max loss and breakevens on a grid. Unlimited sides show the grid edge."""
    S = np.arange(lo, hi + step, step)
    pnl = payoff(S, legs)
    sign = np.sign(np.round(pnl, 8))
    idx = np.where(sign[:-1] * sign[1:] < 0)[0]
    be = [round(float(S[i] - pnl[i] * step / (pnl[i + 1] - pnl[i])), 2) for i in idx]
    return float(pnl.max()), float(pnl.min()), be

bull_call = [("C", 100, 4.00, 1), ("C", 110, 1.50, -1)]
bull_put = [("P", 95, 2.50, -1), ("P", 90, 0.80, 1)]
bear_call = [("C", 105, 2.00, -1), ("C", 110, 0.60, 1)]

for name, legs in [("bull call", bull_call), ("bull put", bull_put), ("bear call", bear_call)]:
    mx, mn, be = summarize(legs, 0, 200)
    print(name, "max", mx * MULT, "min", mn * MULT, "breakeven", be)
# bull call max 750.0 min -250.0 breakeven [102.5]
# bull put  max 170.0 min -330.0 breakeven [93.3]
# bear call max 140.0 min -360.0 breakeven [106.4]
```

The function works for any combination of legs, so the same code verifies every structure in this module before you place the order. Always read the numbers back against your hand calculation; a sign error on a short leg is the commonest mistake.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Too little time | Stock reaches target a week after expiry | 30-day option bought for a 6-week thesis | Buy 1.5x the expected time; prefer 45 to 90 DTE |
| IV crush | Right direction, option still loses | Bought a call into earnings at elevated IV | Use a debit spread or buy when IV rank is low |
| Too far OTM | Option expires worthless in a rising market | Needs an unrealistic move, delta under 0.15 | Use 30 to 45 delta or a spread |
| No exit plan | Holding to zero, 100 percent loss | Treating the premium as a "free" bet | Cut at 50 percent of premium or on a close beyond the technical level |
| Credit spread gap | Loss near full width overnight | Short strike breached with no stop and negative gamma | Close at 2x credit cost-to-close, size by max loss |
| Expiry concentration | Several trades fail together | All positions in the same month | Stagger expiries and underlyings |

**What breaks first in practice:** timing, not direction. Most losing long-option trades are right about where the stock ends up but wrong about when, and theta does not wait. A spread helps because it halves theta, but it does not fix a thesis with no catalyst date. Credit spreads fail differently: they win most of the time for small amounts and lose a full width occasionally, so the edge disappears if you size by credit instead of max loss.

## 6. Interview Angles

### [Easy] A trader says a 40-delta call and a 70-delta call are "the same bet". Explain the difference.
The 40-delta call is mostly time value: it costs less, has higher percentage leverage, and decays faster as a share of its price, but it needs a larger move to break even. The 70-delta call is mostly intrinsic, behaves like discounted stock, and has lower theta relative to its price. Choose by how confident you are in the size and speed of the move.

**Cross-questions to expect:** Which has more gamma? What happens to each if IV drops 10 points? How does delta change as expiry nears?

**Trap:** Saying delta is exactly the probability of finishing in the money. It is a risk-neutral approximation, and it is not equal to the real-world probability.

### [Medium] Why would you choose a bull call spread over a long call before earnings?
Elevated pre-earnings IV inflates the long call's price. After the report IV collapses, so even a correct directional move can lose money on vega. The short leg of a spread is short vega, which offsets much of that loss and also cuts the cost. The price is a capped payoff, so choose the spread when the expected move is moderate and the long call only when you expect a tail move.

**Cross-questions to expect:** At what price do the two payoffs cross? What if you choose a bull put spread instead? How does skew change which is cheaper?

**Trap:** Forgetting that you also capped the upside: when the stock gaps far past the short strike, the spread earns the same as a stock move to that strike.

### [Hard] Quantitative: stock at 100, you sell a 95/90 bull put spread for 1.70 and risk 1% of a \$50,000 account. How many contracts, and what is the P&L if the stock closes at 92 at expiry?
Risk per contract is 3.30 x 100 = \$330. One percent of \$50,000 is \$500, so floor(500 / 330) = 1 contract. At 92, the short 95 put is worth 3.00 and the 90 put expires worthless, so the spread P&L per share is 1.70 - 3.00 = -1.30, or -\$130 per contract. Breakeven is \$93.30, so a close at 92 is a loss but well short of the \$330 maximum.

**Cross-questions to expect:** What if the short put is assigned early? What is the return on risk? Where would you stop out and why?

**Trap:** Sizing by the \$170 credit instead of the \$330 max loss, which understates risk by half.

## 7. Takeaways & Connections

- Directional options trade direction, magnitude, and timing together; being right on direction alone is not enough.
- Every vertical has `max gain + max loss = width`; compute both before entry.
- Debit spreads cut cost and IV risk by giving up the tail; the crossover price with the long option tells you what you gave up.
- Use delta to pick strikes and 1.5x the thesis horizon to pick expiry.
- Size by maximum loss, never by premium or credit.

**Connections:** [Calls and Puts](01-calls-and-puts.md), [Delta and Gamma](03-delta-and-gamma.md), [Theta and Vega](04-theta-and-vega.md), [Income and Neutral Strategies](08-income-and-neutral-strategies.md), [Options with Technical Analysis](12-options-with-technical-analysis.md), [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md), [Module README](README.md).
