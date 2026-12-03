---
module: "Trading / Trading Strategies"
topic: "Mean Reversion"
subtopic: "Fading extremes at support, resistance, VWAP and Bollinger bands; regime filters; negative-skew payoff and time stops"
prerequisites: ["../02-price-action/04-range-vs-trend.md", "../05-indicators/02-momentum-indicators.md"]
difficulty: "intermediate"
tags: ["mean-reversion", "rsi", "bollinger-bands", "vwap", "regime-filter", "negative-skew"]
status: "unread"
---

# Mean Reversion

```mermaid
flowchart TD
    A["Identify regime"] --> B{"Ranging (ADX < 20)?"}
    B -->|"No"| X["Do not fade"]
    B -->|"Yes"| C["Price at clear level or band extreme"]
    C --> D["Oscillator at extreme (RSI < 30)"]
    D --> E["Confirmation candle"]
    E --> F["Enter, stop beyond level"]
    F --> G{"Reverted within N bars?"}
    G -->|"Yes"| H["Exit at midline or opposite side"]
    G -->|"No"| I["Time stop"]
```

## 1. The Problem & Intuition

When price stretches far from where it has recently traded, two forces act on it. Short-term liquidity demand, such as a forced seller, a stop cascade, or a panic, pushes price beyond fair value, and then the pressure fades while value-oriented buyers step in. The market snaps back toward its average. Mean reversion trades that snap-back: buy what has fallen too far, sell what has risen too far, and take profit when price returns to normal.

The approach feels good and fails badly. A fade has a high win rate and small average winner, because the target is only the distance back to the mean. The loser, however, is whatever happens when the "extreme" turns out to be the start of a trend: the position keeps moving against you, and if you average down you convert a small loss into a large one. Shorting a stock just because RSI hit 80 in a strong uptrend is the standard example; RSI can stay above 70 for weeks. The strategy therefore has the opposite shape from trend following: many small wins and occasional large losses, which is negative skew. Whether it makes money depends on keeping the large losses bounded by a hard stop and on trading it only where reversion is the dominant behavior.

The intuition to hold is that mean reversion is conditional, not universal. It works in ranges, in choppy markets, and for short-term overextensions inside a larger structure, such as a pullback to VWAP in an intraday uptrend. It is dangerous in strong trends and around news.

## 2. First-Principles Mechanics

**Regime.** Trade mean reversion where the market is range-bound: no clear HH/HL or LH/LL, price oscillating between two levels, ADX below about 20, or a low efficiency ratio. A regime filter is not optional; it is the strategy's risk control. In a backtest, restrict trades to ranging periods and measure how the loss rate changes when you remove the filter.

**Where to fade.** The cleanest fades happen at clear structure: prior support or resistance, VWAP, a round number, or the opposite side of a range. Oscillator confirmation is secondary: RSI below 30 (or above 70), a stochastic extreme, or a close outside a Bollinger band. A common statistical form is the z-score of price against its n-bar mean, z = (Close - SMA_n) / STD_n, and entering when |z| exceeds roughly 2. Mean reversion is stronger when the level is clear and the timeframe is range-bound; without a level, an indicator extreme alone is a weak reason.

**Entry.** At support, price touches the level (or dips slightly under and closes back above), with optional RSI below 30. Wait for confirmation, a bullish candle (hammer, engulfing) or a next candle closing higher, and enter on a break above the confirmation candle's high. Mirror it at resistance. Avoid fading a strong trend that has no level behind it.

**Exit.** There are three exits: the opposite side of the range, a fixed 1:1 to 1:1.5 R:R, or an indicator-based exit such as RSI returning to 50 or price reaching the middle Bollinger Band. Add a time stop: if price has not reverted within N bars, leave, because a range that does not revert may be turning into a trend.

**Stop.** Place the stop just beyond the level: below support or the extreme wick for longs, above resistance for shorts, with a small buffer. If the level breaks decisively, the thesis is wrong and you exit with no averaging down. Because the level is clear, stops are tighter, which allows slightly larger size for the same percent risk, but only when the level is well defined.

