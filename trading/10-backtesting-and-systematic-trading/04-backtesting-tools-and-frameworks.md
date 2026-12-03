---
module: "Trading / Backtesting and Systematic Trading"
topic: "Backtesting Tools and Frameworks"
subtopic: "Vectorized versus event-driven engines, backtrader, vectorbt, zipline, custom loops, Pine Script and TradingView"
prerequisites: ["03-walk-forward-and-forward-testing.md"]
difficulty: "intermediate"
tags: ["python", "backtrader", "vectorbt", "zipline", "pine-script", "tradingview", "event-driven", "vectorized"]
status: "unread"
---

# Backtesting Tools and Frameworks

```mermaid
flowchart TD
    A["Trading idea"] --> B{"Need no-code speed?"}
    B -->|"Yes"| C["TradingView and Pine Script"]
    B -->|"No"| D{"Path-dependent logic or live reuse?"}
    D -->|"No: signal grid, many symbols"| E["Vectorized: pandas or vectorbt"]
    D -->|"Yes: orders, stops, partial fills"| F["Event-driven: backtrader or custom"]
    C --> G["Replicate in Python with proper data"]
    E --> H["Validate with event-driven fills"]
    F --> I["Paper then live with same logic"]
```

## 1. The Problem & Intuition

The idea is clear and the rules are written. Now you need an engine to turn history into a trade list, and the engine you choose decides which mistakes are easy to make. A spreadsheet or a charting platform makes quick tests effortless but hides how fills are computed. A hand-written Python loop exposes everything but costs a day per idea. A framework gives structure, indicators and analyzers but adds a learning curve and assumptions you must audit.

The core tradeoff is speed versus realism. Parameter scans over thousands of combinations and hundreds of symbols need to run in seconds, which pushes you toward array math. Strategies with stops, trailing exits, partial fills, margin and multi-leg orders have path-dependent state (what is my position now, is my stop still working, did my order fill), which pushes you toward a bar-by-bar or tick-by-tick event loop. Mature practice uses both: vectorized screening to discard bad ideas fast, event-driven replay to validate the survivors under realistic execution, ideally with the same code that later runs live.

## 2. First-Principles Mechanics

**Vectorized engines.** Treat price as arrays. Compute indicators and a position series with whole-column operations, shift the position one bar, multiply by returns, subtract costs proportional to position changes. No Python-level loop over bars, so speed is excellent and parameter grids are cheap. The limits: logic that depends on prior trades (for example "stop at 2 ATR from my actual fill price, trail it") is awkward, intrabar ordering of stop versus target cannot be expressed, and it is easy to leak lookahead by forgetting `.shift(1)`.

**Event-driven engines.** A loop pulls the next bar or tick from a data feed and emits events: market data, signal, order, fill. A strategy object reacts to market events, a broker simulator matches orders against the bar with a fill model, and a portfolio object updates cash, positions and equity. Since this is the same architecture as live trading (data handler, strategy, execution, portfolio), a strategy written this way can often be pointed at a broker adapter unchanged, which reduces the backtest-to-live discrepancy. The cost is speed and verbosity.

**Fill models.** Whatever the engine, define fills: market order at the next open plus slippage, limit orders filled only if price trades through the limit, stops filled at stop or worse on a gap. Optimistic fills are the main way frameworks flatter results.

| Tool | Style | Strengths | Weaknesses |
|---|---|---|---|
| Custom pandas/numpy | Either | Full control, no black box | You own every bug |
| backtrader | Event-driven | Flexible; indicators, multiple feeds, analyzers, live brokers | Slower; steeper learning curve; lightly maintained |
| vectorbt | Vectorized | Very fast; many symbols and parameter scans; portfolio analytics | Less intuitive for complex stateful logic |
| zipline | Event-driven | Pipeline API; institutional style (Quantopian legacy) | Less maintained; heavy data bundle setup |
| TradingView strategy tester | Bar-by-bar, Pine Script | No setup; visual; built-in data | Optimistic fills, limited history, closed environment |

