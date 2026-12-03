---
module: "DevOps"
topic: "DevOps Flowcharts"
subtopic: "10 production architecture, troubleshooting & tool-selection decision trees"
prerequisites: []
difficulty: "intermediate"
tags: ["flowcharts", "mermaid", "troubleshooting", "architecture", "decision-trees"]
status: "unread"
---

# DevOps Flowcharts: Decision Trees & Triage Playbooks

Ten visual decision trees spanning incident triage, Kubernetes failure states, networking packet isolation, progressive delivery, GitOps/IaC recovery, security supply chain, and MLOps/cloud selection.

---

## 1. Live Production Incident Triage Flow

```mermaid
flowchart TD
    INC["Alert or User Outage Report"] --> BLAST["1. Quantify Blast Radius & User Symptoms"]
    BLAST --> CHG{"2. Recent Deploy, Config or Infra Change?"}
    CHG -->|"Yes"| MIT["3. Mitigate First (Rollback / Traffic Shift / Feature Flag)"]
    CHG -->|"No"| LAYER["3. Narrow Layer via RED & USE Telemetry"]
    MIT --> VER["4. Verify SLO Recovery"]
    LAYER --> APP{"App Errors / Latency High?"}
    APP -->|"Yes"| LOGS["Check Traces (trace_id) & Logs & Downstream DB"]
    APP -->|"No"| INFRA["Check Node OOM / CPU Throttle / DNS / Firewall"]
    LOGS --> VER
    INFRA --> VER
    VER --> POST["5. Blameless Postmortem & Preventive Guardrail"]
```

---

## 2. Kubernetes Pod Failure Triage

```mermaid
flowchart TD
    POD["Pod Not Ready"] --> STATE{"Inspect Pod Phase & Reason"}
    STATE -->|"Pending"| SCHED["kubectl describe pod -> Scheduling Events"]
    SCHED -->|"CPU/RAM or Quorum"| NODE["Check Node Allocatable vs Pod Requests + PDB / PVC AZ"]
    SCHED -->|"Taints / Affinity"| TAINT["Check Node Taints vs Pod Tolerations / Spread"]

    STATE -->|"ImagePullBackOff"| REG["Check Image Digest, imagePullSecrets, ACR/ECR IAM & Egress"]

    STATE -->|"CrashLoopBackOff"| PREV["kubectl logs --previous & Exit Code"]
    PREV -->|"Exit 137"| OOM["Cgroup Memory OOMKilled -> Raise Limits / Profile Heap"]
    PREV -->|"Exit 1 or 143"| CONF["Bad Env/Secret Config OR Aggressive Liveness Probe"]

    STATE -->|"Ready = 0/1 Running"| PROBE["Readiness Probe Failed or Dependency Timeout (Check Endpoints)"]
```

---

## 3. Networking Packet Drop Triage (`L7 -> L4 -> L3`)

```mermaid
flowchart TD
    NET["Service Connectivity Failing"] --> DNS{"Step 1: Does Hostname Resolve Cleanly?"}
    DNS -->|"NXDOMAIN / 5s Stall"| CDNS["Check CoreDNS Health, Trailing Dot FQDN, ndots:5 & NodeLocal DNSCache"]
    DNS -->|"Valid IP Returned"| TCP{"Step 2: nc -zv Target Port Result?"}
    TCP -->|"Connection Refused (RST)"| PORT["Host Reachable -> Check App Listening Port, targetPort & EndpointSlice"]
    TCP -->|"Timed Out (Silent Drop)"| FW["Inspect Stateful SG, Stateless NACL Ephemeral Ports, NetworkPolicy & Route Tables"]
    TCP -->|"TCP Connected"| TLS{"Step 3: TLS / HTTP Request (curl -v)?"}
    TLS -->|"Handshake / Cert Error"| CERT["Verify SNI, System CA Bundle, Expiry & Ingress TLS Secret"]
    TLS -->|"HTTP 502 / 504"| PROXY["Inspect App Drain (preStop), Probe Timeout Alignment & Upstream Keepalive"]
```

---

## 4. Deployment Strategy Selection

```mermaid
flowchart TD
    DEP["Shipping Production Release"] --> STAT{"Zero Tolerance for Old + New Running Together?"}
    STAT -->|"Yes (Tight DB Lock / Stateful API)"| BG["Blue-Green Swap (Instant Switch & Instant Warm Rollback)"]
    STAT -->|"No (Backward-Compatible / Stateless)"| RISK{"High Blast Radius or Unknown ML/Latency Behavior?"}
    RISK -->|"Standard Web API"| ROLL["Kubernetes RollingUpdate (maxUnavailable: 0, maxSurge: 1, preStop sleep)"]
    RISK -->|"Critical Checkout / Infra Agent"| CAN["Canary Rollout (Argo Rollouts + Prometheus AnalysisTemplate Auto-Abort)"]
    RISK -->|"New ML Model Scoring Path"| SHAD["Shadow -> 5% Canary -> Sticky 50/50 A/B Test -> Full Promotion"]
```

---

## 5. CI/CD Platform & GitOps Topology Flow

