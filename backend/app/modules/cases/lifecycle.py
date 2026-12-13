"""Archiving and explicitly gated synthetic deletion retain minimal audit history."""

from werkzeug.exceptions import Conflict

from ...extensions import db
from ...models import SupportCase
from ...models.user import utcnow
from ..auth.validation import InputError
from ..users.services import deletion_allowed, reauthenticate
from . import services
from .validation import fields, version


def archive(case, payload):
    fields(payload, ("version",))
    if case.status != "Closed" or case.archived_at:
        raise Conflict("Only an unarchived closed case can be archived.")
    services.update_case(case, payload["version"], {"archived_at": utcnow()})
    services.event(
        case, "case_archived", {"archived_before": False, "archived_after": True}
    )
    db.session.commit()


def restore(case, payload):
    fields(payload, ("version",))
    if not case.archived_at:
        raise Conflict("This case is not archived.")
    services.update_case(
        case, payload["version"], {"archived_at": None}, allow_archived=True
    )
    services.event(
        case, "case_restored", {"archived_before": True, "archived_after": False}
    )
    db.session.commit()


def delete(case, payload):
    fields(payload, ("version", "confirmation", "admin_password"))
    if not deletion_allowed():
        raise Conflict(
            "Deletion is disabled. A trusted operator must declare a synthetic prototype dataset."
        )
    reauthenticate(payload["admin_password"])
    if payload["confirmation"] != case.id:
        raise InputError("Type the complete case ID to confirm deletion.")
    if not case.archived_at or case.status != "Closed":
        raise Conflict("Only archived closed synthetic cases can be deleted.")
    expected = version(payload["version"])
    services.event(
        case, "case_deleted", {"status_before": case.status, "archived_before": True}
    )
    result = db.session.execute(
        db.delete(SupportCase)
        .where(
            SupportCase.id == case.id,
            SupportCase.version == expected,
        )
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        db.session.rollback()
        raise Conflict("Case changed. Reload before deleting.")
    db.session.commit()
