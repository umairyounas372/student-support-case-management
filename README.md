# Student Support Case Management System

COM7033 Secure Software Development assessment. Target submission: 14 December 2026 (extension reported by student).

## Current status

Authentication and core case workflows are implemented: student requests, scoped case lists, administrator assignment, staff status updates, public messages, staff-only notes, encrypted support content and case audit writes. Administrator account management, password reset, archive/restore, gated synthetic deletion and merged read-only audit review are now available. Profile/custom roles and individual access controls are implemented. Authenticated backup/restore, key rotation, audit checkpoints and deployment guards now have synthetic tests. Managed Playwright browser workflows now pass locally. The user confirmed a green GitHub Actions run after the UI update; the configured pipeline includes dependency and static security scans. See the current verification report for evidence provenance and thresholds. Future production hosting is not performed. Use synthetic data only.

## Structure

- `backend/app/config`: application configuration.
- `backend/app/extensions`: extension instances.
- `backend/app/modules`: feature blueprints; each future feature separates routes, validation and business services as needed.
- `backend/app/models`, `security`, `utils`: persistence, shared security and utilities.
- `backend/tests`: unit and integration tests.
- `frontend/src`: React application, feature modules and shared UI.
- `docs`: requirements, planning, design, security, testing, deployment and evaluation evidence.
- `tests/e2e`: isolated browser workflow runner and disposable test server.
- `scripts`: developer automation.

## Local development (PowerShell)

From the project root, start the backend:

```powershell
cd backend
..\.venv\Scripts\python.exe -m flask --app wsgi run --host 127.0.0.1 --port 5000
```

From a second terminal at the project root:

```powershell
cd frontend
npm ci
npm run dev
```

Vite forwards `/api` requests to `http://127.0.0.1:5000`. The API health endpoint is `/api/health`. Same-origin serving of the compiled React build is implemented behind SERVE_FRONTEND; current development still uses Vite. See docs/deployment/production-hardening.md before future hosting.

Install backend dependencies into a virtual environment using `backend/requirements.txt`. It records the installed environment for reproducibility. SQLite is included with Python.

## Checks

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest
cd ..\frontend
npm run lint
npm run build
```

## Development practice

Use `main` for reviewed working milestones and `feature/<description>` branches for subsequent changes. Commit real increments with descriptive messages. Local commits must eventually be pushed to the student's GitHub repository; the repository is connected to https://github.com/umairyounas372/student-support-case-management and the initial setup was pushed by the student.

Secrets, local databases, environments and generated dependencies are excluded from Git. The example environment file is documentation only; automatic loading from the root is not configured. Production must use HTTPS, secure cookies, private secrets and deployment-specific configuration.

## AI assistance

See `docs/ai-use.md`. The student must review, understand, test and accurately acknowledge assistance in accordance with the assessment brief.

## Requirements baseline

See [requirements](docs/requirements/requirements.md) and [role permissions](docs/requirements/permissions.md). These define the implemented baseline and remaining acceptance criteria; use the traceability and compliance matrix for evidence.

## Design baseline

- [Architecture and trust boundaries](docs/design/architecture.md)
- [Database design](docs/design/database.md)
- [STRIDE threat model](docs/security/threat-model.md)

These describe the implemented prototype and explicitly label future deployment work. See docs/security/pdf-compliance-matrix.md for assessment mapping.

## Authentication setup

See [local authentication guide](docs/deployment/local-auth-setup.md) for account provisioning and startup. No default credentials are included.

## Case workflow

See [case workflow guide](docs/deployment/case-workflow.md) for the synthetic student/admin/staff demonstration.

## Administrator workflows

See [administrator guide](docs/deployment/administrator-guide.md) for accounts, case retention, deletion safeguards and audit review.

## Security completion and evidence

- [PDF compliance matrix](docs/security/pdf-compliance-matrix.md)
- [Security verification results](docs/testing/security-completion-report.md)
- [Backup, restore, rotation and audit checkpoints](docs/deployment/security-operations.md)
- [Future production hardening](docs/deployment/production-hardening.md)
- [Risk and ethical evaluation](docs/evaluation/security-evaluation.md)
- [Milestone commit instructions](docs/planning/security-commits.md)

From the project root, after building the frontend:

```powershell
.\.venv\Scripts\python.exe scripts/security_checks.py
node tests/e2e/browser.mjs
```

Browser tests use Playwright-managed Chromium, disposable synthetic databases and a random loopback test server. They do not use normal application credentials or records. Install the isolated test package and its matching browser before running the compatibility entrypoint above:

```powershell
Push-Location tests/e2e
npm ci
npx playwright install chromium
npm test
Pop-Location
```

CI uses `npx playwright install --with-deps chromium` for the matching Linux browser dependencies. E2E_PYTHON may select the project Python interpreter. The old E2E_BROWSER/raw-CDP runner is no longer used. Reports and failure traces are under test-results/e2e; production certificate validation remains enabled.

The browser test command automatically rebuilds frontend/dist before starting the isolated server. This prevents an old compiled bundle from being tested after source changes. Both npm test in tests/e2e and the root browser.mjs compatibility command use this build guard.

Optional online review requires backend/requirements-security.txt and reachable advisory services:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-security.txt
.\.venv\Scripts\python.exe scripts/security_checks.py --online
```

Earlier local advisory/browser blockers are retained as historical evidence. Local Playwright and user-confirmed green CI now supersede those blockers for the configured checks; online scans were not rerun locally during this documentation review. See [current verification](docs/testing/security-completion-report.md) for exact coverage and remaining browser acceptance. The final assessment still needs the dated evidence appendix, clean-install/ZIP review and submission of the repository URL and complete artefact.
