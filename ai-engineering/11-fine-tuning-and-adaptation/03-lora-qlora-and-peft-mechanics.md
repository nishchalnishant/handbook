---
module: "11 — Fine-Tuning & Adaptation"
topic: "LoRA, QLoRA & PEFT Mechanics"
subtopic: "Memory Math, Low-Rank Updates, NF4 + Double Quantization, DoRA, Liger-Kernel, Packing & MoE LoRA"
prerequisites:
  - "10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md"
  - "10-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md"
difficulty: intermediate
tags:
  - lora
  - qlora
  - peft
  - nf4
  - dora
  - rslora
  - lora-plus
  - unsloth
status: unread
---

# LoRA, QLoRA & PEFT Mechanics

```mermaid
flowchart LR
    X["Input Activation x<br/>(Batch x Seq x k)"] --> BASE["Frozen Base Weight W_0<br/>(BF16 or 4-bit NF4 + Double Quant)"]
    X --> A["Trainable Matrix A (r x k)<br/>(Kaiming / Gaussian Init)"]
    A --> B["Trainable Matrix B (d x r)<br/>(Zero Init -> Delta W = 0 at t=0)"]
    B -->|"Scale by alpha/r<br/>(or alpha/sqrt(r) in rsLoRA)"| ADD(("+"))
    BASE --> ADD
    ADD --> OUT["Output h = W_0 x + (alpha/r) B A x<br/>(Mergeable for Zero Latency)"]
```

## 1. The Problem & Intuition

Full fine-tuning updates every weight in a pretrained model. With mixed-precision BF16 training and FP32 AdamW optimizer states, updating every parameter demands roughly **16 bytes per parameter before activations**—translating to ~112–130 GB just to load state for an 8B model, and **1.12 TB** for a 70B model (requiring multi-node 8×80GB H100 clusters). Furthermore, each full fine-tune outputs a separate multi-gigabyte model checkpoint that must be deployed independently.

**The core insight (Low Intrinsic Dimensionality):** Aghajanyan et al. and Hu et al. (*LoRA*, 2021) showed that fine-tuning weight updates $\Delta W = W_{\text{ft}} - W_0$ occupy a tiny low-rank subspace relative to the full $d \times k$ parameter space. By freezing $W_0$ and learning only a factored low-rank residual $\Delta W = \frac{\alpha}{r} B A$ ($r \ll \min(d, k)$), **LoRA matches full fine-tuning on most behavioral/task adaptations while training $<1\%$ of parameters**, cutting optimizer VRAM by $10\text{--}100\times$, preventing catastrophic forgetting, and producing ~50 MB adapters that merge into $W_0$ with zero inference overhead. **QLoRA** takes this further by storing frozen $W_0$ in 4-bit NormalFloat (`NF4`), squeezing 70B fine-tuning onto a single 80 GB GPU!

---

## 2. First-Principles Mechanics & Math

### 2.1 Memory Budget: Full FT (~16 Bytes/Param) vs. LoRA vs. QLoRA

For $N$ total model parameters trained with mixed-precision BF16 compute + FP32 AdamW:
- **Weights (BF16):** $2\text{ bytes/param}$
- **Gradients (BF16):** $2\text{ bytes/param}$
- **Optimizer States (FP32):** $4\text{B master weight} + 4\text{B } m_t + 4\text{B } v_t = 12\text{ bytes/param}$
- **Total static state (before activations):** **$16\text{ bytes/param}$**.

*(Note: activations add $O(B \cdot T \cdot L \cdot d)$ memory; gradient checkpointing cuts activation memory by $\sim 10\times$ at the cost of $\sim 33\%$ extra forward recompute FLOPs.)*

Under **LoRA**, only $N_{\text{lora}} \ll N$ adapter parameters require FP32 optimizer states and gradients ($16 N_{\text{lora}}$ bytes), while $W_0$ takes only $2N$ bytes (BF16) or $\sim 0.52N$ bytes (QLoRA NF4).

### 2.2 LoRA Parameterization, Initialization & Merging

For any linear projection $W_0 \in \mathbb{R}^{d \times k}$, LoRA modifies the forward pass to:

$$h = W_0 x + \frac{\alpha}{r} B A x, \qquad B \in \mathbb{R}^{d \times r}, \quad A \in \mathbb{R}^{r \times k}, \quad r \ll \min(d, k)$$

