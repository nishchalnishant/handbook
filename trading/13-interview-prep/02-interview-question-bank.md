---
module: "Trading / Interview Prep"
topic: "Interview Question Bank"
subtopic: "39 tagged questions with model answers across markets, technical analysis, risk, psychology, backtesting, fundamentals and options"
prerequisites: ["01-pre-trade-checklist-and-rules.md"]
difficulty: "intermediate"
tags: ["interview", "question-bank", "quantitative", "revision"]
status: "unread"
---

# Interview Question Bank

This bank has exactly 39 questions in seven sections: Markets (4), Technical Analysis (6), Risk (8), Psychology (4), Backtesting (5), Fundamental Analysis (6) and Options (6). Each is tagged [Easy], [Medium] or [Hard], and 20 of them are quantitative with worked numbers. Answer aloud first, then open the answer; where you miss, follow the link to the lesson.

## Markets

<details><summary>[Easy] 1. The bid is 99.95 and the ask is 100.05. What does a round trip of 1,000 shares cost in spread?</summary>

The spread is 0.10. Buying at the ask and selling at the bid gives up \$0.10 x 1,000 = \$100, about 0.1% of the \$100,000 notional, before commissions. Spread is the liquidity cost you pay on every round trip, and it matters most for short-term styles. See [Bid-Ask Spread and Liquidity](../01-market-basics/05-bid-ask-spread-and-liquidity.md).
</details>

<details><summary>[Easy] 2. Distinguish market, limit and stop orders.</summary>

A market order fills immediately at the best available price and accepts slippage. A limit order fills only at your price or better and may not fill. A stop order becomes a market order once the trigger trades, so it guarantees exit but not price; a stop-limit adds a price bound and may not fill in a gap. See [Order Types](../01-market-basics/04-order-types.md).
</details>

<details><summary>[Medium] 3. Why is the London and New York overlap the most volatile period in forex?</summary>

Two of the largest liquidity pools are active at once, and US data releases land in the London afternoon, so order flow and participation peak. Volatility and volume are highest, spreads tightest; the Asian session is typically quieter and range-bound. See [Exchanges and Sessions](../01-market-basics/02-exchanges-and-sessions.md).
</details>

<details><summary>[Hard] 4. Why do stops cluster just beyond obvious levels, and how does that create stop hunts?</summary>

Traders place stops at the same visible swing highs and lows, so a cluster of resting orders sits just beyond them. Large participants need counterparties in size; price pushing through the level triggers those stops, which supply market orders against which they can fill, and price often reverses afterwards (a liquidity grab). The practical defence is a buffer or ATR-based stop and entering on a close back beyond the level rather than on the wick. See [Market Microstructure](../01-market-basics/06-market-microstructure.md) and [Manipulation and Institutional Behavior](../06-advanced-concepts/05-manipulation-and-institutional-behavior.md).
</details>

## Technical Analysis

<details><summary>[Easy] 5. How do you define an uptrend and what signals it has ended?</summary>

An uptrend is a sequence of higher highs and higher lows. The first sign of weakness is a failure to make a new high; a break below the last higher low is a market structure shift (or change of character), confirming the trend has changed. See [Trend and Market Structure](../02-price-action/01-trend-and-market-structure.md) and [Market Structure Shift](../02-price-action/05-market-structure-shift.md).
</details>

<details><summary>[Easy] 6. What happens to a broken resistance level and why?</summary>

It often becomes support (and the reverse), because traders who missed the breakout buy the retest and those short at resistance cover there. If price closes back below the level, treat the breakout as failed. See [Support and Resistance](../02-price-action/02-support-and-resistance.md).
</details>

<details><summary>[Medium] 7. You buy at 50 with ATR(14) = 1.20 and a stop of 2 x ATR. Risk is \$400. How many shares?</summary>

Stop distance = 2 x 1.20 = 2.40, so the stop is 47.60. Shares = 400 / 2.40 = 166.7, round down to 166 shares (actual risk \$398.40). ATR stops adapt to volatility so noise does not stop you out, and a larger ATR means fewer shares. See [Volatility Indicators](../05-indicators/03-volatility-indicators.md).
</details>

<details><summary>[Medium] 8. A head and shoulders has a head at 100 and a neckline at 90. Where is the measured target after a neckline break?</summary>

Pattern height = 100 - 90 = 10, projected down from the neckline: 90 - 10 = 80. Treat it as a target zone and consider taking a partial near 0.8 x the move (82), since measured moves are guides, not guarantees. Right-side volume usually declines and the breakout should show rising volume. See [Reversal Patterns](../04-chart-patterns/02-reversal-patterns.md).
</details>

