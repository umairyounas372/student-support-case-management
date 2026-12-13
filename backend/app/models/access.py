"""Additive identity tables; custom roles retain existing record-scope boundaries."""

from ..extensions import db
from .user import identifier


class AccessRole(db.Model):
    __tablename__ = "access_roles"
    id = db.Column(db.String(36), primary_key=True, default=identifier)
    name = db.Column(db.String(80), unique=True, nullable=False)
    base_role = db.Column(db.String(10), nullable=False)
    permissions = db.Column(db.JSON, nullable=False)
    version = db.Column(db.Integer, nullable=False, default=1)


class UserAccess(db.Model):
    __tablename__ = "user_access"
    user_id = db.Column(
        db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    role_id = db.Column(db.String(36), db.ForeignKey("access_roles.id"))
    permissions = db.Column(
        db.JSON
    )  # None inherits; [] explicitly disables all capabilities.
