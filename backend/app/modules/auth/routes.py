"""JSON authentication endpoints. All mutations retain global CSRF protection."""

import hashlib
import time

from flask import Blueprint, jsonify, request, session
from flask_login import current_user, login_required, login_user, logout_user
from flask_wtf.csrf import generate_csrf

from ...extensions import db, limiter
from .services import audit, authenticate
from .validation import InputError, credentials, normalise_login, password_policy

auth_bp = Blueprint("auth", __name__)


def account_limit_key():
    payload = request.get_json(silent=True)
    value = payload.get("login") if isinstance(payload, dict) else None
    try:
        value = normalise_login(value)
    except ValueError:
        value = "invalid-input"
    return hashlib.sha256(value.encode()).hexdigest()


@auth_bp.get("/csrf")
def csrf_token():
    return jsonify(csrf_token=generate_csrf())


@auth_bp.post("/login")
@limiter.limit("30 per minute")
@limiter.limit(
    "5 per 15 minutes",
    key_func=account_limit_key,
    deduct_when=lambda response: response.status_code == 401,
)
def login():
    if current_user.is_authenticated:
        return jsonify(error="Sign out before signing into another account."), 409
    login_name, password = credentials(request.get_json(silent=True))
    user = authenticate(login_name, password)
    if not user:
        return jsonify(error="Invalid username or password."), 401
    session.clear()
    login_user(user, remember=False)
    session.update(
        security_version=user.security_version,
        started_at=time.time(),
        last_seen=time.time(),
    )
    session.permanent = True
    return jsonify(user=user.public_profile())


@auth_bp.get("/me")
@login_required
def me():
    return jsonify(user=current_user.public_profile())


@auth_bp.post("/logout")
@login_required
def logout():
    # Version revocation also rejects replay of signed cookies and signs out other devices.
    current_user.security_version += 1
    audit("logout", actor_id=current_user.id, target_id=current_user.id)
    db.session.commit()
    logout_user()
    session.clear()
    return jsonify(message="Signed out on all devices.")


@auth_bp.post("/change-password")
@login_required
@limiter.limit("5 per 15 minutes")
def change_password():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or set(payload) != {
        "current_password",
        "new_password",
    }:
        raise InputError("Provide current_password and new_password only.")
    old = payload["current_password"]
    if not isinstance(old, str) or not 1 <= len(old) <= 128:
        raise InputError("Enter your current password.")
    new = password_policy(payload["new_password"])
    if not current_user.verify_password(old):
        return jsonify(error="Current password is incorrect."), 400
    if new == old:
        raise InputError("Choose a different password.")
    current_user.set_password(new)
    current_user.must_change_password = False
    current_user.security_version += 1
    audit("password_changed", actor_id=current_user.id, target_id=current_user.id)
    db.session.commit()
    logout_user()
    session.clear()
    return jsonify(message="Password changed. Sign in again.")
