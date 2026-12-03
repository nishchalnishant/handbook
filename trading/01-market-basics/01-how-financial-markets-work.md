---
module: "Trading / Market Basics"
topic: "How Financial Markets Work"
subtopic: "Price discovery, order flow imbalance, walking the book, market structures, and the four major asset-class markets"
prerequisites: ["../00-overview/01-trading-as-a-probabilistic-business.md"]
difficulty: "beginner"
tags: ["price-discovery", "order-book", "market-structure", "asset-classes", "slippage"]
status: "unread"
---

# How Financial Markets Work

```mermaid
flowchart LR
    B["Buyers"] -->|"Bids"| M["Matching engine (exchange or dealer)"]
    S["Sellers"] -->|"Asks"| M
    M --> T["Tape: price and volume"]
    T --> C["Candles and indicators"]
```

## 1. The Problem & Intuition

A newcomer looks at a chart and sees a line that moves. The natural question is why it moves, and the usual answers (news, manipulation, indicators) skip the mechanism. Price changes because orders arrive and consume the quantity that was available at the current level. If you do not understand that mechanism, three expensive mistakes follow: you treat a quoted price as if you could trade any size at it, you blame "manipulation" for ordinary liquidity effects, and you ignore the cost of crossing the market.

Financial markets exist for two jobs: **price discovery** (finding the level where buyers and sellers agree) and **transfer of risk and capital** (letting a farmer sell wheat forward, a company raise equity, a fund rebalance). The market price is not a statement of fair value. It is simply the current equilibrium between supply and demand, the last level at which an exchange of ownership took place. Prices move when that balance changes, and the balance is expressed through orders waiting in the book and orders arriving to hit them.

## 2. First-Principles Mechanics

Three properties define a market's quality. **Price discovery** is the process just described. **Liquidity** is the ability to buy or sell without moving the price much: many orders near the current price means a tight spread and a deep book (S&P 500 futures, EUR/USD), while few orders means a wide spread and a thin book (small-cap stocks, exotic currency pairs). **Transparency** is how much of trades and order books participants can see. Regulated exchanges publish trades and often depth, while over-the-counter markets disclose much less.

Price moves because of **order flow imbalance**. Resting limit orders form the book: bids (buyers) below, asks (sellers) above. An aggressive order takes the best available quantity on the opposite side. If it is larger than the quantity at the best price, it exhausts that level and continues to the next one, which is why a large market order "walks the book" and leaves the best price higher (for buys) or lower (for sells). Institutions therefore slice large orders into small pieces using algorithms such as TWAP and VWAP to limit **market impact**.

Markets are organised in several structures, which differ in who can see and match orders.

| Structure | How it works | Examples |
|---|---|---|
| Centralized exchange | All orders route to one matching engine with full trade transparency | NYSE, CME, Binance |
| ECN | Multiple participants quote and the best bid and ask across them is aggregated | FX ECNs, US equity ECNs |
| Over-the-counter | Bilateral agreements, no central matching, less transparency | OTC bonds, bank FX spot, OTC derivatives |
| Dark pool | Private venue where institutional blocks match without pre-trade display | Bank-operated equity block venues |

The four asset-class markets differ in hours, leverage and drivers, so choosing one is part of strategy design.

| Market | Examples | Hours | Leverage | Key drivers | Practical notes |
|---|---|---|---|---|---|
| Equity | Stocks, ETFs | Exchange hours | Varies (margin) | Earnings, macro, sector rotation | Gaps at open; thin pre/post-market; trend and mean reversion both work depending on timeframe |
| Forex | EUR/USD, GBP/JPY | 24/5 | High (for example 50:1) | Central banks, rates, geopolitics | Most volatile at London/New York overlap; thin on weekends and holidays |
| Crypto | BTC, ETH | 24/7 | Very high | Sentiment, regulation, flows | Large wicks, thin books on some venues; 24/7 access feeds FOMO and revenge trading |
| Commodities | Gold, oil, corn | Session plus electronic | Moderate to high | Supply and demand, USD, real rates | Front-month futures are liquid; contango and backwardation affect roll cost |

Different asset classes are not independent. A risk-off episode can hit stocks and crypto together, so holding "different" markets does not guarantee diversification.

Two further market facts matter for execution. The **bid-ask spread** is the minimum cost of a round trip: roughly one or two cents in liquid stocks, and up to 1 to 5% of price in illiquid ones. A **gap** forms when the open differs from the previous close (equities) or the price jumps discontinuously (crypto, futures), typically because of overnight news, earnings, weekend events or a large order into a thin pre-market. Gaps often "fill" later, but not always and not on schedule.

## 3. Worked Numerical / Trace Example

The book holds these resting orders.

| Bid side | Ask side |
|---|---|
| 100 @ 50.00 | 200 @ 50.01 |
| 300 @ 49.99 | 150 @ 50.02 |
| 500 @ 49.98 | 400 @ 50.03 |

The best bid is 50.00 and the best ask is 50.01, so the quoted spread is 0.01. A market buy for 350 shares arrives.

