---
module: "DevOps"
topic: "DevOps Glossary"
subtopic: "97 essential A–Z DevOps, Cloud, SRE & MLOps terms with invariants and links"
prerequisites: []
difficulty: "beginner"
tags: ["glossary", "definitions", "devops", "sre", "kubernetes", "cloud", "mlops"]
status: "unread"
---

# DevOps Glossary: A–Z Comprehensive Reference

97 essential DevOps, SRE, Cloud, Security, and MLOps terms organized A–Z with crisp engineering definitions, production traps, and verified links to canonical modules.

---

## A

### Admission Controller
- **Definition:** Webhook or built-in plugin inside `kube-apiserver` that intercepts Kubernetes API requests after authentication/authorization to validate or mutate objects before `etcd` persistence.
- **Production Trap:** Broad `ClusterPolicy` rules (Kyverno/OPA) without `kube-system` exclusions can lock out cluster recovery pods during incidents.
- 🔗 *Related Module:* [14 — DevSecOps](14_DevSecOps/README.md)

### Affinity / Anti-Affinity
- **Definition:** Scheduling constraints attracting pods onto specific node topologies (`nodeAffinity`) or spreading replicas across independent failure domains (`podAntiAffinity` across zones/hosts).
- **Production Trap:** Using `requiredDuringScheduling` without matching node headroom stalls autoscaling indefinitely in `Pending`.
- 🔗 *Related Module:* [05 — Kubernetes](05_Kubernetes/README.md)

### AIOps / Anomaly Alerting
- **Definition:** Automated telemetry correlation and statistical thresholding used alongside explicit SLO burn rates to group noisy infrastructure spikes.
- **Production Trap:** Black-box ML alerts never replace deterministic **multi-window burn-rate** SLO pages for user-impacting outages.
- 🔗 *Related Module:* [15 — Observability & SRE](15_Observability_and_SRE/README.md)

### ApplicationSet
- **Definition:** ArgoCD generator controller that templates many `Application` objects automatically from Git directories, cluster inventories, or matrix combinations.
- **Production Trap:** Missing safe `preserveResourcesOnDeletion` flags or unchecked template diffs can remove multiple production apps simultaneously.
- 🔗 *Related Module:* [09 — ArgoCD & GitOps](09_ArgoCD_and_GitOps/README.md)

### ASOF (Point-in-Time) Join
- **Definition:** Temporal feature join ensuring every historical training row at timestamp $t$ sees only feature state computed at or before $t$.
- **Production Trap:** Omitting temporal bounds leaks future knowledge (**label leakage**), producing artificially high offline validation accuracy that collapses live.
- 🔗 *Related Module:* [17 — MLOps (03 Data & Features)](17_MLOps/03_data-and-feature-management.md)

### Attestation (SLSA Provenance)
- **Definition:** Cryptographically signed metadata statement (often `in-toto` format verified via Sigstore `cosign`) documenting exact Git SHA, builder identity, and build inputs behind an artifact digest.
- **Production Trap:** Signing mutable tags (`:prod`) rather than immutable `@sha256` digests permits TOCTOU image swaps.
- 🔗 *Related Module:* [14 — DevSecOps](14_DevSecOps/README.md)

### Availability Zone (AZ)
- **Definition:** Physically isolated datacenter domain within a cloud region featuring independent power, cooling, and network connectivity over single-digit millisecond links.
- **Production Trap:** Chatty cross-AZ pod traffic adds `$0.02/GB` AWS transfer charges unless guided by Topology Aware Hints.
- 🔗 *Related Module:* [13 — AWS for DevOps](13_AWS/README.md)

---

## B

### Backstage
- **Definition:** Open-source CNCF Internal Developer Platform framework offering a Software Catalog, TechDocs, and self-service Golden Path Scaffolder templates.
- **Production Trap:** Catalog YAML entries go stale within months unless synced automatically against CI/Git `CODEOWNERS`.
- 🔗 *Related Module:* [16 — Platform Engineering & FinOps](16_Platform_Engineering_and_FinOps/README.md)

### Blue-Green Deployment
- **Definition:** Running two full production environments side by side, routing `100%` of traffic from old Blue onto validated Green while retaining Blue warm for sub-second rollback.
- **Production Trap:** Incompatible database schema changes made by Green break rollback back onto Blue unless managed via Expand-Contract migrations.
- 🔗 *Related Module:* [09 — ArgoCD & GitOps](09_ArgoCD_and_GitOps/README.md)

### BuildKit
- **Definition:** Modern concurrent container builder backend supporting mountable package caches (`--mount=type=cache`), rootless builds, and DAG stage parallelism.
- **Production Trap:** Passing build-time tokens via `ARG`/`ENV` persists secrets inside image history; always use BuildKit `--secret` mounts.
- 🔗 *Related Module:* [04 — Docker](04_Docker/README.md)

### Burn Rate
- **Definition:** Dimensionless speed capturing how rapidly errors consume an SLO's rolling 30-day Error Budget (`14.4x` consumes `2%` of a monthly budget in 1 hour).
- **Production Trap:** Alerting single short windows pages falsely on harmless 60-second restarts; pair long + short windows cleanly.
- 🔗 *Related Module:* [15 — Observability & SRE](15_Observability_and_SRE/README.md)

---

## C

