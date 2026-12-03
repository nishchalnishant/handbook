---
module: "Trading / Options"
topic: "Income and Neutral Option Strategies"
subtopic: "Covered call, cash-secured put, wheel, iron condor, iron butterfly, management rules"
prerequisites: ["07-directional-strategies.md"]
difficulty: "intermediate"
tags: ["options", "covered-call", "cash-secured-put", "wheel", "iron-condor", "iron-butterfly", "theta", "premium-selling"]
status: "unread"
---

# Income and Neutral Option Strategies

```mermaid
flowchart LR
    A["Sell premium"] --> B{"Own the stock?"}
    B -->|"Yes"| C["Covered call"]
    B -->|"No, would buy"| D["Cash-secured put"]
    B -->|"No, range view"| E{"Where is the range?"}
    E -->|"Wide, lower credit"| F["Iron condor"]
    E -->|"Tight pin"| G["Iron butterfly"]
    C --> H["Called away: sell stock"]
    D --> I["Assigned: own stock"]
    I --> C
    H --> D
```

## 1. The Problem & Intuition

A stock you own pays no rent between dividends. A stock you want to buy sits above your price and gives you nothing for waiting. A market that goes sideways punishes directional traders but rewards anyone who sells time. Options let you monetize all three situations by selling premium: you take cash today in exchange for an obligation that costs you only if the stock moves far enough.

The catch is that the premium is not free money. Implied volatility is on average slightly higher than the volatility the stock realizes, which is the long-run edge sellers harvest, but the return profile is a small, frequent gain and a rare, large loss. The structure you choose decides how large the large loss can be. A covered call and a cash-secured put cap the gain and keep a stock-sized downside; a short strangle gives unbounded loss; an iron condor or butterfly caps both ends by buying wings. This lesson builds the income family in order of increasing structure and then gives the numerical rules (entry DTE, profit target, stop, management date) that keep a premium seller alive.

Income strategies work best when implied volatility is rich relative to its history. As a rule of thumb, IV rank above 50 percent is ideal, 30 to 50 percent is workable with tighter, defined-risk structures, and below 30 percent the credit rarely compensates for the risk.

## 2. First-Principles Mechanics

Premium sellers are short gamma and long theta. Each day that passes without a large move transfers a slice of the option's time value to the seller; a large move one way forces the seller to participate in the loss at an accelerating rate. Time value decays roughly with the square root of time, so the steepest percentage decay comes in the last 30 to 45 days. That is why the standard entry window is 30 to 45 DTE: you capture the fast portion of the decay curve while retaining enough premium to be paid for the risk.

**Covered call.** Long 100 shares at cost `C`, short one call with strike `K` and premium `p`. Max gain is `(K - C) + p`, reached at any price at or above `K` (shares are called away). Breakeven is `C - p`. Max loss is `C - p` per share, if the stock goes to zero. The call turns the stock's linear payoff into a capped one in exchange for `p`. Annualized yield is `(p / S) x (365 / DTE)`.

**Cash-secured put.** Short one put with strike `K` and premium `p`, with cash `K x 100` reserved. Max gain is `p`; breakeven is `K - p`; max loss is `K - p` per share. If assigned your cost basis is `K - p`. It is economically the same payoff as the covered call (put-call parity), but you enter it when you hold cash and want to buy rather than when you hold stock.

**Wheel.** Cycle between the two: sell cash-secured puts until assigned, then sell covered calls at or above cost basis until called away, then return to puts. It generates continuous income but requires full capital for the stock and keeps full downside exposure to the underlying.

**Credit spreads** are the defined-risk building blocks (full mechanics in [Directional Strategies](07-directional-strategies.md)): a bull put spread's max loss is width minus credit with breakeven `short put - credit`; a bear call spread's is width minus credit with breakeven `short call + credit`.

**Iron condor.** Short a bull put spread and a bear call spread on the same expiry, four strikes `Kp_long < Kp_short < Kc_short < Kc_long`. Credit `cr` is the sum of the two spread credits. Max gain is `cr`, kept if the stock finishes between the short strikes. Max loss is the wider wing width minus `cr`; only one wing can be breached at expiry so the two wings do not add. Breakevens are `Kp_short - cr` and `Kc_short + cr`, which sit just outside the short strikes, not at them.

**Iron butterfly.** Short an ATM call and ATM put at the same strike `K`, long a call at `K + w` and a put at `K - w`. Credit is much larger than a condor's because ATM options carry the most time value; the profit zone is narrow: max gain `cr` only if the stock closes exactly at `K`, breakevens `K +/- cr`, max loss `w - cr`.

