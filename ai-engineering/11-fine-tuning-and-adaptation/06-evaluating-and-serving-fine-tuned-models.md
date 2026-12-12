---
module: "11 — Fine-Tuning & Adaptation"
topic: "Evaluating & Serving Fine-Tuned Models"
subtopic: "3-Axis Eval Gates, Merged vs Multi-LoRA Serving, SGMV & Adapter Lifecycle/Rollback"
prerequisites:
  - "11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md"
  - "12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md"
difficulty: intermediate
tags:
  - evaluation
  - multi-lora
  - vllm
  - s-lora
  - model-registry
  - canary-rollout
  - rollback
status: unread
---

# Evaluating & Serving Fine-Tuned Models

```mermaid
flowchart LR
    ADAPT["Trained Fine-Tune / LoRA Adapter"] --> GATE{"3-Axis Eval Gate<br/>(vs Prompted Baseline)"}
    GATE -->|"Task Gain + No General Drop<br/>+ Safety Pass"| QUANT["Post-Quantization Re-Eval<br/>(AWQ / FP8 / GGUF Check)"]
    GATE -->|"Regression"| FIX["Fix Data Mix / LR / Replay"]
    QUANT --> REG["Immutable Model Registry<br/>(Adapter + Base SHA + Template + Data Hash)"]
    REG --> SERVE{"Serving Topology"}
    SERVE -->|"1-2 Hot Models"| MERGE["Merge Weights (W_0 + alpha/r BA)<br/>Zero Runtime Overhead"]
    SERVE -->|"Many Tenants / Tasks"| MULTI["vLLM Multi-LoRA (S-LoRA / Punica)<br/>One Base + Dynamic Adapter Routing"]
    MERGE & MULTI --> PROD["Shadow -> Canary -> Prod<br/>(+ Teacher Cascade Fallback & Instant Rollback)"]
```

## 1. The Problem & Intuition

Training loss falling smoothly tells you almost nothing about whether a fine-tuned model is ready for production. Teams routinely ship adapters that hit 98% JSON compliance on a target validation split—only to discover in production that basic arithmetic regressed by 15%, safety refusals disappeared under mild jailbreaks, or quantization dropped accuracy by 6%. Meanwhile, on the infrastructure side, deploying 40 customer-specific full checkpoints of a 70B model requires **5.6 TB of VRAM (~80 H100 GPUs)**, burning cash while sitting mostly idle.

**The core insight:** Ship a fine-tuned model as a **versioned, multi-axis gated software artifact**. Evaluate every checkpoint on three independent axes (**target task vs prompted baseline**, **general capability retention**, and **safety/red-team robustness**), re-verify *after* serving quantization, and choose the serving topology—**merged weights** for zero-overhead single-purpose hot paths, or **Multi-LoRA serving** for multi-tenant/multi-task scale—backed by instant routing rollback and a strong-teacher fallback cascade.

---

## 2. First-Principles Mechanics & Math

### 2.1 The 3-Axis Evaluation Gate (Plus Prompted Baselines)

Never evaluate a fine-tuned checkpoint in isolation—compare it head-to-head against (a) the **prompted base model** and (b) the **frontier teacher/API baseline** on the identical held-out production slice:

| Eval Axis | What It Detects | Canonical Benchmarks / Metrics | Failure Action |
| :--- | :--- | :--- | :--- |
| **1. Target Task Gain** | Did fine-tuning beat prompting & meet SLA? | Exact match, schema validity, unit-test Pass@1, calibrated LLM-judge A/B win rate | Abort FT; fix data/method or stay on prompted API |
| **2. General Regression** | **Catastrophic forgetting** of broad reasoning | MMLU, GSM8K, HumanEval, IFEval, perplexity on general text | Mix 10–20% general replay data, lower LR, reduce epochs/rank |
| **3. Safety & Alignment** | Erosion of refusal boundaries or PII leakage | Red-team jailbreak success rate, over-refusal rate, PII extraction probes | Mix safety refusal pairs, adjust DPO $\beta$, run input/output guardrails |
| **4. Post-Quantization** | Rounding degradation from AWQ / GPTQ / FP8 | Re-run Axes 1–3 on the *exact quantized serving binary* | Keep sensitive base weights at FP8/BF16 or run QAT/AWQ calibration with domain mix |

