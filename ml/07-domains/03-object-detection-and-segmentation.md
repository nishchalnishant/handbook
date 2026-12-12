---
module: "07 — Domains"
topic: "Object Detection and Segmentation"
subtopic: "FPN, Anchor-Based vs. Anchor-Free vs. DETR Hungarian Matching, IoU & AP50 Trace, NMS vs. Soft-NMS, U-Net, Mask R-CNN, Mask2Former, and SAM"
prerequisites: ["02-cv-foundations-cnns-and-vits.md", "../06-architectures/01-cnn-and-resnet.md"]
difficulty: "intermediate"
tags: ["object-detection", "segmentation", "fpn", "yolo", "detr", "focal-loss", "iou", "ap50", "nms", "unet", "sam"]
status: "unread"
---
# Object Detection and Segmentation

```mermaid
flowchart LR
    IMG["Input Image"] --> BB["Backbone + FPN (P3..P7 Multi-Scale)"]
    BB --> DET{"Detection Head"}
    DET -->|"Two-Stage"| RPN["RPN + RoIAlign -> Class & Box"]
    DET -->|"One-Stage / Anchor-Free"| YOLO["Dense Grid + Focal Loss -> NMS / Soft-NMS"]
    DET -->|"Set Prediction"| DETR["Object Queries + Hungarian Matching (No NMS)"]
    BB --> SEG{"Segmentation Head"}
    SEG -->|"Semantic"| UNET["U-Net Skip Concat / ASPP"]
    SEG -->|"Instance / Panoptic"| MASK["Mask R-CNN / Mask2Former"]
    SEG -->|"Promptable"| SAM["SAM (Image Embed + Point/Box Prompt)"]
```

## 1. The Problem & Intuition

Image classification outputs a single label per image. Detection and segmentation must answer **where**—predicting a variable number of continuous bounding boxes or dense per-pixel masks across objects spanning $10\times 10$ pixels (distant pedestrians) to $600\times 600$ pixels (foreground vehicles).

Three structural problems drive every modern detection and segmentation design:
1. **Scale disappearance:** After $32\times$ CNN downsampling, a $16\times 16$ object shrinks to half a pixel and vanishes. **Feature Pyramid Networks (FPN)** fuse high-resolution early maps with semantically rich deep maps via top-down lateral connections.
2. **Extreme background imbalance:** Evaluating dense anchors over a feature map creates $\sim 100{,}000$ background negatives for every $10$ true objects. **Focal Loss** down-weights easy background negatives so rare foreground objects drive the gradient.
3. **Duplicate predictions & heuristic anchors:** Dense detectors emit dozens of overlapping boxes per object, requiring **NMS / Soft-NMS** post-processing and hand-tuned anchor priors. **Anchor-free heads** (YOLOv8, FCOS) drop anchors, and **DETR** drops both anchors and NMS by casting detection as set prediction with **Hungarian bipartite matching**.

---

## 2. First-Principles Mechanics

### Multi-Scale Backbone: Feature Pyramid Networks (FPN)

Early backbone layers ($C_2, C_3$, stride $4\text{–}8$) keep crisp coordinates for small objects but lack semantic context; deep layers ($C_5$, stride $32$) know semantics but lose spatial precision. **FPN** builds a top-down pyramid $P_5 \to P_4 \to P_3$: upsample $P_{k+1}$ by $2\times$, add a $1\times 1$ lateral projection of $C_k$, and apply a $3\times 3$ smoothing conv. Small objects match to fine levels ($P_3$); large objects match to coarse levels ($P_5$).

### Detection Paradigms: Two-Stage, One-Stage Anchor/Anchor-Free, and DETR

- **Two-Stage (Faster R-CNN):** Stage 1 runs a **Region Proposal Network (RPN)** over FPN maps to propose $\sim 1{,}000\text{–}2{,}000$ objectness boxes. Stage 2 extracts fixed-size features per proposal via **RoIAlign** (bilinear interpolation at exact floating-point coordinates—replacing integer-quantized RoIPooling) and predicts refined boxes + class logits. High recall on small/crowded objects; higher latency.
- **One-Stage Anchor-Based & Focal Loss (RetinaNet):** Predicts classes and anchor offsets directly in one pass. To stop $99.9\%$ easy background anchors from drowning foreground gradients, **Focal Loss** multiplies cross-entropy by $(1 - p_t)^\gamma$:
  $$\text{FL}(p_t) = -\alpha_t (1 - p_t)^\gamma \log(p_t)$$
  With $\gamma = 2$, an easy background anchor at $p_t = 0.9$ has its loss scaled down by $(1 - 0.9)^2 = 0.01$ ($100\times$ suppression), concentrating training on hard examples ($p_t = 0.1 \implies 0.81$).
