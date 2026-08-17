# Deployment & Operations

Finding ID prefix: `DEPLOY`

The twelve-factor baseline (config, build/release/run separation, disposability, dev/prod parity, logs as an event stream), OpenTelemetry and SLO practice, and the DORA delivery metrics are in `engineering-standards.md` §3, §9, and §10. Read those alongside this file — most findings here are instances of one of those factors.

## Build and CI

- **Reproducibility:** does a clean checkout build deterministically? Lockfiles committed and respected (`npm ci` not `npm install`, `--frozen-lockfile`, `poetry.lock`, `go.sum`). Pinned base images by digest rather than a floating `:latest`.
- **Pipeline coverage:** what actually runs on a pull request? Tests, lint, type check, build, dependency audit, secret scanning. A pipeline that only builds gives false confidence.
- **Enforcement:** are checks required to merge, or advisory? A test suite that's been red for weeks with merges continuing is a stronger finding than no tests, because the team believes it's protected. Check for `continue-on-error`, `|| true`, and disabled/skipped test blocks.
- **Speed:** pipeline duration long enough that people work around it, no caching of dependencies or layers.
- **Pipeline security** (OWASP Top 10:2025 A08; see also SLSA and OpenSSF Scorecard in `engineering-standards.md` §7): third-party actions pinned to a commit SHA rather than a mutable tag; `pull_request_target` not checking out untrusted PR code; secrets scoped to specific jobs and not exposed to forks; no `curl | bash` from unpinned sources in build steps.

## Configuration and secrets

- **Config separated from code**, injected per environment. Environments differing by code branch rather than configuration is a structural problem — it guarantees staging and production diverge.
- **Secret management:** a secret manager or platform-provided secrets, not committed files. Check git history, not just the working tree. Check for secrets baked into Docker images (`ENV API_KEY=...`), passed as build args, or visible in CI logs.
- **Rotation:** is there any path to rotate a compromised credential without a redeploy of everything?
- **Fail-fast on missing config:** the application should refuse to start with a missing or invalid required variable, not run with a silent default. Look for `process.env.X || 'default'` on security-relevant values — a default JWT secret or a default admin password is a Blocker.
- **Environment parity:** staging materially resembling production (same runtime versions, same migration state, comparable data shape). Note whether production PII is used to seed lower environments — that's a `PRIV` Blocker.

## Deployment mechanics

- **Automation:** scripted and repeatable, or manual steps in someone's terminal history? Manual deploys don't just risk error, they mean nobody else can deploy during an incident.
- **Strategy:** rolling, blue-green, canary, or stop-the-world? Whichever it is, does the application support it — specifically, **can two versions run concurrently?** This is where deploys break: a migration that drops a column while old pods still select it, or a queue message format changed without a compatible reader. Cross-reference migration findings in `data-api.md`.
- **Rollback:** a tested, documented, fast path back. "Redeploy the previous tag" only works if migrations are backward compatible — check whether they are, and if not, whether anyone has noticed that rollback is actually impossible. This is a frequent and consequential launch finding.
- **Zero-downtime prerequisites:** graceful shutdown handling (`SIGTERM` handled, in-flight requests drained, connections closed), readiness probes gating traffic, connection draining at the load balancer.
- **Database migrations in the deploy pipeline:** run automatically or manually, before or after the code deploy, and what happens when one fails halfway. Expand/contract (backfill in a separate release from the drop) is the pattern to look for.
- **Feature flags:** present for risky changes, with a documented cleanup path — permanently-on flags become dead code and are a `DEBT` finding.

## Infrastructure

- **Infrastructure as code** vs. hand-clicked consoles. Undocumented manual infrastructure cannot be rebuilt after a region failure or an accidental deletion.
- **Container hygiene:** non-root user, minimal base image, multi-stage builds, no build tooling or secrets in the final layer, resource requests and limits set, `.dockerignore` excluding `.env` and `.git`.
- **Network:** databases not publicly reachable, TLS termination, security groups scoped, admin interfaces not exposed. Overlaps `security.md` A02 — put the finding in one place and cross-reference.
- **Scaling configuration:** autoscaling policy and its signal; sensible min replicas (a single replica means every deploy is downtime).

## Observability

The gap between "we have logs" and "we can diagnose an incident" is where most teams sit. Check for:

- **Structured logging** with correlation/request IDs propagated across services. Unstructured `console.log` at scale is not observability.
- **Log levels** used deliberately, configurable per environment, and no PII (cross-reference `privacy-pii.md`).
- **Metrics:** the four golden signals — latency, traffic, errors, saturation — plus business-critical metrics (signups, payments, job queue depth).
- **Error tracking** wired up with source maps or symbols, release tagging, and PII scrubbing.
- **Tracing** across service boundaries, if distributed.
- **Alerting** on symptoms users feel (error rate, latency, queue depth, failed payments) rather than only on infrastructure metrics. OWASP Top 10:2025 renamed A09 to emphasize alerting for exactly this reason: logs nobody is alerted on don't prevent incidents.
- **Health endpoints** that check dependencies, with liveness and readiness distinguished. A health check returning 200 unconditionally will keep a broken pod in rotation.
- **Uptime monitoring** from outside the infrastructure, and a status page if there are external users.

## Backup and recovery

- Automated backups, defined retention, and — the part almost always missing — **a documented restore that has actually been tested.** An untested backup is a hypothesis.
- Stated RPO and RTO, or at least awareness of what they'd be.
- Point-in-time recovery for the primary datastore.
- Backups stored separately from production credentials and access (ransomware and accidental-deletion resilience).
- Object storage, uploads, and secrets included in the backup story, not just the database.

## Severity calibration

**Blocker:** no rollback path for a production launch; secrets committed and live; migrations that break under the actual deploy strategy; no backups; a deploy process only one person can execute; default credentials or a default signing secret in production config.

**High:** manual multi-step deploys; no staging environment; no alerting on user-facing errors; single replica with no graceful shutdown; untested restore; CI checks advisory rather than required.

**Medium:** slow pipeline, missing tracing, incomplete IaC coverage, no feature flag cleanup, unpinned base images.

**Low:** pipeline caching, log formatting, dashboard organization.

## Boundaries

Most of this domain lives outside the repository. Cloud console configuration, secret manager contents, alert routing, and backup schedules are usually invisible to a code audit. Ask rather than assume: a `Question` finding ("no backup configuration in the repo — is this managed at the platform level, and has a restore been tested?") is accurate and useful. Asserting "you have no backups" when they exist in a console destroys the report's credibility for every finding that follows.
