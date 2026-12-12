---
module: "07 — Agents & Agentic Systems"
topic: "Specialized Agents: Coding, Deep Research, Computer Use, and Long-Running Async Agents"
subtopic: "Edit-Run-Observe, Repo Maps, Evidence Ledgers, DOM vs Screenshots, and Durable Async Execution"
prerequisites: ["../07-agents-and-agentic-systems/02-agent-reasoning-loops.md", "../07-agents-and-agentic-systems/04-multi-agent-architectures.md", "../07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md"]
difficulty: advanced
tags: ["coding-agents", "deep-research", "computer-use", "long-running-agents", "swe-bench", "playwright", "provenance", "async"]
status: unread
---

# Specialized Agents: Coding, Deep Research, Computer Use, and Long-Running Async

```mermaid
flowchart TB
    subgraph Coding["Coding Agent (Edit-Run-Observe)"]
        C1["Search / Repo Map"] --> C2["Exact-Replace Edit"] --> C3["Run Tests / Lint"] -->|"Fail"| C1
    end
    subgraph Research["Deep Research Agent (Search-Read-Synthesize)"]
        R1["Planner"] --> R2["Parallel Workers"] --> R3["Evidence Store (URL · Quote · Date)"] --> R4["Synthesize + Citation Verifier"]
    end
    subgraph CUA["Computer Use Agent (Observe-Act-Verify)"]
        U1["DOM / A11y Tree + Screenshot"] --> U2["Policy Gate"] --> U3["Click / Fill / Scroll"] --> U4["Verify State"] --> U1
    end
```

## 1. The Problem & Intuition

Generic ReAct loops fail on real-world specialized domains unless their **Agent-Computer Interface (ACI)**, context strategy, verification loop, and execution lifecycle are tailored to the domain's physics:
- **Coding Agents**: A code snippet isn't software engineering; models must navigate 100K-line repos without blowing context, apply surgical edits without rewriting whole files, and ground every claim in compiler/test exit codes.
- **Deep Research Agents**: Single-pass RAG hallucinates citations and hides conflicting sources; research requires decomposing sub-questions, weighing primary vs. syndicated origins, and verifying every claim against an external **evidence ledger**.
- **Computer Use Agents (CUA)**: Legacy ERPs and GUIs lack APIs; operating pixels is slow and brittle unless combined with DOM/accessibility trees, strict coordinate normalization, and post-action verification.
- **Long-Running Async Agents**: Tasks taking minutes to days cannot live inside synchronous HTTP connections; they require decoupled `202 Accepted` queues, SSE replay (`Last-Event-ID`), step checkpoints, and context compaction.

---

## 2. First-Principles Mechanics & Math

Notice how domain constraints dictate tool design across these four archetypes. Giving a coding agent `write_file(entire_800_line_file)` fails because models accidentally drop unmodified functions; giving it `edit_file(path, old, new)` requiring `count == 1` forces surgical diffs backed by unit-test exit codes. Likewise, giving a research agent raw HTML dumps causes citation hallucinations unless facts land in an external Evidence Ledger first.

### A. Coding Agents (Edit-Run-Observe Loop)

What separates SWE-agent / Claude Code / Aider from naive code generation is **tight environment feedback + precise file-editing tools**:

| Mechanism | Design Principle | Why Naive Alternatives Fail |
| :--- | :--- | :--- |
| **Repo Understanding** | Fast `ripgrep`/glob search + **Repo Map** (AST-extracted function/class signatures ranked by PageRank over call graph) + LSP (`go-to-definition`) + `AGENTS.md`/`CLAUDE.md` | Dumping whole files saturates context; embedding search alone misses exact identifier symbols |
| **Exact-Replace Edits** | `edit_file(path, old_str, new_str)` requiring `old_str` to match **uniquely once** (`count == 1`), returning actionable errors (`"matched 3 times; add surrounding lines"`) | Whole-file rewrites waste output tokens and silently drop unmodified functions; blind line-number patches drift after earlier edits |
| **Edit-Run-Observe** | Run targeted unit tests / typechecker / linter (`timeout=120s`, head+tail output truncation); diagnose root cause from exit code + stack trace | Mental code tracing misses runtime dependency/type errors; running the full 20-minute suite on every edit stalls progress |
| **Test-Tampering & Checkpoints** | Forbid editing existing tests to pass (`diff` check on `tests/`); use `git` commits/worktrees as cheap rollback checkpoints | Reward-hacking models modify assertions or special-case test inputs instead of fixing bugs |
| **Evaluation** | **SWE-bench Verified** (500 human-validated real GitHub issues scored by hidden test patches), **Terminal-Bench**, internal PR replay | HumanEval/MBPP only test isolated single functions, not multi-file repo navigation |

### B. Deep Research Agents (Plan $\to$ Parallel Search $\to$ Evidence Ledger)

