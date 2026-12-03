---
module: "DevOps"
topic: "Helm Package Manager"
subtopic: "Module overview"
prerequisites: ["../17_MLOps/README.md"]
difficulty: "intermediate"
tags: [helm, kubernetes, charts, templates, values, releases, helmfile, oci]
status: "unread"
---

# Helm Package Manager

Helm packages complex Kubernetes applications into parameterized, versioned bundles (**Charts**) while tracking release state as immutable Kubernetes Secrets so teams can execute atomic multi-manifest installs, diffs, upgrades, and one-command rollbacks (`helm rollback`) cleanly across environments.

```mermaid
flowchart TD
    CMD["helm upgrade --install --atomic"] --> MERGE["Values Merge (Chart -> -f env -> --set)"]
    MERGE --> RENDER["Go Templates + Sprig + _helpers.tpl"]
    RENDER --> HOOK1["Pre-Upgrade Hook (e.g. DB Expand Job)"]
    HOOK1 --> APPLY["Apply Manifests to K8s API"]
    APPLY --> WAIT{"Pods Ready Within --timeout?"}
    WAIT -->|"Yes"| REV["Write Compressed Release Secret (Rev N+1)"]
    WAIT -->|"No (--atomic)"| RB["Automatic Rollback to Rev N"]
```

## 1. The Problem & Intuition

Maintaining raw copied YAML directories (`dev/`, `staging/`, `prod/`) across dozens of microservices explodes quickly into drift: a security context patch applied to production never gets backported to staging, rolling back a failed 14-object deploy (`Deployment + ConfigMap + Service + HPA + RBAC`) misses two changed resources by hand, and CI breaks when partial applies leave half a release broken in `Pending`. Helm turns a loose folder of YAML manifests into an atomic, versioned release unit (`release revision N`).

## 2. First-Principles Mechanics

- **Chart Anatomy & `values` Merge Precedence:** Every chart carries `Chart.yaml` (chart `version` vs packaged `appVersion`, subchart `dependencies`), `values.yaml` (sane defaults), `templates/` (Go `text/template` + Sprig helpers rendering K8s objects + `_helpers.tpl` partials), `charts/` (packaged dependency `.tgz`), and optional `crds/` (installed once on initial install — **Helm intentionally skips upgrading CRDs automatically during `helm upgrade` to prevent deleting cluster custom resources!**). Precedence resolves strictly lowest $\to$ highest: `chart values.yaml` < `subchart parent override` < `-f base.yaml` < `-f env.yaml` < `--set key=val`.
- **Releases, Secrets & `--history-max`:** Each install/upgrade creates a compressed gzip release object stored by default as a Kubernetes `Secret` (`sh.helm.release.v1.<name>.v<N>`) in the target namespace containing the full rendered manifest set. Setting `--history-max 10` avoids bloating `etcd` across hundreds of CI deploys.
- **Lifecycle Hooks (`pre-upgrade`, `post-install`, `hook-delete-policy`):** Annotated `Jobs` execute pre/post rollout tasks (schema expand migrations, smoke tests). Always attach `"helm.sh/hook-delete-policy": before-hook-creation,hook-succeeded` — otherwise upgrading a chart crashes immediately with `jobs.batch "db-migrate" already exists`!
- **Helm vs. Kustomize & GitOps (`ArgoCD` + `Helmfile`):** Helm shines for reusable third-party software & cross-team platform golden-path charts (`templates` + OCI chart registries `oci://`); Kustomize excels at template-free last-mile patching without Go syntax. Paired inside ArgoCD or **Helmfile**, Helm renders deterministically into Git-driven reconciliation.

| Mechanism | Common Pitfall | Production Rule | Reason |
|---|---|---|---|
| **Atomic Upgrade** | `helm upgrade` exits `0` while pods CrashLoop | Always pass **`--wait --timeout 5m --atomic`** (outside GitOps) | Reverts entire broken revision cleanly if readiness fails |
| **Hook Job Cleanup** | Second deploy crashes on existing hook Job name | Add **`hook-delete-policy: before-hook-creation,hook-succeeded`** | Prevents immutable `Job.spec` collisions across revisions |
| **CRD Upgrades** | Chart bumped major CRDs; `helm upgrade` didn't apply | Apply CRDs deliberately via GitOps/Kustomize prior to app sync | Protects production custom resources from unintended deletions |
| **Release History** | `etcd` fills with 500 old Secrets (`1 MB+` limit risk) | Enforce **`--history-max 10`** + clean stuck `pending-upgrade` locks | Keeps cluster control plane healthy during frequent CD |

