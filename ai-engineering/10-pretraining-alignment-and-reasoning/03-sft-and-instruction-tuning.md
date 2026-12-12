---
module: "10 — Pretraining, Alignment & Reasoning"
topic: "SFT & Instruction Tuning"
subtopic: "Chat Templates, Completion-Only Masking, LIMA & Tool/Refusal Formatting"
prerequisites:
  - "10-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md"
  - "10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md"
difficulty: intermediate
tags:
  - sft
  - instruction-tuning
  - chat-template
  - loss-masking
  - lima
  - tool-calling
status: unread
---

# SFT & Instruction Tuning

```mermaid
flowchart LR
    BASE["Base Pretrained Model<br/>(Document Completer)"] --> DATA["Curated Conversations<br/>(System, User, Assistant, Tools)"]
    DATA --> TMPL["Apply Model Chat Template<br/>(Special Role & EOT Tokens)"]
    TMPL --> MASK["Completion-Only Loss Mask<br/>(labels = -100 on System/User/Tool Outputs)"]
    MASK --> TRAIN["Low-LR Cross-Entropy SFT<br/>(lr ~1e-5 full / ~2e-4 LoRA, 1-3 epochs)"]
    TRAIN --> EVAL["Evaluate Format, Tool Schema,<br/>Refusals & General Retention"]
```

## 1. The Problem & Intuition

A freshly pretrained base model does not know it is an AI assistant. Ask a base model `"What is the capital of France?"` and it may continue with `"What is the capital of Germany? Answer all 10 quiz questions below..."` because multiple-choice exams and web forums look statistically plausible in raw pretraining corpora. Pretraining instills vast world knowledge, coding fluency, and reasoning latent structure, but **it provides no boundary between user intent and assistant response**.

**The core insight (Superficial Alignment Hypothesis):** You do not need millions of demonstrations to teach a base model new encyclopedic facts during SFT. Instead, **Supervised Fine-Tuning (SFT) teaches format, interaction boundaries, tool-use syntax, and style**—activating and routing capabilities the model already acquired during pretraining. Because you are shaping behavior rather than rewriting knowledge, **data quality and formatting consistency dominate raw dataset size**, and you must mask training loss so the model only learns to predict assistant turns, never user prompts or environment tool outputs.

---

## 2. First-Principles Mechanics & Math

### 2.1 Completion-Only Loss Masking

A multi-turn training conversation serialized via a chat template produces a single token sequence $x = (x_1, \ldots, x_T)$ spanning system instructions, user queries, assistant replies, tool calls, and tool environment outputs. Let $m_t \in \{0, 1\}$ denote whether token $x_t$ was authored by the **assistant** ($m_t = 1$) vs system/user/tool-environment ($m_t = 0$).

In PyTorch/Hugging Face convention, masked positions are assigned `labels[t] = -100` (which `F.cross_entropy(..., ignore_index=-100)` omits from both loss and gradients):

$$\mathcal{L}_{\text{SFT}}(\theta) = -\frac{\sum_{t=1}^{T-1} m_{t+1} \log P_\theta(x_{t+1} \mid x_1, \ldots, x_t)}{\max\!\Big(1,\, \sum_{t=1}^{T-1} m_{t+1}\Big)}$$

**Why masking prompts is critical:**
1. **Signal dilution:** In RAG, agentic, or system-prompted conversations, the system prompt + retrieved context + user message often occupy 80–95% of sequence tokens. Unmasked loss spends 90% of gradient norm fitting user/context prose rather than the assistant's target output.
2. **Preventing role hallucination:** Training on tool observation tokens (`role="tool"`) teaches the model to hallucinate tool outputs instead of emitting a `<tool_call>` and stopping for the external runtime!
3. **Gradient normalization nuance (token-level vs sample-level):** Dividing by total valid assistant tokens in a microbatch prevents artificially over-weighting 5-token `"Sure!"` turns relative to 500-token coding answers when accumulating gradients.

