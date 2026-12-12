---
module: "System Design / HLD Problems"
topic: "Step 7: Interview Playbook"
subtopic: "Time budgets, checkpoints, recovery moves, and narration for running Steps 1-5 on a clock"
prerequisites: ["06-worked-example-end-to-end.md"]
difficulty: "intermediate"
tags: ["hld", "methodology", "interview", "pacing"]
status: "unread"
---

# Step 7: Interview Playbook

```mermaid
flowchart LR
    A["0-8 min: Requirements"] --> B["8-13: Capacity"]
    B --> C["13-20: API and data"]
    C --> D["20-32: Architecture"]
    D --> E["32-45: Deep dive"]
```

## 1. The Problem & Intuition

Each of the five steps is manageable alone. The interview adds a constraint none of them addresses: a clock. The most common failure is not missing knowledge but spending so long getting the diagram right that the deep dive is rushed or skipped, which removes the part that produces the strongest signal. Requirements and API design overrun most often because they feel comfortable (you are asking and answering, not committing to hard tradeoffs), so they need the hardest discipline.

The [worked example](06-worked-example-end-to-end.md) showed the chain without a clock. This lesson adds pacing to the derivation process. The phase content itself lives in the [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md); read its timeline first.

## 2. First-Principles Mechanics

### Time budget (45 minutes)

| Window | Step | Target artifact |
|---|---|---|
| 0-8 min | 1 Requirements | Numbered list, all 4 categories touched |
| 8-13 | 2 Capacity | QPS, storage, bandwidth, tier |
| 13-20 | 3 API and data | Endpoint table, entities, SQL/NoSQL decided |
| 20-32 | 4 Architecture | Full diagram, every box justified aloud |
| 32-45 | 5 Deep dive | One component, full four-ingredient answer |

For a 60-minute slot, add the extra 15 minutes to Step 5 (a second, shorter deep dive), never to Steps 1-3.

### Checkpoints and recovery

| Checkpoint | Question | If no |
|---|---|---|
| About 13 min | Numbered list and computed numbers? | Cut questions short; state assumptions |
| About 20 min | API table and data model with storage decided? | Name entities and storage only; go to the diagram |
| About 32 min | Diagram where every box is justified? | Stop adding boxes; four justified beat seven with three unjustified; move to Step 5 |
| About 40 min | Mechanism, failure mode, tradeoff stated? | Cut polish; finish the tradeoff sentence |

The recovery move always cuts scope in an earlier phase and never time from Step 5. "We ran out of time before the deep dive" reads as mid-level regardless of how clean the diagram was.

### Narration

Say the step you are in, not just the content: "a few scale questions before drawing", "that is about 1,500 QPS peak and low-TB, so tier X not Y", "each endpoint maps to a requirement", "[component] because [requirement or number]", "the real risk is [component] because [numbers]; let me go deep." It shows a process, not improvisation.

## 3. Worked Numerical / Trace Example

A 45-minute run on the read-it-later prompt, with the clock:

| Minute | What you do | Output |
|---|---|---|
| 0-7 | Four-category questions; write seven numbered lines | Requirements list |
| 7-12 | 50M/100,000 = 500 QPS; peak 1,500; 10 TB/day; 25 GB/day metadata | Numbers table, tier |
| 12-19 | Four endpoints; `202` for save; entities; object store for content | API + data |
| 19-30 | Draw LB, app, cache, DB, CDN, object store, queue, workers | Diagram with citations |
| 30-33 | Decide target (worker pool) aloud | Selection reasoning |
| 33-43 | Timeout, backoff, DLQ, per-domain cap, Little's-law sizing, tradeoff | Deep dive |
| 43-45 | One-line close restating the core tradeoff | Closing |

Checkpoint arithmetic: by minute 13 you should hold both a list and numbers (here: 12). By minute 32 the diagram is done (here: 30). Slack of two minutes absorbs one interviewer redirect.

## 4. Minimal Code / Config / Execution Pattern

A small timer to practice with, printing which step you should be in:

```python
import time

PLAN = [(8, "1 Requirements"), (13, "2 Capacity"), (20, "3 API+data"),
        (32, "4 Architecture"), (45, "5 Deep dive")]


def step_at(elapsed_min):
    for end, name in PLAN:
        if elapsed_min < end:
            return name
    return "Over time"


start = time.time()
elapsed = (time.time() - start) / 60
print(step_at(elapsed))
print(step_at(14), step_at(33), step_at(46))
```

Run it with a real clock during drills; being able to name the expected step at any minute is the instinct to build.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Elastic time | Requirements run to minute 15 | Comfortable phase | Hard 8-minute cap |
| Redrawing | 8 minutes polishing the diagram | Perfectionism | Messy-but-complete at minute 30 wins |
| Late target choice | Deep-dive time spent deciding what to dive on | No decision at diagram done | Pick the target the moment the diagram ends |
| No close | Answer ends on the diagram | Out of time | 15-second tradeoff restatement |
| Ignoring a redirect | Insisting on your plan | Over-attachment | Follow the interviewer's steer immediately |

What breaks first in practice is the deep dive: it is last, so every earlier overrun lands on it.

## 6. Interview Angles

**[Easy] How do you split 45 minutes?**
Model answer: 8 / 5 / 7 / 12 / 13 for requirements, capacity, API+data, architecture, deep dive; the deep dive gets the most time.
**Cross-questions to expect:** And for 60 minutes? (Extra time to the deep dive.)
**Trap:** Giving the diagram the majority.

**[Medium] You are at minute 32 and the diagram has seven boxes, three unjustified. What do you do?**
Model answer: stop adding, drop or justify the three (or label them "future, if X"), and move to the deep dive.
**Cross-questions to expect:** How do you decide which to drop? (The ones without a Step 1 or 2 citation.)
**Trap:** Continuing to polish.

**[Hard] The interviewer redirects at minute 10: "skip to architecture." How do you adapt without losing rigor?**
Model answer: follow immediately, state the two or three assumptions you have (scale, consistency, non-goals) in one sentence, do compact math inline as you place components, and keep the deep dive protected. The derivation survives; its ceremony does not.
**Cross-questions to expect:** What if they then ask for numbers? (Give them from your stated assumptions.)
**Trap:** Resisting the redirect.

## 7. Takeaways & Connections

- Budget: 8 / 5 / 7 / 12 / 13 minutes; extra time goes to the deep dive.
- Recovery cuts earlier phases, never Step 5; narrate the step you are in.
- Hand-off: turn this budget into habit with the timed prompts in [08-practice-drills.md](08-practice-drills.md), which apply the same five artifacts at 25, 40 and 60 minutes.
- Previous: [06-worked-example-end-to-end.md](06-worked-example-end-to-end.md). Framework: [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md); also [45-minute walkthrough](../../07-interview-templates/04-practice-and-prep/06-45-minute-walkthrough.md).
