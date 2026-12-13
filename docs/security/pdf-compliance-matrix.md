# Assessment security compliance matrix

Updated 13 December 2026. Sources read in full: COM7033 Assessment 1 Brief 2026-27.pdf (five pages) and COM7033 Assessment 1 Scenario 2026-27.pdf (three pages). These local source PDFs remain untracked and are not part of the code commits.

The PDFs require scenario-derived requirements, STRIDE, justified controls, SSDLC evidence and testing. They do not mandate MFA, an immutable logging product, unlimited scalability, public hosting or elimination of all residual risks. Examples in grade descriptors are examples, not a checklist of mandatory vendor products. This matrix is evidence of coverage, not a predicted mark or compliance certification.

| PDF requirement | Implemented artefact | Evidence and qualification |
| --- | --- | --- |
| Python/Flask and SQLite or MongoDB (brief p1) | Modular Flask backend; separate identity/case SQLite stores | Backend test suite and models; SQLite is deliberately bounded to a small single-host prototype |
| Functional/security requirements derived from business context (brief p1; scenario pp1-2) | requirements/requirements.md and permissions.md; FR/SR/BN identifiers | Traceability links and regression tests; sensitive student support data motivates scope/encryption |
| Data classification and confidentiality/integrity/availability justification (scenario p2) | Requirements classification and design rationale | Encryption, server permissions, transactions, backup/restore and bounded workloads; identity/case metadata still sensitive |
| Planning and preliminary risk assessment (scenario p1) | planning/security-completion-plan.md | Current completion milestones and verification gates; not a fabricated historical time log |
| Architecture, UML/DFD, trust boundaries and design rationale (scenario p1; brief p3) | architecture.md, database.md and STRIDE register | Mermaid component/trust-boundary and entity diagrams tied to actual schema |
| Secure create/read/update/delete/archive (brief p3; scenario p2) | Scoped APIs, input allowlists, versions, local transactions, guarded archive/delete | Integration tests; synthetic hard deletion requires explicit gates and is disabled in production |
| Authentication and session management (scenario p2; brief p3 examples) | Flask-Login, Werkzeug scrypt, throttling, expiry/revocation, secure production cookies | Auth/security tests; public TLS/Redis not deployed locally |
| Role distinctions and administrator oversight (scenario p2) | Student ownership, staff assignment, reserved admin; custom-role/user capability settings | Access/account/case/audit tests plus user's earlier manual profile/read-only-role confirmation |
| Separate databases and encryption (scenario p1) | identity.db/cases.db; context-bound Fernet/MultiFernet | Ciphertext/tampering/context tests; key rotation and synthetic recovery exercises |
| Apply every STRIDE category (scenario p2) | Four trust boundaries, threats T-01..T-14 and SR links | Category mapping below, negative tests and qualified residual risk evaluation |
| Audit/accountability (scenario pp1-3) | Transactional minimal events, protected review and exact context, external encrypted checkpoints | Audit tests detect recorded-history changes/deletion against a retained checkpoint; host plus key compromise remains |
| Secure server/database setup guidance (scenario p2) | production-hardening.md; Caddy/Redis templates; startup guards; Protect-Instance.ps1 | Local configuration/static/transport tests; host ACL, actual certificates and shared Redis still require future deployment acceptance |
| Functionality and STRIDE-based test plan/reports (scenario p2) | Unit/integration suites, security-completion-report.md, browser.mjs, workflow | Current report distinguishes passed local backend/browser/readiness checks, user-confirmed green configured CI and unperformed manual/deployment checks |
| Unit, integration and end-to-end evidence for highest band (brief pp3-4) | Backend tests plus managed Playwright workflow with isolated synthetic stores | 113 backend tests, 94% statement coverage, local Playwright pass and user-confirmed green CI; browser scope and remaining manual actions are recorded in the current verification report |
| Evaluation, residual risks and ethics (scenario pp2-3; brief p2) | evaluation/security-evaluation.md | Explicit scope, usability/performance/security trade-offs, privacy responsibilities and residual-risk owners |
| Clear setup/security guide, repo and meaningful iterations (brief pp1-3) | README, guides, security-commits.md, milestone copy script, GitHub workflow | User applies, reviews and pushes actual increments to the new repository; no invented deployment/test history |
| AI acknowledgement/evidence (brief pp4-5) | ai-use.md, guidance to retain dated chats and complete APA reference | Disclosure covers generated code/tests/docs; student review, understanding and final appendix remain student responsibilities |
| GitHub URL and complete ZIP (brief p1) | Current repo URL in README | Final clean-install/ZIP and Moodle submission remain delivery work, not automatic security controls |

## STRIDE-to-control implementation

| Category | Threats | Controls and verification |
| --- | --- | --- |
| Spoofing | T-01, T-02 | Password hashing, generic failures, throttling, current account/security version, bounded sessions; tests for invalid credentials, replay, expiry, inactive identities and resets |
| Tampering | T-03, T-04, T-05 | CSRF, strict input/field/category/status allowlists, parameterised values, context-authenticated encryption, version predicates, rollback; missing-token/admin/oversize/stale/concurrent tests |
| Repudiation | T-06 | Local mutation/audit transaction, restricted review, exact historical context and authenticated external checkpoints; audit rollback/detail/change/delete tests |
| Information disclosure | T-07, T-08, T-09, T-10 | Server record scopes, separate private-note responses, field encryption, encrypted backups/checkpoints, safe errors/text, CSP/headers, trusted hosts and storage guidance; cross-user/ciphertext/restore/static/path tests |
| Denial of service | T-11, T-12 | Bounds, pagination, throttling, safe storage failure, timeouts, matched recovery and key-loss protection; size/pagination/throttle/storage/recovery tests; no volumetric DDoS guarantee |
| Elevation of privilege | T-13, T-14 | Reserved admin/base ceilings, per-route backend capabilities, stale-setting checks, session revocation, production guards, source guardrails and CI security scans; configured advisory/static CI success is user-confirmed; scan thresholds and future host limitations remain |

Use the verification report for actual counts and coverage. All categories are addressed by code and evidence; this does not mean every threat is eliminated or every future hosting condition is already tested.
