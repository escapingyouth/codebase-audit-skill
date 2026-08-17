# SEO

Finding ID prefix: `SEO`

Only audit this domain when the product has publicly indexable pages. A dashboard behind a login, an internal tool, or a mobile app backend has no SEO surface — say so in one line and move on rather than manufacturing findings. For a product with a marketing site plus an authenticated app, audit the marketing surface and confirm the app is correctly excluded from indexing.

## What changed (context as of August 2026)

Technical SEO now has two audiences: traditional crawlers, and AI answer engines (Google AI Overviews, ChatGPT Search, Perplexity, Gemini, Claude) that retrieve, summarize, and cite. The underlying hygiene is largely the same — crawlability, clean HTML, structured data — but the weighting has shifted: **structured data moved from rich-result decoration to a primary signal for how AI systems interpret and cite a page.** Audit it as foundational, not as polish.

The AI-facing layer is variously called AEO, GEO, or LLM SEO; they refer to the same practice. `llms.txt` is an emerging convention, not a standard — adoption is inconsistent and evidence of traffic impact is weak. Report it as an optional, cheap addition, not as a gap. Do not oversell it.

## Priority order

Audit in this order; findings higher in the list block the value of everything below them.

### 1. Visibility blockers

Nothing else matters until these are clean:

- `robots.txt` exists, returns 200, and doesn't block critical paths. Check for a staging `Disallow: /` that shipped to production — it happens, it's catastrophic, and it's a one-line fix.
- No stray `noindex` on pages that should rank — check both the meta tag and the `X-Robots-Tag` header, and check framework-level defaults in the page config.
- HTTPS everywhere, with HTTP redirecting.
- A sitemap that exists, is referenced in `robots.txt`, is auto-generated (not hand-maintained and stale), and contains only canonical, indexable URLs.
- The authenticated app correctly excluded from indexing, and no private URLs in the sitemap.

### 2. Indexation health

- **Canonical tags:** present, self-referencing by default, absolute URLs. Look for the common bug of a hardcoded canonical (localhost, staging domain, or one page's URL) applied via a shared layout to every page.
- Duplicate content across `www`/non-`www`, trailing-slash variants, uppercase URLs, and query-parameter permutations (filters, tracking, session IDs) — one canonical host, enforced by redirect.
- Redirect chains and loops; 302 used where 301 is meant.
- Pagination handled coherently; faceted navigation not generating infinite crawlable URL space.
- Orphan pages with no internal links.
- `hreflang` correctness if multi-locale — reciprocal, self-referencing, valid codes.

### 3. Rendering — the highest-yield technical check

**Is the content in the initial HTML?** Many crawlers and most AI retrievers do not execute JavaScript, wait for client-side fetches, or scroll. If a page's copy, links, headings, metadata, and structured data only appear after hydration, it can be treated as a thin shell.

In the code, check: does the framework render this route server-side, statically, or client-side? Is critical content behind `useEffect`-driven fetching? Is the navigation client-side only, with no crawlable `<a href>`? Is content hidden behind tabs, accordions, or infinite scroll with no paginated URLs? The fix is usually SSR/SSG on marketing and content routes — name the specific routes rather than making a blanket recommendation.

### 4. Core Web Vitals

LCP ≤ 2.5s, INP ≤ 200ms, CLS ≤ 0.1 at the 75th percentile of field data. These feed page-experience signals. Do not duplicate findings — audit the causes in `scalability-performance.md` and cross-reference the IDs here.

### 5. Structured data

- Is there any JSON-LD at all? Which types, and do they match page intent — `Organization` and `WebSite` sitewide, plus `Product`, `Article`, `FAQPage`, `BreadcrumbList`, `LocalBusiness`, `SoftwareApplication`, `HowTo` as appropriate.
- Is it generated from the same data the page renders, or hand-written and liable to drift? Drift between schema and visible content is a spam signal, not just an inaccuracy.
- Required properties present; `sameAs` links for entity disambiguation; `dateModified` accurate and actually updated.
- Note that Google restricted FAQ rich results to government and health sites in late 2025 — FAQ schema still aids AI extraction but no longer earns the SERP feature for most sites. Don't recommend it as a rich-result play.
- Recommend validating with the Rich Results Test and Schema.org validator; state that as a follow-up action rather than asserting validity.

### 6. On-page fundamentals

- One `<h1>` per page, sensible heading hierarchy (overlaps WCAG 1.3.1 — cross-reference rather than duplicating).
- Unique `<title>` and meta description per route. In SPAs, verify the router actually updates them — a single static title across all routes is a common and consequential finding.
- Open Graph and Twitter card tags for share previews.
- Descriptive internal link anchor text; image `alt` text (again overlapping accessibility, and it's the same fix).
- URL structure: readable, stable, lowercase, hyphenated, no session IDs or deep nesting.
- `dateModified`/`datePublished` accurate and machine-readable on content pages.

### 7. AI search readiness (optional layer)

Frame as opportunity, not compliance:

- **AI crawler policy is a deliberate decision, not a default.** Does `robots.txt` address `GPTBot`, `ClaudeBot`, `PerplexityBot`, `OAI-SearchBot`, `Google-Extended`? Blocking them removes the site from AI answers; allowing them permits training and retrieval use. The finding is that nobody decided — surface it to the business, don't decide for them. Note that user-agent strings are trivially spoofed, so robots.txt is a request, not enforcement; edge-level controls are needed if the intent is to actually block.
- Content structured for extraction: a direct answer near the top of the page, clear headings, self-contained sections that make sense quoted out of context.
- Entity consistency: the same organization name, description, and `sameAs` links across the site and structured data.
- `llms.txt` at the root — cheap to add, unproven, optional.

## Severity calibration

**Blocker:** production `Disallow: /` or sitewide `noindex`; canonical tags pointing at staging or a single wrong URL sitewide; a content site rendering entirely client-side with nothing in the HTML — all of these mean zero organic visibility, and all are pre-launch stoppers on a site whose business depends on search.

**High:** no sitemap; duplicate content across host variants with no canonical strategy; missing or static titles across all routes; no structured data on a content or commerce site.

**Medium:** thin metadata on secondary pages, redirect chains, missing Open Graph tags, no breadcrumb schema.

**Low:** URL cosmetics, `llms.txt` absence, minor anchor-text improvements.

## Boundaries

Rankings cannot be audited from code. Report technical readiness only — never predict ranking positions, traffic numbers, or the effect of a fix on either. Keyword strategy, content quality, backlinks, and E-E-A-T are outside what a codebase reveals; note them as adjacent work if relevant.

Live-crawl checks (indexation status, Search Console coverage, actual CrUX data, log-file analysis of what crawlers fetch) require access the audit doesn't have. List them as recommended follow-ups with the specific tool for each.
