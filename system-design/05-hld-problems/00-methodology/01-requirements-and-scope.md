---
module: "System Design / HLD Problems"
topic: "Step 1: Requirements and Scope"
subtopic: "Four-category requirement extraction, explicit non-goals, numbered requirement list"
prerequisites: ["../../07-interview-templates/01-frameworks/01-hld-template.md"]
difficulty: "intermediate"
tags: ["hld", "methodology", "requirements", "scoping"]
status: "unread"
---

# Step 1: Requirements and Scope

```mermaid
flowchart LR
    P["One-line prompt"] --> F["Functional (verbs)"]
    P --> S["Scale numbers"]
    P --> C["Constraints and non-goals"]
    P --> K["Consistency and availability"]
    F --> L["Numbered requirement list"]
    S --> L
    C --> L
    K --> L
    L --> N["Step 2: capacity math"]
```

## 1. The Problem & Intuition

This is the first step of the derivation chain laid out in the [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md), so there is no earlier lesson to build on, only a vague prompt. The prompt ("design Twitter", "design a ride-sharing app") is underspecified on purpose. Real systems do not ship with a spec, so someone has to produce one, and producing it is the first thing an interviewer evaluates. The failure this step prevents is the panic-freeze, or its opposite, the premature leap: a candidate who hears "bookmarking service" and immediately says "Kafka and Cassandra" has pattern-matched a memorized shape without knowing the scale, the consistency need, or what is out of scope. Every later step in this methodology (capacity, API, architecture, deep dive) must trace back to a line written here. If you cannot point to the requirement that justified a component, you are about to over-engineer it or fail to defend it.

The mental model is a fixed checklist, not free association. Four categories, asked every time, give you a script that works even on a prompt you have never seen. The running example for Steps 1 to 6 is a **read-it-later service** (Pocket/Instapaper-like): users save article URLs and read them later, offline.

## 2. First-Principles Mechanics

### The four categories

| Category | Question it answers | Typical outputs | Feeds |
|---|---|---|---|
| Functional | What must a user be able to do? | 5-8 verbs: save, list, mark read, view | Step 3 API |
| Scale / non-functional numbers | How big is it really? | DAU/MAU, read:write ratio, payload size, growth | Step 2 math |
| Constraints and non-goals | What are we NOT building? | Single vs multi-region, excluded features | Step 4 (justifies a smaller design) |
| Consistency and availability | What can be stale or down? | Read-your-writes? Seconds of lag OK? Downtime ever OK? Can a write ever be lost (durability)? Latency target (for example p99 under 300 ms)? | SQL vs NoSQL, replication choices |

Stop at 5-8 functional actions; more means you have not found the scope boundary yet. Get digits, not adjectives: "fast and scalable" is not a requirement, "10M users, 5 saves/user/day" is. Explicit non-goals are as valuable as features because "we scoped that out in requirements" is a defensible answer to "what about search?", whereas discovering the gap mid-diagram is not. Consistency is the category candidates skip most; leaving it unstated means you silently guessed CP or AP, and that single answer often decides SQL versus NoSQL before anything is drawn.

If the interviewer has no number in mind, state an assumption out loud ("I will assume 10M users unless you say otherwise") and move on. Indecision burns more time than a slightly wrong assumption you can revise. Also pin down the read:write ratio and who the users are (consumers on flaky mobile networks, or internal services), because both change the numbers in the next step: a 100:1 read-heavy system and a write-heavy telemetry sink share almost no architecture. Budget roughly 5-8 minutes for an easy or medium problem.

## 3. Worked Numerical / Trace Example

**Prompt:** "Design a Pocket/Instapaper-like service: users save article URLs to read later, offline."

| Category | Question | Answer |
|---|---|---|
| Functional | Core actions? | Save a URL, list saved articles, mark read, view the article even if the origin site goes down |
| Functional | Does offline mean storing a copy? | Yes, a cleaned readable version fetched at save time |
| Scale | Users and saves? | 10M users, about 5 saves/user/day |
| Scale | Article size? | About 50 KB of cleaned text; assume 200 KB average with images |
| Constraints | Multi-device sync? | Yes, read state must sync |
| Constraints | Out of scope? | Sharing, comments, full-text search (v1) |
| Consistency | Mark read on phone, laptop sees it when? | A few seconds is fine; eventual consistency OK |

The scale answers already imply one derived number: 10M users x 5 saves/day = 50M saves/day. Step 2 consumes that directly.

**The deliverable, a numbered list the interviewer can see:**

