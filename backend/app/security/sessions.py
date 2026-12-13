"""Reload identity on requests and reject expired, revoked or inactive sessions."""

import time
from functools import wraps

from flask import current_app, jsonify, request, session
from flask_login import current_user

from ..extensions import db, login_manager
from ..models import User


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, user_id)


@login_manager.unauthorized_handler
def unauthorised():
    return jsonify(error="Sign in to continue."), 401


def enforce_session():
    if "_user_id" not in session:
        return None
    user = current_user
    now = time.time()
    started, last = session.get("started_at"), session.get("last_seen")
    invalid = (
        not user.is_authenticated
        or not user.is_active
        or session.get("security_version") != user.security_version
        or not isinstance(started, (float, int))
        or not isinstance(last, (float, int))
    )
    if not invalid:
        invalid = (
            now - started > current_app.config["SESSION_ABSOLUTE_SECONDS"]
            or now - last > current_app.config["SESSION_IDLE_SECONDS"]
        )
    if invalid:
        session.clear()
        return jsonify(error="Your session ended. Please sign in again."), 401
    session["last_seen"] = now
    if user.must_change_password and request.endpoint not in {
        "auth.me",
        "auth.logout",
        "auth.change_password",
        "auth.csrf_token",
    }:
        return jsonify(error="Change your temporary password before continuing."), 403
    return None


def roles_required(*roles):
    def decorate(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return unauthorised()
            if current_user.role not in roles:
                from ..modules.auth.services import audit

                audit("permission_denied", actor_id=current_user.id, outcome="denied")
                db.session.commit()
                return jsonify(error="You do not have permission for this action."), 403
            return view(*args, **kwargs)

        return wrapped

    return decorate
