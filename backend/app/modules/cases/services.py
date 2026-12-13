"""Permission-scoped case workflows and optimistic single-store transactions."""

from datetime import timezone

from flask_login import current_user
from werkzeug.exceptions import Conflict, NotFound

from ...extensions import db
from ...models import (
    CaseAuditDetail,
    CaseAuditEvent,
    CaseMessage,
    InternalNote,
    SupportCase,
    User,
)
from ...models.user import identifier, utcnow
from ...security.encryption import decrypt_text, encrypt_text
from ..auth.validation import InputError
from .validation import CATEGORIES, TRANSITIONS, fields, text, version


def scoped_cases():
    query = db.select(SupportCase)
    if current_user.role == "student":
        query = query.where(SupportCase.student_id == current_user.id)
    elif current_user.role == "staff":
        query = query.where(SupportCase.assigned_staff_id == current_user.id)
    elif current_user.role != "admin":
        raise NotFound()
    return query


def get_case(case_id):
    case = db.session.scalar(scoped_cases().where(SupportCase.id == case_id))
    if case is None:
        raise NotFound()
    return case


def event(case, action, details=None):
    event_id = identifier()
    db.session.add(
        CaseAuditEvent(
            id=event_id,
            actor_id_snapshot=current_user.id,
            action=action,
            target_id_snapshot=case.id,
        )
    )
    # Flush parent explicitly: no ORM relationship is used to order these inserts.
    db.session.flush()
    db.session.add(
        CaseAuditDetail(
            event_id=event_id, actor_role=current_user.role, **(details or {})
        )
    )


def timestamp(value):
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc).isoformat()


def profile_name(user_id):
    user = db.session.get(User, user_id) if user_id else None
    return user.full_name if user else None


def serialise(case, detail=False):
    result = {
        "id": case.id,
        "category": case.category,
        "status": case.status,
        "created_at": timestamp(case.created_at),
        "updated_at": timestamp(case.updated_at),
        "archived": case.archived_at is not None,
        "version": case.version,
        "assigned_staff_id": case.assigned_staff_id,
        "assigned_staff_name": profile_name(case.assigned_staff_id),
    }
    if current_user.role != "student":
        result["student_name"] = profile_name(case.student_id)
    if detail:
        result["description"] = decrypt_text(
            case.id, "description", case.description_ciphertext
        )
    return result


def create_case(payload):
    fields(payload, ("category", "description"))
    if payload["category"] not in CATEGORIES:
        raise InputError("Select a valid support category.")
    case_id = identifier()
    case = SupportCase(
        id=case_id,
        student_id=current_user.id,
        category=payload["category"],
        status="New",
        description_ciphertext=encrypt_text(
            case_id, "description", text(payload["description"])
        ),
    )
    db.session.add(case)
    event(
        case,
        "case_created",
        {"status_after": "New", "entry_id": case.id, "entry_kind": "request"},
    )
    db.session.commit()
    return case


def update_case(case, expected_version, changes, allow_archived=False):
    """Conditional UPDATE prevents a stale request from overwriting a newer workflow."""
    if case.archived_at and not allow_archived:
        raise Conflict("Restore the archived case before making changes.")
    version(expected_version)
    changes.update(version=expected_version + 1, updated_at=utcnow())
    result = db.session.execute(
        db.update(SupportCase)
        .where(
            SupportCase.id == case.id,
            SupportCase.version == expected_version,
        )
        .values(**changes)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        db.session.rollback()
        raise Conflict("This case changed. Reload it before trying again.")
    db.session.expire(case)


def assign(case, payload):
    fields(payload, ("staff_id", "version"))
    if not isinstance(payload["staff_id"], str) or len(payload["staff_id"]) > 36:
        raise InputError("Select an active staff member.")
    staff = db.session.get(User, payload["staff_id"])
    if not staff or not staff.is_active or staff.role != "staff":
        raise InputError("Select an active staff member.")
    previous = case.assigned_staff_id
    update_case(case, payload["version"], {"assigned_staff_id": staff.id})
    event(case, "case_assigned", {"staff_before": previous, "staff_after": staff.id})
    db.session.commit()


def set_status(case, payload):
    fields(payload, ("status", "version"))
    # Check a request that already arrived stale before evaluating its transition.
    # The conditional UPDATE still protects the race after this read.
    if version(payload["version"]) != case.version:
        raise Conflict("This case changed. Reload it before trying again.")
    target = payload["status"]
    if target not in TRANSITIONS[case.status]:
        raise InputError("Invalid case status transition.")
    if target == "In Progress":
        staff = (
            db.session.get(User, case.assigned_staff_id)
            if case.assigned_staff_id
            else None
        )
        if not staff or not staff.is_active or staff.role != "staff":
            raise InputError(
                "Assign an active staff member before starting or reopening this case."
            )
    previous = case.status
    update_case(
        case,
        payload["version"],
        {"status": target, "closed_at": utcnow() if target == "Closed" else None},
    )
    event(
        case, "case_status_changed", {"status_before": previous, "status_after": target}
    )
    db.session.commit()


def add_entry(case, payload, internal=False):
    fields(payload, ("body", "version"))
    if case.status == "Closed":
        raise Conflict("Reopen the case before adding content.")
    body = text(payload["body"])
    changes = {}
    previous_status = case.status
    if (
        current_user.role == "student"
        and case.status == "Awaiting Student"
        and not internal
    ):
        changes["status"] = "In Progress"
    update_case(case, payload["version"], changes)
    entry_id = identifier()
    model, field = (InternalNote, "note") if internal else (CaseMessage, "message")
    entry = model(
        id=entry_id,
        case_id=case.id,
        author_id=current_user.id,
        body_ciphertext=encrypt_text(entry_id, f"{field}:{case.id}", body),
    )
    db.session.add(entry)
    event(
        case,
        "internal_note_added" if internal else "message_added",
        {
            "entry_id": entry_id,
            "entry_kind": field,
            "status_before": previous_status,
            "status_after": case.status,
        },
    )
    db.session.commit()


def entries(case, page, internal=False):
    model, field = (InternalNote, "note") if internal else (CaseMessage, "message")
    query = (
        db.select(model)
        .where(model.case_id == case.id)
        .order_by(model.created_at, model.id)
    )
    rows = db.session.scalars(query.offset((page - 1) * 25).limit(26)).all()
    return {
        "items": [
            {
                "id": row.id,
                "author": profile_name(row.author_id) or "Former account",
                "body": decrypt_text(row.id, f"{field}:{case.id}", row.body_ciphertext),
                "created_at": timestamp(row.created_at),
            }
            for row in rows[:25]
        ],
        "page": page,
        "has_more": len(rows) > 25,
    }
