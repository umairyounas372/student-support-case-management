# Security completion milestones

11 December 2026. Present-tense completion plan for the existing localhost prototype; not a reconstruction of previously unrecorded working hours.

| Milestone | Purpose | Deliverables | Acceptance |
| --- | --- | --- | --- |
| 1. Recovery, rotation and audit checkpoints | Address field/key loss and provide externally retained audit evidence | MultiFernet, bounded encrypted two-store backup, verified new-directory restore, session invalidation, atomic rotation, checkpoint export/verification and CLI | Synthetic success/failure/rollback/reference checks; no application keys in backup; no live overwrite |
| 2. Transport, hosting and data-access hardening | Prepare safe same-origin serving and future hosting | Host/body/form bounds, CSP/headers, HTTPS/proxy guards, shared-store fail-closed behaviour, Caddy/Redis templates and Windows ACL script | Local static/traversal/transport/CSRF/storage tests; no claim of public deployment |
| 3. Concurrent updates and repeatable security verification | Test realistic negative paths and automate checks | Concurrent version-conflict fix/test, isolated browser runner, offline source checks, dependency/static scan entrypoints and CI | Backend/full build checks; browser and advisory blockers explicitly recorded |
| 4. Evidence and professional delivery | Reconcile code with requirements and describe real work accurately | PDF compliance matrix, threat/traceability updates, evaluation, operational instructions and commit guide | Traceable claims, accurate passed/blocked distinction, reviewed changes and no PDFs/secrets staged |

Resources: local Python/Flask/SQLite, React/Node, disposable test stores and installed Chromium browser. External advisory services and security-tool installation require network availability. Public TLS, Redis, DNS and service-account administration are dependencies only for future hosting.

Risks: a failed rotation before key activation needs the retained new key; key loss requires separate key backup; SQLite/dual-store concurrency is bounded; advisory outages prevent vulnerability clearance; execution restrictions can block an isolated browser; broad administrator/host access retains significant exposure. Procedures and residual-risk evaluation address these explicitly.

After local review: push each milestone separately, run the browser suite from the copied project, rerun online scans when available, capture genuine screenshots/results, perform clean-install/ZIP checks and submit the URL/artefact. Do not backdate new commits or mark unexecuted checks as passed.
