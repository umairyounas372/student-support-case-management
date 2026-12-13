# Security evaluation and remaining risk

Updated 13 December 2026. Evaluation of the localhost assessment prototype, with future deployment distinguished from local implementation. Current evidence: 113 backend tests passed with 94% statement coverage; frontend lint/build, managed Playwright, five readiness tests and offline guardrails passed locally. The user confirmed the latest pushed UI update has a green GitHub Actions run; exact remote run identifiers are not recorded here. See ../testing/security-completion-report.md for provenance and scope.

## Effectiveness and business value

Students can request support and track their own cases; assigned staff can manage conversations/status and restricted notes; administrators assign work, manage accounts and inspect minimal audit history. This replaces informal email/spreadsheet workflows with scoped records and attributable actions. Server checks, rather than navigation visibility, enforce scope. Custom roles and overrides retain student/staff boundaries and reserved administrator recovery access.

Authentication uses scrypt rather than plaintext storage; versioned sessions support reset/deactivation revocation; CSRF and field allowlists protect state changes. Fernet envelopes bind content to its field/record, detecting ciphertext modification and relocation. Same-store audit transactions and conditional versions prevent incomplete successful events and silent lost edits. Encrypted matched backups and offline rotation now have synthetic success/failure tests. Audit checkpoints detect changes relative to a separately retained authenticated reference.

These controls reduce the specified threats; passing automated tests does not certify the absence of vulnerabilities. The current evidence report distinguishes passed local checks, user-confirmed remote CI and remaining manual/deployment acceptance.

## Trade-offs

| Decision | Benefit | Cost/limit |
| --- | --- | --- |
| Two SQLite files | Distinguishes identity and support stores; case/audit changes share a local transaction | Logical references and in-flight identity/case race; write contention; no multi-file serialisability claim |
| Assigned-case access | Limits unnecessary staff exposure | Administrator assignment/absence cover required |
| Reserved administrators | Protects recovery/last-admin workflow | Administrators retain broad authorised plaintext visibility; secure provisioning is essential |
| Fernet content encryption | Protects case content against a database-only leak and tampering | Metadata remains visible; keys become availability-critical; encrypted full-text search is excluded |
| Offline backup/rotation | Bounded consistency and recoverable change process | Maintenance interruption, separate key custody and operator activation required; prototype backup size bound |
| External encrypted audit checkpoints | Detects later alteration/removal of checkpointed history | Cannot protect records never checkpointed; key plus retained-copy compromise defeats assurance |
| Throttling/bounds | Reduces application-layer abuse | Can restrict legitimate activity; localhost memory counters reset; real hosting needs shared Redis and edge controls |
| Strict CSP/same origin | Reduces script injection surface | Frontend additions must preserve external scripts/styles and deliberate origin policies |

## Residual risks and ownership

| Risk | Current disposition | Owner/next verification |
| --- | --- | --- |
| Compromised admin/host reads authorised data/keys | Significant residual exposure; no MFA/SSO or managed secret service is asserted | University/operator decides MFA/SSO, key custody and least privilege before real data |
| In-flight cross-store account/case race | Current-request authorisation is bounded, next-request revocation enforced; no strict global transaction | Developer/operator evaluates stronger transaction/locking architecture for higher assurance |
| Local operator alters live audit DB | Restricted API plus external checkpoints; not an immutable live log | Operator retains latest trusted checkpoint/key separately and verifies on schedule |
| Backup/key loss or stale recovery | Tested synthetic restore/rotation; no claimed real disaster recovery target | Operator tests actual environment and approves recovery time/point targets |
| Dependency vulnerability | Configured pipeline includes advisory/static scans; latest green run is user-confirmed, superseding the earlier blocker | Developer retains the run evidence, reviews results at configured thresholds and repeats scans on dependency changes; no local online rescan claimed |
| Browser or accessibility regression | Managed Playwright passes the rebuilt principal role workflow and selected UI/API negatives; representative screenshots reviewed | Student records full keyboard/mobile acceptance, untested administrator UI actions and final screenshot evidence |
| TLS/Redis/ACL misconfiguration on future host | Explicit config/guardrails/templates provided; no public deployment performed | Operator verifies certificates, service access, reverse proxy trust and shared counters |
| SQLite overload/volumetric attack | Request bounds, pagination, timeouts and one conflict test; not capacity/DDoS certification | Operator load-tests realistic workloads and chooses managed edge/database capacity if needed |

No quantitative likelihood reduction is invented from a test pass. Original STRIDE target scores remain design estimates; T-01/T-14 still deserve high-risk attention. Institutional acceptance and real-data use are not delegated to the prototype.

## Ethics and professional practice

Use synthetic identities and narratives for tests/screenshots. Minimise health/disability disclosure, avoid plaintext support content in logs, separate staff-only notes and do not copy deleted content into audit storage. Database deletion does not erase old backups or physically sanitise disk. Institution-approved lawful processing, privacy notices, retention, identity verification and incident procedures remain governance responsibilities; this evaluation is not a legal-compliance certification.

AI assistance is recorded in ai-use.md. Commit descriptions must reflect actual code changes, local evidence and blockers; generated implementation should be understood, reviewed and acknowledged. The source brief/scenario remain outside staged code. Final ZIP integrity, setup demonstration, dated evidence appendix and Moodle submission still require completion.
