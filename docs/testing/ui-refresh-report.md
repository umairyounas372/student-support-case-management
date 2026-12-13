# Simple interface refresh

Implemented on 13 December 2026 following approval of the simpler simple mockups, with the full application name and logo-matched maroon (#490020) and white theme requested afterward.

## Changes

- Exact supplied Leeds Trinity University logo in the shared header, served as a normal asset to comply with the existing content security policy.
- Clear signed-in identity, avatar initials and profile menu with sign out.
- Centered sign-in and mandatory password-change screens with accessible password visibility controls.
- Full-width, status-filtered request list and focused request creation and conversation screens.
- Separate public conversation and staff-only internal note tabs; existing server authorization remains in force.
- Accounts table, selected account editor and separate creation form; password reset and retention controls are expandable.
- Separate custom role and user access panels, plus clearer audit results and record references.
- Responsive layout, keyboard focus indicators and no external font or image dependencies.

## Verification

- Frontend ESLint and production build passed.
- Playwright workflow covers student request submission, inert script text, cross-student UI/API isolation, administrator assignment/status changes, staff private notes/public messages, hidden student notes, account creation/edit controls, audit details, custom role assignment, API permission enforcement and a 390px viewport.
- Added logo decoding assertion and repeated active-filter check. Password and permission rules are preserved; this change makes no backend schema or API changes.
- Screenshots captured from the compiled application using isolated synthetic data, not live student records.

The update installer copies only the listed frontend, test and report files. Databases, keys, PDFs and Git history are excluded.
