---
module: "System Design / HLD Problems"
topic: "Stock Exchange & Matching Engine"
subtopic: "LMAX Disruptor ring-buffer, deterministic single-threaded price-time priority, O(1) cancel order book, Aeron/Raft failover, and UDP multicast market data"
prerequisites: ["../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md", "../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md", "../../02-building-blocks/04-coordination/01-message-brokers.md"]
difficulty: "advanced"
tags: ["hld", "stock-exchange", "matching-engine", "order-book", "lmax-disruptor", "aeron", "raft", "udp-multicast"]
status: "unread"
---

# Design a Stock Exchange

```mermaid
flowchart LR
    TR["Traders (FIX / Co-Located)"] -->|"TCP / Kernel Bypass (DPDK)"| GW["Order Gateway (Auth & Risk Check)"]
    GW -->|"sequenced input"| RB["LMAX Ring Buffer (Lock-Free)"]
    RB -->|"single-threaded per symbol"| ME["Matching Engine (In-Memory Book)"]
    RB -->|"replicated stream (Aeron / Raft)"| SB["Hot Standby Engine (<100ms Failover)"]
    ME -->|"group-commit WAL + snapshots"| NVME[("NVMe WAL & Trade Store")]
    ME -->|"sequenced fills & deltas"| MDP["Market Data Publisher"]
    MDP -->|"Multicast UDP"| HFT["Co-Located Subscribers"]
    MDP -->|"WebSocket Gateway"| RET["Retail Clients"]
    ME -->|"post-trade clearing (T+1/T+2)"| CLR["Clearing & Regulatory Archive"]
```

## 1. The Problem & Intuition

Most designs in this handbook buy throughput by adding machines and weakening consistency; an exchange does the opposite, because fairness demands one global order of events per symbol. The [consensus](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md) and [consistency](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md) ideas are used here to make a single logical thread survivable, not to scale writes out. A stock exchange accepts buy and sell orders (market, limit, stop) across thousands of tickers, matches buyers with sellers under strict **price-time priority**, publishes real-time order book depth and trade feeds to participants, and guarantees zero lost orders and byte-identical recovery on crash.

**Functional requirements:** submit and cancel market/limit orders via FIX or REST; match bids against asks strictly by best price then earliest arrival time; stream real-time Level 1/Level 2 market data (best bid/ask and depth) and trade executions; report fills to clearing and settlement.

**Non-functional requirements:**

- Throughput: 500K orders/sec sustained (up to 1M order-book mutations/sec) and 1M+ market data messages/sec.
- Latency: order-to-trade under 100 microseconds (µs) for co-located participants; under 1 ms for remote clients.
- Determinism and fairness: identical input sequences must produce byte-identical trades; zero clock-skew favoritism or lock jitter.
- Durability and availability: zero data loss on acknowledged orders; sub-100 ms failover; 7-year regulatory trade retention.

**Why the naive design breaks.** Backing the order book with a relational database (`SELECT ... FOR UPDATE`) adds milliseconds of lock and disk latency—three orders of magnitude over a 100 µs budget. Using a multi-threaded in-memory book with mutexes introduces 1–10 µs lock contention and non-deterministic scheduling jitter. Using a plain binary heap for bids/asks gives O(1) best-price peek but O(N) arbitrary cancellation—fatal when 90%+ of real exchange traffic is high-frequency quote cancels and modifies.

## 2. First-Principles Mechanics

### Core entities

| Entity | Key Fields |
|---|---|
| `Order` | `order_id`, `trader_id`, `symbol`, `side` (`buy`/`sell`), `order_type` (`market`/`limit`), `price_ticks`, `qty`, `remaining_qty`, `seq_no` |
| `PriceLevel` | `price_ticks`, doubly-linked FIFO queue of resting `Order` nodes, `total_qty` |
| `Trade` | `trade_id`, `symbol`, `buy_order_id`, `sell_order_id`, `maker_order_id`, `price_ticks`, `qty`, `seq_no` |
| `MarketDataTick` | `seq_no`, `symbol`, `best_bid`, `best_ask`, `last_price`, `delta_qty` |

