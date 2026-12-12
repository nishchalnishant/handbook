## 2026-12-12: repo-wide audit & fixes (Claude)
- Strict audit passes (0 issues) on all 6 domains. Ran an additional repo-wide check for anchors, %20 links, junk files and py syntax; all are now 0.
- Fixed: 4 dead PDF links in `devops/12_Azure/interview.md` (the PDFs never existed in git), 3 stale `ml/10-llms` links in the RAG project (they now point to `ai-engineering/05-rag-systems`), and 26 stale anchors in dsa practice/review/ml checklist files.
- `dsa/java/notes/OOP_THEORY_REFERENCE.md`: regenerated the TOC anchors to GitHub slugs (emoji headings get a leading `-`). Merged the unique DRY/YAGNI/Demeter code examples from the near-duplicate `validating .md`, then removed that file.
- `CLAUDE.md` repo map now shows every domain as complete.
- Next: `audit_handbook.py` doesn't check anchors; consider adding the anchor check to it.

## 2026-12-12: trading/ continuation after Gemini stopped (Claude)
- Gemini built the new `trading/00-overview`…`14-book-notes` tree, SUMMARY and study aids, but stopped before removing the old trees: `docs/`, `fundamental-analysis/`, `general-trading/`, `options-trading/`, `technical-analysis/` (55 files). Those old trees account for every `--strict` failure (245 hard issues + 10 style gaps).
- Content that existed only in the old trees, now merged into the new tree:
  - 6 options book notes moved to `14-book-notes/options/`, with frontmatter added. Natenberg's two files are merged into `option-volatility-and-pricing.md`. All are linked from the reading list, the book-notes README and SUMMARY.
  - Portfolio Greeks and concentration rules (from `options-trading/handbook/05-risk-management/position-sizing-and-max-loss.md`) are now the new lesson `12-options/14-portfolio-greeks-and-concentration.md`, in the 7-section format, with its code run. It is registered in SUMMARY, `12-options/README.md` and CHEATSHEET.
  - Everything else in the old trees is already covered by modules 01, 08, 10 and 13.
