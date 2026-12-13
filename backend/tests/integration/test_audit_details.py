"""Audit context points to exact encrypted entries and records actual transitions."""

import pytest

from app.extensions import db
from app.models import CaseAuditDetail, CaseAuditEvent, SupportCase
from conftest import post, sign_in


def client_for(app, role):
    client = app.test_client()
    assert sign_in(client, role).status_code == 200
    return client


def event_ids(app, case_id, action):
    with app.app_context():
        return list(
            db.session.scalars(
                db.select(CaseAuditEvent.id)
                .where(
                    CaseAuditEvent.target_id_snapshot == case_id,
                    CaseAuditEvent.action == action,
                )
                .order_by(CaseAuditEvent.occurred_at, CaseAuditEvent.id)
            )
        )


def setup_case(app):
    student, admin = client_for(app, "student"), client_for(app, "admin")
    case = post(
        student,
        "/api/cases",
        {"category": "Other", "description": "Private synthetic request"},
    ).json["case"]
    staff_id = admin.get("/api/cases/staff").json["items"][0]["id"]
    root = f"/api/cases/{case['id']}"
    case = post(
        admin, root + "/assignment", {"staff_id": staff_id, "version": case["version"]}
    ).json["case"]
    case = post(
        admin, root + "/status", {"status": "In Progress", "version": case["version"]}
    ).json["case"]
    return student, admin, case, root


def test_exact_messages_and_private_notes_resolve_without_plaintext_audit_copies(app):
    student, admin, case, root = setup_case(app)
    case = post(
        student,
        root + "/messages",
        {"body": "The exact first message", "version": case["version"]},
    ).json["case"]
    case = post(
        admin,
        root + "/messages",
        {"body": "A distinct staff response", "version": case["version"]},
    ).json["case"]
    post(
        admin,
        root + "/notes",
        {"body": "Confidential note for audit detail", "version": case["version"]},
    )
    ids = event_ids(app, case["id"], "message_added")
    first = admin.get(f"/api/admin/audit/cases/{ids[0]}")
    second = admin.get(f"/api/admin/audit/cases/{ids[1]}")
    assert first.json["details"]["content"] == "The exact first message"
    assert first.json["details"]["actor_role"] == "student"
    assert second.json["details"]["content"] == "A distinct staff response"
    assert second.json["details"]["actor_name"] == "Test admin"
    assert first.headers["Cache-Control"] == "no-store"
    note_id = event_ids(app, case["id"], "internal_note_added")[0]
    assert (
        admin.get(f"/api/admin/audit/cases/{note_id}").json["details"]["content_label"]
        == "Internal staff note"
    )
    listing = admin.get("/api/admin/audit").get_data(as_text=True)
    assert (
        "The exact first message" not in listing
        and "Confidential note for audit detail" not in listing
    )
    with app.app_context():
        contexts = db.session.scalars(db.select(CaseAuditDetail)).all()
        assert all(
            "The exact first message" not in str(row.__dict__) for row in contexts
        )


def test_before_after_status_and_automatic_reply_transition(app):
    student, admin, case, root = setup_case(app)
    status_id = event_ids(app, case["id"], "case_status_changed")[0]
    change = admin.get(f"/api/admin/audit/cases/{status_id}").json["details"][
        "status_change"
    ]
    assert change == {"before": "New", "after": "In Progress"}
    case = post(
        admin,
        root + "/status",
        {"status": "Awaiting Student", "version": case["version"]},
    ).json["case"]
    post(
        student,
        root + "/messages",
        {"body": "Student response", "version": case["version"]},
    )
    message_id = event_ids(app, case["id"], "message_added")[0]
    assert admin.get(f"/api/admin/audit/cases/{message_id}").json["details"][
        "status_change"
    ] == {"before": "Awaiting Student", "after": "In Progress"}


@pytest.mark.parametrize("role", ["student", "staff"])
def test_detail_endpoint_is_admin_only(app, role):
    student, admin, case, root = setup_case(app)
    event_id = event_ids(app, case["id"], "case_created")[0]
    client = student if role == "student" else client_for(app, "staff")
    assert client.get(f"/api/admin/audit/cases/{event_id}").status_code == 403
    assert (
        app.test_client().get(f"/api/admin/audit/cases/{event_id}").status_code == 401
    )


def test_legacy_events_do_not_invent_old_status_or_message_links(app):
    _, admin, case, _ = setup_case(app)
    with app.app_context():
        old = CaseAuditEvent(
            actor_id_snapshot=case["assigned_staff_id"],
            action="message_added",
            target_id_snapshot=case["id"],
        )
        db.session.add(old)
        db.session.commit()
        event_id = old.id
    result = admin.get(f"/api/admin/audit/cases/{event_id}").json["details"]
    assert result["content"] is None and result["status_change"] is None
    assert "Legacy event" in result["explanation"]


def test_deleted_content_is_unavailable_but_context_survives(app):
    _, admin, case, _ = setup_case(app)
    event_id = event_ids(app, case["id"], "case_created")[0]
    with app.app_context():
        db.session.execute(db.delete(SupportCase).where(SupportCase.id == case["id"]))
        db.session.commit()
    details = admin.get(f"/api/admin/audit/cases/{event_id}").json["details"]
    assert details["content"] is None and "deleted" in details["explanation"]
    assert details["status_change"]["after"] == "New"
