---
module: "00 — Overview & Study Roadmap"
topic: "AI Engineering Foundations"
subtopic: "Study Plans and Role Tracks"
prerequisites: ["01-what-is-ai-engineering.md", "02-the-ai-landscape-and-model-selection.md"]
difficulty: beginner
tags: ["study-plan", "interview-prep", "role-tracks", "roadmap", "curriculum"]
status: unread
---
# Study Plans & Role Tracks

```mermaid
flowchart LR
    P0["00 Overview"] --> P1["01 How LLMs Work Primer"]
    P1 --> P2["02-07 Applied SWE On-Ramp (APIs, Prompt, Embed, RAG, Tools, Agents)"]
    P2 --> P3["08-12 Deep Internals & Serving (Transformers, Arch, Pretrain, FT, Infra)"]
    P3 --> P4["13-16 Prod Ops & Modalities (LLMOps, Evals, Safety, Multimodal)"]
    P4 --> P5["17 System Design Cases"]
    P5 --> P6["18 Interview Prep Battle Pack"]
```

## 1. The Problem & Intuition

"AI Engineering" is an umbrella title used by companies for four very different day-to-day jobs. Preparing identically for all four wastes precious prep hours: an Applied AI loop tests RAG debugging, eval design, and async Python, while an AI Infra loop goes deep on KV-cache memory bandwidth, continuous batching, and tensor parallelism.

This guide organizes the **19-module curriculum (`00`–`18`)** and its runnable labs ([Labs Overview](../labs/README.md)) around an **Applied-First, Deep-Second progression**:
1. **Orientation & Primer (`00`–`01`):** Build role clarity and chronological intuition for how modern LLMs work before touching heavy math.
2. **Applied SWE On-Ramp (`02`–`07`):** Ship real LLM systems early—async APIs, context engineering, embeddings, hybrid RAG, MCP tools, and bounded agents.
3. **Deep Internals & Infra (`08`–`12`):** Open the hood once you have practical context—attention math, KV-cache sizing, alignment, LoRA, quantization, and vLLM/serving physics.
4. **Prod Ops, Cases & Battle Pack (`13`–`18`):** Master LLMOps, statistical evals, agent security, multimodal/voice pipelines, end-to-end system design cases, and interview drills.

## 2. First-Principles Mechanics & Curriculum Architecture

### The 19-Module Dependency Map

Attempting advanced modules without their upstream concepts turns interview prep into brittle memorization. You cannot debug KV-cache fragmentation in Module `12` without understanding GQA and attention state in Module `09`, and you cannot design safe agents in Module `07` without tool schemas from Module `06` and injection defenses from Module `15`.

| Phase | Modules | Core Engineering Outcome | Companion Labs |
|---|---|---|---|
| **Orientation & Primer** | `00` Overview, `01` Primer | Vocabulary, escalation ladder, mental model of base vs. aligned vs. reasoning LLMs | — |
| **Applied SWE On-Ramp** | `02` Python/APIs, `03` Prompt/Context, `04` Embeddings, `05` RAG, `06` Tools/MCP, `07` Agents | Build resilient streaming clients, ACL-aware hybrid RAG, and bounded MCP agents | `04_hybrid_bm25_rrf_rag.py`, `05_tool_agent_policy_mcp.py` |
| **Deep Internals & Infra** | `08` Transformers, `09` Architectures, `10` Pretrain/RL, `11` Fine-Tuning, `12` Inference Serving | Size VRAM/KV-cache, implement BPE/attention/LoRA from scratch, tune serving SLAs | `01_bpe_tokenizer.py`, `02_attention_...py`, `03_lora_from_scratch.py` |
| **Production Ops & Modalities** | `13` LLMOps, `14` Evaluation, `15` Safety/Security, `16` Multimodal/Voice | Calibrate LLM judges, defend against prompt injection, design gateways & voice loops | `06_eval_harness.py` |
| **Synthesis & Prep** | `17` System Design Cases, `18` Interview Prep | Execute timed 45-min whiteboard designs and live coding patterns | All labs (`tests/test_labs.py`) |

### Role-Track Competency Matrix

Use this matrix to weight depth (`Deep` = math + code + failure modes; `Core` = conceptual mastery + tradeoffs; `Skim` = baseline literacy):

