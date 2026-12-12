---
module: "System Design / Foundations"
topic: "OAuth 2.0 and JWT"
subtopic: "Sessions vs JWT, signing algorithms, refresh tokens, revocation, authorization code flow, PKCE, OIDC"
prerequisites: ["01-security.md"]
difficulty: "intermediate"
tags: ["oauth", "jwt", "oidc", "pkce", "authentication", "authorization", "tokens"]
status: "unread"
---

# OAuth 2.0 and JWT

```mermaid
sequenceDiagram
    participant U as "User (browser)"
    participant C as "Client app"
    participant A as "Authorization server"
    participant R as "Resource server (API)"
    U->>C: "Login with provider"
    C->>A: "Redirect (client_id, scope, code_challenge)"
    U->>A: "Authenticate and consent"
    A->>C: "Redirect with ?code=XYZ"
    C->>A: "POST /token (code, code_verifier or secret)"
    A->>C: "access_token, refresh_token, id_token"
    C->>R: "GET /resource (Bearer access_token)"
```

## 1. The Problem & Intuition

Every API must answer "who is calling, and what may they do?" The first answer, **server-side sessions**, works like a hotel keycard: the server stores `{sid: user, role}` in Redis and every request looks it up. In a distributed system that shared store is a single point of failure and a latency tax on every call; if Redis dies, everyone is logged out. The second answer is a **JWT**: a signed, self-contained passport that any service can verify locally with a public key, no lookup needed. But self-contained means hard to revoke, which is the central tradeoff of this lesson. The third problem is delegation: letting Spotify read your Google calendar without ever handing it your Google password. That is **OAuth 2.0**, and "Login with Google" is **OpenID Connect** layered on it. Remember the split: authentication (who you are) vs authorization (what you may do), covered in [security basics](01-security.md).

## 2. First-Principles Mechanics

### Sessions vs JWT

| | Session ID | JWT |
|---|---|---|
| State | Server-side store | In the token |
| Per-request cost | Store lookup | Local signature verify |
| Revocation | Instant (delete session) | Hard (stateless) |
| Fit | Monoliths, need immediate logout | Microservices, mobile, stateless APIs |

### JWT structure

`header.payload.signature`, each Base64URL-encoded. The header names the algorithm, the payload carries claims, and the signature covers `base64(header) + "." + base64(payload)`. The payload is **encoded, not encrypted**: anyone can read it, so never place secrets in it.

```json
{"alg": "RS256", "typ": "JWT"}
{"sub": "42", "email": "alice@example.com", "role": "admin",
 "iss": "https://auth.example.com", "aud": "orders-api",
 "iat": 1719995600, "exp": 1719999200, "jti": "c0ffee"}
```

Verification needs no network call: decode, verify the signature with the public key, check `exp`, `iss` and `aud`, then authorize. This is why JWTs suit microservices.

| Algorithm | Type | Notes |
|---|---|---|
| HS256 | Symmetric HMAC | One shared secret; any compromised service can forge tokens |
| RS256 | Asymmetric RSA | Auth server signs with private key; services hold only the public key |
| ES256 | Asymmetric ECDSA | Smaller tokens than RS256 |

Use RS256 or ES256 across services. Pin the accepted algorithm on the verifier; never trust the header's `alg` (the `alg: none` and RS256-to-HS256 confusion attacks).

### Access and refresh tokens

Short access tokens (5 to 15 minutes, JWT, held in memory) limit the blast radius of theft, while a long-lived opaque refresh token (7 to 30 days, HttpOnly cookie, stored server-side) obtains new access tokens so users are not forced to log in every 15 minutes. On a 401, the client posts the refresh token; the auth server checks the DB and issues a new access token.

### Revoking a JWT

1. **Short expiry and accept the gap.** Revoked tokens die within 5 to 15 minutes. Simple, not immediate.
2. **Blocklist.** Store revoked `jti` values in Redis with TTL equal to remaining token life; check on every request. Immediate, but reintroduces a per-request lookup.
3. **Short access plus revocable refresh.** Delete the refresh token in the DB on logout; no new access token can be minted. Used by most production systems.

### OAuth 2.0 delegation

