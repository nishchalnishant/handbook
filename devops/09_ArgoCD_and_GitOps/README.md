---
module: "DevOps"
topic: "ArgoCD and GitOps"
subtopic: "Module overview"
prerequisites: ["../08_GitLab_CI/README.md"]
difficulty: "intermediate"
tags: [argocd, gitops, flux, sync, progressive-delivery, kubernetes, app-of-apps, helm]
status: "unread"
---

# ArgoCD and GitOps

GitOps flips delivery trust upside down: instead of CI holding cluster-admin keys and executing imperative `kubectl apply` commands across firewalled production clusters, an in-cluster **GitOps reconciliation controller (ArgoCD / Flux)** pulls desired manifests continuously from Git and converges live Kubernetes state to match. Answering *"what is running in production right now?"* becomes reading `git log` rather than scraping live clusters.

```mermaid
flowchart LR
    DEV["CI / Developer"] -->|"git push (signed manifest SHA)"| GIT["GitOps Repo (Single Source of Truth)"]
    GIT -->|"Webhook / 3m Poll"| ARGO["ArgoCD Controller"]
    ARGO -->|"Compare Desired vs Live"| K8S["Kubernetes API Server"]
    ARGO -->|"OutOfSync + selfHeal: true"| K8S
    K8S -->|"Sync Status & Health Status"| ARGO
    ARGO -->|"Canary Metric Check"| PROM["Prometheus + Argo Rollouts"]
```

## 1. The Problem & Intuition

