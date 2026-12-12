---
module: "System Design / HLD Problems"
topic: "Design a Ride-Sharing Service"
subtopic: "H3 geospatial driver index, ETA-ranked matching with TTL offer locks, surge pricing as a control loop"
prerequisites: ["../../02-building-blocks/03-data-partitioning/01-sharding.md", "../../02-building-blocks/04-coordination/02-distributed-locks.md"]
difficulty: "advanced"
tags: ["ride-sharing", "geospatial", "h3", "matching", "surge-pricing", "redis", "hld"]
status: "unread"
---

# Design a Ride-Sharing Service (Uber)

```mermaid
flowchart LR
    D["Driver App"] -->|"GPS ping every 4s"| L["Location Service"]
    L -->|"HSET + cell change: SADD/SREM"| R["Redis (driver state + H3 cell sets)"]
    L --> K["Kafka (location, trip events)"]
    RA["Rider App"] -->|"POST /rides/request"| M["Matching Service"]
    M -->|"k-ring cell lookup"| R
    M -->|"ETA for candidates"| E["Routing / ETA Service"]
    M -->|"offer (15s TTL lock)"| D
    K --> F["Flink: supply/demand per cell"]
    F -->|"surge multiplier (60s)"| R
    M --> T["PostgreSQL (trips, payments)"]
    M -->|"WebSocket: driver location"| RA
```

## 1. The Problem & Intuition

The sharding lesson ([Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md)) assumes keys that spread evenly; locations are the opposite, because people cluster in downtown cells, so the spatial index is the first thing that has to be designed carefully. Riders request a trip; the system must find nearby available drivers, pick the best one in seconds, track the trip live, price it dynamically, and settle payment.

**Requirements.** 5M concurrent drivers, 10M concurrent riders, 1M trips/hour; match within 5 s of a request; GPS propagation under 2 s; 99.99% availability; driver location accurate to about 10 m; re-match if a driver declines.

**Why the naive design breaks.**

- "Find drivers within 5 km" over a table of 5M driver rows is a haversine scan per request; even with a B-tree on lat/lng, a 2D range is not a 1D range, and the index would be rewritten 1.25M times per second.
- Ranking by straight-line distance picks a driver 500 m away across a river over one 2 km away on the same road.
- Offering the same driver to two riders at once (double-dispatch), or leaving a driver locked after a crashed matcher, are correctness failures, not performance ones.
- Surge computed instantaneously is spiky and oscillates; surge changing between "confirm" and "pickup" breaks the quote.
- Storing locations durably in a relational DB at this write rate is impossible; the data is ephemeral (a 30-second-old position is already useless).

## 2. First-Principles Mechanics

### Geospatial indexing: pre-bucket on write

Turn nearest-neighbor search into a set union over precomputed cells. **H3** divides the globe into hexagonal cells at 16 resolutions. Resolution 8 has an average edge of about 0.46 km (area about 0.74 km^2); center-to-center neighbor distance is about 0.8 km. Hexagons have six equidistant neighbors, so a k-ring (cells within k steps) is a distance-uniform disk; geohash squares have diagonal neighbors 1.4x farther and suffer boundary artifacts where adjacent points land in non-adjacent prefixes. A k-ring contains 3k(k+1) + 1 cells: k = 6 gives 127 cells, covering about 6 x 0.8 = 4.8 km, close to the 5 km search radius. S2 (Google) is the square-cell analogue.

| Index | Cell shape | Neighbor query | Notes |
|---|---|---|---|
| Geohash | Rectangles from a base-32 string prefix | Prefix match plus 8 neighbor prefixes | Easy to store in any KV or SQL `LIKE 'prefix%'`; cell shape and size vary with latitude; two adjacent points can have unrelated prefixes across a boundary, so you must query neighbors |
| S2 (Google) | Square cells on a cube projection, 64-bit cell IDs on a Hilbert curve | Covering of a region by a set of cell ID ranges | Hierarchical, near-uniform area, range scans on sorted IDs work well in Bigtable/Spanner-style stores |
| H3 (Uber) | Hexagons, 16 resolutions | `grid_disk(cell, k)` (k-ring) | Six equidistant neighbors, so distance grows uniformly with k; hexagons cannot nest exactly (children approximate the parent), which only matters for roll-ups |

The pure-geometry comparison and the static-points case (restaurants, stores) are covered in [Proximity Service](proximity-service.md). Ride-sharing differs because the points move: the index is rewritten on every cell crossing, so it lives in memory and the choice that matters is how few writes a ping causes.

