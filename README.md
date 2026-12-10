# Student Support Case Management System

COM7033 Secure Software Development assessment. Target submission: 14 December 2026 (extension reported by student).

## Current status

Authentication and core case workflows are implemented: student requests, scoped case lists, administrator assignment, staff status updates, public messages, staff-only notes, encrypted support content and case audit writes. Administrator account management, password reset, archive/restore, gated synthetic deletion and merged read-only audit review are now available. Browser acceptance, backup/key-rotation exercises and production deployment remain outstanding. Use synthetic data only.

## Structure

- `backend/app/config`: application configuration.
- `backend/app/extensions`: extension instances.
- `backend/app/modules`: feature blueprints; each future feature separates routes, validation and business services as needed.
- `backend/app/models`, `security`, `utils`: persistence, shared security and utilities.
- `backend/tests`: unit and integration tests.
- `frontend/src`: React application, feature modules and shared UI.
- `docs`: requirements, planning, design, security, testing, deployment and evaluation evidence.
- `tests/e2e`: future complete browser workflow tests.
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

Vite forwards `/api` requests to `http://127.0.0.1:5000`. The API health endpoint is `/api/health`. Production serving of the React build is not configured yet.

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

Use `main` for reviewed working milestones and `feature/<description>` branches for subsequent changes. Commit real increments with descriptive messages. Local commits must eventually be pushed to the student's GitHub repository; the repository is connected to https://github.com/umairyounas372/student-management and the initial setup was pushed by the student.

Secrets, local databases, environments and generated dependencies are excluded from Git. The example environment file is documentation only; automatic loading from the root is not configured. Production must use HTTPS, secure cookies, private secrets and deployment-specific configuration.

## AI assistance

See `docs/ai-use.md`. The student must review, understand, test and accurately acknowledge assistance in accordance with the assessment brief.

## Requirements baseline

See [requirements](docs/requirements/requirements.md) and [role permissions](docs/requirements/permissions.md). These specify planned behaviour; the current application remains the development foundation.

## Design baseline

- [Architecture and trust boundaries](docs/design/architecture.md)
- [Database design](docs/design/database.md)
- [STRIDE threat model](docs/security/threat-model.md)

These are proposed designs. Account/case features and their security tests remain to be implemented.

## Authentication setup

See [local authentication guide](docs/deployment/local-auth-setup.md) for account provisioning and startup. No default credentials are included.

## Case workflow

See [case workflow guide](docs/deployment/case-workflow.md) for the synthetic student/admin/staff demonstration.

## Administrator workflows

See [administrator guide](docs/deployment/administrator-guide.md) for accounts, case retention, deletion safeguards and audit review.
