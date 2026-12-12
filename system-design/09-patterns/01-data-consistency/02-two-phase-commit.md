---
module: "System Design / Patterns"
topic: "Two-Phase Commit (2PC)"
subtopic: "Prepare/commit protocol, coordinator WAL, blocking window, XA, 3PC, and why microservices avoid it"
prerequisites: ["../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md"]
difficulty: "intermediate"
tags: ["two-phase-commit", "distributed-transactions", "atomicity", "xa", "blocking-protocol"]
status: "unread"
---

# Two-Phase Commit (2PC)

```mermaid
sequenceDiagram
    participant C as Coordinator
    participant A as Participant A
    participant B as Participant B
    C->>A: PREPARE xid
    C->>B: PREPARE xid
    A-->>C: VOTE YES (locks held)
    B-->>C: VOTE YES (locks held)
    Note over C: fsync COMMIT record (the point of no return)
    C->>A: COMMIT xid
    C->>B: COMMIT xid
    A-->>C: ACK
    B-->>C: ACK
```

## 1. The Problem & Intuition

Alice sends Bob USD 100. Alice's balance lives in database A and Bob's in database B. The naive code debits A, then credits B. If B crashes between the two statements, the money has vanished: Alice is poorer, Bob is not richer, and no transaction log anywhere knows the two events belonged together. A local `BEGIN ... COMMIT` cannot help because each database only controls its own log.

What we need is **atomicity across independent resource managers**: either both writes become durable, or neither does. The difficulty is that "commit" is not an instant. Database A can commit successfully while B's disk fills up a millisecond later. So the protocol must separate *"can you commit?"* from *"do commit"*. Two-Phase Commit does exactly that. In phase 1 every participant promises, durably, that it is able to commit and then gives up its right to unilaterally abort. In phase 2 a single coordinator announces the outcome, which every participant must obey.

The wedding analogy captures the shape. The priest (coordinator) asks the groom and the bride (participants) "do you?", and each answer is binding. Only after both say yes does the priest pronounce them married. If either says no, the ceremony is cancelled for both. The analogy also exposes the fatal flaw: if the priest collapses after both "yes" answers and before the pronouncement, bride and groom are stuck at the altar, unable to leave or marry anyone else. In database terms, they sit holding row locks until the coordinator returns. 2PC buys perfect atomicity at the price of being a **blocking protocol**.

## 2. First-Principles Mechanics

### 2.1 The two phases

**Phase 1, prepare (voting).** The coordinator writes `PREPARING xid` to its own log and sends `PREPARE` to every participant. Each participant does all the work needed to guarantee a later commit: it executes the statements, writes redo/undo plus a `PREPARED` record to its write-ahead log (WAL) and fsyncs it, and keeps its locks. Then it votes `YES`. A participant that cannot guarantee commit (lock conflict, constraint violation, out of disk) rolls back locally and votes `NO`.

**Phase 2, commit or abort (decision).** If every vote is `YES`, the coordinator durably writes `COMMIT xid` to its log. That write is the **commit point**: from this instant the transaction is committed, even though no participant has heard yet. It then sends `COMMIT`; each participant applies the change, releases locks, writes its own commit record, and ACKs. When all ACKs arrive the coordinator logs `DONE`. If any vote is `NO` (or a vote times out), the coordinator logs `ABORT` and sends `ABORT` to everyone; participants roll back and release locks.

The sequence diagram above shows the happy path. In the abort path, Participant B answers `VOTE NO` (for example, a row lock conflict), the coordinator sends `ABORT` to A and B, and both roll back and release their locks.

### 2.2 Why the coordinator's WAL is the whole protocol

The coordinator is stateless in memory only. On restart it reads its log and decides what to do:

| Coordinator log at restart | Meaning | Recovery action |
|---|---|---|
| No record, or `PREPARING` only | No decision was ever made | Send `ABORT` to all participants (presumed abort) |
| `COMMIT` without `DONE` | Decision made, delivery unknown | Re-send `COMMIT` to every participant that has not ACKed |
| `ABORT` without `DONE` | Decision made to abort | Re-send `ABORT` |
| `COMMIT` and `DONE` | Finished | Nothing |

Because `COMMIT`/`ABORT` delivery is retried until ACKed, participants must handle duplicate decisions idempotently.

### 2.3 The blocking window

A participant that has voted `YES` is **in doubt**. It cannot commit alone, because the coordinator may have decided abort after hearing a `NO` from someone else. It cannot abort alone, because the coordinator may have logged `COMMIT`. Its only legal move is to wait, holding locks, until it hears the decision. If the coordinator crashes after collecting votes (crash points C to E below), every participant stays blocked until the coordinator, or its disk, comes back. The cooperative termination protocol (asking peer participants) only helps if some peer already learned the decision.

### 2.4 Coordinator crash points

| Crash point | Coordinator state | Outcome on restart | Locks held while down? |
|---|---|---|---|
| A: before any PREPARE | nothing logged | Participants never started; nothing to do | No |
| B: after PREPARE to some | `PREPARING` | Presumed abort; prepared participants time out or are told ABORT | Yes, on those that prepared |
| C: votes in, `COMMIT` not logged | `PREPARING` | Presumed abort, ABORT sent | Yes |
| D: `COMMIT` logged, none sent | `COMMIT` | Re-send COMMIT to all; commits | Yes, the worst case |
| E: `COMMIT` sent to some | `COMMIT` | Re-send to those without ACK | Yes, on the rest |
| F: all ACKed | `DONE` | Nothing | No |

Atomicity is never violated at any point; what suffers is **availability** at C to E. A crash at C is not free: participants still hold their locks until the coordinator returns. It is "safe" only in the sense that the decision (abort) is unambiguous once it does.

### 2.5 Three-Phase Commit and real non-blocking commit

3PC inserts a `PRE-COMMIT` phase so that, if the coordinator dies, participants who all received pre-commit can safely finish by talking among themselves. It is non-blocking only under the assumption of bounded network delay and no partitions. Under a partition, two groups can reach opposite decisions (split-brain), and the extra round trip adds latency, so it is almost never deployed. Real systems that need non-blocking atomic commit make the coordinator itself fault tolerant: **Google Spanner** runs 2PC across Paxos groups so each participant and the coordinator are replicated state machines (see [consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md)). A crash of any one replica does not stall the transaction.

| System | 2PC mechanism |
|---|---|
| MySQL (InnoDB) | `XA START` / `XA END` / `XA PREPARE` / `XA COMMIT` |
| PostgreSQL | `PREPARE TRANSACTION 'gid'` / `COMMIT PREPARED 'gid'` / `ROLLBACK PREPARED 'gid'` |
| PostgreSQL `postgres_fdw` | Distributed writes via foreign servers |
| Java EE / JTA | `UserTransaction` over XA data sources, JMS + XA for queue plus DB |
| Spanner | 2PC over Paxos groups with TrueTime-ordered commit timestamps |

### 2.6 2PC versus the Saga

| Aspect | 2PC | Saga ([saga pattern](03-saga-pattern.md)) |
|---|---|---|
| Consistency | Atomic and isolated (ACID) | Eventual; intermediate states visible |
| Locks | Held across the network round trips | None across services |
| Availability | Coordinator or any participant down blocks progress | Each step is a local transaction |
| Latency | At least 2 round trips plus 2 fsyncs | Steps are asynchronous |
| Best for | Few participants, short transactions, legally strict consistency | Long workflows across many services |

## 3. Worked Numerical / Trace Example

### 3.1 Transfer trace with a coordinator crash at point D

Transaction `tx-42`: debit alice (database A) USD 100, credit bob (database B) USD 100. Assume 1 ms one-way network latency, 5 ms participant fsync, 3 ms coordinator fsync.

