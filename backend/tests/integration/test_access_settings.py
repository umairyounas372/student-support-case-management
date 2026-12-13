"""Check access profiles cannot bypass base scopes and session revocation."""

import pytest

from app.extensions import db
from app.models import AccessRole, User, UserAccess, IdentityAuditEvent
from conftest import post, sign_in


def create_role(client, allowed=None):
    return post(
        client,
        "/api/admin/settings/roles",
        {
            "id": None,
            "version": None,
            "name": "Read-only adviser",
            "base_role": "staff",
            "permissions": ["cases.read"] if allowed is None else allowed,
        },
    )


@pytest.mark.parametrize("role", ["student", "staff"])
def test_settings_cannot_be_managed_by_non_admin(client, role):
    sign_in(client, role)
    assert client.get("/api/admin/settings").status_code == 403
    assert create_role(client).status_code == 403


def test_role_assignment_revokes_session_and_backend_rejects_forbidden_action(
    app, client
):
    staff = app.test_client()
    sign_in(staff, "staff")
    sign_in(client, "admin")
    role = create_role(client).json["role"]
    user = next(
        item
        for item in client.get("/api/admin/settings").json["users"]
        if item["role"] == "staff"
    )
    assert (
        post(
            client,
            f'/api/admin/settings/users/{user["id"]}',
            {
                "version": user["version"],
                "role_id": role["id"],
                "permissions": None,
            },
        ).status_code
        == 200
    )
    assert staff.get("/api/auth/me").status_code == 401
    profile = sign_in(staff, "staff").json["user"]
    assert profile["role_name"] == "Read-only adviser"
    assert profile["permissions"] == ["cases.read"]
    assert staff.get("/api/cases").status_code == 200
    assert (
        post(
            staff, "/api/cases/missing/status", {"version": 1, "status": "Closed"}
        ).status_code
        == 403
    )
    assert staff.get("/api/cases/missing/notes").status_code == 403
    assert staff.get("/api/admin/users").status_code == 403
    with app.app_context():
        assert db.session.scalar(
            db.select(IdentityAuditEvent).where(
                IdentityAuditEvent.action == "user_access_updated"
            )
        )


def test_invalid_permissions_csrf_and_admin_lockout_are_rejected(app, client):
    sign_in(client, "admin")
    assert client.post("/api/admin/settings/roles", json={}).status_code == 400
    assert create_role(client, ["accounts.manage"]).status_code == 400
    assert create_role(client, ["notes.write"]).status_code == 400
    assert create_role(client, ["cases.read", "notes.write"]).status_code == 400
    admin = next(
        item
        for item in client.get("/api/admin/settings").json["users"]
        if item["role"] == "admin"
    )
    assert (
        post(
            client,
            f'/api/admin/settings/users/{admin["id"]}',
            {
                "version": admin["version"],
                "role_id": None,
                "permissions": [],
            },
        ).status_code
        == 409
    )
    with app.app_context():
        assert (
            db.session.scalar(db.select(db.func.count()).select_from(AccessRole)) == 0
        )


def test_user_override_empty_access_and_role_updates(app, client):
    sign_in(client, "admin")
    role = create_role(client).json["role"]
    staff = next(
        item
        for item in client.get("/api/admin/settings").json["users"]
        if item["role"] == "staff"
    )
    body = {"version": staff["version"], "role_id": role["id"], "permissions": []}
    assert (
        post(client, f'/api/admin/settings/users/{staff["id"]}', body).status_code
        == 200
    )
    assert (
        post(client, f'/api/admin/settings/users/{staff["id"]}', body).status_code
        == 409
    )
    other = app.test_client()
    assert sign_in(other, "staff").json["user"]["permissions"] == []
    assert other.get("/api/cases").status_code == 403
    assert post(other, "/api/auth/logout").status_code == 200
    sign_in(other, "staff")
    update = {
        **role,
        "name": "Case reader",
        "permissions": ["cases.read", "messages.write"],
    }
    assert post(client, "/api/admin/settings/roles", update).status_code == 200
    assert other.get("/api/auth/me").status_code == 401
    assert post(client, "/api/admin/settings/roles", update).status_code == 409
    with app.app_context():
        user = db.session.scalar(db.select(User).where(User.login == "staff"))
        assert db.session.get(UserAccess, user.id).permissions == []


def test_profile_fields_and_scope_mismatch_fail_closed(app, client):
    sign_in(client, "admin")
    role = create_role(client).json["role"]
    student = next(
        item
        for item in client.get("/api/admin/settings").json["users"]
        if item["role"] == "student"
    )
    assert student["student_number"] == "S001"
    assert (
        post(
            client,
            f'/api/admin/settings/users/{student["id"]}',
            {
                "version": student["version"],
                "role_id": role["id"],
                "permissions": None,
            },
        ).status_code
        == 400
    )
    with app.app_context():
        db.session.add(UserAccess(user_id=student["id"], role_id=role["id"]))
        db.session.commit()
    browser = app.test_client()
    assert sign_in(browser, "student").json["user"]["permissions"] == []
    assert browser.get("/api/cases").status_code == 403
