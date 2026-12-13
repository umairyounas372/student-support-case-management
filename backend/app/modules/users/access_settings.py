"""Admin-only custom-role and per-user capability configuration."""

from flask import Blueprint, jsonify, request
from flask_login import current_user
from werkzeug.exceptions import Conflict

from ...extensions import db
from ...models import AccessRole, User, UserAccess
from ...security.access import DEFAULTS, effective
from ...security.sessions import roles_required
from ..auth.services import audit
from ..auth.validation import InputError
from ..cases.validation import fields, text, version, page_number
from .services import commit, lock_version, target

access_bp = Blueprint("access_settings", __name__)


def permissions(value, base):
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise InputError("Permissions must be a list of capability names.")
    if len(value) != len(set(value)) or not set(value) <= DEFAULTS[base]:
        raise InputError(
            "Permissions must be unique and valid for the selected base role."
        )
    if value and "cases.read" not in value:
        raise InputError("Enable case viewing when granting case actions.")
    if "notes.write" in value and "notes.read" not in value:
        raise InputError("Enable reading internal notes before granting note writing.")
    return sorted(value)


def role_view(role):
    return dict(
        id=role.id,
        name=role.name,
        base_role=role.base_role,
        permissions=role.permissions,
        version=role.version,
    )


@access_bp.get("")
@roles_required("admin")
def settings():
    page = page_number(request.args.get("page", 1))
    users = db.session.scalars(
        db.select(User).order_by(User.login).offset((page - 1) * 25).limit(26)
    ).all()
    result = []
    for user in users[:25]:
        access = db.session.get(UserAccess, user.id)
        result.append(
            {
                **user.public_profile(),
                "version": user.security_version,
                "custom_role_id": access.role_id if access else None,
                "permission_override": access.permissions if access else None,
            }
        )
    roles = db.session.scalars(db.select(AccessRole).order_by(AccessRole.name)).all()
    return jsonify(
        roles=[role_view(role) for role in roles],
        users=result,
        defaults={key: sorted(value) for key, value in DEFAULTS.items()},
        page=page,
        has_more=len(users) > 25,
    )


@access_bp.post("/roles")
@roles_required("admin")
def save_role():
    payload = request.get_json(silent=True)
    fields(payload, ("id", "version", "name", "base_role", "permissions"))
    base = payload["base_role"]
    if base not in ("student", "staff"):
        raise InputError(
            "Custom roles must use student or staff scope. Administrator is reserved."
        )
    allowed = permissions(payload["permissions"], base)
    name = text(payload["name"], 80).strip()
    if not name or name.casefold() in {"admin", "administrator", "student", "staff"}:
        raise InputError("Choose a distinct custom role name.")
    duplicate = db.session.scalar(
        db.select(AccessRole).where(db.func.lower(AccessRole.name) == name.lower())
    )
    if duplicate and duplicate.id != payload["id"]:
        raise Conflict("That role name is already in use.")
    if payload["id"] is None:
        if db.session.scalar(db.select(db.func.count()).select_from(AccessRole)) >= 100:
            raise Conflict("Custom role limit reached.")
        role = AccessRole(name=name, base_role=base, permissions=allowed)
        db.session.add(role)
        db.session.flush()
    else:
        if not isinstance(payload["id"], str):
            raise InputError("Invalid role ID.")
        version(payload["version"])
        role = db.session.get(AccessRole, payload["id"])
        if not role or role.base_role != base:
            raise Conflict(
                "Role unavailable or base scope changed. Create a separate role instead."
            )
        updated = db.session.execute(
            db.update(AccessRole)
            .where(AccessRole.id == role.id, AccessRole.version == payload["version"])
            .values(name=name, permissions=allowed, version=AccessRole.version + 1)
        )
        if updated.rowcount != 1:
            raise Conflict("Role changed. Refresh settings.")
        # Revoke sessions for every assigned account in the same identity transaction.
        assigned = db.select(UserAccess.user_id).where(UserAccess.role_id == role.id)
        db.session.execute(
            db.update(User)
            .where(User.id.in_(assigned))
            .values(security_version=User.security_version + 1)
        )
        db.session.expire(role)
    audit("access_role_saved", current_user.id, role.id)
    commit()
    return jsonify(role=role_view(role))


@access_bp.post("/users/<user_id>")
@roles_required("admin")
def save_user_access(user_id):
    payload = request.get_json(silent=True)
    fields(payload, ("version", "role_id", "permissions"))
    user = target(user_id)
    if user.role == "admin":
        raise Conflict(
            "Administrator access is protected; use Accounts to change a base role."
        )
    if payload["role_id"] is not None and not isinstance(payload["role_id"], str):
        raise InputError("Invalid role ID.")
    role = (
        db.session.get(AccessRole, payload["role_id"]) if payload["role_id"] else None
    )
    if payload["role_id"] and (not role or role.base_role != user.role):
        raise InputError("Choose a custom role matching the account's base scope.")
    allowed = (
        permissions(payload["permissions"], user.role)
        if payload["permissions"] is not None
        else None
    )
    lock_version(user, payload["version"])
    access = db.session.get(UserAccess, user.id)
    if access is None:
        access = UserAccess(user_id=user.id)
        db.session.add(access)
    access.role_id = role.id if role else None
    access.permissions = allowed
    audit("user_access_updated", current_user.id, user.id)
    commit()
    return jsonify(
        message="Access saved. Existing sessions for this account have ended.",
        permissions=effective(user)[0],
    )
