---
module: "00 — Overview & Study Roadmap"
topic: "AI Engineering Foundations"
subtopic: "What Is AI Engineering"
prerequisites: []
difficulty: beginner
tags: ["ai-engineering", "ai-stack", "escalation-ladder", "roles", "foundations"]
status: unread
---
# What Is AI Engineering?

```mermaid
flowchart TB
    subgraph APP["Application Layer (AI Engineer Primary Domain)"]
        direction LR
        P["Prompts & Context"] --> R["RAG & Grounding"] --> T["Tools & Agents"] --> V["Validation & Guardrails"] --> E["Evals & Observability"]
    end
    subgraph MOD["Model Layer"]
        direction LR
        FM["Foundation LLMs"] --- SP["Specialized (Embed, Rerank, ASR)"] --- FT["Post-Training & LoRA"]
    end
    subgraph INF["Infrastructure Layer"]
        direction LR
        GPU["GPUs / TPUs"] --- RT["Serving Engines (vLLM, SGLang)"] --- CL["Cloud & Security (VPC, ZDR)"]
    end
    APP -->|"API / Gateway Contract"| MOD
    MOD -->|"Compute & Memory Bandwidth"| INF
```

## 1. The Problem & Intuition

Classic machine learning inverted a simple economic bottleneck: before 2020, building an intelligent feature meant collecting labeled data, engineering features, training a bespoke model from scratch, and deploying it. Most engineering effort lived inside **model building**.

Foundation models flipped that bottleneck. Pretrained Large Language Models (LLMs) already encode broad world knowledge, syntax, reasoning patterns, and tool-use priors. Today, **AI engineering** is the discipline of building reliable, bounded-cost, observable software systems *around* foundation models—treating the model not as a deterministic library function, nor as an infallible oracle, but as a **stochastic, high-latency, untrusted upstream dependency**.

Think of the cloud computing transition: very few companies build data centers or design hypervisors; they rent compute and build distributed systems on top of it. Similarly, very few teams pretrain LLMs from scratch. AI engineers compose foundation models with **RAG** (Retrieval-Augmented Generation—fetching relevant external documents at query time instead of trusting model memory), **tools** via standards like **MCP** (Model Context Protocol—an open client-server interface for exposing functions and data to models), deterministic validation, and evaluation harnesses.

### AI Engineer vs. Adjacent Roles

| Role | Primary Artifact | Core Questions Answered | Primary Toolkit |
|---|---|---|---|
| **AI Engineer** | End-to-end AI product & orchestration system | "Does the system solve the user's task reliably, safely, and within latency/cost SLAs?" | LLM APIs, context pipelines, RAG, MCP/tools, Pydantic, eval harnesses, gateways |
| **ML Engineer** | Trained/fine-tuned weights & training pipelines | "How do we improve model loss, generalization, and feature quality on domain data?" | PyTorch, distributed training, feature stores, LoRA (Low-Rank Adaptation—lightweight adapter fine-tuning), DPO (Direct Preference Optimization), GRPO (Group Relative Policy Optimization), dataset curation |
| **ML Infra / Inference Engineer** | High-throughput, low-latency serving platform | "How do we maximize tokens/sec per dollar and hit P99 TTFT (99th-percentile Time to First Token) under load?" | vLLM, TensorRT-LLM, SGLang, CUDA kernels, KV-cache (reusable attention state) routing, Kubernetes |
| **Data Scientist** | Causal insights, experiments, decision models | "Did this change move the business metric, and why?" | SQL, Bayesian/frequentist stats, A/B testing, notebooks, causal inference |

*(Quick gloss on post-training acronyms you will see later: **LoRA** adapts frozen model weights using small trainable matrices; **DPO** tunes a model directly on chosen-vs-rejected response pairs; and **GRPO** is a reinforcement learning technique that scores groups of candidate answers against each other without needing a separate critic network.)*

### The Adaptation Escalation Ladder

Never jump to a heavier adaptation layer until your evaluation suite proves the cheaper layer has hit a ceiling:

```mermaid
flowchart LR
    L1["1. Zero-Shot Prompt"] -->|"Eval fails: format/edge cases"| L2["2. Few-Shot + Structured Output"]
    L2 -->|"Eval fails: private/fresh facts"| L3["3. RAG (Hybrid + Rerank)"]
    L3 -->|"Eval fails: actions/live state"| L4["4. Tools & Bounded Agents"]
    L4 -->|"Eval fails: style, latency, cost, narrow domain"| L5["5. Fine-Tuning / Distillation"]
```

## 2. First-Principles Mechanics & Math