**Payoff math.** With win probability p, average win W and average loss L (in R), expectancy is pW - (1 - p)L. Typical mean reversion R:R is 1:1 to 1:1.5 with a 55 to 65 percent win rate. The break-even win rate for a given R:R of W:L is L / (W + L).

| Trait | Trend following | Mean reversion |
|---|---|---|
| Win rate | 40 to 50 percent | 55 to 65 percent |
| Average winner | 2 to 4R | 0.5 to 1.5R |
| Payoff skew | Positive (fat right tail) | Negative (fat left tail) |
| Best regime | Trending, ADX high | Ranging, ADX low |
| Worst event | Chop | Breakout that never returns |
| Break-even win rate at stated R:R | 33 percent at 1:2 | 40 percent at 1:1.5; 50 percent at 1:1 |

## 3. Worked Numerical / Trace Example

Account \$50,000, risk 1 percent = \$500. A stock has bounced between 100 and 110 for a month. It dips to 100.20 with RSI at 27, prints a hammer at 100.10 to 100.60, and you enter at 100.65 on the break of the hammer high.

1. Stop: below the range low and wick, 99.20. Risk per share = 100.65 - 99.20 = 1.45.
2. Size = 500 / 1.45 = 344.8, so 344 shares. Notional = 344 x 100.65 = \$34,624, about 69 percent of the account.
3. Target 1: the midpoint of the range at 105. Reward = 4.35, which is 3.0R. Target 2: opposite side at 110, 6.4R, but that has lower probability.
4. Time stop: exit if price has not reached 103 within 8 bars.

Now see why skew matters. Take a plain system: win rate 65 percent, winners 0.5R, losers 1R. Expectancy = 0.65 x 0.5 - 0.35 x 1 = 0.325 - 0.35 = -0.025R. Despite winning two of every three trades, it loses money. Fix the target so winners average 1R: 0.65 x 1 - 0.35 = +0.30R. Tail losses matter just as much. With 1R winners, a single loss that slips through its stop at 3R erases three wins. If 1 trade in 40 is a 3R loss instead of a 1R loss, it costs an extra 2R every 40 trades, or 0.05R per trade, so expectancy falls from +0.30R to +0.25R, which is why the hard stop and the no-averaging rule matter more than the entry signal.

## 4. Minimal Code / Config / Execution Pattern

A z-score fade gated by Kaufman's efficiency ratio (low ratio means choppy, high means directional). Position is stateful: enter when |z| exceeds 2 in a ranging regime, hold until z crosses back through a small band around zero, and apply the one-bar lag so the signal uses only completed bars.

```python
import numpy as np
import pandas as pd

def mean_reversion_backtest(close: pd.Series, n=20, z_in=2.0, z_out=0.25,
                            er_max=0.30, cost_bps=5):
    z = (close - close.rolling(n).mean()) / close.rolling(n).std()
    change = (close - close.shift(n)).abs()
    path = close.diff().abs().rolling(n).sum()
    er = change / path                                # efficiency ratio
    ranging = er < er_max
    long_in = (z < -z_in) & ranging
    short_in = (z > z_in) & ranging
    flat = z.abs() < z_out
    state = pd.Series(np.nan, index=close.index)
    state[long_in] = 1.0
    state[short_in] = -1.0
    state[flat & ~long_in & ~short_in] = 0.0
    state = state.ffill().fillna(0.0)
    pos = state.shift(1).fillna(0.0)                  # trade next bar
    ret = close.pct_change().fillna(0.0)
    cost = pos.diff().abs().fillna(0.0) * cost_bps / 1e4
    return pos * ret - cost

rng = np.random.default_rng(11)
idx = pd.bdate_range("2019-01-01", periods=2000)
x = np.zeros(len(idx))
for i in range(1, len(idx)):                       # AR(1): pulled back toward 100
    x[i] = 0.9 * x[i - 1] + rng.normal(0, 1.0)
price = pd.Series(100 + x, index=idx)
strat = mean_reversion_backtest(price)
print("final equity:", round((1 + strat).prod(), 3), "hit rate:", round(float((strat[strat != 0] > 0).mean()), 3))
```

