---
module: "DevOps"
topic: "GitLab CI/CD"
subtopic: "Module overview"
prerequisites: ["../07_GitHub_Actions/README.md"]
difficulty: "intermediate"
tags: [gitlab, ci-cd, pipelines, runners, merge-requests, security, dast, auto-devops]
status: "unread"
---

# GitLab CI/CD

GitLab CI/CD treats the entire software delivery lifecycle — source control, container registry, environment dashboards, security scanners, and DAG-driven pipelines (`.gitlab-ci.yml`) — inside one unified platform. Its core architectural levers are **DAG scheduling (`needs:`)** to bypass slow stage barriers, **`workflow: rules:`** to kill duplicate branch/MR pipelines cleanly, and **ephemeral Kubernetes/Docker executors** scaled by runner tags.

```mermaid
flowchart TD
    A["git push / Merge Request"] -->|"workflow: rules"| B["GitLab Coordinator"]
    B --> C["build-app (needs: [])"]
    B --> D["lint-iac (needs: [])"]
    B --> E["unit-test (needs: [])"]
    C -->|"needs: build-app"| F["container-scan & deploy-staging"]
    E --> F
    F -->|"when: manual (protected env)"| G["deploy-production"]
```

## 1. The Problem & Intuition

Naive `.gitlab-ci.yml` pipelines waste 50–70% of engineer wait time for two structural reasons: stage-level synchronization forces a fast Python microservice to stall behind a 12-minute C++ monorepo build before starting its tests, and mixed `only:/except:` triggers launch *two* identical pipelines simultaneously (`branch` pipeline plus `merge_request` pipeline) on every commit push! Switching to explicit `workflow: rules:` plus fine-grained `needs:` DAG links recovers both speed and predictability.

## 2. First-Principles Mechanics

- **Stages vs. `needs:` DAG Pipelines:** Traditional `stages: [build, test, deploy]` impose strict global barriers (every job in stage $N$ finishes before stage $N+1$ begins). Declaring `needs: [compile_api]` lets independent downstream jobs start the instant their true upstream dependency succeeds (including `needs: []` to start immediately in parallel with earlier stages).
- **`workflow: rules:` vs. Legacy `only:/except:`:** Legacy `only:` causes duplicate branch+MR pipeline storms and subtle regex bugs. Modern `rules:` evaluates conditions strictly top-to-bottom per job, while top-level `workflow: rules:` controls whether GitLab even spawns a pipeline (`if: $CI_PIPELINE_SOURCE == "merge_request_event"` vs commit on default branch).
- **Runners & Executor Trade-Offs:** The GitLab coordinator schedules jobs onto registered runners matched by `tags:`. Always prefer **`kubernetes`** or **`docker` (ephemeral)** executors over shared stateful `shell` executors that leak build artifacts and credentials across repos. Container builds inside Docker/K8s avoid unsafe privileged `--privileged` `dind` sockets by pairing **Kaniko** or rootless **BuildKit**.
- **First-Class Protected Environments & Parent-Child Pipelines:** Setting `environment: { name: production }` exposes built-in deployment history, rollbacks, and protected-branch approval locks directly in GitLab, while `trigger: include:` generates dynamic child pipelines cleanly for monorepos based on changed paths.

| Feature | Legacy Approach | Modern Production Pattern | Payoff |
|---|---|---|---|
| **Scheduling** | Strict sequential `stages` barrier | **`needs:` DAG** (`needs: [svc-a-build]`) | Cuts monorepo CI wall time by 30–60% |
| **Trigger Logic** | `only:` / `except:` per job | Top-level **`workflow: rules:`** + job `rules:` | Zero duplicate branch/MR pipelines |
| **Container Builds** | Privileged `docker:dind` everywhere | **Kaniko** / rootless BuildKit on K8s Runner | Removes privileged root escape risk on cluster nodes |
| **Monorepo Scale** | One giant 1,500-line `.gitlab-ci.yml` | **Dynamic Parent-Child pipelines** (`changes:`) | Builds/deploys strictly modified services |

## 3. Worked Numerical / Trace Example

Calculate **critical-path CI wall-time reduction** comparing Stage barriers vs `needs:` DAG on a 2-service repo (`api` + `frontend`):
- Stage 1 (`build`): `build-api` (`4 min`), `build-fe` (`11 min`).
- Stage 2 (`test`): `test-api` (`3 min`), `test-fe` (`2 min`).
- Stage 3 (`deploy-staging`): `deploy-api` (`2 min`, depends on `test-api`), `deploy-fe` (`2 min`, depends on `test-fe`).

1. **Strict stage barriers:** `max(4, 11) + max(3, 2) + max(2, 2) = 11 + 3 + 2 = 16 min` minimum before `api` reaches staging (blocked 7 extra minutes waiting on `build-fe`!).
2. **With `needs:` DAG edges:** `api` critical path runs `build-api (4) -> test-api (3) -> deploy-api (2) = 9 min` concurrently alongside `build-fe (11) -> test-fe (2) -> deploy-fe (2) = 15 min` — `api` reaches staging **44% faster (`9 min` vs `16 min`)** with zero added runner cost!

## 4. Minimal Configuration Pattern

Clean `.gitlab-ci.yml` using `workflow: rules:` deduplication, `needs:` DAG shortcuts, `rules:`, `interruptible`, and JUnit artifacts:

