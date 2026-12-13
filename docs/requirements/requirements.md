# Requirements specification

Version 0.3 | 13 December 2026 | Requirements baseline reconciled with implementation, local regression/browser results and user-confirmed green CI.

## Sources and business objectives

Sources: supplied COM7033 Assessment 1 Brief 2026-27.pdf (pages 1-5) and COM7033 Assessment 1 Scenario 2026-27.pdf (pages 1-3). The submission extension to 14 December is student-reported.

Replace email/spreadsheets with central case handling. BN-01: students request support and monitor progress. BN-02: staff manage cases consistently. BN-03: administrators manage users and oversight. BN-04: protect confidentiality, integrity and availability. BN-05: provide auditability and professional evidence.

Explicit constraints: Python/Flask, SQLite or MongoDB, SSDLC evidence, STRIDE, trust boundaries, justified controls, testing, GitHub history, repository URL, complete ZIP and AI disclosure. The scenario implementation table mentions separate databases and encryption: architecture must address both. React is the student's choice. SQLite with SQLAlchemy is the implemented design choice, not an assessment mandate.

## Functional requirements and acceptance criteria

The criteria below remain the acceptance baseline. FR-01 to FR-12 now have prototype implementations and backend regression coverage; this does not mean every acceptance criterion is fully verified. See permissions.md for access scope and ../testing/requirements-traceability.md for per-requirement evidence and outstanding checks.

| ID | Requirement | Business link | Acceptance criterion |
| --- | --- | --- | --- |
| FR-01 | Authenticate active users and provide logout | BN-04 | Valid credentials create a session; invalid credentials receive a generic error; logout removes authenticated access |
| FR-02 | Students submit category and description | BN-01 | Creates one case with server-derived owner, unique ID, time and New status; invalid input creates none |
| FR-03 | Students list/view own cases | BN-01, BN-04 | Altering IDs or filters cannot expose another student's cases |
| FR-04 | Public case messages | BN-01, BN-02 | Own open cases accept student replies; author/time recorded; internal notes never returned to students |
| FR-05 | Staff manage assigned cases | BN-02, BN-04 | List/detail/mutation routes exclude unassigned and other staff's cases |
| FR-06 | Authorised staff/admin update status | BN-02 | Valid transitions record actor/time; rejected transitions change nothing |
| FR-07 | Staff-only notes | BN-02, BN-04 | Only authorised staff/admin view notes; note content excluded from general logs |
| FR-08 | Admin assignment/reassignment | BN-03 | Only active staff assigned; previous assignee immediately loses access |
| FR-09 | Admin creates accounts and updates profiles/roles/active state | BN-03 | No self-selected privileged role; inactive users lose access; protect last active admin |
| FR-10 | Admin archives closed cases and restores archives | BN-03, BN-05 | Archives read-only and excluded from normal lists; restore preserves history |
| FR-11 | Admin deletes eligible records | BN-03, BN-04 | Explicit confirmation, documented eligibility, consistent linked-record handling and minimal audit event required |
| FR-12 | Admin reviews audit events | BN-03, BN-05 | UTC time, actor, action, target ID and outcome recorded; ordinary users cannot access/change logs |

Scenario categories: Academic, Financial, Wellbeing, Disability, Accommodation, Other. Statuses: New, In Progress, Awaiting Student, Closed.

Proposed transitions: New -> In Progress; In Progress -> Awaiting Student or Closed; Awaiting Student -> In Progress or Closed; Closed -> In Progress. Starting/reopening needs an active assignee. A student reply while Awaiting Student returns the case to In Progress. Restore archived cases before reopening. Related message/status/audit writes must succeed atomically.

## Security requirements and preliminary STRIDE links

The threat model and trust-boundary diagram exist in ../security/threat-model.md and ../design/architecture.md. The controls below state requirements; implemented and outstanding portions are distinguished in the traceability report.

