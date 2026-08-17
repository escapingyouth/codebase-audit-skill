#!/usr/bin/env python3
"""
Repository reconnaissance for codebase audits.

Read-only. Executes nothing from the target repo, makes no network calls,
modifies no files inside the repo. Produces an inventory plus grep leads
for each audit domain.

IMPORTANT: output is LEADS, not findings. Every hit must be opened and read
in context before it appears in an audit report. Grep cannot tell a real XSS
sink from a safe constant assignment.

Usage:
    python3 recon.py /path/to/repo [--out /tmp/recon] [--max-hits 12]
"""

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

SKIP_DIRS = {
    ".git", "node_modules", "vendor", "dist", "build", "out", ".next", ".nuxt",
    "__pycache__", ".venv", "venv", "env", ".tox", "target", ".gradle",
    "coverage", ".pytest_cache", ".mypy_cache", ".cache", "bower_components",
    ".terraform", "Pods", ".idea", ".vscode", "site-packages", ".svelte-kit",
}

CODE_EXT = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".rb", ".php",
    ".go", ".rs", ".java", ".kt", ".swift", ".cs", ".c", ".cpp", ".h", ".hpp",
    ".scala", ".ex", ".exs", ".erl", ".clj", ".dart", ".m", ".mm", ".sql",
    ".html", ".css", ".scss", ".sass", ".less", ".sh", ".bash", ".astro",
}

TEXT_EXT = CODE_EXT | {".md", ".json", ".yml", ".yaml", ".toml", ".ini", ".cfg",
                       ".xml", ".txt", ".env", ".example", ".tf", ".graphql", ".proto",
                       ".tfvars", ".conf", ".properties", ".gradle", ".lock"}

# Files with no useful suffix that still must be scanned (dotfiles, build files).
EXTRALESS_NAMES = {
    "Dockerfile", "Makefile", "Procfile", "Jenkinsfile", "Caddyfile", "Vagrantfile",
    "Gemfile", "Rakefile", "Brewfile", "CODEOWNERS", "LICENSE", "README",
}
DOTFILE_PREFIXES = (".env", ".npmrc", ".babelrc", ".eslintrc", ".prettierrc",
                    ".dockerignore", ".gitignore", ".nvmrc", ".python-version",
                    ".ruby-version", ".tool-versions", ".htaccess", ".netrc")

MANIFESTS = [
    "package.json", "requirements.txt", "pyproject.toml", "Pipfile", "setup.py",
    "go.mod", "Gemfile", "composer.json", "pom.xml", "build.gradle",
    "build.gradle.kts", "Cargo.toml", "pubspec.yaml", "mix.exs", "*.csproj",
]

LOCKFILES = [
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "bun.lock",
    "poetry.lock", "Pipfile.lock", "requirements.lock", "uv.lock", "pdm.lock",
    "go.sum", "Gemfile.lock", "composer.lock", "Cargo.lock", "pubspec.lock",
    "deno.lock", "flake.lock", "Podfile.lock", "gradle.lockfile", "mix.lock",
]

INFRA_FILES = [
    "Dockerfile", "docker-compose.yml", "docker-compose.yaml", "Procfile",
    "Makefile", "vercel.json", "netlify.toml", "fly.toml", "app.yaml",
    "serverless.yml", "skaffold.yaml", "Chart.yaml", "kustomization.yaml",
]

CONVENTION_FILES = [
    ".editorconfig", "CODEOWNERS", ".prettierrc", ".prettierrc.json", ".eslintrc",
    ".eslintrc.json", ".eslintrc.js", "eslint.config.js", ".pre-commit-config.yaml",
    "commitlint.config.js", ".commitlintrc.json", "renovate.json", ".renovaterc",
    "dependabot.yml", ".golangci.yml", "ruff.toml", ".rubocop.yml", "biome.json",
    ".nvmrc", ".tool-versions", ".python-version", "release-please-config.json",
]

DOC_FILES = [
    "README.md", "README.rst", "README", "CONTRIBUTING.md", "ARCHITECTURE.md",
    "CHANGELOG.md", "CHANGES.rst", "CONTRIBUTING.rst", "LICENSE", "LICENSE.md", "LICENSE.txt",
    "SECURITY.md", "CODE_OF_CONDUCT.md", "SUPPORT.md", "ADR.md",
    ".env.example", ".env.sample", ".env.template", "openapi.yaml", "openapi.json",
    "swagger.yaml", "swagger.json", "llms.txt", "robots.txt", "sitemap.xml",
    "humans.txt", "accessibility.md", "PRIVACY.md",
]

