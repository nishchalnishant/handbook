---
module: "System Design / Reference"
topic: "LLM System Design Case Catalog"
subtopic: "Case entries, topic map, and key numbers distilled from the retired LLM system design book notes"
prerequisites: []
difficulty: "advanced"
tags: ["llm", "system-design", "case-catalog", "numbers", "reference"]
status: "unread"
---

# LLM System Design Case Catalog

Interviews rarely ask for a design you have memorized; they ask for one you can assemble from known parts under a clock. This page keeps the compact residue of a 31-chapter set of LLM design notes (since retired): one entry per case that the main curriculum does not already walk through, plus the numbers worth carrying into a whiteboard session. Each entry is a prompt to rehearse, not a substitute for the deeper lessons it links to.

## 1. Where LLM design lives now

The full treatment sits in [ai-engineering](../../ai-engineering/README.md). Start with [AI system design cases](../../ai-engineering/17-ai-system-design-cases/README.md) and its [framework and math lesson](../../ai-engineering/17-ai-system-design-cases/01-ai-system-design-framework-and-math.md) (7-step template, back-of-envelope formulas, curveballs). Six cases are already worked end to end there, so they are not repeated below: [enterprise ACL RAG assistant](../../ai-engineering/17-ai-system-design-cases/02-case-enterprise-acl-rag-assistant.md), [customer support and action agent](../../ai-engineering/17-ai-system-design-cases/03-case-customer-support-and-action-agent.md), [AI coding assistant and agent](../../ai-engineering/17-ai-system-design-cases/04-case-ai-coding-assistant-and-agent.md), [real-time voice agent](../../ai-engineering/17-ai-system-design-cases/05-case-real-time-voice-agent.md), [multi-tenant inference platform](../../ai-engineering/17-ai-system-design-cases/06-case-multi-tenant-llm-inference-platform.md), and [document extraction and multimodal pipeline](../../ai-engineering/17-ai-system-design-cases/07-case-document-extraction-and-multimodal-pipeline.md).

Within this handbook, the classical-ML and platform counterparts are the [ML systems HLD problems](../05-hld-problems/04-ml-systems/README.md) (start with the [ML system design framework](../05-hld-problems/04-ml-systems/01-ml-system-design-framework.md) and the [model serving platform](../05-hld-problems/04-ml-systems/07-model-serving-platform.md)), and the HLD walkthroughs [LLM chat system](../05-hld-problems/03-hard/llm-chat-system.md) and [RAG system](../05-hld-problems/03-hard/rag-system.md). For classical ML serving and drift, see [ml-system-design.md](ml-system-design.md).

## 2. Topic map

| Theme | Canonical module |
|---|---|
| Prompting, few-shot selection, prompt versioning | [03 Prompt and context engineering](../../ai-engineering/03-prompt-and-context-engineering/README.md) |
| Embeddings, ANN indexes, vector DBs, index migration | [04 Embeddings and vector search](../../ai-engineering/04-embeddings-and-vector-search/README.md) |
| RAG: chunking, hybrid search, rerank, grounding, ACLs, eval | [05 RAG systems](../../ai-engineering/05-rag-systems/README.md) |
| Function calling, tool schemas, MCP | [06 Tool use and protocols](../../ai-engineering/06-tool-use-and-protocols/README.md) |
| Agents, orchestration, memory, multi-agent, HITL | [07 Agents and agentic systems](../../ai-engineering/07-agents-and-agentic-systems/README.md) |
| Fine-tuning, LoRA/QLoRA, preference tuning, adapter serving | [11 Fine-tuning and adaptation](../../ai-engineering/11-fine-tuning-and-adaptation/README.md) |
| Serving, batching, quantization, capacity, edge quantization | [12 Inference serving and AI infra](../../ai-engineering/12-inference-serving-and-ai-infra/README.md) |
| Gateway, caching, routing, CI/CD, observability, incidents | [13 AI architecture and LLMOps](../../ai-engineering/13-ai-architecture-and-llmops/README.md) |
| Evals, LLM-as-judge, online experiments | [14 Evaluation and error analysis](../../ai-engineering/14-evaluation-and-error-analysis/README.md) |
| Injection, sandboxing, guardrails, privacy, compliance | [15 Safety, security and governance](../../ai-engineering/15-safety-security-and-governance/README.md) |
| VLMs, speech, real-time voice, multimodal retrieval | [16 Multimodal and voice AI](../../ai-engineering/16-multimodal-and-voice-ai/README.md) |

