---
module: "System Design / HLD Problems"
topic: "Design a Proximity Service (Yelp / Nearby)"
subtopic: "Geohash, quadtree, S2 cells, read-heavy scaling, business data store"
prerequisites: ["../../02-building-blocks/03-data-partitioning/01-sharding.md", "../../02-building-blocks/02-performance/01-caching-layer.md"]
difficulty: "advanced"
tags: ["hld", "proximity", "yelp", "geohash", "quadtree", "s2", "geospatial", "read-heavy"]
status: "unread"
---

# Design a Proximity Service (Yelp / Nearby)

```mermaid
flowchart LR
    C["Client (lat, lng, radius)"] --> LB["Load balancer"]
    LB --> LS["Location service (read, stateless)"]
    LB --> BS["Business service (CRUD)"]
    LS --> GC["Geo index cache (Redis / in-memory)"]
    LS --> RR["Read replicas (geo index table)"]
    BS --> PRI["Primary DB (business table)"]
    PRI -->|"replicate"| RR
    PRI -->|"nightly rebuild"| GC
    LS --> BC["Business detail cache"]
    BC --> RR
```

## 1. The Problem & Intuition

The sharding lesson in [data partitioning](../../02-building-blocks/03-data-partitioning/01-sharding.md) splits data by a one-dimensional key. Location is two-dimensional, and a query like "restaurants within 2 km" cannot be answered by a B-tree on latitude and longitude: an index on `lat` returns a horizontal band around the whole planet, and intersecting it with a `lng` band is a scan of millions of rows. The core idea of every geospatial index is to map two dimensions onto one so that nearby places get nearby keys.

**Requirements.** Given a location and radius (0.5, 1, 2, 5, 20 km), return businesses ordered by distance or rating. Owners add, edit and remove businesses; changes may take until the next day to appear in search (this relaxed consistency is what makes the design simple). Scale: 200M businesses, 100M DAU, each making 5 searches per day, reads dominate (500M searches/day) while business updates are about 1M/day.

Why it is interesting: choosing among geohash, quadtree and S2, handling density skew (Manhattan versus Montana), cell-boundary problems, and scaling a read-heavy service with small data (200M x 1 KB = 200 GB fits on a few machines).

## 2. First-Principles Mechanics

### API and data model

```
GET /v1/search/nearby?lat=37.77&lng=-122.42&radius=2000&category=cafe&page_token=...
GET /v1/businesses/{id}
POST /v1/businesses     PUT /v1/businesses/{id}     DELETE /v1/businesses/{id}
```
The `business` table holds id, name, address, lat, lng, category, rating, hours. The geo index maps `cell_id -> business_id` rows, with a composite primary key `(cell_id, business_id)` so one range scan returns a cell.

### Index options

| Approach | Idea | Strengths | Weaknesses |
|---|---|---|---|
| Two-column SQL index | `lat` and `lng` B-trees | Trivial | Intersects huge ranges; unusable at scale |
| Geohash | Interleave lat/lng bisection bits into base-32 string; prefix = enclosing cell | Simple, works in any KV or SQL store with prefix queries | Cells have fixed size per level; boundary discontinuities; shape distorts near poles |
| Quadtree | In-memory tree; split a node into 4 when it holds more than N (say 100) businesses | Adapts to density; supports k-nearest | In-memory, rebuild on restart, harder to shard |
| S2 / H3 | Sphere divided into hierarchical cells via space-filling curve (Hilbert for S2, hex for H3) | Uniform cells, proper covering of a circle with a few cells at mixed levels | More complex library |

**Geohash mechanics.** Each extra character multiplies the precision by 32 (5 bits: alternating longitude and latitude bits). Lengths: 4 chars about 39 km x 20 km cell, 5 chars about 4.9 km x 4.9 km, 6 chars about 1.2 km x 0.6 km. For a 2 km radius use 5 chars. Neighbor problem: two points a meter apart can have entirely different prefixes at a cell boundary, and a point's own cell may not cover the radius. So always query the cell and its 8 neighbors, then filter by true distance (haversine) and sort.