<details><summary>[Medium] 9. RSI hits 75 in a strong uptrend. Do you short?</summary>

No. In a trend RSI can stay overbought for weeks; 70 signals strength, not an automatic sell. Better uses are divergence (price makes a higher high, RSI a lower high) and pullback depth (RSI 40 to 50 in an uptrend is healthy). Context and structure matter more than the level. See [Momentum Indicators](../05-indicators/02-momentum-indicators.md).
</details>

<details><summary>[Hard] 10. A breakout above resistance closes back inside the range the next day. How do you handle it?</summary>

Treat it as a failed breakout: exit the long (the stop is the invalidation) and consider that trapped breakout buyers become fuel for a move the other way, but only trade the reversal on its own setup with its own stop. Lower volume on the initial breakout, a breakout into higher-timeframe resistance or news-driven spikes raise the odds of failure. See [Breakout Strategies](../07-trading-strategies/02-breakout-strategies.md) and [Pattern Psychology and Breakouts](../04-chart-patterns/01-pattern-psychology-and-breakouts.md).
</details>

## Risk

<details><summary>[Easy] 11. Account \$50,000, risk 1%, entry 100, stop 97. How many shares?</summary>

Dollar risk = \$500; risk per share = \$3; shares = 500 / 3 = 166.7, round down to 166. Actual risk \$498. A wider stop gives fewer shares so the dollar risk stays constant. See [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md).
</details>

<details><summary>[Easy] 12. What win rate breaks even at 1:3 risk:reward?</summary>

1 / (1 + 3) = 25% before costs. In practice you need meaningfully more to cover costs and survive a streak of nine or ten losses. See [Risk-Reward, Expectancy and Kelly](../08-risk-management/02-risk-reward-expectancy-and-kelly.md).
</details>

<details><summary>[Medium] 13. Win rate 45%, average win 1.6R, average loss 1R. What is the expectancy?</summary>

E = 0.45 x 1.6 - 0.55 x 1 = 0.72 - 0.55 = +0.17R per trade. At \$500 per R that is \$85 per trade before costs; if costs average 0.1R, the net edge falls to 0.07R, so most of it is friction.
</details>

<details><summary>[Medium] 14. After a 20% drawdown, what gain restores the account? And after 50%?</summary>

Required gain = d / (1 - d): +25% after -20% (0.80 x 1.25 = 1), and +100% after -50%. Recovery is nonlinear, which is why limiting drawdown matters more than maximising upside. See [Drawdown and Portfolio Risk](../08-risk-management/03-drawdown-and-portfolio-risk.md).
</details>

<details><summary>[Medium] 15. What is full Kelly for a 50% win rate and 1:2 payoff, and what do you actually use?</summary>

f* = W - (1 - W) / R = 0.5 - 0.5 / 2 = 0.25, so full Kelly says risk 25% per trade. That is extremely volatile (three losses cost 58%) and assumes a precisely known edge. Half Kelly is 12.5% (about 76% of the growth), and most traders use a flat 0.5% to 2%. Betting 2x Kelly gives zero growth.
</details>

<details><summary>[Hard] 16. A crypto long is opened at 10x leverage with 0.5% maintenance margin at 100. Where is liquidation and what is the implication for the stop?</summary>

Liquidation is about 100 x (1 - 1/10 + 0.005) = 90.5, a 9.5% drop. Any stop placed below 90.5 is irrelevant because the exchange liquidates first, and an hourly wick can reach that level. Keep the stop well inside it and size by risk, not by margin. See [Leverage, Margin and Risk of Ruin](../08-risk-management/04-leverage-margin-and-risk-of-ruin.md).
</details>

<details><summary>[Hard] 17. A 55% win rate on symmetric bets: ruin probability at 10% versus 5% risk per trade?</summary>

Edge e = 0.10; ratio (1 - e) / (1 + e) = 0.818. N = 1 / risk: at 10%, N = 10 and ruin = 0.818^10 = 13.4%; at 5%, N = 20 and ruin = 1.8%; at 1%, it is about 2 in a billion. Assumes independent trades and a known edge, so reality is worse.
</details>

<details><summary>[Medium] 18. You hold three tech longs, each risking 1%. How much risk do you carry?</summary>

Nominally 3% if all three stop out; if their correlation is high (say 0.8 or more) they behave as one 3% position, and correlations rise in a sell-off. Cap portfolio heat (4% to 6%), set a per-theme cap, or reduce each position. See [Drawdown and Portfolio Risk](../08-risk-management/03-drawdown-and-portfolio-risk.md).
</details>

## Psychology

<details><summary>[Easy] 19. What is revenge trading and how do you prevent it?</summary>

