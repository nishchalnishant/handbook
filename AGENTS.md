# AGENTS.md

Workspace-wide instructions for coding and documentation agents operating across `/Users/nishchalnishant/Documents/GitHub/handbook/`.

## Canonical Reference & Scope
- Treat `ai-engineering/` as the gold standard reference implementation for clarity, seamless causal prose flow, 7-section lesson structure, Mermaid diagram hygiene, frontmatter validity, and link integrity.
- Detailed authoring rules, domain adaptations, and tiered subagent guidelines live in [CLAUDE.md](CLAUDE.md).
- Skills live in both `.claude/skills/` (Claude Code) and `.agents/skills/` (Antigravity / workspace discovery):
  - `handbook-audit` — Structural, link, prose-hygiene, and coverage auditing before making edits.
  - `handbook-rewrite` — Rewriting disjointed or bullet-heavy notes into intuitive, cohesive 7-section lessons.
  - `handbook-restructure` — Consolidating duplicate trees (`Summary`/`summary.md`, stitched notes, stray directories), syncing `SUMMARY.md`, and generating verified study aids.

## Hard Invariants
1. **Frontmatter first:** Every `.md` file (except `SUMMARY.md`) must start on line 1 with `---` and close cleanly with `---`. Never place callouts (`> [!NOTE]`) above frontmatter.
2. **Mermaid safety:** Double-quote every Mermaid node or edge label containing spaces, parentheses, slashes, colons, or comparison operators (`A["Label (Detail)"]`, `-->|"Condition (Detail)"|`).
3. **KaTeX / Dollar safety:** Never mix unescaped currency `$` (`\$100`) and LaTeX math in the same paragraph.
4. **Single cohesive voice:** Merge and eliminate legacy `"Improved Notes"`, `&#x20;` HTML entities, CRLF `\r` line endings, and empty headings when rewriting a file.
5. **Mandatory verification:** Run `python3 scripts/audit_handbook.py <folder> --strict` after edits and fix all reported issues before finishing.

<!-- nis-context:start (managed: edit Documents/GitHub/.nis-context/, then re-run apply_context.py) -->

## About the owner (Nis)

- Nishchal Nishant ("Nis"), Machine Learning Engineer at GSK, Bengaluru (IST, UTC+5:30). Recently moved into a full-stack AI engineer role: end-to-end ML projects, owning AI, frontend, backend and database for multi-region rollout.
- 4+ years across GenAI, MLOps and production ML. Core stack: Python, FastAPI, Azure (AKS, Azure ML, Azure OpenAI), Terraform, Airflow, Kafka, vLLM, RAG/LangChain, LoRA/QLoRA fine-tuning.
- GitHub: `nishchalnishant`. Local repos live in `~/Documents/GitHub`. Personal site: nishchalnishant.in (cheat sheets go under `/cheatsheets/`).
- Uses one harness (T3 Code) to run Claude Code, Antigravity and Grok Build on parallel workstreams across these repos.

## How to work with Nis

- He often dictates by voice, so prompts can be fragmented or have misheard words (e.g. a model name). Work out the intent from context and only ask when a wrong guess would be costly.
- Ship one working version first, then iterate. Don't over-build before something runs.
- Keep cost in mind: he pays in USD from India, so prefer the cheapest model or service that does the job and say what anything paid will cost before using it.
- Never delete his old repos or work. Make it private or archive it instead (forks of other people's repos can be deleted).
- Running experiments on your own is fine, but tell him what you started and why.
- Never print, log or commit secrets (broker TOTP keys, API keys, tokens). They live in server secrets or `.env` files and stay out of git.
- Before finishing, leave a short note of what changed and what's next in the repo's `NOTES.md` (create it if missing), so the next agent or thread can pick up from there.

## Work efficiently (tokens are limited and shared across parallel threads)

- Start with the `orient` skill, finish with `verify` (if this repo has it) and then `handoff`. These live in `.claude/skills/` and `.agents/skills/`.
- Search before reading (`rg -n`), read only the line ranges you need, and pipe long output through `tail`/`head`.
- For library or framework docs, use the `context7` MCP (or `astro-docs` in the site repo) instead of guessing or broad web searches.
- Keep replies short: what changed, the result of the checks, and what's next. No step-by-step narration.

## Right model for the job (Claude agents in `.claude/agents/`)

- Reading, searching, summarizing logs or results: `explorer` / `results-analyst` (Haiku, cheapest).
- Everyday implementation: the thread's default model (Gemini 4 Hydrogen in T3 Code; Sonnet when Claude runs it).
- Reviews before commit: `code-reviewer`, `security-auditor`, plus `risk-checker` (AlgoTrading) or `compliance-reviewer` (insurance), all Sonnet.
- Strategy and backtest audits: `quant-auditor` (Opus). Expensive, so use it only when a result could change a trading decision.
- Never use the most expensive model to read files or run commands; hand that to `explorer`.
- Agents that can't call Claude agents (Gemini, Cursor): treat the matching `.claude/agents/<name>.md` as a checklist and apply it yourself before committing.

<!-- nis-context:end -->
