---
module: "DevOps"
topic: "Terraform and Infrastructure as Code"
subtopic: "Module overview"
prerequisites: ["../09_ArgoCD_and_GitOps/README.md"]
difficulty: "intermediate"
tags: [terraform, iac, hcl, state, modules, cloud, workspaces, sentinel, atlantis]
status: "unread"
---

# Terraform and Infrastructure as Code

Terraform encodes cloud architecture declaratively in HCL, constructing a Directed Acyclic Graph (**DAG**) between resource dependencies so `terraform plan` computes the exact diff between Git HCL, state bindings (`terraform.tfstate`), and live cloud provider APIs *before* mutating a single production resource.

```mermaid
flowchart TD
    A["HCL Config (.tf + .tfvars)"] --> B["terraform plan (Build Resource DAG)"]
    C["Remote State + Lock (S3 / GCS / TFC)"] --> B
    D["Live Cloud API Refresh"] --> B
    B --> E["Saved Binary Plan (+2 add, ~1 change, -/+1 replace)"]
    E -->|"PR Approval + Apply"| F["Provider API Calls in DAG Order"]
    F --> G["Updated Cloud Resources"]
    F --> H["Encrypted State Snapshot"]
```

## 1. The Problem & Intuition

Hand-clicked cloud infrastructure rots silently into undocumented "tribal knowledge": security group exceptions pile up, disaster recovery rebuilds fail because nobody knows which subnet depended on which peering route, and scaling to a new region takes weeks of guessing console menus. Yet running Infrastructure as Code recklessly creates equal hazard — one missed lock corrupts state across concurrent CI runs, or an unnoticed `ForceNew` diff (`-/+ destroy and recreate`) silently wipes a multi-terabyte RDS database during a minor tag refactor!

## 2. First-Principles Mechanics

- **The Resource DAG & Plan-Apply Split:** Terraform parses references (`aws_subnet.app.vpc_id = aws_vpc.main.id`) to determine execution topology — creating independent resources concurrently while serializing true dependencies cleanly. Saving `terraform plan -out=tfplan` guarantees `apply` executes the exact reviewed diff rather than recomputing surprises against drifted state seconds later.
- **State Mapping (`terraform.tfstate`) & Remote Locking:** State maps logical HCL addresses (`module.db.aws_db_instance.primary`) to physical cloud IDs (`db-XYZ123`) plus dependency metadata and **plaintext sensitive values**. Always store state remotely with encryption (`S3 SSE-KMS + DynamoDB / S3 native lockfile` or `GCS`) and granular state blast-radius boundaries (`per-team / per-env / per-layer`, separating stateful VPC/DB from fast-moving app layers).
- **Meta-Arguments (`for_each` vs. `count`, `lifecycle`):** Never use `count` with lists for stateful/indexed resources — deleting element `[0]` shifts indices `[1..N]` downward, triggering catastrophic `destroy + recreate` on every remaining item! Always index collections cleanly with map keys via **`for_each`**. Guard stateful databases with `lifecycle { prevent_destroy = true }` and zero-downtime LB/TLS swaps with `create_before_destroy = true`.
- **Drift & Safe Refactoring (`moved {}` / `import {}`):** Since Terraform v1.1+, refactoring a resource into a child module uses declarative **`moved { from = ... to = ... }`** blocks right inside HCL rather than error-prone `terraform state mv` CLI commands, and v1.5+ declarative `import {}` blocks generate HCL cleanly for brownfield adoption.

| Operation | Hazard with `count` / Manual State | Safe Modern HCL Pattern | Safety Gain |
|---|---|---|---|
| **Multi-item iteration** | Deleting mid-list shifts indices & destroys resources | **`for_each = toset/map`** | Deleting `"subnet-b"` leaves `"subnet-c"` untouched |
| **Module refactoring** | Renamed address triggers destroy+recreate | Declarative **`moved {}` block** | Peer-reviewed zero-downtime state migration |
| **Immutable field change** | Accidental `-/+` wipes prod RDS / KMS key | **`lifecycle { prevent_destroy = true }`** + Plan review | Blocks apply automatically before data destruction |
| **Concurrent CI runs** | Overlapping applies corrupt state JSON | Remote backend locking + Atlantis / PR queue | Serializes mutations with zero lost state |

## 3. Worked Numerical / Trace Example

Trace a real **`ForceNew` state explosion** and see how **`for_each`** vs **`count`** prevents it:
Suppose you deploy 3 private subnets across AZs `["us-east-1a", "us-east-1b", "us-east-1c"]`:
- **With `count = length(var.azs)`:** State keys are `[0] -> us-east-1a`, `[1] -> us-east-1b`, `[2] -> us-east-1c`. Now an engineer removes `"us-east-1a"` from the list:
  - Element `[0]` becomes `"us-east-1b"` $\implies$ AZ is immutable (`ForceNew`) $\implies$ destroys `1a` *and recreates* `1b` + all attached NAT gateways/route associations!
  - Element `[1]` shifts to `"us-east-1c"` $\implies$ destroys `1b` *and recreates* `1c`! **Removing 1 AZ destroys all 3!**
- **With `for_each = toset(var.azs)`:** State keys are `["us-east-1a"]`, `["us-east-1b"]`, `["us-east-1c"]`. Removing `"us-east-1a"` destroys **only `["us-east-1a"]`** (`-1, ~0, +0`), leaving `1b` and `1c` completely untouched!

## 4. Minimal Configuration Pattern

Production Terraform stack pinned cleanly (`required_version`, `.terraform.lock.hcl` committed, encrypted remote backend, `for_each`, and `prevent_destroy` guardrail):

