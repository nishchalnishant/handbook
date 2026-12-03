---
module: "DevOps"
topic: "DevSecOps and Security Engineering"
subtopic: "Module overview"
prerequisites: ["../13_AWS/README.md"]
difficulty: "advanced"
tags: [devsecops, sast, dast, vault, supply-chain, slsa, secrets, sbom, container-scanning]
status: "unread"
---

# DevSecOps and Security Engineering

DevSecOps replaces last-minute manual security sign-offs with continuous, machine-enforced gates embedded directly across Git commit, build, artifact signing, admission control, and runtime syscall monitoring. Rather than merely scanning source code for bugs, modern pipelines verify cryptographic **build provenance (SLSA)**, generate **SBOMs**, replace static DB passwords with **dynamic short-TTL Vault leases**, and block unsigned images right at Kubernetes admission.

```mermaid
flowchart LR
    A["git commit"] -->|"pre-commit hook"| B["Secrets Check (gitleaks)"]
    B --> C["CI: SAST (Semgrep) + SCA/SBOM (Trivy / Syft)"]
    C --> D["Build Minimal Image"]
    D --> E["Image CVE Gate + Keyless Sign & Attest (Cosign / SLSA)"]
    E -->|"Kyverno / OPA Admission Verify"| F["Deploy to Cluster"]
    F --> G["DAST (ZAP) + Runtime eBPF Alerts (Falco)"]
```

## 1. The Problem & Intuition

Supply-chain compromises (`SolarWinds`, `Codecov`, `xz-utils`) proved attackers no longer need to exploit public web firewalls when they can poison a CI runner, hijack a transitive npm/PyPI library, or swap an unsigned container tag after tests pass! Meanwhile, static database credentials stored in `.env` files or CI secrets sit shared indefinitely across environments with zero audit trail. Shifting security left means **failing unsafe artifacts automatically before production** *and* binding every deployment to verifiable cryptographic identity.

## 2. First-Principles Mechanics

