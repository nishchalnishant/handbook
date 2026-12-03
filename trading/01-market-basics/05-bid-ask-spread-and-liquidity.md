---
module: "Trading / Market Basics"
topic: "Bid, Ask, Spread and Liquidity"
subtopic: "Quote mechanics, spread cost, slippage, depth, aggressive vs passive flow, absorption and volume delta"
prerequisites: ["04-order-types.md"]
difficulty: "beginner"
tags: ["bid-ask", "spread", "slippage", "liquidity", "order-flow", "absorption"]
status: "unread"
---

# Bid, Ask, Spread and Liquidity

```mermaid
flowchart LR
    A["Aggressive buy lifts ask"] --> D["Positive delta"]
    B["Aggressive sell hits bid"] --> E["Negative delta"]
    P["Passive limit orders absorb"] --> H["Price holds"]
    D --> X["Price moves if imbalance persists"]
    E --> X
```

## 1. The Problem & Intuition

A strategy that scalps ten cents per share looks profitable on a chart where each trade is drawn at one price. In reality every round trip crosses the market: you buy at the ask and sell at the bid. If the spread is five cents, half the target is gone before the trade has a chance to work. Likewise a position that is easy to enter can be hard to exit when the book thins. Spread and liquidity are the price of immediacy, and they have to be paid out of the edge.

## 2. First-Principles Mechanics

The **bid** is the highest price buyers will pay, the **ask** (offer) is the lowest price sellers will accept, and the **spread** is ask minus bid. A quote of 100.00 bid and 100.05 ask has a spread of \$0.05 and a mid-price of 100.025. Spread exists because market makers need compensation to quote both sides, to carry inventory risk, and to defend against better-informed traders. It widens when information is uncertain (before news) and when volatility rises.

| Factor | Effect on spread |
|---|---|
| High volume and liquidity | Tighter |
| Low volume and liquidity | Wider |
| News and volatility | Wider |
| Large caps, major FX | Tighter |
| Small caps, exotic FX, crypto | Wider |

A spread of \$0.05 on a \$100 stock is about 5 basis points; on a \$5 stock it is 100 basis points. Spread is therefore best read relative to price and relative to your expected move.

**Liquidity** is the ability to trade without moving price much. High liquidity means many orders at and near the touch (tight spread, small slippage, easy entry and exit). Low liquidity means gaps between price levels, so even modest size moves the market. **Slippage** is the difference between expected and actual fill, caused by too little size at the quote, fast movement, or an order large relative to available liquidity.

**Order flow** is the stream of orders that executes. An **aggressive buy** (market buy or a limit buy that lifts the ask) shows bullish pressure; an **aggressive sell** hits the bid. **Absorption** occurs when large passive limit orders soak up aggressive flow, so price holds until the resting order is filled or pulled. Volume delta, meaning buy volume minus sell volume, summarises the imbalance. In futures and options markets it is available directly; elsewhere, high volume on up candles and low on down candles is a coarser proxy. Large single prints or clusters of market orders in one direction on the tape suggest institutional or informed flow.

Spread does not appear on standard price charts; look at the order book or Level II. A widening spread before news or into the close often signals uncertainty and thin liquidity.

## 3. Worked Numerical / Trace Example

Part A, spread cost. Quote 100.00 / 100.05. You buy 1,000 shares at the ask (100.05) and later sell at the bid (100.00) with no price movement.

1. Round-trip cost per share = 0.05, so 1,000 shares cost \$50.
2. Half-spread on entry and half on exit means you "pay" 0.025 each time against mid-price.
3. If your target is 0.10 per share (\$100), the spread consumes 50% of the gross profit, so you need a win rate and payoff well above break-even once commissions are added.

Part B, order flow. In one minute the tape prints 12,000 shares at the ask and 8,000 at the bid.

1. Delta = 12,000 - 8,000 = +4,000, an imbalance of 4,000/20,000 = 20% of volume toward buyers.
2. If price stays flat despite positive delta, resting sell orders are absorbing the buying, so a reversal or stall is likelier than continuation.

