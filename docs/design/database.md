# Database design

Updated 13 December 2026 | Implemented SQLAlchemy schema, including the access and audit-context tables described below.

## Physical stores and tables

11 December addition: identity.db now also defines access_roles (id, unique name, base_role, JSON permissions, version) and user_access (user_id PK/FK to users with ON DELETE CASCADE, nullable role_id FK to access_roles, nullable JSON permissions). Null permissions inherit; an empty list explicitly denies case capabilities. These are additive tables created by init-db, not new columns on users. Role edits and associated security-version increments share an identity transaction. See ../deployment/access-settings.md for upgrade and override semantics.

Files reside under backend/instance, outside public assets and Git. UUID identifiers reduce accidental enumeration but are not access controls. Models generate UTC timestamps. SQLite foreign keys are enabled on connection; actual indexes are described below. The implemented flask init-db command calls db.create_all(): it creates missing tables, including the additive audit-details table, without deleting existing records. It is not a versioned migration framework and cannot upgrade arbitrary existing table columns or constraints. Such changes need a separately reviewed migration and backup.

| Store/table | Key fields | Constraints and sensitivity |
| --- | --- | --- |
| identity.db / users | id, login, password_hash, full_name, student_number, course, role, is_active, security_version, must_change_password, created_at | Unique normalised login and student number when present; role allowlist; student accounts require course/student number; scrypt hash; security_version also guards account edits; no separate version or updated_at column |
| identity.db / identity_audit_events | id, occurred_at, actor_id_snapshot, action, target_id_snapshot, outcome | Security/account events; no passwords, tokens or free-text disclosures; snapshot IDs are not cascading foreign keys; no correlation_id column |
| cases.db / support_cases | id, student_id, assigned_staff_id, category, status, description_ciphertext, created_at, updated_at, closed_at, archived_at, version | Student ID required, assignment nullable until work begins; category/status allowlists; encrypted description; optimistic version check |
| cases.db / case_messages | id, case_id, author_id, body_ciphertext, created_at | Required local FK to support_cases.id with ON DELETE CASCADE; immutable post; encrypted public-message envelope |
| cases.db / internal_notes | id, case_id, author_id, body_ciphertext, created_at | Required local FK; separate table prevents accidental mixing with public messages; encrypted note envelope |
| cases.db / case_audit_events | id, occurred_at, actor_id_snapshot, action, target_id_snapshot, outcome | Minimal case/security events; no note/message/description content; preserve event after target deletion; no correlation_id column |
| cases.db / case_audit_details | event_id, actor_role, status_before, status_after, staff_before, staff_after, archived_before, archived_after, entry_id, entry_kind | event_id is both PK and local FK to case_audit_events.id; optional one-to-one event context; state snapshots and logical content references only; no plaintext content |

Identity audit events support account mutations within the identity transaction. Case audit events support case mutations within the case transaction. The administrator audit endpoint merges read-only results from both stores using UTC time and a stable (store, ID) tie-breaker. It does not promise a globally serialised event sequence. Use bounded filters/pagination.

```mermaid
erDiagram
    SUPPORT_CASES ||--o{ CASE_MESSAGES : contains
    SUPPORT_CASES ||--o{ INTERNAL_NOTES : contains
    CASE_AUDIT_EVENTS ||--o| CASE_AUDIT_DETAILS : contextualises
    SUPPORT_CASES {
        string id PK
        string student_id
        string assigned_staff_id
        string description_ciphertext
        int version
    }
    CASE_MESSAGES {
        string id PK
        string case_id FK
        string author_id
        string body_ciphertext
    }
    INTERNAL_NOTES {
        string id PK
        string case_id FK
        string author_id
        string body_ciphertext
    }
```

Users live in another file: support_cases.student_id, assigned_staff_id and message/note author_id are logical references, not enforceable cross-file foreign keys. Audit targets and audit-detail entry/staff IDs are historical or logical references, not foreign keys to live cases, content or users. Their absence after deletion must not cascade away the minimal audit context. Do not present these links as ordinary SQL foreign keys.

