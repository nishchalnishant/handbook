---
module: "Trading / Options"
topic: "Options with Technical Analysis"
subtopic: "Entry timing, matching DTE to the chart horizon, ATR-based strikes and expected move, underlying-based stops, multi-timeframe alignment"
prerequisites: ["11-assignment-and-expiration.md"]
difficulty: "intermediate"
tags: ["options", "technical-analysis", "atr", "expected-move", "dte", "stops", "multi-timeframe"]
status: "unread"
---

# Options with Technical Analysis

```mermaid
flowchart TD
    A["Chart setup (weekly then daily)"] --> B["Estimate time horizon"]
    B --> C["Pick DTE = 1.5 x horizon"]
    A --> D["ATR move to expiry"]
    D --> E["Pick strikes from expected move"]
    A --> F["Invalidating level on the underlying"]
    F --> G["Price option at that level"]
    G --> H["Size: 1% risk / loss per contract"]
    C --> H
    E --> H
```

## 1. The Problem & Intuition

A stock trader who is right on direction but early pays only opportunity cost. An options buyer who is right on direction but early pays opportunity cost plus decay, and if the stock then drifts sideways long enough, the option expires worthless while the chart finally breaks out a week later. The chart tells you where and roughly when; the option demands that you be right about both and about the price you pay for being wrong.

Technical analysis becomes much more useful once it is turned into option inputs. A trigger decides when to enter. The expected holding period of the pattern decides the expiration. The average daily range decides how far the strike can be placed and what the market should be charging. A level on the underlying, not a percentage of premium, decides when you are wrong, and from that level you compute what the option will be worth and therefore how many contracts you can afford. This lesson connects those four steps.

## 2. First-Principles Mechanics

**Why entry timing matters more with options.** Option time value decays with `sqrt(T)`. A 30-day ATM option loses `1 - sqrt(23/30) = 12.4` percent of its time value in the first week and `sqrt(7/30) = 48` percent in the last week. So entering a week early costs about an eighth of the premium if you wait the first week out, and sitting through the final 7 days costs about half. The source claim that one wasted week costs 30 percent is wrong at 30 DTE; the first week is cheap in dollars, but the position then reaches the steep part of the curve sooner. The practical rule is unchanged: enter on the trigger, not in anticipation.

**Signal to structure.**

| Technical signal | Options structure |
|---|---|
| Breakout above resistance on volume | Long call or bull call spread; enter on breakout or first pullback to the level |
| Bullish reversal at support (hammer, engulfing) | Long call, or bull put spread with short strike below support |
| Bullish moving-average cross | Long call, or close put hedges |
| Oversold RSI at support | Bull put spread below support; long call only with a catalyst |
| Breakdown below support | Long put or bear put spread |
| Price stalling at major resistance | Partial profit on longs; short call strikes at or just above the level |

**Matching DTE to the horizon.** The chart's expected duration is the minimum life of the option, and theta eats the part you did not plan for. Use about 1.5 times the horizon.

| Pattern or catalyst | Expected timeframe | DTE to use |
|---|---|---|
| Earnings (directional) | 1 to 2 days | 7 to 14 DTE, closed right after |
| Bull flag breakout | 1 to 3 weeks | 30 to 45 |
| Weekly resistance break | 4 to 8 weeks | 60 to 90 |
| Head-and-shoulders top | 6 to 12 weeks | 90 to 120 |
| Base breakout, cup-and-handle | 3 to 6 months | 120 to 180 or LEAPS |
| Sector rotation | 3 to 6 months | 90 to 180 |

Longer DTE allows more OTM strikes because the move has time to occur; very short DTE should stay near the money.

**ATR as a volatility ruler.** Average True Range over 14 days measures the typical daily range, including gaps. To scale it to a horizon use trading days, not calendar days: 30 calendar days is about 21 trading days. The range-based expected move is `ATR x sqrt(N_trading_days)`. Because ATR includes the intraday range it exceeds the close-to-close standard deviation, by roughly 1.25 times, so a realized-vol estimate is `(ATR / S / 1.25) x sqrt(252)`. Compare that annualized number with the option's IV: IV above the ATR-based vol says options are rich (lean to selling), IV below says they are cheap (lean to buying). The ATM straddle is the market's expected absolute move, about `0.8 x sigma x S x sqrt(T)`.

**Underlying-based stops.** Option bid-ask spreads make stop orders on the option itself dangerous. Define the invalidation on the chart (a daily close below support, a close back inside the range) and close the option when the underlying hits it. Before entering, estimate the option's price at that level: `price_now - delta x move`, adjusted for gamma and the time that will pass. That figure fixes the loss per contract and therefore the position size.

