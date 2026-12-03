---
module: "Trading / Risk Management"
topic: "Leverage, Margin and Risk of Ruin"
subtopic: "Notional leverage, initial and maintenance margin, margin calls, liquidation price, gap risk, risk-of-ruin formula and simulation"
prerequisites: ["03-drawdown-and-portfolio-risk.md"]
difficulty: "intermediate"
tags: ["leverage", "margin", "margin-call", "liquidation", "risk-of-ruin"]
status: "unread"
---

# Leverage, Margin and Risk of Ruin

```mermaid
flowchart TD
    A["Equity E, notional N"] --> B["Leverage L = N / E"]
    B --> C["Price move m changes equity by L x m"]
    C --> D{"Equity vs maintenance margin"}
    D -->|"Above"| E["Position stays open"]
    D -->|"Below"| F["Margin call"]
    F -->|"Not topped up"| G["Forced liquidation"]
    G --> H["Realised loss, possible ruin"]
```

## 1. The Problem & Intuition

Leverage is the most seductive tool in trading because it looks like free edge: put up \$10,000, control \$100,000, and a 2% move pays 20% on your capital. The same sentence run backwards is the problem. A 10% adverse move now erases the entire account. Leverage does not change the strategy's expectancy per unit of notional; it only scales both the gains and the losses, and it moves the point at which a normal losing streak becomes terminal.

There is a second, less visible mechanism. When you borrow, someone else holds a claim on your position and has the right to close it. The broker does not wait for your stop or your patience. If equity falls below a required level, the position is liquidated at whatever price the market gives, often the worst moment, and the loss is locked in before any recovery. This turns a drawdown (recoverable in principle, see [Drawdown and Portfolio Risk](03-drawdown-and-portfolio-risk.md)) into a permanent loss. **Risk of ruin** is the probability that this happens: that a sequence of ordinary losses pushes equity below the point of no return. Most blown accounts did not fail because the idea was wrong; they failed because the leverage left no room to be wrong for a while.

The non-leverage causes of blown accounts (chasing, averaging down, ignoring context, moving stops) are covered in [Common Beginner Mistakes](../09-psychology-and-discipline/05-common-beginner-mistakes.md). This lesson focuses on the arithmetic of borrowed exposure.

## 2. First-Principles Mechanics

**Leverage.** L = Notional / Equity. Equity change = L x price move (before costs). At 5x, a 1% move is 5% of equity; at 50:1, a 1% move is 50%.

**Margin.** *Initial margin* is the equity you must post to open. *Maintenance margin* is the minimum equity you must keep while it is open. *Variation* is the daily mark-to-market. Concretely:

- US stocks (Regulation T): 50% initial, with broker maintenance typically 25% of position value (brokers often set more).
- Futures: a fixed dollar margin per contract, set by the exchange and broker, often a few percent of notional and larger over weekends or in volatile periods.
- Forex and CFDs: margin = Notional / Leverage, so 50:1 means 2% margin and 30:1 means about 3.3%. Retail leverage caps differ by jurisdiction.
- Crypto perpetuals: leverage up to 10x to 100x, with an isolated or cross margin mode and an explicit liquidation price.
- Options: long options require only the premium (max loss is the premium); short options require margin that depends on the structure, and for naked shorts margin understates real loss (see [Position Sizing](01-position-sizing-and-risk-per-trade.md)).

**Margin call.** When account equity falls below maintenance margin, the broker demands a deposit or reduction. If not met (or if equity falls too fast), the broker liquidates positions, usually without consulting you and often at unfavourable prices, and may charge fees.

**Liquidation distance.** For a long at leverage L with maintenance fraction m (of notional), the adverse move that triggers liquidation is roughly 1/L - m. At 10x with m = 0.5%, liquidation occurs after a 9.5% drop: entry 100, liquidation near 90.5. At 20x it is 4.5%; at 50x it is 1.5%; at 100x it is 0.5%, within the noise of a single hourly candle. If your stop is further away than your liquidation price, the stop is irrelevant.

**Gap and slippage risk.** Stops and liquidations fill at the next available price. Overnight gaps, news spikes and thin liquidity can jump past both, so the realised loss exceeds the planned 1R and, for leveraged accounts, can exceed the account entirely (negative balance on some products).

