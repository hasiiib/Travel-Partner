"""Validation shared by sign-up, sign-in and account settings."""
import re

EMAIL_PATTERN = re.compile(r"^[^@\s]{1,64}@[^@\s.]+(?:\.[^@\s.]+)+$")
PHONE_RE = re.compile(r"^\+8801[3-9]\d{8}$")


def normalize_email(raw):
    """Lower-cased, trimmed email or ValueError."""
    value = (raw or "").strip().lower()
    if len(value) > 190 or not EMAIL_PATTERN.fullmatch(value):
        raise ValueError("Enter a valid email address.")
    return value


def normalize_bd_phone(raw):
    """Canonical +8801XXXXXXXXX form, None when blank, ValueError when invalid."""
    value = re.sub(r"[\s()-]", "", (raw or "").strip())
    if value.startswith("00880"):
        value = "+880" + value[5:]
    elif value.startswith("8801"):
        value = "+" + value
    elif value.startswith("01") and len(value) == 11:
        value = "+88" + value
    if value and not PHONE_RE.fullmatch(value):
        raise ValueError("Enter a valid Bangladesh mobile number, e.g. 01XXXXXXXXX.")
    return value or None
