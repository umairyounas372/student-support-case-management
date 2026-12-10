# Future production deployment hardening

11 December 2026. Implemented configuration/templates; no public production deployment is claimed. The user's current target is localhost with synthetic data.

## Current localhost use

Keep Flask/Vite bound to loopback. HTTP on localhost is for synthetic demonstrations. Application-level access, CSRF, encryption, sessions, validation, transactions, pagination and rate bounds still apply. Do not expose the development server publicly. The optional deployment/Caddyfile.local demonstrates local HTTPS using a trusted local CA after an operator installs/configures Caddy; it has not been exercised in this environment.

## Provisioning checklist

1. Build React (`npm ci`, `npm run lint`, `npm run build`) and provision/restore both databases explicitly. Run init-db with matching private keys before selecting production configuration. Do not start an empty production instance expecting automatic recovery.
2. Install backend/requirements-production.txt in a separate deployment environment and generate/review a complete lock there. The Redis extra currently uses a bounded version range; it is not a verified production lock or a vulnerability clearance.
3. Run a private Redis service with credentials, persistent storage and no public listener. Use TLS (`rediss://`) for remote Redis. The supplied redis.conf is loopback-only and needs deployment-specific ACL credentials. No memory fallback is permitted.
4. Supply APP_ENV=production, a private SECRET_KEY (at least 32 characters), one explicit case key/ring, RATELIMIT_STORAGE_URI and APP_TRUSTED_HOSTS. Set TRUST_PROXY_HEADERS=1 only behind the documented single reverse proxy, with the WSGI listener on loopback. Never expose a listener that trusts proxy headers directly to clients.
5. Run Waitress on loopback: `waitress-serve --listen=127.0.0.1:5000 wsgi:app` from backend. Supply the real owned hostname to the production Caddyfile; configure DNS, certificate issuance/renewal and firewall rules. No domain purchase or public service changes are made by this work.
6. Use a dedicated least-privilege service account; restrict instance/key/backup ACLs and verify them from another account. Separate backup/audit keys and checkpoint copies from the application host where possible.

## Implemented fail-closed behaviour

Production refuses missing/short signing secrets, missing case keys, debug mode, disabled HTTPS/secure cookies, unbounded trusted hosts, missing database files, invalid/shared-store settings, non-TLS remote Redis and an unavailable rate-limit backend. Memory-only throttling is rejected. Production startup also requires a compiled frontend when same-origin serving is enabled. Redis failure during requests returns a generic 503 rather than disabling throttling or exposing connection details.

Application transport checks reject non-HTTPS requests without redirecting credential-bearing POSTs. Forwarded headers are ignored by default. Trusted-proxy configuration honours one forwarded client IP/protocol only; host trust stays explicit. The application serves only the built root page and allowlisted asset types under /assets, never database/key directories or arbitrary SPA fallbacks for /api.

API and frontend responses set no-store, nosniff, frame denial, same-origin resource/referrer controls and disabled camera/microphone/geolocation. The frontend HTML CSP allows same-origin scripts/styles/assets/connects and denies inline/eval, objects, foreign forms, base changes and framing. HTTPS production responses set HSTS. Caddy templates also bound request bodies; Flask bounds request bodies, form memory and part count. Proxy and TLS settings still need deployment-level verification.

## Acceptance before real use

Verify certificate trust/renewal and HTTP handling; secure/HttpOnly/SameSite cookies; actual HTML and API headers; forged Host/forwarded headers; Redis failure/recovery/shared limits; static-path traversal; private ACLs; restart persistence; backed-up-key recovery; external audit checkpoints and concurrent workload behaviour. Test the full browser suite and clean installation on the chosen host. Do not label these deployment checks passed solely because local unit/integration tests pass.
