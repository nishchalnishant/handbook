---
module: "Trading / Psychology and Discipline"
topic: "Trading Journal and Performance Review"
subtopic: "What to log; win rate, average win/loss, expectancy, profit factor, R-multiples, MAE/MFE, drawdown; review cadence and a pandas analyzer"
prerequisites: ["03-revenge-trading-and-overtrading.md"]
difficulty: "intermediate"
tags: ["journal", "expectancy", "profit-factor", "r-multiple", "mae-mfe", "pandas"]
status: "unread"
---

# Trading Journal and Performance Review

```mermaid
flowchart LR
    A["Log trade"] --> B["Compute R, MAE, MFE"]
    B --> C["Segment by setup, time, emotion"]
    C --> D["Find leak"]
    D --> E["One change"]
    E --> F["Re-test over 20+ trades"]
    F --> A
```

## 1. The Problem & Intuition

Memory is a poor database. We remember the vivid winner and forget the fourth small loss, and we attribute losses to the market and wins to skill. Without a written record you cannot tell whether your edge is real, where it lives, or what is quietly destroying it. A journal makes the process observable: it replaces "I think pullbacks work for me" with "pullback entries have +0.62R expectancy over 48 trades and breakouts have -0.15R over 31".

It also supplies accountability. Writing "I broke my rule because..." forces honesty and exposes the pattern, such as losing in the first 15 minutes after the open or revenge trading after two losses. A journal is for learning, not for justification: "the market was manipulated" teaches nothing, while "I placed my stop at the obvious low; next time I will use a buffer" does.

## 2. First-Principles Mechanics

### What to record

For each trade: instrument, timeframe, setup type and key level; entry price, time, and reason; exit price, time and reason (stop, target, manual); P&L in dollars and in R; emotional state (calm, anxious, revenge, FOMO); rule adherence (yes/no, and what broke); optionally a chart screenshot at entry. It takes about two minutes and pays back in pattern recognition.

### The metrics

R is the initial risk on a trade. A trade that risks $500 and makes $1,000 is +2R. Working in R makes trades comparable regardless of position size.

| Metric | Formula | Reading |
|---|---|---|
| Win rate | wins / trades | Meaningless alone; 90% with huge losers loses money |
| Average win / average loss | mean R of winners; mean R of losers | Payoff ratio |
| Expectancy | win% x avg win R - loss% x avg loss R (equivalently mean R) | Positive means edge; average R per trade |
| Profit factor | gross profit / gross loss | Greater than 1 is profitable; below roughly 1.3 is fragile after costs |
| Max drawdown | largest peak-to-trough fall in equity | Tolerance check |
| MAE | Maximum Adverse Excursion: worst unrealized loss during the trade | Shows whether stops are too tight or too loose |
| MFE | Maximum Favorable Excursion: best unrealized profit during the trade | Shows whether exits leave money behind or targets are unrealistic |

MAE/MFE diagnose exits. If winners rarely go more than 0.3R against you before working, a stop at -1R is wider than needed. If winners often reach +2R MFE but close at +1R, the exit is giving back profit (a fear signature). If many losers had MFE above +1R before reversing, you may need a breakeven or partial rule.

### Review cadence

Per trade: log right after (or at day end). Weekly: win rate, average R, number of trades, rule breaks; one small adjustment at most. Monthly: expectancy, drawdown, best and worst trades, breakdown by setup, instrument and time of day. Change one thing at a time and observe it over 20 or more trades, otherwise you cannot attribute the change.

## 3. Worked Numerical / Trace Example

Ten trades in R: +2.1, -1.0, -1.0, +3.0, -1.0, +0.8, -1.0, +1.9, -0.6, +2.4.

Wins: 2.1 + 3.0 + 0.8 + 1.9 + 2.4 = 10.2R over 5 trades, average 2.04R. Losses: -1.0, -1.0, -1.0, -1.0 and -0.6 total -4.6R over 5 trades, average 0.92R.

Win rate = 5/10 = 50%. Expectancy = 0.5 x 2.04 - 0.5 x 0.92 = 1.02 - 0.46 = +0.56R per trade, equal to (10.2 - 4.6) / 10. Profit factor = 10.2 / 4.6 = 2.22. At $500 per R, that is $280 per trade or $2,800 over the sample.

A sample of ten is far too small to trust (the standard error of the mean R is large), but the arithmetic shows the process. MAE/MFE example: a long entered at 100, stop 96 (1R = 4). Price dipped to 98.4 (MAE = 1.6 / 4 = 0.4R) and peaked at 108.4 (MFE = 2.1R) before you exited at 104 (+1R). You gave back 1.1R of open profit, a candidate fear pattern if this repeats.

## 4. Minimal Code / Config / Execution Pattern

A pandas analyzer for a journal CSV with columns `setup`, `r`, `mae_r`, `mfe_r`, `followed_plan`, `emotion`.

