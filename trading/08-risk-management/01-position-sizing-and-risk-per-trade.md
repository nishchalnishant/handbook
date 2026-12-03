---
module: "Trading / Risk Management"
topic: "Position Sizing and Risk Per Trade"
subtopic: "Fixed-fractional sizing, stop-first sizing, forex and futures point values, options max-loss sizing, open-risk and daily-loss caps"
prerequisites: ["../00-overview/01-trading-as-a-probabilistic-business.md", "../01-market-basics/04-order-types.md"]
difficulty: "beginner"
tags: ["position-sizing", "risk-per-trade", "stop-loss", "options-max-loss", "fixed-fractional"]
status: "unread"
---

# Position Sizing and Risk Per Trade

```mermaid
flowchart LR
    A["Account equity"] --> B["Risk % (1%)"]
    B --> C["Dollar risk"]
    D["Entry and stop (structure)"] --> E["Risk per unit"]
    C --> F["Units = Dollar risk / Risk per unit"]
    E --> F
    F --> G["Round DOWN, then check open risk"]
```

## 1. The Problem & Intuition

Two traders take the same ten setups with the same entries and the same stops. One buys "a nice round 500 shares" every time. The other buys whatever quantity makes a stop-out cost exactly 1% of the account. After a string of three tight-stop winners and one wide-stop loser, the first trader is down on a strategy that was net profitable, because the loser carried far more dollar risk than the winners. Entries decide *whether* you are right; sizing decides *what being wrong costs*. Because every strategy has losing streaks, the survival of the account depends far more on the size of each bet than on the cleverness of the signal.

The naive approach fixes the quantity first and then "sees where the stop is". That makes dollar risk a by-product of whatever the chart looks like: a tight stop produces a small loss, a stop under a distant swing low produces a large one. The correct order is reversed. First find the price at which the idea is wrong (the stop, set by structure, see [Support and Resistance](../02-price-action/02-support-and-resistance.md)). Then decide how many dollars you are willing to lose if that price trades. Only then does the share count fall out of arithmetic. Wide stop means fewer units; tight stop means more units; the dollar loss at the stop stays constant.

This is called fixed-fractional sizing: risk a constant fraction of current equity on every trade. The usual range is 0.5% to 2%, with 1% the common default. The reason the number is small is not timidity. At 1% risk a run of ten consecutive losses costs roughly 9.6% of the account, which is survivable and psychologically manageable. At 10% risk the same run leaves you with about 35% of your capital, and recovering that requires a 187% gain.

## 2. First-Principles Mechanics

Three quantities determine everything:

- **Dollar risk** = Account equity x Risk fraction.
- **Risk per unit** = |Entry - Stop|, expressed in the instrument's money terms (per share, per contract, per lot).
- **Position size** = Dollar risk / Risk per unit, rounded down to the instrument's minimum increment.

The "risk per unit" step is where instruments differ. For stocks it is the price difference. For forex it is pips times the pip value per lot (about \$10 per pip for a standard lot on USD-quoted pairs). For futures it is points times the contract's point value (for example 5 points at \$20 per point is \$100 per contract). Once you have a per-unit loss in currency, the formula is identical everywhere.

Two portfolio-level caps sit on top of the per-trade rule. **Open risk** is the sum of dollar risk across all live positions: three positions at 1% each means 3% is exposed if all stop out. A **maximum daily loss** (commonly 2% to 3%) halts trading for the day once reached, which prevents a bad morning from turning into a revenge spiral (see [Revenge Trading and Overtrading](../09-psychology-and-discipline/03-revenge-trading-and-overtrading.md)). Scaling should also follow a rule rather than a mood: do not raise risk percentage because you feel confident after wins, and do not raise it after a loss to "make it back". If you scale up at all, do it on a pre-written condition such as a new equity high.

Rounding always goes down. Rounding 1.4 contracts up to 2 silently turns a 1% rule into a 1.4% one.

| Instrument | Risk per unit | Size formula | Watch out for |
|---|---|---|---|
| Stock / ETF | \|Entry - Stop\| per share | Dollar risk / Risk per share | Gaps through the stop; borrow cost on shorts |
| Forex | Pips x pip value per lot | Dollar risk / Risk per lot | Pip value changes for non-USD-quoted pairs |
| Futures | Points x point value | Dollar risk / Risk per contract | Contract granularity can force 0 contracts |
| Defined-risk option spread | (Width - Credit) x 100 (credit spread) or premium paid x 100 | Dollar risk / Max loss per contract | Early exit usually happens before max loss, but size to max loss |
| Naked short option | Undefined; margin is not max loss | Avoid, or tiny size with a hard exit | Margin requirement understates real loss |

