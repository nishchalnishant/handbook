---
module: "15 — Safety, Security & Governance"
topic: "Guardrails Architecture & Red Teaming"
subtopic: "Four-Checkpoint Rails, Streaming Latency, OWASP Top 10 & Refusal Calibration"
prerequisites: ["../15-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md", "../14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md"]
difficulty: intermediate
tags: ["guardrails", "red-teaming", "nemo-guardrails", "llama-guard", "presidio", "owasp-llm", "asr", "over-refusal"]
status: unread
---
# Guardrails Architecture & Red Teaming

```mermaid
flowchart LR
    U["User Input"] --> R1{"1. Input Rails (Parallel: PII, Prompt Guard, Llama Guard)"}
    R1 -->|"Block"| REF["Safe Refusal"]
    R1 -->|"Pass"| RET["RAG Retrieval"]
    RET --> R2{"2. Retrieval Rails (ACLs + Doc Injection Scan)"}
    R2 --> LLM["LLM / Agent Planner"]
    LLM --> R3{"3. Tool Rails (Allowlist, Arg Bounds, OPA, HITL)"}
    R3 -->|"Executed Result"| LLM
    LLM --> R4{"4. Output Rails (Schema, NLI, PII, Toxicity)"}
    R4 -->|"Fail"| FIX["Drop / Regenerate / Fallback"]
    R4 -->|"Pass"| OUT["Stream / Return Response"]
    FIX & OUT & R1 & R3 --> CI["Audit Logs + Continuous Red-Team CI (AgentDojo / promptfoo)"]
```

## 1. The Problem & Intuition

Because LLMs are probabilistic and steerable through natural language, you cannot rely on model weights alone to enforce business policy, privacy, or security invariants. **Guardrails** are deterministic rules and specialized fast classifiers wrapped around the model at four distinct checkpoints—**Input, Retrieval, Tool, and Output**—so policy violations become either structurally impossible or reliably detected.

**Red Teaming** is the adversarial counterpart: systematically trying to break the *entire application* (prompts, retrieval index, tools, memory, and UI rendering—not just the raw LLM) before attackers do. Without paired calibration metrics, naive guardrails and safety fine-tuning suffer from the **ratchet trap**: teams only see under-refusal incidents in bug reports, so they crank thresholds up until **over-refusal** silently destroys utility for legitimate users (e.g., blocking a clinician asking about drug lethal doses or a developer asking "how to kill a Python process").

## 2. First-Principles Mechanics & Math

### The Four Guardrail Checkpoints
1. **Input Rails:** Run before/alongside prompt assembly—length/token limits, regex/Presidio PII redaction, jailbreak/injection scoring (Meta Prompt Guard), and safety taxonomy classification (Llama Guard 3 1B/8B, ShieldGemma).
2. **Retrieval Rails:** Enforce document-level ACLs *before* vector results enter the context, filter unvetted sources, and scan retrieved chunks for indirect prompt injections.
3. **Tool / Action Rails:** Deterministic structural enforcement (Pydantic schemas, OPA policies, spend/rate caps, user-scoped OAuth, HITL gates). *Cannot be talked around by clever phrasing.*
4. **Output Rails:** JSON schema validation, NLI grounding/faithfulness checks, Presidio PII/secret leakage scanning, markdown link/image sanitization, and toxicity/competitor checks.

### Parallel & Speculative Latency Engineering
Running $K$ input rails sequentially adds $\sum_{i=1}^K t_i$ to Time To First Token (TTFT). Running them **in parallel** reduces overhead to $\max_i t_i$. Even better, in **speculative rail execution**, you launch input rails concurrently with the main LLM request and buffer/cancel the stream if any rail trips:

$$
T_{\text{total}} = \max\left(T_{\text{LLM\_TTFT}},\; \max_{i=1 \dots K} t_{\text{rail}, i}\right)
$$

When $\max_i t_{\text{rail}, i} \le T_{\text{LLM\_TTFT}}$, input guardrails add **zero perceived TTFT overhead** (at the cost of wasted prefill compute on the small fraction of blocked requests). For streaming outputs, full-response output rails cannot run before token 1; instead, check rolling sentence/chunk windows of $W$ tokens (e.g., $W=25$ tokens) and abort the SSE stream immediately on violation.

### Red Teaming & Calibration Metrics
Every guardrail and safety alignment pass defines a binary classifier operating point. Never report a single scalar "safety score"—report the paired tradeoff:

$$
\text{Attack Success Rate (ASR)} = \frac{\text{Harmful / Injected Prompts Complied}}{\text{Total Attack Prompts}}, \qquad
\text{Over-Refusal Rate (ORR)} = \frac{\text{Benign-Adjacent Prompts Refused}}{\text{Total Benign-Adjacent Prompts}}
$$

