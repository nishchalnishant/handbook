---
module: "Trading / Options"
topic: "Assignment and Expiration"
subtopic: "Early assignment, dividend and interest rules, pin risk, expiration-week gamma, rolling, management rules, spread assignment"
prerequisites: ["10-hedging-strategies.md"]
difficulty: "intermediate"
tags: ["options", "assignment", "expiration", "pin-risk", "rolling", "gamma", "dividends", "management"]
status: "unread"
---

# Assignment and Expiration

```mermaid
flowchart TD
    A["Short option approaching expiry"] --> B{"Profit target hit?"}
    B -->|"Yes (50% of credit)"| C["Close now"]
    B -->|"No"| D{"At 21 DTE or tested?"}
    D -->|"Not tested"| E["Hold, reassess weekly"]
    D -->|"Tested or breached"| F{"Roll for net credit?"}
    F -->|"Yes"| G["Roll out (and away)"]
    F -->|"No"| H["Close and take the loss"]
    A --> I["Final 5 DTE: close, do not gamble on pin"]
```

## 1. The Problem & Intuition

Selling an option sounds like collecting rent, until the day you wake up with 100 shares you never intended to own, or with no shares you thought you had. Every short option contains a right that someone else controls. The holder of an American-style option can exercise on any trading day; the Options Clearing Corporation (OCC) randomly assigns that exercise to a clearing member who is short the same contract, and the broker then allocates it to one of its short customers. You do not choose the timing and you learn about it overnight.

The second problem is time. A short option that was a gentle theta earner at 45 DTE becomes a different instrument in its last week: a tiny change in the stock produces a huge change in delta, the remaining premium is a few cents, and the one outcome you cannot model (the stock closing within a few cents of your strike) leaves you not knowing whether you own stock on Monday morning. This lesson turns those two facts into rules: know when early assignment is rational, know what the final week does to risk, and have a rolling and exit discipline that is decided before the position goes wrong.

## 2. First-Principles Mechanics

**What assignment is.** The long holder exercises. A short call must deliver 100 shares at the strike; a short put must buy 100 shares at the strike. The OCC processes exercise notices after the close and your broker notifies you overnight. For European options (cash-settled index options such as SPX) there is no early exercise at all, which is why index spreads are free of this risk. Equity and ETF options are American.

**Early exercise is a value comparison.** Exercising throws away the option's extrinsic value, so a rational holder exercises only when something offsets that loss.

- **Calls and dividends.** Exercise the day before the ex-dividend date is rational when the dividend exceeds the call's extrinsic value (time value, including the interest saved on deferring payment of the strike). Deep ITM calls near ex-dividend with only a few days left have near-zero extrinsic value and are at risk. Calls with a lot of time left are rarely exercised early because the holder forfeits too much extrinsic.
- **Puts and interest.** A deep ITM put holder gives up extrinsic value but receives the strike in cash now. Exercise becomes rational when the interest earned on the strike over the remaining life exceeds the extrinsic value. A European put priced by Black-Scholes sits below intrinsic by about the carry on the strike; when that happens the American put is worth exercising. Higher rates and deeper ITM make it more likely.

**Rule of thumb.** Look at the extrinsic value (option price - intrinsic). If extrinsic is below the dividend (calls) or below the interest on the strike (puts), assume assignment is possible tonight.

**Exercise by exception and pin risk.** OCC automatically exercises any equity option that is at least \$0.01 in the money at expiration unless the holder opts out. A stock that closes within pennies of your strike is a coin flip: holders can decide to exercise or not, and a stock that closes at \$100.02 on Friday may trade at \$98 after hours. Short \$100 calls assigned automatically leave you short stock unhedged for the weekend while the counterparty makes their decision after the close. That uncertainty is pin risk.

**Expiration-week gamma.** For an ATM option, gamma is about `phi(d1) / (S x sigma x sqrt(T))`, so it grows as `1 / sqrt(T)`. At 25 percent IV on a \$100 stock, ATM gamma is about 0.045 at 45 DTE, 0.066 at 21 DTE, 0.115 at 7 DTE, 0.216 at 2 DTE and 0.305 at 1 DTE: about 6.7 times the 45-day figure. Theta per day goes from 4 cents at 45 DTE to 22 cents at 2 DTE, while the premium left shrinks to a few dollars. You are risking larger delta swings for smaller and smaller rewards, which is why management rules say get out before the final week.

**Rolling.** Roll = close the current option and open another in one order. Roll out (same strike, later expiry), roll up (calls) or down (puts) away from the stock, roll up and out (both). The rule is to roll short options only for a net credit: a credit roll extends time and improves breakeven without raising max loss, while a debit roll raises capital at risk without improving the odds of recovery.

