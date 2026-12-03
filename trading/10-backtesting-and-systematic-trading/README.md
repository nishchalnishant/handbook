---
module: "Trading / Backtesting and Systematic Trading"
topic: "Backtesting and Systematic Trading Module Overview"
subtopic: "Backtesting, robustness, walk-forward, tooling, data and broker APIs, automation"
prerequisites: ["../08-risk-management/README.md"]
difficulty: "intermediate"
tags: ["backtesting", "systematic-trading", "algo-trading", "module-overview"]
status: "unread"
---

# Backtesting and Systematic Trading

Every trading idea needs a way to be killed cheaply. Backtesting runs your rules over historical data to estimate win rate, expectancy, drawdown and trade count before real money is at risk. Done well, it validates an edge; done poorly, it manufactures false confidence through lookahead, survivorship, ignored costs and overfitting. This module teaches how to build a pessimistic simulator, how to tell skill from curve-fitting, and how to validate out-of-sample and live before scaling.

The second half moves from research to operation. Systematic trading means rules and code generate signals and often send orders themselves, so data quality, broker APIs, idempotent order handling, risk limits, kill switches and monitoring become part of the strategy. The stack is deliberately simple: Python, pandas, a backtesting library, a data source and, for live trading, a broker API. Start with the backtest and add automation only when the strategy and its execution are understood.

## Lessons

| # | Lesson | What you learn |
|---|---|---|
| 1 | [Backtesting Basics](01-backtesting-basics.md) | Simulation loop, lookahead and survivorship bias, costs and slippage, CAGR, Sharpe, max drawdown |
| 2 | [Overfitting and Robustness](02-overfitting-and-robustness.md) | Curve-fitting, multiple testing and deflated Sharpe, parameter plateaus, Monte Carlo trade reshuffle |
| 3 | [Walk-Forward and Forward Testing](03-walk-forward-and-forward-testing.md) | Rolling and anchored walk-forward, WFE, forward-test sample sizes and protocol |
| 4 | [Backtesting Tools and Frameworks](04-backtesting-tools-and-frameworks.md) | Vectorized versus event-driven, backtrader, vectorbt, zipline, Pine Script |
| 5 | [Market Data and Broker APIs](05-market-data-and-broker-apis.md) | Adjusted versus raw data, corporate actions, rate limits, idempotent orders |
| 6 | [Quant Trading and Automation](06-quant-trading-and-automation.md) | Strategy families, hypothesis-to-live workflow, execution loop, kill switches, monitoring |

**Prerequisites:** [Risk Management](../08-risk-management/README.md) and the strategy lessons in [Trading Strategies](../07-trading-strategies/README.md).

**Next:** [Fundamental Analysis](../11-fundamental-analysis/README.md), or [Interview Prep](../13-interview-prep/README.md) to rehearse these topics. For model-based signals see [ML](../../ml/README.md).
