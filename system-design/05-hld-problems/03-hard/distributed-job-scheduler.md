---
module: "System Design / HLD Problems"
topic: "Distributed Job Scheduler"
subtopic: "Lease-based job claiming, effectively-once execution, windowed look-ahead dispatch, jittered retries and DLQ"
prerequisites: ["../../02-building-blocks/04-coordination/02-distributed-locks.md", "../../02-building-blocks/04-coordination/01-message-brokers.md"]
difficulty: "advanced"
tags: ["hld", "job-scheduler", "cron", "leases", "idempotency", "retry", "leader-election"]
status: "unread"
---

# Design a Distributed Job Scheduler

```mermaid
flowchart LR
    API["Job API"] --> PG["PostgreSQL: jobs, executions"]
    L["Scheduler leader (advisory lock)"] -->|"read next 60 s window"| PG
    L -->|"claim + publish"| K["Kafka: dispatch-queue"]
    K --> W["Worker pool"]
    W -->|"heartbeat + result"| PG
    W -->|"max attempts exhausted"| D["DLQ topic"]
    S["Sweeper"] -->|"expired lease and no heartbeat"| PG
```

## 1. The Problem & Intuition

A lock service (the prerequisite lesson) guarantees at most one holder at a time, and a scheduler is the first system where that guarantee is stretched across crashes, pauses and retries. Everyone has a cron box; the trouble starts when the box dies at 08:59 and the 09:00 billing run silently never happens, or when two boxes both fire it. A distributed scheduler runs millions of one-off and cron-style jobs (HTTP callbacks or queue publishes) within about 1 second of their scheduled time, supports pause/resume/cancel/retry/history, tolerates scheduler and worker crashes, and never runs the same scheduled slot twice. Scale: 10M active jobs, 100,000 executions/s at peak, 99.99% availability.

Naive designs break in specific ways. One cron host is a single point of failure. Running cron on every host fires everything N times. A scheduler that polls `SELECT ... WHERE next_run_at <= now()` once a second against 10M rows spends its life scanning. And a scheduler that crashes between "published to Kafka" and "marked dispatched" will dispatch again on restart.

The honest framing is that **exactly-once execution is impossible** across a scheduler, a queue, a worker, and an external side effect. The design target is at-least-once dispatch plus idempotent execution, which behaves as effectively-once. Each mechanism below enforces one half of that sentence.

## 2. First-Principles Mechanics

### Entities and API

| Entity | Key fields |
|---|---|
| `Job` | job_id, name, schedule (cron or timestamp), job_type, payload, status, retry_config, next_run_at |
| `JobExecution` | execution_id, job_id, scheduled_at, started_at, completed_at, status, attempt, worker_id |
| `Worker` | worker_id, last_heartbeat, current_job_count |

`POST /api/v1/jobs` takes `schedule` (for example `"0 9 * * 1-5"`), `job_type`, `payload`, `retry {max_attempts, backoff}`, `timeout_seconds` and returns `job_id` and `next_run`. Also `DELETE /jobs/{id}`, `POST /jobs/{id}/pause`, `/resume`, and `GET /jobs/{id}/executions?limit=`.

### Claim, lease, dispatch

The scheduler claims a due job with an atomic conditional update, an optimistic lock on `status`:

```sql
UPDATE jobs SET status='executing', execution_id=gen_random_uuid(),
       locked_until = now() + interval '5 minutes'
WHERE job_id = :id AND status='active' AND next_run_at <= now()
RETURNING execution_id;   -- 0 rows means someone else claimed it
```

The claim is a **lease**, not ownership: the job is leased for 5 minutes. The `execution_id` is stable, carried as the Kafka key and into the webhook payload. Workers gate on `SETNX execution:{execution_id} running EX 3600` and skip duplicates. A crash between publish and status update still double-dispatches, but the duplicate carries the same `execution_id`, so it becomes a no-op. The final dedupe of side effects belongs to the callback target, which can check the `execution_id`, since only it can truly dedupe its own effects. (Idempotency design: [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).)

### Sweeper and heartbeats

Workers heartbeat every 5 s. A sweeper reclaims executions only when **both** `locked_until < now()` and the heartbeat is stale (over 30 s). Reclaiming a slow but alive worker is exactly how "at-least-once" becomes "two running concurrently". Long jobs extend their lease with each heartbeat.

