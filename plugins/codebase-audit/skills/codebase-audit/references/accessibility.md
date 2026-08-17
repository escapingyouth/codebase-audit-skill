# Accessibility

Finding ID prefix: `A11Y`

## Standards baseline (verified August 2026)

**Audit against WCAG 2.2 Level AA.** It has been the W3C Recommendation since October 2023 and was adopted as **ISO/IEC 40500:2025** in October 2025. It is backward compatible with 2.1 — no criteria were removed — and adds 9 success criteria.

**WCAG 3.0 is not a compliance target.** It remains a Working Draft (most recent publication March 2026), reorganized into roughly 174 requirements with a Bronze/Silver/Gold model replacing A/AA/AAA. Candidate Recommendation is projected for Q4 2027 and final Recommendation no earlier than 2028. Mention it only as forward context; auditing against it would be malpractice.

Accessibility is also now a first-class quality attribute under **ISO/IEC 25010:2023**, which added *inclusivity* as a subcharacteristic of interaction capability — useful framing when a team treats accessibility as optional polish.

**Legal context** — state it, but note that legal advice is outside scope and the team should confirm which regime applies:
- **ADA Title II** (US public entities): WCAG 2.1 AA, with an April 2026 compliance deadline.
- **Section 508** (US federal): WCAG 2.1 AA.
- **European Accessibility Act**: in force since June 2025, referencing WCAG 2.1/2.2 via EN 301 549.
- Some jurisdictions (California among them) are moving to 2.2. Auditing to 2.2 AA satisfies 2.1 AA as well, which is why it's the right target.

## The 9 new criteria in WCAG 2.2

These are the ones most likely to be missed, because most component libraries and older audits predate them:

| Criterion | Level | What to check in code |
|-----------|-------|----------------------|
| **2.4.11 Focus Not Obscured (Minimum)** | AA | Sticky headers/footers, cookie banners, and floating toolbars hiding the focused element. Check `position: fixed`/`sticky` elements against `scroll-margin` on focusable content |
| **2.4.12 Focus Not Obscured (Enhanced)** | AAA | Stricter version — note only |
| **2.4.13 Focus Appearance** | AAA | Focus indicator size and contrast — note only |
| **2.5.7 Dragging Movements** | AA | Any drag interaction (reorderable lists, sliders, kanban, map panning) needs a single-pointer alternative — buttons, a select, keyboard support |
| **2.5.8 Target Size (Minimum)** | AA | Interactive targets at least 24×24 CSS px, or adequately spaced. Icon buttons, close buttons, table row actions, and pagination links are the usual failures |
| **3.2.6 Consistent Help** | A | Help/contact/chat mechanisms appear in the same relative order across pages |
| **3.3.7 Redundant Entry** | A | Don't ask for the same information twice in a process — auto-populate or offer selection. Multi-step checkouts and signup flows commonly fail |
| **3.3.8 Accessible Authentication (Minimum)** | AA | No cognitive function test (puzzle, memory task, transcription) without an alternative. **Blocking paste into password or OTP fields fails this** — a very common, easily-fixed finding, and it independently violates NIST SP 800-63B Rev 4, which made paste a normative requirement (`engineering-standards.md` §8). Report once, cite both. CAPTCHAs need an accessible alternative |
| **3.3.9 Accessible Authentication (Enhanced)** | AAA | Note only |

## Audit method

Work through the POUR principles against the actual components. Prioritize the critical user journeys — signup, login, checkout, the primary task — over exhaustive page coverage. An inaccessible checkout is a business problem; an inaccessible footer link is a ticket.

### Perceivable

- **1.1.1 Non-text Content:** every `<img>` has `alt`; decorative images have `alt=""` (not a missing attribute, and not a filename or "image of"); icon-only buttons have accessible names; SVGs have `role="img"` + `<title>` or `aria-label`; charts and data visualizations have a text alternative or accessible data table. Background images conveying information fail.
- **1.2 Media:** captions for prerecorded video (1.2.2, AA), audio description (1.2.5, AA), transcripts. Autoplaying media with sound also implicates 1.4.2.
- **1.3.1 Info and Relationships:** semantic HTML rather than styled `<div>`s. Check: heading hierarchy (single `h1`, no skipped levels — inspect the rendered order, not the CSS classes), lists marked up as lists, tables with `<th>` and `scope`, `<caption>` on data tables, `<fieldset>`/`<legend>` on radio and checkbox groups, form labels programmatically associated (`<label for>` or `aria-labelledby` — placeholder text is not a label).
- **1.3.5 Identify Input Purpose:** `autocomplete` attributes on name, email, address, and payment fields.
- **1.4.3 Contrast (Minimum):** 4.5:1 for normal text, 3:1 for large text (≥18.66px bold or ≥24px). Check the design tokens and CSS variables rather than sampling screenshots — grey-on-white body text and low-contrast placeholder/disabled/error text are the usual failures. Note that APCA is exploratory and not normative.
- **1.4.11 Non-text Contrast:** 3:1 for UI component boundaries, focus indicators, icons conveying meaning, and chart elements.
- **1.4.4 Resize Text / 1.4.10 Reflow:** usable at 200% zoom and at 320 CSS px width without two-dimensional scrolling. Fixed pixel heights on text containers and `user-scalable=no` in the viewport meta tag both fail.
- **1.4.12 Text Spacing:** no clipping when line height, letter, and word spacing are increased.
- **1.4.13 Content on Hover or Focus:** tooltips and popovers dismissible, hoverable, and persistent.

