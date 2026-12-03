"""Lab 04 - Hybrid retrieval: chunking, BM25, dense, RRF, rerank, citation check.

    BM25(q, d) = sum_t IDF(t) * tf*(k1+1) / (tf + k1*(1 - b + b*|d|/avgdl))
    IDF(t)     = ln(1 + (N - n_t + 0.5) / (n_t + 0.5))
    RRF(d)     = sum_over_rankers 1 / (k + rank_i(d))       (k = 60)

BM25 nails exact terms (error codes, SKUs); dense nails fuzzy/paraphrase overlap.
RRF fuses by *rank*, so you never have to calibrate BM25 scores against cosines.

Pairs with: ../07-rag-systems/02-ingestion-parsing-and-chunking.md,
            ../07-rag-systems/03-hybrid-search-and-reranking.md,
            ../07-rag-systems/07-citations-grounding-and-acl-security.md
"""
from __future__ import annotations

import math
import re
import zlib
from collections import Counter
from dataclasses import dataclass
from typing import Any, Hashable, Sequence

import numpy as np


# --------------------------------------------------------------- chunking
@dataclass
class Chunk:
    id: str
    heading: str
    text: str


def _split_long_paragraph(para: str, max_chars: int, overlap: int) -> list[str]:
    """Word-boundary splitter with character overlap for paragraphs > max_chars."""
    if len(para) <= max_chars:
        return [para]
    words = para.split()
    pieces: list[str] = []
    cur: list[str] = []
    cur_len = 0
    for w in words:
        add_len = len(w) + (1 if cur else 0)
        if cur and cur_len + add_len > max_chars:
            chunk_str = " ".join(cur)
            pieces.append(chunk_str)
            if overlap > 0:
                tail: list[str] = []
                tail_len = 0
                for prev_w in reversed(cur):
                    step = len(prev_w) + (1 if tail else 0)
                    if tail and tail_len + step > overlap:
                        break
                    tail.append(prev_w)
                    tail_len += step
                cur = list(reversed(tail))
                cur_len = sum(len(x) for x in cur) + max(0, len(cur) - 1)
            else:
                cur, cur_len = [], 0
        cur.append(w)
        cur_len += len(w) + (1 if len(cur) > 1 else 0)
    if cur:
        pieces.append(" ".join(cur))
    return pieces


def chunk_markdown(
    text: str,
    max_chars: int | str = 240,
    overlap: int = 40,
    *,
    doc_id: str = "doc",
    max_words: int | None = None,
) -> list[Chunk]:
    """Structure-aware markdown chunker: preserves headings and paragraph boundaries.

    Supports both:
      - `chunk_markdown(text, max_chars=240, overlap=40)`
      - `chunk_markdown(doc_id, md_text, max_words=60)`
    """
    if isinstance(max_chars, str):
        eff_doc_id = text
        md = max_chars
        eff_max_chars = 240
    else:
        eff_doc_id = doc_id
        md = text
        eff_max_chars = max_chars

    chunks: list[Chunk] = []
    heading, buf = "", []

    def flush(carry_overlap: bool = False) -> None:
        if not buf:
            return
        joined = " ".join(buf)
        chunks.append(Chunk(f"{eff_doc_id}#{len(chunks)}", heading, joined))
        buf.clear()
        if carry_overlap and overlap > 0 and max_words is None:
            tail = joined[-overlap:].lstrip()
            # Avoid cutting inside the first word of the overlap slice.
            if len(joined) > overlap and not joined[-overlap - 1].isspace() and " " in tail:
                tail = tail.split(" ", 1)[1]
            if tail:
                buf.append(tail)

    for block in re.split(r"\n\s*\n", md.strip()):
        block = block.strip()
        if not block:
            continue
        if block.startswith("#"):
            flush(carry_overlap=False)
            heading = block.lstrip("# ").strip()
            continue
        if max_words is not None:
            if buf and sum(len(b.split()) for b in buf) + len(block.split()) > max_words:
                flush(carry_overlap=False)
            buf.append(block)
        else:
            for piece in _split_long_paragraph(block, eff_max_chars, overlap):
                cand_len = sum(len(b) for b in buf) + len(buf) + len(piece)
                if buf and cand_len > eff_max_chars:
                    flush(carry_overlap=True)
                buf.append(piece)
    flush(carry_overlap=False)
    return chunks


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_\-]+", text.lower())