| Time | Event |
|---|---|
| t = 0 ms | Coordinator logs `PREPARING tx-42`, sends `PREPARE` to A and B |
| t = 1 ms | A and B receive PREPARE, execute `UPDATE`, take row locks on alice and bob |
| t = 6 ms | A and B finish fsync of `PREPARED tx-42` |
| t = 7 ms | Coordinator receives `YES` from both |
| t = 10 ms | Coordinator fsyncs `COMMIT tx-42`. **Commit point.** |
| t = 10 ms | **Coordinator process crashes before sending any COMMIT** (point D) |
| 10 ms to 30,010 ms | A and B are in doubt, holding row locks on alice and bob |
| t = 30,010 ms | Coordinator restarts, reads log: `COMMIT` without `DONE` |
| t = 30,011 ms | Re-sends `COMMIT` to A and B; both apply, release locks, ACK |
| t = 30,013 ms | Coordinator logs `DONE tx-42` |

Final state is correct (both applied), but see the cost. The happy path took about 13 ms of lock-hold time (t = 1 to about 13), compared with about 1 ms for a single-database transaction. Two consequences:

- **Hot-row throughput ceiling.** A row locked for 13 ms can be updated at most 1000 / 13 = about 76 transactions per second, versus 1000 per second at 1 ms.
- **Crash blast radius.** If alice's row receives 20 requests per second, a 30 s coordinator outage queues 20 x 30 = 600 requests behind a lock nobody can release, and most hit lock-wait timeouts.

If the crash had happened at point C (before the 10 ms fsync), the coordinator would find only `PREPARING`, send `ABORT`, and the transfer would simply fail cleanly, with the same 30 s of locks held.

### 3.2 Availability arithmetic

If the coordinator and each of two participants are 99.9% available, the transaction needs all three: 0.999^3 = 0.997, or 99.7%. Downtime goes from about 8.8 hours per year to about 26 hours. Every extra participant multiplies in another factor, which is why 2PC does not scale to many services.

## 4. Minimal Code / Config / Execution Pattern

### 4.0 Runnable coordinator simulation with a crash injected after the commit point

```python
class Participant:
    def __init__(self, name, vote_yes=True):
        self.name, self.vote_yes = name, vote_yes
        self.state = "INIT"          # INIT -> PREPARED -> COMMITTED | ABORTED

    def prepare(self, xid):
        self.state = "PREPARED" if self.vote_yes else "ABORTED"
        return self.vote_yes

    def commit(self, xid):           # idempotent: duplicate decisions are harmless
        self.state = "COMMITTED"

    def abort(self, xid):
        self.state = "ABORTED"


class Coordinator:
    def __init__(self, participants):
        self.parts, self.log = participants, []      # log stands in for the durable WAL

    def run(self, xid, crash_after_commit_record=False):
        self.log.append(("PREPARING", xid))
        if not all(p.prepare(xid) for p in self.parts):
            self.log.append(("ABORT", xid))
            for p in self.parts:
                p.abort(xid)
            return "ABORTED"
        self.log.append(("COMMIT", xid))             # commit point
        if crash_after_commit_record:
            raise RuntimeError("coordinator crashed (crash point D)")
        self._deliver_commit(xid)
        return "COMMITTED"

    def _deliver_commit(self, xid):
        for p in self.parts:
            p.commit(xid)
        self.log.append(("DONE", xid))

    def recover(self, xid):
        decisions = [rec for rec, x in self.log if x == xid]
        if "DONE" in decisions:
            return
        if "COMMIT" in decisions:
            self._deliver_commit(xid)                # re-send decision
        else:
            for p in self.parts:                     # presumed abort
                p.abort(xid)


a, b = Participant("A"), Participant("B")
coord = Coordinator([a, b])
try:
    coord.run("tx-42", crash_after_commit_record=True)
except RuntimeError:
    assert a.state == b.state == "PREPARED"          # in doubt, locks still held
coord.recover("tx-42")
assert a.state == b.state == "COMMITTED"
```