### 2.2 Chat Templates & Control Tokens

Every model family reserves specific special vocabulary IDs during pretraining/SFT to delimit roles and end-of-turn signals:

- **Llama 3 format:** `<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n...<|eot_id|><|start_header_id|>user<|end_header_id|>\n\n...<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n...<|eot_id|>`
- **ChatML (Qwen / many open models):** `<|im_start|>system\n...<|im_end|>\n<|im_start|>user\n...<|im_end|>\n<|im_start|>assistant\n...<|im_end|>`

**Critical detail:** The assistant's closing delimiter (`<|eot_id|>` or `<|im_end|>`) **must have $m_t = 1$ (unmasked)** so the model receives gradient signal to stop generating at the end of its turn. Training and inference (`vLLM` / `SGLang`) must apply the exact same `tokenizer.apply_chat_template(...)` Jinja template, including whitespace and newlines.

### 2.3 LIMA: Quality Over Quantity

Zhou et al. (*LIMA: Less Is More for Alignment*, 2023) fine-tuned a 65B LLaMA base model on just **1,000 carefully curated, diverse, high-quality** instruction-response pairs (750 StackExchange/wikiHow/Pushshift + 250 manually written) and achieved win rates rivaling far larger RLHF/synthetic runs.

**Why LIMA works—and where it stops:**
- **Format & tone learn fast:** Consistent structure, clear reasoning exposition, and stylistic polish converge within $1{,}000\text{--}10{,}000$ clean examples at $1\text{--}3$ epochs.
- **Where LIMA isn't enough:** Complex multi-step math/coding, domain-specific tool schemas across 50 APIs, or safety refusal calibration against adversarial jailbreaks cannot rely on 1,000 general examples—those require $10\text{k}\text{--}100\text{k}+$ targeted examples plus preference/RL post-training.
- **Hyperparameters vs Pretraining:** SFT uses **10–15× lower learning rates** than pretraining ($\sim 1\text{--}2 \times 10^{-5}$ for full FT; $1\text{--}2 \times 10^{-4}$ for LoRA) with cosine decay, 3–5% warmup, and only $1\text{--}3$ epochs to avoid overfitting and catastrophic forgetting.

### 2.4 Tool-Call & Refusal Formatting

- **Tool calling:** System prompt declares JSON schemas (`tools`); when a tool is needed, the assistant turn emits a structured tool-call envelope (e.g., `<tool_call>{"name": "...", "arguments": {...}}</tool_call>`) followed immediately by `<|eot_id|>` ($m_t = 1$). The environment executes the tool and appends a `<|start_header_id|>tool<|end_header_id|>...<|eot_id|>` turn (**masked with `labels=-100`**!). Finally, the assistant generates the grounded final answer ($m_t = 1$).
- **Epistemic & safety refusals:** If your SFT dataset contains zero `"I cannot verify that from the provided documents"` or safe refusal examples, the model learns that *every* prompt demands a confident answer—directly inducing hallucination and unsafe compliance. Include calibrated unanswerable and refusal slices (typically 3–10% of the mix).

---

## 3. Worked Numerical Example

Consider a simplified 10-token conversation formatted with ChatML-style tags:

| Pos $t$ | Token $x_t$ | Author Role | Mask $m_t$ | `labels` | Model Prob $P_\theta(x_t \mid x_{<t})$ | $-\log P_\theta$ (nats) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 0 | `<\|im_start\|>` | system | 0 | `-100` | — | ignored |
| 1 | `system` | system | 0 | `-100` | 0.20 | ignored |
| 2 | `Be brief.` | system | 0 | `-100` | 0.05 | ignored |
| 3 | `<\|im_end\|>` | system | 0 | `-100` | 0.50 | ignored |
| 4 | `<\|im_start\|>user` | user | 0 | `-100` | 0.40 | ignored |
| 5 | `2+2?` | user | 0 | `-100` | 0.02 | ignored |
| 6 | `<\|im_end\|>` | user | 0 | `-100` | 0.60 | ignored |
| 7 | `<\|im_start\|>assistant` | header | 0 | `-100` | 0.80 | ignored |
| 8 | `4` | **assistant** | **1** | `id("4")` | **0.50** | $-\ln(0.50) = 0.693$ |
| 9 | `<\|im_end\|>` | **assistant** | **1** | `id("<\|im_end\|>")` | **0.25** | $-\ln(0.25) = 1.386$ |

