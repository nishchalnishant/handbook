---
module: "13 — AI Architecture & LLMOps"
topic: "Cost Modeling, Model Routing & Cascades"
subtopic: "Full-Stack Unit Economics, RouteLLM, FrugalGPT Cascades & Fail-Closed Routing"
prerequisites: ["13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md", "13-ai-architecture-and-llmops/02-caching-strategies-for-llms.md"]
difficulty: intermediate
tags: ["cost-modeling", "unit-economics", "model-routing", "routellm", "frugalgpt", "cascades", "fail-closed", "pareto-frontier"]
status: unread
---

# Cost Modeling, Model Routing & Cascades

```mermaid
flowchart LR
    REQ["Incoming Request"] --> CACHE{"Cache Hit?"}
    CACHE -->|"Yes"| OUT["Return Response"]
    CACHE -->|"No"| RISK{"High Risk + Uncertain?"}
    RISK -->|"Yes"| FC["Fail Closed (Strong Model / Approval / Refuse)"]
    RISK -->|"No"| RTR["Router (Static / Classifier / RouteLLM)"]
    RTR -->|"Easy (p_hard < theta)"| SMALL["Small Model (1x)"]
    RTR -->|"Medium"| MID["Mid-Tier Model (5-15x)"]
    RTR -->|"Hard"| STRONG["Frontier / Reasoning (20-100x)"]
    SMALL --> VER{"Cascade Verifier Gate (Schema + Judge/Logprobs)"}
    VER -->|"Pass"| OUT
    VER -->|"Fail -> Escalate"| STRONG
    MID & STRONG & FC --> OUT
```

## 1. The Problem & Intuition

Teams often underestimate AI bills because they model only the primary LLM completion call—ignoring that **output tokens cost $3\text{--}5\times$ more than input tokens** (and reasoning models bill hidden thinking tokens as output), and that production systems also pay for **embeddings, vector DB reads, cross-encoder reranking, JSON-validation retries, sampled LLM judges, and observability storage**. In many RAG apps, the visible LLM call accounts for barely half the total cost per query.

Meanwhile, sending every request to a frontier model is wasteful: intent classification, query rewriting, and FAQ answers achieve identical accuracy on models **$10\text{--}50\times$ cheaper**. The goal of cost engineering is not "use the cheapest model everywhere," but rather to **maximize value per dollar on the quality–cost–latency Pareto frontier** using three levers:
1. **Per-step model tiering:** Match each pipeline stage (rewrite, classify, synthesize, judge) to the smallest tier that meets its eval bar.
2. **Model routing (e.g., RouteLLM):** Dynamically classify query difficulty before inference and route easy queries to small models while sending hard queries to frontier models.
3. **Model cascades with verifier gates (e.g., FrugalGPT):** Run the cheap model first, check its output with a fast verifier (schema check, citation check, logprob confidence, or lightweight judge), and escalate to the strong model *only* when verification fails—while **failing closed** whenever uncertainty meets high business risk.

## 2. First-Principles Mechanics & Math

### The Complete AI Cost Equation

For a single request path with cache miss, retry rate $r$, and sampled online evaluation rate $s_{\text{eval}}$:

$$C_{\text{req}} = C_{\text{ret}} + (1 + r)\left(\frac{T_{\text{in}}^{\text{uncached}} P_{\text{in}} + T_{\text{in}}^{\text{cached}} P_{\text{cached}} + (T_{\text{out}} + T_{\text{reason}}) M_{\text{out}} P_{\text{in}}}{10^6}\right) + s_{\text{eval}} C_{\text{judge}} + C_{\text{infra}}$$

where:
- $C_{\text{ret}} = C_{\text{embed}} + C_{\text{vdb}} + C_{\text{rerank}}$ (e.g., reranking top-$20 \times 500$ tokens adds $10{,}000$ cross-encoder tokens per request),
- $M_{\text{out}} \in [3, 5]$ is the **output-to-input price multiplier** (because autoregressive decode is memory-bandwidth-bound and sequential, $O(T_{\text{out}})$ steps vs. parallel $O(1)$-pass prefill),
- $T_{\text{reason}}$ are internal chain-of-thought tokens billed at the output rate,
- $C_{\text{infra}}$ amortizes fixed vector DB replicas, GPU reservations, and trace storage.

Monthly spend and **unit economics** (the metric that actually determines ROI):

$$C_{\text{month}} = N_{\text{req/day}} \cdot 30 \cdot C_{\text{req}}, \qquad \text{Cost per Success} = \frac{C_{\text{req}}}{P(\text{task resolved})}$$

An agent costing $\$0.12/\text{req}$ with $90\%$ resolution ($\text{CPS} = \$0.133$) beats a $\$0.03/\text{req}$ flow with $20\%$ resolution ($\text{CPS} = \$0.150$) plus human escalation overhead.