```mermaid
flowchart TD
    CODE["Developer Push / PR"] --> CI["CI Engine (GitHub Actions OIDC / GitLab DAG / Ephemeral Jenkins)"]
    CI -->|"1. Lint, Test & Secrets Scan"| BUILD["2. Build Minimal Multi-Stage Image"]
    BUILD -->|"3. Trivy CVE Gate & Cosign Sign"| REG["Push Immutable Image @sha256"]
    REG -->|"4. CI Opens PR Bumping Digest"| GITOPS["GitOps Manifest Repo"]
    GITOPS -->|"5. Pull-Only Sync (mTLS / Read Token)"| ARGO["ArgoCD / Flux Controller"]
    ARGO -->|"Reconcile + Self-Heal"| CLUS["Production Kubernetes Cluster"]
```

---

## 6. Infrastructure as Code & Packaging Selection

```mermaid
flowchart TD
    NEED["Provision or Package Platform Resource"] --> WHAT{"What Layer Are You Managing?"}
    WHAT -->|"Cloud Foundation (VPC, IAM, EKS/AKS, Accounts)"| TF["Terraform / OpenTofu (Remote Locked State split by Blast Radius)"]
    WHAT -->|"Self-Service App DBs inside K8s Clusters"| CP["Crossplane Composite Resources (Managed natively via ArgoCD RBAC)"]
    WHAT -->|"Legacy VM Patching / Base AMI Baking"| ANS["Ansible + Packer (Idempotent Roles + Check Mode)"]
    WHAT -->|"Parameterized K8s App Packaging"| HELM["Helm Chart (+ OCI Registry & values.schema.json)"]
    WHAT -->|"Small Last-Mile Env Manifest Overlays"| KUST["Kustomize (Template-free Strategic Merge Patches)"]
```

---

## 7. Terraform State & Drift Recovery Decision Tree

```mermaid
flowchart TD
    TFD["Terraform Plan Diff Surprise"] --> WHY{"Why Is Plan Mutating Resource?"}
    WHY -->|"Code Address Renamed / Split to Module"| MOV["Add Declarative moved {} Block in HCL (Zero Destroy!)"]
    WHY -->|"Existing Unmanaged Cloud Resource"| IMP["Use Declarative import {} Block (v1.5+) + Review Plan Cleanly"]
    WHY -->|"Corrupt VM / OS Needs Fresh Rebuild"| REP["Run terraform apply -replace=<addr> (Never old taint)"]
    WHY -->|"Immutable Field Forces Prod DB Recreate (-/+)"| STOP["ABORT APPLY! Safeguard with prevent_destroy & Plan Expand Migration"]
    WHY -->|"Stale State Lock Error"| LOCK{"Confirm Zero Active CI Runners Holding Lock?"}
    LOCK -->|"Confirmed Dead Runner"| UNL["Run terraform force-unlock <LOCK_ID>"]
    LOCK -->|"CI Run Active"| WAIT["Wait for Active Run to Drain Cleanly"]
```

---

## 8. DevSecOps Supply Chain Gate Flow

```mermaid
flowchart TD
    COM["Git Pre-Commit (gitleaks)"] --> PR["PR Checks (SAST: Semgrep/CodeQL + SCA Deps)"]
    PR --> IMG["Build Distroless Non-Root Image"]
    IMG --> CVE{"Fixable CRITICAL CVEs Found?"}
    CVE -->|"Yes"| FAIL["Fail Build & Generate Remediation SBOM (Syft/Trivy)"]
    CVE -->|"No"| SIGN["Sign Digest Keyless (Cosign OIDC) + Attach SLSA Provenance"]
    SIGN --> ADM{"Kubernetes Admission (Kyverno / OPA)?"}
    ADM -->|"Unsigned or :latest"| REJ["Reject Scheduling Before Pull"]
    ADM -->|"Verified Provenance"| RUN["Runtime Telemetry (Falco eBPF Syscall Watch + Vault Dynamic DB Leases)"]
```

---

## 9. MLOps Continuous Training & Drift Triage

```mermaid
flowchart TD
    KPI["ML Quality Drop / Drift Alert"] --> INF{"1. Infra Health (Latency / 5xx / Model Digest OK)?"}
    INF -->|"No"| SRE["Fix Pod OOM / Cold Start / Model Registry Rollback"]
    INF -->|"Yes (All 200 OK)"| SCH{"2. Check Upstream Raw Nulls & Feature Store Freshness?"}
    SCH -->|"Broken ETL / Stale Redis"| FIX["Repair Ingestion & Feast Materialization Sync"]
    SCH -->|"Schema Valid & Fresh"| PSI{"3. PSI > 0.25 (Feature Input Distribution Shifted)?"}
    PSI -->|"Inputs Shifted (Data Drift)"| CT1["Trigger CT Retrain + Calibration on Expanded Sample"]
    PSI -->|"Inputs Unchanged (Concept Drift)"| CT2["Collect New Post-Shift Ground Truth Labels & Retrain / Fallback Rules"]
```

---

## 10. Multi-Cloud Workload Identity & Pod Networking Decision

```mermaid
flowchart TD
    CLOUD["Deploying Kubernetes on Public Cloud"] --> PROV{"Target Cloud Provider?"}
    PROV -->|"AWS (EKS)"| AWSN["VPC /22 Private Nodes + Free S3/Dynamo Gateway Endpoints + Isolated RDS Subnets"]
    AWSN --> AWSI["Enforce IMDSv2 (hop=1) + EKS Pod Identity / IRSA (Never Static Access Keys)"]
    PROV -->|"Azure (AKS)"| AZN["Azure CNI Overlay (Zero Subnet IP Exhaustion) + NAT GW + Private Endpoints + Linked Private DNS"]
    AZN --> AZI["Enforce AKS Workload Identity (OIDC Federated Managed Identity) across Pods & ADO"]
```