| Phase / Pillar | Applied AI Engineer | Agentic AI Engineer | Fine-Tuning & Post-Training | AI Infra & Serving |
|---|---|---|---|---|
| **`02`–`03` Python, APIs & Context** | **Deep** | **Deep** | Core | Core |
| **`04`–`05` Embeddings & RAG** | **Deep** | **Deep** | Skim / `04-01` | Skim |
| **`06`–`07` Tools, MCP & Agents** | **Deep** | **Deep** | Skim | Skim |
| **`08`–`10` Internals & Alignment** | Core (mental model) | Core | **Deep** | **Deep** (`08`–`09`) |
| **`11` Fine-Tuning & PEFT** | Core (`11-01` decision) | Skim | **Deep** | Core (`11-03/06`) |
| **`12` Inference & Serving** | Core (`12-01/04/07`) | Core (`12-01`) | Core (`12-04`) | **Deep** (all) |
| **`13`–`15` Ops, Evals & Security** | **Deep** | **Deep** (`14`, `15-02`) | **Deep** (`14`) | Core (`13-02/06`) |
| **`16` Multimodal & Voice** | Case-dependent | Core (`16-01/04`) | Optional | Core (streaming) |
| **`17`–`18` Cases & Interview Prep** | **Deep** (`17-01/02/07`) | **Deep** (`17-03/04/05`) | **Deep** (`18-01/02`) | **Deep** (`17-06`, `18`) |

## 3. Worked Decision & Schedule Trace

Never cram Applied SWE topics and deep Transformer/RL calculus into the same afternoon. Sequence conceptually coupled blocks together and respect dependency order.

### Trace A — The 7-Day Intensive Sprint (Applied / Agentic Loop Next Week)

Assume `3.5 hours/day` (`24.5 hours` total) for a backend engineer targeting an Applied or Agentic AI role:

1. **Day 1 — Orientation, LLM Intuition & Resilient APIs (`00`, `01`, `02`, `03-01..03`):**
   - *Morning:* Escalation ladder (`00`), base vs. SFT vs. reasoning LLMs (`01`), Python generators/Pydantic v2 (`02-01`), token buckets + `tenacity` retries (`02-02`), sampling/logprobs/SSE (`02-03`), constrained decoding (`02-04`).
   - *Afternoon:* Prefix-cache-aware context ordering (`03-03`) + write a resilient async JSON extractor with error-feedback retries.
2. **Day 2 — Embeddings, Vector Search & Production RAG (`04`, `05-01..04, 07..08`):**
   - *Morning:* Contrastive embeddings (`04-01`), HNSW vs. IVF-PQ RAM sizing (`04-03`), chunking + BM25/RRF hybrid search + cross-encoder reranking (`05-02/03`), ACL filtering & citations (`05-07`).
   - *Afternoon:* Run and extend `labs/04_hybrid_bm25_rrf_rag.py` with pre-retrieval `tenant_id` ACL filtering; run a RAG failure diagnosis drill (`05-08`).
3. **Day 3 — Tools, MCP, Agents & Agent Security (`06`, `07`, `15-01..02`):**
   - *Morning:* Execute-respond loop & tool schema scaling (`06-01/02`), MCP wire model & transports (`06-03/04`), workflows vs. ReAct/Plan-Execute + durable execution (`07-01/02/05`), prompt injection & the Lethal Trifecta (`15-01/02`).
   - *Afternoon:* Run and modify `labs/05_tool_agent_policy_mcp.py` to block tainted sessions after untrusted web reads.
4. **Day 4 — Evaluation, Error Analysis & LLMOps (`13-01..04`, `14-01..03, 05`):**
   - *Morning:* Gateway routing, semantic/prefix caching, model cascades (`13-01..03`), eval-driven dev, error analysis, LLM-as-a-judge bias + Rogan-Gladen calibration (`14-01..03`).
   - *Afternoon:* Run `labs/06_eval_harness.py`; practice computing paired bootstrap CIs and `pass@k` vs. `pass^k` (`14-04`).
