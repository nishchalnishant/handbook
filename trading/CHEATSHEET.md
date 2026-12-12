---
module: "Trading / Study Aids"
topic: "Cheatsheet"
subtopic: "Formulas, Rules of Thumb and Red-Flag Traps by Module"
prerequisites: ["00-overview/01-trading-as-a-probabilistic-business.md"]
difficulty: "beginner"
tags: ["trading", "cheatsheet", "formulas", "risk", "options", "fundamentals", "backtesting"]
status: "unread"
---

# Trading Cheatsheet

Every formula below is written in plain text so it renders in any Markdown viewer. Worked numbers are checked by hand, and each group ends with the lessons that derive them. Read the red flags as the failure modes that cost the most money in practice.

## 00 Overview

- Expectancy per trade: E = pW - (1 - p) x L, where p is the win rate, W the average win and L the average loss, both in R.
- Profit is roughly edge x sizing x discipline. If any term is zero, the result is zero or ruin.
- Judge a system by expectancy net of costs, measured over batches of trades, not by win rate.
- Red flag: "I win 70%, so I am profitable." A high win rate with negative expectancy (small wins, large losses) still loses money.

Lessons: [Trading as a Probabilistic Business](00-overview/01-trading-as-a-probabilistic-business.md)

## 01 Market Basics

- Spread cost: budget roughly half the spread on entry and half on exit.
- Stop-market guarantees a trigger, not a price. Stop-limit guarantees a price cap, not a fill.
- Price-time priority: passive orders fill in arrival order at each price level.
- Participation check: days to fill = order size / (participation rate x average daily volume). Example: 500,000 shares at 5% of 5,000,000 ADV is 500,000 / 250,000 = 2 days.
- Red flag: a gap bypasses stops. Size for the gap, not only for the stop distance.

Lessons: [How Financial Markets Work](01-market-basics/01-how-financial-markets-work.md), [Exchanges and Sessions](01-market-basics/02-exchanges-and-sessions.md), [Market Participants](01-market-basics/03-market-participants.md), [Order Types](01-market-basics/04-order-types.md), [Bid-Ask Spread and Liquidity](01-market-basics/05-bid-ask-spread-and-liquidity.md), [Market Microstructure](01-market-basics/06-market-microstructure.md)

## 02 Price Action

- Uptrend: a sequence of higher highs and higher lows. Invalidation is the last higher low (for a long).
- Break-even win rate: p* = 1 / (1 + R), where R is reward divided by risk. At 1:1 it is 50%, at 1:2 it is 33.3%, at 1:3 it is 25%.
- Worked example: long at 109, stop 107.50, target 115. Risk is 1.50 and reward is 6.00, so R = 4 and p* = 1 / 5 = 20%. On a 50,000 account risking 1%, the risk budget is 500, so the size is 500 / 1.50 = 333 shares.
- A close beyond a level counts; a wick alone is not confirmation.
- Red flag: a target that sits just beyond the next obstacle. Check the next level before accepting any target.

Lessons: [Trend and Market Structure](02-price-action/01-trend-and-market-structure.md), [Support and Resistance](02-price-action/02-support-and-resistance.md), [Dynamic Support Resistance and Trendlines](02-price-action/03-dynamic-support-resistance-and-trendlines.md), [Range vs Trend](02-price-action/04-range-vs-trend.md), [Market Structure Shift](02-price-action/05-market-structure-shift.md)

## 03 Candlesticks

- Scale-free anatomy: body = |close - open|, upper wick = high - max(open, close), lower wick = min(open, close) - low.
- Hammer and hanging man have the same shape; the trend or level where the candle forms gives it its name.
- Piercing line: candle 2 must close beyond the midpoint of candle 1's body. Engulfing is defined on bodies, not wicks.
- Stop goes beyond the pattern extreme, and the share count follows from that distance: size = risk budget / (entry - stop).
- Red flag: a pattern with no level and no trend behind it. A candle is noise without context.

Lessons: [Candle Psychology and Context](03-candlesticks/01-candle-psychology-and-context.md), [Single Candlestick Patterns](03-candlesticks/02-single-candlestick-patterns.md), [Two Candlestick Patterns](03-candlesticks/03-two-candlestick-patterns.md), [Three Candlestick Patterns](03-candlesticks/04-three-candlestick-patterns.md)

## 04 Chart Patterns

- Measured move (breakout): pattern height projected from the breakout point. A rectangle 46 to 50 has height 4, so a breakout at 50 projects to 54.
- Flags and pennants project the flagpole length; triangles and rectangles project their height; a cup and handle projects the cup depth.
- Four breakout filters: close beyond the level, volume expansion, retest, and higher-timeframe agreement.
- Volume should contract inside the pattern and expand on the breakout.
- Red flag: a breakout that closes above resistance on thin volume. Wait for a retest or a close back above the level.

