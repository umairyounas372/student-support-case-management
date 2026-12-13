"""Administrator identity workflows with versioned writes and local audit atomicity."""

from flask import current_app
from flask_login import current_user
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import Conflict, Forbidden, NotFound

from ...extensions import db
from ...models import CaseMessage, InternalNote, SupportCase, User
from ..auth.services import audit
from ..auth.validation import InputError, normalise_login, password_policy
from ..cases.validation import fields, text, version


def view(user):
    return {
        **user.public_profile(),
        "student_number": user.student_number,
        "course": user.course,
        "is_active": user.is_active,
        "version": user.security_version,
    }


def target(user_id):
    user = db.session.get(User, user_id)
    if not user:
        raise NotFound()
    return user


def demographics(payload):
    role = payload["role"]
    if role not in ("student", "staff", "admin"):
        raise InputError("Select a valid role.")
    name = text(payload["full_name"], 120)
    student_number = text(payload["student_number"], 40) if role == "student" else None
    course = text(payload["course"], 120) if role == "student" else None
    return dict(full_name=name, role=role, student_number=student_number, course=course)


def commit():
    try:
        db.session.commit()
    except IntegrityError as error:
        db.session.rollback()
        raise Conflict("Username or student number is already in use.") from error


def create(payload):
    fields(
        payload, ("login", "full_name", "role", "student_number", "course", "password")
    )
    login = normalise_login(payload["login"])
    password_policy(payload["password"])
    user = User(login=login, **demographics(payload), must_change_password=True)
    user.set_password(payload["password"])
    db.session.add(user)
    try:
        db.session.flush()
    except IntegrityError as error:
        db.session.rollback()
        raise Conflict("Username or student number is already in use.") from error
    audit("account_created", current_user.id, user.id)
    commit()
    return user


def lock_version(user, expected):
    """Acquire SQLite's identity write lock before protected admin-count decisions."""
    version(expected)
    result = db.session.execute(
        db.update(User)
        .where(
            User.id == user.id,
            User.security_version == expected,
        )
        .values(security_version=expected + 1)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        db.session.rollback()
        raise Conflict("Account changed. Refresh before trying again.")
    db.session.expire(user)


def has_references(user_id):
    owned = db.session.scalar(
        db.select(SupportCase.id)
        .where(
            db.or_(
                SupportCase.student_id == user_id,
                SupportCase.assigned_staff_id == user_id,
            )
        )
        .limit(1)
    )
    return bool(
        owned
        or db.session.scalar(
            db.select(CaseMessage.id).where(CaseMessage.author_id == user_id).limit(1)
        )
        or db.session.scalar(
            db.select(InternalNote.id).where(InternalNote.author_id == user_id).limit(1)
        )
    )


def update(user, payload):
    fields(
        payload,
        ("version", "full_name", "role", "student_number", "course", "is_active"),
    )
    if type(payload["is_active"]) is not bool:
        raise InputError("Account active state must be true or false.")
    details = demographics(payload)
    lock_version(user, payload["version"])
    losing_admin = (
        user.role == "admin"
        and user.is_active
        and (details["role"] != "admin" or not payload["is_active"])
    )
    if losing_admin:
        admins = db.session.scalar(
            db.select(db.func.count())
            .select_from(User)
            .where(User.role == "admin", User.is_active.is_(True))
        )
        if admins <= 1:
            raise Conflict(
                "The last active administrator must remain active and retain their role."
            )
    if user.role == "staff" and (
        details["role"] != "staff" or not payload["is_active"]
    ):
        open_case = db.session.scalar(
            db.select(SupportCase.id)
            .where(
                SupportCase.assigned_staff_id == user.id, SupportCase.status != "Closed"
            )
            .limit(1)
        )
        if open_case:
            raise Conflict("Reassign this staff member's open cases first.")
    if user.role == "student" and details["role"] != "student":
        if db.session.scalar(
            db.select(SupportCase.id).where(SupportCase.student_id == user.id).limit(1)
        ):
            raise Conflict(
                "A student with case history must retain their student role."
            )
    for key, value in details.items():
        setattr(user, key, value)
    user.is_active = payload["is_active"]
    audit("account_updated", current_user.id, user.id)
    commit()
    return user


def reauthenticate(password):
    if (
        not isinstance(password, str)
        or not 1 <= len(password) <= 128
        or not current_user.verify_password(password)
    ):
        audit("admin_reauthentication_failed", current_user.id, outcome="denied")
        db.session.commit()
        raise Forbidden()


def reset_password(user, payload):
    fields(payload, ("version", "password", "admin_password"))
    reauthenticate(payload["admin_password"])
    password_policy(payload["password"])
    lock_version(user, payload["version"])
    user.set_password(payload["password"])
    user.must_change_password = True
    audit("password_reset_by_admin", current_user.id, user.id)
    commit()


def deletion_allowed():
    return (
        current_app.config["PROTOTYPE_DATASET"] == "synthetic"
        and not current_app.config["PRODUCTION"]
    )


def delete(user, payload):
    fields(payload, ("version", "confirmation", "admin_password"))
    if not deletion_allowed():
        raise Conflict(
            "Deletion is disabled. A trusted operator must declare a synthetic prototype dataset."
        )
    reauthenticate(payload["admin_password"])
    if payload["confirmation"] != user.id:
        raise InputError("Type the complete account ID to confirm deletion.")
    lock_version(user, payload["version"])
    if user.id == current_user.id or user.is_active:
        raise Conflict("Only another inactive account can be deleted.")
    if has_references(user.id):
        raise Conflict("This account has case history; retain it as inactive instead.")
    audit("account_deleted", current_user.id, user.id)
    db.session.delete(user)
    commit()