Each driver is stored in a hash (`lat`, `lng`, `status`, `updated_at`) and in a set per cell (`h3:{cell}`). **Update the cell set only when the driver crosses into a new cell.** At 35 km/h (about 9.7 m/s) a driver needs about 80 s to cross a 0.8 km cell, which is about 20 pings, so cell-set writes drop by roughly 20x versus per-ping updates.

### Matching: rank by ETA, lock with TTL

1. Compute the origin's cell; fetch the k-ring; union the member sets; filter `status = available`.
2. Rank candidates by **routed ETA** (cached road-graph query, e.g. OSRM-style contraction hierarchies adjusted by live traffic), not straight-line distance. The routing service is therefore on the critical path.
3. Offer sequentially: set `driver_state:{id} = offered:{trip}` with `EX 15` via `SET NX`. The TTL lock is self-healing: a crashed matcher or a silent driver releases automatically. While waiting for driver 1, prefetch ETAs for drivers 2-4 so a decline triggers an immediate re-offer.
4. Sequential-with-prefetch is the middle ground between broadcast (fast but racing accepts need rollback) and pure sequential (clean but slow).

### State machine

Driver: `offline -> available -> offered -> en_route_to_pickup -> on_trip -> available`. Trip: `requested -> matched -> driver_arrived -> started -> completed -> paid` (or `cancelled`). Every transition emits a Kafka event; payment settlement uses the idempotent patterns from [09-patterns](../../09-patterns/README.md).

### Surge pricing as a feedback controller

Per H3 cell (resolution 7, neighborhood scale), a Flink job on a 60 s tumbling window computes demand (requests in last 5 minutes) over supply (available drivers). The multiplier is stepped and capped (for example 1.0, 1.5, 2.0, up to 5.0), smoothed to damp oscillation, and written to Redis with a 90 s TTL. The quote is a contract: store `confirmed_surge_multiplier` on the trip at confirmation and never reprice. Surge also pushes notifications to nearby offline drivers (supply response).

| Concern | Choice | Why |
|---|---|---|
| Location store | Redis, sharded by driver_id | 1.25M writes/s, ephemeral, sub-ms reads |
| Spatial index | H3 k-ring cell sets | O(cells) lookup, uniform neighbors |
| Candidate ranking | Routed ETA | Road geometry and traffic |
| Offer exclusion | TTL lock via `SET NX EX` | No double-dispatch, self-healing |
| Trips and payments | PostgreSQL | Relational, 278 writes/s, ACID for money |
| Rider map updates | WebSocket push | Sub-2 s propagation |

## 3. Worked Numerical / Trace Example

**GPS write rate.** 5M drivers / 4 s = 1.25M pings/s. At 100 B each: 1.25M x 100 B = 125 MB/s into Kafka and the location store. (Real fleets ping available drivers less often, for example every 10 s, but the 4 s worst case sizes the system.)

**Redis memory.** Driver hashes: 5M x 200 B = 1 GB. Cell sets: assume 1M non-empty cells x 5 drivers = 5M entries at about 100 B = 500 MB. Total about 1.5 GB: tiny, so the constraint is write throughput, not memory.

**Redis write throughput.** 1.25M writes/s on one node is near its limit (about 1M simple ops/s). Shard by driver_id hash across 4 primaries: 1.25M / 4 = 312K writes/s per shard, about 30% load. Cell-set updates fall from 1.25M/s to about 1.25M / 20 = 62K/s with the on-cell-change optimization.

**Ride requests.** 1M trips/hour / 3,600 = about 278 requests/s on average (the stated rate is hourly-average; apply a 3x-5x peak factor, so about 800-1,400/s peak). Each request reads 127 cell sets = 278 x 127 = 35K set reads/s average (about 175K/s at 5x peak), small next to the write side. Cell sets are sharded by driver_id, so a lookup fans out to all 4 shards; run the 127 reads in a pipeline per shard.

**Match latency budget (5 s).**

```text
H3 cell + k-ring compute      ~ 1 ms
Redis pipelined set reads     ~ 5 ms
filter + ETA for <= 50 cands  ~ 50 ms (cached routes, batched)
first offer RTT (push)        ~ 100 ms
driver reaction               ~ 2-10 s  (the dominant term; TTL 15 s)
decline -> next offer         ~ 5 ms (ETAs prefetched)
```

Server-side time is about 60 ms; the human driver's response dominates, so prefetching and parallel notification matter more than shaving routing milliseconds.

**Trip storage.** 24M trips/day x 1 KB = 24 GB/day = 8.8 TB/year (24 GB x 365). 278 writes/s is trivial for a sharded PostgreSQL; shard by trip_id or city for storage.

**Surge storage.** 1M cells x 50 B = 50 MB.

