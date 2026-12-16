"""One-time account recovery codes (the offline replacement for e-mail resets).

A code is shown to the user exactly once (after sign-up, after a reset, or when
regenerated from the profile). Only its scrypt hash is stored; using it to reset
a password consumes it and a fresh code is issued.
"""
import re
import secrets

from werkzeug.security import check_password_hash, generate_password_hash

# Crockford-style alphabet without look-alikes (0/O, 1/I/L, U).
_ALPHABET = "23456789ABCDEFGHJKMNPQRSTVWXYZ"
_GROUPS, _GROUP_SIZE = 4, 4
PASSWORD_MIN, PASSWORD_MAX = 8, 128
# Checked when no account matches so the reset path costs the same either way.
_DUMMY_HASH = generate_password_hash("recovery-timing-equaliser", method="scrypt")


def new_code():
    """A random code like ``K7QM-2XPA-9RTD-H4WN`` (about 78 bits)."""
    raw = "".join(secrets.choice(_ALPHABET) for _ in range(_GROUPS * _GROUP_SIZE))
    return "-".join(raw[i:i + _GROUP_SIZE] for i in range(0, len(raw), _GROUP_SIZE))


def normalize_code(value):
    """Upper-case and strip spaces/dashes so users may type it any way."""
    return re.sub(r"[\s-]", "", (value or "").upper())


def hash_code(code):
    return generate_password_hash(normalize_code(code), method="scrypt")


def code_matches(stored_hash, typed):
    if not stored_hash:
        check_password_hash(_DUMMY_HASH, normalize_code(typed))
        return False
    return check_password_hash(stored_hash, normalize_code(typed))


def issue_code(cursor, user_id):
    """Store a fresh code for ``user_id`` (caller commits) and return the plain text."""
    code = new_code()
    cursor.execute(
        "UPDATE users SET recovery_code_hash=%s, recovery_code_created_at=CURRENT_TIMESTAMP WHERE user_id=%s",
        (hash_code(code), user_id),
    )
    return code


def password_problem(password, confirm):
    """User-facing error for a new password, or None when it is acceptable."""
    if not PASSWORD_MIN <= len(password) <= PASSWORD_MAX:
        return f"Use a password between {PASSWORD_MIN} and {PASSWORD_MAX} characters."
    if password != confirm:
        return "The passwords do not match."
    return None