Lessons: [Pattern Psychology and Breakouts](04-chart-patterns/01-pattern-psychology-and-breakouts.md), [Reversal Patterns](04-chart-patterns/02-reversal-patterns.md), [Continuation Patterns](04-chart-patterns/03-continuation-patterns.md)

## 05 Indicators

- EMA smoothing factor: alpha = 2 / (n + 1). A 20-period EMA uses alpha = 2 / 21, about 0.095.
- Wilder RSI: average gain and loss use alpha = 1 / n. RS = average gain / average loss, and RSI = 100 - 100 / (1 + RS).
- MACD: line = EMA(12) - EMA(26), signal = EMA(9) of the line, histogram = line - signal.
- Bollinger Bands: middle = SMA(20), upper and lower = middle +/- 2 x population standard deviation of 20 closes.
- Wilder ATR: ATR = (previous ATR x 13 + TR) / 14, where true range includes the gap from the previous close.
- Worked ATR stop: ATR 3.214, stop = 2 x 3.214 = 6.43 below entry. On a 50,000 account risking 1% (500), size = 500 / 6.43, rounded down to 77 shares.
- VWAP = sum(typical price x volume) / sum(volume), with typical price = (high + low + close) / 3.
- Red flag: "RSI above 70 means sell." In a strong uptrend, RSI above 70 is strength. Stacking RSI, Stochastic and CCI repeats one signal.

Lessons: [Trend Indicators](05-indicators/01-trend-indicators.md), [Momentum Indicators](05-indicators/02-momentum-indicators.md), [Volatility Indicators](05-indicators/03-volatility-indicators.md), [Volume Indicators](05-indicators/04-volume-indicators.md)

## 06 Advanced Concepts

- Timeframe spacing: step by about 4 to 6 times between timeframes, and use no more than three.
- Higher timeframe decides whether you trade and in which direction; the lower timeframe decides entry and invalidation.
- Yields act through the discount rate: long-duration growth assets react most to rising yields.
- Wyckoff accumulation runs SC, AR, ST, spring, SOS, LPS; distribution mirrors it with BC, UT, SOW, LPSY.
- Red flag: an SMC or Wyckoff label applied after the fact. Codify the rules first and test them against a control.

Lessons: [Multiple Timeframe Analysis](06-advanced-concepts/01-multiple-timeframe-analysis.md), [Intermarket Analysis](06-advanced-concepts/02-intermarket-analysis.md), [Wyckoff Method](06-advanced-concepts/03-wyckoff-method.md), [Smart Money Concepts](06-advanced-concepts/04-smart-money-concepts.md), [Manipulation and Institutional Behavior](06-advanced-concepts/05-manipulation-and-institutional-behavior.md)

## 07 Trading Strategies

- Break-even win rate: p* = 1 / (1 + R), then add costs. Subtract costs from every R outcome before judging a strategy.
- Scalping break-even: p* = (S + c) / (T + S), where T is target, S is stop and c is cost, all in ticks. Example: T = 5, S = 4, c = 1 gives p* = 5 / 9 = 55.6%.
- Swing check: 60 trades a year, 45% win rate, 2R winners, 1R losers, 0.10R cost. Gross E = 0.45 x 2 - 0.55 = 0.35R; net E = 0.25R per trade; annual = 60 x 0.25 = 15R.
- Breakout check: 45% win rate, 2.5R winners, 0.15R cost. E = 0.45 x 2.5 - 0.55 - 0.15 = 0.425R per trade.
- Red flag: mean reversion with a high win rate and a large, rare loss. The payoff is negatively skewed, so the stop and no-averaging rule decide survival.

Lessons: [Trend Following](07-trading-strategies/01-trend-following.md), [Breakout Strategies](07-trading-strategies/02-breakout-strategies.md), [Mean Reversion](07-trading-strategies/03-mean-reversion.md), [Swing Trading](07-trading-strategies/04-swing-trading.md), [Position Trading](07-trading-strategies/05-position-trading.md), [Scalping Strategies](07-trading-strategies/06-scalping-strategies.md)

## 08 Risk Management

- Position size = (Equity x Risk%) / |Entry - Stop|, rounded down.
- Expectancy: E = W x R - (1 - W), net of costs, where W is the win rate and R the reward-to-risk ratio.
- Kelly: f* = W - (1 - W) / R. At twice Kelly, growth is zero. Use a quarter to a half of Kelly, or a flat 0.5% to 2% risk, because the edge estimate is noisy.
- Drawdown recovery: required gain = d / (1 - d). A 10% loss needs 11.1%; a 20% loss needs 25%; a 50% loss needs 100%.
- Leverage: L = Notional / Equity. Keep the stop inside the liquidation distance.
- Red flag: sizing by conviction or by available margin. Size by the stop distance and the risk percentage, and cap total open risk.

