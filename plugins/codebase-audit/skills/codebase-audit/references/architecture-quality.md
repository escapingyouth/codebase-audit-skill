# Code Quality, Architecture & Technical Debt

Finding ID prefixes: `ARCH` (quality and architecture), `DEBT` (technical debt)

## What this domain is for

Architecture findings are the ones teams most often dismiss, because the code works. The argument that lands is always about **consequence**: this coupling is why the last three features each took a week longer than estimated; this missing seam is why the module has no tests. Tie every architectural finding to a cost the team has already paid or will pay on a known roadmap item. Aesthetic preferences dressed as principles get ignored, and rightly.

Clean-code principles (DRY, KISS, YAGNI, least astonishment, Demeter, composition over inheritance, naming and function design) and testing discipline (pyramid, FIRST, coverage caveats, flaky-test policy) live in `engineering-standards.md` §2 and §5. This file covers architecture and debt; read both and report each finding once.

## SOLID — applied, not recited

Never cite a principle by name without showing the code and the cost. Each principle maps to a symptom you can point at:

**Single Responsibility** — the real test is *reasons to change*, not line count. Symptoms: a class importing both a DB client and an HTTP client and a template renderer; a file that appears in every unrelated PR; `UserService` handling auth, billing, email, and CSV export. Look at git history — files with the highest change frequency across unrelated features are the SRP violations that actually cost money.

**Open/Closed** — adding a variant requires editing existing code. Symptoms: growing `switch`/`if-elif` chains on a type field, spread across multiple files so a new type means finding all of them. Find the chain, count the sites, name the next likely variant.

**Liskov Substitution** — subtypes that break the contract: overrides throwing `NotImplementedError`, tightening preconditions, returning `null` where the parent guarantees a value, or callers doing `isinstance`/`instanceof` checks to work around a subtype.

**Interface Segregation** — implementers forced to stub methods they don't need. Symptoms: interfaces with a dozen methods, implementations full of `pass`/`throw new Error("unsupported")`, test doubles that must implement twenty methods to test one.

**Dependency Inversion** — high-level policy importing low-level detail. Symptoms: domain logic importing the ORM, the SDK, or `process.env`; business rules that can't be tested without a database. This is the one with the highest practical payoff, because it's usually the reason test coverage is low.

For non-OO codebases (Go, Rust, functional, or largely procedural), audit the underlying properties instead — cohesion, dependency direction, substitutability at the interface, and testability in isolation. Forcing OO vocabulary onto a Go codebase is a tell that the audit is generic.

## Architectural integrity

**Boundaries and layering.** Identify the intended layers (or note that none is discernible, which is itself the finding). Then verify direction: does the domain layer import from the transport or persistence layer? Are there import cycles? Does the frontend reach the database directly? Map the actual dependency graph rather than trusting the folder names — `/domain` importing `/infrastructure` is common and always worth reporting.

**Coupling.** Look for shared mutable state, god objects, feature envy, and modules that must be deployed together but claim to be independent. In microservice codebases, check for the distributed monolith pattern: services that can't be released separately, share a database, or fan out synchronous calls in a chain where any failure fails the request.

**Cohesion.** Utility dumping grounds (`utils.ts`, `helpers.py`, `common/`) that everything imports — a fair signal that domain concepts were never named.

**Consistency.** Multiple patterns solving the same problem: three HTTP clients, two error-handling conventions, both callbacks and promises, two state-management approaches in one frontend. Each variant is a thing every new developer must learn and every reviewer must remember.

**Dead code.** Unreachable branches, commented-out blocks, unused exports, feature flags that have been permanently on for a year, abandoned migration paths. Dead code is read by every future maintainer at full cost and zero value.

**Error handling as a design decision.** Is there a coherent strategy — typed errors, result types, exceptions with a boundary handler — or does each module invent its own? Inconsistency here produces both bugs and security findings (see `security.md` A10).

## Code quality specifics

- **Complexity hotspots:** functions with deep nesting, long parameter lists, or cyclomatic complexity that makes them untestable. Name the worst three or four with locations rather than listing every offender.
- **Type safety:** `any`, `@ts-ignore`, `# type: ignore`, `interface{}`, unchecked casts. Count them and locate the concentrations. In a TypeScript project, check whether `strict` is actually on in `tsconfig.json` — many aren't, which quietly invalidates the type safety the team believes it has.
- **Magic values:** unnamed numeric and string literals in business logic, especially duplicated ones.
- **Testing:** test-to-source ratio, whether critical paths (auth, payments, data mutation) have tests at all, whether tests assert behavior or just that nothing threw, presence of flaky/skipped tests (`.skip`, `xit`, `@pytest.mark.skip`), and whether tests can run without network or a live database. Untested payment or auth code is a High finding on its own.
- **Concurrency:** shared state without synchronization, `async` functions whose results are never awaited, unbounded goroutines/tasks, missing timeouts on outbound calls.
- **Tooling:** is there a linter and formatter, is it enforced in CI, or does it exist but fail? A config file nobody runs is worse than none because it creates the illusion of enforcement.

## Technical debt inventory

Debt findings are `DEBT`-prefixed and framed as **interest payments** — what does this cost per sprint, and what does it block?

Sources to inventory:

- `TODO`, `FIXME`, `HACK`, `XXX`, `TEMPORARY` comments — count, cluster by area, and quote the ones that describe known-broken behavior. A `// FIXME: this breaks if the user has no org` is a bug report, not a comment.
- Deprecated APIs, frameworks, and language versions still in use; runtime versions past or nearing end-of-life (a Node 16 or Python 3.8 runtime is a security finding as well as debt).
- Abandoned migrations: two auth systems, half-migrated ORM, a v2 API where v1 is still live and undocumented.
- Vendored or forked dependencies with local patches, which block upgrades permanently.
- Copy-paste duplication of business logic — the kind where a bug fix must be applied in three places and won't be.
- Missing seams: places where a test can't be written without a refactor. This is the debt that compounds fastest.

For each, estimate effort (S/M/L) and state the blast radius. Then rank: the top three debt items should be the ones whose removal most increases delivery speed, not the ones that are ugliest.

## Severity calibration

**Blocker** is rare here and reserved for architecture that will fail at launch, not merely age badly — no separation between test and production data paths, a design that cannot enforce tenant isolation, a single point of failure with no recovery path.

**High:** untested critical paths; architecture that makes a known, committed roadmap item infeasible; coupling that forces coordinated deploys in a team that can't coordinate them.

**Medium:** most SOLID violations, duplication, complexity hotspots, inconsistent patterns.

**Low:** naming, file organization, stylistic inconsistency, dead code with no maintenance cost.

## Boundaries

Do not propose a rewrite. It is almost never the right recommendation, it is never actionable, and proposing it signals the auditor didn't understand the constraints. Recommend incremental paths: a seam to introduce, a boundary to enforce in CI, a strangler-fig route for the worst module.

Distinguish "this is unusual" from "this is wrong." Unusual patterns often encode a constraint that isn't visible in the code — a performance requirement, a vendor limitation, a historical migration. Raise those as `Question` findings.