| Structure | View | Max gain | Max loss | Breakeven(s) | Capital |
|---|---|---|---|---|---|
| Covered call | Neutral to mildly bullish | `(K - C) + p` | `C - p` | `C - p` | Stock cost |
| Cash-secured put | Neutral to bullish | `p` | `K - p` | `K - p` | `K x 100` cash |
| Bull put spread | Neutral to bullish | Credit | Width - credit | Short put - credit | Width x 100 |
| Bear call spread | Neutral to bearish | Credit | Width - credit | Short call + credit | Width x 100 |
| Iron condor | Range | Credit | Wider width - credit | Short put - cr, short call + cr | Wider width x 100 |
| Iron butterfly | Pin | Credit | Width - credit | `K +/- cr` | Width x 100 |

## 3. Worked Numerical / Trace Example

**Covered call.** Buy 100 AAPL at \$170 (\$17,000). Sell the 175 call, 30 DTE, for \$2.00 (\$200). Max gain per share is (175 - 170) + 2.00 = \$7.00, or \$700. Breakeven is 170 - 2.00 = \$168.00. Max loss, if the stock went to zero, is \$168.00 per share or \$16,800. If AAPL closes at \$165, the stock loses \$5 but the premium gives back \$2, so the net is -\$3.00 (-\$300), which beats owning the stock alone by exactly the premium. Annualized yield from the premium is (2 / 170) x (365 / 30) = 14.3 percent. Closing at 50 percent profit means buying the call back at \$1.00.

**Cash-secured put.** Stock at \$50. Sell the 47 put for \$1.00 (\$100) and reserve \$4,700. Max gain \$100. Breakeven \$46.00; if assigned, cost basis is 47 - 1 = \$46.00. Max loss is \$46.00 per share (\$4,600). Return on reserved cash for 30 days is 1 / 47 = 2.13 percent, or about 25.9 percent annualized if never assigned and repeated, which is the headline figure; it is a gross yield and is wiped out by a single drawdown deeper than the accumulated premium.

**Iron condor.** Stock at \$100. Sell the 90 put at \$2.50 and buy the 85 put at \$1.30 (credit \$1.20); sell the 110 call at \$1.80 and buy the 115 call at \$0.90 (credit \$0.90). Total credit is \$2.10 (\$210). Wing width is 5, so max loss is 5.00 - 2.10 = \$2.90 (\$290) on either side. Breakevens are 90 - 2.10 = \$87.90 and 110 + 2.10 = \$112.10. Max gain \$210 at any close from \$90 to \$110. Return on risk is 2.10 / 2.90 = 72.4 percent. The 50 percent profit target means buying the condor back at \$1.05, a \$105 gain per contract.

**Iron butterfly.** Stock at \$100. Sell the 100 call at \$2.90 and the 100 put at \$2.80 (\$5.70), buy the 105 call at \$1.30 and the 95 put at \$1.40 (\$2.70). Credit \$3.00 (\$300). Max loss 5.00 - 3.00 = \$2.00 (\$200). Breakevens \$97.00 and \$103.00. Max gain \$300 only if the stock pins at exactly \$100; at \$101 the call side costs \$1.00 and the profit is \$2.00.

**Stop-loss arithmetic.** The management rule "close when the cost to close equals 2x the credit" means a loss of 1x the credit. On the condor that is a buyback at \$4.20, a loss of \$2.10 (\$210), still below the \$290 max loss. For a credit spread whose max loss is smaller than twice the credit, a 2x-credit loss cap is meaningless because it would exceed the cap you already have; use a fraction of width instead.

**Roll example.** You hold a 95/90 bull put spread opened for \$1.50 (max loss 3.50, breakeven \$93.50). With 21 DTE left the stock is at \$96 and the spread costs \$2.40 to close. Rolling out means buying it back at \$2.40 and selling the next-month 95/90 spread for \$3.00, a net credit of \$0.60. Total credit collected is now 1.50 - 2.40 + 3.00 = \$2.10, so the new max loss is 5.00 - 2.10 = \$2.90 and breakeven is 95 - 2.10 = \$92.90. Rolling for a credit improved both numbers; rolling for a debit would have raised the max loss above \$3.50 and the risk with it.

## 4. Minimal Code / Config / Execution Pattern

