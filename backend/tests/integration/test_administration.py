"""Administrative lifecycle, revocation, preservation and boundary tests."""

import pytest
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import (
    CaseAuditEvent,
    CaseMessage,
    IdentityAuditEvent,
    InternalNote,
    SupportCase,
    User,
)
from app.modules.cases import services as case_services
from conftest import PASSWORD, post, sign_in


def as_role(app, role):
    client = app.test_client()
    assert sign_in(client, role).status_code == 200
    return client


def find_user(admin, login):
    return next(
        user
        for user in admin.get("/api/admin/users").json["items"]
        if user["login"] == login
    )


def edit_body(user, **changes):
    result = {
        key: user[key]
        for key in (
            "version",
            "full_name",
            "role",
            "student_number",
            "course",
            "is_active",
        )
    }
    return {**result, **changes}


def create_body(login="new.student", role="student"):
    return {
        "login": login,
        "full_name": "Synthetic Account",
        "role": role,
        "student_number": "SNEW" if role == "student" else None,
        "course": "Computing" if role == "student" else None,
        "password": PASSWORD,
    }


def close_case(app):
    student, admin = as_role(app, "student"), as_role(app, "admin")
    case = post(
        student,
        "/api/cases",
        {"category": "Academic", "description": "Synthetic case for lifecycle"},
    ).json["case"]
    root = f"/api/cases/{case['id']}"
    staff = find_user(admin, "staff")
    case = post(
        admin,
        root + "/assignment",
        {"staff_id": staff["id"], "version": case["version"]},
    ).json["case"]
    case = post(
        admin, root + "/status", {"status": "In Progress", "version": case["version"]}
    ).json["case"]
    case = post(
        admin,
        root + "/messages",
        {"body": "Synthetic public message", "version": case["version"]},
    ).json["case"]
    case = post(
        admin,
        root + "/notes",
        {"body": "Synthetic private note", "version": case["version"]},
    ).json["case"]
    case = post(
        admin, root + "/status", {"status": "Closed", "version": case["version"]}
    ).json["case"]
    return student, admin, case, root


@pytest.mark.parametrize("role", ["student", "staff"])
def test_admin_reads_and_writes_reject_non_admin(app, role):
    client = as_role(app, role)
    for path in ("/api/admin/users", "/api/admin/audit"):
        assert client.get(path).status_code == 403
    assert post(client, "/api/admin/users", create_body()).status_code == 403
    for action in ("update", "reset-password", "delete"):
        assert (
            post(client, f"/api/admin/users/arbitrary/{action}", {}).status_code == 403
        )
    with app.app_context():
        assert db.session.scalar(
            db.select(IdentityAuditEvent).where(
                IdentityAuditEvent.action == "permission_denied"
            )
        )


def test_provisioned_account_requires_change_and_duplicate_is_safe(app):
    admin = as_role(app, "admin")
    response = post(admin, "/api/admin/users", create_body())
    assert response.status_code == 201, response.json
    assert response.json["user"]["must_change_password"] is True
    assert "password" not in response.json["user"]
    assert post(admin, "/api/admin/users", create_body()).status_code == 409
    client = as_role(app, "new.student")
    assert client.get("/api/cases").status_code == 403
    assert admin.get("/api/admin/users").status_code == 200


def test_update_revokes_session_and_stale_edit_rejected(app):
    admin, student = as_role(app, "admin"), as_role(app, "student")
    user = find_user(admin, "student")
    path = f"/api/admin/users/{user['id']}/update"
    response = post(admin, path, edit_body(user, full_name="Updated Student"))
    assert response.status_code == 200
    assert student.get("/api/auth/me").status_code == 401
    assert (
        post(admin, path, edit_body(user, full_name="Stale overwrite")).status_code
        == 409
    )
    assert find_user(admin, "student")["full_name"] == "Updated Student"


@pytest.mark.parametrize("change", [{"is_active": False}, {"role": "staff"}])
def test_last_admin_protected_without_partial_version_change(app, change):
    admin = as_role(app, "admin")
    user = find_user(admin, "admin")
    assert (
        post(
            admin, f"/api/admin/users/{user['id']}/update", edit_body(user, **change)
        ).status_code
        == 409
    )
    assert admin.get("/api/auth/me").status_code == 200
    assert find_user(admin, "admin")["version"] == user["version"]


