---
module: "03 — Prompt & Context Engineering"
topic: "Advanced Prompting Patterns"
subtopic: "Few-Shot, CoT, Self-Consistency, Chaining, Reflection & Reasoning Models"
prerequisites: ["01-prompt-anatomy-and-design.md"]
difficulty: intermediate
tags: ["few-shot", "chain-of-thought", "self-consistency", "prompt-chaining", "reflection", "reasoning-models"]
status: unread
---
# Advanced Prompting Patterns

```mermaid
flowchart TB
    FAIL{"What Failure Mode Appears in Evals?"}
    FAIL -->|"Edge-case ambiguity / format drift"| FS["Few-Shot (3-5 Diverse Balanced Examples)"]
    FAIL -->|"Multi-step logic / math error"| COT{"Model Type?"}
    COT -->|"Standard LLM"| SC["Structured CoT + Optional Self-Consistency (N Samples)"]
    COT -->|"Reasoning Model (RLVR)"| RM["Goal + Constraints + reasoning_effort (NO explicit CoT script)"]
    FAIL -->|"High variance across runs"| SC
    FAIL -->|"Too many steps / mixed models needed"| CH["Prompt Chaining (Typed Steps + Validation)"]
    FAIL -->|"Catchable policy / syntax defects"| RF["Reflection (Draft -> Check Criteria / Tool -> Revise)"]
```

## 1. The Problem & Intuition

Clean single-shot instructions cover ~80% of production tasks. The remaining 20% fail for predictable reasons: the model jumps to a wrong answer before working through intermediate constraints, drops instructions in a multi-part request, produces inconsistent outputs across runs, or misses errors that a quick verification pass would catch.

Advanced prompting techniques are **targeted interventions** for specific failure modes—not decorations to stack onto every call, because each adds token cost and latency.

### Technique Playbook

| Pattern | Core Mechanism | When It Helps | When It Hurts / Fails |
|---|---|---|---|
| **Few-Shot (In-Context Learning)** | Show 3–5 input/output pairs | Disambiguating domain taxonomies, style, edge cases; lifting small models | Label imbalance (majority/recency bias); surface-text copying; token overhead |
| **Chain-of-Thought (CoT)** | Generate reasoning tokens *before* answer (`<thinking>` or JSON `reasoning` field first) | Arithmetic, multi-hop logic, complex classification on **standard** LLMs | Simple extraction/classification (adds latency, can overthink); **reasoning models** |
| **Self-Consistency** | Sample $N$ reasoning paths ($T \approx 0.7$) and majority-vote | High-stakes discrete answers where variance is high | $N\times$ cost/latency; free-form prose (requires judge/clustering) |
| **Decomposition / Least-to-Most** | Break into ordered sub-questions solved sequentially | Multi-lookup QA, complex analytics | Extra turns if single-step works |
| **Prompt Chaining** | Separate typed LLM calls (`Extract -> Classify -> Draft -> Verify`) | Multi-stage pipelines mixing cheap & strong models, per-step evals | Compounding error ($p^k$) & accumulated latency |
| **Reflection / Critique** | Generate $\to$ critique against explicit rubric or tool output $\to$ revise | Code (with test/linter signal), policy compliance, grounded rewriting | Self-critique *without* external signal or concrete rubric rarely catches deep logic flaws |

### Prompting Reasoning Models (Why Explicit CoT Hurts)

Models trained with reinforcement learning over verifiable rewards (o-series, Claude extended thinking, Gemini thinking, DeepSeek-R1) already perform internal search, backtracking, and verification inside hidden thinking tokens.
- **Avoid** `"Think step by step"`, rigid step-by-step templates, or long few-shot CoT demonstrations—they constrain the model's learned internal search policy and often **lower** accuracy while wasting tokens.
- **Instead:** State the exact **goal, constraints, edge-case rules, and final output format**, and tune compute via `reasoning_effort` / `budget_tokens`.

## 2. First-Principles Mechanics & Math

Consider asking a standard model to apply a 3-step pricing rule (`subtotal = 200 -> 15% discount -> +15 flat fee`) and emit only the final integer. Without intermediate tokens, the transformer has to compose all arithmetic hops within a fixed layer budget; letting it emit `"subtotal=200; discounted=170; total=185"` turns its own output stream into external working memory.

### Why CoT Works Mathematically on Standard Transformers

A standard Transformer performs a fixed $O(L)$ layers of sequential computation per token. Without intermediate tokens, solving a $D$-step compositional problem (where $D > L$ or requires serial state tracking) in a single forward pass hits a circuit-depth limit. Emitting $M$ reasoning tokens turns the model into a recurrent scratchpad where each step $t$ writes intermediate state into the **KV cache**, allowing $O(M)$ serial computation steps before committing to the answer token.

However, **CoT faithfulness is not guaranteed** (Turpin et al., 2023): models can produce plausible-sounding post-hoc rationalizations influenced by biasing cues in the prompt rather than the true causal computation. Always verify conclusions against tools or ground truth.

### Self-Consistency Variance Reduction