### Canary Rollout
- **Definition:** Progressive release shifting a bounded slice (`1–10%`) of live requests onto a new version under automated metric/SLO gates before full promotion.
- **Production Trap:** Too small sample sizes in `Canary` yield noisy error rates unless backed by sufficient request rate and `AnalysisTemplate` checks.
- 🔗 *Related Module:* [09 — ArgoCD & GitOps](09_ArgoCD_and_GitOps/README.md)

### Cardinality Explosion
- **Definition:** Unbounded creation of distinct Prometheus TSDB metric series caused by placing high-variability strings (`user_id`, raw UUID paths) inside labels.
- **Production Trap:** Explodes Prometheus RAM consumption and crashes Grafana dashboards cluster-wide.
- 🔗 *Related Module:* [15 — Observability & SRE](15_Observability_and_SRE/README.md)

### cgroup (Control Group)
- **Definition:** Linux kernel accounting and isolation tree enforcing hard memory ceilings (`exit 137` OOMKill) and proportional CFS CPU bandwidth quotas (`cpu.stat`) per container.
- **Production Trap:** Tight CPU limits throttle multi-threaded runtimes heavily even when node average CPU looks low.
- 🔗 *Related Module:* [04 — Docker](04_Docker/README.md) · [01 — Linux](01_Linux_and_Scripting/README.md)

### Champion / Challenger
- **Definition:** Live evaluation framing pitting the currently serving production model (`Champion`) simultaneously against a newly trained candidate (`Challenger`) on identical post-cutoff validation or shadow traffic.
- **Production Trap:** Comparing new Challenger scores against historical Champion scores recorded months prior invalidates promotion safety.
- 🔗 *Related Module:* [17 — MLOps (02 Lifecycle)](17_MLOps/02_ml-lifecycle-and-artifacts.md)

### Chargeback / Showback
- **Definition:** FinOps allocation practices reporting attributed cloud spend transparently back to squads (**Showback**) or debiting departmental budgets directly (**Chargeback**).
- **Production Trap:** Enforcing hard Chargeback before team tagging (`OpenCost/labels`) hits high accuracy creates billing disputes rather than savings.
- 🔗 *Related Module:* [16 — Platform Engineering & FinOps](16_Platform_Engineering_and_FinOps/README.md)

### CIDR (Classless Inter-Domain Routing)
- **Definition:** Subnet prefix mask notation (`10.0.0.0/22`) sizing network IP capacity (`2^(32 - mask)` minus cloud provider reserved addresses).
- **Production Trap:** Undersizing cloud VPC subnets (`/24`) for VPC-native CNI pod networking stalls cluster upgrades (`SubnetIsFull`).
- 🔗 *Related Module: * [02 — Networking](02_Networking/README.md) · [12 — Azure](12_Azure/README.md)

### CNI (Container Network Interface)
- **Definition:** Pluggable Kubernetes node networking interface allocating pod IPs, wiring veth interfaces, and enforcing `NetworkPolicy` filtering (`Cilium`, `Calico`, `AWS VPC CNI`).
- **Production Trap:** Mixing overlay assumptions onto cloud CNI pod-per-IP allocations exhausts VPC subnets unexpectedly.
- 🔗 *Related Module:* [05 — Kubernetes](05_Kubernetes/README.md)

### Concept Drift
- **Definition:** Post-deployment shift in the ground-truth relationship $P(Y \mid X)$ between inputs and outcomes (even when input numbers stay within historical bounds).
- **Production Trap:** Retraining on more old pre-shift labeled data makes performance worse; fresh post-shift labels are mandatory.
- 🔗 *Related Module:* [17 — MLOps (07 Monitoring & Drift)](17_MLOps/07_monitoring-and-drift.md)

### Continuous Batching
- **Definition:** Iteration-level LLM scheduling (`vLLM`) slotting queued requests into freed GPU slots after every single decoded token instead of stalling on the longest output in a fixed batch.
- **Production Trap:** Fixed static batching wastes GPU FLOPs and spikes p99 latency under mixed sequence lengths.
- 🔗 *Related Module:* [17 — MLOps (09 LLMOps)](17_MLOps/09_llmops-and-genai.md)

### Continuous Training (CT)
- **Definition:** Automated MLOps retraining pipeline re-executing data validation, feature materialization, training, and champion-vs-challenger gating upon drift or schedule triggers.
- **Production Trap:** Blindly triggering CT on censored model outputs creates self-reinforcing selection bias loops.
- 🔗 *Related Module:* [17 — MLOps (05 Pipelines)](17_MLOps/05_pipelines-ci-ct-cd-cm.md)

### CoreDNS
- **Definition:** In-cluster Kubernetes DNS server resolving `<svc>.<ns>.svc.cluster.local` names to Service ClusterIPs or Headless Pod IPs.
- **Production Trap:** Default pod `ndots:5` settings multiply external DNS lookups 6–8x unless tuned (`ndots:2` or NodeLocal DNSCache).
- 🔗 *Related Module:* [02 — Networking](02_Networking/README.md) · [05 — Kubernetes](05_Kubernetes/README.md)

### Cosign
- **Definition:** Sigstore CLI creating keyless OIDC signatures and transparency-log attestations (`Rekor`) over container image SHA digests.
- **Production Trap:** Signing without downstream admission verification (`Kyverno verifyImages`) leaves signatures decorative only.
- 🔗 *Related Module:* [14 — DevSecOps](14_DevSecOps/README.md)