### Sizing options by maximum loss

An option position has a computable worst case, so the "stop" is the structure itself. For a long call or put, max loss is the premium paid. For a credit spread, max loss is spread width minus credit received, times 100 per contract. Sizing is then Max contracts = (Account x Risk %) / Max loss per contract, rounded down.

Spread width also controls return on capital. Max gain is the credit, return on capital is Credit / Max loss, and breakeven is the short strike minus the credit for a put spread (plus the credit for a call spread). A narrow spread has the better percentage return but collects less absolute premium; a wide spread collects more but risks more dollars per contract. A practical rule is to require a credit of at least 30% of the width, otherwise you accept large risk for too little reward. Typical widths are \$5 for stocks priced \$50 to \$200 and \$10 for higher-priced names or index ETFs.

Naked short options break the model. A naked put's worst case is strike x 100 minus credit (the stock goes to zero), and a naked call's is unlimited. The broker's margin requirement is only the capital tied up, not the loss ceiling. Retail default should be defined-risk spreads; naked positions are only defensible on indices, in small size, with an approved account and an exit plan written before entry. Suggested options risk per trade follows account size: 1% to 2% (strict upper end) below \$25,000 where a losing streak is devastating, 1% to 2% for \$25,000 to \$100,000, and 0.5% to 1% above \$100,000, where 1% is already a large dollar figure. Higher-volatility underlyings and short-dated positions argue for the low end. For portfolio-level Greeks and concentration limits, see [Hedging Strategies](../12-options/10-hedging-strategies.md).

## 3. Worked Numerical / Trace Example

**Stock.** Account \$50,000, risk 1%, entry \$100, stop \$97.

1. Dollar risk = 50,000 x 0.01 = \$500.
2. Risk per share = |100 - 97| = \$3.
3. Shares = 500 / 3 = 166.67, round down to 166.
4. Actual risk = 166 x 3 = \$498, which is 0.996% of the account.

Now move the stop to \$96 because structure says the swing low is there: risk per share becomes \$4 and shares become 500 / 4 = 125. Same \$500 at risk, 25% fewer shares. A trader who kept 166 shares would be risking 166 x 4 = \$664, or 1.33%.

**Forex.** Account \$20,000, risk 1% = \$200. Long EUR/USD at 1.1000, stop 1.0950, so 50 pips. A standard lot is \$10 per pip, so 0.1 lot risks 50 x \$1 = \$50. Lots = 200 / 50 = 0.4 lot.

**Futures.** Account \$40,000, risk 1% = \$400. Stop is 5 points away at \$20 per point = \$100 per contract. Contracts = 400 / 100 = 4.

**Options.** Account \$50,000, risk 1% = \$500. Bull put spread: sell the 95 put, buy the 90 put for a \$1.50 credit. Width \$5.00, max loss per contract = (5.00 - 1.50) x 100 = \$350. Max contracts = 500 / 350 = 1.43, round down to 1 contract (actual risk \$350 = 0.7%). Return on capital = 150 / 350 = 42.9%; breakeven = 95 - 1.50 = 93.50. Compare the naked 95 put sold for the same credit: a 20% gap from 100 to 80 costs (95 - 80) x 100 - 150 = \$1,350, nearly four times the spread's capped loss.

**Open risk.** Three open positions at 1% each carry 3% total. If they are long AAPL, MSFT and QQQ they behave like one 3% bet, which is why the next lesson treats correlated positions as a single exposure.

## 4. Minimal Code / Config / Execution Pattern

```python
import math


def position_size(equity, risk_pct, entry, stop, point_value=1.0, lot_step=1):
    """Units to trade so a stop-out loses risk_pct of equity (rounded down)."""
    dollar_risk = equity * risk_pct
    risk_per_unit = abs(entry - stop) * point_value
    if risk_per_unit <= 0:
        raise ValueError("stop must differ from entry")
    raw_units = dollar_risk / risk_per_unit
    units = math.floor(raw_units / lot_step) * lot_step
    return units, units * risk_per_unit


def max_spread_contracts(equity, risk_pct, width, credit, multiplier=100):
    max_loss = (width - credit) * multiplier
    return math.floor(equity * risk_pct / max_loss), max_loss


print(position_size(50_000, 0.01, 100, 97))                # (166, 498.0)
print(position_size(40_000, 0.01, 100, 95, point_value=20 / 5))
print(max_spread_contracts(50_000, 0.01, 5.0, 1.50))        # (1, 350.0)
```