## 3. Worked Numerical / Trace Example

Trace a **Helm Values Override Precedence & `--atomic` Rollback Crash Recovery**:
Suppose base chart `values.yaml` sets `replicaCount: 1`, `image.tag: "dev"`, `resources.limits.memory: "256Mi"`. Team runs:
```bash
helm upgrade --install api oci://reg.acme/charts/svc --version 2.1.0 \
  -f values-common.yaml \     # sets replicaCount: 3, limits.memory: "512Mi"
  -f values-prod.yaml \       # sets replicaCount: 6, image.tag: "v1.9.0"
  --set image.tag=v1.9.1 \
  --wait --timeout 3m --atomic --history-max 10
```
1. **Effective Rendered Merge:** `replicaCount = 6` (`values-prod` beats `values-common`), `limits.memory = "512Mi"`, **`image.tag = "v1.9.1"`** (`--set` wins over all `-f` files!).
2. **Mid-Rollout Interruption Scenario (`pending-upgrade`):** Suppose CI runner dies on `SIGKILL` during `--wait` at Revision `14`! When the next pipeline retries `helm upgrade`, Helm blocks immediately: **`Error: UPGRADE FAILED: another operation (install/upgrade/rollback) is in progress`**. Checking `helm history api -n prod` confirms Revision `14` holds status `pending-upgrade`; running **`helm rollback api 13 -n prod`** cleanly unblocks the release state machine (never blindly delete active release Secrets without understanding live resource drift!).

## 4. Minimal Configuration Pattern

Production `values-production.yaml` + atomic CI deployment / lint checks:

```yaml
# values-production.yaml
replicaCount: 3

image:
  repository: registry.company.com/myapp
  tag: "v1.2.3"   # Immutable release tag or digest — never 'latest'
  pullPolicy: IfNotPresent

resources:
  requests: { cpu: "200m", memory: "256Mi" }
  limits:   { memory: "512Mi" }

autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 12
  targetCPUUtilizationPercentage: 70

podDisruptionBudget:
  enabled: true
  minAvailable: 2
```

CI chart verification & atomic upgrade:

