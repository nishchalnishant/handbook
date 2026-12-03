---
module: "DevOps"
topic: "Jenkins CI/CD"
subtopic: "Module overview"
prerequisites: ["../05_Kubernetes/README.md"]
difficulty: "intermediate"
tags: [jenkins, pipeline, ci-cd, groovy, agents, declarative, jcasc, shared-libraries]
status: "unread"
---

# Jenkins CI/CD

Jenkins is a pluggable CI/CD automation server whose core strength is programmable pipelines checked directly into source control (`Jenkinsfile`). Its critical architectural invariant is clean separation between the **Controller** (orchestration, UI, plugin state, scheduling — zero build executors) and ephemeral **Build Agents** (isolated Kubernetes pods or disposable VMs) managed declaratively via JCasC (`jenkins.yaml`) and shared libraries.

```mermaid
flowchart TD
    A["Git Push / Webhook"] --> B["Jenkins Controller (numExecutors: 0)"]
    B -->|"Kubernetes Cloud Plugin"| C["Spawn Ephemeral Agent Pod"]
    C --> D["Checkout + Unit Test Container"]
    D --> E["Kaniko / BuildKit Image Push"]
    E --> F["Deploy / GitOps PR Update"]
    F -->|"Terminate Pod"| B
    B -->|"Notify"| G["Slack / PR Status Check"]
```

## 1. The Problem & Intuition

Legacy Jenkins installations fail reliably for three avoidable reasons: builds run directly on the controller (`numExecutors > 0`), starving JVM memory and letting arbitrary repo code inspect host credentials; configuration drifts through years of undocumented UI clicks until nobody dares upgrade the controller; and teams copy-paste 300-line Groovy files across 80 repositories so changing one registry host means touching 80 repos by hand. Defining the controller via **JCasC**, building inside **ephemeral Kubernetes pod agents**, and centralizing logic inside versioned **Shared Libraries** removes all three failure modes.

## 2. First-Principles Mechanics

- **Controller vs. Ephemeral Agents:** The Controller owns metadata, job queues, plugin bindings, and UI — keeping `numExecutors: 0` guarantees untrusted PR scripts never execute on the controller JVM host. Kubernetes Agents spin up fresh container pods per pipeline run (`agent { kubernetes { ... } }`) and self-destruct cleanly afterward, eliminating polluted `~/.m2` or `node_modules` leftovers.
- **Declarative vs. Scripted DSL:** Declarative (`pipeline { agent; stages; post }`) validates syntax before execution, enforces structured restart-from-stage recovery, and catches typos early. Scripted (`node { ... }`) permits full Groovy control flow, reserved cleanly for helper functions inside `vars/` Shared Libraries (`script { }` blocks sparingly).
- **Versioned Shared Libraries (`vars/*.groovy`):** Central Git repos expose standardized steps (`buildAndPushImage()`) callable across every service repo (`@Library('platform-pipelines@v2.3.0') _`). Pinning immutable tags (never mutable `@main`) stops a platform refactor from breaking 100 service pipelines mid-release.
- **JCasC (Jenkins Configuration as Code):** Serializes security realm (SSO/OIDC), RBAC matrix, Kubernetes pod templates, and credential bindings inside one version-controlled `jenkins.yaml` reloaded idempotently at boot.

| Component | Legacy Anti-Pattern | Production Pattern | Blast-Radius Gain |
|---|---|---|---|
| **Executors** | Builds running on Controller | `numExecutors: 0` + K8s dynamic Pod agents | Isolates credentials & JVM heap from PR workloads |
| **Controller Config** | Manual plugin clicks in UI ("snowflake") | Declarative **JCasC** `jenkins.yaml` + pinned `plugins.txt` | Rebuild identical controller cleanly in `< 5` minutes |
| **Shared Groovy** | Copy-pasted Jenkinsfiles or `@main` lib | Semantic-tagged `@Library('core@v1.4.2')` | Zero-surprise rollouts across microservices |
| **Build History** | Unlimited logs retained on EBS | `buildDiscarder(numToKeepStr: '15')` + artifact offload | Prevents controller disk & OOM failures |

## 3. Worked Numerical / Trace Example

