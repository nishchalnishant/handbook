---
description: Rewrite a single handbook lesson file into seamless intuition-first 7-section ai-engineering/ flow while preserving all valid technical content.
argument-hint: "<relative-file-path (e.g. trading/readme.md or system-design/02-building-blocks/01-networking/01-load-balancers.md)>"
---

Rewrite `/Users/nishchalnishant/Documents/GitHub/handbook/$ARGUMENTS` following `CLAUDE.md`, `.claude/skills/handbook-rewrite/SKILL.md`, and `.claude/skills/handbook-rewrite/references/domain-adaptations.md`.

Steps:
1. Read the full target file `$ARGUMENTS` (and check sibling `README.md` / `SUMMARY.md` in its parent folder so links stay valid).
2. Extract every legitimate technical fact, command, invariant, edge case, and snippet so nothing useful is lost.
3. Rewrite from scratch as ONE seamless document using the 7-section blueprint:
   - Line-1 double-quoted YAML frontmatter (no callout above `---`)
   - `# Title` + clean double-quoted Mermaid diagram
   - `## 1. The Problem & Intuition`
   - `## 2. First-Principles Mechanics ...`
   - `## 3. Worked Numerical / Trace Example`
   - `## 4. Minimal Code / Config / Execution Pattern`
   - `## 5. Failure Modes, Edge Cases & Reality`
   - `## 6. Interview Angles` (`[Easy]`, `[Medium]`, `[Hard]` + cross-questions + traps)
   - `## 7. Takeaways & Connections`
4. Verify no HTML artifacts (`&#x20;`), no duplicated seams (`Improved Notes`), valid Python AST blocks, and clean output via `python3 scripts/audit_handbook.py <folder> --strict`.
