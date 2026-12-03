---
module: "Trading / Options"
topic: "Volatility Strategies"
subtopic: "Long and short straddles and strangles, calendar spreads, diagonals, IV crush, long-vol vs short-vol selection"
prerequisites: ["08-income-and-neutral-strategies.md"]
difficulty: "intermediate"
tags: ["options", "straddle", "strangle", "calendar-spread", "iv-crush", "vega", "gamma", "earnings"]
status: "unread"
---

# Volatility Strategies

```mermaid
flowchart TD
    A["Compare IV to expected realized vol"] --> B{"IV cheap or rich?"}
    B -->|"Cheap (IV rank < 30%)"| C["Long vol: straddle / strangle"]
    B -->|"Rich (IV rank > 50%)"| D["Short vol"]
    D --> E["Defined risk: iron condor / butterfly"]
    D --> F["Naked: short straddle / strangle"]
    B -->|"Term structure contango"| G["Calendar / diagonal"]
    C --> H["Exit before theta and IV crush win"]
```

## 1. The Problem & Intuition

Sometimes you do not know where a stock is going, only that it is about to move. Earnings, an FDA decision, a central bank meeting, a court ruling: the outcome is binary or fat-tailed and the direction is a coin flip. A directional option is the wrong tool because you are at least as likely to be wrong on the sign as right. Conversely, after the event passes and the market is quiet, you may see a stock that has traded in a \$5 range for two months while options still price a \$10 move. In both cases the thing you want to trade is not price but the size of the price move relative to what the options market charges for it.

Volatility strategies trade that gap. A long straddle or strangle pays when the stock moves more than the premium you paid; a short one pays when it moves less. The underlying question is always the same: is implied volatility (IV) higher or lower than the volatility the stock will actually realize before expiry? Selling is attractive when IV is rich and the event is behind you; buying is attractive when IV is cheap and a catalyst is ahead. The harder lesson is that even when you are right about the size of the move, the IV change after the event can erase the gain: this is IV crush, and it is the reason most naive earnings straddles lose money on average.

## 2. First-Principles Mechanics

The ATM straddle price approximately equals `0.8 x S x sigma x sqrt(T)`, where `sigma` is annualized IV and `T` is years to expiry. That is the market's expected absolute move to expiry, so the straddle price is a ready-made expected move. A one-standard-deviation move is about 1.25 times the straddle. A long straddle makes money if the realized move exceeds the straddle price at expiry (and sooner if gamma gains outrun theta).

**Long straddle** (long call and long put at strike `K`): debit `d = c + p`. Max loss `d` (at `S = K`). Max gain unlimited up, `K - d` down. Breakevens `K +/- d`. Greeks: delta near zero, long gamma, long vega, strongly negative theta.

**Long strangle** (long OTM call `Kc`, long OTM put `Kp`): debit `d`, breakevens `Kc + d` and `Kp - d`, max loss `d` anywhere between the strikes, max gain unlimited up and `Kp - d` down. It is cheaper than a straddle but the move required is larger and the loss region wider.

**Short straddle / short strangle** are the mirror images: credit `cr`, max gain `cr` (at `K` or between the strikes), breakevens at `K +/- cr` or `Kc + cr`, `Kp - cr`. Max loss is unlimited above and, below, `K - cr` for the straddle or `Kp - cr` for the strangle (stock to zero). Greeks: short gamma, short vega, positive theta. They require margin and are best viewed as the undefined-risk version of the iron butterfly and iron condor (see [Income and Neutral Strategies](08-income-and-neutral-strategies.md)).

**Theta is not linear.** An ATM option's value falls with `sqrt(T)`. For an option with 30 days left, value after 15 days is `sqrt(15/30) = 70.7` percent of the starting value, so only 29 percent decays in the first half and 71 percent in the second half. The first week of a 30-day straddle costs only 12.4 percent of its time value (`1 - sqrt(23/30)`); the final 7 days burn the remaining 48 percent. Long straddles bought too early pay a modest daily price but are then exposed to the steepest curve in the last two weeks.

**Calendar spread.** Sell a near-term option and buy a longer-dated option at the same strike. Debit `d = back - front`. The front option decays faster than the back (higher theta per unit time), so the spread has positive net theta, while the back month carries more vega, so net vega is positive. The profit is greatest if the stock sits at the strike at front expiry: the short leg expires worthless and the long leg retains time value. Payoff is a tent. Max loss is the debit (both legs lose value when the stock runs far from the strike). Max gain is not closed-form; it depends on the back-month's remaining value at front expiry and therefore on IV. Calendars like contango (back-month IV at or above front-month) and are damaged by backwardation, because you then buy relatively expensive near-term vol that you sold cheap.

