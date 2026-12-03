---
module: "DevOps"
topic: "AWS for DevOps"
subtopic: "Module overview"
prerequisites: ["../12_Azure/README.md"]
difficulty: "intermediate"
tags: [aws, eks, ecs, vpc, iam, ecr, fargate, cloudwatch, codepipeline, s3]
status: "unread"
---

# AWS for DevOps

AWS infrastructure security and reliability rest on two foundations: **IAM authorization evaluation** (Policies, Trust Relationships, IMDSv2, and IRSA / EKS Pod Identity) and **VPC network boundaries** (Public/Private/Isolated subnets, NAT vs VPC Endpoints, stateful Security Groups vs stateless NACLs). Getting these two layers right determines whether workloads resist SSRF breaches and NAT egress bills cleanly.

```mermaid
flowchart TD
    IAM["IAM Role + OIDC Trust Policy"] -->|"AssumeRoleWithWebIdentity / Pod Identity"| POD["EKS Pod / ECS Task"]
    POD -->|"AWS SDK Call"| VPCE["VPC Gateway / Interface Endpoint"]
    VPCE -->|"Private AWS Backbone"| SVC["S3 / Secrets Manager / ECR"]
    CLIENT["External Client"] --> ALB["Public Subnet: ALB (SG 443 in)"]
    ALB -->|"Private Subnet (SG from ALB)"| POD
    POD -->|"Isolated Subnet (SG from EKS)"| RDS["RDS PostgreSQL / ElastiCache"]
```

## 1. The Problem & Intuition

The fastest path to a cloud security breach on AWS is a single Server-Side Request Forgery (**SSRF**) vulnerability hitting **IMDSv1** (`http://169.254.169.254/latest/meta-data/iam/security-credentials/`), where an overly broad EC2 node instance profile hands attackers `AdministratorAccess` temporary tokens without authentication! On the cost side, routing every EKS container pull (`ECR`), S3 artifact download, and Secrets Manager call across public **NAT Gateways** burns `$0.045/GB` data processing fees stealthily all month. Enforcing **IMDSv2 + IRSA / Pod Identity** and **VPC Endpoints** fixes both security and egress cost in one move.

## 2. First-Principles Mechanics

- **IAM Roles vs. Trust Policies vs. EKS Auth (`IRSA` & `Pod Identity`):** Never create static IAM access keys (`AKIA...`) for workloads or CI. Workloads assume Roles vending temporary STS tokens. On EKS, nodes receive minimal EC2 node roles (`EKSWorkerNode`, `ECRReadOnly`), while individual pods assume granular roles via **IRSA** (OIDC token projection into `/var/run/secrets/...` + ServiceAccount annotation) or newer **EKS Pod Identity** (`pods.eks.amazonaws.com` agent eliminating per-cluster OIDC IAM trust sprawl across multiple clusters).
- **IMDSv2 Hardening (`http-tokens = required`, `hop-limit = 1`):** Require session-token PUT handshake (`X-aws-ec2-metadata-token`) and restrict hop limit to `1` on EC2 nodes so containerized apps cannot hop onto the host metadata interface and steal instance credentials via SSRF!
- **Three-Tier VPC Subnet Design + VPC Endpoints:**
  - **Public Subnets:** Route `0.0.0.0/0 -> Internet Gateway (IGW)` — host **only** ALBs/NLBs and NAT Gateways (never EKS workers or databases).
  - **Private Subnets:** Route `0.0.0.0/0 -> AZ-local NAT Gateway` — host EKS workers / ECS tasks (`vpc-cni` secondary IPs require generous `/21`–`/22` sizing!).
  - **Isolated Data Subnets:** Zero internet/NAT routes — host RDS and ElastiCache; reachable *only* from Private Subnet Security Groups.
  - **VPC Endpoints:** **Gateway Endpoints** (S3 & DynamoDB — **free, $0/hr!**) + **Interface PrivateLink Endpoints** (ECR, STS, Secrets Manager, Logs) keep AWS API traffic completely inside the VPC, avoiding NAT Gateway data processing charges.
- **ECS vs. EKS Decision:** Choose **ECS (with Fargate)** for AWS-native teams wanting minimal control-plane tax and zero Kubernetes upgrade burden (`$0` control-plane fee); choose **EKS** for CNCF tooling (`ArgoCD`, `Helm`, `Karpenter`, `Istio`) and multi-cloud skill portability (`$0.10/hr/cluster`).

