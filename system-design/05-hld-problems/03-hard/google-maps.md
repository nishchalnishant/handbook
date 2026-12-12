---
module: "System Design / HLD Problems"
topic: "Design Google Maps"
subtopic: "Tile serving, Contraction Hierarchies routing, HMM map matching, traffic ingestion, time-dependent ETA"
prerequisites: ["../01-easy/key-value-store.md", "../../02-building-blocks/01-networking/05-cdn.md"]
difficulty: "advanced"
tags: ["hld", "google-maps", "routing", "contraction-hierarchies", "map-matching", "traffic", "eta", "geospatial"]
status: "unread"
---

# Design Google Maps

Asked at Google, Uber, Lyft, and Apple. Four sub-systems hide in one product: static tile serving, graph routing, a real-time traffic pipeline, and ETA prediction. The interview rewards seeing that tiles are a CDN problem, routing is a pre-processing problem, and traffic is a data-quality problem.

```mermaid
flowchart LR
    APP["Mobile App / Browser"] -->|"tiles z/x/y"| CDN["CDN (99.9% hit)"]
    CDN --> TS["Tile Store (object storage)"]
    APP -->|"directions"| RS["Routing Service (in-memory CH graph)"]
    APP -->|"place search"| PS["Search Service (geo index)"]
    APP -->|"GPS pings"| K["Kafka (gps-pings)"]
    K --> MM["Map Matcher (HMM)"]
    MM --> FL["Flink (median speed per segment)"]
    FL --> RD["Redis (segment speeds)"]
    RD --> RS
    RS -->|"WebSocket: ETA, reroute"| APP
```

## 1. The Problem & Intuition

Users see a map, search places, get turn-by-turn directions with an ETA, and receive live traffic. Scale targets: 1B users, 100M navigation sessions/day, 10 PB of tiles, and a road graph of 1B nodes and 2B directed edges. Latency goals: route under 2 s, tile load under 100 ms, ETA refresh under 5 s. Navigation cannot drop mid-drive (99.99%).

Naive approaches fail in specific ways:

1. **Plain Dijkstra per query.** On 1B nodes and 2B edges, (V+E) log V is about 3B x 30 = 90B operations, minutes of work for one query.
2. **Snap each GPS ping to the nearest road.** Pings are noisy by 5 to 10 m. A highway, its frontage road, and an overpass fall within that radius, so cars get assigned to the wrong road and phantom jams appear.
3. **Compute ETA from current speeds.** A driver 20 minutes upstream of a bottleneck will hit the traffic that exists in 20 minutes, not now.
4. **Serve tiles from an origin.** Millions of tile requests per second would melt any origin, yet tiles change rarely.

## 2. First-Principles Mechanics

### Entities

| Entity | Key fields |
|---|---|
| `RoadSegment` | segment_id, start_node, end_node, length_m, speed_limit, road_class |
| `MapTile` | z, x, y, format (raster or vector), storage_path, last_updated |
| `Place` | place_id, name, category, lat, lng, address, rating |
| `GPSPing` | user_id, lat, lng, speed, heading, accuracy, ts |

### Tiles

The world is a quadtree: at zoom z there are 4^z tiles, addressed by (z, x, y). Tiles are pre-rendered (vector `.pbf` or raster) for zoom 0 to 20 and stored in object storage. Because a tile is immutable until map data changes (about weekly, with urgent road-closure overrides propagating in minutes), it is ideal for CDN caching with a long TTL and versioned URLs. Search over places uses a geospatial index (geohash or H3 cells for proximity, R-tree for bounding boxes) in a search service; the design of that index, including cell sizing and boundary handling, is worked through in [Proximity Service](proximity-service.md). See [CDN](../../02-building-blocks/01-networking/05-cdn.md).

### Routing with Contraction Hierarchies

