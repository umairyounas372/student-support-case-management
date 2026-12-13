"""Case workflow, encryption and record-boundary regression tests."""

import pytest
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import CaseAuditEvent, CaseMessage, InternalNote, SupportCase, User
from app.modules.cases import services
from app.security.encryption import decrypt_text, encrypt_text
from conftest import PASSWORD, post, sign_in

DESCRIPTION = "Synthetic private support description"


def account_client(app, role):
    client = app.test_client()
    assert sign_in(client, role).status_code == 200
    return client


def new_case(client):
    result = post(
        client, "/api/cases", {"category": "Wellbeing", "description": DESCRIPTION}
    )
    assert result.status_code == 201, result.json
    return result.json["case"]


def staff_id(app, login="staff"):
    with app.app_context():
        return db.session.scalar(db.select(User).where(User.login == login)).id


def prepared(app):
    student = account_client(app, "student")
    admin = account_client(app, "admin")
    staff = account_client(app, "staff")
    case = new_case(student)
    result = post(
        admin,
        f"/api/cases/{case['id']}/assignment",
        {"staff_id": staff_id(app), "version": case["version"]},
    )
    assert result.status_code == 200, result.json
    return student, admin, staff, result.json["case"]


def test_student_creation_scope_and_encryption(app):
    student = account_client(app, "student")
    case = new_case(student)
    assert case["status"] == "New" and case["description"] == DESCRIPTION
    assert case["assigned_staff_id"] is None
    assert len(student.get("/api/cases").json["items"]) == 1
    with app.app_context():
        row = db.session.get(SupportCase, case["id"])
        assert DESCRIPTION not in row.description_ciphertext
        assert (
            decrypt_text(row.id, "description", row.description_ciphertext)
            == DESCRIPTION
        )
        assert db.session.scalar(db.select(CaseAuditEvent)).action == "case_created"
        assert db.engines["cases"].url.database != db.engine.url.database


def test_cross_student_and_unassigned_staff_cannot_read(app):
    student = account_client(app, "student")
    case = new_case(student)
    with app.app_context():
        outsider = User(
            login="other.student",
            full_name="Other Student",
            role="student",
            student_number="S002",
            course="Computing",
        )
        outsider.set_password(PASSWORD)
        db.session.add(outsider)
        db.session.commit()
    other = account_client(app, "other.student")
    staff = account_client(app, "staff")
    for client in (other, staff):
        assert client.get("/api/cases").json["items"] == []
        assert client.get(f"/api/cases/{case['id']}").status_code == 404
        assert client.get(f"/api/cases/{case['id']}/messages").status_code == 404
        assert (
            post(
                client,
                f"/api/cases/{case['id']}/messages",
                {"body": "unauthorised", "version": 1},
            ).status_code
            == 404
        )


def test_only_admin_assigns_active_staff_and_reassignment_revokes(app):
    student, admin, staff, case = prepared(app)
    path = f"/api/cases/{case['id']}/assignment"
    payload = {"staff_id": staff_id(app), "version": case["version"]}
    assert post(student, path, payload).status_code == 403
    assert post(staff, path, payload).status_code == 403
    assert (
        post(admin, path, {**payload, "staff_id": staff_id(app, "student")}).status_code
        == 400
    )
    with app.app_context():
        other = User(login="second.staff", full_name="Second Staff", role="staff")
        other.set_password(PASSWORD)
        db.session.add(other)
        db.session.commit()
        other_id = other.id
    assert post(admin, path, {**payload, "staff_id": other_id}).status_code == 200
    assert staff.get(f"/api/cases/{case['id']}").status_code == 404
    assert (
        account_client(app, "second.staff").get(f"/api/cases/{case['id']}").status_code
        == 200
    )