### Why a price-level tree + doubly-linked list beats a heap

In live equities markets, cancel/replace traffic dwarfs actual fills (often 10:1 to 50:1). A heap cannot locate an arbitrary resting order by `order_id` faster than O(N) without extra bookkeeping, and deleting from the middle breaks heap invariants. Instead, maintain:

1. **Two sorted price-level maps per symbol** (Red-Black tree / `SortedDict` or flat tick-indexed array): `bids` descending by `price_ticks`, `asks` ascending by `price_ticks`. Because distinct active price levels `P` per symbol are typically small (`P < 1,000`), tree depth is tiny and fits in L3 CPU cache.
2. **A doubly-linked FIFO list at each price level:** appending a new resting order is O(1) and directly enforces time priority.
3. **A side hash map `order_map[order_id] -> node_ptr`:** cancelling an arbitrary order unlinks its node from the doubly-linked list in **O(1)** time, only touching the price-level tree in O(log P) when that level's queue becomes empty.

### The sequencer: one total order is the whole design

The component that makes everything else simple is the **sequencer**. Gateways validate and risk-check orders, but they do not decide ordering; every accepted command is stamped with a monotonically increasing `seq_no` by the sequencer (per symbol shard, or one global stream for a small venue), appended to the replicated log, and only then handed to the matching core. After that point the system is a replicated state machine: the book is a pure function of the ordered log. Three consequences follow. Time priority is defined by `seq_no`, never by client timestamps or by whichever thread won a race. A standby that consumes the same log reaches the same book, so failover needs no reconciliation. And audit or replay is just re-running the log, which is also how regulators and test teams reproduce a disputed trade.

Determinism has to be protected deliberately. The matching core must not read the wall clock (timestamps are carried in the sequenced event), must not iterate hash maps whose order varies between runs, must not use floating point for prices (integer ticks only), and must not depend on thread scheduling. Anything non-deterministic, such as the `executed_at` timestamp in a trade report, is attached by the sequencer or publisher, not computed inside the match.

### Single-threaded LMAX Disruptor and deterministic matching

At a 100 µs latency budget, mutex acquisition, context switches, and cache-line bouncing destroy tail latency. Inspired by the **LMAX Disruptor**, the Order Gateway sequences inbound commands onto a **lock-free pre-allocated ring buffer** (eliminating heap allocations and GC pauses) consumed by a **single-threaded matching core pinned to an isolated CPU core** (with kernel-bypass NICs like DPDK).

Sharding by symbol across cores gives horizontal throughput while keeping each symbol strictly single-threaded. Single-threaded execution also guarantees **determinism**: the engine never reads wall-clock `time.now()` during matching decisions—it relies solely on the input `seq_no`. Given the same input log, any replica produces byte-identical trades. When an incoming taker crosses the spread, the fill always prints at the **resting maker's price** (giving price improvement to the incoming order).

### Durability, Raft/Aeron replication, and < 100 ms failover

Log-then-ack is the non-negotiable durability invariant: an order acknowledged to a trader must survive a power loss one microsecond later. Because synchronous `fsync` per single order (~10 µs on NVMe) pressures the 100 µs budget, exchanges pair **group commit** (flushing a batch of ring-buffer slots together) with **consensus-replicated hot standbys**.

Using [Consensus Algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md) (Raft over low-latency transports like **Aeron**), the primary sequences input events across a quorum of in-memory standby replicas in ~10–20 µs over RDMA/100GbE before releasing the matching output. Periodic memory **snapshots** bound cold-start WAL replay to a few minutes, while the deterministic hot standby already holds the live book and promotes in **< 100 ms** on leader failure without split-brain.

### Market data fan-out and co-location physics