**LLM-as-a-Judge caveat:** Strong judges (GPT-4o/Claude) correlate well for relative A/B ranking (`Model B > Model A`) when anchored with deterministic rubrics and position-swap debiasing, but exhibit verbosity/self-style bias and **cannot be trusted for uncalibrated absolute scores** without human spot-check calibration.

### 2.2 Serving Topologies: Merged Weights vs. Multi-LoRA (S-LoRA / Punica)

| Serving Option | Runtime Math | Latency & Throughput | Memory Scaling ($K$ Adapters) | Best For |
| :--- | :--- | :--- | :--- | :--- |
| **Merged Weights** (`merge_and_unload`) | $W_{\text{merged}} = W_0 + \frac{\alpha}{r}BA$ precomputed offline | **Zero adapter overhead**; full Tensor Core GEMM & FP8/AWQ kernels | $K \times \text{Size}(W_0)$ (1 deployment per model) | 1–2 ultra-high-QPS hot endpoints |
| **Multi-LoRA** (vLLM `--enable-lora` / S-LoRA) | Batched $h = X W_0 + \text{SGMV}(X, A_k, B_k)$ per request $k$ | Small (~5–15%) kernel/memory-bandwidth overhead | $1 \times \text{Size}(W_0) + K \times \text{Size}(\text{LoRA}_k)$ | Dozens to thousands of per-tenant or per-task adapters |
| **Serverless LoRA** (Together, Fireworks, Predibase) | Provider manages shared base + adapter swapping | Elastic, scales to zero | Pay per token (no idle GPU waste) | Spiky, low-to-medium QPS across many tasks |
| **Edge / Local** (GGUF `Q4_K_M` / MLX) | Merged & k-quantized mmap binary | CPU/Mac GPU local privacy | Single file on device | Offline/privacy-critical client apps |

**How Multi-LoRA Batching Works (S-LoRA / Punica):** Continuous batching packs requests targeting *different* adapters $k_1, k_2, \ldots$ into the same forward pass. All tokens share one contiguous high-utilization base GEMM $X W_0$, while the parallel low-rank correction runs via **Segmented Gather Matrix-Vector Multiplication (SGMV)**—grouping tokens by `adapter_id` so one GPU kernel processes heterogeneous adapters simultaneously without breaking batching!

### 2.3 Immutable Adapter Registry, Rollout & Cascades

A LoRA adapter is **mathematically coupled** to its exact base weights $W_0$ and chat template—upgrading from `Llama-3-8B` to `Llama-3.1-8B` invalidates every existing adapter. Every registry artifact (MLflow, W&B, Hugging Face Hub) must pin:
1. Exact base model ID + git commit/weight SHA256
2. Exact tokenizer & `chat_template` Jinja hash
3. Training dataset snapshot hash + split manifest
4. PEFT config (`r`, `alpha`, `target_modules`) & training hyperparameters
5. 3-axis eval report + latency/throughput benchmark (`TTFT`, `TPOT`)

**Release workflow:** Eval Gate $\to$ **Shadow traffic** (mirror production inputs, log outputs offline without serving) $\to$ **Canary** (5% traffic with automated metric/error-budget alarms) $\to$ **Full rollout** paired with a **teacher cascade fallback** (low-confidence or schema-failing inputs escalate to the frontier API). **Rollback** requires zero container rebuild: simply flip the request `model=` header in the AI Gateway back to `adapter-v2` (preloaded in vLLM LRU cache).

---

## 3. Worked Numerical Example

### Multi-Tenant Serving: Dedicated Merged Replicas vs. Multi-LoRA (70B Model, $K = 40$ Tenants)

Suppose a SaaS platform serves **40 enterprise customers**, each with a custom fine-tuned `Llama-3-70B-Instruct` model (`r=16`, `all-linear`, $207{,}093{,}760 \approx 207\text{M}$ params per LoRA adapter):

1. **Per-Adapter Storage & Memory:**
   $$207\text{M params} \times 2\text{ bytes (BF16)} \approx 414\text{ MB} \text{ (`395 MiB`)} = 0.414\text{ GB per adapter}$$