### Scaling 10M jobs: windowed look-ahead

Per-second `WHERE next_run_at <= now()` against all active jobs is the wrong access pattern. Instead:

1. Range-partition `jobs` by `next_run_at`, with an index on `(next_run_at, status)` per partition, so only the current partition is scanned and retiring history is a partition drop.
2. Once a minute the leader reads the next 60 seconds of due jobs (60x fewer queries) and hands them to a time-bucketed structure (Kafka partition = `scheduled_second % 60`, or a Redis sorted set `ZADD jobs:pending <run_at> <job_id>` polled with `ZRANGEBYSCORE`) that fires each at its second. The database no longer carries timing precision.
3. HA: three scheduler instances; only the leader (a Postgres advisory lock `pg_try_advisory_lock`, or ZooKeeper/etcd ephemeral node, see [Distributed Locks](../../02-building-blocks/04-coordination/02-distributed-locks.md) and [ZooKeeper Internals](../../04-advanced-topics/03-internals/10-zookeeper-internals.md)) dispatches; followers take over within about 5 s. A paused leader (long GC, VM freeze) can wake up believing it still holds the lock, so every leader write carries a **fencing token** (the lock's monotonically increasing epoch, or the advisory-lock session's generation stored in a `scheduler_epoch` row), and the claim UPDATE rejects tokens older than the current epoch. Poll-based scheduling trades up to 1 s of jitter for far less coordination than a timer per job. To go beyond one leader, shard jobs by `hash(job_id) % K` with one leader per shard.

After dispatch, the scheduler advances `next_run_at` to the next cron fire time, computed from the expression and the job's time zone (state the DST policy for skipped or repeated local times explicitly).

### Retries as re-inserted jobs

A failed execution is simply re-inserted as a due job with `next_run_at = now() + backoff`, so the normal pick-up loop handles retries with no new machinery:

```text
PENDING -> EXECUTING -> SUCCESS
                     -> FAILED (attempt < max) -> PENDING (delayed)
                     -> DEAD   (attempt = max) -> DLQ topic
```

`delay = base * 2^(attempt-1)`, capped, with **jitter** (`random.uniform(0, delay)`): without it every job that failed against a downed dependency retries at the same instant and re-DDoSes it as it recovers. The DLQ gives a terminal, observable state instead of infinite silent retries.

| Concern | Mechanism |
|---|---|
| Two schedulers fire one job | Atomic claim plus leader lock |
| Crash after publish | Stable `execution_id`, worker SETNX, idempotent target |
| Worker dies mid-job | Lease plus heartbeat, sweeper requeue |
| Thundering retries | Exponential backoff with jitter, DLQ |
| Midnight spike | Look-ahead window, prefetch, autoscaled workers |

## 3. Worked Numerical / Trace Example

(Source numbers conflicted: 10M active jobs / 100K exec per second in the NFRs versus 100M jobs/day in the estimate; below both are reconciled.)

**Rates.** 100M executions/day / 86,400 = 1,157/s average. A 10x peak is 11.6K/s, and the NFR burst (monthly billing at midnight) is 100K/s for a short window. Record size about 500 B: 100K x 500 B = 50 MB/s during the burst, fine for Kafka; sustained DB writes at 11.6K/s x about 3 writes (claim, start, finish) = about 35K writes/s needs a partitioned or sharded Postgres with batched updates.

**Storage.** 100M x 500 B = 50 GB/day; 30-day retention = 1.5 TB, daily partitions so purge is `DROP PARTITION`.

**Look-ahead.** Per-second polling = 86,400 queries/day against the hot partition; per-minute windows = 1,440. A window at average rate holds 1,157 x 60 = about 70K pending jobs; in a Redis sorted set at about 100 B each that is about 7 MB. At the 100K/s burst a one-minute window is up to 6M jobs, which the leader must page in batches (LIMIT 1000-10000) and spread across Kafka partitions; this is why prefetch a minute ahead matters.

