---
module: "Trading / Backtesting and Systematic Trading"
topic: "Market Data and Broker APIs"
subtopic: "Data providers, adjusted versus unadjusted prices, corporate actions, REST and WebSocket, rate limits, idempotent order submission"
prerequisites: ["04-backtesting-tools-and-frameworks.md"]
difficulty: "intermediate"
tags: ["market-data", "broker-api", "corporate-actions", "adjusted-prices", "rate-limits", "idempotency", "websocket"]
status: "unread"
---

# Market Data and Broker APIs

```mermaid
flowchart LR
    A["Data API: history and quotes"] --> B["Adjustment and cleaning"]
    B --> C["Research and signals"]
    C --> D["Order intent with client id"]
    D --> E["Broker API: REST orders"]
    E --> F["Fills via WebSocket or polling"]
    F --> G["Position reconciliation"]
    G --> C
```

## 1. The Problem & Intuition

Strategies are only as good as the numbers they eat and the orders they emit. Two kinds of silent error dominate. The first is bad data: a stock split that shows up as a 50% crash, a dividend that was never added back, a feed with gaps, or a free history that only goes back two years. The second is bad plumbing: an order submitted twice because a timeout triggered a retry, a rate limit that bans your key during a volatile open, a WebSocket that dropped without anyone noticing.

Data and execution are separable concerns. You can research with one provider and execute with another, which is common. What matters is that the data you backtest on resembles the data you will see live, and that your order logic is safe under the failures networks guarantee will happen. A lost response is not a failed order; treating it as one is how accounts get double positions.

## 2. First-Principles Mechanics

**Data APIs.** Historical OHLCV and real-time quotes for research and signals. Free or low-cost sources include Yahoo Finance via yfinance, Alpha Vantage and FRED for macro; paid sources include Polygon, Quandl, Bloomberg and Refinitiv; crypto data comes from exchange APIs such as Binance and aggregators like CoinGecko. The evaluation criteria are adjustment handling, data quality (gaps, bad ticks), latency for live use, history length (free tiers sometimes give 1 to 2 years), and licensing.

**Corporate actions and adjustment.** Splits, dividends, mergers and spin-offs change the price series without changing economic value. Unadjusted prices show the literal traded price and are correct for what an order would have cost on that date (price levels, tick size, round-number behavior, option strikes). Adjusted prices rescale history so returns are continuous and are correct for computing returns and indicators. For a split of ratio $s$ (2-for-1 gives $s=2$) all earlier prices are divided by $s$. For a cash dividend $D$ with prior close $P$, earlier prices are multiplied by $(P-D)/P$. Adjustments are applied retroactively, so adjusted history changes every time a new action occurs, and an adjusted price from 2015 is not what was visible in 2015. Use unadjusted data for level-based rules and order simulation, adjusted for returns and trend indicators, and be explicit about which one each signal uses.

**Broker APIs.** Send orders (market, limit, stop), cancel them, query positions and balances, and stream quotes or fills. Examples include Interactive Brokers (TWS or Gateway API), Alpaca, OANDA for forex and Binance for crypto; most expose REST for commands and WebSocket for streaming. Python wrappers such as ib_insync and Alpaca's official client abstract the transport. Use API keys or OAuth held in environment variables or a secrets manager, never in a public repository, and start with the paper or sandbox endpoint.

**REST versus WebSocket.** REST (via `requests` or `httpx`) is request-response: `GET /bars`, `POST /orders`. WebSocket is a persistent stream for live quotes, trades and order updates, and needs reconnection with backoff, heartbeat detection and resubscription.

**Rate limits.** Brokers cap requests per second or minute. Exceeding returns HTTP 429 or a ban. Respect limits with a token bucket, batch requests, cache static data, and use exponential backoff with jitter on 429 and 5xx responses.

**Idempotent order submission.** A network timeout after you send `POST /orders` leaves you not knowing whether the order exists. If you retry blindly you may double the position. The fix is a client-generated unique `client_order_id` stored before sending. On timeout, query by that id: if the order exists, adopt it; if not, resend with the same id so the broker can reject duplicates. Combine with periodic reconciliation of broker positions against your internal state.

| Concern | Naive approach | Safe approach |
|---|---|---|
| Split in data | Use raw closes for returns | Adjusted series for returns, raw for levels |
| Rate limit | Loop as fast as possible | Token bucket plus backoff with jitter |
| Timeout on order | Retry blindly | Client order id, query-before-retry |
| Stream drop | Assume still connected | Heartbeat, reconnect, resync state |
| Secrets | Hard-coded keys | Environment variables, rotation, paper first |

## 3. Worked Numerical / Trace Example

**Split.** A stock closes at \$100.00 the day before a 2-for-1 split and opens at \$50.50 and closes at \$50.50 after. Unadjusted return: $50.50/100-1=-49.5\%$, a false crash that triggers a stop-out and distorts volatility and ATR. Adjusted: divide earlier prices by 2, so \$100 becomes \$50.00, and the return is $50.50/50.00-1=+1.0\%$. Always keep the factor so you can reproduce unadjusted levels.

**Dividend.** Prior close \$100, dividend \$2. Factor is $(100-2)/100=0.98$. An earlier close of \$90 becomes $90\times0.98=\$88.20$. Without adjustment a total-return strategy misses 2% of return on each ex-date, which compounds over years; for a 3% yield stock, ignoring dividends over 10 years leaves terminal wealth about $1-1/1.03^{10}=1-1/1.344\approx26\%$ lower than reality (holding price growth equal).

**Rate limit.** Broker allows 200 requests per minute. You need daily bars for 500 symbols, one request each. $500/200=2.5$ minutes minimum, so schedule the data pull before the open instead of at 09:15, and cache. If you also poll positions every second, that is 60 requests per minute, leaving 140 for data, so the pull now takes $500/140=3.6$ minutes. Budget the shared limit.

