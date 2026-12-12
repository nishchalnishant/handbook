"""Fast checks for every lab. Run: python3 -m pytest system-design/labs/tests -q"""
import importlib.util
import math
import pathlib
import random
import sys

import pytest

LABS = pathlib.Path(__file__).resolve().parent.parent
if str(LABS) not in sys.path:
    sys.path.insert(0, str(LABS))


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, LABS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ch = load("01_consistent_hashing")
rl = load("02_rate_limiters")
cp = load("03_cache_policies_and_stampede")
qt = load("04_queueing_tail_latency")
ps = load("05_probabilistic_structures")
raft = load("06_raft_leader_election")
cap = load("07_capacity_estimator")
crdt = load("08_crdt_and_vector_clocks")
ids = load("09_id_generation")


# ---- 01 ----
def test_ring_moves_about_one_over_n_and_modulo_moves_most():
    assert ch.modulo_move_fraction(5000, 10) > 0.8
    f = ch.ring_move_fraction(5000, 10, 200)
    assert 0.05 < f < 0.15


def test_ring_remove_only_moves_removed_nodes_keys():
    names = [f"n{i}" for i in range(5)]
    ring = ch.HashRing(names, 50)
    ks = ch.keys(2000)
    before = {k: ring.get(k) for k in ks}
    ring.remove("n0")
    for k in ks:
        if before[k] != "n0":
            assert ring.get(k) == before[k]


def test_more_vnodes_smoother_load():
    names = [f"n{i}" for i in range(10)]
    ks = ch.keys(5000)

    def cv(v: int) -> float:
        ring = ch.HashRing(names, v)
        return ch.load_stddev({k: ring.get(k) for k in ks}, names)

    assert cv(1000) < cv(10) < cv(1)


def test_rendezvous_and_jump_minimal_movement():
    names = [f"n{i}" for i in range(10)]
    ks = ch.keys(4000)
    a = {k: ch.rendezvous(k, names) for k in ks}
    b = {k: ch.rendezvous(k, names + ["new"]) for k in ks}
    assert 0.05 < ch.moved_fraction(a, b) < 0.14
    ja = {k: ch.jump_hash(ch.h64(k), 10) for k in ks}
    jb = {k: ch.jump_hash(ch.h64(k), 11) for k in ks}
    assert 0.05 < ch.moved_fraction(ja, jb) < 0.14
    assert all(jb[k] == 10 or jb[k] == ja[k] for k in ks)  # keys only move to the new bucket


def test_bounded_load_caps_max():
    loads = ch.bounded_load_assign(4000, 10, 1, 1.25)
    assert max(loads.values()) <= math.ceil(1.25 * 400)
    assert sum(loads.values()) == 4000


# ---- 02 ----
def test_fixed_window_boundary_burst():
    out = rl.boundary_burst(10, 1.0)
    assert out["fixed_window"] == 20
    for name in ("sliding_log", "token_bucket", "leaky_bucket"):
        assert out[name] == 10
    assert out["sliding_counter"] <= 11


def test_token_bucket_refill():
    c = rl.Clock()
    tb = rl.TokenBucket(rate=2, capacity=4, clock=c)
    assert sum(tb.allow() for _ in range(6)) == 4
    c.advance(1.5)
    assert sum(tb.allow() for _ in range(6)) == 3


def test_leaky_bucket_drains():
    c = rl.Clock()
    lb = rl.LeakyBucket(rate=1, capacity=3, clock=c)
    assert [lb.allow() for _ in range(4)] == [True, True, True, False]
    c.advance(2)
    assert lb.allow() and lb.allow() and not lb.allow()


def test_sliding_log_exact_window():
    c = rl.Clock()
    s = rl.SlidingWindowLog(2, 1.0, c)
    assert s.allow() and s.allow() and not s.allow()
    c.advance(1.0)
    assert s.allow()


# ---- 03 ----
def test_lru_evicts_least_recent():
    c = cp.LRUCache(2)
    c.put("a", 1); c.put("b", 2); c.get("a"); c.put("c", 3)
    assert c.get("b") is None and c.get("a") == 1


def test_lfu_evicts_least_frequent():
    c = cp.LFUCache(2)
    c.put("a", 1); c.put("b", 2); c.get("a"); c.get("a"); c.put("c", 3)
    assert c.get("b") is None and c.get("a") == 1 and c.get("c") == 3


def test_ttl_expiry_and_jitter():
    t = [0.0]
    c = cp.TTLCache(10, lambda: t[0])
    c.put("k", 1)
    assert c.get("k") == 1
    t[0] = 10.0
    assert c.get("k") is None
    assert cp.ttl_expiry_spread(500, 60, 0.2) > cp.ttl_expiry_spread(500, 60, 0.0) == 1


def test_zipf_hit_rate_grows_with_capacity():
    work = cp.zipf_keys(2000, 20000, 1.1, random.Random(1))
    small, big = cp.hit_rate(cp.LRUCache(50), work), cp.hit_rate(cp.LRUCache(500), work)
    assert big > small > 0.2