2. **Option A — 40 Dedicated Merged Deployments (BF16 = 140 GB base each):**
   $$\text{Total Weight VRAM} = 40 \times 140\text{ GB} = 5{,}600\text{ GB}$$
   Even leaving room for KV cache on 80 GB H100s (say 2 GPUs per replica $\to 80\text{ H100s}$), provisioning 40 isolated deployments costs **~$160–$240/hour** continuously!
3. **Option B — Multi-LoRA on Shared FP8 Base (70 GB base + dynamic LRU adapter cache):**
   $$\text{Total Weight VRAM} = 70\text{ GB (shared FP8 base)} + 40 \times 0.414\text{ GB (BF16 LoRAs)} = 86.56\text{ GB}$$
   Fits across **a single 2×80 GB H100 node** (leaving $\sim 73.4\text{ GB}$ for PagedAttention KV cache!), cutting cluster hardware by **>30×**!
4. **Compute FLOP Overhead of the LoRA Branch:**
   For $W_0 \in \mathbb{R}^{8192 \times 8192}$ and $r=16$:
   $$\frac{\text{FLOPs}_{\text{LoRA}}}{\text{FLOPs}_{\text{base}}} = \frac{r(d + k)}{d \cdot k} = \frac{16 \times 16{,}384}{8192^2} = \frac{262{,}144}{67{,}108{,}864} \approx 0.39\%$$
   FLOP overhead is $<1\%$ (real-world latency overhead is ~5–15% due to non-contiguous SGMV memory reads and kernel launches, easily absorbed by sharing batched KV prefixes and GPU saturation).

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import torch
from openai import OpenAI
from peft import PeftModel
from transformers import AutoModelForCausalLM

# 1. Production Eval Gate before promoting an adapter
def verify_promotion_gate(candidate: dict, prompted_base: dict) -> None:
    """Assert 3-axis promotion thresholds before registering adapter."""
    assert candidate["task_f1"] >= prompted_base["task_f1"] + 0.03, (
        f"Insufficient gain vs prompted baseline: {candidate['task_f1']} vs {prompted_base['task_f1']}"
    )
    assert candidate["mmlu_acc"] >= prompted_base["mmlu_acc"] - 0.02, (
        "Catastrophic forgetting detected on general MMLU benchmark (>2% drop)."
    )
    assert candidate["unsafe_compliance_rate"] <= prompted_base["unsafe_compliance_rate"] + 0.01, (
        "Safety regression detected on red-team suite."
    )
    assert candidate["quantized_task_f1"] >= candidate["task_f1"] - 0.015, (
        "Post-quantization (AWQ/FP8) degradation exceeds 1.5% tolerance."
    )


# 2. Option A: Merge LoRA into clean BF16 base for zero-overhead single-model serving
def export_merged_model(base_id: str, adapter_dir: str, out_dir: str) -> None:
    base = AutoModelForCausalLM.from_pretrained(base_id, torch_dtype=torch.bfloat16, device_map="cpu")
    peft_model = PeftModel.from_pretrained(base, adapter_dir)
    merged = peft_model.merge_and_unload()  # Computes W_0 + (alpha/r) * B @ A
    merged.save_pretrained(out_dir, safe_serialization=True)