# ------------------------------------------------------------------- BM25
class BM25Index:
    """BM25 lexical retriever from scratch (Okapi defaults: k1=1.5, b=0.75)."""

    def __init__(self, docs: Sequence[str], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self.tf = [Counter(tokenize(d)) for d in docs]
        self.len = np.array([sum(c.values()) for c in self.tf], dtype=float)
        self.avgdl = float(self.len.mean()) if len(self.len) and self.len.mean() > 0 else 1.0
        df = Counter(t for c in self.tf for t in c)
        n = len(docs)
        # The "1 +" inside ln keeps IDF positive even for terms in most docs.
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: str) -> np.ndarray:
        s = np.zeros(len(self.tf), dtype=float)
        for t in set(tokenize(query)):
            if t not in self.idf:
                continue
            for i, c in enumerate(self.tf):
                f = c.get(t, 0)
                if f:
                    norm = f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avgdl)
                    s[i] += self.idf[t] * f * (self.k1 + 1) / norm
        return s

    def search(self, query: str, top_k: int = 5) -> list[tuple[int, float]]:
        s = self.scores(query)
        order = rank_of(s)[:top_k]
        return [(idx, float(s[idx])) for idx in order]


BM25 = BM25Index


# ------------------------------------------------------------------ dense
class CharNgramVectorizer:
    """Offline deterministic dense retriever via hashed char n-grams + optional SentenceTransformer hook.

    Not full semantics, but captures morphological/fuzzy overlap (`refund` ~ `refunds` ~ `refunded`),
    using crc32 so embeddings are deterministic across Python processes without network downloads.
    """

    def __init__(self, dim: int = 256, n: int = 3, st_model_name: str | None = None) -> None:
        self.dim = dim
        self.n = n
        self._st_model = None
        if st_model_name is not None:
            try:
                from sentence_transformers import SentenceTransformer  # optional hook

                self._st_model = SentenceTransformer(st_model_name)
            except ImportError:
                self._st_model = None

    def embed_one(self, text: str) -> np.ndarray:
        if self._st_model is not None:
            vec = np.asarray(self._st_model.encode(text, normalize_embeddings=True), dtype=float)
            return vec
        v = np.zeros(self.dim, dtype=float)
        s = f" {' '.join(tokenize(text))} "
        for i in range(max(0, len(s) - self.n + 1)):
            v[zlib.crc32(s[i : i + self.n].encode()) % self.dim] += 1.0
        norm = np.linalg.norm(v)
        return v / norm if norm else v

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=float)
        return np.stack([self.embed_one(t) for t in texts])

    def scores(self, query: str, doc_vecs: np.ndarray) -> np.ndarray:
        return doc_vecs @ self.embed_one(query)


_DEFAULT_VECTORIZER = CharNgramVectorizer()


def embed(text: str, dim: int = 256, n: int = 3) -> np.ndarray:
    if dim == _DEFAULT_VECTORIZER.dim and n == _DEFAULT_VECTORIZER.n:
        return _DEFAULT_VECTORIZER.embed_one(text)
    return CharNgramVectorizer(dim=dim, n=n).embed_one(text)


def dense_scores(query: str, doc_vecs: np.ndarray) -> np.ndarray:
    return doc_vecs @ embed(query, dim=doc_vecs.shape[1])


# -------------------------------------------------------------- fusion etc.
def rank_of(scores: np.ndarray) -> list[int]:
    """Doc indices best-first; stable tie-break by index."""
    return sorted(range(len(scores)), key=lambda i: (-scores[i], i))


def reciprocal_rank_fusion(
    ranked_lists: Sequence[Sequence[Hashable]],
    k: int = 60,
) -> list[tuple[Hashable, float]]:
    """RRF(d) = sum_r 1 / (k + rank_r(d)). k=60 damps top-rank dominance without score calibration."""
    fused: dict[Hashable, float] = {}
    for ranking in ranked_lists:
        for r, doc in enumerate(ranking, start=1):
            fused[doc] = fused.get(doc, 0.0) + 1.0 / (k + r)
    return sorted(fused.items(), key=lambda kv: (-kv[1], kv[0]))


rrf = reciprocal_rank_fusion


def _overlap_score(query: str, chunk: Chunk) -> float:
    q = set(tokenize(query))
    d = set(tokenize(chunk.heading + " " + chunk.text))
    return len(q & d) / len(q | d) if (q | d) else 0.0


