---
name: handbook-rewrite
description: >-
  Rewrite or synthesize markdown lessons in devops, dsa, ml, system-design, or trading into the
  seamless, intuition-first 7-section ai-engineering/ style with worked numerical/trace examples,
  syntax-checked code, failure tables, and Easy/Medium/Hard interview angles.
---

# Handbook Lesson Rewrite (Workspace Mirror)

Follow the complete specification in [`.claude/skills/handbook-rewrite/SKILL.md`](../../../.claude/skills/handbook-rewrite/SKILL.md), plus:
- Domain rules: [`domain-adaptations.md`](../../../.claude/skills/handbook-rewrite/references/domain-adaptations.md)
- Before/After examples: [`exemplars.md`](../../../.claude/skills/handbook-rewrite/references/exemplars.md)

Quick invariants:
1. Line 1 starts with `---` double-quoted YAML frontmatter (no callouts above `---`).
2. `# Title` $\to$ Quoted Mermaid diagram $\to$ Sections `1`–`7` (`Intuition` $\to$ `Mechanics` $\to$ `Worked Numerical/Trace Example` $\to$ `Minimal Code/Config` $\to$ `Failure Modes` $\to$ `Easy/Medium/Hard Interview Angles` $\to$ `Takeaways & Connections`).
3. Strip `&#x20;`, CRLF `\r\n`, empty headings, and stitched `"Improved Notes"` seams.
4. Verify Python blocks (`ast.parse`) and run `python3 scripts/audit_handbook.py <folder> --strict`.