Unicast TCP to 500 institutional subscribers at 1M updates/sec requires 500M sends/sec—impossible without stalling slow receivers and creating unfair timing advantages. Instead, the Market Data Publisher broadcasts sequenced binary deltas (ITCH/OUCH style) over **UDP Multicast** so one packet hits the switch and reaches every co-located rack simultaneously. Subscribers use monotonic `seq_no` gaps to detect dropped UDP packets and fetch missing frames over a separate TCP retransmission channel. Order types beyond limit add rules but no new machinery: **IOC** matches what it can and cancels the rest, **FOK** matches fully or not at all, **stop** orders sit outside the book until the trigger price prints, and **self-trade prevention** cancels or decrements one side when the same participant would trade with itself. Pre-trade risk checks (position limits, fat-finger price bands) run in the gateway, before sequencing, so a rejected order never costs a sequence number. Per-symbol circuit breakers halt matching when price moves beyond a band; the halt itself is a sequenced event so every replica pauses at the same point.

Co-location matters because light in fiber travels only ~20 km in 100 µs: placing racks meters from the exchange switch keeps wire latency near ~5 µs versus ~1 ms at 150 km.

## 3. Worked Numerical / Trace Example

```text
Order load:         500K orders/s (x2 sides = ~1M book mutations/s); 30% fill rate = 150K trades/s
Memory footprint:   5,000 symbols x 100 price levels x 2 sides x 100 B = ~100 MB total; split across ~20 pinned cores that is ~5 MB per core, which stays cache-resident
Latency budget:     5 µs (co-lo rack NIC) + 2 µs (FIX parse) + 10-15 µs (Aeron/Raft quorum log)
                    + 1 µs (book lookup) + 5 µs (match) + 2 µs (serialize) = ~25-30 µs critical path (< 100 µs SLA)
Market data:        1M msgs/s x 100 B = 100 MB/s single multicast stream (vs 50 GB/s impossible TCP unicast x 500 firms)
7-yr audit storage: (500K orders x 300 B + 150K trades x 200 B) = 180 MB/s at peak; a 6.5 h session = 4.2 TB/day x 252 days x 7 yr = ~7.4 PB raw (~1.5 PB compressed).
                    Sizing 24x365 at peak would give 40 PB, a useful upper bound but not how exchanges run
```

**Price-time priority matching trace (`AAPL`):**

1. Resting asks on the book: `$149.50` -> `[S1: 100 sh @ seq 10, S2: 200 sh @ seq 12]`; `$150.00` -> `[S3: 150 sh @ seq 15]`.
2. Incoming buy limit order `B4`: `300 shares @ $150.00` arrives (`seq 18`).
3. Matching loop checks lowest ask (`$149.50 <= $150.00`):
   - Fills `100` shares against `S1` (earliest at `$149.50`) at **maker price `$149.50`**. `S1` is exhausted and unlinked.
   - Fills remaining `200` shares against `S2` at **maker price `$149.50`**. `S2` is exhausted; level `$149.50` becomes empty and is removed from the ask tree.
4. `B4` has `0` remaining shares -> done (resting ask `S3 @ $150.00` untouched). Market Data Publisher emits two trades at `$149.50` and a Level-2 delta removing the `$149.50` ask level.

## 4. Minimal Code / Schema / Execution Pattern

```http
POST /api/v1/orders
Body: { "trader_id": "t123", "symbol": "AAPL", "side": "buy", "type": "limit", "price_ticks": 15000, "quantity": 300 }
Response 201: { "order_id": "o456", "seq_no": 18, "status": "filled" }

DELETE /api/v1/orders/{order_id}
Response 200: { "order_id": "o456", "status": "cancelled" }

GET /api/v1/orderbook/{symbol}?depth=10
Response 200: { "symbol": "AAPL", "bids": [[14945, 500]], "asks": [[15000, 150]] }
```

