# Security

Finding ID prefix: `SEC`

## Standards baseline (verified August 2026)

**OWASP Top 10:2025** — announced November 2025, final January 2026, 8th edition. This replaced the 2021 list; auditing against 2021 categories dates the report immediately. Two categories are new and one was absorbed:

| ID | Category | Note vs 2021 |
|----|----------|--------------|
| A01 | Broken Access Control | Still #1. **SSRF folded into this category.** 40 CWEs |
| A02 | Security Misconfiguration | Rose from #5 → #2 |
| A03 | **Software Supply Chain Failures** | New; expands "Vulnerable and Outdated Components" to build systems and distribution. Highest average exploit/impact scores |
| A04 | Cryptographic Failures | Fell #2 → #4 |
| A05 | Injection | Fell #3 → #5. Includes XSS |
| A06 | Insecure Design | Fell #4 → #6 |
| A07 | Authentication Failures | Renamed from "Identification and Authentication Failures" |
| A08 | Software or Data Integrity Failures | Unchanged at #8 |
| A09 | Security Logging & Alerting Failures | Renamed — **alerting**, not just monitoring |
| A10 | **Mishandling of Exceptional Conditions** | New; 24 CWEs on improper error handling, logic errors, failing open |

**OWASP ASVS 5.0.0** — released May 2025 at Global AppSec EU, first major revision in six years, 14 chapters, verification levels L1/L2/L3. Use it for requirement-level detail the Top 10 doesn't reach. Cite as `ASVS 5.0 §<chapter>.<section>.<requirement>`. Pick a level and state it: L1 for low-assurance apps, L2 for most applications handling personal or financial data, L3 for high-value systems.

**OWASP API Security Top 10** — the 2023 edition is still the current published version; no 2026 release. API1 BOLA and API5 BFLA remain the most exploited patterns, and Top 10:2025 A01 now explicitly covers both.

**AI/LLM components:** ASVS 5.0 deliberately excludes AI requirements. If the codebase calls an LLM, audit against the OWASP Top 10 for LLM Applications instead — prompt injection, insecure output handling, excessive agency — and note that AISVS is still early-stage.

**CWE Top 25 (2025 edition, December 2025)** — MITRE/CISA's ranking of weakness *classes*, drawn from 39,080 CVEs. Use it to cite findings precisely: `CWE-89` is more tool-mappable than "injection". XSS (CWE-79) is #1, SQL injection (CWE-89) #2, CSRF (CWE-352) #3; improper access control (CWE-284), authorization bypass through user-controlled key (CWE-639), and unbounded resource allocation (CWE-770) are newly listed, and missing authorization (CWE-862), missing authentication (CWE-306), and NULL dereference (CWE-476) rose sharply. Pair the CWE with the OWASP category in each finding.

**Authentication requirements** are covered in depth in `engineering-standards.md` §8 (NIST SP 800-63B Rev 4, finalized July 2025). Read it before auditing A07 — Rev 4 prohibits password composition rules and periodic rotation, which most existing implementations still enforce.

**Secure-SDLC process** (SSDF, SLSA, OpenSSF Scorecard, threat modeling) is in `engineering-standards.md` §7. Process gaps there usually explain clusters of code findings here, especially under A06 Insecure Design.

## Audit sequence

Work outside-in: entry points → authorization → data handling → configuration → dependencies. Most exploitable bugs live within two hops of an entry point.

### A01 Broken Access Control (start here — highest yield)

Enumerate every route, handler, GraphQL resolver, gRPC method, server action, and background job trigger. For each, answer two separate questions:

1. **Authentication** — is the caller known?
2. **Authorization** — is *this* caller allowed to touch *this* object?

The second is where real breaches come from. Specific checks:

