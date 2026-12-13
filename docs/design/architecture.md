# Architecture and trust boundaries

Updated 13 December 2026 | Implemented prototype architecture, with deployment proposals explicitly distinguished below.

## Components and data flows

```mermaid
flowchart TD
    B["Browser: React UI"]
    P["HTTPS reverse proxy"]
    A["Flask: authentication and permissions"]
    S["Feature services and validation"]
    I[("Identity SQLite database")]
    C[("Case SQLite database")]
    K["Protected environment: keys"]
    B -->|"TB-01: requests, cookies, CSRF"| P
    P -->|"Trusted proxy connection"| A
    A --> S
    S -->|"TB-02: account checks and transactions"| I
    S -->|"TB-02: case checks and transactions"| C
    K -->|"TB-03: startup configuration"| A
```

The browser, Flask modules, services, two SQLite stores and encryption configuration are implemented. The HTTPS reverse proxy in the diagram has Caddy configuration templates but is not a verified running component. Development uses Vite's /api proxy to Flask on loopback; it does not provide production HTTPS. The intended same-origin deployment serves built React assets and /api through a reverse proxy to Waitress. Same-origin static serving and explicit proxy/HTTPS guards are implemented; real TLS/proxy deployment remains to be verified. No permissive cross-origin configuration is required. Trust forwarded headers only from an explicitly configured proxy.

| Boundary | Untrusted input or access | Required controls | Requirement links |
| --- | --- | --- | --- |
| TB-01 browser/network to Flask | Every body, ID, role claim, cookie and header | TLS in deployment, CSRF, validated sessions, active-account checks, field allowlists, size limits, safe responses | SR-01 to SR-05, SR-10, SR-11 |
| TB-02 application to persistence | Queries, ciphertext and stored user content | Parameterised ORM access, transactions, role/record checks, encryption, file ACLs, integrity constraints | SR-02, SR-05 to SR-09 |
| TB-03 process to secrets/operations | Environment, host access, backups | Private keys outside repository; restricted service account; separate protected backups; fail startup on missing/invalid production secrets | SR-06, SR-07, SR-11 |
| TB-04 development/supply chain to deployment | Dependencies, source, built assets | Locked versions, review, tests, secret exclusion, reproducible build and production configuration review | SR-11 |

Role and record checks are additional logical boundaries inside Flask: authenticated does not mean authorised. Students cannot cross ownership scope, staff cannot cross assignment scope, and only administrators reach oversight operations. Read response serializers must independently exclude internal notes for students. Database contents are not trusted HTML.

## Module responsibilities

11 December addition: the header profile disclosure uses authenticated server identity. The administrator Settings feature uses access_roles/user_access in the identity store and a before-request capability gate for all case, account, audit and settings endpoints. Custom student/staff roles and per-user overrides narrow the built-in scope ceiling; original role and record checks still run. Administrator access is reserved. Permission changes revoke affected sessions; see ../deployment/access-settings.md.

- auth: login/logout, current user, CSRF bootstrap, session checks.
- users: administrator provisioning, profile/role/active-state updates, password reset, security-version invalidation, last-active-admin protection and guarded synthetic account deletion.
- cases: scoped case workflow, assignment, public messages, staff notes, optimistic version checks, archive/restore and guarded synthetic case deletion.
- audit: administrator-only merged event review and expandable event details. Successful mutations write sanitised events in their local database transaction. Detail reads are themselves audited.
- models: ORM persistence definitions; security: shared permission/encryption helpers.
- React features: corresponding pages/forms; shared API service: cookies, CSRF and safe error handling.

Routes handle HTTP; services enforce business rules and transaction boundaries; validators reject unexpected fields. Avoid circular imports using the existing factory and unbound extensions. Client route guards improve navigation but never grant access.

## Authentication baseline

Implemented policy: admin-provisioned accounts; no public registration or automatic password recovery. Bootstrap the first admin using the interactive create-user CLI, never a committed default password. Admin-assisted reset requires administrator password reauthentication, sets a temporary password and forces password change before normal application use. It is not an expiring single-use reset-token mechanism. Identity verification and secure delivery of the temporary password remain operational responsibilities outside this prototype. Account updates and password reset increment the security version, invalidating existing sessions on the next request.

