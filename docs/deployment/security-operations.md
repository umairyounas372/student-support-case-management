# Security operations and recovery

11 December 2026. Target: localhost assessment using synthetic records. Production is a future deployment, not a completed hosting claim.

## Keys and backups

Application sessions and case encryption use independent keys. The existing development case key is backend/instance/.case-key; production must explicitly configure either CASE_ENCRYPTION_KEY or CASE_ENCRYPTION_KEYS, never both. The key ring accepts whitespace/comma-separated keys, primary first; at most ten unique keys. New ciphertext uses the primary. Keys are never printed by the maintenance tool.

Stop both development servers before maintenance. Take backups into a restricted directory outside backend/instance and keep encryption keys separately, preferably off the application host. Commands below run from the project root. Replace example paths deliberately; do not put real keys in command arguments, Git, screenshots or chat.

```powershell
# Create this operator-owned folder outside the repository in advance.
$private = 'D:\StudentSupportPrivate'

# Exclusive create: never overwrites an existing key.
.\.venv\Scripts\python.exe scripts/security_ops.py generate-key --output "$private\backup.key"

.\.venv\Scripts\python.exe scripts/security_ops.py backup --offline --instance backend/instance --case-keys-file backend/instance/.case-key --backup-key-file "$private\backup.key" --output "$private\before-change.ssbackup"

# Restore only to a NEW directory; live stores are never overwritten.
.\.venv\Scripts\python.exe scripts/security_ops.py restore --offline --backup "$private\before-change.ssbackup" --destination "$private\recovery-check" --backup-key-file "$private\backup.key" --case-keys-file backend/instance/.case-key

.\.venv\Scripts\python.exe scripts/security_ops.py verify --offline --instance "$private\recovery-check" --case-keys-file backend/instance/.case-key
```

Backup locks both stores against writes, then uses SQLite's backup API via separate read connections. It validates SQLite integrity, local foreign keys, current case/message/note identity references and all encrypted field contexts. Both store images and SHA-256 manifest are packed and Fernet-authenticated/encrypted with a separate backup key; application keys are not included. Existing backup files are not overwritten. The prototype bounds database payloads to 128 MiB and works in memory; large deployments need streaming backup infrastructure.

Restore authenticates the archive before processing it, allows only the two stores and manifest, bounds expanded data, verifies checksums/references/ciphertext, and publishes a new directory only after validation. Restored user security versions increment to invalidate old cookies. Restore does not copy application signing/decryption keys: supply the matching case key separately and a fresh signing secret when recovering service. Preserve a verified original backup; replacing a live instance is a separate operator action after a successful staging exercise and stopped-service check.

## Key rotation

1. Stop the service and make a verified matched backup. Keep old keys for older backups.
2. Generate a new key into a new restricted file; never overwrite the old key first.
3. Rotate case descriptions, public messages and private notes in one case-store transaction. Failure rolls the complete rotation back.
4. Verify with the new key alone, then update the startup configuration/key file while the service remains stopped. Start and verify synthetic workflows. Do not delete old keys until backups requiring them have expired under approved policy.

```powershell
.\.venv\Scripts\python.exe scripts/security_ops.py generate-key --output "$private\case-next.key"
.\.venv\Scripts\python.exe scripts/security_ops.py rotate --offline --database backend/instance/cases.db --case-keys-file backend/instance/.case-key --new-key-file "$private\case-next.key"
.\.venv\Scripts\python.exe scripts/security_ops.py verify --offline --instance backend/instance --case-keys-file "$private\case-next.key"
```

After success, configure the new primary explicitly. If using the existing development key file, replace it from the verified new file while stopped; keep the former key separately for backup recovery. A multi-key file can be used by maintenance commands; use CASE_ENCRYPTION_KEYS for application key-ring configuration. Rotation preserves Fernet token timestamps. The tool does not automatically replace configuration: a crash between database rotation and key activation is recovered using the separately retained new key.

## Audit integrity checkpoints

```powershell
.\.venv\Scripts\python.exe scripts/security_ops.py generate-key --output "$private\audit.key"
.\.venv\Scripts\python.exe scripts/security_ops.py checkpoint --offline --instance backend/instance --audit-key-file "$private\audit.key" --output "$private\audit-01.auditcheckpoint"
.\.venv\Scripts\python.exe scripts/security_ops.py verify-audit --offline --instance backend/instance --audit-key-file "$private\audit.key" --checkpoint "$private\audit-01.auditcheckpoint"
```

Checkpoints cover identity events, case events and optional case-audit context, without copying support plaintext. They are authenticated/encrypted and need separate protected retention. Verification allows later appended events but rejects removal or modification of recorded rows. It is not an immutable live log or a guarantee against a host attacker who controls both keys and retained copies. Retain the most recent trusted checkpoint externally; an older valid checkpoint alone cannot prove later history was preserved.

## Storage permissions and incident response

Development uses the current Windows account. Future hosting needs a dedicated service account and restricted ACLs for databases, keys and backup locations. scripts/Protect-Instance.ps1 configures the instance-directory ACL for an explicitly named service account, SYSTEM and Administrators. It is not run automatically; inspect existing child ACLs and test denial under another ordinary account. POSIX exclusive-created key/backup files use mode 0600; Windows requires ACL verification.

On suspected key/host compromise: stop access, preserve protected evidence, notify the university's designated owner, assess exposed metadata/content, revoke sessions, rotate relevant secrets from a clean host, restore only verified backups and document decisions. Real retention, deletion, lawful processing and notifications require institution-approved policy. This prototype demonstrates controls and cannot certify regulatory compliance.