| Control / Pattern | Insecure / Costly Default | Hardened Production Setup | Direct Impact |
|---|---|---|---|
| **EC2 Metadata** | IMDSv1 + `hop-limit=2` | **IMDSv2 enforced + `hop-limit=1`** | Blocks SSRF credential theft from pods |
| **Pod AWS Auth** | Node instance profile (`s3:*`) shared by all pods | **IRSA / EKS Pod Identity** | Strict per-ServiceAccount least privilege |
| **S3 / Dynamo Traffic** | Private nodes pull S3 via NAT Gateway (`$0.045/GB`) | **S3 Gateway VPC Endpoint (`Free`)** | Eliminates NAT egress GB bill + internet hop |
| **EKS Access Mapping** | Legacy error-prone `aws-auth` ConfigMap | **EKS Access Entries API** | Avoids locking yourself out of cluster API |

## 3. Worked Numerical / Trace Example

Compute **NAT Gateway vs. Gateway VPC Endpoint cost savings** + **IAM Evaluation Logic**:
1. **Egress Cost Math:** A data-heavy EKS fleet reads **50 TB/month (`50,000 GB`)** from S3 inside `us-east-1` (`model weights`, `logs`, `Parquet datasets`) + `10 TB` of ECR container pulls:
   - **Through NAT Gateways alone (`USD 0.045/GB` data processing):** $60,000 \times 0.045 = \mathbf{\text{USD } 2,700/\text{month}}$ just in NAT traversal fees!
   - **Adding a free S3 Gateway Endpoint (`USD 0/hr, USD 0/GB`):** Drops `50 TB` S3 traffic NAT cost from `USD 2,250` down to **`USD 0`** immediately! (And Interface Endpoints for `ecr.api` + `ecr.dkr` cut ECR traffic cost from `$0.045/GB` to `$0.01/GB` + `$7.20/AZ/mo`).
2. **IAM Explicit Deny Trace:** Even if a role attaches `AdministratorAccess` (`Allow *:*`), an attached **Permission Boundary**, **SCP (Service Control Policy)** in AWS Organizations, or an inline **`Explicit Deny`** statement *always wins* — IAM evaluates `Explicit Deny` first $\to$ `SCP/Boundary intersection` $\to$ `Explicit Allow`, otherwise `Implicit Deny`.

## 4. Minimal Configuration Pattern

Hardened S3 least-privilege IAM policy + IMDSv2 enforcement + EKS Pod Identity / IRSA setup:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ScopedAppBucketReadOnly",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:ListBucket"],
      "Resource": [
        "arn:aws:s3:::acme-prod-artifacts",
        "arn:aws:s3:::acme-prod-artifacts/orders/*"
      ]
    }
  ]
}
```

EKS cluster creation + IMDSv2 / IRSA enforcement commands:

```bash
# Require IMDSv2 + hop-limit=1 on existing EC2 worker to stop pod SSRF credential theft
aws ec2 modify-instance-metadata-options \
  --instance-id i-0abc123456def7890 \
  --http-tokens required \
  --http-put-response-hop-limit 1

# Associate OIDC provider and bind least-privilege IAM role to one K8s ServiceAccount
eksctl utils associate-iam-oidc-provider --cluster prod-eks --region us-east-1 --approve
eksctl create iamserviceaccount \
  --cluster prod-eks --namespace production --name orders-sa \
  --attach-policy-arn arn:aws:iam::111122223333:policy/OrdersArtifactReadOnly --approve
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Pod `AccessDenied` under IRSA** | SDK ignores ServiceAccount role and tries EC2 node role | Missing OIDC trust `sub` match (`system:serviceaccount:ns:sa`) or old SDK missing web-identity support | Inspect pod env (`AWS_ROLE_ARN`), verify trust `sub`/`aud`, upgrade SDK / switch to **EKS Pod Identity** |
| **EC2 IAM creds stolen via SSRF** | CloudTrail shows EC2 instance role API calls from external attacker IPs | IMDSv1 active or `hop-limit: 2` accessible inside app container | Enforce `http-tokens: required` (IMDSv2) + `hop-limit: 1` via SCP / Launch Template |
| **Surprise `USD 3,000` NAT Gateway bill** | Monthly bill spikes cleanly under `"DataProcessing-Bytes"` | Heavy S3/DynamoDB reads or cross-AZ traffic routed over NAT GW | Attach **free S3 & DynamoDB Gateway Endpoints** + pin AZ-local `NAT` per AZ |
| **VPC peering non-transitive dead end** | VPC A reaches B and B reaches C, yet A times out reaching C | Standard VPC Peering never routes transitively across intermediate VPCs | Deploy **AWS Transit Gateway (TGW)** or full mesh peering + route propagation |
| **`aws-auth` ConfigMap corruption locks team out** | Suddenly all engineers get `error: You must be logged in to the server` | Malformed edit overwrote `mapRoles` inside `aws-auth` | Migrate cluster authentication cleanly to **EKS Access Entries** (AWS API-managed) |

