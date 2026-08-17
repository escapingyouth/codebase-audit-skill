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
python3 scripts/validate.py       # repo-specific checks
claude plugin validate .          # official manifest schema
```

Run **both**. `validate.py` covers what the schema cannot know — version sync between the
two manifests, reference files existing, every recon regex compiling, links resolving.
`claude plugin validate` covers the reverse: it is the same schema the installer applies,
so it catches manifest errors that would otherwise surface only as a failed install.

## Manifest rules that bite

**Plugin `source` must start with `./`.** The marketplace entry's `source` is
`./plugins/codebase-audit`, resolved from the repository root — not from the
`.claude-plugin/` directory that contains `marketplace.json`. A bare name is rejected at
install with `plugins.0.source: Invalid input`.

The [marketplace documentation](https://code.claude.com/docs/en/plugin-marketplaces)
describes a `metadata.pluginRoot` shortcut that appears to allow `"source": "codebase-audit"`.
It does not: as of Claude Code 2.1.232 `pluginRoot` only prepends to an already
`./`-prefixed path, and a bare string fails schema validation before `pluginRoot` is ever
applied. This repository therefore uses one explicit path and no `pluginRoot`. Don't
reintroduce it — `validate.py` warns if you do.

## Testing a change

```bash
/plugin marketplace add .          # from the repo root, in Claude Code
/plugin install codebase-audit@codebase-audit-marketplace
/reload-plugins
```

If you have previously installed from the published marketplace, refresh the cached
catalog first with `/plugin marketplace update codebase-audit-marketplace`, otherwise you
are testing the last published manifest rather than your working copy.

Then run the skill against a repository you know well. Ground truth is the only way to
tell whether a change improved accuracy or just added volume.
