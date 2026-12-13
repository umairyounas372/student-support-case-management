"""Synthetic-only recovery/rotation exercises, including fail-closed paths."""

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from cryptography.fernet import Fernet, InvalidToken

from app.extensions import db
from app.models import SupportCase
from app.security.encryption import ProtectedDataError, decrypt_envelope, make_cipher
from app.security.recovery import (
    create_backup,
    restore_backup,
    rotate_case_store,
    verify_stores,
)
from conftest import post, sign_in


def source_data(app, client):
    sign_in(client, "student")
    case = post(
        client,
        "/api/cases",
        {"category": "Academic", "description": "Synthetic recovery record"},
    ).json["case"]
    post(
        client,
        f'/api/cases/{case["id"]}/messages',
        {"version": case["version"], "body": "Synthetic reply"},
    )
    with app.app_context():
        root = Path(db.engine.url.database).parent
        keys = app.config["CASE_ENCRYPTION_KEY"]
        db.session.remove()
        for engine in db.engines.values():
            engine.dispose()
    return root, keys, case


def test_authenticated_matched_backup_restore_revokes_sessions(
    app, client, tmp_path, tmp_path_factory
):
    source, keys, case = source_data(app, client)
    backup_key = Fernet.generate_key()
    archive_root = tmp_path_factory.mktemp("archives")
    output = archive_root / "matched.backup"
    restored = archive_root / "restored"
    before = client.get("/api/auth/me").json["user"]
    with closing(sqlite3.connect(source / "identity.db")) as connection, connection:
        old_version = connection.execute(
            "SELECT security_version FROM users WHERE id=?", (before["id"],)
        ).fetchone()[0]
    result = create_backup(source, output, backup_key, keys)
    assert result["verified_encrypted_fields"] == 2
    assert b"Synthetic recovery record" not in output.read_bytes()
    assert restore_backup(output, restored, backup_key, keys) == result
    assert verify_stores(restored, keys) == result
    assert not (restored / ".case-key").exists()
    with closing(sqlite3.connect(restored / "identity.db")) as connection, connection:
        assert (
            connection.execute(
                "SELECT security_version FROM users WHERE id=?", (before["id"],)
            ).fetchone()[0]
            == old_version + 1
        )
    with closing(sqlite3.connect(restored / "cases.db")) as connection, connection:
        token = connection.execute(
            "SELECT description_ciphertext FROM support_cases WHERE id=?", (case["id"],)
        ).fetchone()[0]
    assert (
        decrypt_envelope(make_cipher(keys), case["id"], "description", token)
        == "Synthetic recovery record"
    )


def test_restore_wrong_keys_tampering_and_overwrite_fail(
    app, client, tmp_path, tmp_path_factory
):
    source, keys, _ = source_data(app, client)
    backup_key = Fernet.generate_key()
    output = tmp_path_factory.mktemp("archives") / "backup.bin"
    create_backup(source, output, backup_key, keys)
    with pytest.raises(ValueError, match="new backup path"):
        create_backup(source, output, backup_key, keys)
    for wrong_backup_key, wrong_case_keys in (
        (Fernet.generate_key(), keys),
        (backup_key, Fernet.generate_key()),
    ):
        with pytest.raises((ValueError, ProtectedDataError)):
            restore_backup(
                output, tmp_path / "invalid", wrong_backup_key, wrong_case_keys
            )
        assert not (tmp_path / "invalid").exists()
    with pytest.raises(ValueError, match="new destination"):
        restore_backup(output, source, backup_key, keys)
    data = bytearray(output.read_bytes())
    data[len(data) // 2] ^= 1
    output.write_bytes(data)
    with pytest.raises(ValueError, match="authentication failed"):
        restore_backup(output, tmp_path / "tampered", backup_key, keys)
    assert not (tmp_path / "tampered").exists()


def test_rotation_new_key_decrypts_and_failure_rolls_back(app, client, tmp_path):
    source, old_key, case = source_data(app, client)
    new_key = Fernet.generate_key()
    database = source / "cases.db"
    assert rotate_case_store(database, old_key, new_key)["rotated_fields"] == 2
    assert verify_stores(source, new_key)["verified_encrypted_fields"] == 2
    with closing(sqlite3.connect(database)) as connection, connection:
        token = connection.execute(
            "SELECT description_ciphertext FROM support_cases WHERE id=?", (case["id"],)
        ).fetchone()[0]
        connection.execute("UPDATE case_messages SET body_ciphertext='tampered'")
    with pytest.raises(InvalidToken):
        Fernet(old_key).decrypt(token.encode())
    assert (
        decrypt_envelope(make_cipher(new_key), case["id"], "description", token)
        == "Synthetic recovery record"
    )
    with pytest.raises(ProtectedDataError):
        rotate_case_store(database, new_key, Fernet.generate_key())
    with closing(sqlite3.connect(database)) as connection, connection:
        assert (
            connection.execute(
                "SELECT description_ciphertext FROM support_cases WHERE id=?",
                (case["id"],),
            ).fetchone()[0]
            == token
        )


def test_missing_store_and_dangling_reference_fail(app, client, tmp_path):
    source, keys, _ = source_data(app, client)
    with closing(sqlite3.connect(source / "cases.db")) as connection, connection:
        connection.execute("UPDATE support_cases SET student_id='missing-account'")
    with pytest.raises(ValueError, match="Cross-store"):
        verify_stores(source, keys)
    with pytest.raises(FileNotFoundError):
        verify_stores(tmp_path / "missing", keys)
