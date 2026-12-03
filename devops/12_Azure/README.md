---
module: "DevOps"
topic: "Microsoft Azure for DevOps"
subtopic: "Module overview"
prerequisites: ["../11_Ansible/README.md"]
difficulty: "intermediate"
tags: [azure, aks, entra-id, azure-devops, networking, rbac, bicep, terraform]
status: "unread"
---

# Microsoft Azure for DevOps

Azure is built around three deeply linked enterprise control planes: **Microsoft Entra ID** (identity and RBAC across subscriptions, resource groups, and AKS pods), **VNet / Private Link networking** (isolating PaaS storage, SQL, and ACR completely off the public internet), and **Azure Kubernetes Service (AKS)** wired natively into Azure DevOps / GitHub Actions OIDC Workload Identity.

```mermaid
flowchart TD
    DEV["CI / Developer (Workload Identity OIDC)"] -->|"Entra ID JWT Exchange"| ARM["Azure Resource Manager (RBAC Scope)"]
    ARM --> AKS["AKS Control Plane (Managed etcd / API)"]
    AKS --> POOL["Node Pool (VM Scale Sets + Azure CNI)"]
    POOL --> POD["Application Pod (ServiceAccount Token)"]
    POD -->|"OIDC Federated Token"| ENTRA["Microsoft Entra ID"]
    ENTRA -->|"Short-Lived Token"| KV["Key Vault / Azure SQL"]
    KV -->|"Private Endpoint + Private DNS"| VNET["Private VNet IP"]
```

## 1. The Problem & Intuition

Teams migrating Kubernetes and CI/CD workloads onto Azure frequently hit subtle Azure-specific outages invisible to generic Kubernetes tutorials: AKS node-pool upgrades stall midway because **Azure CNI** ran out of VNet subnet IPs for surge nodes, a Private Endpoint deploys cleanly yet traffic still fails because the **Private DNS Zone** was never linked to the spoke VNet, or Azure DevOps pipelines crash suddenly after 6 months (`AADSTS7000215`) because an App Registration client secret expired instead of using OIDC **Workload Identity Federation**.

## 2. First-Principles Mechanics

- **Entra ID, Managed Identities & Workload Identity:** Never store Service Principal secrets in Kubernetes Secrets or Azure DevOps variable groups. **Managed Identities** (system- or user-assigned) let Azure VMs/services mint temporary Entra tokens natively via IMDS (`169.254.169.254`). For AKS pods, **Workload Identity** federates a Kubernetes `ServiceAccount` directly with a User-Assigned Managed Identity via OIDC — replacing deprecated `aad-pod-identity`.
- **AKS Networking (`Azure CNI Overlay` vs `Azure CNI Pod Subnet` vs legacy `Kubenet`):** Legacy `Kubenet` saves subnet IPs via per-node route tables + NAT, capped at ~400 nodes (`UDR` route table limits) and requiring hops. **Azure CNI (node subnet)** allocates a real VNet IP to every pod *ahead of time* based on `--max-pods`, giving native VNet routing at heavy IP cost. Modern **Azure CNI Overlay** assigns massive private pod CIDRs (`10.244.0.0/16`) cleanly over eBPF/Cilium routing with zero VNet IP exhaustion!
- **Private Endpoints + Private DNS Zones:** PaaS offerings (Azure Key Vault, ACR, Azure SQL, Storage) bind public DNS (`myvault.vault.azure.net`) by default. Adding a **Private Endpoint** drops a NIC inside your VNet, requiring an attached **Private DNS Zone (`privatelink.vaultcore.azure.net`)** linked to all consuming VNets so internal DNS resolves to `10.x.x.x` rather than public IPs blocked by firewall rules.

