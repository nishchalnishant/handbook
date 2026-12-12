---
module: "15 — Safety, Security & Governance"
topic: "Compliance, Privacy & Governance"
subtopic: "PII Scrubbing, Zero-Retention DPAs, EU AI Act, NIST AI RMF & Auditability"
prerequisites: ["../15-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md", "../05-rag-systems/07-citations-grounding-and-acl-security.md"]
difficulty: intermediate
tags: ["compliance", "privacy", "eu-ai-act", "nist-ai-rmf", "gdpr", "pii", "model-cards", "audit-logs"]
status: unread
---
# Compliance, Privacy & Governance

```mermaid
flowchart TD
    UC["New AI Feature / Use Case"] --> TIER{"EU AI Act Risk Tier"}
    TIER -->|"Unacceptable (Prohibited)"| BAN["Do Not Build"]
    TIER -->|"High-Risk (Annex III)"| HR["Conformity Assessment + Risk Mgmt + Human Oversight + 6-Mo+ Audit Logs"]
    TIER -->|"Limited Risk"| LIM["Transparency Disclosure (AI Bot / Synthetic Labels)"]
    TIER -->|"Minimal Risk"| MIN["Standard Eng Controls"]
    HR & LIM & MIN --> PRIV["Privacy Architecture (Zero-Retention DPA, PII Scrub, Deletion Lineage)"]
    PRIV --> DOC["Artifacts (System Card, Eval Report, Datasheet)"]
    DOC --> OPS["Production Monitoring + Incident Response + Audits"]
```

## 1. The Problem & Intuition

In enterprise AI, compliance and governance are not paperwork handled solely by Legal after launch—they are **architectural constraints** owned by AI engineers. Legal determines which regulatory tier a product falls into, but **only engineering** can enforce zero-retention provider contracts, scrub PII before telemetry storage, propagate a user's deletion request across vector stores and semantic caches, design genuine human-oversight interfaces, and produce the empirical evaluation tables required for audits.

The central principle of modern AI regulation is that **the use case determines the risk tier, not the underlying model**. The exact same frontier LLM powering an internal FAQ chatbot (**limited risk**) becomes a **high-risk** regulated system the moment you deploy it to screen job resumes or score consumer credit.

## 2. First-Principles Mechanics & Math

### Regulatory & Governance Frameworks
- **EU AI Act (Regulation (EU) 2024/1689):** Risk-based regulation with extraterritorial reach (applies if outputs are used in the EU):
  - **Unacceptable (Prohibited, enforced Feb 2025):** Social scoring, subliminal manipulation, untargeted facial-recognition scraping, emotion recognition in workplaces/schools.
  - **High-Risk (Annex III + safety components, phased 2026–2027):** Hiring/HR filtering, creditworthiness, education admissions, critical infrastructure, medical devices, law enforcement. Mandates: continuous risk management, data governance, technical documentation, **automatic event logging (Art. 12)**, **effective human oversight (Art. 14)**, accuracy/robustness testing, and pre-market **conformity assessment**.
  - **Limited Risk:** Chatbots and synthetic media generators—must disclose AI interaction and label/watermark synthetic outputs (C2PA / SynthID).
  - **GPAI Models:** Transparency obligations (model summaries, copyright compliance); systemic-risk GPAI models (training compute $> 10^{25}$ FLOPs) require adversarial red-teaming and incident reporting.
- **NIST AI RMF 1.0 + GenAI Profile (AI 600-1):** Voluntary US framework structured around four continuous functions: **Govern** (policies, accountability), **Map** (context, stakeholders, risks), **Measure** (ASR, ORR, bias slices, hallucination rates), and **Manage** (mitigations, incident plans).
- **ISO/IEC 42001 & Sector Rules:** Certifiable AI Management System standard increasingly required in enterprise procurement; paired with sector laws (HIPAA for PHI, GLBA/FCRA/ECOA for lending adverse-action notices, GDPR Art. 22 limits on solely automated decisions).

