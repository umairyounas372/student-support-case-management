"""Authentication and identity audit operations share the identity transaction."""

from werkzeug.security import check_password_hash, generate_password_hash

from ...extensions import db
from ...models import IdentityAuditEvent, User

# Unknown users still incur password verification work; never use this as a credential.
_DUMMY_HASH = generate_password_hash("unused timing comparison value", method="scrypt")


def audit(action, actor_id=None, target_id=None, outcome="success"):
    db.session.add(
        IdentityAuditEvent(
            action=action,
            actor_id_snapshot=actor_id,
            target_id_snapshot=target_id,
            outcome=outcome,
        )
    )


def authenticate(login, password):
    user = db.session.scalar(db.select(User).where(User.login == login))
    valid = check_password_hash(user.password_hash if user else _DUMMY_HASH, password)
    if not user or not valid or not user.is_active:
        audit("login_failed", target_id=user.id if user else None, outcome="denied")
        db.session.commit()
        return None
    audit("login", actor_id=user.id, target_id=user.id)
    db.session.commit()
    return user
