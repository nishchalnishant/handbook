---
module: "Trading / Trading Strategies"
topic: "Swing Trading"
subtopic: "Multi-day pullback, support-resistance and breakout setups on 4H and daily charts, time stops, overnight gap risk"
prerequisites: ["01-trend-following.md", "../06-advanced-concepts/01-multiple-timeframe-analysis.md"]
difficulty: "intermediate"
tags: ["swing-trading", "pullback", "time-stop", "daily-chart", "gap-risk"]
status: "unread"
---

# Swing Trading

```mermaid
flowchart TD
    A["Weekly bias"] --> B["Daily structure and levels"]
    B --> C{"Setup type"}
    C -->|"Trend"| D["Pullback to 20 or 50 EMA"]
    C -->|"Range"| E["Bounce at support or resistance"]
    C -->|"Compression"| F["Breakout with close and volume"]
    D --> G["Confirmation candle"]
    E --> G
    F --> G
    G --> H["Stop beyond swing, size to risk"]
    H --> I["Target next structure or trail"]
    I --> J["Time stop after 5 to 10 days"]
```

## 1. The Problem & Intuition

Scalping demands a screen and fast reflexes; position trading demands patience and tolerance for large adverse excursions. Between them sits a practical problem: a part-time trader wants a method that fits around a job, produces enough trades to learn from, and still earns meaningful moves. Swing trading answers it by holding for several days to a few weeks, capturing a single "swing" inside a trend or between support and resistance.

The central insight is that prices move in waves, not straight lines. Even a strong uptrend consists of advances and retracements, and the retracements are where risk is lowest because they end at identifiable structure: a prior higher low, a rising moving average, a trendline. A swing trader buys that retracement rather than the extension. Because the horizon is days, a daily or 4H chart carries enough information; one-minute noise is irrelevant, and a close beyond a level is a reliable confirmation. The corresponding costs are overnight risk (gaps) and the dead capital of a trade that goes nowhere, so a time limit is part of the plan.

Swing trading is also the natural place to combine ideas. It borrows the pullback entry of trend following, the level-based fade of mean reversion, and the breakout of range expansion, using a higher timeframe to choose among them.

## 2. First-Principles Mechanics

**Timeframes.** Use 4H or daily for structure and levels, optionally 1H for refining entry, and the weekly chart for bias: go long only when the weekly trend is bullish. Check the next higher timeframe before every trade.

**Three setup families.** In a trend, wait for a pullback to a prior HL, the 20 or 50 EMA, or a trendline, and look for a bullish candle or pattern (hammer, engulfing) before entering on a break of its high or on the next open. At support or resistance in a range, enter after a confirmation candle at a clear level. On compression, enter a breakout of a flag or range with a close beyond the level and preferably volume, on the close or on a retest. In every case the confirmation is a close beyond a level or a closing candle in your direction, which reduces the false signals of faster charts. Candle patterns need context: a hammer at support in an uptrend is meaningful; a hammer in the middle of a range is noise.

**One primary reason.** Each entry should have one clear reason, such as "pullback to 20 EMA in an uptrend" or "flag break with volume." If you need five indicators to justify a trade, the setup is weak. Use one or two indicators at most, and avoid duplicates, since RSI, stochastic and CCI give largely the same overbought and oversold information.

**Stop.** Place it where the thesis is wrong: below the swing low that defined the setup (above the swing high for shorts), or below the pattern. Add a buffer, either about 0.5 percent or an ATR-based amount, so normal noise does not stop you out, or use a daily close beyond the level as invalidation. If you cannot identify a logical stop, skip the trade; never decide the stop afterward.

**Targets and time.** Take profit at the next structure, a fixed 1:2 or 1:3 R:R, or by trailing under successive swing lows and exiting on a lower low. Take a partial at the first target and trail the rest. A time stop of 5 to 10 days exits trades that have not worked, so capital is not locked in a stalled idea.

**Sizing.** Risk percent of account = (Entry - Stop) x Size / Account. Multi-day stops are wider than intraday stops, so size is smaller for the same risk. Target roughly 2 to 3 percent of the account gained for 1 percent risked.

