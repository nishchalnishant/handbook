---
module: "Trading / Trading Strategies"
topic: "Trend Following"
subtopic: "Pullback entries, break-of-structure entries, trailing stops, low-win-rate high-payoff expectancy"
prerequisites: ["../02-price-action/01-trend-and-market-structure.md", "../05-indicators/01-trend-indicators.md"]
difficulty: "intermediate"
tags: ["trend-following", "pullback", "trailing-stop", "expectancy", "moving-average"]
status: "unread"
---

# Trend Following

```mermaid
flowchart TD
    A["Higher-timeframe trend (HH/HL)"] --> B{"Regime filter passes?"}
    B -->|"No"| X["Stand aside"]
    B -->|"Yes"| C["Wait for pullback to structure"]
    C --> D["Rejection candle at HL or EMA"]
    D --> E["Enter on break of candle high"]
    E --> F["Stop below pullback low"]
    F --> G["Trail under successive HLs"]
    G --> H["Exit when structure breaks"]
```

## 1. The Problem & Intuition

Most retail losses come from trying to call turning points. A trader sees a stock up 30 percent, decides it is "overextended," shorts it, and watches it rise another 40 percent. Prediction of reversals is hard because the information that would justify a reversal is usually not yet in the price. Trend following inverts the question. Instead of asking where the market will turn, it asks what the market is already doing and whether you can join it with a small, defined risk.

The edge is behavioral and structural at once. Institutions cannot build a large position in one print, so a large buyer accumulates over days or weeks, and each pullback is another opportunity for them to add. Anchoring and the disposition effect make participants slow to update on news, so prices drift in the direction of the information instead of jumping to the new value. The result is serial correlation in returns at medium horizons: moves that have lasted tend, more often than chance, to last a while longer.

The cost of this edge is psychological. A trend follower is wrong often. Typical win rates are 40 to 50 percent, and many trades end as small losses or give back most of an open profit before the trend finally breaks. The strategy pays because the winners are several times larger than the losers. If you cannot sit through a string of five stop-outs, you will abandon the system right before the trade that pays for the year. This lesson builds the mechanics so that the losses are small and bounded, which is the only thing that makes the waiting tolerable.

## 2. First-Principles Mechanics

A trend is defined structurally: higher highs and higher lows (HH/HL) in an uptrend, lower highs and lower lows (LH/LL) in a downtrend, on the timeframe you trade. Ideally a higher timeframe agrees, so a 4H pullback is bought only when the daily is also in an uptrend. The trade has four parts: a regime filter, an entry trigger, a stop, and an exit rule.

**Regime filter.** Trend strategies lose money in chop, so you gate them. Common filters are price above the 200-period moving average for longs (below for shorts), or ADX above 25 to say the market is trending at all. The filter does not need to be clever. Its job is to keep you from running a trend strategy in a range, which is where most whipsaw losses accumulate.

**Entry triggers.** There are two families. A *pullback entry* waits for price to retrace to a prior HL, a rising trendline, or a key moving average (20 or 50 EMA), then buys a rejection candle (hammer, bullish engulfing) by entering on a break of that candle's high. Shorts mirror this at a prior LH or falling MA. A *break-of-structure (BOS) entry* waits for price to take out the last HH after the pullback (long) or the last LL (short), entering on the break or on a retest of the broken level. Confirmation improves both: volume expansion on the entry candle, or a candle that closes strongly in your direction. Pullback entries give tighter stops and better R but get missed when the market does not retrace. BOS entries are earlier to confirm but have wider stops.

**Stop.** The stop belongs where the setup is wrong, not at an arbitrary percentage: below the last HL (long) or above the last LH (short), or below the pullback low. Add a small buffer, roughly 0.1 percent or a few ticks, or use "close below the level" as the invalidation, so a wick does not stop you out of a valid trade. When structure is unclear, set distance with ATR, for example stop = entry minus 2 ATR, or the lower of the swing-low stop and that ATR stop.

**Exit.** Three options exist and they can be combined. A fixed target at 1:2 or 1:3 R is simple. A structure target at the next resistance (support for shorts) is natural. A trailing stop under each new higher low lets the trend decide the exit, and is the choice that produces the fat right tail. The trade is invalidated when structure breaks, such as a lower low in an uptrend: exit or cut size.