- **Completion-only masked SFT loss (correct):**
  $$\mathcal{L}_{\text{masked}} = \frac{0.693 + 1.386}{2} = 1.040\text{ nats}$$
  100% of gradient backpropagates exclusively from predicting `"4"` and stopping (`<|im_end|>`).
- **Unmasked LM loss (buggy):**
  Summing all 9 shifted predictions (`positions 1..9`):
  $$\mathcal{L}_{\text{unmasked}} = \frac{1.609 + 2.996 + 0.693 + 0.916 + 3.912 + 0.511 + 0.223 + 0.693 + 1.386}{9} = 1.438\text{ nats}$$
  Notice that $-\ln(0.02) = 3.912$ on the user's question `"2+2?"` dominates the gradient ($30\%$ of total loss!)—pushing weights to model arbitrary user prompts instead of concise answers.

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import SFTConfig, SFTTrainer


def build_completion_masked_sample(
    messages: list[dict], tokenizer: AutoTokenizer
) -> dict[str, list[int]]:
    """Tokenize multi-turn chat and set labels=-100 on all non-assistant tokens."""
    # Requires a chat template supporting {% generation %} blocks, or manual turn slicing
    full_ids = tokenizer.apply_chat_template(
        messages, tokenize=True, add_generation_prompt=False
    )
    labels = [-100] * len(full_ids)

    # Robust turn-by-turn prefix slicing works on ANY tokenizer chat template
    for idx, msg in enumerate(messages):
        if msg["role"] != "assistant":
            continue
        prefix_with_header = tokenizer.apply_chat_template(
            messages[:idx], tokenize=True, add_generation_prompt=True
        )
        prefix_with_turn = tokenizer.apply_chat_template(
            messages[: idx + 1], tokenize=True, add_generation_prompt=False
        )
        start = len(prefix_with_header)
        end = len(prefix_with_turn)
        # Unmask assistant body AND its closing <|eot_id|> / <|im_end|> stop token
        labels[start:end] = full_ids[start:end]

    return {"input_ids": full_ids, "attention_mask": [1] * len(full_ids), "labels": labels}


# Modern TRL production setup (trl >= 0.15):
# - Use assistant_only_loss=True for conversational `messages` datasets (requires `{% generation %}` in chat_template).
# - Use completion_only_loss=True for prompt-completion (`{"prompt": ..., "completion": ...}`) datasets.
def train_sft(model_id: str, train_dataset, eval_dataset):
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(model_id, torch_dtype=torch.bfloat16)

    args = SFTConfig(
        output_dir="./sft-ckpt",
        max_length=4096,
        per_device_train_batch_size=4,
        gradient_accumulation_steps=8,
        learning_rate=2e-5,               # ~15x lower than pretraining
        num_train_epochs=2,
        lr_scheduler_type="cosine",
        warmup_ratio=0.03,
        bf16=True,
        packing=True,                     # Packs sequences safely using FlashAttention varlen
        assistant_only_loss=True,         # Masks system/user/tool turns on conversational `messages` format
        eval_strategy="steps",
        eval_steps=200,
    )
    trainer = SFTTrainer(
        model=model, args=args, train_dataset=train_dataset,
        eval_dataset=eval_dataset, processing_class=tokenizer,
    )
    trainer.train()
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Goes Wrong | Observable Symptom in Eval / Prod | Fix |
| :--- | :--- | :--- | :--- |
| **Chat template mismatch** | Trained with ChatML (`<\|im_end\|>`), served with Llama-3 template (or missing trailing newline) | Infinite rambling after answers; ignores system instructions | Pin `tokenizer_config.json`; test exact rendered prompt string at train and serve time |
| **Masked `<\|eot_id\|>` / `<\|im_end\|>`** | End-of-turn token accidentally receives `labels=-100` | Model produces great answers and immediately hallucinates a fake `user:` follow-up turn | Verify `labels[end - 1] != -100` on every formatted example via unit test |
| **Unmasked `tool` role turns** | SFT computes loss on simulated tool responses | Model emits `<tool_call>` then immediately invents fake JSON tool results instead of stopping | Strictly set `labels=-100` on all `system`, `user`, and `tool` observation spans |
| **Packing without attention boundary reset** | Concatenating SFT examples end-to-end without `cu_seqlens` | Cross-conversation context bleeding; style/topic drift | Enable `packing=True` only with FlashAttention-2/SDPA `position_ids` isolation |
| **Too many epochs (>3–5) on narrow SFT** | Weights overfit small phrasing quirks | Train loss nears 0; general reasoning (MMLU/GSM8K) plunges (**catastrophic forgetting**) | Cap at 1–3 epochs, lower LR, mix 10–20% diverse general/math replay data |
| **Zero refusal / "I don't know" samples** | Every training answer solves the request | Model fabricates answers smoothly when RAG context lacks info | Include explicit unanswerable/abstention and safety-refusal traces |