Even though AI engineers spend most of their time in the Application Layer, every design decision is constrained by the physics of the Model and Infrastructure layers underneath—including **VPC** (Virtual Private Cloud) network hops and **ZDR** (Zero Data Retention—provider guarantees not to store or train on customer prompts).

### End-to-End Request Latency

When a user sends a prompt to a streaming RAG or tool-augmented application, latency breaks into two distinct phases: how fast the *first* answer token appears on screen (**TTFT**, Time to First Token), and how fast subsequent tokens stream (**TPOT**, Time Per Output Token—the millisecond gap between consecutive generated tokens, which equals $1 / \text{TPS}_{\text{decode}}$):

$$T_{\text{TTFT\_app}} = T_{\text{auth/net}} + T_{\text{embed + search + rerank}} + T_{\text{prefill}}(N_{\text{in}}) + T_{\text{reason}}(N_{\text{think}})$$

$$T_{\text{total}} = T_{\text{TTFT\_app}} + \frac{N_{\text{vis}}}{\text{TPS}_{\text{decode}}} + T_{\text{validate}}$$

Here, $N_{\text{in}}$ is total input tokens (system instructions + tool schemas + retrieved chunks + history + user query). $T_{\text{prefill}}(N_{\text{in}})$ is **prefill time**—the parallel GPU pass that reads the entire input prompt at once before token 1 can be generated. $N_{\text{think}}$ is hidden "thinking" tokens generated internally by reasoning models (trained via **RLVR**, Reinforcement Learning with Verifiable Rewards, using automated checkers like unit tests or math verifiers) before any visible text streams. Finally, $N_{\text{vis}}$ is visible output tokens, and $\text{TPS}_{\text{decode}}$ is the autoregressive decode speed in tokens/sec.

### System Reliability Under Compounding Steps

If an agentic or chained workflow executes $k$ sequential LLM or tool steps, each with independent success probability $p_i$ (valid JSON schema, grounded retrieval, correct tool arguments), end-to-end reliability decays exponentially:

$$R_{\text{sys}} = \prod_{i=1}^{k} p_i \approx p^k$$

At $p = 0.95$ per step over $k = 8$ steps, $R_{\text{sys}} = 0.95^8 \approx 0.663$—meaning **one-third of user workflows fail** unless deterministic validators, retries, and state recovery wrap every step.

### True Unit Cost per Resolved Task

Sticker API pricing hides retries, prompt overhead, output-to-input price asymmetry (generated output tokens typically cost $3\times\text{–}5\times$ more than input tokens), and human escalation costs:

$$C_{\text{task}} = (1 + r) \cdot \frac{N_{\text{in}} P_{\text{in}} + N_{\text{out}} P_{\text{out}}}{10^6} + p_{\text{esc}} \cdot C_{\text{human}}$$

where $r$ is average retry rate, $P_{\text{in}}, P_{\text{out}}$ are prices per 1M tokens, $p_{\text{esc}}$ is escalation rate to human review, and $C_{\text{human}}$ is amortized human handling cost.

## 3. Worked Numerical Example

**Scenario:** An engineering team automates customer support ticket triage + draft reply for **50,000 tickets/day**.
- Average ticket + retrieved policy context: $N_{\text{in}} = 1{,}800$ tokens; draft output: $N_{\text{out}} = 250$ tokens.
- Frontier model pricing: $P_{\text{in}} = \$2.50 / 1\text{M}$, $P_{\text{out}} = \$10.00 / 1\text{M}$.
- Small fast model pricing: $P_{\text{in}} = \$0.15 / 1\text{M}$, $P_{\text{out}} = \$0.60 / 1\text{M}$.
- Human review cost for an unhandled/failed ticket: $C_{\text{human}} = \$1.20$.

Compare three rungs on the escalation ladder:

1. **Rung 1 — Naive Prompt on Frontier Model ($r = 0.08$ JSON parse retries, accuracy $= 78\% \implies p_{\text{esc}} = 0.22$):**
   - LLM cost/ticket: $1.08 \times \frac{1800(2.50) + 250(10.00)}{10^6} = 1.08 \times \$0.0070 = \$0.00756$.
   - Human escalation cost/ticket: $0.22 \times \$1.20 = \$0.264$.
   - Daily total: $50{,}000 \times (\$0.00756 + \$0.264) = \$13{,}578/\text{day}$.