Recompute size from current equity on every trade, not from peak equity or starting capital, so withdrawals and drawdowns automatically shrink dollar risk.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Size before stop | Losses vary wildly across similar setups | Quantity chosen first, stop fitted afterwards | Always define stop, then compute size |
| Rounding up | Realised risk 1.4% when plan says 1% | Convenience rounding on lots or contracts | Floor the result; skip the trade if floor is zero |
| Stop too tight to inflate size | Frequent stop-outs on noise, large size | Shrinking the stop to buy more shares | Place stop by structure or ATR, never by desired size |
| Hidden correlation | Several "1%" positions lose together for 4% to 5% | Open risk counted per position, not per theme | Cap open risk and treat correlated names as one |
| Margin mistaken for risk | Naked short loses many times the margin | Margin is capital tied up, not worst case | Size defined-risk structures by max loss |
| Gap through stop | Loss exceeds the 1% budget | Stop orders fill at the next available price | Reduce size around earnings and events; use options for binary risk |

**What breaks first in practice:** discipline around the stop, not the arithmetic. Traders compute size correctly, then widen the stop after entry "to give it room", which silently multiplies the realised risk. A close second is slippage and gaps: the formula assumes you exit at the stop, so real losses on volatile names run somewhat above 1R.

## 6. Interview Angles

### [Easy] How do you decide how many shares to buy?

I set the stop at the price that invalidates the idea, take dollar risk as account times risk percentage, divide by the per-share distance to the stop, and round down. With \$50,000, 1% risk, entry 100 and stop 97, the answer is 500 / 3 = 166 shares. A wider stop gives fewer shares, so dollar risk stays constant.

**Cross-questions to expect:** Why 1% rather than 5%? What if the formula returns less than one contract? Should risk be on current or starting equity?

**Trap:** Saying "I buy a fixed number of shares" or sizing by conviction. That makes risk a function of the stop distance.

### [Medium] A trader has three open positions, each risking 1%. What is the portfolio's risk?

Naively 3%, the sum of stop-out losses. But if the positions are correlated (three tech longs), a single risk-off day hits all stops together, so the effective exposure is closer to one 3% bet. I would cap open risk (for example 4% to 6% total) and discount correlated positions, either by cutting each position or treating them as a single trade.

**Cross-questions to expect:** How would you measure correlation? Does the daily loss limit interact with this? What changes if two positions are hedged?

**Trap:** Assuming diversification by ticker. Different tickers in one sector or one factor are not diversification.

### [Hard] Size an options trade with a \$500 risk budget on a bull put spread, 95/90 for a \$1.50 credit. Why not sell the 95 naked put?

Max loss per contract is (5.00 - 1.50) x 100 = \$350, so 500 / 350 = 1.43, rounded down to one contract. The naked put's worst case is 95 x 100 - 150 = \$9,350 if the stock goes to zero, and a 20% gap to 80 already costs \$1,350, versus \$350 capped on the spread. The credit is also 30% of width, which meets the minimum-credit rule. Margin on the naked put would look affordable while hiding a loss many times the budget.

**Cross-questions to expect:** What is breakeven? Return on capital? What if you could only trade one lot but the spread's max loss is 1.5% of account?

**Trap:** Sizing by margin or by premium collected rather than by maximum possible loss.

## 7. Takeaways & Connections

- Stop first, size second: position size = (Equity x Risk%) / |Entry - Stop|, rounded down.
- Dollar risk is constant across trades; the share count absorbs the stop distance.
- Instruments differ only in how risk per unit is computed (price, pips x pip value, points x point value, spread max loss).
- Cap open risk and daily loss in addition to per-trade risk; correlated positions count as one.
- Naked options and margin are not risk limits; size by maximum possible loss.

**Connections:** [Risk, Reward, Expectancy and Kelly](02-risk-reward-expectancy-and-kelly.md) | [Drawdown and Portfolio Risk](03-drawdown-and-portfolio-risk.md) | [Leverage, Margin and Risk of Ruin](04-leverage-margin-and-risk-of-ruin.md) | [Directional Option Strategies](../12-options/07-directional-strategies.md) | [Income and Neutral Strategies](../12-options/08-income-and-neutral-strategies.md) | [Pre-Trade Checklist](../13-interview-prep/01-pre-trade-checklist-and-rules.md)
