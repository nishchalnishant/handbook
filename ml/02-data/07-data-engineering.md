---
module: "Data"
topic: "Data Engineering for ML"
subtopic: "Why the production treatment is the source of truth"
prerequisites: ["01-python-and-data-tooling.md", "02-data-processing-and-eda.md"]
difficulty: "intermediate"
tags: [data-engineering, leakage, feature-store]
status: "unread"
---

# Data Engineering for ML

```mermaid
flowchart LR
    raw["Raw events"] --> train["Training join as-of label time"]
    raw --> serve["Online feature read at request time"]
    train --> skew{"Same definition?"}
    serve --> skew
    skew -->|"No"| bug["Offline win, online miss"]
    skew -->|"Yes"| ok["One feature contract"]
```

## 1. The Problem & Intuition

A model that is right on a notebook extract and wrong in production usually did not forget the math. The training row and the serving row were different objects. Training saw a feature computed with future information, or with a daily batch job, while serving computed a thinner version inside a latency budget. Data engineering for ML is the discipline of making those two rows the same object.

The long treatment of pipelines, storage, quality checks, and backfills lives in [Data Engineering for ML at production scale](../13-production-ml/06-data-engineering-for-ml.md). This page is the reason that file exists.

## 2. First-Principles Mechanics

Three invariants decide whether a feature is safe to train on.

| Invariant | What it requires | What violates it |
|---|---|---|
| Point-in-time | Feature value is whatever was knowable at the label timestamp | Joining today's aggregate onto last year's label |
| Train-serve parity | The same definition runs offline and online | SQL in the warehouse, a hand-rolled lambda in the scorer |
| Idempotence | Replaying a day does not double-count | A job that appends without a partition overwrite |

Batch versus streaming is a freshness choice on top of those invariants, not a substitute for them. A Kappa pipeline that replays the log still leaks if the aggregation window looks past the label.

## 3. Worked Numerical / Trace Example

A user buys at 12:00. The label is "churned within 7 days," written at 12:00. The feature "purchases in the last 30 days" is correct only if it counts orders with `event_time <= 12:00`. An overnight job that builds the feature at 18:00 and joins it back onto the 12:00 label includes six extra hours. Suppose the true 30-day count at 12:00 is 2 and the 18:00 job reports 3. The model trains on 3. At serve time, a request at 12:00 again sees 2. The training row never occurred in production.

That single off-by-one-window join is enough to inflate AUC offline and then miss the SLA online. The fix is an as-of join, not a bigger model.

## 4. Minimal Code / Config / Execution Pattern

```python
def as_of_count(events: list[tuple[str, int]], label_time: int, window: int) -> int:
    """Count events in (label_time - window, label_time]. Times are unix seconds."""
    start = label_time - window
    return sum(1 for _user, ts in events if start < ts <= label_time)


events = [("u", 100), ("u", 200), ("u", 500)]
print(as_of_count(events, label_time=400, window=250))
```

The print is `2`. The event at `t = 500` is in the future relative to the label and must not count. The same function is what the serving path should call.

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Future leakage | Offline AUC jumps, online lift is zero | Feature job sees events after the label | As-of join on event time, not job time |
| Train-serve skew | Same user id, different feature vector | Two implementations of one definition | One SQL or one function, two sinks |
| Late data | Yesterday's feature changes today | Events arrive after the watermark | Bounded lateness plus a backfill partition |
| Non-idempotent backfill | Counts double after a retry | Append without overwrite | Partition overwrite keyed by feature date |

What breaks first in practice is the join, not the model class. [Production ML](../13-production-ml/README.md) is where orchestration, formats, and feature stores get the rest of the design.

## 6. Interview Angles

### [Easy] Why can a correct model still be wrong in production?

The features at scoring time are not the features the model trained on. Parity and point-in-time correctness are the first checks.

**Cross-questions to expect:** How would you prove a single row matches?

**Trap:** Blaming drift before you have shown the training row could have been served.

### [Medium] Walk through a leaking 30-day count.

If the label is at noon and the aggregate job runs at 6pm, any event in those six hours is future information. The as-of predicate is `event_time <= label_time` and `event_time > label_time - 30 days`.

**Cross-questions to expect:** What changes for a streaming feature with a 10-second watermark?

**Trap:** Using the job's processing time as if it were event time.

### [Hard] When is a feature store the wrong tool?

One batch model, one team, and features that are already a shared warehouse table do not need a second online store. The store pays for itself when many models must share a definition that is also served under a latency budget.

**Cross-questions to expect:** What do you keep if you refuse the store?

**Trap:** Adopting Feast or an equivalent as a synonym for "we do ML."

## 7. Takeaways & Connections

- Data engineering for ML is the contract between the training row and the serving row.
- Point-in-time joins and one feature definition remove the two leaks that masquerade as model bugs.
- Batch versus streaming chooses freshness after those invariants hold.
- Continue in [Data Engineering for ML at production scale](../13-production-ml/06-data-engineering-for-ml.md) and [Feature stores](../13-production-ml/07-feature-store-architecture.md).
- Feature construction itself is in [Feature engineering](04-feature-engineering.md).
