---
module: "System Design / Foundations"
topic: "Security in Distributed Systems"
subtopic: "TLS, mTLS, envelope encryption, secrets management, RBAC vs ABAC, OWASP, defense in depth"
prerequisites: ["../01-system-design-basics/01-fundamentals.md"]
difficulty: "intermediate"
tags: ["security", "tls", "mtls", "kms", "secrets", "rbac", "abac", "owasp"]
status: "unread"
---

# Security in Distributed Systems

```mermaid
flowchart TD
    I["Internet"] --> W["WAF (OWASP, DDoS)"]
    W --> G["API gateway (AuthN, rate limit)"]
    G --> M["Service mesh (mTLS east-west)"]
    M --> A["Application AuthZ (RBAC / ABAC)"]
    A --> D["Encrypted DB (AES-256 at rest)"]
    D --> K["Secrets and keys in Vault / KMS"]
```

## 1. The Problem & Intuition

Classic security assumed a hard perimeter: a firewall outside, a trusted network inside. In a microservice system that model collapses. Hundreds of services call each other over a shared network; one compromised pod, one leaked `.env` file, or one stolen disk snapshot and the attacker walks laterally through everything. The design response is **defense in depth**: assume any single layer will be breached, so encrypt data in transit and at rest, authenticate every service-to-service call, keep secrets out of code and repos, and enforce authorization on every request. Each layer below answers the question "what if the layer above failed?" (Token mechanics are in the [OAuth and JWT lesson](02-oauth-jwt.md).)

Two questions must never be conflated: **authentication (AuthN)** asks who you are (password plus MFA, JWT, mTLS certificate); **authorization (AuthZ)** asks what you may do (RBAC, ABAC, IAM policy, OPA). AuthN happens first, typically at the gateway; AuthZ happens per request in service logic.

## 2. First-Principles Mechanics

### TLS (encryption in transit)

The handshake uses slow public-key crypto only to agree on a fast symmetric session key, then bulk data flows under AES-256-GCM (confidentiality plus integrity).

```text
Client                                   Server
  | ClientHello (TLS version, ciphers) --->|
  |<-- ServerHello + Certificate (pubkey) -|
  | verify cert chain against trusted CA   |
  | key exchange (derive shared secret) -->|
  | both derive symmetric session key      |
  |<====== AES-256-GCM encrypted data =====|
```

A server certificate is signed by an intermediate CA, itself signed by a root CA pre-installed in the OS or browser, so clients verify the chain without trusting every leaf. Let's Encrypt issues free certificates through ACME with 90-day lifetimes, so renewal must be automated (certbot, cert-manager on Kubernetes). TLS is usually terminated at the gateway or load balancer; plain HTTP behind it is a weakness, re-encrypting to backends is better, and mTLS inside is best.

### mTLS and zero trust

Standard TLS authenticates only the server. In **mTLS** both sides present certificates signed by an internal CA and verify each other before any byte flows. This implements zero trust: no implicit trust from network location, so a compromised service cannot call peers without a valid identity. In practice a service mesh (Istio, Linkerd) sidecar issues and rotates certificates; the application is unaware. Identities follow SPIFFE (workload identity standard), and Istio rotates certificates every 24 hours by default; manual rotation across thousands of pods is infeasible.

```yaml
apiVersion: security.istio.io/v1beta1
kind: PeerAuthentication
metadata:
  name: default
  namespace: production
spec:
  mtls:
    mode: STRICT   # reject any non-mTLS traffic
```

### Encryption at rest and envelope encryption

