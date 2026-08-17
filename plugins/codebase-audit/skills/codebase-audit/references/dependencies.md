# Dependencies & Supply Chain

Finding ID prefix: `DEP`

## Why this ranks higher than it used to

**Software Supply Chain Failures entered the OWASP Top 10:2025 as A03** — a new category expanding the old "Vulnerable and Outdated Components" to cover the whole ecosystem: dependencies, build systems, and distribution infrastructure. It has the fewest occurrences in the contributed data but **the highest average exploit and impact scores**, and it was the top concern in the community survey. OWASP notes the low incidence likely reflects that testing hasn't caught up rather than that the risk is small.

The practical consequence for the audit: don't stop at "run `npm audit`." CVE scanning finds known vulnerabilities in declared dependencies. It does not find malicious packages, compromised maintainers, tampered builds, or typosquats — which is where the highest-impact attacks now originate, frequently starting on a developer workstation and moving through CI into trusted environments.

## Inventory

Start with what's actually there:

- Every manifest and lockfile in the repo (there are usually more than expected — a nested frontend, a tools directory, a Dockerfile installing packages directly, a CI workflow pulling binaries).
- **Are lockfiles committed?** Absent lockfiles mean builds aren't reproducible and every install is a fresh roll of the dice on what gets pulled in. Blocker-adjacent for anything shipping to production.
- Direct vs. transitive count. A project with 30 direct and 1 400 transitive dependencies has a much larger attack surface than the manifest suggests — state both numbers.
- Runtime and language versions against their support windows. **An end-of-life runtime is a security finding**, not a debt item: no more patches. Check Node, Python, Ruby, PHP, Java, Go, .NET, and the base images.

## Known vulnerabilities

- Recommend the ecosystem tooling (`npm audit`, `pip-audit`, `govulncheck`, `cargo audit`, `bundler-audit`, OSV-Scanner, Dependabot/Renovate alerts, Snyk/Trivy) and **run it if the environment permits**. Report actual output, not guesses about what it would say.
- Triage what it returns — raw counts are not findings. For each high/critical: is the vulnerable code path actually reachable from this application? A prototype-pollution CVE in a build-time-only dependency is not the same risk as an RCE in the HTTP framework. Reachability analysis is what makes this section useful instead of noise.
- Check whether alerting exists: are Dependabot/Renovate/equivalent configured, and are the PRs being merged or piling up ignored? A dashboard of 200 unread alerts is a process finding.

## Supply chain integrity (A03 specifics)

- **Package sources:** are installs pinned to official registries, or is there a mirror, a private registry, or a Git/URL dependency? Git dependencies pinned to a branch rather than a commit SHA can change under you silently.
- **Typosquatting and slopsquatting:** scan the direct dependency list for names that are near-misses of popular packages, packages with very low download counts doing something important, or packages that don't appear to exist upstream. AI-generated code has made hallucinated package names a live attack vector — worth an explicit look at recently added dependencies.
- **Install-time scripts:** `postinstall`/`preinstall` hooks in dependencies execute arbitrary code on developer machines and in CI. Check whether `--ignore-scripts` is used, and whether any direct dependency relies on them.
- **Maintainer risk on load-bearing dependencies:** single-maintainer packages, no releases in years, archived repositories, or ownership recently transferred. Focus on the ones in the critical path (auth, crypto, payments, serialization) rather than every leaf.
- **Vendored and forked dependencies** with local patches: they block upgrades permanently and silently miss security releases. Each is a finding.
- **Build and distribution integrity:** artifacts signed or checksummed, build provenance/SBOM generated (SLSA, CycloneDX, SPDX), CI actions pinned to SHAs, no unpinned `curl | bash` in build steps. Cross-reference `deployment-ops.md` — report once, reference from the other.
- **Provenance frameworks:** SLSA levels, OpenSSF Scorecard, and SSDF supply-chain practices are summarized in `engineering-standards.md` §7 — recommend Scorecard for any open-source or dependency-critical repo, since it produces evidence rather than opinion.
- **Base images:** pinned by digest, from a trusted source, scanned, and rebuilt regularly. An image pinned by digest and never rebuilt accumulates unpatched OS CVEs — pinning solves reproducibility, not staleness.

## Health and maintenance

- **Staleness:** how far behind are major dependencies? Distinguish "one minor behind" from "three majors behind, upgrade path now spans breaking changes in four libraries." The second is a compounding debt item and belongs in the `DEBT` list too.
- **Abandoned dependencies:** no commits or releases in 2+ years on something load-bearing, or an explicitly deprecated package still in use. Name the replacement in the finding — that's what makes it actionable.
- **Duplication:** multiple libraries doing the same job (two HTTP clients, three date libraries, two state managers), or the same library at multiple versions in one lockfile. Bundle cost plus cognitive cost plus a wider patch surface.
- **Heavyweight dependencies for trivial use:** an entire framework for one utility function. Frontend-relevant (bundle size, cross-reference `scalability-performance.md`) and supply-chain-relevant (attack surface).
- **Upgrade policy:** is there one? Renovate/Dependabot configured with a merge cadence, or a big-bang upgrade once a year that everyone dreads?

## Licensing

Frequently skipped and occasionally expensive:

- Copyleft licenses (GPL, AGPL) in a proprietary product — AGPL in a network-served application is the one that surprises people, and it's a genuine legal issue, not a nit.
- Missing, ambiguous, or custom licenses on dependencies.
- The project's own `LICENSE` file, and whether it's compatible with what it depends on.
- Attribution requirements (BSD, Apache-2.0 NOTICE files) unmet.

Recommend a license scanner and legal review for anything commercial. Flag, don't adjudicate.

## Severity calibration

**Blocker:** known-exploited vulnerability in a reachable path (check CISA KEV); a compromised, malicious, or typosquatted package present; end-of-life runtime with unpatched known CVEs; no lockfile on a production deployment; AGPL dependency in a proprietary distributed product.

**High:** critical/high CVEs in reachable code paths; abandoned dependency handling auth, crypto, or payments; unpinned CI actions with access to secrets; install scripts running unreviewed in CI.

**Medium:** stale majors with a clear upgrade path; duplicate libraries; no automated dependency alerting; unscanned base images.

**Low:** minor version drift, oversized dependencies with small bundle impact, cosmetic license attribution gaps.

## Boundaries

Do not report CVE numbers or affected version ranges from memory — they change constantly and a wrong CVE reference discredits the whole section. Either run a scanner and report its output, or state that a scan is required and specify which tool.

Do not upgrade anything as part of the audit. Recommend an ordered upgrade sequence (security-critical first, then blocking-other-upgrades, then routine) and note where breaking changes are expected.