On real data, evaluate separately with and without the regime filter, test RSI or z thresholds (for example 25 versus 30), compare tight stops against stops beyond the level, and check an out-of-sample window. Record the worst single loss alongside the average, since negative skew lives in the tail.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Fading a trend | One loss several times the average winner | Regime changed; oscillator stayed extreme | ADX or efficiency-ratio filter; hard stop |
| Averaging down | Loss grows after "adding at a better price" | No predefined scale plan | Never add to losers; one entry, one stop |
| Fading with no level | Indicator extreme but price keeps going | RSI used alone | Require a level: support, resistance, VWAP |
| Dead capital | Position sits unresolved for weeks | No time stop | Exit after N bars if no reversion |
| Winner too small for costs | Win rate high, P&L flat | Target near the cost of the trade | Raise target to at least 1R net of costs |
| Event risk | Gap through the stop | Earnings or news in a range | Avoid events; reduce size |

**What breaks first in practice:** the stop discipline. After a run of ten small wins, the eleventh trade goes against you, and the temptation is to wait for it to come back because it has always come back. That single refusal to take a 1R loss turns into a 4R or 5R loss and gives back the previous ten wins. Second, regime drift: a range that held for six weeks breaks to the upside on news, and the strategy keeps buying dips into a trend.

## 6. Interview Angles

### [Easy] Why can a mean reversion strategy with a 65 percent win rate lose money?

Because win rate is only one half of expectancy. If winners average 0.5R and losers 1R, expectancy is 0.65 x 0.5 - 0.35 x 1 = -0.025R. The payoff is negatively skewed: many small wins, rare large losses. You need a high enough payoff per win and strict loss containment.

**Cross-questions to expect:** What is the break-even win rate at 1:1? What is the break-even at 0.5R winners and 1R losers (about 67 percent)? How do costs change it?

**Trap:** Equating a high win rate with a good strategy.

### [Medium] RSI(14) hits 85 on a stock in a strong uptrend. A colleague wants to short. What do you say?

Without a level and a regime that supports fading, an extreme oscillator reading in a strong trend signals strength, not exhaustion. Check ADX and structure: if the market is making HH/HL, it is a trend regime and fading it has a negative expectancy. A valid alternative is to use RSI for pullback depth, such as RSI 40 to 50 as a healthy dip to buy, or to look for divergence at a major resistance with a confirmed candle and a tight stop.

**Cross-questions to expect:** What would make you take the short (clear resistance, divergence, break of structure)? Where is the stop? What size?

**Trap:** Treating overbought as a sell signal on its own.

### [Hard] Design the risk controls for an intraday VWAP-fade system that wins 62 percent of trades with an average win of 0.8R.

Break-even win rate at 0.8R winners and 1R losers is 1 / 1.8 = 55.6 percent, so expectancy is 0.62 x 0.8 - 0.38 x 1 = 0.496 - 0.38 = +0.116R before costs. If costs are 0.10R, the net is only 0.016R, which is effectively no edge. Controls: raise the target or tighten the stop so net winners reach at least 1R; add a time stop (for example 15 bars); a maximum daily loss; a trend-day filter (stop fading when price stays on one side of VWAP for a long span); and a cap on the number of trades. Validate with out-of-sample data and with realistic slippage.

**Cross-questions to expect:** How do you detect a trend day in real time? What happens to the win rate when you add slippage? Why must the stop be hard?

**Trap:** Ignoring that a thin edge disappears after costs.

## 7. Takeaways & Connections

- Mean reversion bets that stretched price returns to an average; it works in ranges and fails in trends.
- The payoff is negatively skewed, so the stop and the no-averaging rule decide survival.
- Fade at structure, not at an oscillator reading by itself.
- A regime filter and a time stop are core risk controls.
- Test break-even win rate against R:R and subtract costs before believing a high hit rate.

**Connections:** [Range vs Trend](../02-price-action/04-range-vs-trend.md), [Momentum Indicators](../05-indicators/02-momentum-indicators.md), [Volatility Indicators](../05-indicators/03-volatility-indicators.md), [Support and Resistance](../02-price-action/02-support-and-resistance.md), [Risk-Reward, Expectancy and Kelly](../08-risk-management/02-risk-reward-expectancy-and-kelly.md), [Overfitting and Robustness](../10-backtesting-and-systematic-trading/02-overfitting-and-robustness.md), [Module README](README.md).