def keyword_overlap_rerank(query: str, candidates: Sequence[Chunk]) -> list[Chunk]:
    """Stand-in for a cross-encoder: Jaccard token overlap over query and (heading + text)."""
    indexed = sorted(enumerate(candidates), key=lambda pair: (-_overlap_score(query, pair[1]), pair[0]))
    return [c for _, c in indexed]


def rerank(query: str, chunks: Sequence[Chunk], candidate_ids: Sequence[int]) -> list[int]:
    return sorted(candidate_ids, key=lambda i: (-_overlap_score(query, chunks[i]), i))


class HybridRetriever:
    def __init__(self, chunks: list[Chunk], vectorizer: CharNgramVectorizer | None = None) -> None:
        self.chunks = chunks
        self.vectorizer = vectorizer or _DEFAULT_VECTORIZER
        texts = [c.heading + " " + c.text for c in chunks]
        self.bm25 = BM25Index(texts)
        self.vecs = self.vectorizer.encode(texts)

    def search(self, query: str, k: int = 3, pool: int = 6, mode: str = "hybrid") -> list[Chunk]:
        bm = rank_of(self.bm25.scores(query))
        de = rank_of(self.vectorizer.scores(query, self.vecs))
        if mode == "bm25":
            order = bm
        elif mode == "dense":
            order = de
        else:
            fused = [int(d) for d, _ in reciprocal_rank_fusion([bm[:pool], de[:pool]])][:pool]
            order = rerank(query, self.chunks, fused)
        return [self.chunks[i] for i in order[:k]]


# -------------------------------------------------------------- citations
_CITATION_RE = re.compile(r"\[\[([^\]]+)\]\]|\[([A-Za-z0-9_.\-]+(?:#\d+)?)\]")


def extract_citations(answer: str) -> list[str]:
    """Extract `[[doc_id]]` or `[doc_id]` citations in order of appearance."""
    return [m.group(1) or m.group(2) for m in _CITATION_RE.finditer(answer)]


def check_citations(answer: str, retrieved: Sequence[Chunk]) -> tuple[bool, list[str]]:
    """Every citation in `answer` must belong to `retrieved`. Catches fabricated citations."""
    cited = extract_citations(answer)
    allowed = {c.id for c in retrieved}
    bad = [c for c in cited if c not in allowed]
    return (len(cited) > 0 and not bad), bad


def grounded_answer_and_verify(query: str, chunks: Sequence[Chunk]) -> dict[str, Any]:
    """Synthesize an extractive grounded answer citing `[chunk.id]` and verify all citations."""
    if not chunks:
        return {"query": query, "answer": "Insufficient context.", "cited_ids": [], "valid": False, "invalid_citations": []}
    ranked = keyword_overlap_rerank(query, chunks)
    top = ranked[0]
    answer = f"{top.heading}: {top.text} [{top.id}]"
    cited = extract_citations(answer)
    valid, bad = check_citations(answer, chunks)
    return {
        "query": query,
        "answer": answer,
        "cited_ids": cited,
        "valid": valid,
        "invalid_citations": bad,
    }


DOC = """
# Refund policy

Customers may request a refund within 30 days of purchase. Refunds above 500 USD need manager approval.

## Shipping

Standard shipping takes 5 to 7 business days. Error code E-4021 means the carrier address check failed.

# Account security

Enable two-factor authentication from the settings page. Lost devices can be revoked by the support team.

# Billing

Invoices are issued monthly. Failed payments are retried three times over seven days.
"""


def demo() -> None:
    chunks = chunk_markdown("kb", DOC, max_words=30)
    print("chunks:", [(c.id, c.heading) for c in chunks])
    r = HybridRetriever(chunks)
    for q in ["what does error E-4021 mean", "shipped invoice", "billing invoice refund"]:
        print(f"\nQ: {q}")
        for mode in ("bm25", "dense", "hybrid"):
            print(f"  {mode:6s} ->", [c.id for c in r.search(q, k=2, mode=mode)])

    got = r.search("refund approval limit", k=2)
    grounded = grounded_answer_and_verify("refund approval limit", got)
    print("\ngrounded:", grounded["answer"], "| valid:", grounded["valid"])
    ok, bad = check_citations("Made up [kb#99].", got)
    print("fabricated citation ok:", ok, "bad:", bad)


if __name__ == "__main__":
    demo()
