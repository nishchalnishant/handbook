---
module: "02 — Python and API Foundations"
topic: "Structured Outputs & Constrained Decoding"
subtopic: "JSON Schema, Forced Tool Calls, FSM/CFG Logit Masking (Outlines, XGrammar)"
prerequisites: ["01-python-patterns-for-ai.md", "03-llm-api-mechanics-and-parameters.md"]
difficulty: intermediate
tags: ["structured-output", "json-schema", "constrained-decoding", "fsm", "cfg", "outlines", "xgrammar", "instructor"]
status: unread
---
# Structured Outputs & Constrained Decoding

```mermaid
flowchart LR
    SCH["Pydantic / JSON Schema"] --> COMP["Compile Grammar (Offline: DFA / PDA)"]
    COMP -->|"State s -> Mask M_s in {0, -inf}^|V|"| DEC["Decode Step t"]
    LLM["LLM Logits z_t"] --> ADD["z_t + M_s"]
    ADD --> SAMP["Softmax + Sample Valid Token y_t"]
    SAMP -->|"Advance State s -> delta(s, y_t)"| DEC
    SAMP -->|"EOS"| VAL{"Pydantic Business Validation"}
    VAL -->|"Fail"| RET["Retry with ValidationError Feedback"]
    VAL -->|"Pass"| APP["Typed Application Object"]
```

## 1. The Problem & Intuition

Natural language prose is a terrible software interface: regexes break the moment an LLM writes `"approximately $42.50"` instead of `"42.5"`. Production pipelines need typed data structures—nested tickets, SQL ASTs, extracted entities, and tool arguments.

There are four ways to extract structured outputs from an LLM, trading off **syntax guarantees, latency, and portability**:

| Approach | How It Works | Syntax Guarantee | Schema Guarantee | Best For |
|---|---|---|---|---|
| **1. Prompt + Regex/Retry** | Ask for JSON in prompt; parse; re-ask on failure | None | None | Legacy models only |
| **2. JSON Mode (`json_object`)** | Light token bias / stop rules for valid JSON syntax | Valid JSON | **No** (keys/types drift) | Quick prototypes |
| **3. Forced Tool Calling** | Declare schema as a function tool + `tool_choice` | High | High (if `strict: true`) | Providers without `response_format` schema (e.g., Anthropic tool extraction) |
| **4. Native Strict JSON Schema** | Server-side **FSM / CFG logit masking** (`strict: true`) | **100%** (unless `max_tokens` hits) | **100%** (within schema subset) | Production extraction on supporting models |

**The cardinal rule:** **Schema validity $\neq$ semantic accuracy.** Constrained decoding forces the model to produce valid JSON matching your types, *not* true facts. Even worse, overly rigid schemas without a `"reasoning"` field or `"null"` escape hatch can *degrade* reasoning quality by forcing the model to commit to an answer token before thinking.

## 2. First-Principles Mechanics & Math

### Constrained Decoding via Logit Masking

At decode step $t$, the model produces logits $z_t \in \mathbb{R}^{|V|}$ over vocabulary $V$ (typically $|V| \approx 100\text{K–}150\text{K}$). A constrained decoder tracks the current parser state $s_t$ and applies an additive mask $M(s_t) \in \{0, -\infty\}^{|V|}$ *before* softmax:

$$p(y_t \mid y_{<t}) = \text{softmax}\Big(z_t + M(s_t)\Big), \qquad M_v(s_t) = \begin{cases} 0 & \text{if token } v \text{ keeps } y_{\le t} \text{ a valid prefix} \\ -\infty & \text{otherwise} \end{cases}$$

Any disallowed token gets probability $e^{-\infty} = 0$, making schema violations mathematically impossible (unless generation hits `max_completion_tokens` mid-object).

### Why Naive Masking Is Too Slow—and How Outlines & XGrammar Solve It

Naively running a regex or JSON parser across all $|V| = 128{,}000$ vocabulary tokens at *every* decode step would take tens of milliseconds per token—slower than the GPU forward pass itself!

