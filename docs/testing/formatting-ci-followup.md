# Formatting-related Bandit follow-up

13 December 2026. User screenshots identify GitHub Actions run #7, commit 742be39, failing at Python static security analysis after backend tests, lint/build, source guardrails and Python dependency advisories passed. The screenshots do not contain the expanded Bandit output. The next frontend/advisory/browser stages were skipped in that failed run, not passed.

## Local reproduction and correction

Bandit 1.9.4, within the configured >=1.8,<2 range, reproduced three medium-severity/medium-confidence B608 findings in the formatted audit_integrity.py and recovery.py. Black had moved the existing per-expression review comments to closing parentheses, away from the SQL expression lines. B608 then reported the module-owned identifier interpolation again. Explanatory text appended to the old nosec markers also produced scanner comment warnings.

Moved each existing `# nosec B608` marker onto its SQL f-string line and kept the rationale in a separate comment. The SELECT/UPDATE identifiers remain derived exclusively from the module's fixed table/column/key constants; UPDATE data values remain parameter-bound. This restores the pre-formatting, expression-specific review exception. It does not add a global skip, change the scanner threshold, disable the CI step or change executable SQL.

## Verification

- Before correction: Bandit reports three B608 findings on the saved formatted versions.
- After correction: `python -m bandit -r backend/app -ll` exits 0 with no reported findings; three existing B608 exceptions apply to the reviewed expressions. This is a scoped scan result, not an absence-of-vulnerabilities claim.
- Black reformat/check leaves both corrected files compliant and retains the expression-line markers.
- Python AST comparison confirms both executable syntax trees are unchanged.
- Targeted recovery and audit integrity suites: **6 passed in 3.91 seconds**.
- Latest remote run remains failed until a new commit is pushed and its full workflow succeeds. Do not record downstream checks from run #7 as passed.