**Quadtree.** Root covers the world. Insert a business: descend to the leaf; if it exceeds 100 businesses, split into four children. Dense areas get deep trees, empty ones stay shallow. 200M businesses with a leaf cap of 100 yields about 2M leaves (about 2.7M nodes with internal nodes); at 100 bytes/node plus business ids (8 bytes x 200M = 1.6 GB) the whole structure is under 2 GB and fits in memory. Search: descend to the leaf for the point, then collect neighbors until you have enough results; the hard part is neighbor traversal, usually solved with sibling pointers or by re-querying from the root.

**S2.** Covers the query disc with a "region coverer" yielding up to about 8 cells at varying levels; each cell is a range of 64-bit ids on the Hilbert curve, so a range scan per cell in a sorted store (Spanner, Bigtable, a sorted SQL index) returns the candidates. Better fit than geohash for circular queries, and used by Google, MongoDB 2dsphere, Uber (H3 is the hexagonal alternative).

### Architecture

Two services, because they have opposite characteristics. The **business service** handles CRUD at about 12 writes/s on a primary with replicas. The **location service** is read-only at tens of thousands of QPS and stateless. The geo index is built from the business table, cached in memory on location servers (the whole index is a few GB), and refreshed by a nightly job or a change feed; the stale-by-up-to-a-day requirement makes the simple rebuild acceptable. Business detail is fetched by id from a cache in front of replicas. Geo-index data is small enough to replicate in full to every region; no sharding by geography is needed, though sharding by geohash prefix is the escape hatch if data grows.

### Density, radius and paging

If the 5-char cell and neighbors return too few results, widen: query the 4-char parent. If the cell returns thousands (Manhattan), subdivide to 6 or 7 chars or switch to the quadtree. Return a page of 20, ranked by a blend of distance and rating, with cursor tokens derived from the last distance and id.

## 3. Worked Numerical / Trace Example

**QPS.** 100M DAU x 5 searches = 500M/day / 86,400 = 5.8k QPS average, peak 3x = about 17k QPS. Business detail fetches follow about 3 per search: 52k QPS peak, mostly cache hits.

**Storage.** Business rows: 200M x 1 KB = 200 GB. Geo index rows (cell, business id): 200M x 16 B = 3.2 GB, or with several precision levels (4, 5, 6 chars) about 10 GB. Both fit one machine's RAM tier; replicate 3 to 5 ways for QPS and availability, with the 200 GB table on SSD.

**Cell math.** Search "cafes within 2 km of (37.7749, -122.4194)". Geohash at 5 chars is `9q8yy`, a cell about 4.9 km square. A 2 km radius around a point near the cell edge can spill into up to 3 neighbors, so fetch 9 cells, 9 index reads. If density is 100 cafes per cell, 900 candidates; filter by haversine to those under 2 km: the circle covers pi * 2^2 = 12.6 km^2 of the 9 x 24 = 216 km^2 fetched, about 6%, so roughly 50 survive if density is uniform. Sort, return top 20.

**Latency.** 9 parallel cache lookups 2 ms, 900 haversine computations under 1 ms, hydrate 20 businesses from cache 3 ms, total about 10 ms server side.

## 4. Minimal Code / Config / Execution Pattern

```python
import math

BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"

def geohash_encode(lat, lng, precision=5):
    lat_rng, lng_rng = [-90.0, 90.0], [-180.0, 180.0]
    bits, bit_count, ch, even, out = 0, 0, 0, True, []
    while len(out) < precision:
        rng, val = (lng_rng, lng) if even else (lat_rng, lat)
        mid = (rng[0] + rng[1]) / 2
        if val >= mid:
            ch = (ch << 1) | 1
            rng[0] = mid
        else:
            ch = ch << 1
            rng[1] = mid
        even = not even
        bit_count += 1
        if bit_count == 5:
            out.append(BASE32[ch])
            ch, bit_count = 0, 0
    return "".join(out)

def haversine_m(lat1, lng1, lat2, lng2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))

def search(index, lat, lng, radius_m, cells):
    """index: dict cell -> list of (id, lat, lng). cells: the query cell plus neighbors."""
    hits = []
    for c in cells:
        for bid, blat, blng in index.get(c, []):
            d = haversine_m(lat, lng, blat, blng)
            if d <= radius_m:
                hits.append((d, bid))
    return sorted(hits)

print(geohash_encode(37.7749, -122.4194, 5))
```