**TradingView and Pine Script.** A Pine strategy declares entries and exits (`strategy.entry`, `strategy.exit`) and the Strategy Tester reports net profit, win rate, max drawdown and trade count. Defaults flatter you: orders typically fill at the next bar open or at bar prices, commission and slippage are zero unless set in the strategy properties, and some symbols have limited history. Be careful of `calc_on_every_tick` and repainting indicators that peek at the unconfirmed current bar. It is excellent for screening and learning; use it as a sanity check rather than evidence.

**Recommended stack.** Python 3.9+, pandas for OHLCV, numpy for math, optional matplotlib or plotly for equity curves, a data source with adjustments (see [Market Data and Broker APIs](05-market-data-and-broker-apis.md)). For live trading add a broker client, a scheduler or WebSocket feed, logging and error handling (see [Quant Trading and Automation](06-quant-trading-and-automation.md)). Start with a custom loop to understand fills and P&L, then adopt backtrader for structure or vectorbt for speed.

## 3. Worked Numerical / Trace Example

**Cost of a wrong engine choice.** Scanning a dual-SMA grid of 20 fast values by 30 slow values is 600 combinations over 2,500 daily bars. An event-driven loop touching each bar at an optimistic 20 microseconds per combination-bar of pure Python overhead is $600\times2500\times20\ \mu s=30$ s in the best case; real frameworks with order objects are 10 to 100x slower, so 5 to 50 minutes. A vectorized version computing rolling means once per length (50 rolling computations) and combining arrays runs in a second or two. Thus screening 600 variants vectorized and replaying the top 5 event-driven is the efficient split.

**Where vectorized lies.** Long at 100.00, stop at 98.00, target 103.00, next bar open 100.20, high 103.40, low 97.60. Vectorized close-to-close math sees only the close. The bar touched both stop and target, and whether the stop or target hit first is unknowable from OHLC. Conservative convention: assume the stop hit first (result -2.00 rather than +3.00). A 5R result changes sign on this single bar, and a strategy with many such bars changes its expectancy.

**Trace of an event loop for one bar.** Bar $t$ closes: data event delivered; strategy computes signal (close 101.5 above SMA 100.8) and emits a buy order; the broker simulator holds it until bar $t+1$; bar $t+1$ opens at 101.9: fill at 101.9 plus 1 tick slippage 0.01 equals 101.91, commission \$1; portfolio updates cash by $-(101.91\times100+1)=-\$10{,}192$ for 100 shares.

## 4. Minimal Code / Config / Execution Pattern

```python
from dataclasses import dataclass
import pandas as pd

@dataclass
class Fill:
    ts: object
    side: str
    price: float
    qty: int

def event_driven_backtest(df: pd.DataFrame, fast=20, slow=50,
                          qty=100, slip=0.01, fee=1.0):
    """Bar loop: signal on close of bar t, fill at open of bar t+1."""
    sma_f = df["close"].rolling(fast).mean()
    sma_s = df["close"].rolling(slow).mean()
    cash, pos, pending, fills = 100_000.0, 0, None, []
    for i in range(1, len(df)):
        row = df.iloc[i]
        if pending is not None:                       # execute order from prior bar
            side = pending
            px = row["open"] + (slip if side == "BUY" else -slip)
            cash += (-1 if side == "BUY" else 1) * px * qty - fee
            pos += qty if side == "BUY" else -qty
            fills.append(Fill(df.index[i], side, px, qty))
            pending = None
        prev_f, prev_s = sma_f.iloc[i - 1], sma_s.iloc[i - 1]   # known at close of i-1
        if pd.isna(prev_s):
            continue
        if prev_f > prev_s and pos == 0:
            pending = "BUY"
        elif prev_f <= prev_s and pos > 0:
            pending = "SELL"
    equity = cash + pos * df["close"].iloc[-1]
    return equity, fills
```

