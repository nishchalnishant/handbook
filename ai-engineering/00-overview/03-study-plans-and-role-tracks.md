---
module: "00 — Overview & Study Roadmap"
topic: "AI Engineering Foundations"
subtopic: "Study Plans and Role Tracks"
prerequisites: ["00-overview/01-what-is-ai-engineering.md", "00-overview/02-the-ai-landscape-and-model-selection.md"]
difficulty: beginner
tags: ["study-plan", "interview-prep", "role-tracks", "roadmap"]
status: unread
---
# Study Plans & Role Tracks

```mermaid
flowchart TB
    DIAG["1. Diagnostic Check (Choose Target Role)"] --> TR1["Track A: Applied AI Engineer (RAG, Prompts, Evals, Systems)"]
    DIAG --> TR2["Track B: Agentic AI Engineer (Tools, MCP, Memory, Security)"]
    DIAG --> TR3["Track C: Fine-Tuning & Post-Training (LoRA, DPO, GRPO, Data)"]
    DIAG --> TR4["Track D: AI Infra & Serving (Prefill/Decode, vLLM, Quantization)"]
    TR1 & TR2 & TR3 & TR4 --> PLAN{"Select Horizon"}
    PLAN -->|"Interview this week"| S7["7-Day Intensive Sprint"]
    PLAN -->|"Full mastery"| S30["30-Day End-to-End Plan"]
```

## 1. The Problem & Intuition

"AI Engineering" is an umbrella title used by companies for four very different day-to-day jobs. Preparing identically for all four wastes precious prep hours: an Applied AI loop tests RAG debugging, eval design, and async Python, while an AI Infra loop goes deep on KV-cache memory bandwidth, continuous batching, and tensor parallelism.

This guide organizes the 18-module curriculum into:
1. **A 7-Day Intensive Sprint** (high-signal triage when interviews are days away).
2. **A 30-Day End-to-End Plan** (scratch-to-production mastery with runnable labs).
3. **Four Role-Targeted Interview Tracks** so you weight your hours where your target rubric scores heaviest.

## 2. First-Principles Mechanics & Math

### Competency Weighting Across Role Tracks

Treat interview preparation as a weighted optimization problem. Let $w_{r,p}$ be the rubric weight of pillar $p$ for target role $r$, and let your current mastery score be $m_p \in [0, 1]$. Maximum expected interview gain per study hour comes from prioritizing pillars with the largest **weighted gap** $w_{r,p} \cdot (1 - m_p)$:

| Pillar | Applied AI | Agentic AI | Fine-Tuning / Post-Training | AI Infra / Serving |
|---|---|---|---|---|
| **P1: Python, APIs & Prompt/Context** | **25%** | 20% | 10% | 10% |
| **P2: Transformers, Architectures & Alignment** | 10% | 10% | **35%** | 20% |
| **P3: RAG, Tools, MCP & Agents** | **30%** | **40%** | 10% | 5% |
| **P4: Evals, LLMOps & Security** | **25%** | **25%** | 20% | 15% |
| **P5: Fine-Tuning & Inference Serving Physics** | 10% | 5% | **25%** | **50%** |

Notice how **System Design & Tradeoff Fluency** cuts across every pillar: interviewers rarely ask you to recite definitions—they give you a constraint (latency SLA, budget, failure rate) and ask you to calculate numbers and justify tradeoffs.

### Back-of-the-Envelope Study Capacity

For a fixed budget of $H$ total hours, allocate time proportionally to weighted gaps rather than uniformly:

$$h_p = H \cdot \frac{w_{r,p}(1 - m_p)}{\sum_j w_{r,j}(1 - m_j)}$$

## 3. Worked Numerical Example

**Scenario:** You have **21 hours** (a **7-Day Sprint**, $3\text{ hrs/day}$) before an **Agentic AI Engineer** loop. Your self-assessed mastery across the 5 pillars is:
- $m = (0.80,\; 0.50,\; 0.40,\; 0.30,\; 0.40)$ for $(P_1, P_2, P_3, P_4, P_5)$.
- Agentic AI weights: $w = (0.20,\; 0.10,\; 0.40,\; 0.25,\; 0.05)$.