**Risk of ruin.** For a bettor with win probability p, symmetric payoff (win or lose one unit) and a bankroll of N units, the probability of eventually losing everything is ((1 - e) / (1 + e))^N where e = 2p - 1 is the edge (valid for e > 0; at no edge, ruin is certain). Two things drive it: edge (win rate and payoff) and N, which is just 1 / (risk fraction per trade). Raising risk from 1% to 10% per trade cuts N from 100 to 10. For asymmetric payoffs there is no clean closed form, so simulate (see code). Leverage affects ruin through the effective loss per stop, not through the stop distance itself: if leverage makes a stopped trade cost 5% instead of 1%, N falls fivefold.

| Leverage | Adverse move that wipes margin (ignoring maintenance) | Typical use | Verdict for a beginner |
|---|---|---|---|
| 1x | 100% | Cash equities | Baseline |
| 2x | 50% | Reg-T stock margin | Acceptable with a stop |
| 5x | 20% | Futures, leveraged ETFs | Experienced only |
| 10x | 10% | Crypto perps | Liquidation inside normal volatility |
| 50x | 2% | Offshore forex | Routine swings liquidate you |
| 100x | 1% | Crypto, CFD | Gambling, not trading |

## 3. Worked Numerical / Trace Example

**Reg-T margin call.** Equity \$10,000, buy \$20,000 of stock (2x), borrowed \$10,000. Maintenance 25%: equity must stay at least 25% of position value V. Equity = V - 10,000, so (V - 10,000) / V = 0.25 gives V = \$13,333. The stock can fall 33.3% from \$20,000 to \$13,333 before a call. In dollars the account lost \$6,667 of its \$10,000, a 66.7% loss from a 33.3% price drop, which is exactly 2 x 33.3%. At that point the broker may sell.

**50:1 forex.** Account \$2,000, one standard lot of EUR/USD (notional about \$110,000 at 1.1000) needs margin of about \$2,200, so use 0.5 lot instead: notional \$55,000, leverage 27.5x. A 50-pip move is \$250, 12.5% of the account. Compare with a stop-based size: at 1% risk (\$20) and 50 pips, you can trade only 0.04 lot (notional \$4,400, 2.2x leverage). The same account supports 27.5x on paper, but the risk rule says 2.2x. Leverage available is not leverage appropriate.

**Futures.** A contract with \$250,000 notional and \$12,500 margin is 20x. A 1% move is \$2,500, 20% of the posted margin. A 5% overnight gap costs \$12,500 and wipes the margin entirely.

**Crypto 10x.** Long at 100 with 10x, maintenance 0.5%: liquidation near 100 x (1 - 0.1 + 0.005) = 90.5. A 10% wick through 90 liquidates the position even if the price later returns to 100.

**Risk of ruin.** p = 0.55 on symmetric bets, so e = 0.10 and the ratio (0.9 / 1.1) = 0.818:

| Risk per trade | N = 1 / risk | Ruin probability |
|---|---|---|
| 10% | 10 | 13.4% |
| 5% | 20 | 1.8% |
| 2% | 50 | 0.0044% |
| 1% | 100 | about 2 in a billion |

A positive edge with 10% sizing still loses everything about one time in eight. At p = 0.50 (no edge) ruin is certain given enough trades, however small the bet, which is why risk control cannot fix a strategy with no edge.

## 4. Minimal Code / Config / Execution Pattern

```python
import numpy as np


def leverage(notional, equity):
    return notional / equity


def liquidation_price_long(entry, lev, maint=0.005):
    return entry * (1.0 - 1.0 / lev + maint)


def ruin_probability_symmetric(p, risk_fraction):
    edge = 2 * p - 1
    if edge <= 0:
        return 1.0
    n_units = 1.0 / risk_fraction
    return ((1 - edge) / (1 + edge)) ** n_units


def simulate_ruin(win_rate, r, risk_fraction, n_trades=1000, ruin_level=0.5,
                  n_sims=5000, seed=0):
    """Fraction of paths whose equity ever falls below ruin_level of start."""
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(n_sims):
        wins = rng.random(n_trades) < win_rate
        step = np.where(wins, risk_fraction * r, -risk_fraction)
        equity = np.cumprod(1.0 + step)
        if equity.min() <= ruin_level:
            hits += 1
    return hits / n_sims


print(liquidation_price_long(100, 10))                  # 90.5
print(round(ruin_probability_symmetric(0.55, 0.10), 3))  # 0.134
print(simulate_ruin(0.40, 2.0, 0.02, n_sims=500))
```

