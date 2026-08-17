# codebase-audit — skill internals

This README is for **anyone editing, extending, or debugging the skill**. For installing and using it, see the [repository README](../../../../README.md).

## How the skill works

Claude loads `SKILL.md` when a request looks like an audit. `SKILL.md` is deliberately small — it holds the workflow, the domain routing table, the severity scale, and the finding format. Everything else lives in `references/`, loaded only when the relevant domain is in scope.

That structure exists because of how skills are loaded. Three levels:

1. **Frontmatter** (name + description) — always in context. This alone determines whether the skill triggers.
2. **`SKILL.md` body** — loaded when it triggers.
3. **`references/`, `scripts/`, `assets/`** — read on demand.

So a frontend-only audit never loads the database reference, and a backend API audit never loads WCAG. Adding a domain costs nothing until it's used. This is why the references can be long and specific rather than compressed to fit a budget.

## File map

```
SKILL.md                          workflow, domain routing, severity scale, finding format
├── references/
│   ├── engineering-standards.md  universal baseline — read first, reported last
│   ├── architecture-quality.md   domains 1 + 11 (ARCH, DEBT)
│   ├── security.md               domain 2  (SEC)
│   ├── privacy-pii.md            domain 3  (PRIV)
│   ├── data-api.md               domain 4  (DATA, API)
│   ├── scalability-performance.md domains 5 + 6 (SCALE, PERF)
│   ├── frontend-uiux.md          domain 7  (UX)
│   ├── accessibility.md          domain 8  (A11Y)
│   ├── seo.md                    domain 9  (SEO)
│   ├── documentation.md          domain 10 (DOC)
│   ├── deployment-ops.md         domain 12 (DEPLOY)
│   ├── dependencies.md           domain 13 (DEP)
│   └── launch-readiness.md       domain 14 (LAUNCH)
├── scripts/recon.py              read-only repo inventory + ~90 pattern leads
└── assets/report-template.md     fixed report structure
```

Two references each serve two domains (architecture/debt, scalability/performance) because the analysis is the same read of the same code. They stay separate report sections because teams triage them differently — debt is scheduled, architecture is designed around.

## Reference file anatomy

Every reference follows the same shape, and new ones should too:

| Section | Purpose |
|---|---|
| **Finding ID prefix** | the ticket prefix for this domain |
| **Standards baseline** | named standards with versions and dates |
| **Audit method / checks** | what to actually look for, in yield order |
| **Severity calibration** | what counts as Blocker vs High vs Medium vs Low here |
| **Boundaries** | what static review *cannot* determine in this domain |

The **Boundaries** section is not optional. It's what stops the skill asserting things it can't know — that a vulnerability is exploitable in production, that a site passes Core Web Vitals, that backups don't exist because they aren't in the repo. Every domain has limits; naming them is what makes the rest credible.

## Running recon

```bash
python3 scripts/recon.py /path/to/repo --out /tmp/recon [--max-hits 12]
```

Writes `recon.md` (human summary) and `recon.json` (structured). Roughly 2 seconds on a 19k-line repository.

It reports: languages and line counts, manifests and lockfiles, CI and infrastructure files, migrations and schema locations, test-to-source ratio, documentation presence, committed `.env` files, dependency counts, largest files, git change hotspots, Conventional Commits adherence, SemVer tag shape, presence checks, and pattern leads grouped by domain.

**Constraints, by design:** read-only, no network calls, executes nothing from the target repo, writes only to `--out`. It reads dotfiles and extensionless files (`.env`, `Dockerfile`, `Makefile`) that a naive extension filter would miss, and deduplicates hits to one per line per pattern so counts reflect distinct locations.

### Presence checks vs leads

Two different signals, and the distinction matters:

- **Leads** — a hit is a candidate finding. `innerHTML` might be a real XSS sink or a safe constant assignment.
- **Presence checks** — the *absence* is the signal. No rate limiting, no job queue, no ARIA live regions, no canonical tags, no memory-hard password hashing. These render with ✅/❌ rather than as hits.

Both are inputs to judgment. Neither is a finding until someone reads the code.

## Extending the skill

### Adding a recon pattern

Patterns live in the `PATTERNS` dict in `recon.py`, keyed by domain, as `(label, regex, note)`:

```python
("sql_template_literal",
 r"`[^`]*\b(SELECT|INSERT INTO|UPDATE|DELETE FROM)\b[^`]*\$\{",
 "template-literal SQL with interpolation"),
```

Write the `note` as **what to check**, not what is wrong — the auditor reads it while deciding whether the hit is real. Test against a real repository before committing; a noisy pattern costs attention on every future audit and erodes trust in the whole output. If absence is the signal rather than presence, add the key to `presence_checks` and give it a label in `render_md`.

Validate with `python3 scripts/validate.py` from the repository root, which compiles every regex and runs recon end to end.

### Adding a domain

1. Create `references/<domain>.md` following the anatomy above.
2. Add a row to the routing table in `SKILL.md` — number, name, ID prefix, file, applies-to, requested-area.
3. Add the matching section to `assets/report-template.md` **in the same position**. The validator does not check this alignment; a mismatch means the auditor works one order and writes another.
4. Cross-reference from any existing domain that overlaps, so findings get reported once.

### Updating a standard

Standards move, and stale citations are the fastest way to discredit an audit. Recent examples: OWASP Top 10 changed in 2025 (SSRF folded into A01, two new categories), WCAG 2.2 became ISO/IEC 40500:2025, NIST SP 800-63B Rev 4 inverted two decades of password advice, RFC 7807 was obsoleted by RFC 9457, ISO/IEC 25010 was revised in 2023.

When updating one: verify against the primary source, include the version and publication date, and note what changed from the prior version if implementations are likely to predate it. That last part is what turns a citation into an actionable finding.

## Design decisions worth preserving

These are load-bearing. Changing them changes what the skill is for.

**Evidence or silence.** A finding needs `path:line` and a snippet. Without that it's a question, not a finding. This is the single rule that separates a useful audit from a plausible-sounding one.

**Declare what wasn't checked.** The report template has a mandatory "Cannot be determined from code" section. Static review can't measure field Core Web Vitals, verify runtime authorization, or confirm production configuration.

**`Question` is a first-class severity.** Controls frequently live outside the repository — WAF rules, platform backups, cloud IAM. Asking beats a false positive, which discredits every finding that follows.

**Craft findings never outrank risk findings.** Convention issues are easy to generate in volume. The severity tables cap most of them at Medium/Low, and `engineering-standards.md` is reported last for this reason.

**Never modify the audited code.** Audit and remediation are separate engagements. Offering to fix blockers afterward is welcome; doing it unasked is not.

**No rewrites.** Recommending one is almost never actionable and signals the auditor didn't understand the constraints.

## Testing a change

There's no substitute for ground truth. Run the modified skill against a repository you know well and check whether findings match what you already know is wrong with it. Watch specifically for:

- **False positives** — findings that don't survive reading the cited line
- **Volume creep** — more findings that aren't more useful
- **Severity drift** — Blockers that aren't, or real Blockers rated High
- **Generic output** — text that would read identically for a different repository

The last one is the failure mode this skill exists to prevent, and it's the easiest to reintroduce.