### CrashLoopBackOff
- **Definition:** Kubernetes pod status indicating the container started and exited repeatedly, triggering exponential restart delays (`10s`, `20s`... up to `5m`).
- **Production Trap:** Inspect `kubectl logs --previous` and exit code (`1` config vs `137` OOMKill) before blindly increasing restarts.
- 🔗 *Related Module:* [05 — Kubernetes](05_Kubernetes/README.md)

### Crossplane
- **Definition:** Kubernetes control plane reconciling cloud provider infrastructure (`RDS`, `S3`, `VNet`) declaratively via Custom Resource Claims (`XRs`).
- **Production Trap:** Leaving `deletionPolicy: Delete` on stateful production XRs risks accidental cloud database deletion upon manifest removal.
- 🔗 *Related Module:* [16 — Platform Engineering & FinOps](16_Platform_Engineering_and_FinOps/README.md)

---

## D

### DAG (Directed Acyclic Graph) Pipeline
- **Definition:** Dependency scheduling model executing tasks immediately once direct prerequisites finish (`Terraform` dependency graph, `GitLab needs:`, `Kubeflow` steps) rather than waiting on coarse global stages.
- **Production Trap:** Explicit `needs:` rules require explicit `artifacts:` handoffs rather than inheriting prior-stage outputs implicitly.
- 🔗 *Related Module:* [08 — GitLab CI/CD](08_GitLab_CI/README.md) · [10 — Terraform](10_Terraform/README.md)

### DAST (Dynamic Application Security Testing)
- **Definition:** Black-box security scanning probing running staging services externally (`OWASP ZAP`) for auth bypasses, header flaws, and runtime injections.
- **Production Trap:** Aiming unauthenticated DAST crawlers against live state-mutating prod endpoints causes false outages.
- 🔗 *Related Module:* [14 — DevSecOps](14_DevSecOps/README.md)

### Data Drift (Covariate Shift)
- **Definition:** Statistical shift in live input feature distribution $P(X)$ away from the training dataset baseline while $P(Y \mid X)$ remains unchanged.
- **Production Trap:** Logging imputed defaults instead of raw payloads hides severe upstream distribution shifts from PSI detectors.
- 🔗 *Related Module:* [17 — MLOps (07 Monitoring & Drift)](17_MLOps/07_monitoring-and-drift.md)

### Distroless Image
- **Definition:** Minimal OCI runtime container (`gcr.io/distroless/*`) stripping shells (`sh`/`bash`), `curl`, and OS package managers to minimize attack surface and CVE counts.
- **Production Trap:** Debugging inside distroless pods requires `kubectl debug` ephemeral containers because `kubectl exec -- sh` fails.
- 🔗 *Related Module:* [04 — Docker](04_Docker/README.md)

### DORA Metrics
- **Definition:** Four empirical software delivery benchmarks measuring velocity and stability: Deployment Frequency, Lead Time for Changes, Change Failure Rate, and MTTR.
- **Production Trap:** Optimizing Deployment Frequency alone by merging unreviewed trivial commits games velocity while raising Change Failure Rate.
- 🔗 *Related Module:* [16 — Platform Engineering & FinOps](16_Platform_Engineering_and_FinOps/README.md)

### DVC (Data Version Control)
- **Definition:** Lightweight Git-compatible versioning tool storing tiny `.dvc` content hashes in Git while pushing massive multi-GB datasets into cloud object buckets.
- **Production Trap:** Committing `.dvc` pointers cleanly while forgetting `dvc push` breaks downstream CI training jobs.
- 🔗 *Related Module:* [17 — MLOps (03 Data & Features)](17_MLOps/03_data-and-feature-management.md)

### Dynamic Secrets
- **Definition:** Ephemeral per-client credentials (`HashiCorp Vault` DB leases) generated dynamically on request and revoked automatically when short TTLs expire.
- **Production Trap:** Static legacy connection pools fail after lease expiry unless paired with Vault Agent reload or credential-refresh hooks.
- 🔗 *Related Module:* [14 — DevSecOps](14_DevSecOps/README.md)

---

## E

### EndpointSlice / Endpoints
- **Definition:** Kubernetes API objects listing verified `Ready` pod IP:port targets dynamically backing a Service selector (`ClusterIP`).
- **Production Trap:** Empty EndpointSlices (`<none>`) trace immediately to label selector typos or failing `readinessProbe` checks.
- 🔗 *Related Module:* [05 — Kubernetes](05_Kubernetes/README.md)

### Error Budget
- **Definition:** Permitted unreliability margin ($1 - \text{SLO}$, e.g., `43.2 min/mo` for `99.9%`) balancing feature velocity against production reliability freezes.
- **Production Trap:** Ignoring exhausted Error Budgets encourages risky launches until a high-severity customer SLA penalty triggers.
- 🔗 *Related Module:* [15 — Observability & SRE](15_Observability_and_SRE/README.md)

### etcd
- **Definition:** Strongly consistent Raft-backed key-value datastore acting as the single persistence engine behind `kube-apiserver` cluster state.
- **Production Trap:** Unbounded Helm release secret histories and high disk `fsync` latency destabilize cluster-wide leader elections.
- 🔗 *Related Module:* [05 — Kubernetes](05_Kubernetes/README.md)

### Exemplar
- **Definition:** Trace ID sample attached directly onto a Prometheus metric histogram observation, linking latency spikes instantaneously to distributed traces in Grafana.
- **Production Trap:** Missing Prometheus `--enable-feature=exemplar-storage` disables trace drill-down links from latency charts.
- 🔗 *Related Module:* [15 — Observability & SRE](15_Observability_and_SRE/README.md)

