---
module: "05 — RAG Systems"
topic: "GraphRAG & Multimodal RAG"
subtopic: "Knowledge Graph Extraction, Entity Resolution, Leiden Community Summaries, Table/Chart Parsing, and ColPali"
prerequisites:
  - "02-ingestion-parsing-and-chunking.md"
  - "03-hybrid-search-and-reranking.md"
difficulty: "advanced"
tags:
  - "graphrag"
  - "knowledge-graph"
  - "leiden-clustering"
  - "multimodal-rag"
  - "colpali"
  - "tables"
status: "unread"
---
# GraphRAG & Multimodal RAG

```mermaid
flowchart TB
    subgraph KG["GraphRAG Pipeline (Multi-Hop & Global Sensemaking)"]
      CH["Chunks"] --> EX["LLM Extract (Entities, Relations, Claims)"]
      EX --> ER["Entity Resolution (Dedupe + Merge + Provenance)"]
      ER --> G["Knowledge Graph + Leiden Communities"]
      G --> CS["Community Summaries"]
      Q1["Local Query"] --> LS["Entity Vector Entry -> 1-2 Hop Graph + Chunks"]
      Q2["Global Query"] --> GS["Map-Reduce over Community Summaries"]
    end
    subgraph MM["Multimodal RAG Pipeline (Tables, Charts, Scans)"]
      PDF["PDF / Slides / Images"] --> A["Path A: Layout Parse (Tables -> MD, VLM Captions -> Text Index)"]
      PDF --> B["Path B: Page Images -> ColPali Multi-Vector Visual Index"]
      A & B --> FUSE["Fuse + Crop Original Image Regions -> VLM Answer"]
    end
```

## 1. The Problem & Intuition

Standard text-chunk vector RAG fails structurally on two major classes of real-world enterprise knowledge:
1. **Relational & corpus-wide queries:**
   - *Global sensemaking:* `"What are the top 5 recurring risk themes across 5,000 customer escalation reports?"` No single chunk contains the corpus-wide summary.
   - *Structural multi-hop:* `"Which downstream services depend on a library maintained by the team hit by March's outage?"` No single chunk connects `Outage -> Service -> Team -> Library -> Downstream Service`.
2. **Non-prose & visually rich evidence:** Financial PDFs, architecture diagrams, slide decks, screenshots, and scanned invoices store critical numbers inside **tables, charts, and spatial layouts**. Plain `pypdf` extraction turns multi-column tables into scrambled numbers and loses plots completely.

**GraphRAG** turns entity relationships and hierarchical corpus themes into first-class traversable structures; **Multimodal RAG** preserves and retrieves visual and tabular evidence accurately.

## 2. First-Principles Mechanics & Math

To see why GraphRAG and Multimodal RAG exist, picture two questions flat text chunks cannot answer: *"Which teams depend on a library hit by March's outage?"* (the clues live across four separate docs that never share one paragraph) and *"What is Q3 revenue in this scanned chart?"* (an OCR text splitter scrambles numbers across columns). GraphRAG turns scattered entity links into a connected map, while Multimodal RAG lets retrieval inspect page pixels directly.

### GraphRAG: Build & Query Mechanics

1. **Graph Construction (Ingestion):**
   - **Schema-guided extraction:** Prompt an LLM per chunk to emit typed nodes `(name, type, description)` and directed edges `(source, relation, target, source_chunk_id)`. Retaining `source_chunk_id` provenance is essential for citations.
   - **Entity resolution (hardest step):** Merge surface variants (`"Payments Team"`, `"payments-team"`, `"Team Payments"`) via string normalization + embedding clustering + LLM confirmation; unmerged duplicates fragment graph degree and break traversal.
   - **Community detection (Leiden algorithm):** Partition graph $G = (V, E)$ into hierarchical communities by maximizing **modularity** $Q$:
     $$Q = \frac{1}{2m} \sum_{i,j} \left[A_{ij} - \frac{k_i k_j}{2m}\right] \delta(c_i, c_j)$$
     where $A_{ij}$ is edge weight, $k_i$ is node degree, $m$ is total edge weight, and $\delta(c_i, c_j)=1$ if nodes share a community. An LLM summarizes each community bottom-up into hierarchical **community summaries**.

2. **Two Query Modes:**
   - **Local Search (Entity-Centric):** Embed query $\to$ vector-match top-$k$ entity descriptions $\to$ expand 1–2 graph hops $\to$ pull linked source chunks + edge claims $\to$ generate answer. (Alternatively, **Text-to-Cypher** compiles exact counts/paths over Neo4j/FalkorDB with a read-only DB role.)
   - **Global Search (Map-Reduce):** Map the query across all community summaries at a chosen hierarchy level to produce partial scored answers, filter low-scoring partials, and reduce them into a corpus-wide synthesis.

