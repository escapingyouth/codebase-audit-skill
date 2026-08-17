# Privacy & PII

Finding ID prefix: `PRIV`

Privacy gets its own domain because it cuts across security, schema design, logging, analytics, and third-party integrations — and because it carries legal exposure that a security pass alone won't surface. A perfectly secure system can be unlawful.

## Regulatory landscape (context as of August 2026)

State the applicable regimes as assumptions and ask the team to confirm; jurisdiction depends on where users are, not where the company is.

- **GDPR / UK GDPR** — applies to EU/UK data subjects regardless of company location, including where a company merely offers services to or monitors people in the EU. Core obligations relevant to code: lawful basis, data minimization (Art. 5), records of processing (Art. 30), security of processing (Art. 32), DPIAs for high-risk processing (Art. 35), 72-hour breach notification, and data subject rights (access, deletion, portability, objection). The **Digital Omnibus Package** proposed in late 2025 would amend parts of the GDPR — treat it as in-flight, not settled.
- **US state laws** — approximately 20 states have comprehensive privacy laws as of 2026, with Indiana, Kentucky, and Rhode Island taking effect during the year. Common requirements: privacy notices, data minimization, opt-out of sale/targeted advertising, sensitive-data handling, and data protection assessments for high-risk processing. Several states are expanding sensitive-data categories (Connecticut and Oregon have added neural data); California is layering on cybersecurity audit requirements. Maryland's MODPA has notably strict minimization.
- **Sector rules** — HIPAA (US health), PCI DSS 4.0.1 (cards), GLBA (US financial), FERPA (US education), COPPA (US children, with updated rules), plus local regimes such as Ghana's Data Protection Act, Nigeria's NDPA, Brazil's LGPD, Canada's PIPEDA, and India's DPDP Act.
- **EU AI Act** — an August 2, 2026 deadline applies to obligations around high-risk AI processing. Relevant if the codebase makes automated decisions about people.

**Do not give legal advice.** Report what the code does and which obligation it appears to implicate, then recommend counsel review for anything material. "Personal data is retained indefinitely with no deletion path, which is difficult to reconcile with GDPR Art. 5(1)(e) storage limitation" is appropriate. "You are in violation and face €20M fines" is not.

## Audit method

### 1. Build a data inventory from the code

You can't audit what isn't enumerated, and most teams have never written this down — the inventory alone often justifies the audit. Read the schema, models, event payloads, and log statements, and list every field holding personal data:

- **Direct identifiers:** name, email, phone, address, government ID, account numbers.
- **Indirect/quasi-identifiers:** IP address, device ID, cookie ID, precise geolocation, user agent — these are personal data under GDPR and most state laws, which teams routinely misclassify as anonymous.
- **Sensitive/special categories** (elevated obligations, usually requiring explicit consent): health, biometrics, genetics, race or ethnicity, religion, political opinions, union membership, sexual orientation, immigration status, precise location, and in some states now neural data.
- **Children's data** — if the product is reachable by minors, COPPA and age-appropriate design obligations attach, including opt-in parental consent for targeted advertising and third-party sharing.
- **Derived data:** inferences, scores, segments, profiles. Often overlooked and often the most sensitive thing in the database.

For each, record: where it's stored, why it's collected, who can access it, where it flows, and how long it's kept. Fields that fail the "why" question are the minimization findings.

### 2. Minimization

The highest-yield findings, because they're concrete and the fixes are small:

- Fields collected but never read anywhere in the codebase. Grep for each collected field's usage — unused PII is pure liability.
- Full precision where coarse would do: exact DOB where an age band suffices, precise coordinates where a city does, full card number where last four does.
- Third-party payloads sending more than the integration needs — analytics events carrying email addresses, error reports carrying full request bodies.
- Unnecessary retention of raw data after aggregation.

### 3. PII in logs, errors, and telemetry

Consistently the most common real privacy finding in application code, because it happens by accident:

- Request/response body logging on endpoints handling PII; `console.log(user)`; `logger.info(req.body)`.
- Error and crash reporting (Sentry, Rollbar, Bugsnag, Datadog) capturing request bodies, headers, cookies, or local variables. Check whether scrubbing/`beforeSend` filtering is configured — the SDK defaults are usually insufficient.
- Session replay tools (FullStory, LogRocket, Hotjar, Clarity) recording form inputs. Check for input masking configuration; unmasked replay of a payment or health form is a serious finding.
- PII in URL paths and query strings — logged by every proxy, CDN, and analytics tool in the chain, and leaked via `Referer`. Password-reset tokens and email addresses in URLs are the classic cases.
- PII in analytics event properties, in cache keys, in queue message bodies that persist, in database logs from query parameter logging.
- Log retention: how long, and does anything purge PII from logs when a user is deleted? Deletion that misses the logs isn't deletion.

