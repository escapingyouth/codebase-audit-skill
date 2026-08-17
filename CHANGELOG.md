# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.1] - 2026-08-17

### Fixed
- **The marketplace entry could not be installed.** `source` was the bare name
  `codebase-audit` paired with `metadata.pluginRoot`, which Claude Code rejects with
  `plugins.0.source: Invalid input`. A string source must start with `./`, and
  `pluginRoot` only prepends to an already-relative path — the documented shortcut
  allowing a bare name does not work as of Claude Code 2.1.232. The entry now uses one
  explicit `./plugins/codebase-audit` and no `pluginRoot`
- `recon.py` invocation in the root README pointed at `scripts/recon.py`, which does not
  exist at the repository root — the script ships inside the skill directory
- Placeholder identity values (`YOUR_NAME`, `YOUR_USERNAME`, `you@example.com`) replaced
  throughout, fixing the dead `homepage` and `repository` URLs in the plugin manifest

### Added
- Skill-level `README.md` documenting internals: file map, reference-file anatomy,
  how to add recon patterns and domains, and load-bearing design decisions
- Repository layout section in the root README, linking to the skill README
- "Adding a domain" section in CONTRIBUTING, including the report-template
  alignment step the validator cannot check
- Relative markdown link validation in `scripts/validate.py`
- Plugin `source` validation in `scripts/validate.py`: enforces the `./` prefix, verifies
  the target directory and its `plugin.json` exist, checks object sources, and warns when
  `pluginRoot` is combined with a relative source
- "Manifest rules that bite" section in CONTRIBUTING, and `claude plugin validate` added
  alongside `validate.py` in the documented pre-push checks

## [1.0.0] - 2026-08-17

### Added
- Initial release: 15-domain codebase audit skill
- Reference files for security (OWASP Top 10:2025, ASVS 5.0, API Top 10, CWE Top 25),
  privacy/PII, database and API design, scalability and performance, UI/UX,
  accessibility (WCAG 2.2 AA), SEO, documentation, architecture and technical debt,
  deployment and operations, dependencies and supply chain, and launch readiness
- Universal engineering standards baseline: clean code, ISO/IEC 25010:2023,
  Twelve-Factor, repository conventions, testing discipline, interoperability RFCs,
  secure SDLC, NIST SP 800-63B Rev 4, observability, DORA
- `scripts/recon.py` — read-only repository inventory with ~90 pattern leads,
  git hotspot analysis, Conventional Commits and SemVer detection
- `assets/report-template.md` — fixed report structure for diffable repeat audits

[Unreleased]: https://github.com/escapingyouth/codebase-audit-skill/compare/v1.0.1...HEAD
[1.0.1]: https://github.com/escapingyouth/codebase-audit-skill/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/escapingyouth/codebase-audit-skill/releases/tag/v1.0.0
