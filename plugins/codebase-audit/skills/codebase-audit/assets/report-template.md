# Codebase Audit — [Project Name]

**Date:** [YYYY-MM-DD]
**Scope:** [repository/paths audited, and the commit SHA or branch]
**Surface:** [backend / frontend / full stack]
**Stage:** [pre-launch / post-launch / due diligence]
**Standards applied:** OWASP Top 10:2025 · OWASP ASVS 5.0 (Level [1/2/3]) · OWASP API Security Top 10 (2023) · CWE Top 25 (2025) · WCAG 2.2 AA · NIST SP 800-63B Rev 4 · Core Web Vitals · ISO/IEC 25010:2023 · Twelve-Factor · SemVer 2.0.0 · RFC 9457 / RFC 9110 / RFC 3339 · [applicable privacy regimes]

---

## Verdict

> **[Ready / Ready with conditions / Not ready]**
>
> [Two or three sentences: the single most important thing the reader needs to know,
> and what would change the verdict.]

| | Blocker | High | Medium | Low | Question |
|---|---|---|---|---|---|
| **Count** | 0 | 0 | 0 | 0 | 0 |

**Must fix before launch:** [ordered list of Blocker IDs with one-line descriptions and effort, or "none"]

**If you only do three things:** [the three highest-leverage fixes across all domains]

---

## Coverage and limits

**Audited:** [what was actually read — which directories, which subsystems, at what depth]

**Not audited:** [what was out of scope and why]

**Cannot be determined from code** — these need runtime access, tooling, or an answer from the team:
- [e.g. field Core Web Vitals — requires CrUX/PageSpeed Insights on the deployed site]
- [e.g. backup configuration — not present in the repo, may be platform-managed]
- [e.g. WAF/ingress rate limiting]

**Open questions for the team:** [numbered list; each `Question` finding referenced here]

---

## What's working

[Two to five specific, located observations. Not filler — if the migration setup is
clean or the payments module is well tested, say so with a path. Omit this section
rather than padding it.]

---

## Findings

Severity: **Blocker** (do not launch) · **High** (launch only with an owned, dated plan) ·
**Medium** (this quarter) · **Low** (backlog) · **Question** (needs an answer)

### 1. Architecture & code quality — `ARCH`

#### ARCH-01 · [Severity] · [One-line title]
**Location:** `path/to/file.ext:LINE-LINE`
**Standard:** [principle or standard reference, where one applies]
**Evidence:**
```[lang]
[the actual code]
```
[What the code does and why it's a problem.]
**Impact:** [Consequence in terms the team cares about — user harm, incident risk, velocity cost.]
**Fix:** [Specific and actionable. Name the pattern, the file, the change.]
**Effort:** [S ≤ half a day / M ≤ 3 days / L > 3 days]

### 2. Security — `SEC`
### 3. Privacy & PII — `PRIV`
### 4. Database & API design — `DATA` / `API`
### 5. Scalability — `SCALE`
### 6. Performance & speed — `PERF`
### 7. UI/UX design — `UX`
### 8. Accessibility — `A11Y`
### 9. SEO — `SEO`
### 10. Documentation — `DOC`
### 11. Technical debt — `DEBT`
### 12. Deployment & operations — `DEPLOY`
### 13. Dependencies & supply chain — `DEP`
### 14. Launch readiness & blockers — `LAUNCH`
### 15. Engineering standards & conventions — `ARCH` / `TEST`

[Clean code, conventions, testing discipline, interoperability, and secure-SDLC process findings
that don't belong to a single domain above. Keep this section proportionate — craft findings
support the risk findings, they don't outrank them.]

[Omit any section that is out of scope, with a one-line note explaining why —
e.g. "SEO: not applicable, no publicly indexable surface." Do not delete the
heading silently; the reader needs to know it was considered.]

---

## Remediation sequence

Ordered for dependency and leverage, not by severity alone.

| Order | ID | Finding | Severity | Effort | Blocks |
|---|---|---|---|---|---|
| 1 | SEC-03 | [title] | Blocker | S | launch |
| 2 | | | | | |

**Before launch:** [IDs]
**First sprint after:** [IDs]
**Backlog:** [IDs]

---

## Residual risk

If the High findings are not addressed before launch, the accepted risks are:

- **[Finding ID]** — [what will plausibly happen, and what monitoring or mitigation
  reduces it in the meantime]

---

## Recommended follow-ups

Work this audit could not perform:

- [ ] Dependency vulnerability scan — [specific tool for this ecosystem]
- [ ] Penetration test on [the areas with the most severe findings]
- [ ] Keyboard and screen reader testing on [critical journeys]
- [ ] Load test against [the identified ceiling]
- [ ] Field Core Web Vitals via PageSpeed Insights / Search Console
- [ ] Restore-from-backup drill
- [ ] Legal review of [privacy/licensing items]
