---
module: "Trading / Market Basics"
topic: "Order Types"
subtopic: "Market, limit, stop and stop-limit orders, fill behaviour in gaps, stop placement and sizing from the stop distance"
prerequisites: ["03-market-participants.md"]
difficulty: "beginner"
tags: ["order-types", "stop-loss", "limit-order", "slippage", "position-sizing"]
status: "unread"
---

# Order Types: Market, Limit, Stop

```mermaid
flowchart TD
    A["Need price control?"] -->|"No, need certainty of fill"| M["Market order"]
    A -->|"Yes"| L["Limit order"]
    T["Need a trigger?"] -->|"Fill at any price"| S["Stop (stop-market)"]
    T -->|"Cap the worst price"| SL["Stop-limit"]
```

## 1. The Problem & Intuition

An order type answers two questions: when does the order become live, and at what price may it trade. Choosing carelessly is expensive in both directions. A market order buys immediately but may pay for thin liquidity. A limit order protects price but may miss the trade entirely. A stop-loss placed as a stop-limit may leave you unprotected in the exact conditions you wanted protection from. Understanding these trade-offs lets execution support the plan instead of undermining it.

## 2. First-Principles Mechanics

| Type | Execution | Strength | Weakness | Typical use |
|---|---|---|---|---|
| Market | Immediately at best available price | Certain fill in liquid names | Slippage in thin or fast markets | Must get in or out (news, closing a position) |
| Limit | Only at your price or better | Price control; can improve price by resting at bid or ask | May never fill | Entries at support/resistance, exits at targets, wide-spread names |
| Stop (stop-market) | Becomes a market order when price trades at or through the stop | Guaranteed exit trigger | Fill can be far from stop in a gap | Stop-loss, breakout entry |
| Stop-limit | Becomes a limit order when the stop level is touched | Caps the worst fill | May not fill at all | Trigger plus price control when non-fill is acceptable |

A **buy limit** executes only at or below the limit price and a **sell limit** only at or above it. A **buy stop** sits above the current price and triggers a market buy when price trades at or above it; a **sell stop** sits below and triggers a market sell when price trades at or below it. This makes a sell stop the stop-loss for a long and a buy stop the entry for a breakout above resistance.

The risk of a stop-market is slippage past the stop level. The risk of a stop-limit is the opposite: if price gaps through both the stop and the limit, no one is available to trade at your limit, the order rests unfilled, and you remain exposed in a losing position.

On charts, limit orders cluster at support and resistance, and buy or sell stops placed just beyond those levels add fuel to breakouts when triggered. Price sometimes sweeps those stops briefly and then reverses, which is one reason traders wait for confirmation such as a close beyond the level.

Stops should sit where the **setup is invalidated** (below structure), not at an arbitrary distance, and not so tight that normal volatility triggers them. Position size follows from that stop: size times the entry-to-stop distance equals the maximum risk per trade, for example 1% of the account.

## 3. Worked Numerical / Trace Example

Account \$50,000, risk 1% = \$500. Long entry at 100, invalidation stop at 96.

1. Risk per share = $100-96=4$.
2. Size = $500/4=125$ shares.
3. Scenario A, ordinary move: price trades down to 96. A sell stop-market fills near 96 (say 95.95), loss $\approx125\times4.05=\$506$, close to plan.
4. Scenario B, gap: next open is 93. The stop-market becomes a market sell and fills at about 93: loss $125\times7=\$875$, which is 1.75R.
5. Scenario C, stop-limit with stop 96 and limit 95.50: the open at 93 is below the limit, so the order does not fill. If price later falls to 90, the position is down $125\times10=\$1{,}250$ and still open.

The stop-market costs \$375 more than plan in the gap but exits; the stop-limit avoids the poor fill but risks unlimited continuation. For a protective stop, certainty of exit usually matters more.

## 4. Minimal Code / Config / Execution Pattern

```python
def position_size(equity, risk_frac, entry, stop):
    risk_per_share = abs(entry - stop)
    return int(equity * risk_frac // risk_per_share)

def fill_sell_stop(stop, open_px, low, limit=None):
    """Return fill price for a long's sell stop on a bar, or None if not filled."""
    if open_px <= stop:                  # gap through stop
        trigger_px = open_px
    elif low <= stop:
        trigger_px = stop
    else:
        return None
    if limit is None:                    # stop-market
        return trigger_px
    return trigger_px if trigger_px >= limit else None   # stop-limit

print(position_size(50_000, 0.01, 100, 96))                    # 125
print(fill_sell_stop(96, open_px=93, low=90))                  # 93
print(fill_sell_stop(96, open_px=93, low=90, limit=95.5))      # None
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Market order in thin book | Fill far from quote | Order walks the book | Use limit orders, reduce size |
| Stop-limit as protective stop | No exit during a gap | Price never trades at the limit | Use stop-market for protection |
| Arbitrary or too-tight stop | Frequent stop-outs, then reversal | Stop inside normal volatility | Place at invalidation, widen and reduce size |
| Limit never fills | Missed trend | Waiting for price that never returns | Accept some misses; decide in advance |
| Moving stop away | Loss grows beyond plan | Emotional override | Use orders to enforce exits and never widen |
| Sizing ignores stop distance | Risk varies per trade | Fixed shares regardless of stop | Size = risk dollars / stop distance |

**What breaks first in practice:** stop assumptions in gaps and fast markets. Stops guarantee a trigger, not a price, and the difference shows up first on the volatile, event-driven names where traders place the tightest ones.

## 6. Interview Angles

### [Easy] Difference between a stop order and a limit order?

A limit order sets the worst price you will accept and waits for the market to come to you. A stop order is dormant until price reaches a trigger level, then becomes a market order. Limits provide price control; stops provide a trigger.

**Cross-questions to expect:** Where do you place a buy stop vs a buy limit? Which fills first at the same price?

**Trap:** Calling a stop-loss a price guarantee.

### [Medium] When would you use a stop-limit and when would you avoid it?

Use it when price control matters more than certain execution, such as an entry on a breakout where you refuse to chase beyond a level. Avoid it as a protective stop, because a gap past the limit leaves the position open and unprotected.

**Cross-questions to expect:** How do you choose the gap between stop and limit? What about trailing stops?

**Trap:** Believing a stop-limit is a safer stop.

### [Hard] \$50,000 account, 1% risk, entry 100, stop 96. The stock gaps to 93. Compare stop-market vs stop-limit (limit 95.50).

Size is 125 shares. A stop-market fills near 93 for a loss of $125\times7=\$875$ (1.75R). The stop-limit does not fill because the open is below 95.50, so the position stays open and a further decline to 90 means \$1,250 loss and growing. The stop-market has the bounded and certain outcome relative to the gap, so for protection I prefer it and manage gap exposure by sizing.

**Cross-questions to expect:** How would options change that outcome? How do you reduce size for event risk?

**Trap:** Calculating loss as 1R because the stop was at 96.

## 7. Takeaways & Connections

- Order type defines when and at what price an order can trade.
- Market orders buy certainty of fill and pay slippage; limits buy price and risk non-fill.
- Stop-market guarantees a trigger; stop-limit guarantees a price cap but not a fill.
- Place stops at invalidation and size so size times stop distance equals risk.
- Gaps defeat both stop types in different ways, so size for them.

**Connections:** [Bid, Ask, Spread and Liquidity](05-bid-ask-spread-and-liquidity.md), [Market Microstructure](06-market-microstructure.md), [Exchanges and Sessions](02-exchanges-and-sessions.md), [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md).
