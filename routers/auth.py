"""Register, login, logout and password reset for candidates and employers."""
from fastapi import APIRouter, BackgroundTasks, Depends, Form, Query, Request
from sqlalchemy.orm import Session
import config
from database import get_db
from emailer import send_email
from models import Candidate, Employee
from security import (
    CANDIDATE_KEY, EMPLOYER_KEY, csrf_protect, flash, login_session, login_throttle,
    logout_session, safe_next,
)
from services import accounts
from validation import password_problem
from web import redirect, render
router = APIRouter(dependencies=[Depends(csrf_protect)])
LOCKED_OUT = "Too many failed login attempts. Please wait 15 minutes and try again."
BAD_LOGIN = "Invalid username or password."

# candidates
@router.get("/register")
def register_page(request: Request):
    return render(request, "register.html", {"message": None})

@router.post("/register")
def register_submit(
    request: Request, db: Session = Depends(get_db),
    full_name: str = Form(...), username: str = Form(...), email: str = Form(...),
    password: str = Form(...), phone: str = Form(...), skills: str = Form(""),
    experience_years: int = Form(0),
):
    candidate, error = accounts.register_candidate(
        db, full_name=full_name, username=username, email=email, password=password,
        phone=phone, skills=skills, experience_years=experience_years,
    )
    if error:
        return render(request, "register.html", {"message": error}, 400)
    flash(request, "Registration successful. Please log in.")
    return redirect("/login")

@router.get("/login")
def login_page(request: Request, next_url: str = Query("", alias="next")):
    return render(request, "login.html", {"message": None, "next": safe_next(next_url)})

@router.post("/login")
def login_submit(request: Request, db: Session = Depends(get_db),
                 username: str = Form(...), password: str = Form(...),
                 next_url: str = Form("", alias="next")):
    return _login(request, db, Candidate, "login.html", CANDIDATE_KEY, "/dashboard", username, password, next_url)

# employers
@router.get("/employer/register")
def employer_register_page(request: Request):
    return render(request, "employee_register.html", {"message": None})

@router.post("/employer/register")
def employer_register_submit(
    request: Request, db: Session = Depends(get_db),
    company_name: str = Form(...), username: str = Form(...), email: str = Form(...),
    password: str = Form(...), phone: str = Form(...),
):
    employer, error = accounts.register_employer(
        db, company_name=company_name, username=username, email=email, password=password, phone=phone,
    )
    if error:
        return render(request, "employee_register.html", {"message": error}, 400)
    flash(request, "Employer registration successful. Please log in.")
    return redirect("/employer/login")

@router.get("/employer/login")
def employer_login_page(request: Request, next_url: str = Query("", alias="next")):
    return render(request, "employee_login.html", {"message": None, "next": safe_next(next_url)})

@router.post("/employer/login")
def employer_login_submit(request: Request, db: Session = Depends(get_db),
                          username: str = Form(...), password: str = Form(...),
                          next_url: str = Form("", alias="next")):
    return _login(request, db, Employee, "employee_login.html", EMPLOYER_KEY,
                  "/employer/dashboard", username, password, next_url)

def _login(request, db, model, template, session_key, success_url, username, password, next_url=""):
    next_path = safe_next(next_url) 
    key = login_throttle.key(request, username)
    if login_throttle.blocked(key):
        return render(request, template, {"message": LOCKED_OUT, "next": next_path}, 429)
    account = accounts.authenticate(db, model, username, password)
    if account is None:
        login_throttle.record_failure(key)
        return render(request, template, {"message": BAD_LOGIN, "next": next_path}, 401)
    login_throttle.reset(key)
    login_session(request, session_key, account.candidate_id if model is Candidate else account.employee_id)
    return redirect(next_path or success_url) 

# logout
@router.post("/logout")
def logout(request: Request):
    logout_session(request)
    return redirect("/")

# password reset
@router.get("/forgot-password")
def forgot_password_page(request: Request, role: str = "candidate"):
    return render(request, "forgot_password.html", {"role": role})

@router.post("/forgot-password")
def forgot_password_submit(
    request: Request, background_tasks: BackgroundTasks, db: Session = Depends(get_db),
    role: str = Form(...), email: str = Form(...),
):
    account = accounts.find_account_by_email(db, role, email)
    if account is not None:
        raw = accounts.create_reset_token(db, role, account)
        link = f"{config.APP_BASE_URL}/reset-password?token={raw}"
        background_tasks.add_task(
            send_email, account.email, "Reset your TalentHub password",
            f"Hi,\n\nUse this link to choose a new password (valid for "
            f"{accounts.RESET_TOKEN_TTL_MINUTES} minutes, one use only):\n\n{link}\n\n"
            "If you didn't ask for this, you can ignore this email.\n",
        )
    flash(request, "If an account with that email exists, we've sent a password reset link.")
    return redirect("/employer/login" if role == "employer" else "/login")

@router.get("/reset-password")
def reset_password_page(request: Request, token: str = "", db: Session = Depends(get_db)):
    if accounts.find_valid_reset(db, token) is None:
        return render(request, "reset_password.html", {"token": "", "invalid": True}, 400)
    return render(request, "reset_password.html", {"token": token, "invalid": False})

@router.post("/reset-password")
def reset_password_submit(
    request: Request, db: Session = Depends(get_db), token: str = Form(...),
    new_password: str = Form(...), confirm_password: str = Form(...),
):
    reset = accounts.find_valid_reset(db, token)
    if reset is None:
        return render(request, "reset_password.html", {"token": "", "invalid": True}, 400)
    problem = password_problem(new_password)
    if problem is None and new_password != confirm_password:
        problem = "Passwords do not match."
    if problem:
        return render(request, "reset_password.html", {"token": token, "invalid": False, "message": problem}, 400)
    role = reset.role
    accounts.reset_password(db, reset, new_password)
    flash(request, "Password updated. Please log in with your new password.")
    return redirect("/employer/login" if role == "employer" else "/login")