5. **Day 5 — Targeted Internals & Serving Physics (`08-03`, `09-02..03`, `11-01/03`, `12-01..02/04`):**
   - *Morning:* Focused systems intuition (skip full derivations): why attention is $O(T^2)$ (`08-03`), GQA/MLA KV-cache formula $2 b s l n_{\text{kv}} h_d$ (`09-02`), MoE vs. dense (`09-03`), when not to fine-tune + LoRA rank (`11-01/03`).
   - *Afternoon:* Prefill compute-bound vs. decode memory-bandwidth-bound roofline (`12-01`), PagedAttention (`12-02`), quantization (`12-04`) + 15-minute VRAM/TTFT sizing drills.
6. **Day 6 — End-to-End AI System Design Cases (`17-01..04, 07`):**
   - *Morning:* Five-estimate framework (`17-01`) + Enterprise ACL RAG case (`17-02`).
   - *Afternoon:* Timed 45-minute mock designs for Support Action Agent (`17-03`) and Coding Agent (`17-04`).
7. **Day 7 — Battle Pack & Live Coding Muscle Memory (`18-01..05`, `CHEATSHEET.md`, `FLASHCARDS.md`):**
   - *Morning:* Tradeoffs matrix (`18-02`), live coding patterns (`18-03`), STAR+L behavioral stories (`18-04`).
   - *Afternoon:* Pre-interview checklist (`18-05`) + rapid recall with `FLASHCARDS.md`.

*(Note for **AI Infra** or **Post-Training** loops on a 7-day sprint: swap Days 2–3 depth into `08`–`12` + Labs `01`, `02`, `03` + Case `17-06` Multi-Tenant Serving Platform.)*

### Trace B — The 4-Week End-to-End Mastery Plan

| Week | Focus & Phase | Exact Modules | Deliverable / Lab Gate |
|---|---|---|---|
| **Week 1** | **Orientation, Primer & API/Retrieval Base** | `00`, `01`, `02`, `03`, `04` | Resilient async structured-output client + HNSW RAM sizing sheet |
| **Week 2** | **RAG, Tools, Agents & Security** | `05`, `06`, `07`, `15` | Hybrid BM25+RRF RAG with ACLs (`labs/04_hybrid_bm25_rrf_rag.py`) + Policy-gated MCP agent (`labs/05_tool_agent_policy_mcp.py`) |
| **Week 3** | **Deep Internals, Alignment, Fine-Tuning & Serving** | `08`, `09`, `10`, `11`, `12` | BPE, RoPE/GQA/KV-cache, and LoRA labs (`labs/01`, `02`, `03`) + full `pytest` pass |
| **Week 4** | **LLMOps, Evals, Modalities, Cases & Mocks** | `13`, `14`, `16`, `17`, `18` | Calibrated eval runner (`labs/06_eval_harness.py`) + 3 timed System Design cases (`17`) + Battle Pack (`18`) |

### Exact Role-Track Module Maps (`00`–`18`)

- **Applied AI Engineer:** Master `00`, `01`, `02`, `03`, `04`, `05`, `06`, `13`, `14`, `15-01/03/04`, `17` (`01`, `02`, `07`), `18`. Read `07`, `08-03`, `09-02`, `11-01`, `12-01/04/07` for architectural literacy.
- **Agentic AI Engineer:** Master `00`, `01`, `02`, `03`, `05`, `06` (all), `07` (all), `13-04/06`, `14-01/04`, `15-01/02`, `16-04`, `17` (`01`, `03`, `04`, `05`), `18`.
- **Fine-Tuning & Post-Training Engineer:** Master `00`, `01`, `02-04`, `08` (all), `09` (all), `10` (all), `11` (all), `12-04`, `14-01/02/03`, `18`.
- **AI Infra / Serving Engineer:** Master `00`, `01`, `02-02/03/04`, `03-03` (prefix caching), `08-03/04/05`, `09-02/03/04`, `11-03/06`, `12` (all), `13-01/02/03/06`, `17-06`, `18`.

## 4. Minimal Code Pattern

### Dependency-Aware Readiness Diagnostic & Role-Track Scheduler

This diagnostic helper checks prerequisite gates across the `00`–`18` graph, filters modules by role track relevance, and fits an actionable schedule inside your actual study-hour budget instead of blindly cramming incompatible modules:

