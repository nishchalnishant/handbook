---
module: "Trading / Options"
topic: "Options Module Overview"
subtopic: "Roadmap from contract mechanics and pricing through Greeks, volatility, strategies, hedging, expiration and analysis"
prerequisites: []
difficulty: "intermediate"
tags: ["options", "overview", "greeks", "volatility", "strategies"]
status: "unread"
---

# Options

Options are leveraged, non-linear instruments. A small premium controls 100 shares, but that premium contains a perishable ingredient (time) and a sentiment ingredient (expected volatility). Most beginner losses come from treating an option as stock with a cheaper ticket: the stock goes nowhere and theta bleeds the position, or the stock moves the right way and an IV crush erases the gain.

This module builds the machinery in order. First the contract and its payoffs, then Black-Scholes and the Greeks that describe how price responds to the stock, time and volatility. Next comes the volatility layer (implied versus realised, skew and term structure), then the strategies built from those pieces: directional, income, volatility and hedging structures. It closes with assignment and expiry mechanics and with how to combine options with technical and fundamental analysis. Throughout, one base example is reused (S = 100, K = 100, 30 days, r = 5%, sigma = 25%) so numbers carry from lesson to lesson. Working rules that recur: options are leveraged, theta decays daily, implied volatility is the key input, prefer defined-risk structures, and manage positions before expiry.

| # | Lesson | What you learn |
|---|---|---|
| 01 | [Calls and Puts](01-calls-and-puts.md) | Four basic positions, moneyness, intrinsic vs extrinsic value, American vs European exercise, payoff and breakeven |
| 02 | [Option Pricing](02-option-pricing.md) | Black-Scholes d1/d2, put-call parity, binomial trees, implied volatility as a quoting unit |
| 03 | [Delta and Gamma](03-delta-and-gamma.md) | Delta as exposure and hedge ratio, gamma convexity, gamma scalping, short-gamma risk |
| 04 | [Theta and Vega](04-theta-and-vega.md) | Non-linear time decay, vega, IV Rank, IV crush around events |
| 05 | [Implied vs Historical Volatility](05-implied-vs-historical-volatility.md) | Expected move S sigma sqrt(T), volatility risk premium, VIX regimes, IV Rank and Percentile |
| 06 | [Volatility Skew and Surface](06-volatility-skew-and-surface.md) | Put skew and smile, 25-delta skew, term structure, risk reversals, skew effects on spreads |
| 07 | [Directional Strategies](07-directional-strategies.md) | Long options and vertical debit spreads for bullish and bearish views |
| 08 | [Income and Neutral Strategies](08-income-and-neutral-strategies.md) | Covered calls, cash-secured puts, credit spreads, iron condors |
| 09 | [Volatility Strategies](09-volatility-strategies.md) | Straddles, strangles, calendars and trading volatility itself |
| 10 | [Hedging Strategies](10-hedging-strategies.md) | Protective puts, collars and portfolio hedges |
| 11 | [Assignment and Expiration](11-assignment-and-expiration.md) | Early assignment, exercise, expiry-week risk and pin risk |
| 12 | [Options with Technical Analysis](12-options-with-technical-analysis.md) | Using levels, trend and momentum to choose strikes and timing |
| 13 | [Options with Fundamental Analysis](13-options-with-fundamental-analysis.md) | Earnings, events and valuation context for option trades |
| 14 | [Portfolio Greeks and Concentration](14-portfolio-greeks-and-concentration.md) | Book-level delta/theta/vega limits, vega-to-theta ratio, sector/expiry/name concentration |

Position sizing for options, including sizing to maximum loss and portfolio vega, is covered in [Position Sizing and Risk per Trade](../08-risk-management/01-position-sizing-and-risk-per-trade.md).

**Prerequisites:** basic market structure and order types from [Market Basics](../01-market-basics/04-order-types.md); no prior options knowledge is assumed.

**Next:** start with [Calls and Puts](01-calls-and-puts.md).
