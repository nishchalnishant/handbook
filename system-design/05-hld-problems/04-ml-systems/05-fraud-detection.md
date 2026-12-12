---
module: "System Design / HLD Problems / ML Systems"
topic: "Fraud Detection"
subtopic: "Real-time scoring, streaming velocity features, class imbalance, label delay, rules plus model, review loop"
prerequisites: ["01-ml-system-design-framework.md", "../03-hard/payment-system.md"]
difficulty: "advanced"
tags: ["hld", "ml-systems", "fraud", "streaming", "imbalance", "label-delay", "rules-engine"]
status: "unread"
---

# Fraud Detection

```mermaid
flowchart LR
    TXN["Transaction request"] --> RULES["Rules engine (hard blocks, allow-lists)"]
    RULES --> FEAT["Feature assembly (online store + request)"]
    STR["Stream processor (Flink)"] --> VEL["Velocity counters (Redis)"]
    VEL --> FEAT
    FEAT --> MODEL["Model scoring (GBDT)"]
    MODEL --> POL["Policy layer (thresholds, amount, segment)"]
    POL -->|"approve"| OK["Approve"]
    POL -->|"challenge"| CH["Step-up auth (3DS / OTP)"]
    POL -->|"review"| HR["Human review queue"]
    POL -->|"block"| BL["Decline"]
    HR --> LBL["Labels"]
    CB["Chargebacks (30 to 90 days)"] --> LBL
    LBL --> TRN["Retraining"]
    TRN --> MODEL
    TXN --> STR
```

## 1. The Problem & Intuition

A [payment system](../03-hard/payment-system.md) must move money correctly; a fraud system decides, within the payment's latency budget, whether this payment is the legitimate owner of the card. Three properties make it unlike a recommender. The data is adversarial: fraudsters probe thresholds and adapt within days. Positives are extremely rare (0.1% of transactions). And the truth arrives late: a chargeback appears 30 to 90 days after the transaction, so the model always learns about the fraud pattern of two months ago.

**Scope.** A payments company with 5,000 TPS average, 15,000 peak, 100 ms p99 for the fraud decision, fraud rate 0.1% by count and 0.15% by value, average transaction \$60. A missed fraud costs the amount plus a \$15 chargeback fee; a false decline costs the margin plus lifetime-value damage, roughly \$10 to \$25 for most merchants. These asymmetries decide the thresholds, not 0.5.

## 2. First-Principles Mechanics

### Decision flow: rules plus model

Rules and the model coexist. Rules handle what must be deterministic: sanctions lists, blocked devices, allow-lists for trusted customers, and emergency responses to a live attack (block this BIN range now) that cannot wait for retraining. The model handles the fuzzy middle. The policy layer maps a score to an action with three thresholds: below `t1` approve, between `t1` and `t2` challenge (3-D Secure or OTP) which converts uncertainty to evidence, between `t2` and `t3` send to review, above `t3` decline. Thresholds are set by expected cost: decline when `p * loss > (1 - p) * false_decline_cost`.

### Streaming velocity features

The strongest fraud signals are behavioral counts across short windows: transactions by this card in the last 1 minute, 1 hour, 24 hours; distinct merchants per device in 10 minutes; distinct cards seen from one IP; total amount by this account in 24 hours. A Flink job keyed by entity maintains tumbling or sliding windows and writes to Redis. Sliding windows use a sorted set of event timestamps or bucketed counters (60 one-minute buckets for a one-hour window), trading precision for memory. Features must include the current transaction itself carefully: at scoring time the counter is read before updating, while at training time the replay must exclude the current event, otherwise count features are off by one and the model learns a feature that is unavailable online.

Graph features capture rings: shared devices, phones or addresses between accounts. A nightly graph job computes connected-component risk and writes it to the online store; real-time lookups are limited to one hop.

### Class imbalance

At 0.1% positives, accuracy is useless. Use PR-AUC and recall at fixed false-positive rates (for example recall at 1% review rate). Training options: class weights, negative down-sampling (with probability correction as in [ad click prediction](04-ad-click-prediction.md)), and gradient-boosted trees, which handle skew well. Avoid SMOTE on high-dimensional categorical data; synthetic points are rarely realistic transactions.

### Label delay and maturity

Training sets must be built from matured cohorts. A transaction from last week has few fraud labels yet, not because it is clean but because chargebacks have not arrived. Training on it teaches the model that recent patterns are safe. Solutions: train on data at least 60 to 90 days old for chargeback labels; add faster partial labels (customer disputes within a day, issuer decline codes, analyst decisions) as weaker supervision; and monitor recent performance on those fast labels. Newer attack patterns are caught by anomaly detection and rules while the supervised model catches up.

### Human review loop

Reviewers handle the uncertain band at 50 cases per hour each. Their decisions are the highest-quality labels and are biased toward borderline cases; keep a random 1 to 2% audit sample of approved traffic to estimate true fraud rate and measure what the model misses. Queue prioritization uses expected loss (score times amount) so \$900 cases are reviewed before \$5 ones.

## 3. Worked Numerical / Trace Example

**Volume:** 5,000 TPS x 86,400 = 432M transactions/day, 432k fraud (0.1%).

**Threshold math.** Average fraud loss: \$60 + \$15 = \$75. False decline cost: \$15. Decline when `p * 75 > (1 - p) * 15`, so `p > 15 / 90 = 0.167`. Suppose the model at threshold 0.167 catches 70% of fraud with a 0.3% false-positive rate. Daily: caught 302k frauds (saves \$22.7M), missed 130k (loses \$9.7M), false declines 0.3% x 431.6M = 1.29M x \$15 = \$19.4M. Net benefit looks marginal, which tells you to add the challenge step: sending the band to step-up auth recovers a large share of false positives at the cost of friction, making the economics work. Always do this arithmetic out loud.