### 4.1 PostgreSQL manual 2PC (requires `max_prepared_transactions > 0`)

```sql
-- Participant A (run on database A)
BEGIN;
UPDATE accounts SET balance = balance - 100 WHERE id = 'alice' AND balance >= 100;
PREPARE TRANSACTION 'tx-42';          -- durable, locks retained, session may disconnect

-- Participant B (run on database B)
BEGIN;
UPDATE accounts SET balance = balance + 100 WHERE id = 'bob';
PREPARE TRANSACTION 'tx-42';

-- Decision (coordinator, after both prepared)
COMMIT PREPARED 'tx-42';              -- on A and on B
-- or: ROLLBACK PREPARED 'tx-42';

-- Operations: find orphaned in-doubt transactions holding locks
SELECT gid, prepared, owner FROM pg_prepared_xacts ORDER BY prepared;
```

An orphaned prepared transaction blocks vacuum and locks forever, so monitor `pg_prepared_xacts` and alert on age.

### 4.2 MySQL XA

```sql
XA START 'tx-42';
UPDATE accounts SET balance = balance - 100 WHERE id = 'alice';
XA END 'tx-42';
XA PREPARE 'tx-42';
XA COMMIT 'tx-42';       -- or XA ROLLBACK 'tx-42'
XA RECOVER;              -- lists prepared-but-undecided xids after a crash
```

### 4.3 Coordinator logic (Java, simplified)