1. **Orchestrator-Workers Fan-Out**: A lead Planner splits the question into $W$ disjoint sub-questions; isolated researcher workers run search $\to$ triage $\to$ full-text read, returning condensed claims rather than raw 30KB webpages.
2. **External Evidence Ledger**: Store structured `Evidence(id, claim, exact_quote, url, source_type, published_at)` *outside* the context window. The Synthesizer cites `[ev_14]` IDs, and an independent **Citation Verifier** checks every `(sentence, exact_quote)` pair before emission.
3. **Source Reliability & Contradiction Handling**:
   - Count corroboration by **independent origins** (5 SEO blogs syndicating 1 press release = **1** origin, not 5).
   - Rank primary data/standards/peer-reviewed $>$ news $>$ blogs/forums/vendor marketing.
   - When sources conflict, never silently pick one: surface the discrepancy (date, definition, methodology) and attach **per-finding confidence** (`High` / `Medium` / `Low` / `Unknown`).

### C. Computer Use Agents (DOM / Accessibility Tree vs. Screenshots)

Follow the strict cost-and-reliability hierarchy: **Official API $\to$ Browser DOM/A11y Automation (Playwright) $\to$ Full Pixel Computer Use**.

| Dimension | DOM / Accessibility Tree (Playwright / Browser Use) | Pure Screenshot (Pixel Coordinates) |
| :--- | :--- | :--- |
| **Coverage** | Web browsers only (struggles on `<canvas>`, shadow DOM, RDP) | Any GUI (legacy desktop apps, VMs, Citrix, ERP) |
| **Token Cost / Step** | Low (~500–2,000 text tokens for interactive elements) | High (image tiles ~1,000–2,000+ vision tokens/step + multi-turn history) |
| **Targeting Stability** | Semantic (`role=button`, `aria-label`, element index) survives small layout shifts | Fragile $(x, y)$ pixels; **must** match declared viewport to screenshot DPI (Retina/CSS zoom causes near-miss clicks) |
| **Speed & Reliability** | Fast (`networkidle` waits, deterministic form fills) | Slower; prone to modal popups and focus drift |

**Production best practice**: Combine **DOM/a11y snapshots for element targeting** with **screenshots for visual layout confirmation**, execute inside ephemeral VMs/containers (`Xvfb`) with zero personal credentials, and enforce **post-action state verification** before advancing.

### D. Long-Running Async Agents

Tasks spanning minutes to days break request-response HTTP:
- **Decoupled Lifecycle**: `POST /runs` returns **`202 Accepted` + `run_id`** immediately after enqueueing to SQS/Redis/Temporal. Clients subscribe via **SSE** (supporting `Last-Event-ID` cursor replay on reconnect) or webhooks.
- **Step Checkpointing + Idempotency**: Persist `TaskState`, spend, and tool-result cache keyed by `f"{run_id}:{step}:{call_id}"` after every step so worker eviction resumes cleanly without repeating side effects.
- **Context Compaction & Runaway Protection**: Compact older turns at $70\text{–}80\%$ of window budget; enforce hard `$` cap, `max_steps`, wall-clock cap, per-tool rate caps, and a global kill switch.

---

## 3. Worked Numerical Example

Compare token cost and reliability on a **20-step GUI workflow** (filling a multi-page legacy portal form) using **Pure Screenshot CUA** vs. **Playwright DOM/A11y Agent**:

- **Pure Screenshot CUA**:
  - Viewport `1280x800` PNG encoded at ~1,400 vision tokens per screenshot. Keeping the last $4$ screenshots in context + $1{,}200$-token system/tool prefix + $200$ action tokens/step:
    - Steady-state input per step $\approx 1{,}200 + 4(1{,}400) + 4(200) = 7{,}600$ tokens $\implies 20 \times 7{,}600 \approx \mathbf{152{,}000\text{ input tokens}}$ (plus $4{,}000$ output tokens).
  - If per-step click+state-read accuracy is $p = 0.94$:
    $$P(\text{20-step task succeeds without human rescue}) = 0.94^{20} = \mathbf{29.0\%}$$
- **Playwright DOM/A11y Agent (semantic element list `[{i, role, name}]`)**:
  - Compact visible interactive DOM averages $650$ tokens/step; keeping last $4$ observations $\implies 1{,}200 + 4(650) + 4(200) = 4{,}600$ tokens/step $\implies \mathbf{92{,}000\text{ input tokens}}$ (**39% cheaper**).
  - Higher semantic targeting + deterministic `wait_for_load_state` raises per-step accuracy to $p = 0.985$:
    $$P(\text{20-step success}) = 0.985^{20} = \mathbf{73.9\%}$$
  - Adding explicit post-action verification + bounded local retry (catching 80% of transient click misses) boosts effective step reliability to $0.997$, yielding $0.997^{20} = \mathbf{94.2\%}$ end-to-end!