Compute weighted gaps $g_p = w_p (1 - m_p)$:
- $g_1 = 0.20(1 - 0.80) = 0.040$
- $g_2 = 0.10(1 - 0.50) = 0.050$
- $g_3 = 0.40(1 - 0.40) = 0.240$
- $g_4 = 0.25(1 - 0.30) = 0.175$
- $g_5 = 0.05(1 - 0.40) = 0.030$
- Total gap: $\sum g_p = 0.535$.

Allocate $H = 21$ hours:
- **$P_3$ (RAG, Tools, MCP & Agents):** $21 \times \frac{0.240}{0.535} \approx \mathbf{9.4\text{ hrs}}$
- **$P_4$ (Evals, LLMOps & Security):** $21 \times \frac{0.175}{0.535} \approx \mathbf{6.9\text{ hrs}}$
- **$P_2$ (Architectures/Alignment):** $21 \times \frac{0.050}{0.535} \approx \mathbf{2.0\text{ hrs}}$
- **$P_1$ (Python/APIs/Context):** $21 \times \frac{0.040}{0.535} \approx \mathbf{1.6\text{ hrs}}$
- **$P_5$ (Serving/Fine-Tuning):** $21 \times \frac{0.030}{0.535} \approx \mathbf{1.2\text{ hrs}}$

Over **77% of your sprint** goes to Agents/Tools/RAG + Evals/Security—instead of getting bogged down deriving FlashAttention kernels that won't be tested.

## 4. Minimal Code Pattern

### Track-Based Study Allocator

```python
from dataclasses import dataclass

ROLE_WEIGHTS: dict[str, dict[str, float]] = {
    "applied_ai": {"P1_context": 0.25, "P2_arch": 0.10, "P3_rag_agents": 0.30, "P4_evals_sec": 0.25, "P5_ft_infra": 0.10},
    "agentic_ai": {"P1_context": 0.20, "P2_arch": 0.10, "P3_rag_agents": 0.40, "P4_evals_sec": 0.25, "P5_ft_infra": 0.05},
    "post_training": {"P1_context": 0.10, "P2_arch": 0.35, "P3_rag_agents": 0.10, "P4_evals_sec": 0.20, "P5_ft_infra": 0.25},
    "ai_infra": {"P1_context": 0.10, "P2_arch": 0.20, "P3_rag_agents": 0.05, "P4_evals_sec": 0.15, "P5_ft_infra": 0.50},
}


@dataclass
class StudyPlan:
    role: str
    hours_by_pillar: dict[str, float]


def allocate_hours(role: str, mastery: dict[str, float], total_hours: float) -> StudyPlan:
    weights = ROLE_WEIGHTS[role]
    gaps = {p: weights[p] * max(0.0, 1.0 - mastery[p]) for p in weights}
    total_gap = sum(gaps.values()) or 1.0
    hours = {p: round(total_hours * g / total_gap, 1) for p, g in gaps.items()}
    return StudyPlan(role=role, hours_by_pillar=hours)
```

### Concrete Schedules

#### The 7-Day Intensive Sprint (Interview Next Week)

| Day | Morning Focus (Concepts & Math) | Afternoon Focus (Code & Cases) | Primary Modules |
|---|---|---|---|
| **Day 1** | Async concurrency, structured outputs, FSM decoding, prompt/context ordering | Write async retry/rate-limit client + Pydantic validator | Modules `01`, `05` |
| **Day 2** | Attention, KV cache math ($2 b s l n_{\text{kv}} h_d$), GQA, MoE, RLHF/DPO/GRPO | KV-cache & VRAM back-of-the-envelope drills | Modules `02`, `03`, `04` |
| **Day 3** | Embeddings, HNSW/IVF-PQ, hybrid search (BM25 + RRF), chunking, reranking | Debug a failing RAG pipeline & write ACL filter logic | Modules `06`, `07` |
| **Day 4** | Function calling, MCP, ReAct vs Plan-Execute, agent memory, lethal trifecta | Implement bounded tool-calling loop + injection defenses | Modules `08`, `09`, `14` |
| **Day 5** | Eval-driven dev, LLM-as-judge biases, caching, routing, cost modeling | Design a golden eval + pairwise debiasing judge | Modules `12`, `13` |
| **Day 6** | Prefill vs decode roofline, PagedAttention, LoRA math, quantization | End-to-end System Design Case (ACL RAG + Action Agent) | Modules `10`, `11`, `16` |
| **Day 7** | Tradeoffs matrix, coding interview patterns, behavioral STAR stories | Timed mock Q&A using Master Question Bank + Flashcards | Module `17`, `FLASHCARDS.md` |

