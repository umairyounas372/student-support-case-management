# Profile and access settings verification

> Historical milestone report. Counts and outstanding items below describe that dated stage. For the current 13 December results, implemented recovery controls, passing Playwright and user-confirmed green CI, see [current verification](security-completion-report.md).

11 December 2026.

## Automated results

- Full backend regression suite: **90 passed in 61.89 seconds** after the audit-denial event name was aligned with the existing permission_denied contract.
- New access-settings integration suite: six test cases, including parametrised non-administrator rejection, run as part of the full suite.
- Frontend ESLint and production build passed after the permission-aware case UI changes; Vite compiled 33 modules.
- Git diff whitespace checks and PowerShell copy-script parser checks passed.

Tests use disposable fixture databases, not the development/user records. Neither active-project database initialisation nor browser acceptance was performed by these checks. No Git commit or push is claimed for this enhancement.

## Verified behaviour

Non-administrators cannot read settings or create roles. Administrator configuration retains CSRF protection. Invalid or out-of-scope permissions, note-writing without note-reading, custom roles incompatible with an account's base scope, and attempts to restrict reserved administrator access are rejected. New role assignment revokes an existing staff session. After signing in again, the account receives its custom role name and effective permissions; forbidden status/note and administrative calls remain blocked on the backend. Empty overrides disable case access while profile/logout remain available. User and role stale-version writes are rejected; editing a role revokes assigned sessions. Profile responses include student number/course for the authenticated student. Audit evidence is checked for user-access updates. An incompatible persisted role fails closed.

The original 84 tests continue passing, including the existing ownership/assignment, audit context, encryption, account lifecycle and session safeguards. A schema upgrade is additive through init-db; a dedicated upgrade-from-every-historical-schema test has not been performed.

## Remaining browser acceptance

Verify header name/role, profile disclosure, outside click/Escape/focus handling and sign-out. Verify Settings create/edit, paginated account selection, role assignment, explicit user override and reauthentication after access changes. Confirm restricted users see hidden/disabled actions and that normal case workflows remain usable. Check narrow layouts and keyboard navigation. Build/lint/backend success do not establish those browser results.

See ../deployment/access-settings.md for upgrade instructions, scope ceilings and individual override semantics. Production deployment, recovery, key rotation and concurrency limitations from the earlier traceability report remain unchanged.