1. User saves a URL; the system fetches and stores a cleaned, readable copy.
2. User lists saved articles (paginated, most-recent-first).
3. User marks an article read/unread; state syncs across devices within a few seconds (eventual consistency acceptable).
4. User views article content offline-first, from the stored copy, never a live fetch of the origin.
5. Scale: 10M users, about 50M saves/day, about 200 KB average stored size.
6. Out of scope (v1): sharing, comments, full-text search.
7. Multi-region not specified; assume single-region for v1 and note the extension in the deep dive.

## 4. Minimal Code / Config / Execution Pattern

Writing the list down in a structured form keeps it honest. A requirements record you can sketch on the whiteboard (or in a doc) looks like this:

```yaml
service: read-it-later
functional:
  - id: F1
    action: "save url; fetch and store cleaned copy"
  - id: F2
    action: "list saved articles, cursor-paginated, newest first"
  - id: F3
    action: "mark read/unread; sync across devices"
  - id: F4
    action: "view stored copy offline-first"
scale:
  users: 10000000
  saves_per_user_per_day: 5
  avg_article_kb: 200
non_goals: ["sharing", "comments", "full-text search"]
consistency:
  read_state_sync: "eventual (seconds)"
  availability: "high; brief downtime tolerable (not payments)"
assumptions: ["single region for v1"]
```

Reading it back to the interviewer ("these are the seven things I will design against") is the checkpoint that locks scope.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Architecture too early | "We would use Kafka for..." while still gathering requirements | Pattern-matching instead of deriving | Park it; components belong in Step 4 |
| Functional-only questions | No consistency stated; CP/AP guessed mid-design | Skipping categories 3 and 4 | Touch all four categories every time |
| Nothing written down | Interviewer and you lose the thread | Verbal Q&A never became a list | Write a visible numbered list |
| Over-asking | 15 of 45 minutes gone before any math | Treating questions as the goal | Cap at 5-8 minutes; state assumptions |
| Missing non-goals | "What about search?" catches you out | Scope never bounded | Record explicit "will NOT support" lines |

What breaks first in practice is the consistency question. Candidates ask about features and scale, then reach the database choice with no basis for it. A close second is time: requirements feels comfortable (you are only asking), so it silently overruns.

## 6. Interview Angles

**[Easy] Why ask questions at all if the prompt seems clear?**
Model answer: the prompt is a seed, not a spec; the questions produce the numbered list that every later component must trace to. Narrate the category you are in ("a few scale questions before architecture") to show structure.
**Cross-questions to expect:** How many questions is enough? (Enough to start the math: 5-8 functional items.) What if the interviewer will not answer?
**Trap:** Asking only functional questions and never getting numbers.

**[Medium] The interviewer shrugs when you ask for DAU. What do you do?**
Model answer: state an assumption aloud ("10M users, 5 saves/day, revise me if off"), write it in the list, and proceed. A revisable assumption is cheaper than stalling.
**Cross-questions to expect:** How would a wrong assumption propagate? (Through QPS and storage; so keep the derivation visible.) Which assumption is riskiest?
**Trap:** Refusing to proceed without an exact figure.

**[Hard] Which single requirement answer most changes the architecture, and why?**
Model answer: the consistency expectation. "Own writes visible immediately" forces read-your-writes routing; "a few seconds is fine" permits async replication and avoids consensus machinery. It often decides SQL versus NoSQL before a box is drawn. Non-goals are the second lever: "no search" removes an entire index tier.
**Cross-questions to expect:** How does multi-region change this? What if the requirement is "never lose a write"?
**Trap:** Adding strong consistency "to be safe" when the requirement tolerated lag; over-building is graded like under-building.

## 7. Takeaways & Connections

- Four categories, every time: functional, scale numbers, constraints/non-goals, consistency/availability.
- The numbered list is the deliverable; every component later must cite a line in it.
- Non-goals are a defensive tool; assumptions stated aloud beat stalling.
- Hand-off: the scale lines (users, saves/day, article size, read:write) are the only inputs [02-capacity-estimation.md](02-capacity-estimation.md) is allowed to use; the functional lines become the endpoints in [03-api-and-data-model.md](03-api-and-data-model.md); the consistency line decides replication in [04-deriving-the-architecture.md](04-deriving-the-architecture.md). [06-worked-example-end-to-end.md](06-worked-example-end-to-end.md) shows all of that traced back to these line numbers.
- Framework and timeline: [01-hld-template.md](../../07-interview-templates/01-frameworks/01-hld-template.md). LLD analog: [problem decomposition](../../06-lld/00-methodology/01-problem-decomposition.md).