#### The 30-Day End-to-End Mastery Plan

| Week | Focus | Modules Covered | Milestone Deliverable |
|---|---|---|---|
| **Week 1** | Foundations, Python Resilience & Core Transformer Mechanics | `00`, `01`, `02`, `03`, `04` | Async resilient LLM client + from-scratch attention & KV-cache lab |
| **Week 2** | Prompt/Context Engineering, Embeddings & Production RAG | `05`, `06`, `07` | Hybrid BM25+vector RAG with reranking, citations, and ACL enforcement |
| **Week 3** | Tool Use, MCP, Agents, Multimodal & Security | `08`, `09`, `14`, `15` | Sandboxed ReAct/Plan-Execute agent with MCP & injection test suite |
| **Week 4** | Fine-Tuning, Serving Physics, LLMOps, Evals & Interview Prep | `10`, `11`, `12`, `13`, `16`, `17` | LoRA fine-tune + eval/judge pipeline + 3 timed System Design mocks |

#### Targeted Role Track Maps

- **Applied AI Engineer:** Deep-dive `01`, `05`, `06`, `07`, `08`, `12`, `13`, `14`, `16` (Cases 01–03, 07). Skim `02`/`04`/`11` for math intuition.
- **Agentic AI Engineer:** Deep-dive `01-04`, `05-03`, `07-05`, `08` (all), `09` (all), `13-04`, `14-01/02`, `16` (Cases 03–05).
- **Fine-Tuning & Post-Training:** Deep-dive `02`, `03`, `04` (all), `06-01`, `10` (all), `11-04` (Quantization), `13-01/03`.
- **AI Infra / Serving:** Deep-dive `01-02/04`, `02-03/04`, `03-02/03`, `05-03` (prefix caching), `11` (all), `12-01/02/04`, `16-06`.

## 5. Failure Modes, Tradeoffs & Production Reality

| Prep Mistake | Why It Fails Interviews | Fix |
|---|---|---|
| **Reading without calculating** | System design rounds require token/VRAM/QPS/cost estimates on a whiteboard | Memorize key constants in `CHEATSHEET.md`; practice 5-minute sizing drills |
| **Framework-only knowledge** | Interviewers probe what LangChain/DSPy/vLLM actually do under the hood | Implement raw loops (retry, RAG RRF, tool loop, LoRA) before using frameworks |
| **Neglecting Eval & Failure Modes** | Senior loops spend 40%+ of time on "what breaks in prod and how do you measure it?" | Always pair every architecture choice with its failure modes and eval metrics |
| **Zero coding muscle memory** | Live coding tests async fan-out, rate limiting, SSE parsing, and RAG fusion | Practice patterns in `17-interview-prep/03-coding-interview-patterns.md` and `labs/` |

## 6. Interview Angles

### Q1 (Easy): How should you prepare differently for an Applied AI Engineer interview vs. an AI Infrastructure Engineer interview?
**Answer:** Applied AI interviews evaluate system reliability around models: context engineering, hybrid RAG, tool schemas, structured output validation, eval-driven development, prompt injection defense, and cost/latency routing. AI Infrastructure interviews evaluate serving physics and distributed systems: prefill compute-bound vs. decode memory-bandwidth-bound execution, KV-cache memory sizing, PagedAttention, continuous batching, speculative decoding, quantization, and tensor/pipeline parallelism.

**Cross-questions to expect:**
- *What overlap exists between the two?* -> Prefix caching (context ordering in Applied AI directly determines KV-cache hit rate in Infra), streaming TTFT/TPOT budgets, and structured-output FSM masking overhead.
- *Which math should an Applied AI candidate still know cold?* -> Context/token cost math, compounding step reliability ($p^k$), precision/recall/MRR/NDCG for RAG, and basic KV-cache scaling ($O(s)$ per token).

