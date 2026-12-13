import sqlite3
from contextlib import closing

import pytest
from cryptography.fernet import Fernet

from app.extensions import db
from app.security.audit_integrity import export_checkpoint, verify_checkpoint
from conftest import sign_in


def store_root(app):
    from pathlib import Path

    with app.app_context():
        db.session.remove()
        return Path(db.engine.url.database).parent


def test_checkpoint_authenticates_history_allows_new_events(
    app, client, tmp_path_factory
):
    sign_in(client, "admin")
    root = store_root(app)
    key = Fernet.generate_key()
    checkpoint = tmp_path_factory.mktemp("audit") / "audit.checkpoint"
    counts = export_checkpoint(root, checkpoint, key)
    assert counts["identity_audit_events"] > 0
    assert b"login" not in checkpoint.read_bytes()
    another = app.test_client()
    sign_in(another, "staff")
    result = verify_checkpoint(root, checkpoint, key)
    assert result["new_rows"] == 1
    with closing(sqlite3.connect(root / "identity.db")) as connection, connection:
        connection.execute("UPDATE identity_audit_events SET action='tampered'")
    with pytest.raises(ValueError, match="modified or removed"):
        verify_checkpoint(root, checkpoint, key)


def test_checkpoint_detects_deletion_wrong_key_and_file_tamper(
    app, client, tmp_path_factory
):
    sign_in(client, "admin")
    root = store_root(app)
    key = Fernet.generate_key()
    checkpoint = tmp_path_factory.mktemp("audit") / "audit.checkpoint"
    export_checkpoint(root, checkpoint, key)
    with pytest.raises(ValueError, match="authentication"):
        verify_checkpoint(root, checkpoint, Fernet.generate_key())
    with closing(sqlite3.connect(root / "identity.db")) as connection, connection:
        connection.execute("DELETE FROM identity_audit_events")
    with pytest.raises(ValueError, match="modified or removed"):
        verify_checkpoint(root, checkpoint, key)
    data = bytearray(checkpoint.read_bytes())
    data[len(data) // 2] ^= 1
    checkpoint.write_bytes(data)
    with pytest.raises(ValueError, match="authentication"):
        verify_checkpoint(root, checkpoint, key)