**Workers (Little's law).** Concurrency = arrival rate x duration. Short HTTP jobs averaging 1 s at 100K/s need 100K in flight; I/O-bound workers at about 100 concurrent each means about 1,000 workers. If average duration is 5 minutes at the 1,157/s average rate, in-flight is 1,157 x 300 = about 347K executions, which at 100 per worker is about 3,500 workers. The old estimate of "1M concurrent / 8 threads = 125K machines" assumed one thread per queued job; queued jobs cost no worker.

**Trace.** t=08:59:00 the leader reads jobs due 09:00:00-09:00:59. Job J (`0 9 * * 1-5`) is claimed (execution E1, lease until 09:05), published with key E1, `next_run_at` advanced to next weekday 09:00. Worker W1 SETNX-wins E1, POSTs the webhook with `execution_id=E1`, heartbeats every 5 s. W1 dies at 09:00:20. Heartbeat stales at 09:00:50 but the lease runs to 09:05, so the sweeper waits; at 09:05 it resets E1 and re-dispatches as attempt 2 with the same `execution_id`, so a target that already handled E1 safely ignores it.

## 4. Minimal Code / Config / Execution Pattern

```sql
CREATE TABLE jobs (
  job_id       TEXT        NOT NULL,
  name         TEXT        NOT NULL,
  schedule     TEXT,                       -- cron expression or NULL for one-off
  payload      JSONB       NOT NULL,
  status       TEXT        NOT NULL DEFAULT 'active',  -- active|executing|paused|cancelled
  execution_id UUID,
  locked_until TIMESTAMPTZ,
  next_run_at  TIMESTAMPTZ NOT NULL,
  max_attempts INT         NOT NULL DEFAULT 3,
  PRIMARY KEY (job_id, next_run_at)
) PARTITION BY RANGE (next_run_at);

CREATE TABLE jobs_2026_06 PARTITION OF jobs
  FOR VALUES FROM ('2026-06-01') TO ('2026-07-01');
CREATE INDEX idx_jobs_due ON jobs (next_run_at, status);

CREATE TABLE job_executions (
  execution_id UUID PRIMARY KEY,
  job_id       TEXT        NOT NULL,
  scheduled_at TIMESTAMPTZ NOT NULL,
  attempt      INT         NOT NULL DEFAULT 1,
  status       TEXT        NOT NULL,       -- executing|success|failed|dead
  worker_id    TEXT,
  last_heartbeat TIMESTAMPTZ,
  UNIQUE (job_id, scheduled_at, attempt)   -- one row per slot and attempt
);
```

```python
import random
from datetime import datetime, timedelta, timezone


def next_retry_at(attempt: int, base: float = 2.0, cap: float = 300.0) -> datetime:
    delay = min(base * (2 ** (attempt - 1)), cap)
    delay = random.uniform(0, delay)          # full jitter
    return datetime.now(timezone.utc) + timedelta(seconds=delay)


def claim_batch_sql() -> str:
    # Many pollers can claim disjoint batches without blocking each other.
    return (
        "UPDATE jobs SET status='executing', execution_id=gen_random_uuid(), "
        "locked_until=now()+interval '5 minutes' "
        "WHERE (job_id, next_run_at) IN ("
        "  SELECT job_id, next_run_at FROM jobs "
        "  WHERE status='active' AND next_run_at<=now() "
        "  ORDER BY next_run_at LIMIT 1000 FOR UPDATE SKIP LOCKED) "
        "RETURNING job_id, execution_id"
    )


def claim_sql() -> str:
    return (
        "UPDATE jobs SET status='executing', execution_id=gen_random_uuid(), "
        "locked_until=now()+interval '5 minutes' "
        "WHERE job_id=%s AND status='active' AND next_run_at<=now() "
        "RETURNING execution_id"
    )


def run_worker_once(redis, execute, execution_id: str) -> bool:
    if not redis.set(f"execution:{execution_id}", "running", nx=True, ex=3600):
        return False                          # duplicate dispatch: skip
    execute(execution_id)
    return True
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Duplicate execution | Job ran twice for one slot | Crash after publish, or premature reclaim | Stable execution_id, worker SETNX, lease plus heartbeat, idempotent target |
| Missed job | 09:00 job never ran | Leader died, no failover, or scheduler lag | Leader TTL about 5 s, followers, catch-up scan of overdue jobs, misfire policy |
| Concurrent run of slow job | Two instances overlap | Lease too short, sweeper ignored heartbeat | Heartbeat-extended lease, require both conditions |
| Retry storm | Dependency re-collapses on recovery | Synchronized backoff | Jitter, cap, circuit breaker, DLQ |
| Midnight spike | Dispatch lag of minutes | 100x jobs due same second | Prefetch look-ahead, spread with jitter window, autoscale, priority lanes |
| Hot DB partition | Claim latency grows | One partition takes all claims | Batch claims, `FOR UPDATE SKIP LOCKED`, shard by job_id |
| Clock skew / DST | Fires an hour off | Local-time cron math | Store UTC plus time zone, explicit DST policy |
| Zombie lock | Job stuck in `executing` | Lease never expires or sweeper down | Lease expiry plus monitored sweeper |

**What breaks first in practice:** correlated spikes (everyone schedules at :00) and the claim write path on the database, not the average rate. Spread schedules with a small deterministic jitter, claim in batches with `SKIP LOCKED`, and alert on miss rate (actual minus scheduled time) rather than only error rate.

## 6. Interview Angles

**[Easy] What is at-least-once versus exactly-once execution, and what happens when a worker crashes?**
At-least-once guarantees a run but may repeat; exactly-once is not achievable across a side effect. A crashed worker's lease and heartbeat lapse, the sweeper requeues the execution, and the idempotent job absorbs a possible repeat.
**Cross-questions to expect:** How does the sweeper know the worker is dead? What if the worker is just slow?
**Trap:** Promising exactly-once.

**[Medium] How do you stop two scheduler instances from dispatching the same job?**
Defense in depth: one leader via advisory lock or ZooKeeper ephemeral node, an atomic conditional-UPDATE claim as backstop for leader overlap, and a stable `execution_id` that makes duplicate dispatch a no-op downstream.
**Cross-questions to expect:** What if the old leader pauses (GC) and wakes up after losing the lock? (Fencing token / the claim UPDATE protects.) How do you use `SKIP LOCKED`?
**Trap:** Trusting a Redis lock alone for correctness.

**[Hard] Design for 10M jobs and a 100x spike at midnight.**
Partition by `next_run_at`, read a 60 s look-ahead window, push to a time-bucketed queue, shard the leader by `job_id` hash, prefetch before the spike, autoscale workers on queue depth (Little's law), apply priority and per-tenant rate limits, and spread low-priority jobs with jitter.
**Cross-questions to expect:** How do you guarantee the 1 s accuracy during the spike? How do you handle a misfire (scheduler was down)? Fire-once-late versus skip versus fire-all?
**Trap:** Scaling by adding more pollers; they contend on the same rows.

**[Hard] The leader pauses for 40 s of GC and a new leader is elected. What stops the old one from double-dispatching?**
The lock alone cannot, since the old leader does not know it lost it. Two backstops: a fencing token checked at the database (writes from an older epoch are rejected), and the atomic conditional claim, where the `status='active'` predicate fails for any job the new leader already claimed. Anything that slips through still carries the stable `execution_id`, so workers and targets dedupe it.
**Cross-questions to expect:** How long should the leader TTL be relative to worst-case GC? Why not rely on clocks? Does Redis Redlock fix this?
**Trap:** Believing a TTL lock is safe without a fencing token (see Kleppmann's critique of Redlock).

**[Hard] Where is the weakest link in the end-to-end guarantee?**
The side effect at the callback target: scheduler and queue can dedupe on `execution_id`, but only the target can make its own effect idempotent. If it cannot, use an outbox-style transactional record on the target or accept at-most-once for that job type. See [Outbox Pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md).
**Cross-questions to expect:** How do you make a payment webhook idempotent? How long do you retain execution ids?
**Trap:** Believing Kafka transactions cover the external HTTP call.

## 7. Takeaways & Connections

- Exactly-once is impossible; at-least-once dispatch plus idempotent execution is the contract.
- A claim is a lease, reclaimed only on expired lease and dead heartbeat.
- Change the access pattern (windowed look-ahead, partitioned table), not just the query.
- Retries are re-inserted jobs; jitter and a DLQ keep them safe and observable.

Related: [Distributed Locks](../../02-building-blocks/04-coordination/02-distributed-locks.md) · [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md) · [Consensus Algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md) · [Raft leader election lab](../../labs/06_raft_leader_election.py) · [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md) · [Overload Control](../../03-scaling/06-overload-control-and-timeouts.md) · [ZooKeeper Internals](../../04-advanced-topics/03-internals/10-zookeeper-internals.md) · [Distributed Message Queue](distributed-message-queue.md) · [Unique ID Generator](../01-easy/unique-id-generator.md) · [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md) · [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md)