**Trap:** Preparing only Transformer equations for an Applied AI role, or only LangChain wrappers for an AI Infra role.

### Q2 (Medium): In an AI System Design interview, what 5 quantitative estimates should you always compute before drawing boxes?
**Answer:** (1) **Traffic & Concurrency:** QPS (average and peak) and active concurrent streams; (2) **Token Budget per Request:** input tokens (system + retrieval + history) and output/reasoning tokens; (3) **Latency Budget:** target TTFT and total E2E latency broken into retrieval + prefill + decode; (4) **Unit Cost & Monthly Spend:** input/output/cache-hit pricing vs. self-hosted GPU count; (5) **Storage/Index Footprint:** vector count $\times$ dimensions $\times$ bytes (for HNSW RAM sizing).

**Cross-questions to expect:**
- *What if the interviewer doesn't give traffic numbers?* -> Propose realistic assumptions explicitly (e.g., "Assume 1M DAU, 5 queries/user/day, $3\times$ peak-to-average $\approx 175\text{ QPS}$ peak"), get quick confirmation, and proceed.
- *Which bottleneck usually surprises candidates?* -> HNSW RAM footprint for large vector indexes, and decode memory-bandwidth saturation at high batch size / long context.

**Trap:** Jumping straight to drawing microservices before anchoring QPS, token sizes, and latency SLAs.

### Q3 (Hard): You have 2 weeks to transition a strong backend engineer into passing a Senior AI Engineer loop. Design the exact curriculum and verification gates.
**Answer:** Leverage their existing strengths (async I/O, caching, distributed resilience, API contracts) and focus strictly on AI-specific deltas across 4 gates:
- **Gate 1 (Days 1–3):** LLM APIs, streaming SSE, Pydantic/constrained decoding, async rate-limiting/semaphores, and prefix-cache-aware context ordering. *Verify:* build a resilient streaming extractor with retries and cache metrics.
- **Gate 2 (Days 4–7):** Hybrid search (BM25 + dense + RRF + cross-encoder rerank), chunking, ACL filtering, and RAG evaluation (Recall@K, faithfulness). *Verify:* debug a seeded bad RAG corpus and fix retrieval vs. generation errors.
- **Gate 3 (Days 8–10):** Tool calling, MCP, bounded agent loops, memory compaction, and lethal-trifecta security defenses. *Verify:* build an agent with human-approval gating and test indirect injection.
- **Gate 4 (Days 11–14):** Eval-driven dev, LLM-as-judge bias mitigation, serving physics intuition (TTFT/TPOT/KV cache), and 3 full system design mocks (ACL RAG, Action Agent, Cost/Latency Router).

**Cross-questions to expect:**
- *Why defer fine-tuning to optional reading?* -> Most senior Applied AI teams ship 95% of value via retrieval, context, routing, and evals; knowing *when not to fine-tune* matters more than writing a QLoRA training loop.
- *What single habit differentiates senior from mid-level candidates in mocks?* -> Starting from **failure modes and evals** rather than happy-path demos.

**Trap:** Treating the backend engineer as a blank slate and wasting days on Python basics or calculus backpropagation instead of evals, retrieval, and stochastic systems design.

## 7. Takeaways & Connections

- **Calibrate to your target role:** Weight your hours across Applied AI, Agentic AI, Post-Training, or AI Infra rubrics.
- **Pair theory with artifacts:** Every module links to concrete calculations, code patterns, and runnable labs.
- **Keep reference docs handy:** Use the cheatsheet and flowcharts for rapid recall before interviews.

**Next & Related Reading:**
- [What Is AI Engineering](./01-what-is-ai-engineering.md)
- [Cheatsheet — Numbers, Defaults & Checklists](../CHEATSHEET.md)
- [Flowcharts — Decision & Debugging Trees](../FLOWCHARTS.md)
- [Flashcards — Active Recall](../FLASHCARDS.md)
- [Master Interview Question Bank](../17-interview-prep/01-master-interview-question-bank.md)
- [Labs Overview](../labs/README.md)