- **Trainable parameters per layer:** drops from $d \cdot k$ to $r(d + k)$.
- **Initialization:** $A \sim \mathcal{N}(0, \sigma^2)$ (or Kaiming uniform) and **$B = 0$**, guaranteeing $\Delta W = \frac{\alpha}{r} B A = 0$ at step $0$ so training begins smoothly from the exact pretrained function.
- **Scaling factor $\frac{\alpha}{r}$:** Controls the effective learning rate / perturbation magnitude of the adapter independent of rank $r$ (conventionally $\alpha = r$ or $\alpha = 2r$).
- **Zero-overhead inference merge:** After training, $W_{\text{merged}} = W_0 + \frac{\alpha}{r} B A$ folds the adapter back into $W_0$ mathematically by linearity—zero extra FLOPs or latency at serving time.

### 2.3 QLoRA Internals: NF4, Double Quantization & Paged Optimizers

Dettmers et al. (*QLoRA*, 2023) pack a 16-bit frozen model into 4 bits without hurting downstream fine-tuning quality via three mechanisms:

1. **4-bit NormalFloat (NF4):** Pretrained neural network weights within each block follow roughly zero-mean normal distributions $\mathcal{N}(0, \sigma^2)$. Uniform INT4 spacing wastes quantization bins on sparse outer tails. NF4 places all $2^4 = 16$ quantization levels at **equal-probability quantiles of $\mathcal{N}(0, 1)$** (with exact zero included):
   $$q_i = \frac{1}{2}\left(Q_X\!\left(\frac{i}{2^k + 1}\right) + Q_X\!\left(\frac{i+1}{2^k + 1}\right)\right)$$
   Weights are normalized per block of size $B_1 = 64$ via absmax scale $c_1 = \max(|w_{\text{block}}|)$, stored in 4-bit indices, and dequantized on-the-fly to BF16 solely inside matmul kernels.
2. **Double Quantization (DQ):** Storing one FP32 scale $c_1$ per 64 weights costs $\frac{32}{64} = 0.5\text{ bits/param}$. DQ quantizes those FP32 scales into FP8 using a second-stage block size $B_2 = 256$, reducing metadata overhead to:
   $$\frac{8}{64} + \frac{32}{64 \times 256} = 0.125 + 0.00195 \approx 0.127\text{ bits/param}$$
   Saving **0.373 bits/param** ($\sim 3.2\text{ GB}$ on a 70B model!).
3. **Paged Optimizers:** Uses NVIDIA Unified Memory to automatically page LoRA Adam states between GPU HBM and CPU host RAM during sudden activation spikes on long sequences, preventing OOM crashes.

### 2.4 Target Modules, Rank Selection & PEFT Variants

- **Target Modules:** Early papers adapted only `q_proj, v_proj`. Empirical scaling (QLoRA paper) proved that targeting **`all-linear`** projections (`q_proj, k_proj, v_proj, o_proj` + MLP `gate_proj, up_proj, down_proj`) consistently outperforms attention-only adapters even when total trainable parameter count is matched!
- **Rank Selection ($r$):** $r = 8\text{--}16$ handles style, extraction, and schema compliance; $r = 32\text{--}64$ suits complex multi-task reasoning or domain adaptation; $r = 128\text{--}256$ approaches full FT expressiveness (watch diminishing returns & overfitting).

| PEFT Variant | Mathematical Mechanism | Why It Improves on Standard LoRA |
| :--- | :--- | :--- |
| **DoRA** (Weight-Decomposed) | $W' = m \cdot \frac{W_0 + BA}{\|W_0 + BA\|_c}$ ($m \in \mathbb{R}^{1 \times k}$ trainable column norms) | Decouples weight *magnitude* from *direction* like full FT; boosts quality at same rank $r$ (small mergeable cost at train time) |
| **rsLoRA** (Rank-Stabilized) | Uses scale $\frac{\alpha}{\sqrt{r}}$ instead of $\frac{\alpha}{r}$ | Standard $\alpha/r$ shrinks gradients too aggressively at high ranks ($r \ge 64$); $\alpha/\sqrt{r}$ keeps gradient norm rank-invariant |
| **LoRA+** | Sets learning rate $\eta_B = \lambda \eta_A$ ($\lambda \approx 16$) | Fixes asymmetry ($B=0$ at start vs random $A$), yielding up to $2\times$ faster convergence |
| **Prefix / Prompt Tuning** | Prepends trainable virtual KV/embedding tokens $P \in \mathbb{R}^{l \times d}$ | Extremely tiny parameter count (0.003–0.1%), but consumes context length and underperforms LoRA past ~1K rows |
| **$\text{(IA)}^3$** | Learns elementwise scaling vectors $l_k \odot K, l_v \odot V, l_{\text{ff}} \odot \text{FFN}$ | Very few params ($<0.01\%$); good for tiny few-shot sets, weak for major adaptation |

