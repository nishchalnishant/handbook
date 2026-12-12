---
module: "07 — Domains"
topic: "Computer Vision Foundations: CNNs and ViTs"
subtopic: "ConvNeXt vs. ViT Patchify & FLOPs Trace, Swin Windows, CLIP Contrastive Loss, MAE & DINOv2 Self-Supervision, and Vision Augmentations"
prerequisites: ["../06-architectures/01-cnn-and-resnet.md", "../06-architectures/03-attention-and-transformers-bridge.md"]
difficulty: "intermediate"
tags: ["computer-vision", "vit", "convnext", "swin", "clip", "mae", "dinov2", "simclr", "augmentation"]
status: "unread"
---
# Computer Vision Foundations: CNNs and ViTs

```mermaid
flowchart TB
    IMG["Input Image (B, 3, H, W)"] --> SPLIT{"Backbone Choice"}
    SPLIT -->|"Strong Spatial Prior"| CNN["ConvNeXt / ResNet (7x7 DW or Bottleneck)"]
    SPLIT -->|"Global Patch Attention"| VIT["Patchify (N = HW/P^2) + PosEmbed -> ViT"]
    SPLIT -->|"Linear High-Res"| SWIN["Swin Transformer (Shifted M x M Windows)"]
    VIT --> SSL{"Pretraining Objective"}
    SSL -->|"Image-Text Pairs"| CLIP["CLIP Symmetric InfoNCE (I @ T^T / tau)"]
    SSL -->|"75% Masked Patches"| MAE["MAE Asymmetric Encoder-Decoder"]
    SSL -->|"Local-Global EMA Crops"| DINO["DINO / DINOv2 Self-Distillation"]
```

## 1. The Problem & Intuition

Convolutional backbones solved ImageNet by baking locality and translation equivariance directly into the weights, but they build global context slowly—a pixel in the top-left corner only interacts with the bottom-right corner after dozens of stacked layers. **Vision Transformers (ViT)** invert this tradeoff: slice an image into $P \times P$ patches, project each patch into a token, and let every patch attend to every other patch from layer 1.

The catch is **sample complexity and resolution scaling**. Stripped of spatial inductive bias, a standard ViT trained from scratch on ImageNet-1K (1.2M images) *underperforms* ResNet-50 because it must spend early capacity rediscovering that adjacent pixels correlate. ViTs only overtake CNNs when pretraining scales to 14M–300M+ images, when distilled from a CNN teacher (**DeiT**), or when trained with self-supervision (**MAE**, **DINOv2**) or web-scale contrastive captions (**CLIP**). Meanwhile, **ConvNeXt** proved that modernizing CNNs with ViT's training recipe narrows much of the gap on standard budgets.

---

## 2. First-Principles Mechanics

### ConvNeXt vs. ViT Patchify vs. Swin Shifted Windows

1. **ViT (Dosovitskiy et al., 2020):** Splits an $H \times W \times C$ image into $N = \frac{HW}{P^2}$ non-overlapping patches, flattens each to $\mathbb{R}^{P^2 C}$, projects via a linear layer (equivalently a `Conv2d(C, D, kernel_size=P, stride=P)`), adds learned 1D/2D positional embeddings, prepends `[CLS]`, and runs $L$ Transformer encoder blocks. Attention cost scales as $O(N^2 D) = O\!\left(\frac{H^2 W^2}{P^4} D\right)$—quadratically in image pixel count! Doubling image width and height quadruples $N$ and multiplies attention cost by **$16\times$**.
2. **DeiT (Touvron et al., 2021):** Trains ViT on ImageNet-1K alone without JFT-300M by adding a `[DIST]` token trained against a pretrained CNN teacher's predictions alongside heavy augmentation (RandAugment, MixUp, CutMix).
3. **Swin Transformer (Liu et al., 2021):** Restores CNN-like linear scaling and multi-scale feature maps for detection/segmentation by restricting self-attention to non-overlapping $M \times M$ windows ($M=7$, cost $O(M^2 N D)$—linear in $N$) and shifting window partitions by $\lfloor M/2 \rfloor$ between alternating layers so cross-window information propagates.
4. **ConvNeXt (Liu et al., 2022):** Modernizes ResNet-50 with a $4\times 4$ stride-4 stem, $7\times 7$ depthwise convs, inverted bottlenecks ($C \to 4C \to C$), LayerNorm, and GELU—keeping $O(HW)$ complexity and full spatial inductive bias.

