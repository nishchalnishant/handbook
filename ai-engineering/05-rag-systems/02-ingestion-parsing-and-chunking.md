---
module: "05 — RAG Systems"
topic: "Ingestion, Parsing & Chunking"
subtopic: "CDC & Idempotent Upserts, Layout-Aware Parsing, Chunking Strategies, and Contextual Retrieval"
prerequisites:
  - "01-rag-architecture-and-when-to-use-it.md"
  - "../08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md"
difficulty: "intermediate"
tags:
  - "ingestion"
  - "parsing"
  - "chunking"
  - "contextual-retrieval"
  - "parent-child"
  - "cdc"
status: "unread"
---
# Ingestion, Parsing & Chunking

```mermaid
flowchart LR
    SRC["Sources + Webhooks / CDC"] --> DIFF{"Doc Content Hash Changed?"}
    DIFF -->|"No"| SKIP["Skip (Update ACL Only If Changed)"]
    DIFF -->|"Yes"| PARSE["Layout-Aware Parse (PDF / Tables / OCR)"]
    PARSE --> CHUNK["Structure-Aware Chunk + Stable IDs"]
    CHUNK --> CTX["Prepend Context Header (Title Path / Contextual Summary)"]
    CTX --> IDEM["Diff Chunk Hashes: Upsert Changed, Delete Orphaned"]
    IDEM --> IDX["Vector + BM25 Index & Parent Doc Store"]
```

## 1. The Problem & Intuition

Most teams obsess over which LLM or vector database to use while feeding garbage into their index. In production, **parsing and chunking are where most RAG quality is lost**:
- A naive PDF text extractor scrambles two-column layouts, destroys table row/column alignment, and drops scanned charts entirely.
- Splitting blindly every 500 characters cuts sentences and tables in half, stripping pronouns (`"It costs $50/seat"`) from their subject (`"Enterprise Plan"`).
- Re-ingesting modified documents without stable chunk IDs and delete propagation leaves orphaned, outdated chunks floating in the index forever.

## 2. First-Principles Mechanics & Math

Imagine cutting a textbook every 500 characters with scissors: a cut mid-sentence separates a pronoun (`"It expires in 30 days"`) from its subject (`"Enterprise SSO token"`), and a cut mid-table leaves numbers without column headers. Production ingestion prevents those blind cuts with incremental diffing, layout-aware parsing, and structure-preserving chunking.

### Connectors, CDC, Content Hashing & Idempotency

Production ingestion runs incrementally rather than re-embedding everything nightly:
1. **Change Detection:** Combine cursor polling (`updated_since`), push webhooks/CDC streams, and a **weekly full reconciliation** (webhooks drop events, and deletes are frequently missed).
2. **Hierarchical Content Hashing:** Hash the raw/normalized document first (`doc_hash`). If `doc_hash` matches and only `acl` changed, patch metadata without re-embedding! If `doc_hash` changed, chunk deterministically with stable IDs (`f"{doc_id}:{section_ix}:{chunk_ix}"` or `f"{doc_id}:{chunk_hash}"`), compare `{chunk_id: chunk_hash}` against the doc store:
   - **Unchanged chunks:** Skip embedding.
   - **New/modified chunks:** Embed and upsert.
   - **Removed chunks (`old_ids - new_ids`):** Delete from *both* the vector index and BM25 index (mandatory for accuracy and GDPR/ACL compliance).

### Layout-Aware Parsing

| Format | Recommended Tools | Critical Failure Modes |
|---|---|---|
| **PDF** | Docling, Unstructured (`hi_res`), Marker, LlamaParse, Azure Doc Intel, AWS Textract | Multi-column reading order scrambled; repeated page headers/footers polluting every chunk; scanned pages lacking text layer (need OCR/VLM) |
| **HTML** | `trafilatura`, `readability-lxml` | Navigation bars/footers inflating vectors; hidden CSS text (`display:none`) carrying **prompt injections** |
| **Tables** | Parse to Markdown/HTML intact; load large tables into SQL | Splitting a table mid-row severs column headers from cell values |
| **DOCX / PPTX** | `python-docx`, Docling | Missing slide speaker notes or embedded diagrams |

### Chunking Strategies & The Precision–Context Tradeoff

The chunk is the unit of retrieval. Smaller chunks ($200\text{–}350$ tokens) have sharp, single-topic embeddings (high retrieval precision) but lack surrounding context. Larger chunks ($800\text{–}1500$ tokens) preserve context but average over multiple topics, diluting vector similarity.