**Offer trace.** t=0 rider requests; t=0.06 s candidates ranked D1 (ETA 3 min), D2 (4), D3 (4); `SET driver_state:D1 offered:T NX EX 15` succeeds; D1 does not respond; at t=15 key expires, D1 is available again; D2 offered (lock acquired) at t=15.005, accepts at t=18; `driver_state:D2 = busy:T`. Total 18 s, which is why practice uses shorter timeouts (about 10 s) and parallel notification for dense areas.

## 4. Minimal Code / Config / Execution Pattern

```http
POST /api/v1/rides/request
{ "origin": {"lat": 37.4, "lng": -122.1}, "destination": {"lat": 37.7, "lng": -122.4}, "ride_type": "standard", "quote_id": "q9" }
-> 201 { "trip_id": "t123", "status": "matching" }

POST /api/v1/drivers/location        { "driver_id": "d456", "lat": 37.41, "lng": -122.09, "heading": 90, "speed_kmh": 35, "ts": 1735689600 }
GET  /api/v1/trips/{trip_id}          -> 200 { "status": "matched", "driver": {...}, "eta_seconds": 240, "surge": 1.2 }
POST /api/v1/trips/{trip_id}/complete { "driver_id": "d456", "final_distance_km": 12.4 }   (Idempotency-Key header)
```

```sql
CREATE TABLE trips (
  trip_id        UUID PRIMARY KEY,
  rider_id       BIGINT NOT NULL,
  driver_id      BIGINT,
  status         TEXT NOT NULL,
  origin_h3      BIGINT NOT NULL,
  surge          NUMERIC(3,2) NOT NULL,       -- locked at quote time
  price_cents    INT,
  requested_at   TIMESTAMPTZ NOT NULL,
  completed_at   TIMESTAMPTZ
);
CREATE INDEX idx_trips_rider  ON trips (rider_id, requested_at DESC);
CREATE INDEX idx_trips_driver ON trips (driver_id, requested_at DESC);
CREATE UNIQUE INDEX uq_driver_active_trip ON trips (driver_id)
  WHERE status IN ('matched','en_route','started');   -- one active trip per driver
```

```python
def update_location(r, driver_id, lat, lng, cell_of, now):
    new_cell = cell_of(lat, lng)               # e.g. h3.latlng_to_cell(lat, lng, 8)
    old_cell = r.hget(f"driver:{driver_id}", "cell")
    pipe = r.pipeline()
    pipe.hset(f"driver:{driver_id}", mapping={"lat": lat, "lng": lng, "cell": new_cell, "ts": now})
    pipe.expire(f"driver:{driver_id}", 30)     # ghost driver cleanup
    if old_cell != new_cell:
        if old_cell:
            pipe.srem(f"h3:{old_cell}", driver_id)
        pipe.sadd(f"h3:{new_cell}", driver_id)
    pipe.execute()

def offer(r, driver_id, trip_id, ttl=15):
    # NX makes the offer an exclusive lock; the TTL makes it self-healing
    return bool(r.set(f"driver_state:{driver_id}", f"offered:{trip_id}", nx=True, ex=ttl))

def match(r, origin_cell, k_ring, eta, trip_id, max_offers=3):
    cells = k_ring(origin_cell, 6)
    candidates = set()
    for c in cells:
        candidates |= r.smembers(f"h3:{c}")
    available = [d for d in candidates if r.hget(f"driver:{d}", "status") == "available"]
    ranked = sorted(available, key=lambda d: eta(d, origin_cell))
    offered = []
    for d in ranked:               # lock lazily: never hold offers on drivers we will not use
        if offer(r, d, trip_id):
            offered.append(d)
            if len(offered) == max_offers:
                break
    return offered

def surge_multiplier(demand, supply):
    ratio = demand / max(supply, 1)
    if ratio < 1.0:
        return 1.0
    if ratio < 2.0:
        return 1.5
    if ratio < 3.0:
        return 2.0
    return min(ratio, 5.0)
```

The `match` function takes locks lazily and stops at `max_offers`; locking every ranked candidate up front would strand dozens of drivers in `offered` state for 15 s each. In a real deployment the `hget` filter and the lock are pipelined or done in one Lua script per shard.