def test_status_messages_private_notes_and_closure(app):
    student, admin, staff, case = prepared(app)
    root = f"/api/cases/{case['id']}"
    assert (
        post(
            student,
            root + "/status",
            {"status": "In Progress", "version": case["version"]},
        ).status_code
        == 403
    )
    case = post(
        staff, root + "/status", {"status": "In Progress", "version": case["version"]}
    ).json["case"]
    case = post(
        staff,
        root + "/notes",
        {"body": "Sensitive internal note", "version": case["version"]},
    ).json["case"]
    assert student.get(root + "/notes").status_code == 403
    assert (
        post(
            student, root + "/notes", {"body": "attempt", "version": case["version"]}
        ).status_code
        == 403
    )
    assert "Sensitive internal note" not in student.get(root).get_data(as_text=True)
    assert "Sensitive internal note" not in student.get("/api/cases").get_data(
        as_text=True
    )
    assert student.get(root + "/messages").json["items"] == []
    case = post(
        staff,
        root + "/status",
        {"status": "Awaiting Student", "version": case["version"]},
    ).json["case"]
    case = post(
        student,
        root + "/messages",
        {"body": "A synthetic reply", "version": case["version"]},
    ).json["case"]
    assert case["status"] == "In Progress"
    assert staff.get(root + "/messages").json["items"][0]["body"] == "A synthetic reply"
    case = post(
        staff, root + "/status", {"status": "Closed", "version": case["version"]}
    ).json["case"]
    assert (
        post(
            student, root + "/messages", {"body": "late", "version": case["version"]}
        ).status_code
        == 409
    )
    assert (
        post(
            staff, root + "/notes", {"body": "late", "version": case["version"]}
        ).status_code
        == 409
    )
    assert (
        post(
            admin,
            root + "/status",
            {"status": "In Progress", "version": case["version"]},
        ).status_code
        == 200
    )
    with app.app_context():
        note = db.session.scalar(db.select(InternalNote))
        message = db.session.scalar(db.select(CaseMessage))
        assert "Sensitive internal note" not in note.body_ciphertext
        assert "A synthetic reply" not in message.body_ciphertext
        assert all(
            DESCRIPTION not in repr(row.__dict__)
            for row in db.session.scalars(db.select(CaseAuditEvent))
        )


def test_invalid_transition_and_unassigned_start(app):
    student, admin = account_client(app, "student"), account_client(app, "admin")
    case = new_case(student)
    root = f"/api/cases/{case['id']}/status"
    for target in ("Closed", "Invented", "In Progress"):
        assert post(admin, root, {"status": target, "version": 1}).status_code == 400


def test_stale_update_does_not_overwrite_or_append(app):
    student, _, staff, case = prepared(app)
    root = f"/api/cases/{case['id']}"
    version = case["version"]
    assert (
        post(
            staff, root + "/messages", {"body": "first", "version": version}
        ).status_code
        == 201
    )
    assert (
        post(
            student, root + "/messages", {"body": "stale", "version": version}
        ).status_code
        == 409
    )
    assert [row["body"] for row in student.get(root + "/messages").json["items"]] == [
        "first"
    ]


def test_audit_failure_rolls_back_case_update(app, monkeypatch):
    _, _, staff, case = prepared(app)

    def fail_event(*args):
        raise SQLAlchemyError("synthetic failure")

    monkeypatch.setattr(services, "event", fail_event)
    root = f"/api/cases/{case['id']}"
    assert (
        post(
            staff,
            root + "/status",
            {"status": "In Progress", "version": case["version"]},
        ).status_code
        == 503
    )
    unchanged = staff.get(root).json["case"]
    assert unchanged["version"] == case["version"] and unchanged["status"] == "New"