```python
import pandas as pd

def summarize(df: pd.DataFrame) -> dict:
    wins = df[df["r"] > 0]["r"]
    losses = df[df["r"] < 0]["r"]
    win_rate = len(wins) / len(df)
    avg_win = wins.mean() if len(wins) else 0.0
    avg_loss = -losses.mean() if len(losses) else 0.0
    gross_loss = -losses.sum()
    equity = df["r"].cumsum()
    drawdown = (equity - equity.cummax()).min()
    return {
        "trades": len(df),
        "win_rate": round(win_rate, 3),
        "avg_win_r": round(avg_win, 2),
        "avg_loss_r": round(avg_loss, 2),
        "expectancy_r": round(df["r"].mean(), 3),
        "profit_factor": round(wins.sum() / gross_loss, 2) if gross_loss else float("inf"),
        "max_drawdown_r": round(drawdown, 2),
        "avg_mfe_r": round(df["mfe_r"].mean(), 2),
        "avg_mae_r": round(df["mae_r"].mean(), 2),
    }

def report(df: pd.DataFrame) -> pd.DataFrame:
    by_setup = df.groupby("setup")["r"].agg(["count", "mean", "sum"])
    by_plan = df.groupby("followed_plan")["r"].agg(["count", "mean"])
    by_emotion = df.groupby("emotion")["r"].agg(["count", "mean"])
    return by_setup, by_plan, by_emotion

df = pd.DataFrame({
    "setup": ["pullback", "breakout"] * 5,
    "r": [2.1, -1.0, -1.0, 3.0, -1.0, 0.8, -1.0, 1.9, -0.6, 2.4],
    "mae_r": [0.4, 1.0, 1.0, 0.3, 1.0, 0.5, 1.0, 0.2, 0.6, 0.4],
    "mfe_r": [2.6, 0.4, 0.2, 3.4, 0.5, 1.5, 0.3, 2.2, 0.4, 2.8],
    "followed_plan": [True, True, False, True, True, True, False, True, True, True],
    "emotion": ["calm", "calm", "revenge", "calm", "fomo", "calm", "revenge", "calm", "calm", "calm"],
})
print(summarize(df))
```

Always compare `followed_plan == True` with `False` first: if rule-breaking trades have far worse mean R, your problem is execution, not the strategy.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Journaling skipped after bad days | Gaps exactly when losses cluster | Avoidance | Log in a fixed post-session routine; no new trades until logged |
| Win-rate worship | Celebrating 70% while P&L is flat | Ignoring payoff | Track expectancy and profit factor together |
| Small-sample conclusions | Changing system after 10 trades | Recency bias | Minimum 20-30 trades per bucket before changes |
| Over-segmentation | Many setups, 3 trades each | Data mining | Few buckets; test changes forward |
| Missing MAE/MFE | Cannot judge stops or exits | Only logging entry/exit | Record extremes from chart or platform |
| Blame narrative | "Manipulation" entries | Ego protection | Record the controllable action instead |

**What breaks first in practice:** consistency of logging. Most journals die within weeks because they are too long. Keep the entry short (setup, R, plan followed yes/no, emotion) and add detail only for outliers.

## 6. Interview Angles

### [Easy] Why is win rate insufficient?
A strategy can win 90% of trades and lose money if the 10% losers are much larger than the winners. Expectancy and profit factor combine frequency with payoff.

**Cross-questions to expect:** What win rate breaks even at 1:2 R:R? (33.3%.) Which is more robust, high win rate or high payoff?
**Trap:** Quoting win rate as a performance measure by itself.

### [Medium] Compute expectancy and profit factor: 40% win rate, average win 2.5R, average loss 1R.
Expectancy = 0.4 x 2.5 - 0.6 x 1 = 1.0 - 0.6 = +0.4R. Profit factor = (0.4 x 2.5) / (0.6 x 1) = 1.0 / 0.6 = 1.67. Over 100 trades at $500 per R that is +$20,000 before costs.

**Cross-questions to expect:** How do costs of 0.1R per trade change it? (Expectancy 0.3R.) What sample size do you need to trust it?
**Trap:** Forgetting that losers also cost fees, or using dollar P&L across different size.

### [Hard] Your journal shows winners with MFE averaging 2.4R but average realized win of 1.3R, and losers with MAE of 1R and MFE of 0.2R. What do you change?
The gap of 1.1R between MFE and realized win suggests exits give back profit, so test a defined target or trailing rule (one change). Losers never go meaningfully in profit, so the stop is not the issue and a breakeven rule would not have helped. Apply the single change for 20+ trades and compare mean R and MFE capture ratio (realized / MFE).

**Cross-questions to expect:** How do you guard against MFE hindsight bias? What if a trailing stop lowers win rate?
**Trap:** Assuming you could have captured full MFE; it is an upper bound, not an achievable target.

## 7. Takeaways & Connections

- Log setup, R, exit reason, emotion and rule adherence for every trade, briefly.
- Expectancy = mean R; profit factor = gross profit / gross loss; both beat win rate.
- MAE tunes stops; MFE tunes exits; capture ratio shows leakage.
- Review weekly and monthly; change one thing and test over 20+ trades.
- Compare plan-followed with plan-broken trades before touching the strategy.

**Connections:** [Trading Plan and Cognitive Biases](02-trading-plan-and-cognitive-biases.md) | [Common Beginner Mistakes](05-common-beginner-mistakes.md) | [Risk-Reward and Expectancy](../08-risk-management/02-risk-reward-expectancy-and-kelly.md) | [Backtesting Basics](../10-backtesting-and-systematic-trading/01-backtesting-basics.md) | [Probabilistic Business](../00-overview/01-trading-as-a-probabilistic-business.md)