**Sizing.** Risk a fixed fraction of the account, so Size = (Account x Risk%) / |Entry - Stop|. Trend trades use wide targets (1:2 to 1:3 or more) because trends extend; the minimum acceptable plan R:R is 1:1.5 to 1:2.

| Property | Pullback entry | Break-of-structure entry |
|---|---|---|
| Trigger | Rejection candle at HL, trendline, or EMA | Close or break above last HH after pullback |
| Stop distance | Tight (below pullback low) | Wider (below the new HL) |
| Missed trades | Common if no retracement | Rare |
| Typical R | 2 to 4 | 1.5 to 3 |
| Failure shape | Level slices through, full stop | Fakeout back below the broken high |

## 3. Worked Numerical / Trace Example

Account \$50,000, risk 1 percent per trade, so risk per trade is \$500. A stock is in a daily uptrend above its 200 EMA. It pulls back to the 20 EMA near 98, prints a hammer with a high of 100, and the prior HL is at 95.50.

1. Entry: buy-stop at 100.00, just above the hammer high.
2. Stop: 95.50 minus a 0.50 buffer is 95.00. Risk per share is 100.00 - 95.00 = 5.00.
3. Size: 500 / 5.00 = 100 shares. Notional is \$10,000, or 20 percent of the account.
4. Fixed target at 2R would be 110.00, a gain of \$1,000. A trailing plan instead moves the stop to each new HL.

Now the expectancy that justifies waiting. Suppose across 100 trades the win rate is 40 percent, the average winner is 3R and the average loser is 1R (a loser sometimes exits slightly better than the stop, but assume a full 1R).

Expectancy = 0.40 x 3R - 0.60 x 1R = 1.20R - 0.60R = +0.60R per trade, or \$300 at \$500 per R. Over 100 trades that is +60R, or \$30,000 before costs. Compare a high-win-rate version: a 70 percent win rate with 0.4R winners and 1R losers has expectancy 0.28R - 0.30R = -0.02R. The strategy that wins often loses money. Also note the longest losing streak: with a 60 percent loss rate, the probability of five losses in a row is 0.6^5, about 7.8 percent per starting trade, so over 100 trades you should expect to see such streaks. Six R of drawdown is therefore normal, which is why per-trade risk must be small.

## 4. Minimal Code / Config / Execution Pattern

A vectorized dual-EMA trend filter with a 200-bar regime gate. The position is the signal shifted one bar so a bar's close can only influence the next bar's holding, and costs are charged on every change in position.

```python
import numpy as np
import pandas as pd

def trend_backtest(close: pd.Series, fast=20, slow=50, regime=200, cost_bps=5):
    ema_f = close.ewm(span=fast, adjust=False).mean()
    ema_s = close.ewm(span=slow, adjust=False).mean()
    sma_r = close.rolling(regime).mean()
    signal = ((ema_f > ema_s) & (close > sma_r)).astype(float)  # long-only
    pos = signal.shift(1).fillna(0.0)                          # no lookahead
    ret = close.pct_change().fillna(0.0)
    cost = pos.diff().abs().fillna(0.0) * cost_bps / 1e4        # per side
    strat = pos * ret - cost
    return pd.DataFrame({"pos": pos, "strat": strat, "bh": ret})

rng = np.random.default_rng(7)
idx = pd.bdate_range("2015-01-01", periods=2500)
close = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0004, 0.01, len(idx)))), index=idx)
res = trend_backtest(close)
equity = (1 + res[["strat", "bh"]]).cumprod()
trades = int((res["pos"].diff().abs() > 0).sum())
print(equity.iloc[-1].round(2).to_dict(), "position changes:", trades)
```