**Tradeoff — Full SFT vs LoRA SFT:** Full SFT updates 100% of weights and excels when introducing heavy new behavior or multi-domain tool ecosystems ($>50\text{k}$ examples), whereas LoRA (`r=16–64`) trains 10× higher LR on ~1% of weights, dramatically reducing catastrophic forgetting and VRAM for $<50\text{k}$ examples.

---

## 6. Interview Angles

### Q1 (Easy): What is the Superficial Alignment Hypothesis (LIMA), and why does SFT mask loss on prompt tokens?
**Answer:** The Superficial Alignment Hypothesis (Zhou et al., 2023) states that almost all knowledge and reasoning capabilities are learned during pretraining; SFT merely teaches the model *style, format, and when to deploy* that knowledge—which is why 1,000 diverse, impeccably written examples can rival 50,000 noisy synthetic ones. Masking prompt tokens (`labels = -100`) ensures cross-entropy gradients only update weights to generate the assistant's completion (and stop token), preventing long system prompts or user queries from dominating gradient updates and teaching the model to imitate user prose.

**Cross-questions to expect:**
- *Can SFT teach a 7B model completely novel factual domains like obscure internal APIs or medical coding?* -> Partially, at the risk of hallucination. If you teach factual answers via SFT that aren't in pretraining or context, the model learns to confabulate plausible answers; dynamic or private facts belong in RAG or continued pretraining first.
- *What happens if the assistant's closing `<|eot_id|>` token is accidentally masked?* -> The model never receives gradient reinforcement to emit the stop token, causing it to hallucinate new `user:` and `assistant:` turns until hitting `max_tokens`.

**Trap:** Claiming LIMA proves "1,000 examples is all you ever need for production." LIMA tested general open-ended chat on a 65B model; narrow complex coding, multi-turn tool calling, and calibrated safety still require 10k–100k+ targeted traces plus preference/RL tuning.

---

### Q2 (Medium): In multi-turn tool-use SFT, a single trajectory alternates `system -> user -> assistant (tool_call) -> tool (output) -> assistant (final)`. How do you construct the `labels` tensor, and what breaks if you get it wrong?
**Answer:** Every `system`, `user`, and `tool` observation turn—including the assistant header prompt immediately preceding each assistant reply—must be masked with `labels = -100`. Only the tokens generated *by the assistant* (both the structured `tool_call` + its `<|eot_id|>` stop token, and the final grounded response + its `<|eot_id|>`) are unmasked.