### Privacy Engineering & Erasure Lineage
Under GDPR/CCPA, personal data must obey **data minimization**, **purpose limitation**, and **right to erasure (Art. 17)**:
1. **Zero Data Retention (ZDR) & DPAs:** Standard consumer APIs may log prompts for abuse monitoring or training. Enterprise deployments require signed Data Processing Agreements (DPAs), **zero-retention / no-training** endpoints, and regional pinning (e.g., EU data residency).
2. **PII Scrubbing & Pseudonymization:** Scrub direct identifiers (SSNs, emails, phones) via Presidio/regex *before* prompts hit observability traces or external LLM APIs when possible. Replace `user_id` with a keyed cryptographic pseudonym (`HMAC-SHA256(secret, user_id)`) and enforce strict retention TTLs (e.g., 30 days for debug traces).
3. **Erasure Lineage Graph:** If user data lives in **fine-tuning weights** $\theta$, exact erasure is practically intractable ($O(\text{retraining})$) because facts are distributed across parameters. Therefore, **keep personal and deletable data in RAG, not weights**. In RAG, maintain a deterministic lineage graph:
   $$\text{Document ID} \xrightarrow{1:K} \{\text{Chunk IDs}\} \xrightarrow{1:1} \{\text{Vector IDs}\} \cup \{\text{Semantic Cache Keys}\}$$
   Deleting a source document executes $O(K)$ tombstones across the relational store, vector index, BM25 index, and semantic cache.

### Documentation & Pre-Committed Governance
- **System / Model Cards & Datasheets:** Must document intended uses, *out-of-scope* uses, architecture, data provenance, demographic slice metrics, and known failure modes—never marketing copy.
- **Responsible Scaling Policies (RSPs):** Pre-commit to quantitative capability thresholds (e.g., third-party evals by METR/AISI) and required safeguards *before* training completes, structurally preventing launch-date pressure from watering down safety bars.

## 3. Worked Numerical Example

Suppose an enterprise HR-screening assistant (**EU AI Act Annex III High-Risk**) handles **50,000 applications/day**. You must size **audit logging** (EU AI Act Art. 12 requires minimum 6-month retention of system logs for high-risk systems) and **GDPR erasure fan-out**:

**1. High-Risk Audit Log Footprint (180 days minimum, 365 days target):**
- Each decision logs: `event_id`, `timestamp`, `model_version`, `prompt_hash`, `hmac_user_id`, PII-scrubbed feature summary, retrieved policy IDs, `decision_score`, `human_reviewer_id`, `override_reason`, and `prev_event_sha256` (tamper-evident hash chain).
- Average compressed JSON audit record size $= 2.4\text{ KB}$ (notice: raw resumes are *referenced by hash*, not duplicated in logs).
- Daily volume: $50{,}000 \times 2.4\text{ KB} = 120\text{ MB/day}$.
- 365-day WORM (Write-Once-Read-Many) storage:
  $$120\text{ MB/day} \times 365\text{ days} = 43.8\text{ GB/year}$$
  Keeping raw uncompressed prompts/resumes ($\sim 60\text{ KB}$ each) would bloat logs $25\times$ to $1.1\text{ TB/year}$ *and* create severe GDPR PII-retention liability!

**2. GDPR Right-to-Erasure Fan-Out:**
A candidate exercises GDPR Art. 17 erasure across 1 application dossier ($12$ documents, average $15$ chunks/doc):
- Relational metadata DB: $12$ doc rows
- Vector DB + BM25 index: $12 \times 15 = 180$ chunk vectors
- Semantic cache: up to $30$ cached query-response pairs tagged with `tenant_id` / `doc_id`
- Total deterministic deletions via lineage index: $12 + 180 + 30 = 222$ records purged in $< 50\text{ ms}$, while retaining only the anonymized/pseudonymized compliance audit hash (legal obligation exemption).

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import hashlib, hmac, json
from datetime import datetime, timedelta, timezone

SECRET_HMAC_KEY = b"rotate-via-kms-secret"

def pseudonymize_user(user_id: str) -> str:
    return hmac.new(SECRET_HMAC_KEY, user_id.encode(), hashlib.sha256).hexdigest()

