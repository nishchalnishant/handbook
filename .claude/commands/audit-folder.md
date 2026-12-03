---
description: Audit a handbook domain folder (devops, dsa, ml, system-design, or trading) for flow, structure, links, frontmatter, and consolidation gaps before rewriting.
argument-hint: "<folder-name (e.g. trading, devops, dsa, ml, system-design)>"
---

Run a complete read-only audit on `/Users/nishchalnishant/Documents/GitHub/handbook/$ARGUMENTS` following `.claude/skills/handbook-audit/SKILL.md` and `CLAUDE.md`.

1. Invoke the `handbook-auditor` subagent (or execute the audit directly if scoped tightly) targeting `$ARGUMENTS`.
2. Run `python3 scripts/audit_handbook.py $ARGUMENTS --top 25` and summarize the exact defect counts (broken links, dead/unlisted `SUMMARY.md` files, delayed/missing frontmatter, HTML entities, stitched `Improved Notes` seams, Mermaid syntax risks, Python AST errors, and 7-section gaps).
3. Map duplicate/overlapping files, thin stubs, oversized monoliths, and topics that should cross-link to `../ai-engineering/`.
4. Present a concrete consolidation table (`Keep`, `Merge`, `Split`, `Rewrite`, `Cross-link`, `Archive`), proposed `SUMMARY.md` tree, and tiered `sonnet`/`haiku` subagent batches for approval before making edits.
