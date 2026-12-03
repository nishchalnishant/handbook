---
module: "Trading / Study Aids"
topic: "Flashcards"
subtopic: "Active-Recall Questions by Module with Answers and Source Lessons"
prerequisites: ["00-overview/01-trading-as-a-probabilistic-business.md"]
difficulty: "beginner"
tags: ["trading", "flashcards", "active-recall", "study-aids"]
status: "unread"
---

# Trading Flashcards

This deck holds 55 cards, grouped by module, with three to five cards per module. Click a question to reveal its answer and the lesson it comes from. Work the cards in order, then shuffle within each module once you can answer them cold.

## 00 Overview

<details>
<summary><b>Q:</b> What is per-trade expectancy, and what units is it measured in?</summary>

A: E = pW - (1 - p) x L, measured in R-multiples and net of costs. [Lesson](00-overview/01-trading-as-a-probabilistic-business.md)

</details>

<details>
<summary><b>Q:</b> Why is "I win 70% of my trades" not proof of profit?</summary>

A: Expectancy depends on payoff, not just frequency. Winning 70% at +0.2R and losing 30% at -3R gives 0.7 x 0.2 - 0.3 x 3 = -0.76R per trade. [Lesson](00-overview/01-trading-as-a-probabilistic-business.md)

</details>

<details>
<summary><b>Q:</b> What happens to trading profit if any one of edge, sizing or discipline is zero?</summary>

A: The result is zero or ruin, because profit is roughly edge x sizing x discipline. [Lesson](00-overview/01-trading-as-a-probabilistic-business.md)

</details>

## 01 Market Basics

<details>
<summary><b>Q:</b> Why can a large market order fill above the quoted price?</summary>

A: A large market order walks the order book, consuming resting liquidity at successively worse prices. Size must be judged against depth; use limit orders when size is large. [Lesson](01-market-basics/01-how-financial-markets-work.md)

</details>

<details>
<summary><b>Q:</b> What is price-time priority?</summary>

A: Orders at the same price fill in order of arrival, so queue position decides which passive orders get filled. [Lesson](01-market-basics/06-market-microstructure.md)

</details>

<details>
<summary><b>Q:</b> How do stop-market and stop-limit orders differ in what they guarantee?</summary>

A: A stop-market guarantees a trigger but not a price. A stop-limit guarantees a price cap but not a fill, so a gap can leave you holding the position. [Lesson](01-market-basics/04-order-types.md)

</details>

<details>
<summary><b>Q:</b> How many days does it take to fill 500,000 shares at 5% participation when average daily volume is 5,000,000?</summary>

A: 500,000 / (0.05 x 5,000,000) = 500,000 / 250,000 = 2 days. [Lesson](01-market-basics/03-market-participants.md)

</details>

## 02 Price Action

<details>
<summary><b>Q:</b> What is the break-even win rate at 1:2 reward-to-risk?</summary>

A: 1 / (1 + 2) = 33.3%. [Lesson](02-price-action/01-trend-and-market-structure.md)

</details>

<details>
<summary><b>Q:</b> How do you define an uptrend, and what invalidates it?</summary>

A: An uptrend is a sequence of higher highs and higher lows. For a long, a break of the last higher low invalidates it. [Lesson](02-price-action/01-trend-and-market-structure.md)

</details>

<details>
<summary><b>Q:</b> Entry 109, stop 107.50, target 115, account 50,000 risking 1%. What is the break-even win rate and the share count?</summary>

A: R = (115 - 109) / (109 - 107.50) = 6 / 1.50 = 4, so break-even = 1 / 5 = 20%. Risk budget is 500, so size = 500 / 1.50 = 333 shares. [Lesson](02-price-action/01-trend-and-market-structure.md)

</details>

<details>
<summary><b>Q:</b> What does a close back inside a range after a breakout tell you?</summary>

A: It is a failed breakout and a signal in its own right, so the position should be exited. [Lesson](02-price-action/04-range-vs-trend.md)

</details>

## 03 Candlesticks

<details>
<summary><b>Q:</b> What is the difference between a hammer and a hanging man?</summary>

A: They have the same shape. The trend or level where the candle forms names it: a hammer at the bottom of a downtrend, a hanging man at the top of an uptrend. [Lesson](03-candlesticks/02-single-candlestick-patterns.md)

</details>

<details>
<summary><b>Q:</b> What must the second candle of a piercing line do?</summary>

A: It must close beyond the midpoint of the first candle's body. [Lesson](03-candlesticks/03-two-candlestick-patterns.md)

