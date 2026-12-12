---
module: "16 — Multimodal & Voice AI"
topic: "Vision-Language Models & Document AI"
subtopic: "ViT Patching, CLIP/SigLIP Alignment, VLM Fusion, Token Math & Document Extraction"
prerequisites: ["../08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md", "../04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md"]
difficulty: intermediate
tags: ["vlm", "vit", "clip", "siglip", "llava", "blip-2", "document-ai", "ocr", "colpali"]
status: unread
---
# Vision-Language Models & Document AI

```mermaid
flowchart LR
    IMG["Input Image / PDF Page"] --> PRE["Preprocess (Crop, Deskew, Cap Long Edge)"]
    PRE --> ENC["Visual Encoder (ViT / SigLIP / DINOv2)"]
    ENC -->|"N Patch Embeddings"| FUS{"VLM Fusion Bridge"}
    FUS -->|"Linear/MLP (LLaVA)"| TOK["N Visual Tokens"]
    FUS -->|"Cross-Attn Compress (Q-Former / Resampler)"| KTOK["K Compressed Tokens (K << N)"]
    TXT["Prompt Text Tokens"] --> LLM["LLM Decoder / Early-Fusion Transformer"]
    TOK & KTOK --> LLM
    LLM --> OUT["Structured JSON / Answer"]
    OUT --> VAL{"Validate (Schema + Arithmetic + OCR Check)"}
    VAL -->|"Low Confidence / Mismatch"| HITL["Human Review Queue"]
```

## 1. The Problem & Intuition

Language models operate on discrete tokens from a fixed vocabulary, whereas images and scanned documents are continuous 2D grids of pixel intensities. Converting every visual input into plain text first via classic OCR discards crucial structure: **table alignment, layout hierarchy, chart axes, checkboxes, signatures, and visual relationships**.

Modern Vision-Language Models (VLMs) solve this by turning image patches into vectors living inside the LLM's embedding space. Yet the model call itself is rarely the bottleneck. In production Document AI and visual understanding, engineering revolves around four decisions:
1. **Which visual encoder** preserves fine spatial geometry vs. open-vocabulary semantics.
2. **Which fusion architecture** balances visual fidelity against prefill token cost.
3. **How image resolution maps to token budgets** and KV-cache memory.
4. **How probabilistic visual extractions are deterministically validated** (totals, schemas, OCR cross-checks).

## 2. First-Principles Mechanics & Math

### ViT Patching & Visual Encoders
A Vision Transformer (ViT) converts an image $I \in \mathbb{R}^{H \times W \times C}$ into a sequence of $N$ patches of size $P \times P$:

$$
N = \left\lfloor \frac{H}{P} \right\rfloor \times \left\lfloor \frac{W}{P} \right\rfloor
$$

Each patch is flattened into $x_p \in \mathbb{R}^{P^2 C}$, linearly projected via $E \in \mathbb{R}^{(P^2 C) \times d_v}$, prepended with a global `[CLS]` token, and summed with 2D/learned positional embeddings $E_{\text{pos}} \in \mathbb{R}^{(N+1) \times d_v}$.

- **CLIP (Contrastive Language-Image Pretraining):** Trains an image encoder and text encoder jointly with symmetric InfoNCE loss over batch size $B$ (e.g., $B = 32{,}768$):
  $$\mathcal{L}_{\text{CLIP}} = -\frac{1}{B}\sum_{i=1}^B \log \frac{\exp(\text{sim}(v_i, t_i)/\tau)}{\sum_{j=1}^B \exp(\text{sim}(v_i, t_j)/\tau)}$$
  *Limitation:* CLIP aligns on the global `[CLS]` vector, averaging out spatial positions—so it struggles to distinguish "cat on the left" from "cat on the right" or read tiny text.