```sql
CREATE TABLE order_wal (
    seq_no       BIGINT PRIMARY KEY,
    symbol       VARCHAR(12) NOT NULL,
    event_type   TEXT NOT NULL CHECK (event_type IN ('NEW', 'CANCEL', 'FILL')),
    payload_bin  BYTEA NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE trades (
    trade_id       BIGSERIAL PRIMARY KEY,
    seq_no         BIGINT NOT NULL,
    symbol         VARCHAR(12) NOT NULL,
    buy_order_id   TEXT NOT NULL,
    sell_order_id  TEXT NOT NULL,
    price_ticks    BIGINT NOT NULL,
    quantity       BIGINT NOT NULL,
    executed_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

```python
from __future__ import annotations

import bisect
from dataclasses import dataclass
from typing import Optional


@dataclass
class OrderNode:
    order_id: str
    side: str
    price_ticks: int
    remaining_qty: int
    seq_no: int
    prev: Optional[OrderNode] = None
    next: Optional[OrderNode] = None


@dataclass(frozen=True)
class Trade:
    buy_order_id: str
    sell_order_id: str
    price_ticks: int
    quantity: int


class PriceLevelQueue:
    """Doubly-linked FIFO queue supporting O(1) append, popleft, and cancel."""

    def __init__(self) -> None:
        self.head: Optional[OrderNode] = None
        self.tail: Optional[OrderNode] = None
        self.count: int = 0

    def append(self, node: OrderNode) -> None:
        node.prev = self.tail
        node.next = None
        if self.tail is not None:
            self.tail.next = node
        else:
            self.head = node
        self.tail = node
        self.count += 1

    def remove(self, node: OrderNode) -> None:
        if node.prev is not None:
            node.prev.next = node.next
        else:
            self.head = node.next
        if node.next is not None:
            node.next.prev = node.prev
        else:
            self.tail = node.prev
        node.prev = node.next = None
        self.count -= 1


class OrderBook:
    """Deterministic single-threaded price-time priority book with O(1) cancel."""

    def __init__(self, symbol: str) -> None:
        self.symbol = symbol
        self.bid_prices: list[int] = []  # ascending; best bid is bid_prices[-1]
        self.ask_prices: list[int] = []  # ascending; best ask is ask_prices[0]
        self.bids: dict[int, PriceLevelQueue] = {}
        self.asks: dict[int, PriceLevelQueue] = {}
        self.order_map: dict[str, OrderNode] = {}
        self.next_seq: int = 0

    def submit_limit(self, order_id: str, side: str, price_ticks: int, qty: int) -> list[Trade]:
        self.next_seq += 1
        incoming = OrderNode(order_id, side, price_ticks, qty, self.next_seq)
        trades = self._match(incoming)
        if incoming.remaining_qty > 0:
            self._rest_order(incoming)
        return trades

    def cancel(self, order_id: str) -> bool:
        node = self.order_map.pop(order_id, None)
        if node is None:
            return False
        book = self.bids if node.side == "buy" else self.asks
        prices = self.bid_prices if node.side == "buy" else self.ask_prices
        q = book[node.price_ticks]
        q.remove(node)
        if q.count == 0:
            del book[node.price_ticks]
            idx = bisect.bisect_left(prices, node.price_ticks)
            prices.pop(idx)
        return True

    def _rest_order(self, node: OrderNode) -> None:
        book = self.bids if node.side == "buy" else self.asks
        prices = self.bid_prices if node.side == "buy" else self.ask_prices
        if node.price_ticks not in book:
            book[node.price_ticks] = PriceLevelQueue()
            bisect.insort(prices, node.price_ticks)
        book[node.price_ticks].append(node)
        self.order_map[node.order_id] = node

    def _match(self, incoming: OrderNode) -> list[Trade]:
        trades: list[Trade] = []
        is_buy = incoming.side == "buy"
        counter_book = self.asks if is_buy else self.bids
        counter_prices = self.ask_prices if is_buy else self.bid_prices
        while incoming.remaining_qty > 0 and counter_prices:
            best_price = counter_prices[0] if is_buy else counter_prices[-1]
            if (is_buy and best_price > incoming.price_ticks) or (
                not is_buy and best_price < incoming.price_ticks
            ):
                break
            q = counter_book[best_price]
            maker = q.head
            assert maker is not None
            fill = min(incoming.remaining_qty, maker.remaining_qty)
            trades.append(
                Trade(
                    buy_order_id=incoming.order_id if is_buy else maker.order_id,
                    sell_order_id=maker.order_id if is_buy else incoming.order_id,
                    price_ticks=maker.price_ticks,  # always fill at resting maker price
                    quantity=fill,
                )
            )
            incoming.remaining_qty -= fill
            maker.remaining_qty -= fill
            if maker.remaining_qty == 0:
                q.remove(maker)
                self.order_map.pop(maker.order_id, None)
                if q.count == 0:
                    del counter_book[best_price]
                    counter_prices.pop(0 if is_buy else -1)
        return trades


