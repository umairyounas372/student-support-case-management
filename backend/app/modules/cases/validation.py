"""Explicit allowlists and bounded input for case operations."""

from ..auth.validation import InputError

CATEGORIES = (
    "Academic",
    "Financial",
    "Wellbeing",
    "Disability",
    "Accommodation",
    "Other",
)
TRANSITIONS = {
    "New": ("In Progress",),
    "In Progress": ("Awaiting Student", "Closed"),
    "Awaiting Student": ("In Progress", "Closed"),
    "Closed": ("In Progress",),
}


def fields(payload, expected):
    if not isinstance(payload, dict) or set(payload) != set(expected):
        raise InputError("Unexpected or missing fields.")
    return payload


def text(value, maximum=5000):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= maximum:
        raise InputError(f"Enter text containing 1-{maximum} characters.")
    return value.strip()


def version(value):
    if type(value) is not int or value < 1:
        raise InputError("A positive record version is required.")
    return value


def page_number(value):
    try:
        number = int(value)
    except (ValueError, TypeError) as error:
        raise InputError("Invalid page number.") from error
    if not 1 <= number <= 10000:
        raise InputError("Page number must be between 1 and 10000.")
    return number