Let chunk token size be $C$, overlap be $O$ ($O < C$, typically $10\text{–}20\%$ of $C$), and document length be $L_{\text{doc}}$. The number of chunks produced is:
$$N_{\text{chunks}} = \left\lceil \frac{\max(L_{\text{doc}} - C,\; 0)}{C - O} \right\rceil + 1$$
And the **embedding/storage overhead factor** from overlap is $\frac{C}{C - O}$ (e.g., $O = 0.2 C \implies 1.25\times$ tokens).

| Strategy | Mechanism | When to Use | Tradeoff |
|---|---|---|---|
| **Fixed-size + overlap** | Split every $C$ tokens (not chars!) with stride $C - O$ | Uniform prose baseline | Cuts mid-sentence and mid-table |
| **Recursive character/token** | Try `\n\n` $\to$ `\n` $\to$ `. ` $\to$ ` ` until $\le C$ | General default for unstructured text | Ignores semantic section hierarchy |
| **Structure-aware** | Split by Markdown/HTML headings; keep code blocks & tables atomic | Docs, wikis, manuals, specs | Very long sections still need sub-splitting |
| **Semantic chunking** | Embed sentences; split when adjacent cosine similarity dips below threshold | Structureless transcripts/essays | Slow at ingest (1 embed per sentence); sensitive to threshold tuning |
| **Parent-child (small-to-big)** | Index small child chunks ($150\text{–}250$ tok) pointing to `parent_id`; return parent ($1\text{K–}2\text{K}$ tok) to LLM | Resolves precision vs. context tension | Extra hydration lookup in doc store; larger prompt context |
| **Contextual retrieval** | Prepend LLM-generated doc-situating summary ($50\text{–}100$ tok) to chunk **before** embedding & BM25 | Orphan chunks missing subject/company/year ("Revenue grew 3%...") | 1 LLM call per chunk at ingest (cheap via **prompt caching** of the full doc!) |
| **Late chunking** | Run long-context encoder (8K) over the *entire document* first, then mean-pool token hidden states per chunk span | Preserves cross-chunk coreference ("it", "the policy") without LLM ingest cost | Requires long-context bi-encoder ($8\text{K}+$ tokens); fails on docs exceeding encoder max length |

**Zero-cost baseline win:** Always prepend deterministic breadcrumbs (`"{doc_title} > {h1} > {h2}\n\n{chunk_text}"`) before embedding and BM25 indexing—it eliminates many orphan-chunk misses at zero LLM cost.

## 3. Worked Numerical Example

Suppose you ingest **10,000 technical manuals**, average **$12{,}000$ tokens/doc** ($120\text{M}$ total tokens), using **$C = 400$ token chunks** with **$O = 80$ token overlap** ($20\%$):

1. **Chunk Count & Token Expansion:**
   - Stride $= C - O = 400 - 80 = 320$ tokens.
   - Chunks per doc $= \lceil (12{,}000 - 400) / 320 \rceil + 1 = \lceil 36.25 \rceil + 1 = 37 + 1 = \mathbf{38\text{ chunks/doc}}$.
   - Total chunks $= 10{,}000 \times 38 = \mathbf{380{,}000\text{ chunks}}$.
   - Total tokens to embed (with $400$ tokens/chunk) $= 380{,}000 \times 400 = \mathbf{152\text{M tokens}}$ ($1.27\times$ raw corpus size due to overlap).

2. **Contextual Retrieval Cost With vs. Without Prompt Caching:**
   Suppose an LLM adds a $60$-token contextual prefix per chunk. Each call feeds the full $12{,}000$-token doc + $400$-token chunk prompt.
   Pricing: $p_{\text{in}} = \$1.00 / 1\text{M}$ (uncached), $p_{\text{cache\_write}} = \$1.25 / 1\text{M}$, $p_{\text{cache\_read}} = \$0.10 / 1\text{M}$ ($90\%$ off), $p_{\text{out}} = \$5.00 / 1\text{M}$.
   - **Without prompt caching:** $38$ chunks $\times 12{,}400$ input tokens $= 471{,}200$ input tokens/doc $\implies 4.71\text{B}$ input tokens total $= \mathbf{\$4{,}712}$ input + $(22.8\text{M} \times \$5.00 = \$114)$ output $= \mathbf{\$4{,}826}$.
   - **With prompt caching** (chunk 1 writes the $12{,}000$-token doc prefix; chunks 2–38 read it from cache):
     - Per doc input cost $= 12{,}000(1.25) + 37 \times 12{,}000(0.10) + 38 \times 400(1.00) = \$0.015 + \$0.0444 + \$0.0152 = \$0.0746/\text{doc}$.
     - Total across 10,000 docs $= \$746\text{ (input)} + \$114\text{ (output)} = \mathbf{\$860}$ (**5.6$\times$ cheaper**, roughly $\$0.086$ per manual!).
   - Anthropic reported contextual embeddings + contextual BM25 + reranking cut retrieval failures by **~67%** in their benchmarks.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import hashlib
