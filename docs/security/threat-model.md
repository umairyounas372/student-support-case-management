# STRIDE threat model and risk register

10 December 2026 | STRIDE register reconciled with the implemented prototype and backend test evidence. Deployment and operational controls remain partly unverified. Boundaries are defined in ../design/architecture.md. STRIDE categories follow [Microsoft's threat modelling guidance](https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats).

Assets: credentials, identity information, sensitive disclosures, case metadata, notes, encryption/signing keys, audit evidence and availability. Actors: unauthenticated attacker, malicious student/staff member, compromised administrator, host operator and dependency attacker. Business links BN-01 to BN-05 and requirement links refer to ../requirements/requirements.md.

Risk rubric: likelihood and impact each 1 (low), 2 (medium), 3 (high); product 1-2 low, 3-4 medium, 6-9 high. Scores are qualitative design estimates, not measured probabilities. Residual scores assume correct implementation and must be reassessed after tests.

| ID / STRIDE | Concrete attack and business impact | Boundary | Requirements / planned mitigation | Planned test | Initial -> target residual |
| --- | --- | --- | --- | --- | --- |
| T-01 Spoofing | Guess/reuse staff credentials to read student disclosures (BN-04) | TB-01 | FR-01; SR-01, SR-03: adaptive hashes, generic failures, account/source throttling, bounded sessions | VT-01 invalid login, rate limits, logout/expiry | 3x3=9 -> 2x3=6; no MFA in initial scope |
| T-02 Spoofing | Replay old session after account deactivation/reset (BN-04) | TB-01 | FR-09; SR-02, SR-03: active checks, security version, session invalidation | VT-02 reuse old cookie after role/reset/deactivation | 2x3=6 -> 1x3=3; in-flight request race remains |
| T-03 Tampering | Forge cross-site requests to close/assign cases (BN-02) | TB-01 | FR-06, FR-08; SR-04: CSRF for mutations; same-origin design | VT-03 missing/wrong token rejected, valid token works | 2x3=6 -> 1x3=3; XSS can undermine CSRF |
| T-04 Tampering | Inject SQL or owner/role/status fields to change records (BN-03, BN-04) | TB-01/TB-02 | FR-02, FR-09; SR-05, SR-09: ORM parameters, field allowlists, constraints | VT-04 malformed payloads, role/owner injection | 3x3=9 -> 1x3=3 |
| T-05 Tampering | Stale staff edit overwrites newer reply/status (BN-02) | TB-02 | FR-04, FR-06; SR-09: version predicate and local transaction | VT-05 concurrent updates; rollback on audit failure | 2x2=4 -> 1x2=2 |
| T-06 Repudiation | Staff denies closing/deleting a case (BN-05) | TB-02/TB-03 | FR-11, FR-12; SR-08, SR-09: same-store transaction and minimal event, read-only audit API | VT-06 mutation/audit consistency and rejected log edits | 2x3=6 -> 2x2=4; host operator can alter local logs |
| T-07 Information disclosure | Student changes case ID or staff opens another assignee's case (BN-04) | Logical role/record boundary | FR-03, FR-05; SR-02: scope lists and every detail/mutation, recheck assignment | VT-07 cross-user IDs, list filters, reassignment | 3x3=9 -> 1x3=3; UUID alone insufficient |
| T-08 Information disclosure | Internal note leaks through shared student serializer (BN-04) | Logical role boundary | FR-07; SR-02, SR-05: separate notes table and explicit student response fields | VT-08 inspect student list/detail/message responses | 2x3=6 -> 1x3=3 |
| T-09 Information disclosure | Stolen case DB/backup exposes disclosures (BN-04) | TB-02/TB-03 | SR-06, SR-07: field encryption, ACLs, separately protected keys/backups | VT-09 plaintext absence, wrong key/tampering, restore | 2x3=6 -> 1x3=3; identity/metadata still sensitive |
| T-10 Information disclosure | Stored script steals visible data or secrets leak through logs/errors (BN-04) | TB-01/TB-04 | SR-05, SR-08, SR-11: escaped text, no raw HTML, CSP, safe errors, secret exclusion | VT-10 script payload renders inert; logs/errors/header review | 3x3=9 -> 1x3=3 |
| T-11 Denial of service | Large bodies/login flooding/list scans exhaust server or SQLite locks (BN-01) | TB-01/TB-02 | SR-10: request bounds, pagination, rate limits, bounded lock waits | VT-11 size/page limits, throttling and controlled contention | 3x2=6 -> 2x2=4; no volumetric DDoS protection |
| T-12 Denial of service | Disk failure or lost encryption key makes cases unavailable (BN-01) | TB-03 | SR-06, SR-07: matched backups, separate key recovery, restore exercises | VT-12 recover both stores and keys; fail safely if missing | 2x3=6 -> 1x3=3 |
| T-13 Elevation of privilege | Student calls admin endpoint or retains privilege after demotion (BN-03, BN-04) | Logical role boundary | FR-09; SR-02, SR-03: server permissions/current role/version | VT-13 direct admin requests and old-session replay | 3x3=9 -> 1x3=3 |
| T-14 Elevation of privilege | Compromised dependency/host steals both DB and keys (BN-04) | TB-03/TB-04 | SR-11: dependency locks/review, least-privilege process, restricted deployment | VT-14 clean build, configuration and dependency review | 2x3=6 -> 2x3=6; host compromise exceeds field encryption |

## Trade-offs and evaluation evidence

Assigned-case staff access reduces unnecessary disclosure but needs administrator assignment and absence cover. Administrator oversight improves case handling but concentrates privilege. Encryption limits damage from a case-file-only leak but reduces search functionality and creates key recovery obligations. Two SQLite files separate data concerns but introduce reference/race complexity; see database.md. Local transactional audit supports accountability but is not tamper-proof against host administrators.

The register above retains the original initial and target residual scores for traceability. They are design estimates, not measured post-test scores or accepted production risks. Several application mitigations are implemented and tested, as mapped below; remaining deployment and operational gaps prevent treating the target scores as achieved. T-01 and T-14 remain high even under the target controls: assess MFA/SSO and managed secrets before real deployment. Record a final evidence-based risk evaluation under docs/evaluation; university stakeholders must decide operational acceptance.

## Current implementation and verification

11 December enhancement: administrator-only access settings now configure custom roles and explicit user overrides within fixed student/staff scope ceilings. New integration coverage checks direct API denials, incompatible scopes, stale writes, CSRF, reserved administrator access and session revocation. This strengthens T-02/T-07/T-13 coverage; it does not eliminate the existing in-flight race or constitute production acceptance. Role/override changes produce identity audit events, supporting T-06. Upgrade requires additive table initialisation before application use.

Verification baseline on 10 December 2026: **84 backend tests passed**, frontend ESLint passed and production build passed. Test evidence is located in backend/tests and ../testing/requirements-traceability.md. A passing suite does not mean every threat or proposed verification step is covered.

| Threat | Implemented mitigation and existing evidence | Outstanding verification or limitation |
| --- | --- | --- |
| T-01 | scrypt hashes, generic failures and account/source throttling; test_auth covers storage and sixth failed account attempt | Shared production throttling, browser acceptance and MFA/SSO evaluation |
| T-02 | Active-account/security-version checks and idle/absolute expiry; auth and administration tests cover revoked/replayed sessions | Concurrent in-flight requests across the separate stores and multi-process behaviour |
| T-03 | CSRF middleware for browser mutations; auth/case tests reject missing or invalid tokens | Explicit administrator mutation negative/browser coverage and production cookie verification |
| T-04 | Field allowlists, ORM queries, bounded validation and model constraints; validation/case/admin regression tests | Broader fuzzing and browser injection acceptance; no claim of exhaustive injection testing |
| T-05 | Conditional version writes and same-store mutation/audit transactions; stale-edit and audit-failure rollback tests | Multi-process contention and load; no cross-store atomicity |
| T-06 | Transactional minimal audit writes, admin-only event/detail review and exact non-content context; administration/audit-detail tests | Local host operators can alter records; external retention/integrity controls and broader failure-path completeness |
| T-07 | Server-side ownership/assignment scopes and reassignment checks; cross-student/staff and inactive-account tests | Multi-browser role-switch/reassignment acceptance and the in-flight revocation race |
| T-08 | Separate encrypted notes and restricted response paths; case/audit-detail tests check role boundaries and exact note resolution | Browser confirmation that students never see staff notes; admins deliberately retain oversight access |
| T-09 | Fernet envelopes bind record/field context; plaintext absence, tampering and ciphertext-relocation tests | File ACL review and matched backup/restore; identity data and case metadata are not field-encrypted |
| T-10 | React text rendering, bounded input, sanitised errors/audit fields and API response headers; relevant auth/case/audit tests | Stored-script browser tests, broader log review and production static-asset CSP/header checks |
| T-11 | Request-size configuration, bounded pagination, throttling and safe errors; pagination/throttling tests | Explicit oversized-request tests, realistic contention/load and infrastructure controls |
| T-12 | Persistent development case key, missing-key protection for populated stores and explicit production-key requirement; test_encryption_setup | Offline backup/restore and MultiFernet rotation now implemented and exercised synthetically; real operator recovery/key custody still needs acceptance |
| T-13 | Server-side admin routes, session version revocation and protected account updates; auth/admin/audit-detail access tests | Browser acceptance, host privilege review and multi-process stress |
| T-14 | Dependency manifests/locks, ignored secrets and fail-closed production settings; build/lint/configuration checks | Dependency vulnerability review, clean installation, least-privilege host checks, TLS and managed secrets |

Audit detail review intentionally permits authorised administrators to decrypt exact live request/message/note content on demand. Such plaintext is not copied into event/context storage. Legacy events do not invent historical links; deleted content stays unavailable. Current account labels are not immutable historical name snapshots. These behaviours are covered in integration/test_audit_details.py and do not make local logs tamper-proof.

Open operational decisions: real retention/deletion eligibility, identity verification for reset, deployment operator, recovery objective and privacy governance. Use synthetic data until those decisions exist. No legal compliance claim is made.

## Security completion update (11 December)

T-05 now has a simultaneous-request test and an early stale-status conflict check, while retaining the conditional update race guard. T-06 has encrypted externally retained checkpoints with modification/deletion verification; they are not a tamper-proof live log. T-09/T-12 have authenticated matched backup/verified new-directory restore, independent key handling and atomic rotation success/failure tests. T-10/T-11 have same-origin static CSP, request/form bounds, trusted hosts, safe rate-store outage handling and negative tests. Production HTTPS, proxy, trusted-host/store and debug guards plus Caddy/Redis/ACL templates address configuration aspects of T-01/T-10/T-14; real host deployment remains unperformed.

The isolated browser suite and CI/security-tool entrypoints exist. Chrome/Edge startup is blocked by this execution environment; Python scanning tools are unavailable and the npm advisory endpoint is unreachable. None is marked passed. See ../testing/security-completion-report.md for the final local counts and ../evaluation/security-evaluation.md for residual risks, decisions and ownership. MFA/SSO and a managed immutable log are possible future mitigations, not mandatory products prescribed by the source PDFs. Existing target risk scores remain qualitative estimates, not proven post-deployment risk reductions.