```hcl
terraform {
  required_version = ">= 1.7"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.40"
    }
  }
  backend "s3" {
    bucket         = "acme-tf-state-prod"
    key            = "payments/network/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    kms_key_id     = "alias/terraform-state"
    dynamodb_table = "terraform-state-lock"
  }
}

variable "subnet_cidrs" {
  type = map(string)
  default = {
    "us-east-1a" = "10.0.1.0/24"
    "us-east-1b" = "10.0.2.0/24"
  }
}

resource "aws_subnet" "private" {
  for_each          = var.subnet_cidrs
  vpc_id            = aws_vpc.main.id
  availability_zone = each.key
  cidr_block        = each.value
}
```

CI/PR verification pipeline sequence:

```bash
terraform fmt -check -recursive
terraform validate
terraform plan -lock-timeout=5m -out=plan.tfplan
terraform show -no-color plan.tfplan
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Plaintext secrets leaked in state** | Auditors flag DB passwords readable inside S3 bucket | `terraform.tfstate` serializes **all** resource attributes unredacted (even `sensitive = true`) | Encrypt state via strict KMS policy + least-privilege IAM; rotate/provision dynamic DB creds outside TF (`Vault`/managed secrets) |
| **Stale state lock blocks deploys** | CI errors `Error acquiring the state lock` indefinitely | Earlier apply runner crashed/SIGKILLed before releasing lock | Confirm *zero* live apply process runs anywhere, then `terraform force-unlock <LOCK_ID>` |
| **Refactored module wipes prod DB** | Renaming `module.rds` $\to$ `module.db` plans `-1/+1` destroy | State keys changed address cleanly without migration mapping | Add `moved { from = module.rds to = module.db }` before applying |
| **Monolithic root state hits API limits** | Single `terraform plan` takes `22 minutes` across 900 resources | Entire company infra packed inside one giant `.tfstate` | Split state cleanly by blast radius & change cadence (`network` / `data` / `eks` / `apps`) |
| **Manual ClickOps drift breaks apply** | `apply` fails with resource-already-exists or clobbers emergency hotfix | Console edit bypassed GitOps/Terraform repo | Import missing/drifted config via `import {}` or revert manually; restrict write console IAM |

*What breaks first in practice:* **Blast-radius coupling inside monolithic state files** (slow 15-minute plans + high concurrency lock contention) and **forgetting that `sensitive = true` hides CLI output only — NOT `.tfstate` file bytes**.

## 6. Interview Angles

- **[Easy]** Why does Terraform need a state file instead of reading everything straight from the cloud provider API?
  - *Answer:* State maps symbolic HCL resource names (`aws_instance.app`) cleanly to real provider IDs (`i-0abc123`), tracks hidden dependency metadata needed for safe deletion ordering (even after code is deleted from `.tf`), caches attributes to accelerate large plans (`-refresh=false` when safe), and detects out-of-band deletions or manual drift.
- **[Medium]** Explain `count` vs `for_each`, and how `moved {}` blocks make refactoring safe.
  - *Answer:* `count` indexes resources positionally (`[0]`, `[1]`), so removing any middle element shifts all later elements down and destroys/recreates them. `for_each` binds resources to immutable string map keys (`["us-east-1b"]`), so edits strictly affect matching keys. Declarative `moved {}` blocks inform Terraform during `plan` to re-key existing state cleanly rather than destroying and recreating renamed resources.
- **[Hard]** Architect Terraform CI/CD and state boundaries for 12 autonomous product squads sharing VPC/EKS foundation infra with strict compliance (`no public S3/RDS`, `required cost tags`, `zero prod apply without platform approval`).
  - *Answer:* Split state hierarchically by ownership and blast radius: (`foundation/vpc`, `platform/eks`, `squads/<team>/<env>`), storing each state in an encrypted S3/GCS key locked via DynamoDB/native lock with per-squad IAM role boundaries (`assume role` per directory). Product squads read shared VPC/subnet outputs safely via `terraform_remote_state` (read-only IAM) or SSM/data sources without write permissions to shared infra. Enforce GitOps PR workflow (`Atlantis` or GitHub Actions + OIDC): every PR auto-runs `fmt`, `validate`, `tflint`, **`tfsec`/`checkov`** + **OPA/Sentinel** policies on `terraform show -json plan.tfplan` (blocking unencrypted buckets or untagged infra automatically before apply), requires `CODEOWNERS` approval on `prod/`, and applies strictly the exact saved `plan.tfplan` post-merge.
- **Cross-questions to expect:** How does `terraform apply -replace=` improve on deprecated `terraform taint`? When should you avoid Terraform Workspaces (`dev`/`prod` sharing backend) vs separate directories/state backends?
- **Trap:** Assuming `sensitive = true` on a Terraform `variable` or `output` keeps secrets out of `terraform.tfstate` — the raw secret string still lands cleanly in state JSON!

## 7. Takeaways & Connections

- Always isolate state by **blast radius**, index collections with **`for_each`**, refactor safely using **`moved {}` blocks**, and encrypt remote state via KMS + strict IAM because `tfstate` holds plaintext secrets.
- Gate every PR plan with automated policy-as-code (`OPA`/`Checkov`/`Sentinel`) before executing the saved binary `plan.tfplan`.
- **Deepen:** [Backends, state & DR](notes/terraform-backends-and-state.md) · [Modules, workspaces & Terragrunt](notes/terraform-modules-and-workspaces.md) · [Interview Q&A](interview.md)
- **Next module:** [11 — Ansible Configuration Management](../11_Ansible/README.md)