- **Anchor-Free One-Stage (FCOS, CenterNet, YOLOv8):** Eliminates dataset-specific anchor aspect/scale hyperparameters by predicting distances $(l, t, r, b)$ from pixel centers directly with a decoupled classification/regression head and DFL (Distribution Focal Loss) box bounds.
- **DETR & Deformable DETR (Set Prediction):** Flattens image features into a Transformer sequence and feeds $N$ learned **object queries** into a decoder, outputting $N$ `(class, box)` slots directly. Training solves **Hungarian bipartite matching** (minimum-cost 1-to-1 assignment between the $N$ slots and $M$ ground-truth boxes combining class probability, L1 box error, and GIoU). Because each object gets assigned to exactly one slot, **NMS is eliminated**. Vanilla DETR converges slowly ($\sim 500$ epochs) because global attention starts uniform; **Deformable DETR** fixes this by attending only to $K=4$ learned reference offsets per head across FPN scales.

### IoU, NMS vs. Soft-NMS, and Average Precision (AP)

- **Intersection over Union (IoU):** $\text{IoU}(A, B) = \frac{|A \cap B|}{|A \cup B|}$. Training losses often use **GIoU / CIoU** because vanilla IoU has zero gradient when two boxes do not overlap.
- **NMS vs. Soft-NMS:** Standard NMS picks the highest-scoring box $M$ and hard-deletes any remaining box with $\text{IoU}(M, b_i) > \tau_{\text{nms}}$ (e.g., $0.5$). If two pedestrians stand closely overlapping ($\text{IoU} = 0.6$), standard NMS deletes the second person! **Soft-NMS** instead decays $b_i$'s confidence smoothly (e.g., Gaussian $s_i \leftarrow s_i \exp(-\text{IoU}^2 / \sigma)$), preserving occluded instances.
- **AP@0.50 vs. COCO mAP@[0.50:0.95]:** A prediction counts as TP if $\text{IoU} \ge \tau$ (and that ground-truth box hasn't already been claimed by a higher-confidence prediction—duplicates count as FP!). Rank detections by confidence descending, track cumulative Precision & Recall, and compute area under the monotonically interpolated PR curve. **AP50** checks $\tau = 0.50$; **COCO mAP** averages across $10$ thresholds $\tau \in \{0.50, 0.55, \dots, 0.95\}$, heavily penalizing sloppy box boundaries.

### Semantic, Instance, Panoptic, and Promptable Segmentation

| Task | Output Granularity | Canonical Architectures | Core Mechanism |
|---|---|---|---|
| **Semantic Segmentation** | Class ID per pixel (merges touching same-class objects) | **U-Net**, **DeepLabv3+** | U-Net **concatenates** encoder skips to upsampled decoder maps; DeepLab uses **ASPP** multi-rate dilated convs to keep resolution |
| **Instance Segmentation** | Unique mask per countable object ("things") | **Mask R-CNN**, **YOLACT** | Adds a parallel class-specific $K\times K$ mask branch over **RoIAlign** proposals |
| **Panoptic Segmentation** | Unifies countable "things" + amorphous "stuff" (sky, road) | **Mask2Former** | Uses masked cross-attention over $N$ queries to predict binary masks + classes uniformly |
| **Promptable Segmentation** | Zero-shot mask conditioned on points, boxes, or text | **SAM (Segment Anything)** | Heavy ViT-MAE image encoder (run once) + lightweight prompt encoder + two-way mask decoder ($<50\text{ ms}$ per click) |

---

## 3. Worked Numerical / Trace Example

### Part A: Exact Bounding Box IoU Calculation

Let ground-truth box $G = [10, 10, 50, 50]$ (`[x1, y1, x2, y2]`) and predicted box $P = [20, 20, 60, 60]$:
- Area$(G) = (50 - 10)(50 - 10) = 40 \times 40 = 1{,}600$.
- Area$(P) = (60 - 20)(60 - 20) = 40 \times 40 = 1{,}600$.
- Intersection: $x_1 = \max(10, 20) = 20,\; y_1 = \max(10, 20) = 20,\; x_2 = \min(50, 60) = 50,\; y_2 = \min(50, 60) = 50$.
- Area$(G \cap P) = (50 - 20)(50 - 20) = 30 \times 30 = 900$.
- Area$(G \cup P) = 1{,}600 + 1{,}600 - 900 = 2{,}300$.
- **IoU:** $\frac{900}{2{,}300} \approx 0.3913$. At $\tau = 0.50$, this prediction is a **False Positive** despite overlapping most of the center!

### Part B: Step-by-Step AP@0.50 Calculation

Suppose an evaluation image set contains **$M = 3$ ground-truth cars**, and our detector emits 5 predicted car boxes sorted by descending confidence (already matched against GT at $\text{IoU} \ge 0.50$):

| Rank | Confidence | IoU vs. Unclaimed GT | Match | Cum TP | Cum FP | Precision ($\text{TP}/\text{Rank}$) | Recall ($\text{TP}/3$) |
|---|---|---|---|---|---|---|---|
| 1 | `0.95` | `0.82` (GT #1) | **TP** | 1 | 0 | $1/1 = 1.000$ | $1/3 = 0.333$ |
| 2 | `0.88` | `0.65` (GT #1 again — duplicate!) | **FP** | 1 | 1 | $1/2 = 0.500$ | $1/3 = 0.333$ |
| 3 | `0.76` | `0.71` (GT #2) | **TP** | 2 | 1 | $2/3 = 0.667$ | $2/3 = 0.667$ |
| 4 | `0.60` | `0.39` ($< 0.50$) | **FP** | 2 | 2 | $2/4 = 0.500$ | $2/3 = 0.667$ |
| 5 | `0.45` | `0.58` (GT #3) | **TP** | 3 | 2 | $3/5 = 0.600$ | $3/3 = 1.000$ |

1. **Monotonic precision envelope** (taking $\max_{r' \ge r} P(r')$ from right to left):
   - At recall $1.000$: $\hat{P} = 0.600$
   - At recall $0.667$: $\hat{P} = \max(0.667, 0.600) = 0.667$
   - At recall $0.333$: $\hat{P} = \max(1.000, 0.667) = 1.000$
2. **All-point AP@0.50** (stepwise integration $\sum_k (R_k - R_{k-1}) \hat{P}_k$):
   $$\text{AP}_{50} = (0.333 - 0)(1.000) + (0.667 - 0.333)(0.667) + (1.000 - 0.667)(0.600) = 0.333 + 0.222 + 0.200 = 0.756$$
Notice how the single duplicate detection at rank 2 (failed NMS!) knocked precision at recall $0.667$ down from $1.00$ to $0.667$, costing over $11$ AP points.

---

## 4. Minimal Production / Reference Pattern

Replaces deprecated `fasterrcnn_resnet50_fpn(pretrained=True)` with `weights=FasterRCNN_ResNet50_FPN_Weights.DEFAULT`, alongside pure-PyTorch IoU and Soft-NMS post-processing.

```python
from __future__ import annotations

import torch
from torchvision.models.detection import (
    FasterRCNN_ResNet50_FPN_Weights,
    fasterrcnn_resnet50_fpn,
)


def load_faster_rcnn_detector(score_thresh: float = 0.5) -> torch.nn.Module:
    """Modern torchvision detection weights API (no deprecated pretrained=True)."""
    weights = FasterRCNN_ResNet50_FPN_Weights.DEFAULT
    model = fasterrcnn_resnet50_fpn(
        weights=weights,
        box_score_thresh=score_thresh,
    )
    model.eval()
    return model


def box_iou_matrix(boxes_a: torch.Tensor, boxes_b: torch.Tensor) -> torch.Tensor:
    """Computes pairwise IoU between (N, 4) and (M, 4) [x1, y1, x2, y2] tensors."""
    lt = torch.maximum(boxes_a[:, None, :2], boxes_b[None, :, :2])
    rb = torch.minimum(boxes_a[:, None, 2:], boxes_b[None, :, 2:])
    wh = (rb - lt).clamp(min=0.0)
    inter = wh[..., 0] * wh[..., 1]

    area_a = (boxes_a[:, 2] - boxes_a[:, 0]) * (boxes_a[:, 3] - boxes_a[:, 1])
    area_b = (boxes_b[:, 2] - boxes_b[:, 0]) * (boxes_b[:, 3] - boxes_b[:, 1])
    union = area_a[:, None] + area_b[None, :] - inter
    return inter / union.clamp(min=1e-9)


def soft_nms(
    boxes: torch.Tensor,
    scores: torch.Tensor,
    sigma: float = 0.5,
    score_thresh: float = 0.05,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Gaussian Soft-NMS: decays overlapping box scores instead of hard-deleting crowded objects."""
    boxes = boxes.clone()
    scores = scores.clone()
    keep_idx: list[int] = []
    remaining = torch.arange(boxes.size(0), device=boxes.device)

    while remaining.numel() > 0:
        best_pos = int(torch.argmax(scores[remaining]))
        best_idx = int(remaining[best_pos])
        if float(scores[best_idx]) < score_thresh:
            break
        keep_idx.append(best_idx)

        mask = torch.ones(remaining.numel(), dtype=torch.bool, device=boxes.device)
        mask[best_pos] = False
        remaining = remaining[mask]
        if remaining.numel() == 0:
            break

        ious = box_iou_matrix(boxes[best_idx : best_idx + 1], boxes[remaining]).squeeze(0)
        decay = torch.exp(-(ious * ious) / sigma)
        scores[remaining] = scores[remaining] * decay

    idx_tensor = torch.tensor(keep_idx, dtype=torch.long, device=boxes.device)
    return idx_tensor, scores[idx_tensor]
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Missing small objects (`AP_S ≈ 0.05`)** | Large objects detect cleanly; small distant items are missed completely | Input resized aggressively (e.g., $4000\to 640$) or detector lacks fine FPN level $P_2/P_3$ | Train at higher resolution / tiled slicing (SAHI), add $P_2$ FPN head, use focal loss |
| **Hard NMS suppressing crowded objects** | Recall drops in dense retail shelves, cells, or pedestrian crowds | Overlapping instances exceed `iou_thresh=0.5` and get hard-deleted | Switch to **Soft-NMS**, tune class-aware IoU threshold, or use **DETR** |
| **RoIPooling mask jitter** | Instance masks shift by 1–3 pixels relative to object borders | Integer rounding in legacy RoIPooling breaks sub-pixel alignment | Use **RoIAlign** (bilinear sampling) or query-based Mask2Former |
| **Pixel-accuracy mirage in segmentation** | Model reports 96% pixel accuracy while completely missing lesions/defects | Background accounts for $>95\%$ of pixels | Evaluate **mIoU** and **Dice / F1** per foreground class; train with Dice + Focal Loss |
| **Label cost explosion** | Labeling budget exhausted before reaching target recall | Commissioned pixel polygons when bounding boxes or SAM-assisted labeling would suffice | Formulate at lowest granularity needed; use **SAM** human-in-the-loop pre-labeling |

**What breaks first in practice:** Teams deploy a detector trained on standard $640 \times 640$ COCO images onto $4\text{K}$ warehouse/drone cameras and wonder why small defects vanish—downsampling $3840 \to 640$ ($6\times$) shrinks a $24\times 24$ defect down to $4 \times 4$ pixels before the first conv even runs! Second, using **pixel accuracy** on imbalanced medical or industrial segmentation masks hides total failure on the positive class; **Dice + Focal loss** and **mIoU** are mandatory.

---

## 6. Interview Angles

### [Easy] Explain the difference between semantic, instance, and panoptic segmentation, and when you would refuse segmentation in favor of detection.

Semantic segmentation predicts a class per pixel without separating adjacent instances of the same class (two touching cars merge into one `"car"` blob). Instance segmentation detects and produces a separate mask per countable object (`"things"`), ignoring amorphous background (`"stuff"`). Panoptic segmentation unifies both so every pixel gets a semantic label and countable objects also get unique instance IDs. Refuse segmentation whenever axis-aligned bounding boxes solve the downstream decision (shelf presence, pedestrian counting when unoccluded)—pixel polygon annotation costs roughly $10\text{–}15\times$ more than bounding boxes and inference memory/latency is substantially heavier.

**Cross-questions to expect:**
- *Why does U-Net concatenate encoder skip features instead of adding them like ResNet?* -> Concatenation preserves all raw high-resolution edge/boundary channels alongside upsampled semantic channels, rather than overwriting them in a sum.
- *Why is pixel accuracy misleading for medical tumor segmentation?* -> A trivial all-background predictor achieves 98% pixel accuracy if the tumor covers 2% of pixels; use mIoU or Dice coefficient.

**Trap:** Conflating semantic and instance segmentation as "harder vs. easier" rather than distinct output schemas (unable to count touching instances vs. instance-aware).

### [Medium] How does Focal Loss solve one-stage detector failure, and why does RoIAlign outperform RoIPooling in Mask R-CNN?

One-stage detectors score $\sim 100{,}000$ dense locations per image against $<100$ foreground objects. Under standard cross-entropy, millions of easy background negatives ($p_t > 0.9$) accumulate tiny losses that collectively overwhelm the rare foreground gradient. Focal Loss adds $(1 - p_t)^\gamma$: at $\gamma = 2$, $p_t = 0.9$ is suppressed $100\times$ ($0.01$), focusing updates on ambiguous boundary boxes and true objects. Meanwhile, RoIPooling snaps floating-point proposal coordinates to integer grid cells before max-pooling—introducing sub-pixel quantization misalignment that scarcely hurts box classification but visibly shifts pixel masks. **RoIAlign** removes quantization and samples 4 regular points per bin via bilinear interpolation.

**Cross-questions to expect:**
- *Why does `AP@0.50 = 0.82` paired with `AP@[0.50:0.95] = 0.41` indicate a localization bottleneck?* -> The model finds and classifies objects roughly ($\text{IoU} \ge 0.5$), but predicted box edges are too loose to survive $\text{IoU} \ge 0.75\text{–}0.95$.
- *When would you pick Soft-NMS over standard NMS?* -> In crowded scenes (retail shelves, dense traffic, microscopy cells) where true distinct objects routinely overlap at $\text{IoU} \in [0.4, 0.7]$.

**Trap:** Calling Focal Loss a "class weighting trick like inverse frequency." Inverse frequency $\alpha_t$ balances class *counts*; $(1 - p_t)^\gamma$ balances example *hardness* (easy vs. hard).

### [Hard] Explain DETR's set-prediction formulation, why it eliminates NMS, and how Deformable DETR fixes its training speed and small-object recall.

DETR encodes flattened spatial CNN/ViT features through a Transformer encoder, then decodes $N$ learned object queries into $N$ `(class, box)` predictions in parallel. During training, the **Hungarian algorithm** computes a minimum-cost 1-to-1 bipartite matching between the $N$ predictions and $M$ ground-truth objects (unmatched slots map to `no-object`). Because the loss explicitly rewards predicting **one** high-confidence slot per object and penalizes duplicates as `no-object` false positives, DETR learns deduplication end-to-end and needs **no NMS**. Vanilla DETR struggles on small objects and takes $\sim 500$ epochs because global cross-attention over $H\times W$ keys starts near-uniform and cannot scale to high-res $P_3$ FPN maps; **Deformable DETR** restricts each query to attend to a small fixed set ($K=4$) of learned offset coordinates across multi-scale FPN levels, restoring $10\times$ faster convergence and strong `AP_S`.

**Cross-questions to expect:**
- *What breaks if the number of objects in a scene exceeds DETR's fixed query count $N$ (e.g., $N=100$)?* -> DETR cannot emit more than $N$ detections per image; crowded scenes require raising $N$ or switching to dense/tiled detectors.
- *How does SAM (Segment Anything) achieve interactive sub-50 ms mask generation?* -> It runs the heavy ViT-H image encoder *once* per image, then caches the embedding so lightweight prompt cross-attention runs in milliseconds per user click/box.

**Trap:** Saying DETR uses Hungarian matching at inference time. Hungarian matching is strictly a **training-time label assignment** step (ground truth doesn't exist at inference!).

---

## 7. Takeaways & Connections

- **FPN solves scale**, **Focal Loss solves easy-negative domination**, **RoIAlign solves sub-pixel misalignment**, and **Soft-NMS / DETR solves duplicate-box crowding suppression**.
- **Know the metric traps:** check `AP_S` alongside overall `mAP`, inspect `AP@0.50` vs. `AP@[0.50:0.95]` to separate classification vs. localization error, and use **mIoU/Dice** (not pixel accuracy) on segmentation.
- **Previous lesson:** [02 — CV Foundations: CNNs and ViTs](02-cv-foundations-cnns-and-vits.md) covers ConvNeXt, ViT, Swin, CLIP, MAE, and DINOv2 backbones.
- **Related deep dives:** [01 — Vision-Language Models & Document AI](../../ai-engineering/16-multimodal-and-voice-ai/01-vision-language-models-and-document-ai.md) and [01 — Classification, Regression & Ranking Metrics](../04-evaluation/01-classification-regression-ranking-metrics.md).
