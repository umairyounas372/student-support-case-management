# Security milestone commit guide

11 December 2026. Four new, reviewable increments for the active repository. Files are prepared in D:\Assignment because automated writes to the copied folder are restricted. The copy script stages only its explicit manifest when -Stage is selected; it never commits or pushes. PDFs, databases, keys, backup/checkpoint files and local environments are excluded. Stop the servers while applying milestones; do not rotate real keys merely to install the code.

Run these from D:\Umair\Student Support Case Management System. Review each staged diff before committing. Use a feature branch for new work if desired: `git switch -c feature/security-completion`. New timestamps represent current work. Do not claim blocked scans or public deployment as successful.

## Milestone 1: Add encrypted recovery, key rotation and audit checkpoints

- Support a primary-first MultiFernet ring while retaining single-key compatibility.
- Add authenticated matched-store backups, verified restore to new directories and restored-session revocation.
- Rotate descriptions, messages and notes atomically with rollback on failure.
- Add encrypted audit checkpoints that detect alteration/deletion of previously recorded history.
- Add synthetic recovery, key-ring and audit-integrity regression tests; exclude private security artefacts from Git.

```powershell
& "D:\Assignment\scripts\Apply-SecurityMilestone.ps1" -Milestone 1 -Stage
git diff --cached --stat
git diff --cached --check
git commit --file "D:\Assignment\docs\planning\commit-messages\security-01.txt"
git push
```

## Milestone 2: Harden transport, static serving and production configuration

- Add trusted-host/body/form limits, HTTPS and maintenance gates, and explicit single-proxy trust.
- Serve compiled frontend assets with restrictive CSP and consistent security headers; reject arbitrary/private paths.
- Require existing production stores, safe secrets, secure cookies and available shared Redis; refuse insecure remote Redis and safe-fail on storage outages.
- Add localhost/future-production Caddy and Redis templates plus an explicit Windows instance ACL helper.
- Add CSRF, oversize, host, transport, cookie, storage-failure and static-path tests; improve narrow-header layout.
- Real TLS, Redis and host ACL deployment remain unperformed.

```powershell
& "D:\Assignment\scripts\Apply-SecurityMilestone.ps1" -Milestone 2 -Stage
git diff --cached --stat
git diff --cached --check
git commit --file "D:\Assignment\docs\planning\commit-messages\security-02.txt"
git push
```

## Milestone 3: Add concurrent security tests and repeatable verification tooling

- Return a conflict for already-stale status requests before transition validation while retaining the conditional write guard.
- Exercise two simultaneous requests and assert one successful mutation and one conflict.
- Add an isolated browser workflow runner with disposable SQLite data and a temporary Chromium profile.
- Add offline source guardrails, optional pip-audit/Bandit/npm audit checks and GitHub Actions verification.
- Browser startup and external advisory scans are blocked locally; no remote CI success is claimed.

```powershell
& "D:\Assignment\scripts\Apply-SecurityMilestone.ps1" -Milestone 3 -Stage
git diff --cached --stat
git diff --cached --check
git commit --file "D:\Assignment\docs\planning\commit-messages\security-03.txt"
git push
```

## Milestone 4: Document PDF security coverage, evidence and residual risks

- Map both assessment PDFs and all STRIDE categories to implemented controls, tests and explicit limitations.
- Document maintenance, recovery, key activation, external audit checkpoints and future hosting acceptance.
- Record 113 passing backend tests, 94 percent statement coverage, frontend checks and blocked browser/advisory tools.
- Update requirements, architecture, schema, traceability, planning, evaluation, setup paths, repository URL and AI disclosure.
- Provide milestone-specific staging commands without assessment PDFs or private data.

```powershell
& "D:\Assignment\scripts\Apply-SecurityMilestone.ps1" -Milestone 4 -Stage
git diff --cached --stat
git diff --cached --check
git commit --file "D:\Assignment\docs\planning\commit-messages\security-04.txt"
git push
```

## Verify after all four copies

No additional database schema migration is introduced by these security milestones; the earlier access-settings tables must already be initialised. Normal local HTTP development commands remain unchanged.

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
cd ..\frontend
npm run lint
npm run build
cd ..
.\.venv\Scripts\python.exe scripts/security_checks.py
node tests/e2e/browser.mjs
git status --short
```

If a commit is made on a new feature branch, its first push needs `git push -u origin feature/security-completion` instead of plain git push. Subsequent pushes can use git push. If staying on the existing tracked main, the four examples work directly.

The prepared commit bodies state implementation and limits; the evidence report records only observed results. The complete browser suite and online scans must be run on a machine where they are available, and their real outputs reviewed before claiming completion of those checks.
