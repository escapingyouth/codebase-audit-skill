# Scalability & Performance

Finding ID prefixes: `SCALE` (capacity and growth), `PERF` (latency and speed)

The distinction matters for triage: a `PERF` finding hurts users now, a `SCALE` finding hurts users at 10x. Both are real; they belong in different sprints.

## Frontend performance — Core Web Vitals

**Current thresholds (verified August 2026).** All three are field metrics from the Chrome User Experience Report, evaluated at the **75th percentile** over a rolling 28-day window. A URL passes only when at least 75% of real page views hit "good."

| Metric | Good | Poor above | Measures |
|--------|------|-----------|----------|
| **LCP** Largest Contentful Paint | ≤ 2.5 s | 4.0 s | Loading |
| **INP** Interaction to Next Paint | ≤ 200 ms | 500 ms | Responsiveness |
| **CLS** Cumulative Layout Shift | ≤ 0.1 | 0.25 | Visual stability |

**INP replaced First Input Delay in March 2024.** Any checklist mentioning FID is out of date. INP is the most commonly failed vital — it measures the worst-case interaction across the whole session, not just the first — so weight it accordingly in the audit.

**Critical boundary: these cannot be measured from source code.** A static audit identifies *causes* that predict poor vitals; it cannot report a score. Say this explicitly in the report and recommend PageSpeed Insights / CrUX / Search Console for the actual field numbers. Never state a metric value that wasn't measured.

**Code-level causes of LCP failure:**
- The hero image or heading blocked behind client-side data fetching — a spinner-first render guarantees a late LCP.
- No `priority`/`fetchpriority="high"` or preload on the LCP image; the LCP image lazy-loaded (`loading="lazy"` above the fold is a self-inflicted wound).
- Unoptimized images: no WebP/AVIF, no responsive `srcset`/`sizes`, full-resolution originals served to mobile.
- Render-blocking CSS and synchronous third-party scripts in `<head>`.
- Web fonts without `font-display: swap` and without preload; large font files, no subsetting.
- Client-side rendering where SSR/SSG/ISR is available and appropriate.

**Code-level causes of INP failure:**
- Long tasks: heavy synchronous work in event handlers, large list rendering without virtualization, expensive computation on every keystroke without debounce.
- No yielding to the main thread (`scheduler.yield`, `setTimeout` chunking) in long loops.
- Large hydration payloads; every component client-side when most could be server components.
- Analytics, tag managers, chat widgets, and A/B test scripts loaded synchronously on the main thread — usually the single largest INP contributor and the one nobody owns.
- Unnecessary re-renders: missing memoization on expensive subtrees, context providers whose value is recreated every render, state lifted so high that a keystroke re-renders the page.

**Code-level causes of CLS failure:**
- `<img>`, `<video>`, `<iframe>`, and ad slots without `width`/`height` or `aspect-ratio`.
- Content injected above existing content: banners, cookie notices, promo bars.
- Fonts swapping with mismatched fallback metrics (no `size-adjust`/`ascent-override`).
- Skeletons whose dimensions differ from the loaded content.

**Bundle and asset delivery:**
- Total JS shipped, and whether route-level code splitting exists. Check the bundle analyzer output if present; otherwise check for dynamic `import()` and the framework's splitting defaults.
- Barrel-file imports (`import { x } from './components'`) pulling entire directories into a bundle.
- Heavy libraries where a lighter path exists: full `lodash` over per-method imports, `moment` over `date-fns`/`Temporal`, an entire chart library for one sparkline, icon libraries imported wholesale.
- Duplicate dependencies at different versions in one bundle.
- Caching and compression: immutable `Cache-Control` on hashed assets, Brotli/gzip, CDN in front of static assets.
- Waterfalls: sequential dependent fetches that could be parallel or colocated; over-fetching a full object for one field.

## Backend performance