### Expand-Contract Migration
- **Definition:** Zero-downtime database change pattern adding nullable backward-compatible structures first (`Expand`), shifting readers/writers cleanly, then removing old schema later (`Contract`).
- **Production Trap:** Dropping or renaming live columns directly in a pre-deploy hook breaks active N-1 pods during rolling updates.
- 🔗 *Related Module:* [09 — ArgoCD & GitOps](09_ArgoCD_and_GitOps/README.md)

---

## F

### Falco
- **Definition:** CNCF runtime threat engine hooking Linux kernel syscalls via eBPF/kernel module to alert on anomalous container behaviors (`unexpected shell spawn`, sensitive reads).
- **Production Trap:** Default un-tuned rulesets generate heavy noise on standard DevOps tools unless suppressed carefully per workload.
- 🔗 *Related Module:* [14 — DevSecOps](14_DevSecOps/README.md)

### Feature Store (Offline & Online)
- **Definition:** Dual-engine ML feature registry compiling one transformation spec into high-throughput historical storage (**Offline**) and `<10 ms` key-value storage (**Online**).
- **Production Trap:** Broken online materialization jobs feed stale entity features silently without raising inference HTTP errors.
- 🔗 *Related Module:* [17 — MLOps (03 Data & Features)](17_MLOps/03_data-and-feature-management.md)

### ForceNew (Terraform Replacement)
- **Definition:** Provider schema behavior forcing immutable resource destruction + recreation (`-/+`) whenever protected properties (like RDS DB identifier or AWS subnet AZ) alter.
- **Production Trap:** Missing `lifecycle { prevent_destroy = true }` on critical databases lets one careless refactor wipe production storage.
- 🔗 *Related Module:* [10 — Terraform](10_Terraform/README.md)

---

## G

### Gateway VPC Endpoint
- **Definition:** Free AWS VPC route-table target (`S3` and `DynamoDB`) routing heavy storage reads privately across AWS's internal backbone rather than metered NAT Gateways.
- **Production Trap:** Omitting Gateway Endpoints routes terabytes of EKS S3 pulls across NAT Gateways at `USD 0.045/GB`.
- 🔗 *Related Module:* [13 — AWS for DevOps](13_AWS/README.md)

### GitOps
- **Definition:** Operations model storing desired cluster/infra configuration declaratively in Git while in-cluster pull controllers (`ArgoCD`, `Flux`) reconcile drift continuously.
- **Production Trap:** Keeping raw Kubernetes base64 `Secret` objects inside Git without External Secrets or SealedSecrets leaks credentials cleanly.
- 🔗 *Related Module:* [09 — ArgoCD & GitOps](09_ArgoCD_and_GitOps/README.md)

### Golden Path
- **Definition:** Self-service paved platform template (`Backstage` / `GitHub Workflow`) bundling built-in security, observability, and FinOps standards so compliant paths beat DIY hacks by 10x convenience.
- **Production Trap:** Over-constraining Golden Paths without customization escape hatches triggers team resistance and shadow tooling.
- 🔗 *Related Module:* [16 — Platform Engineering & FinOps](16_Platform_Engineering_and_FinOps/README.md)

---

## H

### Handler (Ansible)
- **Definition:** Deferred notification task triggered once at play completion exclusively when an upstream config task reports `changed`.
- **Production Trap:** Aborting mid-play before end skips handlers unless paired cleanly with `meta: flush_handlers` or `--force-handlers`.
- 🔗 *Related Module:* [11 — Ansible Configuration Management](11_Ansible/README.md)

### Helm Hook (`before-hook-creation`)
- **Definition:** Annotated Kubernetes `Job` executed at deterministic Helm release milestones (`pre-upgrade`, `post-install`), requiring deletion policies to clean prior runs.
- **Production Trap:** Missing `hook-delete-policy: before-hook-creation` crashes subsequent upgrades with `Job already exists`.
- 🔗 *Related Module:* [18 — Helm Package Manager](18_Helm/README.md)

### Histogram (`histogram_quantile`)
- **Definition:** Cumulative bucket distribution metric safe for fleet-wide PromQL percentile aggregation across horizontally scaled replicas.
- **Production Trap:** Pre-computed `Summary` quantiles cannot be summed or averaged across pods accurately.
- 🔗 *Related Module:* [15 — Observability & SRE](15_Observability_and_SRE/README.md)

### HPA (HorizontalPodAutoscaler)
- **Definition:** Control loop adjusting pod replica counts via $\lceil \text{current} \times (\text{actual} / \text{target}) \rceil$ outside the default 10% deadband.
- **Production Trap:** Committing `spec.replicas` alongside HPA without `ignoreDifferences` causes ArgoCD to revert autoscaled pods down.
- 🔗 *Related Module:* [05 — Kubernetes](05_Kubernetes/README.md) · [09 — ArgoCD](09_ArgoCD_and_GitOps/README.md)

---

## I

### Idempotency
- **Definition:** Property guaranteeing repeated executions (`Ansible playbooks`, `kubectl apply`, retry consumers) converge onto identical end state with zero cumulative side effects.
- **Production Trap:** Unbounded `shell:` tasks appending lines break idempotency and trigger cascading restarts.
- 🔗 *Related Module:* [11 — Ansible Configuration Management](11_Ansible/README.md)

