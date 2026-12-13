"""Field boundaries and allowlists are independent of database and HTTP."""

import pytest

from app.modules.auth.validation import credentials, normalise_login, password_policy


def test_login_normalisation():
    assert normalise_login(" Staff.User@Example.edu ") == "staff.user@example.edu"


@pytest.mark.parametrize("value", [None, [], "a", "x" * 121, "name<script>"])
def test_invalid_login(value):
    with pytest.raises(ValueError):
        normalise_login(value)


@pytest.mark.parametrize("value", [None, "short", "x" * 129])
def test_password_bounds(value):
    with pytest.raises(ValueError):
        password_policy(value)


def test_password_spaces_preserved():
    value = "  long passphrase with spaces  "
    assert password_policy(value) == value


@pytest.mark.parametrize(
    "payload", [None, [], {"login": "student"}, {"login": "student", "password": []}]
)
def test_credentials_shape(payload):
    with pytest.raises(ValueError):
        credentials(payload)
