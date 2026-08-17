---
name: codebase-audit
description: Rigorous standards-based audit of a codebase across architecture and code quality, security, database and API design, scalability, documentation, technical debt, UI/UX, accessibility, performance, SEO, deployment, dependencies, and launch readiness — grounded in OWASP Top 10:2025, ASVS 5.0, CWE Top 25, NIST 800-63B and SSDF, WCAG 2.2 AA, ISO/IEC 25010:2023, Core Web Vitals, SOLID and clean code, Twelve-Factor, SemVer, SLSA, DORA, and privacy/PII law. Use whenever someone asks for a repository-scale code review, an audit, a health check, a security, privacy, or accessibility review, a production-readiness or "can we launch" assessment, technical due diligence, a tech-debt inventory, a clean-code or best-practices review, a standards gap check, or a pre-launch checklist — even if they name only one area, or phrase it casually ("look over my repo", "what's wrong with this project", "does this follow best practices", "what should I fix before launching").
---

# Codebase Audit

Produce an audit a senior engineer would sign their name to: every finding traceable to a specific line of code, every recommendation actionable, and every gap in coverage declared rather than papered over.

The failure mode this skill exists to prevent is the **plausible audit** — a report that recites best practices, asserts problems the code may not have, and reads identically for any repository. That report is worse than none, because it costs the team a sprint of chasing findings that don't exist and gives false comfort about the ones that do.

Three rules make the difference:

1. **Evidence or silence.** A finding needs `path/to/file.ts:142` and a quoted snippet. If it can't be pointed at, it isn't a finding — at most it's a question to raise.
2. **Declare what wasn't checked.** Static reading cannot measure field Core Web Vitals, verify runtime authorization, or confirm production configuration. Say so explicitly in the report rather than implying full coverage.
3. **Separate verified from inferred.** "No rate limiting on `POST /api/login` (`routes/auth.js:31`)" is verified. "Rate limiting may be handled at an ingress layer not in this repo" is inferred context. Never let the second masquerade as the first.

## Workflow

### Step 1 — Establish scope

Determine, from the conversation or by asking:

- **Repository root** and whether related repos (separate frontend/backend, infra-as-code) are in play.
- **Surface**: backend only, frontend only, or full stack. This drives which references get read — auditing a REST API against WCAG wastes everyone's time.
- **Stage**: pre-launch (launch-gate framing), post-launch (risk-and-debt framing), or due diligence (valuation-and-liability framing).
- **Depth**: a triage pass over the whole repo, or a deep review of a critical subsystem. Whole-repo depth on a large codebase is not achievable in one pass; say so and propose a prioritized subset instead of pretending otherwise.

If the requester is vague and the repo is available, run recon first (Step 2) and propose a scope based on what's actually there. Concrete proposals beat questionnaires.

### Step 2 — Recon before reading

Run the inventory script from the repository root:

```bash
python3 scripts/recon.py /path/to/repo --out /tmp/recon
```

It writes `recon.md` (human summary) and `recon.json` (structured), covering: languages and file counts, framework and dependency manifests, infrastructure and CI files, test-to-source ratio, documentation presence, migration and schema locations, and grep hits for risky patterns across every domain below.

**The script produces leads, not findings.** A grep hit for `innerHTML` might be a real XSS sink or a safe assignment of a constant. Open the file and read the surrounding code before writing anything into the report. Findings that trace back to an unverified grep hit are how audits lose credibility.

If Python isn't available or the repo isn't on disk, fall back to reading manifests, entry points, routing tables, schema definitions, and CI configuration by hand — in that order.

### Step 3 — Audit domain by domain

The fourteen requested areas map onto reference files. **Read the reference for each domain in scope before auditing it** — each contains the current standard, the specific checks, and the severity calibration for that area. They are current as of August 2026; standards move, so verify versions if the audit needs to withstand external scrutiny.

Domains are numbered in **report order**, which is also the order of sections in `assets/report-template.md`. The last column maps each back to the fourteen areas as originally scoped, so nothing requested goes missing.

| # | Domain | ID | Reference | Applies to | Requested area |
|---|--------|-----|-----------|------------|----------------|
| 1 | Architecture & code quality | `ARCH` | `references/architecture-quality.md` | both | 1 |
| 2 | Security | `SEC` | `references/security.md` | both | 2 |
| 3 | Privacy & PII | `PRIV` | `references/privacy-pii.md` | both | cross-cutting |
| 4 | Database & API design | `DATA` `API` | `references/data-api.md` | backend | 3 |
| 5 | Scalability | `SCALE` | `references/scalability-performance.md` | both | 4 |
| 6 | Performance & speed | `PERF` | `references/scalability-performance.md` | both | 9 |
| 7 | UI/UX design | `UX` | `references/frontend-uiux.md` | frontend | 7 |
| 8 | Accessibility | `A11Y` | `references/accessibility.md` | frontend | 8 |
| 9 | SEO | `SEO` | `references/seo.md` | frontend | 10 |
| 10 | Documentation | `DOC` | `references/documentation.md` | both | 5 |
| 11 | Technical debt | `DEBT` | `references/architecture-quality.md` | both | 6 |
| 12 | Deployment & operations | `DEPLOY` | `references/deployment-ops.md` | both | 12 |
| 13 | Dependencies & supply chain | `DEP` | `references/dependencies.md` | both | 13 |
| 14 | Launch readiness & blockers | `LAUNCH` | `references/launch-readiness.md` | both | 11, 14 |
| 15 | Engineering standards & conventions | `ARCH` `TEST` | `references/engineering-standards.md` | both | baseline for all |

