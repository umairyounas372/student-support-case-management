"""Encrypted audit checkpoints detect later changes against a retained copy.

This is evidence relative to an externally retained checkpoint, not an immutable
live database. Protect its key/copy separately from the application host.
"""

import json
import sqlite3
from contextlib import ExitStack, closing
from datetime import datetime, timezone
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from .recovery import MAX_ARCHIVE_BYTES, STORES, open_existing, private_write

TABLES = {
    "identity.db": ("identity_audit_events",),
    "cases.db": ("case_audit_events", "case_audit_details"),
}


def snapshot(directory):
    result = {}
    with ExitStack() as stack:
        connections = {}
        for store in STORES:
            connection = stack.enter_context(
                closing(open_existing(Path(directory) / store))
            )
            connection.execute("BEGIN IMMEDIATE")
            connection.row_factory = sqlite3.Row
            connections[store] = connection
        for store, tables in TABLES.items():
            for table in tables:
                key = "event_id" if table == "case_audit_details" else "id"
                rows = connections[store].execute(
                    f"SELECT * FROM {table} ORDER BY {key}"  # nosec B608
                )  # Identifiers above are selected from module-owned constants.
                result[table] = {row[key]: dict(row) for row in rows}
        for connection in connections.values():
            connection.rollback()
    return result


def export_checkpoint(directory, output, audit_key):
    output = Path(output).resolve()
    if output.is_relative_to(Path(directory).resolve()):
        raise ValueError("Keep audit checkpoints outside the live instance directory.")
    protector = Fernet(audit_key)
    data = {
        "format": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "tables": snapshot(directory),
    }
    plaintext = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    if len(plaintext) > MAX_ARCHIVE_BYTES:
        raise ValueError("Checkpoint exceeds the prototype size limit.")
    private_write(output, protector.encrypt(plaintext))
    return {name: len(rows) for name, rows in data["tables"].items()}


def verify_checkpoint(directory, checkpoint, audit_key):
    checkpoint = Path(checkpoint)
    if checkpoint.stat().st_size > 2 * MAX_ARCHIVE_BYTES:
        raise ValueError("Checkpoint exceeds the prototype size limit.")
    try:
        reference = json.loads(Fernet(audit_key).decrypt(checkpoint.read_bytes()))
    except (InvalidToken, ValueError) as error:
        raise ValueError("Audit checkpoint authentication failed.") from error
    if reference.get("format") != 1 or set(reference.get("tables", {})) != set(
        sum(TABLES.values(), ())
    ):
        raise ValueError("Invalid audit checkpoint format.")
    current = snapshot(directory)
    count = 0
    for table, rows in reference["tables"].items():
        for row_id, recorded in rows.items():
            if current[table].get(row_id) != recorded:
                raise ValueError("Recorded audit history was modified or removed.")
            count += 1
    return {
        "verified_checkpoint_rows": count,
        "new_rows": sum(map(len, current.values())) - count,
    }