### 4. Data subject rights implementability

Test each right against the schema, not against the privacy policy:

- **Access/portability:** can all of one user's data be assembled? If it's spread across a database, a warehouse, a CRM, logs, backups, and three SaaS tools with no mapping, the answer is no — and that's the finding.
- **Deletion:** is there a deletion path at all? Does it cascade, or leave orphaned rows in related tables? Is it soft delete only (which is not deletion)? Does it propagate to third-party processors, search indexes, caches, analytics, and backups? Is there a documented approach to backups, where immediate deletion is usually infeasible and a retention-window justification is expected?
- **Correction, objection, opt-out** of sale/targeted advertising and profiling — is there any mechanism, or would each request be a manual database edit? Manual-only handling doesn't scale past a handful of requests and is a Medium finding pre-launch, High post-launch.
- **Automated decision-making:** if the system makes consequential decisions about people, is there explainability and human review? Relevant to both GDPR Art. 22 and the EU AI Act.

### 5. Consent and transparency

- Cookie/tracker consent: do non-essential trackers fire **before** consent? Check script placement and initialization order in the code, not the banner UI. Pre-consent firing is the single most enforced-against pattern in the EU.
- Consent granularity, withdrawal path, and whether consent is recorded with a timestamp and version for audit purposes.
- Dark patterns: pre-checked opt-ins, "Accept all" prominent with "Reject" hidden or multi-click, consent bundled with terms acceptance.
- Privacy policy existence, and — more auditably — whether it matches what the code actually does. Undisclosed collection or sharing is the mismatch to look for.

### 6. Cross-border and third-party flows

- Enumerate every third party receiving personal data: analytics, ads, CDPs, support tools, email/SMS providers, payment processors, AI/LLM APIs, error tracking. For each: what data, on what basis, and is there a processor agreement? Third-party breaches are the controller's breaches.
- **LLM and AI calls specifically:** is user data being sent to a model API? Is it in the prompt? Is there a data-processing agreement, and is the provider using it for training? Note GDPR purpose-limitation tension where PII is used for model training, and check for AI-related documentation obligations.
- Data residency and transfer mechanisms (adequacy decisions, SCCs, EU-US Data Privacy Framework) if data leaves its origin region.
- Sub-processor visibility — a processor's own vendors.

### 7. Security controls specific to PII

Cross-reference `security.md`, but check these explicitly:

- Encryption at rest for sensitive fields beyond full-disk encryption; encryption in transit everywhere.
- Access control on PII: can every engineer query the production users table? Is access logged?
- Tenant isolation on personal data (also a security Blocker).
- Non-production environments seeded with **real** production PII — extremely common, rarely intentional, and a serious finding. Look for dump/restore scripts and seed files.
- Test fixtures containing real names, emails, or card numbers (see also the test-data standard in `engineering-standards.md` §5).
- Breach detection and response: is there enough logging to determine *whose* data was accessed? GDPR's 72-hour clock is unmeetable without it.

## Severity calibration

**Blocker:** sensitive-category or children's data collected without a lawful basis or consent mechanism; PII exposed to unauthorized users; production PII in a development environment or committed to the repository; payment card data stored outside PCI scope; no deletion capability at all on a product launching into the EU; non-essential trackers firing before consent for EU users.

**High:** PII in logs or error reports; session replay without input masking; PII in URLs; no data inventory; deletion that doesn't cascade or propagate to processors; undisclosed third-party sharing.

**Medium:** over-collection of unused fields; excessive precision; retention with no policy; manual-only rights handling; missing processor agreements.

**Low:** documentation gaps, policy wording, minor telemetry over-collection.

## Boundaries

The code shows collection, storage, and flow. It does not show lawful basis, contracts, DPAs, or what the privacy policy claims. Frame those as `Question` findings addressed to whoever owns compliance, and be explicit that legal determinations need counsel — an audit that pronounces on legality oversteps and undermines its credible parts.