### 2.5 Throughput & Scale: Liger-Kernel, Sequence Packing & MoE LoRA

- **Liger-Kernel (`apply_liger_kernel_to_llama()`):** Standard Hugging Face forward passes materialize an intermediate `[B * T, V]` float/BF16 logit tensor before cross-entropy—on a `128k`–`151k` vocabulary (`Llama-3` / `Qwen-2.5`), a single `4096`-token batch wastes gigabytes of VRAM on logits alone. Calling `apply_liger_kernel_to_llama()` (or setting `use_liger_kernel=True` in `SFTConfig`) patches RMSNorm, RoPE, SwiGLU, and `FusedLinearCrossEntropyLoss` with chunked Triton kernels, avoiding full logit materialization, cutting activation VRAM by **40–60%**, and boosting throughput ~20% with exact numerical parity.
- **Sequence Packing (`packing=True`):** Real SFT datasets have skewed lengths (150-token chats padded to `4096` waste >90% of compute). Enabling `packing=True` alongside `attn_implementation="flash_attention_2"` concatenates multiple examples into one sequence while passing `position_ids` / `cu_seqlens` resets so distinct examples never cross-attend.
- **MoE LoRA:** On sparse Mixture-of-Experts models (Mixtral, Qwen-MoE, DeepSeek-MoE), `target_modules="all-linear"` attaches adapters to every routed expert FFN (`gate/up/down_proj` across $8\text{–}64+$ experts), inflating adapter size by $\sim E\times$ while each individual expert receives only `top_k / E` of batch tokens. Keep the router gate frozen (unless explicitly adapting routing) and compare adapting attention + shared experts vs all routed experts depending on adapter budget.

---

## 3. Worked Numerical Example

### Llama-3 8B Parameter Count & 70B VRAM Comparison

1. **Per-Layer LoRA Parameter Reduction (Llama-3 8B, $L = 32$ layers, $d_{\text{model}} = 4096$, $d_{\text{kv}} = 1024$ GQA, $d_{\text{ff}} = 14336$, $r = 16$):**
   - $W_q, W_o$ ($4096 \times 4096$ each): full $= 16{,}777{,}216$; LoRA $= 16 \times (4096 + 4096) = 131{,}072$ ($0.78\%$).
   - $W_k, W_v$ ($1024 \times 4096$ each): full $= 4{,}194{,}304$; LoRA $= 16 \times (1024 + 4096) = 81{,}920$ ($1.95\%$).
   - $W_{\text{gate}}, W_{\text{up}}, W_{\text{down}}$ ($14336 \times 4096$ each): full $= 58{,}720{,}256$; LoRA $= 16 \times (14336 + 4096) = 294{,}912$ ($0.50\%$).
   - **Per layer trainable:** $2(131{,}072) + 2(81{,}920) + 3(294{,}912) = 1{,}310{,}720$ params.
   - **All 32 layers:** $32 \times 1{,}310{,}720 = 41{,}943{,}040$ ($\sim 41.94\text{M}$) trainable params (**$0.52\%$** of 8.03B total)—a **~84 MB (`80 MiB`) BF16 adapter** versus $\sim 16.06\text{ GB}$ for a full BF16 checkpoint ($>99.4\%$ per-task storage savings!).

