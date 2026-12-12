# CLAUDE.md

This repository is a personal multi-domain engineering and interview-preparation handbook (`ai-engineering/`, `devops/`, `dsa/`, `ml/`, `system-design/`, `trading/`).

**[`ai-engineering/`](ai-engineering/README.md) is the gold-standard reference implementation** for prose flow, intuition-first pedagogy, first-principles rigor, visual diagrams, worked examples, and link integrity. When auditing, restructuring, or rewriting any other domain folder (`devops`, `dsa`, `ml`, `system-design`, `trading`), match the `ai-engineering/` standard while adapting formulas, traces, and code to the target discipline.

---

## 1. Repository Map

| Section | Status & Target Role | Notes |
|---|---|---|
| `ai-engineering/` | **Gold Standard Reference** (complete) | 19 modules (`00`–`18`) + `7` runnable labs + study aids; read as style exemplar only |
| `devops/` | Restructuring & rewrite target | Consolidate stitched `Improved Notes` seams, ASCII walls, and unify tool lessons + `interview.md` |
| `dsa/` | Restructuring & rewrite target | Merge duplicated `Core Idea` / `One-Page Map` / `Concept Overview` blocks; preserve `java/` & `solutions/` code |
| `ml/` | **Complete** (`00`–`15` + `practical/`) | Classical ML, math, stats, evaluation, DL/RL, MLOps, ML system design & runnable projects; cross-links LLM depth to `../ai-engineering/` |
| `system-design/` | Restructuring & rewrite target | Fix callout-before-frontmatter bugs, unify `01..09` + HLD/LLD templates, cross-link LLM cases cleanly |
| `trading/` | Restructuring & rewrite target | Purge `&#x20;` HTML entities, empty headings, and dead GitHub links; consolidate duplicate `Summary`/`summary.md` trees |

---

## 2. The Seamless Flow & Voice Standard

Readers fail interviews when notes read like pasted flashcards or stitched chat dumps. Write **causal prose** where each paragraph earns the next:

1. **Intuition before notation:** Start every topic with the concrete failure mode or bottleneck a practitioner hits *before* introducing formulas, commands, or abstractions.
2. **Causal bridges:** Use crisp transitions (*"Notice what breaks when traffic scales 10x..."*, *"To eliminate that O(N^2) scan, we need two properties..."*) instead of orphaned bullet lists.
3. **One truth per concept:** Never stitch `"Improved Notes"`, `"Quick Summary"`, or three stacked summary blocks on top of an older note inside the same file. Merge, deduplicate, and rewrite into one continuous narrative.
4. **Honest precision:** Work real numbers step by step. Never pad claims (`"100+ items"` when there are 28). Keep domain tables concrete with exact numbers, complexities, or thresholds.
5. **Cross-link instead of duplicating:** Modern LLM architecture, RAG, agents, fine-tuning, and inference serving live in `../ai-engineering/`. Reference them instead of maintaining drifting copies in `ml/` or `system-design/`.

---

## 3. Canonical Lesson Blueprint (7-Section Flow)

Every core lesson (adapted by domain via `.claude/skills/handbook-rewrite/references/domain-adaptations.md`) follows this progression:

1. **Line-1 YAML Frontmatter** (MUST begin on line 1; never place `> [!NOTE]` before `---`):
   ```yaml
   ---
   module: "Domain / Module Name"
   topic: "Short Topic Title"
   subtopic: "Concrete Mechanisms Covered"
   prerequisites: ["01-previous-lesson.md"]
   difficulty: "beginner" # beginner | intermediate | advanced
   tags: ["kebab-case-tags"]
   status: "unread"
   ---
   ```
2. **`# Lesson Title`** + optional compact **Mermaid diagram** (ALWAYS double-quote labels containing spaces, parens, slashes, colons, or comparison operators: `A["Node (Detail)"]`, `-->|"Label (Detail)"|`).
3. **`## 1. The Problem & Intuition`** — Why this concept exists, naive approach breakdown, mental model.
4. **`## 2. First-Principles Mechanics`** — Underlying math, invariants, protocols, kernel/hardware flow, or market payoff mechanics + compact comparison table.
5. **`## 3. Worked Numerical / Trace Example`** — Concrete arithmetic, packet/step trace, DP table evolution, capacity sizing calculation, or P&L/risk sizing walkthrough.
6. **`## 4. Minimal Code / Config / Execution Pattern`** — Minimal, syntax-valid, copy-pasteable code (`python`, `java`, `yaml`, `hcl`, `bash`, `sql`). Run `ast.parse` on Python blocks.
7. **`## 5. Failure Modes, Tradeoffs & Reality`** — Markdown diagnostic table (`Failure Mode | Symptom | Root Cause | Fix`) + *"What breaks first in practice"*.
8. **`## 6. Interview Angles`** — At least 3 Q&As tagged `[Easy]`, `[Medium]`, `[Hard]` with model answer, `**Cross-questions to expect:**`, and `**Trap:**`.
9. **`## 7. Takeaways & Connections`** — Tight synthesis bullets + verified relative markdown links to adjacent lessons, labs, and study aids.

---

## 4. Tiered Subagent Strategy (Quality + Token Efficiency)

When restructuring or rewriting an entire domain folder:
- **Never dump 50 files into one context.** First run `python3 scripts/audit_handbook.py <folder>` to locate defects and cluster files.
- **Audit & Restructure Planning (`sonnet` or `opus` — `handbook-auditor`):** Inspect tree, build consolidation map (`Merge` / `Split` / `Rewrite` / `Deprecate`), and define target `SUMMARY.md` upfront.
- **Core Lesson Rewriting (`sonnet` — `curriculum-rewriter`):** Dispatch parallel batches of `4–8` related files with explicit input source paths and exact `SUMMARY.md` target paths. Read `ai-engineering/` exemplar style once, not repeatedly.
- **Study Aids & Verification (`haiku` — `study-aids-writer`):** Extract a compact Python digest of headings/takeaways first, then build `README.md`, `SUMMARY.md`, `CHEATSHEET.md`, `FLOWCHARTS.md`, `FLASHCARDS.md`, and `GLOSSARY.md` with exact verified counts.

---

## 5. Mandatory Verification Gate

Never declare an audit, rewrite, or restructure complete until this passes:

```bash
python3 scripts/audit_handbook.py <folder> --strict
```

Check: `Broken relative links: 0`, `Dead SUMMARY.md links: 0`, `Unlisted .md files: 0`, `Frontmatter issues: 0`, `Prose/Mermaid hygiene: 0`, `Python AST errors: 0`, `7-Section style gaps: 0`. Use `/audit-folder`, `/rewrite-folder`, or `/rewrite-file` workflows in `.claude/commands/` and skills in `.claude/skills/`.