**Idempotent retry trace.** t0: generate id `strat1-20241104-0931-AAPL-B1`, persist as PENDING, send POST. t1: timeout at 5 s. t2: GET order by client id returns 404 on the first query, but the order was simply in flight. Query again after 2 s: it returns FILLED 100 at 189.52. Without the id you would have resent and owned 200 shares, double the intended exposure. Policy: after a timeout, query up to N times with backoff before ever resending, and resend only with the same id.

## 4. Minimal Code / Config / Execution Pattern

```python
import time
import uuid

class FakeBroker:
    """Stand-in broker: rejects duplicate client ids, can simulate lost replies."""
    def __init__(self):
        self.orders = {}

    def submit(self, client_id, symbol, side, qty, lose_reply=False):
        if client_id not in self.orders:
            self.orders[client_id] = {"symbol": symbol, "side": side, "qty": qty,
                                      "status": "FILLED"}
        if lose_reply:
            raise TimeoutError("reply lost")
        return self.orders[client_id]

    def get(self, client_id):
        return self.orders.get(client_id)

def backoff(attempt, base=0.5, cap=8.0):
    return min(cap, base * 2 ** attempt)           # add random jitter in production

def safe_submit(broker, symbol, side, qty, max_tries=4, lose_first=False):
    client_id = f"{symbol}-{side}-{uuid.uuid4().hex[:12]}"   # persist this before sending
    for attempt in range(max_tries):
        try:
            return broker.submit(client_id, symbol, side, qty,
                                 lose_reply=lose_first and attempt == 0)
        except TimeoutError:
            existing = broker.get(client_id)                  # query before retrying
            if existing is not None:
                return existing
            time.sleep(0)                                    # replace with backoff(attempt)
    raise RuntimeError("order state unknown; halt and reconcile")

def adjust_for_split(prices, split_date, ratio):
    """prices: dict date->close. Divide pre-split prices by ratio."""
    return {d: (p / ratio if d < split_date else p) for d, p in prices.items()}

if __name__ == "__main__":
    b = FakeBroker()
    print(safe_submit(b, "AAPL", "BUY", 100, lose_first=True))
    print(len(b.orders))                                      # 1, not 2
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Unadjusted split | Phantom crash, stop-out | Raw prices used for returns | Adjusted series; verify against corporate-action calendar |
| Retroactive adjustment lookahead | Backtest signals differ from live | Adjusted history contains future actions | Use unadjusted for levels; store point-in-time snapshots |
| Duplicate order | Double position after timeout | Blind retry without client id | Idempotent ids; query-before-retry |
| Rate-limit ban | 429s, key suspended at the open | Polling too aggressively | Token bucket, caching, backoff with jitter |
| Silent stream drop | Stale quotes, missed fills | No heartbeat or reconnect | Heartbeat timer, auto-resubscribe, REST resync |
| Leaked key | Unauthorized orders | Key committed to repo | Env vars, secrets store, IP allowlist, least-privilege keys |
| Position drift | Internal state differs from broker | Missed fill events | Periodic reconciliation that trusts the broker |

**What breaks first in practice:** state reconciliation. After a disconnect your program believes it is flat while the broker holds a position, or the reverse. Treat the broker as the source of truth, reconcile on start and on a timer, and halt on mismatches.

## 6. Interview Angles

### [Easy] Why adjust historical prices for splits and dividends?

Raw prices contain discontinuities that are not returns: a 2-for-1 split halves the price with no economic loss. Adjusting produces continuous returns and valid indicators. Keep unadjusted prices for level-based logic and order simulation.

**Cross-questions to expect:** Do adjusted prices contain lookahead? Which would you use for a support and resistance study?

**Trap:** Using adjusted closes as the price you could actually have traded at.

### [Medium] Your order call times out. What do you do?

Do not blindly retry. Use a client order id generated and persisted before sending; on timeout query by id with backoff. If found, adopt its state; if definitely absent, resend with the same id. If still unknown after a bounded number of tries, halt the strategy and reconcile with broker positions manually or automatically.

**Cross-questions to expect:** What if the broker lacks client ids? How do you handle partial fills?

**Trap:** Assuming a timeout means the order failed.

### [Hard] You pull 1-minute bars for 800 symbols with a 300 requests per minute limit while also running an execution loop. Design it.

Pure data pull is $800/300\approx2.7$ minutes per cycle, so a 1-minute refresh cannot be done by polling per symbol. Use a streaming subscription (WebSocket) for live bars, REST only for backfill, and batch endpoints if offered. Reserve a fraction of the limit (for example 20%, 60 requests per minute) for order and position calls so data jobs cannot starve execution. Use a priority queue so order traffic wins, add backoff on 429, cache static metadata, and alert when stream lag exceeds a threshold.

**Cross-questions to expect:** How do you detect a stale stream? What if the provider throttles the stream?

**Trap:** Sharing one rate limit with no priority between data and orders.

## 7. Takeaways & Connections

- Corporate actions silently corrupt research; know whether each signal uses adjusted or unadjusted prices.
- Separate data from execution providers, but keep their symbols and timestamps consistent.
- Treat every network call as able to fail after succeeding; use idempotency keys and reconciliation.
- Respect rate limits with token buckets, caching and backoff with jitter.
- Keep secrets out of code, use paper endpoints first, and monitor stream health.

**Connections:** [Backtesting Basics](01-backtesting-basics.md), [Backtesting Tools and Frameworks](04-backtesting-tools-and-frameworks.md), [Quant Trading and Automation](06-quant-trading-and-automation.md), [Order Types](../01-market-basics/04-order-types.md), [Market Microstructure](../01-market-basics/06-market-microstructure.md).
