---
module: "05 — Deep Learning Core"
topic: "Transfer Learning & Domain Adaptation"
subtopic: "Feature Extraction vs Fine-Tuning, Discriminative LR, LoRA, Domain Shift, and Self-Supervised Learning"
prerequisites: ["04-hidden-layers-and-skip-connections.md", "06-optimisers.md", "08-regularization.md"]
difficulty: "intermediate"
tags: ["transfer-learning", "fine-tuning", "domain-shift", "ssl", "simclr", "mae", "lora"]
status: "unread"
---

# Transfer Learning & Domain Adaptation

```mermaid
flowchart TD
    Q{"Target Dataset Size & Domain Gap?"} -->|"Small Data + Similar Domain"| FE["Linear Probing / Feature Extraction<br/>(Freeze Backbone + eval() BN, Train Head)"]
    Q -->|"Small/Medium + Large Backbone"| PEFT["LoRA / PEFT Adapters<br/>(Freeze W_0, Train Low-Rank B*A)"]
    Q -->|"Medium Data + Moderate Gap"| GU["Gradual Unfreezing + Discriminative LR<br/>(Head 1e-3 -> Early Layers 1e-5)"]
    Q -->|"Large Data or Distant Domain"| FT["Full Fine-Tuning (Low Uniform/Decayed LR)"]
    Q -->|"No Target Labels (Shift)"| DA["Domain Adaptation<br/>(DANN GRL / CORAL / Test-Time Entropy Min)"]
```

## 1. The Problem & Intuition

Training a deep vision or language backbone from scratch on $500$ or $5{,}000$ labeled target examples fails miserably: early layers have not seen enough diversity to discover general edge detectors, texture filters, or syntactic primitives, so the network memorizes dataset quirks and overfits catastrophically. Yet training a randomly initialized classification head alongside an unfrozen pretrained backbone at a large learning rate triggers the opposite disaster: **catastrophic forgetting**, where noisy step-1 gradients from the random head overwrite millions of carefully learned pretrained weights before the head stabilizes.

Transfer learning succeeds because deep networks factor perception into a **reusable representation hierarchy** (universal low-level features early $\to$ task-specific semantics late). Your job as an engineer is choosing **how many weights to adapt, at what learning rate, and how to handle distribution shift** between pretraining and deployment.

---

## 2. First-Principles Mechanics

### Adaptation Spectrum: Probing, Discriminative LR, Full Fine-Tuning, and LoRA

| Strategy | Trainable Parameters | Overfitting Risk | Best Regime |
| :--- | :--- | :--- | :--- |
| **Linear Probing (Feature Extraction)** | Classification head only | Lowest | Small target dataset ($<1\text{K}$), close domain |
| **Gradual Unfreezing + Discriminative LR** | Head first, then top blocks down with $\eta_1 < \dots < \eta_L$ | Moderate | Medium dataset ($1\text{K}$–$50\text{K}$), moderate domain shift |
| **LoRA / PEFT** | Low-rank adapters $\Delta W = BA$ ($r \ll d$) | Low-Moderate | Large foundation models / memory-limited adaptation |
| **Full Fine-Tuning** | All backbone + head weights ($\eta \sim 10\text{--}100\times$ smaller) | Highest | Large target dataset or distant domain (e.g., medical scans) |

- **Discriminative Learning Rates:** Assign exponentially smaller learning rates to earlier layers (e.g., $10^{-5}$ on stage 1 vs $10^{-3}$ on the new head) so general edge/grammar detectors drift slowly while the random head converges rapidly.
- **Gradual Unfreezing:** Train *only* the head for the first $1$–$3$ epochs so head gradients calm down, then unfreeze blocks top-down.
- **LoRA (Low-Rank Adaptation):** Freezes pretrained weight $W_0 \in \mathbb{R}^{d \times k}$ and injects trainable rank-$r$ matrices $W_0 + \frac{\alpha}{r} B A$ ($B \in \mathbb{R}^{d \times r}$ initialized at $0$, $A \in \mathbb{R}^{r \times k}$ Gaussian) — cutting optimizer memory dramatically and merging back into $W_0$ at zero inference overhead. For full QLoRA and LLM fine-tuning mechanics, see [LoRA, QLoRA, and PEFT Mechanics](../../ai-engineering/11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md).