## 3. Case catalog

Entries list requirements as stated in the source notes; they are worked examples, so remember the decision each number drove rather than the digits. Cases already covered by ai-engineering/17 (support chatbot, enterprise semantic search, coding assistant, financial document extraction, voice agent) are omitted.

### Agents and tools

**Autonomous research agent.** Scale: 500K tasks/day, about 8 tool calls and 10 LLM calls per task, p95 under 5 minutes, hard cost cap of \$0.50/task, 15-step ceiling, 30 s per tool call. Flow: planner (plan once) -> ReAct executor loop -> synthesis, with a budget controller and loop detector wrapping every call. Decisions: hybrid plan-then-ReAct so step count is bounded; gVisor sandbox with no network and a 50 MB ephemeral /tmp for code execution; budget enforced across several dimensions (dollars, steps, wall-clock) before a tool call runs, not after. Trap: a single "same call twice" loop signal misses semantic loops where the agent rephrases the query. Study: [agent reasoning loops](../../ai-engineering/07-agents-and-agentic-systems/02-agent-reasoning-loops.md), [specialized agents](../../ai-engineering/07-agents-and-agentic-systems/06-specialized-agents-coding-research-computer-use.md), [agent sandboxing](../../ai-engineering/15-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md).

**AI data analyst (text-to-SQL).** Scale: 200K queries/day, 50K analysts across about 500 orgs, p95 under 3 s simple and 8 s complex, over 85% execution success and over 70% semantic correctness, under \$0.05/query. Flow: embed-select relevant tables -> retrieve few-shot examples -> generate SQL -> sandboxed read-only execution -> self-heal on error -> narrate insight. Decisions: schema compression (a 400-table DDL is about 40K tokens versus a roughly 2K budget); dynamically retrieved few-shot examples; carry prior SQL into the prompt for follow-ups like "break that down by quarter". Trap: treating LLM SQL as trusted; it needs read-only roles, row limits, cost caps and per-tenant isolation. Study: [tool schemas](../../ai-engineering/06-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md), [agent security](../../ai-engineering/15-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md).

**AI NPC engine for games.** Scale: 500K concurrent players, 15% in dialogue (75K sessions), about 12 turns each, p95 under 500 ms (450 ms generation), under \$0.0005/turn, lore-contradiction rate under 0.05%. Flow: context assembly (memory + persona + world state) -> 3B INT4 model -> contradiction classifier -> style/profanity filter. Decisions: vector-similarity memory instead of last-N recency (a topic from three weeks ago must resurface); per-archetype prefix KV cache for the shared persona prompt; speculative decoding; regional edge deployment to avoid 80-150 ms cross-ocean RTT; scripted-dialogue fallback. Trap: persona drift and lore contradictions, caught by a post-generation check rather than by prompting alone. Study: [agent memory](../../ai-engineering/07-agents-and-agentic-systems/03-agent-memory-systems.md), [speculative decoding](../../ai-engineering/12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md).

**Multi-agent workflow orchestrator.** Scale: 200K workflows/day, about 12 steps each, 5x peak (about 140 steps/sec). Flow: supervisor -> planner -> DAG scheduler -> workers -> critic, with state persisted after each step. Decisions: supervisor-worker plus DAG scheduler as the default; typed artifacts for handoffs instead of raw transcripts; budgets and tool allowlists enforced structurally at the gateway and scheduler, not in prompts; deterministic state-machine transitions even if model outputs vary. Trap: models cannot count dollars or tool calls reliably, so prompt-level budgets fail. Study: [multi-agent architectures](../../ai-engineering/07-agents-and-agentic-systems/04-multi-agent-architectures.md), [durable execution](../../ai-engineering/07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md), [HITL](../../ai-engineering/07-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md).