### Model Routing Math (RouteLLM)

A **router** estimates the probability $p_{\text{win}}(q) = P(\text{Small wins or ties vs. Strong} \mid q)$ using either:
- **Static / Rule-based features:** Feature name, context length $> 100\text{K}$, required tools, user tier.
- **Similarity / Classifier / Matrix Factorization (RouteLLM):** Trained on human preference pairs $(q, y_{\text{strong}}, y_{\text{small}}, \text{winner})$ (e.g., Chatbot Arena + domain logs). Given threshold $\gamma \in [0, 1]$, route to Strong if $p_{\text{win}}(q) < \gamma$:

$$E[C_{\text{router}}] = C_{\text{router\_clf}} + (1 - p_{\text{strong}}) C_{\text{small}} + p_{\text{strong}} C_{\text{strong}}$$

$$E[Q_{\text{router}}] = (1 - p_{\text{strong}}) Q_{\text{small|routed}} + p_{\text{strong}} Q_{\text{strong|routed}}$$

Sweeping $\gamma$ traces the **cost–quality Pareto curve** and measures **PGR (Performance Gap Recovered)**—e.g., recovering $90\%$ of the quality gap between small and frontier models while routing $60\text{--}75\%$ of queries to the small tier.

### Cascade Math (FrugalGPT)

Unlike pre-inference routing, a **cascade** invokes the small model first, runs a verifier $V(q, y_{\text{small}}) \to [0, 1]$, and escalates to the strong model if $V < \tau_{\text{ver}}$ (probability $p_{\text{esc}}$):

$$E[C_{\text{cascade}}] = C_{\text{small}} + C_{\text{ver}} + p_{\text{esc}} \cdot C_{\text{strong}}$$

$$E[L_{\text{cascade}}] = L_{\text{small}} + L_{\text{ver}} + p_{\text{esc}} \cdot L_{\text{strong}}$$

**Break-even condition:** A cascade is cheaper than always calling the strong model iff:

$$p_{\text{esc}} < 1 - \frac{C_{\text{small}} + C_{\text{ver}}}{C_{\text{strong}}}$$

Because $L_{\text{cascade}}$ adds $L_{\text{small}} + L_{\text{ver}}$ to escalated requests, cascades work best when $p_{\text{esc}}$ is low ($< 25\%$), $C_{\text{ver}} \ll C_{\text{strong}}$ (deterministic code checks, JSON schema validation, or tiny verifier), and tail latency can tolerate occasional two-hop calls.

### Fail-Closed Policy

Routing/cascading must obey risk asymmetry. Define expected loss of an error $L_{\text{err}}(q)$:
- If $L_{\text{err}}(q)$ is high (refund execution, medical/legal advice, irreversible tool writes) **and** confidence/router certainty is low, **fail closed**: bypass the weak tier and either force the frontier model + human approval or safely abstain/escalate to a human.

## 3. Worked Numerical Example

Suppose a customer support assistant handles $50{,}000$ requests/day with $\bar{T}_{\text{in}} = 4{,}000$ tokens (uncached for simplicity) and $\bar{T}_{\text{out}} = 400$ tokens, plus $r = 3\%$ validation retry rate:
- **Strong model (Frontier):** $P_{\text{in}} = \$3.00/1\text{M}$, $P_{\text{out}} = \$15.00/1\text{M}$ ($5\times$ multiplier).
- **Small model:** $P_{\text{in}} = \$0.25/1\text{M}$, $P_{\text{out}} = \$1.25/1\text{M}$ ($12\times$ cheaper).
- **Verifier cost:** Deterministic schema + citation check ($C_{\text{ver}} \approx \$0$) + fast embedding check ($C_{\text{ver}} = \$0.0001$).

1. **All-Strong Baseline:**
   $$C_{\text{strong}} = 1.03 \times \frac{4{,}000(3.00) + 400(15.00)}{10^6} = 1.03 \times \frac{12{,}000 + 6{,}000}{10^6} = \$0.01854/\text{req}$$
   Note that output tokens ($400$ vs. $4{,}000$ input—only $9\%$ of total tokens) drive $\frac{6{,}000}{18{,}000} = \mathbf{33.3\%}$ of the bill; at $800$ output tokens, output becomes **$50\%$** of the bill.
   Monthly baseline $= 50{,}000 \times 30 \times \$0.01854 = \mathbf{\$27{,}810/\text{month}}$.

2. **All-Small Cost:**
   $$C_{\text{small}} = 1.03 \times \frac{4{,}000(0.25) + 400(1.25)}{10^6} = \$0.001545/\text{req}$$

