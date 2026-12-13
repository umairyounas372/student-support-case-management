"""Offline, authenticated backups and atomic per-store key rotation.

No live database is overwritten by restore. Encryption keys are supplied separately
and never included in backup archives. Two source write locks bound the snapshot;
operators must still stop the application for maintenance/recovery.
"""

import hashlib
import io
import json
import os
import sqlite3
import tempfile
import zipfile
from contextlib import ExitStack, closing
from datetime import datetime, timezone
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from .encryption import decrypt_envelope, key_values, make_cipher

MAX_ARCHIVE_BYTES = 128 * 1024 * 1024
STORES = ("identity.db", "cases.db")


def open_existing(path):
    path = Path(path).resolve(strict=True)
    if not path.is_file():
        raise ValueError("Expected an existing database file.")
    connection = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=2)
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def private_write(path, content):
    """Exclusive create, owner-only POSIX mode; Windows ACLs need separate setup."""
    path = Path(path)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())


def encrypted_rows(connection):
    for table, column, field in (
        ("support_cases", "description_ciphertext", "description"),
        ("case_messages", "body_ciphertext", "message"),
        ("internal_notes", "body_ciphertext", "note"),
    ):
        columns = "id, " + column + (", case_id" if field != "description" else "")
        for row in connection.execute(
            f"SELECT {columns} FROM {table}"  # nosec B608
        ):  # Identifiers above are selected from module-owned constants.
            context = field if field == "description" else f"{field}:{row[2]}"
            yield table, column, row[0], context, row[1]


def verify_stores(directory, keys):
    """Integrity, current logical references and decryptability, without text output."""
    cipher = make_cipher(keys)
    with (
        closing(open_existing(Path(directory) / "identity.db")) as identity,
        closing(open_existing(Path(directory) / "cases.db")) as cases,
    ):
        for connection in (identity, cases):
            if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Database integrity verification failed.")
            if connection.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Database foreign-key verification failed.")
        users = {row[0] for row in identity.execute("SELECT id FROM users")}
        for query in (
            "SELECT student_id, assigned_staff_id FROM support_cases",
            "SELECT author_id FROM case_messages",
            "SELECT author_id FROM internal_notes",
        ):
            for row in cases.execute(query):
                if any(value is not None and value not in users for value in row):
                    raise ValueError("Cross-store reference verification failed.")
        count = 0
        for _, _, record_id, field, token in encrypted_rows(cases):
            decrypt_envelope(cipher, record_id, field, token)
            count += 1
    return {"stores": 2, "verified_encrypted_fields": count}


def create_backup(directory, output, backup_key, case_keys):
    directory = Path(directory).resolve(strict=True)
    output = Path(output).resolve()
    if output.exists() or output.is_relative_to(directory):
        raise ValueError(
            "Choose a new backup path outside the live instance directory."
        )
    # Validate backup key before touching source databases.
    protector = Fernet(backup_key)
    with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
        locks = []
        for name in STORES:
            source = directory / name
            connection = stack.enter_context(closing(open_existing(source)))
            connection.execute("BEGIN IMMEDIATE")
            locks.append(connection)
        # Backup from separate read connections while both write locks are held.
        for name in STORES:
            with (
                closing(open_existing(directory / name)) as source,
                closing(sqlite3.connect(Path(temporary) / name)) as target,
            ):
                source.backup(target)
        result = verify_stores(temporary, case_keys)
        manifest = {
            "format": 1,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "sha256": {},
        }
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
            total = 0
            for name in STORES:
                path = Path(temporary) / name
                total += path.stat().st_size
                if total > MAX_ARCHIVE_BYTES:
                    raise ValueError("Prototype backup size limit exceeded.")
                content = path.read_bytes()
                manifest["sha256"][name] = hashlib.sha256(content).hexdigest()
                archive.writestr(name, content)
            archive.writestr("manifest.json", json.dumps(manifest, sort_keys=True))
        private_write(output, protector.encrypt(buffer.getvalue()))
        for connection in locks:
            connection.rollback()
    return result


def restore_backup(backup, destination, backup_key, case_keys):
    """Verify in staging, publish a new directory; refuse live/partial overwrites."""
    destination = Path(destination).resolve()
    if destination.exists() or not destination.parent.is_dir():
        raise ValueError(
            "Restore needs a new destination under an existing parent directory."
        )
    backup = Path(backup).resolve(strict=True)
    if backup.stat().st_size > 2 * MAX_ARCHIVE_BYTES:
        raise ValueError("Backup exceeds the prototype size limit.")
    try:
        content = Fernet(backup_key).decrypt(backup.read_bytes())
    except InvalidToken as error:
        raise ValueError(
            "Backup authentication failed; wrong key or modified backup."
        ) from error
    with tempfile.TemporaryDirectory(
        prefix="restore-", dir=destination.parent
    ) as temporary:
        staging = Path(temporary) / "verified"
        staging.mkdir(mode=0o700)
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            if len(archive.infolist()) != 3 or set(archive.namelist()) != {
                *STORES,
                "manifest.json",
            }:
                raise ValueError("Unexpected backup members.")
            if (
                sum(item.file_size for item in archive.infolist())
                > MAX_ARCHIVE_BYTES + 8192
            ):
                raise ValueError("Expanded backup exceeds size limit.")
            manifest = json.loads(archive.read("manifest.json"))
            if manifest.get("format") != 1:
                raise ValueError("Unsupported backup format.")
            for name in STORES:
                data = archive.read(name)
                if hashlib.sha256(data).hexdigest() != manifest["sha256"].get(name):
                    raise ValueError("Backup checksum mismatch.")
                private_write(staging / name, data)
        result = verify_stores(staging, case_keys)
        # Invalidate any old browser sessions before a restored instance is used.
        with closing(open_existing(staging / "identity.db")) as connection:
            connection.execute(
                "UPDATE users SET security_version = security_version + 1"
            )
            connection.commit()
        staging.rename(destination)
    return result


def rotate_case_store(database, old_keys, new_key):
    """All fields rotate in one transaction; the key file is never replaced here."""
    old = make_cipher(old_keys)
    new = Fernet(new_key)
    rotation = make_cipher(
        [
            new_key.decode("ascii") if isinstance(new_key, bytes) else new_key,
            *key_values(old_keys),
        ]
    )
    count = 0
    with closing(open_existing(database)) as connection:
        try:
            connection.execute("BEGIN IMMEDIATE")
            # Read bounded records through a cursor; no plaintext is logged or stored.
            for table, column, record_id, field, token in encrypted_rows(connection):
                decrypt_envelope(old, record_id, field, token)
                replacement = rotation.rotate(token.encode()).decode()
                decrypt_envelope(new, record_id, field, replacement)
                connection.execute(
                    f"UPDATE {table} SET {column}=? WHERE id=?",  # nosec B608
                    (replacement, record_id),
                )  # Identifiers are module-owned constants; data values remain bound.
                count += 1
            connection.commit()
        except Exception:
            connection.rollback()
            raise
    return {"rotated_fields": count}