- **Database access** is the usual culprit — see `data-api.md` for N+1, missing indexes, unbounded queries. Cross-reference rather than duplicating findings.
- **Caching:** is there any layer (HTTP, application, query, CDN)? Where present, check invalidation strategy — a cache with no invalidation path is a correctness bug, and a cache keyed without the tenant is a data-leak bug (report that one under `security.md`).
- **Synchronous work in the request path** that belongs in a queue: email sending, PDF/report generation, image processing, third-party API calls, webhook delivery. Look for the absence of a job queue entirely, which is a common and consequential finding.
- **Blocking I/O in async runtimes:** a synchronous DB driver or `fs` call in Node/asyncio, blocking the event loop.
- **Missing timeouts** on every outbound HTTP, DB, and cache call. Absent timeouts convert a slow dependency into a full outage.
- **Serialization cost:** whole object graphs serialized where a projection would do; JSON encoding of large payloads on the hot path.
- **Algorithmic issues:** nested loops over collections that grow with tenant size, in-memory sorting/filtering of data the database should have filtered, repeated work that could be memoized.

## Scalability

Audit against a growth story. Ask (or state as an assumption) the expected traffic, data volume, and tenant count at 6 and 24 months, then test the design against it.

**Statefulness.** Can the process scale horizontally? This is the twelve-factor *processes* factor (`engineering-standards.md` §3) and the highest-value scalability check there is. Blockers to it:
- In-memory session storage, in-memory caches assumed coherent across instances, in-memory rate-limit counters.
- Local filesystem writes for uploads or generated files with no object storage.
- Scheduled jobs and cron in-process, so every replica runs them (double-sends, duplicate charges) — check for leader election or a distributed scheduler.
- WebSocket state held locally with no pub/sub fan-out.
- Background workers with in-memory queues that lose work on restart.

**Bottlenecks and limits.**
- Single database with no read-replica path and no plan for one; connection pool total across replicas exceeding the database's `max_connections`.
- Unbounded resources: queues without max depth, uploads without size limits, exports that load an entire table into memory, pagination limits a client can set to 100000.
- Rate limiting and quotas — absent, or in-memory (see above).
- Locks or serialization points: a global lock, a single-row counter every write touches, a table-level lock in a hot transaction.
- Fan-out patterns where one request triggers N downstream calls with no batching or circuit breaker.

**Resilience under load.**
- Graceful degradation: does a slow dependency shed load, or queue until everything times out? Look for circuit breakers, bulkheads, and load shedding — usually absent, which is a fair Medium/High finding depending on stage.
- Retry policy: exponential backoff with jitter and a cap, or naive immediate retries that amplify an incident into an outage.
- Health checks that actually check dependencies vs. returning 200 unconditionally; readiness distinguished from liveness.
- Autoscaling signals and resource limits set on containers.

**Cost scaling.** Where does cost grow faster than usage — per-row external API calls, logs at full verbosity, unbounded storage retention, polling where webhooks exist? Teams appreciate this section and audits usually omit it.

## Severity calibration

**Blocker:** a design that cannot serve launch-day traffic (in-memory sessions behind a load balancer, no pagination on the main list endpoint); an unbounded operation that will exhaust memory on realistic data; missing timeouts on a critical dependency.

**High:** N+1 or missing index on a primary path; synchronous third-party call in the checkout path; no queue for work that will time out; LCP causes on the primary landing page; in-process cron with multiple replicas.

**Medium:** bundle bloat, missing caching layer, absent circuit breakers, CLS causes on secondary pages.

**Low:** micro-optimizations, unoptimized images on low-traffic pages, cost tuning.

## Boundaries

Never report a measured number that wasn't measured — no invented load times, bundle sizes, query durations, or Lighthouse scores. If a bundle analysis or `EXPLAIN` would settle it, recommend running it and say what threshold would constitute a problem.

Distinguish "won't scale" from "isn't optimized." Most pre-launch products should not be optimized; they should be *unblocked* — no hard ceilings, no rewrites required to grow. Frame scalability findings as ceilings and their approximate location, not as a demand for premature distributed architecture.