3. **Cost & Lighter Alternatives:** Full Microsoft GraphRAG costs $10\text{–}50\times$ more at index time than embedding-only RAG (multiple LLM extraction/gleaning calls per chunk + community summarization) and struggles with incremental updates. **LightRAG** (dual-level key-value graph + vector retrieval) and **LazyGraphRAG** (defers community summarization to query time) cut build cost sharply.

### Multimodal RAG: Three Architectures

| Architecture | Mechanism | Strengths | Weaknesses |
|---|---|---|---|
| **A. Convert-to-Text** | Layout parser (Docling/Marker) $\to$ Markdown tables + VLM figure captions + Whisper ASR $\to$ standard hybrid text index | Reuses existing BM25 + dense + reranker stack; cheap queries | Ingest VLM captioning cost; captions can miss fine chart details |
| **B. Shared Multimodal Embeddings** | CLIP / SigLIP / Cohere Embed v4 / Jina CLIP map text & cropped images to one $\mathbb{R}^d$ vector space | Direct text-to-image lookup without captioning LLM calls | Weak on dense text inside full PDF pages (single vector compresses too much) |
| **C. Page-as-Image Late Interaction (ColPali / ColQwen)** | Feed rendered PDF page images directly into a Vision-Language encoder $\to$ store $P \approx 1{,}024$ patch vectors per page ($\mathbb{R}^{P \times 128}$) and score with ColBERT **MaxSim** | **Zero OCR/layout parsing pipeline**; preserves charts, tables, fonts, multi-column layout end-to-end | High vector storage (~1,024 vectors/page vs 1 per chunk); requires VLM at answer time |

$$\text{MaxSim}_{\text{ColPali}}(q, \text{page}) = \sum_{i=1}^{T_q} \max_{j=1}^{N_{\text{patches}}} \left(\hat{q}_i^\top \hat{p}_j\right)$$

**Practical hybrid sweet spot:** Use **Path A** (layout-aware Markdown tables + concise figure captions for retrieval) or **Path C (ColPali)** for visually complex PDFs, then **pass the cropped original page/figure image directly to a VLM** at answer time ("retrieve via text/patches, reason over original pixels").

## 3. Worked Numerical Example

Compare storage and indexing cost on a **10,000-page** enterprise financial & technical PDF corpus (average 500 text tokens/page $\approx 15{,}000$ chunks at 400 tokens with overlap, plus 2,000 figures):

1. **Standard Text Vector RAG:**
   - Embedding cost (`15,000 × 400 = 6M tokens` @ $\$0.02/1\text{M}$): **$\$0.12$**.
   - Vector storage (`15,000 × 1024 × 4 B`): **$61.4\text{ MB}$**.

2. **Full Microsoft GraphRAG (1 extraction + 1 gleaning pass/chunk + 500 community summaries):**
   - Extraction LLM tokens per chunk (~800 in, 300 out @ $\$1.00/1\text{M in}, \$4.00/1\text{M out}$):
     $15{,}000 \times 2 \text{ passes} \times (800 \cdot 10^{-6} \cdot \$1 + 300 \cdot 10^{-6} \cdot \$4) = 30{,}000 \times \$0.002 = \mathbf{\$60.00}$ (+ community summaries $\sim \$5 \implies \mathbf{\approx \$65}$—over **$500\times$** higher indexing cost than embeddings alone!).
   - Global search per query (map over 150 level-2 summaries of ~600 tokens each = 90K map input tokens + reduce): $\mathbf{\approx \$0.10\text{–}\$0.25/\text{query}}$ and 4–10s latency.

3. **ColPali Page-Image Index (10,000 pages, $N_{\text{patches}} = 1{,}024$ patch vectors/page, $d = 128$):**
   - Total patch vectors $= 10{,}000 \times 1{,}024 = \mathbf{10{,}240{,}000\text{ vectors}}$!
   - FP16 storage ($2\text{ B}$/dim): $10.24\text{M} \times 128 \times 2\text{ B} = \mathbf{2.62\text{ GB}}$ (vs $61\text{ MB}$ for text chunks—$43\times$ larger!).
   - With binary quantization ($1\text{ bit/dim} \implies 16\text{ B/patch}$) + rescore: $10.24\text{M} \times 16\text{ B} = \mathbf{163.8\text{ MB}}$ in RAM!
   - At query time, passing top-3 page images (~1,100 image tokens each) to a VLM costs ~3,300 input tokens ($\approx \$0.008/\text{query}$)—drastically cheaper than running complex OCR + VLM captioning on all 10,000 pages if only a subset are queried.