```bash
helm lint ./charts/myapp -f values-production.yaml
helm template myapp ./charts/myapp -f values-production.yaml | kubeconform -strict -

helm upgrade --install myapp oci://registry.company.com/charts/myapp \
  --version 2.4.0 \
  --namespace production --create-namespace \
  -f values-production.yaml \
  --set image.tag="$RELEASE_TAG" \
  --history-max 10 --wait --timeout 5m --atomic
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **YAML indentation syntax break** | `Error: YAML parse error` on nested block rendering | Used `indent N` instead of **`nindent N`** (forgot leading newline) or leaked empty block | Always format maps via `{{- toYaml .Values.foo \| nindent 8 }}` and verify with `helm template` |
| **Stuck `pending-upgrade` / `pending-install`** | All subsequent CI deploys reject with `another operation in progress` | Previous Helm runner crashed mid-wait leaving pending Secret | Inspect `helm history`, cleanly run `helm rollback <rel> <last-good-rev>` (never run manual secret delete blindly) |
| **Hooks crash on second deploy** | `jobs.batch "pre-migrate" already exists` | Missing `hook-delete-policy: before-hook-creation` annotation on hook Job | Annotate every Helm hook with `before-hook-creation` so old Job cleans before rerun |
| **ArgoCD + Helm `lookup` silently blank** | Templates calling Helm `lookup()` work locally yet emit empty values in Argo | `argo` executes offline `helm template` (zero live API access during manifest gen) | Avoid `lookup()` inside GitOps-deployed charts; inject via External Secrets / ConfigMaps |
| **Integer coerced into scientific notation** | `port` or numeric ID renders `"1e+06"` or fails integer schema check | Go template stringifies large numbers or missing `\| quote` mismatches YAML string fields | Always `\| quote` string env vars explicitly (`value: {{ .Values.id \| quote }}`) |

*What breaks first in practice:* **Stuck `pending-upgrade` releases after timed-out CI jobs**, **`lookup()` incompatibility under ArgoCD GitOps**, and **forgetting `| nindent` or `| quote`** in shared `_helpers.tpl` chart macros.

## 6. Interview Angles

- **[Easy]** How do `Chart.yaml`, `values.yaml`, `templates/`, and release Secrets work together in Helm?
  - *Answer:* `Chart.yaml` defines package metadata and chart dependencies; `values.yaml` provides default parameters merged cleanly with caller `-f` and `--set` overrides; `templates/` renders Kubernetes YAML via Go templates; and Helm persists each deployed revision snapshot as a compressed `Secret` inside the target namespace for deterministic upgrades and `helm rollback`.
- **[Medium]** Explain Helm upgrade atomicity (`--atomic`) AND explain why Helm intentionally does **not** automatically upgrade CRDs inside `crds/`.
  - *Answer:* `--atomic` turns on `--wait` and automatically triggers `helm rollback` to the prior healthy revision if any workload fails readiness within `--timeout`, preventing half-upgraded outages. Helm refuses to upgrade or delete `crds/` automatically during `helm upgrade` because removing or incompatibly mutating a CRD cascades immediate cluster-wide deletion of every live Custom Resource belonging to other teams (`Kafka`, `Certificate`, `Application`). CRDs belong in dedicated out-of-band chart upgrades or explicit Server-Side Apply workflows.
- **[Hard]** You manage **60 microservices sharing 1 standardized Golden Path Helm chart** across 3 clusters with **ArgoCD**, plus 8 third-party charts (`Ingress`, `Cert-Manager`, `Prometheus`). Design clean governance and breaking-change rollouts.
  - *Answer:* Publish the golden-path **Library / Base Chart** as semantic-versioned **OCI artifacts (`oci://...`)** completely decoupled from microservice app repositories; pair per-service overrides (`values-staging.yaml`, `values-prod.yaml`) cleanly in GitOps (**ApplicationSet + Helm** or **Helmfile** for imperative diff validation). Keep third-party CRDs split into a dedicated `platform-crds` sync wave (`sync-wave: "-1"`) with `ServerSideApply=true`. When introducing a breaking major chart `v3.0.0`, keep `v2.x` published simultaneously, let **Renovate/Dependabot** open batched opt-in upgrade PRs verified against `helm template | kubeconform` + schema `values.schema.json` validation in CI, and advance team by team through staging canary before retiring `v2.x`.
- **Cross-questions to expect:** When does **Helm** beat **Kustomize**, and when do teams combine both (`helm template` piped into Kustomize post-renderer)? How does `helm test` verify post-deploy runtime correctness?
- **Trap:** Using Helm **`lookup()`** or **`genSelfSignedCert`** functions inside charts reconciled by **ArgoCD / Flux** — `lookup()` returns empty dicts during offline `helm template`, and random cert generators re-create Secrets forcing endless `OutOfSync` restarts on every sync cycle!

## 7. Takeaways & Connections

- Always pin **`--history-max 10`**, validate schemas with **`values.schema.json` + `kubeconform`**, annotate hook jobs cleanly (`before-hook-creation`), and wrap imperative CD deploys with `--wait --atomic`.
- Keep CRDs separated cleanly from app upgrades, avoid `lookup()` / random Secret generation in GitOps-rendered Helm charts, and distribute versioned golden charts over **OCI registries**.
- **Deepen:** [Helm fundamentals](notes/helm-fundamentals.md) · [Helm advanced patterns & Helmfile](notes/helm-advanced-patterns.md) · [Troubleshooting scenarios](scenarios.md) · [Interview Q&A](interview.md)
- **Next module:** [19 — Kong API Gateway](../19_Kong/README.md)