The synthetic series has no real trend persistence, so the result only demonstrates the mechanics. On real data, run it across many instruments and a decade or more so you see several regimes, report win rate, average R, maximum drawdown and profit factor, and vary the EMA periods to check that performance does not collapse for neighboring values. Optimize in sample and confirm out of sample.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Whipsaw in a range | Repeated small stop-outs around the MA | Trend system run in a non-trending regime | Add ADX or 200-MA filter; stand aside when flat |
| Giving back open profit | Winner reverses to breakeven or small loss | Fixed target absent and trail too loose or too late | Trail under successive HLs; take partial at 1.5R |
| Stop hunted by a wick | Stopped out, then price continues | Stop exactly at the swing low | Add buffer or require a close below the level |
| Late entry | Entry far above structure, stop huge | Chasing after the move has run | Wait for pullback or retest; use limit at level |
| Abandoning the system | Skipped trades after a losing streak | Risk per trade too large for the win rate | Risk 0.5 to 1 percent; pre-commit to the rules |
| Correlated positions | Several longs lose together | Same factor across instruments | Cap total correlated risk |

**What breaks first in practice:** discipline, not the logic. The system works on paper with a 40 percent win rate, but after five consecutive losses traders skip the next valid signal, and that signal tends to be the large winner. The second failure is the regime filter being too loose, so the account bleeds slowly in a range through many small losses and costs before any clear trend arrives.

## 6. Interview Angles

### [Easy] Why does a trend-following strategy with a 40 percent win rate make money?

Because expectancy is win rate times average win minus loss rate times average loss, and trend following skews the payoff. If winners average 3R and losers 1R, expectancy is 0.4 x 3 - 0.6 x 1 = +0.6R per trade. The strategy loses often but caps each loss with a structural stop and lets winners run with a trailing stop.

**Cross-questions to expect:** What win rate do you need at 1:2 R:R to break even (about 33 percent before costs)? How does a trailing stop change the win rate and average win?

**Trap:** Saying a low win rate means a bad strategy. Win rate alone is meaningless without payoff.

### [Medium] Your trend system loses money for six months in a sideways market. What do you change?

First confirm it is a regime issue rather than a broken edge: compare losses against periods where ADX was below 20 or price was crossing the 200-MA repeatedly. Add a regime filter, tighten per-trade risk during the drought, and reduce the number of correlated instruments. Do not re-optimize the entry parameters to fit the chop, since that makes the system fail when the trend returns.

**Cross-questions to expect:** How do you tell a regime from a failed edge? Would you size down or turn the system off? How do you backtest the filter without overfitting?

**Trap:** Curve-fitting the EMA periods to the last six months.

### [Hard] Size the trade and compute the loss: account \$80,000, 0.75 percent risk, entry 250, stop 241, and a gap down opens the stock at 232 before your stop executes.

Risk budget is 80,000 x 0.0075 = \$600. Risk per share is 250 - 241 = 9, so size is 600 / 9 = 66 shares (66.67 rounded down). The realized loss on the gap is 66 x (250 - 232) = 66 x 18 = \$1,188, which is 1.98R and about 1.5 percent of the account. A stop is a trigger, not a guarantee, so gap risk means actual risk exceeds planned risk; size to survive that, and reduce size ahead of earnings or events.

**Cross-questions to expect:** How would you hedge gap risk (options, smaller size)? Does a wider stop help with gaps? How should you model gaps in a backtest?

**Trap:** Assuming the stop fills at the stop price in the backtest.

## 7. Takeaways & Connections

- Trend following trades what the market is doing, with a structural stop; it does not predict reversals.
- A 40 to 50 percent win rate is normal; profit comes from winners several times larger than losers.
- Gate the strategy with a regime filter, since chop is its main cost.
- Prefer a trailing stop under higher lows to let the right tail pay for the losses.
- Size from the stop distance, and treat gaps as extra risk beyond the plan.
- Always test across instruments and regimes, include costs, and verify out of sample.

**Connections:** [Trend and Market Structure](../02-price-action/01-trend-and-market-structure.md), [Trend Indicators](../05-indicators/01-trend-indicators.md), [Multiple Timeframe Analysis](../06-advanced-concepts/01-multiple-timeframe-analysis.md), [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md), [Risk-Reward, Expectancy and Kelly](../08-risk-management/02-risk-reward-expectancy-and-kelly.md), [Walk-Forward Testing](../10-backtesting-and-systematic-trading/03-walk-forward-and-forward-testing.md), [Module README](README.md).
