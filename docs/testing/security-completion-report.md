# Current security and regression verification

Updated 13 December 2026. This report is the current evidence baseline. Earlier milestone reports retain their dated results; their outstanding-work statements describe those earlier milestones.

Checks use disposable synthetic stores. The active project is D:\Umair\Student Support Case Management System; the agent verified the matching working copy in D:\Assignment. Earlier successful remote runs were user-confirmed. New screenshots show formatting run #7 (742be39) failed at Bandit; the local correction is documented in formatting-ci-followup.md and awaits a new remote run. No active-project data, keys or Git history were changed by verification.

## Current results and provenance

| Check | Outcome and source |
| --- | --- |
| Full backend regression suite | Agent-executed on 13 December: **113 passed in 66.44 seconds** |
| pytest-cov statement coverage | **94%**; 1,438 statements, 85 missed. This is statement coverage, not branch coverage or a security certification |
| Frontend ESLint and production build | Agent-executed and passed after the full application name and logo-matched maroon/white changes; 35 modules compiled |
| Playwright browser workflow | Agent-executed against the rebuilt frontend: **1 passed in 8.4 seconds**, workflow body 5.8 seconds; synthetic student, staff and administrator UI/API assertions remained enabled |
| Readiness tests | Agent-executed on 13 December: **5 passed**, 0 failed |
| Offline source guardrails | Agent-executed on 13 December: passed, no findings within the deliberately narrow check scope |
| GitHub Actions | The earlier UI run was user-confirmed green. Subsequent formatting run #7 (742be39) failed at Bandit; later steps were skipped. Local correction passes Bandit and six targeted tests, but remote confirmation is pending. The checked-in workflow includes backend/coverage, frontend lint/build, guardrails, pip-audit, Bandit, frontend and E2E dependency audits, readiness and Playwright. This is user-confirmed CI success at configured thresholds; no new run ID, commit hash or scan counts are invented |
| Public hosting, real Redis and host ACL verification | Not performed; current target remains localhost with synthetic data |
| Fresh-machine setup, final ZIP and submission | Not yet verified/completed |

See [formatting CI follow-up](formatting-ci-followup.md) for the newer static-analysis regression and its pending remote acceptance. Earlier custom Chrome/CDP failures and unavailable local scanner dependencies are historical observations. Managed Playwright replaced that runner and subsequently passed locally; CI success supersedes the earlier remote failure. Online scans were not rerun locally during this documentation review. A green configured scan does not establish absence of vulnerabilities below its threshold or outside its scope.

## Browser assertions actually exercised

- Compiled login document, exact application title and successfully decoded university logo.
- Sign-in for student, other student, staff and administrator; signed-in identity, profile details, Escape dismissal and sign-out.
- Repeated active request filter does not leave the list loading.
- Student request submission with script text rendered inert; other-student UI isolation and direct API denial.
- Administrator assignment and status update; assigned staff public response and private note; no private notes returned to a student.
- Account listing, selected editor, password-reset form visibility and creation of an extra synthetic student.
- Administrator audit-detail expansion.
- Custom role creation/assignment, reauthentication and restricted UI plus direct API denial.
- 390px viewport horizontal-overflow check on the final staff case screen and no uncaught page errors throughout.

This single automated workflow is not an exhaustive browser acceptance suite. Password reset execution, temporary-password UI completion, archive/restore/delete through the UI, individual overrides and pagination, full keyboard/screen-reader use and mobile checks across all pages still need manual or expanded browser evidence. Their existing backend tests are not described as browser coverage.

## Backend and security evidence

- Authentication: hashing, generic failures, throttling, CSRF, expiry, cookie replay and revoked/inactive sessions.
- Case workflows: ownership/assignment scopes, public/private separation, status transitions, allowlists, encrypted content and contextual tampering rejection.
- Administration/access: account reset and forced-change rules, last-admin protection, versions, scoped custom roles/overrides and server enforcement.
- Lifecycle/audit: archive/restore, gated synthetic deletion, reference guards, minimal/contextual events and local rollback.
- Recovery: paired authenticated backup/restore, separate key custody, wrong/tampered key rejection, session invalidation, transactional key rotation and failure rollback.
- Audit checkpoints: retained authenticated references detect modified/deleted recorded history; local host compromise remains a limitation.
- Hardening: request bounds, Host/proxy/HTTPS guards, cookie/header/static-path checks, storage outages and safe errors.
- Concurrent edits: two simultaneous status writes produce one success and one conflict. This does not establish multi-process capacity or cross-store serialisability.

## Repeatable commands

From the project root in PowerShell:

```powershell
Push-Location backend
try {
    ..\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
} finally { Pop-Location }

npm --prefix frontend run lint
.\.venv\Scripts\python.exe scripts/security_checks.py
node --test tests/e2e/readiness.test.mjs

Push-Location tests/e2e
try {
    npm ci
    npx playwright install chromium
    npm test
} finally { Pop-Location }
```

The browser package pretest rebuilds frontend/dist automatically and uses its pinned matching Chromium. It does not use normal application credentials or records. See ci-browser-followup.md for the failure/fix history and ui-refresh-report.md for the interface change. Future deployment acceptance remains in ../deployment/production-hardening.md; clean installation, evidence appendix, ZIP integrity and Moodle submission remain delivery tasks.
