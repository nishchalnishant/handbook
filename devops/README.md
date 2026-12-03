---
module: "DevOps"
topic: "DevOps Engineering Handbook"
subtopic: "Curriculum home, 19-module map, 12-week & 4-week study plans, and quick study aids"
prerequisites: []
difficulty: "beginner"
tags: ["handbook", "devops", "sre", "platform-engineering", "mlops", "kubernetes", "interview-prep"]
status: "unread"
---

# DevOps, SRE, Platform & MLOps Handbook

Welcome to the **DevOps Engineering Handbook** — an intuition-first, production-grounded curriculum spanning **19 core engineering modules**, **4 structural curriculum phases (`Learning_Path/`)**, **KCNA cloud-native reference tracks**, and unified interview study aids designed to take engineers from fundamentals to senior/staff readiness.

> [!NOTE]
> **How Lessons Are Built:** Every module overview (`README.md`) and MLOps lesson follows the unified **7-Section Mastery Blueprint** aligned with [`ai-engineering/`](../ai-engineering/README.md): Intuition $\to$ First-Principles Mechanics $\to$ Worked Calculation / War-Story Trace $\to$ Minimal Configuration Pattern $\to$ Production Failure Modes $\to$ `[Easy]/[Medium]/[Hard]` Interview Angles $\to$ Connections.

---

## 1. Curriculum Architecture

```mermaid
flowchart TD
    P1["Foundations: 01 Linux · 02 Networking · 03 Git"] --> P2["Containers & Cluster Core: 04 Docker · 05 Kubernetes · 18 Helm · 19 Kong"]
    P2 --> P3["CI/CD & GitOps: 06 Jenkins · 07 GitHub Actions · 08 GitLab CI · 09 ArgoCD"]
    P3 --> P4["IaC & Cloud: 10 Terraform · 11 Ansible · 12 Azure · 13 AWS"]
    P4 --> P5["Reliability, Security & Platforms: 14 DevSecOps · 15 Observability/SRE · 16 IDP/FinOps"]
    P5 --> P6["MLOps & GenAI Infra: 17 MLOps (plus cross-links to ai-engineering)"]
    P6 --> AIDS["Quick Cram: Cheatsheet · Flowcharts · Flashcards · Glossary · Interview Drills"]
```

---

## 2. Complete 19-Module Curriculum Map

| # | Module | Core Mechanics & Senior Focus | Canonical Entry & Prep |
|---|---|---|---|
| **01** | **Linux & Scripting** | Kernel `/proc`, PID 1 signals (`exec`), cgroup OOM `137`, inodes vs blocks, `set -euo pipefail` | [Module 01](01_Linux_and_Scripting/README.md) · [Interview](01_Linux_and_Scripting/interview.md) |
| **02** | **Networking** | `L7 -> L4 -> L3` triage, `ndots:5` DNS amplification, CIDR sizing, TLS/SNI, stateful SG vs stateless NACL | [Module 02](02_Networking/README.md) · [Interview](02_Networking/interview.md) |
| **03** | **Git & Version Control** | Object DAG (`blob/tree/commit`), `rebase` vs `merge`, `revert`, `reflog`, `bisect`, trunk-based protection | [Module 03](03_Git_and_Version_Control/README.md) · [Interview](03_Git_and_Version_Control/interview.md) |
| **04** | **Docker & Containers** | Namespaces, cgroup CFS throttling, Overlay2 cache ordering, multi-stage `distroless`, custom DNS bridge | [Module 04](04_Docker/README.md) · [Interview](04_Docker/interview.md) |
| **05** | **Kubernetes** | Reconciliation loops, `etcd` quorum, HPA math, QoS eviction, probes, `preStop` drains, CNI & RBAC | [Module 05](05_Kubernetes/README.md) · [Runbooks](05_Kubernetes/troubleshooting.md) · [Interview](05_Kubernetes/interview.md) |
| **06** | **Jenkins CI/CD** | Controller `numExecutors: 0`, JCasC YAML, ephemeral Kubernetes agents, tagged Shared Libraries | [Module 06](06_Jenkins/README.md) · [Interview](06_Jenkins/interview.md) |
| **07** | **GitHub Actions** | OIDC keyless STS auth, 40-char SHA pinning, `pull_request` vs `pull_request_target`, ephemeral ARC | [Module 07](07_GitHub_Actions/README.md) · [Interview](07_GitHub_Actions/interview.md) |
| **08** | **GitLab CI/CD** | `workflow: rules:` dedup, `needs:` DAG critical-path speedup, Kaniko rootless builds, parent-child | [Module 08](08_GitLab_CI/README.md) · [Interview](08_GitLab_CI/interview.md) |
| **09** | **ArgoCD & GitOps** | Pull reconciliation, `Synced` vs `Healthy`, `ApplicationSet`, HPA drift exclusion, Argo Rollouts canaries | [Module 09](09_ArgoCD_and_GitOps/README.md) · [Interview](09_ArgoCD_and_GitOps/interview.md) |
| **10** | **Terraform & IaC** | Resource DAG, blast-radius state isolation, `for_each` vs `count`, `moved {}` / `import {}`, OPA/Sentinel | [Module 10](10_Terraform/README.md) · [Interview](10_Terraform/interview.md) |
| **11** | **Ansible** | Idempotent SSH modules, `validate:` + change-only handlers, `serial` canary rollouts, Vault runtime auth | [Module 11](11_Ansible/README.md) · [Interview](11_Ansible/interview.md) |
| **12** | **Microsoft Azure** | AKS Workload Identity (OIDC), Azure CNI Overlay subnet math, Private Endpoints + DNS Links, AGIC 502 triage | [Module 12](12_Azure/README.md) · [Interview](12_Azure/interview.md) |
| **13** | **AWS** | IMDSv2 `hop=1`, IRSA / EKS Pod Identity, free Gateway VPC Endpoints (`S3`/`Dynamo`), TGW non-transitive peering | [Module 13](13_AWS/README.md) · [Interview](13_AWS/interview.md) |
| **14** | **DevSecOps** | Secrets/SAST/SCA/DAST, Syft SBOM, Cosign `@sha256` + SLSA provenance, Kyverno gates, Vault dynamic leases | [Module 14](14_DevSecOps/README.md) · [Interview](14_DevSecOps/interview.md) |
| **15** | **Observability & SRE** | OTel correlation, Prometheus cardinality traps, RED/USE, 30-day SLO error budgets & multi-window burn alerts | [Module 15](15_Observability_and_SRE/README.md) · [Guide](15_Observability_and_SRE/notes/troubleshooting_guide.md) |
| **16** | **Platform Eng & FinOps** | Backstage Golden Paths, Crossplane XRs, OpenCost attribution, rightsize before Savings Plans/RI commits | [Module 16](16_Platform_Engineering_and_FinOps/README.md) · [Interview](16_Platform_Engineering_and_FinOps/interview.md) |
| **17** | **MLOps & LLMOps** | Code+Data+Model lineage (`DVC/MLflow`), `Feast` point-in-time joins, CT gates, PSI drift, GPU/Spot, RAGAS/vLLM | [Module 17](17_MLOps/README.md) · [Track (`00`–`09`)](17_MLOps/00_start-here.md) · [Interview](17_MLOps/interview.md) |
| **18** | **Helm** | Values merge precedence, `--atomic` recovery, `before-hook-creation`, CRD separation, OCI registries | [Module 18](18_Helm/README.md) · [Interview](18_Helm/interview.md) |
| **19** | **Kong API Gateway** | Hybrid/DB-less KIC topology, deterministic plugin priority (`Auth > RateLimit > Log`), Redis rate limits | [Module 19](19_Kong/README.md) · [Interview](19_Kong/interview.md) |

