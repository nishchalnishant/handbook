---
module: "System Design / HLD Problems"
topic: "Design GitHub (Code Repository Hosting)"
subtopic: "Git object storage, fork networks, trigram code search, PR merge atomicity, webhook and CI fan-out"
prerequisites: ["../01-easy/web-crawler.md", "dropbox-sync.md"]
difficulty: "advanced"
tags: ["hld", "github", "git", "code-search", "trigram", "pull-requests", "webhooks", "ci-cd"]
status: "unread"
---

# Design GitHub (Code Repository Hosting)

Asked at Microsoft, GitLab, Atlassian, and Amazon. The problem looks like "file storage plus a web UI", but Git's content-addressed object model, fork sharing, regex code search, and push-triggered fan-out each need a specific answer.

```mermaid
flowchart LR
    DEV["Developer"] -->|"git push / clone (SSH, HTTPS)"| FE["Git Frontend (auth + routing)"]
    FE -->|"consistent hash on repo_id"| RS["Repository Server (bare repo)"]
    RS -->|"hot objects"| NFS["Local SSD / NFS"]
    RS -->|"cold packfiles"| S3["Object Store"]
    RS -->|"post-receive hook"| K["Kafka (push-events)"]
    K --> WH["Webhook Delivery"]
    K --> IDX["Search Indexer"]
    K --> CI["CI Job Queue"]
    IDX --> ES["Trigram / Search Index"]
    RS --> PG["PostgreSQL (repos, PRs, issues)"]
```

## 1. The Problem & Intuition

Developers store Git repositories in the cloud, collaborate through pull requests, search code, and trigger CI/CD. The functional scope is: create, clone, push, and pull repositories; open, review, and merge pull requests; full-text and regex code search; issues; releases and tags (zip/tarball archives); and webhooks that connect pushes to CI.

The scale targets used throughout this lesson are 100M repositories, 50M active developers, 1B git operations/day, and 10M CI pipeline runs/day. Latency goals are `git clone` of a 100 MB repo under 10 s, `git push` under 5 s, and code search under 1 s. Availability is 99.99% for pushes. One hot spot dominates the tail: 1,000 concurrent clones of a famous repo (the Linux kernel at release time).

Three naive designs fail quickly:

1. **Copy repositories on fork.** Forking the kernel would copy gigabytes and make forks slow and expensive. Millions of forks would multiply storage.
2. **Index source as words in a standard inverted index.** Developers search for `def connect`, `->`, `x.y[i]`, or a regex. A word tokenizer drops punctuation and cannot answer substring or regex queries.
3. **Call webhook URLs synchronously inside the push.** Customer endpoints are slow or down. A push that waits on them becomes unreliable.

The mental model is that Git is already a content-addressed key-value store (every blob, tree, and commit is keyed by the hash of its content). The system exploits that property. It does not rebuild it.

## 2. First-Principles Mechanics

### Core entities

| Entity | Key fields |
|---|---|
| `Repository` | repo_id, owner_id, name, is_private, default_branch, storage_node, size_bytes, network_id |
| `Ref` (branch/tag) | repo_id, name, head_sha, is_protected |
| `PullRequest` | pr_id, repo_id, title, author_id, head_branch, base_branch, status, merge_started_at |
| `PRReview` | review_id, pr_id, reviewer_id, body, state (approved or changes_requested) |

Commits, trees, and blobs are not DB rows. They live as Git objects in packfiles. The DB holds only metadata: about 100B commits at 1,000 commits per repo would be unmanageable as rows, and Git already stores them well.

### Storage, routing, and forks

Git content-addresses every object by the hash of its content, so identical files across repositories share one blob. Objects are grouped into zlib-compressed packfiles in which each object may be stored as a delta against a similar one, so a 500 MB working history can fit in a pack of roughly 50 MB.

Repositories are routed to storage nodes by consistent hashing on `repo_id`, with a small replica set per shard for HA. Hot repos stay on fast local storage (SSD or NFS) for direct filesystem reads. Cold repos live as packfiles in the object store and are warmed on the first clone. Very large monorepos get dedicated high-capacity servers.