### IMDSv2
- **Definition:** Session-token authenticated AWS EC2 Instance Metadata Service requiring a `PUT` token header and `hop-limit=1` to neutralize container SSRF attacks.
- **Production Trap:** Leaving legacy IMDSv1 active lets any compromised web container query `169.254.169.254` to harvest node IAM keys.
- 🔗 *Related Module:* [13 — AWS for DevOps](13_AWS/README.md)

### Inode
- **Definition:** Fixed filesystem metadata structure tracking file permissions, timestamps, and block pointers—counted separately (`df -i`) from gigabyte blocks (`df -h`).
- **Production Trap:** Writing millions of tiny cache files exhausts all inodes while `df -h` reports abundant free space.
- 🔗 *Related Module:* [01 — Linux and Shell Scripting](01_Linux_and_Scripting/README.md)

### IRSA / EKS Pod Identity
- **Definition:** Federated AWS IAM authentication binding temporary STS role tokens straight onto specific Kubernetes `ServiceAccounts`, avoiding broad node instance profiles.
- **Production Trap:** Legacy AWS SDKs ignore Pod Identity / WebIdentity env variables, falling back silently to node IAM roles.
- 🔗 *Related Module:* [13 — AWS for DevOps](13_AWS/README.md)

---

## J

### JCasC (Jenkins Configuration as Code)
- **Definition:** Declarative YAML spec managing Jenkins security realms, credentials bindings, plugins, and Kubernetes agent clouds without UI clicks.
- **Production Trap:** Embedding unencrypted credentials directly in `jenkins.yaml` instead of referencing Vault/env interpolations leaks secrets.
- 🔗 *Related Module:* [06 — Jenkins CI/CD](06_Jenkins/README.md)

---

## K

### Karpenter
- **Definition:** Cloud-native Kubernetes node autoscaler provisioning right-sized Spot/On-Demand instances (including zero-scale GPU pools) within seconds of `Pending` pod schedules.
- **Production Trap:** Missing cloud regional vCPU/GPU quota requests stall Karpenter scale-out silently under burst loads.
- 🔗 *Related Module:* [17 — MLOps (08 GPU & Cost)](17_MLOps/08_platform-gpu-and-cost.md) · [16 — FinOps](16_Platform_Engineering_and_FinOps/README.md)

### Kong Plugin Priority
- **Definition:** Deterministic integer precedence dictating Kong proxy phase execution order (`JWT Auth 1450 -> Rate Limit 910 -> Transform -> Prometheus 13`) regardless of config sequence.
- **Production Trap:** Attaching rate limiting with `policy: local` counts per-pod rather than cluster-wide across replicas.
- 🔗 *Related Module:* [19 — Kong API Gateway](19_Kong/README.md)

### KV Cache / PagedAttention
- **Definition:** Stored intermediate transformer key-value tensors accelerated via OS-style non-contiguous VRAM pages inside `vLLM`, eliminating up to 70% GPU padding waste.
- **Production Trap:** Long unpruned chat histories expand KV cache linearly per request, triggering abrupt OOMs unless constrained carefully.
- 🔗 *Related Module:* [17 — MLOps (09 LLMOps)](17_MLOps/09_llmops-and-genai.md)

---

## L

### Label Leakage
- **Definition:** Inclusion of training features holding target outcome signals unavailable at real inference time (`approval_timestamp`), creating fake high validation accuracy.
- **Production Trap:** Always examine top feature importances and enforce temporal `ASOF` join cutoffs before trusting `>0.95` AUC jumps.
- 🔗 *Related Module:* [17 — MLOps (03 Data & Features)](17_MLOps/03_data-and-feature-management.md)

### Liveness vs. Readiness Probe
- **Definition:** Liveness checks restart hung containers cleanly; Readiness checks remove temporarily overloaded/warming pods from Service load balancers without killing them.
- **Production Trap:** Pointing `livenessProbe` at downstream databases kills all healthy web pods simultaneously during brief DB blips.
- 🔗 *Related Module:* [05 — Kubernetes](05_Kubernetes/README.md)

---

## M

### MIG (Multi-Instance GPU)
- **Definition:** Hardware partitioning feature on NVIDIA A100/H100 GPUs isolating memory, compute cores, and L2 cache cleanly across up to 7 independent tenants.
- **Production Trap:** Software time-slicing shares memory/fault domains without MIG's hardware isolation guarantees.
- 🔗 *Related Module:* [17 — MLOps (08 GPU & Cost)](17_MLOps/08_platform-gpu-and-cost.md)

### Model Registry
- **Definition:** Versioned ML artifact catalog governing promoted models, signatures, evaluation scores, and deployment aliases (`@challenger`, `@champion`).
- **Production Trap:** Deploying mutable S3 bucket `latest/` paths instead of signed version/digest URIs breaks rollbacks cleanly.
- 🔗 *Related Module:* [17 — MLOps (04 Registry)](17_MLOps/04_experiment-tracking-and-registry.md)

### `moved {}` Block (Terraform)
- **Definition:** Declarative HCL refactoring directive remapping old resource state addresses into renamed blocks/modules cleanly without resource destruction.
- **Production Trap:** Refactors across separate state files still require explicit state export/import rather than intra-state `moved {}`.
- 🔗 *Related Module:* [10 — Terraform](10_Terraform/README.md)

---

## N

### NetworkPolicy
- **Definition:** Kubernetes namespaced L3/L4 firewall rules filtering pod ingress and egress packets via CNI enforcement.
- **Production Trap:** Applying any pod selector flips that pod into default-deny—forgetting explicit UDP/TCP port `53` CoreDNS egress immediately breaks all DNS resolution.
- 🔗 *Related Module:* [05 — Kubernetes](05_Kubernetes/README.md) · [02 — Networking](02_Networking/README.md)

