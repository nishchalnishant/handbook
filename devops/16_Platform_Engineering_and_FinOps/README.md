---
module: "DevOps"
topic: "Platform Engineering and FinOps"
subtopic: "Module overview"
prerequisites: ["../15_Observability_and_SRE/README.md"]
difficulty: "advanced"
tags: [platform-engineering, idp, backstage, finops, cost-optimization, kubernetes, golden-paths]
status: "unread"
---

# Platform Engineering and FinOps

Platform Engineering treats internal operations as a cohesive self-service product (**IDP — Internal Developer Platform**): golden-path scaffolder templates (`Backstage`), Kubernetes control planes (`Crossplane`), and automated guardrails remove ticket queues permanently. **FinOps** pairs that developer autonomy with real-time financial visibility (`Showback / Chargeback`, `OpenCost / Kubecost`, unit economics, Savings Plans, and rightsizing) so teams ship fast without runaway cloud waste.

```mermaid
flowchart TD
    DEV["Product Developer"] -->|"Backstage Template"| IDP["Self-Service Golden Path"]
    IDP --> GIT["Git Repo + Secure CI Pipeline"]
    IDP --> K8S["K8s Manifests + SLO Alerts + Cost Tags"]
    IDP -->|"Crossplane XR Claim"| CLOUD["Provisioned Cloud RDS / S3"]
    K8S --> OP["OpenCost / Kubecost + Kyverno Label Policy"]
    CLOUD --> OP
    OP --> DASH["Team Unit Economics & Showback"]
```

## 1. The Problem & Intuition

Unstructured DevOps scales poorly past 30 engineers: central infra teams drown answering repetitive Slack tickets (`"need a staging namespace + Postgres + CI role"`), while product teams clone brittle legacy Terraform/YAML or over-provision production node pools `4x` above peak usage just to feel safe. Meanwhile, unlabelled shared Kubernetes clusters leave Finance staring at a monthly AWS/Azure invoice with zero clue which service consumed the surge (`tragedy of the commons`). Pairing **Golden Paths** with **mandatory cost attribution** solves developer friction and cost blindness simultaneously.

## 2. First-Principles Mechanics

- **Internal Developer Platforms (IDPs) & Golden Paths vs. Mandates:** An IDP integrates GitOps, CI/CD, Kubernetes, Secrets (`Vault/ESO`), Observability (`Grafana/OTel`), and Service Catalogs (`Backstage`). **Golden Paths** succeed by making the secure, compliant workflow *10x faster and cleaner* than DIY hacking — rather than banning autonomy behind bureaucratic gates.
- **Backstage & Crossplane:** **Backstage** unifies three primitives: **Software Catalog** (service owners, dependencies, tier), **TechDocs** (docs compiled alongside code), and **Scaffolder Templates** (provisioning repo + CI + K8s + DB claim in minutes). **Crossplane** reconciles cloud APIs (`AWS RDS`, `Azure SQL`, `GCS`) using Kubernetes CRDs (**Composite Resource Claims / XRs**), letting product teams self-serve hardened databases without editing Terraform directly.
- **FinOps Loop (`Inform -> Optimize -> Operate`) & Unit Economics:**
  - **Inform:** Enforce `team`, `service`, `env`, `cost-center` labels/tags on admission (`Kyverno`), split shared cluster spend (`nodes`, `PVs`, `egress`) via **Kubecost / OpenCost**, and measure **unit economics** (cost per 1,000 checkouts, not raw aggregate EC2 spend!).
  - **Optimize:** Rightsize from **p95–p99 CPU/RAM usage + 20% headroom**, kill orphaned PVs/idle dev pools at night, combine **Spot** for stateless/batch, and commit **1-yr Compute Savings Plans / Reserved Instances** strictly up to the *verified baseload trough* (not spiky peaks!).
  - **Operate:** Automated budget thresholds (`80%`, `100%`) and `20%` WoW anomaly alerts routed directly to owning team leads.