Roles: **resource owner** (user), **client** (third-party app), **authorization server** (issues tokens), **resource server** (the API). The **Authorization Code flow** is the standard: the browser is redirected to the provider, the user authenticates and consents, and the provider redirects back with a short-lived `code`. The client then exchanges the code for tokens in a back-channel request. The two-step design exists because the front channel (URL) is visible to the browser and history, while the token exchange happens server-to-server with the client secret.

**PKCE** serves public clients (mobile, SPA) that cannot hold a secret: the app generates a random `code_verifier`, sends `code_challenge = SHA256(code_verifier)` in the authorization request, then sends the verifier in the token request; the server checks the hash matches, so an intercepted code is useless. Also pass and verify a `state` parameter against CSRF.

Which grant to use follows from who the client is. **Authorization Code** suits server-side web apps; **Authorization Code + PKCE** suits mobile and SPAs; **Client Credentials** suits machine-to-machine calls with no user; the **Implicit** grant is deprecated because it returns tokens in the URL, so use PKCE instead. Access tokens carry **scopes** (for example `read:email`, `write:posts`) that bound what a third party may do. An HS256 token is signed as `HMACSHA256(base64(header) + "." + base64(payload), secret)`, so every verifier must hold the same secret and any verifier could also forge tokens. That is why multi-service setups prefer asymmetric RS256 or ES256: the issuer keeps the private key and publishes the public keys as a JWKS, with a `kid` header selecting the key so rotation never breaks in-flight tokens.

Three hardening rules are worth stating in an interview. The authorization code must be single-use and short-lived (about 60 seconds), and the redirect URI must match a registered value exactly, not by prefix. Resource servers that cannot validate JWTs locally can call the issuer's introspection endpoint (RFC 7662) on opaque tokens, trading a network hop for instant revocation. Where stolen bearer tokens are a concern, sender-constrained tokens (mTLS-bound or DPoP) tie the token to a client key so a leaked token alone is useless.

| | OAuth 2.0 | OpenID Connect |
|---|---|---|
| Purpose | Authorization (access to resources) | Authentication (identity) |
| Token | Access token (opaque or JWT) | Adds an ID token (always a JWT) |
| Example | "Let Spotify read my playlists" | "Log me in with Google" |

### Storage and validation practices

| Practice | Why |
|---|---|
| Access token in memory, not localStorage | XSS can read localStorage |
| Refresh token in HttpOnly, Secure, SameSite cookie | Not readable by JS |
| HTTPS only | Prevents interception |
| Short expiry, `jti` claim | Limits damage, enables blocklisting |
| Validate `exp`, `iss`, `aud`, signature | Blocks forged, expired and cross-service tokens |

## 3. Worked Numerical / Trace Example

**Revocation window arithmetic.** Access token TTL 15 min. A token is stolen at minute 3 of its life and the user logs out at minute 4. With strategy 1 or 3 the attacker still holds valid access for the remaining 11 minutes. With a blocklist, the window is about zero, at the cost of one Redis lookup per request: at 20,000 requests/s that is 20,000 Redis reads/s. The blocklist stays small: entries live only until token expiry, so with 50 revocations/s and a 15 min TTL there are at most 50 x 900 = 45,000 entries, a few MB.

**Session store vs JWT load.** 20,000 req/s with sessions means 20,000 store reads/s on the critical path. With JWTs the same traffic needs 0 central reads; each verification costs roughly tens of microseconds of CPU for RS256 verification.

**Trace: refresh flow.**

1. t=0: login, receive access token (exp t+900 s) and refresh token (30 days).
2. t=901 s: API returns 401 (expired).
3. Client posts refresh token; server finds it in DB, valid, issues new access token (exp t+1801 s). With refresh rotation, the old refresh token is replaced and reuse of the old one signals theft and revokes the whole family.

## 4. Minimal Code / Config / Execution Pattern

```python
import time

REVOKED = {}  # jti -> expiry timestamp (use Redis SETEX in production)

def verify_claims(claims: dict, audience: str, issuer: str) -> dict:
    now = int(time.time())
    if claims["exp"] <= now:
        raise PermissionError("expired")
    if claims["iss"] != issuer or claims["aud"] != audience:
        raise PermissionError("wrong issuer or audience")
    if REVOKED.get(claims["jti"], 0) > now:
        raise PermissionError("revoked")
    return claims

def revoke(claims: dict) -> None:
    REVOKED[claims["jti"]] = claims["exp"]
```

