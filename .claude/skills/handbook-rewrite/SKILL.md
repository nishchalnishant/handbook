---
name: handbook-rewrite
description: >-
  Rewrite or synthesize markdown lessons in devops, dsa, ml, system-design, or trading so they match
  the intuition-first flow, narrative continuity, worked numerical traces, code clarity, failure tables,
  and Easy/Medium/Hard interview readiness of the gold-standard ai-engineering/ handbook.
---

# Handbook Lesson Rewrite Playbook

Apply this skill whenever rewriting a single file (`/rewrite-file`) or a module batch inside `devops`, `dsa`, `ml`, `system-design`, or `trading`. Read the two companion references when unsure how a section translates to a specific domain:
- [Domain Adaptations](./references/domain-adaptations.md) — Exact section semantics for `devops`, `dsa`, `ml`, `system-design`, and `trading`.
- [Exemplars & Anti-Patterns](./references/exemplars.md) — Before/after voice examples taken directly from `ai-engineering/` vs legacy notes.

## Core Narrative Standard ("How `ai-engineering/` Flows")

Why does `ai-engineering/` read effortlessly compared to stitched study notes? Because it obeys five prose laws:

1. **Motivation before mechanism:** Every concept opens with the concrete failure a practitioner hits *before* the mechanism existed. Never open a lesson with a 40-line ASCII tree dump or a dry textbook definition.
2. **Causal sentences over bullet confetti:** Paragraphs explain *why step A forces step B* (*"Because naive dot products grow with variance $\sqrt{d_k}$, softmax saturates—so we scale by $1/\sqrt{d_k}$."*). Reserve bullets for genuinely parallel items, steps, or comparisons.
3. **One unified voice per file:** When an input file contains stitched sections (`Core Idea`, `One-Page Map`, `1. Concept Overview`, `#### Improved Notes`), synthesize ALL unique facts into ONE clean pass—never leave stacked summaries of the same idea.
4. **Concrete arithmetic & state traces:** Abstract math, Big-O, or architecture boxes fail interviews without numbers. Always walk one concrete input (`n=5`, `array=[2,7,11,15]`, `10M DAU @ 200 RPS`, `Pod 2Gi request / 4Gi limit`, `\$10,000 account / 1% risk / 100-delta vs spread payoff`) end-to-end.
5. **Preserve technical truth while killing clutter:** Never delete valid edge cases, CLI flags, code snippets, or formulas from the source note—relocate them into their logical section (`Mechanics`, `Code`, `Failure Modes`, or `Interview Angles`), strip `&#x20;`, remove empty headings, and repair broken links.

## Canonical 7-Section Blueprint

1. **YAML Frontmatter (strictly Line 1):**
   ```yaml
   ---
   module: "Module Title"
   topic: "Lesson Topic"
   subtopic: "Specific Concepts Covered"
   prerequisites: ["01-prev.md"]
   difficulty: "intermediate"
   tags: ["tag1", "tag2"]
   status: "unread"
   ---
   ```
   *(Never put `> [!NOTE]` callouts above `---`.)*
2. **`# Title`** + optional concise **Mermaid diagram** (`flowchart LR/TD`).
   - **Rule:** Double-quote EVERY label containing spaces, `(`, `)`, `/`, `:`, `<`, `>`, or `%` — e.g. `A["Client Request (L7 HTTP)"] -->|"TLS OK"| B["Origin Pool"]`.
3. **`## 1. The Problem & Intuition`** — What breaks without this, mental model, where it fits in the bigger picture.
4. **`## 2. First-Principles Mechanics`** (adapt subtitle to domain: `& Math`, `& Complexity`, `& Protocol Flow`, `& Payoffs`) — Core mechanism + tight comparison table.
5. **`## 3. Worked Numerical / Trace Example`** — Step-by-step trace with concrete values (inputs $\to$ intermediate state $\to$ result).
6. **`## 4. Minimal Code / Config / Execution Pattern`** — Clean, copy-pasteable snippet in the domain's idiomatic language (`python`, `java`, `yaml`, `hcl`, `bash`, `sql`). Verify Python with `ast.parse`.
7. **`## 5. Failure Modes, Edge Cases & Reality`** — Markdown diagnostic table (`Failure Mode | Symptom | Root Cause | Production/Real Fix`) + *"What breaks first in practice"*.
8. **`## 6. Interview Angles`** — `>= 3` high-signal questions tagged `[Easy]`, `[Medium]`, `[Hard]` with 2–4 sentence model answer, `**Cross-questions to expect:**`, and `**Trap:**`.
9. **`## 7. Takeaways & Connections`** — 3–5 crisp synthesis bullets + verified relative markdown links to adjacent lessons, runnable code/labs, and study aids.

## Verification Checklist (Mandatory Before Done)

- [ ] No stacked/duplicated intros (`Core Idea` + `One-Page Map` + `Concept Overview` + `Improved Notes` merged cleanly).
- [ ] Line 1 starts with `---`; valid double-quoted YAML frontmatter.
- [ ] KaTeX safety: currency dollars in prose escaped (`\$100`) whenever math `$...$` shares a paragraph, or clearly separated.
- [ ] All relative markdown links and sibling `README.md` / `SUMMARY.md` links resolve cleanly.
- [ ] Run `python3 scripts/audit_handbook.py <folder> --strict` (or on targeted folder) with zero hard errors and zero hygiene errors in modified files.