**MCP-based tool integration platform.** Scale: 50K users, 2K MCP servers, about 8 enabled servers per user, 100K tool calls/hour (about 28/s, 10x bursts of about 280/s). Flow: registry (trust tier assigned at registration) -> gateway with per-user scoping -> MCP servers -> traced side effects. Decisions: treat each MCP primitive (tools, resources, prompts) as a separate trust boundary; approval gates for high-risk actions; health checks, timeouts, circuit breakers; typed schemas with versioning. Trap: MCP standardizes the interface but guarantees no security, so tool poisoning and confused-deputy risks remain yours. Study: [MCP](../../ai-engineering/06-tool-use-and-protocols/03-model-context-protocol-mcp.md), [production MCP security](../../ai-engineering/06-tool-use-and-protocols/04-production-mcp-transports-and-security.md).

### RAG and search

**Personalized e-commerce assistant.** Scale: 10M DAU, 48M queries/day, about 2,780 peak QPS, TTFT under 1.5 s; budget totals about 1,330 ms (query understanding 50, embed 20, ANN 80, constraints 30, rerank 100, assembly 50, LLM 800, cards 200). Catalog: 50M products x 768-d FP32 is about 150 GB, about 225 GB with HNSW overhead. Flow: query rewrite -> hybrid retrieval (two-tower + BM25 via RRF) -> deterministic business filters -> personalized rerank -> 7B INT4 generation. Decisions: fuse long-term and short-term session embeddings; business rules (inventory, seller eligibility) as a hard post-filter, not a learned feature; fall back to non-personalized search if personalization is down. Trap: recommending out-of-stock items (target under 1%). Study: [hybrid search](../../ai-engineering/05-rag-systems/03-hybrid-search-and-reranking.md), [query transformation](../../ai-engineering/05-rag-systems/04-query-transformation-and-conversational-rag.md).

**Multimodal asset search.** Scale: 500M assets (1.62B vectors incl. video keyframes), 10K QPS (15K burst), p95 under 150 ms, new assets searchable within 5 minutes, nDCG@10 over 0.65. Index: HNSW about 507 GB across 16 shards of 64 GB RAM, or IVF-PQ about 150 GB. Flow: modality encoders into one shared space -> sharded ANN -> cross-encoder rerank of top-100. Decisions: micro-batch inserts every 30 s (HNSW writes lock the graph) with a brute-force sidecar for the freshest items; SigLIP over CLIP for sigmoid loss; shadow index for embedding-model upgrades; keyframe plus temporal indexing for video. Trap: mixing vectors from two embedding models in one index. Study: [multimodal RAG](../../ai-engineering/05-rag-systems/06-graphrag-and-multimodal-rag.md), [ANN algorithms](../../ai-engineering/04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md), [embedding migration](../../ai-engineering/04-embeddings-and-vector-search/05-production-embedding-and-migration-pipelines.md).