- **Multi-Stage Scanning (`Secrets -> SAST -> SCA -> Container -> DAST -> Runtime`):**
  - **Pre-commit / Push (`gitleaks`):** Stops API keys from entering Git DAGs (note: once pushed, rotation is mandatory — deletion commits alone don't scrub history).
  - **SAST (`Semgrep`, `CodeQL`):** Inspects source ASTs without running code (catches SQLi, unsafe deserialization, SSRF early; tunes rules to curb false positives).
  - **SCA & SBOM (`Trivy`, `Grype`, `Syft`):** Inventories direct *and* transitive packages (`CycloneDX`/`SPDX` SBOM) so when zero-days like `Log4Shell` drop, you query every affected container inventory in seconds instead of rebuilding guesses.
  - **DAST (`OWASP ZAP`):** Probes running staging endpoints dynamically for misconfigured CORS, auth bypasses, and headers missed statically.
  - **Runtime Detection (`Falco` via eBPF):** Watches kernel syscalls (`unexpected shell inside nginx container`, `cat /etc/shadow`) in real time.
- **Dynamic Secrets vs. Static Vaults (`HashiCorp Vault`):** Static passwords share blast radius indefinitely. Vault authenticates pods via native K8s ServiceAccount JWT (`Kubernetes Auth Method` or cloud IAM), minting **unique per-pod dynamic PostgreSQL/AWS credentials with a 1-hour lease** automatically revoked upon expiry (`zero shared DB password`).
- **Supply Chain Integrity (`SLSA` + `Sigstore Cosign` + `Admission Policy`):** Signing an image digest (`@sha256:...`) via Cosign keyless OIDC + attaching an immutable **SLSA provenance attestation** proves *what exact Git SHA and isolated CI builder* produced the bytes — verified cleanly by **Kyverno** / **OPA Gatekeeper** before any Pod starts in production!

| Layer | Security Question Answered | Representative Tooling | Enforcement Gate |
|---|---|---|---|
| **Code & Deps** | Are patterns or pinned dependencies vulnerable? | `gitleaks`, `Semgrep`/`CodeQL`, `Trivy fs` | Block PR merge on `HIGH/CRITICAL` fixable CVEs or secrets |
| **Artifacts** | Who built this container, from which SHA, and what's inside? | `Syft` (SBOM), `Cosign` + **SLSA Provenance** | **Kyverno** `verifyImages` blocks unsigned / `:latest` images |
| **Secrets** | Can compromised pods steal permanent credentials? | **HashiCorp Vault Dynamic Secrets** + External Secrets | Short TTL leases (`1h`) auto-revoked per pod |
| **Runtime** | Is a running pod executing suspicious syscalls? | **Falco** (eBPF) + read-only rootfs + seccomp | Alert SIEM / auto-quarantine pod |

## 3. Worked Numerical / Trace Example

Trace a **Log4Shell-style zero-day (`CVE-XXXX`) incident response** & **Cosign admission trace** across a 120-microservice fleet:
1. **Without SBOM + Digest Pinning:** Engineering triggers emergency manual CI greps across 120 repos, taking **4–6 days** to discover which running pods embed transitive library `v2.14.1` (some old releases were even rebuilt off `:latest` tags with lost build history!).
2. **With SLSA + CycloneDX SBOMs stored per `@sha256` digest:** Running one central SBOM query (`trivy` / Dependency-Track against OCI registry attestations) returns the exact **7 affected image digests** across 3 clusters in **< 15 seconds**.
3. **Admission Prevention Trace:** An attacker steals registry push creds and overwrites `app:v1.2.3` tag with a backdoored layer (`new sha256:999...`). When Kubernetes pulls `app:v1.2.3`, **Kyverno** resolves the tag to `sha256:999...`, checks Rekor transparency log + Cosign certificate (`oidc: https://token.actions.githubusercontent.com`, `repo: acme/app`), detects **zero matching provenance signature** for `sha256:999...`, and **rejects Pod creation before pulling a single byte**!

## 4. Minimal Configuration Pattern

CI Security Pipeline (`Trivy` image gate + `Cosign` keyless OIDC signing) paired with **Kyverno admission policy** rejecting unsigned images:

```yaml
# .github/workflows/sec.yml snippet (inside OIDC-enabled build job)
      - name: Generate SBOM and fail on fixable Critical CVEs
        uses: aquasecurity/trivy-action@0.28.0
        with:
          image-ref: "${{ env.REGISTRY }}/api@${{ steps.build.outputs.digest }}"
          format: "table"
          severity: "CRITICAL"
          ignore-unfixed: true
          exit-code: "1"

      - name: Sign immutable image digest via Sigstore Cosign (OIDC keyless)
        run: cosign sign --yes "${{ env.REGISTRY }}/api@${{ steps.build.outputs.digest }}"
```

Kubernetes **Kyverno** admission gate enforcing signed images from your verified GitHub Actions builder:

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: verify-signed-prod-images
spec:
  validationFailureAction: Enforce
  rules:
    - name: check-cosign-signature
      match:
        any:
          - resources:
              kinds: ["Pod"]
              namespaces: ["production"]
      verifyImages:
        - imageReferences: ["registry.company.com/*"]
          attestors:
            - entries:
                - keyless:
                    subject: "https://github.com/acme/*"
                    issuer: "https://token.actions.githubusercontent.com"
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Alert fatigue / devs bypass Trivy CI** | Every PR fails on unpatchable OS distro CVEs (`will_not_fix`) | CI ran `--exit-code 1` on all CVEs instead of fixable or `CRITICAL/HIGH` | Set `--ignore-unfixed` + distroless base images + versioned VEX/`.trivyignore` expiry reviews |
| **Leaked secret kept in Git history** | Deleted password works weeks later for external attacker | Committing a removal file never alters historical commit blobs | **Rotate credential immediately**, then purge via `git filter-repo` & block via `gitleaks` |
| **Vault token / lease expires mid-long-job** | Batch worker crashes `permission denied` after 1h | Client cached Vault secret without lease renewal/reload | Use **Vault Agent Injector** / ESO short reload intervals + handle reconnect cleanly |
| **Policy breaks critical system components** | Kyverno blocks `kube-system` or emergency hotfix pods | `ClusterPolicy` omitted exclusion on system namespaces / break-glass policy | Exclude `kube-system` cleanly + document audited emergency break-glass procedure |

*What breaks first in practice:* Turning on strict CVE blocking (`exit-code: 1`) across bloated Debian/Ubuntu base images without `--ignore-unfixed` or minimal **distroless** bases — stalling all developer merges over hundreds of unpatchable noise CVEs until teams force security checks off completely!

## 6. Interview Angles

- **[Easy]** Contrast SAST, SCA, and DAST, and place each at the right pipeline stage.
  - *Answer:* **SAST** analyzes unexecuted application source code for insecure patterns (`Semgrep`, `CodeQL` at PR time). **SCA** checks third-party dependencies/OS libraries in lockfiles & images against CVE databases (`Trivy`, `Snyk` at build). **DAST** attacks a running staging deployment externally over HTTP (`OWASP ZAP`) to catch runtime auth, TLS, and routing flaws.
- **[Medium]** How do **HashiCorp Vault Dynamic Secrets** protect databases dramatically better than Kubernetes Secrets synced once from Vault?
  - *Answer:* Synced static passwords still sit identical across all pods indefinitely until human rotation. With Vault's database secrets engine, Vault generates a dedicated short-lived DB role (`v-k8s-orders-a81f` with TTL `1h`) on demand for each pod instance, tracks issuance in audit logs, and drops the DB user automatically on lease expiry — shrinking breach blast radius to one pod for one hour cleanly.
- **[Hard]** Walk through implementing **SLSA Level 2–3** image integrity end-to-end from code push to Kubernetes admission without storing long-lived signing keys in CI.
  - *Answer:* Enforce protected `main` branches + two-person review in Git. Inside GitHub Actions (isolated hosted runner), run `slsa-framework/slsa-github-generator` / `cosign sign` using ephemeral **OIDC keyless signing** (`Fulcio` issues short-lived cert bound to the Git SHA & builder identity, logged publicly/privately in **Rekor** transparency log alongside an in-toto **SLSA Provenance** attestation pushed to the OCI registry by immutable `@sha256` digest — never mutable `:latest`!). Finally, deploy **Kyverno** / **OPA Gatekeeper** (`Connaisseur`/`Ratify`) as a Kubernetes `ValidatingWebhookConfiguration` requiring valid Cosign signatures + matching `repository/workflow` issuer claims before any Pod schedules in production namespaces.
- **Cross-questions to expect:** Why does digest pinning (`@sha256:...`) pair critically with Cosign verification? How does an **SBOM** speed up incident triage during a zero-day announcement?
- **Trap:** Signing a mutable tag (`cosign sign app:prod`) cleanly while Kubernetes pulls `:prod` days later — without resolving and enforcing immutable **digests (`@sha256:...`)** at admission, signature checks suffer Time-of-Check to Time-of-Use (**TOCTOU**) swaps!

## 7. Takeaways & Connections

- Cut CVE noise cleanly before enforcing CI gates by building onto **`distroless` minimal bases** + filtering `--ignore-unfixed` with documented `.trivyignore` expiries.
- Anchor supply chain trust on **OIDC keyless Cosign signatures + SLSA provenance + immutable `@sha256` admission enforcement**, paired with **Vault dynamic leases** for database access.
- **Deepen:** [SAST/DAST scanning](notes/sast-dast-scanning.md) · [Vault & secret management](notes/secret-management-vault.md) · [Supply chain security & SLSA](notes/supply-chain-security-and-slsa.md) · [Interview Q&A](interview.md)
- **Next module:** [15 — Observability and SRE](../15_Observability_and_SRE/README.md)
