---
module: "Trading / Risk Management"
topic: "Module Overview"
subtopic: "Position sizing, expectancy and Kelly, drawdown and portfolio risk, leverage and risk of ruin"
prerequisites: ["../07-trading-strategies/README.md"]
difficulty: "beginner"
tags: ["risk-management", "position-sizing", "drawdown", "leverage", "module-readme"]
status: "unread"
---

# Risk Management

Every trading strategy, however good, spends part of its life losing. Risk management decides whether those periods are a cost of doing business or the end of the account. A trader with a modest edge and strict sizing survives long enough for the edge to show up; a trader with a strong edge and reckless sizing often never finds out. This is why professionals describe the job as managing losses and letting profits take care of themselves.

The four lessons build one chain. Position sizing converts a stop distance into a share count so that every loss costs the same fraction of equity. Expectancy and Kelly tell you whether the trade is worth taking and how much edge you actually have. Drawdown and portfolio risk show how single-trade risk aggregates across a book and why recovery gets nonlinearly harder. Leverage, margin and risk of ruin show how borrowed exposure turns a drawdown into a forced liquidation, and how fast ruin probability falls as risk per trade shrinks.

| # | Lesson | What you learn |
|---|---|---|
| 1 | [Position Sizing and Risk Per Trade](01-position-sizing-and-risk-per-trade.md) | Stop-first sizing, forex and futures point values, options max-loss sizing, open-risk and daily-loss caps |
| 2 | [Risk-Reward, Expectancy and Kelly](02-risk-reward-expectancy-and-kelly.md) | R-multiples, break-even win rate, expectancy, Kelly and fractional Kelly |
| 3 | [Drawdown and Portfolio Risk](03-drawdown-and-portfolio-risk.md) | Recovery asymmetry, losing streaks, de-risking rules, correlation and portfolio heat |
| 4 | [Leverage, Margin and Risk of Ruin](04-leverage-margin-and-risk-of-ruin.md) | Margin calls, liquidation distance, gap risk, risk-of-ruin formula and simulation |

**Prerequisites:** [Trading as a Probabilistic Business](../00-overview/01-trading-as-a-probabilistic-business.md) and [Order Types](../01-market-basics/04-order-types.md), plus a structural way to place stops from [Price Action](../02-price-action/01-trend-and-market-structure.md).

**Next:** [Psychology and Discipline](../09-psychology-and-discipline/01-emotional-discipline-fear-and-greed.md), where the rules you set here are tested under emotion; and the [Pre-Trade Checklist](../13-interview-prep/01-pre-trade-checklist-and-rules.md), which condenses them for daily use.
