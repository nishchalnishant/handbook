---
module: "17 — MLOps"
topic: "MLOps Interview Prep"
subtopic: "35 graded Easy, Medium, and Hard MLOps & LLMOps interview questions"
prerequisites: ["00_start-here.md", "README.md"]
difficulty: "intermediate"
tags: ["mlops", "interview", "llmops", "feature-store", "drift", "gpu", "rag"]
status: "unread"
---

# MLOps — Interview Prep

New to ML infrastructure? Read [`00_start-here.md`](00_start-here.md) through [`09_llmops-and-genai.md`](09_llmops-and-genai.md) first — every concept builds incrementally from DevOps fundamentals. This file consolidates all nine lessons into **35 graded Easy / Medium / Hard interview questions**.

```mermaid
flowchart LR
    B["01–02: Model Artifacts & Provenance"] --> F["03–04: DVC, Feast & MLflow Registry"]
    F --> P["05–06: CI/CT/CD Pipelines & Safe Rollouts"]
    P --> O["07–08: Drift Monitoring, GPU Taints & Spot"]
    O --> L["09: LLMOps, RAGAS, vLLM & Routing"]
```

### Core First Principles

- ML systems maintain **three coupled versioned artifacts** (`Code`, `Data`, `Model weights`) instead of one (`Code`); losing any of the three breaks auditability and reproducibility.
- An inference pod returning `HTTP 200` in 15 ms can simultaneously cause a revenue outage if upstream data schemas shift or real-world distributions drift.
- Feature stores, schema gates, and staged rollouts (`Shadow -> Canary -> A/B`) exist to prevent silent divergence between what the model learned offline and what arrives live.
- LLMOps applies identical release discipline to prompts, vector indexes, evaluation rubrics (`RAGAS`), and GPU memory efficiency (`PagedAttention` + continuous batching).

## Easy

**1. What is MLOps?**

MLOps extends DevOps engineering principles — version control, automated pipelines, reproducibility gates, staged deployment, and continuous monitoring — across the machine learning lifecycle (`data ingestion -> feature prep -> training -> evaluation -> serving -> drift feedback`). The goal is dependable, repeatable ML delivery rather than brittle manual notebook handoffs.

**2. In plain engineering terms, what is a trained ML model?**

It is a serialized binary artifact (weights plus preprocessing logic) produced by fitting an optimizer over historical examples instead of coding hand-written `if/else` rules. Like a compiled JAR or container image, it behaves as a deployable artifact whose "source" includes data alongside code. See [01 — ML Basics](01_ml-basics-for-devops.md).

**3. How do training workloads differ from inference workloads operationally?**

Training is an offline, throughput-oriented batch job (often multi-hour on GPUs with periodic checkpoints, analogous to `docker build`). Inference runs live against fresh inputs behind latency SLAs (`<100 ms` online REST/gRPC, batch scoring, or async queues), analogous to running stateless serving containers.

**4. Explain the difference between a Feature and a Label.**

A **feature** is an input column fed into a model (`tickets_30d`, `avg_order_value`), available at both training and inference time. A **label** is the known historical outcome (`churned = 1`) present during training only; at live inference time the label does not exist — it is what the model predicts.

**5. Why must ML systems version three artifacts instead of just Git code?**

Because model weights depend equally on **code**, the exact **training dataset snapshot**, and the resulting **model binary/metadata**. Checking out the same Git commit without pinning the data snapshot and seed yields a different model, making incidents unreproducible and audits impossible. See [02 — ML Lifecycle](02_ml-lifecycle-and-artifacts.md).

**6. What problem does DVC solve that Git alone cannot?**

Git stores full file contents inside `.git/objects/`, which breaks down on multi-GB or TB datasets. **DVC (Data Version Control)** commits tiny `.dvc` hash pointers to Git while storing heavy datasets in S3/GCS/Azure Blob, letting `git checkout <sha> && dvc pull` restore exact historic datasets without repo bloat.

**7. What is a Feature Store, and why does it have both Offline and Online tiers?**

