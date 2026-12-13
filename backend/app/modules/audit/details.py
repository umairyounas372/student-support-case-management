"""Resolve exact message links only after administrator authorisation."""

from flask_login import current_user
from werkzeug.exceptions import NotFound

from ...extensions import db
from ...models import (
    CaseAuditDetail,
    CaseAuditEvent,
    CaseMessage,
    IdentityAuditEvent,
    InternalNote,
    SupportCase,
    User,
)
from ...security.encryption import decrypt_text
from ..auth.services import audit


def account_label(user_id):
    user = db.session.get(User, user_id) if user_id else None
    return (
        user.full_name
        if user
        else (
            "Former or unavailable account" if user_id else "Local operator / unknown"
        )
    )


def event_detail(source, event_id):
    if source not in ("identity", "cases"):
        raise NotFound()
    model = CaseAuditEvent if source == "cases" else IdentityAuditEvent
    event = db.session.get(model, event_id)
    if not event:
        raise NotFound()
    result = {
        "actor_name": account_label(event.actor_id_snapshot),
        "actor_role": None,
        "status_change": None,
        "assignment_change": None,
        "archive_change": None,
        "content": None,
        "content_label": None,
        "explanation": None,
    }
    if source == "cases":
        context = db.session.get(CaseAuditDetail, event_id)
        if not context:
            result["explanation"] = (
                "Legacy event: exact message links and previous values were not recorded. View the case conversation for its messages."
            )
        else:
            result["actor_role"] = context.actor_role
            if context.status_before is not None or context.status_after is not None:
                result["status_change"] = {
                    "before": context.status_before,
                    "after": context.status_after,
                }
            if event.action == "case_assigned":
                result["assignment_change"] = {
                    "before": (
                        account_label(context.staff_before)
                        if context.staff_before
                        else "Unassigned"
                    ),
                    "after": account_label(context.staff_after),
                }
            if (
                context.archived_before is not None
                or context.archived_after is not None
            ):
                result["archive_change"] = {
                    "before": context.archived_before,
                    "after": context.archived_after,
                }
            if context.entry_id:
                case = db.session.get(SupportCase, event.target_id_snapshot)
                if not case:
                    result["explanation"] = (
                        "Case content has been deleted or is unavailable. No message text is retained in the audit log."
                    )
                elif context.entry_kind == "request" and context.entry_id == case.id:
                    result.update(
                        content=decrypt_text(
                            case.id, "description", case.description_ciphertext
                        ),
                        content_label="Support request",
                    )
                elif context.entry_kind in ("message", "note"):
                    entry_model = (
                        CaseMessage if context.entry_kind == "message" else InternalNote
                    )
                    entry = db.session.get(entry_model, context.entry_id)
                    if (
                        entry
                        and entry.case_id == case.id
                        and entry.author_id == event.actor_id_snapshot
                    ):
                        result.update(
                            content=decrypt_text(
                                entry.id,
                                f"{context.entry_kind}:{case.id}",
                                entry.body_ciphertext,
                            ),
                            content_label=(
                                "Internal staff note"
                                if context.entry_kind == "note"
                                else (
                                    "Student message"
                                    if context.actor_role == "student"
                                    else "Staff message / response"
                                )
                            ),
                        )
                    else:
                        result["explanation"] = (
                            "The original message or note is unavailable."
                        )
    else:
        result["explanation"] = (
            "Identity event. Passwords and secret values are never included."
        )
    audit("audit_detail_reviewed", current_user.id, event.target_id_snapshot)
    db.session.commit()
    return result