Long routes use highways, and local streets matter only near the endpoints. Contraction Hierarchies (CH) exploit this offline. Nodes are ranked by importance and "contracted" in order. When removing node B would break the shortest path A to C, a shortcut edge A to C with the combined weight is added. At query time, run a bidirectional Dijkstra in which each search only moves upward in rank. The two searches meet at high-ranked nodes, and the search space is orders of magnitude smaller than the full graph, typically milliseconds for continental routes.

The key architectural fact is that the graph **topology** is near-static while **weights** (traffic) change constantly. Shortcut structure is rebuilt when geometry changes. Custom or customizable variants (customizable CH, or multi-level Dijkstra) keep the topology-derived structure and re-weight it cheaply as traffic changes, which is how traffic fits in. The rejected alternatives are plain bidirectional Dijkstra and A* with landmarks, which are correct but too slow at this scale. The graph is partitioned along tile boundaries, with boundary nodes connecting partitions for long inter-region routes.

### Traffic from GPS: map match first, then aggregate

Raw pings go to Kafka (`gps-pings`). A **Hidden Markov Model map matcher** scores the whole sequence of pings: emission probability from distance to candidate segments, transition probability from network distance between consecutive candidates. An impossible teleport (frontage road to highway to frontage road in 10 s) scores very low, so the trajectory decides, not a single point. Matched pings are keyed by `segment_id` and aggregated in a sliding window (about 60 s) using the **median** speed, so a parked-but-pinging car or a GPS spike is absorbed rather than skewing the mean. Results are written to Redis (`segment_speeds:{id}`) with a TTL of about 5 minutes, after which routing falls back to the speed limit.

### ETA

Per-segment predicted speed must reflect the **time the user will reach that segment**, not now:

```text
ETA = sum over remaining segments of ( length_i / predicted_speed_i(t_arrival_i) )
predicted_speed = a * current_speed + b * historical_speed(day_of_week, hour) + c * incident_factor
```

ETA and route are coupled (the route determines arrival times, and arrival times determine the best route), so implementations iterate or use time-dependent edge weights. During navigation the server recomputes about every 30 s and pushes over WebSocket only when ETA moves by more than 2 minutes, because a jittering ETA reads as broken. Deviation (more than 50 m off the path for 5 s) triggers a reroute from the current position.

| Concern | Naive | Chosen design |
|---|---|---|
| Route query | Dijkstra over whole graph | CH, bidirectional upward search |
| Traffic | Nearest-road snap, mean | HMM sequence map matching, median window |
| ETA | Current speed | Predicted speed at arrival time + historical blend |
| Tiles | Origin | Immutable versioned tiles on CDN |
| Client updates | Push every recompute | Push when change exceeds threshold |

## 3. Worked Numerical / Trace Example

**GPS ingest.** Use 10M concurrent navigating users at peak (10% of the 100M daily sessions) pinging every 5 s.

- Pings: 10M / 5 = 2M pings/s. At about 80 B per ping, 2M x 80 B = 160 MB/s.
- If pings were sent every 1 s the peak would be 10M/s x 80 B = 800 MB/s, the upper bound to plan for during active navigation.
- Kafka: 100 partitions at 160 MB/s = 1.6 MB/s each, comfortable. Even 800 MB/s would be 8 MB/s per partition.

**Traffic state.** About 1B segments (2B directed edges, roughly 2 directions per road); about 5M are active in any 5-minute window. 5M x 100 B = 500 MB, so it fits one Redis node (replicated for HA).

**Tile traffic.** 10M concurrent users x 10 tiles/min / 60 = about 1.67M tile requests/s at peak. At 99.9% CDN hit rate the origin sees about 1.67K requests/s. Across 200 PoPs, each handles about 8.3K requests/s.

**Route computation.** 100M sessions x 5 routes (1 initial plus reroutes about every 5 minutes) / 86,400 = about 5,800 routes/s.