</details>

<details>
<summary><b>Q:</b> Is an engulfing pattern defined on wicks or on bodies?</summary>

A: On bodies. The second candle's body must engulf the first candle's body. [Lesson](03-candlesticks/03-two-candlestick-patterns.md)

</details>

<details>
<summary><b>Q:</b> How many context filters should a candlestick signal have, and which one matters most?</summary>

A: At least two of trend, level, volume and sequence. A level is almost always required, because a pattern without a level is noise. [Lesson](03-candlesticks/01-candle-psychology-and-context.md)

</details>

## 04 Chart Patterns

<details>
<summary><b>Q:</b> How do you compute a measured move for a rectangle from 46 to 50 broken out at 50?</summary>

A: The rectangle height is 50 - 46 = 4, projected from the breakout, giving a target of 54. Treat it as a guide, not a promise. [Lesson](04-chart-patterns/01-pattern-psychology-and-breakouts.md)

</details>

<details>
<summary><b>Q:</b> How should volume behave inside a pattern and on the breakout?</summary>

A: Volume should contract inside the pattern and expand on the breakout. [Lesson](04-chart-patterns/01-pattern-psychology-and-breakouts.md)

</details>

<details>
<summary><b>Q:</b> What are the four breakout filters?</summary>

A: Close beyond the level, volume expansion, a retest, and higher-timeframe agreement. [Lesson](04-chart-patterns/01-pattern-psychology-and-breakouts.md)

</details>

## 05 Indicators

<details>
<summary><b>Q:</b> What is the EMA smoothing factor, and what is it for a 20-period EMA?</summary>

A: alpha = 2 / (n + 1). For n = 20, alpha = 2 / 21, about 0.095. [Lesson](05-indicators/01-trend-indicators.md)

</details>

<details>
<summary><b>Q:</b> What is the Wilder RSI smoothing factor, and how is RSI computed from RS?</summary>

A: Wilder smoothing uses alpha = 1 / n. RSI = 100 - 100 / (1 + RS), where RS is average gain divided by average loss. [Lesson](05-indicators/02-momentum-indicators.md)

</details>

<details>
<summary><b>Q:</b> ATR is 3.214, the stop is 2 ATR, and the account is 50,000 risking 1%. What is the position size?</summary>

A: Stop distance = 2 x 3.214 = 6.43. Risk budget = 500, so size = 500 / 6.43, rounded down to 77 shares. [Lesson](05-indicators/03-volatility-indicators.md)

</details>

<details>
<summary><b>Q:</b> Why is "RSI above 70 means sell" wrong in a strong uptrend?</summary>

A: In a strong uptrend, RSI above 70 signals strength. Momentum indicators measure speed, and their meaning depends on the regime. [Lesson](05-indicators/02-momentum-indicators.md)

</details>

## 06 Advanced Concepts

<details>
<summary><b>Q:</b> How far apart should timeframes be spaced, and how many should you use?</summary>

A: Space them by about 4 to 6 times, and use no more than three. [Lesson](06-advanced-concepts/01-multiple-timeframe-analysis.md)

</details>

<details>
<summary><b>Q:</b> Why do long-duration growth assets react most to rising yields?</summary>

A: Yields act through the discount rate, so a larger share of value sits in distant cash flows that are discounted more heavily. Always ask why yields moved. [Lesson](06-advanced-concepts/02-intermarket-analysis.md)

</details>

<details>
<summary><b>Q:</b> Where does a Wyckoff spring sit, and why is it a high-quality long entry?</summary>

A: A spring is a dip below the trading range in phase C that reclaims the range. Its stop sits beyond the spring low, which makes the stop tight relative to the target. [Lesson](06-advanced-concepts/03-wyckoff-method.md)

</details>

<details>
<summary><b>Q:</b> What are the main weak links in smart money concepts?</summary>

A: Unobservable "unfilled orders", subjective zone definitions, and curated examples. Its best use is procedural: bias, sweep, structural confirmation, defined stop. [Lesson](06-advanced-concepts/04-smart-money-concepts.md)

</details>

## 07 Trading Strategies

<details>
<summary><b>Q:</b> Scalp with target 5 ticks, stop 4 ticks and cost 1 tick. What is the break-even win rate?</summary>

A: p* = (S + c) / (T + S) = (4 + 1) / (5 + 4) = 5 / 9 = 55.6%. A live win rate of 56% clears it only narrowly. [Lesson](07-trading-strategies/06-scalping-strategies.md)

</details>

