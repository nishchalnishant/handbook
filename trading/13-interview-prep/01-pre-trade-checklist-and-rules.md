---
module: "Trading / Interview Prep"
topic: "Pre-Trade Checklist and Rules"
subtopic: "Consolidated pre-session, pre-trade, execution, post-trade and asset-specific rules with links to the explaining lessons"
prerequisites: ["../08-risk-management/01-position-sizing-and-risk-per-trade.md"]
difficulty: "beginner"
tags: ["checklist", "trade-management", "rules", "tips", "discipline"]
status: "unread"
---

# Pre-Trade Checklist and Rules

A checklist works because it replaces mood with procedure at the moment mood is least reliable. Every item below exists because skipping it has a recurring, expensive failure behind it, and each is linked to the lesson that explains the reason. If any answer is "no" or "not sure", the correct trade is no trade.

```mermaid
flowchart LR
    A["Session prep"] --> B["Setup and context"]
    B --> C["Stop, target, size"]
    C --> D["Execute and manage"]
    D --> E["Log and review"]
```

## 1. Session Prep

Do the same routine daily; routine reduces impulsive decisions.

- [ ] **Regime:** is the market trending (HH/HL or LH/LL) or ranging on my timeframe? ([Trend and Market Structure](../02-price-action/01-trend-and-market-structure.md), [Range vs Trend](../02-price-action/04-range-vs-trend.md))
- [ ] **Higher timeframe bias:** what does the next timeframe up say? Trade with it, or label the trade counter-trend with a defined reversal thesis. ([Multiple Timeframe Analysis](../06-advanced-concepts/01-multiple-timeframe-analysis.md))
- [ ] **Levels marked:** support, resistance, prior highs and lows, round numbers. Levels visible on several timeframes are stronger. ([Support and Resistance](../02-price-action/02-support-and-resistance.md))
- [ ] **Session and news:** is liquidity adequate, and is a major release (CPI, FOMC, earnings) within 30 to 60 minutes? If so, wait or reduce size. ([Exchanges and Sessions](../01-market-basics/02-exchanges-and-sessions.md))
- [ ] **Limits for today:** maximum daily loss (2% to 3%) and maximum number of trades (3 to 5). ([Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md))
- [ ] **State:** calm, rested, not chasing last loss. If not, do not trade. ([Emotional Discipline](../09-psychology-and-discipline/01-emotional-discipline-fear-and-greed.md))

## 2. Before Each Trade

| Check | Rule | Why | Lesson |
|---|---|---|---|
| Setup | Matches a written setup; one primary reason, stated in one sentence | If you need five indicators, the setup is weak | [Trading Plan](../09-psychology-and-discipline/02-trading-plan-and-cognitive-biases.md) |
| Location | At a level or structure, never in the middle of a range | Middle-of-range trades have no logical stop | [Range vs Trend](../02-price-action/04-range-vs-trend.md) |
| Confirmation | Enter on a candle close beyond the level, not on a wick | Reduces false breakouts | [Breakout Strategies](../07-trading-strategies/02-breakout-strategies.md) |
| Volume | Breakouts on above-average volume; reversal candle spike adds conviction | Low-volume breakouts fail more often | [Volume Indicators](../05-indicators/04-volume-indicators.md) |
| Stop | Defined before entry, beyond structure with a small buffer or ATR-based (1.5x to 2x ATR) | No stop means no trade | [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md) |
| Target | From structure; first target at 1:1.5 or the next level | Partial profits and trailing reduce regret | [Risk-Reward and Kelly](../08-risk-management/02-risk-reward-expectancy-and-kelly.md) |
| R:R | At least 1:1.5 to 1:2, else skip | Break-even win rate is 1 / (1 + R) | [Risk-Reward and Kelly](../08-risk-management/02-risk-reward-expectancy-and-kelly.md) |
| Size | (Equity x Risk%) / abs(Entry - Stop), rounded down; risk 0.5% to 2% | Constant dollar risk | [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md) |
| Open risk | Total heat within cap; correlated positions count as one | Hidden correlation multiplies risk | [Drawdown and Portfolio Risk](../08-risk-management/03-drawdown-and-portfolio-risk.md) |
| Leverage | Stop is well inside liquidation distance | Broker liquidates before your stop | [Leverage, Margin and Risk of Ruin](../08-risk-management/04-leverage-margin-and-risk-of-ruin.md) |

## 3. Execution and Trade Management

Enter only when all conditions are met; "close enough" is not a setup. Use the order type decided in advance: limit at the level in liquid markets, market on a break when speed matters, accepting slippage ([Order Types](../01-market-basics/04-order-types.md)). Place the stop immediately after entry.

While the trade is open, the stop is sacred: it moves only toward profit (to breakeven or under successive higher lows), never away. Never add to a loser; add to a winner only on a pullback to structure, with total size fixed before the first entry. If the target is hit, take profit or take a partial and trail the rest. In a clear trend do not exit the whole position at the first resistance; use a trailing stop. If price closes back inside the pattern or range after a breakout, treat the breakout as failed and exit rather than hope. If the stop is hit, accept it; do not revenge trade. After a loss, wait 15 to 30 minutes or until the next session ([Revenge Trading and Overtrading](../09-psychology-and-discipline/03-revenge-trading-and-overtrading.md)).