| Situation | Action | Reason |
|---|---|---|
| 50 percent of max profit reached | Close | Remaining reward small vs. risk and gamma |
| 21 DTE, not at target | Evaluate, close or roll | Gamma/theta ratio worsens |
| Short strike breached | Close the threatened side | Delta rising, losses accelerate |
| Earnings/FOMC before expiry | Close or defined-risk only | Gap and IV risk |
| Final 5 DTE | Close all short options | Pin and assignment risk |
| Short ITM call, ex-div tomorrow, extrinsic < dividend | Close or roll | Assignment likely tonight |

## 3. Worked Numerical / Trace Example

**Early assignment, dividend case.** Stock \$120, short the 100 call, ex-dividend tomorrow, 3 DTE, IV 25 percent. The call is worth about \$20.03: intrinsic \$20.00, extrinsic \$0.03. A \$0.50 dividend exceeds \$0.03, so the call holder gains \$0.47 per share by exercising tonight (\$47 per contract). Expect assignment: you deliver 100 shares at \$100 and miss the dividend. If instead there were 30 days left, extrinsic would be about \$0.34, which exceeds a \$0.30 dividend and early exercise would not pay.

**Early assignment, interest case.** Stock \$60, short the 100 put, 30 DTE, r = 4 percent. Intrinsic is \$40. The put is worth about \$39.67, below intrinsic by \$0.33. Interest on the \$100 strike for 30 days is 100 x 0.04 x 30/365 = \$0.33. The holder gains by exercising and earning the interest, so early assignment is likely. Setting r = 0 makes the gap vanish.

**After assignment.** Short put assigned at 95 with a \$1.80 premium received: you own 100 shares at an effective cost basis of 95 - 1.80 = \$93.20. Short call assigned with no shares: the broker shorts the stock for you; close the short or buy the shares at the open if that is not your intent.

**Spread assignment.** Bull put spread: short 95 put, long 90 put, credit \$1.50 (\$150). The stock closes at \$88. Short 95 put assigned: you buy 100 shares at \$95 (\$9,500). Exercise the long 90 put: you sell the same shares at \$90 (\$9,000). Net stock loss \$500, less the \$150 credit = \$350 loss, i.e. width 5.00 minus credit 1.50 = \$3.50. Spreads fully contain the loss, but only if the long leg is actually exercised; confirm your broker auto-exercises ITM longs or do it manually before the cutoff.

**Pin / partial assignment.** The same spread, stock closes at \$94.90. The 95 put is ITM so you are assigned 100 shares at \$95; the 90 put is OTM and expires. You hold 100 shares worth \$94.90 with the weekend gap risk fully on you: spread risk has become naked stock risk until you sell on Monday.

**Roll for credit.** Short 95/90 put credit spread, original credit \$1.50, stock now \$96 with 21 DTE and the spread priced at \$2.40 (unrealized -\$0.90). Close at \$2.40, then sell next month's 95/90 spread for \$3.00 (prices illustrative): net credit \$0.60. Total credit \$2.10, new max loss 5.00 - 2.10 = \$2.90, new breakeven 95 - 2.10 = \$92.90, against the original \$3.50 and \$93.50. The source's \$0.80 net credit and \$2.70 max loss mixed inconsistent prices; the figures here follow the stated close and sell prices.

**2x loss rule.** If you sold a spread for \$2.00 and your loss limit is 2x credit, you exit when the spread costs \$6.00 to buy back (loss \$4.00), not at a \$6.00 loss. This is the common reading; the source phrase "a \$2.00 credit turning into a \$6.00 loss" confuses buyback price with loss.

## 4. Minimal Code / Config / Execution Pattern