def build_audit_record(
    *,
    user_id: str,
    model_version: str,
    scrubbed_input: str,
    scrubbed_output: str,
    human_reviewer: str | None,
    override: bool,
    prev_hash: str,
) -> dict:
    """Tamper-evident, privacy-minimized audit log entry (EU AI Act Art. 12 / 14)."""
    now = datetime.now(timezone.utc)
    payload = {
        "ts": now.isoformat(),
        "expires_at": (now + timedelta(days=180)).isoformat(),
        "user_hmac": pseudonymize_user(user_id),
        "model_version": model_version,
        "input_sha256": hashlib.sha256(scrubbed_input.encode()).hexdigest(),
        "output_preview": scrubbed_output[:256],  # Minimized; no raw PII
        "human_reviewer": human_reviewer,
        "human_override": override,
        "prev_hash": prev_hash,
    }
    canonical = json.dumps(payload, sort_keys=True).encode()
    payload["record_hash"] = hashlib.sha256(canonical).hexdigest()
    return payload

def erase_user_data(doc_id: str, lineage_db, vector_db, bm25_idx, semantic_cache) -> int:
    """Cascading GDPR Art. 17 deletion across every RAG storage tier."""
    chunk_ids = lineage_db.get_chunk_ids(doc_id)
    if chunk_ids:
        vector_db.delete(ids=chunk_ids)
        bm25_idx.delete(ids=chunk_ids)
    semantic_cache.invalidate_by_doc(doc_id)
    lineage_db.delete_document(doc_id)
    return len(chunk_ids)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | How It Happens | Compliance / Legal Impact | Engineering Fix |
|---|---|---|---|
| **Fine-Tuning on Unconsented / Deletable PII** | Team fine-tunes Llama on raw customer support tickets | Cannot fulfill GDPR Art. 17 erasure without full model retraining; cross-tenant memorization leak | Scrub PII before any training corpus; keep personal/mutable data strictly in ACL-gated RAG |
| **Shadow AI / Consumer API Endpoints** | Developers send customer data to default API tiers without ZDR | Prompts logged or retained by third-party vendor for 30 days or training | Enforce an **AI Gateway** routing only to signed DPA + zero-retention + regional endpoints |
| **Rubber-Stamp Human Oversight** | High-risk app displays "AI recommends Reject [Approve]" with no rationale | Violates EU AI Act Art. 14 & GDPR Art. 22 ("meaningful human involvement", automation bias) | Surface cited evidence, confidence/uncertainty, counterfactual reasons, and track human override rates |
| **Orphaned Data in Semantic Caches / Logs** | Document deleted from Postgres/Pinecone, but cached answers stay in Redis | Deleted user data keeps appearing in answers and debug traces | Tag semantic cache entries with source `doc_id` lineage; set strict TTLs on traces & caches |
| **Marketing-Style System Cards** | System card omits known subgroup error gaps or out-of-scope warnings | Fails enterprise procurement and Annex III conformity assessment | Report sliced evals (language, dialect, demographics), ASR/ORR, and explicit non-use boundaries |

## 6. Interview Angles

### Q1 (Easy): Under the EU AI Act, what determines whether an LLM system is high-risk, and what engineering obligations does a high-risk classification trigger?
- **Answer:** **The deployment use case—not the model architecture or size—determines the risk tier.** The same foundation model is *limited risk* as a generic customer FAQ chatbot (requiring transparency disclosure that the user is interacting with AI) and **high-risk** under Annex III when used for hiring/resume screening, credit scoring, education admissions, or medical diagnosis. High-risk classification triggers concrete engineering work before launch: a formal risk management system, data governance/bias evaluation across demographic slices, detailed technical documentation (system card + eval report), **automatic tamper-evident logging** (Art. 12), **meaningful human oversight tooling** (Art. 14), and accuracy/cybersecurity robustness testing (conformity assessment).
- **Cross-questions to expect:**
  - *What falls under the Unacceptable (Prohibited) tier?* — Social scoring, workplace/school emotion recognition, untargeted facial scraping, and manipulative/exploitative AI.
  - *How does NIST AI RMF relate to this?* — NIST AI RMF (Govern, Map, Measure, Manage) + AI 600-1 GenAI Profile provide a voluntary risk-engineering structure whose outputs map cleanly onto EU AI Act documentation.
- **Trap:** Saying "we'll check compliance and risk tiers right before launch." High-risk data governance, logging schemas, and human-oversight UX cannot be bolted on in the final week; tier scoping must happen at project intake.