- **BOLA / IDOR** — does the query filter by the caller's tenant/owner, or only by the ID from the request? `findUnique({ where: { id: params.id } })` with no ownership predicate is a finding every time.
- **BFLA** — can a regular user reach admin-only functions by calling the endpoint directly? Look for authorization enforced only in the UI or only on `GET` but not `POST`/`DELETE`.
- **Mass assignment** — is a request body spread into a model (`{ ...req.body }`, `Model.update(params)`) allowing a user to set `role`, `isAdmin`, `orgId`, `balance`?
- **Middleware gaps** — a route registered before the auth middleware, or outside the protected router group. Read registration order, don't assume it.
- **SSRF (now A01)** — user-controlled URLs passed to `fetch`/`requests`/`curl`/webhook senders, image fetchers, PDF renderers, or URL-preview features. Check for allowlists; block-lists and `startsWith("https://")` are insufficient. Check whether cloud metadata endpoints (`169.254.169.254`) are reachable.
- **JWT handling** — is the signature verified with a pinned algorithm? `algorithms: ['HS256']` present, or is `alg` taken from the token? Is `none` rejected? Are expiry and audience checked? Is there any revocation path?
- **Direct object references in client code** — frontend hiding a button is not authorization.

### A02 Security Misconfiguration

- Debug mode, verbose errors, stack traces, or framework dev servers reachable in production config (`DEBUG=True`, `NODE_ENV` unset, `app.run(debug=True)`).
- Default or example credentials still present in configs, seeds, docker-compose, or Helm values.
- CORS: `Access-Control-Allow-Origin: *` combined with credentials, or origin reflected from the request header.
- Security headers absent: CSP (and whether it contains `unsafe-inline`/`unsafe-eval`, which mostly defeats it), HSTS, `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`/`frame-ancestors`.
- Cookies: `Secure`, `HttpOnly`, `SameSite` on session cookies. Session cookie accessible to JS is an XSS force-multiplier.
- Cloud/infra: public storage buckets, `0.0.0.0/0` security groups, databases with public IPs, containers running as root, missing resource limits.
- Admin panels, `/metrics`, `/debug`, GraphQL introspection, Swagger UI, `.git/`, `.env` exposed without auth.

### A03 Software Supply Chain Failures

Covered in depth in `dependencies.md` — audit both, cross-reference, don't duplicate findings.

### A04 Cryptographic Failures

- **Password storage:** must be Argon2id, scrypt, or bcrypt. MD5, SHA-1, SHA-256, or unsalted anything is a Blocker.
- Hardcoded keys, tokens, or passwords in source, tests, fixtures, or committed `.env` files. Check git history, not just the working tree — a rotated-but-committed key is still a finding if the repo is shared.
- Weak or absent transport security: `http://` endpoints for anything authenticated, `verify=False`, `rejectUnauthorized: false`, `InsecureSkipVerify: true`, custom trust-all TLS.
- Encryption at rest for sensitive fields; ECB mode; static or reused IVs; `Math.random()`/`rand()` for tokens, session IDs, password resets, or OTPs instead of a CSPRNG.
- Key management: keys in source control or environment variables with no rotation path vs. a KMS/secret manager.

### A05 Injection

- **SQL:** string concatenation or interpolation into queries (`f"SELECT ... {user_id}"`, template literals, `+`). Note that ORMs are not blanket protection — check `raw()`, `queryRaw`, `literal()`, `extra()`, and dynamic `ORDER BY`/table names, which parameterization can't cover.
- **NoSQL:** user objects passed directly as Mongo query filters, enabling `{"$gt": ""}` operator injection.
- **Command:** `exec`, `system`, `subprocess` with `shell=True`, backticks, `eval`, `Function()`, `pickle.loads`, `yaml.load` without `SafeLoader`, unsafe deserialization.
- **XSS:** `innerHTML`, `dangerouslySetInnerHTML`, `v-html`, `[innerHTML]`, `|safe`, `{{{ }}}`, `document.write`, `$(...).html()`. Trace the data source for each — is it user-controlled, and is it sanitized (DOMPurify or equivalent) at the sink?
- **Path traversal:** user input reaching `open`, `readFile`, `sendFile`, `os.path.join`, archive extraction (zip-slip).
- **Template injection:** user input rendered as a template rather than passed as data.

### A06 Insecure Design

Design-level failures no linter catches:

- Business logic that can be raced or replayed: no idempotency keys on payments, no optimistic locking on balance updates, TOCTOU between a check and a write.
- Missing rate limits on login, password reset, OTP, signup, invite, and expensive endpoints (search, export, report generation).
- Password reset and email-verification flows: token entropy, single use, expiry, whether the token is logged or leaked in a `Referer` header.
- Trust boundaries crossed without validation — a "trusted" internal service that any pod can call, client-supplied prices or totals, webhooks accepted without signature verification.
- Tenant isolation as a design property: is it enforced at one chokepoint, or re-implemented per query (which means it will eventually be forgotten)?

### A07 Authentication Failures

Audit against **NIST SP 800-63B Rev 4** (`engineering-standards.md` §8) as well as ASVS — Rev 4 changed the rules in July 2025 and most implementations predate it. Composition rules, forced rotation, security questions, and paste-blocking on password fields are all findings against the current standard.

- Credential stuffing defenses: rate limiting, lockout or exponential backoff, breached-password checks.
- MFA availability for privileged accounts; whether it can be bypassed by an alternate flow.
- Session management: rotation on privilege change, invalidation on logout and password change, absolute and idle timeouts, concurrent-session handling.
- Registration and login enumeration: different responses or timings for existing vs non-existing accounts.
- OAuth/OIDC: `state` parameter for CSRF, PKCE for public clients, redirect-URI allowlisting (prefix matching is bypassable), token storage location on the client.

### A08 Software or Data Integrity Failures

- CI/CD pipelines that execute untrusted input (`pull_request_target` with checkout of the PR head; unpinned third-party actions).
- Auto-update or plugin mechanisms without signature verification.
- Unsigned artifacts, missing checksum verification on downloads, `curl | bash` in build scripts or Dockerfiles.

### A09 Security Logging & Alerting Failures

Two failure directions, both findings:

- **Too little:** no audit trail for authentication, authorization failures, privilege changes, or admin actions; no alerting on the logs that do exist (the 2025 rename exists precisely because logs without alerts are near-worthless).
- **Too much:** passwords, tokens, session IDs, full request bodies, card numbers, or PII written to logs. Cross-reference `privacy-pii.md`.
- Log injection via unescaped newlines in user input; logs without integrity protection or retention policy.

### A10 Mishandling of Exceptional Conditions (new)

Newly promoted, and easy to under-audit because it looks like code quality rather than security:

- **Failing open:** a `catch` around an authorization or verification check that falls through to allow. Read every `try/catch` wrapping a security decision.
- Swallowed exceptions (`except: pass`, `catch {}`, `.catch(() => {})`) hiding security-relevant failures.
- Error responses leaking stack traces, SQL fragments, file paths, library versions, or internal hostnames.
- Unhandled promise rejections or panics that crash a worker, enabling cheap DoS.
- Resource cleanup on the error path: connections, file handles, locks, transactions left open.
- Partial failure in multi-step operations without compensating rollback — money moved but the ledger entry missing.

## Severity calibration

**Blocker:** exploitable by an unauthenticated or low-privilege attacker with no special tooling; exposes other users' data, allows privilege escalation, or permits data destruction. Missing authorization on a data endpoint. Plaintext or weakly hashed passwords. Live secrets in the repo. SQL injection reachable from a public route.

**High:** requires a precondition (a leaked ID, a specific role, chained bugs), or is exploitable but limited in blast radius. Missing rate limiting on login. Weak CSP. No MFA for admins.

**Medium:** defense-in-depth gaps with no direct exploit path — missing headers on non-sensitive routes, verbose logging without PII, absent audit trail on low-risk actions.

**Question:** anything where a control might exist outside the repository. WAF rules, ingress rate limiting, and cloud IAM are frequently real and frequently invisible in application code. Ask rather than reporting a false positive.

## Boundaries

Static review cannot confirm exploitability. Never state that a vulnerability *is* exploitable in production — state what the code does and what an attacker could do given the code as written. Recommend a penetration test for confirmation.

Do not write working exploit code in the report. A snippet showing the vulnerable line and a description of the attack path is what a remediating engineer needs; a weaponized payload is not.

Flag but do not attempt to verify by exploitation: never run attacks against a live system as part of an audit.
