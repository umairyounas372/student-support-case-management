# Core case workflow demonstration

10 December 2026. Use synthetic data only. Authentication/account provisioning commands are in local-auth-setup.md. No default credentials are included.

## Update and start

The current setup command adds the case schema without deleting existing identity accounts:

```powershell
cd "D:\Umair\Student Support Case Management System\backend"
..\.venv\Scripts\python.exe -m flask --app wsgi init-db
..\.venv\Scripts\python.exe -m flask --app wsgi run --host 127.0.0.1 --port 5000
```

In another terminal run `npm run dev` from D:\Umair\Student Support Case Management System\frontend. Restart an older Flask process so it loads the new routes. Use the Vite URL in the browser. Create a student, staff member and administrator using the hidden-password CLI if not already provisioned; do not reuse a production password.

## Demonstrate the workflow

1. Student: sign in, complete any required temporary-password change, choose New request, select a category and enter a synthetic description. Submit and inspect the New case.
2. Administrator: sign in, select the new case, choose an active staff member and save assignment. Administrators can review all cases; students cannot assign cases.
3. Assigned staff: sign in, select the assigned case and change status to In Progress. Add a public message and an internal staff note. Change status to Awaiting Student.
4. Student: inspect the public message and reply. The case returns to In Progress. The internal note is absent from student responses and UI.
5. Staff: close the case. Closed cases remain visible but reject new messages/notes until reopened. Staff/admin can reopen an assigned case.
6. Administrator: reassign the case to a second active staff account. The previous staff member loses list/detail/mutation access on subsequent requests.

Separate browser profiles can show multiple roles simultaneously. Signing out invalidates all sessions for that same account. Do not interpret a stale browser display as continued API authorisation.

## Concurrency, filters and pagination

Cases are listed 20 at a time with status/archive filters. Messages and notes use separate 25-entry pages; staff selection uses 50-entry pages. A mutation submits the version originally read. If another operation changed it, the API returns 409 without overwriting that work; reload the case and retry. Posted messages and notes are immutable.

## Storage and key handling

Descriptions, messages and notes use Fernet authenticated encryption. Envelopes bind content to record and field; message/note context also includes the parent case to reject relocation. Metadata (category/status/times/assignment), identities and audit identifiers are not field-encrypted and remain confidential.

Development first creates a private local backend/instance/.case-key. An empty legacy store can receive its first key; if records exist and the key is lost, startup refuses to invent a replacement. For production set CASE_ENCRYPTION_KEY explicitly. Never commit or share keys. Back up the original key separately from the matched database backup; key loss can make content unrecoverable. Key rotation tooling and recovery exercises are still future work.

Case mutation and audit event share the cases.db transaction; a failed event write rolls back the mutation. Role and identity checks use identity.db; this does not claim atomic cross-store revocation. See the database design for residual races.

## Verification and remaining acceptance

Updated 13 December: account administration/reset, archive/restore, guarded synthetic deletion and audit review are implemented. Encrypted backup/restore and key rotation have synthetic backend tests. Playwright has passed request submission, role isolation, assignment/status, public response and private-note workflows against the rebuilt UI. Agent-reviewed screenshots cover representative desktop pages. Remaining acceptance includes lifecycle actions through the UI, broader keyboard/mobile accessibility and actual-host TLS/shared throttling/recovery. See ../testing/security-completion-report.md for scope and evidence; administrator retention controls are available in the expandable case retention section.
