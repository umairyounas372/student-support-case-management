"""Case-store entities. Identity references are validated by services across stores."""

from ..extensions import db
from .user import identifier, utcnow


class SupportCase(db.Model):
    __bind_key__ = "cases"
    __tablename__ = "support_cases"
    __table_args__ = (
        db.CheckConstraint(
            "category IN ('Academic','Financial','Wellbeing','Disability','Accommodation','Other')"
        ),
        db.CheckConstraint(
            "status IN ('New','In Progress','Awaiting Student','Closed')"
        ),
        db.Index("ix_cases_student_updated", "student_id", "updated_at"),
        db.Index("ix_cases_staff_status", "assigned_staff_id", "status"),
    )
    id = db.Column(db.String(36), primary_key=True, default=identifier)
    student_id = db.Column(db.String(36), nullable=False)
    assigned_staff_id = db.Column(db.String(36))
    category = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="New")
    description_ciphertext = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    closed_at = db.Column(db.DateTime(timezone=True))
    archived_at = db.Column(db.DateTime(timezone=True))
    version = db.Column(db.Integer, default=1, nullable=False)


class CaseMessage(db.Model):
    __bind_key__ = "cases"
    __tablename__ = "case_messages"
    id = db.Column(db.String(36), primary_key=True, default=identifier)
    case_id = db.Column(
        db.String(36),
        db.ForeignKey("support_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    author_id = db.Column(db.String(36), nullable=False)
    body_ciphertext = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class InternalNote(db.Model):
    __bind_key__ = "cases"
    __tablename__ = "internal_notes"
    id = db.Column(db.String(36), primary_key=True, default=identifier)
    case_id = db.Column(
        db.String(36),
        db.ForeignKey("support_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    author_id = db.Column(db.String(36), nullable=False)
    body_ciphertext = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class CaseAuditEvent(db.Model):
    __bind_key__ = "cases"
    __tablename__ = "case_audit_events"
    id = db.Column(db.String(36), primary_key=True, default=identifier)
    occurred_at = db.Column(
        db.DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
    actor_id_snapshot = db.Column(db.String(36), nullable=False)
    action = db.Column(db.String(60), nullable=False)
    target_id_snapshot = db.Column(db.String(36), nullable=False)
    outcome = db.Column(db.String(20), default="success", nullable=False)


class CaseAuditDetail(db.Model):
    """Non-content event context; entry bodies remain in encrypted case storage."""

    __bind_key__ = "cases"
    __tablename__ = "case_audit_details"
    event_id = db.Column(
        db.String(36), db.ForeignKey("case_audit_events.id"), primary_key=True
    )
    actor_role = db.Column(db.String(10), nullable=False)
    status_before = db.Column(db.String(20))
    status_after = db.Column(db.String(20))
    staff_before = db.Column(db.String(36))
    staff_after = db.Column(db.String(36))
    archived_before = db.Column(db.Boolean)
    archived_after = db.Column(db.Boolean)
    entry_id = db.Column(db.String(36))
    entry_kind = db.Column(db.String(12))