```python
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class ModuleSpec:
    id: str
    title: str
    hours: float
    prereqs: tuple[str, ...]
    # Relevance weights (0.0 = skip, 0.5 = skim, 1.0 = deep master)
    relevance: dict[str, float]


CURRICULUM: tuple[ModuleSpec, ...] = (
    ModuleSpec("00", "Overview & Landscape", 1.5, (), {"applied": 1.0, "agentic": 1.0, "post_train": 0.5, "infra": 0.5}),
    ModuleSpec("01", "How LLMs Work Primer", 2.0, ("00",), {"applied": 1.0, "agentic": 1.0, "post_train": 1.0, "infra": 1.0}),
    ModuleSpec("02", "Python & API Foundations", 4.0, ("01",), {"applied": 1.0, "agentic": 1.0, "post_train": 0.5, "infra": 0.8}),
    ModuleSpec("03", "Prompt & Context Eng", 3.5, ("02",), {"applied": 1.0, "agentic": 1.0, "post_train": 0.3, "infra": 0.5}),
    ModuleSpec("04", "Embeddings & Vector Search", 4.0, ("02",), {"applied": 1.0, "agentic": 0.8, "post_train": 0.3, "infra": 0.2}),
    ModuleSpec("05", "RAG Systems", 5.5, ("03", "04"), {"applied": 1.0, "agentic": 0.9, "post_train": 0.2, "infra": 0.2}),
    ModuleSpec("06", "Tool Use & MCP Protocols", 4.0, ("02", "03"), {"applied": 0.9, "agentic": 1.0, "post_train": 0.2, "infra": 0.2}),
    ModuleSpec("07", "Agents & Durable Exec", 5.5, ("06",), {"applied": 0.7, "agentic": 1.0, "post_train": 0.2, "infra": 0.2}),
    ModuleSpec("08", "Transformer & NLP Foundations", 5.0, ("01",), {"applied": 0.5, "agentic": 0.4, "post_train": 1.0, "infra": 0.9}),
    ModuleSpec("09", "Model Architectures & KV", 5.0, ("08",), {"applied": 0.5, "agentic": 0.4, "post_train": 1.0, "infra": 1.0}),
    ModuleSpec("10", "Pretraining, RLHF, GRPO", 5.5, ("08", "09"), {"applied": 0.3, "agentic": 0.3, "post_train": 1.0, "infra": 0.4}),
    ModuleSpec("11", "Fine-Tuning & PEFT", 5.0, ("09", "10"), {"applied": 0.5, "agentic": 0.3, "post_train": 1.0, "infra": 0.6}),
    ModuleSpec("12", "Inference & AI Infra", 6.5, ("09",), {"applied": 0.6, "agentic": 0.4, "post_train": 0.5, "infra": 1.0}),
    ModuleSpec("13", "AI Arch & LLMOps", 4.5, ("02", "05"), {"applied": 1.0, "agentic": 0.9, "post_train": 0.3, "infra": 0.8}),
    ModuleSpec("14", "Evaluation & Error Analysis", 5.0, ("05",), {"applied": 1.0, "agentic": 1.0, "post_train": 1.0, "infra": 0.4}),
    ModuleSpec("15", "Safety, Security & Gov", 4.5, ("06", "07"), {"applied": 0.9, "agentic": 1.0, "post_train": 0.6, "infra": 0.4}),
    ModuleSpec("16", "Multimodal & Voice AI", 3.5, ("02", "06"), {"applied": 0.6, "agentic": 0.7, "post_train": 0.4, "infra": 0.4}),
    ModuleSpec("17", "AI System Design Cases", 5.5, ("05", "07", "13", "14"), {"applied": 1.0, "agentic": 1.0, "post_train": 0.6, "infra": 1.0}),
    ModuleSpec("18", "Interview Prep Battle Pack", 4.0, ("17",), {"applied": 1.0, "agentic": 1.0, "post_train": 1.0, "infra": 1.0}),
)


def build_study_schedule(
    role: str,
    completed: set[str],
    days: int,
    hours_per_day: float,
) -> list[dict]:
    """Produce a dependency-safe schedule compressed cleanly to fit your budget."""
    budget = days * hours_per_day
    remaining = [m for m in CURRICULUM if m.id not in completed and m.relevance[role] >= 0.4]

    # Topological sort respecting prerequisites, breaking ties by role relevance
    done = set(completed)
    ordered: list[ModuleSpec] = []
    pool = list(remaining)
    while pool:
        ready = [m for m in pool if all(p in done or p not in {x.id for x in pool} for p in m.prereqs)]
        if not ready:
            ready = [pool[0]]
        ready.sort(key=lambda m: (-m.relevance[role], int(m.id)))
        pick = ready[0]
        ordered.append(pick)
        done.add(pick.id)
        pool.remove(pick)

    # First keep only core (relevance >= 0.8) if budget is tight; otherwise include skims too
    core = [m for m in ordered if m.relevance[role] >= 0.8]
    core_hours = sum(m.hours for m in core)
    include_skim = budget >= core_hours
    active = ordered if include_skim else core

    raw_hours = [m.hours * (1.0 if m.relevance[role] >= 0.8 else 0.4) for m in active]
    scale = min(1.0, budget / max(1e-6, sum(raw_hours)))

    plan: list[dict] = []
    for m, raw in zip(active, raw_hours):
        alloc = max(0.5, round(raw * scale * 2) / 2)
        mode = "DEEP" if (m.relevance[role] >= 0.8 and scale >= 0.75) else ("SPRINT" if m.relevance[role] >= 0.8 else "SKIM")
        plan.append({"module": m.id, "title": m.title, "mode": mode, "hours": alloc})
    for m in ordered:
        if m not in active:
            plan.append({"module": m.id, "title": m.title, "mode": "DEFER", "hours": 0.0})
    return plan


if __name__ == "__main__":
    sprint = build_study_schedule(role="agentic", completed={"00", "01"}, days=7, hours_per_day=3.5)
    total_h = sum(r["hours"] for r in sprint)
    print(f"7-Day Agentic Sprint (allocated={total_h:.1f}h / budget=24.5h):")
    for row in sprint:
        print(f"  M{row['module']} ({row['mode']:6s}, {row['hours']:4.1f}h): {row['title']}")
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Prep Mistake | Why It Fails Interviews | Fix |
|---|---|---|
| **Reading without calculating** | System design rounds require token/VRAM/QPS/cost estimates on a whiteboard | Memorize key constants in [CHEATSHEET.md](../CHEATSHEET.md); practice 5-minute sizing drills |
| **Cramming Applied + Deep too early** | Trying to master RAG, agents, KV cache, and GRPO on Day 2 yields shallow recall across all four | Follow the `02–07` Applied On-Ramp first, then layer `08–12` Internals on a dedicated block |
| **Framework-only knowledge** | Interviewers probe what LangChain, DSPy, or vLLM actually do under the hood | Run raw implementations in [labs/](../labs/README.md) before using framework abstractions |
| **Neglecting Eval & Failure Modes** | Senior loops spend 40%+ of time on "what breaks in prod and how do you measure it?" | Always pair every architecture choice with failure diagnostics and eval metrics |
| **Zero coding muscle memory** | Live coding tests async fan-out, rate limiting, SSE parsing, and RAG fusion | Practice patterns in [Coding Interview Patterns](../18-interview-prep/03-coding-interview-patterns.md) and [labs/](../labs/README.md) |

## 6. Interview Angles

### Q1 (Easy): How should you prepare differently for an Applied AI Engineer interview vs. an AI Infrastructure Engineer interview?
**Answer:** Applied AI interviews evaluate system reliability around models: context engineering, hybrid RAG, tool schemas, structured output validation, eval-driven development, prompt injection defense, and cost/latency routing (`02`–`07`, `13`–`15`). AI Infrastructure interviews evaluate serving physics and distributed systems: prefill compute-bound vs. decode memory-bandwidth-bound execution, KV-cache memory sizing, PagedAttention, continuous batching, speculative decoding, quantization, and tensor/pipeline parallelism (`08`–`09`, `12`, `17-06`).

**Cross-questions to expect:**
- *What overlap exists between the two?* -> Prefix caching (context ordering in Module `03` directly determines KV-cache hit rate in Module `12`), streaming TTFT/TPOT budgets, and constrained-decoding CPU mask overhead.
- *Which math should an Applied AI candidate still know cold?* -> Context/token cost math, compounding step reliability ($p^k$), precision/recall/MRR/NDCG for RAG, and basic KV-cache scaling ($O(T)$ memory per token).

**Trap:** Preparing only Transformer equations for an Applied AI role, or only LangChain wrappers for an AI Infra role.

### Q2 (Medium): In an AI System Design interview, what 5 quantitative estimates should you always compute before drawing boxes?
**Answer:** (1) **Traffic & Concurrency:** QPS (average and peak) and active concurrent streams; (2) **Token Budget per Request:** input tokens (system + retrieval + history) and output/reasoning tokens; (3) **Latency Budget:** target TTFT and total E2E latency broken into retrieval + prefill + decode; (4) **Unit Cost & Monthly Spend:** input/output/cache-hit pricing vs. self-hosted GPU count; (5) **Storage/Index Footprint:** vector count $\times$ dimensions $\times$ bytes (for HNSW RAM sizing) or KV-cache VRAM.

**Cross-questions to expect:**
- *What if the interviewer doesn't give traffic numbers?* -> Propose realistic assumptions explicitly (e.g., "Assume 1M DAU, 5 queries/user/day, $3\times$ peak-to-average $\approx 175\text{ QPS}$ peak"), get quick confirmation, and proceed.
- *Which bottleneck usually surprises candidates?* -> HNSW RAM footprint for large vector indexes, and decode memory-bandwidth saturation at high batch size / long context.

**Trap:** Jumping straight to drawing microservices before anchoring QPS, token sizes, and latency SLAs.

### Q3 (Hard): You have 2 weeks to transition a strong backend engineer into passing a Senior AI Engineer loop. Design the exact curriculum and verification gates.
**Answer:** Leverage their existing strengths (async I/O, caching, distributed resilience, API contracts) and focus strictly on AI-specific deltas across 4 gates aligned to the `01`–`18` progression:
- **Gate 1 (Days 1–3 — Modules `01`, `02`, `03`):** LLM mental models, streaming SSE, Pydantic/constrained decoding, async rate-limiting/semaphores, and prefix-cache-aware context ordering. *Verify:* build a resilient streaming extractor with retries and cache telemetry.
- **Gate 2 (Days 4–7 — Modules `04`, `05` + `labs/04`):** Hybrid search (BM25 + dense + RRF + cross-encoder rerank), chunking, ACL filtering, and RAG evaluation (Recall@K, faithfulness). *Verify:* debug a seeded bad RAG corpus and fix retrieval vs. generation errors.
- **Gate 3 (Days 8–10 — Modules `06`, `07`, `15-01/02` + `labs/05`):** Tool calling, MCP, bounded agent loops, memory compaction, and lethal-trifecta security defenses. *Verify:* build an agent with human-approval gating and test indirect prompt injection.
- **Gate 4 (Days 11–14 — Modules `12-01/04`, `13`, `14`, `17`, `18` + `labs/06`):** Eval-driven dev, LLM-as-judge calibration, serving physics intuition (TTFT/TPOT/KV cache), and 3 timed system design mocks (`17-02`, `17-03`, `17-06`).

**Cross-questions to expect:**
- *Why defer fine-tuning (`11`) to optional reading?* -> Most senior Applied AI teams ship 95% of value via retrieval, context, routing, and evals; knowing *when not to fine-tune* (`11-01`) matters more than writing a QLoRA training loop.
- *What single habit differentiates senior from mid-level candidates in mocks?* -> Starting from **failure modes and evals** rather than happy-path demos.

**Trap:** Treating the backend engineer as a blank slate and wasting days on Python basics or calculus backpropagation instead of evals, retrieval, and stochastic systems design.

## 7. Takeaways & Connections

- **Sequence Applied before Deep:** Master `00` $\to$ `01` Primer $\to$ `02–07` Applied SWE before opening `08–12` Internals & Serving.
- **Respect prerequisites:** Always pair system choices with evaluation (`14`), security (`15`), and runnable labs (`labs/`).
- **Keep reference docs handy:** Use the cheatsheet and flowcharts for rapid recall before interviews.

**Next & Related Reading:**
- [What Is AI Engineering](./01-what-is-ai-engineering.md)
- [How LLMs Work Primer](../01-how-llms-work-primer/README.md)
- [Python Patterns for AI](../02-python-and-api-foundations/01-python-patterns-for-ai.md)
- [Cheatsheet — Numbers, Defaults & Checklists](../CHEATSHEET.md)
- [Flowcharts — Decision & Debugging Trees](../FLOWCHARTS.md)
- [Flashcards — Active Recall](../FLASHCARDS.md)
- [Master Interview Question Bank](../18-interview-prep/01-master-interview-question-bank.md)
- [Labs Overview](../labs/README.md)