Size a **Jenkins Controller + Ephemeral Kubernetes Agent pool** for a 120-engineer organization:
- Peak commit rate: `180 builds/hour` during `10:00–12:00` release window, median build duration = `6 minutes` (`0.1 hour`).
- **Concurrency needed (Little's Law $L = \lambda \cdot W$):**
  $$L = 180 \times 0.1 = \mathbf{18}\text{ concurrent agent pods average (budget } \approx 26\text{ peak)}$$
- Suppose each agent pod requests `2 vCPU / 4 GiB RAM` (`~0.1 vCPU` overhead). Rather than idling `26 * 2 = 52 vCPU` VM agents 24/7 (`100%` daily cost), running `Karpenter`/`Cluster Autoscaler` over `m5.2xlarge` (`8 vCPU / 32 GiB`, `4 pods/node`) autoscales smoothly between `1` node overnight (`USD 0.38/hr`) and `7` spot nodes at peak — cutting monthly CI runner cost by **~70%** while maintaining `<20s` queue time!
- Controller JVM sizing: `1` stateless pod (`numExecutors: 0`, `-Xms2g -Xmx4g -XX:+UseG1GC`) handles 18–30 concurrent CPS pipelines smoothly so long as `buildDiscarder` limits retained build XML logs and heavy test reports offload to object storage.

## 4. Minimal Configuration Pattern

Declarative Jenkinsfile with Kubernetes ephemeral pod agent, pinned shared library tag, timeout, and concurrency cap:

```groovy
@Library('platform-pipelines@v2.4.1') _

pipeline {
  agent {
    kubernetes {
      yaml """
        apiVersion: v1
        kind: Pod
        spec:
          containers:
          - name: gradle
            image: gradle:8.5-jdk21-alpine
            command: ["sleep"]
            args: ["99d"]
            resources:
              requests: { cpu: "1", memory: "2Gi" }
              limits:   { memory: "2Gi" }
      """
      defaultContainer 'gradle'
    }
  }

  options {
    timeout(time: 25, unit: 'MINUTES')
    disableConcurrentBuilds(abortPrevious: true)
    buildDiscarder(logRotator(numToKeepStr: '15', artifactNumToKeepStr: '5'))
  }

  stages {
    stage('Test') {
      steps {
        sh 'gradle test --no-daemon'
        junit 'build/test-results/**/*.xml'
      }
    }
    stage('Publish') {
      when { branch 'main' }
      steps {
        publishImmutableImage(service: 'orders-api', sha: env.GIT_COMMIT.take(8))
      }
    }
  }

  post {
    failure { notifySlack(channel: '#ci-alerts', status: 'FAILED') }
  }
}
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Controller `OutOfMemoryError`** | UI freezes globally; builds stall | Too many retained `program.dat` CPS states, plugins, or executors on controller | Keep `numExecutors: 0`, set `-Xmx4g` G1GC + `-XX:+HeapDumpOnOutOfMemoryError`, prune builds |
| **Non-serializable Groovy crash** | `java.io.NotSerializableException` mid-stage | Iterators (`each {}`, non-serializable helper objects) captured across CPS suspension points | Put imperative data crunching inside `@NonCPS` helper methods |
| **Shared library breaks all builds** | 40 unrelated PRs suddenly turn red | Teams imported `@main` instead of tagged release (`@v2.4.1`) | Enforce version tag pinning + automated smoke test suite on library PRs |
| **Static agent disk 100% full** | Docker/Maven pulls fail abruptly on persistent node | Static VM executors accumulate dangling images & workspaces | Migrate to ephemeral K8s pod agents + scheduled `docker system prune` |

*What breaks first in practice:* Unbounded **retained build records plus giant JUnit/coverage artifacts stored directly on `JENKINS_HOME`** — causing slow controller boot times (`5–10 min` reading XML) long before CPU saturates.

## 6. Interview Angles

- **[Easy]** Why should a production Jenkins controller always have `numExecutors: 0`?
  - *Answer:* Executing pipeline shells on the controller lets jobs exhaust controller CPU/RAM (crashing UI & scheduling for the entire org) and exposes controller filesystem/credential stores (`JENKINS_HOME`) to any repository script. All builds belong on isolated ephemeral agents.
- **[Medium]** Compare `agent any`, `agent none`, and `agent { kubernetes { ... } }`, and explain CPS `@NonCPS` pitfalls.
  - *Answer:* `agent any` holds one executor for the whole pipeline lifetime; `agent none` skips global allocation so each stage chooses its minimal runtime image cleanly; `kubernetes` spawns dynamic isolated multi-container pods per build. Because Jenkins persists Declarative CPS execution state to disk between steps (`program.dat`), loops holding non-serializable Java objects throw `NotSerializableException` unless isolated inside a `@NonCPS` helper method or simple C-style `for` loops.
- **[Hard]** Your Jenkins controller hits `OutOfMemoryError` daily during peak merge windows with 30 concurrent builds. Walk through your diagnosis and architecture fix.
  - *Answer:* Add `-XX:+HeapDumpOnOutOfMemoryError` and analyze heap retention (`Eclipse MAT`) to confirm whether retained build objects, large console logs, or plugin memory leaks dominate. Immediately disable controller executors, lower `BuildDiscarder` history, tune `-Xmx` + G1GC, and audit plugins (`<50` essential vs `200+` stale). Long term, eliminate manual controller state via **JCasC (`jenkins.yaml`)** + ephemeral Kubernetes agents, offload logs/artifacts externally (S3/Nexus), or shard large orgs across team controllers.
- **Cross-questions to expect:** How does JCasC reload safely without losing active credential bindings (`secrets plugin / Vault provider`)? How would you migrate pipelines gradually from Jenkins to GitHub Actions or GitLab CI?
- **Trap:** Pinning `@Library('shared-lib@main')` without semantic tags — allowing one platform team commit to break every repository in the organization simultaneously.

## 7. Takeaways & Connections

- Enforce **Controller = orchestrator only (`numExecutors: 0`)**, defined identically via **JCasC**, executing builds on **ephemeral Kubernetes pod agents**.
- Tag Shared Libraries semantically (`@vX.Y.Z`) and offload artifacts/logs from `JENKINS_HOME`.
- **Deepen:** [Jenkins as Code (JCasC)](notes/jenkins-as-code-jcasc.md) · [Platform engineering for CI/CD](notes/platform-engineering-for-cicd.md) · [Interview Q&A](interview.md)
- **Next module:** [07 — GitHub Actions](../07_GitHub_Actions/README.md)