```java
public class TwoPhaseCommitCoordinator {
    private final List<Participant> participants;
    private final TransactionLog txLog; // durable coordinator WAL

    public boolean execute(String xid, List<DatabaseOperation> ops) {

        // --- PHASE 1: PREPARE ---
        txLog.write(xid, "PREPARING");
        boolean allPrepared = true;
        for (Participant p : participants) {
            if (!p.prepare(xid)) {
                allPrepared = false;
                break;
            }
        }

        if (!allPrepared) {
            txLog.write(xid, "ABORTING");
            participants.forEach(p -> p.abort(xid));
            return false;
        }

        // --- COMMIT POINT: log BEFORE telling anyone (crash point D) ---
        txLog.write(xid, "COMMIT");
        txLog.flush();

        // --- PHASE 2: COMMIT (retry until every participant ACKs) ---
        for (Participant p : participants) {
            boolean acked = false;
            while (!acked) {
                try {
                    p.commit(xid);   // must be idempotent on the participant
                    acked = true;
                } catch (Exception e) {
                    sleep(100);
                }
            }
        }

        txLog.write(xid, "DONE");
        return true;
    }
}
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Coordinator crash after votes | Lock waits and timeouts on hot rows; throughput collapses | Participants are in doubt and may not decide alone | Replicate the coordinator (Paxos/Raft), fast restart, bounded lock timeouts, alert on in-doubt age |
| Participant crash after YES | Coordinator keeps retrying COMMIT | Participant must recover its prepared state from WAL | Durable prepare record; idempotent commit; recovery on restart |
| Participant votes NO or times out | Whole transaction aborts | Any single failure vetoes | Retry the transaction at the application layer with backoff |
| Orphaned prepared transactions | Table bloat, vacuum stalls, mysterious lock waits | Coordinator lost the xid (bug, disk loss) | Monitor `pg_prepared_xacts` / `XA RECOVER`; heuristic resolve by hand |
| Heuristic decisions | Participants disagree after a manual commit/rollback | An operator broke the protocol to free locks | Log and reconcile; avoid except in disasters |
| Network partition | Coordinator cannot reach some participants | 2PC assumes eventual delivery | Timeouts lead to abort before the commit point; after it, retry until healed |
| Latency inflation | p99 grows with participant count | Slowest participant gates every phase | Keep participants few and co-located |

**What breaks first in practice:** not atomicity, which holds, but **lock hold time**. A slow participant or a brief coordinator stall stretches row locks from a few milliseconds to seconds, queries pile up behind them, connection pools fill, and a transient hiccup becomes an outage. That is why microservice architectures with many independent teams and databases prefer sagas, and why 2PC survives mainly inside a single vendor's platform (a database cluster, Spanner) where the coordinator is highly available.

## 6. Interview Angles

**[Easy] Walk me through 2PC. What happens if the coordinator crashes between phase 1 and phase 2?**
In phase 1 the coordinator asks every participant to prepare: each writes its changes and a PREPARED record to its WAL, holds locks, and votes. If all vote yes, the coordinator durably logs COMMIT and sends COMMIT in phase 2. If the coordinator dies after the votes, participants are in doubt: they cannot commit (the decision may have been abort) or abort (it may have been commit), so they hold locks until the coordinator recovers and re-sends the decision from its log. That is the blocking problem.

**Cross-questions to expect:** What exactly is the commit point? What does the coordinator do on restart with no log record? Why must commit handling be idempotent?
**Trap:** Saying the coordinator crash causes inconsistency. It causes blocking, not inconsistency, as long as the coordinator log is durable.

**[Medium] You need atomicity across two databases for a payment transfer. 2PC or Saga?**
If both databases are under one operational roof, the transaction is short, participants are few, and a temporary mismatch is legally unacceptable, 2PC (or a single database) is defensible. For services owned by different teams, with long or external steps, 2PC's locks and coordinator dependency are too fragile; use a [saga](03-saga-pattern.md) with idempotent steps and compensations, and publish events reliably with the [outbox](01-outbox-pattern.md). Often the better answer is to avoid the distributed transaction entirely by keeping the money movement within one ledger service.

**Cross-questions to expect:** What isolation does the saga give up? How would you reconcile? What do you do about the dual write if you skip both?
**Trap:** Declaring 2PC "never used". It is alive inside XA, JTA, Spanner, and CockroachDB-style systems.

**[Hard] How do Spanner-like systems avoid the 2PC blocking problem, and does 3PC solve it?**
They do not remove 2PC; they make its participants and coordinator replicated state machines via Paxos/Raft, so a crashed leader is replaced and the prepared state and decision survive. Blocking becomes a leader-election delay, not an indefinite wait. 3PC tries to remove blocking at the protocol level with a pre-commit round, but it assumes synchronous bounds and no partitions; under a partition it can split-brain. Real systems get non-blocking behavior through replication and consensus, not 3PC.

**Cross-questions to expect:** Where does TrueTime fit in? What is presumed-abort and why does it save log writes? How would you do cooperative termination?
**Trap:** Claiming 3PC is "2PC but better". Its guarantees depend on assumptions real networks violate.

## 7. Takeaways & Connections

- 2PC gives atomic commit across resource managers via vote then decide; the coordinator's durable COMMIT record is the commit point.
- It is blocking: in-doubt participants hold locks from the first YES until the decision arrives, so availability multiplies down with every participant.
- Crash points A and B abort; C aborts after recovery; D and E commit after recovery; F is done.
- 3PC reduces blocking only under idealized networks; production fixes are replicated coordinators (Spanner) or avoiding distributed transactions.
- Adjacent patterns: [Saga](03-saga-pattern.md), [Outbox](01-outbox-pattern.md), [Consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [Retry and idempotency](../02-architecture-and-scaling/03-retry-and-idempotency.md).
- Hands-on: the [Raft leader election lab](../../labs/06_raft_leader_election.py) shows the replication that makes a coordinator highly available.
- Applied in: [Booking System](../../05-hld-problems/01-easy/booking-system.md), [Hotel Booking](../../05-hld-problems/03-hard/hotel-booking.md), [Payment System](../../05-hld-problems/03-hard/payment-system.md), [Ticketmaster seat booking](../../05-hld-problems/03-hard/ticketmaster-seat-booking.md).