1. **Finite-State Machines (FSM / DFA) — Outlines (Willard & Louf, 2023):**
   - For regular grammars (regexes, flat/non-recursive JSON Schemas), compile the schema into a **Deterministic Finite Automaton (DFA)** with states $S$ and byte/character transitions.
   - **Offline (once per schema, cached):** For every DFA state $s \in S$, precompute the exact bitmask of valid vocabulary tokens $V_{\text{valid}}(s) \subseteq V$ by stepping each token's string bytes through the DFA.
   - **Online (at decode step $t$):** Look up $M(s_t)$ in **$O(1)$** (a single precomputed bitmask over $|V|$) and advance $s_{t+1} = \delta(s_t, y_t)$ in $O(1)$!
   - **Token coalescing / jump-forward:** When a DFA state has only one valid continuation (e.g., deterministic JSON boilerplate `{"sentiment": "`), the engine can inject all deterministic tokens in one step without running GPU forward passes!

2. **Context-Free Grammars (CFG / Pushdown Automaton) — XGrammar (Dong et al., 2024):**
   - Recursive JSON Schemas (e.g., nested trees, arbitrary expressions, SQL/Python grammars) are **Context-Free**, not regular—a DFA cannot count arbitrarily deep matching brackets `[[...]]` without infinite states.
   - A naive Pushdown Automaton (PDA) cannot precompute one static mask per stack configuration. **XGrammar** partitions vocabulary $V$ at each grammar state into:
     - **Context-independent tokens** ($\sim 99\%$ of $V$, determinable purely from local automaton state $\to$ precomputed offline in an adaptive token mask cache).
     - **Context-dependent tokens** ($\sim 1\%$ of $V$, e.g., closing `}` or `]` that depend on the parser stack $\to$ checked at runtime).
   - This reduces runtime CPU mask overhead to **$< 40\,\mu\text{s}$ per token**, keeping GPU decode memory-bandwidth bound rather than CPU-bound.

## 3. Worked Numerical Example

**Scenario:** Compare runtime mask overhead for a Llama-3-scale model ($|V| = 128{,}256$, TPOT $= 15\text{ ms/tok}$) generating a 200-token structured JSON response.

1. **Naive per-step regex/parser scan:**
   - Suppose checking one token against the parser takes $0.4\,\mu\text{s}$.
   - Per decode step: $128{,}256 \times 0.4\,\mu\text{s} = \mathbf{51.3\text{ ms/tok}}$ CPU overhead!
   - Total TPOT jumps from $15\text{ ms}$ to $66.3\text{ ms}$ (**$4.4\times$ slower**), completely bottlenecking the GPU.
2. **Precomputed FSM / XGrammar bitmask:**
   - Bitmask size per DFA state: $\frac{128{,}256\text{ bits}}{8} \approx 16.0\text{ KB}$.
   - If the schema compiles to $400$ states, total cached mask memory $= 400 \times 16\text{ KB} = \mathbf{6.4\text{ MB}}$ (tiny, fits in CPU L3 cache).
   - Online mask lookup + PDA check for ~1,000 context-dependent tokens takes $\approx \mathbf{0.04\text{ ms/tok}}$ ($0.27\%$ of the $15\text{ ms}$ GPU step)—virtually zero latency penalty!
   - Plus **first-request schema compilation** takes $\sim 200\text{–}1{,}500\text{ ms}$ once, then caches by schema hash.

## 4. Minimal Code Pattern

Combine **native strict schema** (guarantees syntax & types) with **Pydantic validators + error-feedback retry** (`instructor` or custom loop) to enforce business semantics:

```python
from __future__ import annotations
from typing import Literal, Optional
import instructor
from openai import OpenAI
from pydantic import BaseModel, ConfigDict, Field, model_validator


class InvoiceExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Put reasoning BEFORE answer fields: field order == autoregressive generation order!
    reasoning: str = Field(description="Step-by-step check of line items and tax before totals")
    vendor: str = Field(min_length=1)
    currency: Literal["USD", "EUR", "GBP"]
    subtotal: float = Field(ge=0)
    tax: float = Field(ge=0)
    total: float = Field(ge=0)
    po_number: Optional[str] = Field(default=None, description="Null if not explicitly stated")

    @model_validator(mode="after")
    def verify_arithmetic(self) -> "InvoiceExtraction":
        if abs((self.subtotal + self.tax) - self.total) > 0.02:
            raise ValueError(
                f"Arithmetic mismatch: {self.subtotal} + {self.tax} != {self.total}. "
                "Re-read the invoice numbers carefully."
            )
        return self


# Use TOOLS_STRICT for chat.completions.create; use RESPONSES_TOOLS_STRICT only with client.responses.create
client = instructor.from_openai(OpenAI(), mode=instructor.Mode.TOOLS_STRICT)


def extract_invoice(raw_ocr: str) -> InvoiceExtraction:
    return client.chat.completions.create(
        model="gpt-4o-mini",
        response_model=InvoiceExtraction,
        max_retries=2,  # Feeds Pydantic ValidationError back to the LLM on mismatch
        messages=[
            {"role": "system", "content": "Extract invoice fields strictly from text. Never guess missing fields."},
            {"role": "user", "content": raw_ocr},
        ],
    )
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Why It Happens | Defense |
|---|---|---|
| **Constrained decoding hurts reasoning accuracy** | Forcing immediate JSON keys skips intermediate Chain-of-Thought tokens | Put a `"reasoning": str` field **first** in the schema, or use a 2-step pipeline (free-text CoT $\to$ cheap extraction) |
| **Tokenization boundary / whitespace traps** | BPE merges `"\": "` or `"\n  \""` into single multi-char tokens; naive character masks can block valid BPE merges | Compile the FSM over the exact **tokenizer vocabulary strings**, allowing partial-token prefix transitions |
| **First-call schema compilation spike** | Dynamic per-request schemas (e.g., user-defined regex/enum) miss the FSM cache, adding 1–5s TTFT | Keep schemas static/bounded; pre-warm critical schemas at worker startup; avoid huge dynamic enums |
| **Forced hallucination on missing data** | Required `string` fields with no `null` option force the model to invent values | Make uncertain fields nullable (`str | None`) and prompt `"use null if absent"` |
| **Strict-mode subset errors (400)** | OpenAI `strict: true` requires `additionalProperties: false`, every property in `required`, and rejects keywords like `minLength`/`pattern` in some schemas | Validate schema compatibility in CI; enforce unsupported regex/range rules in Pydantic after parsing |
| **Safety refusal breaks parser** | Model emits a refusal instead of JSON | Check `message.refusal` explicitly before parsing |

## 6. Interview Angles

### Q1 (Easy): Compare JSON mode, strict JSON Schema structured outputs, and tool-calling-based extraction. When do you use each?
**Answer:** **JSON mode** (`json_object`) only guarantees syntactically valid JSON—keys and types still drift, so it's only suitable for quick prototypes. **Strict JSON Schema** (`strict: true`) uses server-side constrained decoding (logit masking) to guarantee exact keys, types, and enums; it's the production default when supported. **Forced tool calling** defines the output schema as a function tool with `tool_choice` forced—essential on providers/models that don't expose `response_format: json_schema` (or when building cross-provider libraries like `instructor`). None of the three guarantees *semantic truth*, so pair them with Pydantic validators.

**Cross-questions to expect:**
- *What happens if you pass a `float` constraint `Field(ge=0, le=1)` to OpenAI strict mode?* -> Strict JSON Schema supports types, enums, `required`, and `additionalProperties: false`, but drops/rejects several numeric/string validation keywords (`minimum`, `pattern`), so you still need Pydantic validation afterward.
- *Why does JSON mode require the word "JSON" in the prompt?* -> Otherwise, models trained on prose can get stuck emitting whitespace or degenerate repetition trying to satisfy syntax constraints.

**Trap:** Claiming strict JSON Schema eliminates hallucinations—it guarantees **shape**, not **truth**.

### Q2 (Medium): Why can strict constrained decoding *lower* accuracy on math, classification, or complex extraction tasks—and how do you fix it?
**Answer:** Autoregressive LLMs compute by generating tokens: every token updates the hidden state/KV cache that later tokens attend to. If your schema forces the model to emit `{"label": "` as token 1, the model must commit to the answer *before* doing any multi-step verification! Fixes: (1) **Field ordering**—place a `"reasoning"` or `"evidence_quotes"` field *first* in the Pydantic model so the answer field conditions on it; (2) **Two-pass extraction**—let the model reason in free text (or use a reasoning model), then extract into JSON with a tiny model; (3) **Provide `null`/`"unknown"`** options so the grammar doesn't trap the model into fabricating missing fields.

**Cross-questions to expect:**
- *Does field order in a Python Pydantic class actually control LLM output order?* -> Yes: `model_json_schema()` preserves attribute declaration order in `properties`, and strict decoders follow schema property order.
- *When would you use `instructor` retries if `strict: true` already guarantees the schema?* -> `strict: true` guarantees syntax, not semantic/business invariants (e.g., `subtotal + tax == total`, `end_date >= start_date`, or `cited_id in retrieved_ids`). Pydantic `@model_validator` catches those and feeds the exact `ValueError` back to fix them.

**Trap:** Putting `"answer"` first and `"explanation"` second in the schema—post-hoc explanations rationalize a premature guess instead of improving accuracy.

### Q3 (Hard): Explain how constrained decoding engines like Outlines and XGrammar enforce a JSON Schema at inference time without stalling the GPU decode loop.
**Answer:** At every decode step, masking invalid tokens requires setting disallowed logits to $-\infty$ across a vocabulary of $|V| \approx 128\text{K}$ tokens. Evaluating a regex or JSON parser per token at runtime would take tens of milliseconds per step, destroying TPOT. **Outlines** solves regular grammars (most JSON Schemas) by compiling the schema into a **DFA** offline and precomputing a compact bitmask over $V$ for each DFA state $s$; runtime decoding is an $O(1)$ bitmask lookup + state transition, plus **token coalescing** to skip GPU forward passes for deterministic syntax boilerplate. For **recursive/nested schemas** (Context-Free Grammars requiring a stack), **XGrammar** compiles a Pushdown Automaton and separates tokens into context-independent (~99%, cached per local state) vs. context-dependent (~1%, evaluated against the stack at runtime), keeping CPU overhead under $\sim 40\,\mu\text{s}$ per token.

**Cross-questions to expect:**
- *Why can't a pure DFA handle arbitrary recursive JSON like nested comment trees?* -> A finite automaton has bounded memory and cannot track arbitrary nesting depth ($a^n b^n$); that requires a Context-Free Grammar / Pushdown Automaton stack (or capping recursion depth in the schema).
- *What causes the "tokenization distortion" bug in naive constrained decoding?* -> Masking out partial tokens or forcing unnatural token splits (e.g., forcing `"a"` + `"b"` instead of `"ab"`) shifts the model's distribution away from its pretraining probabilities, occasionally causing degraded completions or infinite whitespace loops.

**Trap:** Saying constrained decoding works by "re-sampling or retrying after the LLM finishes generating"—true constrained decoding masks logits *per token inside the inference engine* during generation.

## 7. Takeaways & Connections

- **Constrained decoding guarantees shape, not truth:** Pair `strict: true` with Pydantic `@model_validator` rules and error-feedback retries.
- **Order fields for reasoning:** Put `evidence` / `reasoning` fields *before* decision fields, and include `null` / `"unknown"` escape hatches.
- **Know the engine physics:** Outlines (DFA bitmasks) and XGrammar (PDA context-independent caching) make per-token masking $O(1)$ amortized at runtime.

**Next & Related Reading:**
- [Prompt Anatomy & Design](../03-prompt-and-context-engineering/01-prompt-anatomy-and-design.md)
- [Designing Tool Schemas & Scaling Tools](../06-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md)
- [Serving Engines, PagedAttention & Batching](../12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)
