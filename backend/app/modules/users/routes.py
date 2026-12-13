"""A genuinely protected administrative capability endpoint, without account data."""

from flask import Blueprint, jsonify, request, session
from flask_login import current_user, logout_user

from ...security.sessions import roles_required
from ...extensions import db, limiter
from ...models import User
from ..cases.validation import page_number
from . import services

users_bp = Blueprint("users", __name__)


@users_bp.get("/access")
@roles_required("admin")
def access():
    return jsonify(message="Administrator access verified.")


@users_bp.get("/users")
@roles_required("admin")
def list_users():
    page = page_number(request.args.get("page", 1))
    users = db.session.scalars(
        db.select(User).order_by(User.login, User.id).offset((page - 1) * 25).limit(26)
    ).all()
    return jsonify(
        items=[services.view(user) for user in users[:25]],
        page=page,
        has_more=len(users) > 25,
        deletion_enabled=services.deletion_allowed(),
    )


@users_bp.post("/users")
@roles_required("admin")
@limiter.limit("20 per hour")
def create_user():
    user = services.create(request.get_json(silent=True))
    return jsonify(user=services.view(user)), 201


@users_bp.post("/users/<user_id>/update")
@roles_required("admin")
def update_user(user_id):
    user = services.update(services.target(user_id), request.get_json(silent=True))
    return account_response(user)


@users_bp.post("/users/<user_id>/reset-password")
@roles_required("admin")
@limiter.limit("5 per 15 minutes")
def reset_password(user_id):
    user = services.target(user_id)
    services.reset_password(user, request.get_json(silent=True))
    return account_response(user)


def account_response(user):
    data = services.view(user)
    revoked = user.id == current_user.id
    if revoked:
        logout_user()
        session.clear()
    return jsonify(user=data, session_revoked=revoked)


@users_bp.post("/users/<user_id>/delete")
@roles_required("admin")
@limiter.limit("5 per 15 minutes")
def delete_user(user_id):
    services.delete(services.target(user_id), request.get_json(silent=True))
    return jsonify(message="Synthetic account deleted. Minimal audit history retained.")
