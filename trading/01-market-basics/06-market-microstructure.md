---
module: "Trading / Market Basics"
topic: "Market Microstructure"
subtopic: "Matching engines, price-time priority, queue position, fees and rebates, latency, order-type flags and fast-market behaviour"
prerequisites: ["05-bid-ask-spread-and-liquidity.md"]
difficulty: "intermediate"
tags: ["microstructure", "matching-engine", "price-time-priority", "maker-taker", "latency"]
status: "unread"
---

# Market Microstructure

```mermaid
flowchart LR
    O["Incoming order"] --> M["Matching engine"]
    M -->|"Marketable"| F["Trade against resting queue"]
    M -->|"Not marketable"| Q["Join queue at price level"]
    F --> T["Tape and fees"]
```

## 1. The Problem & Intuition

Charts show candles, but candles are the aftermath of thousands of tiny decisions about who gets filled first. A retail trader places a limit buy at the bid and sees the price tick down through it without a fill, while a trader who entered a second earlier is filled. A breakout fails with a spike and instant reversal. Without a model of how orders become trades, these events look like conspiracy. With one, they are the normal result of queue priority, fees, latency and thin books.

## 2. First-Principles Mechanics

**Market microstructure** studies how orders become trades: matching rules, latency, fees and how they affect price formation and liquidity. Four elements matter most.

1. **Matching engine.** It matches buys and sells, usually by price-time priority (some venues use pro-rata allocation).
2. **Latency.** Time from submission to execution. It matters decisively for HFT and scalping and little for swing trading.
3. **Fees and rebates.** Many venues use a maker-taker model: taking liquidity costs a fee and providing it earns a rebate. That changes the optimal order type, since a limit order can earn the rebate while a market order pays the fee.
4. **Order flags.** Market, limit and stop orders, plus time-in-force instructions such as IOC (immediate-or-cancel, fill what you can now and cancel the rest) and FOK (fill-or-kill, fill entirely or cancel entirely), change impact and queue behaviour.

**Price-time priority:** orders at the best price execute first; at the same price, earlier orders execute first. A limit order at the best bid joins the back of the queue. A marketable order takes from the opposite side and fills immediately, at that price or worse, and a large one walks the book.

| Aspect | Passive (limit) | Aggressive (market) |
|---|---|---|
| Price | Your price or better | Best available, possibly worse |
| Fill | Uncertain, depends on queue | Immediate |
| Fee | Often earns rebate | Often pays fee |
| Spread | Can save it | Pays it |

Implications for traders follow. A retail trader is slower than co-located firms and rarely wins queue position, so the edge lies in strategy and risk, not speed; limits avoid paying the spread when speed does not matter. In stress, market makers pull quotes or widen spreads, so execution is worse and gaps are possible. Short-term noise (wicks, rapid reversals, failed breakouts) is partly microstructure: stops being run and liquidity being tested. Volume profile and the tape record the outcome of matching, showing who traded, at what price and how much. Outside regular hours or across sessions, matching is thin, so avoid oversized exposure into known risk events.

## 3. Worked Numerical / Trace Example

The bid at 50.00 has this queue, in arrival order: A 300 shares, B 200 shares, C 500 shares (1,000 total). You arrive afterward with a buy limit of 200 at 50.00, so you are D at position four.

1. A market sell of 400 arrives. It matches A first: 300 shares to A. Then B: 100 of B's 200 shares. B has 100 left; C and you are untouched.
2. Another market sell of 700 arrives. B takes 100, then C 500, then you take 100 of your 200. Total consumed 700.
3. You are filled for 100, not 200, and only after the 1,000 shares ahead of you had traded. Had price ticked to 49.99 earlier without that volume trading at 50.00, you would have received nothing despite the apparent touch.
4. Fee example (illustrative, not a quote): suppose taking costs \$0.0030/share and making earns \$0.0020/share. On 10,000 shares the taker pays \$30, the maker earns \$20, a difference of \$50, which equals 0.5 cent per share on top of any spread difference.

Queue position determines fill probability, which is why a limit "at the bid" is not a guaranteed fill.

## 4. Minimal Code / Config / Execution Pattern

