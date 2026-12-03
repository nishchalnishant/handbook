---
module: "DevOps"
topic: "DevOps Cheatsheet"
subtopic: "1-page cram: formulas, diagnostic triage commands, production defaults & traps"
prerequisites: []
difficulty: "intermediate"
tags: ["cheatsheet", "commands", "sre", "kubernetes", "terraform", "networking", "linux", "mlops"]
status: "unread"
---

# DevOps & SRE Cheatsheet: Formulas, Commands & Production Defaults

A single-page interview cram reference mapping core calculations, live debugging commands, cloud security defaults, and red-flag production traps directly back to each canonical module.

---

## 1. Essential Calculations & Budgets

| Metric / Formula | Exact Calculation / Thresholds | Canonical Module |
|---|---|---|
| **30-Day SLO Error Budgets** | `99.9%` = **43.2 min/mo** (`0.001`) · `99.95%` = **21.6 min/mo** · `99.99%` = **4.32 min/mo** · `99.999%` = **26 sec/mo** | [15 — Observability & SRE](15_Observability_and_SRE/README.md) |
| **Multi-Window Critical Page** | `14.4x` burn (`1.44%` error rate for `99.9%` SLO) consumes `2%` monthly budget in `1h`; check **both `1h` AND `5m`** windows | [15 — Observability & SRE](15_Observability_and_SRE/README.md) |
| **HPA Replica Scaling** | $\text{replicas} = \lceil \text{current} \times \frac{\text{currentMetric}}{\text{desiredMetric}} \rceil$ (skips scaling within $\pm 10\%$ tolerance) | [05 — Kubernetes](05_Kubernetes/README.md) |
| **CIDR Subnet Usable IPs** | `2^(32 - prefix) - 2` (`AWS - 5` reserved; `Azure - 5` reserved): `/24 -> 251`, `/23 -> 507`, `/22 -> 1,019` usable | [02 — Networking](02_Networking/README.md) · [12 — Azure](12_Azure/README.md) |
| **Container OOM Exit Code** | `Exit 137 = 128 + 9 (SIGKILL)` (`cgroup` memory killer) · `Exit 143 = 128 + 15 (SIGTERM)` graceful shutdown | [01 — Linux](01_Linux_and_Scripting/README.md) · [04 — Docker](04_Docker/README.md) |
| **PSI Drift Thresholds** | $\sum (C_i - R_i)\ln(C_i / R_i)$: `< 0.10` stable · `0.10–0.25` monitor · `> 0.25` **significant shift (investigate/retrain)** | [17 — MLOps (07 Monitoring)](17_MLOps/07_monitoring-and-drift.md) |

---

## 2. Live Outage First-5-Minutes Command Matrix

### Linux & Networking

```bash
uptime && vmstat 1 3                          # Load average vs runnable/blocked I/O (%wa)
iostat -xz 1                                  # Confirm disk saturation (%util, await)
df -h && df -i && lsof +L1                    # Separate data blocks vs inode exhaustion vs deleted open FDs
ss -tulpen                                    # Inspect listening sockets and owning PIDs
dig api.external.com +search                  # Expose Kubernetes ndots:5 DNS search amplification
curl -sv --resolve host:443:1.2.3.4 https://host/healthz  # Isolate DNS resolution from TLS/backend HTTP
tcpdump -i eth0 -nn 'tcp[tcpflags] & (tcp-rst|tcp-syn) != 0 and port 8080'
```

### Git & Containers

```bash
git fetch origin && git rebase origin/main && git push --force-with-lease   # Sync & safe push on solo PR
git revert <sha> && git bisect start HEAD <good-sha>                        # Safe prod undo & log2(N) regression search
docker inspect <id> | jq '.[0].State.OOMKilled'                             # Confirm cgroup memory kill (exit 137)
cat /sys/fs/cgroup/cpu.stat                                                 # Check nr_throttled for CFS CPU throttling
```

### Kubernetes & Helm

```bash
kubectl get events -n prod --sort-by=.lastTimestamp | tail -n 25            # Chronological cluster events
kubectl describe pod <pod> -n prod                                          # Scheduler failures, probes, volumes, OOM events
kubectl logs <pod> -n prod --previous --tail=100                            # Crash logs from previous terminated container
kubectl get endpointslice -l kubernetes.io/service-name=<svc> -n prod       # Verify live ready backend pod IPs
helm history <release> -n prod && helm rollback <release> <rev> -n prod     # Inspect revision history & clear pending-upgrade
```

### Terraform, AWS & Azure

```bash
terraform fmt -check -recursive && terraform validate && terraform plan -out=plan.tfplan
terraform force-unlock <LOCK_ID>                                            # Only after proving 0 concurrent apply processes
aws ec2 modify-instance-metadata-options --instance-id <id> --http-tokens required --http-put-response-hop-limit 1
az aks create ... --enable-oidc-issuer --enable-workload-identity --network-plugin azure --network-plugin-mode overlay
```

---

## 3. Kubernetes Probes, QoS Classes & Scheduling Rules