<details>
<summary><b>Q:</b> A swing system trades 60 times a year with 45% wins at 2R, 1R losses and 0.10R cost. What is the annual expectancy?</summary>

A: Gross E = 0.45 x 2 - 0.55 = 0.35R. Net E = 0.25R per trade. Annual = 60 x 0.25 = 15R. [Lesson](07-trading-strategies/04-swing-trading.md)

</details>

<details>
<summary><b>Q:</b> Why can a trend-following strategy with a 40% win rate make money?</summary>

A: Its winners are several times larger than its losers, so the payoff covers the losses. Regime filtering limits the cost of sideways markets. [Lesson](07-trading-strategies/01-trend-following.md)

</details>

<details>
<summary><b>Q:</b> What reward-to-risk ratio should a breakout trade clear before you enter, and why?</summary>

A: At least 1:1.5, because the stop sits across the range and a poor ratio cannot pay for false breakouts. [Lesson](07-trading-strategies/02-breakout-strategies.md)

</details>

## 08 Risk Management

<details>
<summary><b>Q:</b> What is the position-size formula?</summary>

A: Size = (Equity x Risk%) / |Entry - Stop|, rounded down. [Lesson](08-risk-management/01-position-sizing-and-risk-per-trade.md)

</details>

<details>
<summary><b>Q:</b> After a 20% drawdown, what gain is needed to return to the peak?</summary>

A: d / (1 - d) = 0.20 / 0.80 = 25%. [Lesson](08-risk-management/03-drawdown-and-portfolio-risk.md)

</details>

<details>
<summary><b>Q:</b> What is the Kelly fraction, and what fraction should you actually use?</summary>

A: f* = W - (1 - W) / R. Use a quarter to a half of Kelly, or a flat 0.5% to 2% risk, because the edge estimate is noisy. [Lesson](08-risk-management/02-risk-reward-expectancy-and-kelly.md)

</details>

<details>
<summary><b>Q:</b> How is leverage defined, and what does it do to the adverse move that causes liquidation?</summary>

A: L = Notional / Equity. Higher leverage shortens the adverse move needed to liquidate, so keep stops inside the liquidation distance. [Lesson](08-risk-management/04-leverage-margin-and-risk-of-ruin.md)

</details>

## 09 Psychology and Discipline

<details>
<summary><b>Q:</b> A 40% win rate with 2.5R average win and 1R average loss. What are expectancy and profit factor?</summary>

A: Expectancy = 0.4 x 2.5 - 0.6 = +0.40R. Profit factor = (0.4 x 2.5) / (0.6 x 1) = 1.67. [Lesson](09-psychology-and-discipline/04-trading-journal-and-performance-review.md)

</details>

<details>
<summary><b>Q:</b> A 45% win rate with 2R targets has E = +0.35R. What is it if winners are cut at 1R?</summary>

A: E = 0.45 x 1 - 0.55 = -0.10R. The entries did not change; only the exits did. [Lesson](09-psychology-and-discipline/01-emotional-discipline-fear-and-greed.md)

</details>

<details>
<summary><b>Q:</b> At 10% risk per trade, how much equity does three consecutive losses cost?</summary>

A: 1 - 0.9^3 = 27.1% of equity. [Lesson](09-psychology-and-discipline/05-common-beginner-mistakes.md)

</details>

<details>
<summary><b>Q:</b> What does MAE tell you about your stops, and what does MFE tell you about your exits?</summary>

A: MAE (maximum adverse excursion) tunes stop placement. MFE (maximum favourable excursion) tunes exit timing and reveals profit leakage. [Lesson](09-psychology-and-discipline/04-trading-journal-and-performance-review.md)

</details>

## 10 Backtesting and Systematic Trading

<details>
<summary><b>Q:</b> What is the CAGR formula?</summary>

A: CAGR = (E_end / E_start)^(1/Y) - 1, where Y is the number of years. [Lesson](10-backtesting-and-systematic-trading/01-backtesting-basics.md)

</details>

<details>
<summary><b>Q:</b> What is walk-forward efficiency, and what threshold should it clear?</summary>

A: WFE = annualized OOS return / annualized IS return. Require WFE above 0.5. An IS return of 30% with an OOS return of 12% gives WFE 0.40, which fails. [Lesson](10-backtesting-and-systematic-trading/03-walk-forward-and-forward-testing.md)

</details>

<details>
<summary><b>Q:</b> What is lookahead bias, and how do you prevent it?</summary>

