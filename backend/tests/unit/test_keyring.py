import pytest
from cryptography.fernet import Fernet
from flask import Flask

from app.security.encryption import configure_encryption, encrypt_text, decrypt_text


def test_keyring_reads_old_and_encrypts_with_primary():
    old, new = Fernet.generate_key(), Fernet.generate_key()
    app = Flask("keyring")
    app.config.update(CASE_ENCRYPTION_KEYS=new.decode() + "," + old.decode())
    configure_encryption(app)
    with app.app_context():
        current = encrypt_text("one", "description", "Synthetic")
        assert b"Synthetic" in Fernet(new).decrypt(current.encode())
        legacy = (
            Fernet(old)
            .encrypt(b'{"record":"one","field":"description","text":"Legacy"}')
            .decode()
        )
        assert decrypt_text("one", "description", legacy) == "Legacy"


def test_keyring_rejects_ambiguous_and_duplicate_keys():
    app = Flask("invalid-keyring")
    key = Fernet.generate_key().decode()
    app.config.update(CASE_ENCRYPTION_KEY=key, CASE_ENCRYPTION_KEYS=key)
    with pytest.raises(RuntimeError, match="not both"):
        configure_encryption(app)
    app.config["CASE_ENCRYPTION_KEY"] = None
    app.config["CASE_ENCRYPTION_KEYS"] = key + "," + key
    with pytest.raises(RuntimeError, match="Invalid"):
        configure_encryption(app)
