---
module: "Trading / Psychology and Discipline"
topic: "Trading Plan and Cognitive Biases"
subtopic: "Written trading plan components; loss aversion with prospect theory numbers, disposition effect, confirmation, recency, anchoring, overconfidence"
prerequisites: ["01-emotional-discipline-fear-and-greed.md"]
difficulty: "intermediate"
tags: ["psychology", "trading-plan", "cognitive-bias", "prospect-theory", "loss-aversion"]
status: "unread"
---

# Trading Plan and Cognitive Biases

```mermaid
flowchart LR
    A["Written plan"] --> B["Pre-commit entry, stop, target, size"]
    B --> C["Bias hits mid-trade"]
    C -->|"Plan exists"| D["Execute rule"]
    C -->|"No plan"| E["Bias decides"]
    D --> F["Review with data"]
    E --> G["Disposition effect, anchoring, revenge"]
```

## 1. The Problem & Intuition

Humans did not evolve to evaluate a stream of small probabilistic bets. We evolved to react to the immediate threat or reward, remember vivid recent events, and defend our existing beliefs. Those shortcuts are efficient in daily life and systematically expensive in markets. A trader with no written plan is not trading discretion; they are trading whichever bias happens to be loudest in the moment.

The trading plan is the countermeasure. It converts judgment made under stress into judgment made when calm, and it gives you something concrete to audit. The plan is a contract with yourself: when tempted to break it, ask "would I have written this exception when I was calm?" If the answer is no, the exception is a bias speaking.

## 2. First-Principles Mechanics

### The plan

A usable plan is short and specific enough that two people would take the same trade from it.

| Component | What to write | Example |
|---|---|---|
| Markets and timeframes | Instruments and which timeframe does what | Index futures; 4H structure, 1H entry |
| Setup criteria | Exact entry conditions | Pullback to 20 EMA in HH/HL uptrend, bullish engulfing, enter on break of engulfing high |
| Risk | Risk per trade, max open positions, max daily loss | 1% per trade, 3 positions, stop for the day at -2% |
| Entry | Order type and trigger | Stop-limit above engulfing high |
| Exit | Stop placement, target, trailing | Stop below HL, target 2R or next resistance |
| When NOT to trade | Excluded conditions | First 15 minutes, before major news, after 3 consecutive losses, when sick or emotionally off |
| Review | Cadence and revision rules | Weekly journal review; revise quarterly or after a drawdown with an identified cause |

Revise the plan only after review with data (journal, backtest), never mid-trade.

### The biases

Loss aversion is the best quantified. In prospect theory (Kahneman and Tversky) value is measured relative to a reference point, with a loss weighing more than an equal gain. A common parameterization is v(x) = x^0.88 for gains and v(x) = -2.25 x (-x)^0.88 for losses. The loss coefficient of about 2.25 means a loss hurts roughly twice as much as the same gain pleases. Consequences in trading: holding losers (realizing the loss is painful, so hope substitutes for a stop) and cutting winners early (locking in the pleasant gain). The combination is the disposition effect.

Confirmation bias is seeking evidence that supports the position you already hold, such as reading only bullish commentary when long. Recency bias overweights the latest few trades ("three wins, I am on a roll" or "three losses, the system is broken"). Anchoring fixates on an arbitrary price such as your entry ("I will sell when it gets back to my entry"). Overconfidence raises size or lowers standards after a streak. FOMO is the fear of missing a move, leading to late entries.

| Bias | Mistake it causes | Mitigation |
|---|---|---|
| Loss aversion / disposition effect | Hold losers, cut winners | Stop and target defined before entry; think in probabilities |
| Confirmation | One-sided research | Seek opposite views; define invalidation first |
| Recency | Size or system changes after 3 trades | Each trade independent; judge over 20-30+ trades |
| Anchoring | Exits tied to entry price | Use structure (support/resistance) and plan levels |
| Overconfidence | Larger size after streaks | Fixed risk %, same criteria always |
| FOMO | Chasing | "No trade" is acceptable |

## 3. Worked Numerical / Trace Example

Prospect values. A $100 gain has value 100^0.88 = about 57.5. A $100 loss has value -2.25 x 57.5 = about -129.5. Now ask what coin flip a loss-averse person accepts: risk $100 to win X at 50/50. Indifference needs X^0.88 = 129.5, so X = 129.5^(1/0.88) = about $251. A prospect-theory trader demands roughly 2.5:1 payoff to accept a fair coin flip, which explains why they refuse valid 1.5R setups and why they cut winners at +1R to "bank" value.

The disposition effect in R terms. Suppose a setup truly wins 60% of the time with +1.5R winners and -1R losers: expectancy = 0.6 x 1.5 - 0.4 x 1 = +0.50R. A disposition-affected trader cuts winners at +0.8R and lets losers run to -1.8R while hoping. With the same 60% win rate: 0.6 x 0.8 - 0.4 x 1.8 = 0.48 - 0.72 = -0.24R. Over 50 trades at $500 per R that is +$12,500 for the plan against -$6,000 for the biased version, a gap of $18,500 from behavior alone.

