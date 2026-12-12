---
module: "System Design / Foundations"
topic: "Consensus Algorithms (Raft, Paxos, ZAB)"
subtopic: "Quorum math, leader election, log replication, safety rules, fencing terms, linearizable reads"
prerequisites: ["01-consistency-and-conflicts.md"]
difficulty: "advanced"
tags: ["consensus", "raft", "paxos", "zab", "quorum", "leader-election", "distributed-systems"]
status: "unread"
---

# Consensus Algorithms (Raft, Paxos, ZAB)

```mermaid
stateDiagram-v2
    [*] --> Follower
    Follower --> Candidate: "Election timeout (no heartbeat)"
    Candidate --> Candidate: "Split vote, new randomized timeout"
    Candidate --> Leader: "Majority of votes"
    Candidate --> Follower: "Sees higher term or current leader"
    Leader --> Follower: "Sees higher term"
```

## 1. The Problem & Intuition

Three bank servers A, B and C hold a replicated balance. A deposit of \$100 lands on A while a withdrawal of \$100 lands on B at the same instant. A announces "balance is \$200", B announces "balance is \$0". With no rule for deciding who is right, the replicas diverge permanently. Replicating blindly is not enough: the nodes have to agree on **one order of operations**, even though any node can crash, messages can be delayed, reordered or lost, and a node cannot tell whether a peer is dead or merely slow.

The naive fix is "everyone accepts writes and we reconcile later", which is the multi-writer world of [consistency and conflict resolution](01-consistency-and-conflicts.md). The strict alternative is to pick a single boss, the **leader**, who orders all writes, and to make the choice of boss itself fault tolerant. That is consensus: a protocol by which a cluster agrees on a value (or a sequence of values, i.e. a replicated log) such that

- **Safety**: no two nodes decide different values, and a decided value is never lost.
- **Liveness**: the cluster eventually decides, as long as a majority is alive and the network is reasonably stable.

The theoretical wall is **FLP impossibility**: in a fully asynchronous network, no deterministic algorithm can guarantee both safety and termination if even one process can crash. Practical protocols keep safety unconditionally and buy liveness with timeouts and randomization, which only need the network to be "stable enough" (partial synchrony) for a while.

The intuition that makes everything else work is the **overlapping majority**: any two majorities of the same cluster share at least one node. If a value was acknowledged by a majority, any later majority (such as the one that elects the next leader) necessarily contains a node that remembers it.

## 2. First-Principles Mechanics

### Quorum arithmetic

Commit requires a majority, `floor(N/2) + 1`. A cluster of `N = 2f + 1` nodes tolerates `f` failures.

| N | Majority | Failures tolerated |
|---|---|---|
| 3 | 2 | 1 |
| 4 | 3 | 1 (no better than 3) |
| 5 | 3 | 2 |
| 7 | 4 | 3 |

Odd sizes are strictly better. Four nodes tolerate the same single failure as three, but need 3 acks per commit, and a 2-vs-2 partition leaves both halves frozen. Cluster size also has a latency cost: each commit waits for the slowest member of the fastest majority, so 5 is the common sweet spot and 7 is reserved for the strongest durability needs. Beyond that, shard into many groups instead. If the majority is lost (for example a partition isolates you in the minority), that side stops accepting writes. This is the CP choice: availability is sacrificed so replicas never diverge.

### Raft: strong leader, replicated log, terms

Raft (Ongaro and Ousterhout, 2014) was designed for understandability. It makes three choices: a **strong leader** (all writes flow through it, followers only copy), a **log-centric** model (consensus is agreement on a sequence of entries that a state machine replays), and explicit **terms** (monotonically increasing integers; one election per term; a message from a stale term is rejected).