### Domain Shift Taxonomy & Unsupervised Domain Adaptation

When source distribution $D_S$ differs from target deployment $D_T$:

| Shift Type | Formal Condition | Real Example | Primary Remedy |
| :--- | :--- | :--- | :--- |
| **Covariate Shift** | $P_S(x) \ne P_T(x)$, same $P(y \mid x)$ | Daylight training $\to$ night deployment | Data augmentation, DANN, CORAL, importance weighting |
| **Label Shift** | $P_S(y) \ne P_T(y)$, same $P(x \mid y)$ | Class priors shift in flu season | Prior re-weighting / logit bias adjustment |
| **Concept Drift** | $P_S(y \mid x) \ne P_T(y \mid x)$ | Fraud patterns or definitions evolve | Collect fresh labeled target data & retrain |

- **DANN (Domain-Adversarial Neural Network):** Places a **Gradient Reversal Layer (GRL)** between the backbone features and a domain discriminator. During forward pass, GRL is the identity; during backward pass, it multiplies gradients by $-\alpha$, training the backbone to produce domain-invariant features that still solve the task.
- **CORAL:** Minimizes Frobenius distance between source and target feature covariance matrices without adversarial instability: $\mathcal{L}_{\text{CORAL}} = \frac{1}{4d^2} \| C_S - C_T \|_F^2$.
- **Test-Time Adaptation (TTA):** Updates normalization affine stats or averages predictions across test-time augmentations without target labels.

### Few-Shot, Zero-Shot & Self-Supervised Learning (SSL)

- **Prototypical Networks (Few-Shot):** Represent each novel class $c$ by the mean embedding (centroid) of its $K$ support examples and classify queries by negative Euclidean distance, trained episodically on $N$-way $K$-shot tasks.
- **MAML / FOMAML (Meta-Learning):** Optimizes initialization $\theta$ across tasks so $1$–$5$ inner gradient steps adapt rapidly to an unseen task.
- **CLIP (Zero-Shot):** Jointly trains image and text encoders via symmetric InfoNCE so classification reduces to cosine nearest neighbor against text prompts (`"a photo of a {class}"`).
- **Self-Supervised Pretraining (SimCLR vs. MAE):**
  - **SimCLR / MoCo (Contrastive):** Trains two augmented views of the same image to align while pushing apart all other batch images. Excels at **global semantic/retrieval** tasks; requires large batches or momentum queues to avoid representation collapse.
  - **MAE / BERT (Masked Reconstruction):** Masks $75\%$ of image patches (or $15\%$ of text tokens) and reconstructs missing content from visible context. Needs zero negative pairs and transfers strongly to **dense spatial/localization** tasks (detection, segmentation).

---

## 3. Worked Numerical / Trace Example

### Part A: ResNet-50 Adaptation Budget ($200$ Medical Images, $5$ Classes)

Take a pretrained `ResNet-50` ($\approx 23.51\text{M}$ backbone parameters, final feature width $d = 2048$) adapted to $K = 5$ radiology classes ($160$ train / $40$ val):
1. **Linear Probing (frozen backbone):**
   - Replace `fc` ($2048 \to 1000$, $2.049\text{M}$ params) with `nn.Linear(2048, 5)`.
   - Trainable parameters: $2048 \times 5 + 5 = \mathbf{10{,}245}$ params ($\mathbf{0.044\%}$ of backbone!), safe against immediate overfitting on $160$ images.
2. **Discriminative LR when unfreezing (`layer4` + `fc`):**
   - Ratio across hierarchy: `layer1: 1e-5`, `layer2: 3e-5`, `layer3: 1e-4`, `layer4: 3e-4`, `fc: 1e-3` ($100\times$ gentler updates on early edge filters than the random head).

### Part B: LoRA Parameter Savings on a $4096 \times 4096$ Transformer Projection