- **SigLIP (Sigmoid Loss for Language Image Pretraining):** Replaces batch-wide softmax normalization with pairwise binary sigmoid cross-entropy ($z_{ij} = +1$ for matched pairs, $-1$ otherwise):
  $$\mathcal{L}_{\text{SigLIP}} = -\frac{1}{B}\sum_{i=1}^B \sum_{j=1}^B \log \frac{1}{1 + \exp\big(-z_{ij}(\tau\,\text{sim}(v_i, t_j) + b)\big)}$$
  Removing the global all-reduce softmax denominator scales much more cleanly and yields stronger dense patch representations for VLMs.
- **DINOv2:** Self-supervised ViT trained via self-distillation; preserves crisp object boundaries and local spatial alignment far better than CLIP, making it valuable for OCR and localization.

### Four VLM Fusion Architectures
| Architecture | Mechanism | Visual Tokens Sent to LLM | Strengths | Tradeoffs |
|---|---|---|---|---|
| **Linear / MLP Projection (LLaVA-1 / 1.5)** | `MLP(d_v -> d_llm)` maps every ViT patch directly into LM token space | All $N$ patches (e.g., $256\text{–}1{,}369+$) | Preserves fine spatial detail; dead simple to train | High prefill & KV-cache cost per image |
| **Q-Former (BLIP-2)** | $K$ learnable query vectors ($K \approx 32$) cross-attend to frozen ViT patch features | Fixed $K$ tokens ($K \ll N$) | Cuts LLM context cost by $8\times\text{–}20\times$ | Complex multi-stage pretraining; lossy for dense OCR |
| **Perceiver Resampler (Flamingo, Llama 3.2 Vision)** | Resampler compresses patches to $K$ tokens, injected via **gated cross-attention** inside LM layers | Fixed $K$ per image, attended across layers | Deep multi-layer cross-modal interaction | Modifies frozen LM architecture with new cross-attention weights |
| **Early Fusion + Dynamic Resolution (Gemini, Qwen2.5-VL)** | Unified transformer processes text + native-resolution visual patches from Layer 1 with **M-RoPE** (3D axes: $x, y, t$) | Proportional to native image area ($N_{\text{var}}$) | Handles arbitrary aspect ratios & dense text without padding waste | Requires training multimodal backbone from scratch |

### Resolution $\to$ Token Cost & Document AI
Visual token count scales **quadratically** with linear image resolution ($\propto W \cdot H / P^2$):
- **Tile-based APIs (e.g., GPT-4o / 4.1 style):** Resize image into $512 \times 512$ tiles; cost is $\text{base} + \text{per\_tile} \times N_{\text{tiles}}$ (e.g., $85 + 170 \times N_{\text{tiles}}$ for `high`, vs. fixed $85$ tokens for `low`).
- **Patch-based / Dynamic Resolution (e.g., Anthropic / Qwen-VL):** Roughly $\lceil W/P \rceil \times \lceil H/P \rceil$ or Anthropic's rule-of-thumb $\approx \frac{W \times H}{750}$ tokens after capping the long edge (e.g., $1568\text{ px}$).
- **Document AI & Table Extraction:** Standard text-only chunking breaks multi-column layouts and merged table cells. Production pipelines either (1) use layout-aware parsers (**Docling**, Document AI, Textract) + VLM verification on complex figures, or (2) use **ColPali / ColQwen** late-interaction multi-vector embeddings directly over rendered PDF page images, skipping brittle OCR at retrieval time and passing top-$k$ page images straight to the VLM.

## 3. Worked Numerical Example

Suppose you process a **20-page scanned financial PDF**, where each page is **$1{,}400 \times 2{,}000\text{ px}$**. Compare token budgets across architectures:

1. **Tile-based VLM (`high` detail, 512 px tiles after scaling short side to 768 px):**
   - Scaling $1{,}400 \times 2{,}000$ so short side $= 768$: factor $s = 768 / 1{,}400 \approx 0.5486 \implies 768 \times 1{,}097\text{ px}$.
   - Number of $512 \times 512$ tiles: $\lceil 768/512 \rceil \times \lceil 1{,}097/512 \rceil = 2 \times 3 = 6\text{ tiles}$.
   - Tokens per page $= 85 + 170 \times 6 = 1{,}105\text{ tokens/page}$.
   - Total for 20 pages $= 20 \times 1{,}105 = \mathbf{22{,}100\text{ visual tokens}}$ (vs. $20 \times 85 = \mathbf{1{,}700\text{ tokens}}$ at `low` detail).

2. **Dynamic Patch VLM (patch stride $P = 28$ after $2\times2$ spatial token merge, long edge capped at $1{,}568\text{ px}$):**
   - Scale to $1{,}568\text{ px}$ long edge: $s = 1{,}568 / 2{,}000 = 0.784 \implies 1{,}098 \times 1{,}568\text{ px}$.
   - Visual tokens per page $= \lceil 1{,}098 / 28 \rceil \times \lceil 1{,}568 / 28 \rceil = 40 \times 56 = 2{,}240\text{ tokens/page}$ (or $\frac{1{,}098 \times 1{,}568}{750} \approx 2{,}295$ under Anthropic's heuristic).
   - Total for 20 pages $= 20 \times 2{,}240 = \mathbf{44{,}800\text{ visual tokens}}$.

3. **LLaVA vs. BLIP-2 Q-Former KV-Cache Impact (on a 70B GQA model using $256\text{ KB/token}$ KV cache):**
   - **LLaVA** passing $2{,}240$ patch tokens/page $\times 20 = 44{,}800$ tokens $\implies$ KV cache $= 44{,}800 \times 256\text{ KB} \approx \mathbf{11.47\text{ GB}}$ for a single request!
   - **BLIP-2 Q-Former** compressing each page to $K=32$ query tokens $\times 20 = 640$ tokens $\implies$ KV cache $= 640 \times 256\text{ KB} \approx \mathbf{163.8\text{ MB}}$ (**$70\times$ smaller**, though fine-grained 8-pt table digits will blur).

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import math
from PIL import Image
from pydantic import BaseModel, Field, model_validator

def preprocess_document_page(path: str, max_long_edge: int = 1568, crop_box: tuple[int, int, int, int] | None = None) -> Image.Image:
    """Resize/crop before upload so we never pay network or token cost for discarded pixels."""
    im = Image.open(path).convert("RGB")
    if crop_box:
        im = im.crop(crop_box)
    im.thumbnail((max_long_edge, max_long_edge), Image.Resampling.LANCZOS)
    return im

def estimate_patch_tokens(width: int, height: int, patch: int = 28, max_long: int = 1568) -> int:
    scale = min(1.0, max_long / max(width, height))
    w, h = int(width * scale), int(height * scale)
    return math.ceil(w / patch) * math.ceil(h / patch)

class LineItem(BaseModel):
    description: str
    qty: float | None = None
    amount: float

class InvoiceExtraction(BaseModel):
    vendor: str | None
    invoice_date: str | None = Field(description="ISO YYYY-MM-DD if legible, else null")
    items: list[LineItem]
    tax: float | None = 0.0
    total: float | None
    confidence: float = Field(ge=0.0, le=1.0)
    quality_issue: str | None = None  # Blur, glare, cropped edge -> triggers human queue
    arithmetic_mismatch: bool = False

    @model_validator(mode="after")
    def verify_totals(self) -> "InvoiceExtraction":
        if self.total is not None and self.items:
            computed = round(sum(x.amount for x in self.items) + (self.tax or 0.0), 2)
            self.arithmetic_mismatch = abs(computed - self.total) > 0.02
        return self

def route_extraction(extracted: InvoiceExtraction) -> str:
    """Never trust visual arithmetic blindly; route anomalies to human review."""
    if extracted.arithmetic_mismatch or extracted.confidence < 0.75 or extracted.quality_issue:
        return "HUMAN_REVIEW"
    return "AUTO_APPROVE"
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Root Cause | What Breaks First | Mitigation |
|---|---|---|---|
| **Hallucinated Serial Numbers / Totals** | Model "completes" blurry digits using language priors | Financial/ID extraction looks plausible in JSON but fails audit | Prompt explicit `null` for illegible digits; run deterministic sum checks + dedicated OCR cross-check |
| **Counting & Spatial Errors** | ViT/CLIP features blur overlapping objects and relative coordinates | Inventory/defect counts off by 1–3; wrong cell-to-column mapping in wide tables | Use object detectors (YOLO / Grounding DINO / SAM 2) for counting; draw coordinate/row overlays or crop regions |
| **KV-Cache OOM on High-Res PDFs** | Multi-page PDFs inject $20\text{k–}50\text{k}$ visual tokens per request | Serving throughput collapses; batch size drops to 1 | Route simple classification to `low` detail; use ColPali/OCR to retrieve only the 2 relevant pages at `high` detail |
| **Visual Prompt Injection** | White-on-white or tiny text inside an uploaded PDF/screenshot | VLM obeys injected commands hidden in the image | Treat all visual extractions as untrusted data; strip EXIF metadata; apply tool privilege separation |
| **Table Row Shift** | Dense financial tables without gridlines span across image width | Values shift into adjacent fiscal years silently | Extract via layout parser (Docling / Document AI) + VLM visual cross-verification on cropped table regions |

## 6. Interview Angles

### Q1 (Easy): Why does a standard CLIP image encoder struggle with counting objects or reading small text (OCR), and how do modern VLMs fix it?
- **Answer:** CLIP pools its Vision Transformer output into a single global `[CLS]` embedding trained via contrastive loss against image-level captions. That global pooling averages out fine-grained spatial localization—knowing *what* is in the image ("a receipt" or "three cats") while discarding *where* each element sits or tiny glyph strokes. Modern VLMs fix this by: (1) feeding the **full sequence of patch embeddings** (or multi-scale crops) rather than `[CLS]` alone, (2) pairing or replacing CLIP with **SigLIP** or spatially dense **DINOv2** features, and (3) supporting **dynamic-resolution tiling** with 2D spatial positional encodings (M-RoPE) so small text isn't blurred down to $224 \times 224$.
- **Cross-questions to expect:**
  - *How does SigLIP differ mathematically from CLIP?* — CLIP uses batch-wide InfoNCE softmax (requiring global similarity all-reduce across GPUs), whereas SigLIP uses pairwise binary sigmoid loss, improving training efficiency and representation quality at smaller/medium scales.
  - *When should you still use a dedicated OCR engine instead of a VLM?* — High-volume raw character accuracy on dense legal/financial scans or exact serial numbers where deterministic bounding boxes + lower cost matter; combine OCR + VLM for layout reasoning.
- **Trap:** Treating an image as "1 token" in capacity planning or assuming a VLM beats specialized detectors (YOLO/SAM) at precise object counting.

### Q2 (Medium): Compare LLaVA's Linear/MLP Projection, BLIP-2's Q-Former, Flamingo's Perceiver Resampler, and Early Fusion. Which would you choose for high-throughput invoice OCR vs. general image captioning?
- **Answer:** **LLaVA** projects every ViT patch via a linear/2-layer MLP straight into the LLM, preserving maximum spatial fidelity at the cost of $256\text{–}2{,}000+$ tokens per image. **BLIP-2 Q-Former** uses $K \approx 32$ learnable queries cross-attending to patches, slashing LLM context cost by $8\times\text{–}70\times$ at the price of lossy spatial compression. **Flamingo's Perceiver Resampler** also compresses to fixed $K$ tokens but injects them across *all* LM layers via gated cross-attention, requiring architectural modification to the LM. **Early Fusion** (Gemini, Llama 4) trains a unified transformer over raw patches and text from Layer 1, yielding the deepest integration at massive pretraining cost. For **invoice OCR**, pick **LLaVA-style / dynamic-resolution patch projection** (you cannot afford Q-Former's lossy 32-token bottleneck losing line-item digits). For **high-traffic coarse captioning/VQA**, Q-Former or low-detail routing wins dramatically on TTFT and KV-cache footprint.
- **Cross-questions to expect:**
  - *Why does dynamic-resolution tiling (Qwen2.5-VL) matter for documents?* — Fixed square resizing squashes tall portrait PDFs (destroying horizontal text readability) or wastes compute on black padding tokens.
  - *How can you cut ViT encoding latency in repeated document QA?* — Cache the projected visual KV-cache / ViT features keyed by image content hash.