| ID | Control | Functional link | STRIDE category | Planned verification |
| --- | --- | --- | --- | --- |
| SR-01 | Adaptive password hashes, generic errors and login throttling | FR-01, FR-09 | Spoofing | Inspect hashes; invalid login/throttling tests |
| SR-02 | Server-side role, ownership, assignment and active-state checks; deny by default | FR-03 to FR-12 | Information disclosure, elevation of privilege | Cross-student/cross-staff/deactivated-account tests |
| SR-03 | HttpOnly/SameSite cookies; Secure under production HTTPS; bounded sessions and invalidation | FR-01, FR-09 | Spoofing | Cookie, expiry, logout and account-change tests |
| SR-04 | CSRF checks on browser mutations including login/logout | FR-01, FR-02, FR-04 to FR-11 | Spoofing, tampering | Missing/invalid tokens rejected; valid tokens accepted |
| SR-05 | Validate types/lengths/allowed fields/categories/transitions; parameterised ORM queries; safe text rendering | FR-02 to FR-12 | Tampering, information disclosure | Injection, script payload and role/owner injection tests |
| SR-06 | Authenticated encryption for descriptions/messages/notes; keys outside data/Git; deployment HTTPS | FR-02, FR-04, FR-07 | Information disclosure, tampering | Inspect ciphertext; reject tampering; review key recovery |
| SR-07 | Restrict database files, justify separate stores, document backup/restore | FR-02 to FR-12 | Information disclosure, denial of service | Deployment review; synthetic-data restore exercise |
| SR-08 | Audit mutations/security events without passwords/tokens/sensitive free text | FR-01, FR-06 to FR-12 | Repudiation, tampering | Event completeness and log access/content checks |
| SR-09 | Transactions, integrity constraints and conflicting-edit detection | FR-02, FR-06 to FR-11 | Tampering | Rollback, invalid-reference and concurrent-edit tests |
| SR-10 | Request-size bounds, pagination, throttling and safe errors | All | Denial of service, information disclosure | Boundary/throttling/production-error tests |
| SR-11 | Exclude secrets; lock dependencies; disable production debug; security headers and origin controls | All | Information disclosure, elevation of privilege | Repository/configuration/header review |

## Data classification and ethics

| Data | Classification | Handling |
| --- | --- | --- |
| Passwords and session/encryption keys | Restricted credentials | Hash passwords; separate keys; never log/commit secrets |
| Descriptions/messages/notes and health/disability disclosures | Highly sensitive support data | Minimum necessary access; encryption; exclude from logs |
| Student ID/name/course/account details | Confidential personal data | Minimise, validate, restrict access/backups |
| Category/status/assignment/time | Confidential metadata | Can reveal sensitive circumstances; case-level permissions |
| Audit events | Confidential operational data | Admin-only review; minimise identifying information |

Use synthetic data in development/demonstrations. Real deployment requires university-approved lawful handling, privacy information, retention and incident procedures. No retention duration or legal compliance certification is assumed. The system is not an emergency service.

## Quality, scope and unresolved decisions

11 December user-requested enhancement: show the signed-in identity and sign-out within a profile disclosure; provide administrator-only creation/editing of named student/staff access roles and per-user permission overrides. The implementation adds identity-store tables and backend capability enforcement while retaining FR-03/FR-05 ownership/assignment scope and reserved administrator access. See ../deployment/access-settings.md and integration/test_access_settings.py for semantics and evidence. Profile and custom-role browser workflows now pass Playwright; explicit overrides and comprehensive settings browser acceptance remain outside that test.

Modular Flask blueprints and React feature folders; accessible labels/keyboard navigation; useful error/loading/empty states. Unit, integration and end-to-end tests including negative access tests. Genuine incremental commits/branches, setup/deployment guidance, evaluation and honest AI evidence. Clean-install and ZIP verification.

Proposed design choices: admin-provisioned accounts; staff restricted to assigned cases; admin access to all cases for oversight; immutable posted notes/messages; closed-case archiving. Broad admin visibility is a privacy trade-off requiring audit and justification.

Out of initial scope: attachments, email/SMS delivery, SSO, AI triage and medical advice.

Password/session policies, prototype deletion eligibility, linked-record handling and cross-store limitations are now specified and implemented as described in the design and deployment guides. Passwords use scrypt; new passwords require 15-128 characters; sessions expire after 30 minutes idle or eight hours absolute. Account changes invalidate sessions through security versions. Archive/restore and confirmed synthetic deletion have backend tests; deletion remains disabled in production. Offline recovery/rotation commands are implemented, with synthetic matched-store restore, wrong-key/tamper rejection, session invalidation and transactional rollback exercises recorded in the security completion report. Operational retention, administrator identity verification and secure temporary-password delivery still require university policy.

Implementation follow-up: see ../design/architecture.md for implemented components and proposed deployment, ../design/database.md for the actual ORM schema and consistency limits, and ../security/threat-model.md for threats, existing evidence and remaining verification. Current verification on 13 December 2026: 113 backend tests passed with 94% statement coverage; frontend lint/build, the managed Playwright workflow, five readiness tests and offline guardrails passed locally. The latest pushed UI update has user-confirmed green CI, including configured advisory/static checks; online scans were not rerun locally in this review. Comprehensive manual accessibility/browser acceptance, real production TLS/shared throttling/ACL acceptance and final clean-install/ZIP checks remain outstanding. Same-origin static serving and synthetic recovery/rotation are implemented and tested. Passing tests are not a production assurance or legal-compliance claim.

11 December security completion: original source PDFs were read in full and mapped in ../security/pdf-compliance-matrix.md. All six STRIDE categories have concrete controls and test mapping. Current backend/browser results, user-confirmed CI and remaining qualifications are recorded in ../testing/security-completion-report.md; the milestone descriptions are in ../planning/security-commits.md. Do not infer full production assurance from local testing.