def test_admin_self_update_reports_revocation(app):
    admin = as_role(app, "admin")
    user = find_user(admin, "admin")
    response = post(
        admin,
        f"/api/admin/users/{user['id']}/update",
        edit_body(user, full_name="New Admin Name"),
    )
    assert response.status_code == 200 and response.json["session_revoked"] is True
    assert admin.get("/api/auth/csrf").status_code == 200
    assert admin.get("/api/auth/me").status_code == 401


def test_reset_requires_admin_password_and_invalidates_existing_session(app):
    admin, student = as_role(app, "admin"), as_role(app, "student")
    user = find_user(admin, "student")
    path = f"/api/admin/users/{user['id']}/reset-password"
    body = {
        "version": user["version"],
        "password": "a replacement long passphrase",
        "admin_password": "wrong",
    }
    assert post(admin, path, body).status_code == 403
    assert post(admin, path, {**body, "admin_password": PASSWORD}).status_code == 200
    assert student.get("/api/auth/me").status_code == 401
    assert sign_in(app.test_client(), "student").status_code == 401
    new_client = app.test_client()
    response = sign_in(new_client, "student", "a replacement long passphrase")
    assert (
        response.status_code == 200
        and response.json["user"]["must_change_password"] is True
    )


def test_staff_open_case_blocks_deactivation_and_student_history_blocks_role_change(
    app,
):
    student, admin = as_role(app, "student"), as_role(app, "admin")
    case = post(
        student,
        "/api/cases",
        {"category": "Other", "description": "Synthetic open case"},
    ).json["case"]
    staff = find_user(admin, "staff")
    post(
        admin,
        f"/api/cases/{case['id']}/assignment",
        {"staff_id": staff["id"], "version": case["version"]},
    )
    assert (
        post(
            admin,
            f"/api/admin/users/{staff['id']}/update",
            edit_body(staff, is_active=False),
        ).status_code
        == 409
    )
    owner = find_user(admin, "student")
    assert (
        post(
            admin,
            f"/api/admin/users/{owner['id']}/update",
            edit_body(owner, role="staff"),
        ).status_code
        == 409
    )


def test_archive_restore_and_non_admin_boundary(app):
    student, admin, case, root = close_case(app)
    assert (
        post(student, root + "/archive", {"version": case["version"]}).status_code
        == 403
    )
    archived = post(admin, root + "/archive", {"version": case["version"]})
    assert archived.status_code == 200
    case = archived.json["case"]
    assert case["archived"] is True
    assert student.get("/api/cases").json["items"] == []
    assert len(student.get("/api/cases?archived=true").json["items"]) == 1
    assert (
        post(admin, root + "/archive", {"version": case["version"]}).status_code == 409
    )
    restored = post(admin, root + "/restore", {"version": case["version"]})
    assert restored.status_code == 200 and restored.json["case"]["status"] == "Closed"
    assert restored.json["case"]["archived"] is False
    assert len(student.get(root + "/messages").json["items"]) == 1


def test_open_case_cannot_archive(app):
    student, admin = as_role(app, "student"), as_role(app, "admin")
    case = post(
        student, "/api/cases", {"category": "Other", "description": "Synthetic"}
    ).json["case"]
    assert (
        post(
            admin, f"/api/cases/{case['id']}/archive", {"version": case["version"]}
        ).status_code
        == 409
    )


def test_case_delete_gates_confirmation_credentials_and_cascade(app):
    _, admin, case, root = close_case(app)
    case = post(admin, root + "/archive", {"version": case["version"]}).json["case"]
    body = {
        "version": case["version"],
        "confirmation": case["id"],
        "admin_password": PASSWORD,
    }
    assert post(admin, root + "/delete", body).status_code == 409
    app.config["PROTOTYPE_DATASET"] = "synthetic"
    assert (
        post(admin, root + "/delete", {**body, "confirmation": "incorrect"}).status_code
        == 400
    )
    assert (
        post(
            admin, root + "/delete", {**body, "admin_password": "incorrect"}
        ).status_code
        == 403
    )
    assert (
        post(
            admin, root + "/delete", {**body, "version": case["version"] - 1}
        ).status_code
        == 409
    )
    assert post(admin, root + "/delete", body).status_code == 200
    assert admin.get(root).status_code == 404
    with app.app_context():
        assert (
            db.session.scalar(db.select(db.func.count()).select_from(CaseMessage)) == 0
        )
        assert (
            db.session.scalar(db.select(db.func.count()).select_from(InternalNote)) == 0
        )
        assert db.session.scalar(
            db.select(CaseAuditEvent).where(CaseAuditEvent.action == "case_deleted")
        )


