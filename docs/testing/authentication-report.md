# Authentication milestone verification

> Historical milestone report. Counts and outstanding items below describe that dated stage. For the current 13 December results, implemented recovery controls, passing Playwright and user-confirmed green CI, see [current verification](security-completion-report.md).

Date: 10 December 2026. Executed locally on Windows with Python 3.14.3, Flask 3.1.3, Node 26.15.0 and Vite 8.4.2.

| Check | Result | Evidence/coverage |
| --- | --- | --- |
| Backend unit and integration suite | 36 passed | `cd backend; ..\.venv\Scripts\python.exe -m pytest -q` |
| JavaScript lint | Passed | `cd frontend; npm run lint` |
| Production frontend compilation | Passed | `cd frontend; npm run build` |
| Schema initialisation | Passed | Flask `init-db` completed without deleting records |
| Secret/data exclusion | Passed | Git ignores backend/instance/.session-key and identity.db |
| Browser end-to-end and visual acceptance | Not executed | Browser-test dependency is not installed; manual acceptance remains outstanding |

Verified behaviours include anonymous rejection, student/staff/admin guards, generic login failure for unknown/inactive/wrong credentials, field injection rejection, cookie replay rejection after logout, account-state/version changes, current-role reloading, idle/absolute expiry, CSRF rotation, forced temporary-password change, hash storage, minimal identity audit content, failed-account throttling and private CLI provisioning. Tests use disposable synthetic databases; they do not expose real records or create default accounts in the development database.

Initial test run found the throttling test enabled configuration after extension initialisation; the fixture now enables it before app creation. The final suite passes with actual rate limiting enabled for that test. An ESLint error required preserving the original cause when wrapping network errors; it was corrected before the successful lint/build.

Coverage limits: tests do not prove case ownership/assignment rules (case routes do not exist yet), full audit review, reset/admin CRUD, field encryption, backup recovery, deployment HTTPS or production shared rate-limit storage. No code coverage percentage or full STRIDE mitigation is claimed. The CSP currently protects API responses; static frontend policy is a deployment task.

Manual acceptance checklist: provision each role, sign in, refresh, sign out, change a temporary password, test keyboard focus/error announcements and inspect the layout on desktop/mobile. Confirm API proxy connectivity with both services running. No running server or successful browser login is implied by the compilation result.

Primary implementation references:
- [Flask-Login session management](https://flask-login.readthedocs.io/en/latest/)
- [Flask-WTF CSRF protection](https://flask-wtf.readthedocs.io/en/1.2.x/csrf/)
- [Flask-Limiter](https://flask-limiter.readthedocs.io/en/stable/)
