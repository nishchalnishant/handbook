---
module: "Trading / Technical Indicators"
topic: "Technical Indicators Module"
subtopic: "Trend, momentum, volatility and volume indicators"
prerequisites: ["../04-chart-patterns/README.md"]
difficulty: "intermediate"
tags: ["indicators", "module-readme"]
status: "unread"
---

# Technical Indicators

Indicators are arithmetic on price and volume. They do not add information that is not already in the bars, but they compress it into forms a trader can compare across instruments and time: a smoothed trend, a bounded momentum reading, a volatility estimate in price units, a running tally of volume. Used well, they answer specific questions: is there a trend, is it accelerating, how far should the stop be, and does participation agree with the move.

The module covers four families, and each lesson gives exact formulas (EMA alpha = 2/(n+1), Wilder RSI, MACD 12/26/9, Bollinger 20/2, Wilder ATR, OBV, VWAP), a worked calculation, and a no-lookahead code pattern. The recurring theme is that indicators describe conditions rather than predict direction, and each one is regime dependent: trend tools lose in ranges and oscillators lose in trends.

| # | Lesson | What you learn |
|---|---|---|
| 1 | [Trend Indicators](01-trend-indicators.md) | SMA, EMA, session VWAP, Ichimoku, Parabolic SAR; crossover lag and whipsaw |
| 2 | [Momentum Indicators](02-momentum-indicators.md) | Wilder RSI, MACD, Stochastic, CCI, ROC; divergence and regime-aware use |
| 3 | [Volatility Indicators](03-volatility-indicators.md) | True range, ATR, Bollinger Bands, Keltner, squeeze; ATR stops and sizing |
| 4 | [Volume Indicators](04-volume-indicators.md) | Volume confirmation, OBV, A/D, anchored VWAP, volume profile |

**Prerequisites:** [Chart Patterns](../04-chart-patterns/README.md) and [Candlesticks](../03-candlesticks/README.md).

**Next:** [Advanced Concepts](../06-advanced-concepts/01-multiple-timeframe-analysis.md), then [Trading Strategies](../07-trading-strategies/01-trend-following.md).
