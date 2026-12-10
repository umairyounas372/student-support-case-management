"""Import models so schema initialisation can discover them."""

from .user import IdentityAuditEvent, User

__all__ = ["User", "IdentityAuditEvent"]
