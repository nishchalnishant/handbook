---
module: "Trading / Risk Management"
topic: "Risk-Reward, Expectancy and Kelly"
subtopic: "R-multiples, break-even win rate, expectancy per trade, Kelly criterion and fractional Kelly, growth-rate curve"
prerequisites: ["01-position-sizing-and-risk-per-trade.md"]
difficulty: "intermediate"
tags: ["risk-reward", "expectancy", "kelly-criterion", "r-multiple", "edge"]
status: "unread"
---

# Risk-Reward, Expectancy and Kelly

```mermaid
flowchart TD
    A["Setup: entry, stop, target"] --> B["R:R = reward / risk"]
    B --> C["Win rate from journal or backtest"]
    C --> D["Expectancy (R per trade)"]
    D -->|"E <= 0"| E["Skip: no edge"]
    D -->|"E > 0"| F["Kelly fraction f*"]
    F --> G["Use fraction of Kelly or fixed 0.5-2%"]
```

## 1. The Problem & Intuition

Ask a beginner what makes a good strategy and the answer is "a high win rate". Ask them to compare a system that wins 70% of the time with one that wins 40% and they pick the first. But if the 70% system wins \$1 and loses \$3, it earns 0.7 x 1 - 0.3 x 3 = -\$0.20 per trade, and the 40% system that wins \$3 and loses \$1 earns 0.4 x 3 - 0.6 x 1 = +\$0.60. Win rate alone is meaningless; it only matters together with how much you make when right and lose when wrong.

The unit that makes this comparable across instruments is the **R-multiple**: express every outcome as a multiple of the amount initially risked. A trade that risks \$500 and makes \$1,000 is +2R; one stopped out is -1R. Once everything is in R, the whole strategy collapses into two numbers (win rate and average win in R) and one question: is the long-run average outcome positive? That average is expectancy. If it is positive, the next question is how much to bet, and the Kelly criterion gives the mathematically optimal answer and, more usefully, shows why betting that much is a terrible idea.

## 2. First-Principles Mechanics

**Risk:reward ratio.** For a long, R:R = (Target - Entry) / (Entry - Stop); for a short, R:R = (Entry - Target) / (Stop - Entry). Entry 100, stop 97, target 106 gives 6 / 3 = 2, written 1:2. Targets and stops should come from structure (next resistance, below the higher low), and R:R is then a filter: if the structural target does not pay at least 1:1.5 or 1:2, skip or adjust rather than stretch the target to make the numbers work.

**Break-even win rate.** With reward R per win and 1 per loss, expectancy is zero when W x R = (1 - W), so W_be = 1 / (1 + R). At 1:1 you need 50%; at 1:2 you need 33.3%; at 1:3 you need 25%; at 1:0.5 you need 66.7%. This is the honest version of "higher R:R means fewer wins needed".

**Expectancy.** E = W x AvgWin - (1 - W) x AvgLoss. In R-terms with a fixed 1R loss: E = W x R - (1 - W). Expectancy is the expected R per trade; multiply by trade count for expected R per month. It is only meaningful over a large sample (backtested or live) and must be net of commissions and slippage, which subtract directly from each trade's R.

**Kelly criterion.** For a repeated bet with win probability W, payoff R per unit risked and 1 unit lost on a loss, the fraction of capital that maximises long-run logarithmic growth is

f* = W - (1 - W) / R

equivalent to the textbook (pb - q) / b with p = W, q = 1 - W, b = R. It is positive only when expectancy is positive, and it is derived by maximising g(f) = W ln(1 + fR) + (1 - W) ln(1 - f). The key property is the shape of g: it rises, peaks at f*, and falls, reaching zero at about 2f*. Betting more than double Kelly has negative expected growth despite a positive edge. Because W and R are estimated with error and are not stationary, an overestimated edge pushes you into the over-betting side, where the penalty is steep, while under-betting costs growth gently. That asymmetry is the reason practitioners use fractional Kelly (one half or one quarter), or ignore Kelly and keep a flat 0.5% to 2% risk per trade, which is nearly always far below f*.