```yaml
workflow:
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
    - if: $CI_COMMIT_TAG

default:
  interruptible: true   # Auto-cancel outdated MR pipelines when a new commit pushes

stages: [build, test, deploy]

build-api:
  stage: build
  image: gcr.io/kaniko-project/executor:debug
  script:
    - /kaniko/executor --context "$CI_PROJECT_DIR" --destination "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHORT_SHA"

unit-tests:
  stage: test
  image: python:3.12-slim
  needs: []             # Starts immediately without waiting for image build
  script:
    - pip install -r requirements-dev.txt && pytest --junitxml=report.xml
  artifacts:
    reports:
      junit: report.xml

deploy-staging:
  stage: deploy
  needs: [build-api, unit-tests]
  environment:
    name: staging
    url: https://staging.example.com
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
  script:
    - kubectl set image deployment/api api="$CI_REGISTRY_IMAGE:$CI_COMMIT_SHORT_SHA" -n staging

deploy-production:
  stage: deploy
  needs: [deploy-staging]
  environment:
    name: production
    url: https://app.example.com
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
      when: manual
  script:
    - kubectl set image deployment/api api="$CI_REGISTRY_IMAGE:$CI_COMMIT_SHORT_SHA" -n production
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Two pipelines spawned per commit** | Every push fires duplicate branch + MR runner pools | Mixed `merge_requests` + branch triggers without `workflow:` dedup | Define mutually exclusive top-level `workflow: rules:` |
| **`needs:` breaks artifact handoff** | Downstream job lacks expected build binary or dist folder | Job sets `needs: [other]` defaulting without upstream `artifacts: paths:` | Declare `artifacts: paths:` on producer and confirm `needs: [{job: build, artifacts: true}]` |
| **MR fails solely for one developer** | Works for peers, fails env lookup for external/junior author | **Protected CI/CD variables** only inject on protected branches/tags (`main`) | Verify branch protection scope & `CI_RUNNER_TAGS`; don't assume prod secrets exist on un-protected feature MRs |
| **Runner disk fills via leftover layers** | Runner node alerts `No space left on device` (`ENOSPC`) | Self-managed Docker runner retains unpruned layers/volumes | Schedule `docker system prune` / Kaniko cache TTL or auto-scale ephemeral K8s runners |

*What breaks first in practice:* **Protected CI variables returning empty string on feature/MR branches** — causing deploy/registry logins to fail silently until engineers recognize protected secrets are scoped intentionally away from untrusted branches.

## 6. Interview Angles

- **[Easy]** Why should modern `.gitlab-ci.yml` pipelines replace legacy `only:`/`except:` blocks with `workflow: rules:`?
  - *Answer:* `only:`/`except:` lack ordered condition evaluation, cannot mix file-change globs cleanly with variables, and frequently cause duplicate MR + branch pipelines on push. `workflow: rules:` evaluates sequentially top-to-bottom (`if`, `changes`, `exists`, `when`) at the pipeline creation gate, guaranteeing predictable single-pipeline dispatch.
- **[Medium]** Explain `needs:` DAG scheduling and its effect on artifacts and failure blast radius.
  - *Answer:* `needs:` links jobs directly across stage boundaries so ready pipelines start immediately once explicit upstream jobs succeed, shrinking critical-path build duration in multi-service repos. Note two caveats: `needs:` only downloads artifacts from listed dependencies (ignoring prior stage artifacts automatically), and complex tangled DAG graphs become harder to audit than clean stage boundaries unless organized cleanly into child pipelines.
- **[Hard]** Your platform runs self-managed Kubernetes GitLab Runners. A team asks for Docker socket access (`docker:dind` privileged) across shared multi-tenant cluster runners. Why push back, and what architecture do you offer instead?
  - *Answer:* Mounting `/var/run/docker.sock` or running privileged `docker:dind` containers gives any malicious or accidental build script root container-escape capability on the underlying Kubernetes worker node — compromising neighbor tenants' jobs and node IAM/secrets. Instead, offer rootless **Kaniko** or rootless **BuildKit** with remote registry layer caching (`--cache=true`), isolated inside dedicated non-privileged build namespaces with strict `NetworkPolicy` and ephemeral pod limits.
- **Cross-questions to expect:** How do dynamic Parent-Child pipelines solve 50-service monorepo scaling cleanly? How does GitLab OIDC (`id_tokens:`) eliminate static AWS credentials just like GitHub Actions?
- **Trap:** Forgetting that **Protected Variables** in GitLab are empty (`""`) on unprotected feature branches/MRs — leading teams to mistake security isolation for runner flakiness.

## 7. Takeaways & Connections

- Enforce top-level **`workflow: rules:`** + `interruptible: true` to stop duplicate runner waste cleanly.
- Use **`needs:` DAGs**, **`changes:` / dynamic child pipelines**, and rootless **Kaniko / BuildKit** on ephemeral Kubernetes runners rather than privileged `dind` hosts.
- **Deepen:** [Pipeline architecture & runners](notes/gitlab-pipeline-architecture.md) · [Interview Q&A](interview.md)
- **Next module:** [09 — ArgoCD and GitOps](../09_ArgoCD_and_GitOps/README.md)