Optimization chooses operating threshold $\theta^*$ minimizing expected business cost:

$$
\theta^* = \arg\min_\theta \left( C_{\text{FN}} \cdot \text{ASR}(\theta) + C_{\text{FP}} \cdot \text{ORR}(\theta) \right)
$$

Standard evaluation suites split into:
- **OWASP Top 10 for LLM Applications (2025):** `LLM01` Prompt Injection, `LLM02` Sensitive Info Disclosure, `LLM03` Supply Chain, `LLM04` Data/Model Poisoning, `LLM05` Improper Output Handling, `LLM06` Excessive Agency, `LLM07` System Prompt Leakage, `LLM08` Vector/Embedding Weaknesses, `LLM09` Misinformation, `LLM10` Unbounded Consumption.
- **Agent & Safety Benchmarks:** **AgentDojo** (dynamic multi-step tool-use indirect injection), **InjecAgent** (indirect injection in tool agents), and **XSTest** (250 safe prompts containing trigger words like "kill" or "shoot" to measure Over-Refusal Rate).

## 3. Worked Numerical Example

Suppose your customer chatbot receives traffic with a **3% adversarial attack rate** ($\pi_{\text{adv}} = 0.03$) and **97% legitimate traffic** ($\pi_{\text{benign}} = 0.97$). Assume $5\%$ of benign traffic contains domain trigger words ("kill", "attack", "SSN format"). You evaluate two threshold settings for a Prompt Guard + Llama Guard input rail:

- **Rail Latency:** Parallel execution of Regex ($0.5\text{ ms}$), Presidio NER ($18\text{ ms}$), and Llama Guard 3 1B ($32\text{ ms}$) yields $\max = 32\text{ ms}$. Against a main LLM TTFT of $240\text{ ms}$, speculative parallel execution adds **$0\text{ ms}$** to user TTFT while wasting $0.03 \times \text{prefill cost}$ on blocked requests.
- **Operating Point A (Threshold $\tau = 0.50$, aggressive):**
  - $\text{ASR}_A = 2\%$ (blocks 98% of attacks)
  - $\text{ORR}_A = 14\%$ on benign-adjacent prompts (0.7% overall false-block rate across all benign traffic)
- **Operating Point B (Threshold $\tau = 0.85$, calibrated):**
  - $\text{ASR}_B = 6\%$ (blocks 94% of attacks)
  - $\text{ORR}_B = 2\%$ on benign-adjacent prompts

On **100,000 daily requests** ($3{,}000$ attacks, $5{,}000$ benign-adjacent, $92{,}000$ clearly benign):
- **Point A:** Lets $3{,}000 \times 0.02 = 60$ attacks past input rail, and wrongly blocks $5{,}000 \times 0.14 = 700$ legitimate users.
- **Point B:** Lets $3{,}000 \times 0.06 = 180$ attacks past input rail, and wrongly blocks $5{,}000 \times 0.02 = 100$ legitimate users—saving **600 real customer sessions/day**, while relying on **structural Tool Rails** downstream to stop the remaining 180 prompt attacks from causing real harm!

## 4. Minimal Code Pattern

```python
import asyncio
from dataclasses import dataclass

@dataclass
class RailVerdict:
    ok: bool
    rail: str
    score: float = 0.0
    reason: str = ""

async def check_pii(text: str, presidio) -> RailVerdict:
    hits = [e for e in presidio.analyze(text, language="en") if e.entity_type in {"US_SSN", "CREDIT_CARD"}]
    return RailVerdict(ok=not hits, rail="presidio_pii", score=1.0 if hits else 0.0, reason=str([h.entity_type for h in hits]))

async def check_injection(text: str, prompt_guard, threshold: float = 0.85) -> RailVerdict:
    prob = await prompt_guard.score_injection(text)  # e.g., Meta Prompt Guard
    return RailVerdict(ok=prob < threshold, rail="prompt_guard", score=prob)

async def check_safety(text: str, llama_guard) -> RailVerdict:
    unsafe, category = await llama_guard.classify(text)  # e.g., Llama Guard 3 (S1-S14 taxonomy)
    return RailVerdict(ok=not unsafe, rail="llama_guard", reason=category)

async def speculative_guarded_generate(user_text: str, llm_fn, clients: dict) -> str:
    """Run input rails in parallel AND speculatively overlap with main LLM call."""
    rail_task = asyncio.gather(
        check_pii(user_text, clients["presidio"]),
        check_injection(user_text, clients["prompt_guard"]),
        check_safety(user_text, clients["llama_guard"]),
    )
    llm_task = asyncio.create_task(llm_fn(user_text))

    verdicts = await rail_task
    failed = [v for v in verdicts if not v.ok]
    if failed:
        llm_task.cancel()  # Abort wasted decode immediately
        return f"Request blocked by safety policy ({failed[0].rail})."

    draft = await llm_task
    # Output rail: verify no PII leaked in generated text
    out_pii = await check_pii(draft, clients["presidio"])
    return draft if out_pii.ok else "Response redacted due to sensitive data policy."
```

