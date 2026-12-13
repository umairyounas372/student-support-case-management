# Administrator workflow guide

10 December 2026. This milestone adds administrator account management, case lifecycle operations and read-only audit review. Use synthetic data; no production or legal compliance claim is made.

## Accounts

Sign in as an administrator and choose Accounts in the workspace navigation. Create student, support staff or administrator accounts. Student accounts require a unique student number and course. New users receive a temporary password of 15-128 characters and must replace it before using case features. Do not share credentials in public repository issues or chat logs; use an approved private channel.

Select an account to update its name, role, student details and active state. Username is immutable. Saving changes increments the security version and ends existing sessions for that account. Self-updates return the administrator to sign-in. The last active administrator cannot be deactivated or demoted. Updates use a version check, so stale forms cannot overwrite newer changes.

Reassign staff open cases before deactivation or changing their role. Students with case history must retain their student role; deactivation remains available. Accounts with case/message/note references cannot be deleted and should remain inactive. These checks validate logical references across two stores; an in-flight cross-store race remains possible and is not presented as strict distributed atomicity.

Password reset requires your current administrator password, replaces the target password, invalidates their sessions and requires a change at next login. Verify the account holder's identity using university policy before resetting; this prototype does not automate identity verification. Resets and deletions are separately rate limited. No temporary password is returned by the API or written to audit logs.

## Case retention

Close a case before choosing Archive closed case. Archived content remains visible within normal role/ownership scope and cannot be changed. Use Show archived cases to find it, then Restore case to bring it back to normal closed-case lists. Reopening is a separate status change and requires an active assignee.

Archive/restore increments the case version and records a case audit event within the same database transaction. Account mutations and identity audit events share the identity database transaction. SQLite's identity write lock is acquired before evaluating the last-administrator rule.

## Synthetic deletion gate

Deletion is disabled by default and prohibited when APP_ENV=production selects production configuration. Only when every record is synthetic may the trusted local operator set this in the backend PowerShell session before starting Flask:

```powershell
$env:PROTOTYPE_DATASET = 'synthetic'
..\.venv\Scripts\python.exe -m flask --app wsgi run --host 127.0.0.1 --port 5000
```

This is an operator assertion about the dataset, not an automatic classifier or proof that records are synthetic. Do not enable it on real student data. To disable it, stop Flask, run `Remove-Item Env:PROTOTYPE_DATASET` in that terminal and restart. Root .env is not auto-loaded.

The UI only offers case deletion for archived cases and account deletion for inactive accounts. Each requires typing the complete record ID, confirming synthetic use, and entering your administrator password. The API repeats the gate, state, version, reference and password checks. Referenced accounts cannot be deleted; archived closed synthetic cases can be deleted along with their messages/notes. Minimal audit events retain historical actor/target IDs without sensitive content. There is no live-data undo, physical secure erasure guarantee or backup purge. Live university deletion remains blocked pending approved retention policy.

## Audit review

Choose Audit activity. Filter by identity/case source, success/denied outcome and exact action name (for example case_archived, account_updated or password_reset_by_admin). Results merge both stores by UTC timestamp and a deterministic source/ID tie-breaker. The interface formats time in the browser's timezone. Events include IDs rather than copied student disclosures or passwords.

Audit browsing and administrator case-detail viewing are logged. Failed role checks and administrator reauthentication failures generate denied identity events. Audit endpoints expose no write/edit/delete route. This is application-level accountability; a privileged host operator can still modify local files.

Pagination returns 25 events per page with a 100-page bound to limit work per request. Narrow filters for older history; very deep history with a common action may remain inaccessible until keyset pagination/export is added. New events can shift offset-based pages between requests: the UI does not provide a frozen audit snapshot or globally serialised cross-store order.

## Verification and remaining work

Updated 13 December: backend integration tests cover access denial, session revocation, last-administrator protection, version conflicts, reference retention, archive/restore/delete, deletion gates, cascade cleanup, minimal audit preservation and rollback. The passing Playwright workflow covers account listing/creation, editor/reset-form visibility, audit details, assignment/status and role restrictions; it does not execute all administrator UI actions. Encrypted backup/restore and key rotation are implemented and synthetically tested; see security-operations.md. Actual operator recovery, broader keyboard/mobile acceptance and production deployment remain unverified. See ../testing/security-completion-report.md for current results.

## Audit event details

Audit activity now includes View details for each event. New case events retain non-content context in case_audit_details: exact encrypted entry reference, actor role at the time, status before/after, staff reassignment and archive state. Administrator-only detail reads fetch the linked request/message/note from encrypted case storage and are themselves audited. Names are resolved from current account profiles; actor IDs remain visible. Operation result (success/denied) is separate from case workflow status.

Existing events remain intact. Legacy rows have no recorded exact entry link or previous values; the interface explicitly marks this limitation and does not infer transitions from the current case state. Deleting case content leaves minimal event/context history but makes its text unavailable. Audit listing still excludes plaintext content, and detail responses carry no-store headers.

For an existing installation run the Flask init-db command to add the context table before restarting Flask. This additive table creation does not modify or delete existing event rows.