| Position | Technical stop | Action |
|---|---|---|
| Long call | Daily close below major support | Close |
| Long put | Daily close above major resistance | Close |
| Bull put spread | Close below the short put strike | Close or roll |
| Iron condor | Close beyond a short strike | Close the threatened side, reassess |

**Alignment.** Use three timeframes: weekly for trend and major levels, daily for the setup, 1-hour or 4-hour for the trigger. Require at least two to agree. A short-dated long option against the weekly trend fights both trend and decay (see [Multiple Timeframe Analysis](../06-advanced-concepts/01-multiple-timeframe-analysis.md)).

## 3. Worked Numerical / Trace Example

**Expected move from ATR.** Stock at \$170, ATR(14) = \$3.00, 30 calendar days = 21 trading days.

- Range-based move: 3.00 x sqrt(21) = \$13.75. The source used sqrt(30) = \$16.43, which treats calendar days as trading days.
- Breakevens as a zone: \$156.25 to \$183.75.
- Realized vol estimate: (3 / 170 / 1.25) x sqrt(252) = 22.4 percent (28.0 percent without the 1.25 adjustment).
- Straddle at 28 percent IV, 30 days: about \$10.88, matching 0.8 x 170 x 0.28 x sqrt(30/365) = \$10.92. IV (28 percent) above the ATR-based 22 percent means options are priced rich against recent behavior: lean toward selling premium, absent a catalyst.

**Strike placement** using M = \$13.75 as one move:

| Purpose | Distance | Strike | Approx. chance beyond (normal) |
|---|---|---|---|
| Moderate long call | 0.5 M above | 176.9 | n/a |
| Short put, moderate | 1 M below | 156.25 | 15.9 percent |
| Short put, conservative | 1.5 M below | 149.4 | 6.7 percent |
| Short put, very conservative | 2 M below | 142.5 | 2.3 percent |

The source table mixed one-day ATR (\$3) and the 30-day move (\$16.40); the strikes above use consistent units.

**Underlying stop and sizing.** Stock \$100, resistance just broken, support at \$97. Buy the 102 call, 30 DTE, for \$2.50 (implied vol 28.3 percent, delta 0.435). Planned invalidation: a daily close below \$97.

| Scenario at stop | Call value | Loss per share | Loss per contract |
|---|---|---|---|
| Stock hits 97 immediately | \$1.41 | \$1.09 | \$109 |
| Stock hits 97 after 5 days (25 DTE) | \$1.16 | \$1.34 | \$134 |
| Stock hits 97 after 20 days (10 DTE) | \$0.35 | \$2.15 | \$215 |

The delta estimate 2.50 - 3 x 0.45 = \$1.15 is right only if about 5 days have passed; gamma helps early, theta hurts late. Using the \$134 figure with a \$50,000 account risking 1 percent (\$500): 500 / 134 = 3.7, so 3 contracts at cost 3 x \$250 = \$750. Total risk at the stop \$402, 0.8 percent of the account. Four contracts would risk \$536, over the limit.

**DTE choice.** Bull-flag thesis of 3 weeks: 1.5 x 21 = 31.5 days, so a 45 DTE option leaves a buffer. If the move arrives in week 5 the 45 DTE option still has 10 days and is close to its steepest decay, so exit at the target or at 21 DTE, whichever first.

**MTFA example.** Weekly: multi-month uptrend, pullback to the rising 20-week average. Daily: bullish engulfing at the pullback with momentum turning up. Hourly: gap fill and strong bounce on above-average volume. All three agree, so buy a 45 DTE call near the money at the daily support; invalidation is a daily close below the weekly average.

## 4. Minimal Code / Config / Execution Pattern