Stale cell-set members (a driver expired by TTL but still in `h3:{cell}`) are tolerated and filtered out by the failed `HGET`, with a periodic sweep to compact the sets.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Double-dispatch | Two riders get the same driver | Offer flag not atomic | `SET NX EX` lock; unique partial index on active trip in DB |
| Ghost driver | Rider matched to unreachable driver | App crashed, location never expired | 30 s TTL on driver hash, filter on `updated_at` |
| Missed nearest driver | Closest driver never offered | Geohash boundary/diagonal artifacts or k too small | H3 k-ring sized to radius, expand ring on no result |
| Location write saturation | Redis latency spikes, stale map | 1.25M writes/s on one node | Shard by driver_id, write cell sets only on cell change |
| Hot cell | One stadium cell has thousands of drivers/requests | Event ends, demand spike | Finer resolution in dense areas, shard cell sets, batch matching |
| Surge oscillation | Prices flap minute to minute | Unsmoothed ratio feeding behavior | Smoothed window, step function, cap, hysteresis |
| Price dispute | Rider charged more than quote | Surge changed after confirmation | Lock multiplier on the trip at quote time |
| Duplicate charge | Rider billed twice | Retried completion | Idempotency key on completion and payment |
| Cell-set shard imbalance | One Redis shard saturated while others idle | Cell sets keyed by cell ID put a whole downtown on one node | Shard driver hashes by driver_id and cell sets by cell ID with a salted sub-key for hot cells (see [Consistent Hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md)) |
| Routing service slow | Match latency blows 5 s | ETA service on critical path | Cache routes by cell pair, fallback to straight-line estimate |

**What breaks first in practice.** The location write path and hot cells. Memory is tiny, but 1.25M pings per second concentrate in dense downtown cells during events, so cell sets get hot, and the driver-response timer (human latency) dominates the 5 s budget regardless of how fast the servers are. Matching quality under scarcity also matters: greedy nearest-driver assignment is locally optimal but globally worse than batched matching that solves a small assignment problem every 1-2 seconds across all pending riders in a region.

## 6. Interview Angles

**[Easy] How do you find nearby drivers without scanning all of them?**
Bucket each driver into a spatial cell (H3 or S2) on write and keep a set per cell. A request computes its cell, takes the k-ring, unions those sets, and filters by availability. Lookup cost depends on cell count, not fleet size.
**Cross-questions to expect:** Why hexagons over geohash? What cell resolution? What about a driver near a cell edge?
**Trap:** Proposing a SQL `WHERE` on lat/lng ranges or computing haversine against all drivers.

**[Medium] Why rank by ETA, and how do you prevent offering one driver to two riders?**
Straight-line distance ignores roads and traffic, so rank by routed ETA from a cached routing service. Prevent double-dispatch with an exclusive `SET NX EX 15` lock per driver held during the offer window; the TTL releases it if the driver or matcher dies. A DB-level partial unique index on active trips is the backstop.
**Cross-questions to expect:** Broadcast offers vs sequential? What if Redis loses the lock key? How do you handle a driver accepting at second 14.9?
**Trap:** Using a plain flag without a TTL, which strands drivers forever on failure.

**[Hard] Design surge pricing globally and defend it as stable and fair.**
Flink aggregates demand and supply per H3 cell over a smoothed window and writes multipliers with a TTL to Redis; the matching/quote service reads it. Use steps, a cap, and hysteresis to damp the feedback loop, and lock the multiplier on the trip at quote time because the quote is a contract. Neighbor-cell smoothing prevents teleporting demand across a boundary.
**Cross-questions to expect:** Stale-surge handling when Flink lags? Regulatory caps in emergencies? How would you measure whether surge improved supply?
**Trap:** Treating surge as a stateless formula evaluated at pickup time.

**[Hard] 1.25M location writes per second: how do you build and shard the location path, and what do you lose if Redis dies?**
Ping into Kafka for durability and analytics, with location service consumers writing Redis hashes sharded by driver_id, updating cell sets only on cell change (about 20x fewer writes). Redis data is ephemeral: after a failover, drivers repopulate within one ping interval (4 s), so the replica can simply be promoted and TTLs clean stale entries. Trips and payments live in PostgreSQL, which is the actual source of truth.
**Cross-questions to expect:** Multi-region and city affinity? Cell-set consistency during rebalancing? Battery-aware adaptive ping rates?
**Trap:** Persisting every GPS ping to the primary OLTP database.

## 7. Takeaways & Connections

- Pre-bucket on write (H3 cells), so proximity search is a set union rather than a scan; update cell membership only when the cell changes.
- Rank by routed ETA; make offers TTL locks so matching is double-dispatch-proof and self-healing.
- Location data is ephemeral and belongs in sharded Redis; money and trips belong in PostgreSQL with idempotent transitions.
- Surge is a damped feedback controller whose output is locked into the quote.
- Human response time dominates the match budget; prefetch and parallelism beat micro-optimization.

Related: [Proximity Service](proximity-service.md) · [Google Maps](google-maps.md) · [Payment system](payment-system.md) · [WebSockets and SSE](../../02-building-blocks/01-networking/06-websockets-sse.md) · [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md) · [Distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md) · [Message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md) · [Global distribution](../../03-scaling/04-global-distribution.md) · [Patterns](../../09-patterns/README.md) · [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md) · [Capacity estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md)