| Capability | Manual / TicketOps Model | IDP + FinOps Pattern | Measurable Impact |
|---|---|---|---|
| **New Service Bootstrap** | 3–5 days across 4 Slack/Jira queues | Backstage **Golden Path Template** (`<5 min`) | Slashes lead time while enforcing SLSA + tags cleanly |
| **DB Provisioning** | Dev copies unhardened Terraform module | **Crossplane XR Claim** (`Size=medium, Encrypted=true`) | Uniform encryption, backups & VPC isolation automatically |
| **Kubernetes Cost Split** | Unattributed shared cluster bill in Finance | **OpenCost / Kubecost** + Kyverno required labels | Teams own real per-service unit cost cleanly |
| **Savings Commitment** | Reactive on-demand billing or over-committed RIs | Baseload covered via **1-yr Savings Plans** + Spot burst | Captures 30–70% discount without stranding idle spend |

## 3. Worked Numerical / Trace Example

Compute exact **Kubecost Kubernetes attribution** + **Reserved Instance break-even sizing** for a shared EKS platform:
1. **Shared Node Cost Attribution:** A `4 vCPU / 16 GiB` worker costs **`USD 140/month`** (`USD 20/vCPU-mo` + `USD 3.75/GiB-mo` weighted roughly). Namespace `payments` reserves `1.6 vCPU / 6 GiB` while idle slack across pods (`requested - actually_used`) accounts for `30%`. OpenCost charges `payments` for its *allocated share (`max(request, usage)`)* **plus its proportional share of idle node slack** so unused cluster overhead stays visible!
2. **Rightsizing + Savings Plan Math:**
   - Current stateless API fleet runs `24/7` across **20–45 replicas** (`20 replicas = base minimum overnight trough`, `45 = daytime peak`). Total On-Demand cost for 20 baseline replicas (`40 vCPU`): `USD 1,200/month`.
   - Switching the **20-replica constant baseload** to a **1-yr No-Upfront Compute Savings Plan (`~32%` discount)** saves $1,200 \times 0.32 = \mathbf{\text{USD } 384/\text{month}}$ risk-free, while the burst `25` daytime pods scale elastically onto **Spot + Karpenter**, avoiding stranded Savings Plan commitments during weekend traffic dips (`total monthly compute cut ~48%`!).

## 4. Minimal Configuration Pattern

Backstage Scaffolder Template parameterizing compliant Golden Path onboarding + Kyverno cost-label admission policy:

```yaml
# Kyverno ClusterPolicy: reject workloads missing FinOps attribution labels
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: require-finops-labels
spec:
  validationFailureAction: Enforce
  background: true
  rules:
    - name: check-team-and-service-labels
      match:
        any:
          - resources:
              kinds: ["Deployment", "StatefulSet"]
      validate:
        message: "FinOps policy requires labels: team, service, and cost-center."
        pattern:
          metadata:
            labels:
              team: "?*"
              service: "?*"
              cost-center: "?*"
```

Mandatory standardized labeling block propagated by every Golden Path Helm / Backstage scaffold:

```yaml
metadata:
  labels:
    team: "checkout-platform"
    service: "orders-api"
    environment: "production"
    cost-center: "cc-4020"
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **IDP rejected as "Ivory Tower"** | Product engineers bypass platform templates with raw manifests | Templates over-constrained edge cases; slow PR velocity | Treat devs as customers (**Developer NPS**), preserve escape hatches (`custom values`), keep Golden Path faster than DIY |
| **Backstage Catalog rots stale** | Orphaned teams listed for critical Tier-1 services | Ownership entered manually at launch without CI sync | Enforce `catalog-info.yaml` validation + sync from Git `CODEOWNERS` / PagerDuty API |
| **Over-aggressive rightsizing outage** | OOMKills / throttling spike during Monday peak | Downsized requests using weekly **average/p50** CPU/RAM | Size from **p95–p99 + 20% burst buffer** (plus VPA recommendations in `Off` review mode first) |
| **Crossplane `prune` drops prod RDS** | Gitops removal or bad CRD edit deletes cloud DB | `deletionPolicy: Delete` left active on stateful production claims | Enforce `deletionPolicy: Orphan` + deletion-protection locks on prod DB/bucket XRs |
| **Unallocated `"__idle__"` swallows 40% of bill** | Every team says *"our pods look cheap"* while cloud bill soars | Over-sized node pools or unscheduled `DaemonSet`/daemon buffers | Measure **cluster efficiency** (`used / cluster_capacity`), tune Karpenter consolidation |

*What breaks first in practice:* **Enforcing rigid mandates instead of building genuinely better defaults** — followed closely by committing **100% 3-year Reserved Instances before rightsizing workloads cleanly first** (locking in 2x over-provisioned waste!).

## 6. Interview Angles

- **[Easy]** Contrast **Showback** and **Chargeback** in FinOps, and explain **Unit Economics**.
  - *Answer:* **Showback** reports each squad's attributed cloud spend transparently so engineers see cost consequences before altering budgets. **Chargeback** bills spend directly against each department's P&L. **Unit economics** (`cost per 1,000 API calls`, `cost per active subscriber`) separates *healthy business growth* (higher bill alongside lower cost/request) from *wasteful inefficiency*.
- **[Medium]** Explain why **Golden Paths** succeed in Platform Engineering where strict compliance gates fail, and how **Crossplane** complements Terraform.
  - *Answer:* A Golden Path bundles pre-wired repo scaffolding, CI pipelines, SLSA signing, OpenTelemetry dashboards, and cost labels into a single 5-minute template — product engineers adopt it eagerly because it eliminates days of boilerplate. **Terraform** works brilliantly for bootstrapping shared foundational cloud layers (`VPC`, `IAM`, `EKS`), while **Crossplane** exposes self-service cloud dependencies (`RDS`, `S3`, `SQS`) natively inside Kubernetes clusters using unified GitOps (`ArgoCD` + `RBAC` + continuous drift reconciliation).
- **[Hard]** Walk through diagnosing and eliminating a `35%` quarterly cloud cost spike across a 25-team EKS + AWS platform without degrading reliability.
  - *Answer:* (1) **Inform:** Query Cost Explorer (`UsageType` split: `Compute`, `NAT/Cross-AZ Data`, `EBS gp3/Snapshots`, `Managed DBs`) and **OpenCost/Kubecost** by `namespace` and `team` label to separate *volume growth* (higher QPS $\implies$ check unit cost) from *waste*. (2) **Quick Wins (`Zero Risk`):** Clean unattached EBS volumes/snapshots, turn off idle dev/staging EKS nodes nightly, add free **S3/DynamoDB Gateway VPC Endpoints** to zero out heavy NAT processing charges, and replace cross-AZ chatty routing using Topology Aware Hints. (3) **Rightsize Before Committing:** Analyze p99 usage (`Kubecost` / `VPA`) to shave oversized pod requests (`>2x` request-to-usage slack) and consolidate nodes via Karpenter before purchasing **1-yr Compute Savings Plans** sized solely for the verified baseload trough.
- **Cross-questions to expect:** How do DORA (`Deployment Frequency, Lead Time, CFR, MTTR`) and SPACE metrics prove IDP ROI to leadership? How do you handle shared multi-tenant ingress/NAT/Prometheus costs fairly in OpenCost?
- **Trap:** Buying 3-year Reserved Instances or Savings Plans *before* rightsizing bloated requests and adding Karpenter — permanently locking you into paying for idle over-allocated hardware!

## 7. Takeaways & Connections

- Treat your Internal Developer Platform as a product: measure adoption and **DORA metrics**, pave **Golden Paths** via **Backstage + Crossplane**, and keep `deletionPolicy: Orphan` on stateful cloud claims.
- Execute FinOps in strict sequence: **Attribute (`OpenCost/labels`) $\to$ Rightsize (`p95 + headroom`) $\to$ Eliminate network/idle waste $\to$ Commit Savings Plans strictly up to baseload**.
- **Deepen:** [Internal Developer Platforms](notes/platform-engineering-idp.md) · [FinOps & cost optimization](notes/finops-cost-optimization.md) · [Interview Q&A](interview.md)
- **Next module:** [17 — MLOps for DevOps Engineers](../17_MLOps/README.md)