- **Full fine-tuning** one linear matrix $W_0 \in \mathbb{R}^{4096 \times 4096}$: $4096^2 = \mathbf{16{,}777{,}216}$ trainable parameters (plus $\sim 268\text{ MB}$ of `fp32` AdamW states for that single matrix alone!).
- **LoRA at rank $r = 16$:** $A \in \mathbb{R}^{16 \times 4096}$ and $B \in \mathbb{R}^{4096 \times 16} \implies 2 \times 4096 \times 16 = \mathbf{131{,}072}$ trainable parameters ($\mathbf{0.78\%}$ of full rank — a **$128\times$ reduction** in trainable parameters and optimizer state!).

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import torch
import torch.nn as nn


class GradientReversalFunction(torch.autograd.Function):
    """Identity forward pass; negates and scales gradients by -alpha backward."""

    @staticmethod
    def forward(ctx, x: torch.Tensor, alpha: float) -> torch.Tensor:
        ctx.alpha = alpha
        return x.view_as(x)

    @staticmethod
    def backward(ctx, grad_output: torch.Tensor):
        return -ctx.alpha * grad_output, None


def set_frozen_backbone_mode(backbone: nn.Module, freeze_all: bool = True) -> None:
    """Freeze weights AND lock BatchNorm running stats via .eval()."""
    if freeze_all:
        for param in backbone.parameters():
            param.requires_grad = False
        for mod in backbone.modules():
            if isinstance(mod, (nn.BatchNorm1d, nn.BatchNorm2d, nn.BatchNorm3d)):
                mod.eval()  # Critical: buffers still drift under train() even if requires_grad=False!


def discriminative_adamw(
    stages: list[tuple[nn.Module, float]],
    weight_decay: float = 0.01,
) -> torch.optim.AdamW:
    """Build AdamW optimizer with stage-wise discriminative learning rates."""
    param_groups = []
    for mod, lr in stages:
        params = [p for p in mod.parameters() if p.requires_grad]
        if params:
            param_groups.append({"params": params, "lr": lr, "weight_decay": weight_decay})
    return torch.optim.AdamW(param_groups)
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Freezing `requires_grad=False` without `.eval()` on BN** | Frozen backbone accuracy drifts worse over epochs | `BatchNorm` running buffers keep updating during `model.train()` | Explicitly call `.eval()` on frozen BatchNorm modules |
| **Catastrophic forgetting** | Accuracy collapses below linear-probe baseline | Large step-1 gradients from random head scramble pretrained backbone | Warm up head alone first (gradual unfreezing) + use $10\text{--}100\times$ lower backbone LR |
| **Preprocessing / tokenizer mismatch** | Pretrained model outputs near-random predictions on target data | Target pipeline uses wrong image mean/std, RGB/BGR order, or wrong tokenizer | Match exact pretraining normalization stats, resolution, and tokenizer |
| **SimCLR collapse on tiny batches** | Contrastive loss drops quickly while downstream accuracy is poor | Too few batch negatives or missing temperature/projection head | Use larger batches, MoCo queue, or switch to MAE / DINOv2 backbones |
| **Applying covariate-shift UDA to concept drift** | Domain alignment (DANN/CORAL) drops target accuracy | $P(y \mid x)$ actually changed across domains, not just $P(x)$ | Verify label semantics first; collect labeled target examples |

### What Breaks First in Practice

The #1 silent bug in transfer learning pipelines is **input preprocessing mismatch** — feeding `[0, 255]` images or BGR OpenCV arrays into an ImageNet model expecting RGB normalized with `[0.485, 0.456, 0.406]` / `[0.229, 0.224, 0.225]`, or forgetting that a frozen ResNet backbone still mutates its `BatchNorm` running buffers unless set to `.eval()`. Always run a **zero-shot / linear-probe sanity check** on validation data before unfreezing a single backbone parameter.

---

## 6. Interview Angles

### Q: When should you use linear probing (frozen backbone) vs. full fine-tuning vs. LoRA? [Easy]

Linear probing freezes the backbone and trains only a small task head, minimizing overfitting when target labeled data is scarce ($<1\text{K}$ examples) and the domain matches pretraining well. Full fine-tuning updates every weight with a small learning rate ($10\text{--}100\times$ lower than pretraining) when target data is abundant or the domain diverges strongly (e.g., natural photos $\to$ medical CT scans). LoRA freezes the large pretrained matrix $W_0$ and learns low-rank adapters $B A$, delivering near-full-fine-tuning flexibility at $<1\%$ of trainable parameters and optimizer memory — ideal for large foundation models.