A: Lookahead bias uses information not available at the signal time. Prevent it by computing signals on closed bars and filling on the next bar, then checking that shifting future data changes nothing. [Lesson](10-backtesting-and-systematic-trading/01-backtesting-basics.md)

</details>

<details>
<summary><b>Q:</b> Why prefer a parameter plateau to a parameter peak?</summary>

A: A peak is usually noise fit to one dataset. A plateau means the edge survives nearby parameter values, which is evidence of robustness. [Lesson](10-backtesting-and-systematic-trading/02-overfitting-and-robustness.md)

</details>

## 11 Fundamental Analysis

<details>
<summary><b>Q:</b> What is enterprise value?</summary>

A: EV = market cap + debt - cash. Pair EV with pre-interest metrics such as EBITDA or EBIT. [Lesson](11-fundamental-analysis/06-valuation-ratios.md)

</details>

<details>
<summary><b>Q:</b> What is economic profit, and what is Acme's value with NOPAT 150, invested capital 830 and WACC 9.45%?</summary>

A: EP = NOPAT - WACC x invested capital = 150 - 0.0945 x 830 = 71.6. ROIC is 150 / 830 = 18.1%. [Lesson](11-fundamental-analysis/04-profitability-ratios.md)

</details>

<details>
<summary><b>Q:</b> A company trades at 3.18x book with 21.4% ROE and a 10.5% cost of equity. What growth is implied?</summary>

A: g = (P/B x CoE - ROE) / (P/B - 1) = (0.3339 - 0.214) / 2.18 = 5.5%. [Lesson](11-fundamental-analysis/06-valuation-ratios.md)

</details>

<details>
<summary><b>Q:</b> A stock trades at 65% of intrinsic value. What is its margin of safety and its upside to value?</summary>

A: MOS = (V - P) / V = 35%. Upside to value = V / P - 1 = 1 / 0.65 - 1 = 53.8%. [Lesson](11-fundamental-analysis/09-margin-of-safety.md)

</details>

<details>
<summary><b>Q:</b> What is the Gordon terminal value formula, and why does terminal value matter so much in a DCF?</summary>

A: TV = FCF x (1 + g) / (WACC - g). In Acme's base case, terminal value is 75.9% of EV, so the answer depends heavily on it; test with sensitivities. [Lesson](11-fundamental-analysis/07-dcf-valuation.md)

</details>

## 12 Options

<details>
<summary><b>Q:</b> State put-call parity.</summary>

A: C - P = S - K x e^(-rT). It holds exactly for European options and bounds American ones. [Lesson](12-options/02-option-pricing.md)

</details>

<details>
<summary><b>Q:</b> What is the expected move, and how does the ATM straddle relate to it?</summary>

A: Expected move = S x sigma x sqrt(T). The ATM straddle price is about 0.8 times the expected move. [Lesson](12-options/05-implied-vs-historical-volatility.md)

</details>

<details>
<summary><b>Q:</b> A bull put spread is 95/90 for a 1.50 credit. What is the max loss per share and per contract?</summary>

A: Width is 5, so max loss = 5 - 1.50 = 3.50 per share, or 350 per contract. Max gain is 1.50 per share. [Lesson](12-options/07-directional-strategies.md)

</details>

<details>
<summary><b>Q:</b> What is the max loss on an iron condor?</summary>

A: Wing width minus the total credit received. Breakevens sit outside the short strikes by the credit. [Lesson](12-options/08-income-and-neutral-strategies.md)

</details>

<details>
<summary><b>Q:</b> You own 100 shares at 100 and buy a 90 put for 2. What are your max loss and breakeven?</summary>

A: Max loss = (100 - 90) + 2 = 12 per share. Breakeven = 100 + 2 = 102. [Lesson](12-options/10-hedging-strategies.md)

</details>

## 13 Interview Prep

<details>
<summary><b>Q:</b> What are the daily pre-trade limits on loss and trade count?</summary>

A: A maximum daily loss of 2% to 3% of equity and a maximum of 3 to 5 trades per day. [Lesson](13-interview-prep/01-pre-trade-checklist-and-rules.md)

</details>

<details>
<summary><b>Q:</b> How many changes should you make at once to a strategy, and how long should you test each one?</summary>

A: At most one change at a time, tested over 20 or more trades. [Lesson](13-interview-prep/01-pre-trade-checklist-and-rules.md)

</details>

<details>
<summary><b>Q:</b> What does the monthly review measure?</summary>

A: Expectancy (average R per trade), maximum drawdown, profit factor, and results by setup type. [Lesson](13-interview-prep/01-pre-trade-checklist-and-rules.md)

</details>