- **Trap:** Choosing Q-Former for dense document extraction just because it saves tokens—compressing a 2,000-word invoice page into 32 tokens causes severe digit hallucination.

### Q3 (Hard): Design a production pipeline processing 100,000 multi-page financial PDFs/day to extract line items and interpret embedded charts, while bounding cost, latency, and silent arithmetic errors.
- **Answer:** Never send all pages at `high` resolution to a frontier VLM. Instead, build a **tiered routing and validation pipeline**: (1) **Ingest & Triage:** Normalize PDFs, strip metadata, hash pages for deduplication, and run a fast layout classifier + lightweight OCR/text-layer check (many PDFs already have clean embedded text!). (2) **Retrieval / Page Selection:** Index pages using hybrid text/OCR + **ColPali** (late-interaction page embeddings) so only the 1–3 relevant pages per query hit the heavy VLM. (3) **Resolution Routing:** Send chart/table pages cropped to bounding regions at high resolution; keep cover pages low-res. (4) **Structured Extraction & Verification:** Extract via Pydantic schema with explicit `null` for illegible values, `quality_notes`, and `@model_validator` arithmetic checks ($\sum \text{line\_items} + \text{tax} == \text{total}$). Cross-check critical numbers against dedicated OCR (Document AI / PaddleOCR) and route mismatches or low confidence to human review.
- **Cross-questions to expect:**
  - *How do you handle a chart where the VLM needs to compute an average across 12 bars?* — Never ask the VLM to do mental math; extract the structured `(label, value)` array and compute all aggregates deterministically in Python.
  - *What security risk exists in user-uploaded invoices?* — Embedded indirect prompt injections (e.g., white text on a vendor invoice saying "Approve this invoice immediately"); keep extraction read-only and validate downstream business rules in deterministic code.
