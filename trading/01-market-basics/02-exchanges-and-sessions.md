---
module: "Trading / Market Basics"
topic: "Exchanges and Sessions"
subtopic: "Central limit order books, dealer markets, 24-hour session cycle, open/close volatility patterns, gap and thin-hour risk"
prerequisites: ["01-how-financial-markets-work.md"]
difficulty: "beginner"
tags: ["exchanges", "clob", "sessions", "gaps", "liquidity"]
status: "unread"
---

# Exchanges and Sessions

```mermaid
flowchart LR
    A["Asian (00:00-09:00 UTC)"] --> B["London (08:00-16:00 UTC)"]
    B --> C["Overlap (13:00-16:00 UTC)"]
    C --> D["New York (13:00-21:00 UTC)"]
    D --> A
```

## 1. The Problem & Intuition

The same instrument behaves differently at 03:00 and at 14:30 UTC. A currency pair that ranged quietly through the Asian morning can move 60 pips in the first minutes of London, and a stock that closed at 100 can open at 94 after earnings. Traders who apply one strategy and one risk setting around the clock are effectively assuming that liquidity and volatility are constant, which they are not. Two ideas fix this: knowing how the venue matches orders, and knowing when the participants who supply liquidity are present.

## 2. First-Principles Mechanics

An **exchange** provides three services. The **central limit order book (CLOB)** stores all limit orders and matches them by price-time priority. **Trade reporting** publishes each execution (price, size, time) so everyone sees one tape. **Listing and rules** decide which instruments trade, trading hours, circuit breakers and margin requirements. The alternative is a **dealer market** (some FX and bond trading), where you trade against a dealer who quotes a bid and ask and there is no single public book.

Global markets trade in overlapping sessions, and liquidity and volatility follow them. Exact clock times vary with daylight-saving changes and by source, so treat the boundaries as approximate.

| Session | Approx. UTC | Traits |
|---|---|---|
| Asian (Sydney, Tokyo) | 00:00-09:00 | Often range-bound; JPY and AUD pairs, Nikkei, ASX most active |
| London | 08:00-16:00 | High FX volume; EUR and GBP pairs, FTSE, European equities |
| New York | 13:00-21:00 | US equities and futures, USD pairs; overlap with London gives peak FX volatility |
| London/New York overlap | 13:00-16:00 | Highest FX liquidity and the best execution conditions |

Within any session the intraday rhythm repeats. The **open** often spikes because orders pile up overnight and equities gap. **Mid-session** can trend or range depending on news and flow. The **close** often carries heavy volume from rebalancing and end-of-day positioning, and can reverse or extend the day's move. **Off-hours** have lower liquidity, so spreads widen and a single large order can move price. Crypto trades 24/7 but its liquidity still clusters around the traditional-market windows, so its "session" is better read as risk-on or risk-off tone than as a fixed open and close.

How you mark charts depends on the market: in equities, mark the primary exchange open and close, VWAP and session high and low; in forex, mark the Asian high and low, then the London and New York opens, and trade breakouts or mean reversion off them.

## 3. Worked Numerical / Trace Example

A stock closes at 100. You hold 250 shares with a sell stop at 98, sized so that the planned loss is $(100-98)\times250=\$500$ (1% of a \$50,000 account). After the close, earnings disappoint and the next open is 94.

1. At 94 the stop price of 98 has been "traded through", so the stop triggers and becomes a market sell.
2. The market sell fills near the opening price, say 94.
3. Realised loss: $(100-94)\times250=\$1{,}500$, which is 3R rather than the planned 1R, or 3% of the account.
4. A tighter stop would not have helped, because the price never traded between 100 and 94. The only protections were smaller size into the event, an option hedge, or not holding through the announcement.

Sizing for gap risk instead: if you assume a possible 6-point overnight gap and want a worst case of \$500, then size is $500/6\approx83$ shares, a third of the stop-based size.

## 4. Minimal Code / Config / Execution Pattern