if __name__ == "__main__":
    ob = OrderBook("AAPL")
    assert ob.submit_limit("S1", "sell", 14950, 100) == []
    assert ob.submit_limit("S2", "sell", 14950, 200) == []
    assert ob.submit_limit("S3", "sell", 15000, 150) == []
    fills = ob.submit_limit("B4", "buy", 15000, 300)
    assert [(t.sell_order_id, t.price_ticks, t.quantity) for t in fills] == [
        ("S1", 14950, 100),
        ("S2", 14950, 200),
    ]
    assert ob.cancel("S3") is True
    assert ob.ask_prices == []
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Non-deterministic failover | Standby produces different trades than crashed primary | Matching relied on local wall clock or multi-thread locks | Single-threaded loop driven solely by replicated input `seq_no` |
| O(N) cancel stall | Tail latency spikes to ms under cancel bursts | Heap-backed book lacks O(1) delete by `order_id` | Price-level tree + doubly-linked list + `order_map` pointer index |
| Unfair/dropped UDP market data | Trading firms miss ticks or see uneven latency | Slow TCP subscribers cause head-of-line blocking or UDP packet loss | Sequenced UDP multicast + out-of-band TCP gap-recovery server |
| Split-brain primary | Two engines accept conflicting orders after network partition | Uncoordinated primary/backup failover | Raft/Aeron quorum replication with fencing epoch tokens |
| Slow cold WAL recovery | Restart takes minutes replaying full market day | Replaying tens of millions of events from market open | Periodic memory snapshots + replay only WAL tail since snapshot |
| Runaway algo floods the book | Order rate 10x normal, matching latency climbs for everyone | No per-participant throttle at the edge | Gateway rate limits and kill-switch per participant (see [Overload Control](../../03-scaling/06-overload-control-and-timeouts.md)) |
| Standby diverges after a bug | Replica books differ from primary after a software release | Non-determinism introduced in matching code | Run primary and standby on the same binary, compare periodic book hashes, canary replay of yesterday's log before release |
| GC / mutex pause | 10 ms jitter triggers adverse selection / regulatory complaint | Heap allocations or shared locks on hot path | Pre-allocated LMAX ring buffer, pinned CPU core, zero-GC/off-heap structs |

**What breaks first in practice:** **tail-latency jitter from locks, GC pauses, or synchronous per-order disk `fsync`**—long before raw CPU instructions per match become limiting (500K orders/s is only 2 µs per order). On the market-data side, slow TCP consumers backpressure the publisher unless decoupled onto sequenced UDP multicast.

## 6. Interview Angles