A Feature Store (e.g., Feast, Tecton) defines each feature transformation once and materializes it into two engines: an **Offline Store** (S3 Parquet / BigQuery) optimized for high-throughput multi-million-row training scans, and an **Online Store** (Redis / DynamoDB) serving sub-10 ms key lookups at live inference. See [03 — Data & Features](03_data-and-feature-management.md).

**8. Define training-serving skew.**

Training-serving skew occurs when feature values computed during live inference differ from those seen during training — typically because two codebases reimplement transformations differently or online materialization lags. Because pipelines don't crash, skew degrades prediction accuracy silently.

**9. What is a Model Registry?**

A versioned catalog for vetted model candidates storing artifact URIs, data/code provenance, signature schemas, and lifecycle aliases/stages (`None -> Staging/@challenger -> Production/@champion -> Archived`). It plays the same governance role for models that ECR/ACR plays for tagged release images. See [04 — Registry](04_experiment-tracking-and-registry.md).

**10. What does Experiment Tracking record, and why does team scale demand it?**

Experiment trackers (MLflow, Weights & Biases) record every training attempt's inputs (`hyperparameters`, `dataset ID`, `Git SHA`, `seed`) and outputs (`loss curves`, `metrics`, `confusion matrices`) so engineers compare runs cleanly rather than tracking dozens of trials in ad-hoc spreadsheets.

**11. Distinguish Model Parameters from Hyperparameters.**

**Parameters** (weights) are numeric values learned automatically by the training algorithm and serialized inside the artifact. **Hyperparameters** (`learning_rate`, `max_depth`, `epochs`) are build-time flags set beforehand to control how optimization runs.

**12. How do CI, CT, and CD differ inside an MLOps platform?**

- **CI** tests transformation code and validates incoming data schemas.
- **CT (Continuous Training)** — unique to ML — automatically triggers full retraining pipelines when drift, schedules, or new label volumes cross thresholds.
- **CD** promotes and deploys validated challenger models to production behind evaluation gates and canary traffic. See [05 — Pipelines](05_pipelines-ci-ct-cd-cm.md).

**13. Compare Batch, Online, and Async model serving.**

**Batch:** Scheduled offline scoring over large partitions (`high throughput, latency irrelevant`). **Online:** Synchronous HTTP/gRPC endpoints under strict `<100 ms` p99 budgets. **Async:** Queue-backed workers returning job IDs for slower jobs (`video analysis`, `long document generation`). See [06 — Deployment & Serving](06_deployment-and-serving.md).

**14. What is a Shadow Deployment?**

A **Shadow (Dark Launch)** routes a copy of live production requests to the challenger asynchronously while returning only the champion's prediction to users. It verifies throughput, tail latency, memory headroom, and real-world input parsing with zero user-facing blast radius.

**15. Define Data Drift.**

Data drift (covariate shift) occurs when live input feature distributions $P(X)$ move away from the training baseline while the underlying rule $P(Y \mid X)$ stays unchanged — detected before labels arrive via PSI or JS divergence. See [07 — Monitoring & Drift](07_monitoring-and-drift.md).

## Medium

**16. How does Concept Drift differ from Data Drift, and how does remediation change?**

Data drift shifts *input distributions* ("the questions changed"); Concept drift alters the true *input-to-output mapping* ("the answers changed" — e.g., fraudsters invent a new exploit pattern on identical looking accounts). Concept drift cannot be solved merely by collecting more pre-shift data; you must retrain against newly labeled post-shift ground truth.

**17. What is a Point-in-Time Join, and what fails when engineers omit it?**

When joining historical features onto past training labels, a point-in-time (`ASOF`) join fetches feature values strictly as of $t \le t_{\text{event}}$. Using current mutable database state instead leaks future outcomes backward into training rows, creating unrealistically high offline metrics that fail live.

**18. Define Label Leakage with a concrete production example.**

Label leakage happens when a training column encodes information unavailable at prediction time because it derives from the future label itself — e.g., training claim-approval models with `approval_officer_id` or `disbursement_timestamp`, both `NULL` for unapproved live submissions.

**19. Walk through an automated Continuous Training (CT) pipeline end to end.**