# 3. Option B: Multi-LoRA serving via vLLM OpenAI-compatible router
# CLI launch:
# vllm serve Qwen/Qwen2.5-7B-Instruct \
#   --enable-lora --max-loras 16 --max-lora-rank 32 --max-cpu-loras 128 \
#   --lora-modules tenant-a-v3=/adapters/tenant_a_v3 tenant-b-v1=/adapters/tenant_b_v1
def route_multi_lora_request(tenant_adapter: str, messages: list[dict], fallback_client: OpenAI):
    vllm_client = OpenAI(base_url="http://vllm-router.internal:8000/v1", api_key="internal")
    resp = vllm_client.chat.completions.create(
        model=tenant_adapter,  # Selects adapter dynamically per request; instant rollback by changing name!
        messages=messages,
        temperature=0.0,
    )
    content = resp.choices[0].message.content
    # Optional cascade fallback if schema fails or confidence is low
    if not content or '"error"' in content:
        return fallback_client.chat.completions.create(model="gpt-4o", messages=messages).choices[0].message.content
    return content
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks in Production | Root Cause | Concrete Mitigation |
| :--- | :--- | :--- | :--- |
| **No prompted baseline comparison** | Team celebrates 82% accuracy after 2 weeks of GPU work | Prompting the stronger base model hit 84% on day 1 | Always freeze and score prompted base + frontier baseline on day 0 |
| **Quantization shock post-training** | BF16 adapter scores 94%, deployed AWQ/INT4 server drops to 83% | QLoRA/LoRA was tuned on unquantized activations or calibration set lacked domain distribution | Re-run full 3-axis eval on exact AWQ/FP8 serving artifact; calibrate AWQ with domain samples |
| **Chat template divergence** | Adapter loops endlessly or ignores system role on vLLM | Trained with custom Jinja template; vLLM loaded default base template | Save exact `tokenizer_config.json` & `chat_template` alongside adapter and verify rendered prompt string |
| **Multi-LoRA rank/CPU thrashing** | P99 latency spikes $5\times$ under burst traffic | `--max-loras` GPU cache smaller than active concurrent tenant count, causing constant CPU$\leftrightarrow$GPU PCIe swaps | Size `--max-loras` above concurrent active working set + configure sticky tenant routing at gateway |
| **Orphaned adapters after base upgrade** | Provider deprecates base model or team upgrades `v1 -> v2` | LoRA $\Delta W$ is specific to old $W_0$ coordinate system and breaks on new base | Retain dataset pipelines + eval gates so retraining on `v2` takes one automated CI pipeline |
| **Ignoring safety regression** | Customer prompt jailbreaks fine-tuned model easily | Fine-tuning eroded refusal priors | Enforce red-team CI block + runtime guardrail classifier before/after model output |

**What breaks first at scale:** **Cache thrashing and missing rollback observability.** When serving 200 tenants on 16 GPU LoRA slots (`--max-loras 16`), random load-balancing across 4 replicas causes constant adapter eviction and PCIe reloads—use **adapter-aware consistent hashing** at the API gateway so requests for `tenant-42` hit the replica already caching `tenant-42` in HBM!

---

## 6. Interview Angles

### Q1 (Easy): When should you merge a LoRA adapter into the base weights (`merge_and_unload`) vs. serve adapters dynamically via Multi-LoRA?
**Answer:**
- **Merge weights** when serving **1–2 hot, high-QPS tasks** on dedicated GPUs: folding $W_0 + \frac{\alpha}{r}BA$ eliminates SGMV kernel overhead, unlocks maximum Tensor Core throughput and native FP8/AWQ quantized kernels, and simplifies deployment to a single artifact.
- **Serve via Multi-LoRA (vLLM / S-LoRA)** when supporting **many per-tenant, per-language, or per-task adapters** sharing one base model: storing one base weight matrix in HBM plus dozens of ~100–400 MB LoRA adapters cuts GPU memory by orders of magnitude and enables zero-downtime hot-swapping and instant rollback per tenant.

**Cross-questions to expect:**
- *If you trained a QLoRA adapter on a 4-bit NF4 base, can you just merge it directly into the 4-bit weights?* -> No—merging directly into 4-bit induces rounding loss. Reload the full BF16 base, merge in high precision (`merge_and_unload()`), and *then* run AWQ/FP8 post-training quantization if needed (or serve unmerged BF16 LoRA over an AWQ quantized base while verifying accuracy).
- *What condition must hold for Multi-LoRA serving across tenants?* -> Every adapter in the pool must share the exact same base model checkpoint (`W_0`) and maximum rank (`--max-lora-rank`).

**Trap:** Running separate vLLM replicas per fine-tuned customer adapter when all customers share one base model and traffic per tenant is sporadic.

---

### Q2 (Medium): Why is evaluating a fine-tuned model solely on its target-task validation set dangerously insufficient before deploying? What three eval suites and baseline checks do you require?
**Answer:** Target-task evals miss collateral damage caused by shifting model weights. Every fine-tune must clear a **3-axis gate** compared against a **prompted base & frontier baseline**:
1. **Target task suite:** Proves the fine-tune genuinely beats zero/few-shot prompting + constrained decoding on latency, cost, and accuracy.
2. **General capability regression suite (MMLU, GSM8K, HumanEval, IFEval):** Catches catastrophic forgetting where narrow JSON or domain tuning silently ruins math, coding, or instruction-following.
3. **Safety & red-team suite:** Catches alignment erosion (since even benign SFT can degrade refusal boundaries) and tests PII leakage.
Additionally, if the serving stack uses **AWQ/GPTQ/FP8 quantization**, all three axes must be re-run on the quantized serving binary before rollout.

