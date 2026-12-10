# Database design

10 December 2026 | Proposed schema; no databases or migrations created yet.

## Physical stores and tables

Files reside under backend/instance, outside public assets and Git. UUID identifiers reduce accidental enumeration but are not access controls. Store UTC timestamps and validate/normalise display on the client. Enable SQLite foreign keys for each connection; define indexes for scoped lists. Use ORM migrations or a versioned initialisation command before feature delivery.

| Store/table | Key fields | Constraints and sensitivity |
| --- | --- | --- |
| identity.db / users | id, login, password_hash, full_name, student_number, course, role, is_active, security_version, must_change_password, created_at, updated_at, version | Unique normalised login and non-null student number when present; role allowlist; student accounts require course/student number; no plaintext password; confidential PII |
| identity.db / identity_audit_events | id, occurred_at, actor_id_snapshot, action, target_id_snapshot, outcome, correlation_id | Security/account events; no passwords, tokens or free-text disclosures; snapshot IDs are not cascading foreign keys |
| cases.db / cases | id, student_id, assigned_staff_id, category, status, description_ciphertext, created_at, updated_at, closed_at, archived_at, version | Student ID required, assignment nullable until work begins; category/status allowlists; encrypted description; optimistic version check |
| cases.db / messages | id, case_id, author_id, body_ciphertext, created_at | Required local FK to case; immutable post; encrypted public-message envelope |
| cases.db / internal_notes | id, case_id, author_id, body_ciphertext, created_at | Required local FK; separate table prevents accidental mixing with public messages; encrypted note envelope |
| cases.db / case_audit_events | id, occurred_at, actor_id_snapshot, action, target_id_snapshot, outcome, correlation_id | Minimal case/security events; no note/message/description content; preserve event after target deletion |

Identity audit events support account mutations within the identity transaction. Case audit events support case mutations within the case transaction. The administrator audit endpoint merges read-only results from both stores using UTC time and a stable (store, ID) tie-breaker. It does not promise a globally serialised event sequence. Use bounded filters/pagination.

```mermaid
erDiagram
    CASES ||--o{ MESSAGES : contains
    CASES ||--o{ INTERNAL_NOTES : contains
    CASES {
        string id PK
        string student_id
        string assigned_staff_id
        string description_ciphertext
        int version
    }
    MESSAGES {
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

Users live in another file: case.student_id, assigned_staff_id and author_id are logical references, not enforceable cross-file foreign keys. Audit targets are historical references. Do not present these links as ordinary SQL foreign keys.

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

Indexes: users.login/student_number; cases(student_id, updated_at), cases(assigned_staff_id, status, updated_at), cases(archived_at); messages/notes(case_id, created_at); audit(occurred_at, id). Paginate lists and avoid decrypting all records to populate dashboards. Full-text search of encrypted descriptions is out of scope. SQLite write contention is a documented scaling limit.

Reference: [SQLite atomic commit](https://www.sqlite.org/atomiccommit.html). This project intentionally avoids relying on multi-file atomicity through independent ORM connections.