**[Easy] Explain price-time priority, maker-price execution, and why a heap is the wrong order-book data structure.**
Price-time priority matches the best opposing price first (lowest ask for buys, highest bid for sells) and breaks same-price ties by FIFO arrival order, filling at the resting maker's price. While a heap gives O(1) peek on the best price, cancels dominate real order flow and a heap requires O(N) scan to remove an arbitrary order. A sorted price-level tree paired with per-level FIFO doubly-linked lists and an `order_id` hash map gives O(1) cancel lookup and unlink.
**Cross-questions to expect:** How do you represent prices without floating-point rounding bugs? What happens to an unfilled remainder of a limit order vs a market order?
**Trap:** Filling crossing orders at the incoming taker's limit price instead of the resting maker's price.

**[Medium] Why is the matching engine single-threaded per symbol, and how do you achieve both 100 µs latency and zero data loss?**
Single-threading on a pinned core eliminates mutexes, lock contention, and non-deterministic interleavings, while an LMAX lock-free ring buffer passes orders from NIC/gateway threads without allocation stalls; scaling across thousands of symbols partitions symbols across independent cores. Durability comes from the log-then-ack invariant: group-commit to NVMe WAL paired with Aeron/Raft consensus replication to an in-memory hot standby so failover promotes an already-caught-up book in < 100 ms.
**Cross-questions to expect:** How do you prevent clock skew from affecting time priority? How do snapshots bound WAL recovery time?
**Trap:** Calling `time.time()` inside the matching loop or acknowledging an order before it is durably replicated/logged.

**[Hard] Where does ordering come from, and how do you make failover not change the outcome?**
A sequencer stamps every accepted command with a `seq_no` and writes it to the replicated log before the matching core sees it; the order acknowledgement is released only after a quorum has the entry. The matcher is a pure function of that log (integer prices, no wall clock, no hash-order iteration), so a standby replaying the same log holds an identical book and can take over after a leader-election timeout with no reconciliation. Orders that were in flight but never reached quorum were never acknowledged, so the client retries them with its client order ID and the gateway dedupes.
**Cross-questions to expect:** What if the sequencer itself fails? How do you upgrade matching code without breaking replica equality? How do you prove determinism (replay and compare book hashes)?
**Trap:** Describing failover as "promote the replica" without saying how the replica is guaranteed to have every acknowledged order.

**[Hard] Design 1M msg/s fair market-data broadcast, cross-symbol atomic orders, and anti-front-running defenses.**
Broadcast binary market-data deltas over UDP multicast with monotonic sequence numbers so every co-located rack receives the wire frame simultaneously, backed by TCP replay servers for gap recovery and WebSocket fan-out for retail. For multi-leg/cross-symbol orders, either co-locate correlated symbols on one matching shard or route through a coordinator with explicit IOC (Immediate-or-Cancel) risk reservations rather than distributed locks across cores. Prevent front-running by enforcing equal-length co-location fiber spools, deterministic gateway sequencing before inspection, and optional randomized/batched micro-auctions (e.g., IEX speed bumps).
**Cross-questions to expect:** What happens when a UDP multicast receiver misses packet #504? Why does an exchange sell equal-length fiber cables in the co-location hall?
**Trap:** Proposing unicast TCP or Kafka directly to 500 HFT firms on the low-latency feed, which multiplies bandwidth 500x and creates timing skew across connections.

## 7. Takeaways & Connections

- **Single-threaded determinism per symbol** (LMAX ring buffer + pinned core) eliminates lock jitter and guarantees byte-identical WAL replay and hot-standby state.
- **Cancel is the hot path:** a sorted price-level map + doubly-linked FIFO queue + `order_map` index delivers O(1) cancel unlink and O(log P) level cleanup.
- **Log-then-ack via Aeron/Raft quorum + NVMe group commit** gives zero data loss and < 100 ms failover without stalling on single-order `fsync`.
- **Sequenced UDP multicast** scales market data to hundreds of firms simultaneously while preserving wire-level fairness.

Related: [Consensus Algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [Consistency & Conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md), [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [Distributed Locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), [Circuit Breaker](../../02-building-blocks/02-performance/03-circuit-breaker.md), [Payment System](payment-system.md), [Ticketmaster Seat Booking](ticketmaster-seat-booking.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