| Quantity | Formula | Interpretation |
|---|---|---|
| R:R | Reward / Risk | Payoff per unit risked |
| Break-even win rate | 1 / (1 + R) | Minimum W for zero expectancy |
| Expectancy (R) | W x R - (1 - W) | Average R per trade |
| Full Kelly | W - (1 - W) / R | Growth-optimal fraction; very volatile |
| Half Kelly | f* / 2 | About 76% of max growth in the example below, far smaller drawdowns |
| Profit factor | Gross profit / Gross loss | Related sanity metric; above 1 means net positive |

## 3. Worked Numerical / Trace Example

**Expectancy.** A system wins 40% with 1:2 R:R. E = 0.4 x 2 - 0.6 x 1 = 0.8 - 0.6 = +0.2R per trade. Over 100 trades that is +20R; at \$500 per R it is \$10,000 before costs. A system that wins 50% at 1:2 has E = 1.0 - 0.5 = +0.5R. A system that wins 40% at 1:1.5 has E = 0.6 - 0.6 = 0: a coin flip after costs.

**Costs.** Suppose commissions and slippage average 0.1R per trade. The 40% / 1:2 system's net edge falls from 0.2R to 0.1R, so half its edge is consumed by friction. High-frequency styles must clear costs on every trade (see [Scalping Strategies](../07-trading-strategies/06-scalping-strategies.md)).

**Kelly.** W = 0.5, R = 2: f* = 0.5 - 0.5 / 2 = 0.25, so full Kelly says risk 25% of capital per trade. For W = 0.4, R = 2: f* = 0.4 - 0.6 / 2 = 0.10, still 10%. For W = 0.4, R = 1.5: f* = 0.4 - 0.4 = 0, consistent with zero expectancy.

**Growth curve for W = 0.5, R = 2** (log growth per trade, g(f) = 0.5 ln(1 + 2f) + 0.5 ln(1 - f)):

| Fraction risked | g(f) per trade | Share of max growth |
|---|---|---|
| 1% | 0.0049 | 8% |
| 6.25% (quarter Kelly) | 0.0266 | 45% |
| 12.5% (half Kelly) | 0.0448 | 76% |
| 25% (full Kelly) | 0.0589 | 100% |
| 50% (double Kelly) | 0.0000 | 0% |

Half Kelly sacrifices a quarter of the growth rate for roughly half the volatility, and the 1% rule still compounds positively. The 50% row shows that doubling the optimum erases all growth. Full Kelly also implies brutal drawdowns: a few consecutive losses at 25% per trade take 1 - 0.75^3 = 58% of the account in three trades.

## 4. Minimal Code / Config / Execution Pattern

```python
import math


def breakeven_win_rate(r):
    return 1.0 / (1.0 + r)


def expectancy_r(win_rate, avg_win_r, avg_loss_r=1.0, cost_r=0.0):
    return win_rate * avg_win_r - (1.0 - win_rate) * avg_loss_r - cost_r


def kelly_fraction(win_rate, r):
    return win_rate - (1.0 - win_rate) / r


def log_growth(f, win_rate, r):
    return win_rate * math.log(1 + f * r) + (1 - win_rate) * math.log(1 - f)


def summarize_trades(r_multiples):
    wins = [x for x in r_multiples if x > 0]
    losses = [-x for x in r_multiples if x <= 0]
    w = len(wins) / len(r_multiples)
    avg_win = sum(wins) / len(wins) if wins else 0.0
    avg_loss = sum(losses) / len(losses) if losses else 1.0
    return w, avg_win, avg_loss, expectancy_r(w, avg_win, avg_loss)


print(round(expectancy_r(0.4, 2.0), 3))        # 0.2
print(kelly_fraction(0.5, 2.0))                # 0.25
print(round(log_growth(0.125, 0.5, 2.0), 4))   # 0.0448
```