**Cross-questions to expect:**
- *How do you keep LLM-as-a-judge reliable when grading open-ended fine-tune outputs?* -> Use explicit structured rubrics, swap response positions (`A vs B` and `B vs A`) to cancel position bias, and calibrate correlation against a human-labeled golden sample rather than trusting raw absolute scores.
- *What is the operational difference between shadow mode and canary rollout?* -> Shadow mirrors live traffic to the new adapter offline for drift/error-rate auditing without user risk; canary serves real responses to a small slice (e.g., 5%) with automated SLA/fallback circuit breakers.

**Trap:** Approving deployment because training/val loss went down or because target F1 improved 2% while general reasoning dropped 10% and safety refusals failed.

---

### Q3 (Hard): Design a multi-tenant fine-tuning serving architecture for 200 enterprise customers on Llama-3-70B, addressing memory sizing, batching latency, gateway routing, canary rollouts, and instant rollback.
**Answer:**
1. **Memory & Serving Engine:** Load a single shared **FP8 (70 GB)** or BF16 (140 GB across 2–4× 80 GB H100s via Tensor Parallelism) base in **vLLM with `--enable-lora`**. Each `r=16` `all-linear` adapter (~207M params) takes ~414 MB (~82.8 GB total for all 200 adapters), so keep active hot adapters (`--max-loras 32`) in GPU HBM and warm adapters (`--max-cpu-loras 200`) pinned in host RAM, backed by object storage.
2. **Batching & Gateway Routing:** vLLM executes one shared base GEMM across mixed-tenant continuous batches and computes per-request LoRA offsets via **SGMV kernels**. To prevent GPU/CPU adapter thrashing at the gateway, route requests using **adapter-aware consistent hashing** (with prefix-cache affinity for shared tenant system prompts).
3. **Registry, Rollouts & Rollback:** Pin every adapter to `(base_sha, tokenizer_hash, data_hash, eval_report)` in an immutable registry. Roll out new customer versions `v(n+1)` via **eval gate $\to$ shadow scoring $\to$ 5% canary**, with an **escalation cascade** to a frontier API when confidence/schema validation fails. If production error rate or latency spikes, **rollback is a single gateway routing config flip** (`tenant_42_v4 -> tenant_42_v3`) taking milliseconds with zero pod restarts.

**Cross-questions to expect:**
- *What happens when you upgrade the cluster base model from Llama-3.1-70B to Llama-3.3-70B?* -> Existing LoRAs are incompatible with the new base weights; run dual blue/green pools during migration while automated CI pipelines re-train and re-gate each tenant's dataset on the new base.
- *How do you handle a single whale tenant generating 70% of cluster QPS?* -> Graduate that tenant out of Multi-LoRA onto a dedicated **merged + FP8-quantized** replica pool so they get zero SGMV overhead and isolate tail latency from noisy neighbors.

**Trap:** Using pure round-robin load balancing across replicas for Multi-LoRA—causing every replica to constantly evict and reload adapters over PCIe.

---

## 7. Takeaways & Connections

- **Gate every model on 4 checks:** Target gain vs prompted baseline, general capability retention, red-team safety, and post-quantization parity.
- **Serving matches cardinality:** Merge weights for 1–2 hot models (zero overhead); use Multi-LoRA + adapter-aware consistent routing for dozens/hundreds of adapters.
- **Treat adapters as immutable versioned artifacts:** Pin base SHA, template, and data hashes, deploy via shadow/canary + teacher fallback, and roll back via gateway config.

**Connected Modules:**
- Previous: [Knowledge Distillation & Model Merging](05-knowledge-distillation-and-model-merging.md).
- Inference & LLMOps: [Speculative Decoding, Disaggregated P/D & Multi-LoRA](../12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md), [Quantization & Model Compression](../12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md), [CI/CD, Rollouts & Prompt Lifecycle](../13-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md).
- Evaluation: [Eval-Driven Development](../14-evaluation-and-error-analysis/01-eval-driven-development.md), [LLM-as-a-Judge & Calibration](../14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md).
