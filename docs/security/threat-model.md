# STRIDE threat model and risk register

10 December 2026 | Design-stage analysis. Mitigations are planned, not verified. Boundaries are defined in ../design/architecture.md. STRIDE categories follow [Microsoft's threat modelling guidance](https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats).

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

All risks currently remain unverified. No target residual score is an accepted production risk. T-01 and T-14 remain high even under the proposed controls: assess MFA/SSO and managed secrets before real deployment. Record actual test results under docs/testing, then revise likelihood, impact, limitations and risk ownership in docs/evaluation. University stakeholders must decide operational acceptance; the student can only evaluate the prototype.

Open operational decisions: real retention/deletion eligibility, identity verification for reset, deployment operator, recovery objective and privacy governance. Use synthetic data until those decisions exist. No legal compliance claim is made.