| Backbone | Inductive Bias | Complexity in Pixels ($H\times W$) | Multi-Scale FPN Ready? | Sweet Spot |
|---|---|---|---|---|
| **ResNet / ConvNeXt** | Locality + equivariance | $O(HW)$ linear | Yes (stages $C_2\text{–}C_5$) | Small/mid labeled datasets, edge latency, dense detection |
| **Vanilla ViT** | Minimal (learned pos embed) | $O((HW/P^2)^2)$ quadratic | Single-scale (needs ViTDet adapter) | Web-scale pretraining, CLIP/DINOv2/MAE foundation encoders |
| **Swin Transformer** | Local windows + hierarchy | $O(M^2 \cdot HW)$ linear | Yes (patch merging) | High-res detection & segmentation backbones |

### CLIP Contrastive Alignment & Multimodal VLM Bridges

Supervised ImageNet models lock into $1{,}000$ fixed classes. **CLIP** (Radford et al., 2021) trains an image encoder $f_I$ and text encoder $f_T$ jointly over 400M `(image, caption)` pairs. Given $N$ pairs in a batch, normalize embeddings to the unit sphere ($\hat{\mathbf{v}}_i, \hat{\mathbf{t}}_j$) and compute scaled cosine logits $S_{ij} = \exp(\tau) \cdot \hat{\mathbf{v}}_i^\top \hat{\mathbf{t}}_j$. **Symmetric InfoNCE loss** averages image-to-text cross-entropy (along rows) and text-to-image cross-entropy (along columns) with target diagonal $\mathbf{y} = [0, 1, \dots, N-1]$:

$$\mathcal{L}_{\text{CLIP}} = \frac{1}{2}\Big(\text{CE}(S, \mathbf{y}) + \text{CE}(S^\top, \mathbf{y})\Big)$$

At inference, embedding prompt templates (`"a photo of a {class}"`) enables **zero-shot classification** over arbitrary unseen labels. Vision-Language Models (VLMs) connect CLIP/SigLIP visual patch tokens into an LLM either via a lightweight cross-attention **Q-Former** (**BLIP-2**) or a simple MLP projector + visual instruction tuning (**LLaVA**)—covered further in [01 — Vision-Language Models & Document AI](../../ai-engineering/16-multimodal-and-voice-ai/01-vision-language-models-and-document-ai.md).

### Self-Supervised Vision: SimCLR, MoCo, MAE, and DINO / DINOv2

- **SimCLR (Contrastive):** Generates two augmented views per image and minimizes NT-Xent loss against all other $2(N-1)$ views in the batch. Requires huge batches ($4{,}096\text{–}8{,}192$) for hard negatives—and watch the FP16 masking trap (use `torch.finfo(sim.dtype).min`, never `-1e9`, when masking the self-similarity diagonal!).
- **MoCo:** Decouples negative pool size from batch size using a FIFO embedding queue encoded by a momentum-averaged key encoder ($\theta_k \leftarrow m\theta_k + (1-m)\theta_q$, $m=0.999$).
- **MAE (Masked Autoencoders, He et al., 2022):** Masks **75%** of image patches (high spatial redundancy means 50% is still interpolable), feeds only the visible **25%** through a heavy ViT encoder ($4\times$ faster pretraining), then reconstructs normalized pixels with a lightweight decoder. Excels at fine-tuned downstream tasks, weaker on frozen linear probes because pixel reconstruction retains low-level texture.
- **DINO / DINOv2 (Self-Distillation):** Student sees local + global crops; EMA teacher sees only global crops; student matches teacher's centered/sharpened softmax distribution without any negative pairs. ViT attention heads trained with DINO spontaneously segment foreground objects and produce state-of-the-art frozen features.

### Label-Preserving Vision Augmentations & Pipeline Skew

Augmentations encode task invariances—applying non-label-preserving transforms silently corrupts supervision:
- **Horizontal flip:** Valid for ImageNet dogs/cars; **invalid** for digits (`6` vs `9`), OCR text, or left/right medical anatomy.
- **Color jitter:** Valid for object categories; **harmful** when color is diagnostic (histopathology stains, skin lesions, traffic lights).
- **MixUp** ($\tilde{x} = \lambda x_i + (1-\lambda) x_j$) & **CutMix** (rectangular patch swap weighted by area ratio): smooth decision boundaries and curb overconfidence, while **RandAugment / TrivialAugment** replace brittle hand-tuned schedules.

---

## 3. Worked Numerical / Trace Example

### Part A: ViT-B/16 Patchify, Parameter & Resolution Scaling Trace