**Leader election.** Followers expect a heartbeat (an empty `AppendEntries`) every ~50-100 ms. Each follower has a **randomized election timeout** (for example 150-300 ms). On timeout a follower becomes a Candidate, increments `current_term`, votes for itself, and sends `RequestVote(term, last_log_index, last_log_term)` to all peers. A voter grants its vote if (a) the candidate's term is at least its own, (b) it has not already voted in this term, and (c) the candidate's log is **at least as up-to-date** as the voter's (compare last log term first, then last log index). A candidate with a majority becomes Leader and immediately sends heartbeats to suppress other elections; a candidate that sees a higher term reverts to Follower. Randomization breaks symmetry: if every node timed out together, all would vote for themselves and split the vote forever. If a tie does happen, nobody has a majority, everyone waits a fresh random interval, and one node almost certainly goes first the next round.

**Log replication.** The leader appends the command to its log as `(index, term, command)`, then sends `AppendEntries(term, prev_log_index, prev_log_term, entries, leader_commit)` to followers. A follower appends only if its log contains an entry at `prev_log_index` with `prev_log_term`; otherwise it rejects and the leader walks `nextIndex[follower]` backwards until it finds a match, then overwrites the follower's divergent suffix (**log repair**). Once the entry is stored on a majority, the leader commits it, applies it to its state machine, and answers the client. The next heartbeat carries `leader_commit`, so followers commit too. Very far-behind followers are caught up with an `InstallSnapshot` RPC instead of replaying the whole log.

**Persisted state and liveness hardening.** A Raft node must write `currentTerm`, `votedFor` and the log to stable storage before replying to any RPC; forgetting `votedFor` across a restart would let it vote twice in one term and elect two leaders. Two production refinements guard liveness. **Pre-vote** makes a candidate ask peers whether they would vote before it increments its term, so a node isolated by a flaky link cannot return with an inflated term and force a healthy leader to step down. **CheckQuorum** makes a leader step down if it has not heard from a majority within an election timeout, so a partitioned leader stops serving reads.

### Raft safety rules

- **Log Matching Property**: if two logs have an entry with the same index and term, all preceding entries are identical. It is enforced by the `prev_log_index/term` check.
- **Leader Completeness**: the up-to-date vote check (rule c above) guarantees a winner already holds every committed entry, because the commit majority and the election majority overlap.
- **Commit only current-term entries directly** (the Figure-8 rule): a leader must not declare an older-term entry committed merely because it now sits on a majority, since a later leader could still overwrite it. It commits a current-term entry above it (new leaders append a no-op at the start of their term for this reason), which commits the older entries indirectly.
- **Terms fence zombies**: an old leader that was partitioned and returns still thinks it rules, but its messages carry a stale term and are rejected by nodes on a higher term. This is the same fencing-token idea used for [distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md).

### Paxos and Multi-Paxos

Paxos (Lamport) decides a single value with two phases and three roles (Proposer, Acceptor, Learner, often colocated). A proposer picks a globally unique, increasing **ballot** `n` (commonly `round * num_nodes + node_id`).

```text
Phase 1 (Prepare):
  Proposer -> Acceptors: PREPARE(n)
  Acceptor: if n > max_promised: persist max_promised = n,
            reply PROMISE(n, accepted_ballot, accepted_value)
            else NACK
  Majority of PROMISEs -> go to Phase 2

Phase 2 (Accept):
  v = value with the highest accepted_ballot among PROMISEs,
      else the proposer's own value   (MUST adopt it)
  Proposer -> Acceptors: ACCEPT(n, v)
  Acceptor: if n >= max_promised: persist (n, v), reply ACCEPTED
  Majority of ACCEPTED -> v is decided
```

The proposer must adopt the highest previously accepted value because that value may already have been decided by a majority before the proposer showed up; choosing anything else could decide two values. The classic liveness flaw is **dueling proposers**: two proposers keep bumping ballots and preempting each other. **Multi-Paxos** fixes it by electing a stable leader that skips Phase 1 for subsequent slots in its term. ZooKeeper's **ZAB** is a Multi-Paxos-like primary-backup atomic broadcast with the same shape: epoch (term), one leader, majority acks.

