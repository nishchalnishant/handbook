---
name: handbook-audit
description: >-
  Audit any handbook domain folder (devops, dsa, ml, system-design, trading, or ai-engineering)
  for broken links, frontmatter bugs, GitBook export artifacts, duplicated/stitched notes,
  Mermaid/Python syntax issues, missing topics, and narrative flow gaps.
---

# Handbook Audit (Workspace Mirror)

Execute the canonical workflow defined in [`.claude/skills/handbook-audit/SKILL.md`](../../../.claude/skills/handbook-audit/SKILL.md) and [`CLAUDE.md`](../../../CLAUDE.md):

1. Run `python3 scripts/audit_handbook.py <folder> --top 25` first (never scan 100 files by hand).
2. Inspect folder topology, duplicate subtrees, stitched intra-file seams, and overlaps with `ai-engineering/`.
3. Check repo-wide inbound links (`rg`) before proposing renames/merges.
4. Deliver a concrete Consolidation Map (`Keep` / `Merge` / `Rewrite` / `Cross-link` / `Archive`), target `SUMMARY.md`, and tiered agent batching plan (`pro`/`opus` or `sonnet` for lessons, `flash_lite`/`haiku` for study aids).
