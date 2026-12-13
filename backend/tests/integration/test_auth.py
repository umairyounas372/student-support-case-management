"""Exercise identity boundaries using real hashed passwords and CSRF tokens."""

import time

import pytest

from app.config import ProductionConfig
from app import create_app
from app.extensions import db
from app.models import IdentityAuditEvent, User
from conftest import PASSWORD, post, sign_in


def test_anonymous_access_and_csrf(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/admin/access").status_code == 401
    assert (
        client.post(
            "/api/auth/login", json={"login": "student", "password": PASSWORD}
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/auth/login", json={}, headers={"X-CSRFToken": "forged"}
        ).status_code
        == 400
    )


@pytest.mark.parametrize("role", ["student", "staff", "admin"])
def test_login_profile_and_role_boundary(client, role):
    response = sign_in(client, role)
    assert response.status_code == 200
    assert response.json["user"]["role"] == role
    assert "password_hash" not in response.json["user"]
    assert client.get("/api/auth/me").json["user"]["role"] == role
    assert client.get("/api/admin/access").status_code == (
        200 if role == "admin" else 403
    )


def test_generic_failure_for_wrong_unknown_inactive(client, app):
    wrong = sign_in(client, password="incorrect password").json
    unknown = sign_in(client, role="unknown").json
    with app.app_context():
        user = db.session.scalar(db.select(User).where(User.login == "student"))
        user.is_active = False
        db.session.commit()
    assert sign_in(client).json == wrong == unknown


@pytest.mark.parametrize("extra", [{"role": "admin"}, {"owner_id": "someone-else"}])
def test_login_rejects_unexpected_fields(client, extra):
    assert (
        post(
            client,
            "/api/auth/login",
            {"login": "student", "password": PASSWORD, **extra},
        ).status_code
        == 400
    )


def test_logout_rejects_cookie_replay(client, app):
    sign_in(client)
    cookie = client.get_cookie("session").value
    assert post(client, "/api/auth/logout").status_code == 200
    replay = app.test_client()
    replay.set_cookie("session", cookie)
    assert replay.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me").status_code == 401


@pytest.mark.parametrize("change", ["deactivate", "version", "role"])
def test_existing_session_observes_identity_changes(client, app, change):
    sign_in(client, "admin")
    with app.app_context():
        user = db.session.scalar(db.select(User).where(User.login == "admin"))
        if change == "deactivate":
            user.is_active = False
        elif change == "version":
            user.security_version += 1
        else:
            user.role = "staff"
        db.session.commit()
    assert client.get("/api/admin/access").status_code == (
        403 if change == "role" else 401
    )


@pytest.mark.parametrize("field,age", [("last_seen", 1801), ("started_at", 28801)])
def test_expiry(client, field, age):
    sign_in(client)
    with client.session_transaction() as session:
        session[field] = time.time() - age
    assert client.get("/api/auth/me").status_code == 401


def test_csrf_rotates_after_login_and_is_required_for_logout(client):
    old = client.get("/api/auth/csrf").json["csrf_token"]
    sign_in(client)
    assert (
        client.post("/api/auth/logout", headers={"X-CSRFToken": old}).status_code == 400
    )
    assert client.get("/api/auth/me").status_code == 200


def test_temporary_password_gate_and_change(client, app):
    with app.app_context():
        user = db.session.scalar(db.select(User).where(User.login == "admin"))
        user.must_change_password = True
        db.session.commit()
    assert sign_in(client, "admin").json["user"]["must_change_password"] is True
    assert client.get("/api/admin/access").status_code == 403
    response = post(
        client,
        "/api/auth/change-password",
        {
            "current_password": PASSWORD,
            "new_password": "a different long passphrase",
        },
    )
    assert response.status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    assert sign_in(client, "admin", "a different long passphrase").status_code == 200
    assert client.get("/api/admin/access").status_code == 200


def test_password_storage_and_audit_do_not_expose_secrets(client, app):
    sign_in(client)
    with app.app_context():
        user = db.session.scalar(db.select(User).where(User.login == "student"))
        assert user.password_hash.startswith("scrypt:")
        assert PASSWORD not in user.password_hash
        events = db.session.scalars(db.select(IdentityAuditEvent)).all()
        assert [event.action for event in events] == ["login"]
        assert PASSWORD not in repr([event.__dict__ for event in events])


@pytest.mark.parametrize("app", [{"RATELIMIT_ENABLED": True}], indirect=True)
def test_throttling_blocks_sixth_failed_account_attempt(app):
    client = app.test_client()
    for _ in range(5):
        assert (
            sign_in(client, role="rate-limit-user", password="wrong").status_code == 401
        )
    assert sign_in(client, role="rate-limit-user", password="wrong").status_code == 429


def test_cookie_and_response_headers(client):
    response = sign_in(client)
    cookies = response.headers.getlist("Set-Cookie")
    assert any("HttpOnly" in value and "SameSite=Lax" in value for value in cookies)
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_production_rejects_missing_secret():
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app(ProductionConfig, {"SECRET_KEY": None})


def test_cli_validates_and_provisions_account(app):
    runner = app.test_cli_runner()
    result = runner.invoke(
        args=[
            "create-user",
            "--login",
            "new.staff",
            "--name",
            "New Staff",
            "--role",
            "staff",
        ],
        input=f"{PASSWORD}\n{PASSWORD}\n",
    )
    assert result.exit_code == 0, result.output
    assert "Created staff account" in result.output
    assert PASSWORD not in result.output
    assert sign_in(app.test_client(), "new.staff").status_code == 200