| | Paxos | Raft |
|---|---|---|
| Unit of consensus | Single value (log built by repeating) | Log entry sequence |
| Leader | Optional (Multi-Paxos adds it) | Mandatory, one per term |
| Log gaps | Possible; new leader fills holes with no-ops | Not allowed; contiguous log |
| Log repair / snapshots | Left to the implementer | Specified (`nextIndex` walk-back, InstallSnapshot) |
| Used by | Spanner, Chubby, ZooKeeper (ZAB variant) | etcd, Consul, CockroachDB, TiKV, KRaft, MongoDB (Raft-like) |

### What consensus guarantees, and where it stops

- Safety holds under arbitrary delay, loss and reordering; liveness needs partial synchrony.
- **Linearizable reads are not free.** A deposed leader that has not yet noticed can serve stale data. Correct reads need a **leader lease** (time-bounded exclusivity, assumes bounded clock drift) or **ReadIndex** (the leader confirms leadership with a quorum heartbeat before answering). Followers can serve stale reads for throughput, or confirm the commit index with the leader first.
- **Membership changes** from 3 to 5 nodes done naively can create two disjoint majorities mid-transition. Raft uses **joint consensus** (a transitional configuration requiring majorities of both old and new sets) or single-server changes.
- **Byzantine faults are out of scope.** Raft and Paxos assume nodes crash but do not lie. Tolerating `f` liars needs BFT protocols (PBFT, blockchain style) with `3f + 1` nodes.
- **Consensus is a scaling dead end for data volume.** Every write passes one leader plus a majority round trip, so one group does roughly 10,000-50,000 ops/s (leader CPU and fsync). Production systems run thousands of groups, one per key range (CockroachDB, TiKV, Spanner), and use consensus for metadata, membership and per-shard ordering only.
- **Not exactly-once.** A leader can commit, then crash before replying; the client retries against the new leader, which already has the entry. Use idempotency keys at the application layer.

## 3. Worked Numerical / Trace Example

### Election trace, 5 nodes (A-E), A is leader in term 4

| Time | Event | State |
|---|---|---|
| t=0 ms | A sends heartbeats every 50 ms | B,C,D,E followers, term 4 |
| t=120 ms | A's power is cut; heartbeats stop (last one at t=100 ms) | |
| t=100+155 = 255 ms | C's randomized timeout (155 ms) fires first; other timeouts: B=210 ms, D=240 ms, E=290 ms | C becomes Candidate, term 5, votes for itself (1) |
| t=256 ms | C sends `RequestVote(term=5, last_log_idx=17, last_log_term=4)` | |
| t=257 ms | B, D, E have not timed out, have not voted in term 5, and C's log is at least as up-to-date | all grant votes (total 4 of 5) |
| t=258 ms | 4 >= majority 3 | C is Leader of term 5, sends heartbeats, appends a no-op at index 18 |

Failover took roughly 160 ms after the last heartbeat. If instead B and C had both fired within the same network delay, each would get its own vote plus one more (2 of 5), nobody wins, both redraw random timeouts from 150-300 ms, and the next round is decided by whichever draws the shorter value.

### Commit trace and the minority partition

Client sends `SET x=5` to C. C appends index 18/19 locally (1 copy), sends `AppendEntries` to B, D, E. B and D ack within 1 ms; that is 3 copies, a majority of 5, so C commits, applies, and replies. E being slow does not matter. Now a partition isolates {A, E} from {B, C, D}. The old leader A can reach only 2 of 5 nodes, so it cannot commit anything: writes to A fail. {B, C, D} keeps its leader and proceeds. When the partition heals, A sees term 5, steps down, and C repairs its log by walking `nextIndex` back and overwriting A's uncommitted tail.

### Latency math

- Same datacenter: 1 RTT to the majority, about 1 ms plus fsync, so a commit is about 2-5 ms.
- Three regions at ~100 ms RTT: the leader needs the faster of two remote acks, so a commit costs about 100 ms (up to 300 ms with a poorly placed leader). Spanner pays this per write but uses TrueTime to bound clock uncertainty so reads and cross-shard ordering avoid extra rounds.
- Throughput: 10 shards of Raft groups at ~20,000 ops/s each give ~200,000 ops/s aggregate; 5,000 groups scale accordingly, which is how CockroachDB and TiKV scale writes.