**Legal contract review.** Scale: 10K contracts/day, about 80 pages (120K tokens) each, under 5 min (under 15 min for 200+ pages), under \$2/contract, 99%+ extraction on critical clauses, zero hallucinated citations. Flow: layout-preserving parse (pdfplumber with character offsets) -> chunk (8K tokens, 500 overlap) -> clause extraction -> verbatim citation verification -> template comparison -> risk report. Decisions: hierarchical processing as default for critical clauses (96% recall in the source's comparison) versus 1M-context single call (about 60% cheaper per contract but attention over 120K tokens must hold up); citations verified by exact string match to source; on-prem or private cloud for tenant isolation. Trap: paraphrased quotes that pass a human skim but fail verbatim verification. Study: [citations and grounding](../../ai-engineering/05-rag-systems/07-citations-grounding-and-acl-security.md), [ingestion and chunking](../../ai-engineering/05-rag-systems/02-ingestion-parsing-and-chunking.md).

**Advanced RAG platform.** Scale: 100M docs x 10 chunks = 1B chunks, 768-d FP16 (1.5 KB/vector), 5-8 TB with ANN overhead, replicas and metadata; 20M queries/day, 8x peak (about 1,850 QPS, provision 2,500-3,000); p95 under 2.5 s, recall@20 over 0.90, unsupported claims under 2%, freshness within 15 min. Flow: intent classifier (under 20 ms) -> per-intent retrieval strategy -> rerank -> deterministic context packing -> grounded generation. Decisions: key evidence placed first and last against lost-in-the-middle; measure parse, retrieval, rerank and generation stages separately. Trap: tracking only end-to-end accuracy, which hides which of four failure modes regressed. Study: [RAG architecture](../../ai-engineering/05-rag-systems/01-rag-architecture-and-when-to-use-it.md), [evaluating RAG](../../ai-engineering/05-rag-systems/08-evaluating-and-debugging-rag.md), [agentic RAG](../../ai-engineering/05-rag-systems/05-agentic-rag-crag-and-self-rag.md).

### Generation, tutoring and real-time

**Automated content generation pipeline.** Scale: 200K pieces/day, 3x campaign peak (about 21 calls/s), standard p95 under 2 h, urgent under 15 min, \$0.08/piece (about \$16K/day), over 95% pass audit. Cost split: LLM \$0.045, quality scoring \$0.008, HITL on 15% of pieces \$0.021, infra \$0.006. Flow: outline -> draft -> polish DAG on a durable queue with a quality scorer and HITL. Decisions: multi-stage chain instead of one giant prompt; Temporal-style orchestration for long, fanned-out workflows; deterministic LanguageTool for fluency before any LLM judge; persist each stage before the next. Trap: HITL load at peak (about 375 reviewers at 3x). Study: [prompt versioning and pipelines](../../ai-engineering/03-prompt-and-context-engineering/04-prompt-versioning-and-pipelines.md), [durable execution](../../ai-engineering/07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md).

**AI tutor for education.** Scale: 5M students, about 1M concurrent at the 3-6 PM peak (about 33K QPS), TTFT under 2 s (image adds about 3 s), 99.9% during school hours; peak fleet about 8,700 GPUs (about 1,500 off-peak) on 13B INT4 with 7B routing for easy queries. Flow: input safety filter -> optional image OCR/LaTeX -> pedagogical state lookup -> Socratic prompt -> LLM -> output safety filter -> symbolic math check. Decisions: a state machine externalizes pedagogical intent; Bayesian Knowledge Tracing separates "slip" from "guess"; zone-of-proximal-development difficulty; defense in depth for minors' safety; COPPA/FERPA, parental consent, 30-day deletion. Trap: the LLM giving the answer directly, or an unverified math answer. Study: [guardrails](../../ai-engineering/15-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md), [compliance and privacy](../../ai-engineering/15-safety-security-and-governance/05-compliance-privacy-and-governance.md).

**Real-time meeting summarizer.** Scale: 100K concurrent meetings x 6 participants = 600K audio streams; STT under 2 s, rolling summary every 30 s, final summary under 10 s after end; WER under 12%, DER under 10%, action-item precision over 85%; 99.95% STT availability; under \$0.02/meeting-minute. Audio: Opus 16 kHz mono (about 32 kbps), 200 ms chunks, 3M inferences/s, about 2,000-2,500 A100s for STT. Flow: streaming STT -> diarization -> incremental summarizer -> end-of-meeting final pass. Decisions: streaming (not batch Whisper) STT; three independently scaled services; incremental summary over a rolling window (about 2K tokens in, 200 out); speaker correction loop. Trap: a WER spike corrupts diarization and everything downstream. Study: [audio and speech](../../ai-engineering/16-multimodal-and-voice-ai/03-audio-speech-and-native-multimodal.md), [real-time voice](../../ai-engineering/16-multimodal-and-voice-ai/04-real-time-voice-agents.md).

**Edge and on-device deployment.** Scale: first token at most 500 ms and at least 8 tokens/s on device; KV cache plus runtime within 60% of RAM (at most 3 GB on 6 GB devices, 5 GB on 8 GB); at most 10% battery per 30-minute session. Example: Phi-3-mini 3.8B Q4_K_M is about 2.4 GB at about 12 tok/s on an A17; 7B FP16 is 14 GB so INT4 is required. Flow: on-device router -> local quantized model, or PII-stripped cloud proxy for hard queries. Decisions: separate routing classifier (the edge model cannot cheaply judge its own competence); PII stripping in the proxy; a model-update daemon within OS background quotas; runtime chosen per platform. Trap: thermal throttling and battery drain collapsing sustained throughput. Study: [quantization](../../ai-engineering/12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md), [latency engineering](../../ai-engineering/13-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md).

### Regulated and safety-critical

**Healthcare triage assistant.** Scale: 1M sessions/day (about 35/s peak, 210 turns/s), 6 turns each, p95 under 2 s, 99.99% availability, under \$0.01/session; sensitivity over 99.9% on ESI 1-2 red flags, specificity over 85%; PHI sent to external APIs exactly zero, all 18 HIPAA identifiers scrubbed at over 99.5% recall. Flow: PHI scrub (typed placeholders) -> deterministic red-flag rules -> 7B fine-tuned INT4 model -> independent safety validator -> audit log. Decisions: typed placeholders (not generic [REDACTED]) so the model keeps clinical context; deterministic escalation rules instead of LLM judgment; separate validator instead of self-check; log model, prompt and decision trace per turn. Trap: trusting the LLM to catch a critical symptom. Study: [guardrails](../../ai-engineering/15-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md), [compliance](../../ai-engineering/15-safety-security-and-governance/05-compliance-privacy-and-governance.md).

**Privacy, compliance and data governance.** Scale: de-identification at most 200 ms p99 for up to 8K tokens (about 55 ms in the worked estimate: 4,000 tokens at 10K tokens/s, split across 8 parallel chunks, regex pre-pass under 5 ms); PII recall at least 95% on clinical text; confidence threshold 0.85; EU-to-US adds about 120 ms; full index rebuild of 500K chunks takes about 4 hours. Flow: PII detect -> pseudonymize -> residency-aware routing -> ACL-aware retrieval. Decisions: de-identify before the API rather than rely on a vendor DPA; pseudonymize rather than redact to keep coreference; deletion by index/chunk removal since unlearning a trained model is impractical; layered defenses for indirect injection. Trap: PII leaking into logs, where it is nearly impossible to purge. Study: [compliance and governance](../../ai-engineering/15-safety-security-and-governance/05-compliance-privacy-and-governance.md), [ACL security](../../ai-engineering/05-rag-systems/07-citations-grounding-and-acl-security.md).

### Fine-tuning, prompting and LLMOps

**Prompt engineering in depth.** Scale: prompt construction under 30 ms p95, few-shot retrieval under 50 ms p95, schema-validation retry converging within 2 retries for 97%+ of requests; at \$2.50/1M input tokens a 20% prompt-compression target was priced at about \$25.5K/day saved. Flow: registry -> composer (system, context, retrieved few-shot, query) -> structured output with validate-and-retry. Decisions: separate components with different owners and failure modes; dynamic few-shot retrieval (one source example recovered 76% back to 93% accuracy after a model update); XML over JSON in long generations; no CoT on simple classification. Trap: a zero-shot prompt silently degrading after a provider model update. Study: [prompt anatomy](../../ai-engineering/03-prompt-and-context-engineering/01-prompt-anatomy-and-design.md), [advanced prompting](../../ai-engineering/03-prompt-and-context-engineering/02-advanced-prompting-patterns.md), [versioning](../../ai-engineering/03-prompt-and-context-engineering/04-prompt-versioning-and-pipelines.md).

**Fine-tuning and adaptation platform.** Scale: LoRA rank-16 on 7B in under 4 h on one A100-80GB; QLoRA 7B in under 12 GB VRAM, bf16 LoRA under 40 GB; adapter cold load under 200 ms, warm under 30 ms, hot-swap adds under 50 ms; promotion gate: beat base by 5% or more on the target task and regress at most 2% on MMLU. Serving 40 full 7B copies would take 560 GB, adapter multiplexing avoids it. Decisions: LoRA with B initialized to zero; r=16 as the default (r=4 underfits style/domain shifts, r=64 diminishes); DPO or ORPO over full RLHF when preference data exists. Trap: fine-tuning where prompting or RAG would do. Study: [when to fine-tune](../../ai-engineering/11-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md), [LoRA mechanics](../../ai-engineering/11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md), [serving fine-tuned models](../../ai-engineering/11-fine-tuning-and-adaptation/06-evaluating-and-serving-fine-tuned-models.md).

**LLMOps and production lifecycle.** Requirements: version every artifact (model, prompt, tool schema, inference config, retrieval index); risk-tiered eval gates; full decision-chain traces (5% sampling of 1B requests/month = 50M traces). Effects to cite: a one-word prompt change can swing task success 5-15%, a tool-schema rename can cut tool-call success 10-20%, temperature changes move benchmark pass rates 3-8%. Flow: pre-production eval -> shadow -> canary (1-5%) -> promote, with independent rollback per artifact. Decisions: gates tiered by risk (thresholds in Section 4); segment-level monitoring because a global average hides a minority-language regression. Trap: coupled rollbacks compounding an incident. Study: [CI/CD and prompt lifecycle](../../ai-engineering/13-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md).

**Evaluation at scale.** Requirements: CI run (500 evals) at most \$50, production run (5,000 evals) at most \$500, eval pipeline at least 99.5% reliable, golden set covers at least 95% of task-type frequency. Worked cost: a GPT-4o judge call at about 800 input and 100 output tokens is \$0.003, so a CI run is \$1.50. Flow: CI pre-merge eval + production continuous eval + human calibration loop. Decisions: LLM judge over humans at scale (humans \$0.15-0.50 per eval, so \$15K-50K/day at 100K evals); explicit rubric anchors; average both orderings in pairwise comparison to cancel position bias; track latency and cost, not only quality. Trap: shipping on BLEU/ROUGE or a single benchmark gain while latency p99 and cost regress. Study: [LLM-as-judge](../../ai-engineering/14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md), [online evaluation](../../ai-engineering/14-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md).

**Cost optimization.** Source example: 1,800 input and 400 output tokens per request cost \$432K/month; semantic cache (40% hit rate) + routing (60% of misses to a small model) + 25% prompt compression cut it to \$112K/month (74% lower). One team's "fetch all documents" retrieval used 38% of spend on 9% of traffic. Targets: cache lookup under 20 ms, router under 10 ms; cost pressure starts around \$5K/month, architectural change pays off at \$20K/month or more. Flow: cheapest resolution first (cache -> router -> compressed prompt -> model), with an async batch path. Decisions: cache threshold 0.92 cosine (below 0.90 returns related but wrong answers); never cache user-specific answers ("status of my order?" embeds identically across users); exact-match caching hits under 5% on support traffic. Study: [caching](../../ai-engineering/13-ai-architecture-and-llmops/02-caching-strategies-for-llms.md), [routing and cascades](../../ai-engineering/13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md).

**Observability and incident response.** Requirements: observability storage at most \$10K/month at 5K QPS; logging adds at most 5 ms to p50; default 10% trace sampling with 100% of errors; example storage 648 GB/day is about \$447/month on S3 at \$0.023/GB. Alert triggers: p95 latency up over 50% versus EWMA baseline, refusal rate over 2x baseline for 5+ minutes, token throughput down over 30%. Decisions: EWMA baselines instead of fixed thresholds (diurnal traffic); tail-based sampling so slow/error requests are kept; separate span kinds for retrieval, rerank, generation and tool calls so root cause is isolable; PII scrub before any log write. Trap: a silent provider model update tripling refusals with no span-level trace to explain it. Study: [observability and incidents](../../ai-engineering/13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md).

### Delta notes on cases covered elsewhere

The retired chapters also tuned the cases already in ai-engineering/17: support chatbot escalation target under 30% of tickets with a 0.6 confidence threshold; coding assistant inline latency (the source said under 100 ms or 300 ms depending on chapter; ai-engineering uses under 200 ms p50 and under 400 ms p95 for FIM, which wins); voice agent 500 ms target (ai-engineering budgets 800 ms total).

## 4. Key numbers

Deduplicated from two source number sheets. Where the sources disagreed with each other or with ai-engineering, the ai-engineering value is used and noted. All are rules of thumb; state the assumption, derive, and let it drive a decision.

### Sizing and memory

| Item | Value |
|---|---|
| Token | 1 token about 0.75 words about 4 chars |
| Weights | FP16/BF16 about 2 GB per 1B params; INT8 about 1 GB; INT4 about 0.5 GB |
| 7B model | 14-16 GB BF16; fits one 24 GB GPU (A10G/L4) |
| 70B model | about 140 GB BF16; at least 2 x 80 GB GPUs, 4 for KV headroom |
| KV cache per token | 2 x layers x kv_heads x head_dim x bytes. A 70B-class GQA model is about 0.3 MB/token (8K context about 2.5 GB). One source sheet said about 1 MB; that fits MHA-style models, so prefer the formula and see [KV cache](../../ai-engineering/09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md) |
| Embedding vector | 768 or 1536 dims x 4 bytes; 1536-d is about 6 KB, 1M vectors about 6 GB (about 1.5x with HNSW overhead) |
| Quantization quality loss | INT8 under 1%, INT4 1-3%; INT8 about 50% and INT4 about 75% VRAM saving vs BF16 |
| LoRA trainable params | about 0.1-1% of the model |
| H100 HBM bandwidth | about 3.35 TB/s; decode tokens/s per stream is capped near bandwidth / model bytes (8B FP16: about 200 tok/s) |

### Latency and throughput

| Item | Value |
|---|---|
| TTFT, interactive chat | under 1 s p95; voice under 500 ms |
| Inline code completion | ai-engineering: under 200 ms p50, under 400 ms p95 (source sheets said 100 ms and 300 ms; deferred) |
| TPOT | 20-50 ms/token (reading speed is about 200 ms/token) |
| Intent classifier / guardrail ML / combined guardrail budget | under 10 ms / under 20 ms / under 50 ms added p95 |
| Cross-encoder rerank of 50 docs | about 50-100 ms |
| Speculative decoding | 2-3x decode speedup (draft acceptance over 70% needed; one sheet claimed up to 4x) |
| Continuous batching | 2-4x throughput vs static batching |
| Prefix-cache TTFT reduction | up to about 80% on long shared prefixes |
| HNSW recall | 95-99% at sane settings |
| Peak vs average QPS | 3-5x typical; up to 8-12x for flash-sale or homework-hour traffic |
| Scale-out trigger | 60-70% GPU utilization; keep 20-40% headroom; queueing blows up past about 80% |

### Retrieval and caching

| Item | Value |
|---|---|
| Chunk size / overlap | 200-500 tokens / 15-25% |
| Funnel | retrieve 50-200 -> rerank -> keep 3-10 |
| RRF constant | k = 60 |
| Semantic cache | cosine about 0.92 threshold, 30-40% hit rate on FAQ-like traffic (ai-engineering shows a stricter 0.94 example; tune per workload) |
| Freshness TTL | policy docs 1 h, articles 24 h, FAQs 7 days |
| Embedding drift trigger | over 5% shift from baseline centroid |

### Cost

| Item | Value |
|---|---|
| Output vs input price | output 3-5x input |
| Small-model routing | 70-80% of traffic to a small model cuts spend 50-70%; 8B vs 70B is about 20x per token |
| Prompt compression (LLMLingua) | 30-50% token reduction on cache-miss long contexts |
| Batch API / prompt-cache reads | about 50% discount / about 10% of input price |
| Long-context stuffing | roughly \$1-3 per request plus lost-in-the-middle and no freshness |

### Evaluation, release and safety gates

| Item | Low risk | High risk |
|---|---|---|
| Min task success | 80% | 92% |
| Max policy violation | 0.5% | 0.1% |
| Max unsupported claims | 10% | 2% |
| p95 TTFT gate | 3,000 ms | 2,000 ms |
| Cost-delta block | over 10% | over 2% |
| Canary | 5%, auto-promote after 1 h | 1%, manual, 48 h minimum |
| Shadow traffic | optional | 24 h or 100K requests |
| Human review | optional | 2+ reviewers, 50+ outputs |
| Red-team set | about 100 cases | about 1,000 domain cases |

| Item | Value |
|---|---|
| LLM judge sampling / canary | 1-5% of traffic |
| Judge-human kappa | ai-engineering: at least 0.6, ideally 0.75+ before using in CI (source sheets said 0.7 and 0.82; deferred) |
| Escalation | under 30% of tickets; confidence threshold about 0.6 |
| PII classifier recall | 99.5% or higher |
| Trace storage | 5% of 1B req/month = 50M traces x about 30 KB = about 1.5 TB/month |
| GDPR deletion | within 30 days |
| Financial audit retention | 7 years, append-only store |
| HIPAA | minimum necessary, so ACL-aware retrieval |

### The 5-line estimate

1. Traffic: DAU x requests/user/day / 86,400 = average QPS; peak is 3-5x.
2. Tokens: QPS x (input + output tokens) = tokens/s.
3. Cost: tokens/day x price, pricing input and output separately.
4. Compute: decode tok/s per GPU is about HBM bandwidth / model bytes, multiplied by batch.
5. Storage: docs x chunks x vector bytes, plus about 1.5x index overhead.

Worked shape: 1M DAU x 5 messages = 5M requests/day, about 60 QPS average and 250 peak; at 2K input plus 300 output that is about 11.5B tokens/day, so route small-first and cache the system prompt.
