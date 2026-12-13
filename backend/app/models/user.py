"""Identity-store entities; case data belongs to a separate bind."""

from datetime import datetime, timezone
from uuid import uuid4

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db


def identifier():
    return str(uuid4())


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    __table_args__ = (
        db.CheckConstraint("role IN ('student', 'staff', 'admin')"),
        db.CheckConstraint(
            "role != 'student' OR (student_number IS NOT NULL AND course IS NOT NULL)"
        ),
    )
    id = db.Column(db.String(36), primary_key=True, default=identifier)
    login = db.Column(db.String(120), unique=True, nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    student_number = db.Column(db.String(40), unique=True)
    course = db.Column(db.String(120))
    role = db.Column(db.String(10), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    security_version = db.Column(db.Integer, nullable=False, default=1)
    must_change_password = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method="scrypt")

    def verify_password(self, password):
        return check_password_hash(self.password_hash, password)

    def public_profile(self):
        from ..security.access import effective

        permissions, role_name = effective(self)
        return {
            "id": self.id,
            "login": self.login,
            "full_name": self.full_name,
            "role": self.role,
            "role_name": role_name,
            "permissions": permissions,
            "student_number": self.student_number,
            "course": self.course,
            "must_change_password": self.must_change_password,
        }


class IdentityAuditEvent(db.Model):
    __tablename__ = "identity_audit_events"
    id = db.Column(db.String(36), primary_key=True, default=identifier)
    occurred_at = db.Column(
        db.DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
    actor_id_snapshot = db.Column(db.String(36))
    action = db.Column(db.String(60), nullable=False)
    target_id_snapshot = db.Column(db.String(36))
    outcome = db.Column(db.String(20), nullable=False)