### `ndots:5` DNS Search Amplification
- **Definition:** Kubernetes `/etc/resolv.conf` default forcing resolvers to test internal search domains before root DNS whenever a hostname contains fewer than 5 dots.
- **Production Trap:** Multiplies external API lookup QPS 6–8x onto CoreDNS (`trailing dot` or `ndots:2` fixes this cleanly).
- 🔗 *Related Module:* [02 — Networking](02_Networking/README.md)

---

## O

### OIDC Federation
- **Definition:** OpenID Connect identity exchange letting CI runners or Kubernetes pods swap cryptographically signed short-lived JWTs directly for cloud STS tokens without storing long-lived credentials.
- **Production Trap:** Broad IAM `sub` trust strings (`repo:org/*`) allow feature branches to assume production deploy roles; lock `sub` strictly to `environment:production`.
- 🔗 *Related Module:* [07 — GitHub Actions](07_GitHub_Actions/README.md) · [12 — Azure](12_Azure/README.md)

### OpenTelemetry (OTel)
- **Definition:** Vendor-neutral SDK and Collector specification unifying metrics, structured logs, and W3C `traceparent` spans across any backend.
- **Production Trap:** Dropping W3C `traceparent` headers inside async queues or legacy proxies splits single user journeys into disconnected root spans.
- 🔗 *Related Module:* [15 — Observability & SRE](15_Observability_and_SRE/README.md)

### OOMKill (Exit Code `137`)
- **Definition:** Kernel cgroup memory termination (`128 + SIGKILL (9) = 137`) killing a container process instantaneously when its memory limit is breached.
- **Production Trap:** Leaves zero application graceful cleanup or OOM stack trace unless heap headroom and shutdown traps are tuned properly.
- 🔗 *Related Module:* [04 — Docker](04_Docker/README.md) · [05 — Kubernetes](05_Kubernetes/README.md)

### Overlay2 Union Filesystem
- **Definition:** Linux layered filesystem merging read-only OCI image diffs seamlessly underneath a single thin copy-on-write container directory.
- **Production Trap:** Heavy container writes inside writable layers degrade overlay inode performance; mount `emptyDir` / PVCs for hot write paths.
- 🔗 *Related Module:* [04 — Docker](04_Docker/README.md)

---

## P

### PID 1 Signal Handling
- **Definition:** Kernel responsibility requiring container root process (`PID 1`) to reap zombies and forward `SIGTERM` cleanly down to child workers.
- **Production Trap:** Shell-wrapped `ENTRYPOINT` traps signals, forcing Kubernetes to wait out the grace period and issue abrupt `SIGKILL`.
- 🔗 *Related Module:* [01 — Linux and Shell Scripting](01_Linux_and_Scripting/README.md)

### `preStop` Hook
- **Definition:** Kubernetes container lifecycle script (`sleep 5`) delaying `SIGTERM` shutdown briefly so async `EndpointSlice` / LoadBalancer target removal completes before sockets close.
- **Production Trap:** Omitting `preStop` during rolling upgrades creates brief 502 error bursts on active high-QPS services.
- 🔗 *Related Module:* [05 — Kubernetes](05_Kubernetes/README.md)

### Private Endpoint / PrivateLink
- **Definition:** Cloud networking projection placing a private VNet/VPC NIC interface directly onto managed PaaS resources (`Vault`, `SQL`, `ACR`, `S3`), eliminating public routing.
- **Production Trap:** Requires linking `privatelink.*` Private DNS Zones cleanly to every spoke VNet so apps resolve private IPs instead of public blocks.
- 🔗 *Related Module:* [12 — Microsoft Azure](12_Azure/README.md) · [13 — AWS](13_AWS/README.md)

### PSI (Population Stability Index)
- **Definition:** Bounded statistical divergence score $\sum (C_i - R_i)\ln(C_i / R_i)$ quantifying input drift before delayed ground-truth labels arrive (`> 0.25` signals major drift).
- **Production Trap:** Relying on raw KS p-values instead of PSI at millions of rows triggers constant alerts over insignificant fluctuations.
- 🔗 *Related Module:* [17 — MLOps (07 Monitoring & Drift)](17_MLOps/07_monitoring-and-drift.md)

### `pull_request_target`
- **Definition:** GitHub Actions trigger executing base branch workflows with repo secrets and write tokens when external forks open pull requests.
- **Production Trap:** Checking out and executing untrusted fork head code inside `pull_request_target` hands attackers direct secret exfiltration.
- 🔗 *Related Module:* [07 — GitHub Actions](07_GitHub_Actions/README.md)

---

## Q

### QoS Class (Kubernetes)
- **Definition:** Pod eviction priority tier (`Guaranteed` < `Burstable` < `BestEffort` eviction order) assigned automatically from container resource `requests` vs `limits`.
- **Production Trap:** Omitting memory requests puts critical services into `BestEffort`, guaranteeing first termination during host memory pressure.
- 🔗 *Related Module:* [05 — Kubernetes](05_Kubernetes/README.md)

---

## R

### RAGAS
- **Definition:** Evaluation suite decoupling RAG quality into retrieval (**Context Precision**, **Context Recall**) and generation (**Faithfulness**, **Answer Relevancy**) gates.
- **Production Trap:** Tuning embedding chunk sizes blindly when high Context Recall + low Faithfulness proves the LLM prompt ignores context.
- 🔗 *Related Module:* [17 — MLOps (09 LLMOps)](17_MLOps/09_llmops-and-genai.md)