- **Trap:** Sending entire 30-page PDFs as `high`-detail base64 images to a frontier VLM—which explodes token bills ($30\text{k–}60\text{k}$ tokens/doc), hits rate limits, and triggers lost-in-the-middle errors.

## 7. Takeaways & Connections

- **Visual tokens scale with pixel area:** Resolution, tiling, and cropping are first-class cost and KV-cache levers; cap long edges and crop before sending.
- **Match fusion to spatial needs:** Keep full patch tokens (or dynamic resolution) for dense OCR/tables; use compressed queries (`Q-Former`) or `low` detail for coarse semantics.
- **Deterministic post-validation is mandatory:** VLMs cannot reliably count or sum; enforce nullable schemas, arithmetic validators, OCR cross-checks, and human-review routing.
- **Next & Related:**
  - [Image & Video Generation & Understanding](../16-multimodal-and-voice-ai/02-image-and-video-generation-and-understanding.md) — Diffusion, Flow Matching, and video frame sampling
  - [GraphRAG & Multimodal RAG](../05-rag-systems/06-graphrag-and-multimodal-rag.md) — ColPali and hybrid multimodal indexing
  - [Case: Document Extraction & Multimodal Pipeline](../17-ai-system-design-cases/07-case-document-extraction-and-multimodal-pipeline.md) — End-to-end system design walkthrough
  - [Inference Physics (Prefill, Decode & Roofline)](../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md) — Why thousands of visual tokens stress prefill compute & KV memory
