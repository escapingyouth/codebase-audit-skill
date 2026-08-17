# Pre-Launch Blockers & Launch Readiness

Finding ID prefix: `LAUNCH`

This domain synthesizes rather than discovers. Most blockers surface in the other twelve; this reference exists to (a) catch launch-specific gaps nobody else owns, and (b) convert the findings into a decision the requester can act on.

## The gate

Answer one question directly: **can this ship?** Give one of three verdicts and never hedge between them.

- **Ready** — no Blockers. High findings have owners and dates.
- **Ready with conditions** — a specific, enumerated list of fixes, each with effort. Everything else can follow.
- **Not ready** — one or more Blockers that cannot be mitigated before the target date.

Then state what would change the verdict. A verdict without a path is a complaint.

If the team has already committed to a launch date that the blocker list makes unrealistic, say so plainly and give the honest sequence. Softening it doesn't move the date; it just moves the discovery to launch day.

## Launch-specific checks

These belong to nobody else and are routinely missed:

**Legal and commercial presence**
- Terms of service and privacy policy exist, are linked, and describe what the product actually does (cross-reference `privacy-pii.md`).
- Cookie consent for EU/UK users, wired before non-essential trackers fire.
- Licenses for all dependencies compatible with commercial distribution (`dependencies.md`).
- Age gating and children's-data handling if minors can plausibly reach the product.
- Accessibility statement, where a legal regime applies (`accessibility.md`).

**Money paths**, if the product takes payment
- Live vs test keys correctly separated, with test keys unable to reach production.
- Webhook handlers verify signatures, are idempotent, and handle out-of-order and replayed events.
- Failed-payment, refund, chargeback, and subscription-cancellation paths implemented — not just the happy path.
- Tax and currency handling, if applicable.
- Reconciliation: can the team prove what was charged and what was delivered?

**Communications**
- Transactional email/SMS deliverability: SPF, DKIM, DMARC configured; sending domain warmed; a real reply-to.
- Every transactional message the product sends actually exists and renders — password reset is the one that's broken most often, and it's discovered by locked-out users.
- Unsubscribe handling for anything marketing-classified.

**Support and recovery**
- A path for a user to get help, and a path for the team to receive it.
- Account recovery that works: password reset, email change, locked-out user, deleted-by-mistake.
- An admin capability to investigate a user's problem without direct database access — its absence means every support ticket becomes an engineer's afternoon.

**Day-one operations**
- Alerting routed to a human who is actually reachable during launch (`deployment-ops.md`).
- A rollback that has been executed at least once, not just documented.
- A named incident owner for launch day and a decision rule for rolling back.
- Load expectation stated and sanity-checked against known ceilings (`scalability-performance.md`).
- Analytics wired up well enough to tell whether launch worked — and no more PII than needed (`privacy-pii.md`).

**Content and correctness**
- No placeholder text, lorem ipsum, TODO copy, test data, or debug UI reachable in production.
- No staging or localhost URLs in production config, emails, canonical tags, or structured data.
- Error pages (404, 500) exist and are branded, with a route back.
- Favicon, share preview images, and page titles present — cheap, visible, and always noticed when missing.

## Building the verdict

1. **Collect every Blocker** across all domains into one ordered list. Order by risk, then by effort — a Blocker fixable in an hour goes first regardless of severity within the tier.
2. **Attach effort** (S ≤ half a day, M ≤ 3 days, L > 3 days) and, where known, a dependency between fixes.
3. **State the residual risk** of launching with the High findings unfixed. This is the part executives actually read: "Launching without rate limiting on login means credential-stuffing attempts will succeed against users with reused passwords; the mitigation is monitoring plus forced reset if abuse appears."
4. **Give the one-sprint list** — if the team can only do three things, which three most reduce risk? This is the most-used section of any audit report. Choose across domains, not the top three of one.

## Post-launch framing

When the product is already live, the gate becomes a risk register instead. Same findings, different presentation:

- What is being exploited or degraded **right now** (fix this week)?
- What accumulates silently — data corruption, unpatched CVEs, PII in logs — where every day of delay increases cleanup cost?
- What limits the next two quarters of the roadmap?

Note that some fixes get harder after launch: schema changes need migrations with live data, API changes need versioning, and URL changes need redirects. Flag the findings whose cost is actively growing so they get prioritized ahead of things that will cost the same next quarter.

## Severity calibration

`LAUNCH` findings inherit severity from the underlying issue. Reserve original `LAUNCH` Blockers for gaps genuinely specific to shipping: no rollback path, no incident owner, no support channel, test payment keys in production config, a broken password-reset flow.

## Boundaries

The verdict is a technical readiness assessment, not a business decision. Teams launch with known risk deliberately and often correctly — an MVP with a documented, monitored gap can be the right call. State the risk accurately and let the people who own the tradeoff make it. Recommending indefinite delay for a Medium finding is how audits get ignored.

Equally: do not soften a Blocker because the date is close. The audit's only value is that it says the true thing before launch day rather than after.