2. **70B Model Training Memory Breakdown (`L=80`, `d_model=8192`, `d_kv=1024`, `d_ff=28672`, `r=16`, `all-linear`):**
   - **Full Fine-Tuning (BF16 + FP32 AdamW):**
     $$70\text{B} \times (2 + 2 + 12)\text{ bytes} = 1{,}120\text{ GB} \quad (\text{min } 15\text{–}16 \times 80\text{ GB A100s via ZeRO-3})$$
   - **QLoRA ($r=16$, `all-linear`, $207{,}093{,}760 \approx 207\text{M}$ trainable params = $0.29\%$, `~414 MB` BF16 adapter):**
     - Frozen base in NF4 + Double Quant: $70\text{B} \times \frac{4.127}{8} \approx 36.1\text{ GB}$
     - LoRA weights + grads + FP32 AdamW states: $0.207\text{B} \times 16\text{ B} \approx 3.31\text{ GB}$
     - Checkpointed activations (`seq=2048, batch=2`): $\sim 5\text{–}8\text{ GB}$
     - **Total:** **$\sim 45\text{–}48\text{ GB}$ $\to$ fits comfortably on a SINGLE 80 GB A100/H100!**

---

## 4. Minimal Code Pattern

```python
import torch
from liger_kernel.transformers import apply_liger_kernel_to_llama
from peft import LoraConfig, prepare_model_for_kbit_training
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from trl import SFTConfig, SFTTrainer


def train_qlora_sft(model_id: str, train_ds, val_ds, output_dir: str = "./qlora-out"):
    # Fuses RMSNorm, RoPE, SwiGLU & cross-entropy in Triton (cuts logit VRAM 40-60%)
    apply_liger_kernel_to_llama()

    tokenizer = AutoTokenizer.from_pretrained(model_id)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    base_model = AutoModelForCausalLM.from_pretrained(
        model_id,
        quantization_config=bnb_config,
        attn_implementation="flash_attention_2",  # Required for leak-free sequence packing
        device_map="auto",
    )
    # Cast norms/lm_head safely and enable input-grad + non-reentrant checkpointing
    base_model = prepare_model_for_kbit_training(base_model, use_gradient_checkpointing=True)

    peft_cfg = LoraConfig(
        r=16,
        lora_alpha=32,               # Effective scaling alpha/r = 2.0 (or use use_rslora=True at r>=64)
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules="all-linear", # Attention + MLP projections (on MoE, prefer explicit targets to avoid huge expert adapters)
        use_dora=False,              # Flip True for DoRA magnitude/direction decoupling
    )

    trainer = SFTTrainer(
        model=base_model,
        peft_config=peft_cfg,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        processing_class=tokenizer,
        args=SFTConfig(
            output_dir=output_dir,
            num_train_epochs=2,
            per_device_train_batch_size=4,
            gradient_accumulation_steps=8,
            learning_rate=2e-4,      # ~10x higher than full FT
            lr_scheduler_type="cosine",
            warmup_ratio=0.03,
            optim="paged_adamw_8bit",# Or paged_adamw_32bit for long context safety
            bf16=True,
            packing=True,            # Concatenates short rows without padding waste
            assistant_only_loss=True,# Conversational `messages` format (use completion_only_loss=True for prompt-completion)
            gradient_checkpointing_kwargs={"use_reentrant": False},
            max_length=4096,
        ),
    )
    trainer.train()
    trainer.save_model(f"{output_dir}/adapter")

    # Note: To merge cleanly for serving, reload base in BF16 (NOT 4-bit!), load adapter, then:
    # merged = peft_model.merge_and_unload()  # Followed by optional AWQ/FP8 PTQ


def build_moe_lora_config(adapt_experts: bool = False) -> LoraConfig:
    """MoE LoRA config: always keep router gate frozen; optionally include expert MLPs."""
    targets = ["q_proj", "k_proj", "v_proj", "o_proj"]
    if adapt_experts:
        # Attaches to routed/shared experts while excluding router linear (`gate`)
        targets += ["w1", "w2", "w3"]
    return LoraConfig(r=16, lora_alpha=32, task_type="CAUSAL_LM", target_modules=targets)
```
*(In single-GPU setups, **Unsloth** replaces Triton/PyTorch attention & LoRA backward kernels manually, delivering $\sim 2\times$ throughput and $\sim 30\text{--}50\%$ lower activation VRAM with identical math.)*

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode / Choice | What Goes Wrong | Impact | Fix |
| :--- | :--- | :--- | :--- |
| **Merging QLoRA adapter into 4-bit base directly** | Dequantizing 4-bit weights, adding BF16 $BA$, and re-quantizing into NF4 accumulates rounding error | Quality drops noticeably vs unmerged QLoRA | Reload original **BF16** base checkpoint, call `merge_and_unload()`, *then* run AWQ/FP8 PTQ calibration |
| **Using full-FT learning rate ($10^{-5}$) on LoRA** | LoRA starts from $B=0$ and needs larger gradient steps over fewer epochs | Validation loss barely moves | Use **10× higher LR** ($1\text{--}2 \times 10^{-4}$ for LoRA SFT vs $1\text{--}2 \times 10^{-5}$ for full FT) |
| **Attention-only targets (`q_proj, v_proj`)** | Skips MLP `gate/up/down` where factual/behavioral associations fire | Underfits complex reasoning or structured extraction | Target `all-linear` (`q,k,v,o,gate,up,down`) |
| **Missing `use_reentrant=False` in grad checkpointing** | PyTorch reentrant checkpointing breaks backward hooks when base weights have `requires_grad=False` | Silent zero gradients or runtime errors | Always pass `gradient_checkpointing_kwargs={"use_reentrant": False}` |
| **High rank $r=128$ with standard $\alpha/r$ scaling** | Step size scales inversely with $r$, vanishing gradients | High-rank LoRA converges slower than $r=16$ | Enable **rsLoRA** ($\alpha/\sqrt{r}$) when using $r \ge 64$ |