PKCE verifier and challenge:

```python
import base64, hashlib, secrets

def make_pkce():
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, challenge
```

Token request (authorization code):

```bash
curl -X POST https://auth.example.com/token \
  -d grant_type=authorization_code -d code=XYZ \
  -d redirect_uri=https://app.example.com/cb \
  -d client_id=APP -d code_verifier=VERIFIER
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Stolen token still works after logout | Attacker access until `exp` | Stateless JWT | Short TTL, revoke refresh token, jti blocklist |
| Forged tokens | Attacker mints admin tokens | HS256 secret leaked, or `alg: none` accepted | RS256/ES256, pin algorithm server-side |
| Token theft via XSS | Account takeover | Token in localStorage | Memory for access, HttpOnly cookie for refresh, CSP |
| Cross-service reuse | Token for service A accepted by B | `aud` not validated | Validate `aud` and `iss` everywhere |
| Authorization code interception | Attacker redeems code | Public client without PKCE | Enforce PKCE, exact redirect URI match, `state` |
| Oversized tokens | Headers rejected, bandwidth waste | Too many claims | Keep claims minimal; reference data by id |
| Refresh token theft | Persistent access | Long-lived bearer secret | Rotation with reuse detection, bind to device |

**What breaks first in practice** is revocation: teams adopt JWTs for statelessness, then discover they need immediate logout and ban, and bolt on a blocklist, ending up with a lookup per request anyway. Plan the revocation story up front.

## 6. Interview Angles

**[Easy] JWT vs sessions for a microservices architecture?**
JWT. Sessions force every service to query one shared store (coupling and a single point of failure); a JWT is verified locally with a public key. Sessions remain right for monoliths or when instant revocation matters most.

**Cross-questions to expect:** Is the JWT payload encrypted? (No, only signed.) What algorithm? (RS256 or ES256.)

**Trap:** Storing sensitive data in the payload because it "looks encoded".

**[Medium] How does "Login with Google" work, and how do you log a user out immediately with JWTs?**
OIDC on OAuth 2.0 Authorization Code flow: redirect to Google, user consents, your server exchanges the code for access and ID tokens (back channel, PKCE for public clients), and the ID token JWT gives identity. For immediate logout: a Redis `jti` blocklist (instant, adds statefulness) or very short access tokens plus deleting the refresh token in the DB (most common).

**Cross-questions to expect:** Why a code instead of a token directly? (Keep tokens off the front channel.) What does `state` do? (CSRF defense.)

**Trap:** Saying OAuth 2.0 authenticates the user; OIDC adds that.

**[Hard] Design token handling for a multi-service platform with web, mobile and third-party clients.**
Central authorization server issuing RS256 JWT access tokens (10 min, `aud` per API, minimal claims) and rotating opaque refresh tokens stored server-side with reuse detection. Web SPA and mobile use Authorization Code with PKCE; confidential backends use the secret; services fetch public keys from a JWKS endpoint and cache them with `kid`-based rotation. Add a small `jti` blocklist for emergency bans, scopes for third-party limited access, and service-to-service auth via client credentials or mTLS.

**Cross-questions to expect:** How do you rotate signing keys without downtime? (Publish new key in JWKS first, sign with it later, retire old after max TTL.) How do you handle a stolen refresh token? (Rotation reuse detection revokes the family.)

**Trap:** Using the implicit flow or long-lived access tokens "for simplicity".

## 7. Takeaways & Connections

- Sessions give instant revocation; JWTs give stateless scale; choose knowingly.
- Short access token plus revocable refresh token is the pragmatic default.
- Always validate signature, `exp`, `iss`, `aud`; pin the algorithm; prefer RS256/ES256.
- Authorization Code plus PKCE for browsers and mobile; OIDC when you need identity.
- Back to [security fundamentals](01-security.md). Related: [Design a payment system](../../05-hld-problems/03-hard/payment-system.md), [Rate limiter](../../05-hld-problems/01-easy/rate-limiter.md), [Retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).