## 4. Minimal Code Pattern

```python
from collections import defaultdict

def graphrag_local_retrieve(query: str, entity_vector_search, kg_adj: dict,
                            chunk_store: dict, hops: int = 2, top_entities: int = 5) -> dict:
    """Local GraphRAG: vector entry on entity nodes -> bounded k-hop expansion -> provenance chunks."""
    seed_entities = entity_vector_search(query, k=top_entities)
    visited_nodes = {e["name"] for e in seed_entities}
    frontier = list(visited_nodes)
    collected_edges = []
    chunk_ids = set()

    for _ in range(hops):
        next_frontier = []
        for node in frontier:
            for rel, neighbor, src_chunk in kg_adj.get(node, []):
                collected_edges.append(f"({node}) -[{rel}]-> ({neighbor})")
                chunk_ids.add(src_chunk)
                if neighbor not in visited_nodes:
                    visited_nodes.add(neighbor)
                    next_frontier.append(neighbor)
        frontier = next_frontier[:25]  # fan-out cap prevents supernode explosion

    return {
        "triples": collected_edges[:40],
        "chunks": [chunk_store[cid] for cid in list(chunk_ids)[:8]],
    }

def col_maxsim_score(q_tokens, page_patches) -> float:
    """Late-interaction MaxSim between query token matrix [Tq, D] and page patches [Np, D]."""
    # q_tokens and page_patches are L2-normalized numpy arrays
    sim_matrix = q_tokens @ page_patches.T  # [Tq, Np]
    return float(sim_matrix.max(axis=1).sum())
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Production Fix |
|---|---|---|---|
| **Unresolved duplicate entities in KG** | Multi-hop paths silently break across `"AWS S3"` vs `"S3"` | Extraction creates fragmented nodes without entity resolution | Normalize aliases + embed/cluster nodes + link existing CMDB/CRM IDs first |
| **Supernode fan-out explosion** | 2-hop traversal pulls 10,000 edges from node `"Acme Corp"` | High-degree hub node explodes context window | Cap per-hop fan-out (`[:25]`), rank edges by query similarity or Personalized PageRank |
| **Incremental KG staleness** | Deleted or updated docs leave false graph edges behind | Rebuilding Leiden communities + summaries is expensive | Track `source_chunk_id` on every edge; delete/re-extract per changed chunk; consider LightRAG/LazyGraphRAG |
| **ColPali storage & multi-vector scale** | 1M pages $\times 1{,}024$ vectors $= 1\text{B}$ vectors blows RAM | Storing FP32/FP16 multi-vectors naively | Compress patch vectors with binary quantization / 2-bit PQ, or pool spatial $2\times 2$ patches |
| **Caption hallucination (Path A)** | VLM caption invents numbers from a blurry chart | Unconstrained caption prompt during ingest | Prompt *"Only state explicitly labeled numbers/axes"*, keep original image URI, pass cropped image to VLM at answer time |

**What breaks first in practice:** Teams adopt full Microsoft GraphRAG for standard Q&A where hybrid text RAG + contextual chunks would have scored 95% at $1/50$th the indexing cost—or they dump raw PDFs into text chunkers without preserving tables, losing all numeric accuracy. Always check whether **existing structured databases** (CMDBs, CRMs, SQL tables) already hold your entity graph before paying an LLM to re-extract one from prose!

## 6. Interview Angles

### Q1 (Easy): When does GraphRAG beat standard vector RAG, and when is it pure over-engineering?
- **Answer:** Standard vector RAG finds top-$k$ chunks that are locally similar to the query. GraphRAG wins on (1) **global corpus-wide sensemaking** (`"What are the main themes across 5,000 customer interviews?"`), where no single chunk holds the answer, and (2) **explicit multi-hop structural traversal** (`"Which teams depend on deprecated library X?"`) across disconnected documents. It is over-engineering for single-document lookups, narrow policy Q&A, or rapidly changing corpora with tight latency/indexing budgets—where hybrid BM25 + dense + reranking (and Text-to-SQL for structured counts) is cheaper, fresher, and easier to maintain.
- **Cross-questions to expect:**
  - *Explain Local Search vs. Global Search in GraphRAG.* → **Local** embeds the query to find seed entities, expands 1–2 hops along edges + linked provenance chunks, and answers entity-specific questions. **Global** runs map-reduce across precomputed Leiden **community summaries** to answer corpus-wide thematic questions without loading every chunk.
  - *If you already have a Postgres CRM or service catalog, should you extract a graph with an LLM?* → No—ingest deterministic structured records directly into graph edges first, and use LLM extraction only for unstructured gaps.
- **Trap:** Treating GraphRAG and Vector RAG as mutually exclusive—production GraphRAG is almost always **hybrid** (vector search finds entry entities/chunks, graph traversal expands relational context).

### Q2 (Medium): Why is entity resolution the hardest part of building a Knowledge Graph from text, and what breaks if you skip it?
- **Answer:** LLMs extract surface strings chunk-by-chunk (`"J. Smith"`, `"Jane Smith"`, `"VP Engineering"`). Without entity resolution, one real-world entity fragments into multiple disconnected nodes, severing multi-hop paths (Doc A links to `"Stripe API"` and Doc B links to `"Stripe Payments"`, so traversal never connects them) and skewing Leiden community clustering. Solving it requires canonicalizing names, clustering node embeddings + descriptions, merging with LLM confirmation, and preserving provenance (`source_chunk_ids`) for incremental updates and deletes.
- **Cross-questions to expect:**
  - *What happens when a source document is updated or deleted in GraphRAG?* → You must track `source_chunk_id` on every node/edge so stale edges can be removed without wiping merged nodes supported by other documents—and community summaries impacted by topology changes must be refreshed (a key reason LightRAG/LazyGraphRAG avoid eager full-corpus summarization).
  - *What is RAPTOR vs. GraphRAG?* → RAPTOR builds a recursive cluster-and-summarize *tree* over chunks (no entity/relation graph), great for hierarchical document summarization at lower extraction complexity.
- **Trap:** Ignoring provenance (`source_chunk_id`) on graph edges, making citations impossible and deletes corruptive.

### Q3 (Hard): Compare OCR/Layout-Parsing + VLM Captioning vs. ColPali for searching 500,000 complex PDF pages (tables, charts, multi-column layouts). Walk through the storage and retrieval tradeoffs.
- **Answer:** **Layout-parsing + captioning (Path A)** extracts Markdown tables and captions figures into a single text index (`~3–5` chunks/page $\approx 2\text{M}$ vectors $\approx 8\text{ GB}$ FP32 at 1024-d), giving fast, cheap hybrid BM25+dense querying—but brittle OCR/column-order failures can corrupt tables, and ingest VLM captioning of 500K pages takes days and thousands of dollars. **ColPali (Path C)** skips OCR/layout parsing entirely by encoding each rendered page image into $\sim 1{,}024$ 128-d patch vectors and scoring via ColBERT `MaxSim`. It handles visual layouts, plots, and scanned forms natively—at the cost of $500\text{K} \times 1{,}024 = 512\text{M}$ vectors ($\sim 262\text{ GB}$ FP32, or $\sim 8.2\text{ GB}$ binary-quantized!) and requiring a VLM at query time to read retrieved page images.
- **Cross-questions to expect:**
  - *Can you combine Path A and Path C?* → Yes: use cheap text extraction + BM25 for text-heavy pages, run ColPali on visually dense/scanned pages (or as a visual index fused with BM25 via RRF), and always pass the cropped page/figure image to a VLM for final reading.
  - *Why can't CLIP/SigLIP replace ColPali for PDF page retrieval?* → Standard CLIP compresses an entire dense page into a *single* vector, blurring fine text labels and table cells; ColPali's per-patch late interaction (`MaxSim`) lets individual query words match specific table headers or chart regions on the page.
- **Trap:** Assuming ColPali returns text chunks directly—it returns *page images*, so your generation stage must use a Vision-Language Model (VLM) capable of reading images.

## 7. Takeaways & Connections

- **GraphRAG shines for relationship traversal (Local) and corpus-wide themes (Global)** via Leiden community summaries—but costs $10\text{–}50\times$ more to build and maintain than vector indexes.
- **Use existing structured data before LLM extraction**, track `source_chunk_id` provenance on every edge, and invest heavily in entity resolution.
- **For Multimodal RAG, preserve table structure and visual fidelity:** Layout-aware Markdown + VLM captions for text stacks, **ColPali** for visually dense PDFs, and **VLM over original images** at answer time.
- **Next:** [Citations, Grounding & ACL Security](07-citations-grounding-and-acl-security.md) covers lost-in-the-middle context assembly, claim verification, abstention, and zero-leak ACL filtering.
- **Related:** [Vision-Language Models & Document AI](../16-multimodal-and-voice-ai/01-vision-language-models-and-document-ai.md) and [Case: Document Extraction & Multimodal Pipeline](../17-ai-system-design-cases/07-case-document-extraction-and-multimodal-pipeline.md).
