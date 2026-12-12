---
module: "00 — Overview & Study Roadmap"
topic: "AI Engineering Foundations"
subtopic: "The AI Landscape and Model Selection"
prerequisites: ["01-what-is-ai-engineering.md"]
difficulty: beginner
tags: ["model-selection", "open-weight", "frontier-api", "reasoning-models", "tco", "architecture"]
status: unread
---
# The AI Landscape & Model Selection

```mermaid
flowchart TB
    REQ["Task + Eval Set (50-200 Cases)"] --> AX{"Evaluate on 6 Durable Axes"}
    AX -->|"Max quality, fast iteration, low ops"| API["Frontier Managed APIs (OpenAI, Anthropic, Gemini)"]
    AX -->|"Deep math/code/planning, latency-tolerant"| REAS["Reasoning / Test-Time Compute Models"]
    AX -->|"High steady QPS, strict residency, custom weights"| OPEN["Self-Hosted Open-Weight (Llama, Qwen, DeepSeek, Mistral)"]
    AX -->|"Routing, classification, guardrails"| SMALL["Small / Specialized Models (Mini, Embed, Rerank)"]
    API & REAS & OPEN & SMALL --> GW["Unified LLM Gateway (Swapability + Fallbacks)"]
```

## 1. The Problem & Intuition

Model leaderboards change every month. Memorizing "Model X scored 89.2% on MMLU-Pro in Q3" has a half-life of weeks and rarely predicts whether that model will pass *your* domain extraction or tool-calling task.

What *does* stay durable across model generations is understanding the structural trade-offs between **four model tiers**—Frontier Managed APIs, Reasoning Models, Open-Weight Models, and Small/Specialized Models—and evaluating any candidate along **six durable architectural axes**. The goal is never to pick the "smartest" model in the abstract; it is to pick the **cheapest, fastest model that clears your eval bar under your security and reliability constraints**, while keeping your architecture swappable.

### Open-Weight vs. Frontier Managed APIs

"Open-weight" is more accurate than "open source": the weights are downloadable (often under custom licenses like the Llama Community License or Apache 2.0), while pretraining datasets and training recipes are frequently unreleased.

| Dimension | Frontier Managed APIs | Self-Hosted Open-Weight |
|---|---|---|
| **Access & Ops** | HTTP API; zero GPU management | Download weights; manage vLLM/SGLang, GPUs, autoscaling, upgrades |
| **Capability Ceiling** | Highest general reasoning & multimodal fidelity | Strong (especially DeepSeek/Qwen/Llama), trails frontier on some long-horizon tasks |
| **Cost Curve** | Pure variable (per 1M tokens); cheap at low/spiky traffic | High fixed/step-function (GPU-hours); cheaper only at **high sustained utilization** |
| **Customization** | Prompting, structured outputs, limited provider fine-tuning | Full fine-tuning, **LoRA** (Low-Rank Adaptation adapters), multi-LoRA serving, custom quantization, logit processors |
| **Data Control** | Provider terms, Enterprise **ZDR** (Zero Data Retention—no logging or training), VPC endpoints (Bedrock/Vertex) | Complete control inside your VPC/air-gapped hardware |
| **Safety & Guardrails** | Built-in safety filters (sometimes over-refuses) | You own guardrails, red-teaming, and compliance |

### Reasoning Models vs. Standard Instruct Models

Standard decoder LLMs emit answer tokens immediately after reading your prompt. **Reasoning models**—trained via **RLVR** (Reinforcement Learning with Verifiable Rewards, where automated graders like unit tests or math checkers reward correct final outcomes)—spend extra **test-time compute** generating an internal chain of hidden "thinking" tokens before emitting the visible answer.

- **Use standard models** for extraction, classification, RAG synthesis over clear chunks, conversational chat, and low-latency UX.
- **Use reasoning models** for hard multi-step debugging, architecture planning, complex SQL/code synthesis, mathematical/constraint satisfaction, and deep research—where paying $2\times\text{–}10\times$ latency and output tokens eliminates downstream errors.

### Six Durable Architectural Axes (Generalize Across Model Generations)

