---
description: End-to-end audit, restructure, and tiered multi-agent rewrite of an entire handbook folder to match ai-engineering/ flow and rigor.
argument-hint: "<folder-name (e.g. trading, devops, dsa, ml, system-design)>"
---

Restructure and rewrite `/Users/nishchalnishant/Documents/GitHub/handbook/$ARGUMENTS` to match the `ai-engineering/` standard defined in `CLAUDE.md` and `.claude/skills/`.

Follow these phases strictly:

### Phase 1 — Audit & Target Architecture
- Follow `.claude/skills/handbook-audit/SKILL.md` (run `python3 scripts/audit_handbook.py $ARGUMENTS --top 25` and inspect folder structure).
- Design the consolidated folder tree and target `$ARGUMENTS/SUMMARY.md` (merging overlapping files, stripping `&#x20;` / `Improved Notes` seams, and cross-linking LLM topics to `../ai-engineering/` where relevant).
- Pause and confirm the consolidation plan with the user if destructive file removals or major directory renames are proposed.

### Phase 2 — Scaffolding & Tiered Multi-Agent Rewrite
- Apply `.claude/skills/handbook-restructure/SKILL.md` to create/update `$ARGUMENTS/SUMMARY.md`.
- Partition the lessons into domain-coherent batches of `4–8` files each, providing each `curriculum-rewriter` (`sonnet`) subagent with its exact source file paths, target file paths, `ai-engineering/` style contract, and `.claude/skills/handbook-rewrite/references/domain-adaptations.md`.
- Launch batches in parallel with disjoint target ownership so zero files collide.

### Phase 3 — Study Aids & Strict Verification
- Run a compact Python digest extractor over the rewritten lessons, then delegate `README.md`, `CHEATSHEET.md`, `FLOWCHARTS.md`, `FLASHCARDS.md`, and `GLOSSARY.md` to `study-aids-writer` (`haiku`).
- Run `python3 scripts/audit_handbook.py $ARGUMENTS --strict` (plus any code/test checks in that folder) and fix every reported issue until exit code `0`.