Define "ruin" operationally as the drawdown at which you would stop or be forced to stop (for example -50%), not literal zero. Run the simulation with your own win rate, payoff and a risk fraction after leverage.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Max broker leverage | Margin call on a routine swing | Treating available leverage as a target | Size by stop and risk %; leverage is an outcome |
| Stop beyond liquidation | Position closed by broker before stop | Liquidation distance never computed | Compute 1/L - m; keep stop well inside it |
| Overnight / weekend gap | Loss exceeds 1R; negative balance | Stop orders fill at next price | Cut size or flatten before events; use defined-risk options |
| Cross-margin contagion | One bad trade liquidates unrelated positions | Shared collateral pool | Isolated margin; separate accounts per strategy |
| Averaging down on margin | Loan balance grows with loss | Adding to losers to avoid realising | Pre-define total size; never add to losers |
| Margin call panic | Selling at the low | Forced deleveraging without a plan | Keep 30% to 50% of equity unused as buffer |

**What breaks first in practice:** liquidity, not the thesis. Liquidation cascades and gap moves occur when everyone is deleveraging simultaneously, so your realised exit is worse than your modelled one, exactly when your leverage is highest.

## 6. Interview Angles

### [Easy] What happens at 20:1 leverage if the market moves 5% against you?

Equity falls by 20 x 5% = 100%, so the margin is wiped out (liquidation will actually trigger earlier at maintenance, around a 4.5% move with 0.5% maintenance). Leverage multiplies the move, so the tolerable adverse move is roughly 1/L.

**Cross-questions to expect:** How does maintenance margin change it? What does a stop do here? What about overnight?

**Trap:** Forgetting that the broker closes the position before equity reaches zero.

### [Medium] A 50:1 forex account with \$2,000 equity. How many lots do you trade on a 50-pip stop at 1% risk?

Dollar risk is \$20. Risk per standard lot is 50 x \$10 = \$500, so lots = 20 / 500 = 0.04 lot (four micro lots), notional about \$4,400, only about 2.2x leverage, far below the 50x available. Leverage is the byproduct of risk-based sizing, not the input.

**Cross-questions to expect:** What if the stop must be 10 pips? How does spread affect risk? What changes in a news spike?

**Trap:** Using margin required as the position size limit.

### [Hard] You have a 55% win rate, symmetric payoffs. Compare ruin probability at 1% vs 10% risk per trade, and explain what leverage does to it.

Edge e = 0.10, ratio 0.9/1.1 = 0.818. At 1% risk N = 100 and ruin is 0.818^100, about 2 x 10^-9; at 10% risk N = 10 and ruin is 0.818^10, about 13%. Leverage increases the percentage loss on each stop (a 1% stop at 5x costs 5% of equity), which is equivalent to increasing the risk fraction, so with the same signals it moves you from the safe regime to the dangerous one. This formula assumes independent trades and fixed edge; in reality edge is uncertain and losses cluster, so true ruin is higher and I use simulation with conservative parameters.

**Cross-questions to expect:** Asymmetric payoffs? What if edge is estimated with error? How does a drawdown-based de-risking rule change ruin?

**Trap:** Using the symmetric-bet formula blindly for 1:2 payoffs, or assuming no ruin risk when expectancy is positive.

## 7. Takeaways & Connections

- Leverage L = Notional / Equity scales gains and losses by L and shortens the adverse move needed to liquidate to about 1/L - m.
- Margin calls and liquidations convert recoverable drawdowns into realised losses at bad prices.
- Size by stop and risk %; compute leverage afterwards as a check, and keep stops inside liquidation distance.
- Ruin probability falls extremely fast as risk per trade falls: 13% at 10%, 1.8% at 5%, about 2 in a billion at 1% (55% win rate, symmetric).
- No sizing rule rescues a strategy with no edge.

**Connections:** [Position Sizing](01-position-sizing-and-risk-per-trade.md) | [Risk, Reward, Expectancy and Kelly](02-risk-reward-expectancy-and-kelly.md) | [Drawdown and Portfolio Risk](03-drawdown-and-portfolio-risk.md) | [Common Beginner Mistakes](../09-psychology-and-discipline/05-common-beginner-mistakes.md) | [Order Types](../01-market-basics/04-order-types.md) | [Assignment and Expiration](../12-options/11-assignment-and-expiration.md)