*What breaks first in practice:* **Cross-AZ data transfer (`$0.01/GB` in + `$0.01/GB` out = `$0.02/GB`) plus unattached NAT Gateway S3 transfers** — silently costing more than EC2 compute on chatty microservices or data pipelines unless AZ-aware routing (`Topology Aware Hints`) and free **Gateway VPC Endpoints** are configured upfront.

## 6. Interview Angles

- **[Easy]** Contrast IAM Users, IAM Groups, and IAM Roles — and explain why production workloads must always prefer Roles.
  - *Answer:* IAM Users carry long-term static passwords/keys for humans or legacy apps; Groups aggregate User permissions only (Roles cannot belong to Groups); **Roles** hold zero static secrets and vend short-lived temporary STS credentials dynamically to compute (`EC2`, `Lambda`, `EKS pods`) or federated CI (`OIDC`), automatically scoping and expiring exposure windows.
- **[Medium]** Trace how IRSA works internally — and explain what **EKS Pod Identity** simplifies over IRSA.
  - *Answer:* Under IRSA, EKS exposes an OIDC issuer JWKS URL; Kubernetes mounts a projected JWT token file into the pod alongside `AWS_ROLE_ARN`, and the AWS SDK calls `sts:AssumeRoleWithWebIdentity`. The operational pain with IRSA is duplicating custom IAM role trust policies per cluster OIDC ID. **EKS Pod Identity** replaces per-cluster OIDC trust boilerplate with one generic trust principal (`pods.eks.amazonaws.com`) plus an AWS API association mapping `(cluster, namespace, SA) -> role`, scaling cleanly across dozens of clusters.
- **[Hard]** Design an AWS network and IAM architecture across 3 accounts (`Shared-Network`, `Prod`, `Staging`) hosting EKS + RDS with strict zero-internet exposure on databases and controlled egress costs.
  - *Answer:* Organize accounts via **AWS Organizations** with SCPs blocking IMDSv1, root access keys, and unencrypted S3/RDS. Network hub deploys **Transit Gateway + Inspection/Egress VPC** (centralized NAT Gateways + Network Firewall in 3 AZs), while spoke `Prod` VPC uses `/22` private subnets across 3 AZs for EKS nodes (`vpc-cni`), `/24` isolated subnets (no internet/NAT route) for Multi-AZ RDS + ElastiCache, and **free Gateway VPC Endpoints** for S3/DynamoDB plus **PrivateLink Interface Endpoints** (`ECR`, `Secrets Manager`, `STS`) right inside the spoke so container pulls and S3 heavy reads bypass NAT charges cleanly. Restrict IAM across accounts using scoped trust policies, **EKS Pod Identity**, and Session Tags (`PrincipalTag`).
- **Cross-questions to expect:** When does **AWS Fargate** beat EC2 Managed Node Groups + Karpenter on total TCO? How does a Stateful Security Group interact with a Stateless NACL on return traffic?
- **Trap:** Putting **VPC Peering** in a hub-and-spoke diagram (`Spoke A <-> Hub <-> Spoke B`) expecting Spoke A to reach Spoke B — VPC peering is **non-transitive** (requires **Transit Gateway** or direct A-to-B peering).

## 7. Takeaways & Connections

- Enforce **IMDSv2 (`hop-limit=1`)**, **IRSA / EKS Pod Identity**, and **EKS Access Entries** across every cluster; never leave static IAM keys or broad node instance profiles.
- Attach **free Gateway VPC Endpoints (S3, DynamoDB)** day one to erase unnecessary NAT Gateway processing costs and keep AWS SDK traffic off public routes.
- **Deepen:** [EKS, ECS & Container Orchestration](notes/aws-eks-and-ecs.md) · [AWS Networking & VPC](notes/aws-networking-vpc.md) · [Interview Q&A](interview.md)
- **Next module:** [14 — DevSecOps and Security Engineering](../14_DevSecOps/README.md)