### Q2 (Medium): How do you architect privacy and GDPR "Right to Erasure" for an enterprise RAG assistant with observability tracing and semantic caching?
- **Answer:** First, enforce **zero data retention (ZDR)** DPAs and regional endpoints at the AI Gateway so no external LLM provider retains prompts. Second, scrub PII with Presidio/regex before logging traces, pseudonymize user IDs (`HMAC-SHA256`), and attach short TTLs (e.g., 30 days) to all debug traces and conversation memory. Third, keep all deletable personal data in **RAG rather than fine-tuned weights**, and maintain a strict **lineage graph** mapping `document_id` $\to$ `chunk_ids` $\to$ `vector_ids` / `bm25_ids` / `semantic_cache_keys`. On an erasure request, cascade deletes synchronously across every derived index and invalidate affected cache entries, while keeping only minimized hash-chained audit records required by law.
- **Cross-questions to expect:**
  - *What happens if you already fine-tuned an adapter on customer emails and a customer requests deletion?* — Weights cannot selectively forget one email cleanly; you must scrub the training set and retrain the LoRA/model (or route around via unlearning, which is unreliable in prod).
  - *Why can't you just encrypt the user ID in logs with plain `SHA-256(user_id)`?* — Unsalted SHA-256 over predictable IDs or emails is vulnerable to rainbow-table reversal; use keyed `HMAC-SHA256` with a rotated KMS secret.
- **Trap:** Deleting a record from the primary SQL database and forgetting derived vector embeddings, BM25 indexes, semantic caches, and Langfuse/OTel trace logs.

### Q3 (Hard): You are designing an automated loan-underwriting assistant (high-risk under EU AI Act + US ECOA/FCRA). How do you engineer "meaningful human oversight," auditability, and release governance?
- **Answer:** First, separate **evidence synthesis** (LLM summarizes verified financial docs with inline citations) from **deterministic scoring/eligibility** (auditable rules/calibrated tabular model), since US FCRA/ECOA require accurate adverse-action reason codes. Second, design **anti-automation-bias human oversight** (EU AI Act Art. 14): display raw source evidence, conflicting signals, and uncertainty rather than a bare "Approve/Reject" button, log the reviewer's time-on-screen and override rate (a 0% override rate signals rubber-stamping), and ensure reviewers have technical authority to halt or reverse decisions. Third, implement **immutable WORM audit logging** linking `model_version`, `prompt_version`, `input_hash`, retrieved `doc_ids`, output, and `human_decision` via hash chaining. Fourth, run **release governance gates**: slice evals across protected/demographic proxies, red-team regressions, and pre-committed capability/error thresholds documented in a living System Card before every rollout.
- **Cross-questions to expect:**
  - *Why pre-commit to evaluation thresholds (like RSPs) rather than reviewing numbers at launch?* — Launch-date pressure creates severe conflict of interest to rationalize borderline scores; pre-registered thresholds remove subjective grading when shipping deadlines hit.
  - *Where does C2PA / SynthID fit in governance?* — For generative image, audio, and video systems to satisfy synthetic-content provenance and transparency mandates.
- **Trap:** Treating "human-in-the-loop" as satisfied merely by having a human click "Confirm" on an LLM's opaque summary—regulators explicitly reject rubber-stamp approvals lacking evidence visibility and override telemetry.

## 7. Takeaways & Connections

- **Use case sets the regulatory tier:** An identical LLM moves from limited risk to Annex III high-risk depending on application domain; scope compliance at intake.
- **Keep mutable/personal data out of weights:** Store personal data in ACL-enforced RAG with end-to-end deletion lineage across vector DBs, BM25, and semantic caches.
- **Zero-retention DPAs + PII scrubbing:** Route all model calls through a gateway enforcing ZDR, regional residency, Presidio redaction, HMAC pseudonymization, and TTLs.
- **Oversight & documentation are engineering deliverables:** Build anti-rubber-stamp HITL interfaces, tamper-evident audit logs, sliced evals, and honest System Cards.
- **Next & Related:**
  - [Guardrails Architecture & Red Teaming](../15-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md) — Automated PII rails and continuous adversarial testing
  - [AI Application Architecture & Gateway Pattern](../13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md) — Centralizing zero-retention routing and audit telemetry
  - [Eval Datasets & Error Analysis](../14-evaluation-and-error-analysis/02-eval-datasets-and-error-analysis.md) — Demographic slice evaluation and error taxonomy
  - [Image & Video Generation & Understanding](../16-multimodal-and-voice-ai/02-image-and-video-generation-and-understanding.md) — C2PA provenance and synthetic media watermarking