1. It fills 200 shares at 50.01, exhausting that level: cost $200\times50.01=\$10{,}002$.
2. It fills the remaining 150 shares at 50.02, exhausting that level: cost $150\times50.02=\$7{,}503$.
3. Total cost is \$17,505, so the average price is $17{,}505/350=50.0143$. Versus the best ask of 50.01 the slippage is $150\times0.01=\$1.50$ in total, about 0.43 cent per share.
4. The new best ask is 50.03, so the quote moved up 2 cents from 50.01, and the last trade printed at 50.02.

A 350-share order is trivial in dollars here, but scaled to a thin stock where each level holds 200 shares and a gap of several cents separates levels, the same walk would cost several times the quoted spread. That is why order size must be judged against displayed depth, and why a backtest that assumes fills at the last price overstates results.

## 4. Minimal Code / Config / Execution Pattern

```python
def walk_book(asks, qty):
    """asks: list of (price, size) sorted ascending. Returns (avg_price, filled, new_best)."""
    remaining, cost = qty, 0.0
    book = [list(level) for level in asks]
    for level in book:
        take = min(remaining, level[1])
        cost += take * level[0]
        level[1] -= take
        remaining -= take
        if remaining == 0:
            break
    filled = qty - remaining
    new_best = next((p for p, s in book if s > 0), None)
    return (cost / filled if filled else None), filled, new_best

asks = [(50.01, 200), (50.02, 150), (50.03, 400)]
avg, filled, best = walk_book(asks, 350)
print(round(avg, 4), filled, best)   # 50.0143 350 50.03
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Assuming fills at the last price | Live results worse than backtest | Ignoring spread and book depth | Model spread and slippage; check displayed depth |
| Chasing a gap with market orders | Entry near the extreme of the move | Gap-up market buy gives poor risk/reward | Use limits at a pullback level (prior high, VWAP) and skip if not reached |
| Blaming manipulation | Stop-outs treated as targeted | Stops cluster at obvious levels and liquidity sweeps hit them | Place stops by invalidation, not at obvious round levels alone |
| Oversizing in thin markets | Order moves price against itself | Size large relative to book depth | Size to liquidity; slice orders; use limits |
| Treating assets as uncorrelated | Simultaneous losses across stocks and crypto | Common risk-off factor | Count correlated positions as one risk |
| Ignoring venue structure | Surprise fills or no fills | OTC or dark venues behave differently from the lit book | Know the venue and its transparency |

**What breaks first in practice:** execution assumptions. Fills in thin books, gaps over news and wide spreads at the open consume edge before any indicator can fail, so a strategy's realistic costs should be estimated before its signals are optimised.

## 6. Interview Angles

### [Easy] What does it mean that price is "discovered" rather than set?

No one sets price. Resting orders sit in a book, and the price is the level where an aggressive order meets a resting one. If more aggressive buyers than sellers arrive, the available asks are consumed and the next level becomes the price. It reflects current supply and demand, not an assessment of intrinsic value.

**Cross-questions to expect:** How does the last traded price differ from mid-price? Who sets prices in a dealer market? What is the difference between price and value?

**Trap:** Equating the market price with fair value, which confuses price discovery with valuation.

### [Medium] You buy 350 shares with a market order and the fill is above the quote. Explain and prevent it.

The order exceeded the quantity at the best ask, so it walked the book and filled across several levels. In the example book, 200 filled at 50.01 and 150 at 50.02, an average of 50.0143. To prevent it, use a limit order at a price I accept, reduce size, or slice the order over time (TWAP or VWAP) so it does not clear several levels at once.

**Cross-questions to expect:** When is a market order still correct? How do you estimate impact in advance? What if the book thins just before news?

**Trap:** Blaming the broker or manipulation instead of recognising that the order size exceeded the displayed liquidity.

### [Hard] A mid-cap stock gaps up 4% on earnings. Design the entry and quantify the order choice.

I would not chase the open. Gap-open prints come from thin pre-market flow, so a market buy near the extreme gives an entry that is far from structure and a wide stop distance. I would wait for structure (first pullback, or a hold above VWAP) and use a limit near support. Sizing from the stop: with \$50,000 and 1% risk (\$500), entry 100 and stop 96 gives 125 shares. A market buy at an opening spike of 103 with the same logical stop at 96 risks \$7 per share, so \$500 buys only 71 shares, or the same 125 shares risks \$875 instead of \$500. If price never returns to my limit, the trade is skipped, which is acceptable.

**Cross-questions to expect:** What if the gap fills immediately? How would you treat a gap with volume confirmation? How does option implied volatility change after earnings?

**Trap:** Anchoring on the trade's upside and forgetting that the entry price directly determines the distance to a valid stop, which drives size and expectancy.

## 7. Takeaways & Connections

- Price is the product of orders meeting resting liquidity; it is an equilibrium, not a verdict on value.
- Large market orders walk the book, so size must be judged against depth.
- Spread and slippage are real costs and belong in every backtest.
- Market structure (exchange, ECN, OTC, dark pool) controls transparency and fill quality.
- Equities, FX, crypto and commodities differ in hours, leverage and drivers, and are correlated in stress.

**Connections:** [Exchanges and Sessions](02-exchanges-and-sessions.md), [Market Participants](03-market-participants.md), [Order Types](04-order-types.md), [Bid, Ask, Spread and Liquidity](05-bid-ask-spread-and-liquidity.md), [Market Microstructure](06-market-microstructure.md), [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md).