- Next: delete the 5 old trees (waiting on the user's OK; they stay in git history), then run `python3 scripts/audit_handbook.py trading --strict` to 0.

## 2026-12-12: merged origin/main PR #3 (Claude)
- PR #3 lessons were written against old module numbers; moved to ai-engineering/13-…/07, 18-interview-prep/06-07, ml/08-generative/06 and remapped links. ai-engineering, ml, system-design strict audits pass.
- Deleted old trading trees (docs, fundamental-analysis, general-trading, options-trading, technical-analysis) with Nis's OK; trading strict audit now passes (0 issues).

## 2026-12-12: Completed ml/ Option 1 full redesign & sequential flow overhaul
- Changed: Pruned abandoned duplicates/bloat (`22-ai-engineering/`, `everything-ml/`, `00-meta/`, `10-llms/`, `11-llm-applications/`, `18-resources/`, `19-revision-guide/`, `20-ai-infrastructure/`, `CHANGELOG.md`, `COVERAGE_AUDIT.md`, `MIND-MAP.md`, `ea/system-design-playbook/`, `17-projects/06-mcp-agent-system/`, `practical/{templates,notebooks,practice,ai.py}`), restored & wired `02-rag-pipeline`, `03-llm-finetuning`, `04-multi-agent-a2a-mcp` into `14-projects/` and `go-inference/` into `15-interview-prep/practice/`, and renumbered `ml/` sequentially into `00`–`15` + `practical/`.
- Rewrote & consolidated: Built `00-overview/01..03`; merged/rewrote `01-math-foundations` (`01..06`), `02-data` (`01..07`), `03-classical-ml` (`01..09`), `04-evaluation` (`01..07`), `05-deep-learning-core` (`01..10`), `06-architectures` (`01..04`), `07-domains` (`01..06`), `08-generative` (`01..04`), `09-reinforcement-learning` (`01..05`), `10-systems-and-scale` (`01..04`), `11-production-ml` (`01..09`), `12-responsible-ai` (`01..03`), `13-system-design` (`01..02` + `cases/01..12`), `14-projects` (`01..05`), `15-interview-prep` (`01..12`, companions, `ea/`, `study-plans/`, `inference-data-plane/`, `llm-interview-notes/`, `practice/`), and root study aids (`README.md`, `SUMMARY.md`, `CHEATSHEET.md`, `FLOWCHARTS.md`, `FLASHCARDS.md`, `GLOSSARY.md`).
- Fixed bugs & inbound links: Fixed `compute_ece`/`compute_mce` `1.0` edge drop, `find_spurious_correlations` `NameError`, A/B `ddof`/z-t mix, `KL(p||q)` sign & Huber `0.5*e^2`, `torch.amp.autocast`/`GradScaler`, `DropBlock2D` border scaling, `sdpa_kernel` & `attn_mask` inversion, `ResNet50_Weights` & FP16-safe `simclr_loss` / symmetric `clip_loss`, rolling `.shift(1)` leakage in `zscore_anomalies`, `spot_discount` / `datetime` import, Evidently `Report` API, zero-inflated quantile bins, PSI reference edges, signed `int8` & FAISS `add_with_ids` delta IDs, GQA/MHA KV-cache sizing, `eCPM` `/1000` & `Net LTV` units, and `generate.py` `claude-sonnet-5` -> env-configurable `claude-sonnet-4-20250514`. Synced inbound links in `INTERVIEW_PREP.md`, `system-design/08-reference/ml-system-design.md`, and `CLAUDE.md`.
- Checks: `audit_handbook.py ml ai-engineering devops dsa system-design --strict` (`fail_count=0` on all 5; `ml` at `224` `.md` files), `ai-engineering/scripts/check_links.py` (`0` issues), all `77` `.py` files under `ml/` `ast.parse` clean, `ai-engineering/labs/tests/test_labs.py` (`48 passed`), and `14-projects` smoke tests (`01`: `5 passed`, `02`: `5 passed`, `04`: `3 passed`).
- Open / next: Working tree holds uncommitted redesign edits across `ml/`, `ai-engineering/`, `devops/`, `dsa/`, `system-design/`, and root hub files; review & commit when ready (`git status` / `git commit`), and tackle `trading/` next if desired.


## 2026-12-12: system-design/ re-audit (no second rewrite)
- Audit: 244 lessons, all in the 7-section format with mermaid + tagged Q&As; only gaps are glossaries/study aids (not lessons). Earlier rewrite (see entries below) already met the ai-engineering standard, so no rewrite batches launched.
- Fixed: 5 broken links in `05-hld-problems/04-ml-systems/{01,05,08}` to the current on-disk `ml/` names (`11-production-ml/01-mlops-lifecycle-and-monitoring.md`, `05-data-engineering-pipelines.md`, `06-feature-store-architecture.md`, `03-classical-ml/09-anomaly-detection.md`).
- Checks: `audit_handbook.py system-design --strict` exit 0; labs 38 passed.
- Open: `ml/SUMMARY.md` target names differ from ml files on disk (e.g. `07-feature-store-architecture`, `11-anomaly-detection`). When the ml rewrite settles its names, re-run the system-design audit and update these 5 links. Still uncommitted.

## 2026-12-12: system-design/ full lesson pass, labs, book notes, ML systems track
- Changed: Every core lesson in `system-design/` reviewed and rewritten where weak (HLD, LLD, building blocks, scaling, interview templates, `08-reference`). Fixed factual/code bugs found along the way (Snowflake/Base62 traces, YouTube storage units, CDN coalescing hang, vending-machine change, chess checkmate trace, S3 SHA-256, SLO burn rate, SQS FIFO limits, ~22 cloud cheat-sheet fixes, several Java/Python bugs). 73 book-note files condensed into own-words notes (bn8 batch rebuilt from structure; originals in git history).
- New: `labs/` (9 runnable Python modules + `tests/test_labs.py`, 38 tests; run with `/usr/bin/python3 -m pytest system-design/labs/tests`). `05-hld-problems/04-ml-systems/` (framework + 7 ML designs). HLD: proximity-service, collaborative-editor, object-storage, top-k-heavy-hitters. Building block: `02-performance/05-probabilistic-data-structures.md`. All wired into SUMMARY.md and section READMEs; LLD S3 lesson now points at the object-storage HLD.
- Study aids extended: 150 flashcards, 129 glossary terms, ML-systems cheatsheet section and flowchart.
- Checks: `audit_handbook.py system-design --strict` exit 0; lab tests 38 passed.
- Open / next: Not committed. Gap lessons suggested by agents but not written (outbox and saga already exist in `09-patterns/`): inbox/dedup consumer, Kafka exactly-once, distributed locks + fencing, consistency-model ladder, latency budgets, cost estimation, ledger design, Raft, clocks, DNS, HNSW/ANN internals, SimHash/MinHash, Myers diff, behavioural round guide; LLD extras (FSM tables, virtual threads, StampedLock, actors, undo via event sourcing).

## 2026-12-12: system-design/ consolidation to ai-engineering standard
- Changed: Merged `system-design/youtube tutorial/` into canonical lessons (caching, LB, reverse proxy, rate limiting, scaling, API gateway, gRPC/REST, brokers, Kafka, sharding, consistent hashing, databases, storage, stream-vs-batch, networking, security, OAuth/JWT, microservices, k8s, observability, deployment safety, prep toolkit, numbers) and deleted it. New lessons: `03-scaling/05-queueing-and-tail-latency.md`, `03-scaling/06-overload-control-and-timeouts.md`, `02-building-blocks/05-composition/02-api-design-contracts.md`. `llm-system-design/` distilled into `08-reference/llm-system-design-cheatsheet.md` (links into `ai-engineering/`) and deleted. START-HERE / LEARNING-PATH folded into `system-design/README.md`; MASTER-SUMMARY / MINDMAP deleted. Duplicate `08-reference/book-notes/Head first java/` removed. Fixed `ml/` links in `08-reference/ml-system-design.md`. Inbound links fixed in root README, INTERVIEW_PREP, ai-engineering/README, dsa/amazon-sde2-revision.
- Decided: Deleted trees remain recoverable from commit `4b934e3a`. Dropped from YT: recommendation-system, concurrency/Big-O, git/linux notes (no matching lesson). Dropped from LLM book: per-chapter latency tables, curveball FAQs, mock/drill guides (covered by ai-engineering/18).
- Rewrote `06-lld/04-concurrency/futures-async-patterns.md` into the 7-section format.
- Removed unreferenced `system-design/.gitbook/assets` (202 images, 46MB) and stray `system-design/.claude/` memory file (recoverable from git history). `.obsidian/` was already gitignored and untracked.
- Checks: `audit_handbook.py system-design --strict` exit 0 (all 0). Study aids: 110 flashcards, 105 glossary terms.
- Open / next: Review + commit. `.claude/skills/*` still mention the old trees as audit examples (harmless). `trading/` and `ml/` rewrites still pending.

## 2026-12-12: Completed ai-engineering/ Option 1 full redesign & sequential flow overhaul
- Changed: Reordered `ai-engineering/` into `00`–`18` (`Overview -> 01 Primer -> 02-07 Applied -> 08-12 Deep Internals/Infra -> 13-16 Prod Ops -> 17 Cases -> 18 Prep`), folded `18/` into `01/` + `08/` + `09/` + `10-06`, added `labs/07_async_rate_limit_and_kv_sim.py`, rebuilt `18/01..05` (`135` Qs, `15` tables, `10` runnable coding patterns, `8` STAR+L stories), and synced study aids + repo links (`CLAUDE.md`, `INTERVIEW_PREP.md`, `README.md`, `ml/`, `system-design/`, `devops/`, `trading/`).
- Decided: Used intuitive-before-math lesson openings and server-derived MCP OAuth `Context` (replacing `_user` param); aligned `2 L S^2 d` causal attention FLOPs and `207.1M / 414.2 MB` 70B `r=16` LoRA sizing across modules; verified `from __future__ import annotations` on all Python `3.9` code blocks.
- Checks: `check_links.py` (`0` issues), `audit_handbook.py ai-engineering devops dsa --strict` (`fail_count=0` on all 3), `pytest ai-engineering/labs/tests/test_labs.py` (`48 passed`).
- Open / next: Working tree has unstaged edits/renames ready for review and commit (`git status` / `git add -A && git commit`). Pre-existing non-`ai-engineering` backlog remains in `ml/`, `system-design/`, and `trading/`.

## 2026-12-12 — ml/ rewrite (in progress, paused at usage limit)
- Done: system-design rewrite (uncommitted). ml/: target `ml/SUMMARY.md` written (final tree); 61 templates/notebooks restored into `ml/practical/templates|notebooks/`; archived `ml/15-interview-prep/practice/go-inference` and 14-projects 02/03/04 into `archive/`.
- Plan: scratchpad `ml-plan.md` (batches B1–B15 + labs), worker brief `ml-brief.md` (scratchpad may be cleared; plan summary is in this note's thread).
- Next: launch curriculum-rewriter batches B1–B15 + labs worker; archive `ml/practical/llm`; study-aids-writer for root aids/READMEs; fix ml links in `INTERVIEW_PREP.md` and `README.md`; `python3 scripts/audit_handbook.py ml --strict` to 0; pytest labs with /usr/bin/python3. Nothing committed yet.

## 2026-12-12 — Readability/slop cleanup (Claude)
- Stripped raw PDF-ebook text dumps (TrainWithShubham / 90DaysOfDevOps / course ads, ~60k words) from 11 devops files; authored sections inside them kept. Merged the useful bullets from `Notes_Git_GitHub.md` and `Notes_TWS_Docker.md` into each module's `notes/notes.md` and removed those two files (SUMMARY + Learning_Path links updated).
- Removed 39 chat-reply leftovers ("Would you like…", "Let me know…", "This summary captures…") from trading book notes and dsa/solutions readmes; reworded the SOLID→patterns bridge line.
- `dsa/java/notes/OOP_THEORY_REFERENCE.md`: dropped emoji + "Master Notes" headings, rebuilt TOC.
- Checks: strict audit 0 on all 6 folders; repo link/anchor check 0 broken.
- Next (optional, paid): trading/14-book-notes are still chapter-by-chapter bullet summaries; could be rewritten as prose takeaways per book (~20 files, Sonnet batches).

## 2026-12-12 — Book notes rewritten as prose (Claude + 4 Sonnet rewriters)
- All 19 trading/14-book-notes files except options-reading-list.md rewritten from chapter-by-chapter bullet walls into study guides: core argument → themed sections → using it in practice → where it's weak/dated → connections. ~245k → ~45k words; every rule/threshold/number in the source kept, none invented. Source-note errors (bad chapter numbering, contradictory stats) are flagged in each "weak or dated" section, not silently fixed.
- dsa/amazon-sde2-revision/dp.md: 17 problem bullet blocks → prose paragraphs; code untouched.
- Known gap: the-intelligent-investor note is short (1.4k words) because the source note lacked Graham's concrete defensive-stock criteria; worth adding from the book if wanted.
- Checks: strict audit trading/dsa fail_count=0; repo link/anchor check 0.
