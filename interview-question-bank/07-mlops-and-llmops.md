---
module: "Interview Question Bank"
topic: "Revision Questions"
subtopic: "MLOps and LLMOps"
prerequisites: ["README.md"]
difficulty: "advanced"
tags: ["interview-prep", "mlops", "llmops", "question-bank"]
status: "unread"
---
# 7. MLOps and LLMOps

If your resume shows production ML, interviewers go deep here. ★ = asked very often. Deeper notes: [MLOps interview](../devops/17_MLOps/interview.md), [AI architecture and LLMOps](../ai-engineering/13-ai-architecture-and-llmops/README.md), [production ML](../ml/11-production-ml/README.md).

## A. MLOps

**Q1 [Easy] ★ What does an ML lifecycle look like in production?** Data → features → training → evaluation → registry → deployment → monitoring → retraining, with versioning of data, code and models at each step.

**Q2 [Medium] ★ How do you version data and models?** Data snapshots or DVC/lakehouse versions, model registry (MLflow) with metrics and lineage, git commit for code, config files for hyperparameters. Any model should be reproducible from those ids.

**Q3 [Medium] ★ What is a feature store and why use one?** Shared, reusable features with an offline store (training, point-in-time correct joins) and an online store (low-latency serving), so training and serving compute features the same way (no training/serving skew).

**Q4 [Medium] ★ Training/serving skew.** Features computed differently in training and production. Prevent with one shared feature code path, feature store, logging serving features and comparing distributions.

**Q5 [Medium] ★ Deployment strategies.** Shadow (run alongside, no user impact), canary (small % of traffic), blue-green (switch all at once with fast rollback), A/B (measure business impact).

**Q6 [Medium] ★ What do you monitor for a model in production?** Service: latency, errors, throughput, cost. Data: missing values, schema, input drift. Model: prediction distribution, performance on delayed labels, calibration. Business KPI.

**Q7 [Medium] When do you retrain?** On a schedule, when drift or performance crosses a threshold, or when new labelled data arrives; always gate the new model on an evaluation against the current one.

**Q8 [Medium] CI/CD/CT for ML.** CI: tests on code and data schemas. CD: build and deploy the serving image. CT: automated retraining pipeline with evaluation gates before promotion.

**Q9 [Medium] Airflow essentials.** DAGs of tasks; tasks should be idempotent so retries and backfills are safe; use sensors sparingly; pass data via storage not XCom; data-quality checks as tasks.

**Q10 [Medium] Serving an ML model at low latency.** Export to ONNX or TorchScript, batch requests, keep the model in memory, autoscale on AKS/Kubernetes, cache features, measure p95/p99 not averages.

**Q11 [Medium] Kubernetes basics for ML.** Deployment, Service, HPA for autoscaling, resource requests and limits, GPU node pools, readiness and liveness probes, rolling updates.

**Q12 [Medium] Terraform basics.** Declarative infrastructure, state file (remote with locking), plan before apply, modules for reuse, workspaces or separate state per environment, drift detection.

## B. LLMOps

**Q13 [Medium] ★ What is different about LLMOps?** You rarely train; you manage prompts, model versions and providers, evals instead of accuracy alone, token cost, latency, safety, and non-deterministic output.

**Q14 [Medium] ★ What is an AI/LLM gateway?** One entry point for all LLM calls: auth, rate limits and quotas per team, routing and fallback across providers and regions, caching, cost tracking, logging and PII redaction.

**Q15 [Medium] ★ Design multi-provider or multi-region failover.** Health checks and a circuit breaker per endpoint; retry 429 with backoff or move to another endpoint; fail over on 5xx and timeouts; respect data residency rules; avoid retry storms with jitter and budgets.

**Q16 [Medium] ★ How do you version and roll out prompts?** Prompts in version control or a registry with ids; each change runs the eval suite; roll out behind a flag or canary; log the prompt version with every request.

**Q17 [Medium] Semantic caching: when is it safe?** Return a cached answer for a similar query above a similarity threshold. Safe for FAQ-like, non-personal queries; risky when small wording changes matter or answers depend on the user. Tune the threshold on real pairs.

**Q18 [Medium] ★ Observability for LLM apps.** Trace every request: prompt version, model, tokens, cost, latency per step, tool calls, retrieved documents, user feedback. OpenTelemetry plus Langfuse or similar. Redact PII before logging.

**Q19 [Medium] Online evaluation.** Sample production traffic for judge or human review, track thumbs and edit rates, A/B test model or prompt changes on business metrics.

**Q20 [Hard] ★ The model provider changed the model and quality dropped. How do you prevent and catch this?** Pin model versions, run the eval suite on any version change, keep a canary on fixed test prompts, alert on metric shifts, and keep a fallback model.

**Q21 [Medium] Cost governance.** Budgets and quotas per team or key, per-request token caps, dashboards of cost per feature, routing to smaller models, alerts on spikes.

**Q22 [Medium] Secrets and identity for AI services on Azure.** Managed identities over keys where possible, Key Vault for secrets, rotation with an overlap period, least privilege, private endpoints.