- Plain Dijkstra: about 90B operations, minutes per query.
- CH at roughly 1 ms per continental query: 5,800 x 1 ms = 5.8 core-seconds per second, so about 6 busy cores. With 3x peak headroom, redundancy, and per-region replicas, a modest fleet of multi-core servers suffices.

**Graph memory.** 1B nodes x 32 B + 2B edges x 64 B = 32 GB + 128 GB = 160 GB. This fits in RAM on a 256 GB server, and CH shortcuts add overhead, which is why partitioning by region is common.

**Trace: map matching and speed.** Pings at (37.401,-122.107), (37.402,-122.107), (37.403,-122.106), 5 s apart. The HMM assigns all three to segment S1234 (El Camino Real, northbound). Distance first to last is about 220 m over 2 x 5 = 10 s, so speed is 22 m/s, about 79 km/h. This sample goes into S1234's 60 s window, and the median is written to Redis.

## 4. Minimal Code / Config / Execution Pattern

```http
GET /api/v1/tiles/{z}/{x}/{y}.pbf
-> 200 <vector tile (protobuf)>   Cache-Control: public, max-age=86400

GET /api/v1/directions?origin=37.4,-122.1&dest=37.7,-122.4&mode=driving&depart_at=now
-> 200 { "routes": [{ "distance_m": 28400, "duration_s": 1860,
                       "eta": "2026-06-29T15:31:00Z",
                       "legs": [{ "steps": [{ "instruction": "Turn left on Market St", "distance_m": 400 }] }] }] }

GET /api/v1/places/search?q=coffee+shop&lat=37.4&lng=-122.1&radius=1000

POST /api/v1/gps/ping
{ "user_id": "u123", "lat": 37.4, "lng": -122.1, "speed_kmh": 42, "heading": 180, "ts": 1735689600 }
```

```sql
CREATE TABLE road_segments (
  segment_id  BIGINT PRIMARY KEY,
  start_node  BIGINT NOT NULL,
  end_node    BIGINT NOT NULL,
  length_m    INT NOT NULL,
  speed_limit SMALLINT NOT NULL,
  road_class  SMALLINT NOT NULL
);
CREATE INDEX idx_seg_start ON road_segments (start_node);

CREATE TABLE segment_speed_history (
  segment_id BIGINT NOT NULL,
  dow        SMALLINT NOT NULL,    -- 0..6
  hour       SMALLINT NOT NULL,    -- 0..23
  avg_speed  REAL NOT NULL,
  PRIMARY KEY (segment_id, dow, hour)
);
```

```python
import heapq
import statistics

def window_median(speeds_kmh):
    """Median absorbs parked cars and GPS spikes that would skew a mean."""
    return statistics.median(speeds_kmh) if speeds_kmh else None

def predicted_speed(current, historical, incident_factor, a=0.5, b=0.4, c=0.1):
    return a * current + b * historical + c * incident_factor

def dijkstra(graph, src, dst):
    """graph: {node: [(neighbor, seconds), ...]} -- the baseline CH replaces."""
    dist = {src: 0.0}
    pq = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == dst:
            return d
        if d > dist.get(u, float("inf")):
            continue
        for v, w in graph.get(u, []):
            nd = d + w
            if nd < dist.get(v, float("inf")):
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return None

g = {"A": [("B", 5), ("C", 10)], "B": [("C", 2)], "C": []}
assert dijkstra(g, "A", "C") == 7
assert window_median([40, 42, 41, 5, 43]) == 41
```

Redis layout for current speeds:

```text
HSET segment_speeds:S1234 speed 79 updated_at 1735689600
EXPIRE segment_speeds:S1234 300
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Phantom traffic jam | Slow speed on a clear highway | Ping assigned to frontage road | HMM sequence matching, heading and road-class features |
| Mean skewed by outliers | Wrong speeds on segment | Parked or stopped devices still pinging | Median, filter near-zero speed for non-signal segments, minimum sample count |
| Stale traffic | ETAs ignore a new jam | Window or TTL too long, Flink lag | Short windows, lag alarms, TTL fallback to speed limit |
| CH shortcuts outdated | Route ignores a new closure | Topology change not rebuilt | Closure overlay (penalty edge weights), fast partial rebuild, full rebuild on schedule |
| ETA jitter | ETA flips back and forth | Push on every recompute | Push only above a 2-minute delta, smoothing |
| Reroute storm | Everyone diverted to the same side road | Greedy shortest path for all users | Randomization, capacity-aware penalties |
| Tile cache stampede | Origin load after a map release | Mass invalidation | Versioned tile URLs, staged rollout, origin shield |
| Cross-region route gap | Failed long-distance routes | Partition boundary nodes missing | Boundary-node overlay graph |

**What breaks first in practice:** ping-to-segment assignment accuracy. The pipeline can scale horizontally, but a bad map match silently corrupts traffic everywhere. Next is the reroute herd effect, where a correct per-user route is collectively wrong.

## 6. Interview Angles

**[Easy] What is a map tile and how does zoom level change which tiles load?**
At zoom z the world has 4^z tiles addressed by (z, x, y). The client requests only the tiles intersecting its viewport at its zoom. Tiles are immutable per version and served from a CDN.
**Cross-questions to expect:** Vector vs raster tradeoffs? How do you update a tile when a road closes?
**Trap:** Forgetting that tiles are cacheable static assets. The origin should see almost no traffic.

**[Medium] How do you convert raw GPS pings into per-segment speeds?**
Map-match each device's trajectory with an HMM, then key by segment and aggregate with a windowed median in a stream processor, writing to Redis with a TTL and a speed-limit fallback.
**Cross-questions to expect:** Why median, not mean? How do you handle sparse segments with few pings? Privacy of location data?
**Trap:** Nearest-road snapping. It produces wrong-road assignments.

**[Hard] Explain Contraction Hierarchies and how traffic fits in.**
CH ranks nodes and adds shortcuts when contracting a node would change a shortest path. Queries run a bidirectional upward-only search that meets at high-ranked nodes. Topology is near-static so the expensive pre-processing amortizes. For live weights, use a customizable variant that keeps the contraction order and recomputes shortcut weights cheaply, plus overlays for closures. A full rebuild happens only on geometry changes.
**Cross-questions to expect:** Why not A* with landmarks? How do you do cross-partition routes? How do you support alternative routes?
**Trap:** Claiming CH works unchanged with per-minute traffic weights.

**[Hard] How would you predict ETA for a segment the user will not reach for 30 minutes?**
Use time-dependent edge weights that blend current speed with historical speed at the predicted arrival time (day of week by hour) plus an incident factor, typically via an ML model. Because the arrival time depends on the route, iterate or use time-dependent shortest paths. Gate client pushes on a change threshold.
**Cross-questions to expect:** How do you evaluate ETA accuracy? What about holidays or events?
**Trap:** Using current speeds for the whole route.

## 7. Takeaways & Connections

- Tiles are static, versioned, and CDN-served. Routing cost moves to offline pre-processing (CH) because topology is stable and weights are not.
- Traffic quality is gated by map matching (HMM over trajectories) and outlier-resistant aggregation (median).
- ETA means predicting speed at arrival time, and updates are pushed on thresholds to avoid jitter.
- Related: [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md), [CDN](../../02-building-blocks/01-networking/05-cdn.md), [Global Distribution](../../03-scaling/04-global-distribution.md).
- Practice next: [Proximity Service](proximity-service.md) (place search), [Ride Sharing](ride-sharing.md) (ETA and geospatial matching), [Distributed Message Queue](distributed-message-queue.md) (the `gps-pings` backbone), [Real-Time Gaming Leaderboard](realtime-gaming-leaderboard.md) and [Hotel Booking](hotel-booking.md) (geospatial proximity search).
- Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