Trigger (`drift threshold`, `schedule`, or `+N labels`) $\to$ **Data Linting Gate** (`Great Expectations / TFDV`) $\to$ **Feature Materialization** (`Feast offline`) $\to$ **Containerized Training** (`MLflow run logging`) $\to$ **Champion vs Challenger Evaluation Gate** $\to$ Register `@challenger` (`Staging`) $\to$ Progressive CD rollout (`Shadow -> Canary -> A/B`). Orchestrated as a cached DAG via Kubeflow, Vertex, SageMaker, or Airflow.

**20. What belongs in an automated Model Evaluation Gate before promotion?**

Compare the challenger against the currently live champion (evaluated on the **same frozen fresh holdout set**) across: headline quality metric (e.g., `PR-AUC`), minority/regional **subgroup slice floors**, calibration checks, model artifact size, and p95/p99 serving latency budgets.

**21. Explain the Shadow $\to$ Canary $\to$ A/B $\to$ Blue/Green progression for new models.**

**Shadow** validates runtime stability/latency (`0%` user impact) $\to$ **Canary** verifies real predictions and live distribution (`~5%` traffic) $\to$ **A/B** measures statistically significant business KPI lift with sticky user hashing $\to$ **Blue/Green** cuts over `100%` while keeping the prior champion warm for instant rollback.

**22. Why can't teams monitor real model accuracy in real time for many domains?**

Because ground-truth outcomes arrive with heavy delay (weeks for subscription churn, months for credit default). Engineers track **leading proxy signals**: input PSI drift, prediction confidence entropy shifts, upstream schema null spikes, and immediate behavioral proxies like CTR.

**23. How do you compute and interpret PSI (Population Stability Index)?**

PSI compares binned reference vs live feature proportions via $\sum (C_i - R_i)\ln(C_i / R_i)$. Standard heuristics: `<0.10` negligible shift, `0.10–0.25` moderate shift requiring monitoring, `>0.25` significant distribution shift justifying investigation or retraining.

**24. How and why do Kubernetes GPU pools use taints and tolerations?**

GPU nodes carry `nvidia.com/gpu=true:NoSchedule` so ordinary CPU services cannot schedule onto costly GPU instances. Only pods declaring matching tolerations and explicit integer `nvidia.com/gpu` resource limits (exposed via the NVIDIA Device Plugin DaemonSet) land there. See [08 — Platform, GPU & Cost](08_platform-gpu-and-cost.md).

**25. Why are Spot/Preemptible VMs ideal for training yet risky as the sole serving tier?**

Frequent checkpointing (`every 500 steps` to S3/GCS) makes training fault-tolerant, capturing 60–90% Spot discounts safely. Online serving requires strict low-latency availability and incurs slow cold starts when pulling multi-GB weights, making abrupt Spot evictions hazardous for live users.

**26. Walk through all stages of a production RAG pipeline.**

Ingestion & chunking $\to$ embedding vectors $\to$ vector database approximate nearest neighbor (`ANN`) search (`pgvector`, `Qdrant`, `Pinecone`, `Weaviate`) $\to$ optional cross-encoder **reranker** $\to$ prompt assembly (`query + retrieved context + citation constraints`) $\to$ LLM generation. See [09 — LLMOps & GenAI](09_llmops-and-genai.md) and [RAG Systems](../../ai-engineering/05-rag-systems/01-rag-architecture-and-when-to-use-it.md).

**27. What are RAGAS metrics, and why do traditional accuracy metrics fail for LLMs?**

Generative outputs are open-ended text without single string ground truth. RAGAS breaks evaluation cleanly into **Context Precision**, **Context Recall** (isolating retrieval quality), **Faithfulness** (ensuring answers rely strictly on retrieved facts without hallucination), and **Answer Relevancy**.

## Hard

**28. Architect an end-to-end ML platform for a mid-size organization layer by layer.**

- **Data Layer:** Object storage (`S3`/`GCS`) + Apache Iceberg or Delta Lake snapshots + Great Expectations data linting.
- **Feature Layer:** Feast with offline warehouse retrieval and Redis online store refreshed via streaming + scheduled jobs.
- **Training & Governance:** Kubeflow/Airflow orchestrated jobs, MLflow backed by managed Postgres + object storage, Spot GPU pools via Karpenter (`ttlAfterEmpty`).
- **Serving & Mesh:** KServe / Triton for classical & CV workloads, **vLLM** for open-weight LLMs, Argo Rollouts / Gateway API for shadow and canary traffic.
- **Observability:** Prometheus for latency/GPU utilization, Evidently AI / Arize for PSI drift feeding back into CT triggers.

