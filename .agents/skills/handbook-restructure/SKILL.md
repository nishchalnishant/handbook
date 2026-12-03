---
name: handbook-restructure
description: >-
  Consolidate redundant handbook folders, renumber module trees sequentially, preserve repo-wide links,
  sync SUMMARY.md / README.md navigation, and generate verified CHEATSHEET, FLOWCHARTS, FLASHCARDS,
  and GLOSSARY study aids.
---

# Handbook Restructuring (Workspace Mirror)

Follow the complete procedure in [`.claude/skills/handbook-restructure/SKILL.md`](../../../.claude/skills/handbook-restructure/SKILL.md):

1. Grep repo-wide references (`rg`) before moving or deleting any file.
2. Merge parallel trees and eliminate drift with `ai-engineering/`.
3. Sync `SUMMARY.md` and module `README.md`s (Line-1 YAML frontmatter on every `README.md`).
4. Extract a compact lesson digest first before building `CHEATSHEET.md`, `FLOWCHARTS.md`, `FLASHCARDS.md`, and `GLOSSARY.md` with exact verified counts.
5. Verify with `python3 scripts/audit_handbook.py <folder> --strict`.
