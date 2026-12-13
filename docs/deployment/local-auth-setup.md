# Local authentication setup

Run PowerShell from D:\Umair\Student Support Case Management System. Use synthetic account details only. Dependencies are already installed in .venv and frontend/node_modules; a fresh machine must install backend/requirements.txt and run npm ci in frontend first.

## Initialise and provision

```powershell
cd "D:\Umair\Student Support Case Management System\backend"
..\.venv\Scripts\python.exe -m flask --app wsgi init-db
..\.venv\Scripts\python.exe -m flask --app wsgi create-user --login support.admin --name "Demo Administrator" --role admin
```

The command prompts twice for a password with input hidden. Use 15-128 characters; do not send the password in chat or save it in Git. No default accounts/passwords are supplied. The CLI requires trusted host access and is not a public registration endpoint.

Optional synthetic student and staff accounts:

```powershell
..\.venv\Scripts\python.exe -m flask --app wsgi create-user --login demo.student --name "Demo Student" --role student --student-number DEMO001 --course Computing --temporary
..\.venv\Scripts\python.exe -m flask --app wsgi create-user --login demo.staff --name "Demo Staff" --role staff --temporary
```

Temporary accounts must replace their password through the UI and sign in again. Administrators can now provision and manage accounts and reset passwords through the Accounts page; see administrator-guide.md.

## Start both services

Backend terminal:

```powershell
cd "D:\Umair\Student Support Case Management System\backend"
..\.venv\Scripts\python.exe -m flask --app wsgi run --host 127.0.0.1 --port 5000
```

Frontend terminal:

```powershell
cd "D:\Umair\Student Support Case Management System\frontend"
npm run dev
```

Open the URL Vite prints, normally http://localhost:5173. An already running Vite session should refresh automatically. Sign in using a provisioned account. The workspace supports requests, assignment, status changes, messages and private notes. See case-workflow.md for the role-by-role demonstration.

## Security behaviour and limitations

- Development creates a persistent random signing key in backend/instance/.session-key, excluded from Git. Protect that directory. Production requires an explicit private SECRET_KEY (minimum 32 characters); never reuse the development key.
- Identity data is in identity.db. Encrypted support content is stored in cases.db with same-store case audit events. Development persists a separate encryption key in backend/instance/.case-key; back it up separately and never commit it.
- Login is CSRF-protected. Five failed account attempts within 15 minutes throttle that account; source requests are bounded too. Rate limits are process-local and reset on restart in development.
- Idle expiry is 30 minutes, absolute expiry eight hours. Every authenticated request checks the current active account and security version. Logout invalidates all sessions for that account, including replayed old signed cookies.
- Role checks run on Flask, not just React. Administrator account and audit endpoints enforce the admin role; see administrator-guide.md.
- APP_ENV=production selects production configuration and refuses missing/short secrets or memory-only rate-limit storage. Deployment needs a supported shared storage service, TLS/reverse proxy, restricted host access and further testing. This is not a production-ready deployment guide.
- Root .env.example is descriptive; root .env is not automatically loaded. Set environment variables explicitly. Do not run with debug enabled for sensitive data.
- Signed session cookies are not encrypted and contain IDs/version/time metadata only, never passwords or disclosures.
- Flask applies API headers and CSP/headers to the allowlisted compiled frontend when same-origin serving is enabled; local static/header tests pass. Actual reverse-proxy/TLS headers still require deployment acceptance.

## Verify

```powershell
cd "D:\Umair\Student Support Case Management System\backend"
..\.venv\Scripts\python.exe -m pytest -q
cd ..\frontend
npm run lint
npm run build
```

Updated 13 December: the Playwright workflow now verifies sign-in/sign-out, profile identity/Escape, role workflows, scoped UI/API access and one narrow-viewport overflow check. Temporary-password change through the UI, refresh persistence and comprehensive keyboard/mobile acceptance remain manual or expanded-test tasks. The compiled UI and logo have representative screenshot review. See ../testing/security-completion-report.md; backend tests do not substitute for untested browser actions.