**29. Production model precision drops 12% overnight with zero code deployments. Walk through your diagnosis.**

(1) Check infra metrics and live model digest first to rule out silent crash loops or unexpected updates; (2) inspect raw incoming payload schemas and null counts for broken upstream ETL changes; (3) compute feature-level PSI against the training window (`data drift`) sorted by feature importance; (4) check online feature store sync lag (`stale materialization`); (5) inspect recent delayed labels or behavioral KPIs for external `concept drift`.

**30. GPU training pods remain stuck in `Pending` on Kubernetes. Trace your exact triage order.**

1. Run `kubectl describe pod` to read scheduler events (`Insufficient nvidia.com/gpu`, taint mismatch, PVC zone binding).
2. Confirm nodes expose `nvidia.com/gpu` capacity (`kubectl describe node`) and the **NVIDIA Device Plugin** DaemonSet is healthy.
3. Inspect Karpenter / Cluster Autoscaler logs for **regional cloud GPU quota limits** or Spot capacity stockouts across availability zones.
4. Check pod spec for integer `nvidia.com/gpu` limits and valid tolerations matching the GPU NodePool.

**31. Design a safe Level 2 Continuous Training rollout for a high-stakes fraud model.**

Keep data linting, training, and champion-vs-challenger evaluation (`precision`, `recall@1%FPR`, `regional fairness slices`) fully automated, producing a `@challenger` candidate in Staging. For revenue-critical fraud, hold final Production cutover behind a tight automated shadow/canary check plus optional human sign-off (`PR approval in GitOps repo`), maintaining cooldowns against self-reinforcing feedback loops and keeping the `@champion` replica warm for instant revert.

**32. Explain PagedAttention and Continuous Batching, and how they reduce LLM cost per token.**

Autoregressive generation caches prior token keys/values (**KV cache**). Naive engines reserve contiguous `max_seq_len` VRAM per request, wasting >60% on padding and internal fragmentation. **vLLM PagedAttention** divides KV cache into fixed non-contiguous memory pages (like OS virtual memory) plus prefix copy-on-write, boosting concurrent batch sizes dramatically. **Continuous batching** slots new requests in at every token iteration rather than blocking on the longest output in a static batch, maximizing GPU HBM utilization.

**33. Compare Model Routing and Semantic Caching for GenAI cost optimization, and show how they compose.**

**Semantic Caching** checks vector similarity against recent queries to eliminate redundant LLM calls completely (`0 token cost` on hit, **strictly scoped per tenant/ACL**). **Model Routing / Cascades** classify remaining novel queries by complexity, routing straightforward prompts to small low-cost models (`Haiku/8B`) while escalating complex synthesis to frontier models (`Opus/70B+`). Composed in sequence (`Cache -> Router`), both Latency and Token Cost plummet simultaneously.

**34. Your RAG assistant hallucinates answers even when source retrieval looks strong. How do you isolate and remediate it?**

Measure RAGAS components separately instead of guessing: confirm high `context_recall` and `context_precision` first, verifying the right chunks actually entered the prompt. When retrieval is high and `faithfulness` is low, the issue sits in **generation** — remediate via stricter grounding instructions (`cite snippet IDs or respond "not in context"`), lower sampling temperature, structured citations, or smaller concise reranked chunks rather than tuning chunking endlessly.

**35. Design a CI/CD evaluation gate before promoting a new LLM system prompt to production.**

Evaluate every prompt PR against a curated golden dataset (plus adversarial prompt-injection cases) computing baseline-vs-candidate deltas on `faithfulness`, `answer relevancy`, `structured JSON validity`, `p95 latency`, and `mean output tokens` (`cost regression guard`). Block merge automatically if quality or cost violates thresholds, then promote via progressive traffic splitting (`Shadow -> 5% Canary`) watching live user thumbs-down and guardrail triggers. See [AI Eval-Driven Development](../../ai-engineering/14-evaluation-and-error-analysis/01-eval-driven-development.md).