Taking a low-quality, oversized trade immediately after a loss to win it back. Prevent it with rules set in advance: a cooling-off period of 15 to 30 minutes, a daily loss limit of 2% to 3%, a max-trade count and a pre-trade checklist. See [Revenge Trading and Overtrading](../09-psychology-and-discipline/03-revenge-trading-and-overtrading.md).
</details>

<details><summary>[Medium] 20. Why do traders cut winners early and hold losers?</summary>

Loss aversion and the disposition effect: realising a gain feels good and realising a loss feels like admitting error. The result is a small average win and a large average loss, which destroys expectancy even with a high win rate. Pre-set stops and targets, and tracking average R on winners and losers, counter it. See [Trading Plan and Cognitive Biases](../09-psychology-and-discipline/02-trading-plan-and-cognitive-biases.md).
</details>

<details><summary>[Medium] 21. Which journal metrics do you review monthly, and why?</summary>

Expectancy (average R), win rate, average win and loss in R, profit factor, maximum drawdown, results by setup type and count of rule breaks. They show which setups to keep or drop and whether losses come from the plan or from deviations from it. See [Trading Journal and Performance Review](../09-psychology-and-discipline/04-trading-journal-and-performance-review.md).
</details>

<details><summary>[Hard] 22. You are on a ten-trade winning streak. What do you do with size and why?</summary>

Nothing changes. Ten wins at a 60% win rate happen routinely by chance, and overconfidence is a leading cause of blow-ups. Keep the same risk percentage unless a pre-written rule (such as a new equity high) says otherwise, and judge the process (did I follow the plan?) rather than the outcome. See [Emotional Discipline](../09-psychology-and-discipline/01-emotional-discipline-fear-and-greed.md).
</details>

## Backtesting

<details><summary>[Easy] 23. What is lookahead bias and how do you avoid it in code?</summary>

Using information that was not available at decision time, for example trading today's close signal at today's close. In pandas, shift signals by one bar (`signal.shift(1)`) before multiplying by returns, and compute indicators only from past data. See [Backtesting Basics](../10-backtesting-and-systematic-trading/01-backtesting-basics.md).
</details>

<details><summary>[Medium] 24. What is survivorship bias?</summary>

Testing only on securities that still exist today excludes delisted and bankrupt names, overstating returns and understating drawdowns. Use point-in-time constituents including dead tickers. See [Backtesting Basics](../10-backtesting-and-systematic-trading/01-backtesting-basics.md).
</details>

<details><summary>[Medium] 25. You tested 20 independent strategy variants and the best one looks significant at 5%. Is it?</summary>

The chance that at least one of 20 independent null strategies passes at 5% is 1 - 0.95^20 = 64%, so the best result is likely noise. Correct for multiple testing, keep out-of-sample data and prefer parameter plateaus to sharp peaks. See [Overfitting and Robustness](../10-backtesting-and-systematic-trading/02-overfitting-and-robustness.md).
</details>

<details><summary>[Medium] 26. A backtest shows 0.15R gross per trade over 1,000 trades; costs are 0.08R. What do you conclude?</summary>

Net expectancy is 0.15 - 0.08 = 0.07R, so 53% of the edge goes to friction, and the result is fragile to a small rise in slippage (at 0.15R costs the edge is zero). Total net edge is 70R across 1,000 trades; at \$500 per R that is \$35,000, but a modest cost increase erases it. Stress-test costs and fills.
</details>

<details><summary>[Hard] 27. Explain walk-forward testing and why it is better than a single in-sample optimisation.</summary>

Optimise parameters on a training window, test on the next unseen window, roll forward and stitch only the out-of-sample segments. It mimics real deployment where parameters are chosen from the past and applied to the future, exposing overfit parameters that a single fit would hide. See [Walk-Forward and Forward Testing](../10-backtesting-and-systematic-trading/03-walk-forward-and-forward-testing.md).
</details>

## Fundamental Analysis

<details><summary>[Easy] 28. Price is 150 and EPS is 6. What is P/E, and what does it mean?</summary>

P/E = 150 / 6 = 25: investors pay \$25 per \$1 of annual earnings (earnings yield 4%). Alone it means little; compare it with peers, the company's own history and growth. See [Valuation Ratios](../11-fundamental-analysis/06-valuation-ratios.md).
</details>

<details><summary>[Medium] 29. Net margin 10%, asset turnover 1.5, equity multiplier 2. What is ROE and what does it tell you?</summary>

DuPont: ROE = 0.10 x 1.5 x 2 = 30%. A third of that comes from leverage; a company getting 30% from margin and turnover alone is lower risk than one reaching it through debt. See [Profitability Ratios](../11-fundamental-analysis/04-profitability-ratios.md).
</details>