**Read #15 first, report it last.** It is the universal baseline — clean code, ISO/IEC 25010:2023, twelve-factor, repository and versioning conventions, testing discipline, interoperability RFCs, secure-SDLC frameworks, NIST authentication requirements, observability, and DORA. It informs every other domain, which is why it's read up front, but its own findings are craft-level and belong after the risk findings in the report.

Three domains share a reference file with another (architecture/debt, scalability/performance) because the underlying analysis is the same read of the same code; splitting them into separate references would mean reading the same files twice. They remain separate report sections because teams triage them differently — debt is scheduled, architecture is designed around.

Privacy/PII is its own domain rather than a subsection of security because it cuts across schema design, logging, analytics, and third-party flows, and because it carries legal exposure a security pass misses. A perfectly secure system can still be unlawful.

Where a check appears in both the baseline and a domain, report it once in the domain section and cross-reference — the reader should get one finding, not two halves of one.

Within each domain: read the code that would exhibit the problem, not just the code that mentions it. Authorization findings come from reading route handlers and middleware chains, not from grepping for the word "auth".

### Step 4 — Rate severity consistently

Inconsistent severity is what makes a report unusable, because the team can't triage from it. Apply this scale uniformly:

- **Blocker** — do not launch. Exploitable vulnerability, PII exposure, data-loss risk, legal non-compliance, or total failure of a core user journey.
- **High** — launch only with a documented, owned, dated remediation plan. Serious risk that is mitigated, rate-limited, or narrow in blast radius.
- **Medium** — schedule within a quarter. Real cost to users, velocity, or operability; no acute risk.
- **Low** — backlog. Consistency, polish, or minor debt.
- **Question** — cannot be judged from the code; needs an answer from the team. Use this freely instead of guessing.

Calibrate against consequence, not effort. A one-line fix for a missing authorization check is still a Blocker; a six-month refactor of a working module is still Medium.

### Step 5 — Write the report

Copy `assets/report-template.md` and fill it. Structure is fixed so that repeat audits are diffable — a team should be able to compare last quarter's report to this one and see movement.

Findings use this shape:

```markdown
#### SEC-03 · Blocker · Missing object-level authorization on invoice endpoint
**Location:** `src/routes/invoices.ts:47-61`
**Standard:** OWASP API Security Top 10 — API1:2023 Broken Object Level Authorization; ASVS 5.0 §8
**Evidence:**
```ts
const invoice = await db.invoice.findUnique({ where: { id: req.params.id } });
return res.json(invoice);
```
The handler authenticates the caller via `requireAuth` (line 44) but never checks that
`invoice.orgId` matches the caller's organization, so any authenticated user can read any
invoice by iterating sequential IDs.
**Impact:** Cross-tenant data disclosure across the entire invoice table, including amounts
and customer names. Trivially exploitable, no special tooling required.
**Fix:** Scope the query to the caller's tenant —
`where: { id: req.params.id, orgId: req.user.orgId }` — and return 404 (not 403) on miss to
avoid confirming existence. Apply the same pattern to the sibling handlers at lines 63, 88.
**Effort:** S
```

IDs use the domain prefix from the table in Step 3 — `ARCH`, `SEC`, `PRIV`, `DATA`, `API`, `SCALE`, `PERF`, `UX`, `A11Y`, `SEO`, `DOC`, `DEBT`, `DEPLOY`, `DEP`, `LAUNCH`, `TEST` — numbered sequentially within each domain, so findings can be turned into tickets and referenced in follow-ups without collision.

Save to a file rather than dumping into chat — these run long, and the team needs to circulate it. Markdown by default; produce a Word or PDF version only if asked (consult the relevant document skill first if so).

### Step 6 — Close with a decision, not a summary

The last section answers the question the requester actually has: *ship or don't ship, and if not, what specifically has to change first.* Give a launch verdict, the ordered blocker list with rough effort, and the top three things that would most improve the codebase if the team only had one sprint. `references/launch-readiness.md` has the gate criteria.

## Calibration

**Report what's good, briefly.** A report with no positives reads as unread. If the migration setup is clean or the test coverage on the payments module is genuinely strong, one line says so and buys credibility for the criticisms.

**Respect existing decisions.** An unusual pattern may be a deliberate tradeoff. Frame it as a question ("`orders` is denormalized against `customers` — was this a read-performance decision?") rather than an error, unless the code proves it's a mistake.

**Don't pad.** Twelve real findings beat sixty with forty-eight of filler. Volume signals thoroughness to nobody who has read an audit before.

**Match the register to the stage.** A solo founder's pre-launch MVP and a fintech's due-diligence review need the same rigor but different emphasis: the MVP audit should be ruthless about the five things that will hurt users and forgiving about architectural purity.

**Never modify the audited code** unless explicitly asked. Audit and remediation are separate engagements; mixing them loses the reviewer's independence and surprises the requester. Offering to fix the blockers afterward is welcome — doing it unasked is not.