Feed `summarize_trades` the journal's R-multiples (see [Trading Journal and Performance Review](../09-psychology-and-discipline/04-trading-journal-and-performance-review.md)) and recompute monthly. Use lower confidence bounds, not point estimates, for W and R before applying any Kelly formula.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Win-rate worship | High win rate but equity falls | Small wins, rare large losses (negative skew) | Judge by expectancy and profit factor |
| Target stretching | Targets set to hit a desired R:R, rarely reached | R:R chosen before looking at structure | Targets from structure; skip if R:R is poor |
| Full Kelly sizing | Gut-wrenching 40% to 60% drawdowns | Estimating edge from small or overfit samples | Quarter to half Kelly, or flat 0.5% to 2% |
| Ignored costs | Backtest profitable, live flat | Expectancy computed before fees and slippage | Subtract cost in R from every trade |
| Over-optimising for 1:5 | Almost no trades, boredom, forced entries | Rejecting every setup below extreme R:R | Balance frequency and quality; positive E at 1:2 is enough |
| Trailing destroys win rate | Win rate falls after "let winners run" | Trailing stops exit on noise before target | Track average R on winners and compare expectancy before and after |

**What breaks first in practice:** the estimate of edge. Win rate and payoff are non-stationary and measured on small samples, so the edge you plug into Kelly is usually optimistic. Over-estimating the edge by a factor of two puts full Kelly at exactly the zero-growth boundary, which is why fractional sizing is the practical default.

## 6. Interview Angles

### [Easy] What is the win rate you need at 1:3 R:R, and why isn't 25% automatically fine?

Break-even is 1 / (1 + 3) = 25%. At exactly 25% expectancy is zero before costs, so you need comfortably above that, and you must be able to survive the long losing streaks implied by a 25% to 40% win rate (nine or ten losses in a row is plausible).

**Cross-questions to expect:** How do costs change the answer? What losing streak is typical at 30% win rate? How does it affect psychology?

**Trap:** Treating break-even as the target and ignoring fees and drawdown tolerance.

### [Medium] Your system wins 45% of trades, average win 1.6R, average loss 1R. Is it tradeable and how much should you risk?

E = 0.45 x 1.6 - 0.55 = 0.72 - 0.55 = +0.17R per trade, positive but modest. Kelly: f* = 0.45 - 0.55 / 1.6 = 0.45 - 0.344 = 0.106, about 10.6%. I would not risk that. Half Kelly is about 5%, still large for a noisy estimate; I would use roughly 0.5% to 1% per trade, check that 0.17R survives costs, and wait for a larger sample before sizing up.

**Cross-questions to expect:** What sample size makes you trust 0.17R? What if the average loss is 1.2R due to slippage? How does a trailing stop change these inputs?

**Trap:** Quoting full Kelly as the position size.

### [Hard] Why does betting double Kelly produce zero growth, and what does that imply for sizing under parameter uncertainty?

Log-growth g(f) is concave with maximum at f* and returns to zero at roughly 2f* (for W = 0.5, R = 2, g(0.5) = 0). Overshooting the optimum is penalised more than undershooting by the same distance, because the downside term ln(1 - f) falls faster than the upside gains. If my estimate of edge is wrong by 2x in the optimistic direction, my "full Kelly" is really double Kelly and I earn nothing while suffering large drawdowns. So under uncertainty I bias toward under-betting: fractional Kelly or flat percentage risk, and recompute with conservative estimates.

**Cross-questions to expect:** What is Kelly for multiple simultaneous bets? How does correlation change it? What about continuous (non-binary) returns?

**Trap:** Believing Kelly maximises expected profit. It maximises expected log wealth (geometric growth), which already embeds risk aversion.

## 7. Takeaways & Connections

- Express outcomes in R; strategy quality is expectancy = W x R - (1 - W), net of costs.
- Break-even win rate is 1 / (1 + R): 50% at 1:1, 33% at 1:2, 25% at 1:3.
- Kelly f* = W - (1 - W) / R is the growth-optimal bet; at 2x Kelly growth is zero.
- Use quarter to half Kelly or a flat 0.5% to 2% risk, since the edge estimate is noisy.
- Targets come from structure; R:R is a filter on the trade, not a number to engineer.

**Connections:** [Position Sizing](01-position-sizing-and-risk-per-trade.md) | [Drawdown and Portfolio Risk](03-drawdown-and-portfolio-risk.md) | [Leverage, Margin and Risk of Ruin](04-leverage-margin-and-risk-of-ruin.md) | [Trading as a Probabilistic Business](../00-overview/01-trading-as-a-probabilistic-business.md) | [Backtesting Basics](../10-backtesting-and-systematic-trading/01-backtesting-basics.md) | [Trading Journal](../09-psychology-and-discipline/04-trading-journal-and-performance-review.md)