def test_stampede_mitigation_reduces_origin_hits():
    assert cp.stampede_burst("naive") > 100 and cp.stampede_burst("single_flight") == 1
    naive = cp.simulate_stampede("naive", seed=3)
    sf = cp.simulate_stampede("single_flight", seed=3)
    xf = cp.simulate_stampede("xfetch", seed=3)
    assert sf < naive and xf < naive


# ---- 04 ----
def test_mm1_formula_matches_simulation():
    lam, mu = 7.0, 10.0
    r = qt.simulate_queue(lam, mu, 1, 60000, seed=2)
    assert sum(r) / len(r) == pytest.approx(qt.mm1_mean_time(lam, mu), rel=0.1)
    assert qt.percentile(r, 0.99) == pytest.approx(qt.mm1_quantile(lam, mu, 0.99), rel=0.15)


def test_erlang_c_properties_and_simulation():
    assert qt.erlang_c(1, 0.5) == pytest.approx(0.5)      # M/M/1: P(wait) = rho
    lam, mu, c = 16.0, 10.0, 2
    r = qt.simulate_queue(lam, mu, c, 60000, seed=4)
    sim_wait = sum(r) / len(r) - 1 / mu
    assert sim_wait == pytest.approx(qt.mmc_mean_wait(lam, mu, c), rel=0.15)


def test_tail_grows_with_utilization():
    lo = qt.percentile(qt.simulate_queue(5, 10, 1, 20000, seed=1), 0.99)
    hi = qt.percentile(qt.simulate_queue(9, 10, 1, 20000, seed=1), 0.99)
    assert hi > 3 * lo


def test_fanout_formula_and_hedging():
    assert qt.fanout_slow_prob(0.01, 100) == pytest.approx(1 - 0.99 ** 100)
    plain = qt.percentile(qt.simulate_fanout(20, 2000, seed=1), 0.99)
    hedged = qt.percentile(qt.simulate_fanout(20, 2000, seed=1, hedge_after=30), 0.99)
    assert hedged < plain / 2


# ---- 05 ----
def test_bloom_no_false_negatives_and_fpr_close():
    bf = ps.BloomFilter(2000, 0.01)
    for i in range(2000):
        bf.add(f"a{i}")
    assert all(f"a{i}" in bf for i in range(2000))
    meas, theo = ps.measure_bloom_fpr(2000, 0.01, probes=10000)
    assert meas < 0.02 and abs(meas - theo) < 0.006


def test_bloom_optimal_formulas():
    m, k = ps.bloom_optimal(1000, 0.01)
    assert (m, k) == (9586, 7)


def test_count_min_never_undercounts_and_finds_heavy_hitters():
    rng = random.Random(0)
    cms = ps.CountMinSketch(0.005, 0.01)
    cms.top_k = 3
    truth: dict[str, int] = {}
    for x in rng.choices(range(500), weights=[1 / (i + 1) for i in range(500)], k=10000):
        s = f"i{x}"
        truth[s] = truth.get(s, 0) + 1
        cms.add(s)
    assert all(cms.estimate(k) >= v for k, v in truth.items())
    assert {k for k, _ in cms.heavy_hitters()} == {"i0", "i1", "i2"}


def test_hll_error_within_bounds():
    h = ps.HyperLogLog(10)
    for i in range(20000):
        h.add(f"u{i}")
    assert abs(h.count() - 20000) / 20000 < 3 * h.std_error()


# ---- 06 ----
def test_raft_elects_single_leader_and_commits():
    c = raft.Cluster(5, seed=7)
    ld = c.run_until_leader()
    assert ld is not None and len(c.leaders()) == 1
    for cmd in ("a", "b"):
        c.propose(cmd)
    c.run(30)
    assert ld.commit == 2
    assert all(n.log[:2] == ld.log[:2] for n in c.nodes)


def test_raft_leader_crash_reelection_preserves_log():
    c = raft.Cluster(5, seed=7)
    old = c.run_until_leader()
    c.propose("a"); c.run(30)
    c.crash(old.id)
    new = c.run_until_leader()
    assert new.id != old.id and new.term > old.term
    assert new.log[0][1] == "a"
    c.propose("b"); c.run(30)
    assert new.commit == 2


def test_raft_minority_partition_cannot_commit():
    c = raft.Cluster(5, seed=3)
    ld = c.run_until_leader()
    others = [i for i in range(5) if i != ld.id]
    c.partition({ld.id, others[0]}, set(others[1:]))
    c.propose("lost", ld)
    c.run(150)
    assert ld.commit == 0
    maj = [n for n in c.leaders() if n.id in others[1:]]
    assert maj
    c.propose("kept", maj[0]); c.run(40)
    assert maj[0].commit >= 1
    c.heal(); c.run(100)
    final = c.leader()
    assert all(n.log == final.log for n in c.nodes if n.alive)
    assert "lost" not in [e[1] for e in final.log]


