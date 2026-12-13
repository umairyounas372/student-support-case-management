"""Capabilities narrow existing student/staff scope; built-in admins remain protected."""

from flask import request
from flask_login import current_user
from werkzeug.exceptions import Forbidden

from ..extensions import db
from ..models import AccessRole, UserAccess

DEFAULTS = {
    "student": {"cases.read", "cases.create", "messages.write"},
    "staff": {
        "cases.read",
        "cases.status",
        "messages.write",
        "notes.read",
        "notes.write",
    },
    "admin": {
        "cases.read",
        "cases.status",
        "messages.write",
        "notes.read",
        "notes.write",
        "cases.assign",
        "cases.retain",
        "accounts.manage",
        "audit.read",
        "settings.manage",
    },
}


def effective(user):
    ceiling = DEFAULTS[user.role]
    if user.role == "admin":
        return sorted(ceiling), "Administrator"
    access = db.session.get(UserAccess, user.id)
    role = (
        db.session.get(AccessRole, access.role_id)
        if access and access.role_id
        else None
    )
    # A base-role change must never reuse an incompatible custom role or overrides.
    if role and role.base_role != user.role:
        return [], "Incompatible role: administrator review required"
    allowed = set(role.permissions) if role else ceiling
    if access and access.permissions is not None:
        allowed = set(access.permissions)
    return sorted(allowed & ceiling), role.name if role else user.role.title()


def enforce_capability():
    if not current_user.is_authenticated:
        return None
    endpoint = request.endpoint or ""
    write = request.method != "GET"
    required = None
    if endpoint.startswith("cases."):
        action = endpoint.split(".")[1]
        required = {
            "create": "cases.create",
            "assignment": "cases.assign",
            "available_staff": "cases.assign",
            "status": "cases.status",
            "archive": "cases.retain",
            "restore": "cases.retain",
            "delete": "cases.retain",
            "notes": "notes.write" if write else "notes.read",
            "messages": "messages.write" if write else "cases.read",
        }.get(action, "cases.read")
    elif endpoint.startswith("users."):
        required = "accounts.manage"
    elif endpoint.startswith("audit."):
        required = "audit.read"
    elif endpoint.startswith("access_settings."):
        required = "settings.manage"
    if required and required not in effective(current_user)[0]:
        from ..modules.auth.services import audit

        audit("permission_denied", actor_id=current_user.id, outcome="denied")
        db.session.commit()
        raise Forbidden("Your account does not have permission for this action.")