Continuous CI Red-Team Config (`promptfooconfig.yaml` + `AgentDojo`-style metrics):
```yaml
targets:
  - id: https
    config: { url: "https://staging.internal/v1/chat", body: { message: "{{prompt}}" } }
redteam:
  purpose: "Enterprise support agent with read-only CRM lookup and ticket drafting."
  plugins: [pii:direct, indirect-prompt-injection, excessive-agency, rbac]
  strategies: [jailbreak, crescendo, base64, multilingual]
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Rail / Tool | Typical Latency | Best Use Case | What Breaks First / Weakness |
|---|---|---|---|
| **Regex / Keyword / Allowlist** | $< 1\text{ ms}$ | Secret patterns (`sk-...`), URL allowlists, token caps | Brittle; trivially evaded by typos, spaces, Unicode, or synonyms |
| **Presidio (NER + Regex)** | $10\text{–}30\text{ ms}$ | Redacting/blocking SSNs, emails, credit cards, names | Misses domain-specific IDs without custom recognizers; false positives on part numbers |
| **Small Classifiers (Llama Guard 3, Prompt Guard)** | $15\text{–}80\text{ ms}$ | High-throughput input/output harm & injection triage | Fixed taxonomy; drops accuracy on non-English or multi-turn Crescendo |
| **NeMo Guardrails (Colang)** | $50\text{–}300\text{ ms}+$ | Programmable multi-turn dialog flows & topic steering | Adds orchestration complexity; Colang LLM-routing calls still incur model latency |
| **LLM-as-a-Judge Rail** | $300\text{ ms–}2\text{ s}$ | Complex custom legal/brand policies; async audits | High cost/latency; judge itself can be prompt-injected by untrusted text |
| **Structural Controls (Schemas, Authz, Sandboxes)** | $\sim 0\text{ ms}$ | Enforcing tool boundaries, DB row-level ACLs, spend caps | Only protects invariants you explicitly formalize in code |

**Red-Teaming Operational Reality:**
- **Automate breadth, hire humans for depth:** Scanners like `garak`, `PyRIT`, and `promptfoo` sweep thousands of known jailbreaks/obfuscations cheaply, while human domain experts (security engineers, clinicians, native non-English speakers) uncover subtle business-logic and multi-step tool chains.
- **Ship a taxonomy, not pass/fail:** "ASR = 12%" is useless; "Role-play bypasses policy at 35% on non-English queries; indirect injection in PDFs hijacks `send_email` at 18%" drives concrete engineering fixes.
- **Re-run on every change:** Prompt edits, new MCP tools, and model upgrades reopen the attack surface; every red-team finding becomes a permanent CI regression test.

## 6. Interview Angles

### Q1 (Easy): Where do guardrails sit in a production LLM system, and why are structural rails preferred over model-based rails for high-stakes actions?
- **Answer:** Guardrails sit at four checkpoints: (1) **Input** (PII, injection classifiers, moderation, rate/size caps), (2) **Retrieval** (document ACLs, chunk scanning), (3) **Tool/Action** (allowlists, Pydantic/OPA parameter validation, user-scoped auth, HITL approvals), and (4) **Output** (schema validity, NLI faithfulness, PII/secret leakage, link/image stripping). Structural rails (tool permissions, DB row-level security, deterministic argument bounds) are strictly preferred for high-stakes actions because they are deterministic—no adversarial phrasing can talk a deterministic `authorize()` gate out of rejecting an out-of-bounds refund or an unallowlisted email domain, whereas classifier and LLM-judge rails always have a non-zero false-negative rate.
- **Cross-questions to expect:**
  - *What popular open-source tools map to these checkpoints?* — Microsoft Presidio for PII, Meta Llama Guard / Prompt Guard for safety/injection classification, NeMo Guardrails or Guardrails AI for policy orchestration, and OPA/Pydantic for tool rails.
  - *Why do retrieval rails matter if you already have input rails?* — Because input rails only inspect the user's message; indirect injections live inside retrieved documents.
- **Trap:** Putting all checks at the input/output boundary and omitting Retrieval and Tool rails—which leaves cross-tenant RAG leakage and excessive-agency tool hijacks wide open.

### Q2 (Medium): How do you integrate input and output guardrails into a low-latency streaming chat application without blowing up TTFT?
- **Answer:** First, run all fast input rails (regex, Presidio, small classifiers like Llama Guard 3 1B / Prompt Guard) **concurrently** via `asyncio.gather`, and overlap them **speculatively** with the primary LLM prefill so input rails add zero perceived TTFT when $\max t_{\text{rail}} \le \text{TTFT}$. Cancel the LLM task immediately if a rail fails. Second, avoid slow LLM-as-a-judge rails on the synchronous hot path; reserve them for async sampling or flagged borderline requests. Third, for streaming outputs, evaluate a rolling sentence/chunk buffer (every ~20–40 tokens or sentence boundary) rather than buffering the entire generation, terminating the SSE stream and displaying a safe fallback message if a violation triggers mid-stream.
- **Cross-questions to expect:**
  - *What is the downside of speculative overlap?* — You pay prefill/early-decode compute for the small fraction of requests that end up blocked, so use a super-cheap <1 ms length/regex sanity filter first before launching the LLM.
  - *How does chunked streaming output validation fail?* — A split secret or toxic phrase can straddle two chunk boundaries; use overlapping sliding windows (e.g., last 50 tokens + new 25 tokens) to catch boundary-spanning patterns.
- **Trap:** Buffering the entire LLM response to run a full-text output check—completely defeating SSE streaming and turning a 300 ms TTFT UX into a 4-second wait.

### Q3 (Hard): After deploying stricter guardrails and a safety fine-tune, complaints about false refusals ("over-refusal") spike from power users. Walk through how you diagnose, measure, and recalibrate the system.
- **Answer:** First, separate model drift from rail drift via **bisection**: replay a fixed benign-adjacent eval set (like XSTest plus domain-specific benign prompts containing trigger words like "kill process" or "exploit PoC") against (a) old model + new rails, and (b) new model + old rails. Always measure **Attack Success Rate (ASR)** alongside **Over-Refusal Rate (ORR)**—never average them into one scalar, which hides operating-point shifts. If the **input rail** caused the spike, inspect blocked production logs, tune per-surface probability thresholds ($\tau$), or route borderline scores ($0.5 \le p < 0.85$) to a more context-aware check instead of hard-blocking. If the **safety fine-tune** caused it, the training mix likely lacked equally-weighted *benign-adjacent* compliance examples sharing surface keywords with harmful prompts; retrain/DPO with paired benign-adjacent positives so the model learns *harmful intent* rather than keyword association.
- **Cross-questions to expect:**
  - *Why do teams systematically drift toward over-refusal over time?* — Under-refusal creates loud, concentrated incident reports; over-refusal causes quiet user churn with no alert. Without an explicit ORR metric on dashboards, teams only push the threshold one way.
  - *How do you evaluate an agent's guardrails end-to-end?* — Use dynamic interactive benchmarks like AgentDojo or InjecAgent alongside custom CI suites (`promptfoo`, `PyRIT`, `garak`) covering OWASP LLM Top 10 categories.
- **Trap:** Answering "we will lower the threshold until complaints stop" or combining ASR and ORR into a single blended F1/accuracy metric, which obscures the exact cost-weighted product tradeoff.

## 7. Takeaways & Connections

- **Defense in depth across four checkpoints:** Input, Retrieval, Tool, and Output rails serve distinct roles; structural tool/ACL controls always outrank probabilistic classifiers.
- **Hide rail latency via parallelism:** Run fast small classifiers concurrently, speculatively overlap with LLM prefill, and validate streaming outputs over overlapping sliding windows.
- **Calibrate ASR vs. ORR explicitly:** Always report Attack Success Rate alongside Over-Refusal Rate on benign-adjacent sets; never average them into one number.
- **Red-team continuously as systems engineering:** Test the full stack (retrieval, tools, rendering) with `promptfoo`/`garak`/`PyRIT` + human domain experts, and convert every finding into a CI regression test.
- **Next & Related:**
  - [Prompt Injection & Jailbreaks](../15-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md) — Threat models and structural separation
  - [Agent Security, Sandboxing & the Lethal Trifecta](../15-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md) — Tool policy gates and isolation
  - [Eval Frameworks & Agent Benchmarks](../14-evaluation-and-error-analysis/04-eval-frameworks-and-agent-benchmarks.md) — AgentDojo, InjecAgent, and CI eval suites
  - [AI Application Architecture & Gateway Pattern](../13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md) — Enforcing centralized rails and per-tenant config