Push-based CI delivery (`CI -> kubectl apply`) fails at scale for two structural reasons: security blast radius (compromise of a CI runner leaks admin kubeconfigs for every production cluster) and **silent configuration drift** (an on-call engineer runs `kubectl edit` at 3 AM, fixing production tonight while leaving Git stale so next week's deploy wipes out the hotfix). Pull-based GitOps closes both gaps: clusters hold outbound read-only Git access only, and `selfHeal: true` reverts manual hotfixes automatically — or flags `OutOfSync` drift instantaneously.

## 2. First-Principles Mechanics

- **Two Orthogonal Status Axes (`Sync` vs. `Health`):**
  - **Sync Status (`Synced` / `OutOfSync`):** Does live Kubernetes API object YAML match the Git manifest revision?
  - **Health Status (`Healthy` / `Progressing` / `Degraded` / `Missing`):** Are deployed pods actually running, ready, and serving traffic? An application can be **`Synced` yet `Degraded`** (Git YAML applied faithfully, pods are crashing in `CrashLoopBackOff`). Both must go green for release verification.
- **Automated Sync (`prune` & `selfHeal`):** `prune: true` deletes Kubernetes objects removed from Git (handle carefully — renaming folders cleanly or leaving `prune: false` in stateful namespaces prevents accidental DB deletion); `selfHeal: true` overwrites unauthorized manual `kubectl edit` changes right back to Git state.
- **Scaling via `AppProject`, `ApplicationSet` (Matrix/Git Generators), and App-of-Apps:** `AppProject` isolates multi-tenant boundaries (allowed repos, clusters, namespaces, CRDs). Modern `ApplicationSet` replaces brittle manually maintained App-of-Apps boilerplate by dynamically templating `Application` objects across Git directories or multi-cluster labels.
- **Progressive Delivery (`Argo Rollouts`):** Extends standard Deployments with Canary traffic splits (`setWeight: 10` $\to$ `AnalysisTemplate` querying Prometheus error rate / p99 latency $\to$ auto-promote or instant auto-abort).

| Delivery Axis | Push-Based CI (`kubectl apply`) | Pull-Based GitOps (ArgoCD / Flux) | Architectural Advantage |
|---|---|---|---|
| **Cluster Credentials** | Stored externally in CI runners | Never leaves cluster (pull-only SSH/App token) | Eliminates CI runner $\to$ prod cluster lateral takeover |
| **Manual Hotfix Drift** | Invisible until next deploy clobbers it | Immediate **`OutOfSync`** alert + optional `selfHeal` | Single auditable truth inside Git |
| **Rollback Mechanism** | Re-run stale CI pipeline job | **`git revert <sha>`** (immutable declarative state) | Fast, deterministic, offline-safe revert |
| **Multi-Cluster Fanout** | Complex bash loops in CI jobs | Declarative **`ApplicationSet` cluster generator** | Manages 50+ clusters consistently |

## 3. Worked Numerical / Trace Example

Trace a **server-side mutation loop vs real canary rollback** in ArgoCD:
1. **Sync Loop Case:** An application stays perpetually **`OutOfSync`** (`auto-sync` runs 10 times/hour). Comparing live vs Git manifests shows Kubernetes mutating webhook / HPA continuously updates `spec.replicas` (HPA changed `3 -> 7` under load, while Git declares `replicas: 3`)! **Fix:** Omit `spec.replicas` from Git manifests when HPA manages scaling, or configure `ignoreDifferences` on `/spec/replicas` (or `RespectIgnoreDifferences=true`), stopping sync thrashing immediately without disabling `selfHeal`.
2. **Argo Rollouts Canary Abort Trace:** Rollout starts v2 at **`10%` weight** for `5 min`, running Prometheus `AnalysisTemplate` every `60s` (`successCondition: result[0] < 0.01` error rate, `failureLimit: 2`). At `t = 2m`, v2 hits `0.032` (`3.2%` 5xx) across 2 consecutive measurements $\implies$ Rollouts immediately flips VirtualService weight back to **`100%` v1**, scales v2 ReplicaSet to `0`, and marks rollout `Degraded` — containing failure blast radius cleanly to 10% for `< 2` minutes without paging humans to run manual `kubectl`.

## 4. Minimal Configuration Pattern

ArgoCD `Application` with `selfHeal`, foreground pruning propagation, exponential retry backoff, and HPA `ignoreDifferences` hygiene:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: api-server
  namespace: argocd
  finalizers:
    - resources-finalizer.argocd.argoproj.io
spec:
  project: team-platform
  source:
    repoURL: https://github.com/company/k8s-manifests.git
    targetRevision: HEAD
    path: apps/api-server/overlays/production
  destination:
    server: https://kubernetes.default.svc
    namespace: production
  ignoreDifferences:
    - group: apps
      kind: Deployment
      jsonPointers: [/spec/replicas]   # Let HPA own replica scaling without OutOfSync drift
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
      - ServerSideApply=true
      - RespectIgnoreDifferences=true
    retry:
      limit: 5
      backoff:
        duration: 5s
        factor: 2
        maxDuration: 3m
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Infinite Sync / Mutation thrash** | App flashes `Syncing` endlessly (`etcd` write pressure) | HPA, Vault agent injector, or Admission Webhook mutates fields committed in Git | Omit HPA `spec.replicas` + enable `ignoreDifferences` & `RespectIgnoreDifferences=true` |
| **`prune: true` accidental mass delete** | Production PVC/namespace wiped during directory move | Manifest refactor deleted old path while parent Application stayed `prune: true` | Annotate critical stateful PVCs/namespaces with `argocd.argoproj.io/sync-options: Prune=false` |
| **CI commits back into GitOps repo recursively** | CI loop commits image tag $\to$ triggers itself | Bot push lacked `[skip ci]` or CI ran on GitOps manifest repo indiscriminately | Separate **App Code Repo** (CI builds image) from **GitOps Manifest Repo** (`paths:` filter) |
| **Secrets committed in plaintext YAML** | Plain Kubernetes `Secret` sits base64-encoded in Git | Misunderstanding base64 as encryption | Use **External Secrets Operator (ESO)** or **SealedSecrets** (`SOPS`) synced from Vault/AWS SM |

*What breaks first in practice:* **HPA vs Git `spec.replicas` fighting** (`selfHeal` resetting autoscale replicas down during traffic bursts!) and **plaintext `Secret` manifests** accidentally pushed into GitOps repos without External Secrets / SealedSecrets.

## 6. Interview Angles

- **[Easy]** Why does ArgoCD show both **Sync Status** and **Health Status**, and how can an app be `Synced` yet broken?
  - *Answer:* **Sync** compares rendered Git manifests against etcd objects (`Synced` = API objects match Git). **Health** evaluates runtime status conditions (`pods ready`, `rollout complete`). If Git deploys valid YAML referencing a bad env var or OOM memory limit, ArgoCD applies it cleanly (`Synced`) while pods enter `CrashLoopBackOff` (`Degraded`).
- **[Medium]** How do you prevent HPA (HorizontalPodAutoscaler) from fighting ArgoCD `selfHeal: true` during traffic surges?
  - *Answer:* Never hardcode `spec.replicas` in Deployment templates managed by HPA (or omit it in Helm values when `autoscaling.enabled: true`), and configure `ignoreDifferences` for `apps/Deployment` `/spec/replicas` paired with `syncOptions: ["RespectIgnoreDifferences=true"]` so ArgoCD neither flags `OutOfSync` nor overwrites live HPA replica counts.
- **[Hard]** Design a zero-downtime GitOps deployment pipeline for a critical microservice requiring PostgreSQL schema migrations (`expand/contract`), canary verification, and zero shared CI cluster credentials.
  - *Answer:* Split into **App CI** (builds signed image `@sha256` and opens PR updating `image:` digest in `envs/prod/` on the separate GitOps repo) and **ArgoCD + Argo Rollouts** inside each cluster pulling via read-only GitHub App credentials. Enforce backward-compatible **Expand-Contract DB migrations**: Phase 1 PR runs `PreSync` hook Job (`helm.sh/hook: pre-upgrade` or `argocd.argoproj.io/hook: PreSync` + `HookDeletePolicy: BeforeHookCreation`) adding nullable columns cleanly; Rollouts then canary-tests v2 at `10% -> 50% -> 100%` against a Prometheus latency/5xx `AnalysisTemplate` (auto-aborting safely while keeping old v1 pods compatible with expanded schema); Phase 2 separate release after soak drops deprecated columns (`Contract`). Keep secrets solely in Vault/Cloud SM fetched by **External Secrets Operator**.
- **Cross-questions to expect:** Compare **App-of-Apps** vs **`ApplicationSet`**, and **ArgoCD** vs **Flux v2**. How do you handle `PreSync` hooks safely when `sync` retries after failure?
- **Trap:** Putting secrets into GitOps YAML (`Secret` with base64 `stringData`/`data`) or storing both source code and production manifests on the exact same branch triggering infinite CI-push loops.

## 7. Takeaways & Connections

- Enforce clean separation between **CI** (builds signed immutable image, opens PR to GitOps repo) and **Pull GitOps CD** (ArgoCD reconciles cluster state safely without exposing kubeconfigs externally).
- Protect stateful resources (`Prune=false`), exclude HPA `/spec/replicas` drift (`RespectIgnoreDifferences=true`), and never store raw Kubernetes `Secret` data unencrypted in Git.
- **Deepen:** [ArgoCD architecture deep dive](notes/argocd-architecture.md) · [Progressive delivery & GitOps at scale](notes/progressive-delivery-and-gitops-at-scale.md) · [Interview Q&A](interview.md)
- **Next module:** [10 — Terraform and Infrastructure as Code](../10_Terraform/README.md)
