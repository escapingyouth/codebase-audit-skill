# Security Policy

## Reporting a vulnerability

Report security issues privately via GitHub's [private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability)
on this repository, or by email to mke.appiah@gmail.com. Please do not open a public issue.

## Scope

This repository contains Markdown instructions and one read-only Python script.
`scripts/recon.py` reads files, runs `git log`/`git tag` against the target repository,
and writes output only to the directory given by `--out`. It makes no network calls and
executes nothing from the audited repository.

Reports of the script writing outside its output directory, executing target-repo
content, or exfiltrating data are in scope and will be treated as high priority.
