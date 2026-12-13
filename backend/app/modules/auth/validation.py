"""Bound authentication fields before hashing or database access."""

import re


class InputError(ValueError):
    """A validation message that is safe to return to the client."""


def normalise_login(value):
    if not isinstance(value, str):
        raise InputError("Enter a valid username.")
    value = value.strip().casefold()
    if not re.fullmatch(r"[a-z0-9][a-z0-9@._+-]{2,119}", value):
        raise InputError(
            "Username must be 3-120 characters using letters, numbers or @ . _ + -."
        )
    return value


def password_policy(value):
    if not isinstance(value, str) or not 15 <= len(value) <= 128:
        raise InputError("Password must contain 15-128 characters.")
    return value


def credentials(payload):
    if not isinstance(payload, dict) or set(payload) != {"login", "password"}:
        raise InputError("Provide only username and password.")
    login = normalise_login(payload["login"])
    password = payload["password"]
    if not isinstance(password, str) or not 1 <= len(password) <= 128:
        raise InputError("Enter a password of at most 128 characters.")
    return login, password