**LoRA vs Full FT in practice:** Biderman et al. (*"LoRA Learns Less and Forgets Less"*, 2024) confirmed the fundamental tradeoff: on intensive new-domain continual pretraining or massive code datasets, full FT reaches a slightly higher accuracy ceiling—while LoRA exhibits dramatically less catastrophic forgetting on untouched benchmarks and offers instant multi-tenant adapter swapping.

---

## 6. Interview Angles

### Q1 (Easy): Explain LoRA's $W' = W_0 + \frac{\alpha}{r} B A$ formulation. Why is $B$ initialized to zero while $A$ is random Gaussian?
**Answer:** Full fine-tuning updates a dense $d \times k$ matrix, whereas LoRA freezes $W_0$ and learns a rank-$r$ update factored into $B \in \mathbb{R}^{d \times r}$ and $A \in \mathbb{R}^{r \times k}$ ($r \ll \min(d, k)$), reducing trainable parameters to $r(d+k)$. Setting $B = 0$ and $A \sim \mathcal{N}(0, \sigma^2)$ ensures $\Delta W = B A = 0$ at initialization—meaning step 0 reproduces the pretrained model identically with zero initial noise—while $A \ne 0$ ensures gradients $\nabla_B \mathcal{L} \propto (\nabla_h \mathcal{L})(Ax)^\top$ are non-zero on step 1 (if both $A$ and $B$ were zero, the adapter would be stuck at zero gradient).

**Cross-questions to expect:**
- *Why can LoRA match full fine-tuning while updating <1% of weights?* -> Pretrained weights already encode rich representations; task adaptation shifts projections within a low intrinsic-dimensional subspace.
- *What happens if you scale $\alpha$ up from $r$ to $4r$ at inference without retraining?* -> You amplify $\Delta W$ linearly—usually breaking calibration unless $\alpha$ is tuned intentionally like an adapter strength slider.

**Trap:** Initializing both $A = 0$ and $B = 0$ (zero gradients forever!) or forgetting to divide by $r$ when varying rank.

---

### Q2 (Medium): Walk through why full fine-tuning of a 70B model requires >1 TB of VRAM, and explain how QLoRA fits it onto a single 80 GB A100.
**Answer:** Full BF16 + FP32 AdamW requires $16\text{ bytes/param}$ before activations: $2\text{ B}$ BF16 weights ($140\text{ GB}$) + $2\text{ B}$ BF16 gradients ($140\text{ GB}$) + $12\text{ B}$ FP32 AdamW master weights, momentum, and variance ($840\text{ GB}$) $= 1{,}120\text{ GB}$ (~15–16× 80 GB GPUs). QLoRA shrinks this to ~45–48 GB via: (1) freezing the 70B base in **4-bit NormalFloat (NF4)** quantile bins matched to $\mathcal{N}(0,1)$ weights (~35 GB); (2) **Double Quantization**, compressing the FP32 blockwise scaling constants to FP8 (~1.1 GB vs ~4.4 GB); (3) training only ~0.3% LoRA weights in BF16/FP32 (~3.4 GB total for weights + grads + Adam); and (4) **paged optimizers** + gradient checkpointing to handle activation peaks safely on a single 80 GB card.

