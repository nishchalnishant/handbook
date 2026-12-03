---
module: "AI Engineering"
topic: "Interview Prep"
subtopic: "Coding Interview Patterns"
prerequisites: ["../00-overview/01-what-is-ai-engineering.md", "../labs/README.md"]
difficulty: "advanced"
tags: ["interview-prep", "coding-patterns", "pytorch", "python"]
status: "unread"
---

# Coding Interview Patterns

This guide covers the **9 core coding patterns** requested in AI Engineering technical screens and take-home assignments. Each pattern features clean, interviewer-ready Python/PyTorch skeletons, time/space complexity notes, edge-case bug warnings, and direct links to the runnable labs in `../labs/`.

---

## 1. BPE Tokenizer from Scratch
- **What it tests:** String manipulation, frequency counting, greedy pair merging, UTF-8 round-trip safety.
- **Runnable Lab:** [Labs 01 (`01_bpe_tokenizer.py`)](../labs/01_bpe_tokenizer.py)

```python
from typing import Dict, List, Tuple
import re

class BPETokenizerFromScratch:
    def __init__(self):
        self.vocab: Dict[int, bytes] = {}
        self.merges: Dict[Tuple[int, int], int] = {}
        self.special_tokens: Dict[str, int] = {}

    def train(self, texts: List[str], vocab_size: int, special_tokens: List[str] = None):
        # 1. Initialize base byte vocab (256 bytes)
        vocab = {idx: bytes([idx]) for idx in range(256)}
        merges = {}
        
        # Register special tokens if any
        next_id = 256
        if special_tokens:
            for st in special_tokens:
                self.special_tokens[st] = next_id
                vocab[next_id] = st.encode("utf-8")
                next_id += 1

        # Convert text to list of integers
        splits = [list(text.encode("utf-8")) for text in texts]
        
        while len(vocab) < vocab_size:
            # Count pair frequencies
            stats = {}
            for chunk in splits:
                for p in zip(chunk[:-1], chunk[1:]):
                    stats[p] = stats.get(p, 0) + 1
            if not stats:
                break
            
            best_pair = max(stats, key=stats.get)
            new_id = next_id
            next_id += 1
            
            merges[best_pair] = new_id
            vocab[new_id] = vocab[best_pair[0]] + vocab[best_pair[1]]
            
            # Apply merge across splits
            splits = [self._merge_pair(chunk, best_pair, new_id) for chunk in splits]

        self.vocab = vocab
        self.merges = merges

    def _merge_pair(self, ids: List[int], pair: Tuple[int, int], idx: int) -> List[int]:
        new_ids = []
        i = 0
        while i < len(ids):
            if i < len(ids) - 1 and ids[i] == pair[0] and ids[i+1] == pair[1]:
                new_ids.append(idx)
                i += 2
            else:
                new_ids.append(ids[i])
                i += 1
        return new_ids
```
- **Time/Space Complexity:** Training is $O(\text{vocab\_size} \cdot |D| \cdot L)$; Space is $O(|V| + |D| \cdot L)$.
- **Interview Trap:** Forgetting to handle multi-byte UTF-8 characters correctly by operating on raw bytes (`bytes.encode("utf-8")`) rather than Python strings.

---

## 2. Scaled Dot-Product + Causal MHA + RoPE + GQA + KV Cache
- **What it tests:** Tensor shapes, batched matrix multiplication, rotary embeddings, incremental inference decoding.
- **Runnable Lab:** [Labs 02 (`02_attention_rope_gqa_kv_bert_gpt.py`)](../labs/02_attention_rope_gqa_kv_bert_gpt.py)

```python
import math
from typing import Optional, Tuple
import torch
import torch.nn as nn

class MinimalGQAWithKVCache(nn.Module):
    def __init__(self, d_model: int, n_heads: int, n_kv_heads: int):
        super().__init__()
        self.d_model = d_model
        self.n_heads = n_heads
        self.n_kv_heads = n_kv_heads
        self.head_dim = d_model // n_heads
        self.num_queries_per_kv = n_heads // n_kv_heads

        self.q_proj = nn.Linear(d_model, n_heads * self.head_dim, bias=False)
        self.k_proj = nn.Linear(d_model, n_kv_heads * self.head_dim, bias=False)
        self.v_proj = nn.Linear(d_model, n_kv_heads * self.head_dim, bias=False)
        self.out_proj = nn.Linear(d_model, d_model, bias=False)

    def forward(self, x: torch.Tensor, past_kv: Optional[Tuple[torch.Tensor, torch.Tensor]] = None):
        B, S, _ = x.shape
        q = self.q_proj(x).view(B, S, self.n_heads, self.head_dim).transpose(1, 2)
        k = self.k_proj(x).view(B, S, self.n_kv_heads, self.head_dim).transpose(1, 2)
        v = self.v_proj(x).view(B, S, self.n_kv_heads, self.head_dim).transpose(1, 2)

        if past_kv is not None:
            past_k, past_v = past_kv
            k = torch.cat([past_k, k], dim=-2)
            v = torch.cat([past_v, v], dim=-2)
        current_kv = (k, v)

        # GQA expansion of KV heads
        if self.n_kv_heads < self.n_heads:
            k = k.repeat_interleave(self.num_queries_per_kv, dim=1)
            v = v.repeat_interleave(self.num_queries_per_kv, dim=1)

        # Scaled dot-product attention
        scores = torch.matmul(q, k.transpose(-1, -2)) / math.sqrt(self.head_dim)
        if S > 1:  # Causal mask for prefill
            mask = torch.full((S, S), float("-inf"), device=x.device)
            mask = torch.triu(mask, diagonal=1)
            scores = scores + mask

        attn = torch.softmax(scores, dim=-1)
        out = torch.matmul(attn, v).transpose(1, 2).contiguous().view(B, S, self.d_model)
        return self.out_proj(out), current_kv
```
- **Time/Space Complexity:** Prefill $O(S^2 d)$; Decode $O(S d)$ per token; KV Cache memory $O(B \cdot S \cdot L \cdot n_{kv} \cdot d_h)$.
- **Interview Trap:** Failing to call `.contiguous()` before `.view()` after `.transpose(1, 2)`, leading to invalid memory strides and corrupted tensor shapes.

