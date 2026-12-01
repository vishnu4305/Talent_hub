"""Pure input validators (no prompts, no I/O)."""
import re
from email_validator import EmailNotValidError, validate_email

def normalize_email(email: str) -> str:
    return email.strip().lower()

def is_valid_email(email: str) -> bool:
    try:
        validate_email(email.strip(), check_deliverability=False)
        return True
    except EmailNotValidError:
        return False

def is_valid_phone(phone: str) -> bool:
    return bool(re.fullmatch(r"[0-9]{10}", phone.strip()))

def is_valid_username(username: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", username.strip()))

def password_problem(password: str) -> str | None:
    """Return a human-readable problem, or None if the password is acceptable."""
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if len(password) > 128:
        return "Password must be at most 128 characters."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"[0-9]", password):
        return "Password must contain at least one letter and one number."
    return None