Lessons: [Position Sizing and Risk per Trade](08-risk-management/01-position-sizing-and-risk-per-trade.md), [Risk Reward Expectancy and Kelly](08-risk-management/02-risk-reward-expectancy-and-kelly.md), [Drawdown and Portfolio Risk](08-risk-management/03-drawdown-and-portfolio-risk.md), [Leverage Margin and Risk of Ruin](08-risk-management/04-leverage-margin-and-risk-of-ruin.md)

## 09 Psychology and Discipline

- Expectancy is the mean R per trade. Profit factor = gross profit / gross loss.
- Worked example: 40% win rate, 2.5R average win, 1R average loss. E = 0.4 x 2.5 - 0.6 = +0.40R; profit factor = (0.4 x 2.5) / (0.6 x 1) = 1.67.
- Cutting winners early changes the math with no change to entries. A 45% win rate with 2R targets has E = +0.35R; exiting winners at 1R gives E = 0.45 x 1 - 0.55 = -0.10R.
- Ten percent risk per trade: three consecutive losses cost 1 - 0.9^3 = 27.1% of equity.
- Loss aversion (about 2.25 times) explains why traders demand large payoffs and then cut winners.
- Red flag: doubling size after losses or after a winning streak. Both are emotional sizing, not a plan.

Lessons: [Emotional Discipline: Fear and Greed](09-psychology-and-discipline/01-emotional-discipline-fear-and-greed.md), [Trading Plan and Cognitive Biases](09-psychology-and-discipline/02-trading-plan-and-cognitive-biases.md), [Revenge Trading and Overtrading](09-psychology-and-discipline/03-revenge-trading-and-overtrading.md), [Trading Journal and Performance Review](09-psychology-and-discipline/04-trading-journal-and-performance-review.md), [Common Beginner Mistakes](09-psychology-and-discipline/05-common-beginner-mistakes.md)

## 10 Backtesting and Systematic Trading

- CAGR = (E_end / E_start)^(1/Y) - 1, where Y is the number of years.
- Sharpe = (mean return - risk-free rate) / standard deviation of returns x sqrt(k), where k is the number of periods per year.
- Walk-forward efficiency: WFE = annualized OOS return / annualized IS return. Worked example: IS 30%, OOS 12%, so WFE = 0.40, below the 0.5 threshold.
- Gross to net per trade: USD 50 gross, minus one tick of slippage (USD 12.50), minus USD 4 commission per side on two sides (USD 8). Net is USD 29.50 per trade, or USD 29,500 over 1,000 trades.
- Equity path 100,000 to 150,000 to 105,000 to 180,000: max drawdown = (150,000 - 105,000) / 150,000 = 30%; CAGR over 4 years = 1.8^(1/4) - 1 = 15.8%.
- Position sizing for automation: 0.5% of 100,000 = 500 risk; with a 2.50 stop, size = 500 / 2.50 = 200 shares. A 2% daily kill equals 2,000, which is four full losses of 500.
- Red flag: a parameter that wins only at a single peak value. Prefer a plateau and reject knife-edge optima.

Lessons: [Backtesting Basics](10-backtesting-and-systematic-trading/01-backtesting-basics.md), [Overfitting and Robustness](10-backtesting-and-systematic-trading/02-overfitting-and-robustness.md), [Walk Forward and Forward Testing](10-backtesting-and-systematic-trading/03-walk-forward-and-forward-testing.md), [Backtesting Tools and Frameworks](10-backtesting-and-systematic-trading/04-backtesting-tools-and-frameworks.md), [Market Data and Broker APIs](10-backtesting-and-systematic-trading/05-market-data-and-broker-apis.md), [Quant Trading and Automation](10-backtesting-and-systematic-trading/06-quant-trading-and-automation.md)

## 11 Fundamental Analysis

- Enterprise value: EV = market cap + debt - cash.
- Gordon terminal value: TV = FCF x (1 + g) / (WACC - g).
- WACC = (E/V) x cost of equity + (D/V) x cost of debt x (1 - t).
- Justified P/B = (ROE - g) / (cost of equity - g).
- Implied growth from P/B: g = (P/B x CoE - ROE) / (P/B - 1). Worked example: P/B 3.18, ROE 21.4%, CoE 10.5% gives g = (0.3339 - 0.214) / 2.18 = 5.5%.
- Economic profit: EP = NOPAT - WACC x invested capital. Worked example: NOPAT 150 on invested capital 830 gives ROIC = 18.1%, and with WACC 9.45%, EP = 150 - 0.0945 x 830 = 71.6.
- Margin of safety: MOS = (V - P) / V. A 35% margin means price is 65% of value, which is 53.8% upside to value.
- DuPont: ROE = net margin x asset turnover x leverage.
- Acme base case: EV 2,310 at 9.24x EBITDA implies EBITDA of 250. Terminal value is 75.9% of EV, so the valuation depends heavily on the terminal assumptions.
- Red flag: net income persistently above operating cash flow, or receivables growing faster than revenue.