| Setup | Entry trigger | Stop | Typical target | Good when |
|---|---|---|---|---|
| Trend pullback | Break of rejection candle high at EMA or HL | Below pullback swing low | Prior high, then trail | Weekly and daily agree |
| Range bounce | Confirmation candle at support | Below support | Opposite side of range | ADX low, clear levels |
| Breakout | Close beyond level, volume | Back inside the pattern | Measured move | Contraction before the move |

## 3. Worked Numerical / Trace Example

Account \$50,000, 1 percent risk = \$500. A stock is in a daily and weekly uptrend. It pulls back to the rising 20 EMA, printing a bullish engulfing candle whose high is 52.00. The pullback swing low is 50.40.

1. Entry: break of the candle high, 52.00 plus a 0.10 buffer is 52.10.
2. Stop: 50.40 minus 0.60 for noise = 49.80, giving a risk of 52.10 - 49.80 = 2.30 per share.
3. Size: 500 / 2.30 = 217.4, so 217 shares. Notional = 217 x 52.10 = \$11,305.70, about 22.6 percent of the account.
4. Target at 2.5R: 52.10 + 2.5 x 2.30 = 57.85. The next resistance is at 58.00, close enough to use as a structure target.
5. Plan: sell half (108 shares) at 55.50 (1.5R), move the stop on the rest to breakeven, trail under swing lows, and exit by day 10 regardless.

Outcome if the first half is sold at 55.50 and the second half stops at breakeven: profit = 108 x (55.50 - 52.10) = 108 x 3.40 = \$367.20, which is about 0.73R on the full position. If the full position instead reaches 57.85: 217 x 5.75 = \$1,247.75, or about 2.5R. If the stop is hit at 49.80: loss = 217 x 2.30 = \$499.10. Overnight gap risk is real: an open at 48.00 instead produces 217 x 4.10 = \$889.70, about 1.8R, so some traders reduce size into earnings.

## 4. Minimal Code / Config / Execution Pattern

A vectorized swing pullback screen: uptrend (close above the 50 EMA), the bar's low touches the 20 EMA, and the bar closes back above it. A signal at bar t gives a position from bar t+1 for five bars, which implements a time stop. Costs are charged on each position change.

```python
import numpy as np
import pandas as pd

def swing_backtest(df: pd.DataFrame, hold=5, cost_bps=10):
    close, low = df["close"], df["low"]
    ema20 = close.ewm(span=20, adjust=False).mean()
    ema50 = close.ewm(span=50, adjust=False).mean()
    setup = (close > ema50) & (low <= ema20) & (close > ema20)
    in_trade = setup.astype(float).rolling(hold).max()      # hold N bars after signal
    pos = in_trade.shift(1).fillna(0.0)                     # enter next bar
    ret = close.pct_change().fillna(0.0)
    cost = pos.diff().abs().fillna(0.0) * cost_bps / 1e4
    strat = pos * ret - cost
    n_trades = int(((pos.diff() > 0).sum()))
    return strat, n_trades

rng = np.random.default_rng(5)
idx = pd.bdate_range("2016-01-01", periods=2000)
c = pd.Series(50 * np.exp(np.cumsum(rng.normal(0.0005, 0.014, len(idx)))), index=idx)
df = pd.DataFrame({"close": c, "low": c * (1 - np.abs(rng.normal(0, 0.006, len(idx))))}, index=idx)
strat, n = swing_backtest(df)
print("equity:", round((1 + strat).prod(), 3), "trades:", n, "per year:", round(n / 8, 1))
```

Extend this on real data across many symbols and 4H or daily history spanning trending and ranging regimes. Define "pullback" (touch of the 20 EMA), "confirmation" (a bullish engulfing) and the stop (below the pullback low) in code, and report win rate, average R, maximum drawdown and trades per year. Depending on the rules, expect roughly 20 to 100 trades per year per symbol. Use a rolling optimization window and an out-of-sample test.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Overnight gap | Loss larger than 1R | Stops are not guaranteed across the close | Reduce size around earnings; model gaps |
| Entering mid-range | Stop-outs with no clear level | Trading without structure | Only trade at a level or confirmed breakout |
| Stop too tight | Stopped out, then the move happens | Arbitrary tick stop inside noise | Structure or ATR-based buffer |
| Dead capital | Position flat for weeks | No time stop | Exit after 5 to 10 days if not working |
| Fighting the weekly | Pullback entries fail repeatedly | Counter-trend to higher timeframe | Check weekly bias first |
| Too many indicators | Conflicting signals, hesitation | Indicator overload | One reason per trade, one or two indicators |