```sql
CREATE TABLE geo_index (
  cell_id      VARCHAR(12) NOT NULL,
  business_id  BIGINT      NOT NULL,
  PRIMARY KEY (cell_id, business_id)
);
-- query: one lookup per cell
SELECT business_id FROM geo_index WHERE cell_id IN (:c0, :c1, :c2, :c3, :c4, :c5, :c6, :c7, :c8);  -- query cell plus 8 neighbors
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Boundary misses | Obvious nearby place absent | Query only the point's own cell | Always query the 8 neighbors, filter by true distance |
| Hot dense cells | Slow queries in city centers | Thousands of businesses per cell | Higher precision for dense regions, quadtree, per-cell result cap with ranking |
| Sparse regions | Empty results in rural queries | Precision too fine | Fallback to parent cell, expand radius |
| Stale index | New business invisible for a day | Nightly rebuild | Acceptable by requirement; add a small "recent" overlay if not |
| Cache cold start | Latency spike after deploy | In-memory index rebuilt | Load from snapshot, warm before readiness |
| Moving objects | Index churn | Using this design for drivers | Different design (ride-sharing) with in-memory cell updates |
| Polar and date line | Wrong neighbors | Geohash edge cases | S2 or H3 |

What breaks first is density skew: a uniform-grid design that works for the average city collapses in the three most dense blocks of the busiest market.

## 6. Interview Angles

**[Easy] Why not index latitude and longitude with a normal B-tree?**
Each column index yields a band spanning the globe; combining two bands means intersecting large sets. A one-dimensional key where nearby points share a prefix (geohash, S2) turns the query into a few range scans. Cross-questions to expect: composite index `(lat, lng)`. Trap: saying a composite index fixes it; it only helps the leading column's range.

**[Medium] Compare geohash, quadtree and S2.**
Geohash: easy, string prefixes work in any store, but fixed cell size and boundary effects, so query 9 cells. Quadtree: adapts to density, great for k-nearest, but in-memory and stateful; fine at 2 GB. S2/H3: uniform cells, accurate circle covering with mixed levels, best for production at scale and in sorted stores. I'd pick geohash or S2 on a replicated store because data is small and read-only. Cross-questions to expect: sharding if data grows 100x. Trap: ignoring the neighbor-cell problem.

**[Hard] Handle a dense area like Manhattan, and moving the design from 200M businesses to include live drivers.**
Dense: adaptive resolution, quadtree-style splitting past 100 per leaf or geohash at 7 chars in hot prefixes, with ranking inside the cell and a result cap. Live drivers change this to a write-heavy problem: 1M location updates/s means the index is in-memory and sharded by cell with updates applied in place, with TTL on entries, not a nightly rebuild. See [ride sharing](ride-sharing.md). Cross-questions to expect: shard rebalancing, cross-shard queries near boundaries. Trap: reusing the read-optimized, daily rebuilt index for moving objects.

## 7. Takeaways & Connections

- Map two dimensions to one with a space-filling key; query the cell plus neighbors and filter by exact distance.
- The data is small; replicate rather than shard, and cache in memory.
- Relaxed freshness (nightly rebuild) is a requirement that simplifies the design; confirm it in the interview.
- Handle skew with adaptive cells.

Related: [sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [caching layer](../../02-building-blocks/02-performance/01-caching-layer.md), [ride sharing](ride-sharing.md), [Google Maps](google-maps.md), [typeahead search](../02-medium/typeahead-search.md).
