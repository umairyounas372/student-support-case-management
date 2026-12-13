# Source readability and formatting

13 December 2026. Formatting of first-party source; no feature, permission or security-policy change is intended.

## Scope and conventions

- Python application, unit/integration tests, WSGI entrypoint, security scripts and isolated E2E server: Black 26.12.0, four-space indentation and 88-character target width.
- React/JSX, JavaScript, CSS, frontend HTML/configuration and browser tests: Prettier 3.10.2, two-space indentation and 88-character target width.
- Compact JSX props/callbacks, Python calls/dictionaries and CSS declarations are split into readable blocks where the formatter requires it; short expressions remain on one line.
- `.prettierrc.json`, `pyproject.toml` and `.editorconfig` preserve these formatting conventions. Generated bundles, vendor dependencies, lockfiles, database files and keys are excluded.
- Python: 44 files reformatted, nine already compliant. All 53 before/after syntax trees are identical, using Python AST comparison without source-position attributes.

## Verification

- Black check: all 53 Python files compliant.
- Prettier check: all selected frontend/browser files compliant.
- Frontend ESLint: passed.
- Production frontend build: passed, 35 modules.
- Playwright: one complete workflow passed in 11.0 seconds, body 7.5 seconds, after both Python and frontend formatting.
- Five Node readiness tests: passed.
- Offline source guardrails: passed, no findings within their limited scope.
- Full backend regression: **113 passed in 86.81 seconds** after formatting.

## Applying and maintaining

`scripts/Apply-CodeFormatting.ps1` copies an explicit 88-file manifest to the active project and backs up existing destination files in a unique temporary directory whose path is printed. The manifest includes first-party source, formatting configuration and this evidence/AI disclosure; it excludes databases, keys, PDFs, node_modules, virtual environments, dist and Git history. Review the source diff before committing. The formatter tools used by the agent are isolated under ignored `.tools`; runtime dependencies and lockfiles are unchanged.

For future formatting, install the recorded formatter versions in a development environment, then run Black over the listed Python source directories and Prettier over the frontend/browser source. The checked-in configuration is editor-readable; no formatting runtime dependency or new CI gate is added by this change. Unchanged Python syntax and passing checks provide evidence of retained behaviour within the tested scope; this is not exhaustive behavioural equivalence or production acceptance.

## Subsequent CI finding

Formatting run #7 (742be39) failed at Bandit after moving three existing expression-specific SQL review markers. See [formatting CI follow-up](formatting-ci-followup.md) for reproduction, the comment-only correction, local checks and pending remote confirmation. The local passes above did not include a Bandit run before the first formatting push.
