---
module: "DevOps"
topic: "Git and Version Control"
subtopic: "Module overview"
prerequisites: ["../02_Networking/README.md"]
difficulty: "beginner"
tags: [git, branching, merge, rebase, monorepo, github, gitflow, trunk-based]
status: "unread"
---

# Git and Version Control

Git is not a folder-sync tool; it is an immutable content-addressable object graph (`blobs`, `trees`, `commits`) with mutable pointers (`branches`, `HEAD`) draped over it. Once you see branches as 41-byte SHA pointers, `merge` vs `rebase`, `--force-with-lease`, `reflog`, and `bisect` stop feeling magical and become completely predictable.

```mermaid
flowchart LR
    A["commit A (main)"] --> B["commit B (main)"]
    B --> C["commit C (feature)"]
    B --> D["merge commit M (two parents)"]
    C --> D
    B --> E["commit C' (new SHA on rebase)"]
    E --> F["linear tip (feature)"]
```

## 1. The Problem & Intuition

Unstructured Git habits impose a massive silent tax on delivery pipelines: long-lived branches trigger painful multi-day merge conflicts, `--force` pushes overwrite teammates' commits on shared PRs, and tangled merge commits break automated `git bisect` during outage investigations. Worse, engineers treat leaked secrets removed via a later `git rm` commit as "deleted," leaving credentials intact inside reachable commit history forever.

## 2. First-Principles Mechanics

- **Four immutable objects (`.git/objects/`):** Every file revision hashes to a **blob**; every directory snapshot hashes a list of mode/name/SHA entries into a **tree**; every snapshot plus parent SHA(s), author, timestamp, and message forms a **commit**; annotated **tags** attach immutable metadata to a commit. Identical files anywhere across branches share one single deduplicated blob object.
- **Mutable refs (`.git/refs/`):** A branch is literally a file holding one 40-char SHA (`41` bytes with newline). Checking out or branching is $O(1)$ pointer assignment.
- **`merge` vs. `rebase`:** `git merge` joins two DAG paths with a two-parent merge commit (preserving chronological ancestry). `git rebase` computes diffs from common ancestor `B`, detaches them, and replays brand-new commits (`C'`) atop target `B` (`new SHAs`, strictly linear history — **never rebase shared public branches others build on**).
- **Trunk-based development vs. GitFlow:** High-velocity DevOps teams ship daily off short-lived branches (`< 48h`) gated behind feature flags and CI checks rather than maintaining parallel `develop`/`release` branches that drift out of parity.

| Operation | Mutates Existing SHAs? | Recoverable via `git reflog`? | Safe on Shared Branch? |
|---|---|---|---|
| **`git merge`** | No (creates 1 merge commit) | Yes | Yes |
| **`git revert <sha>`** | No (creates inverse commit) | Yes | **Yes (standard prod undo)** |
| **`git rebase`** | Yes (recreates commits with new SHAs) | Yes (until 90d GC) | **No** (personal branches only) |
| **`git push --force-with-lease`** | Overwrites remote ref *only if* remote matches last fetched SHA | N/A (guards teammates) | Safe on solo feature PRs |

## 3. Worked Numerical / Trace Example

Trace **recovering a botched rebase + finding a regression commit** in a 4,096-commit repository:
1. **Binary-search regression (`git bisect`):** Production latency jumped sometime after tag `v2.1.0` (`4,096` commits behind `HEAD`). Linear scanning checks would take up to `4,096` CI test builds. With `git bisect start HEAD v2.1.0`, Git jumps across tree depth $\log_2(4096) = \mathbf{12}$ midpoint builds — pinpointing the exact offending commit in `~12` automated runs instead of days.
2. **Recovering an overwritten branch:** Suppose `git reset --hard HEAD~3` discarded unpushed commits on `feat/auth`. Because old commits remain unreferenced inside `.git/objects/` for Git's default GC grace period (`30–90 days`), running `git reflog` prints `a91f3c2 HEAD@{1}: commit: wip JWT check` — allowing instant `git reset --hard a91f3c2` recovery with zero work lost.

## 4. Minimal Configuration Pattern