Take a standard $224 \times 224 \times 3$ image fed into **ViT-B/16** ($P = 16$, $d = 768$, $H_{\text{heads}} = 12$):
1. **Patch tokens:** $N = \frac{224}{16} \times \frac{224}{16} = 14 \times 14 = 196$ patches (+1 `[CLS]` token $= 197$ tokens).
2. **Patch projection:** Each patch has $16 \times 16 \times 3 = 768$ raw values $\implies$ patch projection $W_E \in \mathbb{R}^{768 \times 768}$ has $589{,}824$ params (+768 bias).
3. **Attention matrix per head per layer:** $197 \times 197 = 38{,}809$ entries ($12 \times 38{,}809 = 465{,}708$ floats per layer).
4. **Now double resolution to $448 \times 448$** (e.g., for dense medical or satellite inspection):
   - Patch count jumps $4\times$: $N = 28 \times 28 = 784$ (+1 $= 785$ tokens).
   - Attention entries jump **$16\times$**: $785^2 = 616{,}225$ per head ($7.39\text{M}$ entries per layer!), whereas **ConvNeXt / Swin** attention/conv cost scales only **$4\times$** linearly with pixels.

### Part B: $2 \times 2$ Symmetric CLIP InfoNCE Loss Trace

Suppose batch $N = 2$ normalized pairs $(\hat{v}_0, \hat{t}_0), (\hat{v}_1, \hat{t}_1)$ yield scaled similarity matrix $S$ (temperature $\tau = 1 / 0.1 = 10$ applied to cosines $0.4, 0.1$):
$$S = \begin{pmatrix} 4.0 & 1.0 \\ 0.0 & 3.0 \end{pmatrix}$$
- **Image-to-text (row-wise cross-entropy, target $[0, 1]$):**
  - Row 0 ($\text{target}=0$): $-\ln\frac{e^4}{e^4 + e^1} = \ln(1 + e^{-3}) = \ln(1.0498) \approx 0.0486$
  - Row 1 ($\text{target}=1$): $-\ln\frac{e^3}{e^0 + e^3} = \ln(1 + e^{-3}) \approx 0.0486$
  - $\mathcal{L}_{I\to T} = \frac{0.0486 + 0.0486}{2} = 0.0486$
- **Text-to-image (column-wise / $S^\top$ cross-entropy, target $[0, 1]$):**
  - Col 0 ($[4.0, 0.0]$, $\text{target}=0$): $\ln(1 + e^{-4}) \approx 0.0181$
  - Col 1 ($[1.0, 3.0]$, $\text{target}=1$): $\ln(1 + e^{-2}) \approx 0.1269$
  - $\mathcal{L}_{T\to I} = \frac{0.0181 + 0.1269}{2} = 0.0725$
- **Symmetric CLIP Loss:** $\mathcal{L}_{\text{CLIP}} = \frac{0.0486 + 0.0725}{2} = 0.0606$. Both rows and columns must peak along the diagonal simultaneously.

---

## 4. Minimal Production / Reference Pattern

Three bugs fixed from legacy vision notes:
1. **`weights=ResNet50_Weights.DEFAULT`** replaces deprecated `pretrained=True` (removed in torchvision $\ge 0.15$).
2. **`torch.finfo(sim.dtype).min`** replaces `-1e9` in `simclr_loss` (in FP16 mixed precision, max magnitude is $65{,}504$, so `-1e9` overflows to `-inf` or raises `RuntimeError: value cannot be converted to type at::Half without overflow`). Also L2-normalizes `z1, z2` inside the loss.
3. **Symmetric `clip_loss`** computes exact mean cross-entropy across `logits` and `logits.T` with normalized features and clamped learnable logit scale.