---

## 3. Temperature / Top-K / Top-P Sampling + KV Budget Calculator
- **What it tests:** Logits manipulation, numerical stability, cumulative probability mass sorting.
- **Runnable Lab:** [Labs 02 & 06](../labs/02_attention_rope_gqa_kv_bert_gpt.py)

```python
import torch
import torch.nn.functional as F

def sample_next_token(logits: torch.Tensor, temperature: float = 1.0, top_k: int = 0, top_p: float = 0.0) -> torch.Tensor:
    if temperature == 0.0:
        return torch.argmax(logits, dim=-1, keepdim=True)
    
    logits = logits / temperature
    
    # Top-K filtering
    if top_k > 0:
        indices_to_remove = logits < torch.topk(logits, top_k)[0][..., -1, None]
        logits[indices_to_remove] = float('-inf')
        
    # Top-P (Nucleus) filtering
    if 0.0 < top_p < 1.0:
        sorted_logits, sorted_indices = torch.sort(logits, descending=True, dim=-1)
        cumulative_probs = torch.cumsum(F.softmax(sorted_logits, dim=-1), dim=-1)
        
        # Remove tokens with cumulative probability above top_p
        sorted_indices_to_remove = cumulative_probs > top_p
        # Shift mask to keep at least one token
        sorted_indices_to_remove[..., 1:] = sorted_indices_to_remove[..., :-1].clone()
        sorted_indices_to_remove[..., 0] = False
        
        indices_to_remove = sorted_indices_to_remove.scatter(dim=-1, index=sorted_indices, src=sorted_indices_to_remove)
        logits[indices_to_remove] = float('-inf')
        
    probs = F.softmax(logits, dim=-1)
    return torch.multinomial(probs, num_samples=1)

def calculate_kv_cache_bytes(batch_size: int, seq_len: int, num_layers: int, num_kv_heads: int, head_dim: int, bytes_per_param: int = 2) -> int:
    # KV cache stores both Key and Value tensors for every layer
    return 2 * batch_size * seq_len * num_layers * num_kv_heads * head_dim * bytes_per_param
```
- **Interview Trap:** Applying Top-K filtering *after* Softmax instead of raw logits (mathematically equivalent for Top-K, but breaks Top-P cumulative thresholding).

---

## 4. Cosine Top-K + BM25 + Reciprocal Rank Fusion (RRF)
- **What it tests:** IR fusion mechanics, ranking algorithms, score-free normalization.
- **Runnable Lab:** [Labs 04 (`04_hybrid_bm25_rrf_rag.py`)](../labs/04_hybrid_bm25_rrf_rag.py)

```python
from typing import List, Dict, Any

def reciprocal_rank_fusion(
    bm25_results: List[Dict[str, Any]], 
    dense_results: List[Dict[str, Any]], 
    k: int = 60
) -> List[Dict[str, Any]]:
    rrf_scores: Dict[str, float] = {}
    doc_lookup: Dict[str, Dict[str, Any]] = {}

    for rank, doc in enumerate(bm25_results, start=1):
        doc_id = doc["id"]
        doc_lookup[doc_id] = doc
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + (1.0 / (k + rank))

    for rank, doc in enumerate(dense_results, start=1):
        doc_id = doc["id"]
        doc_lookup[doc_id] = doc
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + (1.0 / (k + rank))

    sorted_docs = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
    return [{**doc_lookup[doc_id], "rrf_score": score} for doc_id, score in sorted_docs]
```
- **Interview Trap:** Assuming BM25 and dense scores can be added directly without normalization or RRF ranking.

---

## 5. LoRA `nn.Linear` Wrapper + Parameter Count
- **What it tests:** PEFT mechanics, matrix multiplication decomposition, parameter counting.
- **Runnable Lab:** [Labs 03 (`03_lora_from_scratch.py`)](../labs/03_lora_from_scratch.py)