from dataclasses import dataclass

@dataclass
class Chunk:
    id: str
    doc_id: str
    parent_id: str
    text: str
    content_hash: str

def chunk_section(doc_id: str, title: str, section_path: list[str], body: str,
                  tokenize, detokenize, max_tokens: int = 400, overlap: int = 60) -> list[Chunk]:
    """Structure-aware token chunking with breadcrumb header and deterministic hashes."""
    header = f"{title} > {' > '.join(section_path)}\n\n"
    header_toks = len(tokenize(header))
    budget = max(max_tokens - header_toks, 64)
    stride = max(budget - overlap, 32)

    tokens = tokenize(body)
    chunks: list[Chunk] = []
    parent_id = f"{doc_id}:{'/'.join(section_path)}"

    for idx, start in enumerate(range(0, max(len(tokens), 1), stride)):
        window = tokens[start : start + budget]
        full_text = header + detokenize(window)
        c_hash = hashlib.sha256(full_text.encode("utf-8")).hexdigest()[:16]
        chunks.append(Chunk(
            id=f"{parent_id}:{idx}",
            doc_id=doc_id,
            parent_id=parent_id,
            text=full_text,
            content_hash=c_hash,
        ))
        if start + budget >= len(tokens):
            break
    return chunks

def sync_document(doc_id: str, new_chunks: list[Chunk], store, vector_index, embed_batch):
    """Idempotent diff-based upsert + delete propagation for orphaned chunks."""
    new_map = {c.id: c for c in new_chunks}
    old_hashes: dict[str, str] = store.get_chunk_hashes(doc_id)

    to_delete = list(old_hashes.keys() - new_map.keys())
    to_upsert = [c for cid, c in new_map.items() if old_hashes.get(cid) != c.content_hash]

    if to_upsert:
        vecs = embed_batch([c.text for c in to_upsert])
        vector_index.upsert(to_upsert, vecs)
        store.upsert(to_upsert)
    if to_delete:
        vector_index.delete(to_delete)
        store.delete(to_delete)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Production Fix |
|---|---|---|---|
| **Character count instead of token count** | Dense text or code silently truncates inside encoder (`max_tokens=512`) | `2000 chars` of code/JSON can exceed `700+` BPE tokens | Always measure chunk sizes using the **embedding model's actual tokenizer** |
| **Missing delete propagation** | Edited/deleted docs keep surfacing stale answers | Upserting new chunks without deleting `old_ids - new_ids` | Track `{chunk_id: hash}` per `doc_id`; delete diff + run weekly full-sync |
| **Table split across chunk boundary** | Queries return row 14 without column headers; numbers lose meaning | Fixed/recursive splitter cuts inside Markdown/HTML tables | Keep tables atomic (or repeat header row across sub-table chunks / store summary + SQL) |
| **Orphan chunks ("It applies to Tier 2")** | Retrieval misses or mixes up products/versions | Pronoun/entity context lived in the heading 2 paragraphs earlier | Prepend `title > section_path` deterministically or use Contextual Retrieval / late chunking |
| **Hidden HTML / PDF prompt injection** | Malicious text inside scraped pages hijacks LLM output | Raw HTML scraped without stripping hidden DOM/comments | Sanitize HTML with `trafilatura`, strip hidden text, isolate chunks in XML tags |

**What breaks first in practice:** Broken PDF parsing (garbled multi-column order and shredded tables) and **stale/orphaned chunks** from non-idempotent ingestion jobs. Verify parser output visually on 20 real, ugly documents (scanned forms, multi-column financial tables) *before* tuning retrieval hyperparameters.

## 6. Interview Angles

### Q1 (Easy): Why does chunk size create a precision–context tradeoff, and how does parent-child (small-to-big) chunking solve it?
- **Answer:** A chunk is the unit of both *vector similarity matching* and *LLM context*. Small chunks (150–250 tokens) focus on a single fact, so their embeddings match narrow queries cleanly (high retrieval precision), but they omit surrounding caveats and definitions. Large chunks (1,000–1,500 tokens) give the LLM rich context, but their embeddings average over multiple subtopics, lowering similarity scores. **Parent-child chunking** decouples the two: you embed and search small child chunks (150–250 tokens), each storing a `parent_id`, and hydrate the larger parent section (1K–2K tokens) to pass to the LLM.
- **Cross-questions to expect:**
  - *What happens if 5 retrieved child chunks all belong to the same parent section?* → Deduplicate by `parent_id` before hydrating; otherwise you waste context budget passing the same 1,500-token section five times.
  - *When is sentence-window retrieval better than fixed parent sections?* → On unstructured prose (transcripts, novels) lacking clean heading boundaries—index individual sentences and expand $\pm 3$ neighboring sentences at read time.