Encrypted disks make stolen volumes and misconfigured buckets unreadable. Support is broad: RDS (AES-256 chosen at creation), S3 (SSE-S3, SSE-KMS, SSE-C), PostgreSQL via OS-level dm-crypt/LUKS, Kafka via disk encryption plus application-level payload encryption. The key problem: the key cannot sit on the same disk. **Envelope encryption** uses two levels: a per-object **Data Encryption Key (DEK)** encrypts the data and is stored next to it, encrypted; a **Key Encryption Key (KEK)** lives in KMS hardware, never leaves it, and encrypts DEKs. Rotating the KEK re-wraps tiny DEKs rather than re-encrypting terabytes, and a leaked DEK exposes one object only. Tools: AWS KMS, Google Cloud KMS, Azure Key Vault, HashiCorp Vault.

### Secrets management

| Anti-pattern | Risk |
|---|---|
| Secret in git | Every clone exposes it; history is permanent |
| Plain env vars / files on disk | Visible to all processes, logged by accident |
| Hardcoded in source | Gets committed, audited, painful to rotate |
| Config files | End up in S3, backups, CI artifacts |

Vault issues **dynamic secrets**: the app asks for Postgres credentials, Vault creates a temporary DB user valid for one hour that expires automatically, with leases and renewal, a full audit log, and encryption-as-a-service so callers never see keys. In Kubernetes, Secrets are only base64 in etcd, so enable etcd encryption at rest and sync from a real secret store with the External Secrets Operator.

```yaml
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: db-credentials
spec:
  secretStoreRef:
    name: aws-secrets-manager
    kind: SecretStore
  target:
    name: db-credentials
  data:
    - secretKey: password
      remoteRef:
        key: prod/postgres/credentials
        property: password
```

### Password storage

The first design rule is that a password is never stored, only a verifier. On registration you compute `hash(password + salt)` and store the hash and salt; on login you recompute with the stored salt and compare. The **salt** is a per-user random value that defeats precomputed rainbow tables and makes identical passwords hash differently. A **pepper** is an additional secret kept outside the database (in KMS or application config), so a stolen DB dump alone is not enough to crack hashes. The **work factor** (iterations or memory cost) deliberately makes each guess slow, so a leaked table is expensive to brute-force.

| Algorithm | Verdict | Why |
|---|---|---|
| Argon2 (id) | Best | Winner of the Password Hashing Competition; tunable time and memory |
| bcrypt | Great | Built-in salt, configurable cost factor, 72-byte input limit |
| scrypt | Good | Memory-hard, resists GPU/ASIC cracking |
| PBKDF2 | Acceptable | Standards-friendly (Django default), CPU-only so weaker against GPUs; use hundreds of thousands of iterations |
| SHA-256 (plain) | Bad | Designed to be fast, so billions of guesses per second on a GPU |
| MD5 | Never | Broken and fast |

### Access control: RBAC vs ABAC

| | RBAC | ABAC |
|---|---|---|
| Model | User to role to permissions | Policy over user, resource and environment attributes |
| Strength | Simple, fast, auditable | Fine-grained, contextual |
| Weakness | Role explosion (admin-for-region-X) | Harder to reason about and test |
| Used by | Kubernetes, AWS IAM, most apps | OPA, Cedar, AWS Verified Permissions |

An ABAC rule: allow if `user.department == resource.department` and `user.clearance >= resource.classification` and the request is within business hours.

### OWASP Top 10 design-level defenses

| Attack | Mitigation |
|---|---|
| Injection (SQL, command) | Parameterized queries or ORM, least-privilege DB role |
| Broken authentication | Short-lived tokens, MFA, rate-limit logins |
| Sensitive data exposure | AES-256 at rest, TLS in transit, no PII in logs |
| Broken access control | AuthZ on every endpoint, deny by default, server-side checks |
| Security misconfiguration | No debug endpoints or default credentials in prod, least-privilege IAM |
| XSS | Content-Security-Policy, output escaping |
| Insecure deserialization | Never deserialize untrusted data into objects; schema validation |
| Vulnerable components | SCA (Snyk, Dependabot), pinned versions |
| Insufficient logging | Log auth events and denials, structured logs with trace IDs, alert on anomalies |
| SSRF | Allowlist outbound URLs; block metadata endpoint 169.254.169.254 |