If you accidentally leave the `tool` output unmasked, the model optimizes to predict environment outputs itself—leading it in production to emit a `<tool_call>` and keep generating hallucinated database results rather than yielding control to the orchestrator. Conversely, if you use naive regex matching (`response_template="<|start_header_id|>assistant"`) without checking `role`, you must verify your collator handles *multiple* assistant turns per sequence properly rather than masking everything up to the *last* assistant turn.

**Cross-questions to expect:**
- *Why do some SFT collators fail silently when packing sequences?* -> If a trainer slices off a single `response_template` or doesn't pass `position_ids` / `cu_seqlens` per document, sequences bleed across boundaries or truncate assistant headers, causing entire batches to contain only `-100` (`loss = NaN`!).
- *Should tool schemas be repeated in every SFT training row?* -> Yes, vary tool ordering and include distractor tools that shouldn't be called, otherwise the model overfits to blindly calling the single listed tool.

**Trap:** Relying on default unmasked causal-LM training for chat datasets; on 2,000-token RAG/tool contexts with 50-token answers, >97% of the cross-entropy signal would train on the context rather than the answer.

---

### Q3 (Hard): Why can SFT degrade benchmark accuracy ("alignment tax" / catastrophic forgetting) OR weaken safety guardrails, and how do you diagnose and prevent both?
**Answer:** SFT updates model weights using narrow task demonstrations at cross-entropy. Two mechanisms cause regressions:
1. **Catastrophic forgetting:** Narrow domain formatting or high learning rates shift attention/MLP subspaces away from general reasoning priors. Furthermore, SFT cannot penalize *negative* behaviors (plausible-but-wrong responses) directly—it only imitates positives.
2. **Safety erosion (Qi et al., 2023):** Even benign SFT (e.g., helpful instruction following or JSON extraction) shifts weights slightly away from the safety-refusal direction learned during prior alignment, raising jailbreak success rates dramatically if the model learns unconditional compliance.

**Prevention:** Keep LR low ($1\text{--}2 \times 10^{-5}$ full; LoRA with bounded rank), train only 1–3 epochs with early stopping on held-out evals (not just val loss), mix 10–20% diverse general capability + safety-refusal replay examples into the SFT batch, and gate promotion on *three* suites: target task, general benchmarks (MMLU/GSM8K), and red-team safety checks.

**Cross-questions to expect:**
- *How can validation loss decrease while real task quality gets worse?* -> The model overfits phrasing/formatting conventions of the validation split while memorizing surface patterns and losing out-of-distribution generalization.
- *Why isn't SFT alone sufficient for alignment?* -> Cross-entropy treats every token equally and has no contrastive signal telling the model why response A is better/safer than fluent response B; that requires preference tuning (DPO/PPO) or RLVR.

**Trap:** Judging an SFT checkpoint solely by `eval_loss` or target-task exact match; regressions in general reasoning and safety are invisible unless explicitly tested.

---

## 7. Takeaways & Connections

- **SFT unlocks latent pretraining capability:** It shapes assistant boundaries, structured tool calls, and refusal habits; it is the wrong mechanism for injecting fast-changing facts.
- **Masking & templating are #1 bug sources:** Always set `labels=-100` on `system`, `user`, and `tool` turns while keeping assistant turns + stop tokens (`<|eot_id|>`, `<|im_end|>`) unmasked, and enforce template parity with inference engines.
- **Anchor general & safety distributions:** Low LR, 1–3 epochs, and mixing general/refusal replay data prevent catastrophic forgetting and compliance drift.

**Connected Modules:**
- Previous: [Scaling Laws & Training Stability](02-scaling-laws-and-training-stability.md).
- Next: [Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)](04-preference-tuning-rlhf-dpo-and-variants.md).
- Tool Calling & Data: [Function Calling & Execute-Respond Loop](../06-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md), [Fine-Tuning Data Engineering & Synthetic Data](../11-fine-tuning-and-adaptation/02-fine-tuning-data-engineering-and-synthetic-data.md), [LoRA, QLoRA & PEFT Mechanics](../11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md).