**Feature store sizing:** 200M active cards x 4 windows x 3 counters x 8 bytes = about 19 GB; add device and IP keys, about 60 GB total in Redis with replication.

**Trace.** Card c9 submits \$480 at 02:14. Rules pass. Redis returns: txns last 1 min = 3, last hour = 7 (typical 0.2), distinct merchants last hour = 6, device age 2 min. Request features: amount 8x card average, foreign IP. GBDT scores 0.74. Policy: above `t3 = 0.7`, decline; the event goes to Kafka, the counters update, the decision and feature vector are logged for training.

**Latency:** feature fetch 10 ms, inference 5 ms (500-tree GBDT, about 100 microseconds with a compiled library), rules 5 ms, overhead 20 ms, total about 40 ms.

## 4. Minimal Code / Config / Execution Pattern

```python
import time
from collections import defaultdict, deque

class VelocityCounter:
    """Sliding-window event counter per key (in memory; production uses Redis ZSET or buckets)."""
    def __init__(self, window_s):
        self.window_s = window_s
        self.events = defaultdict(deque)

    def count(self, key, now=None):
        now = now if now is not None else time.time()
        q = self.events[key]
        while q and q[0] <= now - self.window_s:
            q.popleft()
        return len(q)

    def add(self, key, now=None):
        self.events[key].append(now if now is not None else time.time())

def decide(p, amount, fraud_loss_fee=15.0, false_decline_cost=15.0):
    expected_loss = p * (amount + fraud_loss_fee)
    expected_friction = (1 - p) * false_decline_cost
    if expected_loss < 0.3 * expected_friction:
        return "approve"
    if expected_loss < expected_friction:
        return "challenge"
    return "review" if amount > 200 else "decline"

c = VelocityCounter(60)
for t in (0, 10, 20):
    c.add("card:9", t)
print(c.count("card:9", 30), decide(0.74, 480))
```

```sql
-- train only on matured labels
SELECT * FROM transactions t
LEFT JOIN chargebacks c USING (txn_id)
WHERE t.ts < current_date - INTERVAL '90 days';
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Label leakage via counters | Great offline recall, poor online | Replay includes current event in velocity counters | Compute features before applying the event |
| Immature labels | Recent data looks safe | Chargebacks not arrived | Mature cohorts, fast partial labels |
| Concept drift | Recall falls over weeks | Attackers adapt | Frequent retraining, rules for fast response, drift monitors |
| Review queue overflow | Backlog, analysts approve to clear | Threshold too wide | Prioritize by expected loss, dynamic thresholds by queue depth |
| Fail-open vs fail-closed | Outage lets fraud through or declines everything | Feature store or model unavailable | Rules-only fallback with tighter limits; decide per merchant risk |
| Feedback bias | Model only learns from declined and reviewed cases | Blocked transactions have no outcome | Random approve-sample audit, counterfactual logging |
| Stateful stream recovery | Counters wrong after Flink restart | Lost state | Checkpointing, replay from Kafka offsets |

What breaks first is usually the adversary: a new attack pattern appears, rules catch it hours after the first loss, and the model catches it weeks later after labels mature.

## 6. Interview Angles

**[Easy] Why isn't accuracy the right metric here?**
At 0.1% fraud, always predicting "legit" is 99.9% accurate and catches nothing. Use precision-recall: PR-AUC, recall at a fixed review capacity, and dollar-weighted loss. Cross-questions to expect: ROC-AUC versus PR-AUC under imbalance. Trap: quoting a high AUC without a cost framework.

**[Medium] How do you compute a "transactions in the last hour" feature online and offline so they match?**
One definition in a streaming job (Flink keyed by card, sliding window) writing to Redis for serving, and the same transform replayed over the event log for training, excluding the current event and using event time with watermarks, not processing time. Verify by logging the served feature vector and comparing distributions to the offline recomputation. Cross-questions to expect: late events, window precision versus memory, hot cards. Trap: computing offline with SQL on the final table, which includes later events.

**[Hard] Chargeback labels take 90 days. How do you keep the model current against a new attack?**
Layer defenses by speed. Rules and velocity thresholds respond in hours from analyst observations. An anomaly model (isolation forest or autoencoder on behavior features) flags novel patterns without labels. Fast proxy labels (customer disputes, issuer declines, analyst verdicts) feed a frequently retrained secondary model. The primary supervised model trains on matured 90-day data with extra weight on recent reviewed positives. Evaluate with a rolling cohort, reporting recall by label-age. Cross-questions to expect: how to avoid training on your own decisions, bias of reviewed cases. Trap: waiting for chargebacks.

## 7. Takeaways & Connections

- Thresholds come from an explicit cost matrix, not 0.5.
- Velocity features are the core signal and the main skew risk.
- Labels are late and biased; train on matured data and keep an audit sample.
- Rules, anomaly detection and supervised models work at different speeds; use all three.

Related: [payment system](../03-hard/payment-system.md), [framework](01-ml-system-design-framework.md), [feature store and training pipeline](08-feature-store-and-training-pipeline.md), [message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [overload control](../../03-scaling/06-overload-control-and-timeouts.md), [ml fraud case](../../../ml/13-system-design/cases/05-fraud-detection.md), [ml anomaly detection](../../../ml/03-classical-ml/09-anomaly-detection.md).
