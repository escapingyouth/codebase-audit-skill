# Contributing

## Ground rules

1. **One change per pull request.** Small and reviewable.
2. **Bump the version in both manifests** — `.claude-plugin/marketplace.json` and
   `plugins/codebase-audit/.claude-plugin/plugin.json`. A mismatch installs stale
   with no error.
3. **Update `CHANGELOG.md`** under `Unreleased`.
4. **Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/).**

## Standards claims must be verifiable

Every standard cited in a reference file needs a version and a date. Standards move —
OWASP Top 10 changed in 2025, WCAG 2.2 became ISO/IEC 40500:2025, NIST SP 800-63B Rev 4
inverted two decades of password advice, RFC 7807 was obsoleted by RFC 9457. If you add
or update a citation, verify it against the primary source and note when you checked.

## Adding a domain

Four steps, and step 3 is the one people miss:

1. Create `references/<domain>.md` following the anatomy in the skill README
2. Add a row to the routing table in `SKILL.md`
3. Add the matching section to `assets/report-template.md` **in the same position** —
   the validator does not check this alignment, and a mismatch means the auditor works
   in one order and writes the report in another
4. Cross-reference from any overlapping domain so findings get reported once

## Adding recon patterns

Patterns in `scripts/recon.py` produce *leads*, not findings. A noisy pattern costs the
auditor attention and erodes trust in the whole output. Before adding one:

- Test it against a real repository, not just a synthetic example
- Keep the false-positive rate low enough that a human will read every hit
- Write the `note` field so it says what to check, not what is wrong

Run the validation locally before pushing:

```bash
python3 scripts/validate.py
```

## Testing a change

```bash
/plugin marketplace add .          # from the repo root, in Claude Code
/plugin install codebase-audit@codebase-audit-marketplace
/reload-plugins
```

Then run the skill against a repository you know well. Ground truth is the only way to
tell whether a change improved accuracy or just added volume.