```python
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision.models import ResNet50_Weights, resnet50


def load_pretrained_backbone(num_classes: int) -> nn.Module:
    """Modern torchvision weights API (never use deprecated pretrained=True)."""
    weights = ResNet50_Weights.DEFAULT
    model = resnet50(weights=weights)
    model.fc = nn.Linear(model.fc.in_features, num_classes)
    return model


def simclr_loss(z1: torch.Tensor, z2: torch.Tensor, temperature: float = 0.5) -> torch.Tensor:
    """FP16/BF16-safe NT-Xent contrastive loss with L2 normalization."""
    z1 = F.normalize(z1, dim=-1)
    z2 = F.normalize(z2, dim=-1)
    n = z1.size(0)
    z = torch.cat([z1, z2], dim=0)  # (2N, D)
    logits = (z @ z.T) / temperature
    # Use dtype-safe min instead of -1e9 so FP16 mixed precision never overflows
    diag_mask = torch.eye(2 * n, device=z.device, dtype=torch.bool)
    logits = logits.masked_fill(diag_mask, torch.finfo(logits.dtype).min)
    labels = torch.cat(
        [torch.arange(n, 2 * n, device=z.device), torch.arange(n, device=z.device)]
    )
    return F.cross_entropy(logits, labels)


def clip_loss(
    image_emb: torch.Tensor,
    text_emb: torch.Tensor,
    logit_scale: torch.Tensor,
) -> torch.Tensor:
    """Symmetric InfoNCE loss over normalized image and text embeddings."""
    image_norm = F.normalize(image_emb, dim=-1)
    text_norm = F.normalize(text_emb, dim=-1)
    scale = logit_scale.exp().clamp(max=100.0)
    logits = scale * (image_norm @ text_norm.T)  # (N, N)
    labels = torch.arange(logits.size(0), device=logits.device)
    loss_i2t = F.cross_entropy(logits, labels)
    loss_t2i = F.cross_entropy(logits.T, labels)
    return 0.5 * (loss_i2t + loss_t2i)
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **`-1e9` FP16 overflow in contrastive masks** | `RuntimeError` or `NaN` loss as soon as AMP (`fp16`) is enabled | `abs(-1e9)` exceeds FP16 max value ($65{,}504$) | Mask with `torch.finfo(logits.dtype).min` (or `float("-inf")`) |
| **ViT collapse on small datasets** | ViT trains to high training acc on 20K images but trails ResNet-50 by 15% on val | Lacks spatial locality/equivariance inductive bias | Start from ImageNet-21K/DINOv2/CLIP weights, use ConvNeXt, or apply DeiT-style strong augs |
| **Preprocessing / interpolation skew** | Offline eval is 94%, production drops 10+ points on identical labels | Training used `BICUBIC` + ImageNet mean/std; serving used `NEAREST`, BGR (`cv2`), or `/255` mismatch | Export transform metadata from `weights.transforms()` and unit-test exact byte-to-tensor parity |
| **Non-label-preserving augmentation** | Model confuses left vs. right lesions or `6` vs. `9` | Applied default `RandomHorizontalFlip` or `ColorJitter` blindly | Audit every augmentation against domain physics and label invariants |
| **CLIP compositional / counting blindness** | Zero-shot CLIP swaps `"red cube left of blue sphere"` or misses fine defects | Contrastive bag-of-concepts bias over coarse global captions | Fine-tune on dense captions, add grounding heads, or pair with specialized detectors |

**What breaks first in practice:** Almost every production CV deployment breaks first on **preprocessing parity** (`cv2.imread` reads BGR uint8 `[0,255]`, `PIL` reads RGB, `torchvision` resize defaults differ from OpenCV `INTER_AREA`) or **camera/lighting domain shift**—never because a backbone was 0.4% lower on ImageNet. When moving to AMP FP16 training for contrastive losses, `-1e9` masking crashes immediately; switching to `torch.finfo(logits.dtype).min` and normalizing embeddings before computing `logits` prevents both overflow and temperature drift.

---

## 6. Interview Angles

### [Easy] Compare a ConvNeXt / ResNet backbone against a Vision Transformer (ViT) in inductive bias, data efficiency, and scaling with image resolution.

CNNs bake in **locality** and **translation equivariance** via sliding $k\times k$ kernels, giving high sample efficiency when training from scratch on $<1\text{M}$ images and linear $O(HW)$ compute scaling. ViTs slice images into $P\times P$ patches and run global self-attention from layer 1—minimal spatial bias (must learn locality from positional embeddings), requiring large pretraining or distillation (DeiT), and scaling **quadratically** $O((HW/P^2)^2)$ in pixel count. ConvNeXt adopts ViT's macro-design ($7\times 7$ depthwise convs, LayerNorm, GELU, inverted bottlenecks) while retaining linear $O(HW)$ scaling.

**Cross-questions to expect:**
- *How does Swin Transformer reconcile ViT with high-resolution inputs?* -> Local $M\times M$ window attention ($O(M^2 N)$ linear cost) plus alternating shifted windows and hierarchical patch merging for FPN compatibility.
- *When would you pick a frozen DINOv2 ViT over a ResNet-50?* -> When labeled data is scarce ($<1{,}000$ images) or dense spatial features/zero-shot clustering matter—DINOv2 self-supervised features generalize cleanly across domains.

**Trap:** Saying "ViTs always beat CNNs." Without large-scale pretraining or heavy regularization, CNNs and ConvNeXt routinely match or beat ViTs on small/medium datasets and edge latency targets.

### [Medium] Explain how CLIP works mathematically, why its loss is symmetric, and where zero-shot CLIP fails.

CLIP projects images and text into a shared L2-normalized embedding space and scales pairwise cosine similarities by a learned temperature $\exp(\tau)$. For a batch of $N$ `(image, text)` pairs, the $N\times N$ similarity matrix has matching pairs on the diagonal and $N^2 - N$ negatives off-diagonal. The loss averages row-wise cross-entropy (retrieving the right caption for each image) and column-wise cross-entropy (retrieving the right image for each caption)—forcing both modalities to align symmetrically rather than collapsing one encoder. Zero-shot CLIP breaks on fine-grained specialized domains absent from web captions (histopathology, satellite SAR), spatial/counting tasks, and sensitivity to prompt phrasing.

**Cross-questions to expect:**
- *Why clamp `logit_scale` (e.g., `max=100.0`) during CLIP training?* -> Unclamped temperature keeps shrinking toward zero to sharpen softmax margins, destabilizing gradients.
- *Compare BLIP-2's Q-Former with LLaVA's connector for turning CLIP into a VLM.* -> BLIP-2 freezes CLIP + LLM and trains a cross-attention Q-Former to compress patches into 32 query tokens; LLaVA uses a simple 2-layer MLP projector and directly instruction-tunes the LLM, showing data quality often outweighs connector complexity.

**Trap:** Implementing CLIP loss with only row-wise cross-entropy (`loss_i2t`) or forgetting L2 normalization before dot products.

### [Hard] Contrast MAE and DINO/DINOv2 as self-supervised vision pretraining objectives. Which wins on frozen linear probing vs. end-to-end fine-tuning, and why?

**MAE** masks 75% of patches and reconstructs raw normalized pixels via an asymmetric encoder (visible 25% only) and lightweight decoder. Because pixel reconstruction forces the encoder to retain fine local geometry/color rather than purely high-level semantics, MAE often trails contrastive/distillation models on **frozen linear probing**—yet excels on **end-to-end fine-tuning** (especially detection/segmentation) because rich spatial detail survives. **DINO / DINOv2** uses self-distillation (student on local+global crops matching an EMA teacher on global crops with centering/Sharpening and KoLeo regularization): it learns high-level semantic invariance directly in the `[CLS]` and patch tokens, winning **frozen linear probing, k-NN retrieval, and emergent object segmentation** without fine-tuning.

**Cross-questions to expect:**
- *Why does MAE mask 75% of image patches when BERT masks only 15% of words?* -> Natural images have extreme spatial redundancy; at 15% masking a model interpolates missing patches trivially from immediate neighbors without learning object semantics.
- *How does DINO prevent representation collapse without SimCLR's negative pairs?* -> Exponential Moving Average (EMA) teacher updates, centering (subtracting batch mean teacher logits to prevent one dimension dominating), and temperature sharpening (preventing uniform outputs).

**Trap:** Assuming SimCLR/MAE/DINO all optimize the same downstream regime—linear-probe benchmarks favor contrastive/DINOv2 representations, whereas full fine-tuning on dense tasks heavily rewards MAE's pixel-level pretraining.

---

## 7. Takeaways & Connections

- **ViT vs. ConvNeXt:** ViTs give layer-1 global attention at $O((HW/P^2)^2)$ cost and need scale or pretraining; ConvNeXt and Swin recover linear $O(HW)$ scaling and spatial hierarchy.
- **Self-supervision chooses your downstream strength:** CLIP aligns images to language; MAE excels under full fine-tuning; DINOv2 excels on frozen features and dense correspondence.
- **Fix the silent PyTorch pitfalls:** use `weights=ResNet50_Weights.DEFAULT`, mask contrastive diagonals with `torch.finfo(logits.dtype).min`, and compute CLIP InfoNCE symmetrically.
- **Next in this module:** [03 — Object Detection and Segmentation](03-object-detection-and-segmentation.md) builds FPNs, YOLO/DETR, IoU/AP50, U-Net, and SAM onto these backbones.
- **Multimodal & Transfer deep dives:** [01 — Vision-Language Models & Document AI](../../ai-engineering/16-multimodal-and-voice-ai/01-vision-language-models-and-document-ai.md) and [10 — Transfer Learning](../05-deep-learning-core/10-transfer-learning.md).