3. **Break-Even Escalation Rate for a Cascade:**
   $$p_{\text{esc}} < 1 - \frac{0.001545 + 0.0001}{0.01854} = 1 - 0.0887 = 91.1\%$$
   Even if $80\%$ escalated it would technically save money, though latency would suffer.

4. **Measured Cascade with $p_{\text{esc}} = 18\%$:**
   $$E[C_{\text{cascade}}] = 0.001545 + 0.0001 + 0.18(0.01854) = \$0.004982/\text{req}$$
   Monthly cascade cost $= 50{,}000 \times 30 \times \$0.004982 = \mathbf{\$7{,}473/\text{month}}$ (**$73.1\%$ cost reduction**, saving $\$20{,}337/\text{month}$).
   Meanwhile, if latency is $L_{\text{small}} = 0.8\text{ s}$ and $L_{\text{strong}} = 2.5\text{ s}$, expected latency is $0.8 + 0.18(2.5) = \mathbf{1.25\text{ s}}$ (even faster on average than all-strong's $2.5\text{ s}$, though escalated p95 hits $3.3\text{ s}$).

## 4. Minimal Code Pattern

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelTier:
    name: str
    in_per_m: float
    out_per_m: float


SMALL = ModelTier("gpt-4o-mini", 0.15, 0.60)       # or "claude-haiku-3-5", "gemini-2.5-flash"
MID = ModelTier("claude-sonnet-4", 3.00, 15.00)    # or "gpt-4o"
FRONTIER = ModelTier("claude-opus-4", 15.00, 75.00)


def estimate_cost(tier: ModelTier, t_in: int, t_out: int) -> float:
    return (t_in * tier.in_per_m + t_out * tier.out_per_m) / 1e6


def verify_response(resp: dict, required_fields: tuple[str, ...]) -> bool:
    """Cheap deterministic + confidence gate before accepting a small-tier output."""
    if resp.get("stop_reason") == "max_tokens":
        return False
    parsed = resp.get("json")
    if not parsed or not all(k in parsed and parsed[k] is not None for k in required_fields):
        return False
    if resp.get("avg_logprob", 0.0) < -0.65:  # Low token confidence -> escalate
        return False
    return True


async def routed_cascade(req, llm_call, difficulty_score_fn) -> dict:
    # 1. Fail-closed policy for high-risk actions without verified certainty
    if req.risk == "high" and not req.user_verified:
        return {"status": "escalate_human", "reason": "fail_closed_high_risk"}

    # 2. Static / rule-based hard routes
    if req.context_tokens > 100_000 or req.risk == "high":
        out = await llm_call(FRONTIER.name, req)
        return {**out, "route": "frontier_direct"}

    # 3. Learned / classifier difficulty router (RouteLLM-style threshold)
    p_hard = await difficulty_score_fn(req.query)
    if p_hard >= 0.75:
        out = await llm_call(MID.name, req)
        return {**out, "route": "mid_direct"}

    # 4. FrugalGPT-style cascade: try small, verify, escalate only on failure
    small_out = await llm_call(SMALL.name, req)
    if verify_response(small_out, req.required_fields):
        return {**small_out, "route": "small_verified"}

    mid_out = await llm_call(MID.name, req)
    return {**mid_out, "route": "cascade_escalated"}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Mitigation |
|---|---|---|---|
| **Expensive verifier eats savings** | Cost barely drops despite high small-model traffic | Using a frontier LLM-as-judge as the cascade gate | Gate cascades with code checks, schema validation, logprobs, or a tiny distilled verifier |
| **Escalated tail latency spikes** | p95/p99 latency doubles | Hard queries pay `L_small + L_verifier + L_strong` sequentially | Use a pre-inference router for clearly hard queries; reserve cascades for uncertain mid-band |
| **Silent router drift / routing loss** | Quality drops on new query types | Learned router trained on stale distribution routes hard queries to small model | Shadow-sample $2\%$ of small-route requests to the strong model to measure **routing loss** |
| **Hidden retry & rerank bills** | Monthly invoice is $2\times$ LLM token estimates | Unlogged validation retries ($+5\text{--}15\%$), $10\text{K}$-token rerank calls, $100\%$ online judges | Log `is_retry`, retrieval, rerank, and judge tokens in a unified `CostEvent` schema |
| **Wrong-tier fail-open on high risk** | Financial/legal liability (wrong refund promised) | Classifier misroutes high-risk request to weak model | Enforce **fail-closed** rules: high risk + low confidence $\to$ strong model, approval gate, or human |
| **Prefix cache fragmentation** | Caching savings vanish across tiers | Splitting identical multi-turn conversations across multiple model tiers | Keep a single sticky tier per conversation thread unless explicitly escalated |

## 6. Interview Angles

**Q1 (Easy): Why do output tokens typically cost $3\text{--}5\times$ more than input tokens, and how does this affect RAG prompt design?**
- **Answer:** Input tokens are processed in a parallel **prefill** pass (compute-bound, saturating GPU tensor cores), whereas output tokens are generated sequentially one token per step during **decode** (memory-bandwidth-bound, repeatedly reading all model weights and KV cache from HBM for every single token). Consequently, output tokens occupy GPU memory and latency far longer per token and carry a $3\text{--}5\times$ price multiplier (and reasoning tokens are billed at output rates). In RAG, this means capping verbosity (`max_tokens`, concise style instructions) often saves more money than trimming $20\%$ of retrieved chunks.
- **Cross-questions to expect:** *When do input tokens still dominate the bill?* (Long-context RAG with $10\text{K}\text{--}50\text{K}$ uncached input tokens and a $100$-token classification/extraction output—fix via prompt prefix caching and smaller top-$k$ reranking.)
- **Trap:** Optimizing only the main LLM's input tokens while ignoring verbose outputs, validation retries, or a $10\text{K}$-token cross-encoder reranker on every request.

**Q2 (Medium): Compare a pre-inference router (RouteLLM) against a post-inference cascade (FrugalGPT). When would you use each, and how do you compute the cascade break-even?**
- **Answer:** A **router** predicts difficulty *before* calling any LLM (`query -> classifier -> small or strong`), avoiding double-call latency on hard queries ($L = L_{\text{clf}} + L_{\text{chosen}}$), but it cannot recover if the small model unexpectedly hallucinates. A **cascade** runs the small model first, runs a verifier $V$, and escalates only if $V$ fails—recovering from small-model failures at the cost of extra latency ($L_{\text{small}} + L_{\text{ver}} + L_{\text{strong}}$) on escalations. Cascade break-even is $p_{\text{esc}} < 1 - \frac{C_{\text{small}} + C_{\text{ver}}}{C_{\text{strong}}}$. Use routers for latency-sensitive interactive UX where difficulty is predictable from the input; use cascades for batch, extraction, or verifiable code/SQL tasks where deterministic checks catch errors cheaply.
- **Cross-questions to expect:** *How do you combine them?* (Hybrid: pre-route obviously hard/long/high-risk queries directly to frontier, route easy/ambiguous queries to a small $\to$ mid cascade.)
- **Trap:** Using a strong LLM as the cascade verifier—if $C_{\text{ver}} \approx C_{\text{strong}}$, the cascade costs *more* than just calling the strong model directly.

**Q3 (Hard): You deploy a learned router that sends 65% of traffic to a small model, cutting costs by 55%. Two months later, support tickets rise, even though overall CI evals still pass. How do you diagnose and fix this?**
- **Answer:** You are likely experiencing **routing loss** from input distribution shift (new product features or phrasing that the router misclassifies as "easy") combined with a stale offline eval set. Diagnosis: (1) Slice production feedback and online judge scores **by route** (`small` vs. `strong`) to confirm the regression is isolated to the small-routed slice. (2) Run **shadow sampling**: send $2\text{--}5\%$ of small-routed live traffic asynchronously to the strong model and compare answers with a calibrated judge to measure real-time routing loss. (3) Perform error analysis on cases where `strong` wins decisively over `small`, add those slices to the golden set, retrain/adjust the router threshold $\gamma$, and add **fail-closed** rules for any newly discovered high-risk intents.
- **Cross-questions to expect:** *Could fine-tuning/distillation replace routing here?* (Yes—for stable, high-volume tasks, distilling strong-model traces into a fine-tuned small model often delivers $5\text{--}20\times$ cost reduction with higher accuracy than a generic small tier.)
- **Trap:** Tracking only global average quality across all traffic—the $35\%$ strong-model traffic masks the degradation happening on a specific sub-intent inside the $65\%$ small-model slice.

## 7. Takeaways & Connections

- **Model the whole bill:** Track `CostEvent`s across input, cached input, output, reasoning tokens, retries, embeddings, reranking, and sampled evaluation—and optimize **cost per successful task**.
- **Output tokens are expensive:** Control verbosity and hidden reasoning effort alongside prompt caching.
- **Route before, cascade when verifiable:** Use static/learned routers (RouteLLM) when latency matters and cascades (FrugalGPT) when cheap deterministic verifiers can catch errors.
- **Fail closed on high risk:** Uncertainty on high-stakes requests must trigger strong models, approval gates, or human handoff—never a cheap guess.

**Next & Related:**
- [Caching Strategies for LLMs](02-caching-strategies-for-llms.md)
- [Latency Engineering & AI UX](04-latency-engineering-and-ai-ux.md)
- [Serving Economics & Capacity Planning](../12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md)
- [Knowledge Distillation & Model Merging](../11-fine-tuning-and-adaptation/05-knowledge-distillation-and-model-merging.md)
