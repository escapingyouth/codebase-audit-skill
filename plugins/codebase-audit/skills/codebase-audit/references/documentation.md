# Documentation

Finding ID prefix: `DOC`

## The test that matters

Documentation quality is not measured by volume. Use two concrete tests instead, both of which produce specific findings:

1. **The new-engineer test.** Could someone who has never seen this repository get it running locally, understand what it does, make a small change, and ship it — using only what's written down? Walk the README as if executing it. Every step that would fail, every prerequisite left implicit, every command that's wrong is a finding with a line number.
2. **The 3am test.** Could someone on call diagnose and mitigate a production incident from what's written? Which service to check, where the logs are, who to escalate to, how to roll back.

Most repositories pass neither. Both failures are cheap to fix and disproportionately costly to leave.

## What to check

### Repository entry point

- **README** — does it state, in the first screen: what this is, who it's for, and how to run it? A README that opens with badges and a logo but never says what the product does is a finding.
- **Setup instructions** — verify them against the code rather than trusting them. Do the listed dependencies match the manifests? Does the stated Node/Python/Go version match `engines`, `.nvmrc`, `pyproject.toml`, or the Dockerfile? Are required environment variables listed, and does that list match what the code actually reads? Grep for `process.env.` / `os.environ` / `getenv` and diff against `.env.example` — the gap is a common, provable finding that costs every new developer half a day.
- **`.env.example`** present, complete, and containing no real secrets.
- Common failure commands documented: run tests, run linting, run migrations, seed data, start dependencies.

### Architecture and decisions

- Is there any description of how the system fits together — a diagram, a `docs/architecture.md`, a written overview? For anything beyond a single service, absence is a real finding: it means the architecture exists only in the heads of people who may leave.
- **ADRs or equivalent decision records.** The valuable ones capture *why*: why this database, why this queue, why the unusual pattern. Their absence is why future engineers relitigate settled decisions or "clean up" load-bearing code.
- Are documented boundaries still true? Documentation describing a monolith that has since been split is worse than none.

### API and interface documentation

- Machine-readable spec (OpenAPI, GraphQL schema, protobuf) — present, generated or verified against implementation, current. Spot-check two endpoints against the code; drift is the finding, and it's provable.
- Authentication, rate limits, error codes, and pagination documented for consumers.
- Changelog and deprecation policy for anything with external consumers. Semantic Versioning, Conventional Commits, and Keep a Changelog conventions are covered in `engineering-standards.md` §4 — the check that matters is whether breaking changes actually bump major.

### In-code documentation

- Comments should explain **why**, not restate **what**. `// increment i` is noise; `// vendor's API rejects batches over 50, undocumented` is essential. Report the ratio impressionistically, but quote specific examples of both kinds.
- Public functions and modules: are non-obvious contracts documented — units, nullability, thrown errors, side effects, ordering assumptions, thread safety?
- **Stale comments are worse than missing ones** because they actively mislead. Look for comments contradicted by the code beneath them and quote them; these are unarguable findings.
- Commented-out code blocks — delete them, that's what version control is for.

### Operational documentation

- Runbooks for the failures that will happen: deploy, rollback, database restore, secret rotation, common alerts.
- On-call escalation path and ownership. Who owns this service?
- Environment inventory: what exists, what each is for, who has access.
- Monitoring and alerting documented so the alerts are interpretable at 3am.

### Contribution and process

- `CONTRIBUTING.md`, branching model, review expectations, commit conventions — proportionate to team size. A solo project doesn't need this; a growing team without it re-argues process in every PR.
- `LICENSE` — present and appropriate. Absent license on a public repository is a real legal ambiguity, not a nit.
- `SECURITY.md` with a vulnerability disclosure path for anything public-facing.

## Calibration by context

Match expectations to the situation, and say which you're applying:

- **Solo pre-launch project:** README with accurate setup, `.env.example`, and a short architecture note is proportionate. Demanding ADRs here is noise.
- **Growing team:** add architecture docs, ADRs for significant decisions, API docs, runbooks for the top three failure modes.
- **Handover, acquisition, or due diligence:** documentation gaps become valuation and continuity risk. The bus factor is the finding — name the modules only one person could plausibly maintain, inferred from git history concentration.

## Severity calibration

**Blocker:** rare — reserved for the case where the system genuinely cannot be operated or recovered by anyone but its author and that person is leaving, or where no runbook exists for a recovery procedure that will be needed at launch.

**High:** setup instructions that don't work (blocks every new contributor); no rollback or restore procedure for a production system; API documentation that has drifted and is relied on by external consumers; no documented escalation for a service going on-call.

**Medium:** missing architecture overview, absent ADRs, stale comments on complex logic, incomplete environment variable documentation.

**Low:** formatting, missing badges, comment style, contribution guide polish.

## Boundaries

Don't recommend documentation for its own sake — every document is a maintenance liability and an opportunity to be wrong. Recommend the specific documents that answer questions the team is demonstrably paying to answer repeatedly, and prefer generated documentation (from types, schemas, specs) over hand-maintained prose wherever the choice exists, because generated docs can't drift.