Suppose an individual CoT sample solves a discrete problem correctly with probability $p > 0.5$ (and errors spread across wrong answers, or at least wrong binary answer has prob $1 - p$). Taking $N$ independent samples at $T \approx 0.7$ and returning the majority vote yields accuracy:

$$P(\text{majority correct}) = \sum_{k = \lceil N/2 \rceil}^{N} \binom{N}{k} p^k (1 - p)^{N - k}$$

Moreover, the empirical vote fraction $\hat{v} = \frac{\text{count}(\text{mode})}{N}$ acts as a **zero-calibration uncertainty signal**: route low-agreement cases ($\hat{v} < 0.8$) to a stronger model or human.

### Prompt Chaining vs. Monolithic Prompt Reliability

Splitting 1 prompt into $k$ chained calls improves per-step accuracy ($p_{\text{step}} > p_{\text{mono}}$) and lets you insert deterministic validation/repair between steps. With validator-backed step accuracy $p_i$, chain reliability is $\prod_{i=1}^k p_i$, while total latency is $\sum_{i=1}^k (\text{TTFT}_i + N_{\text{out}, i}\cdot \text{TPOT}_i)$ unless independent branches run in parallel via `asyncio`.

## 3. Worked Numerical Example

**Scenario:** An automated insurance claims check has per-sample CoT accuracy $p = 0.72$ on hard edge cases (binary `approve` / `deny`) at $T = 0.7$. Each sample uses $N_{\text{in}} = 800$, $N_{\text{out}} = 250$ tokens on a mini model ($P_{\text{in}} = \$0.25/1\text{M}$, $P_{\text{out}} = \$1.00/1\text{M}$).

1. **Single-shot CoT ($N = 1$):**
   - Accuracy: **$72.0\%$**
   - Cost/item: $\frac{800(0.25) + 250(1.00)}{10^6} = \$0.00045$.

2. **Self-Consistency ($N = 5$ parallel samples via `asyncio.gather`):**
   - Majority requires $k \in \{3, 4, 5\}$ correct votes:
     - $k=3$: $\binom{5}{3}(0.72)^3(0.28)^2 = 10(0.3732)(0.0784) = 0.2926$
     - $k=4$: $\binom{5}{4}(0.72)^4(0.28)^1 = 5(0.2687)(0.28) = 0.3762$
     - $k=5$: $(0.72)^5 = 0.1935$
     - Total accuracy: $0.2926 + 0.3762 + 0.1935 = \mathbf{86.2\%}$ (**+14.2 percentage points!**).
   - Cost/item: $5 \times \$0.00045 = \$0.00225$ (or even cheaper if input prefix is cached across the 5 calls, or using `n=5` in one API call so prefill runs **only once**!).
   - **Latency with `n=5` / `asyncio`:** Prefill runs once, decode runs in parallel $\implies$ wall-clock latency is roughly **$1\times$**, not $5\times$.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import asyncio
from collections import Counter
from typing import Literal
from openai import AsyncOpenAI
from pydantic import BaseModel, Field


class StructuredSolution(BaseModel):
    # Reasoning FIRST so the final decision conditions on intermediate steps
    step_by_step_check: str = Field(description="Verify each rule against facts before deciding")
    decision: Literal["approve", "deny"]


async def self_consistent_decide(
    client: AsyncOpenAI, case_text: str, n_samples: int = 5
) -> tuple[str, float]:
    """Runs N CoT samples concurrently; returns majority decision and agreement confidence."""
    messages = [
        {"role": "system", "content": "Evaluate claim eligibility. Reason carefully before deciding."},
        {"role": "user", "content": case_text},
    ]

    async def one_sample() -> str:
        resp = await client.beta.chat.completions.parse(
            model="gpt-4.1-mini",
            messages=messages,
            temperature=0.7,  # Diversity needed for self-consistency; T=0 collapses all N samples
            response_format=StructuredSolution,
        )
        parsed = resp.choices[0].message.parsed
        if parsed is None:
            raise ValueError(f"Model refused request: {resp.choices[0].message.refusal}")
        return parsed.decision

    decisions = await asyncio.gather(*(one_sample() for _ in range(n_samples)))
    winner, votes = Counter(decisions).most_common(1)[0]
    return winner, votes / n_samples
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Anti-Pattern | What Goes Wrong | Production Fix |
|---|---|---|
| **Self-consistency at `temperature=0`** | All $N$ samples generate nearly identical paths; pays $N\times$ cost for zero variance reduction | Use $T \in [0.5, 0.8]$ (or pass `n=N` in one request to share prefill) |
| **Few-shot label/recency bias** | Putting 4 `POSITIVE` examples and 1 `NEGATIVE` at the end biases the model toward `NEGATIVE` or `POSITIVE` | Balance class counts, cover diverse lengths, and randomize order |
| **"Think step by step" on reasoning models** | Wastes thinking tokens, fights RL-trained internal search, degrades accuracy | Give goals/constraints/format; tune `reasoning_effort` instead |
| **Blind self-critique ("Are you sure?")** | Sycophantic models flip *right* answers to *wrong* ones or miss their own blind spots | Critique against **external ground truth** (compiler, SQL engine, schema validator) or a separate verifier model |
| **Unbounded prompt chains** | 6 sequential non-streaming calls create 12s latency and silent error drift | Parallelize independent steps, validate between steps, and stream only the final synthesis |