Clean daily workflow and safe recovery / history hygiene commands:

```bash
# Daily trunk-aligned branch workflow
git checkout main && git pull --ff-only
git checkout -b feat/oidc-auth
git add -p && git commit -m "feat(auth): add OIDC workload token exchange"

# Sync cleanly before PR merge without clobbering unexpected remote pushes
git fetch origin
git rebase origin/main
git push --force-with-lease origin feat/oidc-auth

# Safe production rollback vs local reflog recovery vs binary bug search
git revert <bad-commit-sha>
git reflog --date=relative
git bisect start HEAD v2.1.0
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Teammate commits wiped on push** | PR review comments & commits vanish unexpectedly | `git push --force` blindly overwrote remote tip | Switch muscle memory strictly to `--force-with-lease`; restrict force-push on protected branches |
| **Credential leaked in old commit** | `gitleaks` flags deleted secret file from 2 months ago | Follow-up `git rm` only changed latest tree; secret blob stays in Git DAG | **Rotate secret immediately**, then scrub history with `git filter-repo` & force push |
| **`merge` vs `rebase` conflict explosion** | Same conflict re-prompted across 12 commits during rebase | Rebase replays each commit sequentially atop diverged base | Run `git rerere` (reuse recorded resolution) or squash local WIP before rebasing |
| **Repo clones crawl (5+ GB `.git`)** | CI runners waste minutes cloning repo every build | Large binary artifacts / ML weights committed directly | Track large blobs via DVC / OCI artifact registry; `--depth 1` shallow clones in CI |

*What breaks first in practice:* Hardcoded API keys removed only in a subsequent commit (`"removed secret"`) — leaving the secret readable in Git history until rotated at the provider.

## 6. Interview Angles

- **[Easy]** Explain the difference between `git revert` and `git reset`, and which belongs in a production hotfix on `main`.
  - *Answer:* `git reset` moves a branch pointer backward, erasing commits from public ancestry (rewriting history). `git revert <sha>` creates a *new inverse commit* on top of `main` canceling the bad changes while preserving shared history auditability — always use `git revert` on shared/protected branches.
- **[Medium]** Walk through the exact objects written inside `.git/objects/` when you run `git commit` on two files where one shares identical bytes with another file.
  - *Answer:* Because Git hashes content with SHA-1/SHA-256, both identical files point to **one shared blob object**. Git creates a `tree` object recording directory filenames + modes pointing to blobs, then writes a `commit` object linking that root tree hash, parent commit SHA, author/committer metadata, and message — and finally advances the active branch ref file (`HEAD -> refs/heads/<branch>`).
- **[Hard]** Design a Git and CI enforcement model for a 60-engineer organization deploying 25 times/day from a shared monorepo.
  - *Answer:* Enforce **trunk-based development** on `main` (`< 2-day` feature branches behind feature flags), **branch protection** (minimum 1–2 approvals + `CODEOWNERS` on critical infra paths + required status checks + linear history via squash/rebase-merge), **merge queues** so passing PRs don't conflict logically after rebasing at high merge rates, path-filtered CI (`paths:` or Turborepo/Bazel), and **pre-commit + CI secret scanning** (`gitleaks`) with tag-based semantic releases.
- **Cross-questions to expect:** Why does `--force-with-lease` still have an edge case if background `git fetch` runs automatically (`IDE` auto-fetch)? How does `sparse-checkout` speed up massive monorepos?
- **Trap:** Assuming deleting a file in a new commit purges an exposed AWS/DB secret from Git — the blob persists across every reachable commit until rewritten (`git filter-repo`) *and* rotated upstream.

## 7. Takeaways & Connections

- Treat Git as an immutable content-addressed DAG with movable branch pointers: **never rewrite history on shared branches**, always use **`git revert` on `main`** and **`--force-with-lease`** on solo feature branches.
- Rotate any committed credential immediately before rewriting history.
- **Deepen:** [Git internals](notes/git-internals.md) · [Advanced workflows & monorepos](notes/advanced-git-workflows-and-monorepos.md) · [Interview Q&A](interview.md)
- **Next module:** [04 — Docker and Containers](../04_Docker/README.md)