**What breaks first in practice:** the gap. Swing trades are the first style where the account can lose more than planned because the market is closed when it moves. The second failure is selectivity: with many symbols and daily charts there are always setups, and traders take mediocre ones. A cap on trades per day and a rule that every entry has a single clear reason keeps the standard high.

## 6. Interview Angles

### [Easy] Why does a swing trader check the weekly chart?

The weekly sets bias. A daily pullback in a weekly uptrend has a tailwind, while the same pattern in a weekly downtrend is a counter-trend bounce. Using the higher timeframe means taking fewer, better trades.

**Cross-questions to expect:** What if the weekly and daily disagree? Which timeframe decides stops? How would you test whether the weekly filter helps?

**Trap:** Using the higher timeframe only after the trade has already gone against you.

### [Medium] You hold 217 shares long at 52.10 with a stop at 49.80. The stock gaps to 48.00 overnight. What did you lose, and what would you change?

The loss is 217 x (52.10 - 48.00) = 217 x 4.10 = \$889.70, about 1.8R against a planned \$499.10. Stops convert to market orders at the open. Changes: reduce size before known events such as earnings, accept that planned risk is a lower bound, and in backtests fill at the open rather than at the stop price. Position sizing should assume some gap multiple.

**Cross-questions to expect:** Would options define the risk better? How often do gaps exceed the stop? Does a wider stop reduce gap damage?

**Trap:** Assuming the stop fills at its price.

### [Hard] Your swing system trades 60 times per year with a 45 percent win rate, 2R winners, 1R losers, and 0.10R cost per trade. Compute annual expectancy and judge the drawdown risk at 1 percent risk per trade.

Gross expectancy is 0.45 x 2 - 0.55 x 1 = 0.35R; net of cost it is 0.25R per trade. Over 60 trades that is 15R, about 15 percent per year at 1 percent risk (before compounding). For drawdown, the expected longest losing streak in n trades is about ln(n x p_win) / ln(1 / p_loss) = ln(27) / ln(1 / 0.55) = 3.30 / 0.598, roughly 5.5 trades, so a 5 to 6R run of losses in a year is normal, and a 15 percent drawdown needs a streak far outside the average. The true risk is estimation error: if the win rate is really 40 percent, net expectancy is 0.4 x 2 - 0.6 - 0.1 = 0.10R, or 6R a year, and a flat year becomes plausible. Simulate the trade distribution rather than trusting a single formula.

**Cross-questions to expect:** How many trades do you need to know the edge is real? What happens to drawdown if positions are correlated? Would you scale risk with confidence?

**Trap:** Quoting streak probability alone as the drawdown risk and treating the backtest win rate as known.

## 7. Takeaways & Connections

- Swing trading holds days to weeks to capture a swing within a trend or between levels.
- Use the weekly for bias, the daily for structure, and enter on a confirming close.
- Every trade needs a structural stop and one clear reason.
- Use a time stop of 5 to 10 days to avoid dead capital.
- Gap risk makes realized loss exceed planned loss; size accordingly.
- Test across symbols and regimes with costs and out-of-sample data.

**Connections:** [Trend Following](01-trend-following.md), [Breakout Strategies](02-breakout-strategies.md), [Mean Reversion](03-mean-reversion.md), [Multiple Timeframe Analysis](../06-advanced-concepts/01-multiple-timeframe-analysis.md), [Trend and Market Structure](../02-price-action/01-trend-and-market-structure.md), [Continuation Patterns](../04-chart-patterns/03-continuation-patterns.md), [Drawdown and Portfolio Risk](../08-risk-management/03-drawdown-and-portfolio-risk.md).