def test_user_delete_only_inactive_unreferenced_synthetic_and_preserves_audit(app):
    admin = as_role(app, "admin")
    user = post(admin, "/api/admin/users", create_body("spare.staff", "staff")).json[
        "user"
    ]
    body = {
        "version": user["version"],
        "confirmation": user["id"],
        "admin_password": PASSWORD,
    }
    app.config["PROTOTYPE_DATASET"] = "synthetic"
    path = f"/api/admin/users/{user['id']}"
    assert post(admin, path + "/delete", body).status_code == 409
    user = post(admin, path + "/update", edit_body(user, is_active=False)).json["user"]
    body["version"] = user["version"]
    assert post(admin, path + "/delete", body).status_code == 200
    with app.app_context():
        assert db.session.get(User, user["id"]) is None
        assert db.session.scalar(
            db.select(IdentityAuditEvent).where(
                IdentityAuditEvent.action == "account_deleted"
            )
        )


def test_referenced_inactive_user_is_retained(app):
    _, admin, _, _ = close_case(app)
    user = find_user(admin, "student")
    user = post(
        admin, f"/api/admin/users/{user['id']}/update", edit_body(user, is_active=False)
    ).json["user"]
    app.config["PROTOTYPE_DATASET"] = "synthetic"
    assert (
        post(
            admin,
            f"/api/admin/users/{user['id']}/delete",
            {
                "version": user["version"],
                "confirmation": user["id"],
                "admin_password": PASSWORD,
            },
        ).status_code
        == 409
    )


def test_production_cannot_enable_synthetic_deletion(app):
    admin = as_role(app, "admin")
    app.config.update(PROTOTYPE_DATASET="synthetic", PRODUCTION=True)
    assert admin.get("/api/admin/users").json["deletion_enabled"] is False


def test_audit_merge_filters_minimisation_and_read_only(app):
    _, admin, case, root = close_case(app)
    admin.get(root)
    result = admin.get("/api/admin/audit")
    assert result.status_code == 200
    rows = result.json["items"]
    assert {row["source"] for row in rows} == {"identity", "cases"}
    assert "Synthetic private note" not in result.get_data(as_text=True)
    assert PASSWORD not in result.get_data(as_text=True)
    assert all(
        set(row)
        == {"id", "source", "occurred_at", "actor_id", "target_id", "action", "outcome"}
        for row in rows
    )
    filtered = admin.get(
        "/api/admin/audit?source=cases&action=administrator_case_viewed"
    ).json["items"]
    assert filtered and all(
        row["action"] == "administrator_case_viewed" for row in filtered
    )
    for query in (
        "page=101",
        "source=unknown",
        "outcome=unknown",
        "action=%3Cscript%3E",
    ):
        assert admin.get("/api/admin/audit?" + query).status_code == 400
    assert post(admin, "/api/admin/audit", {}).status_code == 405


def test_archive_audit_failure_rolls_back(app, monkeypatch):
    _, admin, case, root = close_case(app)

    def fail_event(*args):
        raise SQLAlchemyError("synthetic audit failure")

    monkeypatch.setattr(case_services, "event", fail_event)
    assert (
        post(admin, root + "/archive", {"version": case["version"]}).status_code == 503
    )
    with app.app_context():
        row = db.session.get(SupportCase, case["id"])
        assert row.archived_at is None and row.version == case["version"]


@pytest.mark.parametrize(
    "change", [{"is_active": "false"}, {"role": "root"}, {"extra": "injection"}]
)
def test_account_update_input_rejection(app, change):
    admin = as_role(app, "admin")
    user = find_user(admin, "student")
    assert (
        post(
            admin, f"/api/admin/users/{user['id']}/update", edit_body(user, **change)
        ).status_code
        == 400
    )