Recency in numbers. If the true win rate is 50%, the chance of 3 losses in a row is 12.5% per window; that is routine, not evidence of a broken system. Dropping a positive-expectancy system after a normal 3-loss streak locks in the drawdown and forfeits the recovery.

## 4. Minimal Code / Config / Execution Pattern

A plan is most useful as a checklist that can be diffed and reviewed. Here is a compact machine-readable version, plus the prospect-theory function to quantify your own "required payoff".

```python
def prospect_value(x, alpha=0.88, lam=2.25):
    return x ** alpha if x >= 0 else -lam * ((-x) ** alpha)

def required_gain(loss, alpha=0.88, lam=2.25):
    """Gain that offsets a loss in a 50/50 bet, per prospect value."""
    return (lam * loss ** alpha) ** (1 / alpha)

print(round(prospect_value(100), 1))    # 57.5
print(round(prospect_value(-100), 1))   # -129.5
print(round(required_gain(100)))        # 251
```

```yaml
trading_plan:
  markets: ["ES futures"]
  timeframes: {structure: "4H", entry: "1H"}
  setup: "pullback to 20 EMA, HH/HL, bullish engulfing, enter on break of engulfing high"
  risk: {per_trade_pct: 1.0, max_positions: 3, max_daily_loss_pct: 2.0}
  exit: {stop: "below HL", target_r: 2.0}
  no_trade: ["first 15 min", "30 min before major news", "after 3 straight losses", "sick or emotional"]
  review: {journal: "weekly", plan_revision: "quarterly or after explained drawdown"}
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Vague plan | Different trade each day from same setup | Unspecified entry/exit | Rewrite until two people would trade identically |
| Disposition effect | Winners average below plan R, losers above 1R | Loss aversion (about 2.25x) | Pre-set stop and target; log R of every trade |
| Confirmation | Ignoring invalidation level | Seeking supportive evidence | Write invalidation before entry; read the bear case |
| Recency | Abandoning system after normal streak | Small-sample overreaction | Minimum sample (for example 30 trades) before changes |
| Overconfidence | Size creep after wins | Misreading luck as skill | Fixed risk %; size changes only by written rule |
| Anchoring | Holding until "breakeven" | Entry price as reference point | Exit by structure, not by entry |

**What breaks first in practice:** the plan survives until the first painful drawdown. The "when NOT to trade" section is the first to be ignored, usually after losses, which is exactly when it matters most.

## 6. Interview Angles

### [Easy] Name the main cognitive biases and one mitigation each.
Loss aversion (pre-define stop and target), confirmation (seek opposite views, define invalidation), recency (each trade independent), anchoring (use structure not entry), overconfidence (fixed risk %), FOMO (no trade is fine).

**Cross-questions to expect:** Which one is hardest to detect in your own data? Which shows up in the average loss?
**Trap:** Listing biases without tying each to a measurable statistic or rule.

### [Medium] What is the disposition effect and how would you prove a trader has it?
The tendency to sell winners too soon and hold losers too long, driven by the asymmetry in value between gains and losses. In the journal, compare average holding time of winners versus losers, and average win versus average loss in R. A trader with a 60% win rate whose winners average 0.8R and losers 1.8R has expectancy -0.24R despite winning most trades.

**Cross-questions to expect:** How does a high win rate mask it? Does a trailing stop fix it?
**Trap:** Judging by win rate alone.

### [Hard] Using prospect theory numbers, explain why a trader rejects a 50/50 bet risking 1R to win 2R.
With lambda = 2.25 and alpha = 0.88, the subjective value of -1R is about -2.25 times the value of +1R. The indifference payoff is about 2.5R, so a 2R winner has negative subjective value even though its objective EV is +0.5R. The trader therefore skips good setups or cuts winners. The fix is to evaluate the trade as one of a large series and size so a single loss is small relative to equity.

**Cross-questions to expect:** How does frequent evaluation (checking P&L constantly) worsen this? Can you reduce loss aversion by decreasing size?
**Trap:** Claiming prospect theory proves the trader is irrational; it describes behavior and implies process fixes.

## 7. Takeaways & Connections

- A written plan converts calm-state decisions into stress-state execution.
- Loss aversion of roughly 2.25x explains why traders demand about 2.5:1 payoffs and cut winners.
- The disposition effect can turn a 60% win rate system into -0.24R expectancy.
- Judge systems over meaningful samples; 3-loss streaks at 50% win rate happen 12.5% of the time per window.
- Revise the plan only on review with data.

**Connections:** [Emotional Discipline](01-emotional-discipline-fear-and-greed.md) | [Revenge Trading and Overtrading](03-revenge-trading-and-overtrading.md) | [Trading Journal](04-trading-journal-and-performance-review.md) | [Risk-Reward and Expectancy](../08-risk-management/02-risk-reward-expectancy-and-kelly.md) | [Trading as a Probabilistic Business](../00-overview/01-trading-as-a-probabilistic-business.md)