def test_raft_deterministic_with_seed():
    a, b = raft.Cluster(5, seed=11), raft.Cluster(5, seed=11)
    assert a.run_until_leader().id == b.run_until_leader().id and a.now == b.now


# ---- 07 ----
def test_capacity_math():
    # 1e6 users * 0.0864 writes/day = 86,400 writes/day = 1 write/s
    a = cap.Assumptions("t", dau=1e6, writes_per_user_per_day=0.0864,
                        read_write_ratio=10, write_payload_bytes=1000, retention_days=10,
                        replication=2, peak_factor=2, server_qps=100, headroom=0.0)
    e = cap.estimate(a)
    assert e.avg_write_qps == pytest.approx(1.0)
    assert e.avg_read_qps == pytest.approx(10.0)
    assert e.peak_read_qps == pytest.approx(20.0)
    assert e.storage_bytes == pytest.approx(86_400 * 1000 * 10 * 2)
    assert e.servers == 1


def test_capacity_worked_examples_reasonable():
    u = cap.estimate(cap.URL_SHORTENER)
    assert 100 < u.avg_write_qps < 130 and u.avg_read_qps > 10_000
    assert "URL shortener" in cap.report(cap.URL_SHORTENER)
    assert cap.estimate(cap.CHAT_APP).storage_bytes > u.storage_bytes


# ---- 08 ----
def test_vector_clock_order():
    a = crdt.VectorClock().tick("A")
    b, c = a.tick("B"), a.tick("C")
    assert a.happens_before(b) and not b.happens_before(a)
    assert b.concurrent(c) and not a.concurrent(b)
    assert b.merge(c).happens_before(b.merge(c).tick("A"))


@pytest.mark.parametrize("make", [
    lambda: (crdt.GCounter().inc("a", 2), crdt.GCounter().inc("b", 3), crdt.GCounter().inc("a", 5).inc("c")),
    lambda: (crdt.PNCounter().inc("a", 4), crdt.PNCounter().dec("b", 1), crdt.PNCounter().inc("c").dec("a")),
    lambda: (crdt.ORSet().add("x", "a"), crdt.ORSet().add("y", "b").add("x", "b"),
             crdt.ORSet().add("x", "c").remove("x")),
    lambda: (crdt.LWWRegister().set(1, 1.0, "a"), crdt.LWWRegister().set(2, 2.0, "b"),
             crdt.LWWRegister().set(3, 2.0, "c")),
])
def test_merge_laws(make):
    assert all(crdt.check_merge_laws(*make()).values())


def test_crdt_semantics():
    assert crdt.PNCounter().inc("a", 5).dec("a", 2).merge(crdt.PNCounter().dec("b")).value() == 2
    base = crdt.ORSet().add("x", "n1")
    assert "x" in base.remove("x").merge(base.add("x", "n2")).value()
    assert "x" not in base.remove("x").merge(base).value()
    assert crdt.LWWRegister().set("a", 1, "n").merge(crdt.LWWRegister().set("b", 2, "m")).value() == "b"


# ---- 09 ----
def test_snowflake_layout_monotonic_and_overflow():
    t = [ids.EPOCH_MS + 5]
    sf = ids.Snowflake(3, clock_ms=lambda: t[0])
    a, b = sf.next_id(), sf.next_id()
    assert b == a + 1
    d = ids.decode_snowflake(a)
    assert d["worker"] == 3 and d["timestamp_ms"] == t[0] and d["sequence"] == 0
    # exhaust sequence in one ms: generator must advance the clock
    calls = {"n": 0}

    def clock():
        calls["n"] += 1
        return t[0] if calls["n"] < 50 else t[0] + 1
    sf2 = ids.Snowflake(1, clock_ms=clock)
    out = [sf2.next_id() for _ in range(ids.MAX_SEQ + 2)]
    assert len(set(out)) == len(out) and out == sorted(out)


def test_snowflake_clock_backwards():
    t = [ids.EPOCH_MS + 100]
    sf = ids.Snowflake(0, clock_ms=lambda: t[0])
    sf.next_id()
    t[0] -= 50
    with pytest.raises(ids.ClockMovedBackwards):
        sf.next_id()


def test_uuid_and_ulid_ordering():
    rng = random.Random(1)
    u7 = [ids.uuid7(1_700_000_000_000 + i, rng) for i in range(20)]
    assert u7 == sorted(u7) and all(u[14] == "7" for u in u7)
    ul = [ids.ulid(1_700_000_000_000 + i, rng) for i in range(20)]
    assert ul == sorted(ul) and all(len(x) == 26 for x in ul)
    v4 = ids.uuid4()
    assert v4[14] == "4"


def test_base62_roundtrip():
    for n in (0, 1, 61, 62, 10**9, 2**63):
        assert ids.base62_decode(ids.base62_encode(n)) == n
    assert len(ids.base62_encode(62 ** 7 - 1)) == 7
