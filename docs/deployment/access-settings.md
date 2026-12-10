# Profile and access settings

11 December 2026. Additive prototype enhancement.

## Upgrade

Stop the backend, back up both existing databases and their keys, and run `..\.venv\Scripts\python.exe -m flask --app wsgi init-db` from backend before restarting. This creates access_roles and user_access in identity.db without altering the existing users table or removing records. Existing accounts with no access configuration retain their built-in permissions. Restart the frontend and sign in again to load the expanded profile response. Never delete instance databases or keys to apply this upgrade.

## Profile

The header displays the signed-in name and role. The Profile button opens name, username, custom role, base scope and student number/course where present, plus Sign out. Escape, outside click and moving focus outside close the panel. No password or key is returned. Profile details come from the authenticated server account.

## Administrator settings

Settings is administrator-only. Create up to 100 named custom roles based on staff (assigned cases) or student (own cases), then assign a compatible role through User access. Custom role names do not replace the existing base account role or grant administrator access. Use Accounts to manage base roles and activation under existing safeguards.

Available student actions: case viewing, request creation and public messaging. Staff actions: case viewing, status updates, public messaging and internal-note reading/writing. Case viewing is required for other capabilities; writing notes also requires reading notes. An empty permission set disables case actions while allowing profile/logout. Existing ownership, assignment, archived-state and transition checks still apply.

Per-user permissions explicitly replace inherited custom-role permissions within the base scope; they may grant an action omitted by that custom role, but cannot exceed the base role's permissions. Disable the override to inherit again. Clearing the role and override restores built-in defaults. A base-role change with an incompatible assigned custom role fails closed until an administrator resolves it in Settings. Administrator permissions are reserved and cannot be restricted in this screen, preserving recovery access and the existing last-admin safeguard.

Saving user access increments the account security version. Editing a role increments its version and revokes every assigned account's sessions in the same identity transaction; explicit user overrides remain explicit. Stale settings updates return a conflict. Settings writes and denied capability checks produce sanitised audit events; permission changes are not stored as free-text sensitive content. Role deletion and unrestricted delegation of administrator privileges are not provided.

## Verification

Integration tests in backend/tests/integration/test_access_settings.py cover non-admin rejection, real CSRF enforcement, reserved admin access, unsupported permissions/dependencies, mismatched scopes, stale edits, inherited restrictions, empty overrides, role edits, session revocation and denial through direct case API requests. Browser interaction/accessibility still requires acceptance testing after deployment to the active project folder.