Audit details are optional for older events. Legacy records are not backfilled by guessing message links or previous states. New details capture the actor's role at event time; displayed account names are resolved from current profiles. The administrator-only detail endpoint checks exact content references and decrypts the original request/message/note on demand; it does not duplicate plaintext into audit tables. Once content is deleted, the detail response reports its unavailability while minimal event context remains. Detail responses are no-store, and review writes an identity audit event.

## Transaction and concurrency rules

1. Authenticate and load current active account/security version from identity.db on every request. Never trust cached client roles.
2. Validate ownership/assignment and referenced user role/active state in the service. Apply conditional case updates using the submitted version; conflicting edits return 409 without overwriting data.
3. Case mutation, messages/notes, status change and successful case audit event share one cases.db transaction. Account mutation and its successful identity audit event share one identity.db transaction. Failure rolls back the entire local transaction. Record a sanitised failure event separately where possible.
4. Separate SQLAlchemy engines/binds do not guarantee a single atomic cross-file commit. No workflow may claim that they do. Do not implement a two-store update as an assumed all-or-nothing commit.
5. Deactivate rather than physically deleting referenced users. Block role changes/deactivation while staff retain assigned open cases; require reassignment first. Protect the last active admin within the identity write transaction. Run a reference reconciliation check during deployment/restore.

There remains a cross-store race if account state changes between checking identity and committing a case write. Next-request checks revoke future access, but cannot cancel an already authorised in-flight response. Test this limitation and document it. Production needing strict simultaneous revocation must adopt stronger coordinated locking/transaction design. The prototype must not claim full cross-store serialisability.

## Lifecycle and deletion

Archive is reversible and only allowed for closed cases. Archived cases retain scoped viewing but reject mutations. Prototype hard deletion is administrator-only for explicitly confirmed archived synthetic cases: delete local messages/notes and case in one transaction while preserving minimal audit metadata. Real case deletion remains disabled until university retention and eligibility rules exist. Deletion from the live database does not erase backups or guarantee physical disk sanitisation.

Users with case/message/note references are deactivated rather than deleted. An unreferenced synthetic account may be deleted after checking case-store references; cross-store race limitations still apply and must be tested. Do not reuse identifiers. Audit IDs can remain identifying and need their own approved retention policy.

## Backup, recovery and scaling

Use a maintenance window that stops writes and take a matched backup of both stores using the SQLite backup API; do not copy independently changing live files. Back up keys separately with restricted access. Restore both files to staging, verify reference integrity, run tests and then resume service. A missing file or key must fail recovery rather than silently create empty production data. Document recovery results instead of assuming them.

Implemented indexes/constraints: unique users.login and student_number; support_cases(student_id, updated_at) and support_cases(assigned_staff_id, status); case_messages.case_id and internal_notes.case_id; occurred_at indexes on both audit tables; primary keys on every entity and case_audit_details.event_id. Composite staff/status/updated_at, archive-time, message/time and audit-time/ID indexes from the original proposal are not all present and must not be claimed as implemented. Lists and timelines are paginated. Full-text search of encrypted descriptions is out of scope. SQLite write contention is a documented scaling limit.

Current verification: all 113 backend tests passed on 13 December 2026 with 94% statement coverage, including ciphertext/context rejection, scoped access, stale-edit conflicts, local audit rollback, archive/deletion constraints and audit-detail legacy/deleted-content handling. The later security completion adds scripts/security_ops.py for verified encrypted backup/restore, atomic case-field rotation and audit checkpoints. Synthetic restore/rotation and concurrent-request checks are documented in ../testing/security-completion-report.md. Actual file ACL acceptance, host recovery and multi-process capacity/stress remain outstanding. Flask CLI still provides init-db/create-user; maintenance is a separate offline script.

Reference: [SQLite atomic commit](https://www.sqlite.org/atomiccommit.html). This project intentionally avoids relying on multi-file atomicity through independent ORM connections.

Recovery verification checks both stores, local foreign keys, current case/message/note user references and encrypted field contexts. Backup keeps the database pair under write locks during snapshot, without copying keys. Restore publishes a new verified directory, increments user security_version and does not overwrite live data. Checkpoints compare retained minimal audit rows and context against an authenticated external reference; append-only operational evidence is not an immutable database guarantee. No new schema columns are required by this security-completion milestone.