| Design Choice | Legacy / Fragile Option | Modern Azure Best Practice | Why It Wins |
|---|---|---|---|
| **Pod -> Azure Auth** | Client secret in Env / `aad-pod-identity` | **AKS Workload Identity (OIDC)** | Zero rotating secrets, pod-scoped Entra tokens |
| **CI/CD Auth** | Static Service Principal secret (6–24mo expiry) | **ADO / GitHub Workload Identity Federation** | Eliminates `AADSTS7000215` secret outages |
| **AKS Pod Networking** | `Kubenet` (400-node UDR limit) or tiny `/24` CNI | **Azure CNI Overlay + Cilium** (or `/21` CNI Pod Subnet) | Native routing without exhausting Hub/Spoke RFC1918 space |
| **PaaS Isolation** | Public endpoint + manual firewall allowlists | **Private Endpoint + Private DNS Zone** | Keeps all database/vault/ACR flows strictly inside private VNet |

## 3. Worked Numerical / Trace Example

Compute **Azure CNI Subnet Sizing & Node-Upgrade Surge IP Trap**:
Suppose an architect allocates one AKS node subnet as `/24` (`256` total IPs, Azure reserves `5` $\to$ **`251` usable IPs**) with classic **Azure CNI** (`--max-pods = 30`, standard 1 IP per pod + 1 IP per node = `31` IPs reserved immediately per VM):
- With `7` healthy worker nodes: $7 \times 31 = \mathbf{217}$ subnet IPs reserved (`34` free remaining).
- During a Kubernetes version upgrade (`maxSurge = 1`, or `maxSurge = 33%` = `3` surge nodes): Azure needs $3 \times 31 = \mathbf{93}$ free IPs to boot surge VMs before cordoning/draining old nodes!
- Because `34 < 93`, the AKS cluster upgrade **fails immediately** with `PreconditionFailed: SubnetIsFull`!
- **Fix math:** Budget `(desired_max_nodes + max_surge) * (1 + max_pods)`: e.g. `(10 + 3) * 31 = 403` IPs $\implies$ require minimum **`/23` (`507` usable)** or **`/22` (`1,019` usable)** subnet — OR deploy **Azure CNI Overlay** so pods consume `0` VNet subnet IPs (`251` IPs support 200+ nodes!).

## 4. Minimal Configuration Pattern

Provision AKS with OIDC Workload Identity, ACR integration, and Azure CNI Overlay (`az cli` + Federated Identity):