Part C, absorption trade. A stock holds above VWAP across repeated tests, each failing to break lower. Sellers cannot push through, so buy-side flow dominates. A long on a pullback to VWAP with a stop below the test lows has a defined risk, and the absorption evidence supports the setup.

## 4. Minimal Code / Config / Execution Pattern

```python
def round_trip_cost(bid, ask, shares):
    spread = ask - bid
    return spread, spread * shares, spread / ((ask + bid) / 2) * 10_000  # bps

def volume_delta(trades):
    """trades: list of (size, side) where side is 'buy' (at ask) or 'sell' (at bid)."""
    buy = sum(s for s, side in trades if side == "buy")
    sell = sum(s for s, side in trades if side == "sell")
    return buy - sell, (buy - sell) / (buy + sell)

spread, cost, bps = round_trip_cost(100.00, 100.05, 1000)
print(round(spread, 2), round(cost, 2), round(bps, 2))            # 0.05 50.0 5.0
print(volume_delta([(12_000, "buy"), (8_000, "sell")]))           # (4000, 0.2)
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Spread ignored | Scalping edge vanishes | Paying spread on many round trips | Net expected profit of costs; target many times the spread |
| Stops inside spread noise | Stopped out on normal quote wobble | Wide-spread instruments | Set stops with spread in mind |
| Chasing after a big move | Buying from smarter money | Entering late into imbalance | Wait for pullback to liquidity or confirmation |
| Treating thin-market spike as trend | Reversal after a one-print jump | One large order in low liquidity | Require confirmation across volume or time |
| Oversized in thin names | Cannot exit without moving price | Size exceeds book depth | Size to liquidity; exit in chunks or with limits |
| Wide-spread entries with market orders | Immediate loss at entry | Crossing a large spread | Rest limits at bid or ask when possible |

**What breaks first in practice:** execution cost on high-frequency or small-target systems. Assume you pay at least half the spread on entry and half on exit, and require expected profit well above that, since real slippage in fast markets is larger than the quoted spread.

## 6. Interview Angles

### [Easy] Why does the bid-ask spread exist?

Market makers buy at the bid and sell at the ask, and the spread pays them for inventory risk and adverse selection. It narrows with competition and liquidity and widens with volatility and uncertainty.

**Cross-questions to expect:** How does tick size affect spread? What happens before earnings? Who benefits from a wide spread?

**Trap:** Treating the spread as a fee charged by the broker.

### [Medium] A scalper targets 0.10 per share on a stock quoted 100.00/100.05. Evaluate.

A round trip crossing both sides costs 0.05, half the gross target, before commission. To keep a positive expectancy the strategy needs a high win rate or must rest passive limits to capture rather than pay spread, and I would test whether fills at the bid and ask are realistic in the queue.

**Cross-questions to expect:** How does queue position change it? Would you trade a tighter-spread name? How does commission per share enter?

**Trap:** Backtesting at mid-price.

### [Hard] Tape shows 12,000 buys at the ask and 8,000 sells at the bid in a minute, but price is flat at resistance. Interpret and trade it.

Delta is +4,000 (20% of volume) yet price does not advance, so passive sellers are absorbing aggressive buying. That is bearish for continuation: either the sellers exhaust and price breaks, or buyers tire and it rejects. I would not chase; I would wait for resolution, fading a failed break with a stop above the absorption level or buying only after a clean breakout and hold above resistance.

**Cross-questions to expect:** How do you distinguish absorption from a stalled trend? How would you size? What if delta turns negative?

**Trap:** Reading positive delta as automatic bullish confirmation.

## 7. Takeaways & Connections

- Spread is the cost of immediacy; budget at least half on entry and half on exit.
- Spread must be judged in basis points relative to price and to expected move.
- Liquidity determines slippage, so size to the book, not the account.
- Order flow imbalance moves price; absorption stops it.
- Place stops and targets with spread and noise in mind.

**Connections:** [Order Types](04-order-types.md), [Market Participants](03-market-participants.md), [Market Microstructure](06-market-microstructure.md), [Volume Indicators](../05-indicators/04-volume-indicators.md), [Scalping Strategies](../07-trading-strategies/06-scalping-strategies.md).
