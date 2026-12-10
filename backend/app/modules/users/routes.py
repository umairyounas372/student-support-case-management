"""A genuinely protected administrative capability endpoint, without account data."""

from flask import Blueprint, jsonify

from ...security.sessions import roles_required

users_bp = Blueprint("users", __name__)


@users_bp.get("/access")
@roles_required("admin")
def access():
    return jsonify(message="Administrator access verified. Account management is not implemented yet.")