<details><summary>[Medium] 30. Earnings grew 20% but operating cash flow fell. Why does it matter?</summary>

Earnings may be inflated by accruals, aggressive revenue recognition (receivables growing faster than revenue) or one-time gains. Cash flow should track or exceed net income over time. Check receivables, inventory, capitalised costs and footnotes. See [Earnings Quality](../11-fundamental-analysis/15-earnings-quality.md).
</details>

<details><summary>[Medium] 31. EBIT is 500 and interest expense is 100. What is interest coverage and is it safe?</summary>

500 / 100 = 5x. That is comfortable in normal conditions, but for cyclical firms stress-test: if EBIT halves to 250, coverage is 2.5x, still positive but approaching trouble; below about 1.5x is distress territory. See [Liquidity and Leverage Ratios](../11-fundamental-analysis/05-liquidity-and-leverage-ratios.md).
</details>

<details><summary>[Hard] 32. Final-year free cash flow is 100, terminal growth 3%, discount rate 10%, five years out. What is the present value of the terminal value?</summary>

TV = 100 x 1.03 / (0.10 - 0.03) = 103 / 0.07 = 1,471. Discounted five years: 1,471 / 1.1^5 = 1,471 / 1.6105 = 913.6. Terminal value usually dominates a DCF, so test sensitivity to g and r (at g = 4% it rises to 1,733). Keep g modest (2% to 3%). See [DCF Valuation](../11-fundamental-analysis/07-dcf-valuation.md).
</details>

<details><summary>[Hard] 33. Intrinsic value is estimated at 120. What price gives a 30% margin of safety and why require one?</summary>

120 x (1 - 0.30) = 84. The margin protects against estimation error, bad luck and a wrong terminal value; if the price is below intrinsic value only in the bull case, the margin is thin. See [Margin of Safety](../11-fundamental-analysis/09-margin-of-safety.md).
</details>

## Options

<details><summary>[Easy] 34. You buy a 100 call for \$3. What are breakeven, max loss and max gain?</summary>

Breakeven at expiry is 103. Max loss is the premium, \$3 x 100 = \$300. Max gain is unlimited. See [Calls and Puts](../12-options/01-calls-and-puts.md).
</details>

<details><summary>[Medium] 35. Sell the 95/90 put spread for a \$1.50 credit. Max loss, return on capital and breakeven?</summary>

Width is \$5, so max loss = (5.00 - 1.50) x 100 = \$350 per contract; max gain \$150. Return on capital = 150 / 350 = 42.9%. Breakeven = 95 - 1.50 = 93.50. Credit is 30% of width, meeting the minimum-credit rule. See [Income and Neutral Strategies](../12-options/08-income-and-neutral-strategies.md).
</details>

<details><summary>[Medium] 36. Why can a long call lose money even if the stock rises after earnings?</summary>

IV crush: implied volatility inflates pre-event and collapses after, deflating option value (vega loss) and theta also runs. The stock must move more than the market priced in. Consider spreads or selling premium when IV rank is high. See [Implied vs Historical Volatility](../12-options/05-implied-vs-historical-volatility.md).
</details>

<details><summary>[Hard] 37. You own 10 call contracts with delta 0.30. How do you delta-hedge and what remains?</summary>

Delta = 0.30 x 10 x 100 = 300 shares, so short 300 shares to be delta-neutral. Gamma means delta changes with price, so the hedge needs rebalancing as the stock moves (if delta rises to 0.40, you now need 400 short). You remain exposed to theta, vega and gamma. See [Delta and Gamma](../12-options/03-delta-and-gamma.md).
</details>

<details><summary>[Medium] 38. Why prefer defined-risk spreads to naked short options for retail accounts?</summary>

A naked put's worst case is strike x 100 minus credit, and a naked call's is unlimited; margin is not the loss ceiling. A 20% gap on a naked 95 put sold from 100 costs about (95 - 80) x 100 - credit, while a 95/90 spread caps loss at \$350. See [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md).
</details>

<details><summary>[Hard] 39. When can a short option be assigned early and how do you manage it?</summary>

American-style options can be exercised before expiry; short calls are most at risk just before an ex-dividend date when the dividend exceeds remaining time value, and deep in-the-money short puts can be exercised when time value is minimal. Close or roll before expiration or ex-dividend if you do not want the stock, and decide on assignment in advance. See [Assignment and Expiration](../12-options/11-assignment-and-expiration.md).
</details>

**Connections:** [Pre-Trade Checklist and Rules](01-pre-trade-checklist-and-rules.md) | [Risk Management](../08-risk-management/README.md) | [Options](../12-options/01-calls-and-puts.md)
