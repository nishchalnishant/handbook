---
name: handbook-restructure
description: >-
  Consolidate redundant folders, renumber module directories cleanly, preserve external references,
  sync SUMMARY.md / README.md navigation, and generate verified CHEATSHEET, FLOWCHARTS, FLASHCARDS,
  and GLOSSARY study aids for any handbook folder.
---

# Handbook Restructuring & Study-Aid Consolidation

Use this skill after running `handbook-audit` when reorganizing a folder (`devops`, `dsa`, `ml`, `system-design`, `trading`) or generating its unified study aids (`CHEATSHEET.md`, `FLOWCHARTS.md`, `FLASHCARDS.md`, `GLOSSARY.md`).

## 1. Safe Folder Consolidation Rules

1. **Search all inbound references before moving or deleting any file:**
   ```bash
   rg -n "old-filename-or-folder" /Users/nishchalnishant/Documents/GitHub/handbook
   ```
   Remember: root `README.md`, `ai-engineering/`, and cross-domain guides may link into `ml/`, `system-design/`, `dsa/`, `devops/`, or `trading/`. Always check **repo-wide** links, not just links inside the target folder.
2. **One canonical home per concept:**
   - Merge duplicate/overlapping files (e.g., `trading/Summary/Technical_Analysis_Summary.md` vs `trading/technical-analysis/summary.md`; `system-design/youtube tutorial/` scraps vs structured `02-building-blocks/`).
   - Never keep two parallel trees for the same concepts unless one is strictly code solutions (`dsa/java/`, `dsa/solutions/`, `ai-engineering/labs/`).
   - In `ml/` and `system-design/`, mark legacy overlapping LLM chapters cleanly as pointing to canonical `../ai-engineering/...` lessons instead of maintaining divergent copies.
3. **Clean numbered topology:**
   - Number modules sequentially without holes (`00-overview/`, `01-.../`, ..., `NN-interview-prep/`) using lowercase `NN-kebab-case.md` (preserve legacy conventions only if explicitly decided in the audit plan, e.g., `dsa/java/`).
   - Every module directory has a `README.md` (with valid Line-1 YAML frontmatter!) summarizing prerequisites, outcomes, and a compact lesson table.

## 2. Digest-First Study Aid Generation (Anti-Drift & Token Efficient)

Never let an agent read 80 full files or invent fake study-aid counts (`"100+ flashcards"` when there are 29). Generate study aids in two steps:

1. **Extract a compact map first** (using Python):
   - Read every rewritten lesson's `# Title`, relative path from `SUMMARY.md`, key equations/tables, `## 7. Takeaways & Connections`, and `## 6. Interview Angles` headings into a small `/tmp/<folder>_digest.md`.
2. **Generate or update the 5 root aids** inside `<folder>/`:
   - `README.md` — Home page, learning-path Mermaid flowchart (double-quoted labels), complete module table, quick links.
   - `CHEATSHEET.md` — Verified formulas, back-of-the-envelope numbers, production defaults, red-flag traps + clickable links back to source lessons. Never copy arithmetic without checking exact math!
   - `FLOWCHARTS.md` — Decision trees and failure triage Mermaid diagrams with double-quoted labels.
   - `FLASHCARDS.md` — Active-recall `<details><summary>...</summary>...</details>` cards tied directly to canonical lessons; state the **exact** card count.
   - `GLOSSARY.md` — A–Z technical definitions + relative links; state the **exact** term count.

## 3. Final Link & Sync Verification

Run both commands after restructuring:
```bash
python3 scripts/audit_handbook.py <folder> --strict
python3 scripts/audit_handbook.py ai-engineering --top 10
```
Confirm zero broken relative links, zero dead `SUMMARY.md` links, zero unlisted `.md` files, and confirm root `/Users/nishchalnishant/Documents/GitHub/handbook/README.md` still links accurately to every section.