```text
//@version=5
strategy("SMA cross", overlay=true, commission_type=strategy.commission.percent,
         commission_value=0.02, slippage=2, process_orders_on_close=false)
fast = ta.sma(close, 20)
slow = ta.sma(close, 50)
if ta.crossover(fast, slow)
    strategy.entry("L", strategy.long)
if ta.crossunder(fast, slow)
    strategy.close("L")
```

The Pine version sets costs explicitly and fills on the next bar, matching the Python loop. Replicate the TradingView result in Python and reconcile trade-by-trade; unexplained differences reveal fill or data assumptions.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Missing `.shift` in vectorized code | Unrealistically high Sharpe | Position uses same-bar signal | Always lag position; unit-test with future shuffle |
| Optimistic fills | Stops always fill at stop price | Engine ignores gaps | Fill at open on gaps; assume stop first on ambiguous bars |
| Zero costs in TradingView | Great tester stats, poor live | Commission and slippage defaults to 0 | Set properties explicitly; stress at 2x |
| Repainting indicator | Signals shift after the fact | Pine indicator uses unconfirmed bar or future pivots | Use `barstate.isconfirmed`; avoid lookahead options |
| Framework black box | Cannot explain a trade | Unaudited default fill and sizing rules | Reconcile a sample of trades manually |
| Backtest-to-live divergence | Live P&L differs | Separate code paths for research and execution | Shared event-driven strategy class |

**What breaks first in practice:** reconciliation. A framework hands you a Sharpe number and no one verifies five trades by hand against raw data. The cheapest high-value habit is to export the trade list and check entries, exits and costs against a chart.

## 6. Interview Angles

### [Easy] When would you choose vectorized over event-driven backtesting?

Vectorized for fast screening, large parameter grids and many symbols where logic is a function of price arrays. Event-driven when logic depends on order state, stops, partial fills, margin or when the same code must run live.

**Cross-questions to expect:** What do you lose in vectorized? How do you handle trailing stops?

**Trap:** Saying event-driven is always more accurate. It is only as accurate as its fill model.

### [Medium] A TradingView strategy shows 62% win rate and +40% a year. Python replication shows +12%. List causes.

Likely causes: zero commission and slippage in Pine, fills at bar prices rather than next open, different data adjustment and history, repainting or lookahead in a security call, and different stop-versus-target ordering on ambiguous bars. Reconcile trade lists by timestamp, apply identical costs, and see which trades diverge.

**Cross-questions to expect:** How would you check for repainting? What costs would you set for a liquid futures contract?

**Trap:** Trusting the platform with more history as the source of truth.

### [Hard] Design a research workflow that scans 5,000 parameter combinations but gives realistic final numbers.

Stage 1: vectorized scan with lagged signals and a conservative cost, ranking by robust criteria (plateau, trade count above 200, Sharpe) rather than the top value. Stage 2: select a handful of plateau regions, not points. Stage 3: replay in an event-driven engine with explicit fill model, gaps, stop ordering and partial fills. Stage 4: walk-forward across windows and log all 5,000 trials for multiple-testing deflation (see [Overfitting and Robustness](02-overfitting-and-robustness.md)). Stage 5: same strategy class to paper trading.

**Cross-questions to expect:** How do you pick among plateaus? How do you keep Stage 1 and 3 consistent?

**Trap:** Promoting the single top Sharpe from Stage 1 as the final answer.

## 7. Takeaways & Connections

- Vectorized for breadth, event-driven for realism; use both in sequence.
- The fill model matters more than the framework brand.
- TradingView is a screener and learning tool; its defaults are optimistic until costs are set.
- Write your first engine by hand so you understand fills and P&L; adopt a framework afterward.
- Reconcile a sample of trades manually against raw data every time.
- Share strategy code between backtest and live where possible.

**Connections:** [Backtesting Basics](01-backtesting-basics.md), [Walk-Forward and Forward Testing](03-walk-forward-and-forward-testing.md), [Market Data and Broker APIs](05-market-data-and-broker-apis.md), [Quant Trading and Automation](06-quant-trading-and-automation.md), [Order Types](../01-market-basics/04-order-types.md).
