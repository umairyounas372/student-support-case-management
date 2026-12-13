"""Isolated databases and real CSRF validation for authentication integration tests."""

import pytest
from cryptography.fernet import Fernet

from app import create_app
from app.extensions import db
from app.models import User

PASSWORD = "a unique testing passphrase"


@pytest.fixture
def app(tmp_path, request):
    config = {
        "TESTING": True,
        "SECRET_KEY": "test-only-key-not-for-deployment",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'identity.db').as_posix()}",
        "SQLALCHEMY_BINDS": {
            "cases": f"sqlite:///{(tmp_path / 'cases.db').as_posix()}"
        },
        "RATELIMIT_ENABLED": False,
        "CASE_ENCRYPTION_KEY": Fernet.generate_key(),
    }
    config.update(getattr(request, "param", {}))
    app = create_app(overrides=config)
    with app.app_context():
        db.create_all()
        for role in ("student", "staff", "admin"):
            user = User(
                login=role,
                full_name=f"Test {role}",
                role=role,
                student_number="S001" if role == "student" else None,
                course="Computing" if role == "student" else None,
            )
            user.set_password(PASSWORD)
            db.session.add(user)
        db.session.commit()
    yield app
    with app.app_context():
        db.session.remove()
        for engine in db.engines.values():
            engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


def post(client, path, body=None):
    token = client.get("/api/auth/csrf").json["csrf_token"]
    return client.post(path, json=body, headers={"X-CSRFToken": token})


def sign_in(client, role="student", password=PASSWORD):
    return post(client, "/api/auth/login", {"login": role, "password": password})