1. **Task Eval Pass Rate & Calibration:** Does it pass *your* held-out eval set, and does it abstain when uncertain?
2. **Schema & Tool-Calling Fidelity:** Does it support native strict JSON Schema constrained decoding and parallel tool calls without key drift?
3. **Latency Profile (TTFT vs. TPOT vs. Thinking Delay):** Can it meet interactive **TTFT** (Time to First Token) SLAs and fast **TPOT** (Time Per Output Token) streaming, or does hidden thinking block output for 5–20 seconds?
4. **Effective Context & Cacheability:** What is its *effective* reasoning window (before long-context accuracy degrades), and does the API/engine offer **prefix caching** (reusing precomputed attention state for repeated prompt prefixes at ~90% input cost discount)?
5. **Unit Economics & Elasticity:** Total cost including input, output, hidden reasoning tokens, retries, and burst capacity (requests/tokens per minute quotas).
6. **Data Governance, Residency & Swapability:** ZDR guarantees, regional pinning (EU/US), licensing, and whether your app talks through a thin gateway (`LLMClient`) so models can be swapped in hours.

## 2. First-Principles Mechanics & Math

### Sequence Length Scaling ($O(T^2)$) vs. MoE Parameter Routing

Engineers often conflate two completely different scaling axes when comparing models:

- **Context length $T$ — $O(T^2)$ Attention & Turn Growth:** Inside standard Transformer self-attention, each token compares against all prior tokens in the prompt. Reading $T$ input tokens during **prefill** therefore scales quadratically as $O(T^2)$ compute, while storing the reusable attention state (the **KV cache**) grows linearly as $O(T)$ memory per generated token. Separately, in multi-turn chat without compaction, resending a growing transcript over $M$ turns bills $O(M^2)$ cumulative input tokens across the session.
- **Active parameters — Dense vs. MoE (Mixture of Experts):** A dense model runs *all* $N$ weights for every generated token. An **MoE** model splits each feedforward block into dozens or hundreds of specialized "expert" subnetworks and routes each token to only the top-$k$ experts (for example, activating $N_{\text{active}} = 37\text{B}$ parameters per token out of $N_{\text{total}} = 671\text{B}$). MoE routing slashes compute and memory-bandwidth latency *per token*, making huge models decode fast—**but** all $N_{\text{total}}$ weights must still reside in GPU VRAM, and attention over context length $T$ still pays the same $O(T^2)$ prefill / $O(T)$ KV-cache scaling per layer.

### Self-Hosted Cost per 1M Tokens vs. API Pricing

Self-hosting is only cheaper when GPU utilization $U \in (0, 1]$ is high enough to amortize idle time and ops overhead. Let a deployment use $G$ GPUs costing $P_{\text{GPU}}$ dollars/hour each, achieving steady throughput $S$ output tokens/sec (at target latency SLA), plus amortized engineering/infra ops overhead $O_{\text{hr}}$:

$$C_{\text{1M\_self}} = \frac{G \cdot P_{\text{GPU}} + O_{\text{hr}}}{3{,}600 \cdot S \cdot U} \times 10^6$$

Notice the $1/U$ hyperbola: if traffic is spiky (daytime peaks, empty nights, $U = 0.15$), self-hosted cost per token jumps **$6.7\times$** over peak-capacity math.

### Effective Cost of Reasoning Models

Reasoning models bill hidden thinking tokens $N_{\text{reason}}$ at the **output token rate** $P_{\text{out}}$ (even when raw thinking text is hidden from the API response):

$$C_{\text{reason\_call}} = \frac{N_{\text{in}} P_{\text{in}} + (N_{\text{reason}} + N_{\text{vis}}) P_{\text{out}}}{10^6}$$

Because $P_{\text{out}}$ is typically $3\times\text{–}5\times$ $P_{\text{in}}$, a reasoning model generating $N_{\text{reason}} = 3{,}000$ thinking tokens for a $200$-token visible answer costs roughly the same as generating $3{,}200$ output tokens on a standard model—and adds $T_{\text{reason}} = N_{\text{reason}} / \text{TPS}$ seconds *before* the first visible token streams to the user.

## 3. Worked Numerical Example

**Scenario:** Compare self-hosting an open-weight 70B FP8 model on $2\times$ H100 GPUs vs. calling a managed API for **50M output tokens/day** (with $150\text{M}$ input tokens/day, $3:1$ in:out ratio).

- **Managed API (Mid-tier Standard Model):** $P_{\text{in}} = \$0.40/1\text{M}$, $P_{\text{out}} = \$1.60/1\text{M}$.
  $$\text{Daily API Cost} = 150(0.40) + 50(1.60) = \$60 + \$80 = \$140/\text{day} \approx \$4{,}200/\text{month}$$