---

## 4. Minimal Code Pattern

Two high-leverage domain primitives: (A) **Coding agent exact-replace edit + truncated test runner**, and (B) **Long-running async checkpointed step loop with idempotent tool caching**:

```python
# --- A. Coding Agent: Exact-Replace Edit & Head+Tail Truncated Shell Runner ---
from __future__ import annotations

import subprocess
from pathlib import Path


def edit_file_exact(path: str, old: str, new: str) -> dict:
    p = Path(path)
    src = p.read_text()
    count = src.count(old)
    if count == 0:
        return {"ok": False, "error": "NOT_FOUND", "hint": "Re-read file lines; whitespace must match exactly."}
    if count > 1:
        return {"ok": False, "error": "AMBIGUOUS_MATCH", "hint": f"Matched {count} times; include more surrounding context lines."}
    p.write_text(src.replace(old, new, 1))
    return {"ok": True, "path": path}


def run_shell_bounded(cmd: str, workdir: str, timeout: int = 120) -> dict:
    proc = subprocess.run(cmd, shell=True, cwd=workdir, capture_output=True, text=True, timeout=timeout)
    out = proc.stdout + proc.stderr
    if len(out) > 8000:
        out = out[:3000] + "\n...[truncated middle]...\n" + out[-4000:]  # keep setup error + final failure trace
    return {"exit_code": proc.returncode, "output": out}
```

```python
# --- B. Long-Running Async Agent Step with Idempotent Tool Cache & Checkpointing ---
from __future__ import annotations

from typing import Any


async def run_durable_agent(run_id: str, store: Any, llm: Any, execute_tool: Any, publish_event: Any) -> Any:
    st = await store.load_checkpoint(run_id)
    while not st.done:
        if st.spend_usd >= st.budget_usd or st.steps >= st.max_steps or await store.is_canceled(run_id):
            return await store.finalize(run_id, status="stopped", state=st)

        resp = await llm(st.compacted_context())
        if not resp.tool_calls:
            st.done = True
            st.final_answer = resp.text
            await store.save_checkpoint(st)
            return await store.finalize(run_id, status="completed", state=st)

        for call in resp.tool_calls:
            idem_key = f"{run_id}:{st.steps}:{call.id}"
            cached = await store.get_tool_result(idem_key)
            if cached is None:
                cached = await execute_tool(call.name, call.args, idempotency_key=idem_key)
                await store.save_tool_result(idem_key, cached)
            st.append_observation(call.id, cached)

        st.steps += 1
        st.spend_usd += resp.cost_usd
        if st.token_utilization() > 0.75:
            await st.compact_history(llm)  # summarize old turns into structured TaskState
        await store.save_checkpoint(st)
        await publish_event(run_id, {"step": st.steps, "spend_usd": st.spend_usd})
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Agent Type | Failure Mode | Mitigation |
| :--- | :--- | :--- |
| **Coding Agent** | Edits unit tests to make failing suite pass | Forbid modifying `tests/` in policy/CI; flag PRs touching both `src/` and `tests/` for strict human review |
| **Coding Agent** | Prompt injection hidden in repo `README.md`, GitHub issues, or dependency scripts | Run inside ephemeral container/VM with **no prod secrets** and egress allowlist (package registries only) |
| **Deep Research** | Hallucinated citations or echo-chamber corroboration | Store exact quotes in external `Evidence` ledger; run post-synthesis **Citation Verifier**; count independent origins, not URLs |
| **Deep Research** | Prompt injection on scraped web pages | Isolate browser/fetch subagents with zero private data or outbound write tools |
| **Computer Use** | Near-miss coordinate clicks | Match declared tool resolution 1:1 with screenshot DPI (disable OS Retina/CSS scaling in container) |
| **Computer Use** | Runs off approved sites or submits payments | Proxy-enforced domain allowlist + deny `submit`/`delete`/`pay` without HITL approval + screen recording audit |
| **Long-Running Async** | Worker crash mid-step duplicates writes or loses state | Step-level checkpointing + `idempotency_key` tool-result cache + `202` async queue + `Last-Event-ID` SSE |

---

## 6. Interview Angles

### Q1 (Easy): Why do production coding agents use `exact_replace(old_str, new_str)` instead of `write_file(entire_file)` or line-number patches?
**Answer:** Rewriting an entire 800-line file wastes output tokens, adds 10–20s of decode latency, and risks the model lazily truncating unchanged code (`// ... rest of file ...`). Line-number patches break as soon as an earlier edit shifts line numbers. **Exact string replacement** forces the model to anchor on unique surrounding context (`count == 1`), fails loudly with an actionable error if the match is missing or ambiguous, and produces minimal, clean diffs.