Drawdown rules written in advance: stop for the day at the daily loss limit; stop after three to five consecutive losses; halve risk after a 10% drawdown until a new equity high; never double up.

## 4. After the Trade

- **Log:** instrument, timeframe, setup, entry, exit, stop, target, P&L in dollars and R, time, emotional state and whether the plan was followed ([Trading Journal](../09-psychology-and-discipline/04-trading-journal-and-performance-review.md)).
- **Weekly:** win rate, average R, rule breaks and what triggered them, best and worst trade. Make at most one change at a time and test it over 20 or more trades.
- **Monthly:** expectancy (average R per trade), maximum drawdown, profit factor, results by setup type. Double down on setups that work; drop those that do not. Update the written plan only after review, never mid-trade.
- **Review losers more than winners:** classify each as bad setup, bad execution or bad luck.

## 5. Asset-Specific Rules

**Technical.** Use one or two indicators (one trend, one momentum or volume); RSI, Stochastic and CCI give the same signal, so pick one. RSI above 70 in a strong uptrend means strength; use RSI for divergence or pullback depth (40 to 50 in an uptrend). Treat 20 and 50 EMAs as dynamic support in trends, and VWAP as the intraday bias line ([Trend Indicators](../05-indicators/01-trend-indicators.md), [Momentum Indicators](../05-indicators/02-momentum-indicators.md)). A candlestick pattern needs a level and a trend behind it ([Candle Psychology and Context](../03-candlesticks/01-candle-psychology-and-context.md)). Use measured moves as a target zone, and consider a partial around 0.8x of the measured move ([Reversal Patterns](../04-chart-patterns/02-reversal-patterns.md)).

**Fundamental.** Read the three statements together; operating cash flow should track or exceed net income ([Cash Flow Statement](../11-fundamental-analysis/03-cash-flow-statement.md), [Earnings Quality](../11-fundamental-analysis/15-earnings-quality.md)). Compare ratios to peers and to the company's own history. Decompose ROE (margin x turnover x leverage), and check interest coverage (EBIT / Interest) and net debt ([Profitability Ratios](../11-fundamental-analysis/04-profitability-ratios.md), [Liquidity and Leverage Ratios](../11-fundamental-analysis/05-liquidity-and-leverage-ratios.md)). Run DCF in bull, base and bear cases with modest terminal growth (2% to 3%), and require a margin of safety of 20% to 30% or more ([DCF Valuation](../11-fundamental-analysis/07-dcf-valuation.md), [Margin of Safety](../11-fundamental-analysis/09-margin-of-safety.md)). Red flags: receivables growing faster than revenue, recurring "one-time" charges, off-balance-sheet liabilities, auditor or CFO changes ([Management and Governance](../11-fundamental-analysis/12-management-and-governance.md)). Ask what the catalyst is, and invert: what would make me sell? Use fundamentals to choose the name and technicals to time the entry.

**Options.** Know the maximum loss before entry and size by it, 1% to 2% of equity per trade ([Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md)). Avoid naked short options; use spreads or covered structures ([Income and Neutral Strategies](../12-options/08-income-and-neutral-strategies.md)). Check IV rank before buying or selling premium; long options into an event need a large move to beat IV crush ([Implied vs Historical Volatility](../12-options/05-implied-vs-historical-volatility.md), [Volatility Strategies](../12-options/09-volatility-strategies.md)). Match expiration to the thesis; avoid buying very short-dated options for a hoped-for quick move (use 30 to 45 days or more). Decide on assignment in advance and close or roll before expiration unless you want the stock ([Assignment and Expiration](../12-options/11-assignment-and-expiration.md)). Do not concentrate in one name or expiration. Do not use options to rescue a weak thesis; they amplify mistakes ([Options with Technical Analysis](../12-options/12-options-with-technical-analysis.md)).

## 6. When Not to Trade

Skip after a large loss until calm, when emotional or tired, when there is no setup (zero trades is a valid day), just before major news unless the event is the plan, and whenever the plan is unclear. If you are figuring it out as you go, you are gambling.

## 7. Quick Do and Don't

| Do | Don't |
|---|---|
| Define the stop before entry | Enter without a stop or move it away |
| Size by risk percentage | Size by gut or to recover a loss |
| Log every trade | Skip the journal after a bad day |
| Wait for a clear setup | Chase or force trades |
| Follow the written plan | Change rules mid-trade |
| Cap daily loss and trade count | Trade through a bad day |
| Judge process over many trades | Judge a single outcome |

**Connections:** [Interview Question Bank](02-interview-question-bank.md) | [Risk Management](../08-risk-management/README.md) | [Common Beginner Mistakes](../09-psychology-and-discipline/05-common-beginner-mistakes.md)