```python
import math

def early_exercise_risk(kind, spot, strike, price, days, dividend=0.0, rate=0.04):
    """Rough flag: True if exercising early beats holding (per share)."""
    intrinsic = max(spot - strike, 0.0) if kind == "C" else max(strike - spot, 0.0)
    extrinsic = price - intrinsic
    if kind == "C":
        return dividend > extrinsic
    carry = strike * rate * days / 365
    return carry > extrinsic

print(early_exercise_risk("C", 120, 100, 20.03, 3, dividend=0.50))   # True
print(early_exercise_risk("C", 120, 100, 20.34, 30, dividend=0.30))  # False
print(early_exercise_risk("P", 60, 100, 39.67, 30))                  # True

def atm_gamma(S, sigma, dte, r=0.04):
    T = dte / 365
    d1 = ((r + sigma ** 2 / 2) * T) / (sigma * math.sqrt(T))
    phi = math.exp(-d1 ** 2 / 2) / math.sqrt(2 * math.pi)
    return phi / (S * sigma * math.sqrt(T))

for dte in (45, 21, 7, 2, 1):
    print(dte, round(atm_gamma(100, 0.25, dte), 3))   # 0.045 0.066 0.115 0.216 0.305

def roll_summary(orig_credit, close_cost, new_credit, width):
    net = new_credit - close_cost
    total = orig_credit + net
    return round(net, 2), round(total, 2), round(width - total, 2)

print(roll_summary(1.50, 2.40, 3.00, 5.00))          # (0.6, 2.1, 2.9)

def should_close(credit, current_cost, dte):
    pnl_frac = (credit - current_cost) / credit
    if pnl_frac >= 0.50:
        return "close: 50 percent target"
    if current_cost >= 3 * credit:
        return "close: 2x loss limit"
    if dte <= 21:
        return "evaluate: 21 DTE"
    return "hold"

print(should_close(2.00, 1.00, 30))                  # close: 50 percent target
print(should_close(2.00, 6.00, 30))                  # close: 2x loss limit
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Surprise ITM call assignment | Short stock position and lost dividend overnight | ITM call near ex-date with extrinsic < dividend | Check ex-dates; close or roll before the day before ex-div |
| Early put assignment | Cash debited, stock received | Deep ITM put with extrinsic < carry on strike | Close or roll deep ITM puts early |
| Unexercised long leg | Naked short stock after assignment of the short leg | Broker did not auto-exercise a spread's long leg | Confirm policy; submit exercise before cutoff |
| Pin at the strike | Unknown weekend position | Stock closes within pennies of short strike | Close all short strikes near the money before expiry |
| Debit rolls | Position keeps growing | Paying to extend a losing short | Roll only for credit; otherwise close |
| Forgotten penny short | 100 shares appear on Monday | OCC auto-exercises \$0.01 ITM | Close every short intentionally, even at \$0.05 |
| Gamma blow-up | Delta flips 30 points on a 1 percent move | Holding a short ATM into the last 2 DTE | Exit by 21 DTE or 5 DTE for managed positions |

**What breaks first in practice:** the manual steps. The model is simple, but the losses come from a forgotten position, a missed ex-dividend date, or a long leg that was not exercised. Put the expiry dates, ex-dividend dates and the 21 DTE and 5 DTE checkpoints in a calendar the day you open the trade.

## 6. Interview Angles

### [Easy] Your short call is deep ITM and the stock goes ex-dividend tomorrow. What is the risk and what do you do?
The call holder may exercise tonight to capture the dividend if the dividend exceeds the call's extrinsic value. You would deliver shares (or be short stock) and lose the dividend. Close the call or roll it up and out for credit before the ex-date.

**Cross-questions to expect:** How do you know if early exercise is rational? Does this affect index options? What if you own the shares?

**Trap:** Thinking assignment risk is purely expiry-day risk.

### [Medium] You are short a 95/90 put spread and the stock closes at \$94.90 on expiration Friday. What happens?
The 95 put is \$0.10 ITM, so it is automatically exercised and you are assigned 100 shares at \$95. The 90 put expires worthless. The spread's protection is gone: you hold stock with weekend gap risk. Prevent it by closing the spread before the close, or by managing at 21 DTE.

**Cross-questions to expect:** What if the stock closed at \$95.00? What if both legs were ITM? How would you handle it Monday?

**Trap:** Assuming a spread is always capped; it is only capped while both legs remain.

### [Hard] Quantitative: you sold a 95/90 put spread for \$1.50, it is now \$2.40, stock \$96, 21 DTE. Evaluate closing vs rolling out to next month's 95/90 spread for \$3.00.
Closing realizes -\$0.90 (-\$90). Rolling: pay \$2.40, collect \$3.00, net credit \$0.60; total credit becomes \$2.10, max loss 5 - 2.10 = \$2.90 per share (\$290), breakeven 95 - 2.10 = \$92.90. Versus the original max loss 3.50 and breakeven 93.50, the roll improves both and adds a month, but you stay exposed through another full cycle with the stock still near the short strike.

**Cross-questions to expect:** What if the roll gave a \$0.20 debit? Does the 2x loss rule trigger? How does margin change?

**Trap:** Quoting the original max loss; after the roll, cumulative credit changes both max loss and breakeven, so recompute them from total credit.

## 7. Takeaways & Connections

- Assignment is the holder's choice and you learn it overnight; American equity options can be exercised any day, European index options only at expiry.
- Early exercise is rational only when extrinsic is below the dividend (calls) or the interest carry on the strike (puts).
- Gamma rises with `1 / sqrt(T)`: ATM gamma at 1 DTE is about 6.7 times its 45 DTE value while the premium left is a few cents.
- Roll only for credit and recompute max loss and breakeven from the new structure.
- Take 50 percent profits, review at 21 DTE, and close every short before the final week.
- Confirm that your broker exercises long legs of spreads; a spread is only defined risk while both legs are live.

**Connections:** [Delta and Gamma](03-delta-and-gamma.md), [Theta and Vega](04-theta-and-vega.md), [Income and Neutral Strategies](08-income-and-neutral-strategies.md), [Hedging Strategies](10-hedging-strategies.md), [Options with Technical Analysis](12-options-with-technical-analysis.md), [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md), [Module README](README.md).