- **Trap:** Assuming 512 tokens with 50-token overlap is universally optimal, or measuring chunk size in characters instead of the embedder's tokenizer.

### Q2 (Medium): Explain Contextual Retrieval vs. Late Chunking. When would you pick each?
- **Answer:** Both solve the "orphan chunk" problem where a chunk (`"Revenue rose 3%"`) lacks document-level entities (`"Acme Corp Q3 2025"`). **Contextual Retrieval** runs an LLM at ingest over `(whole_doc, chunk)` to generate a 50–100 token situating prefix prepended before *both* dense embedding and BM25 indexing—making it cheap via prompt caching of the document prefix and boosting *both* semantic and lexical search. **Late Chunking** feeds the entire document through a long-context bi-encoder (e.g., 8K tokens) *first*, so every token's hidden state attends to the whole document, and then mean-pools token states per chunk span—costing zero LLM calls at ingest, though it doesn't add explicit keywords for BM25 and fails if the doc exceeds the embedder's context limit.
- **Cross-questions to expect:**
  - *Why does Contextual Retrieval help BM25 so much, not just vector search?* → Prepending `"This chunk is from Acme's 2025 Q3 10-Q filing..."` injects the exact entity and year tokens into the chunk text so BM25 matches queries like `"Acme 2025 Q3 revenue"`.
  - *What is the zero-LLM-cost approximation of Contextual Retrieval?* → Prepending deterministic metadata breadcrumbs (`doc_title > h1 > h2`) to every chunk.
- **Trap:** Calling Contextual Retrieval "too expensive" without accounting for prefix prompt caching, or forgetting that Late Chunking requires a long-context embedding model and gives no BM25 lift.

### Q3 (Hard): Design an idempotent ingestion pipeline for 5M enterprise documents (Confluence, Drive, PDFs) where documents are edited, renamed, deleted, and have changing ACLs.
- **Answer:** Maintain a canonical **Document & Chunk Metadata Store** (Postgres) alongside the Vector + BM25 indexes: (1) Connectors ingest via CDC/webhooks + cursor polling + weekly full reconciliation (to catch missed deletes). (2) Parse with layout-aware pipelines (Docling/Unstructured) into a normalized schema; failed parses go to a Dead-Letter Queue while retaining the previous live version. (3) Compute `doc_content_hash` and `acl_hash` separately: if only `acl_hash` changed, update vector/BM25 payload ACLs in place without re-chunking or re-embedding! (4) When content changes, chunk deterministically (`id = f"{doc_id}:{section}:{ix}"`), diff `{chunk_id: chunk_hash}` against Postgres, embed/upsert only changed chunks, and delete `old_ids - new_ids` from both indexes. (5) On document deletion, delete all associated chunk IDs synchronously or via high-priority queue.
- **Cross-questions to expect:**
  - *Why separate `doc_content_hash` from `acl_hash`?* → When an employee joins or leaves a Google Drive folder, ACLs change on 100,000 unchanged PDFs; re-embedding those 100,000 PDFs would waste thousands of dollars and clog the embedding queue for hours.
  - *What happens if a worker crashes mid-update after upserting new chunks but before deleting old chunks?* → Make the diff transaction idempotent and run chunk deletes *after* upserts (so the doc never disappears mid-flight), recording the completed `doc_version` in Postgres only once both vector and BM25 writes succeed.
- **Trap:** Using random UUIDs for chunk IDs on every re-ingest (creates duplicate ghost chunks on every edit) or relying solely on webhooks without periodic full-sync delete reconciliation.

## 7. Takeaways & Connections

- **Fix parsing and chunking before tuning prompts:** Use layout-aware parsers for PDFs/tables and measure chunk budgets in the embedder's tokens.
- **Solve the precision–context tradeoff** with structure-aware chunks + breadcrumb headers, parent-child hydration, or prompt-cached Contextual Retrieval.
- **Build idempotent, diff-based ingestion:** Hash document content and ACLs separately, upsert only changed chunks, and propagate deletes across both vector and BM25 stores.
- **Next:** [Hybrid Search & Reranking](03-hybrid-search-and-reranking.md) combines dense vectors with BM25, RRF, and cross-encoder/ColBERT reranking.
- **Related:** [Production Embedding & Migration Pipelines](../04-embeddings-and-vector-search/05-production-embedding-and-migration-pipelines.md) and [GraphRAG & Multimodal RAG](06-graphrag-and-multimodal-rag.md).
