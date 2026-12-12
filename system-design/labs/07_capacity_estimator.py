"""Lab 07: back-of-envelope capacity estimator.

Turns product-level assumptions into infrastructure numbers:
  QPS      = DAU * requests_per_user_per_day / 86,400 (average), times a peak factor
  storage  = writes/day * payload * retention_days * replication
  bandwidth= QPS * payload (ingress from writes, egress from reads)
  cache    = hot fraction (default 20%, the 80/20 rule) of one day's read data
  servers  = ceil(peak QPS / per-server QPS), plus headroom
Numbers are estimates; the point is the order of magnitude and which resource
(QPS, storage, bandwidth) dominates.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

SECONDS_PER_DAY = 86_400


@dataclass
class Assumptions:
    name: str
    dau: float
    writes_per_user_per_day: float
    read_write_ratio: float          # reads per write
    write_payload_bytes: float
    read_payload_bytes: float | None = None   # defaults to write payload
    retention_days: float = 365
    replication: int = 3
    peak_factor: float = 2.0
    cache_hot_fraction: float = 0.2
    server_qps: float = 1000.0
    headroom: float = 0.3            # keep 30% spare capacity


@dataclass
class Estimate:
    avg_write_qps: float
    avg_read_qps: float
    peak_write_qps: float
    peak_read_qps: float
    storage_bytes: float
    ingress_bps: float               # peak, bits per second
    egress_bps: float
    cache_bytes: float
    servers: int


def estimate(a: Assumptions) -> Estimate:
    read_payload = a.read_payload_bytes or a.write_payload_bytes
    writes_day = a.dau * a.writes_per_user_per_day
    reads_day = writes_day * a.read_write_ratio
    avg_w, avg_r = writes_day / SECONDS_PER_DAY, reads_day / SECONDS_PER_DAY
    peak_w, peak_r = avg_w * a.peak_factor, avg_r * a.peak_factor
    storage = writes_day * a.write_payload_bytes * a.retention_days * a.replication
    cache = reads_day * read_payload * a.cache_hot_fraction
    servers = math.ceil((peak_w + peak_r) / (a.server_qps * (1 - a.headroom)))
    return Estimate(avg_w, avg_r, peak_w, peak_r, storage,
                    peak_w * a.write_payload_bytes * 8, peak_r * read_payload * 8, cache, servers)


def human_bytes(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if n < 1000:
            return f"{n:.1f} {unit}"
        n /= 1000
    return f"{n:.1f} EB"


def human_bps(n: float) -> str:
    for unit in ("bps", "Kbps", "Mbps", "Gbps", "Tbps"):
        if n < 1000:
            return f"{n:.1f} {unit}"
        n /= 1000
    return f"{n:.1f} Pbps"


def report(a: Assumptions) -> str:
    e = estimate(a)
    return "\n".join([
        f"== {a.name} ==",
        f"  DAU {a.dau:,.0f}, {a.writes_per_user_per_day} writes/user/day, read:write {a.read_write_ratio:g}:1, "
        f"payload {a.write_payload_bytes:g} B, retention {a.retention_days:g}d, x{a.replication} replicas",
        f"  write QPS  avg {e.avg_write_qps:,.0f}   peak {e.peak_write_qps:,.0f}",
        f"  read QPS   avg {e.avg_read_qps:,.0f}   peak {e.peak_read_qps:,.0f}",
        f"  storage    {human_bytes(e.storage_bytes)} (with replication)",
        f"  bandwidth  in {human_bps(e.ingress_bps)}   out {human_bps(e.egress_bps)} (peak)",
        f"  cache      {human_bytes(e.cache_bytes)} ({a.cache_hot_fraction:.0%} of a day's reads)",
        f"  servers    {e.servers} at {a.server_qps:g} QPS each, {a.headroom:.0%} headroom",
    ])


URL_SHORTENER = Assumptions(
    name="URL shortener", dau=100e6, writes_per_user_per_day=0.1, read_write_ratio=100,
    write_payload_bytes=500, retention_days=5 * 365, replication=3, peak_factor=3, server_qps=5000)

CHAT_APP = Assumptions(
    name="Chat app", dau=50e6, writes_per_user_per_day=40, read_write_ratio=2,
    write_payload_bytes=200, retention_days=365, replication=3, peak_factor=3, server_qps=2000)


if __name__ == "__main__":
    print(report(URL_SHORTENER))
    print()
    print(report(CHAT_APP))