## 6. Interview Angles

### Q1 (Easy): When does Chain-of-Thought prompting help, when is it wasteful, and how does this change for reasoning models?
**Answer:** CoT helps standard models on tasks requiring **$>2$ sequential reasoning steps** (math, multi-hop retrieval synthesis, complex policy edge cases) because generating intermediate tokens gives the Transformer serial compute stored in the KV cache. It is wasteful on simple extraction, sentiment classification, or lookup tasks—where it increases output tokens ($3\text{–}5\times$ pricier than input) and latency without accuracy gains. For **reasoning models** (o-series, DeepSeek-R1, extended thinking), CoT is already internalized in RL-trained hidden tokens; explicit `"think step by step"` scripts often degrade results.

**Cross-questions to expect:**
- *How do you keep CoT parseable in production?* -> Use `<thinking>`/`<answer>` XML tags or a Pydantic schema with `"reasoning"` placed *before* `"answer"`.
- *Does CoT guarantee explainability?* -> No; CoT can be unfaithful post-hoc rationalization, so treat it as scratchpad compute, not an audit log.

**Trap:** Adding `"Let's think step by step"` globally to every prompt template, inflating output bills and TTFT on trivial classification routes.

### Q2 (Medium): How do you implement Self-Consistency cleanly in production, and how can you cut its $N\times$ cost?
**Answer:** Sample $N$ diverse reasoning paths ($T \approx 0.6\text{–}0.8$) and take the majority vote on discrete outputs (or use an LLM judge / clustering for free-form text). To cut cost and latency: (1) Run in parallel or pass `n=N` so **prefill runs once** and prefix KV is shared; (2) Use **adaptive early stopping**—sample 2 first; if they agree, return immediately; only draw samples 3–5 on disagreement! That captures most of the accuracy gain at $\sim 2.3\times$ instead of $5\times$ cost; (3) Route low-vote-margin cases ($\hat{v} < 0.7$) to a frontier model.

**Cross-questions to expect:**
- *Why use $T \approx 0.7$ instead of $T = 0$?* -> At $T=0$, all $N$ samples follow the exact same greedy path, providing no ensemble diversity.
- *When does majority voting fail?* -> On problems with systematic bias where the wrong answer has $p > 0.5$ (voting amplifies the wrong mode).

**Trap:** Launching $N$ sequential `for _ in range(5):` API calls, multiplying latency by $5\times$ unnecessarily.

### Q3 (Hard): Compare a single monolithic prompt vs. a 4-step prompt chain vs. a Reflexion loop for generating complex SQL from natural language.
**Answer:**
- **Monolithic prompt:** Lowest baseline latency (1 prefill), avoids compounding inter-step schema errors, but struggles when the database has 80 tables and subtle join rules.
- **4-step prompt chain** (`Select relevant tables -> Identify join keys/metrics -> Draft SQL -> Validate syntax`): Best debuggability and cost routing (cheap model picks tables, strong model writes SQL), and each step has its own unit eval—but total latency is additive and an early missed table breaks downstream steps.
- **Reflexion loop (with real execution feedback):** Generate SQL $\to$ run `EXPLAIN` / dry-run against the DB schema $\to$ if SQL engine returns a column/syntax error, feed the exact DB error back to revise (up to 2 retries). In practice, the winning production architecture is a **2-step chain + execution-grounded Reflexion**: deterministic/cheap schema pruning $\to$ strong SQL generation $\to$ `EXPLAIN` verification loop.

**Cross-questions to expect:**
- *Why is execution-grounded Reflexion far stronger than pure LLM self-critique?* -> A SQL engine (`EXPLAIN`) or Python test suite injects **new deterministic ground truth** that the model failed to simulate internally, whereas blind self-critique ("check if your SQL is right") suffers from confirmation bias.
- *How do you stop a Reflexion loop from burning infinite tokens?* -> Hard-cap iterations (`max_iters=2`), track error signatures (break early if the exact same error repeats twice), and enforce a per-request token/latency budget.

**Trap:** Building a 5-step prompt chain with no intermediate deterministic validation or per-step evals—errors silently compound as $p^5$.

## 7. Takeaways & Connections

- **Match technique to failure mode:** Few-shot for edge cases, structured CoT for multi-step logic on standard models, adaptive self-consistency for variance, chaining + external-signal reflection for complex pipelines.
- **Respect reasoning model ergonomics:** Give clear goals/rubrics and tune `reasoning_effort`; skip manual CoT scripts.
- **Always price output tokens and latency:** Cheapest intervention that passes evals wins.

**Next & Related Reading:**
- [Context Engineering](./03-context-engineering.md)
- [Prompt Versioning & Pipelines](./04-prompt-versioning-and-pipelines.md)
- [Reasoning Models & Test-Time Compute](../10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md)
- [Workflows vs Agents & Orchestration Patterns](../07-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md)