**Cross-questions to expect:**
- *If weights are stored in 4-bit NF4, what dtype runs the actual matrix multiplication?* -> **BF16** (`bnb_4bit_compute_dtype=bfloat16`); weights are dequantized blockwise on-the-fly inside CUDA kernels during forward/backward passes, trading compute speed for huge VRAM savings.
- *Should you quantize your LoRA adapters themselves to 4-bit during training?* -> No! Only the frozen base is 4-bit; adapters stay BF16/FP32 so fine-grained gradient updates retain precision.

**Trap:** Confusing inference-time quantization (AWQ/GPTQ) with QLoRA training. QLoRA uses NF4 on the frozen base *only during training*; for serving, you merge adapters into a BF16 base and optionally apply AWQ/FP8 afterward.

---

### Q3 (Hard): Compare rsLoRA, DoRA, LoRA+, and Prefix Tuning. Why does standard LoRA underperform at high rank ($r=128$) or when adapting both magnitude and direction?
**Answer:**
1. **rsLoRA:** Standard LoRA scales by $\frac{\alpha}{r}$. At high rank $r=128$, the factor $1/r$ attenuates forward/backward magnitudes too heavily relative to $r=16$, causing slow convergence. Scaling by $\frac{\alpha}{\sqrt{r}}$ preserves variance stability across ranks (analogous to $1/\sqrt{d_k}$ attention scaling).
2. **DoRA:** Decomposes pretrained weights into directional unit columns and column magnitudes $W = m \frac{V}{\|V\|_c}$, applying LoRA solely to direction while learning $m$ directly. Empirical SVD analyses show full fine-tuning alters magnitude and direction somewhat negatively/orthogonally compared to standard LoRA, which couples them proportionally—DoRA restores full-FT dynamics at the same rank.
3. **LoRA+:** Because $B$ starts at $0$ and $A$ starts random, $B$ and $A$ need asymmetric step sizes ($\eta_B \approx 16\,\eta_A$) for optimal feature learning velocity.
4. **Prefix Tuning:** Learns virtual KV tokens prepended to every layer instead of weight deltas. It uses even fewer params ($<0.1\%$), making it strong for tiny $<1\text{k}$ datasets, *but* permanently eats $l$ context positions and cannot be merged into $W_0$ for zero-overhead serving.

**Cross-questions to expect:**
- *Why did Prefix Tuning use an MLP reparameterization during training?* -> Optimizing raw prefix embeddings directly was unstable; projecting through a small MLP stabilized gradients and was discarded after training, keeping only the final KV tensors.
- *When would you still choose Full Fine-Tuning over DoRA/rsLoRA?* -> Continual pretraining on billions of tokens, adding new languages/tokenizers, or saturating large multi-task datasets ($>100\text{k}$ diverse samples) where low-rank bottlenecks hurt ceiling performance.

**Trap:** Expecting higher LoRA rank ($r=256$) to magically fix bad data or missing target modules—check `target_modules="all-linear"` and dataset cleanliness first!

---

## 7. Takeaways & Connections

- **16 bytes/param rule:** Full FT memory explodes from FP32 master weights + momentum + variance; LoRA restricts optimizer states to $<1\%$ of parameters.
- **QLoRA unlocks 70B on 1 GPU:** NF4 quantiles + Double Quantization + Paged Optimizers compress the frozen base to $\sim 0.52\text{ B/param}$ while computing in BF16.
- **Practical defaults:** `target_modules="all-linear"`, `r=16`, `alpha=32`, LR $1\text{--}2 \times 10^{-4}$, gradient checkpointing (`use_reentrant=False`), and always merge into a clean BF16 base before serving quantization.

**Connected Modules:**
- Previous: [Fine-Tuning Data Engineering & Synthetic Data](02-fine-tuning-data-engineering-and-synthetic-data.md).
- Next: [Applied Preference & RL Fine-Tuning](04-applied-preference-and-rl-fine-tuning.md) and [Evaluating & Serving Fine-Tuned Models](06-evaluating-and-serving-fine-tuned-models.md).
- Hands-on Code & Quantization: [Lab 03: LoRA from scratch](../labs/03_lora_from_scratch.py), [Quantization & Model Compression](../12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md).