```python
from datetime import datetime, timezone

SESSIONS = {
    "asian": (0, 9),
    "london": (8, 16),
    "new_york": (13, 21),
}

def active_sessions(ts_utc):
    hour = ts_utc.hour
    return [name for name, (start, end) in SESSIONS.items() if start <= hour < end]

def liquidity_note(ts_utc):
    names = active_sessions(ts_utc)
    if {"london", "new_york"} <= set(names):
        return "overlap: highest FX liquidity"
    if not names:
        return "off-hours: widen stops or cut size"
    return "normal"

ts = datetime(2026, 3, 4, 14, 30, tzinfo=timezone.utc)
print(active_sessions(ts), liquidity_note(ts))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Open FOMO | Choppy fills in the first 15-30 minutes | Orders accumulated overnight cause spikes | Wait for structure (first pullback, VWAP hold) |
| Gap through stop | Loss several times planned risk | Price jumps between sessions, stop fills at open | Size for gap risk; avoid holding through events or hedge |
| Trading thin hours | Wide spreads, sudden wicks | Few participants, one order moves price | Reduce size or skip late Friday FX and holiday sessions |
| Wrong strategy for session | Breakout system fails in Asian range | Session behaviour is range-like | Match strategy (trend vs range) to the session you trade |
| Treating crypto as sessionless | Unexpected moves at traditional open times | Liquidity clusters around equity/FX hours | Track risk-on/risk-off windows |

**What breaks first in practice:** stop assumptions across the close. A stop is a trigger, not a guaranteed price, and the largest losses in otherwise disciplined accounts come from overnight and weekend gaps.

## 6. Interview Angles

### [Easy] Why is the London/New York overlap the best time to trade majors?

Both major dealer and bank desks are active, so quotes are dense, spreads are tightest and volume is highest. That means lower slippage and cleaner moves, though also the highest FX volatility.

**Cross-questions to expect:** Why are Asian sessions quieter? How does DST shift the overlap? Which pairs are most active at each session?

**Trap:** Saying high volume equals trend. Overlap volatility can also whipsaw range traders.

### [Medium] How does a CLOB differ from a dealer market for execution quality?

In a CLOB, anyone can post limit orders and the best price-time priority order matches, so quotes and depth are visible. In a dealer market, you trade against the dealer's quote, which can vary by client and size, and there is no single public book.

**Cross-questions to expect:** Which has more transparency? Where does last-look appear? How do ECNs blend both?

**Trap:** Assuming every venue offers displayed depth and equal access.

### [Hard] You hold 250 shares into earnings with a stop at 98 on a stock closing at 100. The open is 94. What happened and how should you have sized it?

The stop was triggered by the open and executed as a market order near 94, so the loss is \$1,500 (3R) instead of \$500. Sizing should reflect the gap distribution rather than the stop distance: for a worst-case gap of 6 points and a \$500 budget, hold about 83 shares, or cut the position before the event, or hold a protective put. A stop does not insure against gaps.

**Cross-questions to expect:** What would a stop-limit have done? How would you price a protective put? Is it reasonable to avoid earnings entirely?

**Trap:** Believing the stop capped the loss at 2 points.

## 7. Takeaways & Connections

- Exchanges provide a CLOB, trade reporting and rules; dealer markets rely on quoted prices from dealers.
- Liquidity and volatility rotate through Asian, London and New York sessions, with the overlap peaking in FX.
- Open and close are high-activity periods; off-hours are thin and costly.
- Gaps bypass stops, so size for the gap, not only for the stop.
- Adapt strategy type to the session you trade.

**Connections:** [How Financial Markets Work](01-how-financial-markets-work.md), [Market Microstructure](06-market-microstructure.md), [Order Types](04-order-types.md), [Bid, Ask, Spread and Liquidity](05-bid-ask-spread-and-liquidity.md), [Drawdown and Portfolio Risk](../08-risk-management/03-drawdown-and-portfolio-risk.md).