### RBAC (Role-Based Access Control)
- **Definition:** Authorization model binding scoped permission verbs (`get`, `list`, `create`) over explicit resources onto Users, Groups, or Pod `ServiceAccounts`.
- **Production Trap:** Using wildcard `*` ClusterRoles or leaving default `ServiceAccount` tokens automounted expands lateral pod compromise blast radius.
- 🔗 *Related Module:* [05 — Kubernetes](05_Kubernetes/README.md) · [12 — Azure](12_Azure/README.md)

### Rebase vs. Merge
- **Definition:** Replaying feature branch commits onto a fresh parent (`rebase` creating new linear SHAs) versus creating a two-parent `merge` commit preserving exact history topology.
- **Production Trap:** Rebasing shared public branches rewrites remote history and corrupts collaborators' branch trees.
- 🔗 *Related Module:* [03 — Git and Version Control](03_Git_and_Version_Control/README.md)

### RED vs. USE Metrics
- **Definition:** Complementary telemetry checklists: **RED** (`Rate, Errors, Duration`) for request services vs **USE** (`Utilization, Saturation, Errors`) for infrastructure resources.
- **Production Trap:** Monitoring node CPU Utilization alone misses queue Saturation (`iowait` disk bottlenecks).
- 🔗 *Related Module:* [15 — Observability & SRE](15_Observability_and_SRE/README.md)

### `reflog` (Git)
- **Definition:** Local Git journal tracking every `HEAD` and branch reference movement for ~30–90 days, enabling instant recovery after botched resets or rebases.
- **Production Trap:** `reflog` lives strictly locally on your workstation—never rely on remote servers having your orphaned local SHAs.
- 🔗 *Related Module:* [03 — Git and Version Control](03_Git_and_Version_Control/README.md)

### Remote State & Locking
- **Definition:** Persisting encrypted Terraform `.tfstate` centrally (`S3 + KMS`, `GCS`) behind atomic distributed locks so parallel CI runs never corrupt infrastructure mappings.
- **Production Trap:** Calling `terraform force-unlock` while another CI runner is still active mutates live resources corrupting state.
- 🔗 *Related Module:* [10 — Terraform](10_Terraform/README.md)

---

## S

### SAST vs. SCA
- **Definition:** **SAST** audits custom source ASTs (`Semgrep`, `CodeQL`); **SCA** inventories third-party direct and transitive libraries against CVE/SBOM feeds (`Trivy`, `Syft`).
- **Production Trap:** Ignoring transitive OS packages in bloated base images triggers hundreds of noisy unpatchable CVE findings.
- 🔗 *Related Module:* [14 — DevSecOps](14_DevSecOps/README.md)

### Savings Plans / Reserved Instances
- **Definition:** Cloud billing commitments discounting steady compute usage by 30–60% over 1-to-3-year terms compared to hourly On-Demand rates.
- **Production Trap:** Purchasing long-term commitments *before* rightsizing bloated Kubernetes requests permanently locks in wasted spend.
- 🔗 *Related Module:* [16 — Platform Engineering & FinOps](16_Platform_Engineering_and_FinOps/README.md)

### SBOM (Software Bill of Materials)
- **Definition:** Standardized machine-readable inventory (`SPDX`, `CycloneDX`) listing every package, dependency, and transitive binary baked into a shipped image.
- **Production Trap:** Without archived SBOMs per image digest, scanning for newly dropped zero-days takes days of manual repo rebuilds.
- 🔗 *Related Module:* [14 — DevSecOps](14_DevSecOps/README.md)

### Security Group vs. Network ACL
- **Definition:** Instance/ENI-bound **stateful** allowlist rules (`Security Groups`) layered alongside subnet-boundary **stateless** allow/deny lists (`NACLs`).
- **Production Trap:** Denying or forgetting ephemeral return ports (`1024–65535`) on stateless NACLs breaks outbound HTTPS replies silently.
- 🔗 *Related Module:* [02 — Networking](02_Networking/README.md) · [13 — AWS](13_AWS/README.md)

### Semantic Caching
- **Definition:** Vector-similarity lookup returning cached LLM completions for paraphrased repeat questions at near-zero token cost and sub-50 ms latency.
- **Production Trap:** Caching strictly by query text embedding without filtering by `tenant_id` / user ACL leaks private data across tenants!
- 🔗 *Related Module:* [17 — MLOps (09 LLMOps)](17_MLOps/09_llmops-and-genai.md)

### Shadow Deployment (Dark Launch)
- **Definition:** Duplicating live requests asynchronously to a challenger service or ML model while returning only the champion response to callers, validating latency/stability at zero risk.
- **Production Trap:** Failing to sandbox write side effects inside shadow workers risks duplicate billing or database mutations.
- 🔗 *Related Module:* [17 — MLOps (06 Deployment & Serving)](17_MLOps/06_deployment-and-serving.md)

### SLSA (Supply-chain Levels for Software Artifacts)
- **Definition:** Security specification grading build provenance, isolated builders, two-party source review, and tamper-evident signing across CI/CD pipelines.
- **Production Trap:** Adopting Level 1 provenance without isolated cloud CI builders still fails when developers can run production releases locally.
- 🔗 *Related Module:* [14 — DevSecOps](14_DevSecOps/README.md)

