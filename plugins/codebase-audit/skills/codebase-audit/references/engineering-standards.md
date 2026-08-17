# Universal Engineering Standards

Finding ID prefixes: `ARCH` (clean code, conventions), `TEST` (testing discipline), `API`/`DATA` (interoperability), `SEC` (secure SDLC, authentication), `DEPLOY` (twelve-factor, observability, delivery)

## How to use this reference

The domain references cover risk in specific areas. This one covers the baseline every codebase is judged against regardless of what it does — the craft standards a senior reviewer applies without being asked. **Read this alongside the domain references, not instead of them.** Where a check appears in both, report it once in the domain file and cross-reference.

Two cautions that determine whether these findings land:

**Principles are not rules.** DRY applied dogmatically produces the wrong abstraction, which is more expensive than duplication. The Rule of Three exists because the third occurrence is when the shape of the abstraction becomes knowable. Cite a principle only when you can name the cost of violating it in this codebase.

**Conventions only matter when inconsistent or absent.** A codebase using tabs is fine. A codebase using both is a finding. Never report a convention choice as wrong because it differs from your preference.

---

## 1. Quality vocabulary — ISO/IEC 25010:2023

The SQuaRE product quality model, **revised November 2023** (the 2011 edition is superseded; the quality-in-use model moved to ISO/IEC 25019 and the overview to ISO/IEC 25002). Nine characteristics:

| Characteristic | Note |
|---|---|
| Functional suitability | completeness, correctness, appropriateness |
| Performance efficiency | time behaviour, resource use, capacity |
| Compatibility | co-existence, interoperability |
| **Interaction capability** | renamed from *usability*; adds **inclusivity** and self-descriptiveness; *user engagement* replaces user-interface aesthetics |
| Reliability | **faultlessness** replaces maturity; availability, fault tolerance, recoverability |
| Security | adds **resistance** as a subcharacteristic |
| Maintainability | modularity, reusability, analysability, modifiability, testability |
| **Flexibility** | renamed from *portability*; adds **scalability** |
| **Safety** | new top-level characteristic — operational constraint, risk identification, fail safe, hazard warning, safe integration |

Its practical use in an audit is as a **completeness check and a shared vocabulary**, not a checklist to score. Run down the nine characteristics and ask which the team has never explicitly considered — the unconsidered ones are usually where the unpleasant surprises live. Note that inclusivity and safety being promoted in 2023 means accessibility and fail-safe behaviour are now first-class quality attributes, not extras.

---

## 2. Clean code

Report these as concrete located findings, never as a lecture.

