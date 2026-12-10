# Security completion verification

11 December 2026. All exercises use disposable synthetic test stores. The existing user development databases, keys and remote repository were not modified by these tests.

## Executed results

| Check | Actual outcome |
| --- | --- |
| Full backend suite after final code changes | **113 passed in 61.93 seconds** |
| Statement coverage, pytest-cov | **94%** (1,438 statements, 84 missed); statement coverage is not branch coverage or vulnerability certification |
| Frontend ESLint | Passed |
| Frontend production build | Passed; 33 modules compiled |
| Browser runner syntax | Node syntax check passed |
| Offline AST/private-key/raw-HTML source guardrails | Passed; deliberately narrow supplementary checks |
| Milestone installer verification | PowerShell syntax passed; all four copy stages verified against source hashes in an isolated destination (51 files); no PDFs copied |
| Earlier user browser check | User reported profile visibility and read-only staff-role workflow passed; not an independent full-suite result |
| Expanded automated browser run | Blocked before first test: Chrome crash-reporting startup fails under this execution environment; Edge also exits without a usable debugging target |
| pip-audit and Bandit | Blocked: optional security tools are not installed here |
| npm vulnerability audit | Blocked: advisory endpoint connection reset; no clean vulnerability result is claimed |
| Public production deployment / real Redis / server ACLs | Not executed; localhost is the current user target |
| Remote GitHub Actions | Workflow added; no remote execution result asserted |

## New evidence

- test_recovery.py: paired authenticated backup/restore, ciphertext/plaintext preservation checks, separate key custody, session-version increment, wrong/tampered keys, no overwrite, new-key verification, full rotation rollback and dangling/missing-store rejection.
- test_keyring.py and test_encryption_setup.py: old-key reads/new-primary writes, ambiguous/duplicate key rejection, persistent keys and no silent regeneration over encrypted records.
- test_audit_integrity.py: authenticated encrypted checkpoint, allowed new events, altered/deleted history and wrong-key/file-tamper rejection.
- test_security_hardening.py: admin CSRF negatives, request-size rejection, hostile Host, safe errors, maintenance/HTTPS handling, secure cookie/HSTS settings, ignored forged forwarded headers, same-origin static/CSP, path restrictions, safe rate-store failures and script/SQL payload storage as data.
- test_concurrent_updates.py: two simultaneous status writes produce one 200 and one 409, exactly one new version and one successful mutation audit event. This is one bounded request-thread test, not a capacity or cross-store serialisability proof.

The prior authentication, case, administration, audit-detail and custom-access suites continue to pass. Development failed runs were corrected before the final full run: an already-stale status needed a version conflict before transition validation; backup tests needed an output directory outside the simulated live instance; audit mutation tests were adjusted to mutate checkpointed rows explicitly. Only the final results above are claimed.

## Repeat from the active copied project

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
cd ..\frontend
npm run lint
npm run build
cd ..
.\.venv\Scripts\python.exe scripts/security_checks.py
node tests/e2e/browser.mjs
```

The browser runner uses an isolated synthetic server on a random loopback port, not normal running app data; Chrome/Edge must be installed. Keep the browser sandbox enabled. A blocked launch is a blocked check, not a reason to claim success or disable isolation. Install optional scanner requirements and run --online when connectivity is available; review and remediate actual tool findings. Template configuration needs review and deployment acceptance on the future target host.
