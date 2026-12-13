# Current implementation and verification traceability

Updated 13 December 2026. Backend regression: **113 passed, 94% statement coverage** in the agent working copy. The rebuilt UI passes the managed Playwright workflow; the user confirmed a green latest GitHub Actions run. Exact results, evidence provenance and browser limits are in [current verification](security-completion-report.md). Production readiness and final submission are separate acceptance decisions.

| Requirement | Implementation and backend evidence | Browser evidence and remaining qualification |
| --- | --- | --- |
| FR-01 authentication | auth routes/services and session hook; test_auth.py | Sign-in/out, profile identity and Escape pass; temporary-password UI, refresh persistence and full accessibility remain |
| FR-02 submit case | cases create service; test_cases.py | Category/description submission and inert script payload pass |
| FR-03 own-case access | scoped list/detail queries; test_cases.py | Second student sees no case; direct detail API returns 404 |
| FR-04 public messages | encrypted CaseMessage workflow; test_cases.py | Staff response and student visibility pass; browser pagination remains |
| FR-05 assigned staff | scoped reads/mutations; test_cases.py | Assigned staff workflow passes; live reassignment across browser sessions remains |
| FR-06 statuses | transition allowlist, versions; test_cases.py and test_concurrent_updates.py | Admin status update passes; all transition combinations are not browser-tested |
| FR-07 internal notes | separate encrypted notes and restricted route; test_cases.py | Staff note creation, no student UI note and direct API 403 pass |
| FR-08 assignment | active-staff/admin assignment; test_cases.py | Administrator assigns staff successfully; in-flight cross-store race remains |
| FR-09 accounts | admin services/reset/revocation; test_administration.py | Listing, selected editor, account creation and reset-form visibility pass; reset/save/deactivation execution through UI remains |
| FR-10 archive/restore | lifecycle service; test_administration.py | Backend verified; lifecycle browser execution remains |
| FR-11 deletion | default-off, synthetic-only gates; test_administration.py | Backend gate/cascade/reference tests pass; browser execution remains; no live-data deletion/backup purge claim |
| FR-12 audit | minimal events, merged review and details; test_administration.py and test_audit_details.py | Detail expansion passes; browser filters/deep pagination remain; local host tampering remains possible |
| Profile/custom access extension | capability enforcement/access settings; test_access_settings.py | Profile, custom role assignment, reauthentication, restricted UI and direct API denial pass; explicit overrides and every settings action are not browser-tested |

| Security requirement | Current evidence | Remaining qualification |
| --- | --- | --- |
| SR-01 hashes/throttling | Hash/generic-error/throttling tests; browser login | Real shared production throttling and MFA/SSO evaluation |
| SR-02 permissions | Ownership/assignment/role/revocation tests; browser and direct API negatives | In-flight cross-store race, multi-process behaviour and broader browser combinations |
| SR-03 sessions | Cookie/expiry/replay/revocation tests; browser logout and role reauthentication | Actual-host HTTPS/cookie acceptance |
| SR-04 CSRF | Middleware and auth/case/admin negative tests; normal browser mutations remain token-protected | Explicit cross-origin browser attack simulation not asserted |
| SR-05 validation/rendering | Allowlists/bounds/malformed-input tests; inert browser script text | Broader fuzzing and comprehensive accessibility |
| SR-06 encryption | Ciphertext/context/key recovery tests; synthetic recovery/rotation success and rollback | Actual operator key custody and disaster recovery |
| SR-07 storage/backups | Separate stores, foreign-key/secret-exclusion and paired backup/restore tests | Host ACL acceptance and real backup/recovery objectives |
| SR-08 audit | Local mutation/event transactions, restricted details, checkpoint modification/deletion tests | Retained external checkpoint operation; host/key compromise and deep offset history limits |
| SR-09 integrity | Version conflicts, rollback, last-admin rule and simultaneous two-request status test | No cross-store serialisability or multi-process load certification |
| SR-10 availability/errors | Pagination/body limits, throttling, safe storage/error handling and recovery tests | Realistic workload/capacity and infrastructure acceptance |
| SR-11 deployment hygiene | Dependency locks, production guards, static/header/path tests; user-confirmed green configured CI scans | No local online rescan in this review; future TLS/Redis/ACL verification and clean installation |

The STRIDE register links T-01 to T-14 to these controls. Initial and target risk scores remain qualitative estimates, not measured post-deployment scores. Historical milestone reports preserve earlier counts; they must not override the current evidence baseline. Final screenshot/AI appendix, clean-install demonstration and ZIP/submission checks remain outstanding.