**Diagonal and double calendar.** A diagonal buys the back month at one strike and sells the front month at another, adding a directional tilt (a poor man's covered call is a long deep ITM LEAPS against a short near-term OTM call). A double calendar places calendars at two strikes around spot, a time-based cousin of the iron condor.

| Structure | Cash flow | Max gain | Max loss | Breakeven(s) | Vega | Theta | Best IV |
|---|---|---|---|---|---|---|---|
| Long straddle | Debit | Unlimited | Debit | `K +/- debit` | Long | Negative | Low, pre-event |
| Long strangle | Debit | Unlimited | Debit | `Kc + d`, `Kp - d` | Long | Negative | Low |
| Short straddle | Credit | Credit | Unlimited | `K +/- credit` | Short | Positive | High, post-event |
| Short strangle | Credit | Credit | Unlimited | `Kc + cr`, `Kp - cr` | Short | Positive | High |
| Iron condor | Credit | Credit | Width - credit | Outside short strikes | Short | Positive | High |
| Calendar | Debit | Model-dependent tent | Debit | Roughly either side of strike | Long | Positive | Low / contango |

## 3. Worked Numerical / Trace Example

**Long straddle.** Stock at \$100, 30 DTE. Buy the 100 call at \$3.50 and the 100 put at \$3.00: debit \$6.50 (\$650). Breakevens \$106.50 and \$93.50. Max loss \$650 if the stock closes at exactly 100. At \$115 the profit is (115 - 100) - 6.50 = \$8.50 (\$850); at \$85 it is also \$8.50 (\$850). The straddle prices a 6.5 percent expected move; at IV of 25 percent the formula gives 0.8 x 100 x 0.25 x sqrt(30/365) = \$5.73, so a \$6.50 straddle implies IV of roughly 28 percent.

**Long strangle.** Buy the 105 call at \$2.00 and the 95 put at \$1.80: debit \$3.80 (\$380). Breakevens \$108.80 and \$91.20. At \$115 the profit is (115 - 105) - 3.80 = \$6.20 (\$620). Maximum loss \$380 for any close between 95 and 105. The strangle needs an 8.8 percent move to break even, against 6.5 percent for the straddle, but risks \$270 less.

**Short straddle.** Sell the same 100 call and put for \$6.50 credit (\$650). Max gain \$650 at 100. Breakevens \$93.50 and \$106.50. Downside max loss at \$0 is 100 - 6.50 = \$93.50 per share (\$9,350); upside is unlimited. At 25 percent IV, a 2-sigma 30-day move is about \$14.33, which costs 14.33 - 6.50 = \$7.83 per share (\$783), about 1.2x the credit; a 20 percent gap costs \$13.50 (\$1,350), 2.1x the credit. The tail, not the typical day, defines the risk.

**Short strangle.** Sell the 105 call at \$2.00 and 95 put at \$1.80 for \$3.80 (\$380). Breakevens \$108.80 and \$91.20; max gain \$380; loss unlimited up, \$91.20 per share down. The iron condor is the same structure with long wings added at a cost that reduces credit but caps loss.

**IV crush.** Stock at \$100, earnings after the close in 7 days, IV 60 percent. An ATM straddle costs about \$6.63 (\$663). The stock moves up 4 percent to \$104 and IV collapses to 30 percent with 6 days left. The straddle is worth about \$4.67: a loss of \$1.95 (\$195) even though the stock moved in the direction of a typical earnings move. To break even after the crush the stock would need to reach about \$106.39, a 6.4 percent move. The lesson: a pre-event straddle is a bet that the actual move exceeds the *event* move already priced into IV.

**Calendar spread.** Sell the 45-DTE ATM call at \$3.50 and buy the 90-DTE ATM call at \$5.50: debit \$2.00 (\$200), which is also the max loss. At front expiry, assume IV 25 percent. If the stock is at \$100, the short call expires worthless and the long call (45 DTE left) is worth about \$3.74, a gain of \$1.74 (\$174). At \$95 the net is -\$0.39, at \$105 it is -\$0.02, at \$110 it is -\$0.93; breakevens are roughly \$96 and \$105. If IV rises to 30 percent the pin profit becomes about \$2.44; if it falls to 20 percent it drops to \$1.05.

## 4. Minimal Code / Config / Execution Pattern

```python
import math
import numpy as np

MULT = 100

def payoff(S, legs):
    """legs: (kind, strike, premium, qty). qty +1 long, -1 short. Per-share expiry P&L."""
    S = np.asarray(S, dtype=float)
    total = np.zeros_like(S)
    for kind, k, prem, qty in legs:
        intrinsic = np.maximum(S - k, 0.0) if kind == "C" else np.maximum(k - S, 0.0)
        total += qty * (intrinsic - prem)
    return total

long_straddle = [("C", 100, 3.50, 1), ("P", 100, 3.00, 1)]
long_strangle = [("C", 105, 2.00, 1), ("P", 95, 1.80, 1)]
short_straddle = [("C", 100, 3.50, -1), ("P", 100, 3.00, -1)]

S = np.array([85.0, 93.5, 100.0, 106.5, 115.0])
print(np.round(payoff(S, long_straddle) * MULT, 2))   # [ 850.    0. -650.    0.  850.]
print(np.round(payoff(S, long_strangle) * MULT, 2))   # [ 620. -230. -380. -230.  620.]

def bs_call(S, K, T, sigma, r=0.04):
    N = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
    d1 = (math.log(S / K) + (r + sigma ** 2 / 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    return S * N(d1) - K * math.exp(-r * T) * N(d2)

def calendar_pnl(S, strike=100.0, debit=2.00, sigma=0.25, days_left=45):
    """P&L per share at front expiry: back-month value less short intrinsic less debit."""
    back = np.array([bs_call(s, strike, days_left / 365, sigma) for s in np.atleast_1d(S)])
    return back - np.maximum(np.atleast_1d(S) - strike, 0.0) - debit

print(np.round(calendar_pnl([95, 100, 105]), 2))   # [-0.39  1.74 -0.02]

def straddle_expected_move(S, iv, dte):
    return 0.8 * S * iv * math.sqrt(dte / 365)

print(round(straddle_expected_move(100, 0.25, 30), 2))  # 5.73
```

The strangle line shows the plateau: at 93.5 the put has 1.5 of intrinsic, so P&L is 1.50 - 3.80 = -2.30 per share (-\$230); only closes between 95 and 105 give the full -\$380.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| IV crush | Correct-sized move, straddle still loses | Paid inflated pre-event IV | Compare expected move to straddle price; use post-event structures or defined-risk spreads |
| Theta bleed | Straddle loses 40 percent with no event | Held for weeks with no catalyst | Hold only through the catalyst; exit within 1 to 2 days after |
| Naked tail loss | Single gap erases months of credit | Short straddle or strangle with unlimited risk | Use iron condor or butterfly; size by stress loss |
| Backwardation calendar | Calendar loses despite pinned stock | Front IV elevated, back IV lower | Enter in contango; avoid right before known events in the front month |
| Pin in short gamma | Delta swings near expiry | Gamma peaks in final days | Close at 21 DTE or 50 percent profit |
| Wrong vol regime | Short premium keeps losing as VIX climbs above 30 | Selling premium into a rising-vol regime | Use defined risk; reduce size when VIX is above 30 |

**What breaks first in practice:** the assumption that you can identify the right vol regime. Long vol is easy to start (low cost) and hard to hold (daily decay), while short vol is hard to start (margin) and easy to hold until a single gap. The structure that fails fastest is the pre-event long straddle after the event has passed without a sufficient move.

## 6. Interview Angles

### [Easy] A stock reports earnings tomorrow and the ATM straddle costs \$6.50 on a \$100 stock. What does that tell you?
It says the market prices an expected absolute move of about 6.5 percent. A long straddle profits only if the actual move exceeds that, and even then only if IV crush does not eat the gain. A one-sigma move is roughly 1.25 times the straddle, so about 8 percent.

**Cross-questions to expect:** Why is the straddle price roughly the expected absolute move? What if the stock moves exactly 6.5 percent? Which Greek hurts you most afterward?

**Trap:** Reading the straddle as the one-standard-deviation move.

### [Medium] Compare a short strangle and an iron condor with the same short strikes.
Same profit zone and similar theta. The strangle collects more credit but has unlimited upside loss and stock-to-zero downside loss; the condor pays for long wings, which caps max loss at width minus credit and cuts margin. The condor is almost always the right choice for a trader who needs to survive one gap.

**Cross-questions to expect:** What are the breakevens of each? What does margin look like? When might you run a strangle?

**Trap:** Quoting only the higher premium and calling the strangle "better".

### [Hard] Quantitative: you buy a 7-day straddle at \$6.63 with IV 60 percent. After earnings IV is 30 percent with 6 days left. What move do you need to break even?
Re-price the straddle at 30 percent IV and 6 DTE: ATM value about \$3.07. At \$104 it is about \$4.67 (loss \$1.95); at \$106.39 it returns to \$6.63. So you need roughly a 6.4 percent move, nearly the whole straddle price, in a window where the market already told you to expect that move. The gain must come from intrinsic value, since most of the extrinsic portion is gone.

**Cross-questions to expect:** What if IV only drops to 45 percent? How does vega change as expiry approaches? Would you rather own the strangle?

**Trap:** Ignoring that the post-event option has lower vega and lower extrinsic value.

## 7. Takeaways & Connections

- Volatility trades are bets on realized versus implied volatility, not on direction.
- ATM straddle price is approximately the expected absolute move; one sigma is about 1.25 times that.
- IV crush is the main reason pre-event long straddles lose; the post-event option is repriced at lower IV.
- Time decay is nonlinear: about 29 percent of a 30-day option's time value decays in the first 15 days and 71 percent in the last 15.
- Calendars and diagonals trade the term structure; prefer contango and a stock pinned near the strike.
- Naked short vol has unlimited risk; the iron condor and butterfly are the defined-risk versions.

**Connections:** [Theta and Vega](04-theta-and-vega.md), [Implied vs Historical Volatility](05-implied-vs-historical-volatility.md), [Volatility Skew and Surface](06-volatility-skew-and-surface.md), [Income and Neutral Strategies](08-income-and-neutral-strategies.md), [Options with Fundamental Analysis](13-options-with-fundamental-analysis.md), [Volatility Indicators](../05-indicators/03-volatility-indicators.md), [Module README](README.md).