### SLI / SLO / SLA
- **Definition:** Reliability pyramid pairing a measured **Indicator** (`success ratio`), internal engineering **Objective** (`99.9%`), and external legal **Agreement** (`contractual credit trigger`).
- **Production Trap:** Setting internal SLO equal to external legal SLA leaves zero margin to intervene before penalties trigger.
- 🔗 *Related Module:* [15 — Observability & SRE](15_Observability_and_SRE/README.md)

### SNAT Port Exhaustion
- **Definition:** Cloud outbound failure occurring when thousands of concurrent pod connections exhaust ephemeral NAT ports mapped behind a shared Load Balancer IP.
- **Production Trap:** Triggers intermittent timeout/502 spikes during peak traffic; cured immediately by dedicated Cloud **NAT Gateways** + connection pooling.
- 🔗 *Related Module:* [12 — Microsoft Azure](12_Azure/README.md) · [02 — Networking](02_Networking/README.md)

---

## T

### Taints & Tolerations
- **Definition:** Kubernetes scheduling mechanism marking specialized nodes (`nvidia.com/gpu=true:NoSchedule`) to repel general pods unless workloads opt in explicitly.
- **Production Trap:** Relying on `nodeSelector` alone attracts GPU jobs cleanly while letting random CPU utilities invade costly GPU hosts.
- 🔗 *Related Module:* [17 — MLOps (08 GPU & Cost)](17_MLOps/08_platform-gpu-and-cost.md) · [05 — Kubernetes](05_Kubernetes/README.md)

### Training-Serving Skew
- **Definition:** Divergence between feature values computed during historical batch training versus real-time API inference, degrading model predictions silently.
- **Production Trap:** Maintaining parallel pandas prep scripts and Java/Go microservice feature code guarantees eventual drift bugs.
- 🔗 *Related Module:* [17 — MLOps (03 Data & Features)](17_MLOps/03_data-and-feature-management.md)

### Transit Gateway (TGW)
- **Definition:** AWS centralized Layer-3 network router hub enabling transitive multi-VPC, VPN, and Direct Connect routing across enterprise accounts.
- **Production Trap:** Mistaking non-transitive VPC Peering links for a Transit Gateway breaks indirect spoke-to-spoke connectivity.
- 🔗 *Related Module:* [13 — AWS for DevOps](13_AWS/README.md)

### Triton Inference Server
- **Definition:** High-throughput NVIDIA GPU/CPU inference server executing dynamic batching, concurrent multi-model execution, and pipeline ensembles across frameworks.
- **Production Trap:** Setting `max_queue_delay` too aggressively trades away p99 latency under light traffic loads.
- 🔗 *Related Module:* [17 — MLOps (06 Deployment & Serving)](17_MLOps/06_deployment-and-serving.md)

---

## U

### Unit Economics (FinOps)
- **Definition:** Normalized cloud efficiency ratio mapping infrastructure cost directly to business output (`cost per 1,000 API calls`, `cost per GPU inference token`).
- **Production Trap:** Optimizing raw monthly cloud spend alone without unit ratios misidentifies rapid healthy customer growth as runaway waste.
- 🔗 *Related Module:* [16 — Platform Engineering & FinOps](16_Platform_Engineering_and_FinOps/README.md)

---

## V

### Values Merge Precedence (Helm)
- **Definition:** Strict Helm resolution chain (`chart values.yaml` < parent override < `-f file1` < `-f fileN` < `--set`) computing final Go template inputs.
- **Production Trap:** Overusing imperative `--set` flags in CI overrides declarative GitOps tracking cleanly; keep overrides inside versioned `-f` values files.
- 🔗 *Related Module:* [18 — Helm Package Manager](18_Helm/README.md)

### vLLM
- **Definition:** High-throughput open-weight LLM inference engine uniting **PagedAttention** KV-cache memory virtualization with iteration-level **Continuous Batching**.
- **Production Trap:** Self-hosting raw HuggingFace loops instead of vLLM caps concurrent sequences by ~3–4x per GPU.
- 🔗 *Related Module:* [17 — MLOps (09 LLMOps)](17_MLOps/09_llmops-and-genai.md)

---

## W

### Workload Identity Federation (OIDC)
- **Definition:** Passwordless Azure/GCP/AWS federation exchanging Kubernetes ServiceAccount tokens or CI OIDC JWTs directly for cloud access tokens via Entra ID / IAM.
- **Production Trap:** Leaving manual token caching in application code breaks refresh when 1-hour projected tokens rotate cleanly.
- 🔗 *Related Module:* [12 — Microsoft Azure](12_Azure/README.md)

### `workflow: rules:` (GitLab)
- **Definition:** Pipeline-level GitLab evaluation block controlling cleanly when commits vs Merge Requests instantiate CI runs, eliminating duplicate runner floods.
- **Production Trap:** Mixing legacy job-level `only: [merge_requests]` alongside branch rules creates double execution per push.
- 🔗 *Related Module:* [08 — GitLab CI/CD](08_GitLab_CI/README.md)

---

## Z

### Zero-Trust Supply Chain
- **Definition:** Defense-in-depth architecture verifying continuous identity and cryptographic provenance at every boundary (`OIDC auth`, `Cosign SLSA admission`, `Vault dynamic DB leases`, `mTLS`).
- **Production Trap:** Locking down external firewalls aggressively while leaving static unrotated secrets or `:latest` unsigned containers internally leaves lateral attacks wide open.
- 🔗 *Related Module:* [14 — DevSecOps](14_DevSecOps/README.md)
