---
module: "System Design / Scaling"
topic: "Global Distribution"
subtopic: "Geo-routing, active-passive vs active-active, multi-region writes, conflict resolution, RPO/RTO, data sovereignty, split-brain"
prerequisites: ["03-database-scaling.md", "../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md"]
difficulty: "advanced"
tags: ["multi-region", "active-active", "crdt", "rpo-rto", "geo-routing", "data-sovereignty"]
status: "unread"
---

# Global Distribution

```mermaid
flowchart TD
    U1["User in Paris"] -->|"Geo / latency DNS"| EU["eu-west-1 (Ireland)"]
    U2["User in California"] -->|"Geo / latency DNS"| US["us-east-1 (Virginia)"]
    U3["User in Tokyo"] -->|"Geo / latency DNS"| AP["ap-northeast-1 (Tokyo)"]
    EU <-->|"async replication"| US
    US <-->|"async replication"| AP
    EU <-->|"async replication"| AP
```

## 1. The Problem & Intuition

If every server is in Virginia, a user in Tokyo pays roughly 150 ms of round trip before any work happens, and a regional outage takes the whole business offline. The fix is obvious (run in several regions) and the difficulty is equally clear: you now have several copies of the data, and the speed of light prevents them from agreeing instantly. Global distribution solves latency and disaster recovery, and sometimes law: GDPR requires European citizens' data to remain stored in Europe, so a German signup against a Virginia-only database is a legal problem, not a performance one.

Reads are easy to distribute; **writes are the hard part**. The design question is how multiple regions accept writes without corrupting each other, and what you can honestly promise about data loss and recovery time.

## 2. First-Principles Mechanics

### Geo-routing

A geo-routing or latency-based DNS (AWS Route 53) returns the IP of the nearest healthy region based on the requester's location: Paris goes to Ireland, California to Virginia. Failover is the same mechanism with health checks, bounded by DNS TTL.