### Operable

- **2.1.1 Keyboard:** every interaction reachable and operable by keyboard. The highest-yield check in this entire domain: **`onClick` on a `<div>` or `<span>`** — not focusable, not activatable by Enter/Space, no role. Grep for it, then read each hit.
- **2.1.2 No Keyboard Trap** and **2.4.3 Focus Order:** modals must trap focus while open, restore it to the trigger on close, and be dismissible with Escape. Check the modal, drawer, dropdown, and date-picker implementations specifically — this is where custom components fail.
- **2.4.7 Focus Visible:** `outline: none` without a replacement indicator is a straightforward AA failure. Grep for it.
- **2.4.1 Bypass Blocks:** a skip link, or landmark regions (`<main>`, `<nav>`, `<header>`, `<footer>`) that make bypass possible.
- **2.4.2 Page Titled** and **2.4.4 Link Purpose:** unique descriptive `<title>` per route (SPAs often never update it — check the router); no "click here"/"read more" links without context.
- **2.2.1 Timing Adjustable / 2.2.2 Pause, Stop, Hide:** session timeouts warnable and extendable; carousels and animations pausable.
- **2.3.1 Three Flashes** and **2.3.3 Animation from Interactions:** `prefers-reduced-motion` respected on parallax, autoplay, and transition-heavy interfaces.
- **2.5.3 Label in Name:** the accessible name of a control contains its visible label text (matters for voice control).

### Understandable

- **3.1.1 Language of Page:** `<html lang>` present and correct — a one-line fix, frequently missing.
- **3.2 Predictable:** no context change on focus or input; consistent navigation.
- **3.3.1 Error Identification / 3.3.2 Labels or Instructions / 3.3.3 Error Suggestion:** errors identified in text (not colour alone), associated with the field (`aria-describedby`), announced to screen readers (`role="alert"` or a live region), and suggesting a correction. Required fields indicated in text, not only with a red asterisk.
- **3.3.4 Error Prevention:** for legal, financial, or data-deleting actions — reversible, checked, or confirmed.

### Robust

- **4.1.2 Name, Role, Value:** custom components expose correct roles and states. Check `aria-expanded` on disclosures, `aria-selected` on tabs, `aria-checked` on custom checkboxes, `aria-current` on active nav items, `aria-invalid` on failed fields, `aria-modal` and `role="dialog"` on modals.
- **4.1.3 Status Messages:** async results — "saved", "3 results found", "added to cart", toast notifications, loading states — announced via `aria-live` regions. Almost universally missing in SPAs and worth reporting.
- **ARIA correctness:** invalid roles, `aria-labelledby` pointing at nonexistent IDs, `aria-hidden="true"` on focusable elements (a trap for screen reader users), redundant roles on semantic elements. Prefer native HTML over ARIA — an `aria-*` reimplementation of `<button>` is a finding in itself.

## Practical notes

**Check the component library first.** In a design-system codebase, one fix to `Button` or `Modal` resolves hundreds of instances. Audit the primitives, then spot-check consumers. Report it as one finding with the systemic scope stated, not two hundred findings.

**Test setup is a finding too.** Absence of `axe-core`/`jest-axe`/`eslint-plugin-jsx-a11y` in the pipeline means regressions will keep arriving. Recommend automated checks in CI *and* state plainly that automation catches roughly a third of WCAG issues — the rest needs keyboard-only and screen reader testing (NVDA+Firefox, VoiceOver+Safari, at minimum).

## Severity calibration

**Blocker:** a critical journey (signup, login, checkout, core task) unusable by keyboard or screen reader. Paste blocked on password fields (3.3.8). CAPTCHA with no alternative. Form errors invisible to assistive technology. A modal that traps focus with no escape.

**High:** systemic failures in shared components; contrast failures on body text or primary CTAs; missing labels on primary forms; missing `lang`; new-in-2.2 criteria failing on primary flows.

**Medium:** heading hierarchy, missing live regions on non-critical status, target size on secondary controls, missing skip link.

**Low:** decorative image alt values, AAA criteria, minor ARIA redundancy.

## Boundaries

State clearly that static review does not substitute for assistive-technology testing, and that no automated or code-level audit can certify conformance. Never claim the product "is WCAG 2.2 AA compliant" — report which criteria the code appears to satisfy and which it appears to violate, with locations. Conformance claims require manual testing and, if legally material, a formal audit and an accessibility conformance report (ACR/VPAT).