def test_ciphertext_tampering_and_swapping_fail_safely(app):
    student = account_client(app, "student")
    first, second = new_case(student), new_case(student)
    with app.app_context():
        row = db.session.get(SupportCase, first["id"])
        copied = row.description_ciphertext
        row.description_ciphertext = "not ciphertext"
        db.session.commit()
    response = student.get(f"/api/cases/{first['id']}")
    assert response.status_code == 503 and "ciphertext" not in response.get_data(
        as_text=True
    )
    with app.app_context():
        row = db.session.get(SupportCase, second["id"])
        row.description_ciphertext = copied
        db.session.commit()
    assert student.get(f"/api/cases/{second['id']}").status_code == 503


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {"category": "Other", "description": ""},
        {"category": "Invented", "description": "test"},
        {"category": "Other", "description": "x" * 5001},
        {"category": "Other", "description": "test", "student_id": "someone-else"},
    ],
)
def test_creation_input_allowlists(app, payload):
    student = account_client(app, "student")
    assert post(student, "/api/cases", payload).status_code == 400
    assert student.get("/api/cases").json["items"] == []


def test_archive_read_only_and_filters(app):
    student, admin, staff, case = prepared(app)
    from app.models.user import utcnow

    with app.app_context():
        row = db.session.get(SupportCase, case["id"])
        row.status = "Closed"
        row.archived_at = utcnow()
        db.session.commit()
    assert student.get("/api/cases").json["items"] == []
    assert len(student.get("/api/cases?archived=true").json["items"]) == 1
    assert (
        post(
            admin,
            f"/api/cases/{case['id']}/status",
            {"status": "In Progress", "version": case["version"]},
        ).status_code
        == 409
    )
    for query in (
        "page=0",
        "page=10001",
        "page=abc",
        "status=invalid",
        "archived=invalid",
    ):
        assert staff.get("/api/cases?" + query).status_code == 400


def test_lists_and_timelines_are_paginated_and_staff_directory_is_admin_only(app):
    student, admin, staff, case = prepared(app)
    root = f"/api/cases/{case['id']}"
    author = staff_id(app)
    with app.app_context():
        for index in range(26):
            item_id = f"test-message-{index}"
            db.session.add(
                CaseMessage(
                    id=item_id,
                    case_id=case["id"],
                    author_id=author,
                    body_ciphertext=encrypt_text(
                        item_id, f"message:{case['id']}", str(index)
                    ),
                )
            )
        db.session.commit()
    assert len(student.get(root + "/messages").json["items"]) == 25
    assert student.get(root + "/messages").json["has_more"] is True
    assert len(student.get(root + "/messages?page=2").json["items"]) == 1
    assert student.get("/api/cases/staff").status_code == 403
    assert staff.get("/api/cases/staff").status_code == 403
    assert len(admin.get("/api/cases/staff").json["items"]) == 1


def test_case_mutations_require_csrf_and_anonymous_requests_fail(app):
    student = account_client(app, "student")
    assert (
        student.post(
            "/api/cases", json={"category": "Other", "description": "test"}
        ).status_code
        == 400
    )
    assert app.test_client().get("/api/cases").status_code == 401


def test_message_relocation_to_another_case_fails_context_check(app):
    student = account_client(app, "student")
    first, second = new_case(student), new_case(student)
    assert (
        post(
            student,
            f"/api/cases/{first['id']}/messages",
            {"body": "context bound message", "version": 1},
        ).status_code
        == 201
    )
    with app.app_context():
        row = db.session.scalar(db.select(CaseMessage))
        row.case_id = second["id"]
        db.session.commit()
    assert student.get(f"/api/cases/{second['id']}/messages").status_code == 503


def test_staff_cannot_create_and_inactive_staff_cannot_be_assigned(app):
    student, admin, staff, case = prepared(app)
    assert (
        post(
            staff, "/api/cases", {"category": "Other", "description": "test"}
        ).status_code
        == 403
    )
    assigned_id = staff_id(app)
    with app.app_context():
        user = db.session.get(User, assigned_id)
        user.is_active = False
        db.session.commit()
    assert (
        post(
            admin,
            f"/api/cases/{case['id']}/assignment",
            {"staff_id": assigned_id, "version": case["version"]},
        ).status_code
        == 400
    )
