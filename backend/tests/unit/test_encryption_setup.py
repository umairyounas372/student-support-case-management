"""Key persistence and recovery guards use a disposable local instance directory."""

import sqlite3
from contextlib import closing

import pytest
from flask import Flask

from app.security.encryption import configure_encryption


def test_development_key_persists_and_missing_key_cannot_replace_existing_data(
    tmp_path,
):
    app = Flask("encryption-test", instance_path=str(tmp_path))
    app.config.update(
        PRODUCTION=False, SQLALCHEMY_BINDS={"cases": "sqlite:///cases.db"}
    )
    configure_encryption(app)
    key = (tmp_path / ".case-key").read_bytes()
    configure_encryption(app)
    assert (tmp_path / ".case-key").read_bytes() == key
    with closing(sqlite3.connect(tmp_path / "cases.db")) as connection, connection:
        connection.execute("CREATE TABLE support_cases (id TEXT PRIMARY KEY)")
        connection.execute("INSERT INTO support_cases VALUES ('synthetic-record')")
    (tmp_path / ".case-key").unlink()
    with pytest.raises(RuntimeError, match="restore the original key"):
        configure_encryption(app)
    assert not (tmp_path / ".case-key").exists()


def test_legacy_empty_store_can_receive_first_key(tmp_path):
    app = Flask("encryption-test", instance_path=str(tmp_path))
    app.config.update(
        PRODUCTION=False, SQLALCHEMY_BINDS={"cases": "sqlite:///cases.db"}
    )
    with closing(sqlite3.connect(tmp_path / "cases.db")) as connection, connection:
        connection.execute("CREATE TABLE legacy_empty (id TEXT)")
    configure_encryption(app)
    assert (tmp_path / ".case-key").exists()


def test_production_requires_explicit_encryption_key(tmp_path):
    app = Flask("encryption-test", instance_path=str(tmp_path))
    app.config["PRODUCTION"] = True
    with pytest.raises(RuntimeError, match="CASE_ENCRYPTION_KEY"):
        configure_encryption(app)