```python
from collections import deque

class Level:
    def __init__(self):
        self.queue = deque()           # (order_id, qty) in arrival order

    def add(self, oid, qty):
        self.queue.append([oid, qty])

    def take(self, qty):
        fills = []
        while qty > 0 and self.queue:
            oid, avail = self.queue[0]
            n = min(qty, avail)
            fills.append((oid, n))
            qty -= n
            if n == avail:
                self.queue.popleft()
            else:
                self.queue[0][1] -= n
        return fills

bid = Level()
for oid, q in [("A", 300), ("B", 200), ("C", 500), ("D", 200)]:
    bid.add(oid, q)
print(bid.take(400))   # [('A', 300), ('B', 100)]
print(bid.take(700))   # [('B', 100), ('C', 500), ('D', 100)]
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Assuming a limit at the touch fills | Price trades at your level but you are unfilled | Queue priority behind earlier orders | Model queue position; use marketable limits when fill matters |
| Racing HFT at scalping | Constant adverse fills | Latency and queue disadvantage | Trade slower horizons where edge is strategy and risk |
| Ignoring fees | Net negative despite positive gross | Taker fees on many trades | Prefer passive entries where viable; include fees in testing |
| Blaming algos for each tick | Overtrading and distrust | Normal flow and liquidity treated as manipulation | Focus on setup, size and risk |
| Market orders in thin stress | Large gaps and slippage | Market makers withdrew quotes | Reduce size, use limits, avoid known event windows |
| Using IOC/FOK incorrectly | Partial or missing fills | Misreading flag semantics | Know the flag; handle partials in code |

**What breaks first in practice:** fill assumptions in backtests. Treating a touch of your limit price as a fill overstates passive strategies, while treating market orders as costless at the last price understates aggressive ones.

## 6. Interview Angles

### [Easy] What is price-time priority?

Orders at the best price are matched first, and among orders at one price the earliest arrival is matched first. This makes the order queue at each price level first-in, first-out.

**Cross-questions to expect:** How does pro-rata differ? What are the incentives to improve price by one tick?

**Trap:** Believing a larger order has priority.

### [Medium] Why might a limit buy at the bid not fill even though the price traded at that level?

Earlier orders at the same price are ahead in the queue, and the volume that traded may have been consumed before reaching you. Only after prior shares execute does your order fill. Price trading at a level is necessary but not sufficient.

**Cross-questions to expect:** How would you improve fill probability? What is the cost of joining one tick higher? Does iceberg size change queue position?

**Trap:** Counting any touch as a fill in a backtest.

### [Hard] Taker fee 0.30 cents and maker rebate 0.20 cents per share. A strategy trades 10,000 shares per day at a gross edge of 0.4 cents per share. Compare all-aggressive and all-passive fills.

All-aggressive: edge 0.4 minus fee 0.3 equals 0.1 cent per share, or \$10 a day on 10,000 shares (before spread, which is also paid). All-passive: edge 0.4 plus rebate 0.2 equals 0.6 cent, or \$60, and the spread is not paid, but fill rate falls and adverse selection rises, since passive orders fill most when price moves against you. A realistic mix is needed, and the comparison should be made on filled-trade P&L, not signal count.

**Cross-questions to expect:** How do you estimate adverse selection? What fill rate makes passive worse? How does tick size change this?

**Trap:** Assuming rebates are free money regardless of fill quality.

## 7. Takeaways & Connections

- Microstructure explains how orders become trades through matching rules, queues, latency and fees.
- Price-time priority makes queue position a hidden determinant of passive fills.
- Passive orders save spread and can earn rebates but risk non-fill and adverse selection.
- Retail edge is strategy and risk, not speed.
- Thin and stressed markets withdraw liquidity, so cut size or use limits.

**Connections:** [Exchanges and Sessions](02-exchanges-and-sessions.md), [Order Types](04-order-types.md), [Bid, Ask, Spread and Liquidity](05-bid-ask-spread-and-liquidity.md), [Backtesting Basics](../10-backtesting-and-systematic-trading/01-backtesting-basics.md), [Scalping Strategies](../07-trading-strategies/06-scalping-strategies.md).
