---
name: handbook-audit
description: >-
  Audit any handbook domain folder (devops, dsa, ml, system-design, trading, or ai-engineering)
  for broken links, frontmatter bugs, GitBook/HTML export artifacts, duplicated/stitched notes,
  Mermaid/Python syntax issues, missing topics, and readability flow before restructuring or rewriting.
---

# Handbook Folder Audit Workflow

Use this skill **first** whenever asked to audit, clean up, restructure, or rewrite any section of `/Users/nishchalnishant/Documents/GitHub/handbook/`. Never read 100 files blindly to discover defects—let tooling isolate structural defects first, then sample selectively.

## Step 1: Run Automated Structural & Hygiene Scan

Run the repository auditor on the target folder (with JSON or full output):

```bash
python3 scripts/audit_handbook.py <folder> --top 25
```

Inspect every category:
- **Broken relative links & dead `SUMMARY.md` entries** (e.g., renamed folders, stray GitHub URLs pointing back to old repos, unescaped spaces).
- **Unlisted `.md` files** (orphaned notes outside `SUMMARY.md` navigation).
- **Bare stale `` `foo.md` `` prose references** missing links.
- **Frontmatter errors** (missing `---` on line 1, or `> [!NOTE]` summary boxes accidentally placed *above* YAML frontmatter—common in `system-design/`).
- **Prose/format defects:** `CRLF` (`\r\n`), HTML artifacts (`&#x20;`, `&nbsp;`), empty headings (e.g., heading with zero body), legacy stitched seams (`Improved Notes`, `TODO`, `WIP`), unquoted Mermaid labels (`A[Foo (Bar)]`).
- **Python `ast.parse` syntax errors** in fenced code blocks.
- **7-Section coverage gaps** (lessons missing Intuition / Mechanics / Worked Example / Code / Failure Modes / Interview Angles / Takeaways).

## Step 2: Detect Structural Redundancy & Folder Sprawl

Use `find <folder> -maxdepth 3` and `wc -l` / `rg` (not full reads) to map:
1. **Parallel/duplicate trees:** E.g., `trading/readme.md` referencing nonexistent `Revision/`, `Summary/`, `Tips_and_Tricks/` while `technical-analysis/summary.md`, `fundamental-analysis/summary.md`, `options-trading/summary.md` exist separately; `system-design/youtube tutorial/` or `MASTER-SUMMARY.md` vs `01..09`; `ml/10-llms` / `ml/22-ai-engineering` vs canonical `../ai-engineering/`.
2. **Stacked intra-file seams:** Look for repeated headings (`Core Idea` + `One-Page Map` + `1. Concept Overview` repeating the same intuition three times, or `#### 1. Improved Notes:` appended after an ASCII block).
3. **Oversized monoliths (`>500` lines) vs empty/thin stubs (`<40` lines).**
4. **Domain syllabus gaps:** Cross-check the folder's `README.md` / `SUMMARY.md` / interview rubrics against real interview expectations for that role.

## Step 3: Produce an Actionable Audit & Batch Plan

Output a concise report (either inline or in `<folder>/AUDIT_PLAN.md` if restructuring is requested):
1. **Metrics Snapshot:** Counts from `audit_handbook.py`.
2. **Top Root Causes & Anti-Patterns Observed** (with exact file:line citations).
3. **Consolidation Map:** Table showing `Keep`, `Merge A+B -> Target`, `Rewrite`, `Cross-link to ../ai-engineering/`, or `Archive/Remove`.
4. **Target `SUMMARY.md` Tree:** Clean numbered sequence (`00..NN`), zero numbering gaps.
5. **Tiered Subagent Execution Plan:** Batches of `4–8` related files assigned to `curriculum-rewriter` (`sonnet`) + final root/study-aid pass assigned to `study-aids-writer` (`haiku`).

Never start bulk rewrites until the target `SUMMARY.md` tree and consolidation map are locked.