```python
import math
import torch
import torch.nn as nn
import torch.nn.functional as F

class LoRALinear(nn.Module):
    def __init__(self, in_features: int, out_features: int, rank: int = 16, alpha: int = 32):
        super().__init__()
        self.weight = nn.Parameter(torch.randn(out_features, in_features), requires_grad=False)
        self.lora_A = nn.Parameter(torch.zeros(rank, in_features))
        self.lora_B = nn.Parameter(torch.zeros(out_features, rank))
        self.scaling = alpha / rank
        
        # Initialize A with Gaussian, B with zeros
        nn.init.kaiming_uniform_(self.lora_A, a=math.sqrt(5))
        nn.init.zeros_(self.lora_B)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        base_out = F.linear(x, self.weight)
        lora_out = F.linear(F.linear(x, self.lora_A), self.lora_B) * self.scaling
        return base_out + lora_out
```
- **Interview Trap:** Initializing matrix $B$ with random weights instead of zeros, which injects noise at training step zero.

---

## 6. Retry with Exponential Backoff + Full Jitter + Token Bucket
- **What it tests:** Distributed systems resilience, rate limit handling, concurrency control.
- **Runnable Lab:** [Labs 05 & Handbook Module 01](../01-python-and-api-foundations/02-async-concurrency-and-resilience.md)

```python
import asyncio
import random
import time

async def retry_with_exponential_backoff(coro_func, *args, max_retries: int = 5, base_delay: float = 1.0, **kwargs):
    retries = 0
    while True:
        try:
            return await coro_func(*args, **kwargs)
        except Exception as e:
            if retries >= max_retries:
                raise e
            # Full jitter backoff: uniform random between 0 and base * 2^retries
            delay = random.uniform(0, base_delay * (2 ** retries))
            await asyncio.sleep(delay)
            retries += 1
```
- **Interview Trap:** Using fixed sleep intervals during rate-limit storms, causing synchronized retry thundering herds.

---

## 7. SSE / JSON Streaming Parser + Structured Output Validator
- **What it tests:** Server-Sent Events parsing, streaming chunk accumulation, Pydantic validation.
- **Runnable Lab:** [Labs 05 (`05_tool_agent_policy_mcp.py`)](../labs/05_tool_agent_policy_mcp.py)

```python
import json
from typing import Any, Optional, Tuple, Type
from pydantic import BaseModel, ValidationError

class StreamingJSONValidator:
    def __init__(self, model_class: Type[BaseModel]):
        self.model_class = model_class
        self.buffer = ""

    def feed(self, chunk: str) -> Tuple[bool, Optional[BaseModel]]:
        self.buffer += chunk
        try:
            data = json.loads(self.buffer)
            validated = self.model_class.model_validate(data)
            return True, validated
        except (json.JSONDecodeError, ValidationError):
            return False, None
```
- **Interview Trap:** Assuming partial streaming chunks are valid JSON before generation finishes.

---

## 8. Bounded Tool-Calling / ReAct Agent Loop with Idempotency
- **What it tests:** Agent execution loops, error handling as data, step budgets, idempotency keys.
- **Runnable Lab:** [Labs 05 (`05_tool_agent_policy_mcp.py`)](../labs/05_tool_agent_policy_mcp.py)

```python
class BoundedReActAgent:
    def __init__(self, max_steps: int = 5):
        self.max_steps = max_steps
        self.executed_tools = set()

    def run(self, prompt: str, tools: dict) -> str:
        steps = 0
        transcript = [{"role": "user", "content": prompt}]
        
        while steps < self.max_steps:
            # Simulate LLM emitting tool call
            tool_call = self._mock_llm_call(transcript)
            if not tool_call:
                return transcript[-1]["content"]
            
            tool_name, args, idempotency_key = tool_call["name"], tool_call["args"], tool_call.get("idempotency_key")
            
            # Enforce Idempotency
            if idempotency_key in self.executed_tools:
                result = {"status": "already_executed"}
            else:
                self.executed_tools.add(idempotency_key)
                result = tools[tool_name](**args)
                
            transcript.append({"role": "tool", "content": json.dumps(result)})
            steps += 1
        raise TimeoutError("Agent exceeded max steps budget.")
```
- **Interview Trap:** Failing to bound step execution, leading to infinite agent loops.

---

## 9. Evaluation Metrics (`Recall@k`, `MRR`, `nDCG@k`)
- **What it tests:** Information retrieval metrics, ranking correctness math.
- **Runnable Lab:** [Labs 06 (`06_eval_harness.py`)](../labs/06_eval_harness.py)

```python
from typing import List
import numpy as np

def recall_at_k(retrieved: List[str], relevant: List[str], k: int) -> float:
    retrieved_k = set(retrieved[:k])
    relevant_set = set(relevant)
    if not relevant_set:
        return 0.0
    return len(retrieved_k.intersection(relevant_set)) / len(relevant_set)

def mean_reciprocal_rank(retrieved: List[str], relevant: List[str]) -> float:
    relevant_set = set(relevant)
    for rank, doc in enumerate(retrieved, start=1):
        if doc in relevant_set:
            return 1.0 / rank
    return 0.0
```
- **Interview Trap:** Forgetting to handle edge cases where the ground-truth relevant set is empty.