A fork is not a copy. The fork shares a **fork network** (one object pool) with its parent and gets its own ref namespace. A push to the fork writes only the genuinely new objects, which is why forking is near-instant regardless of repo size. The cost is a hazard that content-addressing creates. Shared objects cannot be deleted naively. A commit made in a private repo and pushed to a fork becomes reachable across the network, so garbage collection and access checks must reason over the whole fork network, not one repo.

Durability for the repo servers themselves cannot rely on one disk. GitHub's published DGit (later Spokes) design keeps three replicas of each repository on different file servers and applies a ref update only when a quorum of replicas agree, so a push survives the loss of a node and reads can be served from any up-to-date replica. The generic version of that argument is in [Replication](../../02-building-blocks/03-data-partitioning/02-replication.md). Clones of huge repos are made cheaper by partial clone (`--filter=blob:none` fetches commits and trees now and blobs on demand) and by serving pre-built packs, with pack bitmaps letting the server answer "which objects does the client lack" without walking the whole graph.

### Code search: trigram candidate filtering

A word-based inverted index fails on code. The solution is a trigram index, which maps every 3-character substring to the files (and positions) containing it. A query such as `/def\s+connect/` is decomposed into required trigrams (`def`, `con`, `onn`, `nne`, `nec`, `ect`), the posting lists are intersected, and the exact regex runs only on the surviving candidate files. The trigram index is a cheap candidate filter. The regex verification is the real matcher. Trigram indexes are large and costly to rebuild, so indexing is incremental: a push event on Kafka makes an indexer upsert only changed files.

### Merge atomicity and branch protection

Two people clicking "Merge" is a metadata race, solved by a compare-and-set on the PR row (`UPDATE ... WHERE status='open'`, zero rows means you lost). Branch protection (required status checks, required reviews, signed commits, no force-push) must be enforced in the server-side `git-receive-pack` hook, not just in the UI. The UI is advisory, and `git push --force` goes straight to the Git endpoint. Merge strategies are merge commit (`--no-ff`, preserves history), squash (one commit, linear), and rebase (replay on base, linear, no merge commit).

### Webhooks and CI fan-out

A push commits to the repo, then a post-receive hook publishes a `push-events` record to Kafka. Independent consumers (webhook delivery with retry and exponential backoff, search indexer, PR status updater, CI scheduler) react at their own pace. The push never waits on them, and a slow consumer cannot lose or block work. Delivery is at-least-once, so receivers must be idempotent (see [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md)).

| Concern | Naive | Chosen design | Why |
|---|---|---|---|
| Fork | Copy objects | Shared object pool per fork network | Instant fork, dedup |
| Cold storage | All on NFS | Hot on SSD/NFS, cold packs in object store | Tier by clone frequency |
| Code search | Word index | Trigram index + regex verify | Substring/regex support |
| Merge race | App lock | CAS on PR row | Exactly one merger wins |
| Protection | UI check | `git-receive-pack` hook | Force-push cannot bypass |
| Webhooks | Sync HTTP in push | Kafka + retrying delivery service | Isolate slow endpoints |
| CI clone | Full clone | Shallow clone (depth=1) | ~10x less bandwidth |

## 3. Worked Numerical / Trace Example

Inputs: 100M repos, 50M DAU, 1B git ops/day, 10M CI runs/day.

**Git operation throughput**

- 1B / 86,400 s = about 11,574 ops/s average.
- Mix of 60% reads, 30% pushes, 10% API: pushes = 11,574 x 0.30 = about 3,472/s.
- At 1.5 webhooks per push: 3,472 x 1.5 = about 5,208 webhook events/s.

**Repository storage**

- 100M repos x 50 MB average (packed) = 5 PB raw. With 3x replication, about 15 PB physical.
- About 10K very large repos (monorepos) x 50 GB = 500 TB, so a tiny fraction of repos holds about 10% of the bytes.

**Clone bandwidth**

- 10% of 50M DAU clone daily = 5M clones x 50 MB = 250 TB/day.
- 250 TB / 86,400 s = about 2.9 GB/s sustained, which must be absorbed by edge/CDN caching plus pack reuse.
- Pack generation (`git pack-objects`) is CPU-bound, roughly 200 ms of CPU for a 50 MB pack, so popular repos need cached packs rather than recomputation per clone.

**CI fleet**