```python
import math
import numpy as np

def true_range(high, low, close):
    high, low, close = map(np.asarray, (high, low, close))
    prev = np.concatenate(([close[0]], close[:-1]))
    return np.maximum.reduce([high - low, np.abs(high - prev), np.abs(low - prev)])

def atr(high, low, close, n=14):
    tr = true_range(high, low, close)
    return float(np.mean(tr[-n:]))

def atr_move(atr_value, trading_days):
    return atr_value * math.sqrt(trading_days)

def atr_vol(atr_value, spot, adj=1.25):
    return atr_value / spot / adj * math.sqrt(252)

def N(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))

def bs_call(S, K, T, sigma, r=0.04):
    d1 = (math.log(S / K) + (r + sigma ** 2 / 2) * T) / (sigma * math.sqrt(T))
    return S * N(d1) - K * math.exp(-r * T) * N(d1 - sigma * math.sqrt(T))

def contracts_for_risk(account, risk_pct, loss_per_contract):
    return int(account * risk_pct // loss_per_contract)

print(round(atr_move(3.0, 21), 2))               # 13.75
print(round(atr_vol(3.0, 170), 3))               # 0.224
print(round(bs_call(97, 102, 25 / 365, 0.283), 2))  # 1.16
loss = (2.50 - bs_call(97, 102, 25 / 365, 0.283)) * 100
print(contracts_for_risk(50_000, 0.01, loss))    # 3
```

To avoid lookahead when backtesting such rules, compute ATR from bars up to yesterday (`.shift(1)` in pandas) and trigger entries on the next open.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Right direction, too little time | Stock breaks out the week after expiry | DTE equal to the thesis horizon | Use 1.5x horizon; exit at 21 DTE |
| Pre-positioning | Long option bleeds for weeks | Entering before a trigger | Enter on confirmation |
| Calendar-day ATR scaling | Strikes too wide, premium sold too cheap | sqrt(30) instead of sqrt(21) | Use trading days |
| Intraday stop-out | Closed on an intraday wick, stock recovers | Reacting to noise with a wide bid-ask | Act on daily closes beyond the level |
| Expensive options on a good setup | Chart right, trade loses to IV decline | Ignored IV vs ATR-based vol | Use spreads when IV is rich; check IV rank |
| Fighting the weekly | Daily setup fails against the higher trend | Trading against the weekly trend with short DTE | Require 2 of 3 timeframes aligned |

**What breaks first in practice:** the horizon. Chart patterns give a direction and a rough target, but their timing is imprecise, and buying exactly the time you think you need is the most frequent way a correct setup loses money.

## 6. Interview Angles

### [Easy] Why does an options trader need a trigger instead of "waiting for the move"?
Every day held costs theta, and the cost accelerates as expiry approaches. Entering on a defined trigger limits the days paid for before the thesis plays out and defines the invalidation level. A stock trader loses opportunity cost by being early; an options buyer also loses premium.

**Cross-questions to expect:** How much decay does a 30-day option lose in the first week? When would you pre-position? What is a better structure if you must be early?

**Trap:** Saying that theta is linear.

### [Medium] Your chart says a breakout move should take 3 weeks. Which expiry and why?
About 45 DTE, roughly 1.5 times the horizon, because timing slips and the final 2 to 3 weeks of an option's life are where most of its premium decays. Exit at the target or at 21 DTE.

**Cross-questions to expect:** What if IV is high? Would a vertical help? What strike?

**Trap:** Buying a 30-day option for a 21-day thesis.

### [Hard] Quantitative: stock \$100, you buy the 102 call at \$2.50 (delta 0.435), invalidation at \$97, \$50,000 account, 1 percent risk. How many contracts?
Estimate the call at \$97 after about 5 days: \$1.16, so the loss is \$1.34 per share, \$134 per contract. Risk budget \$500 / 134 = 3.7, so 3 contracts (risk \$402, premium \$750). Delta alone gives \$1.15 and the same answer here, but at 10 DTE the stop would cost \$215 and the size would be 2.

**Cross-questions to expect:** What if the stop hits on day 1? What changes if IV drops 5 points? Would a call spread reduce the risk?

**Trap:** Sizing from the full premium or from a percentage stop on the option.

## 7. Takeaways & Connections

- Enter on a trigger; the time before the trigger is paid for in theta.
- Choose DTE as about 1.5 times the chart horizon, and use trading days when scaling ATR.
- ATR-based realized vol versus IV tells you whether to buy or sell premium; the ATM straddle is the market's expected absolute move.
- Define invalidation on the underlying's daily close, price the option there, and size from that loss.
- Require at least two of three timeframes to agree before directional trades.

**Connections:** [Directional Strategies](07-directional-strategies.md), [Income and Neutral Strategies](08-income-and-neutral-strategies.md), [Assignment and Expiration](11-assignment-and-expiration.md), [Options with Fundamental Analysis](13-options-with-fundamental-analysis.md), [Volatility Indicators](../05-indicators/03-volatility-indicators.md), [Support and Resistance](../02-price-action/02-support-and-resistance.md), [Multiple Timeframe Analysis](../06-advanced-concepts/01-multiple-timeframe-analysis.md), [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md), [Module README](README.md).