```bash
# 1. Create AKS cluster with OIDC Issuer, Workload Identity & CNI Overlay
az aks create \
  --resource-group prod-rg \
  --name prod-aks \
  --node-count 3 \
  --node-vm-size Standard_D4s_v5 \
  --enable-oidc-issuer \
  --enable-workload-identity \
  --network-plugin azure \
  --network-plugin-mode overlay \
  --attach-acr prodacregistry

# 2. Bind User-Assigned Managed Identity to AKS ServiceAccount via OIDC Federation
az identity create --name orders-id --resource-group prod-rg
OIDC_ISSUER=$(az aks show -n prod-aks -g prod-rg --query oidcIssuerProfile.issuerUrl -o tsv)

az identity federated-credential create \
  --name orders-fed-cred \
  --identity-name orders-id \
  --resource-group prod-rg \
  --issuer "$OIDC_ISSUER" \
  --subject "system:serviceaccount:prod:orders-sa"
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **AKS upgrade blocked (`SubnetIsFull`)** | Node pool upgrade fails before provisioning surge VM | Classic Azure CNI pre-allocated 31 IPs/node leaving `< maxSurge * 31` free | Resize subnet CIDR (`/22`), lower `--max-pods`, or migrate to **Azure CNI Overlay** |
| **Private Endpoint returns `403` / timeout** | App resolves public IP instead of `10.x` private NIC | `privatelink.*` Private DNS Zone not linked to consuming spoke VNet | Link Private DNS Zone to both Hub & Spoke VNets; verify with `nslookup` from pod |
| **ADO deploy fails (`AADSTS7000215`)** | Stable pipeline dies suddenly after 6–12 months | Service Connection used expiring Client Secret instead of OIDC | Convert ADO Service Connection cleanly to **Workload Identity Federation** |
| **AGIC `502 Bad Gateway` under load** | Healthy pods show 0 errors while App Gateway drops responses | App Gateway probe timeout `<` pod readiness, NSG drops `65.52.0.0/14`/`168.63.129.16`, or SNAT exhaustion | Align probe thresholds, allow Azure probe IP `168.63.129.16`, attach **NAT Gateway** for outbound SNAT |
| **ACR `ImagePullBackOff` on new pool** | Pods in newly added node pool fail registry auth | Managed identity lacks `AcrPull` or cluster not attached to ACR | Run `az aks update -n prod-aks -g prod-rg --attach-acr <acr>` |

*What breaks first in practice:* **SNAT port exhaustion (`outbound via Load Balancer` instead of NAT Gateway)** and **missing Private DNS Zone VNet links** causing private-only Key Vault / SQL traffic to resolve public endpoints and get blocked by NSGs.

## 6. Interview Angles

- **[Easy]** Why choose Managed Identities + AKS Workload Identity instead of App Registration client secrets?
  - *Answer:* Managed Identities eliminate stored passwords entirely — Entra issues short-lived tokens automatically via IMDS or OIDC projected ServiceAccount tokens (`azure.workload.identity/use: "true"`), removing credential rotation toil and secret leak blasts (`AADSTS7000215` expiry outages).
- **[Medium]** Compare `Kubenet`, `Azure CNI`, and `Azure CNI Overlay` in AKS.
  - *Answer:* `Kubenet` gives pods non-routable NAT'd IPs limited to 400 nodes (`UDR` limits). Classic `Azure CNI` gives pods VNet IPs directly — fast and routable across peering, yet burns `(max_pods + 1)` subnet IPs per node. **Azure CNI Overlay** keeps high performance without VNet IP exhaustion by encapsulating overlay pod CIDRs across VMs, reserving direct VNet pod IPs only for specialized legacy cases.
- **[Hard]** Users get intermittent `502 Bad Gateway` errors from Azure Application Gateway (`AGIC`) hitting healthy AKS pods during flash traffic, while direct internal `ClusterIP` calls stay fast. How do you diagnose?
  - *Answer:* Check four Azure-specific failure layers: (1) **Backend Health Probes** — App Gateway probes every backend independently; mismatch between AGIC `healthProbe` timeout and slow JVM/pod readiness drops endpoints from pool with `502` (`keep-alive` race too: backend closes idle TCP connection faster than App Gateway's `20s` pool timeout); (2) **NSG rules** blocking Azure Infrastructure probe IP `168.63.129.16`; (3) **SNAT port exhaustion** on default Standard Load Balancer if pods make heavy outbound calls (add **Azure NAT Gateway**); (4) **Pod termination `preStop` sleep missing**, causing AGIC to route to dying pod IPs before endpoints propagate.
- **Cross-questions to expect:** How do Hub-and-Spoke VNets route Private DNS centrally via Azure DNS Private Resolver? How do Azure Policy (Gatekeeper on AKS) guardrails prevent insecure privileged pods?
- **Trap:** Assuming deploying a Private Endpoint automatically updates DNS resolution for peered spoke VNets — without explicit **Virtual Network Links** on the `privatelink.*` DNS Zone, peered VNets keep resolving the blocked public IP!

## 7. Takeaways & Connections

- Always plan **AKS subnet CIDRs including `maxSurge`** or adopt **Azure CNI Overlay**, isolate outbound traffic cleanly via **Azure NAT Gateway**, and lock PaaS behind **Private Endpoints + linked Private DNS Zones**.
- Replace every static secret in ADO / AKS with **Workload Identity (OIDC)**.
- **Deepen:** [AKS & Azure DevOps](notes/azure-aks-and-devops.md) · [Azure identity & security](notes/azure-identity-security.md) · [Azure networking](notes/azure-networking.md) · [Interview Q&A](interview.md)
- **Next module:** [13 — AWS for DevOps](../13_AWS/README.md)