- **Self-Hosted ($2\times$ H100 node on cloud):**
  - GPU price: $G = 2$, $P_{\text{GPU}} = \$3.50/\text{hr} \implies \$7.00/\text{hr} = \$168/\text{day} = \$5{,}040/\text{month}$ (before eng ops time).
  - Suppose sustained throughput under latency SLA is $S = 1{,}200\text{ output tok/s}$. Max daily capacity $= 1{,}200 \times 86{,}400 = 103.7\text{M}$ output tokens/day.
  - At $50\text{M}$ output tokens/day, utilization $U = 50 / 103.7 = 48.2\%$.
  - Effective cost: $\frac{168}{50} = \$3.36$ per 1M output tokens (plus amortized input). Even ignoring ops staff, **\$168/day > \$140/day**—the API wins!
  - At what daily volume does raw GPU cost break even with the API (ignoring ops)? Set API cost $\ge \$168$: with $3:1$ in:out, 1M output + 3M input costs $3(0.40) + 1.60 = \$2.80$. Break-even volume $= 168 / 2.80 = 60\text{M}$ output tokens/day ($U \approx 58\%$). Add $0.25$ FTE ML Infra overhead ($\sim\$4{,}000/\text{mo} \approx \$133/\text{day}$), and break-even jumps to $(168+133)/2.80 \approx 107.5\text{M}$ output tokens/day (requiring $>100\%$ of one node!).

**Takeaway:** Self-hosting rarely wins on cost below hundreds of millions of daily tokens unless you need strict VPC residency, custom weights/LoRA multiplexing, or uncensored/custom decoding.

## 4. Minimal Code Pattern

Design for **swapability** from day one using a unified gateway / config-driven router and fallback chain:

```python
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from openai import OpenAI, APIError, RateLimitError, APITimeoutError


@dataclass(frozen=True)
class ModelProfile:
    name: str
    base_url: str
    api_key: str
    is_reasoning: bool = False
    timeout_s: float = 30.0


def call_with_fallback(
    profiles: list[ModelProfile], messages: list[dict], max_tokens: int = 1000
) -> tuple[str, str]:
    """Try primary model; fall back across providers on transient outage/429."""
    last_err: Optional[Exception] = None
    for p in profiles:
        client = OpenAI(base_url=p.base_url, api_key=p.api_key, timeout=p.timeout_s)
        kwargs: dict = {"model": p.name, "messages": messages, "max_completion_tokens": max_tokens}
        # Reasoning models often reject or ignore temperature; standard models accept it
        if not p.is_reasoning:
            kwargs["temperature"] = 0.2
        try:
            resp = client.chat.completions.create(**kwargs)
            return p.name, resp.choices[0].message.content or ""
        except (RateLimitError, APITimeoutError, APIError) as exc:
            last_err = exc
            continue
    raise RuntimeError(f"All model fallbacks failed: {last_err}")
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Anti-Pattern | What Breaks in Production | Better Alternative |
|---|---|---|
| **Picking models by LMArena rank** | General chat style $\neq$ JSON extraction, SQL, or domain accuracy | Start with a strong frontier baseline, build 50–200 evals, benchmark smaller/open models against *your* eval |
| **Using a reasoning model everywhere** | 5–15s TTFT kills chat UX; $5\times$ token bill on trivial classification | Route simple intents to small standard models; reserve reasoning for hard multi-step tasks |
| **Naive self-hosting TCO** | Underestimated idle GPU cost at low utilization + on-call burden | Model utilization curve ($1/U$) + ops FTE; use serverless GPU endpoints or managed Bedrock/Vertex first |
| **Hardcoding provider-specific quirks** | Switching models breaks parameter names (`max_tokens` vs `max_completion_tokens`) | Centralize behind an internal `LLMClient` or gateway (LiteLLM, Portkey, OpenRouter) |
| **Ignoring `max_completion_tokens` with reasoning** | Hidden thinking consumes the entire budget, returning empty visible text + `finish_reason="length"` | Size `max_completion_tokens` for `thinking + visible`, or tune `reasoning_effort` |

## 6. Interview Angles

### Q1 (Easy): When should a startup choose an open-weight model over a closed frontier API?
**Answer:** Choose open-weight when you have at least one hard driver: (1) **Data residency / air-gapped compliance** that forbids external APIs even with ZDR; (2) **Deep customization** (domain LoRA fine-tuning, multi-LoRA serving, custom logit masking/speculative decoding); (3) **High sustained throughput** where GPU utilization exceeds ~60–70% and beats per-token pricing; or (4) **Vendor risk insulation**. For early product iteration and spiky workloads, managed frontier APIs almost always win on speed-to-market and TCO.

**Cross-questions to expect:**
- *What is the difference between open-weight and open-source AI?* -> Open-weight releases model parameters, often with usage restrictions and without training data or pretraining scripts.
- *Can you get VPC isolation without self-hosting?* -> Yes: managed cloud platforms (AWS Bedrock, GCP Vertex AI, Azure AI Foundry) or enterprise ZDR agreements keep traffic inside private endpoints.

**Trap:** Claiming "open-weight is always cheaper because there are no API fees." Idle GPUs, KV-cache memory pressure, and engineering on-call make low-utilization self-hosting far *more* expensive than API calls.

### Q2 (Medium): How do reasoning models change application architecture, UX, and cost modeling compared to standard LLMs?
**Answer:** Reasoning models spend test-time compute generating internal thinking tokens before producing the answer. That changes three things: (1) **Latency UX**—TTFT jumps from ~300ms to several seconds, requiring progress indicators or async workflows; (2) **Cost & token budgets**—hidden thinking tokens are billed at the output rate and count toward `max_completion_tokens`; (3) **Prompting**—explicit "think step-by-step" or long few-shot chain-of-thought prompts often degrade performance; instead, give clear goals, constraints, and tune `reasoning_effort`.

**Cross-questions to expect:**
- *How would you combine standard and reasoning models in one product?* -> Use a **router or cascade**: a fast, cheap standard model handles 80% of straightforward queries, escalating only complex/low-confidence queries to the reasoning model.
- *What happens if you pass `temperature=0` to a reasoning model?* -> Many reasoning endpoints reject or ignore sampling overrides because RL-trained reasoning relies on fixed sampling policies.

**Trap:** Forgetting that hidden reasoning tokens count toward `max_completion_tokens`—setting `max_completion_tokens=300` on a reasoning model often yields an empty visible answer with `finish_reason="length"`.

### Q3 (Hard): Your company spends \$90K/month on a frontier API for 3 workloads: (A) PII redaction/classification, (B) complex contract analysis, and (C) multi-turn customer chat. How do you cut cost by 70% without hurting quality?
**Answer:** Disaggregate by workload instead of swapping one global model:
- **Workload A (high-volume, narrow classification/redaction):** Distill frontier outputs into a fine-tuned 3B–8B model (or small fast tier) validated on 500 labeled examples—typically $15\times\text{–}30\times$ cheaper and lower latency.
- **Workload B (complex contract analysis):** Keep the frontier/reasoning model where accuracy dominates, but restructure prompts for **prefix caching** (static instructions + contract prefix first $\to$ ~90% input discount on follow-up queries) and enforce strict schemas to eliminate retries.
- **Workload C (multi-turn chat):** Implement a **confidence-based cascade** (mini model handles routine turns, escalates hard turns) plus sliding-window/compacted history so cumulative billed input tokens across $M$ turns don't grow quadratically ($O(M^2)$) and context lengths $T$ don't inflate $O(T^2)$ prefill cost.

**Cross-questions to expect:**
- *How do you prove quality didn't regress?* -> Offline golden eval sets per workload + online A/B canary measuring task completion, escalation rate, and user thumbs-down.
- *Why not self-host Workload A immediately?* -> Verify volume/utilization first; serverless/hosted small tiers or LoRA hosting may beat dedicated GPUs if traffic is diurnal.

**Trap:** Proposing to replace all three workloads with one quantized self-hosted 70B model—you sacrifice accuracy on Workload B while overpaying for compute on Workload A.

## 7. Takeaways & Connections

- **Model tiers serve different jobs:** Frontier APIs for ceiling capability, reasoning models for hard multi-step logic, small/specialized models for volume/routing, open-weight for control/residency/scale.
- **Distinguish sequence vs. parameter scaling:** Self-attention prefill scales $O(T^2)$ with context length; MoE cuts active FLOPs per token without eliminating VRAM or KV-cache growth.
- **TCO is utilization-driven:** Self-hosting cost scales as $1/U$; APIs scale linearly with traffic.
- **Design for swapability:** Isolate provider differences behind a gateway/client abstraction and benchmark every candidate on your own eval set.

**Next & Related Reading:**
- [Study Plans & Role Tracks](./03-study-plans-and-role-tracks.md)
- [How LLMs Work Primer](../01-how-llms-work-primer/README.md)
- [LLM API Mechanics & Sampling Parameters](../02-python-and-api-foundations/03-llm-api-mechanics-and-parameters.md)
- [Mixture of Experts (MoE)](../09-model-architectures-and-families/03-mixture-of-experts.md)
- [Reasoning Models & Test-Time Compute](../10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md)
- [Cost Modeling, Model Routing & Cascades](../13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md)
- [Serving Economics & Capacity Planning](../12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md)