**Anycast** is the alternative: several regions announce the same IP via BGP and the network delivers each packet to the topologically nearest one (Cloudflare, Google's global load balancer, AWS Global Accelerator). It avoids DNS's two weaknesses, the resolver-location guess (a user on 8.8.8.8 is placed by the resolver's address, not their own, unless EDNS Client Subnet is sent) and TTL-bound failover: withdrawing the BGP route moves traffic in seconds. The catch is that a route change mid-connection can send later packets of a long-lived TCP flow to a different site, so anycast suits short requests and edge termination (CDN, DNS, TLS) better than sticky sessions. In practice you terminate at an anycast edge, then forward to a region over the provider's backbone.

### Active-passive vs active-active

| | Active-passive | Active-active |
|---|---|---|
| Traffic | One region serves; standby replicates | All regions serve local users |
| Failover | DNS flip plus promotion (minutes) | Traffic shifts to survivors (near zero) |
| Latency for remote users | Still high | Low |
| Cost | Standby idle most of the time | Capacity used, but headroom needed for failover |
| Hard part | Standby never load-tested; cold-start risk | Multi-region write conflicts |

Active-passive is simple because only one region writes. Active-active gives local latency and continuously proves the failover path, but demands a conflict strategy.

### Multi-region write strategies

Synchronous strong consistency across continents costs one cross-region round trip, roughly 100 to 300 ms, per write. So you choose:

| Strategy | How writes work | Consistency | Use when |
|---|---|---|---|
| Single global primary + regional read replicas | All writes to one region | Strong, but distant writers pay latency | Read-heavy, latency-tolerant writes |
| Home-region partitioning | Each user/tenant writes in their home region | Strong per entity, no cross-region conflict | Data partitions by user or region; also satisfies sovereignty |
| Multi-primary + conflict resolution | Any region accepts writes, reconcile asynchronously | Eventual | Truly global mutable state (carts, collaborative docs) |
| Synchronous quorum (Spanner) | Paxos commit over at least 3 regions | Strong (external consistency via TrueTime) | Willing to pay latency for global strong consistency |

The senior line: partition writes by home region whenever you can; it avoids conflict resolution entirely. Only reach for multi-primary when data is genuinely globally mutable. For sovereignty, configure records so EU data is pinned to Frankfurt shards and never replicates to the US.

### Data residency in the design

Residency is a constraint on the replication graph, not a feature bolted on later. Tag each record with a home region at write time (the `users` table below), keep a small global directory that maps `user_id` to home region and contains no personal data, and make replication, backups, search indexes, logs and analytics exports all respect the tag. The leaks that audits find are usually secondary: a global Elasticsearch cluster, cross-region backups, or a data warehouse fed from every region. Access from another region (a US support agent opening an EU profile) is either proxied to the home region on demand or denied; it is not served from a replica. The cost is that cross-region features (global search, a user who travels) take an extra hop to the home region, and a regional outage affects that region's users with no failover target allowed outside the boundary, so residency usually means at least two zones inside the legal area.

### Conflict resolution

- **Last-write-wins (LWW):** highest timestamp wins. Simple, but silently loses data and depends on bounded clock skew.
- **Version vectors:** detect true concurrency and surface siblings for application merge (Dynamo-style). No loss, more complexity.
- **CRDTs:** data types (counters, sets, maps) whose merge is commutative, associative and idempotent, so replicas converge without coordination. Right for collaborative editing, counters, carts. Consistency background: [consistency and conflicts](../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md).

### Replication topology

Leader-follower (one global leader) is simple but the leader is a write bottleneck and failover point. Multi-leader needs conflict resolution, and topology (all-to-all, ring, star) affects propagation delay and blast radius; all-to-all can deliver writes out of causal order unless version vectors track causality. Cross-region replication is nearly always asynchronous, so failover can lose recent writes.

### RPO and RTO

- **RPO (recovery point objective):** how much data you can lose. Async replication gives RPO equal to replication lag; synchronous gives about 0 at the cost of write latency.
- **RTO (recovery time objective):** time to restore service. Active-passive with manual failover takes minutes (detection, DNS TTL, promotion); active-active is near zero.

### Split-brain

If a partition makes each region think the other is dead, multi-primary can accept conflicting writes on both sides. Mitigate with a majority quorum or witness region, fencing, or accepting reconciliation via CRDTs. This is CAP made concrete: during a partition you stop accepting writes on the minority (CP) or accept and reconcile (AP). Consensus details: [consensus algorithms](../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md).

## 3. Worked Numerical / Trace Example

**Speed-of-light floor.** Light in fiber travels about 200,000 km/s. New York to Tokyo is about 10,850 km.

```text
one-way  >= 10,850 / 200,000 = 54 ms
RTT      >= 108 ms  (real-world routing: ~150-180 ms)
```

A synchronous write that needs Tokyo's ack from Virginia therefore costs at least about 108 ms, regardless of engineering. A Paxos commit across 3 regions needs 2 of 3, so latency is the RTT to the nearest other region.

**RPO / RTO.** Async replication lag 2 s, write rate 5,000 writes/s:

```text
potential loss = 2 s x 5,000 = 10,000 writes  (RPO = 2 s)
RTO (active-passive) = detect 30 s + DNS TTL 60 s + promote 60 s = 150 s (2.5 min)
```

**LWW data loss trace.**

```text
t=100.000  Tokyo writes avatar=A   (Tokyo clock)
t=100.001  Virginia writes avatar=B (Virginia clock runs 5 ms slow, stamps 99.996)
merge: LWW compares 100.000 vs 99.996 -> A wins, B silently lost though written later
```

Skewed clocks make LWW pick the wrong winner; CRDT or version vectors avoid this.

**G-counter CRDT merge.** Region A has `{A:5, B:2}`, region B has `{A:4, B:7}`. Merge is element-wise max `{A:5, B:7}`, value 12, identical on both sides regardless of order.

## 4. Minimal Code / Config / Execution Pattern

```hcl
# Route 53 latency-based routing with health checks
resource "aws_route53_record" "eu" {
  zone_id         = var.zone_id
  name            = "api.example.com"
  type            = "A"
  set_identifier  = "eu-west-1"
  latency_routing_policy { region = "eu-west-1" }
  health_check_id = aws_route53_health_check.eu.id
  ttl             = 60
  records         = [var.eu_ip]
}
```

```python
class GCounter:
    """Grow-only counter CRDT: per-region slots, merge = element-wise max."""
    def __init__(self, region):
        self.region, self.slots = region, {}

    def incr(self, n=1):
        self.slots[self.region] = self.slots.get(self.region, 0) + n

    def value(self):
        return sum(self.slots.values())

    def merge(self, other):
        for r, v in other.slots.items():
            self.slots[r] = max(self.slots.get(r, 0), v)

def lww_merge(a, b):
    """Last-write-wins on (timestamp, region) tuples; lossy and clock-dependent."""
    return a if (a["ts"], a["region"]) >= (b["ts"], b["region"]) else b
```

```sql
-- Home-region pinning for sovereignty
CREATE TABLE users (
  user_id     BIGINT,
  home_region TEXT NOT NULL CHECK (home_region IN ('eu','us','ap')),
  profile     JSONB,
  PRIMARY KEY (home_region, user_id)
);
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Data loss on failover | Recent writes missing in the promoted region | Async replication lag (RPO) | Semi-sync for critical data, accept RPO explicitly, or synchronous quorum |
| Lost update on concurrent writes | One region's change vanishes | LWW with skewed clocks | Version vectors, CRDTs, or home-region writes |
| Split-brain | Divergent data in both regions | Partition with multi-primary | Quorum/witness region, fencing, reconcile |
| Cold standby fails | Failover errors or overload | Standby never load-tested | Game days; active-active; capacity headroom |
| Slow failover | Minutes of downtime | Long DNS TTL, manual promotion | Short TTL, health-checked automation |
| Sovereignty violation | Regulated data replicated out of region | Global replication of all rows | Home-region pinning, per-region shards |
| Out-of-order delivery | Reply visible before its cause | All-to-all multi-leader | Causal tracking with version vectors |

**What breaks first in practice:** failover rehearsal and conflict handling. Teams discover that the standby cannot take full load, the DNS TTL makes recovery slower than the RTO they promised, or LWW quietly dropped writes. Multi-region designs fail in the data layer, not the routing layer.

## 6. Interview Angles

**[Easy] Active-active vs active-passive?**
Active-passive serves from one region while the standby replicates and waits for disaster; active-active serves local users from every region, giving lower latency and instant failover but requiring write-conflict handling.
**Cross-questions to expect:** Which has better RTO? Which costs more? What does the standby cost when idle?
**Trap:** Assuming active-passive standbys will work untested.

**[Medium] How do you route a London user to the European region?**
Geo-routing or latency-based DNS (Route 53) maps the resolver's location to the nearest healthy region, with health checks for failover; TTL bounds how fast clients move.
**Cross-questions to expect:** Anycast vs DNS? What if the resolver's location differs from the user's? How does a CDN fit?
**Trap:** Ignoring DNS caching delaying failover. Anycast answers the cross-question: BGP withdrawal moves traffic in seconds, at the cost of mid-flow route flips for long TCP connections.

**[Hard] Two regions write the same key concurrently. How do you resolve it?**
LWW (lossy, clock-dependent), version vectors (detect and merge in the app), or CRDTs (automatic convergence, no loss). Better: partition writes by home region so the conflict never happens.
**Cross-questions to expect:** When is LWW acceptable? How do you pick between CRDT types? How do you handle deletes in a CRDT set?
**Trap:** Choosing LWW without acknowledging silent data loss.

**[Hard] What RPO can you promise with async cross-region replication?**
RPO equals the replication lag, seconds of data. For RPO near 0 you need synchronous quorum (Spanner-style) and must accept 100 to 300 ms cross-region write latency.
**Cross-questions to expect:** How do you measure lag? Why not make every region strongly consistent? What does semi-sync buy?
**Trap:** Claiming zero data loss with async replication.

**[Hard] The network partitions your active-active regions. What happens?**
Split-brain risk. CP: stop writes on the minority side using a quorum or witness region. AP: accept both sides and reconcile with CRDTs or version vectors. Decide per workload.
**Cross-questions to expect:** Which workloads tolerate AP? How do you fence the old leader? What reconciliation UX is needed?
**Trap:** Saying "CAP lets us have all three".

## 7. Takeaways & Connections

- Multi-region reads are easy; multi-region writes are the design problem, bounded by the speed of light.
- Prefer home-region write partitioning; it removes conflicts and satisfies data sovereignty.
- Resolve true conflicts with CRDTs or version vectors; LWW loses data.
- State RPO and RTO explicitly; active-active proves failover continuously.
- Capacity for a multi-region fleet (N+1 regions, failover headroom): [capacity estimator lab](../labs/07_capacity_estimator.py). CRDT and vector-clock code: [lab 08](../labs/08_crdt_and_vector_clocks.py).
- Related: [consistency and conflicts](../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md), [consensus algorithms](../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [database scaling](03-database-scaling.md), [CDN](../02-building-blocks/01-networking/05-cdn.md), [replication](../02-building-blocks/03-data-partitioning/02-replication.md).
- Used in [Twitter / News Feed](../05-hld-problems/02-medium/twitter-news-feed.md), [CDN design](../05-hld-problems/03-hard/cdn-design.md), [Google Maps](../05-hld-problems/03-hard/google-maps.md), [Ride-Sharing](../05-hld-problems/03-hard/ride-sharing.md).