## 4. Minimal Code / Config / Execution Pattern

A compact Raft vote handler and election timer, showing the three vote rules and term fencing.

```python
import random
from dataclasses import dataclass, field

@dataclass
class Node:
    id: int
    current_term: int = 0
    voted_for: int | None = None
    log: list = field(default_factory=list)  # entries: (term, command)
    role: str = "follower"

    def last_log(self):
        return (self.log[-1][0], len(self.log)) if self.log else (0, 0)

    def election_timeout_ms(self):
        return random.randint(150, 300)

    def on_request_vote(self, term, candidate_id, last_term, last_index):
        if term < self.current_term:
            return False
        if term > self.current_term:          # fence: adopt the higher term
            self.current_term, self.voted_for, self.role = term, None, "follower"
        up_to_date = (last_term, last_index) >= self.last_log()
        if self.voted_for in (None, candidate_id) and up_to_date:
            self.voted_for = candidate_id
            return True
        return False

    def start_election(self, peers):
        self.role = "candidate"
        self.current_term += 1
        self.voted_for = self.id
        lt, li = self.last_log()
        votes = 1 + sum(p.on_request_vote(self.current_term, self.id, lt, li) for p in peers)
        if votes >= (len(peers) + 1) // 2 + 1:
            self.role = "leader"
        return self.role
```

An etcd 3-node cluster is the practical way to use Raft rather than build it; the key knobs are the heartbeat and election timeout, which must respect `election_timeout >= 10 x heartbeat` and the real network RTT.