Two additions make the table operational. **Threat modeling** (STRIDE: spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege) is the step before the table: draw the data-flow diagram, mark each trust boundary, and ask which STRIDE category applies to each crossing. **CSRF** matters whenever auth rides in cookies: set `SameSite=Lax` or `Strict`, mark cookies `HttpOnly` and `Secure`, and require an anti-CSRF token on state-changing requests; bearer tokens in an `Authorization` header are not sent automatically, so they are not CSRF-prone. For **DDoS** and abuse, absorb volumetric floods at the CDN or anycast edge, filter application attacks with a WAF, and apply per-key rate limits (see [rate limiting](../../02-building-blocks/02-performance/02-rate-limiting.md)) so one tenant cannot starve others. On TLS, prefer 1.3: it needs one round trip, removes legacy ciphers, and makes forward secrecy mandatory through ephemeral key exchange.

For an API specifically, the same ideas become a checklist: HTTPS everywhere, OAuth 2.0 or JWT for user auth and API keys for service-to-service calls, rate limiting and request size limits on every endpoint, validation and sanitization of all input, a restrictive CORS policy, no sensitive data in URLs (they land in logs and referrers), security headers (CSP, X-Frame-Options), access logging with monitoring, and patched dependencies.

## 3. Worked Numerical / Trace Example

**Envelope encryption of one object, step by step.**

1. Generate a random 256-bit DEK.
2. Encrypt the 5 GB object with the DEK (AES-256-GCM); store ciphertext.
3. Call KMS `Encrypt(DEK)`; get a roughly 200-byte wrapped DEK; store it beside the ciphertext.
4. Read: fetch both, call KMS `Decrypt(wrapped_DEK)`, decrypt locally.

**Rotation cost.** A bucket holds 10 million objects of 5 GB average, about 50 PB. Re-encrypting data under a new key means moving 50 PB. Rotating the KEK instead re-wraps 10 million DEKs of about 200 bytes, about 2 GB of metadata and 10 million KMS calls. At a 5,000 calls/s KMS quota that is 2,000 s, about 33 minutes, versus months of bandwidth.

**Cost of a password guess.** A GPU can compute on the order of 10^10 plain SHA-256 hashes per second, so an 8-character lowercase password space of about 2 x 10^11 falls in seconds. With bcrypt at cost 12 (roughly 250 ms per hash on one core and far slower to parallelize on GPU) the attacker is limited to thousands of guesses per second per device, which turns seconds into years. The defender pays about 250 ms once per login, an acceptable price.

**Dynamic secret lifetime.** A leaked Vault-issued database credential with a 1-hour lease is useful to an attacker for at most 60 minutes, while a leaked static password is useful until someone notices and rotates it, often months.

## 4. Minimal Code / Config / Execution Pattern

Parameterized query, the single most important injection defense:

```python
import sqlite3

def get_user(conn: sqlite3.Connection, user_id: int):
    cur = conn.execute("SELECT id, email FROM users WHERE id = ?", (user_id,))
    return cur.fetchone()

# Never: conn.execute(f"SELECT * FROM users WHERE id = {user_id}")
```

Envelope encryption pattern (KMS call abstracted):

```python
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def encrypt(plaintext: bytes, kms_wrap) -> dict:
    dek = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    ct = AESGCM(dek).encrypt(nonce, plaintext, None)
    return {"ct": ct, "nonce": nonce, "wrapped_dek": kms_wrap(dek)}

def decrypt(blob: dict, kms_unwrap) -> bytes:
    dek = kms_unwrap(blob["wrapped_dek"])
    return AESGCM(dek).decrypt(blob["nonce"], blob["ct"], None)
```

Inspect a certificate chain:

```bash
openssl s_client -connect api.example.com:443 -showcerts </dev/null
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Expired certificate | Sudden outage, TLS handshake errors | Manual renewal forgotten | cert-manager, short-lived auto-rotated certs, expiry alerts |
| Lateral movement | One pod breach reaches the whole cluster | Implicit internal trust, plaintext east-west | mTLS STRICT, network policies, least privilege |
| Leaked secret | Credentials found in git history or CI logs | Static secrets in repo or config | Vault dynamic secrets, secret scanning, rotate immediately |
| Unencrypted Kubernetes Secrets | etcd backup exposes passwords | base64 is not encryption | etcd encryption at rest, External Secrets |
| Role explosion | Hundreds of unmaintainable roles | RBAC for fine-grained rules | ABAC or policy engine (OPA, Cedar) |
| Fast password hash | Mass account takeover after a DB leak | SHA-256 or MD5, no salt, low work factor | Argon2id or bcrypt with per-user salt, raise cost over time, rehash on login |
| KMS dependency outage | Cannot decrypt anything | KMS call on hot path | Cache unwrapped DEKs briefly, multi-region keys |
| SSRF to metadata service | Cloud credentials stolen | Server fetches user-supplied URLs | URL allowlist, IMDSv2, block link-local ranges |

**What breaks first in practice** is certificate expiry, followed by leaked static secrets. Both are operational failures, not cryptographic ones, which is why automation (cert-manager, dynamic secrets) matters more than algorithm choice.

## 6. Interview Angles

**[Easy] Encryption in transit vs at rest: when do you need each?**
In transit (TLS, mTLS internally) stops eavesdropping on the network; at rest (AES-256 on DB, S3, Kafka disks) makes stolen disks or leaked dumps unreadable. They protect different threats, so you need both.

**Cross-questions to expect:** Who holds the key for at-rest encryption? (KMS.) Does TLS protect against a compromised endpoint? (No.)

**Trap:** Saying TLS at the load balancer is enough while internal traffic is plain HTTP.

**[Medium] How do you manage database credentials in production Kubernetes?**
Never in code or plaintext config. Use Vault or a cloud secret manager with dynamic short-lived credentials, sync into Kubernetes Secrets with External Secrets Operator, mount as files, and enable etcd encryption at rest. Rotate automatically and audit access.

**Cross-questions to expect:** What if Vault is down? (Leases and caching, HA Vault.) Env vars vs mounted files? (Files avoid leaking via process listings and crash dumps.)

**Trap:** Believing base64-encoded Kubernetes Secrets are encrypted.

**[Hard] Explain envelope encryption, mTLS rollout in a mesh, and how you would prevent lateral movement after a pod compromise.**
Envelope: a per-object DEK encrypts data, a KMS-held KEK wraps the DEK, so rotation re-wraps small keys and a DEK leak is scoped to one object. For lateral movement: mesh-issued SPIFFE identities with mTLS STRICT, AuthorizationPolicies allowing only specific caller to callee pairs, Kubernetes NetworkPolicies, least-privilege service accounts, short-lived dynamic secrets, and audit logging. Roll out mTLS with PERMISSIVE mode first, then flip to STRICT once metrics show all traffic is mutual.

**Cross-questions to expect:** How do you rotate a compromised KEK? (Create a new key version, re-wrap DEKs lazily.) How do you authorize beyond identity? (OPA/ABAC policies.)

**Trap:** Treating mTLS as authorization; it proves identity, but policy must still limit what each identity may call.

## 7. Takeaways & Connections

- Layer controls so no single breach exposes data: WAF, gateway AuthN, mTLS, app AuthZ, encrypted storage, managed secrets.
- Automate certificate and secret rotation; operational lapses cause most real incidents.
- Envelope encryption makes key rotation cheap; dynamic secrets shrink the blast radius of leaks.
- Use RBAC until role explosion, then ABAC or a policy engine.
- Next: [OAuth 2.0 and JWT](02-oauth-jwt.md). Related: [Design a payment system](../../05-hld-problems/03-hard/payment-system.md), [Retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).