Lessons: [Income Statement](11-fundamental-analysis/01-income-statement.md), [Balance Sheet](11-fundamental-analysis/02-balance-sheet.md), [Cash Flow Statement](11-fundamental-analysis/03-cash-flow-statement.md), [Profitability Ratios](11-fundamental-analysis/04-profitability-ratios.md), [Liquidity and Leverage Ratios](11-fundamental-analysis/05-liquidity-and-leverage-ratios.md), [Valuation Ratios](11-fundamental-analysis/06-valuation-ratios.md), [DCF Valuation](11-fundamental-analysis/07-dcf-valuation.md), [Relative Valuation](11-fundamental-analysis/08-relative-valuation.md), [Margin of Safety](11-fundamental-analysis/09-margin-of-safety.md), [Economic Moat](11-fundamental-analysis/10-economic-moat.md), [Industry and Sector Analysis](11-fundamental-analysis/11-industry-and-sector-analysis.md), [Management and Governance](11-fundamental-analysis/12-management-and-governance.md), [Macro Drivers](11-fundamental-analysis/13-macro-drivers.md), [Sector Rotation](11-fundamental-analysis/14-sector-rotation.md), [Earnings Quality](11-fundamental-analysis/15-earnings-quality.md), [Earnings Season Playbook](11-fundamental-analysis/16-earnings-season-playbook.md)

## 12 Options

- Put-call parity: C - P = S - K x e^(-rT). It holds exactly for European options.
- Black-Scholes: d1 = [ln(S/K) + (r + sigma^2/2) T] / (sigma sqrt(T)), d2 = d1 - sigma sqrt(T); call = S N(d1) - K e^(-rT) N(d2).
- Delta: call = N(d1), put = N(d1) - 1. Gamma = phi(d1) / (S sigma sqrt(T)), the same for calls and puts.
- Vega = S phi(d1) sqrt(T). Theta is negative for long options and positive for short ones.
- Expected move = S x sigma x sqrt(T). The ATM straddle is about 0.8 times the expected move.
- Vertical spread: max gain + max loss = width. Worked example: bull put spread 95/90 for a 1.50 credit has width 5, max loss 3.50 per share, or 350 per contract; with a 500 risk budget, that is 1 contract.
- Iron condor: max loss = wing width - total credit.
- Book Greeks add: position Greek = Greek x qty x 100 (sign-flipped for shorts). Keep |net vega| no more than 3 x daily theta; worked example: theta +37, vega -200 is 5.4x, so a 5-point IV spike costs 27 days of decay.
- Protective put: max loss = (S - K) + premium, breakeven = S + premium. Example: 100 stock with a 90 put at 2 gives max loss 12 and breakeven 102.
- Red flag: a "limited-risk" short premium that is really unlimited (naked calls or puts) or a long option into earnings with no view on the move size.

Lessons: [Calls and Puts](12-options/01-calls-and-puts.md), [Option Pricing](12-options/02-option-pricing.md), [Delta and Gamma](12-options/03-delta-and-gamma.md), [Theta and Vega](12-options/04-theta-and-vega.md), [Implied vs Historical Volatility](12-options/05-implied-vs-historical-volatility.md), [Volatility Skew and Surface](12-options/06-volatility-skew-and-surface.md), [Directional Strategies](12-options/07-directional-strategies.md), [Income and Neutral Strategies](12-options/08-income-and-neutral-strategies.md), [Volatility Strategies](12-options/09-volatility-strategies.md), [Hedging Strategies](12-options/10-hedging-strategies.md), [Assignment and Expiration](12-options/11-assignment-and-expiration.md), [Options with Technical Analysis](12-options/12-options-with-technical-analysis.md), [Options with Fundamental Analysis](12-options/13-options-with-fundamental-analysis.md), [Portfolio Greeks and Concentration](12-options/14-portfolio-greeks-and-concentration.md)

## 13 Interview Prep

- Pre-trade limits: maximum daily loss 2% to 3% of equity, maximum trades per day 3 to 5, risk 1% to 2% per trade.
- Weekly review: win rate, average R, rule breaks. Make at most one change at a time and test it over 20 or more trades.
- Monthly review: expectancy, max drawdown, profit factor, results by setup type.
- Red flag: changing the plan mid-trade or after a loss. Revise the written plan only on review, with data.

Lessons: [Pre-Trade Checklist and Rules](13-interview-prep/01-pre-trade-checklist-and-rules.md), [Interview Question Bank](13-interview-prep/02-interview-question-bank.md)