2. **Rung 3 — Engineered Prompt + Strict Schema + Hybrid RAG on Frontier Model ($r = 0.01$, accuracy $= 95\% \implies p_{\text{esc}} = 0.05$):**
   - **Prefix caching** (reusing the precomputed KV cache of an identical leading prompt prefix across calls) cuts static system/policy token billing ($1{,}000$ of $1{,}800$ tokens) by $90\%$: effective $N_{\text{in}} = 0.1(1000) + 800 = 900$ tokens.
   - LLM cost/ticket: $1.01 \times \frac{900(2.50) + 250(10.00)}{10^6} = 1.01 \times \$0.00475 = \$0.00480$.
   - Human escalation cost/ticket: $0.05 \times \$1.20 = \$0.060$.
   - Daily total: $50{,}000 \times (\$0.00480 + \$0.060) = \$3{,}240/\text{day}$ (**$76\%$ cheaper**, mostly from reducing errors!).

3. **Rung 5 — Distilled Fine-Tune on Small Model ($r = 0.01$, accuracy $= 94\% \implies p_{\text{esc}} = 0.06$, uncached):**
   - LLM cost/ticket: $1.01 \times \frac{1800(0.15) + 250(0.60)}{10^6} = \$0.000424$.
   - Human escalation cost/ticket: $0.06 \times \$1.20 = \$0.072$.
   - Daily total: $50{,}000 \times (\$0.000424 + \$0.072) = \$3{,}621/\text{day}$ — **more expensive** than the frontier model if accuracy drops by just $1\%$!

**Lesson:** At human-in-the-loop economics, **accuracy dominates token price**. Only move down to a fine-tuned small model once evals prove it matches or beats the frontier baseline on your task.

## 4. Minimal Code Pattern

Treat every LLM call as an untrusted dependency wrapped behind a thin, swappable client interface and strict schema validation:

```python
from typing import Protocol
from pydantic import BaseModel, Field, ConfigDict


class TriageResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: str = Field(pattern="^(billing|account|technical|other)$")
    confidence: float = Field(ge=0.0, le=1.0)
    reply: str = Field(min_length=10, max_length=1200)
    needs_human: bool


class LLMClient(Protocol):
    def generate_structured(
        self, system: str, user: str, schema: type[BaseModel]
    ) -> BaseModel: ...


def handle_ticket(client: LLMClient, policy_ctx: str, ticket: str) -> TriageResult:
    """Application owns control flow, validation, and escalation—never the model."""
    system = (
        "Classify the support ticket and draft a grounded reply using ONLY policy_ctx. "
        "Set needs_human=true if policy_ctx lacks the answer."
    )
    user = f"<policy>\n{policy_ctx}\n</policy>\n<ticket>\n{ticket}\n</ticket>"
    result = client.generate_structured(system=system, user=user, schema=TriageResult)
    # Deterministic business rule enforced in code, not just hoped for in the prompt
    if result.confidence < 0.75:
        result.needs_human = True
    return result
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Layer of Origin | Symptom in Production | Mitigation |
|---|---|---|---|
| **Premature fine-tuning** | Model / App boundary | Weeks spent curating LoRA data; model still hallucinates missing facts | Climb the ladder only on eval evidence; use RAG for knowledge, fine-tuning for behavior/format/cost |
| **Unmeasured "vibe" changes** | Application | Prompt tweak fixes 1 ticket, silently breaks 15% of billing edge cases | Maintain a 50–200+ golden eval set; gate merges in CI |
| **Trusting model output** | Application | XSS/SQL injection from LLM strings, invalid tool arguments, hallucinated refunds | Validate schemas (Pydantic), escape outputs, enforce **ACLs** (Access Control Lists—per-user permissions) and human approval in code |
| **Single-provider lock-in** | Model / Infra | Upstream 429/5xx outage takes down your entire product | Program against an internal `LLMClient` / gateway with automatic cross-provider fallbacks |
| **Ignoring layer coupling** | Infra -> App | Context stuffed to 100K tokens destroys TTFT and explodes prefill cost | Budget tokens explicitly; retrieve & rerank rather than stuffing |

**What breaks first in a newly shipped LLM app?** Almost never model intelligence. It is usually (1) **retrieval quality** (wrong or stale chunks), (2) **missing validation / silent schema or truncation failures**, (3) **runaway latency/cost** from uncached long contexts, or (4) **prompt/data regressions** with no eval suite.

## 6. Interview Angles

### Q1 (Easy): How does AI Engineering differ from traditional ML Engineering, and what is the AI Engineer's primary artifact?
**Answer:** Traditional ML Engineering focuses on training, tuning, and deploying custom models (the primary artifact is **trained weights and training pipelines**). AI Engineering starts from pretrained foundation models and builds reliable software products around them (the primary artifact is **the application system**—context pipelines, retrieval, tool interfaces, validation, eval harnesses, and observability). The core loop shifts from `collect data -> train -> deploy` to `adapt (prompt/RAG/tools) -> evaluate -> ship -> monitor`.

**Cross-questions to expect:**
- *If you don't train models, what makes AI engineering harder than calling a REST API?* -> Non-deterministic outputs, compounding multi-step errors ($p^k$), unbounded input spaces (prompt injection), dual latency constraints (TTFT vs TPOT), and evaluation where exact string match fails.
- *When do the roles converge?* -> When an AI engineer hits a latency, cost, or narrow behavioral ceiling and collaborates on distillation or LoRA fine-tuning, or self-hosts open-weight models.

**Trap:** Saying "AI engineering is just prompt engineering." Prompt wording is roughly 10% of the job; context engineering, retrieval, evals, security, and systems reliability make up the other 90%.

### Q2 (Medium): Walk me through the adaptation escalation ladder. A PM asks you to fine-tune Llama-3 on company docs to reduce hallucinations—how do you respond?
**Answer:** I push back on fine-tuning as a first step and walk up the ladder driven by error analysis: (1) Zero-shot/engineered prompt with strict schema, (2) Few-shot examples for domain rules/edge cases, (3) RAG for private, dynamic, ACL-scoped facts, (4) Tools for live state/calculations, and (5) Fine-tuning only when evals show format/style/latency/cost gaps that context cannot fix. Fine-tuning *does not* reliably inject mutable facts or stop hallucinations; retrieval with citations and abstention rules does.

**Cross-questions to expect:**
- *Give a concrete case where fine-tuning IS the right answer over RAG + prompting.* -> High-volume, latency-sensitive classification/extraction where distilling a frontier model into a small 3B–8B model cuts cost/TTFT by $10\times$, or teaching a complex domain-specific syntax (e.g., proprietary query language) that takes too many few-shot tokens.
- *How do you decide to move from Rung 2 to Rung 3?* -> Run error analysis on 100 failures: if $>50\%$ are missing/stale facts rather than instruction-following errors, add RAG.

**Trap:** Conceding that fine-tuning is a good way to store mutable enterprise knowledge. Fine-tuning bakes stale snapshots into weights and lacks document-level ACLs.

### Q3 (Hard): You inherit a 6-step LLM workflow that passes every unit test on happy paths (96% single-step accuracy) but fails ~22% of end-to-end production runs. Diagnose why and redesign it.
**Answer:** By compounding reliability, $0.96^6 = 0.783$ (~21.7% failure rate)—independent per-step errors compound multiplicatively. Moreover, happy-path unit tests miss messy inputs, truncation (`finish_reason="length"`), and upstream retrieval drift. Redesign: (1) Collapse unnecessary LLM steps into deterministic code where possible (reduce $k$); (2) Wrap every remaining step in strict schemas + Pydantic business-rule validators with local error-feedback retries (raising per-step $p_i$ from $0.96$ to $0.995+$); (3) Log step-level traces and build an end-to-end eval suite from production failures; (4) Add confidence-based routing/human fallback.

**Cross-questions to expect:**
- *Why can't you just add retries everywhere to push $p_i \to 1.0$?* -> Retries fix transient network errors and occasional syntax/validation slips, but they don't fix systematic semantic failures or missing retrieval—and retries multiply tail latency and cost.
- *Where do you draw the line between deterministic code and LLM steps?* -> Anything expressible as regex, SQL, rule tables, or AST parsing stays deterministic; LLMs only handle unstructured ambiguity.

**Trap:** Blaming the base model and immediately swapping to a larger, slower model without measuring per-step failure attribution first.

## 7. Takeaways & Connections

- **System over weights:** AI engineers build deterministic guardrails, retrieval, and eval loops around stochastic foundation models.
- **Follow the stack end-to-end:** Latency, cost, and failures propagate from GPU memory bandwidth and serving engines up through context packing and validation.
- **Climb the escalation ladder on eval evidence:** Prompt $\to$ Few-shot $\to$ RAG $\to$ Tools $\to$ Fine-tune.
- **Accuracy dominates token cost** whenever errors trigger retries or human escalation.

**Next & Related Reading:**
- [The AI Landscape & Model Selection](./02-the-ai-landscape-and-model-selection.md)
- [Study Plans & Role Tracks](./03-study-plans-and-role-tracks.md)
- [How LLMs Work Primer](../01-how-llms-work-primer/README.md)
- [Prompt Anatomy & Design](../03-prompt-and-context-engineering/01-prompt-anatomy-and-design.md)
- [When to Fine-Tune Decision Framework](../11-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md)
- [Eval-Driven Development](../14-evaluation-and-error-analysis/01-eval-driven-development.md)
