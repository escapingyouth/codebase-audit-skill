# UI/UX Design

Finding ID prefix: `UX`

## Scope and honesty about it

Reading code reveals a real but partial view of UX. What it shows reliably: which states a component handles, whether the design system is coherent, what happens on error, how forms behave, whether the interface is responsive. What it cannot show: whether the information architecture matches users' mental models, whether the copy is clear, whether the visual hierarchy works, or whether anyone can complete the task. Those need screenshots, a running instance, or user testing.

Say this in the report. Then audit what the code genuinely answers — which is more than most audits bother with, because state coverage and design-system integrity are where most real UX defects live.

## State coverage — the highest-yield check

For every significant component and view, enumerate which of these are handled. Missing states are concrete, provable findings, not opinions:

| State | What to look for |
|-------|-----------------|
| **Loading** | Any indicator at all; skeletons matching final dimensions (cross-reference CLS in `scalability-performance.md`); no layout jump |
| **Empty** | First-run empty state distinguished from "no results for this filter". A blank table with no explanation is the most common finding in this domain |
| **Error** | User-comprehensible message, a retry path, and no raw exception text or status code surfaced to the user |
| **Partial** | Some data loaded, some failed — does the view render usefully or collapse entirely? |
| **Success** | Confirmation that an action took effect, not just the absence of an error |
| **Offline / stale** | Network failure handling; optimistic updates reconciled or rolled back |
| **Long content** | Overflow behavior with a 200-character name, 10 000 rows, a 50-item cart |
| **Zero-permission** | What a user without access to a feature sees — an error, or a coherent explanation |
| **Disabled / pending** | Submit buttons disabled during submission (double-submit is both a UX and a data-integrity bug) |

Grep for the render logic: a component with `if (loading)` and nothing for the error branch is a finding with a location.

## Design system coherence

- **Token usage vs hardcoded values.** Count hardcoded hex colours, pixel spacing values, and font sizes outside the token system. Scattered one-off values mean the interface will drift and a rebrand becomes a multi-week project. Report the concentrations with locations.
- **Spacing scale:** is there one, and does the code follow it, or are there `margin-top: 13px` values?
- **Typography:** how many distinct font sizes and weights actually appear in the codebase? More than roughly six sizes usually indicates no scale.
- **Component duplication:** three button implementations, two modal components, several bespoke dropdowns. Each divergence is a place inconsistency and accessibility bugs enter.
- **Dark mode / theming:** if supported, is it token-driven or a parallel set of hardcoded values? Are there hardcoded colours that break in the other theme?

## Interaction and forms

Forms are where UX failures cost the most money, and they're highly auditable from code:

- **Validation timing:** on submit only (frustrating for long forms), on every keystroke (validating an email as "invalid" while typing is hostile), or on blur with re-validation on submit (correct).
- **Error placement:** adjacent to the field, not only summarized at the top or in a toast that vanishes.
- **Preserved input:** does a failed submission clear the form? Does navigating away lose unsaved work without warning?
- **Field types and affordances:** `type="email"`, `type="tel"`, `inputMode`, `autocomplete`, `autocapitalize` — mobile keyboard behavior. Missing `autocomplete` also fails WCAG 1.3.5.
- **Destructive actions:** confirmation for irreversible operations, or undo. Prefer undo over confirmation dialogs where feasible; note either way.
- **Feedback latency:** any action taking more than roughly a second needs a progress indicator; more than a few seconds needs to be async with notification.
- **Optimistic updates** without rollback on failure — the UI claims success the server rejected.

## Responsive and cross-platform

- Breakpoints defined once vs. ad hoc media queries scattered through components.
- Mobile-specific problems visible in code: fixed widths, horizontal overflow, `100vh` on mobile (viewport-unit bug with browser chrome — `dvh` is the fix), hover-only interactions with no touch equivalent, tap targets below 24×24 CSS px (WCAG 2.5.8).
- Safe-area insets for notched devices; keyboard-avoidance on mobile forms.
- Print styles, if the product has anything users print (invoices, reports, tickets).

## Content and copy

- **Hardcoded user-facing strings** scattered through components rather than centralized — this is what makes localization a rewrite. If i18n exists, check for untranslated hardcoded strings that bypass it.
- **Error message quality.** Pull the actual strings. "Error: 500" and "Something went wrong" tell the user nothing actionable. Good errors say what happened, why, and what to do next. Quote the worst three offenders with locations — specific and unarguable.
- **Localization readiness beyond strings:** date, number, and currency formatting; RTL support (logical CSS properties vs `left`/`right`); layouts that break with longer German or Finnish text. The underlying standards — BCP 47 tags, CLDR data, ICU MessageFormat for pluralization, ISO 4217 currency — are in `engineering-standards.md` §6. Hardcoded English pluralization (`item(s)`) is the tell that none of this was considered.

## Trust and clarity signals

Worth checking pre-launch and usually absent:

- Where the product asks for money or personal data: is what will happen next stated? Hidden costs at the final step, unclear subscription terms, and pre-checked consent boxes are conversion killers and, in the EU, compliance problems (cross-reference `privacy-pii.md`).
- Onboarding: does a new user with an empty account see anything useful?
- Whether the user can find help, contact support, or recover an account (WCAG 3.2.6 Consistent Help overlaps here).

## Severity calibration

**Blocker:** a core journey unusable on mobile; a form that silently loses submitted data; a destructive action with no confirmation and no undo; an error state that leaves the user stuck with no path forward.

**High:** missing error states on primary flows; double-submit possible on payment or order creation; unhelpful errors on the main task; broken layout at common viewport widths.

**Medium:** missing empty states, design token drift, inconsistent component variants, validation timing.

**Low:** spacing inconsistencies, copy polish, minor visual divergence.

## Boundaries

Do not critique visual design from code — no claims about colour choices, aesthetic quality, or brand fit without seeing the rendered interface. If screenshots or a URL are available, ask for them and audit properly; if not, restrict findings to structure, state coverage, and behavior, and say so.

Frame IA and flow observations as questions. "Checkout is 5 steps with the shipping calculation on step 4 — was there a reason to defer it past the address entry?" invites the constraint you can't see. Asserting the flow is wrong without user data is guessing.