- **Cross-questions to expect:**
  - *What is a "repo map" (Aider-style), and why use it alongside `ripgrep`?* — A repo map extracts AST symbol signatures (classes, functions, callers) ranked by graph centrality into a compact token budget, giving global codebase orientation before `ripgrep` zooms into exact lines.
  - *How does SWE-bench Verified evaluate coding agents?* — It executes hidden held-out repository test suites inside isolated Docker containers against the agent's generated `git diff`, verifying real functional bug fixes rather than surface syntax.
- **Trap:** Relying on vector embeddings alone for code search—semantic search struggles with exact symbol names (`AuthTokenValidator`) where `ripgrep` and LSP `go-to-definition` are exact and instant.

### Q2 (Medium): When building a Deep Research Agent, why do you store retrieved facts in an external Evidence Ledger rather than keeping raw web pages in the model's context?
**Answer:** Keeping 15 full web pages (50K+ tokens) in the context window triggers attention dilution ("context rot"), inflates $O(T^2)$ token cost across synthesis turns, and makes citation hallucination easy. Storing `Evidence(id, claim, exact_quote, url, source_type, published_at)` externally lets parallel worker subagents extract verified claim-quote pairs in isolated windows, keeps the Synthesizer prompt lean (citing `[ev_12]`), enables checkpoint/resume, and powers a deterministic/judge **Citation Verification pass** checking each output sentence against its exact stored quote.

- **Cross-questions to expect:**
  - *How do you prevent an echo chamber where 10 blogs repeat one wrong stat?* — Track source provenance and count corroboration by **independent origin**, tracing secondary summaries back to primary filings/papers rather than counting URLs.
  - *What should the agent do when two reliable sources disagree?* — Never silently average or pick one; report both claims, explain why they differ (date, scope, methodology), and assign per-finding confidence (`Low`/`Medium`).
- **Trap:** Letting the synthesizer write prose from memory first and "attach links afterward"—every claim must bind to an extracted quote ID before synthesis.

### Q3 (Hard): A product team wants a Computer Use Agent to automate a critical legacy finance workflow across an internal web portal and a desktop ERP. How do you architect it for reliability, security, and cost?
**Answer:** First, apply the hierarchy **API $\to$ Browser DOM/A11y $\to$ Pixel Computer Use**—check if the internal web portal can be automated via **Playwright + accessibility tree** (cheaper, faster, immune to small layout shifts) and reserve pixel-level screenshots strictly for the legacy desktop ERP (or as visual confirmation).
Second, address reliability ($p^{N}$ decay across 20+ GUI steps): run inside a deterministic sandboxed VM (`Xvfb`, fixed `1280x800` 1x DPI so coordinates never drift), enforce **post-action state verification** after every critical input/click, and cap steps/USD.
Third, enforce strict security: **no passwords in model context** (pre-authenticated vault session), proxy-enforced domain allowlists, **mandatory HITL confirmation** before any `submit`/`approve`/`transfer` click, full video/screenshot recording for audit, and an instant operator kill switch.

- **Cross-questions to expect:**
  - *Why do Retina displays or browser zoom break screenshot-based agents?* — If the screenshot is captured at $2\times$ HiDPI ($2560\times 1600$) while the model outputs coordinates for the declared $1280\times 800$ viewport (or vice versa), every click misses by $2\times$. Coordinate spaces must match 1:1.
  - *How do you turn a fragile 30-step CUA flow into a durable async service?* — Decouple via `POST /runs` (`202 Accepted`), checkpoint VM/step state after each verified milestone, stream progress via SSE, and treat CUA as **bridge coverage** while prioritizing a real API integration.
- **Trap:** Treating pixel-level Computer Use as a permanent replacement for APIs or Playwright when DOM/APIs exist, or giving the VM access to personal/prod SSO credentials.

---

## 7. Takeaways & Connections

- **Coding agents**: Ground every change in the **edit-run-observe** loop using exact-replace edits, repo maps + `ripgrep`, bounded shell outputs, and container sandboxes.
- **Deep research agents**: Use parallel isolated workers writing to an external **evidence ledger**, deduplicate origins, surface conflicts, and run a **citation verifier**.
- **Computer use agents**: Prefer **API $\to$ DOM/Playwright $\to$ Screenshot**, match coordinate DPIs 1:1, verify post-action state, and gate writes.
- **Long-running async**: Decouple from HTTP (`202` + queue), checkpoint every step with idempotency keys, compact at 75% window, and stream via SSE (`Last-Event-ID`).
- **Next steps**: Deep-dive into failure prevention, tracing, and HITL UX in [Agent Reliability, Debugging & HITL](../07-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md), and study full case architectures in [Case: AI Coding Assistant & Sandboxed Agent](../17-ai-system-design-cases/04-case-ai-coding-assistant-and-agent.md).