- 10M / 86,400 = about 115 pipeline starts/s.
- At 5 minutes (300 s) each: 115 x 300 = about 34,700 concurrent jobs (Little's law).
- At 4 vCPUs per job: about 139,000 vCPUs.
- Full clones at 50 MB: 115 x 50 MB = 5.75 GB/s. Shallow clones at about 5 MB: 115 x 5 MB = 575 MB/s, a 10x saving.

**Metadata DB**

- 100M repos x 5 open PRs = 500M PR rows x 2 KB = about 1 TB, easily sharded by `repo_id`.

**Code search sizing**

- About 50 TB of source compresses to roughly 10 TB of index. At 20 GB per node that is about 500 nodes, queried in parallel.

**Trace: two merges race.** Both requests run the CAS update. Request A sets `status='merging'` and gets one row back. Request B matches zero rows and returns 409. A performs the Git merge, updates the base ref (rejected by the hook if protection rules fail), and sets `status='merged'`. A post-merge event then fans out to deploy, notify, issue-close ("Fixes #456"), and reindex consumers.

**Design consequences.** Object storage keyed by `repo_id + sha` maps Git's content-addressed model onto key-value semantics and avoids a POSIX filesystem at 5 PB. At about 3,500 pushes/s, parallel PUTs across prefixes are sufficient. Webhook calls must be async because 5,208 events/s to unreliable endpoints cannot sit on the push path.

## 4. Minimal Code / Config / Execution Pattern

```text
git clone https://github.com/owner/repo.git
  GET  /owner/repo.git/info/refs?service=git-upload-pack
  POST /owner/repo.git/git-upload-pack      (negotiation + pack data)

git push origin main
  POST /owner/repo.git/git-receive-pack     (refs + pack data)
```

```http
POST /api/v1/repos
{ "name": "my-project", "private": true }

POST /api/v1/repos/{owner}/{repo}/pulls
{ "title": "Add feature X", "head": "feature-x", "base": "main" }

GET /api/v1/repos/{owner}/{repo}/contents/{path}?ref=main
-> 200 { "type": "file", "content": "<base64>", "sha": "..." }

GET /api/v1/search/code?q=def+connect&repo=owner/repo&language=python
-> 200 { "items": [{ "path": "db/connection.py", "line": 42, "text": "..." }] }
```

```sql
CREATE TABLE pull_requests (
  pr_id            BIGINT PRIMARY KEY,
  repo_id          BIGINT NOT NULL,
  author_id        BIGINT NOT NULL,
  head_branch      TEXT NOT NULL,
  base_branch      TEXT NOT NULL,
  status           TEXT NOT NULL CHECK (status IN ('open','merging','merged','closed')),
  merge_started_at TIMESTAMPTZ,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_pr_repo_status ON pull_requests (repo_id, status);

-- Atomic merge claim: zero rows returned means another request won.
UPDATE pull_requests
SET status = 'merging', merge_started_at = now()
WHERE pr_id = :pr_id AND status = 'open'
RETURNING pr_id;
```

A sketch of the trigram candidate filter:

```python
import re
from collections import defaultdict

def trigrams(text):
    return {text[i:i + 3] for i in range(len(text) - 2)}

class TrigramIndex:
    def __init__(self):
        self.postings = defaultdict(set)
        self.files = {}

    def add(self, file_id, content):
        self.files[file_id] = content
        for t in trigrams(content):
            self.postings[t].add(file_id)

    def search(self, literal, pattern):
        required = trigrams(literal)
        candidates = None
        for t in required:
            ids = self.postings.get(t, set())
            candidates = ids if candidates is None else candidates & ids
            if not candidates:
                return []
        rx = re.compile(pattern)
        return [f for f in (candidates or ()) if rx.search(self.files[f])]

idx = TrigramIndex()
idx.add(1, "def connect(host): pass")
idx.add(2, "def disconnect(): pass")
print(idx.search("def connect", r"def\s+connect"))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Hot repo clone storm | Repo server CPU saturated, clones time out | Every clone recomputes `pack-objects` | Cache packs, serve via CDN/edge, read replicas, partial/shallow clone |
| Protected branch bypass | Force-push rewrites `main` | Protection enforced only in UI | Enforce in `git-receive-pack` hook |
| Double merge | Two merges or corrupted PR state | No atomic claim | CAS on `status='open'`; reconcile stuck `merging` rows with a timeout |
| Webhook storm / slow endpoint | Delayed or lost deliveries | Sync delivery in push path | Kafka, per-endpoint retry with backoff and circuit breaker, idempotent receivers |
| Stale search results | New code not searchable | Indexer lag or crashed consumer | Incremental index from push events, lag alarms, periodic reconciliation |
| Fork network GC leak | Private commit becomes reachable via fork | Shared object pool crosses visibility | Network-wide GC with reachability and ACL awareness |
| Large-file bloat | Repos exceed limits, slow clones | Binaries in history | Git LFS pointers, size limits, partial clone |
| Search index too large | Cost and rebuild times balloon | Trigram of every file | Skip binaries/vendored dirs, shard by repo, per-push incremental updates |

**What breaks first in practice:** the hot-repo clone path and CI clone bandwidth. Pack generation is CPU-heavy and a single popular repo can saturate its shard. Pack caching, shallow clones for CI, and read replicas are the first mitigations. After that, search-index lag is the user-visible symptom.

## 6. Interview Angles

**[Easy] What is the difference between `git clone` and `git pull`, and what happens when two people push to the same branch?**
`clone` creates a full local copy. `pull` is `fetch` plus merge of new remote commits. A push is a ref update: the server accepts it only if it is a fast-forward of the current head, otherwise the second pusher is rejected and must fetch and rebase or merge.
**Cross-questions to expect:** What is a bare repo? What does a ref actually store?
**Trap:** Describing Git as storing diffs. It stores snapshots (trees) and compresses via delta packing as a storage optimization.

**[Medium] How does GitHub store 100M repositories efficiently, and why is forking nearly instant?**
Git objects are content-addressed, so duplicates share one object. Packfiles delta-compress. Forks join the parent's fork network, an object pool shared across repos, with a separate ref namespace, so a fork copies only refs and a push adds only new objects. Hot repos stay on fast storage, cold ones become packfiles in an object store.
**Cross-questions to expect:** How do you garbage-collect safely in a shared pool? What if a private repo's object becomes reachable from a public fork?
**Trap:** Saying a fork copies the repo. The hazard of shared pools (GC and visibility across the network) is the real depth.

**[Hard] Design code search over about 50 TB of source with sub-second substring and regex queries.**
A trigram index maps 3-grams to posting lists of (file, position). A query decomposes into required trigrams, the postings are intersected, and the exact regex runs only on the candidates. Shard the index by repo (about 500 nodes at 20 GB each), scatter-gather in parallel, and update incrementally from Kafka push events. Apply ACL filtering at query time so private repos never leak.
**Cross-questions to expect:** How do you handle very short or very common trigrams? How do you keep index lag low? What about a rename or force-push?
**Trap:** Proposing a default Elasticsearch word analyzer. It cannot serve regex or punctuation queries.

**[Hard] Two reviewers click merge at once, and someone force-pushes to `main`. What guarantees hold, and where?**
The merge race is solved with a CAS on the PR row so exactly one request proceeds. The force-push is blocked by the receive hook, because the web UI is not a security boundary. Post-merge effects are published as events, so consumers cannot block or lose the merge.
**Cross-questions to expect:** What if the merger crashes while in `merging`? How do inline PR comments survive rebases and force-pushes?
**Trap:** Enforcing protection only in the web app, or holding a distributed lock across the whole merge.

## 7. Takeaways & Connections

- Git's content addressing gives dedup and instant forks for free. The work is tiering storage and handling cross-fork GC and visibility.
- Route by consistent hash on `repo_id`, replicate per shard, and cache packs for hot repos.
- Code search needs trigrams as a candidate filter plus an exact verify pass, not a word index.
- Enforce merge atomicity in metadata and branch protection in the receive hook. Fan out side effects through Kafka with idempotent consumers.
- Reference lessons: [Storage Fundamentals](../../01-foundations/02-hardware-and-networking/01-storage-fundamentals.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Elasticsearch Internals](../../04-advanced-topics/03-internals/09-elasticsearch-internals.md), [Consistency & Conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md), [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).
- Practice next: [Object Storage](object-storage.md) (the cold tier for packfiles), [Distributed Message Queue](distributed-message-queue.md) (the push-events backbone), [Dropbox Sync](dropbox-sync.md) (content-addressed chunks, same dedup idea) and [Web Crawler](../01-easy/web-crawler.md).
- Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