```python
import numpy as np

MULT = 100

def payoff(S, legs):
    """Per-share P&L at expiry. legs: (kind, strike, premium, qty); kind C, P or S (stock, strike = cost)."""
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

covered_call = [("S", 170, 0, 1), ("C", 175, 2.00, -1)]
cash_secured_put = [("P", 47, 1.00, -1)]
iron_condor = [("P", 90, 2.50, -1), ("P", 85, 1.30, 1), ("C", 110, 1.80, -1), ("C", 115, 0.90, 1)]
iron_fly = [("C", 100, 2.90, -1), ("P", 100, 2.80, -1), ("C", 105, 1.30, 1), ("P", 95, 1.40, 1)]

grid = np.array([60.0, 87.90, 90.0, 100.0, 110.0, 112.10, 140.0])
print(np.round(payoff(grid, iron_condor) * MULT, 2))
# [-290.   0.  210.  210.  210.   0. -290.]
print(round(float(payoff(165, covered_call)) * MULT, 2))   # -300.0 at 165
print(round(float(payoff(46, cash_secured_put)) * MULT, 2))  # 0.0 breakeven

def annualized_yield(premium, price, dte):
    return premium / price * 365 / dte

print(round(annualized_yield(2.0, 170, 30) * 100, 1))  # 14.3
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Capped upside | Stock rallies 20 percent, account lags | Sold calls on a stock you wanted to hold | Sell calls only where you would be content selling at the strike |
| Stock-sized drawdown | Premium looks tiny against a 15 percent fall | Covered call and CSP keep full downside | Choose names you want to own; size to stock risk, not premium |
| Selling low IV | Credit barely covers the risk | IV rank under 30 percent | Skip, or use a debit structure |
| Gamma blowup | Condor goes from +\$100 to -\$250 in two days | Held through the final week | Close or roll at 21 DTE; take profit at 50 percent |
| Event gap | One side loses full width overnight | Held a condor through earnings | Close before the event, or size at half |
| Rolling losers for debit | Risk grows each cycle | Using rolls to avoid taking a loss | Roll only for a net credit; otherwise close |

**What breaks first in practice:** discipline about management. The win rate on 25 to 30 delta premium sales is high, so traders increase size, stop closing at 50 percent, and hold to expiry for the last few cents. One gap then returns months of premium. The fix is mechanical: fixed size by max loss, fixed profit target, fixed management date.

## 6. Interview Angles

### [Easy] What is the maximum loss on a covered call, and why is it not "limited"?
The maximum loss is the stock falling to zero minus the premium received, so cost basis minus premium per share. The short call only offsets the first few dollars of the decline. It is not meaningfully limited; it is a stock position with a small cushion and a capped upside.

**Cross-questions to expect:** How does a covered call compare to a cash-secured put? What happens at a dividend? When would you roll up and out?

**Trap:** Calling the covered call a "safe" strategy. It reduces volatility slightly, not risk of large loss.

### [Medium] Your iron condor is at 21 DTE and the stock is near the short call. What do you do?
The position is short gamma near the strike with large delta risk. The options are to close the threatened call spread and hold the put side, to roll the call side out and up for a net credit, or to close the whole trade. Roll only if the new credit lowers max loss; never pay a debit to extend. If the loss has reached the stop (for example, cost to close equal to 2x the original credit), close.

**Cross-questions to expect:** Why 21 DTE? How is the stop defined if max loss is less than 2x credit? What if IV just spiked?

**Trap:** Adding another spread to "average down", which compounds short gamma.

### [Hard] Quantitative: stock at 100, you sell the 100/105 iron butterfly for \$3.00. What are the breakevens, what is the return on risk, and how does it compare to the 90/85/110/115 condor for \$2.10?
Butterfly: breakevens 100 +/- 3.00 = \$97.00 and \$103.00; max loss 5.00 - 3.00 = \$2.00; return on risk 3.00 / 2.00 = 150 percent. Condor: breakevens \$87.90 and \$112.10; max loss \$2.90; return on risk 72.4 percent. The butterfly pays more per dollar of risk but wins only if the stock stays within +/- \$3.00 of 100; the condor survives a +/- \$10 range. Probability of profit for the butterfly is far lower; the better risk-reward comes with a narrower zone.

**Cross-questions to expect:** What is the probability each breakeven is breached given IV? What if the butterfly credit were \$3.60? When would you use the butterfly?

**Trap:** Comparing return on risk without comparing probability of profit.

## 7. Takeaways & Connections

- Selling premium means short gamma, long theta, and a payoff of small frequent gains against rare large losses.
- Covered calls and cash-secured puts keep stock-sized downside; only spreads and condors cap loss.
- Iron condor max loss is one wing width minus the total credit; breakevens sit outside the short strikes by the credit.
- Enter 30 to 45 DTE at IV rank above 50 percent, take profit at 50 percent, manage by 21 DTE, roll only for credit.
- Size by max loss, never by credit.

**Connections:** [Directional Strategies](07-directional-strategies.md), [Volatility Strategies](09-volatility-strategies.md), [Assignment and Expiration](11-assignment-and-expiration.md), [Theta and Vega](04-theta-and-vega.md), [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md), [Module README](README.md).