**Cross-questions to expect:**
- *"What is catastrophic forgetting, and how do gradual unfreezing and discriminative LRs prevent it?"* — A randomly initialized head generates huge, noisy gradients on epoch 1 that corrupt pretrained backbone filters; training the head first and assigning smaller LRs to earlier layers keeps universal features intact.
- *"Does freezing `requires_grad=False` stop a ResNet backbone from changing during `model.train()`?"* — No! BatchNorm `running_mean` and `running_var` are buffers, not parameters, so they keep updating unless you call `.eval()` on those BN layers.

**Trap:** Training from scratch on a $1{,}000$-image dataset "to avoid bias." Pretrained backbones almost always win on both convergence speed and final accuracy, even across distant visual domains.

### Q: Compare Contrastive SSL (SimCLR) vs. Masked Autoencoders (MAE) — why do they transfer differently? [Medium]

SimCLR pulls augmented views of the same image together and pushes apart other images in the batch via InfoNCE, learning global semantic invariance (great for image classification and retrieval, weaker on fine spatial position because crops/color jitters discard local detail). MAE masks $75\%$ of input patches and reconstructs missing pixels from visible patches, forcing the encoder to model fine local geometry and spatial relationships without needing large negative batches — transferring strongly to dense prediction like object detection and segmentation.

**Cross-questions to expect:**
- *"Why does SimCLR use a nonlinear MLP projection head that gets thrown away after pretraining?"* — The contrastive objective discards augmentation-sensitive attributes (like exact color or orientation) in the final projection space; keeping the representation *before* the projection head preserves richer information for downstream tasks.
- *"Why is MAE's masking ratio ($75\%$) so much higher than BERT's ($15\%$)?"* — Image pixels carry heavy spatial redundancy — masking only $15\%$ lets the model interpolate trivially from adjacent pixels instead of learning high-level semantics.

**Trap:** Treating all SSL checkpoints as interchangeable regardless of downstream task structure.

### Q: Distinguish Covariate Shift, Label Shift, and Concept Drift, and explain how DANN's Gradient Reversal Layer works. [Hard]

Covariate shift changes input marginal $P(x)$ while keeping $P(y \mid x)$ fixed (daylight vs night images); label shift changes class priors $P(y)$ while keeping $P(x \mid y)$ fixed; concept drift changes the conditional mapping $P(y \mid x)$ itself (the definition of spam changes). DANN addresses covariate shift by feeding backbone features to both a task head and a domain classifier through a **Gradient Reversal Layer (GRL)**, which acts as the identity forward and multiplies gradients by $-\alpha$ backward — forcing the backbone to erase domain-distinguishing signals while keeping task-predictive features in a single end-to-end backward pass.

**Cross-questions to expect:**
- *"When does DANN fail catastrophically?"* — Under **label shift** ($P_S(y) \ne P_T(y)$), forcing feature distributions to match completely across domains aligns mismatched classes and hurts accuracy!
- *"What is a simpler, non-adversarial alternative to DANN?"* — **CORAL** aligns source and target feature means/covariances via Frobenius norm loss without minimax training instability.

**Trap:** Calling every production accuracy drop "covariate shift." If $P(y \mid x)$ drifted (concept drift), unsupervised alignment on unlabeled inputs cannot fix the decision boundary.

---

## 7. Takeaways & Connections

- Reuse pretrained feature hierarchies whenever labeled data is limited; match preprocessing exactly, lock frozen BatchNorm buffers with `.eval()`, and guard against catastrophic forgetting with warmup, gradual unfreezing, and discriminative LRs.
- Choose SSL pretraining and adaptation mechanics to match task geometry (Contrastive for retrieval/classification, MAE for dense localization, DANN/CORAL for covariate shift, LoRA for foundation models).
- **Next:** For full LLM fine-tuning, LoRA/QLoRA parameter math, and alignment workflows, continue directly to [../../ai-engineering/11-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md](../../ai-engineering/11-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md) and [../../ai-engineering/11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md](../../ai-engineering/11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md), and see ResNet/ViT/Transformer architectures in [../06-architectures/README.md](../06-architectures/README.md).
