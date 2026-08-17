# codebase-audit

A Claude skill that audits a codebase across 15 domains and produces an evidence-based report with severity ratings and a launch verdict.

Every finding is traceable to a `file:line` with a quoted snippet, a named standard, an impact statement, and a concrete fix. The skill is built to resist the usual failure mode of automated audits — a report that recites best practices, asserts problems the code may not have, and reads identically for any repository.

## Domains

| # | Domain | ID prefix |
|---|--------|-----------|
| 1 | Architecture & code quality | `ARCH` |
| 2 | Security | `SEC` |
| 3 | Privacy & PII | `PRIV` |
| 4 | Database & API design | `DATA` `API` |
| 5 | Scalability | `SCALE` |
| 6 | Performance & speed | `PERF` |
| 7 | UI/UX design | `UX` |
| 8 | Accessibility | `A11Y` |
| 9 | SEO | `SEO` |
| 10 | Documentation | `DOC` |
| 11 | Technical debt | `DEBT` |
| 12 | Deployment & operations | `DEPLOY` |
| 13 | Dependencies & supply chain | `DEP` |
| 14 | Launch readiness & blockers | `LAUNCH` |
| 15 | Engineering standards & conventions | `ARCH` `TEST` |

## Standards

Verified current as of August 2026. Standards move — check versions before relying on this for anything compliance-facing.

- **OWASP Top 10:2025** (8th edition, final January 2026) — including the new A03 Software Supply Chain Failures and A10 Mishandling of Exceptional Conditions, and SSRF folded into A01
- **OWASP ASVS 5.0.0** (May 2025) and **OWASP API Security Top 10** (2023)
- **CWE Top 25** (2025 edition, December 2025)
- **NIST SP 800-63B Rev 4** (July 2025) — no composition rules, no periodic rotation, paste must be allowed
- **NIST SP 800-218 SSDF**, **SLSA**, **OpenSSF Scorecard**
- **WCAG 2.2 Level AA** (ISO/IEC 40500:2025) — including all nine criteria new in 2.2
- **ISO/IEC 25010:2023** — nine characteristics, with safety, inclusivity and scalability added
- **Core Web Vitals** — LCP ≤ 2.5s, INP ≤ 200ms, CLS ≤ 0.1 at p75
- **SOLID** and clean code, **Twelve-Factor**, **SemVer 2.0.0**, **Conventional Commits**
- **RFC 9457** Problem Details (obsoletes 7807), **RFC 9110**, **RFC 3339**
- **DORA** delivery metrics; GDPR, US state privacy law, and PII handling

## Install

### Claude Code

```bash
/plugin marketplace add escapingyouth/codebase-audit-skill
/plugin install codebase-audit@codebase-audit-marketplace
```

Then `/reload-plugins`. If skills don't appear, clear the cache with `rm -rf ~/.claude/plugins/cache`, restart, and reinstall.

To install at user scope so it's available in every project, add `--scope user` to the install command.

### Claude.ai / Claude Desktop

Download [`dist/codebase-audit.skill`](dist/codebase-audit.skill) and upload it under **Settings → Capabilities → Skills**. Skill creation must be enabled for your account or organization.

### Manual (any environment that reads `~/.claude/skills`)

```bash
git clone https://github.com/escapingyouth/codebase-audit-skill.git
mkdir -p ~/.claude/skills
cp -r codebase-audit-skill/plugins/codebase-audit/skills/codebase-audit ~/.claude/skills/
```

## Use

The skill triggers on its own for audit-shaped requests. Anything like these works:

```
Audit this repo before we launch next month.
Is this codebase production ready?
Do a security and accessibility review of ./src
What should I fix before shipping?
Run a technical due diligence pass on this repository.
```

Scope it if the repo is large — a whole-repo deep pass isn't achievable in one go, and the skill will say so and propose a prioritized subset rather than pretending otherwise.

## Recon script

`recon.py` inventories a repository and produces grep leads across every domain. It is read-only, makes no network calls, and executes nothing from the target repo. It ships inside the skill, so the path differs depending on where you run it from — from a clone of this repository:

```bash
python3 plugins/codebase-audit/skills/codebase-audit/scripts/recon.py /path/to/repo --out /tmp/recon
```

From an installed skill directory, or anywhere the skill root is the working directory, it is simply `scripts/recon.py` — which is how `SKILL.md` and the reference files refer to it.

Outputs `recon.md` (human summary) and `recon.json` (structured): languages and line counts, manifests and lockfiles, CI and infrastructure files, test-to-source ratio, documentation presence, git change hotspots, Conventional Commits adherence, SemVer tag shape, presence checks where absence is the signal, and ~90 pattern leads.

**Output is leads, not findings.** A grep hit for `innerHTML` might be a real XSS sink or a safe constant assignment. The skill instructs Claude to open and read each hit in context before anything reaches the report.

Runs in about 2 seconds on a 19k-line repository.

## What this skill will not do

Deliberate limits, documented in each reference file:

- It will not report measurements it did not take — no invented bundle sizes, query times, or Lighthouse scores
- It will not claim WCAG conformance; code review cannot certify it
- It will not give legal advice on privacy or licensing
- It will not write exploit code
- It will not modify the audited codebase unless you ask
- It will not recommend a rewrite

Where a control might exist outside the repository — a WAF, platform backups, cloud IAM — it raises a `Question` finding rather than a false positive.

## Repository layout

```
.claude-plugin/marketplace.json     marketplace catalog — one entry, source ./plugins/codebase-audit
plugins/codebase-audit/
├── .claude-plugin/plugin.json      plugin manifest
└── skills/codebase-audit/          the skill itself — this directory is what gets installed
    ├── SKILL.md                    workflow, domain routing, severity scale, finding format
    ├── README.md                   skill internals: file map, how to extend it
    ├── references/                 13 reference files covering 15 domains, loaded on demand
    ├── scripts/recon.py            read-only repo inventory
    └── assets/report-template.md   fixed report structure
dist/codebase-audit.skill           packaged skill for Claude.ai upload
scripts/validate.py                 pre-publish validation
scripts/setup.sh                    one-time placeholder replacement for forks
```

Editing the skill's behavior means editing `plugins/codebase-audit/skills/codebase-audit/` — see the [skill internals README](plugins/codebase-audit/skills/codebase-audit/README.md) for the file map, reference-file anatomy, and the design decisions that are load-bearing.

The two nested `.claude-plugin/` directories are not redundant: the outer one is the marketplace catalog, the inner one is the plugin manifest. Plugin `source` paths in the catalog resolve from the repository root, not from `.claude-plugin/`.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). One change per pull request, and bump the version in **both** `.claude-plugin/marketplace.json` and `plugins/codebase-audit/.claude-plugin/plugin.json` — a mismatch installs silently stale.

## License

MIT — see [LICENSE](LICENSE).
