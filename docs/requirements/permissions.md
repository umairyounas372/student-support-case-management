# Role and record permissions

Updated 13 December 2026. Implemented base-role permissions; server-side enforcement has backend regression coverage and the principal role workflows pass Playwright. The scenario requires role distinctions but does not prescribe each cell. Custom roles and individual overrides can narrow student/staff capabilities within these fixed ceilings; administrator privileges remain reserved. See ../testing/security-completion-report.md for exact evidence and untested browser actions.

| Operation | Student | Support staff | Administrator |
| --- | --- | --- | --- |
| Submit request | Own identity | No | No |
| View cases/public history | Own cases | Assigned cases | All for oversight |
| Add public message | Own open/unarchived | Assigned open/unarchived | Open/unarchived |
| View internal notes | Never | Assigned cases | All |
| Add internal note | Never | Assigned open/unarchived | Open/unarchived |
| Change status/reopen | No | Assigned/unarchived | Unarchived |
| Assign/reassign | No | No | Active staff only |
| Manage accounts/roles | No | No | Yes; protect last active admin |
| Archive/restore | No | No | Archive closed; restore archives |
| Delete records | No | No | Eligible records under documented rules |
| Review audit | No | No | Yes |
| Modify audit via application | Never | Never | Never |

Enforce in Flask on every list/detail/mutation route. UI visibility is not authorisation. Derive role/actor/owner server-side. Recheck account state on requests; role/assignment changes affect existing sessions. Archives retain viewing scope but are read-only. Closed-case history remains visible; adding content requires reopening.

Negative tests: unauthenticated access; cross-student/cross-staff IDs; access after reassignment; role/owner/status injection; internal-note leakage in student lists/details/messages; non-admin account/audit access; inactive accounts; archive mutation; missing CSRF; invalid transitions.
