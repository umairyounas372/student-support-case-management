"""Authenticated encryption with record/field context to reject ciphertext swaps."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from flask import current_app
from sqlalchemy.engine import make_url


class ProtectedDataError(Exception):
    """Never return decryption internals or ciphertext in API errors."""


def configure_encryption(app):
    ring = app.config.get("CASE_ENCRYPTION_KEYS")
    key = app.config.get("CASE_ENCRYPTION_KEY")
    if ring and key:
        raise RuntimeError(
            "Configure CASE_ENCRYPTION_KEYS or CASE_ENCRYPTION_KEY, not both."
        )
    if ring:
        try:
            app.extensions["case_cipher"] = make_cipher(ring)
        except (ValueError, TypeError) as error:
            raise RuntimeError("Invalid CASE_ENCRYPTION_KEYS configuration.") from error
        return
    if not key:
        if app.config["PRODUCTION"]:
            raise RuntimeError("Production requires CASE_ENCRYPTION_KEY.")
        path = Path(app.instance_path) / ".case-key"
        if not path.exists():
            database = Path(make_url(app.config["SQLALCHEMY_BINDS"]["cases"]).database)
            if not database.is_absolute():
                database = Path(app.instance_path) / database
            if database.exists():
                # The authentication milestone may have created an empty case store.
                # Never replace a lost key once encrypted case records exist.
                with closing(
                    sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)
                ) as connection:
                    table = connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' AND name='support_cases'"
                    ).fetchone()
                    populated = (
                        table
                        and connection.execute(
                            "SELECT 1 FROM support_cases LIMIT 1"
                        ).fetchone()
                    )
                if populated:
                    raise RuntimeError(
                        "Case key missing for an existing database; restore the original key."
                    )
            try:
                with path.open("xb") as handle:
                    handle.write(Fernet.generate_key())
            except FileExistsError:
                pass
        key = path.read_bytes().strip()
    try:
        app.extensions["case_cipher"] = make_cipher(key)
    except (ValueError, TypeError) as error:
        raise RuntimeError("Invalid CASE_ENCRYPTION_KEY configuration.") from error


def encrypt_text(record_id, field, text):
    envelope = json.dumps(
        {"record": record_id, "field": field, "text": text}, ensure_ascii=False
    )
    return current_app.extensions["case_cipher"].encrypt(envelope.encode()).decode()


def key_values(keys):
    if isinstance(keys, bytes):
        keys = keys.decode("ascii")
    if isinstance(keys, str):
        keys = keys.replace(",", " ").split()
    if not isinstance(keys, (list, tuple)) or not 1 <= len(keys) <= 10:
        raise ValueError("Supply between one and ten Fernet keys.")
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate encryption keys.")
    return keys


def make_cipher(keys):
    """First key encrypts; older keys are decryption-only until offline rotation."""
    return MultiFernet([Fernet(key) for key in key_values(keys)])


def decrypt_envelope(cipher, record_id, field, token):
    try:
        envelope = json.loads(cipher.decrypt(token.encode()))
        if (
            envelope["record"] != record_id
            or envelope["field"] != field
            or not isinstance(envelope["text"], str)
        ):
            raise ProtectedDataError()
        return envelope["text"]
    except (InvalidToken, KeyError, ValueError, TypeError, UnicodeError) as error:
        raise ProtectedDataError() from error


def decrypt_text(record_id, field, token):
    return decrypt_envelope(
        current_app.extensions["case_cipher"], record_id, field, token
    )
