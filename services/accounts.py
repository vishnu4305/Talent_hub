"""Registration, login and password-reset logic for candidates and employers."""
import hashlib
import secrets
from datetime import timedelta
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from constants import RESET_TOKEN_TTL_MINUTES
from models import Candidate, Employee, PasswordReset
from security import (
    burn_password_time, hash_password, is_legacy_hash, utcnow, verify_password,
)
from validation import (
    is_valid_email, is_valid_phone, is_valid_username, normalize_email, password_problem,
)
ROLE_MODELS = {"candidate": Candidate, "employer": Employee}
def _id_of(account) -> int:
    return account.candidate_id if isinstance(account, Candidate) else account.employee_id

def _check_common(db: Session, model, username: str, email: str, phone: str, password: str):
    if not is_valid_username(username):
        return "Username must be 3-50 characters: letters, numbers, dot, dash or underscore."
    if not is_valid_email(email):
        return "Please enter a valid email address."
    if not is_valid_phone(phone):
        return "Phone number must be exactly 10 digits."
    problem = password_problem(password)
    if problem:
        return problem
    if db.query(model).filter(func.lower(model.username) == username.lower()).first():
        return "That username is already taken."
    if db.query(model).filter(func.lower(model.email) == email).first():
        return "That email is already registered."
    return None

def register_candidate(db: Session, *, full_name, username, email, password, phone, skills, experience_years):
    """Returns (candidate, None) on success or (None, error_message)."""
    full_name, username, phone, skills = full_name.strip(), username.strip(), phone.strip(), skills.strip()
    email = normalize_email(email)
    if not full_name or len(full_name) > 100:
        return None, "Full name is required (max 100 characters)."
    if len(skills) > 255:
        return None, "Skills must be 255 characters or fewer."
    if not 0 <= experience_years <= 60:
        return None, "Experience must be between 0 and 60 years."
    error = _check_common(db, Candidate, username, email, phone, password)
    if error:
        return None, error
    candidate = Candidate(
        full_name=full_name, username=username, email=email, phone=phone,
        skills=skills, experience_years=experience_years, password=hash_password(password),
    )
    return _save(db, candidate)

def register_employer(db: Session, *, company_name, username, email, password, phone):
    company_name, username, phone = company_name.strip(), username.strip(), phone.strip()
    email = normalize_email(email)
    if not company_name or len(company_name) > 100:
        return None, "Company name is required (max 100 characters)."
    error = _check_common(db, Employee, username, email, phone, password)
    if error:
        return None, error
    employer = Employee(
        company_name=company_name, username=username, email=email, phone=phone,
        password=hash_password(password),
    )
    return _save(db, employer)

def _save(db: Session, account):
    db.add(account)
    try:
        db.commit()
    except IntegrityError:  # two people registered the same username/email at once
        db.rollback()
        return None, "That username or email is already registered."
    return account, None

def authenticate(db: Session, model, username: str, password: str):
    """Return the account if the credentials are right, else None."""
    account = db.query(model).filter(func.lower(model.username) == username.strip().lower()).first()
    if account is None:
        burn_password_time(password)
        return None
    if not verify_password(password, account.password):
        return None
    if is_legacy_hash(account.password):  # silently upgrade plain-text passwords
        account.password = hash_password(password)
        db.commit()
    return account

# password reset
def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()

def find_account_by_email(db: Session, role: str, email: str):
    model = ROLE_MODELS.get(role)
    if model is None:
        return None
    return db.query(model).filter(func.lower(model.email) == normalize_email(email)).first()

def create_reset_token(db: Session, role: str, account) -> str:
    """Create a single-use token (valid RESET_TOKEN_TTL_MINUTES). Returns the raw token."""
    account_id = _id_of(account)
    now = utcnow()
    db.query(PasswordReset).filter(
        PasswordReset.role == role, PasswordReset.account_id == account_id, PasswordReset.used_at.is_(None)
    ).update({"used_at": now}, synchronize_session=False)  # old links stop working
    raw = secrets.token_urlsafe(32)
    db.add(PasswordReset(
        role=role, account_id=account_id, token_hash=_hash_token(raw),
        expires_at=now + timedelta(minutes=RESET_TOKEN_TTL_MINUTES),
    ))
    db.commit()
    return raw

def find_valid_reset(db: Session, raw_token: str):
    if not raw_token:
        return None
    return db.query(PasswordReset).filter(
        PasswordReset.token_hash == _hash_token(raw_token),
        PasswordReset.used_at.is_(None),
        PasswordReset.expires_at > utcnow(),
    ).first()

def reset_password(db: Session, reset: PasswordReset, new_password: str) -> None:
    model = ROLE_MODELS[reset.role]
    account = db.get(model, reset.account_id)
    if account is not None:
        account.password = hash_password(new_password)
    reset.used_at = utcnow()
    db.commit()
