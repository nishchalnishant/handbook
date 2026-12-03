---
module: "Trading / Trading Strategies"
topic: "Trading Strategies Module"
subtopic: "Six strategy families by holding period, regime and cost sensitivity, plus a selection guide"
prerequisites: ["../06-advanced-concepts/01-multiple-timeframe-analysis.md"]
difficulty: "intermediate"
tags: ["strategies", "module-readme", "regime", "holding-period", "cost-sensitivity"]
status: "unread"
---

# Trading Strategies

Chart patterns, indicators and market structure are ingredients; a strategy is the complete recipe that turns them into trades. A strategy fixes when to enter, where the stop goes, how the trade exits, how large the position is, and which market conditions it is allowed to run in. This module covers six families that differ mainly in how long they hold and what kind of market they need: trend following, breakouts, mean reversion, swing trading, position trading and scalping.

The unifying idea is that no strategy is universally good. Each earns in one regime and bleeds in another, and each has a characteristic payoff shape: trend following and breakouts lose often and win big, mean reversion wins often and loses big when wrong, and scalping lives or dies on costs. Choosing a strategy means matching holding period, regime and your own temperament, then testing it with realistic costs and a one-bar lag on every signal so the backtest cannot see the future.

## Lessons

| # | Lesson | What you learn |
|---|---|---|
| 1 | [Trend Following](01-trend-following.md) | Pullback and break-of-structure entries, trailing stops, why a 40 percent win rate can pay |
| 2 | [Breakout Strategies](02-breakout-strategies.md) | Close and volume confirmation, retests, measured moves, false-breakout handling |
| 3 | [Mean Reversion](03-mean-reversion.md) | Fading extremes at levels, regime filters, negative skew, time stops |
| 4 | [Swing Trading](04-swing-trading.md) | Multi-day pullback, level and breakout setups, time stops, gap risk |
| 5 | [Position Trading](05-position-trading.md) | Weekly trend alignment, wide stops with small size, correlation risk |
| 6 | [Scalping Strategies](06-scalping-strategies.md) | Tick arithmetic, break-even win rate with costs, slippage, daily caps |

## Strategy Comparison

| Strategy | Typical holding period | Win rate profile | Payoff shape | Best regime | Cost sensitivity |
|---|---|---|---|---|---|
| Trend following | Days to months | 40 to 50 percent | Positive skew, 2 to 4R winners | Trending, high ADX | Low to moderate |
| Breakout | Hours to weeks | 35 to 50 percent | Positive skew, 1.5 to 3R | Contraction into expansion | Moderate (slippage on entry) |
| Mean reversion | Minutes to days | 55 to 65 percent | Negative skew, 0.5 to 1.5R winners | Ranging, low ADX | Moderate to high (small targets) |
| Swing trading | Days to weeks | 40 to 55 percent | Roughly 1:2 to 1:3 | Trend pullbacks, defined ranges | Low to moderate; gap risk |
| Position trading | Weeks to months | 30 to 45 percent | Positive skew, 2 to 5R | Major multi-month trends | Low |
| Scalping | Seconds to minutes | 55 to 70 percent needed | Roughly 0.5:1 to 1:1 | High liquidity, active sessions | Very high |

Win rate ranges are working figures for typical, well-defined rule sets, not guarantees; your own tested numbers always override them.

## Choosing a Strategy

Start from the market, not from the method. Classify the regime first: trending, ranging or compressing. Trend strategies need trends, mean reversion needs ranges, and breakouts need compression. Then match the horizon to your life: scalping demands screen time and fast execution, swing trading fits part-time schedules, and position trading suits people who can tolerate wide stops and long waits. Finally choose by temperament: trend following asks for patience through many small losses; mean reversion asks for the discipline to take a stop after a string of wins.

Whatever the choice, every trade passes the same gate: higher-timeframe agreement, a level or structure, a defined stop before entry, a target with R:R of at least 1:1.5, size computed from risk and stop distance, and a calm mental state. Log each trade with setup, entry, exit, stop, target, P&L in dollars and R, and whether you followed the plan, then review weekly and monthly by setup type.

## Prerequisites and Next

**Prerequisites:** [Multiple Timeframe Analysis](../06-advanced-concepts/01-multiple-timeframe-analysis.md), [Trend and Market Structure](../02-price-action/01-trend-and-market-structure.md), [Trend Indicators](../05-indicators/01-trend-indicators.md).

**Next:** [Position Sizing and Risk per Trade](../08-risk-management/01-position-sizing-and-risk-per-trade.md), then [Backtesting Basics](../10-backtesting-and-systematic-trading/01-backtesting-basics.md), and the [Pre-Trade Checklist](../13-interview-prep/01-pre-trade-checklist-and-rules.md).
