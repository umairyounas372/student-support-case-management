# Core case workflow verification

> Historical milestone report. Counts and outstanding items below describe that dated stage. For the current 13 December results, implemented recovery controls, passing Playwright and user-confirmed green CI, see [current verification](security-completion-report.md).

10 December 2026. This report extends the historical authentication report; it does not represent production approval.

## Automated checks

Backend: `..\.venv\Scripts\python.exe -m pytest -q` from backend completed with **58 passed in 33.63 seconds**. Frontend ESLint and production build passed for this milestone. Schema initialisation completed without removing existing accounts. Git ignore checks confirm both database files and the local encryption key remain excluded.

New integration checks cover request creation; scoped lists/details/messages; student and staff role restrictions; active staff assignment; loss of access after reassignment; valid/invalid status transitions; student replies returning Awaiting Student to In Progress; staff-only notes; closed/archived read-only guards; CSRF; input allowlists; timeline pagination; stale update rejection; and rollback when case-audit writing fails.

Encryption checks verify plaintext absence, authenticated decryption, safe rejection of corrupted ciphertext, rejection of ciphertext copied to another record, rejection of a message moved to another case, persistent development keys, production key requirements and refusal to generate replacement keys for populated stores.

## Issues resolved during verification

The older initialisation command had created an empty cases.db. The first key safeguard rejected any existing file, preventing a legitimate first key for that empty store. The final implementation checks for protected records and only permits first-key generation when none exist. A read-only SQLite URI also required escaping special characters in the Windows sandbox path; using the canonical file URI resolved the test failure. Health tests now use disposable fixtures instead of opening the development database.

## Limits and follow-up

Browser end-to-end, visual and accessibility checks are not executed in this milestone. Follow the manual demonstration in ../deployment/case-workflow.md. A successful build is not a browser test. The tests simulate stale updates sequentially and do not establish performance under high concurrency. No full coverage percentage is claimed.

Case event writing is implemented, but administrator audit browsing is not. Archive/read-only filtering exists, while archive/restore/delete controls remain future work. Account administration, recovery and key rotation tooling, tested backup restoration, production TLS/static response headers and shared rate-limit storage remain outstanding. Cross-store identity/case revocation races remain as described in ../design/database.md.