**Naming.** Names should make comments unnecessary. Look for: single-letter variables outside tight loops, abbreviations that aren't universal (`usrMgr`, `calcTtl`), names that lie (`getUser` that also writes), boolean names that don't read as predicates, inconsistent vocabulary for one concept (`user`/`account`/`member` used interchangeably in one module — this is the most damaging naming problem because it fragments the team's mental model).

**Functions.** Small enough to hold in the head; one level of abstraction per function; ideally no more than three parameters (more suggests a missing object); no boolean flag parameters that select between two behaviours — split the function instead. Command/query separation: a function either changes state or returns a value, not both, or callers can't reason about it.

**DRY** — the real principle is *one authoritative representation of each piece of knowledge*, not "no repeated characters." Duplicated business rules are the finding: a discount calculation, a validation rule, or a permission check implemented in three places will be fixed in one. Coincidentally similar code that changes for different reasons should stay separate.

**KISS / YAGNI.** Speculative generality is real debt: configuration nobody configures, plugin architectures with one plugin, abstract base classes with one implementation, an event bus for two synchronous calls. Each costs comprehension forever in exchange for flexibility that was never needed. Equally, don't invent this as a finding where the abstraction is used.

**Principle of least astonishment.** A function, endpoint, or module that behaves differently from what its name and signature promise. Hidden side effects (a getter that mutates, a "validate" that saves), surprising defaults, and silent fallbacks are the usual forms.

**Law of Demeter.** Long chains (`order.customer.address.country.code`) couple the caller to a structure it shouldn't know. One dot per chain is a slogan, but each additional hop is a real dependency.

**Composition over inheritance.** Deep hierarchies (more than two or three levels), inheritance used for code reuse rather than substitutability, and the fragile-base-class pattern where a change to the parent breaks distant children.

**Fail fast.** Validate at the boundary and reject immediately, rather than letting bad data propagate and surface as a confusing error five layers deep. Silent coercion and permissive defaults on invalid input are findings — this connects directly to OWASP A10 in `security.md`.

**Boundaries and the Boy Scout rule** are process, not code. Mention only if the git history shows systematic decay in a hot module.

---

## 3. Twelve-Factor and cloud-native baseline

The Twelve-Factor App was **open-sourced in November 2024** and is being refreshed by the community (proposals include workload identity and expanded configuration handling for mounted volumes). The original text shows its age in places — the dependency-isolation factor reads differently in a containerized world where the image *is* the isolation — but the factors remain the standard baseline for any deployed service. Audit these specifically:

| Factor | The audit check |
|---|---|
| **Config** | Config in the environment, not in code or branch-specific files. Validated at startup and failing loudly when missing (see `deployment-ops.md`) |
| **Dependencies** | Explicitly declared and locked. No reliance on ambient system tools not present in the image |
| **Backing services** | Databases, queues, caches attachable by URL — swappable without a code change |
| **Build/release/run** | Strictly separated. The same artifact promoted across environments, not rebuilt per environment |
| **Processes** | **Stateless and share-nothing.** The highest-value factor to audit — cross-reference the statefulness checks in `scalability-performance.md` |
| **Concurrency** | Scale by process/replica count, not by growing one process |
| **Disposability** | Fast startup, graceful `SIGTERM` shutdown, robust against sudden death |
| **Dev/prod parity** | Same backing services locally as in production; Testcontainers/Compose rather than mocks-for-everything |
| **Logs** | Written to stdout as an event stream; the platform handles routing. Apps managing their own log files or rotation is a finding |
| **Admin processes** | Migrations and one-off scripts run as one-off processes against the same release, not typed into a production shell |

The "15-factor" extensions in common use add API-first design, telemetry, and authentication/authorization as explicit factors. Treat them as sensible additions rather than a competing standard.

---

## 4. Repository and versioning conventions

Absence is usually a Low finding; *inconsistency* is Medium because it costs everyone attention on every change.

- **Semantic Versioning 2.0.0** for anything with consumers — libraries, APIs, published packages. The audit check is not that a version exists but that **breaking changes actually bump major**. Look for breaking changes shipped in patch releases; that's the finding, and it's provable from the changelog and diffs.
- **Conventional Commits 1.0.0** — valuable mainly because it enables automated changelogs and version inference. Check the git log for consistency, and whether tooling (commitlint, semantic-release, release-please) enforces it or it's aspirational.
- **Keep a Changelog** — a human-readable `CHANGELOG.md` with an `Unreleased` section, or one generated from commits. A changelog that stopped being updated eight months before the latest release is worse than none.
- **Branching model** stated and followed — trunk-based with short-lived branches, or a documented alternative. Long-lived divergent branches in the history indicate integration pain worth naming.
- **`.editorconfig`**, formatter (Prettier, Black, gofmt, rustfmt), and linter configured *and enforced in CI*. Formatting arguments in code review are a symptom of missing automation.
- **`CODEOWNERS`** for repos with multiple teams; branch protection requiring review and green checks.
- **Repository hygiene:** build artifacts, `.env`, IDE directories, and large binaries not committed. Check history for large blobs and secrets, not just the working tree.

---

## 5. Testing discipline

Testing appears in `architecture-quality.md` as coverage of critical paths; this is the standards layer.

**Test pyramid.** Many fast unit tests, fewer integration tests, few end-to-end tests. Two failure shapes to look for: the *ice-cream cone* (mostly slow E2E tests, so the suite is slow and flaky and gets skipped) and the *hourglass* (unit and E2E but no integration layer, so wiring bugs reach production).

**FIRST properties** — Fast, Independent, Repeatable, Self-validating, Timely. Concrete violations to grep for:
- **Independence:** tests sharing mutable module-level state or a database that isn't reset; tests that only pass in a particular order; `--randomly-seed`/`-shuffle` never used.
- **Repeatability:** tests depending on `Date.now()`, real timezones, `Math.random()`, network calls to live third parties, or the local filesystem layout. Time-dependent tests that fail at year boundaries or in another timezone are a classic.
- **Self-validating:** tests that assert nothing, or only that no exception was thrown.

**Structure.** Arrange–Act–Assert (or Given–When–Then) visible in the test body. One logical assertion per test — a test asserting twelve things reports one failure and hides eleven.

**Coverage.** Report the number if it exists, but state plainly that coverage measures execution, not verification. A codebase at 90% coverage with assertion-free tests is worse than 50% with real ones — check a sample of tests before drawing any conclusion from the percentage. Where coverage gates exist, check whether critical paths (auth, payments, data mutation) are covered specifically rather than relying on the aggregate.

**Flaky tests.** Any `retry`, `flaky`, `.skip`, `xit`, or quarantine list is a finding: quarantined tests never come back, and a suite people don't trust is a suite people ignore. Report the count and the oldest skip.

**Test data.** Fixtures containing real production data or real personal information is a `PRIV` Blocker — cross-reference `privacy-pii.md`.

---

## 6. Interoperability standards

Getting these wrong causes bugs that are expensive to find and awkward to fix after launch, because they leak into stored data and client contracts.

- **Dates and times: ISO 8601 / RFC 3339**, stored and transmitted in UTC with an explicit offset. Findings: locale-dependent string formats (`03/04/2026` is ambiguous), naive datetimes without timezone, local-time storage, and manual timezone arithmetic instead of a tz database. Cross-reference the `timestamptz` check in `data-api.md`.
- **HTTP semantics: RFC 9110** — methods, status codes, caching, and conditional requests used as specified. Safe methods must not mutate (a `GET /delete?id=` endpoint is both a semantics violation and a CSRF vector).
- **API error format: RFC 9457 Problem Details for HTTP APIs** (July 2023, **obsoletes RFC 7807**) — `application/problem+json` with `type`, `title`, `status`, `detail`, `instance`. Recommend it where an API has invented its own error envelope, especially if that envelope differs between endpoints. It gives clients one machine-readable shape and an IANA registry of problem types.
- **API specification: OpenAPI 3.1** (JSON Schema–aligned) for REST; the schema itself for GraphQL/gRPC. See `data-api.md` for drift checks.
- **Character encoding: UTF-8 everywhere** — database, connection, HTTP headers, files. Look for `latin1` collations, `utf8` in MySQL where `utf8mb4` is meant (the former can't store emoji or many CJK characters), and encoding declared in one layer but not another.
- **Language tags: BCP 47**, locale data from **CLDR** rather than hand-rolled tables; ICU MessageFormat for pluralization. Hardcoded English pluralization (`item(s)`, `n + " items"`) breaks in most languages.
- **Money:** minor units as integers or a decimal type, always paired with an **ISO 4217** currency code. A bare numeric amount with the currency implied by context is a defect waiting for the second market.
- **Identifiers:** UUIDv4 for unguessability, **UUIDv7 or ULID** where time-ordering helps index locality. Sequential integers exposed publicly leak volume and enable enumeration (`security.md` A01).
- **Country/region codes: ISO 3166**; phone numbers **E.164**; email validated permissively and confirmed by sending, not by an elaborate regex that rejects valid addresses.

---

## 7. Secure development lifecycle

`security.md` audits the code; this audits the *process* that produces it. Both matter, and process findings often explain a cluster of code findings.

- **NIST SP 800-218 (SSDF) v1.1** — 42 practices in four groups: Prepare the Organization, Protect the Software, Produce Well-Secured Software, Respond to Vulnerabilities. **v1.2 went out for public comment in December 2025**, so confirm the current version if the audit is compliance-facing. SSDF is outcome-based rather than prescriptive. It is mandatory in effect for US federal software suppliers via EO 14028 and the CISA attestation form — flag that if the client sells to government.
- **MITRE/CISA CWE Top 25 (2025 edition,** published December 2025 from 39,080 CVEs**)** — weakness classes rather than risk categories, useful for mapping findings precisely. XSS (CWE-79) remains #1, SQL injection (CWE-89) #2, CSRF (CWE-352) #3. New or returning entries include buffer overflow variants (CWE-120/121/122), **improper access control (CWE-284)**, authorization bypass through user-controlled key (CWE-639), and **allocation of resources without limits or throttling (CWE-770)**. Missing authorization (CWE-862), NULL dereference (CWE-476), and missing authentication (CWE-306) all rose sharply. Cite CWE IDs alongside OWASP categories in security findings — it makes them tool-mappable.
- **SLSA** (Supply-chain Levels for Software Artifacts, v1.0 under OpenSSF) — build-integrity ladder answering "can you prove this artifact wasn't tampered with between source and release?" Check for provenance attestation, hermetic builds, and signed artifacts. Complements SSDF rather than duplicating it.
- **OpenSSF Scorecard** — automated checks (branch protection, pinned dependencies, code review, signed releases, SAST). Recommend running it on any open-source or dependency-critical repo; it produces evidence rather than opinion.
- **CIS Benchmarks** for the container, OS, cloud, and database layers where infrastructure is in scope.
- **Threat modeling** — any evidence it has happened (a document, a data-flow diagram, abuse cases in tickets). Its absence explains most OWASP A06 Insecure Design findings, and is worth reporting once as a root cause rather than repeatedly as a symptom.

---

## 8. Authentication requirements — NIST SP 800-63B Rev 4

**Finalized 31 July 2025.** This revision inverted advice that has been embedded in codebases and policy documents for twenty years, so most existing implementations now violate it. These are concrete, checkable, and among the most commonly-found findings in the whole audit:

- **No composition rules.** Rev 4 hardened this from *should not* to **SHALL NOT**: verifiers must not require mixes of uppercase, digits, or symbols. A regex demanding one of each is now a finding against the standard, not merely bad UX.
- **No periodic expiration.** Forced rotation every 60/90 days is prohibited; require a change only on evidence of compromise. Look for `passwordExpiresAt`, rotation cron jobs, and forced-reset middleware.
- **Length over complexity:** minimum 8 characters as a floor, **at least 15 recommended when a password is the only authenticator**, and a maximum of at least 64 accepted. Truncating or capping passwords low is a finding.
- **Blocklist screening** against known-breached passwords is required — check for an integration (Have I Been Pwned k-anonymity API or a local list) rather than only a length check.
- **Paste must be allowed** — now a normative requirement. Blocking paste into password or OTP fields also fails **WCAG 2.2 SC 3.3.8 Accessible Authentication**, so report it once with both citations; it's a one-line fix with two standards behind it.
- **Knowledge-based authentication is prohibited.** Security questions ("mother's maiden name") in a recovery flow are a finding.
- **SMS OTP no longer satisfies AAL2.** Where SMS is the only second factor on privileged or externally-facing accounts, recommend phishing-resistant options — FIDO2/WebAuthn passkeys or PKI. Passkeys, including synced ones, are formally recognized at AAL2.
- Accept all printable ASCII, Unicode, and spaces; store with a memory-hard hash (see `security.md` A04).

Recovery flows deserve equal attention: a strong primary authenticator is nullified by a weak reset path.

---

## 9. Observability and reliability standards

- **OpenTelemetry** is the vendor-neutral standard for traces, metrics, and logs. Where instrumentation is proprietary and scattered, recommend OTel as the migration target — it's the difference between switching vendors in a sprint and never switching.
- **Structured logging** with correlation IDs, and semantic conventions for attribute naming so logs from different services are joinable.
- **SLIs, SLOs, and error budgets** (Google SRE) rather than vague uptime aspirations. The audit check: does the team have a stated target for anything a user experiences, and is it measured? Alerting on symptoms against an SLO beats alerting on CPU. Absence is a fair Medium finding for a production system.
- **Incident practice:** blameless postmortems, and a demonstrable feedback loop from incidents into the backlog. Cross-reference runbooks in `documentation.md`.

---

## 10. Delivery health — DORA

The four keys (plus reliability and, more recently, rework rate) are the standard measures of delivery capability:

| Metric | What it measures |
|---|---|
| Deployment frequency | throughput |
| Lead time for changes | throughput |
| Change failure rate | stability |
| Failed deployment recovery time | stability |

These can't be computed from a code audit, but the codebase predicts them, and that's the useful framing: a manual deploy process, a slow test suite, long-lived branches, and no feature flags together explain a low deployment frequency without needing the number. Where a repo has CI history, deployment frequency and change failure rate are sometimes derivable — say so and offer, rather than estimating.

Two things worth stating when the topic arises: DORA metrics are **team- and system-level, never individual** — using them in performance reviews reliably corrupts them. And DORA's 2025 research found increased AI-assisted development correlating with *reduced* delivery stability, most plausibly because code generation outpaces review and pipeline capacity. If the team has recently adopted AI coding tools and the audit surfaces a thin review process or weak automated gates, connect those explicitly; it's the most current and actionable version of that finding.

---

## Severity calibration

**High:** password composition rules or forced rotation combined with weak hashing; breaking changes shipped without a major version bump on a consumed API; a test suite whose failures are routinely ignored or quarantined; timezone-naive timestamps in a system with users in multiple regions.

**Medium:** inconsistent conventions across a codebase; no changelog on a versioned product; ice-cream-cone test distribution; invented API error formats varying per endpoint; no SLOs on a production service; `utf8` where `utf8mb4` is needed.

**Low:** missing `.editorconfig`, absent `CODEOWNERS`, commit message style, speculative generality in a small module.

**Question:** whether SSDF/SLSA-style process controls exist outside the repo; whether DORA metrics are tracked elsewhere.

## Boundaries

Do not report a codebase as non-conformant with ISO/IEC 25010, SSDF, or SLSA. The first is a vocabulary rather than a conformance target, and the latter two are organizational programs assessed with evidence the repository doesn't contain. Report what the code demonstrates and frame the rest as questions.

Resist turning this section into the bulk of the report. Craft findings support the risk findings; they don't outrank them. If the audit surfaces thirty convention issues and three authorization bugs, the authorization bugs are the report.
