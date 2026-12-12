"""Lab 06: a simplified in-process Raft simulation.

Models leader election and log replication on a discrete-tick clock with a
seeded RNG; the "network" is a list of in-flight messages with delay and an
optional partition. It leaves out persistence, snapshots, membership change,
and the log-conflict backoff optimization (we decrement next_index by 1).

Core rules shown:
  * Followers time out (randomized 15-30 ticks) and become candidates,
    incrementing the term and sending RequestVote.
  * A node votes at most once per term, and only for a candidate whose log is
    at least as up-to-date as its own.
  * A majority of votes makes a leader; it sends AppendEntries heartbeats.
  * An entry is committed once stored on a majority AND from the current term.
  * A partitioned minority cannot elect a leader that commits anything.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

FOLLOWER, CANDIDATE, LEADER = "follower", "candidate", "leader"
HEARTBEAT = 5


@dataclass
class Msg:
    deliver_at: int
    src: int
    dst: int
    kind: str
    body: dict


@dataclass
class Node:
    id: int
    peers: list[int]
    rng: random.Random
    state: str = FOLLOWER
    term: int = 0
    voted_for: int | None = None
    log: list[tuple[int, str]] = field(default_factory=list)   # (term, command), index = position+1
    commit: int = 0
    votes: set = field(default_factory=set)
    next_index: dict = field(default_factory=dict)
    match_index: dict = field(default_factory=dict)
    timer: int = 0
    alive: bool = True

    def reset_timer(self) -> None:
        self.timer = self.rng.randint(15, 30)

    def last(self) -> tuple[int, int]:
        return (self.log[-1][0] if self.log else 0, len(self.log))


class Cluster:
    def __init__(self, n: int = 5, seed: int = 0) -> None:
        self.rng = random.Random(seed)
        self.now = 0
        self.nodes = [Node(i, [j for j in range(n) if j != i], random.Random(self.rng.random())) for i in range(n)]
        for nd in self.nodes:
            nd.reset_timer()
        self.msgs: list[Msg] = []
        self.groups: list[set[int]] | None = None   # partition groups, None = healthy

    # ---- network ----
    def connected(self, a: int, b: int) -> bool:
        if self.groups is None:
            return True
        return any(a in g and b in g for g in self.groups)

    def send(self, src: int, dst: int, kind: str, **body) -> None:
        self.msgs.append(Msg(self.now + self.rng.randint(1, 3), src, dst, kind, body))

    def partition(self, *groups: set[int]) -> None:
        self.groups = [set(g) for g in groups]

    def heal(self) -> None:
        self.groups = None

    def crash(self, i: int) -> None:
        self.nodes[i].alive = False

    def restart(self, i: int) -> None:
        nd = self.nodes[i]
        nd.alive, nd.state = True, FOLLOWER
        nd.reset_timer()

    # ---- protocol ----
    def become_follower(self, nd: Node, term: int) -> None:
        nd.state, nd.term, nd.voted_for = FOLLOWER, term, None
        nd.reset_timer()

    def start_election(self, nd: Node) -> None:
        nd.state, nd.term, nd.voted_for = CANDIDATE, nd.term + 1, nd.id
        nd.votes = {nd.id}
        nd.reset_timer()
        lt, li = nd.last()
        for p in nd.peers:
            self.send(nd.id, p, "RV", term=nd.term, last_term=lt, last_index=li)

    def become_leader(self, nd: Node) -> None:
        nd.state = LEADER
        nd.next_index = {p: len(nd.log) + 1 for p in nd.peers}
        nd.match_index = {p: 0 for p in nd.peers}
        self.broadcast_append(nd)

    def broadcast_append(self, nd: Node) -> None:
        nd.timer = HEARTBEAT
        for p in nd.peers:
            ni = nd.next_index[p]
            prev_i = ni - 1
            prev_t = nd.log[prev_i - 1][0] if prev_i > 0 else 0
            self.send(nd.id, p, "AE", term=nd.term, prev_i=prev_i, prev_t=prev_t,
                      entries=nd.log[prev_i:], commit=nd.commit)

    def handle(self, nd: Node, m: Msg) -> None:
        b = m.body
        if "term" in b and b["term"] > nd.term:
            self.become_follower(nd, b["term"])
        if m.kind == "RV":
            lt, li = nd.last()
            up_to_date = (b["last_term"], b["last_index"]) >= (lt, li)
            grant = b["term"] == nd.term and nd.voted_for in (None, m.src) and up_to_date
            if grant:
                nd.voted_for = m.src
                nd.reset_timer()
            self.send(nd.id, m.src, "RVR", term=nd.term, granted=grant)
        elif m.kind == "RVR":
            if nd.state == CANDIDATE and b["term"] == nd.term and b["granted"]:
                nd.votes.add(m.src)
                if len(nd.votes) > (len(nd.peers) + 1) // 2:
                    self.become_leader(nd)
        elif m.kind == "AE":
            ok = False
            if b["term"] == nd.term:
                nd.state = FOLLOWER
                nd.reset_timer()
                pi = b["prev_i"]
                if pi == 0 or (pi <= len(nd.log) and nd.log[pi - 1][0] == b["prev_t"]):
                    ok = True
                    nd.log = nd.log[:pi] + list(b["entries"])
                    nd.commit = max(nd.commit, min(b["commit"], len(nd.log)))
            self.send(nd.id, m.src, "AER", term=nd.term, ok=ok,
                      match=b["prev_i"] + len(b["entries"]) if ok else 0)
        elif m.kind == "AER" and nd.state == LEADER and b["term"] == nd.term:
            if b["ok"]:
                nd.match_index[m.src] = max(nd.match_index[m.src], b["match"])
                nd.next_index[m.src] = nd.match_index[m.src] + 1
                self.advance_commit(nd)
            else:
                nd.next_index[m.src] = max(1, nd.next_index[m.src] - 1)

    def advance_commit(self, nd: Node) -> None:
        for idx in range(len(nd.log), nd.commit, -1):
            count = 1 + sum(mi >= idx for mi in nd.match_index.values())
            if count > (len(nd.peers) + 1) // 2 and nd.log[idx - 1][0] == nd.term:
                nd.commit = idx
                break

    def tick(self) -> None:
        self.now += 1
        due = [m for m in self.msgs if m.deliver_at <= self.now]
        self.msgs = [m for m in self.msgs if m.deliver_at > self.now]
        for m in due:
            nd = self.nodes[m.dst]
            if nd.alive and self.connected(m.src, m.dst):
                self.handle(nd, m)
        for nd in self.nodes:
            if not nd.alive:
                continue
            nd.timer -= 1
            if nd.timer <= 0:
                if nd.state == LEADER:
                    self.broadcast_append(nd)
                else:
                    self.start_election(nd)

    def run(self, ticks: int) -> None:
        for _ in range(ticks):
            self.tick()

    # ---- helpers ----
    def leaders(self) -> list[Node]:
        return [n for n in self.nodes if n.alive and n.state == LEADER]

    def leader(self) -> Node | None:
        ls = self.leaders()
        return max(ls, key=lambda n: n.term) if ls else None

    def propose(self, cmd: str, node: Node | None = None) -> bool:
        nd = node or self.leader()
        if nd is None or nd.state != LEADER:
            return False
        nd.log.append((nd.term, cmd))
        self.broadcast_append(nd)
        return True

    def run_until_leader(self, limit: int = 500) -> Node | None:
        for _ in range(limit):
            self.tick()
            ls = self.leaders()
            if len(ls) == 1:
                return ls[0]
        return None


if __name__ == "__main__":
    c = Cluster(5, seed=7)
    ld = c.run_until_leader()
    print(f"t={c.now}: leader is node {ld.id} in term {ld.term}")
    for cmd in ("x=1", "x=2", "y=9"):
        c.propose(cmd)
    c.run(30)
    print(f"committed on leader: {[e[1] for e in ld.log[:ld.commit]]}")

    c.crash(ld.id)
    old = ld.id
    new = c.run_until_leader()
    print(f"t={c.now}: node {old} crashed; new leader node {new.id} in term {new.term}")
    c.propose("z=3")
    c.run(30)
    print(f"new leader commit index: {new.commit} (log length {len(new.log)})")

    c.restart(old)
    c.run(40)
    print(f"node {old} rejoined as {c.nodes[old].state}, log length {len(c.nodes[old].log)}, commit {c.nodes[old].commit}")

    # Partition: leader + one follower vs three others
    c.heal()
    ld = c.run_until_leader() or c.leader()
    others = [i for i in range(5) if i != ld.id]
    minority = {ld.id, others[0]}
    c.partition(minority, set(others[1:]))
    before = ld.commit
    c.propose("lost=1", ld)
    c.run(150)
    print(f"partition: old leader {ld.id} commit {before} -> {ld.commit} (stuck, minority)")
    major = c.nodes[others[1]]
    maj_leader = [n for n in c.leaders() if n.id in others[1:]]
    print(f"majority side elected leader: {[n.id for n in maj_leader]}")
    if maj_leader:
        c.propose("kept=1", maj_leader[0])
        c.run(40)
        print(f"majority leader commit index: {maj_leader[0].commit}")