# Absence of these is genuinely notable; the rest of DOC_FILES are variants.
DOCS_EXPECTED = [
    "README.md", "LICENSE", "CONTRIBUTING.md", "ARCHITECTURE.md", "SECURITY.md",
    ".env.example", "CHANGELOG.md",
]

# domain -> list of (label, regex, note)
PATTERNS = {
    "security": [
        ("sql_string_building", r"""(execute|query|raw|cursor\.execute)\s*\(\s*[f"'`].*?(SELECT|INSERT|UPDATE|DELETE)""", "possible SQL built by interpolation"),
        ("sql_fstring", r"""f["'].*?\b(SELECT|INSERT|UPDATE|DELETE)\b.*?\{""", "f-string SQL"),
        ("sql_template_literal", r"`[^`]*\b(SELECT|INSERT INTO|UPDATE|DELETE FROM)\b[^`]*\$\{", "template-literal SQL with interpolation"),
        ("sql_concat", r"""["']\s*\+\s*\w+\s*\+\s*["'][^"']*\b(WHERE|VALUES|SET)\b""", "SQL built by concatenation"),
        ("raw_query_api", r"\b(queryRaw|executeRaw|\.raw\(|sequelize\.query|knex\.raw|DB::raw)\b", "raw query API - check parameterization"),
        ("xss_sink", r"\b(innerHTML|outerHTML|dangerouslySetInnerHTML|v-html|document\.write|\.html\()\b", "XSS sink - trace data source"),
        ("template_unescaped", r"(\|\s*safe\b|\{\{\{|\{%\s*autoescape\s+off)", "unescaped template output"),
        ("eval_exec", r"\b(eval\(|new Function\(|exec\(|execSync\(|child_process|os\.system|subprocess\.(call|run|Popen))", "code/command execution"),
        ("shell_true", r"shell\s*=\s*True", "subprocess with shell=True"),
        ("unsafe_deser", r"\b(pickle\.loads|yaml\.load\s*\((?!.*Safe)|Marshal\.load|unserialize\()", "unsafe deserialization"),
        ("weak_hash", r"\b(md5|sha1)\s*\(", "weak hash - check if used for passwords/signatures"),
        ("tls_disabled", r"(verify\s*=\s*False|rejectUnauthorized\s*:\s*false|InsecureSkipVerify\s*:\s*true|NODE_TLS_REJECT_UNAUTHORIZED)", "TLS verification disabled"),
        ("insecure_random", r"\b(Math\.random\(\)|random\.random\(\)|rand\(\))", "non-CSPRNG - check if used for tokens/IDs"),
        ("jwt_decode_nosig", r"(jwt\.decode\(|decode\(.*verify\s*[:=]\s*(False|false))", "JWT decoded without verification?"),
        ("cors_wildcard", r"""(Access-Control-Allow-Origin["'\s:]*\*|origin\s*:\s*['"]\*['"]|cors\(\s*\)) """.strip(), "permissive CORS"),
        ("debug_on", r"(DEBUG\s*=\s*True|debug\s*:\s*true|app\.run\(.*debug\s*=\s*True)", "debug mode enabled"),
        ("swallowed_exception", r"(except\s*:\s*pass|except\s+Exception\s*:\s*pass|catch\s*\([^)]*\)\s*\{\s*\}|\.catch\(\s*\(\s*\)\s*=>\s*\{\s*\}\s*\))", "swallowed exception (A10)"),
        ("mass_assignment", r"(\.\.\.req\.body|\.\.\.request\.body|Model\.update\(\s*params|new\s+\w+\(\s*req\.body\s*\))", "possible mass assignment"),
        ("http_url", r"""["']http://(?!localhost|127\.0\.0\.1|0\.0\.0\.0)""", "plaintext HTTP endpoint"),
    ],
    "secrets": [
        ("private_key", r"-----BEGIN (RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----", "private key material"),
        ("aws_key", r"\bAKIA[0-9A-Z]{16}\b", "AWS access key ID"),
        ("generic_assignment", r"""(?i)\b(api[_-]?key|secret|password|passwd|token|client[_-]?secret|access[_-]?token)\b\s*[:=]\s*["'][A-Za-z0-9_\-/+=]{12,}["']""", "hardcoded credential-looking assignment"),
        ("slack_token", r"\bxox[baprs]-[A-Za-z0-9-]{10,}", "Slack token"),
        ("stripe_key", r"\b(sk_live|rk_live)_[A-Za-z0-9]{16,}", "Stripe live secret key"),
        ("github_token", r"\bgh[pousr]_[A-Za-z0-9]{30,}", "GitHub token"),
        ("jwt_literal", r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.", "JWT literal in source"),
        ("conn_string_password", r"(?i)\b(postgres(ql)?|mysql|mongodb(\+srv)?|redis|amqp)://[^\s:@/]+:[^\s@/]+@", "credential embedded in connection string"),
        ("google_api_key", r"\bAIza[0-9A-Za-z_-]{35}\b", "Google API key"),
        ("default_secret", r"""(?i)(secret|key)\s*[:=]\s*(process\.env\.\w+\s*\|\||os\.environ\.get\([^)]*,\s*)["'][^"']{4,}["']""", "fallback default for a secret"),
    ],
    "privacy": [
        ("log_of_body", r"(?i)(console\.log|logger?\.(info|debug|warn|error)|print)\s*\(.*\b(req\.body|request\.body|user|customer|payload|params)\b", "possible PII in logs"),
        ("pii_fields", r"(?i)\b(ssn|social_security|date_of_birth|dob|passport|national_id|card_number|cvv|iban|tax_id|driver_?licen[cs]e)\b", "sensitive field name"),
        ("session_replay", r"(?i)\b(fullstory|logrocket|hotjar|clarity|smartlook|mouseflow)\b", "session replay tool - check input masking"),
        ("error_tracking", r"(?i)\b(sentry|bugsnag|rollbar|datadog|newrelic)\b", "error tracking - check PII scrubbing"),
        ("analytics", r"(?i)\b(gtag|googletagmanager|google-analytics|mixpanel|amplitude|segment|posthog|facebook pixel|fbq)\b", "analytics - check consent gating"),
        ("llm_api", r"(?i)\b(openai|anthropic|api\.cohere|generativelanguage|bedrock-runtime)\b", "LLM API call - check what data is sent"),
    ],
    "data_api": [
        ("select_star", r"SELECT\s+\*\s+FROM", "SELECT * - check column need and width"),
        ("float_money", r"(?i)\b(price|amount|total|balance|cost|fee|salary|payment)\b\s*[:=]?\s*(FLOAT|DOUBLE|REAL|float|Float|number\b)", "money possibly stored as float"),
        ("no_limit_findall", r"\.(findMany|find_all|findAll|all)\(\s*\)", "unbounded fetch - check pagination"),
        ("timestamp_no_tz", r"\bTIMESTAMP\b(?!\s+WITH TIME ZONE)|\btimestamp\(\)(?!.*timezone)", "timestamp possibly without timezone"),
        ("await_in_loop", r"for\s*\(.*\)\s*\{[^}]*await ", "await inside loop - possible N+1"),
        ("orm_relation_in_map", r"\.map\(\s*async", "async map - check for N+1"),
        ("no_transaction_marker", r"\b(BEGIN|beginTransaction|transaction\(|atomic\()", "transaction usage (presence check)"),
    ],
    "accessibility": [
        ("img_no_alt", r"<img(?![^>]*\balt\s*=)[^>]*>", "img without alt attribute"),
        ("div_onclick", r"<(div|span|li|td)\b[^>]*\bonClick\b", "click handler on non-interactive element"),
        ("outline_none", r"outline\s*:\s*(none|0)\b", "focus outline removed"),
        ("positive_tabindex", r"tabIndex\s*=\s*[\"'{]?[1-9]", "positive tabindex"),
        ("aria_hidden", r"aria-hidden\s*=\s*[\"']?true", "aria-hidden - verify not on focusable content"),
        ("no_lang_attr", r"<html(?![^>]*\blang\s*=)", "html element without lang"),
        ("user_scalable_no", r"user-scalable\s*=\s*no|maximum-scale\s*=\s*1", "zoom disabled"),
        ("live_region", r"aria-live|role\s*=\s*[\"']alert", "live region (presence check - absence is the finding)"),
        ("autocomplete_attr", r"autocomplete\s*=", "autocomplete attr (presence check)"),
    ],
    "frontend_perf": [
        ("lazy_loading", r"loading\s*=\s*[\"']lazy", "lazy loading - verify not on LCP image"),
        ("barrel_import", r"""import\s+\{[^}]{40,}\}\s+from\s+["'][^"']*(components|utils|icons)["']""", "wide barrel import"),
        ("full_lodash", r"""import\s+_\s+from\s+["']lodash["']|require\(["']lodash["']\)""", "whole-lodash import"),
        ("moment_js", r"""from\s+["']moment["']""", "moment.js - heavy, deprecated"),
        ("no_dimensions_img", r"<img(?![^>]*\b(width|height|aspect)\b)[^>]*>", "img without dimensions - CLS risk"),
        ("vh_unit", r":\s*100vh\b", "100vh - mobile viewport bug, consider dvh"),
        ("use_effect_fetch", r"useEffect\([^)]*\)\s*=>\s*\{[^}]*(fetch|axios|api\.)", "client-side data fetch in effect"),
    ],
    "seo": [
        ("meta_description", r"<meta[^>]*name\s*=\s*[\"']description", "meta description (presence check)"),
        ("canonical", r"rel\s*=\s*[\"']canonical", "canonical tag (presence check)"),
        ("json_ld", r"application/ld\+json", "structured data (presence check)"),
        ("noindex", r"noindex", "noindex directive - verify intentional"),
        ("og_tags", r"property\s*=\s*[\"']og:", "Open Graph tags (presence check)"),
        ("hardcoded_domain", r"""["']https?://(localhost|127\.0\.0\.1|.*\.(staging|dev|test|vercel\.app|ngrok)[^"']*)["']""", "non-production URL hardcoded"),
    ],
    "quality": [
        ("todo_comment", r"\b(TODO|FIXME|HACK|XXX|BUG|TEMPORARY|WORKAROUND)\b", "debt marker"),
        ("ts_ignore", r"@ts-(ignore|expect-error|nocheck)|# type:\s*ignore|eslint-disable", "type/lint suppression"),
        ("any_type", r":\s*any\b|<any>|as any\b", "TypeScript any"),
        ("skipped_test", r"\b(it|test|describe)\.skip\b|\bxit\(|\bxdescribe\(|@pytest\.mark\.skip|@Ignore\b|t\.Skip\(", "skipped test"),
        ("console_log", r"\bconsole\.(log|debug)\(", "console logging left in"),
        ("no_timeout_fetch", r"\b(fetch|axios\.(get|post|put|delete))\((?![^)]*timeout)", "outbound call - check timeout config"),
    ],
    "standards": [
        ("password_composition", r"(?i)(requireUppercase|requireLowercase|requireNumber|requireSymbol|requireSpecial|passwordComplexity|must contain at least one (uppercase|lowercase|number|digit|special))", "password composition rule - prohibited by NIST 800-63B Rev4"),
        ("password_rotation", r"(?i)(password_?expir|passwordAge|force_?password_?change|rotate_?password|days_?until_?expiry|maxPasswordAge)", "password rotation - prohibited by NIST 800-63B Rev4"),
        ("paste_blocked", r"(?i)(onPaste\s*=\s*\{?\s*\(?\w*\)?\s*=>\s*\w*\.preventDefault|onpaste\s*=\s*.{0,12}return false)", "paste blocked - fails WCAG 3.3.8 and NIST 800-63B Rev4"),
        ("password_regex_lookahead", r"\(\?=\.\*[\[\\]", "regex lookahead in validation - check for password composition enforcement"),
        ("security_questions", r"(?i)(security_?question|secret_?question|maiden_?name|memorable_?word)", "knowledge-based auth - prohibited by NIST 800-63B Rev4"),
        ("sms_otp", r"(?i)(twilio|sms_?otp|send_?sms_?code|verify_?by_?sms)", "SMS OTP - no longer satisfies AAL2"),
        ("password_hash_ok", r"(?i)\b(argon2|bcrypt|scrypt|pbkdf2)\b", "memory-hard password hash (presence check)"),
        ("naive_datetime", r"(?i)(datetime\.now\(\)|toLocaleString\(\)|time\.Now\(\)\.Format|date\([\'\"]Y-m-d)", "local/naive time handling - check ISO 8601 + UTC"),
        ("utf8_not_mb4", r"(?i)(COLLATE\s+utf8_|CHARACTER SET utf8[^m]|latin1)", "utf8 (not utf8mb4) or latin1 encoding"),
        ("problem_details", r"application/problem\+json", "RFC 9457 problem details (presence check)"),
        ("opentelemetry", r"(?i)(opentelemetry|@opentelemetry)", "OpenTelemetry (presence check)"),
        ("feature_flag", r"(?i)(featureFlag|launchdarkly|unleash|flagsmith|posthog\.isFeatureEnabled)", "feature flags (presence check)"),
        ("deep_chain", r"\w+(\.\w+){4,}\s*[;,)]", "long property chain - Law of Demeter"),
    ],
    "scalability": [
        ("in_memory_session", r"(?i)(MemoryStore|session\s*\(\s*\{(?![^}]*store)|express-session(?!.*store))", "possible in-memory sessions"),
        ("local_fs_write", r"(fs\.write|open\([^)]*['\"]w['\"]|\.save\(['\"]\./|multer\(\s*\{\s*dest)", "local filesystem write"),
        ("in_process_cron", r"(?i)(node-cron|setInterval\(|schedule\.scheduleJob|APScheduler|@Scheduled|celery beat)", "in-process scheduler - check multi-replica safety"),
        ("no_rate_limit", r"(?i)(rate-?limit|throttle|slowDown|Bucket4j|ratelimiter)", "rate limiting (presence check - absence is the finding)"),
        ("cache_usage", r"(?i)\b(redis|memcached|createCache|cache\.get)\b", "cache usage (presence check)"),
        ("queue_usage", r"(?i)\b(bullmq|bull\b|celery|sidekiq|rabbitmq|amqp|sqs|kafka|pubsub|resque)\b", "job queue (presence check)"),
    ],
}


def should_skip(path: Path) -> bool:
    return any(part in SKIP_DIRS for part in path.parts)


def walk(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            p = Path(dirpath) / fn
            try:
                if p.is_symlink() or not p.is_file():
                    continue
            except OSError:
                continue
            yield p


def read_text(p: Path, limit=2_000_000):
    try:
        if p.stat().st_size > limit:
            return None
        return p.read_text(encoding="utf-8", errors="ignore")
    except (OSError, UnicodeDecodeError):
        return None


def is_test_path(rel: str) -> bool:
    low = rel.lower()
    return any(m in low for m in ("test", "spec", "__tests__", "e2e", "cypress", "fixtures"))


def git_info(root: Path):
    info = {}
    try:
        r = subprocess.run(["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"],
                           capture_output=True, text=True, timeout=10)
        if r.returncode != 0:
            return {"is_repo": False}
        info["is_repo"] = True
        for key, cmd in {
            "commit_count": ["rev-list", "--count", "HEAD"],
            "current_branch": ["rev-parse", "--abbrev-ref", "HEAD"],
            "last_commit_date": ["log", "-1", "--format=%cI"],
            "contributor_count": ["shortlog", "-sn", "--all", "--no-merges"],
        }.items():
            try:
                out = subprocess.run(["git", "-C", str(root)] + cmd,
                                     capture_output=True, text=True, timeout=20)
                val = out.stdout.strip()
                if key == "contributor_count":
                    info[key] = len([l for l in val.splitlines() if l.strip()])
                    info["top_contributors"] = [l.strip() for l in val.splitlines()[:5]]
                else:
                    info[key] = val
            except Exception:
                pass
        # commit message conventions (Conventional Commits adherence)
        try:
            out = subprocess.run(
                ["git", "-C", str(root), "log", "--pretty=format:%s", "-n", "200"],
                capture_output=True, text=True, timeout=20)
            msgs = [l.strip() for l in out.stdout.splitlines() if l.strip()]
            if msgs:
                cc = re.compile(r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([^)]+\))?!?: .+")
                conforming = sum(1 for msgml in msgs if cc.match(msgml))
                info["commit_sample_size"] = len(msgs)
                info["conventional_commit_rate"] = round(conforming / len(msgs), 2)
                info["merge_only_history"] = sum(1 for msgml in msgs if msgml.lower().startswith("merge ")) / len(msgs)
        except Exception:
            pass
        # tags present (SemVer signal)
        try:
            out = subprocess.run(["git", "-C", str(root), "tag", "--list"],
                                 capture_output=True, text=True, timeout=15)
            tags = [t.strip() for t in out.stdout.splitlines() if t.strip()]
            info["tag_count"] = len(tags)
            info["recent_tags"] = tags[-5:]
            semver = re.compile(r"^v?\d+\.\d+\.\d+")
            info["semver_tag_rate"] = round(
                sum(1 for t in tags if semver.match(t)) / len(tags), 2) if tags else 0.0
        except Exception:
            pass

        # churn: most-changed files in last 500 commits (SRP / hotspot signal)
        try:
            out = subprocess.run(
                ["git", "-C", str(root), "log", "--pretty=format:", "--name-only", "-n", "500"],
                capture_output=True, text=True, timeout=30)
            files = [l.strip() for l in out.stdout.splitlines() if l.strip()]
            counts = Counter(f for f in files if not should_skip(Path(f)))
            info["hotspot_files"] = [{"file": f, "changes": c} for f, c in counts.most_common(15)]
        except Exception:
            pass
    except (FileNotFoundError, subprocess.SubprocessError):
        info["is_repo"] = False
    return info


def scan(root: Path, max_hits: int):
    result = {
        "root": str(root),
        "files_by_extension": {},
        "lines_by_extension": {},
        "total_files": 0,
        "total_lines": 0,
        "manifests_found": [],
        "lockfiles_found": [],
        "lockfiles_missing_for": [],
        "infra_files": [],
        "ci_files": [],
        "docs_found": [],
        "convention_files": [],
        "commit_conventions": {},
        "docs_missing": [],
        "iac_files": [],
        "migration_dirs": [],
        "schema_files": [],
        "api_spec_files": [],
        "env_files_present": [],
        "test_files": 0,
        "source_files": 0,
        "largest_files": [],
        "dependencies": {},
        "leads": defaultdict(list),
        "presence_checks": {},
    }

    ext_files = Counter()
    ext_lines = Counter()
    sizes = []
    compiled = {dom: [(lbl, re.compile(rx, re.IGNORECASE | re.MULTILINE), note)
                      for lbl, rx, note in pats]
                for dom, pats in PATTERNS.items()}
    hit_counts = defaultdict(int)

    for p in walk(root):
        rel = str(p.relative_to(root))
        name = p.name
        ext = p.suffix.lower()
        result["total_files"] += 1

        if name in DOC_FILES:
            result["docs_found"].append(rel)
        if name in CONVENTION_FILES or ".github/dependabot" in rel:
            result["convention_files"].append(rel)
        if name in LOCKFILES:
            result["lockfiles_found"].append(rel)
        if name in MANIFESTS or (name.endswith(".csproj")):
            result["manifests_found"].append(rel)
        if name in INFRA_FILES:
            result["infra_files"].append(rel)
        if ".github/workflows" in rel or name in (".gitlab-ci.yml", "Jenkinsfile", ".circleci/config.yml", "azure-pipelines.yml", ".travis.yml"):
            result["ci_files"].append(rel)
        if ext in (".tf", ".tfvars") or "terraform" in rel.lower() or name in ("Chart.yaml", "kustomization.yaml"):
            result["iac_files"].append(rel)
        if re.search(r"(^|/)(migrations?|alembic|db/migrate|prisma/migrations)(/|$)", rel):
            d = str(Path(rel).parent)
            if d not in result["migration_dirs"]:
                result["migration_dirs"].append(d)
        if name in ("schema.prisma", "schema.sql", "schema.rb", "structure.sql") or re.search(r"(^|/)models?\.(py|rb|js|ts)$", rel):
            result["schema_files"].append(rel)
        if re.search(r"(openapi|swagger)\.(ya?ml|json)$", name, re.I) or ext == ".graphql" or ext == ".proto":
            result["api_spec_files"].append(rel)
        if name.startswith(".env") and name not in (".env.example", ".env.sample", ".env.template"):
            result["env_files_present"].append(rel)

        scannable = (
            ext in TEXT_EXT
            or name in EXTRALESS_NAMES
            or name.startswith(DOTFILE_PREFIXES)
        )
        if not scannable:
            continue
        text = read_text(p)
        if text is None:
            continue
        nlines = text.count("\n") + 1
        if ext in CODE_EXT:
            ext_files[ext] += 1
            ext_lines[ext] += nlines
            sizes.append((nlines, rel))
            if is_test_path(rel):
                result["test_files"] += 1
            else:
                result["source_files"] += 1

        for dom, pats in compiled.items():
            for lbl, rx, note in pats:
                key = f"{dom}::{lbl}"
                seen_lines = set()
                lines_cache = None
                for m in rx.finditer(text):
                    line_no = text[:m.start()].count("\n") + 1
                    if line_no in seen_lines:
                        continue  # one finding per line per pattern
                    seen_lines.add(line_no)
                    hit_counts[key] += 1
                    if len(result["leads"][key]) < max_hits:
                        if lines_cache is None:
                            lines_cache = text.splitlines()
                        snippet = lines_cache[line_no - 1].strip() if line_no <= len(lines_cache) else ""
                        result["leads"][key].append({
                            "file": rel,
                            "line": line_no,
                            "snippet": snippet[:180],
                            "note": note,
                        })

    result["files_by_extension"] = dict(ext_files.most_common())
    result["lines_by_extension"] = dict(ext_lines.most_common())
    result["total_lines"] = sum(ext_lines.values())
    sizes.sort(reverse=True)
    result["largest_files"] = [{"file": f, "lines": n} for n, f in sizes[:15]]
    result["lead_counts"] = dict(sorted(hit_counts.items(), key=lambda kv: -kv[1]))
    result["leads"] = dict(result["leads"])

    found_names = {Path(x).name for x in result["docs_found"]}
    variants = {
        "README.md": {"README.md", "README.rst", "README"},
        "LICENSE": {"LICENSE", "LICENSE.md", "LICENSE.txt"},
        "CHANGELOG.md": {"CHANGELOG.md", "CHANGES.rst"},
        ".env.example": {".env.example", ".env.sample", ".env.template"},
        "CONTRIBUTING.md": {"CONTRIBUTING.md", "CONTRIBUTING.rst"},
    }
    for d in DOCS_EXPECTED:
        accepted = variants.get(d, {d})
        if not (found_names & accepted):
            result["docs_missing"].append(d)

    # dependency counts from manifests
    for rel in result["manifests_found"]:
        p = root / rel
        text = read_text(p)
        if not text:
            continue
        if p.name == "package.json":
            try:
                data = json.loads(text)
                result["dependencies"][rel] = {
                    "direct": len(data.get("dependencies", {})),
                    "dev": len(data.get("devDependencies", {})),
                    "engines": data.get("engines"),
                    "scripts": sorted(data.get("scripts", {}).keys()),
                    "names": sorted(data.get("dependencies", {}).keys()),
                }
            except json.JSONDecodeError:
                pass
        elif p.name == "requirements.txt":
            deps = [l.split("==")[0].split(">=")[0].strip()
                    for l in text.splitlines()
                    if l.strip() and not l.strip().startswith("#")]
            result["dependencies"][rel] = {"direct": len(deps), "names": sorted(deps)}
        elif p.name == "go.mod":
            deps = re.findall(r"^\s+([\w./-]+)\s+v", text, re.M)
            result["dependencies"][rel] = {"direct": len(deps), "names": sorted(set(deps))}

    if result["manifests_found"] and not result["lockfiles_found"]:
        result["lockfiles_missing_for"] = result["manifests_found"]

    # presence checks: absence is the finding
    for key in ["accessibility::live_region", "accessibility::autocomplete_attr",
                "scalability::no_rate_limit", "scalability::cache_usage",
                "standards::password_hash_ok", "standards::problem_details",
                "standards::opentelemetry", "standards::feature_flag",
                "scalability::queue_usage", "seo::canonical", "seo::json_ld",
                "seo::meta_description", "seo::og_tags", "data_api::no_transaction_marker"]:
        result["presence_checks"][key] = hit_counts.get(key, 0)

    result["git"] = git_info(root)
    return result


def render_md(r: dict) -> str:
    L = []
    a = L.append
    a("# Recon summary\n")
    a(f"Root: `{r['root']}`\n")
    a("> **These are leads, not findings.** Every hit below must be opened and read in")
    a("> context before it appears in an audit report. Regexes cannot distinguish a real")
    a("> vulnerability from a safe usage.\n")

    a("## Size and shape\n")
    a(f"- Files scanned: {r['total_files']:,} | code lines: {r['total_lines']:,}")
    a(f"- Source files: {r['source_files']:,} | test files: {r['test_files']:,}")
    if r["source_files"]:
        ratio = r["test_files"] / r["source_files"]
        a(f"- Test-to-source ratio: **{ratio:.2f}**" + ("  ← low" if ratio < 0.2 else ""))
    top = list(r["lines_by_extension"].items())[:8]
    if top:
        a("- Languages: " + ", ".join(f"`{e}` {n:,} lines" for e, n in top))
    a("")

    g = r.get("git", {})
    if g.get("is_repo"):
        a("## Git\n")
        a(f"- Commits: {g.get('commit_count','?')} | branch: `{g.get('current_branch','?')}` | last commit: {g.get('last_commit_date','?')}")
        a(f"- Contributors: {g.get('contributor_count','?')}")
        if g.get("hotspot_files"):
            a("- Change hotspots (last 500 commits) — SRP/coupling candidates:")
            for h in g["hotspot_files"][:8]:
                a(f"  - `{h['file']}` — {h['changes']} changes")
        a("")

    a("## Project files\n")
    def sec(title, items, empty_note=None):
        if items:
            a(f"**{title}:** " + ", ".join(f"`{i}`" for i in items[:12]) +
              (f" _(+{len(items)-12} more)_" if len(items) > 12 else ""))
        elif empty_note:
            a(f"**{title}:** none found — {empty_note}")
    sec("Manifests", r["manifests_found"])
    sec("Lockfiles", r["lockfiles_found"], "builds are not reproducible (DEP finding)")
    sec("CI", r["ci_files"], "no automated checks (DEPLOY finding)")
    sec("Infra", r["infra_files"])
    sec("IaC", r["iac_files"], "infrastructure may be hand-managed (DEPLOY question)")
    sec("Migrations", r["migration_dirs"], "no migration system found (DATA question)")
    sec("Schema", r["schema_files"])
    sec("API specs", r["api_spec_files"], "no machine-readable API contract (DOC/API finding)")
    sec("Docs present", r["docs_found"])
    if r["docs_missing"]:
        a("**Docs absent:** " + ", ".join(f"`{d}`" for d in r["docs_missing"][:14]))
    if r["env_files_present"]:
        a(f"\n⚠️ **Committed .env files:** {', '.join('`'+e+'`' for e in r['env_files_present'])} — inspect for live secrets immediately.")
    a("")

    a("## Conventions and tooling\n")
    if r.get("convention_files"):
        a("**Config present:** " + ", ".join(f"`{c}`" for c in r["convention_files"][:14]))
    else:
        a("**Config present:** none found — no formatter, linter, or commit tooling config detected")
    if g.get("conventional_commit_rate") is not None:
        rate = g["conventional_commit_rate"]
        verdict = "consistent" if rate > 0.8 else ("mixed" if rate > 0.3 else "not used")
        a(f"- Conventional Commits adherence: **{rate:.0%}** of last {g.get('commit_sample_size', 0)} commits — {verdict}")
    if g.get("tag_count") is not None:
        a(f"- Git tags: {g['tag_count']} ({g.get('semver_tag_rate', 0):.0%} SemVer-shaped)"
          + (f" — latest: {', '.join(g.get('recent_tags', []))}" if g.get("recent_tags") else ""))
    a("")

    if r["dependencies"]:
        a("## Dependencies\n")
        for rel, d in r["dependencies"].items():
            line = f"- `{rel}`: {d.get('direct','?')} direct"
            if "dev" in d:
                line += f", {d['dev']} dev"
            if d.get("engines"):
                line += f", engines: {d['engines']}"
            a(line)
        a("")

    if r["largest_files"]:
        a("## Largest files (complexity candidates)\n")
        for f in r["largest_files"][:8]:
            a(f"- `{f['file']}` — {f['lines']:,} lines")
        a("")

    a("## Presence checks — absence is the signal\n")
    labels = {
        "scalability::no_rate_limit": "rate limiting",
        "scalability::cache_usage": "caching layer",
        "scalability::queue_usage": "job queue",
        "accessibility::live_region": "ARIA live regions",
        "accessibility::autocomplete_attr": "autocomplete attributes",
        "seo::canonical": "canonical tags",
        "seo::json_ld": "structured data",
        "seo::meta_description": "meta descriptions",
        "seo::og_tags": "Open Graph tags",
        "data_api::no_transaction_marker": "database transactions",
        "standards::password_hash_ok": "memory-hard password hashing",
        "standards::problem_details": "RFC 9457 problem details",
        "standards::opentelemetry": "OpenTelemetry instrumentation",
        "standards::feature_flag": "feature flags",
    }
    for key, count in r["presence_checks"].items():
        mark = "✅" if count else "❌"
        a(f"- {mark} {labels.get(key,key)}: {count} occurrence(s)")
    a("")

    a("## Leads by domain\n")
    by_dom = defaultdict(list)
    for key, count in r["lead_counts"].items():
        dom, lbl = key.split("::", 1)
        if key in r["presence_checks"]:
            continue
        by_dom[dom].append((lbl, count, r["leads"].get(key, [])))
    order = ["secrets", "security", "privacy", "standards", "data_api", "scalability",
             "accessibility", "frontend_perf", "seo", "quality"]
    for dom in order:
        if dom not in by_dom:
            continue
        a(f"### {dom}\n")
        for lbl, count, hits in sorted(by_dom[dom], key=lambda x: -x[1]):
            if not count:
                continue
            note = hits[0]["note"] if hits else ""
            a(f"**`{lbl}`** — {count} hit(s) — {note}")
            for h in hits[:6]:
                a(f"  - `{h['file']}:{h['line']}` — `{h['snippet']}`")
            if count > len(hits):
                a(f"  - _…{count - len(hits)} more_")
            a("")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="Read-only repo recon for codebase audits")
    ap.add_argument("repo", help="path to repository root")
    ap.add_argument("--out", default="/tmp/recon", help="output directory")
    ap.add_argument("--max-hits", type=int, default=12, help="max example hits per pattern")
    args = ap.parse_args()

    root = Path(args.repo).resolve()
    if not root.is_dir():
        sys.exit(f"Not a directory: {root}")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    result = scan(root, args.max_hits)
    (out / "recon.json").write_text(json.dumps(result, indent=2, default=str))
    md = render_md(result)
    (out / "recon.md").write_text(md)

    print(md)
    print(f"\n---\nWrote {out/'recon.md'} and {out/'recon.json'}")


if __name__ == "__main__":
    main()
