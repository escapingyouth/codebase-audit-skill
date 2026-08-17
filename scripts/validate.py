#!/usr/bin/env python3
"""
Validate the repository before publishing.

Checks:
  1. Both manifests are valid JSON with required fields
  2. The marketplace plugin source is a './'-prefixed path that exists, or a
     valid source object (a bare name fails install: "source: Invalid input")
  3. Manifest versions match each other (a mismatch installs silently stale)
  4. SKILL.md frontmatter is present, parseable, and within limits
  5. Every reference file linked from SKILL.md exists
  6. Every regex in recon.py compiles
  7. recon.py runs clean against this repository
  8. Every relative markdown link resolves
  9. No placeholder values (YOUR_USERNAME / YOUR_NAME) remain

This does not replace `claude plugin validate .`, which applies the official
manifest schema the installer uses. Run both before publishing.

Exit code 0 = ready to publish.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "plugins" / "codebase-audit" / "skills" / "codebase-audit"
MARKET = ROOT / ".claude-plugin" / "marketplace.json"
PLUGIN = ROOT / "plugins" / "codebase-audit" / ".claude-plugin" / "plugin.json"

errors: list[str] = []
warnings: list[str] = []


def check(condition, message):
    if not condition:
        errors.append(message)
    return condition


def main() -> int:
    # 1. manifests
    try:
        market = json.loads(MARKET.read_text())
        plugin = json.loads(PLUGIN.read_text())
    except (json.JSONDecodeError, OSError) as e:
        print(f"FAIL: cannot read manifests: {e}")
        return 1

    check("name" in market, "marketplace.json missing 'name'")
    check("plugins" in market and market["plugins"], "marketplace.json has no plugins")
    check("name" in plugin, "plugin.json missing 'name'")

    entry = market["plugins"][0] if market.get("plugins") else {}
    check(entry.get("name") == plugin.get("name"),
          f"plugin name mismatch: marketplace='{entry.get('name')}' plugin='{plugin.get('name')}'")

    # 2. source must be a './'-prefixed relative path or a source object.
    # A bare name like "codebase-audit" is rejected at install with
    # "source: Invalid input" even when metadata.pluginRoot is set.
    src = entry.get("source")
    if check(src is not None, "marketplace entry missing 'source'"):
        if isinstance(src, str):
            if check(src.startswith("./"),
                     f"source must start with './': {src!r}"):
                target = ROOT / src
                check(target.is_dir(), f"source path does not exist: {src}")
                check((target / ".claude-plugin" / "plugin.json").exists(),
                      f"source has no .claude-plugin/plugin.json: {src}")
            if "pluginRoot" in market.get("metadata", {}):
                warnings.append(
                    "metadata.pluginRoot is set alongside a relative source — "
                    "prefer one explicit path to avoid double-prepending")
        else:
            check(isinstance(src, dict) and "source" in src,
                  f"source object must have a 'source' key: {src!r}")

    # 3. version sync
    mv, pv = entry.get("version"), plugin.get("version")
    check(mv and pv, "version missing from one or both manifests")
    check(mv == pv, f"VERSION MISMATCH: marketplace={mv} plugin={pv} — this installs stale silently")

    # 4. skill frontmatter
    skill_md = SKILL_DIR / "SKILL.md"
    if check(skill_md.exists(), f"missing {skill_md}"):
        text = skill_md.read_text()
        fm = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        if check(fm, "SKILL.md has no YAML frontmatter"):
            body = fm.group(1)
            name = re.search(r"(?m)^name: (.+)$", body)
            desc = re.search(r"(?m)^description: (.+)$", body)
            check(name, "frontmatter missing 'name'")
            check(desc, "frontmatter missing 'description'")
            if name:
                check(re.fullmatch(r"[a-z0-9-]+", name.group(1).strip()),
                      f"skill name must be lowercase-hyphenated: '{name.group(1)}'")
            if desc:
                n = len(desc.group(1).strip())
                check(n <= 1024, f"description is {n} chars; maximum is 1024")
                if n < 200:
                    warnings.append(f"description is only {n} chars — may under-trigger")

        # 5. referenced files exist
        for rel in sorted(set(re.findall(r"`(references/[\w.-]+\.md|assets/[\w.-]+\.md|scripts/[\w.-]+\.py)`", text))):
            check((SKILL_DIR / rel).exists(), f"SKILL.md references missing file: {rel}")

    # 6. regexes compile
    recon = SKILL_DIR / "scripts" / "recon.py"
    if check(recon.exists(), "missing scripts/recon.py"):
        import importlib.util
        spec = importlib.util.spec_from_file_location("recon", recon)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
            total = 0
            for dom, pats in mod.PATTERNS.items():
                for label, rx, _note in pats:
                    total += 1
                    try:
                        re.compile(rx)
                    except re.error as e:
                        errors.append(f"regex does not compile: {dom}::{label} — {e}")
            print(f"  {total} recon patterns compile")
        except Exception as e:  # noqa: BLE001
            errors.append(f"recon.py failed to import: {e}")

        # 7. recon runs end to end
        try:
            r = subprocess.run(
                [sys.executable, str(recon), str(ROOT), "--out", "/tmp/_validate_recon"],
                capture_output=True, text=True, timeout=180)
            check(r.returncode == 0, f"recon.py exited {r.returncode}: {r.stderr[-400:]}")
        except subprocess.SubprocessError as e:
            errors.append(f"recon.py failed to run: {e}")

    # 8. relative markdown links resolve
    for md in sorted(ROOT.rglob("*.md")):
        if ".git" in md.parts:
            continue
        for m in re.finditer(r"\]\((?!https?://|#|mailto:)([^)]+)\)", md.read_text()):
            target = (md.parent / m.group(1).split("#")[0]).resolve()
            check(target.exists(),
                  f"broken link in {md.relative_to(ROOT)}: {m.group(1)}")

    # 9. placeholders
    for f in [MARKET, PLUGIN, ROOT / "README.md", ROOT / "LICENSE"]:
        if f.exists() and re.search(r"YOUR_(USERNAME|NAME)|you@example\.com", f.read_text()):
            warnings.append(f"placeholder value still present in {f.relative_to(ROOT)}")

    for w in warnings:
        print(f"  WARN  {w}")
    for e in errors:
        print(f"  FAIL  {e}")

    if errors:
        print(f"\n{len(errors)} error(s) — not ready to publish")
        return 1
    print(f"\nAll checks passed{' with ' + str(len(warnings)) + ' warning(s)' if warnings else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