```bash
etcd --name n1 --heartbeat-interval=100 --election-timeout=1000 \
  --initial-cluster "n1=http://10.0.0.1:2380,n2=http://10.0.0.2:2380,n3=http://10.0.0.3:2380"
etcdctl endpoint status --cluster -w table   # shows leader, raft term, raft index
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Split brain (dual leaders) | Old leader accepts requests but they never commit; stale reads | Partitioned leader unaware it lost its majority | Term fencing; commit needs majority; linearizable reads via ReadIndex or lease |
| Stale linearizable read | Client reads old value from "the leader" | Leader was deposed moments ago | ReadIndex quorum heartbeat or time-bounded leader lease |
| Election livelock | Cluster flaps between candidates, no leader | Timeouts too close together or too short vs. RTT/GC pauses | Randomize 150-300 ms, raise timeout above p99 RTT and GC pauses |
| Lost committed write | Acked write disappears after failover | Leader replied before majority persisted, or committed old-term entry directly | Reply only after majority commit; commit only current-term entries (no-op on election) |
| Quorum loss | Writes blocked cluster-wide (for example Kubernetes API writes fail when etcd lacks majority) | More than `f` nodes down | Spread 3 or 5 nodes across failure domains; restore majority |
| Unsafe membership change | Two disjoint majorities during resize | Switching config in one step | Joint consensus or one-server-at-a-time changes |
| Single-group throughput ceiling | Latency climbs as write load grows | All writes serialize through one leader plus fsync | Shard into many consensus groups; batch and pipeline AppendEntries |
| Cross-region commit latency | 100-300 ms writes | Majority spans WAN | Keep the quorum in-region, use leaders near writers, or relax to async replicas |

**What breaks first in practice** is not the protocol but its timing assumptions: a long GC pause, a saturated disk fsync, or a noisy network makes a healthy leader miss heartbeats, triggering needless elections and write stalls. Second, teams expect consensus to be a general datastore and push bulk traffic through one group. Treat it as an expensive primitive for electing leaders and ordering metadata, and let the leader serve the bulk path.

## 6. Interview Angles

**[Easy] Why do consensus clusters use an odd number of nodes (3, 5, 7)?**
Commit needs a majority. Four nodes tolerate one failure, exactly like three, but need 3 acks and can split 2-vs-2 with neither side able to proceed. An odd size adds fault tolerance per node; even sizes add only cost and latency. Five tolerates two failures, so you survive one node failing during maintenance on another.

**Cross-questions to expect:** How many nodes to tolerate 2 failures? (5, from `2f+1`.) Why not 9? (Commit latency grows with the majority; shard instead.)

**Trap:** Saying "more nodes means more throughput". Consensus groups do not scale writes with N; they get slower.

**[Medium] Walk through what happens in Raft when the leader loses power.**
Followers stop receiving heartbeats; after their randomized election timeout the first to fire becomes a Candidate, increments the term, votes for itself, and requests votes. Voters grant at most one vote per term and only to a candidate whose log is at least as up-to-date. A majority makes it Leader, and it immediately heartbeats. If two candidates tie, nobody has a majority and they redraw random timeouts. Uncommitted entries from the old leader may be overwritten; committed ones survive because the election majority overlaps the commit majority.

**Cross-questions to expect:** Why can't a new leader directly commit an old-term entry on a majority (Figure 8)? What if the client's request was committed but the reply was lost? (Retry with an idempotency key.)

**Trap:** Claiming terms are only for election bookkeeping; they are the fencing mechanism that neutralizes zombie leaders.

**[Hard] You read from the Raft leader and got stale data. How, and how do you fix it?**
The leader was partitioned and had not yet learned a higher term existed, so it still believed it was leader and served from its local state while a new leader committed newer writes. Fixes: ReadIndex (the leader records the commit index, confirms with a quorum heartbeat that it is still leader, then serves once applied up to that index), or a leader lease where the leader only serves reads within a time-bounded lease, assuming bounded clock drift. Follower reads are stale unless they first fetch the commit index from the leader.

**Cross-questions to expect:** What breaks leases? (Clock drift beyond the assumed bound.) Does ReadIndex require a log write? (No, only a heartbeat round.)

**Trap:** Believing "reading from the leader" is automatically linearizable.

**[Hard] Paxos vs Raft: when would you pick each, and what is FLP's role?**
For new systems choose Raft: leader election, log repair, snapshots and membership changes are specified, whereas Paxos leaves them to implementers (Multi-Paxos holes, no-op filling). Use Paxos-family only to integrate with existing systems (Chubby, Spanner). FLP says no deterministic protocol guarantees termination in a fully asynchronous network with one crash, because a slow node is indistinguishable from a dead one. Both keep safety always and rely on timeouts and randomization for practical liveness.

**Cross-questions to expect:** What do ZAB and Multi-Paxos have in common with Raft? What changes with Byzantine nodes? (`3f+1` and BFT protocols.)

**Trap:** Saying Raft "solves" FLP. It sidesteps it with timeouts; liveness is still conditional.

## 7. Takeaways & Connections

- Consensus = agreement on an ordered log under crashes and partitions; safety is unconditional, liveness needs a stable-enough network.
- Majority quorums (`2f+1`) work because any two majorities overlap; use 3 or 5 nodes, never even.
- Raft: randomized election timeouts, up-to-date-log voting, term fencing, current-term-only direct commits. Paxos: prepare/accept with adoption of the highest accepted value; Multi-Paxos and ZAB add a stable leader.
- Linearizable reads need ReadIndex or a lease; membership changes need joint consensus; Byzantine faults need BFT.
- Consensus is for metadata and per-shard ordering; scale data by running many groups. Idempotency is still the application's job.
- Runnable companion: the [Raft leader election lab](../../labs/06_raft_leader_election.py).

Related lessons: [Consistency models and conflicts](01-consistency-and-conflicts.md), [Change data capture](03-change-data-capture.md), [Distributed locks and fencing](../../02-building-blocks/04-coordination/02-distributed-locks.md), [Distributed job scheduler](../../05-hld-problems/03-hard/distributed-job-scheduler.md), [Distributed message queue (Kafka)](../../05-hld-problems/03-hard/distributed-message-queue.md), [Stock exchange](../../05-hld-problems/03-hard/stock-exchange.md), [Unique ID generator](../../05-hld-problems/01-easy/unique-id-generator.md).