Flask-Login and Werkzeug scrypt password hashes are implemented. New passwords require 15-128 characters, including spaces and Unicode; passwords are not trimmed and no composition rules are imposed. Login accepts existing credentials up to 128 characters. Password plaintext is not persisted. Generic authentication failures and account/source throttling are implemented, including five failed account attempts per 15 minutes. Development rate limits are process-local; production refuses memory-only storage. Principal browser workflows pass Playwright; comprehensive accessibility and actual production shared storage remain unverified.

Session: 30-minute idle timeout and eight-hour absolute maximum, no remember-me; clear prior session state at login and logout. Store only user ID, security version and time metadata in the signed cookie, never case content; signed cookies are not encrypted storage. Production uses Secure, HttpOnly and SameSite=Lax cookies. Obtain CSRF token through a same-origin endpoint before browser mutations, including login/logout. Invalidate or rotate CSRF/session state across login. Local HTTP may disable Secure only in development.

## Storage and encryption rationale

Choose two SQLite files for this bounded, single-server assessment: identity.db and cases.db. This separates account material from encrypted case content and allows case/audit changes to share a transaction. Both are accessible to the service process: separation does not protect against full application/host compromise. SQLite is appropriate for a small prototype, not evidence of unlimited concurrent-write scalability. Higher scale would require a revised server database architecture and new testing; SQLite/MongoDB remains the assessment constraint.

The cryptography Fernet API provides authenticated field encryption with a distinct Flask signing key. Production requires explicit SECRET_KEY and CASE_ENCRYPTION_KEY configuration. Development persists local keys under backend/instance; they are excluded from Git. Startup refuses to generate a replacement case key when existing encrypted cases are present. Fernet protects content but reveals token creation time; metadata remains sensitive. Encrypted envelopes bind text to a record ID and field context; tampering and cross-record/field swaps are covered by tests. The implementation now supports one Fernet key or a primary-first MultiFernet ring; offline rotation of all encrypted fields is transactional and covered by synthetic success/rollback tests. Loss of all decryption keys means loss of recoverable content. Authenticated matched-store backup and new-directory recovery have synthetic verification; actual operator backup/key custody and disaster recovery on a future host still require acceptance.

## Decisions and residual limitations

Current verification on 13 December 2026: 113 backend tests passed with 94% statement coverage; frontend ESLint/build and managed Playwright passed locally. The latest green configured GitHub Actions run is user-confirmed. The browser suite covers the listed principal workflows, not every UI action, accessibility or production readiness. See ../testing/requirements-traceability.md and the milestone test reports for evidence and qualifications.

Before real deployment obtain university retention/identity-verification policies. Synthetic deletion is disabled by default and always disabled in production. Separate stores leave a documented in-flight identity/case race; local version checks do not provide cross-store serialisability. Audit detail context stores event-time roles and state changes without copying sensitive content: exact content is decrypted on authorised review, legacy events are not guessed, and deleted content is unavailable. A compromised administrator can read authorised plaintext; a compromised host can read process keys and alter local audit records. Authenticated external checkpoint export/verification is implemented and synthetically tested; operating separate retained copies and managed key storage on an actual host remain deployment responsibilities.

References consulted 10 December 2026:
- [cryptography Fernet documentation](https://cryptography.io/en/latest/fernet/)
- [SQLite atomic commit](https://www.sqlite.org/atomiccommit.html)

11 December security completion: see ../deployment/security-operations.md for bounded encrypted backups, reference/decryption verification, session-invalidating restores, rotation and externally retained encrypted audit checkpoints. See ../deployment/production-hardening.md for transport, host/body/form bounds, CSP/static serving, Redis failure behaviour and future host ACLs. These extend the earlier architecture without claiming cross-store serialisability or immutable live logs. The final current verification count is in ../testing/security-completion-report.md.