| Primitive | Setting / Trigger | Production Rule | Module Link |
|---|---|---|---|
| **`startupProbe`** | Shields slow boot up to `period * threshold` | Use for JVM/ML cold starts instead of inflating `livenessProbe` timeouts | [05 — Kubernetes](05_Kubernetes/README.md) |
| **`readinessProbe`** | Controls `EndpointSlice` traffic membership | Probe *critical dependencies only if failing locally shouldn't leave traffic blackholed* | [05 — Kubernetes](05_Kubernetes/README.md) |
| **`livenessProbe`** | Restarts wedged container process | **Keep purely local/in-memory** — probing DB causes cascade restarts on DB hiccups | [05 — Kubernetes](05_Kubernetes/README.md) |
| **`Guaranteed` QoS** | `requests == limits` for **every** CPU and RAM field | Evicted **last** under node pressure; mandatory for stateful/critical pods | [05 — Kubernetes](05_Kubernetes/README.md) |
| **`preStop: sleep 5`** | Keeps listener open during parallel `EndpointSlice` removal | Eliminates rolling-update `502` bursts cleanly | [05 — Kubernetes](05_Kubernetes/README.md) |

---

## 4. Platform, CI/CD, IaC & Security Production Defaults

| Domain | Required Production Default | Anti-Pattern to Reject Immediately | Module Link |
|---|---|---|---|
| **CI/CD Auth** | **OIDC Federation (`id-token: write`)** scoped by repo & `environment` | Static long-lived `AWS_ACCESS_KEY_ID` secrets or `pull_request_target` on fork checkouts | [07 — GitHub Actions](07_GitHub_Actions/README.md) |
| **Jenkins** | Controller `numExecutors: 0` + **JCasC** + Ephemeral K8s agents | Controller executing PR builds or `@main` unpinned shared libraries | [06 — Jenkins](06_Jenkins/README.md) |
| **GitLab CI** | Top-level **`workflow: rules:`** + **`needs:` DAG** + Kaniko/BuildKit | Duplicate branch+MR pipelines + privileged `--privileged dind` hosts | [08 — GitLab CI](08_GitLab_CI/README.md) |
| **ArgoCD GitOps** | `selfHeal: true`, HPA `/spec/replicas` in `ignoreDifferences`, ESO secrets | Plaintext base64 `Secret` in Git or `prune: true` wiping moved DBs | [09 — ArgoCD](09_ArgoCD_and_GitOps/README.md) |
| **Terraform** | Remote KMS-encrypted locked state split by blast radius + **`for_each`** | Indexing stateful resources with `count` lists or trusting `sensitive=true` in `.tfstate` | [10 — Terraform](10_Terraform/README.md) |
| **Ansible** | `template` `validate:` + `notify:` handlers + `serial: [1, "25%"]` | Unbounded `shell:` tasks mutating prod fleets simultaneously (`100%` blast) | [11 — Ansible](11_Ansible/README.md) |
| **Supply Chain** | Minimal `distroless` + `Trivy --ignore-unfixed` + **Cosign `@sha256`** + Vault dynamic TTL | Mutating `:latest` tags + signing tags without digest admission enforcement | [14 — DevSecOps](14_DevSecOps/README.md) |
| **Cloud Net & FinOps** | Free **S3/Dynamo VPC Endpoints** + IMDSv2 + **1-yr Savings Plans on baseload** | Cross-AZ S3 via NAT Gateway (`$0.045/GB`) or buying 3-yr RIs pre-rightsizing | [13 — AWS](13_AWS/README.md) · [16 — FinOps](16_Platform_Engineering_and_FinOps/README.md) |
| **Kong Gateway** | Hybrid/KIC + **`policy: redis` (`fault_tolerant: true`)** + internal `:8001` | Public Admin API `:8001` or `policy: local` rate limits across N replicas | [19 — Kong](19_Kong/README.md) |
| **MLOps / LLMOps** | Feast (`ASOF` point-in-time) + Shadow $\to$ Canary $\to$ A/B + **vLLM PagedAttention** | Naive non-temporal joins (`label leakage`) or Spot-only inference | [17 — MLOps](17_MLOps/README.md) |

---

## 5. Red-Flag Interview Traps

1. **Averaging Kubernetes `Summary` `p99` metrics across pods** — mathematically invalid; always aggregate **Histograms** (`histogram_quantile`) server-side in PromQL.
2. **Assuming `rate(errors[5m]) / rate(total[5m])` alerts on full blackout** — at `0 RPS`, division yields `NaN` (`false`); pair with external synthetic probes!
3. **Treating `load average == CPU %`** — high load with low `%usr` + high `%wa` pinpoints blocked Disk/NFS I/O, not compute saturation.
4. **Assuming Terraform `sensitive = true` hides secrets from `.tfstate`** — state JSON stores raw strings unredacted; lock bucket KMS + IAM tightly.
5. **Evaluating an ML Challenger against *old* Champion metrics** — always evaluate Champion and Challenger on the exact same frozen post-cutoff dataset.
