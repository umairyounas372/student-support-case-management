# Implementation and verification traceability

10 December 2026. Automated checks below are backend tests unless explicitly stated. UI compilation/lint is separate from browser acceptance. Test files are under backend/tests. Functional implementation does not imply production readiness.

| Requirement | Implementation | Automated evidence | Remaining qualification |
| --- | --- | --- | --- |
| FR-01 authentication | auth routes/services and session hook | integration/test_auth.py | Browser sign-in/out and real deployment |
| FR-02 submit case | cases create service | integration/test_cases.py | Browser form acceptance |
| FR-03 own-case access | permission-scoped queries | integration/test_cases.py | End-to-end role-switch verification |
| FR-04 public messages | encrypted CaseMessage workflow | integration/test_cases.py | Browser conversation/pagination |
| FR-05 assigned staff | scoped list/detail/mutation | integration/test_cases.py | Live multi-browser reassignment |
| FR-06 statuses | transition allowlist and version checks | integration/test_cases.py | Browser transition usability |
| FR-07 internal notes | separate encrypted notes and restricted route | integration/test_cases.py | Browser note visibility |
| FR-08 assignment | administrator-only active staff assignment | integration/test_cases.py | Cross-store race remains |
| FR-09 accounts | administrator services, reset and revocation | integration/test_administration.py | University identity verification policy; multi-process concurrency |
| FR-10 archive/restore | case lifecycle service | integration/test_administration.py | Browser retention controls |
| FR-11 deletion | disabled by default; gated synthetic lifecycle operations | integration/test_administration.py | No live-data deletion until retention policy; no backup purge |
| FR-12 audit | minimal identity/case events and merged read-only review | integration/test_administration.py | Deep history bound, offset shifts and external tamper resistance |

| Security requirement | Evidence so far | Remaining work |
| --- | --- | --- |
| SR-01 hashes/throttling | Hash inspection, generic failures and throttling tests | Production shared rate-limit storage, MFA evaluation |
| SR-02 permissions | Cross-student/staff, role, reassignment and inactive-account tests | Browser tests and documented cross-store race |
| SR-03 sessions | Cookie flags, expiry, replay and revocation tests | HTTPS deployment verification |
| SR-04 CSRF | Real token checks for auth/case mutations; shared middleware covers admin routes | Explicit admin CSRF browser/negative acceptance |
| SR-05 validation/rendering | Allowlists, bounds and malformed-input tests; React renders text | Browser script-payload tests and broader fuzz cases |
| SR-06 encryption | Ciphertext/tampering/context/key recovery-guard tests | Key rotation and backup recovery exercises |
| SR-07 storage/backups | Separate stores, foreign-key cascade and secret exclusion checks | ACL verification and matched backup/restore exercise |
| SR-08 audit | Mutation events, minimal fields, denial logs, read-only routes and rollback tests | Failure-path completeness and host-resistant log retention |
| SR-09 integrity | Version conflicts, local transaction rollback and last-admin rule | Stress/concurrent process tests; no cross-store atomicity claim |
| SR-10 availability/errors | Pagination/filter limits and safe decryption/database errors | Request-size negative test, contention/load tests and infrastructure limits |
| SR-11 deployment hygiene | Locked dependencies, ignored secrets, sample API headers and fail-closed production config | Dependency/security review, static frontend headers, real TLS deployment |

Threat IDs T-01 to T-14 and proposed target residual scores in ../security/threat-model.md are design estimates, not proven acceptance. Use this evidence and remaining qualifications when writing the final evaluation.