---

## 3. Study Aids & Cross-Cutting Tracks

| Resource | Purpose | Direct Link |
|---|---|---|
| **Cheatsheet** | 1-page formulas, live outage CLI commands, Kubernetes QoS & production defaults | [CHEATSHEET.md](CHEATSHEET.md) |
| **Flowcharts** | 10 Mermaid troubleshooting and architecture decision trees | [FLOWCHARTS.md](FLOWCHARTS.md) |
| **Flashcards** | 90 active-recall collapsible Q&A cards across all 19 modules | [FLASHCARDS.md](FLASHCARDS.md) |
| **Glossary** | 97 A–Z technical definitions with production pitfalls and module links | [GLOSSARY.md](GLOSSARY.md) |
| **Learning Path** | Structured 4-phase syllabus (`Phase 1` $\to$ `Phase 4`), CI/CD lifecycle & Capstones | [Learning_Path/README.md](Learning_Path/README.md) |
| **Interview Playbook** | Structured diagnostic answer frameworks & realistic outage scenario drills | [Playbook](Interview_Prep/devops-interview-playbook.md) · [Drills](Interview_Prep/scenario-drills.md) |
| **System Design & Behavioral** | 10 DevOps/cloud architecture problems, STAR leadership bank & career progression | [system-design.md](system-design.md) · [behavioral.md](behavioral.md) |
| **AI & LLM Systems Deep Dive** | Full LLM serving physics, RAG, agents & evaluation curriculum | [AI Engineering Handbook](../ai-engineering/README.md) |

---

## 4. Recommended Schedules (12-Week Deep Track & 4-Week Interview Sprint)

| Pace | Phase 1 (Foundations) | Phase 2 (Delivery & Infra) | Phase 3 (Reliability & Cloud) | Phase 4 (Architecture & Cram) |
|---|---|---|---|---|
| **12-Week Deep** | **Weeks 1–3:** Modules `01–03` + [Phase 1](Learning_Path/phase-1-foundations.md) | **Weeks 4–6:** Modules `04–11`, `18–19` + [Phase 2](Learning_Path/phase-2-platform-and-delivery.md) | **Weeks 7–9:** Modules `12–15` + [Phase 3](Learning_Path/phase-3-sre-and-operations.md) | **Weeks 10–12:** Modules `16–17`, Capstones & Mock Drills |
| **4-Week Sprint** | **Days 1–5:** Linux, Net & Git modules (`01–03`) + CLI drills | **Days 6–14:** K8s, Docker, CI/CD, GitOps & Terraform (`04–10`) | **Days 15–22:** AWS/Azure, DevSecOps, SRE SLOs & FinOps (`12–16`) | **Days 23–28:** [CHEATSHEET](CHEATSHEET.md), [FLOWCHARTS](FLOWCHARTS.md), [FLASHCARDS](FLASHCARDS.md) & Scenario Mocks |

For full file navigation across all 200+ notes, companion guides, and the 34 KCNA certification notes, see [SUMMARY.md](SUMMARY.md).
