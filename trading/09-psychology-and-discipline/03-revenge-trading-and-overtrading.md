---
module: "Trading / Psychology and Discipline"
topic: "Revenge Trading and Overtrading"
subtopic: "Tilt after losses, size escalation math, trade-frequency cost drag, cooling-off and daily loss limits"
prerequisites: ["02-trading-plan-and-cognitive-biases.md"]
difficulty: "intermediate"
tags: ["psychology", "revenge-trading", "overtrading", "daily-loss-limit", "tilt"]
status: "unread"
---

# Revenge Trading and Overtrading

```mermaid
flowchart TD
    A["Loss"] --> B{"Rule-based pause?"}
    B -->|"No"| C["Urge to get it back"]
    C --> D["Larger size, looser setup"]
    D --> E["Bigger loss"]
    E --> C
    B -->|"Yes: cooling-off, daily limit"| F["Review checklist"]
    F --> G["Next valid setup only"]
```

## 1. The Problem & Intuition

A loss in a probabilistic business is a normal cost, but it does not feel normal. After a stop-out, the brain frames the missing money as something taken from you that can be recovered right now, by the same market. That framing produces revenge trading: entering immediately after a loss (or a string of losses) with the goal of getting the money back, usually with larger size or looser rules. The market has no memory of your loss and no obligation to repay it; the trade that follows is not a setup, it is a bet driven by an emotion.

Overtrading is the quieter sibling. It means taking too many trades, either trades that fail your criteria or trades in conditions where your edge does not apply (low volatility, no clear level). It is driven by boredom, by FOMO, and sometimes by the same need to be "doing something" after a loss. Revenge trading is a spike in size and frequency after losses; overtrading is a chronic excess of low-quality activity. Both are discipline failures that the plan can prevent with mechanical limits, because willpower is least available exactly when they strike.

## 2. First-Principles Mechanics

### Why revenge sizing is so damaging

Equity after a sequence of losses compounds multiplicatively. Losing 1% four times leaves 0.99^4 = 96.06% of equity. Doubling risk after each loss (1%, 2%, 4%, 8%) leaves 0.99 x 0.98 x 0.96 x 0.92 = 85.69%. Recovery requires a gain of 1/equity - 1: 4.1% for the disciplined path, 16.7% for the doubling path. The revenge trader needs four times as much to repair, while their decision quality is lowest. Sizing up also raises ruin risk (see the risk-of-ruin lesson): a single revenge trade can carry 2x or 3x the normal size, so one error equals several normal losses.

### Why overtrading drains edge

Every trade pays costs (spread, commission, slippage) and carries risk. If your best setups have a gross edge of +0.30R and costs of 0.05R per trade, the net is +0.25R. Marginal "meh" trades with a gross edge near zero or negative have costs on top, so their net is negative. Total daily expectancy is the sum, so adding trades is not free; it is only good if each addition has positive net expectancy. Overtrading also causes mental fatigue, degrading the later trades further.

### The mechanical defenses

| Defense | Rule example | What it prevents |
|---|---|---|
| Cooling-off timer | No new trade for 30-60 minutes after a loss | Impulsive re-entry |
| Daily loss limit | Stop for the day at -2% | Runaway drawdown, escalation |
| Max trades per day | Cap at 3-5 | Forcing marginal setups |
| Consecutive-loss stop | After 3 straight losses, stop or reduce | Tilt cascade |
| Fixed size | Never increase risk after a loss | Doubling-down math |
| Journal tag | Mark "revenge" and "meh" trades | Pattern discovery |

"No setup" is a valid outcome. Days with zero trades are normal for a selective strategy.

## 3. Worked Numerical / Trace Example

Account $50,000, 1% risk = $500 per R. Escalation trace after a normal first loss:

| Trade | Risk % | Risk $ | Result | Equity |
|---|---|---|---|---|
| 1 (plan) | 1% | 500 | loss | 49,500.00 |
| 2 (revenge) | 2% | 990 | loss | 48,510.00 |
| 3 (revenge) | 4% | 1,940.40 | loss | 46,569.60 |
| 4 (revenge) | 8% | 3,725.57 | loss | 42,844.03 |

Equity falls 14.3% in four trades. Disciplined flat 1% leaves 50,000 x 0.9606 = 48,030, a 3.9% loss. With the daily limit of 2%, trading halts after the second 1% loss at about 49,005 (-2%), capping the damage.

Overtrading drag. Suppose 3 A+ setups per day have +0.30R gross; costs 0.05R each. Net per A+ trade is +0.25R, so +0.75R/day. Add 7 "meh" trades at -0.05R gross: net -0.10R each, -0.70R. Total +0.05R per day, or just $25 per day at $500 per R, versus $375 for the selective trader. The extra seven trades erase 93% of the day's profit.

## 4. Minimal Code / Config / Execution Pattern

A session guard that enforces cooling-off, daily loss limit and trade cap, so the decision is not left to willpower:

```python
from datetime import datetime, timedelta

class SessionGuard:
    def __init__(self, max_trades=4, daily_loss_r=-2.0, cooloff_min=30,
                 max_consec_losses=3):
        self.max_trades = max_trades
        self.daily_loss_r = daily_loss_r
        self.cooloff = timedelta(minutes=cooloff_min)
        self.max_consec = max_consec_losses
        self.trades = []          # list of (time, r_multiple)

    def record(self, when, r):
        self.trades.append((when, r))

    def can_trade(self, now):
        if len(self.trades) >= self.max_trades:
            return False, "trade cap reached"
        if sum(r for _, r in self.trades) <= self.daily_loss_r:
            return False, "daily loss limit hit"
        streak = 0
        for _, r in reversed(self.trades):
            if r < 0:
                streak += 1
            else:
                break
        if streak >= self.max_consec:
            return False, "consecutive-loss stop"
        if self.trades and self.trades[-1][1] < 0 and now - self.trades[-1][0] < self.cooloff:
            return False, "cooling-off"
        return True, "ok"

g = SessionGuard()
t0 = datetime(2026, 1, 5, 9, 45)
g.record(t0, -1.0)
print(g.can_trade(t0 + timedelta(minutes=10)))   # cooling-off
print(g.can_trade(t0 + timedelta(minutes=40)))   # ok
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Immediate re-entry | Trade within minutes of a stop-out | Need to recover the loss | Timer and checklist before next entry |
| Size escalation | Risk above plan after losses | Doubling to recover faster | Fixed risk %, never conditioned on P&L |
| Rule abandonment | Stops moved, targets ignored | Emotional state overrides plan | Daily loss limit, stop for the day |
| Boredom trading | Many trades in quiet markets | Need for activity | Treat as business; define no-trade conditions |
| FOMO chasing | Entries far from levels | Missing a prior move | "There will be other setups"; skip |
| Trade-count drift | Cost drag, lower win rate | Marginal setups | Cap trades; tag A+ vs meh in journal |

Tradeoff: a hard daily limit sometimes stops you before a good late setup. That cost is small and bounded; the cost of tilt is unbounded.

**What breaks first in practice:** the cooling-off rule, since it is soft. Traders agree to it calm and ignore it hot. Put it on a hard stop where possible: a broker platform lockout, closing the terminal, or a partner who must approve re-entry.

## 6. Interview Angles

### [Easy] What is revenge trading and how do you prevent it?
Trading right after a loss to win the money back, usually larger or looser. Prevent it with a cooling-off period (30-60 minutes), a maximum daily loss (for example 2%), awareness of the "I need to get that back" thought as a signal to step away, and journaling it.

**Cross-questions to expect:** Does a daily limit hurt performance? How do you tag it in the journal?
**Trap:** Treating it as willpower rather than a rule.

### [Medium] A trader doubles risk after each loss: 1%, 2%, 4%, 8%. After four losses what is equity and what gain is needed to recover?
Equity = 0.99 x 0.98 x 0.96 x 0.92 = 0.8569, so -14.3%. Required gain is 1/0.8569 - 1 = 16.7%. Flat 1% sizing would have left 96.06% needing only 4.1%.

**Cross-questions to expect:** What is the probability of four straight losses at 50% win rate? (6.25%.) How does a daily limit change it?
**Trap:** Using simple addition (15% loss) rather than compounding.

### [Hard] Your desk's trader makes 10 trades per day with +0.05R net on average, and the A+ subset of 3 trades has +0.25R net. Argue for or against a trade cap.
Total expectancy per day with 10 trades is 0.5R. A+ only yields 0.75R. Therefore the other 7 trades have total -0.25R, about -0.036R each net. The cap raises total edge, lowers variance and costs, and lowers fatigue. Verify on a sample (20+ days) that A+ classification is not hindsight.

**Cross-questions to expect:** How do you define A+ without bias? What if volume is low?
**Trap:** Optimizing trade count without checking if the classification is made before the trade.

## 7. Takeaways & Connections

- Revenge trading is size and frequency driven by the wish to recover; the market owes you nothing.
- Doubling after four 1% losses leaves 85.7% of equity and needs 16.7% to recover.
- Overtrading is a cost problem plus a quality problem: marginal setups with near-zero gross edge are net negative.
- Use hard limits: cooling-off, daily loss at -2%, trade cap, consecutive-loss stop.
- Journal "revenge" and "meh" trades to reveal patterns.

**Connections:** [Emotional Discipline](01-emotional-discipline-fear-and-greed.md) | [Trading Journal](04-trading-journal-and-performance-review.md) | [Drawdown and Portfolio Risk](../08-risk-management/03-drawdown-and-portfolio-risk.md) | [Leverage and Risk of Ruin](../08-risk-management/04-leverage-margin-and-risk-of-ruin.md) | [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md)
