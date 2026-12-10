# Architecture and trust boundaries

10 December 2026 | Proposed design, not implemented controls.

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

The diagram shows the proposed deployment. Development uses Vite's /api proxy to Flask on loopback; it does not provide production HTTPS. Final same-origin deployment serves built React assets and /api through a reverse proxy to Waitress. No permissive cross-origin configuration is required. Trust forwarded headers only from the explicitly configured proxy.

| Boundary | Untrusted input or access | Required controls | Requirement links |
| --- | --- | --- | --- |
| TB-01 browser/network to Flask | Every body, ID, role claim, cookie and header | TLS in deployment, CSRF, validated sessions, active-account checks, field allowlists, size limits, safe responses | SR-01 to SR-05, SR-10, SR-11 |
| TB-02 application to persistence | Queries, ciphertext and stored user content | Parameterised ORM access, transactions, role/record checks, encryption, file ACLs, integrity constraints | SR-02, SR-05 to SR-09 |
| TB-03 process to secrets/operations | Environment, host access, backups | Private keys outside repository; restricted service account; separate protected backups; fail startup on missing/invalid production secrets | SR-06, SR-07, SR-11 |
| TB-04 development/supply chain to deployment | Dependencies, source, built assets | Locked versions, review, tests, secret exclusion, reproducible build and production configuration review | SR-11 |

Role and record checks are additional logical boundaries inside Flask: authenticated does not mean authorised. Students cannot cross ownership scope, staff cannot cross assignment scope, and only administrators reach oversight operations. Read response serializers must independently exclude internal notes for students. Database contents are not trusted HTML.

## Module responsibilities

- auth: login/logout, current user, CSRF bootstrap, session checks.
- users: administrator provisioning, roles, activation and account security version.
- cases: case workflow, assignment, public messages and staff notes.
- audit: restricted read-only event review and sanitised event writing.
- models: ORM persistence definitions; security: shared permission/encryption helpers.
- React features: corresponding pages/forms; shared API service: cookies, CSRF and safe error handling.

Routes handle HTTP; services enforce business rules and transaction boundaries; validators reject unexpected fields. Avoid circular imports using the existing factory and unbound extensions. Client route guards improve navigation but never grant access.

## Authentication baseline

Proposed policy: admin-provisioned accounts; no public registration or automatic password recovery. Bootstrap the first admin using an interactive CLI, never a committed default password. Admin-assisted reset requires identity verification outside this prototype and a one-use temporary credential with forced password change. Reset, role changes and deactivation increment an account security version, invalidating existing sessions on the next request.

Use Flask-Login with Werkzeug adaptive password hashes. Accept 15-128 character passwords, including spaces and Unicode; do not trim passwords or impose arbitrary composition rules. Do not persist plaintext passwords. Use generic failures and limit login attempts by account and source. Set an initial policy of five failed attempts per account per 15 minutes plus source throttling; avoid a permanent lockout. Review usability in tests.

Session: 30-minute idle timeout and eight-hour absolute maximum, no remember-me; clear prior session state at login and logout. Store only user ID, security version and time metadata in the signed cookie, never case content; signed cookies are not encrypted storage. Production uses Secure, HttpOnly and SameSite=Lax cookies. Obtain CSRF token through a same-origin endpoint before browser mutations, including login/logout. Invalidate or rotate CSRF/session state across login. Local HTTP may disable Secure only in development.

## Storage and encryption rationale

Choose two SQLite files for this bounded, single-server assessment: identity.db and cases.db. This separates account material from encrypted case content and allows case/audit changes to share a transaction. Both are accessible to the service process: separation does not protect against full application/host compromise. SQLite is appropriate for a small prototype, not evidence of unlimited concurrent-write scalability. Higher scale would require a revised server database architecture and new testing; SQLite/MongoDB remains the assessment constraint.

Use the cryptography Fernet API for authenticated field encryption and a distinct Flask signing key. Keys are loaded from private environment configuration and are not regenerated on each launch. Fernet protects content but reveals token creation time; metadata remains sensitive. Encrypt an envelope containing field type, record ID and text so decryption can reject valid ciphertext copied to the wrong record/field. Use MultiFernet for a documented key rotation exercise. Loss of all decryption keys means loss of recoverable content. Keep key backups separate from database backups and test recovery using synthetic data.

## Decisions and residual limitations

No application implementation is changed by these documents. Before real deployment obtain university retention/identity-verification policies. A compromised administrator can read authorised plaintext; a compromised host can read process keys. File separation and field encryption cannot remove these risks. External audit retention and managed key storage are future improvements.

References consulted 10 December 2026:
- [cryptography Fernet documentation](https://cryptography.io/en/latest/fernet/)
- [SQLite atomic commit](https://www.sqlite.org/atomiccommit.html)
